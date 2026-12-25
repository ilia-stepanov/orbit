-- practice_2_keep_latest.sql: keep only the newest version of every order.
--
-- How to run it, from the project folder (~/orbit), after make_feed.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/practice_2_keep_latest.sql
--
-- It reads the feed and writes one table, sync041.orders_latest (deleted and made again on
-- every run). The shop's own tables are only read.
--
-- What this file does:
--   1. Keeps one row per order in three ways that differ only in what "newest" means:
--      the message that arrived last, the one sent last, the one with the highest version.
--      It compares each result with the real orders table and counts the orders that came
--      out wrong. (We can check, because the last version of every order IS the real row.)
--   2. Writes the right way three times: DISTINCT ON, ROW_NUMBER, and NOT EXISTS.
--   3. Saves the result as sync041.orders_latest, with order_id as its primary key, and
--      checks it against the shop's orders table both ways with EXCEPT: 0 and 0.
--
-- Words used below:
--   DISTINCT ON (order_id)   PostgreSQL's "keep the first row of every order_id"; which row is
--                  first is decided by the ORDER BY, which must start with the same column
--   ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY version DESC)   a window function (see
--                  'Window functions: ranking'): numbers the rows of each order 1, 2, 3, ...
--                  in the given order, without merging them; we keep number 1
--   NOT EXISTS (...)   true when the query in brackets finds no row: "there is no newer
--                  version of this order" ('NULL: the value that is not there')
--   EXCEPT         the rows of the first query that are not in the second ('Joins and their
--                  traps'); empty both ways means the two results hold the same rows
--   CTE            a named step of a query: WITH name AS (...) ('CTEs, subqueries and views')

\pset footer off

-- 1. Three meanings of "newest". Each CTE keeps one row per order; the count says how many of
-- those rows are not exactly the order's real row.
\echo '=== 1. Orders that come out wrong, for each meaning of "newest" ==='
WITH by_arrival AS (            -- the message that arrived last
    SELECT DISTINCT ON (order_id) order_id, customer_id, order_status,
           order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
           order_delivered_customer_date, order_estimated_delivery_date
    FROM sync041.order_feed
    ORDER BY order_id, feed_id DESC
), by_sent_at AS (              -- the message sent last; if two were sent in the same second,
    SELECT DISTINCT ON (order_id) order_id, customer_id, order_status,   -- the later arrival
           order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
           order_delivered_customer_date, order_estimated_delivery_date
    FROM sync041.order_feed
    ORDER BY order_id, sent_at DESC, feed_id DESC
), by_version AS (              -- the highest version number given by the order system
    SELECT DISTINCT ON (order_id) order_id, customer_id, order_status,
           order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
           order_delivered_customer_date, order_estimated_delivery_date
    FROM sync041.order_feed
    ORDER BY order_id, version DESC, feed_id DESC
)
SELECT 'last arrived (feed_id)' AS newest_means,
       (SELECT count(*) FROM (TABLE by_arrival EXCEPT TABLE orders) AS w) AS wrong_orders
UNION ALL
SELECT 'last sent (sent_at, then feed_id)',
       (SELECT count(*) FROM (TABLE by_sent_at EXCEPT TABLE orders) AS w)
UNION ALL
SELECT 'highest version (version, then feed_id)',
       (SELECT count(*) FROM (TABLE by_version EXCEPT TABLE orders) AS w);

-- Why "last sent" is wrong for a few: this order was shipped and delivered in the same second,
-- so versions 3 and 4 have the same sent_at, and a second copy of version 3 arrived last.
\echo '=== One order where "last sent" picks the wrong version ==='
SELECT feed_id, version, sent_at, order_status
FROM sync041.order_feed
WHERE order_id = '383aa8b2724fe452d9ccd9934a8c628b'
ORDER BY feed_id;

-- 2. The right way, three times. All three give the same 99,441 rows.
\echo '=== 2. Keep the highest version: three ways, the same rows ==='
-- question: The order feed has several versions of each order. Keep only the latest one.
-- query: latest_distinct_on
CREATE TEMP TABLE latest_distinct_on AS
SELECT DISTINCT ON (order_id)
       order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at,
       order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed
ORDER BY order_id, version DESC, feed_id DESC;

-- The same with ROW_NUMBER: number the messages of each order, newest first, keep number 1.
-- query: latest_row_number
CREATE TEMP TABLE latest_row_number AS
SELECT order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at,
       order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
FROM (SELECT *,
             row_number() OVER (PARTITION BY order_id ORDER BY version DESC, feed_id DESC) AS rn
      FROM sync041.order_feed) AS numbered
WHERE rn = 1;

-- The same with NOT EXISTS: keep a message when no message of the same order is newer.
-- (version, feed_id) < (version, feed_id) compares the pairs like words in a dictionary:
-- first by version, and by feed_id only when the versions are equal.
-- query: latest_not_exists
CREATE TEMP TABLE latest_not_exists AS
SELECT order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at,
       order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed AS f
WHERE NOT EXISTS (
    SELECT 1 FROM sync041.order_feed AS newer
    WHERE newer.order_id = f.order_id
      AND (newer.version, newer.feed_id) > (f.version, f.feed_id)
);

SELECT (SELECT count(*) FROM latest_distinct_on) AS distinct_on_rows,
       (SELECT count(*) FROM latest_row_number) AS row_number_rows,
       (SELECT count(*) FROM latest_not_exists) AS not_exists_rows,
       (SELECT count(*) FROM (TABLE latest_distinct_on EXCEPT TABLE latest_row_number) AS x)
           + (SELECT count(*) FROM (TABLE latest_distinct_on EXCEPT TABLE latest_not_exists) AS y)
           AS rows_that_differ;

-- 3. Save the newest versions as a table with a primary key: the "batch" that practice 4
-- loads into the warehouse's table.
\echo '=== 3. sync041.orders_latest, checked against the real orders both ways ==='
DROP TABLE IF EXISTS sync041.orders_latest;
CREATE TABLE sync041.orders_latest (LIKE orders INCLUDING ALL);   -- same columns and key
INSERT INTO sync041.orders_latest TABLE latest_distinct_on;
SELECT (SELECT count(*) FROM sync041.orders_latest) AS rows,
       (SELECT count(*) FROM (TABLE sync041.orders_latest EXCEPT TABLE orders) AS a) AS not_in_orders,
       (SELECT count(*) FROM (TABLE orders EXCEPT TABLE sync041.orders_latest) AS b) AS missing;
