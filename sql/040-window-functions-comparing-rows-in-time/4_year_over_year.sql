-- 4_year_over_year.sql: each month against the same month a year before.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/040-window-functions-comparing-rows-in-time/4_year_over_year.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. The quick way, LAG(revenue, 12): "twelve rows back". It prints which month that really
--      is. Because November 2016 has no row, twelve rows back is the wrong month for some rows.
--   2. The safe way: join each month to the row whose month is exactly one year earlier.
--   3. Year-over-year growth for the months where both years are complete
--      (February to July), and for those six months together.
--
-- Words used below:
--   year-over-year     a number compared with the same period one year before (YoY). It
--                      removes the season: November (Black Friday) is compared with November.
--   LAG(x, 12)         the value of x twelve rows before the current row
--   interval '1 year'  a length of time; month - interval '1 year' is the same month a year ago
--   LEFT JOIN          keeps every row of the left table, with NULLs where nothing matches
--   self-join          a table joined to itself, here: each month to the month a year before
--   extract(month ...) the month number, 1 to 12

\echo '=== 1. LAG(revenue, 12): twelve rows back is not always twelve months back ==='
-- question: For which months does "twelve rows back" not mean "the same month last year"?
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
-- LAG first, on every month; the WHERE comes in the outer query. (A WHERE next to the LAG
-- would run BEFORE it and remove the rows LAG needs: every answer would be NULL.)
SELECT * FROM (
    SELECT month,
           lag(month, 12)   OVER (ORDER BY month) AS twelve_rows_back,
           lag(revenue, 12) OVER (ORDER BY month) AS revenue_12_rows_back,
           (month - interval '1 year')::date      AS same_month_last_year
    FROM monthly
) AS lagged
WHERE month BETWEEN '2017-09-01' AND '2018-01-01'
ORDER BY month;

\echo '=== 2 and 3. The safe way: join on the month one year earlier ==='
-- question: What was the year-over-year growth of revenue for each month of 2018?
-- query: year_over_year
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT m.month,
       m.revenue,
       y.revenue                                                    AS revenue_year_before,
       round(100 * (m.revenue - y.revenue) / NULLIF(y.revenue, 0), 1) AS yoy_pct
FROM monthly AS m
LEFT JOIN monthly AS y ON y.month = m.month - interval '1 year'
WHERE m.month >= '2018-01-01' AND m.month < '2018-09-01'
ORDER BY m.month;

\echo '=== 3. February to July (complete in both years), together ==='
-- question: How much more revenue did February to July 2018 bring than February to July 2017?
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT sum(revenue) FILTER (WHERE extract(year FROM month) = 2017) AS feb_jul_2017,
       sum(revenue) FILTER (WHERE extract(year FROM month) = 2018) AS feb_jul_2018,
       round(100 * (sum(revenue) FILTER (WHERE extract(year FROM month) = 2018)
                  / sum(revenue) FILTER (WHERE extract(year FROM month) = 2017) - 1), 1) AS yoy_pct
FROM monthly
WHERE extract(month FROM month) BETWEEN 2 AND 7
  AND extract(year FROM month) IN (2017, 2018);
