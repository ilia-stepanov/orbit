-- look.sql: look inside the star schema that `uv run python -m orbit.star.build` made.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/129-a-star-schema-for-the-shop/look.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Lists the tables of the schema star.
--   2. Shows one fact row with the four dimension rows it points to.
--   3. Shows the calendar around Black Friday 2017, and the holidays and shop events of 2017.
--   4. Shows the junk dimension: every combination of status and payment that occurs.
--   5. Shows why dim_customer is one row per PERSON: one person, three customer_ids and three
--      states, and the one row the dimension keeps.
--   6. Prints a fingerprint of the whole fact table: run the build again, then this file, and
--      the fingerprint must be the same (the build is idempotent).
--
-- Words used below:
--   schema            a named group of tables in one database: public (the shop), star (ours)
--   fact row          one row of star.fact_order_items: one item of one order
--   date key          the day as the number YYYYMMDD, the key of star.dim_date
--   junk dimension    one small table holding the combinations of several small codes
--   md5(text)         a fingerprint of a text: 32 characters that change completely when one
--                     character of the text changes
--   f::text           the whole row f written as one text, such as (a1b2...,1,...)

\echo '=== 1. The tables of the schema star ==='
\dt+ star.*

\echo '=== 2. One fact row, and what its keys point to ==='
SELECT * FROM star.fact_order_items WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';
SELECT * FROM star.dim_customer WHERE customer_unique_id = '7c396fd4830fd04220f754e42b4e5bff';
SELECT * FROM star.dim_product WHERE product_id = '87285b34884572647811a353c7ac498a';
SELECT * FROM star.dim_seller WHERE seller_id = '3504c0cb71d7fa48d967e0e4c94d59d9';
SELECT * FROM star.dim_date WHERE date_key = 20171002;

\echo '=== 3. The calendar: the week of Black Friday 2017, the holidays and events of 2017 ==='
-- Orders per day come from the fact table; the weekday and the event from the calendar.
SELECT d.full_date, d.weekday_name, d.shop_event,
       count(DISTINCT f.order_id) AS orders
FROM star.dim_date AS d
LEFT JOIN star.fact_order_items AS f ON f.purchase_date_key = d.date_key
WHERE d.full_date BETWEEN '2017-11-20' AND '2017-11-26'
GROUP BY 1, 2, 3
ORDER BY 1;

SELECT full_date, weekday_name, holiday_name, shop_event
FROM star.dim_date
WHERE (is_holiday OR shop_event IS NOT NULL) AND year = 2017
ORDER BY 1;

\echo '=== 4. The junk dimension ==='
SELECT * FROM star.dim_order_profile ORDER BY order_profile_key;

\echo '=== 5. One person, several customer_ids: why the customer dimension is by person ==='
-- In the shop, every order has its own customer_id; the person is customer_unique_id.
SELECT c.customer_unique_id, c.customer_id, o.order_purchase_timestamp::date AS bought,
       c.customer_city, c.customer_state
FROM customers AS c
JOIN orders AS o ON o.customer_id = c.customer_id
WHERE c.customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975'
ORDER BY o.order_purchase_timestamp;

SELECT * FROM star.dim_customer WHERE customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975';

SELECT count(*) AS customer_ids,
       count(DISTINCT customer_unique_id) AS people
FROM customers;

\echo '=== 6. A fingerprint of the whole fact table ==='
SELECT count(*) AS fact_rows,
       md5(string_agg(f::text, '|' ORDER BY order_id, order_item_id)) AS fingerprint
FROM star.fact_order_items AS f;
