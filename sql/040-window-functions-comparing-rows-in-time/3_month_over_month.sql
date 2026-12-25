-- 3_month_over_month.sql: each month against the month before, and which months are complete.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/040-window-functions-comparing-rows-in-time/3_month_over_month.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Month-over-month revenue growth with LAG, for every month of the data. It also prints
--      which month LAG took as "the month before", and how many days of each month had sales.
--   2. Shows the two traps on the result: November 2016 has no row at all, so LAG compares
--      December 2016 with October; and months that are cut (the first and the last ones) give
--      growth numbers that mean nothing. The last days of August 2018 show why August is cut.
--   3. The same report for the complete months only (every day of the month had sales).
--   4. The average growth per month over the complete months, in two ways: the plain average
--      of the monthly percents, and the compound rate, the steady rate that turns the first
--      month into the last one. They differ, and the compound rate is the right one.
--
-- Words used below:
--   date_trunc('month', t)  the timestamp t cut back to the first moment of its month:
--                           2017-11-24 15:00 becomes 2017-11-01 00:00
--   LAG(x)                  the value of x in the row before, in the order of OVER (...)
--   month-over-month        this month's number compared with the month before (MoM)
--   growth rate             (new - old) / old; times 100 it is a percent
--   complete month          here: a month in which every day had at least one sale
--   interval '1 month'      a length of time; month - interval '1 month' is the month before
--   extract(day FROM d)     the day number of a date; of the last day of a month, its length
--   power(a, b)             a to the power b; power(x, 1.0 / 17) is the 17th root of x
--   FIRST_VALUE / LAST_VALUE are not used here: 'Window functions: running totals' teaches them;
--                           the first and the last month are picked with min() and max()

\echo '=== 1 and 2. Month over month, every month of the data ==='
-- question: What was the month-over-month growth of revenue, for every month of the data?
-- query: month_over_month
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           count(DISTINCT o.order_id)                            AS orders,
           sum(i.price)                                          AS revenue,
           count(DISTINCT o.order_purchase_timestamp::date)      AS days_with_sales
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT month,
       orders,
       revenue,
       days_with_sales,
       lag(month)   OVER w                                              AS month_before,
       lag(revenue) OVER w                                              AS revenue_before,
       round(100 * (revenue - lag(revenue) OVER w)
                 / NULLIF(lag(revenue) OVER w, 0), 1)                   AS mom_pct
FROM monthly
WINDOW w AS (ORDER BY month)
ORDER BY month;

\echo '=== 2b. The last days of the data: August 2018 fades out ==='
-- question: What was the daily revenue in the last days of August 2018?
SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
WHERE o.order_purchase_timestamp >= '2018-08-20'
GROUP BY 1
ORDER BY 1;

\echo '=== 3. Month over month, complete months only, with a check that the month before is the real one ==='
-- question: What was the month-over-month growth of revenue in the complete months, from February 2017 to July 2018?
-- query: month_over_month_complete
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           sum(i.price)                                          AS revenue,
           count(DISTINCT o.order_purchase_timestamp::date)      AS days_with_sales
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
complete AS (
    -- Keep a month only if every one of its days had sales. The length of a month is the day
    -- number of its last day: (first day + 1 month - 1 day).
    SELECT month, revenue
    FROM monthly
    WHERE days_with_sales = extract(day FROM month + interval '1 month' - interval '1 day')
)
SELECT month,
       revenue,
       -- Use the row before only if it really is the month before; otherwise say "unknown".
       CASE WHEN lag(month) OVER w = month - interval '1 month'
            THEN round(100 * (revenue - lag(revenue) OVER w) / lag(revenue) OVER w, 1)
       END AS mom_pct
FROM complete
WINDOW w AS (ORDER BY month)
ORDER BY month;

\echo '=== 4. Average growth per month, February 2017 to July 2018: plain average against compound rate ==='
-- question: By how much did revenue grow per month on average, from February 2017 to July 2018?
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2017-02-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1
),
growth AS (
    SELECT month, revenue,
           (revenue - lag(revenue) OVER (ORDER BY month)) / lag(revenue) OVER (ORDER BY month) AS rate
    FROM monthly
),
ends AS (
    -- The revenue of the first and of the last month, and how many steps lie between them.
    SELECT (SELECT revenue FROM monthly WHERE month = (SELECT min(month) FROM monthly)) AS first_revenue,
           (SELECT revenue FROM monthly WHERE month = (SELECT max(month) FROM monthly)) AS last_revenue,
           count(*) - 1                                                                AS steps
    FROM monthly
)
SELECT (SELECT round(100 * avg(rate), 1) FROM growth)                       AS plain_average_pct,
       round(100 * (power(last_revenue / first_revenue, 1.0 / steps) - 1), 1) AS compound_pct,
       steps,
       round(last_revenue / first_revenue, 2)                                AS times_bigger
FROM ends;
