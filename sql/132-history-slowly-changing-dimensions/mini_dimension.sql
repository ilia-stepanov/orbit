-- mini_dimension.sql: a fast-changing attribute (how many orders a person has placed), and why
-- it does not belong in the type 2 history.
--
-- How to run it, from the project folder (~/orbit), after the history:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/mini_dimension.sql
--
-- It only creates TEMPORARY tables, which disappear when psql ends: nothing stays.
--
-- What this file does:
--   1. Numbers each person's orders in time order (1st, 2nd, 3rd ...) and puts each order into
--      a band: '1 order', '2 orders', '3-4 orders', '5+ orders' (the order itself included).
--   2. Counts how often the band changes, against how often the address changes: if the band
--      were a column of the type 2 history, how many versions would there be?
--   3. Makes the mini-dimension: a tiny table of the four bands, with a key 1 to 4.
--   4. Revenue per band two ways: the band AT THE TIME of each order (what a fact row would
--      carry as the mini-dimension's key) and the band TODAY (one value per person, type 1).
--
-- Words used below:
--   band            a range of values with a name, such as '3-4 orders'. Bands keep a
--                   mini-dimension small: 4 rows instead of one per possible count.
--   mini-dimension  a small separate dimension for attributes that change often; the fact
--                   row carries its key, so the big dimension does not need a new version
--                   every time they change (Kimball calls it "type 4")
--   type 2          a new row (version) for every change of a tracked column

DROP TABLE IF EXISTS order_bands;
CREATE TEMPORARY TABLE order_bands AS
SELECT o.order_id,
       c.customer_unique_id,
       o.order_purchase_timestamp,
       (c.customer_zip_code_prefix, c.customer_city, c.customer_state)::text AS address,
       n,
       CASE WHEN n = 1 THEN '1 order'
            WHEN n = 2 THEN '2 orders'
            WHEN n <= 4 THEN '3-4 orders'
            ELSE '5+ orders' END AS band
FROM (
    SELECT o.*, row_number() OVER (PARTITION BY c.customer_unique_id
                                   ORDER BY o.order_purchase_timestamp, o.order_id) AS n
    FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
) AS o
JOIN customers AS c ON c.customer_id = o.customer_id;

\echo '=== 1. How often each attribute changes from one order of a person to the next ==='
-- lag(x) is x of the person's order before; NULL on their first order.
SELECT count(*) FILTER (WHERE address <> before_address) AS address_changes,
       count(*) FILTER (WHERE band <> before_band) AS band_changes
FROM (SELECT address, band,
             lag(address) OVER w AS before_address, lag(band) OVER w AS before_band
      FROM order_bands
      WINDOW w AS (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp, order_id)) AS x
WHERE before_band IS NOT NULL;

\echo '=== 2. Versions of the type 2 history: address only, or address and band ==='
SELECT count(*) FILTER (WHERE before_a IS NULL OR before_a <> address) AS versions_address_only,
       count(*) FILTER (WHERE before_a IS NULL OR (before_a, before_b) <> (address, band))
           AS versions_with_band
FROM (SELECT address, band,
             lag(address) OVER w AS before_a, lag(band) OVER w AS before_b
      FROM order_bands
      WINDOW w AS (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp, order_id)) AS x;

\echo '=== 3. The mini-dimension: four rows ==='
DROP TABLE IF EXISTS dim_order_band;
CREATE TEMPORARY TABLE dim_order_band (
    order_band_key smallint PRIMARY KEY,
    band text NOT NULL,
    min_orders smallint NOT NULL,
    max_orders smallint            -- NULL: no upper end
);
INSERT INTO dim_order_band VALUES
    (1, '1 order', 1, 1), (2, '2 orders', 2, 2), (3, '3-4 orders', 3, 4), (4, '5+ orders', 5, NULL);
SELECT * FROM dim_order_band ORDER BY 1;

\echo '=== 4. Revenue per band: at the time of the order, and today ==='
-- at the time: the band of the order itself (the fact row would carry its order_band_key);
-- today: the band of the person's order count now, copied onto all their orders (type 1).
WITH today AS (
    SELECT customer_unique_id,
           CASE WHEN max(n) = 1 THEN '1 order' WHEN max(n) = 2 THEN '2 orders'
                WHEN max(n) <= 4 THEN '3-4 orders' ELSE '5+ orders' END AS band_today
    FROM order_bands GROUP BY 1
),
items AS (
    SELECT b.band AS band_then, t.band_today, i.price
    FROM order_items AS i
    JOIN order_bands AS b ON b.order_id = i.order_id
    JOIN today AS t ON t.customer_unique_id = b.customer_unique_id
)
SELECT d.order_band_key, d.band,
       (SELECT sum(price) FROM items WHERE band_then = d.band) AS revenue_band_at_the_time,
       (SELECT sum(price) FROM items WHERE band_today = d.band) AS revenue_band_today
FROM dim_order_band AS d
ORDER BY 1;
