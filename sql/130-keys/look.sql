-- look.sql: look at the keys of the star, and at the ids of the source that made us want them.
--
-- How to run it, from the project folder (~/orbit), after the build and the keys:
--
--     uv run python -m orbit.star.build
--     uv run python -m orbit.star.keys
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/130-keys/look.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Shows one fact row with our keys, and the dimension rows they lead to.
--   2. Shows the key map: the first numbers of each dimension, in the order the ids first
--      appeared in the shop, and how many ids each dimension has.
--   3. Shows the special rows: "unknown" (-1) in every dimension, "not yet" (-2) in the
--      calendar, and how many fact rows point to each.
--   4. Checks referential integrity by hand: fact rows whose key has no dimension row.
--   5. Shows three oddities of the real Olist ids: a new customer_id for every order, review
--      ids used for several orders, and products that look like the same product under
--      several ids.
--   6. Lists the tables of the schema star with their sizes.
--
-- Words used below:
--   surrogate key    our own number for a dimension row: customer_key, product_key ...
--   business key     the source's id that the business uses: customer_unique_id, product_id
--   key map          star.key_map: which number was given to which business key
--   unknown member   the dimension row with key -1, where a fact row with a missing partner
--                    points
--   orphan           a fact row whose key finds no row in its dimension

\echo '=== 1. One fact row and its dimension rows, found by our keys ==='
SELECT * FROM star.fact_order_items WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';

SELECT c.customer_key, c.customer_unique_id, c.city, c.state,
       p.product_key, p.product_id, p.category,
       s.seller_key, s.seller_id, s.city AS seller_city
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_seller AS s ON s.seller_key = f.seller_key
WHERE f.order_id = 'e481f51cbdc54678b7cc49136f2d6af7';

\echo '=== 2. The key map: the first three numbers of each dimension, and the counts ==='
SELECT dimension, surrogate_key, business_key
FROM (SELECT m.*, row_number() OVER (PARTITION BY dimension ORDER BY surrogate_key) AS n
      FROM star.key_map AS m) AS numbered
WHERE n <= 3
ORDER BY dimension, surrogate_key;

SELECT dimension, count(*) AS business_keys, min(surrogate_key), max(surrogate_key)
FROM star.key_map
GROUP BY dimension
ORDER BY dimension;

\echo '=== 3. The special rows, and the fact rows that point to them ==='
SELECT * FROM star.dim_customer WHERE customer_key < 0;
SELECT * FROM star.dim_product WHERE product_key < 0;
SELECT * FROM star.dim_order_profile WHERE order_profile_key < 0;
SELECT date_key, full_date, year_month, weekday_name, is_holiday
FROM star.dim_date WHERE date_key < 0 ORDER BY date_key DESC;

SELECT count(*) FILTER (WHERE customer_key < 0) AS unknown_customer,
       count(*) FILTER (WHERE product_key < 0) AS unknown_product,
       count(*) FILTER (WHERE seller_key < 0) AS unknown_seller,
       count(*) FILTER (WHERE delivered_date_key = -2) AS not_delivered_yet,
       sum(price) FILTER (WHERE delivered_date_key = -2) AS their_revenue
FROM star.fact_order_items;

\echo '=== 4. Referential integrity, checked by hand: orphans per key (all must be 0) ==='
SELECT 'customer_key' AS key_column, count(*) AS orphans
FROM star.fact_order_items AS f
LEFT JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
WHERE d.customer_key IS NULL
UNION ALL
SELECT 'product_key', count(*)
FROM star.fact_order_items AS f
LEFT JOIN star.dim_product AS d ON d.product_key = f.product_key
WHERE d.product_key IS NULL
UNION ALL
SELECT 'seller_key', count(*)
FROM star.fact_order_items AS f
LEFT JOIN star.dim_seller AS d ON d.seller_key = f.seller_key
WHERE d.seller_key IS NULL
UNION ALL
SELECT 'delivered_date_key', count(*)
FROM star.fact_order_items AS f
LEFT JOIN star.dim_date AS d ON d.date_key = f.delivered_date_key
WHERE d.date_key IS NULL;

\echo '=== 5a. Real oddity: the source gives the same person a new customer_id for every order ==='
SELECT count(*) AS customer_ids, count(DISTINCT customer_unique_id) AS people FROM customers;

\echo '=== 5b. Real oddity: one review_id on several orders ==='
-- order_reviews has 99,224 rows but only 98,410 different review_id values. Each repeated id
-- belongs to one person, one score and one text, copied onto orders placed seconds apart.
WITH reused AS (
    SELECT review_id FROM order_reviews GROUP BY review_id HAVING count(DISTINCT order_id) > 1
)
SELECT count(DISTINCT r.review_id) AS reused_review_ids,
       count(*) AS their_rows,
       max(n) AS most_orders_per_id
FROM order_reviews AS r
JOIN reused USING (review_id)
JOIN (SELECT review_id, count(*) AS n FROM order_reviews GROUP BY review_id) AS c USING (review_id);

SELECT r.review_id, r.order_id, r.review_score, o.order_purchase_timestamp,
       c.customer_unique_id
FROM order_reviews AS r
JOIN orders AS o ON o.order_id = r.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
WHERE r.review_id = '00130cbe1f9d422698c812ed8ded1919';

\echo '=== 5c. Real oddity: products that look identical, under several product_ids ==='
-- Same category, name length, description length, photos, weight and size. Olist does not
-- publish the names, so we cannot prove they are the same product; most are sold by one
-- seller, which looks like the same item listed again or in several colors.
WITH look AS (
    SELECT product_id,
           md5(concat_ws('|', product_category_name, product_name_lenght,
                         product_description_lenght, product_photos_qty, product_weight_g,
                         product_length_cm, product_height_cm, product_width_cm)) AS same_look
    FROM products
    WHERE product_category_name IS NOT NULL
),
groups AS (
    SELECT same_look FROM look GROUP BY same_look HAVING count(*) > 1
),
sellers AS (
    SELECT l.same_look, count(DISTINCT l.product_id) AS products,
           count(DISTINCT i.seller_id) AS sellers
    FROM look AS l
    JOIN groups USING (same_look)
    JOIN order_items AS i ON i.product_id = l.product_id
    GROUP BY l.same_look
)
SELECT count(*) AS groups, sum(products) AS products,
       count(*) FILTER (WHERE sellers = 1) AS groups_with_one_seller
FROM sellers;

\echo '=== 6. The tables of the schema star ==='
\dt+ star.*
