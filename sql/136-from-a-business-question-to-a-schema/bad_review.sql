-- The evidence for the schema review: one query per fault of bad_schema.sql, each answering
-- "what goes wrong, in numbers?" ('From a business question to a schema').
--
-- Run after `uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep`:
--   docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/bad_review.sql
--
-- A review comment is far kinder with a number in it: "this sums to 2.0 times the billing"
-- is a fact the author can check, not an opinion about their work.

-- query: bad_mixed_grain
-- FAULT 6: daily rows, TOTAL rows and a day loaded twice, in one table. A plain sum, as a
-- dashboard writes it, against the model.
SELECT (SELECT sum(impressions) FROM modeling_bad.campaign_report) AS report_sum_all_rows,
       (SELECT sum(impressions) FROM modeling_bad.campaign_report WHERE day <> 'TOTAL')
           AS report_sum_daily_rows,
       (SELECT count(*) FROM modeling.fact_ad_impression) AS model_impressions,
       (SELECT count(*) FROM (SELECT campaign, day FROM modeling_bad.campaign_report
                              GROUP BY campaign, day HAVING count(*) > 1) AS twice)
           AS campaign_days_twice;

-- query: bad_stored_ctr
-- FAULT 3: the stored CTR against clicks / impressions of the same row; and the TOTAL rows'
-- CTR (an average of daily CTRs) against the CTR of the sums.
SELECT count(*) FILTER (WHERE day <> 'TOTAL') AS daily_rows,
       count(*) FILTER (WHERE day <> 'TOTAL'
                          AND abs(ctr - round(100.0 * clicks / impressions, 2)) > 0.005)
           AS daily_rows_ctr_disagrees,
       round(avg(ctr) FILTER (WHERE day <> 'TOTAL'), 3) AS average_of_daily_ctr,
       round(100.0 * sum(clicks) FILTER (WHERE day <> 'TOTAL')
             / sum(impressions) FILTER (WHERE day <> 'TOTAL'), 3) AS ctr_of_the_sums
FROM modeling_bad.campaign_report;

-- query: bad_names_and_text_dates
-- FAULTS 1 and 2: campaigns by name, days as text.
SELECT (SELECT count(DISTINCT campaign) FROM modeling_bad.campaign_report) AS campaign_names,
       (SELECT count(*) FROM modeling.dim_campaign) AS campaigns,
       (SELECT max(day) FROM modeling_bad.campaign_report) AS latest_day_as_text,
       '01/12/2026' < '02/11/2026' AS december_sorts_before_november;

-- query: bad_conversion_window
-- FAULT 5: conversions per 100 clicks in the report, before and after the silent change of window.
SELECT CASE WHEN to_date(day, 'DD/MM/YYYY') <= DATE '2026-11-15' THEN '1: until 15/11'
            ELSE '2: from 16/11' END AS period,
       sum(clicks) AS clicks,
       sum(conversions) AS conversions,
       round(100.0 * sum(conversions) / sum(clicks), 2) AS conversions_per_100_clicks
FROM modeling_bad.campaign_report
WHERE day <> 'TOTAL'
GROUP BY 1
ORDER BY 1;

-- query: bad_events
-- FAULTS 7 to 11 in the events table.
SELECT (SELECT count(*) FROM (SELECT id FROM modeling_bad.events
                              GROUP BY id HAVING count(DISTINCT lower(type)) > 1) AS x)
           AS ids_used_by_two_kinds,
       (SELECT count(DISTINCT type) FROM modeling_bad.events) AS spellings_of_type,
       (SELECT count(*) FROM modeling_bad.events WHERE user_id IS NULL) AS events_without_user,
       (SELECT count(*) FROM (SELECT user_id FROM modeling_bad.events WHERE variant IS NOT NULL
                              GROUP BY user_id HAVING count(DISTINCT variant) > 1) AS y)
           AS users_in_both_groups,
       (SELECT count(*) FROM modeling_bad.events
         WHERE type = 'click' AND jsonb_typeof(payload -> 'cost') = 'string') AS costs_stored_as_text,
       (SELECT count(*) FROM modeling_bad.events AS c
          JOIN modeling_bad.events AS i
            ON i.id = (c.payload ->> 'impression')::bigint AND lower(i.type) = 'imp'
         WHERE c.type = 'click' AND c.created < i.created) AS clicks_before_their_impression;
