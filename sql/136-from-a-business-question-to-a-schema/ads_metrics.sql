-- The advertisers' numbers, from the ads model ('From a business question to a schema').
--
-- Run after `uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep`:
--   docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/ads_metrics.sql
-- build.py runs the same queries (each one starts with a line "-- query: name").
--
-- Words used below:
--   impression  an ad shown on a screen; click: the user tapped it; conversion: a purchase
--   CTR         click-through rate = valid clicks / impressions
--   CPC         cost per click = spend / valid clicks
--   CVR         conversion rate = credited purchases / valid clicks
--   CPA         cost per acquisition = spend / credited purchases
--   ROAS        return on ad spend = value of the credited purchases / spend
--   Every number is added up at its own grain FIRST (impressions per campaign, clicks per
--   campaign, credits per campaign) and only then joined: one row per campaign meets one row
--   per campaign, so nothing is counted twice ('Grain, facts and dimensions').

SET search_path = modeling;

-- query: campaign_metrics
WITH shown AS (                         -- grain: one impression
    SELECT a.campaign_id, count(*) AS impressions, sum(i.cost) AS impression_spend
    FROM fact_ad_impression AS i JOIN dim_ad AS a USING (ad_id)
    GROUP BY a.campaign_id
),
clicked AS (                            -- grain: one click
    SELECT a.campaign_id,
           count(*) FILTER (WHERE c.is_valid) AS valid_clicks,
           count(*) FILTER (WHERE NOT c.is_valid) AS invalid_clicks,
           sum(c.cost) AS click_spend
    FROM fact_ad_click AS c JOIN dim_ad AS a USING (ad_id)
    GROUP BY a.campaign_id
),
credited AS (                           -- grain: one purchase credited to one click, 7-day window
    SELECT a.campaign_id, count(*) AS purchases, sum(cv.value) AS purchase_value
    FROM fact_conversion_credit AS cr
    JOIN fact_ad_click AS c USING (click_id)
    JOIN dim_ad AS a USING (ad_id)
    JOIN fact_conversion AS cv USING (conversion_id)
    WHERE cr.rule = 'last_click' AND cr.window_days = 7
    GROUP BY a.campaign_id
)
SELECT cp.campaign_id, cp.name, cp.billing,
       s.impressions, k.valid_clicks, k.invalid_clicks,
       round(100.0 * k.valid_clicks / s.impressions, 2) AS ctr_pct,
       round(s.impression_spend + k.click_spend, 2) AS spend,
       round((s.impression_spend + k.click_spend) / nullif(k.valid_clicks, 0), 2) AS cpc,
       coalesce(p.purchases, 0) AS purchases_7d,
       round(100.0 * coalesce(p.purchases, 0) / nullif(k.valid_clicks, 0), 1) AS cvr_pct,
       round((s.impression_spend + k.click_spend) / nullif(p.purchases, 0), 2) AS cpa,
       round(p.purchase_value / nullif(s.impression_spend + k.click_spend, 0), 2) AS roas
FROM dim_campaign AS cp
JOIN shown AS s USING (campaign_id)
JOIN clicked AS k USING (campaign_id)
LEFT JOIN credited AS p USING (campaign_id)
ORDER BY cp.campaign_id;

-- query: attribution_windows
-- The same purchases, credited with a window of 1, 7 and 28 days. All purchases are 100%.
SELECT window_days,
       count(*) AS credited_purchases,
       round(100.0 * count(*) / (SELECT count(*) FROM fact_conversion), 1) AS pct_of_all_purchases,
       round(sum(cv.value), 2) AS credited_value
FROM fact_conversion_credit AS cr
JOIN fact_conversion AS cv USING (conversion_id)
WHERE cr.rule = 'last_click'
GROUP BY window_days
ORDER BY window_days;

-- query: conversion_lag
-- Valid clicks per week of the click, and how many got a purchase within 7 days. The clicks of
-- the last week have not had their 7 days yet: their window is still open.
SELECT d.iso_week AS click_week,
       min(d.full_date) AS week_starts,
       count(*) AS valid_clicks,
       count(cr.click_id) AS purchases_7d,
       round(100.0 * count(cr.click_id) / count(*), 1) AS cvr_7d_pct,
       bool_or(d.full_date > (SELECT max(full_date) FROM dim_date) - 7) AS window_still_open
FROM fact_ad_click AS c
JOIN dim_date AS d USING (date_key)
LEFT JOIN fact_conversion_credit AS cr
       ON cr.click_id = c.click_id AND cr.rule = 'last_click' AND cr.window_days = 7
WHERE c.is_valid
GROUP BY d.iso_week
ORDER BY d.iso_week;
