-- 011 · SELECT and the order of execution: WHERE against HAVING, measured.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/03_where_vs_having.sql
--
-- (psql: PostgreSQL's own tool for SQL; -e prints every query before its answer.)
-- Run it three or more times and take the middle time of each query: other programs on the
-- server make single times jump.
--
-- What this file does:
--   1. It switches on \timing: psql then prints after every answer how long it took
--      ("Time: 61.234 ms"), measured from sending the query to receiving the whole answer.
--   2. It counts the map positions of the state SP in the table geolocation (1,000,163 rows)
--      twice: once with the test in WHERE, once with the same test in HAVING. Same answer.
--   3. It runs a HAVING test that only HAVING can do: a test on count(*).
--   4. It compares count(*) with count(DISTINCT ...) per state: the second has to remember
--      every value it has seen, which costs time.
-- Nothing is changed in the database: every query only reads.

\timing on

-- 2a. The test on single rows, in WHERE: rows of other states are dropped before grouping.
SELECT geolocation_state, count(*) AS positions
FROM geolocation
WHERE geolocation_state = 'SP'
GROUP BY geolocation_state;

-- 2b. The same test in HAVING. By the logical order, all 27 states are grouped first and 26
--     groups thrown away afterwards. PostgreSQL notices that the test uses no aggregate
--     function, and moves it into WHERE by itself: the times of 2a and 2b are the same.
--     Do not count on every database doing that; and WHERE says what you mean.
SELECT geolocation_state, count(*) AS positions
FROM geolocation
GROUP BY geolocation_state
HAVING geolocation_state = 'SP';

-- 3. A test on a group, which WHERE cannot do: the states with more than 100,000 positions.
SELECT geolocation_state, count(*) AS positions
FROM geolocation
GROUP BY geolocation_state
HAVING count(*) > 100000
ORDER BY positions DESC;

-- 4a. Orders per state: count(*) only adds 1 for every row.
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
ORDER BY orders DESC
LIMIT 3;

-- 4b. People per state: count(DISTINCT ...) must sort or remember all the ids it has seen,
--     to count each one once.
SELECT customer_state, count(DISTINCT customer_unique_id) AS people
FROM customers
GROUP BY customer_state
ORDER BY people DESC
LIMIT 3;
