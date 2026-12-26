-- 01_join_types.sql: the kinds of join, on the shop's own tables.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/01_join_types.sql
--
-- (docker exec -i: run a program inside the container and give it this file as its input;
-- psql: PostgreSQL's tool for typing SQL; -U orbit: the user; -d orbit: the database.)
-- The file only reads: it changes nothing in the database.
--
-- What this file does:
--   1. INNER JOIN: every order together with its customer.
--   2. INNER JOIN against LEFT JOIN: orders with their items. The LEFT JOIN keeps the orders
--      that have no item at all, and has MORE rows than the table of orders.
--   3. The orders without items, found with the LEFT JOIN, and what status they have.
--   4. A trap: a filter on the right-hand table in WHERE turns a LEFT JOIN into an INNER JOIN.
--   5. FULL JOIN: the cities where Orbit has customers, sellers, or both.
--   6. CROSS JOIN: every row of one table with every row of another.
--
-- Words used below:
--   join          combining the rows of two tables into one result, by a rule that says
--                 which row goes with which (the ON condition)
--   join key      the columns compared in the ON condition, such as order_id
--   alias         a short second name for a table inside one query: "orders o" lets us
--                 write o.order_id instead of orders.order_id
--   NULL          the database's mark for "no value here"; a LEFT JOIN fills the columns of
--                 a missing partner with NULL
--   count(*)      counts rows; we count instead of printing, because some results are huge
--   GROUP BY      (from 'SELECT and the order of execution') puts rows with the same value
--                 into one group, so that count(*) counts each group

\echo '=== 1. INNER JOIN: orders with their customer (one customer per order) ==='
-- Every order has exactly one customer (customer_id is the primary key of customers), so
-- the join gives exactly one row per order: 99,441 rows, as many as there are orders.
SELECT count(*) AS orders_with_customer
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id;   -- JOIN alone means INNER JOIN

\echo '=== 2. INNER JOIN against LEFT JOIN: orders with their items ==='
-- An order can have several items, so both joins have more rows than the 99,441 orders.
-- INNER keeps only the pairs that match: 112,650 rows, one per item.
SELECT count(*) AS inner_rows
FROM orders o
INNER JOIN order_items i ON i.order_id = o.order_id;

-- LEFT keeps every order of the LEFT table (orders), even one with no item: such an
-- order gets one row, with NULL in all the columns of order_items. 113,425 rows.
SELECT count(*) AS left_rows
FROM orders o
LEFT JOIN order_items i ON i.order_id = o.order_id;

\echo '=== 3. The orders that have no items, and their status ==='
-- After a LEFT JOIN, "the partner is missing" shows as NULL in the partner's key column.
-- IS NULL is the way to test for NULL ('NULL: the value that is not there' explains why
-- "= NULL" does not work). 775 orders, most of them unavailable or canceled.
SELECT o.order_status, count(*) AS orders_without_items
FROM orders o
LEFT JOIN order_items i ON i.order_id = o.order_id
WHERE i.order_id IS NULL
GROUP BY o.order_status
ORDER BY orders_without_items DESC;

\echo '=== 4. Trap: a filter on the right table in WHERE undoes the LEFT JOIN ==='
-- We want every order, and its review only if the review gave 5 stars.
-- Wrong: WHERE runs AFTER the join. For an order without a 5-star review, review_score is
-- NULL or another number, "= 5" is not true, and WHERE throws the whole order away.
SELECT count(*) AS filter_in_where
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.review_score = 5;

-- Right: put the condition into ON. It then only decides which reviews count as a
-- partner; every order stays, with NULLs when it has no 5-star review.
SELECT count(*) AS filter_in_on
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id AND r.review_score = 5;

\echo '=== 5. FULL JOIN: cities with customers, with sellers, or with both ==='
-- First two small lists, each city once (SELECT DISTINCT removes repeated values).
-- A query in brackets after FROM or JOIN works like a table for the rest of the query (a
-- subquery; 'CTEs, subqueries and views' is about them).
-- FULL JOIN keeps the matched pairs AND the unmatched rows of BOTH sides.
SELECT
    count(*)                                       AS all_cities,
    count(*) FILTER (WHERE c.city IS NOT NULL
                       AND s.city IS NOT NULL)     AS both,           -- matched pairs
    count(*) FILTER (WHERE s.city IS NULL)         AS customers_only, -- left side only
    count(*) FILTER (WHERE c.city IS NULL)         AS sellers_only    -- right side only
FROM (SELECT DISTINCT customer_city AS city FROM customers) c
FULL JOIN (SELECT DISTINCT seller_city AS city FROM sellers) s ON s.city = c.city;
-- count(*) FILTER (WHERE ...) counts only the rows for which the condition is true.

\echo '=== 6. CROSS JOIN: every seller with every category ==='
-- No ON condition: every row of the left table with every row of the right one.
-- 3,095 sellers x 71 categories = 219,745 rows. Useful on purpose (a grid of all
-- combinations); a disaster by accident (a forgotten ON condition).
SELECT count(*) AS seller_category_pairs
FROM sellers
CROSS JOIN category_translation;
