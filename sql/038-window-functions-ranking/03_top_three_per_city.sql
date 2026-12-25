-- 03_top_three_per_city.sql: the top three sellers of every city, and what ties do to it.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/038-window-functions-ranking/03_top_three_per_city.sql
--
-- The file only reads: nothing in the database changes. Two queries in part 2 FAIL ON
-- PURPOSE: read their error messages; psql goes on with the next query.
--
-- What this file does:
--   1. The answer to the ticket: the top three sellers by revenue in each city, with RANK.
--   2. Two ways that do NOT work in PostgreSQL: a window function in WHERE, and QUALIFY.
--   3. Counts the rows that each ranking function keeps, by revenue and by orders. By
--      revenue the three agree; by orders, ties make them disagree.
--   4. The trap of the city name: grouping by the name alone joins three different places
--      called "rio de janeiro" into one.
--   5. Top N of the WHOLE table, with ties: LIMIT against FETCH FIRST ... WITH TIES.
--   6. The plan: how PostgreSQL computes a window, and how it stops early in each city.
--
-- Words used below:
--   top N per group   the N best rows inside every group (here: 3 sellers in every city)
--   QUALIFY           a clause of Snowflake, BigQuery, Databricks, DuckDB and ClickHouse that
--                     filters on a window function, as HAVING filters on GROUP BY;
--                     PostgreSQL does not have it
--   FILTER (WHERE ..) after count(*): count only the rows for which the condition is true
--   EXPLAIN           shows the plan of a query (the steps PostgreSQL chooses) without running
--                     it; COSTS OFF leaves out the estimated costs
--
-- The line "-- query: window_rank" marks the query that time_queries.py, in this folder, times.

\echo '=== 1. The top three sellers by revenue in each city (RANK: ties share a place) ==='
-- Step 1, seller_revenue: one row per seller, with its city and revenue.
-- Step 2, ranked: a window function numbers the sellers inside each city, best first.
-- Step 3: keep the places 1 to 3. This must happen OUTSIDE the step that computes the rank,
--         because WHERE runs before window functions (part 2 shows the error).
-- The whole answer has 1,083 rows; to keep the screen readable, the last line shows only
-- three cities. The same query without that line is saved in library.sql.
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT seller_id, seller_city, seller_state, revenue,
           rank() OVER (PARTITION BY seller_state, seller_city
                        ORDER BY revenue DESC) AS place
    FROM seller_revenue
)
SELECT seller_state, seller_city, left(seller_id, 8) AS seller, revenue, place
FROM ranked
WHERE place <= 3
  AND (seller_state, seller_city) IN (('SP', 'sao paulo'), ('MG', 'uba'), ('AC', 'rio branco'))
ORDER BY seller_state, seller_city, place, seller_id;

-- The whole answer, counted: how many rows, and from how many cities.
-- query: window_rank
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                           ORDER BY revenue DESC) AS place
    FROM seller_revenue
)
SELECT count(*) AS sellers_kept,
       count(DISTINCT (seller_state, seller_city)) AS cities
FROM ranked
WHERE place <= 3;

\echo '=== 2a. FAILS ON PURPOSE: a window function inside WHERE ==='
-- WHERE decides which rows exist BEFORE any window function has been computed, so it
-- cannot use one. PostgreSQL says: window functions are not allowed in WHERE.
SELECT seller_id
FROM sellers
WHERE row_number() OVER (PARTITION BY seller_state, seller_city ORDER BY seller_id) <= 3;

\echo '=== 2b. FAILS ON PURPOSE: QUALIFY, which other databases have and PostgreSQL does not ==='
-- In Snowflake, BigQuery, Databricks, DuckDB or ClickHouse this works and keeps 3 sellers per
-- city. PostgreSQL 19 answers: syntax error at or near "row_number".
SELECT seller_id
FROM sellers
QUALIFY row_number() OVER (PARTITION BY seller_state, seller_city ORDER BY seller_id) <= 3;

