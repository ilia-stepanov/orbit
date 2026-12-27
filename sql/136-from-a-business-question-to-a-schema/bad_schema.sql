-- A badly designed schema for the same ads and experiment, made up on purpose for a schema review
-- ('From a business question to a schema').
--
-- build.py runs this after the good model (schema `modeling`) is filled: it creates the schema
-- `modeling_bad` and fills it FROM the good model, adding the faults a real team often makes
-- when it builds tables in a hurry. Every fault below is marked "FAULT n"; the page reviews
-- them one by one, and bad_review.sql shows each one with a number.
--
-- None of these faults is rare. Each one looked reasonable to somebody on the day it was made.
--
-- Words used below:
--   jsonb              PostgreSQL's type for a JSON document (text with {"key": value} pairs,
--                      stored in a binary form that can be searched)
--   timestamp          a wall-clock reading with NO time zone: "10:00", but on which clock?
--   double precision   a floating-point number: fast, but it cannot store most decimal amounts
--                      exactly (0.1 + 0.2 is 0.30000000000000004), so money drifts by tiny bits

CREATE SCHEMA modeling_bad;

-- One "report" table that the dashboard reads directly.
CREATE TABLE modeling_bad.campaign_report (
    campaign     text,              -- FAULT 1: the campaign's NAME, not its id; names change
    day          text,              -- FAULT 2: a date written as text, 'DD/MM/YYYY', or 'TOTAL'
    impressions  integer,
    clicks       integer,           -- valid and invalid together until 20/11, valid only after
    ctr          numeric,           -- FAULT 3: a ratio stored, computed once, never updated
    spend        double precision,  -- FAULT 4: money as a floating-point number
    conversions  integer,           -- FAULT 5: which window? (7 days until 15/11, 1 day after)
    cpa          double precision   -- another stored ratio
);                                  -- FAULT 6: no primary key: (campaign, day) may repeat

-- One table for "all events", so that nobody has to design anything.
CREATE TABLE modeling_bad.events (
    id           integer,           -- FAULT 7: each system numbers its own events from 1
    type         text,              -- 'imp', 'IMP', 'click', 'conv': no CHECK, no lookup table
    user_id      bigint,            -- FAULT 8: may be NULL, and no foreign key at all
    campaign_id  integer,           -- no foreign key either
    variant      text,              -- FAULT 9: the experiment group, copied onto every event
    payload      jsonb,             -- FAULT 10: the facts (ad, cost, value) hidden in JSON
    created      timestamp          -- FAULT 11: no time zone; apps send local time, servers UTC
);

-- Fill the report: one row per campaign per day, as a nightly job wrote it.
INSERT INTO modeling_bad.campaign_report
WITH shown AS (
    SELECT a.campaign_id, i.date_key, count(*) AS impressions, sum(i.cost) AS spend
    FROM modeling.fact_ad_impression AS i JOIN modeling.dim_ad AS a USING (ad_id)
    GROUP BY 1, 2
),
clicked AS (
    SELECT a.campaign_id, c.date_key,
           count(*) AS all_clicks, count(*) FILTER (WHERE c.is_valid) AS valid_clicks,
           sum(c.cost) AS spend
    FROM modeling.fact_ad_click AS c JOIN modeling.dim_ad AS a USING (ad_id)
    GROUP BY 1, 2
),
credited AS (
    SELECT a.campaign_id, c.date_key, cr.window_days, count(*) AS conversions
    FROM modeling.fact_conversion_credit AS cr
    JOIN modeling.fact_ad_click AS c USING (click_id)
    JOIN modeling.dim_ad AS a USING (ad_id)
    GROUP BY 1, 2, 3
),
daily AS (
    SELECT cp.campaign_id,
           -- FAULT 1 in action: the advertiser renamed campaign 5 on 20/11, and the report
           -- keeps whatever the name was on each day.
           CASE WHEN cp.campaign_id = 5 AND d.full_date >= DATE '2026-11-20'
                THEN 'Pixel 12 - launch' ELSE cp.name END AS campaign,
           d.full_date,
           s.impressions,
           -- the fraud filter's verdict reached the report only from 20/11
           CASE WHEN d.full_date >= DATE '2026-11-20'
                THEN coalesce(k.valid_clicks, 0) ELSE coalesce(k.all_clicks, 0) END AS clicks,
           coalesce(k.all_clicks, 0) AS clicks_when_ctr_was_computed,
           (s.spend + coalesce(k.spend, 0))::double precision AS spend,
           -- FAULT 5 in action: someone changed the window setting from 7 days to 1 day
           coalesce((SELECT cr.conversions FROM credited AS cr
                      WHERE cr.campaign_id = cp.campaign_id AND cr.date_key = s.date_key
                        AND cr.window_days = CASE WHEN d.full_date <= DATE '2026-11-15'
                                                  THEN 7 ELSE 1 END), 0) AS conversions
    FROM shown AS s
    JOIN modeling.dim_campaign AS cp USING (campaign_id)
    JOIN modeling.dim_date AS d USING (date_key)
    LEFT JOIN clicked AS k USING (campaign_id, date_key)
)
SELECT campaign,
       to_char(full_date, 'DD/MM/YYYY'),
       impressions,
       clicks,
       -- FAULT 3 in action: the CTR was computed when the row was first written (with all
       -- clicks); the later correction of the clicks did not touch it
       round(100.0 * clicks_when_ctr_was_computed / impressions, 2),
       spend,
       conversions,
       spend / nullif(conversions, 0)
