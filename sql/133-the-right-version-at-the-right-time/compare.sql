-- compare.sql: five ways to find "the version of the customer at the time of the order".
--
-- How to run it, from the project folder (~/orbit), after build, keys, scd and as_of:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/133-the-right-version-at-the-right-time/compare.sql
--
-- It only reads, and writes only temporary tables (deleted when psql ends): nothing in the
-- database changes.
--
-- What this file does:
--   1. moments: one row per order item with its person and its moment of purchase.
--   2. Half-open range (valid_from <= t AND t < valid_to): the rule of orbit.star.as_of.
--      Compared with the fact table's customer_version_key: no difference.
--   3. LATERAL ... ORDER BY valid_from DESC LIMIT 1: the latest version that started at or
--      before t. On a history with no gaps and no overlaps: the same keys.
--   4. Closed range (BETWEEN valid_from AND valid_to, both ends included): every order placed
--      at the exact moment of a change finds TWO versions and is counted twice.
--   5. The day instead of the moment (the fact table's purchase_date_key): a person with two
--      addresses on one day gets the wrong version for the earlier order.
--   6. A broken copy of one person's history, with an overlap and then with a gap: what the
--      range join and LATERAL do with each.
--
-- Words used below:
--   version     one row of star.dim_customer_history: one address of one person, valid from
--               valid_from (included) to valid_to (excluded)
--   LATERAL     a subquery in FROM that may use the columns of the tables before it, so it runs
--               once per row ('Time, dates and missing days', 'Messy data in SQL')
--   fan-out     a row repeated once per partner it meets in a join ('Joins and their traps')

SET client_min_messages = warning;  -- hide the notices of DROP TABLE IF EXISTS
\echo '--- 1. moments: one row per order item, with its person and its moment of purchase'
DROP TABLE IF EXISTS moments;
CREATE TEMPORARY TABLE moments AS
SELECT f.order_id, f.order_item_id, f.price, f.customer_version_key AS stored_key,
       f.purchase_date_key, d.customer_unique_id, o.order_purchase_timestamp AS t
FROM star.fact_order_items AS f
JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
JOIN orders AS o ON o.order_id = f.order_id;
SELECT count(*) AS items, sum(price) AS revenue FROM moments;

\echo '--- 2. half-open range: rows, and keys different from the stored customer_version_key'
SELECT count(*) AS rows_found,
       count(*) FILTER (WHERE h.customer_version_key IS DISTINCT FROM m.stored_key) AS different
FROM moments AS m
LEFT JOIN star.dim_customer_history AS h
  ON h.customer_unique_id = m.customer_unique_id
 AND h.valid_from <= m.t AND m.t < h.valid_to;

\echo '--- 3. LATERAL ... ORDER BY valid_from DESC LIMIT 1: keys different from the stored ones'
SELECT count(*) AS rows_found,
       count(*) FILTER (WHERE v.customer_version_key IS DISTINCT FROM m.stored_key) AS different
FROM moments AS m
LEFT JOIN LATERAL (
    SELECT h.customer_version_key
    FROM star.dim_customer_history AS h
    WHERE h.customer_unique_id = m.customer_unique_id
      AND h.valid_from <= m.t
    ORDER BY h.valid_from DESC
    LIMIT 1
) AS v ON true;

\echo '--- 4. closed range (BETWEEN): rows found, and the items found twice with their money'
SELECT count(*) AS rows_found, count(*) - (SELECT count(*) FROM moments) AS extra_rows
FROM moments AS m
JOIN star.dim_customer_history AS h
  ON h.customer_unique_id = m.customer_unique_id
 AND m.t BETWEEN h.valid_from AND h.valid_to;
SELECT count(*) AS items_found_twice, count(DISTINCT order_id) AS orders, sum(price) AS money
FROM (
    SELECT m.order_id, m.order_item_id, m.price
    FROM moments AS m
    JOIN star.dim_customer_history AS h
      ON h.customer_unique_id = m.customer_unique_id
     AND m.t BETWEEN h.valid_from AND h.valid_to
    GROUP BY 1, 2, 3
    HAVING count(*) > 1
) AS twice;

\echo '--- 5. the day instead of the moment: the version valid on the day of purchase'
-- With days only, "valid on day D" is valid_from::date <= D AND D < valid_to::date. A version
-- that starts and ends on the same day (two addresses in one day) is then never found, and the
-- earlier order of that day lands on the later version.
DROP TABLE IF EXISTS by_day;
CREATE TEMPORARY TABLE by_day AS
SELECT m.order_id, m.order_item_id, m.price, m.stored_key, h.customer_version_key AS day_key
FROM moments AS m
JOIN star.dim_date AS c ON c.date_key = m.purchase_date_key
LEFT JOIN star.dim_customer_history AS h
  ON h.customer_unique_id = m.customer_unique_id
 AND h.valid_from::date <= c.full_date AND c.full_date < h.valid_to::date;
SELECT count(*) AS items,
       count(*) FILTER (WHERE day_key IS DISTINCT FROM stored_key) AS other_version,
       count(DISTINCT order_id) FILTER (WHERE day_key IS DISTINCT FROM stored_key) AS orders,
       sum(price) FILTER (WHERE day_key IS DISTINCT FROM stored_key) AS money
FROM by_day;
SELECT count(*) AS items_in_another_state
FROM by_day AS b
JOIN star.dim_customer_history AS r ON r.customer_version_key = b.stored_key
JOIN star.dim_customer_history AS w ON w.customer_version_key = b.day_key
WHERE r.state <> w.state;
\echo 'person 2410195f...: Canoas, then Sao Caetano twelve minutes later, by moment and by day'
SELECT m.t, r.city AS by_moment, w.city AS by_day
FROM moments AS m
JOIN by_day AS b USING (order_id, order_item_id)
JOIN star.dim_customer_history AS r ON r.customer_version_key = b.stored_key
LEFT JOIN star.dim_customer_history AS w ON w.customer_version_key = b.day_key
WHERE m.customer_unique_id LIKE '2410195f%'
ORDER BY m.t;

\echo '--- 6. a broken copy of the history of d44ccec1...: an overlap, then a gap'
-- The copy holds only this person's three versions. The overlap: version 1 (SP) is made to end
-- on 1 October instead of 13 September, so it overlaps version 2 (SC) for two weeks.
DROP TABLE IF EXISTS broken;
CREATE TEMPORARY TABLE broken AS
SELECT * FROM star.dim_customer_history WHERE customer_unique_id LIKE 'd44ccec1%';
UPDATE broken SET valid_to = '2017-10-01' WHERE version = 1;
\echo 'overlap: rows and money of the order of 13 September 14:55:27 (199.00), both ways'
SELECT 'range join' AS way, count(*) AS rows_found, sum(m.price) AS money,
       string_agg(b.state, ', ') AS states
FROM moments AS m
JOIN broken AS b
  ON b.customer_unique_id = m.customer_unique_id AND b.valid_from <= m.t AND m.t < b.valid_to
WHERE m.customer_unique_id LIKE 'd44ccec1%' AND m.t::date = '2017-09-13'
UNION ALL
SELECT 'LATERAL', count(*), sum(m.price), string_agg(v.state, ', ')
FROM moments AS m
JOIN LATERAL (
    SELECT b.state FROM broken AS b
    WHERE b.customer_unique_id = m.customer_unique_id AND b.valid_from <= m.t
    ORDER BY b.valid_from DESC LIMIT 1
) AS v ON true
WHERE m.customer_unique_id LIKE 'd44ccec1%' AND m.t::date = '2017-09-13';
-- The gap: version 1 ends where it should, but version 2 starts a week late, on 20 September.
-- Between 13 and 20 September the person has no version at all.
UPDATE broken SET valid_to = '2017-09-13 14:55:27' WHERE version = 1;
UPDATE broken SET valid_from = '2017-09-20' WHERE version = 2;
\echo 'gap: what the same order finds now, both ways'
SELECT 'range join' AS way, count(b.state) AS rows_found, COALESCE(min(b.state), '(none: -1)') AS state
FROM moments AS m
LEFT JOIN broken AS b
  ON b.customer_unique_id = m.customer_unique_id AND b.valid_from <= m.t AND m.t < b.valid_to
WHERE m.customer_unique_id LIKE 'd44ccec1%' AND m.t::date = '2017-09-13'
UNION ALL
SELECT 'LATERAL', count(v.state), COALESCE(min(v.state), '(none)')
FROM moments AS m
LEFT JOIN LATERAL (
    SELECT b.state FROM broken AS b
    WHERE b.customer_unique_id = m.customer_unique_id AND b.valid_from <= m.t
    ORDER BY b.valid_from DESC LIMIT 1
) AS v ON true
WHERE m.customer_unique_id LIKE 'd44ccec1%' AND m.t::date = '2017-09-13';
