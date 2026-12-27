-- one_merge.sql: can ONE MERGE close the old version and insert the new one? Try it.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/one_merge.sql
--
-- Everything happens in TEMPORARY tables inside transactions that are rolled back: nothing
-- stays. One of the three tries ends with an error ON PURPOSE.
--
-- What this file does:
--   1. A tiny type 2 table: person a lives in SP, person b in RJ, both current. A rule (a
--      partial unique index) allows only one current version per person.
--   2. A batch: a moves to SC, and c is a new person in MG.
--   3. Try 1: one MERGE, the batch fed in twice: once with the person's id to match (and close)
--      the current version, once with NULL as the id, which can never match, so those rows
--      fall into WHEN NOT MATCHED and insert the new versions. Closing rows come first.
--   4. Try 2: the same MERGE, but the inserting rows come first: the new current row of a
--      arrives while the old one is still current, and the rule refuses it.
--   5. Try 3: two statements, close (MERGE) then open (INSERT): the pattern orbit.star.scd uses.
--
-- Words used below:
--   MERGE                the command that joins a source to a target and, for each source
--                        row, runs the FIRST WHEN clause whose condition holds: at most one
--                        action per source row ('Duplicates and upserts')
--   partial unique index a unique index over only the rows where a condition holds, here
--                        "is_current": at most one current row per person
--   half-open            valid_from included, valid_to excluded

\echo '=== Try 1: one MERGE, closing rows first ==='
BEGIN;
CREATE TEMPORARY TABLE h (
    k serial PRIMARY KEY, person text, state text,
    valid_from timestamp, valid_to timestamp, is_current boolean
) ON COMMIT DROP;
CREATE UNIQUE INDEX ON h (person) WHERE is_current;
INSERT INTO h (person, state, valid_from, valid_to, is_current) VALUES
    ('a', 'SP', '2017-05-30', '9999-12-31', true),
    ('b', 'RJ', '2017-01-01', '9999-12-31', true);
CREATE TEMPORARY TABLE batch (person text, state text, valid_from timestamp) ON COMMIT DROP;
INSERT INTO batch VALUES ('a', 'SC', '2017-09-13'), ('c', 'MG', '2017-09-13');

MERGE INTO h AS t
USING (
    SELECT person AS match_id, * FROM batch                  -- to close a's current row
    UNION ALL
    SELECT NULL, * FROM batch WHERE person IN (SELECT person FROM h)   -- to insert a's new row
) AS s
ON t.person = s.match_id AND t.is_current
WHEN MATCHED THEN
    UPDATE SET valid_to = s.valid_from, is_current = false
WHEN NOT MATCHED THEN
    INSERT (person, state, valid_from, valid_to, is_current)
    VALUES (s.person, s.state, s.valid_from, '9999-12-31', true)
RETURNING merge_action() AS action, t.person, t.state, t.valid_from, t.valid_to, t.is_current;
SELECT person, state, valid_from, valid_to, is_current FROM h ORDER BY person, valid_from;
ROLLBACK;

\echo '=== Try 2: the same MERGE, inserting rows first (expect an error) ==='
BEGIN;
CREATE TEMPORARY TABLE h (
    k serial PRIMARY KEY, person text, state text,
    valid_from timestamp, valid_to timestamp, is_current boolean
) ON COMMIT DROP;
CREATE UNIQUE INDEX ON h (person) WHERE is_current;
INSERT INTO h (person, state, valid_from, valid_to, is_current) VALUES
    ('a', 'SP', '2017-05-30', '9999-12-31', true),
    ('b', 'RJ', '2017-01-01', '9999-12-31', true);
CREATE TEMPORARY TABLE batch (person text, state text, valid_from timestamp) ON COMMIT DROP;
INSERT INTO batch VALUES ('a', 'SC', '2017-09-13'), ('c', 'MG', '2017-09-13');

MERGE INTO h AS t
USING (
    SELECT NULL AS match_id, * FROM batch WHERE person IN (SELECT person FROM h)
    UNION ALL
    SELECT person, * FROM batch
) AS s
ON t.person = s.match_id AND t.is_current
WHEN MATCHED THEN
    UPDATE SET valid_to = s.valid_from, is_current = false
WHEN NOT MATCHED THEN
    INSERT (person, state, valid_from, valid_to, is_current)
    VALUES (s.person, s.state, s.valid_from, '9999-12-31', true);
ROLLBACK;

\echo '=== Try 3: close with MERGE, then open with INSERT, in one transaction ==='
BEGIN;
CREATE TEMPORARY TABLE h (
    k serial PRIMARY KEY, person text, state text,
    valid_from timestamp, valid_to timestamp, is_current boolean
) ON COMMIT DROP;
CREATE UNIQUE INDEX ON h (person) WHERE is_current;
INSERT INTO h (person, state, valid_from, valid_to, is_current) VALUES
    ('a', 'SP', '2017-05-30', '9999-12-31', true),
    ('b', 'RJ', '2017-01-01', '9999-12-31', true);
CREATE TEMPORARY TABLE batch (person text, state text, valid_from timestamp) ON COMMIT DROP;
INSERT INTO batch VALUES ('a', 'SC', '2017-09-13'), ('c', 'MG', '2017-09-13');

-- 1. close: the current version of every person in the batch whose state changed
MERGE INTO h AS t
USING batch AS s
ON t.person = s.person AND t.is_current
WHEN MATCHED AND t.state IS DISTINCT FROM s.state THEN
    UPDATE SET valid_to = s.valid_from, is_current = false;
-- 2. open: a new version for every person in the batch who has no current version now
--    (a, whose version was closed above, and c, who is new)
INSERT INTO h (person, state, valid_from, valid_to, is_current)
SELECT s.person, s.state, s.valid_from, '9999-12-31', true
FROM batch AS s
WHERE NOT EXISTS (SELECT 1 FROM h WHERE h.person = s.person AND h.is_current);
SELECT person, state, valid_from, valid_to, is_current FROM h ORDER BY person, valid_from;
ROLLBACK;
