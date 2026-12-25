-- revenue_trend.sql: the view daily_revenue_trend, the shop's revenue chart as one saved query.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/039-window-functions-running-totals/revenue_trend.sql
--
--     -i                  pass the file from this computer into psql inside the container
--     -v ON_ERROR_STOP=1  stop at the first error instead of going on
--     -1                  run the whole file as ONE transaction: all of it, or nothing
--
-- What this file does:
--   1. It deletes an older copy of the view, if there is one, so the file can run again.
--   2. It creates the view daily_revenue_trend: one row for every day that had a sale, with
--      the day's orders and revenue, the running total since the first day, the total since
--      1 January of that year, the revenue of the last seven calendar days and their daily
--      average, and a flag that says whether those seven days lie inside the data.
--
-- Words used below:
--   view              a saved query with a name; it stores no rows, and every read runs the
--                     query again on the current data ('CTEs, subqueries and views')
--   revenue           the sum of the item prices (order_items.price) of the orders placed that
--                     day, without delivery costs; every order status counts, as in the other
--                     revenue numbers of the course, so the days add up to 13,591,643.70
--   window function   a calculation over a group of rows that keeps every row, written with
--                     OVER (...) ('Window functions: ranking')
--   running total     the sum of everything from the first row up to this row
--   window frame      the rows a window function looks at for the current row
--   ROWS / RANGE      a frame counted in rows / a frame counted in values of the ORDER BY
--                     column, here in days
--   WINDOW w AS (...) gives a window a name, so several columns can use it without repeating
--
-- Why RANGE and not ROWS for the seven days: a day with no sale has no row. "The 6 rows
-- before" can then reach weeks back (on 23 December 2016 it reaches 5 October), while
-- "6 days before" (RANGE ... INTERVAL '6 days' PRECEDING) always means the last 7 dates on
-- the calendar. A missing day is a day with zero revenue, so the average divides by 7, not by
-- the number of rows that happened to be there.
--
-- Reloading the shop with `uv run python -m orbit.data.shop_db` deletes this view
-- (DROP TABLE ... CASCADE): run this file again afterwards. To delete it:
--     DROP VIEW daily_revenue_trend;

DROP VIEW IF EXISTS daily_revenue_trend;

CREATE VIEW daily_revenue_trend AS
WITH daily AS (
    -- Step 1: one row per day. An order counts on the day it was placed (purchased).
    SELECT o.order_purchase_timestamp::date AS day,
           count(DISTINCT o.order_id)        AS orders,  -- DISTINCT: an order has many items
           sum(i.price)                      AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
-- Step 2: window functions add the running numbers. Every frame is written out in full, so
-- nobody has to remember what the default frame would be.
SELECT day,
       orders,
       revenue,
       -- From the first day to today. ROWS: one row per day, so no ties to worry about.
       sum(revenue) OVER (ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total,
       -- The same, but starting again every 1 January: PARTITION BY splits the rows by year.
       sum(revenue) OVER (PARTITION BY extract(year FROM day) ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS year_to_date,
       -- The last seven calendar days, today included.
       sum(revenue) OVER last_7_days                                        AS revenue_7_days,
       round(sum(revenue) OVER last_7_days / 7, 2)                          AS avg_7_days,
       -- How many of those seven days had a sale (7 almost always; fewer at the gaps).
       count(*) OVER last_7_days                                            AS days_with_sales_7,
       -- False for the first six days of the data: their seven days start before the data
       -- does, so their average is too low. A chart should leave them out or mark them.
       day - 6 >= min(day) OVER ()                                          AS full_week
FROM daily
WINDOW last_7_days AS (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW);

COMMENT ON VIEW daily_revenue_trend IS
    'One row per day with sales: revenue (item prices), running total, year to date, '
    'and the 7-calendar-day sum and average. Iteration 039, Window functions: running totals.';
