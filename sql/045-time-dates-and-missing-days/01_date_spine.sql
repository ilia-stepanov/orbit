-- 01_date_spine.sql: daily numbers that show 0 on a day with nothing, instead of skipping it.
--
-- How to run it, from the project folder (~/orbit). Parts 3 to 5 read the table events, which
-- exists only after `uv run python -m orbit.data.visits` ('Product metrics: active users,
-- retention, churn'):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/045-time-dates-and-missing-days/01_date_spine.sql
--
-- The file only reads: nothing in the database changes. It takes about ten seconds.
--
-- What this file does:
--   1. Counts the real orders of every day of the whole Olist period, once with GROUP BY only
--      (days without orders are missing) and once on a date spine (they show 0).
--   2. Builds a grid of every day of July 2018 and every customer state (a spine crossed
--      with the list of states), so that a state with no order on a day gets a 0 too.
--   3. Counts the events of every day of 12 to 20 May 2018: 16 May, a day of the tracking
--      outage, appears with 0.
--   4. Shows what the missing day does to an average: divided by the rows, or by the days.
--   5. Shows what the missing day does to LAG (the value of the row before).
--
-- Words used below:
--   date spine       a complete list of days, one row per day, made without looking at the
--                    data; the data is then LEFT JOINed to it. Like the empty rows of a diary:
--                    the page for Sunday is there even if nothing happened on Sunday.
--   generate_series(start, stop, step)   PostgreSQL's function that returns one row per
--                    value from start to stop, both included; here one row per day.
--                    We give the ends as timestamp (without time zone): with two dates
--                    PostgreSQL would pick timestamptz, and the session's time zone could
--                    then move a day ('Review: SQL basics').
--   LEFT JOIN        keeps every row of the left table (the spine), with NULL where the right
--                    table (the counts) has no row for that day ('Joins and their traps')
--   COALESCE(x, 0)   the first value that is not NULL: turns a missing count into 0
--   CROSS JOIN       every row of one table with every row of the other: days x states
--   shop day         the date on the shop's clock, Brasilia time. Olist's order times are
--                    already on that clock (they have no time zone), so ::date is enough.
--                    event_time is stored in UTC, so events need
--                    (event_time AT TIME ZONE 'America/Sao_Paulo')::date.
--   LAG(x)           the value of x in the row before, in the order of OVER (...); it counts
--                    rows, not days ('Window functions: comparing rows in time')
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. Orders per day: GROUP BY alone, then on a date spine ==='
-- GROUP BY alone: one row per day that HAS orders. Count the rows.
SELECT count(*) AS days_with_a_row,
       min(day) AS first_day,
       max(day) AS last_day
FROM (SELECT order_purchase_timestamp::date AS day FROM orders GROUP BY 1) AS days;

-- question: How many orders were placed on each day of the Olist data, including the days
--   that had none?
-- Step 1 counts per day (only the days with orders have a row); step 2 makes every day from
-- the first to the last; step 3 puts the counts on the spine and writes 0 where none came.
WITH daily AS (
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders
    GROUP BY 1
),
spine AS (
    SELECT g.d::date AS day
    FROM generate_series((SELECT min(day) FROM daily)::timestamp,
                         (SELECT max(day) FROM daily)::timestamp,
                         interval '1 day') AS g(d)
),
on_the_spine AS (
    SELECT s.day, COALESCE(d.orders, 0) AS orders
    FROM spine AS s
    LEFT JOIN daily AS d ON d.day = s.day
)
SELECT count(*)                         AS calendar_days,
       count(*) FILTER (WHERE orders > 0) AS days_with_orders,
       count(*) FILTER (WHERE orders = 0) AS days_without_orders,
       sum(orders)                      AS orders
FROM on_the_spine;

-- The same spine, shown for two weeks of October 2016, when the shop had just opened.
WITH daily AS (
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders
    GROUP BY 1
)
SELECT g.d::date AS day, COALESCE(d.orders, 0) AS orders
FROM generate_series(timestamp '2016-10-01', timestamp '2016-10-14', interval '1 day') AS g(d)
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY 1;

\echo '=== 2. A grid: every day of July 2018 times every customer state ==='
-- GROUP BY day and state gives a row only where a state had an order on that day. The grid
-- has 31 days x 27 states = 837 cells, and every empty cell becomes 0.
WITH spine AS (
    SELECT g.d::date AS day
    FROM generate_series(timestamp '2018-07-01', timestamp '2018-07-31', interval '1 day') AS g(d)
),
states AS (
    SELECT DISTINCT customer_state AS state FROM customers
),
daily AS (
    SELECT o.order_purchase_timestamp::date AS day, c.customer_state AS state, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp >= '2018-07-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1, 2
)
SELECT (SELECT count(*) FROM daily)             AS rows_of_group_by,
       count(*)                                 AS cells_of_the_grid,
       count(*) FILTER (WHERE d.orders IS NULL) AS cells_with_0
FROM spine AS s
CROSS JOIN states AS st
LEFT JOIN daily AS d ON d.day = s.day AND d.state = st.state;

-- One small state on its own: Roraima (RR), January to July 2018.
-- question: How many orders came from Roraima (RR) on each day from January to July 2018,
--   including the days without any?
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE c.customer_state = 'RR'
    GROUP BY 1
),
on_the_spine AS (
    SELECT g.d::date AS day, COALESCE(d.orders, 0) AS orders
    FROM generate_series(timestamp '2018-01-01', timestamp '2018-07-31', interval '1 day') AS g(d)
    LEFT JOIN daily AS d ON d.day = g.d::date
)
SELECT count(*) AS days, count(*) FILTER (WHERE orders = 0) AS days_with_0, sum(orders) AS orders
FROM on_the_spine;