\echo '=== 3. How many rows does each function keep? By revenue, and by orders ==='
-- One pass computes all three numbers for both orderings; count(*) FILTER (WHERE ...) counts
-- the rows that each function puts on places 1 to 3.
WITH per_seller AS (
    SELECT s.seller_id, s.seller_city, s.seller_state,
           sum(i.price) AS revenue,
           count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *,
           row_number() OVER (PARTITION BY seller_state, seller_city
                              ORDER BY revenue DESC, seller_id) AS rn_revenue,
           rank()       OVER by_revenue AS rk_revenue,
           dense_rank() OVER by_revenue AS dr_revenue,
           row_number() OVER (PARTITION BY seller_state, seller_city
                              ORDER BY orders DESC, seller_id) AS rn_orders,
           rank()       OVER by_orders AS rk_orders,
           dense_rank() OVER by_orders AS dr_orders
    FROM per_seller
    WINDOW by_revenue AS (PARTITION BY seller_state, seller_city ORDER BY revenue DESC),
           by_orders  AS (PARTITION BY seller_state, seller_city ORDER BY orders DESC)
)
SELECT 'by revenue' AS ranking,
       count(*) FILTER (WHERE rn_revenue <= 3) AS row_number_keeps,
       count(*) FILTER (WHERE rk_revenue <= 3) AS rank_keeps,
       count(*) FILTER (WHERE dr_revenue <= 3) AS dense_rank_keeps
FROM ranked
UNION ALL
SELECT 'by orders',
       count(*) FILTER (WHERE rn_orders <= 3),
       count(*) FILTER (WHERE rk_orders <= 3),
       count(*) FILTER (WHERE dr_orders <= 3)
FROM ranked;

-- How many cities have 1 seller, 2 sellers, or 3 and more? (369 + 2 x 87 + 3 x 180 = 1,083:
-- the number of rows ROW_NUMBER keeps.)
SELECT count(*) FILTER (WHERE sellers = 1)  AS cities_with_1_seller,
       count(*) FILTER (WHERE sellers = 2)  AS cities_with_2,
       count(*) FILTER (WHERE sellers >= 3) AS cities_with_3_or_more
FROM (SELECT count(*) AS sellers FROM sellers GROUP BY seller_state, seller_city) AS per_city;

\echo '=== 4. The trap: PARTITION BY the city name alone ==='
-- With the state left out, the 93 sellers of Rio de Janeiro (RJ) and the 3 sellers that wrote
-- "rio de janeiro" in RN and SP compete in ONE group, and 21 rows fewer come out in total.
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT count(*) FILTER (WHERE by_state_and_city <= 3) AS state_and_city,
       count(*) FILTER (WHERE by_name_only <= 3)      AS name_only
FROM (SELECT rank() OVER (PARTITION BY seller_state, seller_city ORDER BY revenue DESC)
                 AS by_state_and_city,
             rank() OVER (PARTITION BY seller_city ORDER BY revenue DESC) AS by_name_only
      FROM seller_revenue) AS ranked;

\echo '=== 5. Top N of the whole table: LIMIT cuts a tie, WITH TIES keeps it ==='
-- The 3 states with the fewest sellers. Five states have exactly 1 seller: LIMIT 3 keeps three
-- of them, and which three is luck. FETCH FIRST 3 ROWS WITH TIES keeps every row that ties
-- with the third one: all five. (This works for the whole answer, not per group.)
SELECT seller_state, count(*) AS sellers
FROM sellers GROUP BY seller_state
ORDER BY sellers
LIMIT 3;

SELECT seller_state, count(*) AS sellers
FROM sellers GROUP BY seller_state
ORDER BY sellers
FETCH FIRST 3 ROWS WITH TIES;

\echo '=== 6. The plan: sort by city and revenue, then walk the rows once ==='
-- Read it from the bottom up: the revenue per seller (HashAggregate), then a Sort by state,
-- city and revenue, then WindowAgg, which walks the sorted rows and numbers them. The line
-- "Run Condition" says that PostgreSQL saw the outer "<= 3": once the place of a city goes
-- over 3, it stops handing that city's rows on, and goes on with the next city. (The words
-- "ROWS UNBOUNDED PRECEDING" in the Window line describe the window's frame, which
-- 'Window functions: running totals' explains; a ranking does not depend on it.)
EXPLAIN (COSTS OFF)
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
)
SELECT *
FROM (SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                             ORDER BY revenue DESC) AS place
      FROM seller_revenue) AS ranked
WHERE place <= 3;
