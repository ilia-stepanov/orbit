-- 02_fan_out.sql: the two classic accidents of joins, caused on purpose, and their fix.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/02_fan_out.sql
--
-- The file only reads: it changes nothing in the database. Part 1 makes PostgreSQL build
-- 15 million rows, so it takes about half a second; it only counts them, never prints them.
--
-- What this file does:
--   1. Accident 1, too many rows: customers joined to map positions by zip code. The join
--      key is not unique on the right side, so every customer is repeated many times.
--   2. Accident 2, revenue that grows: the payments, added up before and after a join with
--      the order items. Each payment is repeated once per item of its order.
--   3. The same accident on ONE order, where the payment exactly doubles.
--   4. A tempting fix that is wrong: sum(DISTINCT ...).
--   5. The real fix: bring both sides to one row per order BEFORE joining them.
--
-- Words used below:
--   fan-out       a join in which one row of a table meets several rows of the other, so it
--                 appears several times in the result
--   grain         what ONE row of a table or a result stands for: one order, one item, one
--                 payment. A number may only be added up at its own grain.
--   join key      the columns compared in ON, such as order_id
--   subquery      a query in brackets that works like a table for the rest of the query
--                 ('CTEs, subqueries and views' is about them)
--   GROUP BY / HAVING   (from 'SELECT and the order of execution') make one group per value;
--                 HAVING keeps only the groups for which its condition is true

\echo '=== 1. Accident 1: customers joined to map positions by zip code ==='
-- How many rows has each table? 99,441 customers; 1,000,163 map positions.
SELECT (SELECT count(*) FROM customers)   AS customers,
       (SELECT count(*) FROM geolocation) AS map_positions;

-- Is the zip code unique in geolocation? Count the zip codes that appear more than once.
-- (This is the check to run BEFORE every join: is the key unique on the side that you
-- think has one row per key?)
SELECT count(*)         AS zip_codes,
       count(*) FILTER (WHERE n > 1) AS zip_codes_repeated,   -- FILTER: count only these
       max(n)           AS most_rows_for_one_zip
FROM (SELECT geolocation_zip_code_prefix, count(*) AS n
      FROM geolocation
      GROUP BY geolocation_zip_code_prefix) AS per_zip;

-- The join: each customer meets every map position of their zip code. 15,083,455 rows
-- for 99,441 customers, about 152 rows per customer.
SELECT count(*) AS rows_after_join
FROM customers c
JOIN geolocation g ON g.geolocation_zip_code_prefix = c.customer_zip_code_prefix;

\echo '=== 2. Accident 2: revenue before and after joining the items ==='
-- The truth: all payments added up, at their own grain (one row per payment).
SELECT count(*) AS payments, sum(payment_value) AS paid
FROM order_payments;

-- Someone wants "revenue by product" and joins the items to the payments. The rows of the
-- result are now pairs (payment, item). A payment of an order with 3 items appears 3 times,
-- and sum() adds it 3 times. The total grows from 16.0 million to 20.3 million.
SELECT count(*) AS rows_after_join, sum(p.payment_value) AS paid_after_join
FROM order_payments p
JOIN order_items i ON i.order_id = p.order_id;

\echo '=== 3. One order: two items, one payment, and the payment doubles ==='
-- The order 0008288a... has two items of 49.90 (plus 13.37 delivery each) and one payment
-- of 126.54. After the join, the payment stands on both rows: added up, 253.08.
SELECT i.order_item_id, i.price, i.freight_value, p.payment_sequential, p.payment_value
FROM order_items i
JOIN order_payments p ON p.order_id = i.order_id
WHERE i.order_id = '0008288aa423d2a3f00fcb17cd7d8719';

SELECT sum(p.payment_value) AS paid_after_join          -- 253.08, twice the truth
FROM order_items i
JOIN order_payments p ON p.order_id = i.order_id
WHERE i.order_id = '0008288aa423d2a3f00fcb17cd7d8719';

\echo '=== 4. A wrong fix: sum(DISTINCT payment_value) ==='
-- DISTINCT inside sum() adds every different AMOUNT once. But two different orders can
-- pay the same amount (324 payments are exactly 50.00), and all but one of them are thrown
-- away too. The result is far too small.
SELECT sum(DISTINCT p.payment_value) AS wrong_total
FROM order_payments p
JOIN order_items i ON i.order_id = p.order_id;

\echo '=== 5. The fix: one row per order on each side, then join ==='
-- Each subquery brings its table to the grain "one row per order" with GROUP BY. Now
-- order_id is unique on both sides, and the join cannot repeat anything.
SELECT count(*)            AS orders,
       sum(p.paid)         AS paid,
       sum(i.items_price)  AS items_price
FROM (SELECT order_id, sum(payment_value) AS paid
      FROM order_payments GROUP BY order_id) AS p
JOIN (SELECT order_id, sum(price) AS items_price
      FROM order_items GROUP BY order_id) AS i
  ON i.order_id = p.order_id;
-- paid is now 15,846,280.17, not 16,008,872.12. Not a fan-out this time: the INNER JOIN
-- dropped the orders that are on only one side. 775 orders have payments but no items
-- (830 payments, 162,591.95); one order has items but no payment. Check it:
SELECT count(*) AS payments_of_orders_without_items, sum(p.payment_value) AS paid
FROM order_payments p
LEFT JOIN order_items i ON i.order_id = p.order_id
WHERE i.order_id IS NULL;
