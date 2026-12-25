-- 01_keep_the_rows.sql: GROUP BY squashes the rows of a group into one; a window keeps them.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/01_keep_the_rows.sql
--
-- The file only reads: nothing in the database changes. It runs in well under a second.
--
-- What this file does:
--   1. Counts the sellers of each city with GROUP BY: one row per city, the sellers are gone.
--   2. Counts them with a window function: every seller keeps its row, and the count of its
--      city is written next to it.
--   3. Shows why a city must be its name AND its state: "rio de janeiro" appears in 3 states.
--   4. Puts each seller's revenue next to the average and the best revenue of its city.
--
-- Words used below:
--   window function   a function that looks at a group of rows (its window) and writes an
--                     answer into EVERY row, instead of squashing the group into one row
--   OVER (...)        the part after a function that makes it a window function and says
--                     which rows it looks at
--   PARTITION BY      inside OVER: split the rows into groups (here: one group per city);
--                     the function looks only at the rows of the current row's group
--   WINDOW name AS    gives a window a name, so that several functions can share it
--   revenue           in this phase: the sum of the prices of a seller's items, all orders,
--                     without delivery costs (the same definition as in phase 01)
--   left(text, 8)     the first 8 letters of a text; a seller_id has 32, 8 are enough to tell
--                     the sellers on this page apart

\echo '=== 1. GROUP BY: one row per city ==='
-- 3,095 sellers go in, 636 rows come out: one per (state, city). The single sellers are no
-- longer visible: GROUP BY squashed them into a count.
SELECT seller_state, seller_city, count(*) AS sellers
FROM sellers
GROUP BY seller_state, seller_city
ORDER BY sellers DESC, seller_state, seller_city
LIMIT 5;

\echo '=== 2. A window: every seller keeps its row, with the count of its city ==='
-- count(*) OVER (PARTITION BY ...) counts the rows of the current row's city, and writes that
-- count into every row of the city. No GROUP BY: all 3,095 rows stay.
SELECT left(seller_id, 8) AS seller,
       seller_city,
       seller_state,
       count(*) OVER (PARTITION BY seller_state, seller_city) AS sellers_in_city
FROM sellers
ORDER BY sellers_in_city DESC, seller
LIMIT 5;

-- The proof that no row was lost: the window query has as many rows as the table.
SELECT (SELECT count(*) FROM sellers) AS sellers,
       (SELECT count(*) FROM (SELECT count(*) OVER (PARTITION BY seller_state, seller_city)
                              FROM sellers) AS w) AS rows_after_window,
       (SELECT count(*) FROM (SELECT 1 FROM sellers
                              GROUP BY seller_state, seller_city) AS g) AS rows_after_group_by;

\echo '=== 3. What is a city? The same name in several states ==='
-- 611 different city names, but 636 different (state, city) pairs: 23 names stand in more
-- than one state. "rio de janeiro" in RN or SP is a typing mistake of the seller, or a place
-- with the same name; either way it is not the big city in the state RJ. So this page always
-- groups by state AND city.
SELECT count(DISTINCT seller_city)                 AS city_names,
       count(DISTINCT (seller_state, seller_city)) AS state_and_city_pairs
FROM sellers;

SELECT seller_state, count(*) AS sellers
FROM sellers
WHERE seller_city = 'rio de janeiro'
GROUP BY seller_state
ORDER BY sellers DESC;

\echo '=== 4. Each seller of Uba next to the average and the best of its city ==='
-- Step 1 (the CTE seller_revenue, a named step): one row per seller with its revenue.
-- Step 2: two window functions share the window "city", defined once at the end with WINDOW.
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT left(seller_id, 8) AS seller,
       revenue,
       round(avg(revenue) OVER city, 2) AS city_average,   -- the average of the whole city
       max(revenue) OVER city           AS city_best       -- the best seller's revenue
FROM seller_revenue
WHERE seller_state = 'MG' AND seller_city = 'uba'          -- WHERE runs BEFORE the window
WINDOW city AS (PARTITION BY seller_state, seller_city)
ORDER BY revenue DESC;
