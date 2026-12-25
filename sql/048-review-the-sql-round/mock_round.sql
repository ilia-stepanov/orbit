-- mock_round.sql: the model solution of the mock round of 'Review: the SQL round', with the
-- traps next to it, so you can see the right answer and the wrong ones side by side.
--
-- Open this file only AFTER your own fifteen minutes: it holds the answer.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/048-review-the-sql-round/mock_round.sql
-- It only reads: the helper tables it makes are TEMPORARY (only this connection sees them, and
-- they vanish when psql ends), so nothing in the database changes. It takes about 2 seconds.
--
-- The task of the round:
--     For every customer state, the busiest week of 2018 so far: the day on which the
--     seven-day moving average of orders was highest, with that average. Days without
--     orders count as zero.
--
-- The interviewer's answers that this file follows: every order counts, whatever its status;
-- the day is the purchase day, order_purchase_timestamp, as stored (the shop's clock); the
-- state is the customer's; the period is 1 January to 31 July 2018 (August is still filling up
-- in the data), and the seven days of a day may reach back into December 2017; the week is the
-- day and the six days before it; when several days tie, show them all.
--
-- What this file does:
--     1. The model solution: a date spine for every state (a CROSS JOIN of the 27 states with
--        the days), the orders put on it with a LEFT JOIN, a seven-day moving average over the
--        spine, then the top day of every state with RANK. 43 rows for 27 states.
--     2. The checks: the spine has 27 x 218 = 5,886 cells; the orders on it add up to the
--        47,479 orders of the period; the states that tie, and the tiny ones.
--     3. The traps, each compared with the model solution:
--        A. no spine, a frame of 6 PRECEDING rows, and avg(): 13 states wrong
--        B. no spine, the same rows, and sum() / 7: 13 states wrong
--        C. no spine, a frame of 6 days (RANGE), and sum() / 7: every value right, but 5 tied
--           days lost, the days on which a state had no order and so no row
--        D. the 2018 filter before the moving average: no change today, and why
--        E. ROW_NUMBER without a tie-breaker: 27 rows, the tied days lost
--        F. the ranking written in WHERE: an error
--
-- Words used below:
--     CTE             a named step of a query: WITH name AS (...), read like a table
--     date spine      a full list of days made without looking at the data, so that a day
--                     with nothing in it still has a row
--     generate_series PostgreSQL's function that makes one row per value, here one per day
--     CROSS JOIN      every row of one table with every row of the other: states x days
--     COALESCE        gives the first of its values that is not NULL: here 0 for a missing day
--     window function a calculation over other rows that keeps every row: function OVER (...)
--     frame           the rows a window function uses for the current row; ROWS counts rows,
--                     RANGE counts values of the ORDER BY column, here days
--     RANK            places 1, 2, 2, 4: tied rows share a place; ROW_NUMBER gives every row
--                     its own number, so it must break ties somehow
--     EXCEPT          the rows of one query that are not in the other

\pset null 'NULL'

-- =====================================================================================
-- 1. The model solution.
-- =====================================================================================

\echo '=== 1. The busiest week of 2018 in every state ==='

