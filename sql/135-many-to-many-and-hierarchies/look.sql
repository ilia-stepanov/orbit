-- look.sql: many-to-many in the star. Discount codes (MADE UP) and payment types (real).
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.star.bridges`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/135-many-to-many-and-hierarchies/look.sql
--
-- It only reads. Remember: the discount codes are MADE UP (orbit.data.discounts); the orders,
-- items, prices and payments are the shop's real data.
--
-- Words used below:
--   bridge table      the table of pairs (order, code): one row per code used on an order
--   weighting factor  the share of the order that a code stands for; the shares of one order
--                     add up to 1, so multiplying by them never counts an order twice
--   fan-out           a join that repeats rows: an item of an order with three codes appears
--                     three times after joining the bridge

\echo '1. The made-up source: how many codes do orders use?'
SELECT n AS codes_on_the_order, count(*) AS orders
FROM (SELECT order_id, count(*) AS n FROM order_discount_codes GROUP BY order_id) AS per_order
GROUP BY n ORDER BY n;

\echo '2. One order with three codes: three bridge rows, weights 1/3 each, adding up to 1'
SELECT b.order_id, d.discount_key, d.code, b.weighting_factor
FROM star.bridge_order_discount AS b
JOIN star.dim_discount AS d ON d.discount_key = b.discount_key
WHERE b.order_id = '020aec76c43508e4214579c52c1133f4'
ORDER BY d.discount_key;

\echo '3. WRONG: revenue per code with a plain join (every code gets the whole order)'
SELECT COALESCE(d.code, d.description) AS code,
       sum(f.price) AS revenue_counted_naively
FROM star.fact_order_items AS f
JOIN star.bridge_order_discount AS b ON b.order_id = f.order_id
JOIN star.dim_discount AS d ON d.discount_key = b.discount_key
GROUP BY ROLLUP (1)           -- ROLLUP adds a last row with the total of all groups
ORDER BY 2 DESC;

\echo '   ... and the truth: the shop''s revenue, and the revenue of the orders that used a code'
SELECT (SELECT sum(price) FROM star.fact_order_items) AS shop_revenue,
       sum(f.price) AS revenue_of_orders_with_a_code,
       count(DISTINCT f.order_id) AS orders_with_a_code
FROM star.fact_order_items AS f
WHERE f.order_id IN (SELECT order_id FROM star.bridge_order_discount WHERE discount_key > 0);

\echo '4. RIGHT for money: weighted revenue per code (adds up to the shop''s revenue)'
SELECT COALESCE(d.code, d.description) AS code,
       round(sum(f.price * b.weighting_factor), 2) AS weighted_revenue
FROM star.fact_order_items AS f
JOIN star.bridge_order_discount AS b ON b.order_id = f.order_id
JOIN star.dim_discount AS d ON d.discount_key = b.discount_key
GROUP BY ROLLUP (1)
ORDER BY 2 DESC;

\echo '5. RIGHT for "how far did each code reach": impact, NOT weighted. Never add these rows up.'
SELECT d.code,
       count(DISTINCT f.order_id) AS orders_that_used_it,
       sum(f.price) AS revenue_of_those_orders
FROM star.fact_order_items AS f
JOIN star.bridge_order_discount AS b ON b.order_id = f.order_id
JOIN star.dim_discount AS d ON d.discount_key = b.discount_key
WHERE d.discount_key > 0
GROUP BY d.code
ORDER BY 3 DESC;

\echo '6. Real many-to-many: payment types. Plain join (wrong) and weighted by the money paid'
SELECT b.payment_type,
       count(DISTINCT f.order_id) AS orders,
       sum(f.price) AS revenue_counted_naively,
       round(sum(f.price * b.weighting_factor), 2) AS weighted_revenue
FROM star.fact_order_items AS f
JOIN star.bridge_order_payment_type AS b ON b.order_id = f.order_id
GROUP BY ROLLUP (1)
ORDER BY 3 DESC;

\echo '   ... the same payments through the junk dimension of ''A star schema for the shop'':'
\echo '   one row per COMBINATION, so nothing is counted twice, but "voucher" sits in two rows'
SELECT p.payment_types, count(DISTINCT f.order_id) AS orders, sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_order_profile AS p ON p.order_profile_key = f.order_profile_key
GROUP BY 1 ORDER BY 3 DESC;

\echo '7. How many different COMBINATIONS of codes are there? (a group bridge would need these)'
SELECT count(*) AS combinations, sum(orders) AS orders
FROM (
    SELECT codes, count(*) AS orders
    FROM (SELECT order_id, string_agg(discount_key::text, '+' ORDER BY discount_key) AS codes
          FROM star.bridge_order_discount GROUP BY order_id) AS per_order
    GROUP BY codes
) AS groups;
