-- practice_3_default_frame.sql: the frame you get when you do not write one, and three
-- traps it sets.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/039-window-functions-running-totals/practice_3_default_frame.sql
--
-- It only reads: nothing in the database changes. It takes about two seconds.
--
-- What this file does:
--   1. Trap 1, ties: a running total over ORDERS, ordered by the day. Without a frame,
--      PostgreSQL uses RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW, which takes in
--      every order of the same day at once. Written with ROWS and a tie-breaker, the total
--      grows order by order.
--   2. Counts how many of the 98,666 orders get a different number in the two versions, and
--      shows that over DAYS (one row per day, so no ties) the two agree everywhere.
--   3. Trap 2, LAST_VALUE: "the revenue of the last day of the month" gives the current
--      day instead, because the default frame ends at the current row.
--   4. Trap 3, ORDER BY in a total: "each day's share of its month" adds up to 100% only
--      when the window has no ORDER BY.
--
-- Words used below:
--   frame             the rows a window function looks at for the current row
--   default frame     the frame PostgreSQL uses when OVER (...) names none. With ORDER BY it is
--                     RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: from the first row to
--                     the LAST PEER of the current row. Without ORDER BY it is the whole
--                     partition.
--   peers             rows that are equal in the window's ORDER BY, such as all orders of one
--                     day when the window is ordered by day
--   tie-breaker       a unique column added at the end of ORDER BY (here order_id), so that
--                     rows with equal values always come in the same order
--                     ('SELECT and the order of execution')
--   FIRST_VALUE(x)    the value of x in the first row of the frame
--   LAST_VALUE(x)     the value of x in the last row of the frame
--   FILTER (WHERE ..) after count(*): count only the rows for which the condition is true
--
-- The lines "-- query: name" mark the queries that tests/test_running_totals.py runs, to check
-- the numbers that the page shows.

\echo '=== 1. Trap 1: a running total over orders, ordered by day, on Black Friday ==='
WITH order_values AS (
    -- One row per order: the day it was placed and the sum of its item prices.
    SELECT o.order_id, o.order_purchase_timestamp::date AS day, sum(i.price) AS order_value
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY o.order_id, day
),
running AS (
    SELECT order_id,
           day,
           order_value,
           -- No frame written: the default, RANGE ... CURRENT ROW, takes all peers (all
           -- orders of the same day) into every row of that day.
           sum(order_value) OVER (ORDER BY day) AS default_frame,
           -- ROWS stops at the current row itself. order_id breaks the ties, so the order
           -- inside a day is always the same.
           sum(order_value) OVER (ORDER BY day, order_id
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
    FROM order_values
)
SELECT left(order_id, 8) AS order_start, day, order_value, default_frame, rows_frame
FROM running
WHERE day = '2017-11-24'
ORDER BY order_id
LIMIT 4;

\echo '=== 2. How many orders get a different running total? And how many days? ==='
-- query: default_against_rows_orders
WITH order_values AS (
    SELECT o.order_id, o.order_purchase_timestamp::date AS day, sum(i.price) AS order_value
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY o.order_id, day
),
running AS (
    SELECT sum(order_value) OVER (ORDER BY day) AS default_frame,
           sum(order_value) OVER (ORDER BY day, order_id
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
    FROM order_values
)
SELECT count(*)                                            AS orders,
       count(*) FILTER (WHERE default_frame <> rows_frame) AS orders_that_differ,
       count(DISTINCT default_frame)                       AS different_values_default,
       count(DISTINCT rows_frame)                          AS different_values_rows
FROM running;

-- The same two windows over DAYS: one row per day, so no row has a peer, and RANGE ...
-- CURRENT ROW ends exactly where ROWS ... CURRENT ROW ends.
-- query: default_against_rows_days
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT sum(revenue) OVER (ORDER BY day) AS default_frame,
           sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS rows_frame
    FROM daily
)
SELECT count(*)                                            AS days,
       count(*) FILTER (WHERE default_frame <> rows_frame) AS days_that_differ
FROM running;

\echo '=== 3. Trap 2: the last day of the month with LAST_VALUE ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
ends AS (
    SELECT day,
           revenue,
           -- The first row of the frame is the first day of the month: right.
           first_value(revenue) OVER by_month AS first_day,
           -- The default frame ends at the current row, so its "last row" is today: wrong.
           last_value(revenue) OVER by_month  AS last_day_default,
           -- The whole month as the frame: the last row is the month's last day: right.
           last_value(revenue) OVER (by_month ROWS BETWEEN UNBOUNDED PRECEDING
                                              AND UNBOUNDED FOLLOWING) AS last_day_whole
    FROM daily
    -- One window per month, days in order. A named window can be extended with a frame, as
    -- last_day_whole does above.
    WINDOW by_month AS (PARTITION BY date_trunc('month', day) ORDER BY day)
)
SELECT * FROM ends
WHERE day IN ('2017-11-01', '2017-11-02', '2017-11-15', '2017-11-30')
ORDER BY day;

\echo '--- how many of the 616 days get the wrong "last day" ---'
-- query: last_value_wrong
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
ends AS (
    SELECT last_value(revenue) OVER by_month AS last_day_default,
           last_value(revenue) OVER (by_month ROWS BETWEEN UNBOUNDED PRECEDING
                                              AND UNBOUNDED FOLLOWING) AS last_day_whole
    FROM daily
    WINDOW by_month AS (PARTITION BY date_trunc('month', day) ORDER BY day)
)
SELECT count(*)                                                     AS days,
       count(*) FILTER (WHERE last_day_default <> last_day_whole)   AS days_wrong
FROM ends;

\echo '=== 4. Trap 3: each day''s share of its month, with and without ORDER BY ==='
-- Without ORDER BY, the frame is the whole month: the denominator is the month's total, and
-- the 30 shares of November add up to 100%. With ORDER BY, the frame ends at the current day:
-- the denominator is "the month so far", and the shares add up to much more than 100%.
-- query: share_with_order_by
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
shares AS (
    SELECT day,
           100 * revenue / sum(revenue) OVER (PARTITION BY date_trunc('month', day))
               AS share_whole_month,
           100 * revenue / sum(revenue) OVER (PARTITION BY date_trunc('month', day) ORDER BY day)
               AS share_with_order_by
    FROM daily
)
SELECT round(sum(share_whole_month), 2)   AS november_whole_month,
       round(sum(share_with_order_by), 2) AS november_with_order_by
FROM shares
WHERE day BETWEEN '2017-11-01' AND '2017-11-30';
