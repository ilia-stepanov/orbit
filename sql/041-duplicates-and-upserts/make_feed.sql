-- make_feed.sql: make up the "order feed" of 'Duplicates and upserts', from the real orders.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/make_feed.sql
--
-- It takes a few seconds. It only READS the shop's tables. It writes into a schema of its own,
-- sync041 (a schema is a folder of tables inside a database), which it deletes and creates
-- again, so you can run it as often as you like. To remove everything this iteration made:
--
--     docker exec orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA IF EXISTS sync041 CASCADE;"
--
-- Why made up: the shop's data has no duplicates. Every order is one clean row. A real
-- company receives its orders differently: the order system sends a MESSAGE every time an
-- order changes (created, approved, shipped, delivered), and the receiving side stores every
-- message. This file builds such a feed honestly from the real timestamps of every order:
--
-- What this file does:
--   1. For every order it writes one VERSION per step that really happened, using the order's
--      own timestamps: created (purchase time), approved, handed to the carrier, delivered.
--      Version 1 is "created", with no later dates; each next version fills in one more date.
--      The LAST version of every order is exactly the order's real row in the table orders.
--   2. It gives every version the time it was sent (sent_at): the latest date known so far.
--   3. It stores the versions in the order they arrive. Two made-up troubles of real feeds:
--      - about 1% of the orders: the second-to-last version is delayed and arrives after
--        everything else (it was sent earlier, but arrives later);
--      - about 2% of all messages arrive TWICE (the sender did not get a confirmation and sent
--        again): a second, identical copy arrives at the very end.
--   4. It prints how many messages, orders and copies the feed holds.
--
-- Words used below:
--   feed_id        a number given to every message when it arrives: 1, 2, 3, ... It tells the
--                  order of ARRIVAL, not the order in which things happened.
--   version        the number the order system gives to each version of one order: 1, 2, 3.
--   sent_at        when the order system sent the message.
--   GENERATED ALWAYS AS IDENTITY   the database fills the column with 1, 2, 3, ... by itself
--   greatest(a, b, c)   the largest of the values, ignoring NULLs
--   md5(text)      a hash: turns a text into 32 hexadecimal characters that look random but
--                  are always the same for the same text. Used here to pick "random" orders
--                  that are the same on every run: get_byte(decode(md5(x), 'hex'), 0) is the
--                  first byte of the hash, a number from 0 to 255.

\set ON_ERROR_STOP on
\timing off
BEGIN;

DROP SCHEMA IF EXISTS sync041 CASCADE;
CREATE SCHEMA sync041;

-- Step 1. The steps of every order, one row per step that has a date. UNION ALL puts the rows
-- of the four SELECTs one under another. A step whose date is NULL never happened: skipped.
CREATE TEMP TABLE steps AS
SELECT order_id, 1 AS step, 'created' AS step_status FROM orders
UNION ALL
SELECT order_id, 2, 'approved' FROM orders WHERE order_approved_at IS NOT NULL
UNION ALL
SELECT order_id, 3, 'shipped' FROM orders WHERE order_delivered_carrier_date IS NOT NULL
UNION ALL
SELECT order_id, 4, 'delivered' FROM orders WHERE order_delivered_customer_date IS NOT NULL;

-- Step 1, continued. Each step becomes a version of the order: the dates of the steps reached
-- so far are filled in, the later ones are NULL. The version number counts the steps that
-- happened up to this one. The last version gets the order's real status, so that it is
-- exactly the real row (for example a canceled order: created, then canceled).
CREATE TEMP TABLE versions AS
WITH counted AS (
    SELECT s.step, s.step_status, o.*,
           -- how many steps this order has: 1 for "created", plus one per known date
           1 + (o.order_approved_at IS NOT NULL)::int
             + (o.order_delivered_carrier_date IS NOT NULL)::int
             + (o.order_delivered_customer_date IS NOT NULL)::int AS versions,
           -- the version number of this step: the steps that happened up to and including it
           1 + (s.step >= 2 AND o.order_approved_at IS NOT NULL)::int
             + (s.step >= 3 AND o.order_delivered_carrier_date IS NOT NULL)::int
             + (s.step >= 4 AND o.order_delivered_customer_date IS NOT NULL)::int AS version
    FROM steps AS s
    JOIN orders AS o ON o.order_id = s.order_id
)
SELECT order_id, version, versions,
       customer_id,
       CASE WHEN version = versions THEN order_status ELSE step_status END AS order_status,
       order_purchase_timestamp,
       CASE WHEN step >= 2 THEN order_approved_at END AS order_approved_at,
       CASE WHEN step >= 3 THEN order_delivered_carrier_date END AS order_delivered_carrier_date,
       CASE WHEN step >= 4 THEN order_delivered_customer_date END AS order_delivered_customer_date,
       order_estimated_delivery_date,
       -- Step 2: sent when the latest date known so far happened
       greatest(order_purchase_timestamp,
                CASE WHEN step >= 2 THEN order_approved_at END,
                CASE WHEN step >= 3 THEN order_delivered_carrier_date END,
                CASE WHEN step >= 4 THEN order_delivered_customer_date END) AS sent_at,
       -- when the last version of this order was sent (for choosing the delayed ones below)
       greatest(order_purchase_timestamp, order_approved_at,
                order_delivered_carrier_date, order_delivered_customer_date) AS last_sent_at