WITH spine AS (
    -- Step 1: one row per day. It starts 6 days before 1 January, so that the week of
    -- 1 January (26 December to 1 January) is a full week of seven days. 218 days.
    SELECT g.d::date AS day
    FROM generate_series(timestamp '2017-12-26', timestamp '2018-07-31', interval '1 day') AS g(d)
),
states AS (
    -- Step 2: the 27 states, from the customers, not from the orders of the period, so that
    -- a state with no order at all would still get its rows.
    SELECT DISTINCT customer_state AS state FROM customers
),
daily AS (
    -- Step 3: one row per (state, day that had orders). The grain of an order is one row of
    -- `orders`, so count(*) counts orders; counting rows of order_items would count items.
    -- The time range is written on the column as stored, so an index on it could be used.
    SELECT c.customer_state AS state,
           o.order_purchase_timestamp::date AS day,
           count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id   -- one customer per order
    WHERE o.order_purchase_timestamp >= timestamp '2017-12-26'
      AND o.order_purchase_timestamp <  timestamp '2018-08-01'   -- half-open: all of 31 July
    GROUP BY 1, 2
),
grid AS (
    -- Step 4: every state on every day, with 0 where nothing was ordered. 5,886 rows.
    SELECT s.state, sp.day, COALESCE(d.orders, 0) AS orders
    FROM states AS s
    CROSS JOIN spine AS sp
    LEFT JOIN daily AS d ON d.state = s.state AND d.day = sp.day
),
moving AS (
    -- Step 5: the seven-day moving average. On the spine every day has exactly one row, so
    -- "this row and the 6 rows before" is exactly "this day and the 6 days before", and
    -- dividing by 7 is right. 7.0, not 7: a whole number divided by 7 would cut the decimals.
    SELECT state, day,
           sum(orders) OVER (PARTITION BY state ORDER BY day
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
    FROM grid
),
ranked AS (
    -- Step 6: keep the days of the period, then rank them. The WHERE here runs after the
    -- moving average of step 5 (another step), so the days of late December still fed the
    -- first week of January; it runs before the RANK of this step, so only 2018 is ranked.
    -- RANK, because the interviewer wants every tied day.
    SELECT state, day, avg7,
           rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
    FROM moving
    WHERE day >= date '2018-01-01'
)
SELECT state, day, to_char(day, 'Dy') AS weekday, round(avg7, 2) AS avg_orders_7d
FROM ranked
WHERE place = 1            -- the place exists now, so WHERE may use it
ORDER BY state, day;

-- =====================================================================================
-- The same steps once more, kept in temporary tables, for the checks and the traps below.
-- =====================================================================================

CREATE TEMP TABLE daily AS
    SELECT c.customer_state AS state,
           o.order_purchase_timestamp::date AS day,
           count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp >= timestamp '2017-12-26'
      AND o.order_purchase_timestamp <  timestamp '2018-08-01'
    GROUP BY 1, 2;

CREATE TEMP TABLE grid AS
    SELECT s.state, g.d::date AS day, COALESCE(d.orders, 0) AS orders
    FROM (SELECT DISTINCT customer_state AS state FROM customers) AS s
    CROSS JOIN generate_series(timestamp '2017-12-26', timestamp '2018-07-31', interval '1 day') AS g(d)
    LEFT JOIN daily AS d ON d.state = s.state AND d.day = g.d::date;

-- The model answer, as a table of (state, day, avg7).
CREATE TEMP TABLE good AS
    WITH moving AS (
        SELECT state, day,
               sum(orders) OVER (PARTITION BY state ORDER BY day
                                 ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
        FROM grid
    ),
    ranked AS (
        SELECT *, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
        FROM moving WHERE day >= date '2018-01-01'
    )
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

-- =====================================================================================
-- 2. The checks.
-- =====================================================================================

\echo '=== 2a. Reconcile: the spine and the orders on it ==='
-- 27 states x 218 days = 5,886 cells. The orders of 2018 on the grid must equal the orders
-- placed from 1 January to 31 July 2018, counted straight from the table: 47,479.
SELECT (SELECT count(*) FROM grid)                                        AS grid_cells,
       (SELECT count(*) FROM daily)                                       AS cells_with_orders,
       (SELECT count(*) FROM grid WHERE orders = 0 AND day >= '2018-01-01') AS empty_cells_2018,
       (SELECT sum(orders) FROM grid WHERE day >= '2018-01-01')           AS orders_on_grid_2018,
       (SELECT count(*) FROM orders
        WHERE order_purchase_timestamp >= timestamp '2018-01-01'
          AND order_purchase_timestamp <  timestamp '2018-08-01')         AS orders_in_table_2018;

\echo '=== 2b. The states with the most empty days in 2018 (of 212) ==='
SELECT state, count(*) FILTER (WHERE orders = 0) AS days_without_orders,
       sum(orders) AS orders_2018
FROM grid
WHERE day >= '2018-01-01'
GROUP BY state
ORDER BY days_without_orders DESC, state
LIMIT 5;

\echo '=== 2c. Ties: the states whose busiest week is reached on more than one day ==='
SELECT state, count(*) AS tied_days, round(max(avg7), 2) AS avg_orders_7d
FROM good
GROUP BY state
HAVING count(*) > 1
ORDER BY tied_days DESC, state;

-- =====================================================================================
-- 3. The traps.
-- =====================================================================================

-- A. No spine: the frame counts the rows of `daily`, which has no row for a day without
--    orders, so "6 PRECEDING" can reach back weeks. avg() divides by the rows it found.
CREATE TEMP TABLE trap_a AS
    WITH moving AS (
        SELECT state, day,
               avg(orders) OVER (PARTITION BY state ORDER BY day
                                 ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS avg7
        FROM daily
    ),
    ranked AS (SELECT *, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
               FROM moving WHERE day >= date '2018-01-01')
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

-- B. No spine, the same rows, but sum() / 7.
CREATE TEMP TABLE trap_b AS
    WITH moving AS (
        SELECT state, day,
               sum(orders) OVER (PARTITION BY state ORDER BY day
                                 ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
        FROM daily
    ),
    ranked AS (SELECT *, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
               FROM moving WHERE day >= date '2018-01-01')
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

-- C. No spine, but the frame counts days (RANGE), and sum() / 7. Every value is right; but a
--    day without orders has no row, so it cannot appear in the answer, even when it ties.
CREATE TEMP TABLE trap_c AS
    WITH moving AS (
        SELECT state, day,
               sum(orders) OVER (PARTITION BY state ORDER BY day
                                 RANGE BETWEEN interval '6 days' PRECEDING AND CURRENT ROW) / 7.0 AS avg7
        FROM daily
    ),
    ranked AS (SELECT *, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
               FROM moving WHERE day >= date '2018-01-01')
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

-- D. The 2018 filter in the same step as the moving average: WHERE runs before the window,
--    so the first six days of January get short weeks.
CREATE TEMP TABLE trap_d AS
    WITH moving AS (
        SELECT state, day,
               sum(orders) OVER (PARTITION BY state ORDER BY day
                                 ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
        FROM grid
        WHERE day >= date '2018-01-01'
    ),
    ranked AS (SELECT *, rank() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
               FROM moving)
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

-- E. ROW_NUMBER without a tie-breaker: exactly one day per state, and which of the tied days
--    survives depends on the order in which the rows arrive.
CREATE TEMP TABLE trap_e AS
    WITH moving AS (
        SELECT state, day,
               sum(orders) OVER (PARTITION BY state ORDER BY day
                                 ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
        FROM grid
    ),
    ranked AS (SELECT *, row_number() OVER (PARTITION BY state ORDER BY avg7 DESC) AS place
               FROM moving WHERE day >= date '2018-01-01')
    SELECT state, day, avg7 FROM ranked WHERE place = 1;

\echo '=== 3. Each trap against the model solution ==='
-- rows: the rows of the answer; states_wrong: the states whose answer (days or value) is not
-- the model's; states_wrong_value: the states whose busiest average itself is wrong.
WITH answers AS (
    SELECT 'model solution' AS way, state, day, avg7 FROM good
    UNION ALL SELECT 'A: no spine, ROWS, avg()',        state, day, avg7 FROM trap_a
    UNION ALL SELECT 'B: no spine, ROWS, sum()/7',      state, day, avg7 FROM trap_b
    UNION ALL SELECT 'C: no spine, RANGE 6 days, sum()/7', state, day, avg7 FROM trap_c
    UNION ALL SELECT 'D: 2018 filter before the window', state, day, avg7 FROM trap_d
    UNION ALL SELECT 'E: ROW_NUMBER, no tie-breaker',   state, day, avg7 FROM trap_e
),
differences AS (
    -- a state is wrong when one of its rows is in one answer and not in the other
    SELECT a.way, a.state FROM answers AS a
    WHERE NOT EXISTS (SELECT 1 FROM good AS g
                      WHERE g.state = a.state AND g.day = a.day AND g.avg7 = a.avg7)
    UNION
    SELECT w.way, g.state FROM good AS g CROSS JOIN (SELECT DISTINCT way FROM answers) AS w
    WHERE NOT EXISTS (SELECT 1 FROM answers AS a
                      WHERE a.way = w.way AND a.state = g.state AND a.day = g.day AND a.avg7 = g.avg7)
),
peaks AS (
    SELECT way, state, max(avg7) AS peak FROM answers GROUP BY way, state
)
SELECT way,
       (SELECT count(*) FROM answers AS a WHERE a.way = w.way) AS rows,
       (SELECT count(DISTINCT state) FROM differences AS d WHERE d.way = w.way) AS states_wrong,
       (SELECT count(*) FROM peaks AS p
        JOIN (SELECT state, max(avg7) AS peak FROM good GROUP BY state) AS g USING (state)
        WHERE p.way = w.way AND p.peak <> g.peak) AS states_wrong_value
FROM (SELECT DISTINCT way FROM answers) AS w
ORDER BY way;

\echo '=== 3A. The states whose busiest average is wrong without a spine (trap A) ==='
SELECT g.state,
       round(g.peak, 2) AS right_avg,
       round(a.peak, 2) AS trap_a_avg,
       (SELECT count(*) FROM grid AS x
        WHERE x.state = g.state AND x.orders = 0 AND x.day >= '2018-01-01') AS days_without_orders
FROM (SELECT state, max(avg7) AS peak FROM good GROUP BY state) AS g
JOIN (SELECT state, max(avg7) AS peak FROM trap_a GROUP BY state) AS a USING (state)
WHERE a.peak <> g.peak
ORDER BY state;

\echo '=== 3C. The tied days that trap C loses: days on which the state had no order ==='
SELECT g.state, g.day, round(g.avg7, 2) AS avg_orders_7d,
       (SELECT x.orders FROM grid AS x WHERE x.state = g.state AND x.day = g.day) AS orders_that_day
FROM good AS g
WHERE NOT EXISTS (SELECT 1 FROM trap_c AS c WHERE c.state = g.state AND c.day = g.day)
ORDER BY g.state, g.day;

\echo '=== 3D. Why the early filter changes nothing today: no state peaks on 1 to 6 January ==='
SELECT count(*) AS model_rows_on_1_to_6_january
FROM good
WHERE day <= date '2018-01-06';

\echo '=== 3F. The ranking in WHERE: this command fails on purpose ==='
WITH moving AS (
    SELECT state, day,
           sum(orders) OVER (PARTITION BY state ORDER BY day
                             ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) / 7.0 AS avg7
    FROM grid
)
SELECT state, day
FROM moving
WHERE rank() OVER (PARTITION BY state ORDER BY avg7 DESC) = 1;
-- ERROR:  window functions are not allowed in WHERE
