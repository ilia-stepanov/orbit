-- 011 · SELECT and the order of execution: the first queries.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/01_first_queries.sql
--
--   docker exec -i orbit-postgres   run a command inside the database's container; -i passes
--                                   this file into it (the "<" sends the file as input)
--   psql -U orbit -d orbit          PostgreSQL's own tool for SQL: user orbit, database orbit
--   -e                              print every query before its answer, so you see which is which
--
-- What this file does: seven small queries, each adding one part of a query.
--   1. SELECT ... FROM ... LIMIT     pick columns, look at a few rows
--   2. WHERE                         keep only the rows that pass a test
--   3. count(*), count(column), count(DISTINCT column)
--   4. GROUP BY                      one answer row per group
--   5. HAVING                        keep only the groups that pass a test
--   6. ORDER BY ... LIMIT            sort, then keep the top rows
--   7. dividing whole numbers        the trap of integer division
-- Nothing is changed in the database: every query only reads.
--
-- Words used below:
--   query      a question to the database, in SQL; it ends with a semicolon ;
--   --         starts a comment: the database ignores the rest of the line
--   'text'     text values stand in single quotes; "names" in double quotes are column names
--   NULL       the database's mark for "no value here", such as the delivery date of an
--              order that has not arrived ('NULL: the value that is not there' goes deeper)


-- 1. Pick three columns of the table orders, and show only 3 rows.
--    Without ORDER BY, WHICH 3 rows come back is not promised: it is whatever is read first.
SELECT order_id, order_status, order_purchase_timestamp
FROM orders
LIMIT 3;

-- A column can be computed, and AS gives it a name (an "alias").
SELECT order_id, price, freight_value, price + freight_value AS total
FROM order_items
LIMIT 3;


-- 2. WHERE keeps the rows for which the test is true. Text is compared exactly,
--    capital letters included: 'Delivered' finds 0 rows, 'delivered' finds 96,478.
SELECT count(*) FROM orders WHERE order_status = 'Delivered';
SELECT count(*) FROM orders WHERE order_status = 'delivered';

-- Several tests are joined with AND (both must be true) and OR (one is enough).
-- IN (...) is a short way to write several ORs; BETWEEN a AND b includes both ends.
SELECT count(*)
FROM order_items
WHERE price BETWEEN 100 AND 200
  AND seller_id IN ('53243585a1d6dc2643021fd1853d8905', '7e93a43ef30c4f03f38b393420bc753a');


-- 3. Three ways to count, three different answers from the same table:
--    count(*)                    every row                         99,441
--    count(column)               the rows where the column is NOT NULL: orders that have a
--                                delivery date                      96,476
--    count(DISTINCT column)      the different values, each once: different people (in
--                                customers)                         96,096
SELECT count(*) AS all_orders,
       count(order_delivered_customer_date) AS orders_with_delivery_date
FROM orders;

SELECT count(*) AS customer_ids,
       count(DISTINCT customer_unique_id) AS people
FROM customers;


-- 4. GROUP BY: one answer row per value of order_status, and count(*) counts the rows of
--    each group. Every column in SELECT must be either in GROUP BY or inside an aggregate
--    function (count, sum, avg, min, max): otherwise one group would need many values.
SELECT order_status, count(*) AS orders
FROM orders
GROUP BY order_status;


-- 5. WHERE and HAVING in one query.
--    WHERE  works on ROWS, before grouping:   only the payments by credit card
--    HAVING works on GROUPS, after grouping:  only the numbers of instalments used by
--                                             more than 5,000 payments
SELECT payment_installments, count(*) AS payments
FROM order_payments
WHERE payment_type = 'credit_card'
GROUP BY payment_installments
HAVING count(*) > 5000
ORDER BY payment_installments;


-- 6. ORDER BY sorts (DESC: biggest first; ASC, the default: smallest first). LIMIT keeps the
--    first rows AFTER sorting: here the 5 states with the most orders. ORDER BY may use the
--    alias "orders", because SELECT has already run when the rows are sorted.
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
ORDER BY orders DESC
LIMIT 5;


-- 7. Dividing whole numbers. count() gives whole numbers (type bigint), and in PostgreSQL a
--    whole number divided by a whole number is a whole number: the part after the point is
--    dropped. 96,476 / 99,441 is 0.97..., which becomes 0, and 0 * 100 is 0.
SELECT count(order_delivered_customer_date) / count(*) * 100 AS wrong_percent,
       100 * count(order_delivered_customer_date) / count(*) AS rounded_down_percent,
       round(100.0 * count(order_delivered_customer_date) / count(*), 2) AS percent
FROM orders;
-- 100.0 is a decimal number, so the whole calculation becomes decimal: 97.02.
-- The same with ::numeric (turn a value into an exact decimal number): count(*)::numeric
