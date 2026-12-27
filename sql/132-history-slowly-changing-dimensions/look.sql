-- look.sql: look at the customer history (a slowly changing dimension of type 2).
--
-- How to run it, from the project folder (~/orbit), after the build, the keys and the history:
--
--     uv run python -m orbit.star.build
--     uv run python -m orbit.star.keys
--     uv run python -m orbit.star.scd
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/look.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Shows the three orders of person d44ccec1... with the address written on each, and
--      the three versions the history made of them.
--   2. Counts the versions: how many persons have 1, 2, 3 or 4 of them, and what changed.
--   3. Shows the persons who went back to an earlier address (A, then B, then A again):
--      the history keeps three versions, not two.
--   4. Shows a person with two addresses on the same day, twelve minutes apart; counts such
--      days, and the versions a daily snapshot (the last address of each day) would give.
--   5. Shows the versions' keys in the key map, the unknown row and the log of loaded days.
--
-- Words used below:
--   version          one row of the history: one address of one person, valid from one
--                    moment (valid_from, included) to the next change (valid_to, excluded)
--   open end         the valid_to of the current version: 9999-12-31
--   current flag     is_current: true on the newest version of each person
--   surrogate key    our own number for a row; here one per version: customer_version_key
--   durable key      one number per person, the same in all their versions: customer_key
--   business key     the id the business uses for the person: customer_unique_id

\echo '=== 1. One person, three orders, three addresses, three versions ==='
SELECT o.order_purchase_timestamp, c.customer_id, c.customer_zip_code_prefix AS zip,
       c.customer_city AS city, c.customer_state AS state
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
WHERE c.customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975'
ORDER BY 1;

SELECT customer_version_key, customer_key, version, zip_code_prefix AS zip, city, state,
       valid_from, valid_to, is_current
FROM star.dim_customer_history
WHERE customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975'
ORDER BY valid_from;

-- The build's dim_customer (one row per person) keeps only the latest address: type 1.
SELECT customer_key, city, state
FROM star.dim_customer
WHERE customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975';

\echo '=== 2. How many versions per person, and what changed ==='
SELECT versions, count(*) AS persons
FROM (SELECT customer_unique_id, count(*) AS versions
      FROM star.dim_customer_history
      WHERE customer_key <> -1
      GROUP BY 1) AS v
GROUP BY 1 ORDER BY 1;

-- Each change compared with the version before it: did the state change, only the city,
-- or only the zip code? lag(x) is x of the version before, for the same person.
SELECT count(*) FILTER (WHERE state <> before_state) AS state_changed,
       count(*) FILTER (WHERE state = before_state AND city <> before_city) AS city_only,
       count(*) FILTER (WHERE state = before_state AND city = before_city) AS zip_only
FROM (SELECT state, city,
             lag(state) OVER w AS before_state, lag(city) OVER w AS before_city
      FROM star.dim_customer_history
      WHERE customer_key <> -1
      WINDOW w AS (PARTITION BY customer_unique_id ORDER BY valid_from)) AS v
WHERE before_state IS NOT NULL;

\echo '=== 3. Back to an earlier address: A, B, A gives three versions ==='
SELECT customer_unique_id, version, zip_code_prefix AS zip, city, state, valid_from, valid_to
FROM star.dim_customer_history
WHERE customer_unique_id IN (
    SELECT customer_unique_id FROM star.dim_customer_history
    WHERE customer_key <> -1
    GROUP BY 1
    HAVING count(*) > count(DISTINCT (zip_code_prefix, city, state))
)
ORDER BY customer_unique_id, valid_from;

\echo '=== 4. Two addresses on one day: a move, or a present sent to a friend? ==='
SELECT version, zip_code_prefix AS zip, city, state, valid_from, valid_to
FROM star.dim_customer_history
WHERE customer_unique_id = '2410195f6521688005612363835a2671'
ORDER BY valid_from;

-- How often did a person have two addresses on one day? And how many versions would a
-- daily snapshot (one copy of the addresses per day, the last one of the day) give?
SELECT count(*) AS person_days_with_two_addresses
FROM (SELECT customer_unique_id, valid_from::date
      FROM star.dim_customer_history
      WHERE customer_key <> -1
      GROUP BY 1, 2
      HAVING count(*) > 1) AS d;

WITH last_of_day AS (
    SELECT DISTINCT ON (c.customer_unique_id, o.order_purchase_timestamp::date)
           c.customer_unique_id, o.order_purchase_timestamp::date AS day,
           (c.customer_zip_code_prefix, c.customer_city, c.customer_state) AS address
    FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
    ORDER BY c.customer_unique_id, o.order_purchase_timestamp::date,
             o.order_purchase_timestamp DESC, o.order_id DESC
)
SELECT count(*) AS versions_from_daily_snapshots
FROM (SELECT address, lag(address) OVER (PARTITION BY customer_unique_id ORDER BY day) AS before
      FROM last_of_day) AS x
WHERE before IS NULL OR before IS DISTINCT FROM address;

\echo '=== 5. The keys of the versions, the unknown row, the log ==='
SELECT dimension, count(*) AS business_keys, max(surrogate_key) AS highest
FROM star.key_map GROUP BY 1 ORDER BY 1;

SELECT * FROM star.key_map
WHERE dimension = 'customer_version'
  AND business_key LIKE 'd44ccec15f5f86d14d6a2cfa67da1975|%'
ORDER BY surrogate_key;

SELECT * FROM star.dim_customer_history WHERE customer_version_key = -1;

SELECT batch_day, rows_in, rows_skipped, versions_opened, runs
FROM star.customer_history_loads
WHERE batch_day IN ('2016-09-04', '2017-05-30', '2017-09-13', '2017-11-10', '2018-10-17')
ORDER BY 1;

SELECT count(*) AS days, sum(rows_in) AS rows_in, sum(versions_opened) AS versions_opened
FROM star.customer_history_loads;

SELECT pg_size_pretty(pg_total_relation_size('star.dim_customer_history')) AS history_size,
       pg_size_pretty(pg_total_relation_size('star.dim_customer')) AS dim_customer_size;
