-- practice_4_upsert_and_diff.sql: load today's batch into yesterday's table, and list what changed.
--
-- How to run it, from the project folder (~/orbit), after make_feed.sql and
-- practice_2_keep_latest.sql (which made sync041.orders_latest, today's batch):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/practice_4_upsert_and_diff.sql
--
-- It writes only into the schema sync041. One command fails ON PURPOSE.
--
-- The story: the warehouse keeps one row per order in sync041.orders. Last time it was filled
-- was on 1 August 2018: it holds every order as it looked then. Today's batch,
-- sync041.orders_latest, holds every order as it looks now. Load the batch so that new orders
-- are inserted, changed orders are updated, and unchanged orders are not touched.
--
-- What this file does:
--   1. Builds sync041.orders as it was on 2018-08-01: the newest version of every order among
--      the messages sent before that day. Keeps a copy, sync041.orders_0801, for the diff.
--   2. Tries to upsert the raw feed, with its many versions per order: refused.
--   3. Upserts today's batch with INSERT ... ON CONFLICT, and counts inserts and updates.
--      Runs it a second time: nothing left to do.
--   4. Puts the table back to 1 August, adds one made-up test order that is in no batch, and
--      does the same load with MERGE, which also deletes the test order.
--   5. Lists what changed between 1 August and now (a table diff), and checks the loaded table
--      against the shop's orders both ways.
--
-- Words used below:
--   upsert         update the row if its key is there, insert it if not
--   EXCLUDED       inside ON CONFLICT: the row that was proposed for insertion (the new one)
--   IS DISTINCT FROM   "are these different?", where NULL counts as an ordinary value
--   RETURNING      makes INSERT, UPDATE, DELETE or MERGE send back a row for each row it
--                  changed; old.x is the value before the change, new.x after it (PostgreSQL 18+)
--   WITH done AS (INSERT ... RETURNING ...) SELECT ... FROM done
--                  a CTE that changes data: the outer SELECT reads what the INSERT returned
--   MERGE          compares a source with a target, row by row, and inserts, updates or deletes
--   merge_action() inside MERGE's RETURNING: 'INSERT', 'UPDATE' or 'DELETE'
--   FULL JOIN      keeps matched pairs and the unmatched rows of BOTH sides ('Joins and their
--                  traps'): a NULL key on one side means the row is missing there

\pset footer off

-- 1. Yesterday's table.
\echo '=== 1. The warehouse table as it was on 2018-08-01 ==='
DROP TABLE IF EXISTS sync041.orders, sync041.orders_0801;
CREATE TABLE sync041.orders (LIKE orders INCLUDING ALL);   -- same columns, same primary key
INSERT INTO sync041.orders
SELECT DISTINCT ON (order_id)
       order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at,
       order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed
WHERE sent_at < '2018-08-01'
ORDER BY order_id, version DESC, feed_id DESC;
CREATE TABLE sync041.orders_0801 AS TABLE sync041.orders;

-- 2. Upsert the raw feed, several versions per order: PostgreSQL refuses to change one row
-- twice in one command. Deduplicate first.
\echo '=== 2. Upsert the raw feed (fails on purpose) ==='
INSERT INTO sync041.orders AS t
SELECT order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at,
       order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date
FROM sync041.order_feed
ON CONFLICT (order_id) DO UPDATE SET order_status = EXCLUDED.order_status;

-- 3. The upsert, with INSERT ... ON CONFLICT. The WHERE skips the rows that did not change.
\echo '=== 3. Upsert today''s batch with INSERT ... ON CONFLICT ==='
-- question: Load today's orders into the warehouse: insert the new ones, update the changed ones,
--           leave the unchanged ones alone.
-- query: upsert_on_conflict
WITH done AS (
    INSERT INTO sync041.orders AS t
    SELECT * FROM sync041.orders_latest
    ON CONFLICT (order_id) DO UPDATE SET
        customer_id = EXCLUDED.customer_id,
        order_status = EXCLUDED.order_status,
        order_purchase_timestamp = EXCLUDED.order_purchase_timestamp,
        order_approved_at = EXCLUDED.order_approved_at,
        order_delivered_carrier_date = EXCLUDED.order_delivered_carrier_date,
        order_delivered_customer_date = EXCLUDED.order_delivered_customer_date,
        order_estimated_delivery_date = EXCLUDED.order_estimated_delivery_date
    WHERE (t.customer_id, t.order_status, t.order_purchase_timestamp, t.order_approved_at,
           t.order_delivered_carrier_date, t.order_delivered_customer_date,
           t.order_estimated_delivery_date)
          IS DISTINCT FROM
          (EXCLUDED.customer_id, EXCLUDED.order_status, EXCLUDED.order_purchase_timestamp,
           EXCLUDED.order_approved_at, EXCLUDED.order_delivered_carrier_date,
           EXCLUDED.order_delivered_customer_date, EXCLUDED.order_estimated_delivery_date)
    RETURNING old.order_status AS old_status, new.order_status AS new_status
)
SELECT CASE WHEN old_status IS NULL THEN 'inserted' ELSE 'updated' END AS action,
       count(*) AS rows
FROM done GROUP BY 1 ORDER BY 1;

\echo '=== 3b. The same upsert a second time: nothing changes ==='
INSERT INTO sync041.orders AS t
SELECT * FROM sync041.orders_latest
ON CONFLICT (order_id) DO UPDATE SET
    customer_id = EXCLUDED.customer_id,
    order_status = EXCLUDED.order_status,
    order_purchase_timestamp = EXCLUDED.order_purchase_timestamp,
    order_approved_at = EXCLUDED.order_approved_at,
    order_delivered_carrier_date = EXCLUDED.order_delivered_carrier_date,
    order_delivered_customer_date = EXCLUDED.order_delivered_customer_date,
    order_estimated_delivery_date = EXCLUDED.order_estimated_delivery_date
WHERE (t.customer_id, t.order_status, t.order_purchase_timestamp, t.order_approved_at,
       t.order_delivered_carrier_date, t.order_delivered_customer_date,
       t.order_estimated_delivery_date)
      IS DISTINCT FROM
      (EXCLUDED.customer_id, EXCLUDED.order_status, EXCLUDED.order_purchase_timestamp,
       EXCLUDED.order_approved_at, EXCLUDED.order_delivered_carrier_date,
       EXCLUDED.order_delivered_customer_date, EXCLUDED.order_estimated_delivery_date);

-- 4. Back to 1 August, plus one test order that no batch contains, then the same with MERGE.
\echo '=== 4. The same load with MERGE, which also deletes what the batch does not have ==='
TRUNCATE sync041.orders;
INSERT INTO sync041.orders TABLE sync041.orders_0801;
INSERT INTO sync041.orders
VALUES ('test-order-made-by-hand', '00012a2ce6f8dcda20d059ce98491703', 'created',
        '2018-07-31 12:00', NULL, NULL, NULL, '2018-08-20');

-- question: Make the warehouse's orders exactly equal to today's full batch: insert, update and
--           delete, in one command.
-- query: merge_full_sync
WITH done AS (
    MERGE INTO sync041.orders AS t
    USING sync041.orders_latest AS s
    ON t.order_id = s.order_id
    WHEN MATCHED AND (t.customer_id, t.order_status, t.order_purchase_timestamp,
                      t.order_approved_at, t.order_delivered_carrier_date,
                      t.order_delivered_customer_date, t.order_estimated_delivery_date)
                     IS DISTINCT FROM
                     (s.customer_id, s.order_status, s.order_purchase_timestamp,
                      s.order_approved_at, s.order_delivered_carrier_date,
                      s.order_delivered_customer_date, s.order_estimated_delivery_date) THEN
        UPDATE SET customer_id = s.customer_id,
                   order_status = s.order_status,
                   order_purchase_timestamp = s.order_purchase_timestamp,
                   order_approved_at = s.order_approved_at,
                   order_delivered_carrier_date = s.order_delivered_carrier_date,
                   order_delivered_customer_date = s.order_delivered_customer_date,
                   order_estimated_delivery_date = s.order_estimated_delivery_date
    WHEN NOT MATCHED BY TARGET THEN
        INSERT VALUES (s.order_id, s.customer_id, s.order_status, s.order_purchase_timestamp,
                       s.order_approved_at, s.order_delivered_carrier_date,
                       s.order_delivered_customer_date, s.order_estimated_delivery_date)
    WHEN NOT MATCHED BY SOURCE THEN
        DELETE
    RETURNING merge_action() AS action, t.order_id,
              old.order_status AS old_status, new.order_status AS new_status
)
SELECT action, count(*) AS rows FROM done GROUP BY action ORDER BY action;

-- 5. What changed between 1 August and now, per order, and in which columns.
\echo '=== 5. The diff: what changed since 2018-08-01 ==='
-- question: List every order that was added, removed or changed between two versions of the
--           orders table, and which columns changed.
-- query: table_diff
CREATE TEMP TABLE diff AS
SELECT coalesce(n.order_id, o.order_id) AS order_id,
       CASE WHEN o.order_id IS NULL THEN 'added'
            WHEN n.order_id IS NULL THEN 'removed'
            ELSE 'changed' END AS change,
       -- for a changed order: the names of the columns that differ, glued with ', '
       -- (concat_ws skips the NULLs that the CASEs give for equal columns)
       CASE WHEN o.order_id IS NOT NULL AND n.order_id IS NOT NULL THEN concat_ws(', ',
           CASE WHEN o.order_status IS DISTINCT FROM n.order_status THEN 'status' END,
           CASE WHEN o.order_approved_at IS DISTINCT FROM n.order_approved_at THEN 'approved' END,
           CASE WHEN o.order_delivered_carrier_date IS DISTINCT FROM n.order_delivered_carrier_date
                THEN 'to_carrier' END,
           CASE WHEN o.order_delivered_customer_date IS DISTINCT FROM n.order_delivered_customer_date
                THEN 'delivered' END) ELSE '' END AS changed_columns
FROM sync041.orders_0801 AS o
FULL JOIN sync041.orders AS n ON n.order_id = o.order_id
WHERE o.order_id IS NULL
   OR n.order_id IS NULL
   OR (o.order_status, o.order_approved_at, o.order_delivered_carrier_date,
       o.order_delivered_customer_date)
      IS DISTINCT FROM
      (n.order_status, n.order_approved_at, n.order_delivered_carrier_date,
       n.order_delivered_customer_date);

SELECT change, changed_columns, count(*) AS orders
FROM diff GROUP BY change, changed_columns ORDER BY orders DESC;

\echo '=== The loaded table against the shop''s orders, both ways ==='
SELECT (SELECT count(*) FROM sync041.orders) AS rows,
       (SELECT count(*) FROM (TABLE sync041.orders EXCEPT TABLE orders) AS a) AS not_in_orders,
       (SELECT count(*) FROM (TABLE orders EXCEPT TABLE sync041.orders) AS b) AS missing;
