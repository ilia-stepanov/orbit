-- 04_nth_and_without_rank.sql: the N-th highest value, and ranking without window functions.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/04_nth_and_without_rank.sql
--
-- The file only reads: nothing in the database changes. Part 4 takes about 40 seconds: read
-- the file while you wait.
--
-- What this file does:
--   1. The second highest seller revenue in each state, with DENSE_RANK.
--   2. The second highest seller revenue of the whole shop, three ways, and what happens when
--      there is no second one.
--   3. The top three sellers per city WITHOUT a window function, the way interviews ask for
--      it: a correlated subquery that counts the better sellers of the same city, and a
--      self-join that does the same count.
--   4. The same correlated subquery written so that the revenue is computed again for every
--      seller: the slow way, about 40 seconds.
--   5. A check that all these ways keep exactly the same 1,083 sellers as RANK.
--
-- Words used below:
--   correlated subquery   a subquery that uses a column of the outer query's current row (here
--                         a.seller_city), so it runs once for every outer row
--   self-join             a join of a table (here: the step seller_revenue) with itself,
--                         through two names, a and b
--   OFFSET n              skip the first n rows of the answer (after ORDER BY)
--   EXCEPT                the rows of the first query that are not in the second
--   AS MATERIALIZED       tells PostgreSQL to compute a CTE once and keep its rows while the
--                         query runs ('CTEs, subqueries and views')
--
-- The lines "-- query: name" mark the queries that time_queries.py, in this folder, times.
-- Every timed query only COUNTS the sellers it keeps, so that all of them send one number
-- back and the times compare the work of finding the top three, not of printing it.

\echo '=== 1. The second highest seller revenue in each state (DENSE_RANK = 2) ==='
-- DENSE_RANK, because "the second highest value" means the second different value: if two
-- sellers tie for first, the second highest is the next amount below them, not one of them.
-- Five states have only one seller, so they have no second value and no row: 23 states, 18 rows.
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_state
)
SELECT seller_state, revenue AS second_highest
FROM (SELECT seller_state, revenue,
             dense_rank() OVER (PARTITION BY seller_state ORDER BY revenue DESC) AS place
      FROM seller_revenue) AS ranked
WHERE place = 2
ORDER BY second_highest DESC
LIMIT 5;

\echo '=== 2. The second highest seller revenue of the whole shop, three ways ==='
WITH seller_revenue AS (
    SELECT seller_id, sum(price) AS revenue FROM order_items GROUP BY seller_id
)
SELECT
    -- a) DENSE_RANK over the whole table (OVER with no PARTITION BY: one window for all).
    (SELECT max(revenue) FROM (SELECT revenue, dense_rank() OVER (ORDER BY revenue DESC) AS d
                               FROM seller_revenue) AS r WHERE d = 2) AS with_dense_rank,
    -- b) Sort the different values, skip the first, take one.
    (SELECT DISTINCT revenue FROM seller_revenue
     ORDER BY revenue DESC OFFSET 1 LIMIT 1) AS with_offset,
    -- c) The largest value below the largest value.
    (SELECT max(revenue) FROM seller_revenue
     WHERE revenue < (SELECT max(revenue) FROM seller_revenue)) AS with_max_below_max;

-- When there is no second value: the state AC has one seller. A query that keeps rows with
-- place = 2 returns NO ROW; the same query in brackets, used as one value, returns NULL
-- (the database's mark for "no value"). Interviewers often want the NULL.
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_state
)
SELECT (SELECT DISTINCT revenue FROM seller_revenue WHERE seller_state = 'AC'
        ORDER BY revenue DESC OFFSET 1 LIMIT 1) AS second_highest_in_ac;

\echo '=== 3a. Top three per city without RANK: a correlated subquery ==='
-- "A seller is in the top three of its city if fewer than 3 sellers of the same city earned
-- more." That is exactly RANK <= 3: RANK is 1 + the number of rows that come strictly before.
-- The CTE is read twice (by a and by b), so PostgreSQL computes it once and keeps its 3,095
-- rows; the subquery then reads those rows once for every seller: 3,095 x 3,095 = about
-- 9.6 million comparisons.
-- query: correlated_stored
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT count(*) AS sellers_kept   -- only counted: the 1,083 rows would fill the screen
FROM seller_revenue AS a
WHERE (SELECT count(*)
       FROM seller_revenue AS b
       WHERE b.seller_state = a.seller_state
         AND b.seller_city = a.seller_city
         AND b.revenue > a.revenue) < 3;

\echo '=== 3b. Top three per city without RANK: a self-join ==='
-- Pair every seller a with every seller b of the same city that earned more, then count the
-- pairs per seller. LEFT JOIN keeps the best seller of each city, which has no such b (its
-- count is 0). Keep the sellers with fewer than 3 better ones.
-- query: self_join
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT count(*) AS sellers_kept
FROM (SELECT a.seller_id
      FROM seller_revenue AS a
      LEFT JOIN seller_revenue AS b
             ON b.seller_state = a.seller_state
            AND b.seller_city = a.seller_city
            AND b.revenue > a.revenue
      GROUP BY a.seller_id
      -- count(b.seller_id) counts only real partners: it skips the NULLs that LEFT JOIN
      -- puts in b's columns for the best seller of a city
      HAVING count(b.seller_id) < 3) AS kept;

\echo '=== 4. The slow way: the revenue computed again inside the subquery (about 40 s) ==='
-- The same question, but the revenue of the other sellers is written as a subquery inside the
-- correlated subquery, as phase 01 would write it. Now the subquery adds up the items of the
-- city's sellers again for EVERY one of the 3,095 sellers: it reads all 112,650 items each
-- time, about 349 million rows. Only the count is printed.
-- query: correlated_inline
SELECT count(*) AS sellers_kept
FROM (SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
      FROM sellers AS s
      JOIN order_items AS i ON i.seller_id = s.seller_id
      GROUP BY s.seller_id, s.seller_city, s.seller_state) AS a
WHERE (SELECT count(*)
       FROM (SELECT s2.seller_id, sum(i2.price) AS revenue
             FROM sellers AS s2
             JOIN order_items AS i2 ON i2.seller_id = s2.seller_id
             WHERE s2.seller_state = a.seller_state AND s2.seller_city = a.seller_city
             GROUP BY s2.seller_id) AS b
       WHERE b.revenue > a.revenue) < 3;

\echo '=== 5. Do the ways agree? Rows of RANK that the others miss, and the other way round ==='
-- EXCEPT in both directions: 0 and 0 means the two lists are the same.
WITH seller_revenue AS MATERIALIZED (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
by_rank AS (
    SELECT seller_id FROM (
        SELECT seller_id, rank() OVER (PARTITION BY seller_state, seller_city
                                       ORDER BY revenue DESC) AS place
        FROM seller_revenue) AS r
    WHERE place <= 3
),
by_subquery AS (
    SELECT a.seller_id FROM seller_revenue AS a
    WHERE (SELECT count(*) FROM seller_revenue AS b
           WHERE b.seller_state = a.seller_state AND b.seller_city = a.seller_city
             AND b.revenue > a.revenue) < 3
)
SELECT (SELECT count(*) FROM by_rank)                                   AS rank_rows,
       (SELECT count(*) FROM by_subquery)                               AS subquery_rows,
       (SELECT count(*) FROM (SELECT * FROM by_rank EXCEPT SELECT * FROM by_subquery) AS x)
           AS only_in_rank,
       (SELECT count(*) FROM (SELECT * FROM by_subquery EXCEPT SELECT * FROM by_rank) AS y)
           AS only_in_subquery;
