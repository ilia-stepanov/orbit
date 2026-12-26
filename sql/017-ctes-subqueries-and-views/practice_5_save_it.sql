-- practice_5_save_it.sql: keep a result for later: a temporary table, a view, a materialized
-- view, a function and a procedure.
--
-- How to run it, from the project folder (~/orbit), AFTER category_tree.sql and shop_views.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/017-ctes-subqueries-and-views/practice_5_save_it.sql
--
-- Nothing in this file stays in the database: the temporary table and the temporary view
-- disappear when psql ends, and the change to a price in part 3 is thrown away (ROLLBACK).
--
-- What this file does:
--   1. Makes a temporary table of order totals and uses it twice.
--   2. Makes a temporary plain view with the same query as the materialized view
--      department_sales, and reads both.
--   3. Changes one price inside a transaction: the plain view shows the change at once, the
--      materialized view only after a refresh. Then throws the change away.
--   4. Uses the function category_path() inside a SELECT.
--
-- Words used below:
--   temporary table    a real table, with stored rows, that only this connection can see and
--                      that the database deletes when the connection ends
--   view               a saved query with a name; reading it runs the query again, on the data
--                      of now
--   materialized view  a saved query whose result is stored; reading it is fast, but it shows
--                      the data of its last refresh
--   procedure          named code that is started with CALL and returns nothing
--   function           named code that returns a value and can be used inside a SELECT
--   \timing on         a psql command (not SQL): print how long each query took

\timing on

-- 1. A temporary table: one row per order, with its number of items and their value. It is
--    computed once and stored; the next two queries read the stored rows.
CREATE TEMP TABLE order_values AS
SELECT order_id, count(*) AS items, sum(price) AS items_value
FROM order_items
GROUP BY order_id;

SELECT count(*) AS orders, round(avg(items_value), 2) AS avg_order_value FROM order_values;
SELECT count(*) AS orders_over_1000 FROM order_values WHERE items_value > 1000;

-- 2. A plain view with the query of department_sales (pg_get_viewdef could print it). TEMP:
--    it disappears with this connection, like the table above.
CREATE TEMP VIEW department_sales_live AS
SELECT
    d.department,
    count(*) AS items_sold,
    count(DISTINCT i.order_id) AS orders,
    sum(i.price) AS revenue,
    round(avg(i.price), 2) AS avg_item_price
FROM order_items AS i
JOIN product_departments AS d ON d.product_id = i.product_id
GROUP BY d.department;

-- Read both and compare the times that psql prints: the plain view joins 112,650 items with
-- the category tree again; the materialized view reads 7 stored rows.
SELECT * FROM department_sales_live ORDER BY revenue DESC;
SELECT * FROM department_sales ORDER BY revenue DESC;

-- 3. Stale on purpose. In a transaction, add 1,000,000 to the price of one item of the
--    department "leisure" (item 1 of order 00010242...).
BEGIN;
UPDATE order_items
SET price = price + 1000000
WHERE order_id = '00010242fe8c5a6d1ba2dd792cb16214' AND order_item_id = 1;

SELECT revenue AS live_revenue FROM department_sales_live WHERE department = 'leisure';
SELECT revenue AS stored_revenue FROM department_sales WHERE department = 'leisure';

-- Bring the stored rows up to date with the procedure from shop_views.sql, and read again.
CALL refresh_shop_summaries();
SELECT revenue AS stored_revenue_after_refresh FROM department_sales WHERE department = 'leisure';

-- Throw it all away: the price and the refreshed rows go back to what they were.
ROLLBACK;
SELECT revenue AS stored_revenue_after_rollback FROM department_sales WHERE department = 'leisure';

-- 4. The function inside a SELECT, once per row: the path of a few real categories.
SELECT category, category_path(category) AS path
FROM category_tree
WHERE category IN ('small_appliances', 'auto', 'perfumery', 'toys');