\echo '=== 3. Events per shop day, 12 to 20 May 2018: the outage day shows 0 ==='
-- The spine of the events comes from the business window (1 April to 31 July 2018), NOT
-- from min() and max() of the data: if the last day had been an outage day, min/max would
-- have cut it off without a word.
WITH daily AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day,
           count(*)                   AS events,
           count(DISTINCT visitor_id) AS visitors
    FROM events
    WHERE event_time >= timestamptz '2018-05-12 00:00-03'
      AND event_time <  timestamptz '2018-05-21 00:00-03'
    GROUP BY 1
)
SELECT g.d::date AS day,
       to_char(g.d, 'Dy') AS weekday,
       COALESCE(d.events, 0)   AS events,
       COALESCE(d.visitors, 0) AS visitors,
       d.day IS NULL           AS no_data
FROM generate_series(timestamp '2018-05-12', timestamp '2018-05-20', interval '1 day') AS g(d)
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY 1;

\echo '=== 4. The average events per day: divided by the rows, or by the days ==='
-- avg() over the GROUP BY divides by 119 rows; the window has 122 days.
WITH daily AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day, count(*) AS events
    FROM events
    GROUP BY 1
),
on_the_spine AS (
    SELECT g.d::date AS day, COALESCE(d.events, 0) AS events
    FROM generate_series(timestamp '2018-04-01', timestamp '2018-07-31', interval '1 day') AS g(d)
    LEFT JOIN daily AS d ON d.day = g.d::date
)
SELECT (SELECT count(*) FROM daily)                  AS rows_without_spine,
       (SELECT round(avg(events), 1) FROM daily)     AS average_over_the_rows,
       count(*)                                      AS days_on_the_spine,
       round(avg(events), 1)                         AS average_over_the_days
FROM on_the_spine;

\echo '=== 5. LAG ("the row before") with and without the spine ==='
-- Without the spine, the row before 17 May is 15 May. With it, it is 16 May, with 0.
WITH daily AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day,
           count(DISTINCT visitor_id) AS dau
    FROM events
    WHERE event_time >= timestamptz '2018-05-13 00:00-03'
      AND event_time <  timestamptz '2018-05-19 00:00-03'
    GROUP BY 1
),
without_spine AS (
    SELECT day, lag(dau) OVER (ORDER BY day) AS row_before
    FROM daily
),
with_spine AS (
    SELECT g.d::date AS day, COALESCE(d.dau, 0) AS dau
    FROM generate_series(timestamp '2018-05-13', timestamp '2018-05-18', interval '1 day') AS g(d)
    LEFT JOIN daily AS d ON d.day = g.d::date
)
SELECT w.day,
       w.dau,
       lag(w.dau) OVER (ORDER BY w.day) AS row_before_with_spine,
       n.row_before                     AS row_before_without_spine
FROM with_spine AS w
LEFT JOIN without_spine AS n ON n.day = w.day
ORDER BY w.day;
