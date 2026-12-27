-- look.sql: look at the three shapes that obt.py left in the schema lab131. Only reads.
--
-- How to run it, from the project folder (~/orbit), after obt.py:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < labs/131-one-big-table-or-a-star/look.sql
--
-- Words used below:
--   star schema   star.fact_order_items (one row per order item, keys and numbers) and the
--                 dimension tables around it (star.dim_customer, star.dim_product, ...)
--   OBT           lab131.obt_order_items: "one big table", the same 112,650 items with every
--                 dimension column copied onto each row (68 columns)
--   rollup        lab131.daily_sales: a summary per day, category and customer state, stored
--                 as a materialized view (a query whose answer PostgreSQL keeps as a table)

\echo '=== 1. One item in the star: a fact row is keys and numbers ==='
SELECT *
FROM star.fact_order_items
WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';

\echo '=== 2. The same item in the OBT: every description copied onto the row (one column per line) ==='
-- \x on: psql's expanded mode, one line per column, because the row is too wide to read
\x on
SELECT *
FROM lab131.obt_order_items
WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';
\x off

\echo '=== 3. How often the OBT repeats a description: the city of the busiest seller ==='
SELECT seller_city, seller_state, count(*) AS rows_with_this_city
FROM lab131.obt_order_items
GROUP BY seller_id, seller_city, seller_state
ORDER BY rows_with_this_city DESC
LIMIT 3;

\echo '=== 4. The rollup: a few rows of one day ==='
SELECT *
FROM lab131.daily_sales
WHERE day = '2017-11-24'
ORDER BY revenue DESC
LIMIT 5;

\echo '=== 5. The rollup cannot count different orders: summing its rows counts an order once per group ==='
SELECT (SELECT sum(orders) FROM lab131.daily_sales) AS orders_summed_from_rollup,
       (SELECT count(DISTINCT order_id) FROM star.fact_order_items) AS orders_really;

\echo '=== 6. One wide row per person, for a machine learning model ==='
SELECT *
FROM lab131.customer_features
ORDER BY revenue DESC
LIMIT 3;
