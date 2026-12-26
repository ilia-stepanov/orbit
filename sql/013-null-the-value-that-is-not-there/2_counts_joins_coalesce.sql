-- 2_counts_joins_coalesce.sql: what NULL does to counts, averages, sorting and joins,
-- and how COALESCE fills it in.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/2_counts_joins_coalesce.sql
-- It only reads: nothing in the database changes.
--
-- What this file does:
--     1. count(*) against count(column): the second one skips NULLs.
--     2. avg() skips NULLs too; filling them with 0 first gives another average.
--     3. count(DISTINCT ...) skips NULL, but SELECT DISTINCT and GROUP BY keep it as one group.
--     4. ORDER BY ... DESC puts NULLs FIRST in PostgreSQL: "the latest deliveries" start with
--        orders that were never delivered.
--     5. A join never matches a NULL key: products without a category drop out.
--     6. LEFT JOIN keeps them, and makes NULLs of its own; COALESCE fills them in.
--     7. sum() over no rows is NULL, not 0: orders without items have no revenue at all.
--
-- Words used below:
--     NULL            the mark for "no value here", read as "unknown"
--     aggregate       a function that turns many rows into one value: count, sum, avg
--     avg             the average: the sum divided by the number of values
--     GROUP BY        makes one group (one output row) per different value of a column
--     JOIN            puts rows of two tables side by side where a condition (ON ...) is true
--     LEFT JOIN       the same, but keeps every row of the left table; where no right row
--                     matches, the right columns are filled with NULL
--     COALESCE(a, b)  the first of its values that is not NULL: a if a has a value, else b

\pset null 'NULL'

-- Step 1. 99,441 orders, but only 96,476 have a delivery date: count(column) counts values,
-- not rows. The difference, 2,965, is the number of NULLs.
SELECT count(*)                                         AS orders,
       count(order_delivered_customer_date)             AS with_delivery_date,
       count(*) - count(order_delivered_customer_date)  AS without_delivery_date
FROM orders;

-- Why are they empty? NULL can mean "not yet" (shipped, still on the way) or "never"
-- (canceled), and 8 orders say "delivered" but have no date: there it means "we do not know".
SELECT order_status, count(*) AS orders_without_delivery_date
FROM orders
WHERE order_delivered_customer_date IS NULL
GROUP BY order_status
ORDER BY count(*) DESC;

-- Step 2. avg() ignores NULLs: it divides by the 32,341 products that HAVE a photo count.
-- Turning NULL into 0 first divides by all 32,951 and claims 610 products have no photo,
-- which nobody knows. Two different questions, two different answers.
SELECT round(avg(product_photos_qty), 3)              AS avg_of_known,
       round(avg(COALESCE(product_photos_qty, 0)), 3) AS avg_with_null_as_0,
       count(product_photos_qty)                      AS known_values
FROM products;

-- Step 3. How many categories? count(DISTINCT ...) skips NULL and says 73. SELECT DISTINCT
-- lists 74 different values: the 73 names and one NULL. GROUP BY does the same: here NULLs
-- ARE treated as equal, and all 610 products without a category land in one group.
SELECT count(DISTINCT product_category_name) AS distinct_names FROM products;
SELECT count(*) AS distinct_rows FROM (SELECT DISTINCT product_category_name FROM products) AS d;
SELECT product_category_name, count(*) AS products
FROM products
WHERE product_category_name IS NULL OR product_category_name LIKE 'cama%'
GROUP BY product_category_name;

-- Step 4. "Show the three most recent deliveries." In PostgreSQL NULL sorts as if it were
-- larger than every value, so in DESC (largest first) order the NULLs come FIRST: the answer
-- starts with orders that were never delivered. NULLS LAST fixes it.
SELECT order_id, order_status, order_delivered_customer_date
FROM orders
ORDER BY order_delivered_customer_date DESC
LIMIT 3;

SELECT order_id, order_status, order_delivered_customer_date
FROM orders
ORDER BY order_delivered_customer_date DESC NULLS LAST
LIMIT 3;

-- Step 5. A join keeps a pair of rows only where its ON condition is TRUE. For a product
-- without a category, NULL = anything is unknown, so it never finds a partner. The 610
-- products without a category, and 13 whose category has no English name, drop out.
SELECT count(*) AS products_with_english_name
FROM products p
JOIN category_translation t ON t.product_category_name = p.product_category_name;   -- 32,328

-- Step 6. LEFT JOIN keeps all 32,951 products. Where no translation matched, its columns are
-- NULL. COALESCE picks the first value that exists: the English name, else the Portuguese
-- name, else the word 'unknown'.
SELECT COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       count(*) AS products
FROM products p
LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
WHERE t.product_category_name_english IS NULL      -- only the rows that found no translation
GROUP BY 1                                         -- 1: the first column of the SELECT
ORDER BY 2 DESC;

-- Step 7. Revenue per order. An order with no items has no rows in order_items, so after the
-- LEFT JOIN its price is NULL, and sum() over nothing but NULLs is NULL, not 0. 775 orders
-- have no items. COALESCE(sum(...), 0) turns "no items" into a revenue of 0.
SELECT o.order_id, o.order_status,
       sum(i.price)              AS revenue,
       COALESCE(sum(i.price), 0) AS revenue_or_0
FROM orders o
LEFT JOIN order_items i ON i.order_id = o.order_id
GROUP BY o.order_id, o.order_status
HAVING sum(i.price) IS NULL                        -- only the orders without items
ORDER BY o.order_id
LIMIT 3;

-- And what it does to the average order value: 13,591,643.70 reais divided by 98,666 orders
-- that have items, or by all 99,441. Again two questions: "per paid order" or "per order".
SELECT round(avg(revenue), 2)              AS avg_per_order_with_items,
       round(avg(COALESCE(revenue, 0)), 2) AS avg_per_order_all
FROM (
    SELECT o.order_id, sum(i.price) AS revenue
    FROM orders o
    LEFT JOIN order_items i ON i.order_id = o.order_id
    GROUP BY o.order_id
) AS per_order;
