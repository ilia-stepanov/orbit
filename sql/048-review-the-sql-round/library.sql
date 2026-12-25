-- library.sql: the question of the mock round of 'Review: the SQL round', with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them. The
-- model solution with its traps and checks is in mock_round.sql, in this folder.
--
-- How to check every query of the library (it runs each one, read-only, and compares the
-- number of rows):
--
--     uv run python -m orbit.data.question_library
--
-- The format of one entry (src/orbit/data/question_library.py reads it):
--     -- name: a_short_name_with_underscores      (unique in the whole library)
--     -- question: the question in plain English  (may go on over the next comment lines)
--     -- rows: the number of rows of the answer, checked by hand once
--     the query, ending with a semicolon
--
-- Words used below: a date spine is a full list of days made with generate_series (one row
-- per value), so that a day without orders still has a row; CROSS JOIN pairs every state with
-- every day; the seven-day moving average of a day is the orders of that day and the six days
-- before it, divided by 7; RANK gives tied rows the same place, so every tied day is kept.

-- name: busiest_week_per_state_2018
-- question: For every customer state, on which day of 1 January to 31 July 2018 was the
--   seven-day moving average of orders highest, and what was it? Every order counts, days
--   without orders count as zero, the seven days may reach back into December 2017, and
--   every tied day is shown.
-- rows: 43
WITH spine AS (
    SELECT g.d::date AS day
    FROM generate_series(timestamp '2017-12-26', timestamp '2018-07-31', interval '1 day') AS g(d)
),
states AS (
    SELECT DISTINCT customer_state AS state FROM customers
),
daily AS (
    SELECT c.customer_state AS state,
           o.order_purchase_timestamp::date AS day,
           count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp >= timestamp '2017-12-26'
      AND o.order_purchase_timestamp <  timestamp '2018-08-01'
    GROUP BY 1, 2
),
grid AS (
    SELECT s.state, sp.day, COALESCE(d.orders, 0) AS orders
    FROM states AS s
    CROSS JOIN spine AS sp
    LEFT JOIN daily AS d ON d.state = s.state AND d.day = sp.day
),
moving AS (
    SELECT state, day,
           sum(orders) OVER (PARTITION BY state ORDER BY day
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
    FROM grid
),
ranked AS (
    SELECT state, day, avg7,
           rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
    FROM moving
    WHERE day >= date '2018-01-01'
)
SELECT state, day, round(avg7, 2) AS avg_orders_7d
FROM ranked
WHERE place = 1
ORDER BY state, day;
