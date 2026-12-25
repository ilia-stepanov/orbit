-- 1_how_normal_is_a_drop.sql: is "10% below a usual day" unusual in the shop's real data?
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < labs/047-why-did-the-number-drop/1_how_normal_is_a_drop.sql
--
-- It only reads: nothing in the database changes. It takes about a second.
--
-- What this file does:
--   1. For every day from 1 March 2017 to 31 July 2018 (the complete months that have four
--      weeks before them), compares the revenue with the usual day: the MEDIAN of the same
--      weekday in the 4 weeks before. It counts how many days were 10%, 20%, 30% and 40%
--      below it, and how many were 10% above.
--   2. Lists the 12 worst days.
--   3. Shows every day from 17 May to 4 June 2018, the longest bad stretch of the data.
--
-- Words used below:
--   revenue            the sum of the item prices (order_items.price) of the orders placed
--                      that day, all order statuses, no delivery costs
--   median             the middle value after sorting; of 4 values, the average of the middle
--                      two. One odd week (a holiday) moves it less than it moves the average.
--   percentile_cont(0.5) WITHIN GROUP (ORDER BY x)
--                      PostgreSQL's median of x. percentile_cont(0.1) is the value that 10% of
--                      the values are below.
--   correlated subquery a query in brackets that uses a column of the outer row (here d.day),
--                      so it runs once for every row. Here it is needed: PostgreSQL does not
--                      accept a median as a window function.
--   FILTER (WHERE ...) count only the rows that pass the test

\echo '=== 1. How often is a day 10%, 20%, 30%, 40% below its usual day? ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
with_usual AS (
    SELECT d.day,
           d.revenue,
           -- the correlated subquery: the median of the 4 earlier days of the same weekday
           (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
            FROM daily AS p
            WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))::numeric AS usual
    FROM daily AS d
),
changes AS (
    SELECT day, revenue, usual, revenue / usual - 1 AS change   -- -0.10 means 10% below
    FROM with_usual
    WHERE day BETWEEN '2017-03-01' AND '2018-07-31'
)
SELECT count(*)                                            AS days,
       count(*) FILTER (WHERE change <= -0.10)             AS at_least_10_below,
       round(100.0 * count(*) FILTER (WHERE change <= -0.10) / count(*), 1) AS pct_of_days,
       count(*) FILTER (WHERE change <= -0.20)             AS at_least_20_below,
       count(*) FILTER (WHERE change <= -0.30)             AS at_least_30_below,
       count(*) FILTER (WHERE change <= -0.40)             AS at_least_40_below,
       count(*) FILTER (WHERE change >= 0.10)              AS at_least_10_above,
       round(100 * percentile_cont(0.1) WITHIN GROUP (ORDER BY change)::numeric, 1)
           AS worst_tenth_starts_at_pct
FROM changes;

\echo '=== 2. The 12 worst days ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue,
           count(DISTINCT o.order_id) AS orders
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
with_usual AS (
    SELECT d.day, d.revenue, d.orders,
           (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
            FROM daily AS p
            WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))::numeric AS usual
    FROM daily AS d
)
SELECT day, to_char(day, 'Dy') AS weekday, revenue, orders, round(usual, 2) AS usual,
       round(100 * (revenue / usual - 1), 1) AS change_pct
FROM with_usual
WHERE day BETWEEN '2017-03-01' AND '2018-07-31'
ORDER BY change_pct
LIMIT 12;

\echo '=== 3. 17 May to 4 June 2018, day by day ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue,
           count(DISTINCT o.order_id) AS orders
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
with_usual AS (
    SELECT d.day, d.revenue, d.orders,
           (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
            FROM daily AS p
            WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))::numeric AS usual
    FROM daily AS d
)
SELECT day, to_char(day, 'Dy') AS weekday, revenue, orders, round(usual, 2) AS usual,
       round(100 * (revenue / usual - 1), 1) AS change_pct
FROM with_usual
WHERE day BETWEEN '2018-05-17' AND '2018-06-04'
ORDER BY day;
