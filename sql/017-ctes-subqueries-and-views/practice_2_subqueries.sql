-- practice_2_subqueries.sql: three kinds of subquery, and one that runs once for every row.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -e \
--         < sql/017-ctes-subqueries-and-views/practice_2_subqueries.sql
--
--     -e   print each query before its answer, so you see which answer belongs to which query
--
-- It only reads: nothing in the database changes. Query 4 takes about 20 seconds.
--
-- What this file does:
--   1. A subquery that returns one value (the average price), used inside WHERE.
--   2. A subquery that returns a list (the orders with a gaming PC), used with IN.
--   3. A subquery that returns a whole table (items per order), used inside FROM.
--   4. A correlated subquery: it mentions the row of the outer query, so the database runs it
--      again for every one of the 3,095 sellers. Slow.
--   5. The same question answered by counting all sellers at once with GROUP BY. Fast.
--   6. A correlated subquery that can use an index (the primary key of order_items starts
--      with order_id), and the same question with GROUP BY: both are quick.
--
-- Words used below:
--   subquery              a query inside another query, in brackets
--   correlated subquery   a subquery that uses a column of the outer query's current row
--                         (here s.seller_id), so it cannot be run only once
--   WITH name AS (...)    a CTE: a named step, read before the main query (part 3 of the theory)
--
-- The lines "-- query: name" mark the queries that time_queries.py, in this folder, times.

-- 1. One value: items that cost more than the average item. The subquery in brackets runs once
--    and gives one number; then WHERE compares every price with it.
SELECT round(avg(price), 2) AS average_price FROM order_items;
-- query: subquery_once
SELECT count(*) AS items_above_average
FROM order_items
WHERE price > (SELECT avg(price) FROM order_items);

-- 2. A list: how many orders contain at least one product of the category 'pc_gamer'? The
--    subquery returns the list of such orders; IN keeps the orders that are in that list.
SELECT count(*) AS orders_with_a_gaming_pc
FROM orders
WHERE order_id IN (
    SELECT i.order_id
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    WHERE p.product_category_name = 'pc_gamer'
);

-- 3. A table: the average number of items in an order. The subquery builds a small table with
--    one row per order (order_id, items); the outer query averages its column. A subquery in
--    FROM must have a name (AS per_order).
-- query: per_order_subquery
SELECT round(avg(items), 3) AS items_per_order
FROM (
    SELECT order_id, count(*) AS items
    FROM order_items
    GROUP BY order_id
) AS per_order;

-- 4. Correlated: how many sellers sold at least 100 items? For EACH seller s, the subquery
--    counts that seller's items: it reads all 112,650 items again, 3,095 times.
-- query: correlated_per_seller
SELECT count(*) AS sellers_with_100_items
FROM sellers AS s
WHERE (
    SELECT count(*)
    FROM order_items AS i
    WHERE i.seller_id = s.seller_id
) >= 100;

-- 5. The same question, counted once: one pass over the items gives every seller's count,
--    then we keep the sellers with 100 or more.
-- query: grouped_per_seller
WITH per_seller AS (
    SELECT seller_id, count(*) AS items
    FROM order_items
    GROUP BY seller_id
)
SELECT count(*) AS sellers_with_100_items
FROM per_seller
WHERE items >= 100;

-- 6. Correlated, but with an index to help: how many items cost more than the average item of
--    their own order? The inner query matches on order_id, and the primary key's index of
--    order_items (order_id, order_item_id) finds the items of one order without reading the
--    whole table. Still once per item, but each run is a quick lookup.
-- query: correlated_per_order
SELECT count(*) AS items_above_their_order_average
FROM order_items AS i
WHERE i.price > (
    SELECT avg(i2.price)
    FROM order_items AS i2
    WHERE i2.order_id = i.order_id
);

-- The same with GROUP BY: the average of every order, computed once, then joined to the items.
-- query: grouped_per_order
WITH order_average AS (
    SELECT order_id, avg(price) AS avg_price
    FROM order_items
    GROUP BY order_id
)
SELECT count(*) AS items_above_their_order_average
FROM order_items AS i
JOIN order_average AS a ON a.order_id = i.order_id
WHERE i.price > a.avg_price;
