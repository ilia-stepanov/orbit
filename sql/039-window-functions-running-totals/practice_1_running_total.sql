-- practice_1_running_total.sql: add up the shop's revenue day after day.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/039-window-functions-running-totals/practice_1_running_total.sql
--
-- It only reads: nothing in the database changes. It takes about a second.
--
-- What this file does:
--   1. Daily revenue: one row per day with a sale (616 days).
--   2. The running total: sum(...) OVER (ORDER BY day ...). Its last value must be the total
--      of all items, 13,591,643.70: a check that no day was lost or counted twice.
--   3. Year to date: the same running total, starting again every 1 January (PARTITION BY).
--   4. The day on which the running total passed half of all revenue.
--   5. The same running total with a window function, and WITHOUT one, in the two ways
--      people used before window functions existed: a correlated subquery and a self-join.
--      Same numbers, more work; time_running_totals.py in this folder measures how much more.
--
-- Words used below:
--   window function   a calculation over a group of rows that keeps every row, written with
--                     OVER (...) ('Window functions: ranking' teaches OVER and PARTITION BY)
--   running total     the sum of everything from the first row up to the current row
--   frame             the rows the window function adds up for the current row; here "from
--                     the first row (UNBOUNDED PRECEDING) to this one (CURRENT ROW)"
--   PARTITION BY      splits the rows into groups; the window starts again in each group
--   correlated subquery   a query inside a query that uses the outer query's current row, so
--                         it runs once for every row ('CTEs, subqueries and views')
--   self-join         a join of a table with itself ('Joins and their traps')
--
-- The finished answers, with their questions in plain English, are saved in library.sql in
-- this folder.

\echo '=== 1. Daily revenue: the first five days with a sale ==='
-- One row per day. An order counts on the day it was placed; revenue is the sum of the item
-- prices. Days with no sale have no row at all: 616 rows for 730 calendar days.
SELECT o.order_purchase_timestamp::date AS day,
       count(DISTINCT o.order_id)        AS orders,
       sum(i.price)                      AS revenue
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY 1
ORDER BY day
LIMIT 5;

\echo '=== 2. The running total: every day keeps its row, and gets the sum so far ==='
-- The window runs over ALL days; the outer query then shows only the week of Black Friday
-- (24 November 2017), to keep the screen short. library.sql keeps the query for all days.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT day,
           revenue,
           -- ORDER BY day: add up in the order of the days.
           -- ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW: from the first row to this row.
           sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
    FROM daily
)
SELECT * FROM running
WHERE day BETWEEN '2017-11-21' AND '2017-11-26'
ORDER BY day;

\echo '--- the check: the last running total against the plain total of all items ---'
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT day,
           sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
    FROM daily
)
SELECT (SELECT running_total FROM running ORDER BY day DESC LIMIT 1) AS last_running_total,
       (SELECT sum(price) FROM order_items)                         AS all_items;

\echo '=== 3. Year to date: the running total starts again every 1 January ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
ytd AS (
    SELECT day,
           revenue,
           -- PARTITION BY the year: a new window for every year, so the sum starts from 0.
           sum(revenue) OVER (PARTITION BY extract(year FROM day) ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS year_to_date
    FROM daily
)
-- The window ran on ALL days first; only now do we choose which rows to show. (WHERE runs
-- before window functions: a WHERE inside the step above would cut the history short.)
SELECT * FROM ytd
WHERE day IN ('2017-12-30', '2017-12-31', '2018-01-01', '2018-01-02')
ORDER BY day;

\echo '=== 4. On which day had the shop made half of all its revenue? ==='
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT day,
           sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
           -- An empty OVER (): the window is every row, so this is the grand total, on every row.
           sum(revenue) OVER () AS grand_total
    FROM daily
)
SELECT day, running_total, grand_total, round(100 * running_total / grand_total, 2) AS percent
FROM running
WHERE running_total >= grand_total / 2
ORDER BY day
LIMIT 1;

\echo '=== 5. The same running total three ways: how many days, and the last value ==='
-- Each query computes the running total of all 616 days and returns only two numbers: the
-- number of rows and the biggest running total (the last one). All three must say
-- 616 and 13591643.70. time_running_totals.py times the same three ways.

-- 5a. With a window function: one pass over the days in order.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT day,
           sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
    FROM daily
)
SELECT 'window function' AS way, count(*) AS days, max(running_total) AS last_total FROM running;

-- 5b. With a correlated subquery: for each day d, add up the revenue of every day up to d.
-- The inner query runs once per day: 616 runs, each reading the daily rows again.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT d.day,
           (SELECT sum(e.revenue) FROM daily AS e WHERE e.day <= d.day) AS running_total
    FROM daily AS d
)
SELECT 'correlated subquery' AS way, count(*) AS days, max(running_total) AS last_total
FROM running;

-- 5c. With a self-join: pair every day with itself and every earlier day, then add up per
-- day. 616 days make 616 * 617 / 2 = 190,036 pairs: the work grows with the square of the
-- number of rows.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
running AS (
    SELECT d.day, sum(e.revenue) AS running_total
    FROM daily AS d
    JOIN daily AS e ON e.day <= d.day
    GROUP BY d.day
)
SELECT 'self-join' AS way, count(*) AS days, max(running_total) AS last_total FROM running;
