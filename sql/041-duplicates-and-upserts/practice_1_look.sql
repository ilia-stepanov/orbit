-- practice_1_look.sql: look at the feed, and count its duplicates.
--
-- How to run it, from the project folder (~/orbit), after make_feed.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/practice_1_look.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Shows every message that arrived for one order, in the order they arrived.
--   2. Counts the EXACT duplicates: messages that are equal in every column except feed_id.
--   3. Counts the KEY duplicates: orders that appear in more than one message.
--
-- Words used below:
--   feed_id     the number given to a message when it arrived (1, 2, 3, ...): arrival order
--   version     the number the order system gave to this version of the order (1, 2, 3, ...)
--   sent_at     when the order system sent the message
--   DISTINCT    keep each different row once; two NULLs count as equal here
--   exact duplicate   two rows equal in every column that carries meaning
--   key duplicate     two rows with the same key (order_id) but possibly different values

\pset footer off

-- 1. One order, every message, in arrival order. Version 3 was sent before version 4 but
-- arrived much later (feed_id 392408), and version 4 arrived twice (261815 and 398011).
\echo '=== 1. The messages of one order, in the order they arrived ==='
SELECT feed_id, version, sent_at, order_status,
       order_approved_at::date            AS approved,
       order_delivered_carrier_date::date AS to_carrier,
       order_delivered_customer_date::date AS delivered
FROM sync041.order_feed
WHERE order_id = '00e1426d4c79f2e022570012c1ff57ed'
ORDER BY feed_id;

-- 2. Exact duplicates. Every column except feed_id, which is different by construction.
-- question: How many messages of the order feed are exact copies of another message?
-- query: exact_copies
SELECT count(*) AS messages,
       (SELECT count(*) FROM (
            SELECT DISTINCT order_id, version, sent_at, customer_id, order_status,
                   order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
                   order_delivered_customer_date, order_estimated_delivery_date
            FROM sync041.order_feed) AS d) AS different_messages
FROM sync041.order_feed;

-- 3. Key duplicates: how many orders have more than one message, and the most messages
-- for one order. GROUP BY puts the messages of each order together; HAVING keeps the groups
-- with more than one ('SELECT and the order of execution').
\echo '=== 3. Orders with more than one message ==='
-- question: Which orders appear more than once in the order feed, and how often?
-- query: key_duplicates
SELECT count(*) AS orders_with_several_messages,
       max(messages) AS most_messages_for_one_order
FROM (SELECT order_id, count(*) AS messages
      FROM sync041.order_feed
      GROUP BY order_id
      HAVING count(*) > 1) AS several;
