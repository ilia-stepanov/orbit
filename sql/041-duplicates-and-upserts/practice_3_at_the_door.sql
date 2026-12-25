-- practice_3_at_the_door.sql: delete the copies in the feed, and refuse new copies at the door.
--
-- How to run it, from the project folder (~/orbit), after make_feed.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/practice_3_at_the_door.sql
--
-- It changes sync041.order_feed: it deletes the second copies and adds a unique constraint.
-- Run make_feed.sql again to get the feed back as it was. The shop's tables are not touched.
-- Two commands below fail ON PURPOSE (psql prints ERROR and goes on with the next command).
--
-- What this file does:
--   1. Tries to add the rule "one message per (order_id, version)": PostgreSQL refuses,
--      because copies are there, and names one of them.
--   2. Deletes every copy in place, keeping the first one that arrived.
--   3. Adds the rule again: now it works.
--   4. Lets the sender send the last 1,000 messages again: a plain INSERT is refused,
--      INSERT ... ON CONFLICT DO NOTHING quietly skips all of them.
--
-- Words used below:
--   unique constraint   a rule that no two rows have the same values in these columns;
--                  PostgreSQL keeps it with a unique index ('Indexes and query plans')
--   DELETE ... USING    a DELETE that may look at another table (here: the same table under
--                  a second name) to decide which rows to delete
--   ON CONFLICT DO NOTHING   "insert, but where a row with the same unique values is already
--                  there, skip this row instead of failing"

\pset footer off

-- 1. Fails: the feed holds 7,768 second copies.
\echo '=== 1. Add the rule while copies are there (fails on purpose) ==='
ALTER TABLE sync041.order_feed
    ADD CONSTRAINT one_message_per_version UNIQUE (order_id, version);

-- 2. Delete the copies. A row f is deleted when another row g of the same order and version
-- arrived earlier (a smaller feed_id). So of every group of copies, the first one stays.
\echo '=== 2. Delete the copies, keep the first arrival ==='
-- question: The feed holds exact copies of some messages. Delete them and keep one of each.
-- query: delete_copies
DELETE FROM sync041.order_feed AS f
USING sync041.order_feed AS g
WHERE g.order_id = f.order_id
  AND g.version = f.version
  AND g.feed_id < f.feed_id;

-- 3. Now the rule can be added.
\echo '=== 3. Add the rule again ==='
ALTER TABLE sync041.order_feed
    ADD CONSTRAINT one_message_per_version UNIQUE (order_id, version);

-- 4. The sender sends its last 1,000 messages again.
\echo '=== 4a. The same 1,000 messages again, plain INSERT (fails on purpose) ==='
INSERT INTO sync041.order_feed (order_id, version, sent_at, customer_id, order_status,
    order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
    order_delivered_customer_date, order_estimated_delivery_date)
SELECT order_id, version, sent_at, customer_id, order_status,
       order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
       order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed
ORDER BY feed_id DESC
LIMIT 1000;

\echo '=== 4b. The same 1,000 messages again, with ON CONFLICT DO NOTHING ==='
-- question: Messages may arrive twice. Store each message once, without failing on a copy.
-- query: insert_skip_copies
INSERT INTO sync041.order_feed (order_id, version, sent_at, customer_id, order_status,
    order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
    order_delivered_customer_date, order_estimated_delivery_date)
SELECT order_id, version, sent_at, customer_id, order_status,
       order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
       order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed
ORDER BY feed_id DESC
LIMIT 1000
ON CONFLICT (order_id, version) DO NOTHING;

SELECT count(*) AS messages, count(DISTINCT (order_id, version)) AS different_versions
FROM sync041.order_feed;
