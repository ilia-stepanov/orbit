-- 05_histograms.sql: three histograms. How many visitors came on 1, 2, 3 ... days; how many
-- real customers placed 1, 2, 3 ... orders; and how long a page is looked at (dwell time).
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/05_histograms.sql
--
-- The file only reads: nothing in the database changes. It takes about ten seconds.
--
-- What this file does:
--   1. Visitors by their number of active days, in buckets (1, 2, 3, 4-7, 8-14, 15-30, 31+).
--   2. Real customers (all Olist orders, 2016 to 2018) by their number of orders.
--   3. Dwell time: the seconds from a page view to the visitor's next event in the same
--      session, in buckets, with the median.
--
-- Words used below:
--   histogram    a count of how many things fall into each range of values (each bucket):
--                "101,000 visitors came on 1 day, 37,000 on 2 days, ..."
--   bucket       one range of a histogram, such as "4 to 7 days"
--   two-step GROUP BY   first count per person, then count the people per count
--   dwell time   how long a visitor stays on a page before doing the next thing
--   LEAD(x) OVER (PARTITION BY v ORDER BY t)   a window function: the value of x in the NEXT
--                row of the same visitor, in time order ('Window functions: comparing rows
--                in time' teaches it)
--   percentile_cont(0.5) WITHIN GROUP (ORDER BY x)   the median of x: half the values are
--                below it, half above
--   extract(epoch FROM i)   the length of the time interval i in seconds
--   AT TIME ZONE 'America/Sao_Paulo'   reads a moment (stored in UTC) on the shop's clock,
--                Brasilia time, so that days and months are the shop's days and months
--   sum(count(*)) OVER ()   the total of all buckets, written next to each bucket, so that
--                each count can become a percent (a window over the whole result:
--                'Window functions: running totals' calls it the share of total)
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. Visitors by number of active days ==='
-- question: How many visitors were active on 1, 2, 3, 4-7, 8-14, 15-30 and more than 30 days?
WITH per_visitor AS (
    -- step 1: one row per visitor, with their number of different active days
    SELECT visitor_id, count(DISTINCT (event_time AT TIME ZONE 'America/Sao_Paulo')::date) AS days
    FROM events
    GROUP BY visitor_id
)
-- step 2: one row per bucket, with the number of visitors in it
SELECT CASE
           WHEN days <= 3  THEN days::text
           WHEN days <= 7  THEN '4-7'
           WHEN days <= 14 THEN '8-14'
           WHEN days <= 30 THEN '15-30'
           ELSE '31+'
       END                 AS active_days,
       count(*)            AS visitors,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM per_visitor
GROUP BY 1
ORDER BY min(days);

\echo '=== 2. Real customers by number of orders (all Olist orders) ==='
-- question: How many customers placed 1, 2, 3 or more orders?
-- The person is customer_unique_id: Olist gives a new customer_id to every order.
WITH per_person AS (
    SELECT c.customer_unique_id, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT orders, count(*) AS customers
FROM per_person
GROUP BY orders
ORDER BY orders;

\echo '=== 3. Dwell time on a page ==='
-- question: How long do visitors look at a page before their next step, as a histogram?
-- LEAD gives the time of the visitor's next event. A gap of more than 30 minutes means the
-- next event belongs to another session, so it says nothing about this page: left out. The
-- last page of a session has no next event at all (LEAD gives NULL): left out too, which is
-- why dwell time is always measured on the pages that are NOT the last one.
WITH next_step AS (
    SELECT event_type,
           extract(epoch FROM
                   lead(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)
                   - event_time) AS seconds
    FROM events
),
dwell AS (
    SELECT seconds FROM next_step
    WHERE event_type = 'page_view' AND seconds <= 30 * 60
)
SELECT CASE
           WHEN seconds < 10  THEN '1. under 10 s'
           WHEN seconds < 30  THEN '2. 10-30 s'
           WHEN seconds < 60  THEN '3. 30-60 s'
           WHEN seconds < 120 THEN '4. 1-2 min'
           WHEN seconds < 600 THEN '5. 2-10 min'
           ELSE '6. 10-30 min'
       END      AS dwell,
       count(*) AS page_views,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM dwell
GROUP BY 1
ORDER BY 1;

SELECT count(*) AS page_views_with_a_dwell_time,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY seconds) AS median_seconds
FROM (
    SELECT event_type,
           extract(epoch FROM
                   lead(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)
                   - event_time) AS seconds
    FROM events
) AS next_step
WHERE event_type = 'page_view' AND seconds <= 30 * 60;
