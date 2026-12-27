-- questions.sql: four business questions, each asked twice: once against the shop's own tables
-- (schema public) and once against the star schema (schema star).
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.star.build`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/129-a-star-schema-for-the-shop/questions.sql
--
-- It only reads: nothing in the database changes. It prints long tables; compare.py, in this
-- folder, runs the same queries, checks that each pair gives exactly the same rows, and times
-- them. Each pair asks for the same meaning, so the old version has to repeat the decisions
-- that the build made once (the 'unknown' category, the person's latest state, the holidays).
--
-- Words used below:
--   fact table        star.fact_order_items: one row per order item, with price and freight
--   dimension table   a table that describes the facts: dim_customer, dim_product, dim_seller,
--                     dim_date, dim_order_profile
--   date key          the day as the number YYYYMMDD (20171124); dim_date has one row per day
--   CTE               a named step, WITH name AS (query) ('CTEs, subqueries and views')
--   DISTINCT ON (x)   keep only the first row of each x, in the order of ORDER BY
--   fan-out           a join that repeats rows, so that a sum counts a value several times
--                     ('Joins and their traps')
--
-- The lines "-- query: name" mark the queries that compare.py runs. A query ends at the first
-- line that ends with a semicolon, so no comment inside a query ends with one.

\echo '=== 1. Revenue per category per month ==='
-- Priya: "Which categories sell, month by month?" Revenue is the sum of the item prices.

-- query: q1_shop
SELECT to_char(o.order_purchase_timestamp, 'YYYY-MM') AS year_month,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
       sum(i.price) AS revenue,
       count(*) AS items
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id
JOIN products AS p ON p.product_id = i.product_id
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
GROUP BY 1, 2
ORDER BY 1, 3 DESC, 2;

-- query: q1_star
SELECT d.year_month,
       p.category,
       sum(f.price) AS revenue,
       count(*) AS items
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_id = f.product_id
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
GROUP BY 1, 2
ORDER BY 1, 3 DESC, 2;

\echo '=== 2. Revenue and people per customer state (the state of their latest order) ==='
-- Maya: "Where do our customers live, and how much do they spend?" A customer is a person
-- (customer_unique_id), and a person who ordered from two states counts in the state of their
-- latest order, the rule of dim_customer. The shop's tables must work that rule out again.

-- query: q2_shop
WITH latest_state AS (
    SELECT DISTINCT ON (c.customer_unique_id) c.customer_unique_id, c.customer_state
    FROM customers AS c
    JOIN orders AS o ON o.customer_id = c.customer_id
    ORDER BY c.customer_unique_id, o.order_purchase_timestamp DESC, o.order_id DESC
)
SELECT ls.customer_state AS state,
       sum(i.price) AS revenue,
       count(DISTINCT c.customer_unique_id) AS people
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN latest_state AS ls ON ls.customer_unique_id = c.customer_unique_id
GROUP BY 1
ORDER BY 2 DESC, 1;

-- query: q2_star
SELECT c.state,
       sum(f.price) AS revenue,
       count(DISTINCT f.customer_unique_id) AS people
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_unique_id = f.customer_unique_id
GROUP BY 1
ORDER BY 2 DESC, 1;

\echo '=== 3. Working days, weekends and holidays of 2017 ==='
-- Noor: "Do people buy differently on a holiday?" Per kind of day: how many days had orders,
-- how many orders, orders per such day, items per order and revenue per order.
-- Without a calendar table, the shop's version has to carry the list of holidays itself, in
-- every query that needs it (here the 9 of 2017: the 8 national ones and Good Friday, which
-- moves with Easter), and to work out the weekday from the timestamp.

-- query: q3_shop
WITH holidays (day) AS (
    VALUES (date '2017-01-01'), (date '2017-04-14'), (date '2017-04-21'), (date '2017-05-01'),
           (date '2017-09-07'), (date '2017-10-12'), (date '2017-11-02'), (date '2017-11-15'),
           (date '2017-12-25')
),
items AS (
    SELECT i.order_id, i.price, o.order_purchase_timestamp::date AS day
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
)
SELECT CASE WHEN h.day IS NOT NULL THEN 'holiday'
            WHEN extract(isodow FROM it.day) IN (6, 7) THEN 'weekend'
            ELSE 'working day' END AS kind_of_day,
       count(DISTINCT it.day) AS days,
       count(DISTINCT it.order_id) AS orders,
       round(count(DISTINCT it.order_id)::numeric / count(DISTINCT it.day), 1) AS orders_per_day,
       round(count(*)::numeric / count(DISTINCT it.order_id), 3) AS items_per_order,
       round(sum(it.price) / count(DISTINCT it.order_id), 2) AS revenue_per_order
FROM items AS it
LEFT JOIN holidays AS h ON h.day = it.day
GROUP BY 1
ORDER BY 1;

-- query: q3_star
SELECT CASE WHEN d.is_holiday THEN 'holiday'
            WHEN d.is_weekend THEN 'weekend'
            ELSE 'working day' END AS kind_of_day,
       count(DISTINCT d.date_key) AS days,
       count(DISTINCT f.order_id) AS orders,
       round(count(DISTINCT f.order_id)::numeric / count(DISTINCT d.date_key), 1) AS orders_per_day,
       round(count(*)::numeric / count(DISTINCT f.order_id), 3) AS items_per_order,
       round(sum(f.price) / count(DISTINCT f.order_id), 2) AS revenue_per_order
FROM star.fact_order_items AS f
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
WHERE d.year = 2017
GROUP BY 1
ORDER BY 1;

\echo '=== 4. Delivered orders: how were they paid? ==='
-- Sam: "How much of what we deliver is paid by card, by boleto (a Brazilian payment slip),
-- in installments?" Payments belong to the ORDER, items to the order's lines: the shop's
-- version must first bring the payments to one row per order, or the join fans out.

-- query: q4_shop
WITH payments AS (
    SELECT order_id,
           string_agg(DISTINCT payment_type, '+' ORDER BY payment_type) AS payment_types,
           max(payment_installments) > 1 AS paid_in_installments
    FROM order_payments
    GROUP BY order_id
)
SELECT COALESCE(p.payment_types, 'none') AS payment_types,
       COALESCE(p.paid_in_installments, false) AS paid_in_installments,
       count(DISTINCT i.order_id) AS orders,
       sum(i.price) AS revenue
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id
LEFT JOIN payments AS p ON p.order_id = i.order_id
WHERE o.order_status = 'delivered'
GROUP BY 1, 2
ORDER BY 4 DESC, 1, 2;

-- query: q4_star
SELECT op.payment_types,
       op.paid_in_installments,
       count(DISTINCT f.order_id) AS orders,
       sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_order_profile AS op ON op.order_profile_key = f.order_profile_key
WHERE op.order_status = 'delivered'
GROUP BY 1, 2
ORDER BY 4 DESC, 1, 2;

\echo '=== 4b. The trap: the same question with order_payments joined directly ==='
-- An order paid in two parts has two payment rows, so each of its items appears twice and its
-- price is added twice. Compare the total with q4 (only the totals, to keep it short).

-- query: q4_trap
SELECT sum(i.price) AS revenue_with_fan_out, count(*) AS rows_after_join
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id
JOIN order_payments AS p ON p.order_id = i.order_id
WHERE o.order_status = 'delivered';
