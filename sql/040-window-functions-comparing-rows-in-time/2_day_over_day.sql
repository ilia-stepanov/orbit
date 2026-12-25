-- 2_day_over_day.sql: each day against the day before, and against the same day last week.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/040-window-functions-comparing-rows-in-time/2_day_over_day.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Day-over-day growth around Black Friday 2017 (24 November), and against the same day
--      of the week before. The comparison is computed on ALL days first, and the dates are
--      chosen afterwards, in an outer query: so the first day shown still has its day before.
--   2. Counts how many Saturdays were lower than the Friday before: a drop that is only the
--      calendar, not bad news. Then the average revenue of each weekday.
--   3. Counts the rows where "the row before" is NOT yesterday, because a day had no sale.
--      LAG counts rows, not days. It shows the safe version: compare with day - 1 and day - 7
--      by a join on the date.
--
-- Words used below:
--   LAG(x, n)          the value of x n rows before the current row, in the order of OVER (...)
--   day-over-day       today's number compared with yesterday's (DoD)
--   week-over-week     today's number compared with the same weekday a week before (WoW)
--   growth rate        (new - old) / old: how much the number changed, as a share of the old
--                      one. Times 100, it is a percent: from 200 to 250 is (250-200)/200 = 25%.
--   NULLIF(a, 0)       NULL when a is 0, so that a division by it gives NULL instead of an error
--   date - 1           the day before that date
--   FILTER (WHERE ...) count only the rows that pass the test

\echo '=== 1. Black Friday 2017: day over day, and against the same day last week ==='
-- question: How did daily revenue change day over day, and week over week, around Black Friday 2017?
-- query: black_friday
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
compared AS (
    -- LAG on the whole history, BEFORE choosing dates: WHERE runs before window functions,
    -- so a WHERE here would remove the day before the first day shown.
    SELECT day, revenue,
           lag(revenue)    OVER (ORDER BY day) AS day_before,
           lag(revenue, 7) OVER (ORDER BY day) AS week_before
    FROM daily
)
SELECT day,
       to_char(day, 'Dy') AS weekday,
       revenue,
       day_before,
       round(100 * (revenue - day_before) / NULLIF(day_before, 0), 1)   AS dod_pct,
       week_before,
       round(100 * (revenue - week_before) / NULLIF(week_before, 0), 1) AS wow_pct
FROM compared
WHERE day BETWEEN '2017-11-20' AND '2017-11-28'
ORDER BY day;

\echo '=== 2. Saturdays against the Friday before (February 2017 to July 2018) ==='
-- question: How often is Saturday's revenue lower than Friday's?
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
compared AS (
    SELECT day, revenue, lag(revenue) OVER (ORDER BY day) AS day_before FROM daily
)
SELECT count(*)                                    AS saturdays,
       count(*) FILTER (WHERE revenue < day_before) AS lower_than_friday
FROM compared
WHERE to_char(day, 'Dy') = 'Sat'
  AND day BETWEEN '2017-02-01' AND '2018-07-31';

\echo '=== 2b. The average revenue of each weekday (February 2017 to July 2018) ==='
-- question: What is the average daily revenue of each day of the week?
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2017-02-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1
)
SELECT to_char(day, 'ID Dy') AS weekday,     -- ID: 1 for Monday ... 7 for Sunday, to sort
       round(avg(revenue)) AS average_revenue,
       count(*)            AS days
FROM daily
GROUP BY 1
ORDER BY 1;

\echo '=== 3. Is the row before really yesterday? ==='
-- question: On how many days does "the row before" not mean "yesterday", because a day had no sales?
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
compared AS (
    SELECT day,
           lag(day)    OVER (ORDER BY day) AS row_before,
           lag(day, 7) OVER (ORDER BY day) AS seven_rows_before
    FROM daily
)
SELECT count(*)                                              AS days_with_sales,
       count(*) FILTER (WHERE row_before <> day - 1)         AS row_before_is_not_yesterday,
       count(*) FILTER (WHERE seven_rows_before <> day - 7)  AS seven_rows_back_is_not_a_week
FROM compared;

-- The rows where LAG jumps over missing days: all of them in 2016 and at the end of 2018,
-- where the data is thin.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day, row_before, day - row_before AS days_apart
FROM (SELECT day, lag(day) OVER (ORDER BY day) AS row_before FROM daily) AS d
WHERE row_before <> day - 1
ORDER BY day;

\echo '=== 4. The safe version: find last week by the calendar, and where LAG(x, 7) was wrong ==='
-- question: What was each day's revenue against the same weekday one week before, by the calendar?
-- query: same_day_last_week
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
both_ways AS (
    SELECT t.day,
           t.revenue,
           lag(t.day, 7)     OVER (ORDER BY t.day) AS seven_rows_back,  -- what LAG thinks
           lag(t.revenue, 7) OVER (ORDER BY t.day) AS lag_7_revenue,
           w.revenue                               AS same_day_last_week -- by the calendar
    FROM daily AS t
    LEFT JOIN daily AS w ON w.day = t.day - 7   -- the date itself, not "7 rows back"
)
-- Only the days where the two answers are about different days.
SELECT day, revenue, seven_rows_back, lag_7_revenue, same_day_last_week
FROM both_ways
WHERE seven_rows_back <> day - 7
ORDER BY day;
