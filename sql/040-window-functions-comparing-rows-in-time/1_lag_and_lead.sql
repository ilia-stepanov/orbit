-- 1_lag_and_lead.sql: LAG and LEAD on one week of the shop's revenue.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/040-window-functions-comparing-rows-in-time/1_lag_and_lead.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Shows the revenue of each day of one week (Monday 5 to Sunday 11 March 2018).
--   2. Puts next to each day the revenue of the row before (LAG), of the row after (LEAD),
--      of two rows before (LAG with an offset of 2), and LAG with a default value.
--   3. Shows that LAG follows ORDER BY inside OVER (...), not the order of the output.
--
-- Words used below:
--   revenue         here: the sum of the prices of the items sold (order_items.price), counted
--                   on the day the order was placed. Delivery costs are not included.
--   window function a calculation that looks at other rows of the answer and still keeps every
--                   row, written function(...) OVER (...). 'Window functions: ranking' teaches
--                   OVER and PARTITION BY.
--   LAG(x)          the value of x in the row BEFORE the current one, in the order of OVER (...)
--   LEAD(x)         the value of x in the row AFTER the current one
--   LAG(x, 2)       two rows before; the second number is the offset (how many rows back)
--   LAG(x, 1, 0)    the third value is the default: what LAG gives when there is no such row,
--                   instead of NULL (the database's mark for "no value here")
--   ::date          turns a timestamp (a date and a time) into the date alone
--   WINDOW w AS     gives a window a name, so that several functions can share it

-- question: What was the revenue of each day from 5 to 11 March 2018, next to the day before and the day after?
-- query: one_week
WITH daily AS (
    -- One row per day: the sum of the item prices of the orders placed that day.
    SELECT o.order_purchase_timestamp::date AS day,
           sum(i.price)                     AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2018-03-05'
      AND o.order_purchase_timestamp <  '2018-03-12'
    GROUP BY 1
)
SELECT day,
       to_char(day, 'Dy')          AS weekday,        -- Mon, Tue, ...
       revenue,
       lag(revenue)       OVER w   AS day_before,     -- NULL on the first row: no row before
       lead(revenue)      OVER w   AS day_after,      -- NULL on the last row: no row after
       lag(revenue, 2)    OVER w   AS two_days_before,
       lag(revenue, 1, 0) OVER w   AS day_before_or_0 -- 0 instead of NULL on the first row
FROM daily
WINDOW w AS (ORDER BY day)
ORDER BY day;

-- The same week, printed from the newest day down. The output order changed, but LAG still
-- looks at the day before in time, because OVER (ORDER BY day) decides what "before" means.
SELECT day, revenue, lag(revenue) OVER (ORDER BY day) AS day_before
FROM (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2018-03-05'
      AND o.order_purchase_timestamp <  '2018-03-12'
    GROUP BY 1
) AS daily
ORDER BY day DESC;