FROM daily;

-- FAULT 6 in action: the job also appends a 'TOTAL' row per campaign (two grains in one table),
-- with the CTR as the average of the daily CTRs.
INSERT INTO modeling_bad.campaign_report
SELECT campaign, 'TOTAL', sum(impressions), sum(clicks), round(avg(ctr), 2), sum(spend),
       sum(conversions), sum(spend) / nullif(sum(conversions), 0)
FROM modeling_bad.campaign_report
GROUP BY campaign;

-- FAULT 6 again: the job ran twice for 22/11 after a crash, and appended the day a second time.
INSERT INTO modeling_bad.campaign_report
SELECT * FROM modeling_bad.campaign_report WHERE day = '22/11/2026';

-- Fill the events: impressions, clicks and purchases in one table.
INSERT INTO modeling_bad.events
SELECT i.impression_id,                                     -- ids 1, 2, 3, ... of the ad server
       CASE WHEN u.platform = 'web' THEN 'IMP' ELSE 'imp' END,  -- the web team writes capitals
       i.user_id,
       a.campaign_id,
       asg.variant,
       jsonb_build_object('ad', i.ad_id, 'position', i.position, 'price', i.cost),
       (i.shown_at AT TIME ZONE 'UTC')                       -- the server writes UTC
FROM modeling.fact_ad_impression AS i
JOIN modeling.dim_ad AS a USING (ad_id)
JOIN modeling.dim_user AS u USING (user_id)
LEFT JOIN modeling.fact_assignment AS asg
       ON asg.user_id = i.user_id AND i.shown_at >= asg.assigned_at;

INSERT INTO modeling_bad.events
SELECT c.click_id,                                          -- ids 1, 2, 3, ... of the click server
       'click',
       c.user_id,
       a.campaign_id,
       -- FAULT 9 in action: the app caches the group, and on users whose id ends in 7 an old
       -- cache sent the other group with their clicks
       CASE WHEN asg.variant IS NOT NULL AND c.user_id % 10 = 7
            THEN CASE asg.variant WHEN 'control' THEN 'treatment' ELSE 'control' END
            ELSE asg.variant END,
       -- FAULT 10 in action: the click server writes the cost as text
       jsonb_build_object('impression', c.impression_id, 'cost', c.cost::text, 'valid', c.is_valid),
       (c.clicked_at AT TIME ZONE 'America/Sao_Paulo')       -- the app writes local time
FROM modeling.fact_ad_click AS c
JOIN modeling.dim_ad AS a USING (ad_id)
LEFT JOIN modeling.fact_assignment AS asg
       ON asg.user_id = c.user_id AND c.clicked_at >= asg.assigned_at;

INSERT INTO modeling_bad.events
SELECT cv.conversion_id,
       'conv',
       -- FAULT 8 in action: one advertiser (Green Basket) does not send the user
       CASE WHEN cv.advertiser_id = 4 THEN NULL ELSE cv.user_id END,
       NULL,                                                -- a purchase has no campaign
       NULL,
       jsonb_build_object('advertiser', cv.advertiser_id, 'value', cv.value),
       (cv.converted_at AT TIME ZONE 'UTC')
FROM modeling.fact_conversion AS cv;