FROM counted;

-- Step 3. Mark the troubles. Delayed: the second-to-last version of about 1% of the orders
-- (3 of 256 values of a byte of the hash), but only when it was sent strictly earlier than the
-- last version, so that "newest sent_at" can still tell them apart. Repeated: about 2% of all
-- messages (5 of 256).
ALTER TABLE versions ADD COLUMN delayed boolean, ADD COLUMN repeated boolean;
UPDATE versions SET
    delayed = version = versions - 1
              AND sent_at < last_sent_at
              AND get_byte(decode(md5(order_id), 'hex'), 1) < 3,
    repeated = get_byte(decode(md5(order_id || '/' || version), 'hex'), 0) < 5;

-- The feed table: what the receiving side stored, one row per message that arrived.
CREATE TABLE sync041.order_feed (
    feed_id                       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    order_id                      text NOT NULL,
    version                       integer NOT NULL,
    sent_at                       timestamp NOT NULL,
    customer_id                   text NOT NULL,
    order_status                  text NOT NULL,
    order_purchase_timestamp      timestamp NOT NULL,
    order_approved_at             timestamp,
    order_delivered_carrier_date  timestamp,
    order_delivered_customer_date timestamp,
    order_estimated_delivery_date timestamp NOT NULL
);

-- Step 3, continued: the messages arrive in three waves, and feed_id counts them in that order.
-- Wave 1: every message on time, in the order it was sent.
INSERT INTO sync041.order_feed (order_id, version, sent_at, customer_id, order_status,
    order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
    order_delivered_customer_date, order_estimated_delivery_date)
SELECT order_id, version, sent_at, customer_id, order_status,
       order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
       order_delivered_customer_date, order_estimated_delivery_date
FROM versions WHERE NOT delayed
ORDER BY sent_at, order_id, version;

-- Wave 2: the delayed messages, after everything else.
INSERT INTO sync041.order_feed (order_id, version, sent_at, customer_id, order_status,
    order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
    order_delivered_customer_date, order_estimated_delivery_date)
SELECT order_id, version, sent_at, customer_id, order_status,
       order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
       order_delivered_customer_date, order_estimated_delivery_date
FROM versions WHERE delayed
ORDER BY sent_at, order_id, version;

-- Wave 3: the second copies of the repeated messages, identical except for feed_id.
INSERT INTO sync041.order_feed (order_id, version, sent_at, customer_id, order_status,
    order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
    order_delivered_customer_date, order_estimated_delivery_date)
SELECT order_id, version, sent_at, customer_id, order_status,
       order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,
       order_delivered_customer_date, order_estimated_delivery_date
FROM versions WHERE repeated
ORDER BY sent_at, order_id, version;

COMMIT;

-- The statistics the planner uses to choose how to run queries (see 'Indexes and query plans').
ANALYZE sync041.order_feed;

-- Step 4. What the feed holds.
SELECT count(*)                                         AS messages,
       count(DISTINCT order_id)                         AS orders,
       count(DISTINCT (order_id, version))              AS different_versions,
       count(*) - count(DISTINCT (order_id, version))   AS second_copies,
       round(count(*)::numeric / count(DISTINCT order_id), 2) AS messages_per_order
FROM sync041.order_feed;
