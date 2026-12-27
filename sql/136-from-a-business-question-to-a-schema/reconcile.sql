-- Reconcile the ads model with its source, the ad server's billing ('From a business question to a schema').
--
-- Run after `uv run python sql/136-from-a-business-question-to-a-schema/build.py --keep`:
--   docker exec -i orbit-postgres psql -U orbit -d orbit < sql/136-from-a-business-question-to-a-schema/reconcile.sql
--
-- Words used below:
--   reconciliation  comparing a model with its source (row counts, sums to the cent) at the
--                   grain both have, here one campaign on one day, to prove nothing was lost or
--                   counted twice, and to find where it was if it was
--   FULL JOIN       keeps the rows of both sides, also those with no partner, so a day that
--                   exists only in the billing (or only in the model) shows up instead of
--                   vanishing
--   tolerance       the difference we accept: here none for counts, one cent for money

SET search_path = modeling;

-- query: reconcile_totals
WITH model AS (
    SELECT (SELECT count(*) FROM fact_ad_impression) AS impressions,
           (SELECT count(*) FROM fact_ad_click WHERE is_valid) AS valid_clicks,
           (SELECT sum(cost) FROM fact_ad_impression) + (SELECT sum(cost) FROM fact_ad_click) AS spend
),
billing AS (
    SELECT sum(impressions) AS impressions, sum(valid_clicks) AS valid_clicks, sum(spend) AS spend
    FROM source_billing_daily
)
SELECT 'billing (source)' AS side, b.impressions, b.valid_clicks, round(b.spend, 2) AS spend FROM billing AS b
UNION ALL
SELECT 'model', m.impressions, m.valid_clicks, round(m.spend, 2) FROM model AS m;

-- query: reconcile_mismatches
WITH model AS (                         -- the model brought to the billing's grain
    SELECT a.campaign_id, d.full_date AS day,
           count(*) AS impressions, sum(i.cost) AS impression_spend
    FROM fact_ad_impression AS i
    JOIN dim_ad AS a USING (ad_id)
    JOIN dim_date AS d USING (date_key)
    GROUP BY a.campaign_id, d.full_date
),
model_clicks AS (
    SELECT a.campaign_id, d.full_date AS day,
           count(*) FILTER (WHERE c.is_valid) AS valid_clicks, sum(c.cost) AS click_spend
    FROM fact_ad_click AS c
    JOIN dim_ad AS a USING (ad_id)
    JOIN dim_date AS d USING (date_key)
    GROUP BY a.campaign_id, d.full_date
),
both_sides AS (
    SELECT coalesce(b.campaign_id, m.campaign_id) AS campaign_id,
           coalesce(b.day, m.day) AS day,
           b.impressions AS billed_impressions, m.impressions AS model_impressions,
           b.valid_clicks AS billed_clicks, coalesce(k.valid_clicks, 0) AS model_clicks,
           b.spend AS billed_spend,
           round(coalesce(m.impression_spend, 0) + coalesce(k.click_spend, 0), 2) AS model_spend
    FROM source_billing_daily AS b
    FULL JOIN model AS m ON m.campaign_id = b.campaign_id AND m.day = b.day
    LEFT JOIN model_clicks AS k
           ON k.campaign_id = coalesce(b.campaign_id, m.campaign_id) AND k.day = coalesce(b.day, m.day)
)
SELECT *
FROM both_sides
WHERE billed_impressions IS DISTINCT FROM model_impressions
   OR billed_clicks IS DISTINCT FROM model_clicks
   OR abs(coalesce(billed_spend, 0) - model_spend) > 0.01
ORDER BY campaign_id, day;
