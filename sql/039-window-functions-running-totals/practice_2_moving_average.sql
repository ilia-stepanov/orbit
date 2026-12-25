-- practice_2_moving_average.sql: smooth the jumpy daily revenue with a seven-day average,
-- and see where "the last 7 rows" and "the last 7 days" are not the same thing.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/039-window-functions-running-totals/practice_2_moving_average.sql
--
-- It only reads: nothing in the database changes. It takes about a second.
--
-- What this file does:
--   1. The week of Black Friday 2017: the raw daily revenue jumps, the seven-day average
--      moves slowly.
--   2. The two ways of saying "seven days" side by side, at the gaps in the data (late 2016):
--      ROWS BETWEEN 6 PRECEDING (the last 7 rows) and RANGE BETWEEN INTERVAL '6 days'
--      PRECEDING (the last 7 calendar days). For each, the first day its frame reaches back
--      to, and how many rows it holds.
--   3. Counts the days on which the two disagree, month by month, over the whole history.
--   4. The first days of the data: a frame that is not full yet, and why avg() and
--      sum() / 7 then give different answers.
--   5. RANGE works on raw rows too: the seven-day sum computed straight from the 98,666
--      orders, without making one row per day first, gives the same number.
--
-- Words used below:
--   moving average    the average of the last few values, recomputed for every row; it
--                     "moves" along with the current row
--   frame             the rows a window function looks at for the current row
--   ROWS              a frame counted in rows: "6 PRECEDING" means the 6 rows before this one
--   RANGE             a frame counted in values of the ORDER BY column: with ORDER BY day,
--                     "INTERVAL '6 days' PRECEDING" means every row whose day is at most
--                     6 days before this row's day
--   GROUPS            a frame counted in groups of rows with the same ORDER BY value (peers)
--   WINDOW w AS (...) gives a window a name, so several columns can share it
--   count(*) OVER w   how many rows the frame holds; a cheap way to see what a frame does
--   min(day) OVER w   the earliest day in the frame: how far back it reaches
--
-- The lines "-- query: name" mark the queries that tests/test_running_totals.py runs, to check
-- the numbers that the page shows.

\echo '=== 1. Black Friday 2017: the raw revenue jumps, the seven-day average does not ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
smoothed AS (
    SELECT day,
           revenue,
           -- The sum of the last 7 calendar days, divided by 7: the average revenue per day.
           round(sum(revenue) OVER (ORDER BY day
                                    RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
                 / 7, 2) AS avg_7_days
    FROM daily
)
SELECT * FROM smoothed
WHERE day BETWEEN '2017-11-20' AND '2017-12-02'
ORDER BY day;

\echo '=== 2. ROWS against RANGE at the gaps of 2016 ==='
-- Both frames end at the current row. The ROWS frame holds the 6 rows before it, wherever
-- they are on the calendar; the RANGE frame holds the rows of the last 7 dates.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
framed AS (
    SELECT day,
           revenue,
           min(day) OVER last_7_rows               AS rows_reach_back_to,
           count(*) OVER last_7_rows               AS rows_in_frame,
           round(avg(revenue) OVER last_7_rows, 2) AS avg_7_rows,
           min(day) OVER last_7_days               AS range_reach_back_to,
           count(*) OVER last_7_days               AS range_in_frame,
           round(sum(revenue) OVER last_7_days / 7, 2) AS avg_7_days
    FROM daily
    WINDOW last_7_rows AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW),
           last_7_days AS (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
)
SELECT * FROM framed
WHERE day IN ('2016-10-09', '2016-10-10', '2016-12-23', '2017-01-05', '2017-01-11')
ORDER BY day;

\echo '=== 3. On how many days do "the last 7 rows" and "the last 7 days" disagree? ==='
-- query: rows_against_range
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
framed AS (
    SELECT day,
           sum(revenue) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS sum_rows,
           sum(revenue) OVER (ORDER BY day
                              RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW) AS sum_days
    FROM daily
)
-- One row per month that has days of disagreement; the other months agree on every day.
SELECT date_trunc('month', day)::date                     AS month,
       count(*) FILTER (WHERE sum_rows <> sum_days)       AS days_that_disagree,
       count(*)                                           AS days_with_sales
FROM framed
GROUP BY 1
HAVING count(*) FILTER (WHERE sum_rows <> sum_days) > 0
ORDER BY month;

\echo '=== 4. The first days: the frame is not full yet ==='
-- On 4 September 2016, the first day of the data, both frames hold one row. avg() divides
-- by the rows that are there (1), sum() / 7 divides by seven days. Neither is "the
-- seven-day average" yet: there are not seven days of history. The view of this iteration
-- marks such days with full_week = false.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day,
       revenue,
       count(*) OVER last_7_days                   AS rows_in_frame,
       round(avg(revenue) OVER last_7_days, 2)     AS avg_of_rows,
       round(sum(revenue) OVER last_7_days / 7, 2) AS sum_over_7
FROM daily
WINDOW last_7_days AS (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
ORDER BY day
LIMIT 3;

\echo '=== 5. RANGE on raw rows: the seven-day sum straight from the orders ==='
-- One row per ORDER this time (98,666 rows), ordered by the day it was placed. All orders of
-- one day are peers (equal in the ORDER BY), and RANGE takes every row of the last 7 dates.
-- The sum on Black Friday must equal the sum of the daily rows: 344,119.16.
WITH order_values AS (
    SELECT o.order_id, o.order_purchase_timestamp::date AS day, sum(i.price) AS order_value
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY o.order_id, day
),
framed AS (
    SELECT day,
           sum(order_value) OVER (ORDER BY day
                                  RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
               AS revenue_7_days,
           -- GROUPS: the 6 groups of peers (days that HAVE orders) before this one, and this
           -- one. Here it gives the same, because every day of 2017 had orders.
           sum(order_value) OVER (ORDER BY day
                                  GROUPS BETWEEN 6 PRECEDING AND CURRENT ROW)
               AS revenue_7_groups
    FROM order_values
)
SELECT DISTINCT day, revenue_7_days, revenue_7_groups
FROM framed
WHERE day = '2017-11-24';
