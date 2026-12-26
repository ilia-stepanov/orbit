-- Iteration 'Indexes and query plans': the slow query by hand, in psql.
--
-- Run it all at once (from the project folder, ~/orbit):
--     docker exec -i orbit-postgres psql -U orbit -d orbit < labs/016-indexes-and-query-plans/by_hand.sql
-- or open psql (docker exec -it orbit-postgres psql -U orbit -d orbit) and paste one step at a time.
--
-- What it does:
--     1. Shows the plan of the slow query without running it (EXPLAIN).
--     2. Runs it and shows what really happened (EXPLAIN ANALYZE): rows, pages, milliseconds.
--     3. Creates an index on the zip code, and runs step 2 again.
--     4. Shows a trap: the same filter with a cast (::integer) cannot use the index.
--     5. Drops the index again, so the database is as it was.
--
-- Words used below:
--     EXPLAIN          shows the query plan: the steps the database chose to answer the query
--     ANALYZE          (inside EXPLAIN) really runs the query and adds what happened; careful:
--                      on an INSERT, UPDATE or DELETE it really changes the data
--     BUFFERS          counts the 8 kB pages the query touched: "hit" were in PostgreSQL's own
--                      memory, "read" had to be asked from the operating system
--     index            a sorted list of one column's values with the address of each row, kept
--                      in a tree (a B-tree), like the index at the back of a book
--     \timing on       a psql command: print how long each command took

\timing on

-- Step 1. The plan only. Nothing is run, so this is instant even on a huge table.
-- Read it from the bottom (the innermost step) to the top.
EXPLAIN
SELECT avg(geolocation_lat), avg(geolocation_lng)
FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

-- Step 2. Run it, and show the real rows, pages and time next to the estimates.
EXPLAIN (ANALYZE, BUFFERS)
SELECT avg(geolocation_lat), avg(geolocation_lng)
FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

-- Step 3. An index on the zip code (a B-tree, the default kind). It takes about a second.
-- The name starts with lab016_ so that it is easy to recognise and to drop.
CREATE INDEX lab016_geo_zip ON geolocation (geolocation_zip_code_prefix);

EXPLAIN (ANALYZE, BUFFERS)
SELECT avg(geolocation_lat), avg(geolocation_lng)
FROM geolocation
WHERE geolocation_zip_code_prefix = '01037';

-- Step 4. The trap: the cast ::integer turns every zip code into a number before comparing.
-- The index holds the text values, not numbers, so the database must read the whole table.
EXPLAIN
SELECT avg(geolocation_lat), avg(geolocation_lng)
FROM geolocation
WHERE geolocation_zip_code_prefix::integer = 1037;

-- Step 5. Undo: drop the index. (Reloading the shop with `python -m orbit.data.shop_db` would
-- also delete it, together with the tables.)
DROP INDEX lab016_geo_zip;
