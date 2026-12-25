-- 02_three_rankings.sql: ROW_NUMBER, RANK and DENSE_RANK side by side, on cities with ties.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/02_three_rankings.sql
--
-- The file only reads: nothing in the database changes.
--
-- What this file does:
--   1. Numbers the sellers of three cities by their number of orders, with the three
--      ranking functions next to each other. In each city two or three sellers tie.
--   2. Shows that ROW_NUMBER breaks a tie by luck unless you tell it how: the same window
--      gives a different number 3 when the rows reach it in another order.
--   3. The fix: a tie-breaker at the end of ORDER BY.
--
-- Words used below:
--   ORDER BY inside OVER   the order in which the window function walks through the rows
--                          of a group; for a ranking, the order of the places
--   ROW_NUMBER()   1, 2, 3, 4 ... : every row gets its own number, even when two rows tie
--   RANK()         tied rows share a place, and the next place is skipped: 1, 2, 2, 4
--   DENSE_RANK()   tied rows share a place, and no place is skipped: 1, 2, 2, 3
--   tie            two rows with the same value in the ORDER BY columns
--   tie-breaker    an extra column at the end of ORDER BY that is different in every row,
--                  such as seller_id, so that the order is the same on every run
--   orders         count(DISTINCT order_id): the number of different orders with at least
--                  one item of this seller (an order with 3 of the seller's items counts once)

\echo '=== 1. Three ways to number the sellers of a city, by number of orders ==='
-- The inner query numbers every seller of the three cities; the outer one shows only the
-- first places (dense_rank up to 4), so that the answer fits on the screen.
WITH seller_orders AS (
    SELECT s.seller_id, s.seller_city, s.seller_state,
           count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT *
FROM (
    SELECT seller_city,
           left(seller_id, 8) AS seller,
           orders,
           -- ROW_NUMBER gets the tie-breaker seller_id, so that its numbers never change.
           row_number() OVER (PARTITION BY seller_state, seller_city
                              ORDER BY orders DESC, seller_id) AS row_number,
           -- RANK and DENSE_RANK compare every column of their ORDER BY. With seller_id in
           -- it, no two sellers would ever tie, so they use the window w: orders only.
           rank()       OVER w AS rank,
           dense_rank() OVER w AS dense_rank
    FROM seller_orders
    WHERE (seller_state, seller_city) IN (('MG', 'uba'), ('RJ', 'niteroi'), ('DF', 'brasilia'))
    WINDOW w AS (PARTITION BY seller_state, seller_city ORDER BY orders DESC)
) AS ranked
WHERE dense_rank <= 4
ORDER BY seller_city, row_number;

\echo '=== 2. ROW_NUMBER without a tie-breaker: the same window, rows arriving in another order ==='
-- Two sellers of Brasilia have 87 orders each. Who is number 3? The window says only
-- "ORDER BY orders DESC", so for the two tied sellers either order is correct, and the
-- database keeps whichever it meets first. Below, the same window runs twice; the only
-- difference is the order in which the rows reach it (the inner ORDER BY seller_id).
WITH seller_orders AS (
    SELECT s.seller_id, count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    WHERE s.seller_state = 'DF' AND s.seller_city = 'brasilia'
    GROUP BY s.seller_id
),
run_a AS (   -- the rows reach the window sorted by seller_id from z to a
    SELECT seller_id, orders, row_number() OVER (ORDER BY orders DESC) AS place
    FROM (SELECT * FROM seller_orders ORDER BY seller_id DESC) AS arriving
),
run_b AS (   -- the same window; the rows arrive sorted from a to z
    SELECT seller_id, orders, row_number() OVER (ORDER BY orders DESC) AS place
    FROM (SELECT * FROM seller_orders ORDER BY seller_id) AS arriving
)
-- Show the two tied sellers from both runs (filtered AFTER the numbering).
SELECT 'run A' AS run, left(seller_id, 8) AS seller, orders, place FROM run_a WHERE orders = 87
UNION ALL   -- put the rows of run B under those of run A
SELECT 'run B', left(seller_id, 8), orders, place FROM run_b WHERE orders = 87
ORDER BY run, place;

\echo '=== 3. The fix: a tie-breaker at the end of ORDER BY ==='
-- With seller_id after orders, the order is fully decided: the same answer on every run, on
-- every database, whatever order the rows arrive in.
WITH seller_orders AS (
    SELECT s.seller_id, count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    WHERE s.seller_state = 'DF' AND s.seller_city = 'brasilia'
    GROUP BY s.seller_id
)
SELECT *
FROM (SELECT left(seller_id, 8) AS seller, orders,
             row_number() OVER (ORDER BY orders DESC, seller_id) AS place
      FROM seller_orders) AS numbered
WHERE orders = 87;
