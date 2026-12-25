-- library.sql: verified questions and answers about running totals, moving averages and shares.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/039-window-functions-running-totals/library.sql
--
-- It only reads: nothing in the database changes. Some answers have hundreds of rows: the
-- file is meant to be read and reused more than to be watched.
--
-- What this file is: a part of the library of questions and SQL that the phase 'Questions in
-- SQL' builds. Every entry has three parts:
--   -- question: the question in plain English, as a manager would ask it
--   -- query: a short name for the entry
--   the SQL that answers it, ending with a semicolon
-- Every answer was checked: tests/test_running_totals.py runs each query against the shop's
-- database and compares numbers that the page of 'Window functions: running totals' shows.
-- Later, in the phase on text-to-SQL, the assistant is tested on such questions: its SQL
-- passes when it returns the same result as the SQL saved here.
--
-- What "revenue" means everywhere below: the sum of the item prices (order_items.price) of
-- the orders placed that day or month, without delivery costs; every order status counts.
-- All days together make 13,591,643.70.
--
-- Words used below:
--   window function   a calculation over a group of rows that keeps every row: OVER (...)
--   frame             the rows a window function looks at for the current row. Every frame
--                     here is written out, so no answer depends on the default frame.
--   ROWS / RANGE      a frame counted in rows / in values of the ORDER BY column (here days)
--   PARTITION BY      splits the rows into groups; each group gets its own window
--   WINDOW w AS (...) gives a window a name, so several columns can share it

-- question: What was the shop's revenue on each day, and the running total since its first day?
-- query: library_running_total
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day,
       revenue,
       sum(revenue) OVER (ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM daily
ORDER BY day;

-- question: How much revenue had the shop made since 1 January, on each day of each year?
-- query: library_year_to_date
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day,
       revenue,
       sum(revenue) OVER (PARTITION BY extract(year FROM day) ORDER BY day
                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS year_to_date
FROM daily
ORDER BY day;

-- question: What is the seven-day moving average of daily revenue, for every day with sales?
-- query: library_moving_average
-- The last 7 CALENDAR days (RANGE), divided by 7: a day without sales counts as zero. The
-- first days of the data have fewer than 7 days of history; full_week marks them false.
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day,
       revenue,
       round(sum(revenue) OVER last_7_days / 7, 2) AS avg_7_days,
       day - 6 >= min(day) OVER ()                 AS full_week
FROM daily
WINDOW last_7_days AS (ORDER BY day RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW)
ORDER BY day;

-- question: On which day did the shop's running total of revenue pass half of all its revenue?
-- query: library_half_of_revenue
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
           sum(revenue) OVER () AS grand_total
    FROM daily
)
SELECT day, running_total, grand_total
FROM running
WHERE running_total >= grand_total / 2
ORDER BY day
LIMIT 1;

-- question: What share of all revenue comes from customers in each state, and what share do the biggest states make together?
-- query: library_state_shares
SELECT c.customer_state AS state,
       sum(i.price) AS revenue,
       round(100 * sum(i.price) / sum(sum(i.price)) OVER (), 2) AS percent,
       round(100 * sum(sum(i.price)) OVER (ORDER BY sum(i.price) DESC, c.customer_state
                                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
             / sum(sum(i.price)) OVER (), 2) AS cumulative_percent
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
GROUP BY c.customer_state
ORDER BY revenue DESC, state;

-- question: How many states, taking the biggest first, are needed to make 80% of the revenue?
-- query: library_states_for_80_percent
WITH state_revenue AS (
    SELECT c.customer_state AS state, sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_state
),
running AS (
    SELECT 100 * coalesce(sum(revenue) OVER (ORDER BY revenue DESC, state
                                             ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0)
               / sum(revenue) OVER () AS percent_before_this_state
    FROM state_revenue
)
SELECT count(*) AS states_needed
FROM running
WHERE percent_before_this_state < 80;

-- question: What share of each month's revenue did the category health_beauty make?
-- query: library_category_share_of_month
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           coalesce(t.product_category_name_english, p.product_category_name, 'unknown')
               AS category,
           sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
),
shares AS (
    SELECT month,
           category,
           revenue,
           round(100 * revenue / sum(revenue) OVER (PARTITION BY month), 2) AS percent_of_month
    FROM monthly
)
SELECT month, revenue, percent_of_month
FROM shares
WHERE category = 'health_beauty'
ORDER BY month;

-- question: What was the revenue on the first and on the last day with sales of each month?
-- query: library_first_and_last_day
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
-- The frame is the whole month (UNBOUNDED PRECEDING to UNBOUNDED FOLLOWING): with the
-- default frame, last_value would return the current day instead of the month's last day.
-- Every day of a month gets the same two values; DISTINCT keeps one row per month.
SELECT DISTINCT
       date_trunc('month', day)::date AS month,
       first_value(day) OVER whole_month     AS first_day,
       first_value(revenue) OVER whole_month AS first_day_revenue,
       last_value(day) OVER whole_month      AS last_day,
       last_value(revenue) OVER whole_month  AS last_day_revenue
FROM daily
WINDOW whole_month AS (PARTITION BY date_trunc('month', day) ORDER BY day
                       ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
ORDER BY month;
