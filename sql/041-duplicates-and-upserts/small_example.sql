-- small_example.sql: the four-order example of the theory, to run and change by hand.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/041-duplicates-and-upserts/small_example.sql
--
-- It uses only TEMPORARY tables (they disappear when psql ends), so nothing stays behind.
-- Two commands fail ON PURPOSE.
--
-- What this file does:
--   1. Makes a tiny warehouse table (3 orders) and a tiny batch (3 orders: one changed, one
--      the same, one new; one order of the warehouse is missing from the batch).
--   2. Upserts the batch with INSERT ... ON CONFLICT, and shows old and new values per row.
--   3. Starts again and does the same with MERGE, which can also delete the missing order.
--   4. Shows what happens when the batch has the same order twice.
--   5. Shows ON CONFLICT DO SELECT, new in PostgreSQL 19: "insert, or give me the row that is
--      already there".
--
-- Words used below:
--   upsert         update the row if its key is there, insert it if not
--   EXCLUDED       inside ON CONFLICT: the row that was proposed for insertion
--   IS DISTINCT FROM   "are these different?", where NULL counts as an ordinary value
--   RETURNING old.x, new.x   send back the value before and after the change of every row
--   merge_action() inside MERGE: which action was taken for the row

\pset footer off
\pset null '(null)'

-- 1. The warehouse and the batch.
CREATE TEMP TABLE wh (order_id text PRIMARY KEY, status text NOT NULL, delivered date);
INSERT INTO wh VALUES ('A1', 'created', NULL), ('A2', 'shipped', NULL), ('A3', 'delivered', '2018-08-02');
CREATE TEMP TABLE batch (order_id text, status text, delivered date);
INSERT INTO batch VALUES ('A1', 'shipped', NULL), ('A2', 'shipped', NULL), ('A4', 'created', NULL);

-- 2. INSERT ... ON CONFLICT: insert A4, update A1, skip A2 (unchanged); A3 is not in the
-- batch, and an INSERT never deletes, so A3 stays.
\echo '=== 2. INSERT ... ON CONFLICT ==='
INSERT INTO wh AS t SELECT * FROM batch
ON CONFLICT (order_id) DO UPDATE
    SET status = EXCLUDED.status, delivered = EXCLUDED.delivered
    WHERE (t.status, t.delivered) IS DISTINCT FROM (EXCLUDED.status, EXCLUDED.delivered)
RETURNING new.order_id, old.status AS old_status, new.status AS new_status;
TABLE wh ORDER BY order_id;

-- 3. MERGE: the same, and WHEN NOT MATCHED BY SOURCE deletes A3, which the batch lacks.
\echo '=== 3. MERGE, from the same starting table ==='
TRUNCATE wh;
INSERT INTO wh VALUES ('A1', 'created', NULL), ('A2', 'shipped', NULL), ('A3', 'delivered', '2018-08-02');
MERGE INTO wh AS t
USING batch AS s ON t.order_id = s.order_id
WHEN MATCHED AND (t.status, t.delivered) IS DISTINCT FROM (s.status, s.delivered) THEN
    UPDATE SET status = s.status, delivered = s.delivered
WHEN NOT MATCHED BY TARGET THEN
    INSERT VALUES (s.order_id, s.status, s.delivered)
WHEN NOT MATCHED BY SOURCE THEN
    DELETE
RETURNING merge_action() AS action, t.order_id, old.status AS old_status, new.status AS new_status;
TABLE wh ORDER BY order_id;

-- 4. The batch holds A1 twice: both commands refuse to change one row twice.
\echo '=== 4. The same order twice in one batch (both fail on purpose) ==='
INSERT INTO batch VALUES ('A1', 'delivered', '2018-08-05');
INSERT INTO wh AS t SELECT * FROM batch
ON CONFLICT (order_id) DO UPDATE SET status = EXCLUDED.status, delivered = EXCLUDED.delivered;
MERGE INTO wh AS t USING batch AS s ON t.order_id = s.order_id
WHEN MATCHED THEN UPDATE SET status = s.status, delivered = s.delivered;

-- 5. ON CONFLICT DO SELECT (PostgreSQL 19): insert A9 if it is new; for A1, which exists,
-- change nothing and return the row that is there. Also called "get or create".
\echo '=== 5. ON CONFLICT DO SELECT ==='
INSERT INTO wh VALUES ('A1', 'created', NULL), ('A9', 'created', NULL)
ON CONFLICT (order_id) DO SELECT
RETURNING order_id, status, old.order_id IS NULL AS was_inserted;
