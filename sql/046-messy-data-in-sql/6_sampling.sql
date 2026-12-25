-- 6_sampling.sql: take a random sample that you can take again, exactly the same.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/6_sampling.sql
--
-- It only reads, and needs only the shop's own tables. Run it twice and compare: every
-- number marked "the same every run" stays, the others change. What it does:
--   1. Shows that random() gives new numbers on every call, and the same series after
--      setseed() with the same seed.
--   2. Picks 5 orders at random with ORDER BY random() LIMIT 5, after setseed().
--   3. Takes 1% of the table geolocation with TABLESAMPLE BERNOULLI and SYSTEM, with and
--      without REPEATABLE.
--   4. Takes a 10% sample of the orders by a hash of the order id: the same orders on every
--      run, on every database, and when new orders arrive.
--
-- Words used below:
--   random()            a pseudo-random number from 0 up to (not including) 1
--   setseed(s)          sets the seed (a number from -1 to 1) of random() for this session:
--                       the same seed gives the same series of numbers again
--   TABLESAMPLE BERNOULLI (p)   keeps each row with a chance of p percent; reads every row
--   TABLESAMPLE SYSTEM (p)      keeps each block (a page of 8 kB of rows on disk) with a
--                               chance of p percent, with all its rows; reads only those pages
--   REPEATABLE (seed)   the same seed gives the same sample, as long as the table has not
--                       changed
--   md5(text)           a hash: it turns any text into 32 hexadecimal characters that look
--                       random but are always the same for the same text
--   hash bucket         a number from 0 to 99 computed from the hash; "bucket < 10" keeps 10%

-- 1. random() and setseed() -----------------------------------------------------------------
-- question: (changes every run) What do three calls of random() give without a seed?
SELECT random() AS first, random() AS second, random() AS third;

-- question: (the same every run) What do three calls give right after setseed(0.46)?
SELECT setseed(0.46);
SELECT round(random()::numeric, 6) AS first, round(random()::numeric, 6) AS second,
       round(random()::numeric, 6) AS third;

-- 2. ORDER BY random() --------------------------------------------------------------------
-- question: (the same every run, on the same data) Which 5 orders does ORDER BY random() pick
--   after setseed(0.46)?
SELECT setseed(0.46);
SELECT order_id FROM orders ORDER BY random() LIMIT 5;

-- 3. TABLESAMPLE ------------------------------------------------------------------------------
-- question: How many rows does a 1% sample of geolocation (1,000,163 rows) have, with each
--   method, with and without REPEATABLE?
SELECT '1 BERNOULLI (1) REPEATABLE (46)' AS sample, count(*) AS rows,
       round(avg(geolocation_lat)::numeric, 3) AS average_latitude
FROM geolocation TABLESAMPLE BERNOULLI (1) REPEATABLE (46)
UNION ALL
SELECT '2 BERNOULLI (1) REPEATABLE (46) again', count(*), round(avg(geolocation_lat)::numeric, 3)
FROM geolocation TABLESAMPLE BERNOULLI (1) REPEATABLE (46)
UNION ALL
SELECT '3 BERNOULLI (1), no seed', count(*), round(avg(geolocation_lat)::numeric, 3)
FROM geolocation TABLESAMPLE BERNOULLI (1)
UNION ALL
SELECT '4 SYSTEM (1) REPEATABLE (46)', count(*), round(avg(geolocation_lat)::numeric, 3)
FROM geolocation TABLESAMPLE SYSTEM (1) REPEATABLE (46)
UNION ALL
SELECT '5 SYSTEM (1), no seed', count(*), round(avg(geolocation_lat)::numeric, 3)
FROM geolocation TABLESAMPLE SYSTEM (1)
UNION ALL
SELECT '6 whole table', count(*), round(avg(geolocation_lat)::numeric, 3)
FROM geolocation
ORDER BY 1;

-- question: Why can SYSTEM be less random? How many different zip code prefixes do the two
--   samples hold?
SELECT 'BERNOULLI' AS method, count(*) AS rows,
       count(DISTINCT geolocation_zip_code_prefix) AS zip_prefixes
FROM geolocation TABLESAMPLE BERNOULLI (1) REPEATABLE (46)
UNION ALL
SELECT 'SYSTEM', count(*), count(DISTINCT geolocation_zip_code_prefix)
FROM geolocation TABLESAMPLE SYSTEM (1) REPEATABLE (46)
ORDER BY 1;

-- 4. Sampling by a hash ---------------------------------------------------------------------
-- question: (the same every run, everywhere) Which bucket from 0 to 99 does an order id fall
--   into, and how many orders are in the 10% sample "bucket < 10"?
SELECT order_id,
       left(md5(order_id), 8)                              AS first_8_hex,
       ('x' || left(md5(order_id), 8))::bit(32)::bigint      AS as_number,
       ('x' || left(md5(order_id), 8))::bit(32)::bigint % 100 AS bucket
FROM orders
ORDER BY order_id
LIMIT 3;

SELECT count(*) AS orders_in_sample,
       round(100.0 * count(*) / (SELECT count(*) FROM orders), 2) AS pct
FROM orders
WHERE ('x' || left(md5(order_id), 8))::bit(32)::bigint % 100 < 10;

-- question: Does the 10% hash sample keep the shape of the data: the share of each order status?
SELECT order_status,
       round(100.0 * count(*) / sum(count(*)) OVER (), 2) AS pct_all,
       round(100.0 * count(*) FILTER (WHERE ('x' || left(md5(order_id), 8))::bit(32)::bigint
                                            % 100 < 10)
             / sum(count(*) FILTER (WHERE ('x' || left(md5(order_id), 8))::bit(32)::bigint
                                          % 100 < 10)) OVER (), 2) AS pct_sample
FROM orders
GROUP BY order_status
ORDER BY count(*) DESC;
