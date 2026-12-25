-- 03_average_of_percentages.sql: why the average of percentages is not the percentage of the
-- totals. The same conversion, computed two ways, over months, days and visitors.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/03_average_of_percentages.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds.
--
-- What this file does:
--   1. Makes a temporary table with one row per visitor and day: did they view, did they pay.
--   2. The conversion of each month, then the plain average of the four monthly rates next to
--      the rate of all four months together (the ratio of sums).
--   3. The same over the 119 days, and over the 173,122 visitors.
--
-- Words used below:
--   conversion        here: visitor-days with a payment / visitor-days with a page view,
--                     the overall conversion of the funnel of 01_funnel.sql, part 2
--   ratio of sums     sum of all tops / sum of all bottoms: (6,912 + ...) / (82,191 + ...)
--   average of ratios the plain average of the rates of the groups: each group counts the
--                     same, a small month as much as a big one
--   weighted average  an average in which each value counts in proportion to a weight;
--                     the ratio of sums is the average of the rates weighted by the bottoms
--   temporary table   a table that only this connection sees, deleted when psql ends; it
--                     keeps the units so that the three parts do not read the events again
--   bool_or(c)        true if the condition c is true on at least one row of the group
--   count(*) FILTER (WHERE c)   counts only the rows where c is true
--   avg(x)            the average of x over the rows of the group
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. One row per visitor and day ==='
CREATE TEMP TABLE visitor_days AS
SELECT visitor_id,
       (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day,
       bool_or(event_type = 'page_view')                   AS viewed,
       bool_or(event_type = 'payment')                     AS paid
FROM events
GROUP BY 1, 2;

\echo '=== 2. Each month, the average of the months, and all months together ==='
-- question: What was the conversion from page view to payment of each month, and how does
--   the plain average of the monthly rates compare with the rate of all months together?
WITH monthly AS (
    SELECT date_trunc('month', shop_day)::date                     AS month,
           count(*) FILTER (WHERE paid)                            AS paid_days,
           count(*) FILTER (WHERE viewed)                          AS viewed_days
    FROM visitor_days
    GROUP BY 1
)
SELECT month::text,
       paid_days,
       viewed_days,
       round(100.0 * paid_days / viewed_days, 2)                   AS conversion_pct
FROM monthly
UNION ALL
-- the plain average of the four percentages: every month counts the same
SELECT 'average of months', NULL, NULL, round(avg(100.0 * paid_days / viewed_days), 2)
FROM monthly
UNION ALL
-- the ratio of sums: all payments of the four months / all their visitor-days
SELECT 'all months', sum(paid_days), sum(viewed_days),
       round(100.0 * sum(paid_days) / sum(viewed_days), 2)
FROM monthly
ORDER BY 1;   -- the dates first, then 'all months', then 'average of months'

\echo '=== 3. Over days and over visitors ==='
-- The same trap with smaller groups. The early days of April have few visitor-days (the
-- tracking had only started) but as many orders as any day, so their rates are high; the
-- plain average gives each of them as much weight as a busy day of July.
WITH daily AS (
    SELECT shop_day,
           count(*) FILTER (WHERE paid)::numeric / count(*) FILTER (WHERE viewed) AS rate
    FROM visitor_days
    GROUP BY shop_day
),
per_visitor AS (
    -- each visitor's own rate: their paying days / their days with a page view
    SELECT visitor_id,
           count(*) FILTER (WHERE viewed AND paid)::numeric
             / nullif(count(*) FILTER (WHERE viewed), 0) AS rate
    FROM visitor_days
    GROUP BY visitor_id
)
SELECT 'over 119 days' AS groups,
       round(100 * avg(rate), 2) AS average_of_rates_pct,
       round(100 * min(rate), 2) AS lowest_pct,
       round(100 * max(rate), 2) AS highest_pct
FROM daily
UNION ALL
SELECT 'over 173,122 visitors', round(100 * avg(rate), 2), round(100 * min(rate), 2),
       round(100 * max(rate), 2)
FROM per_visitor;
