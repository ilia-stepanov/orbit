-- questions.sql: two questions of 'A star schema for the shop', written again for the star
-- with surrogate keys, and one question that only works fully with the "not yet" row.
--
-- How to run it, from the project folder (~/orbit), after the build AND the keys:
--
--     uv run python -m orbit.star.build
--     uv run python -m orbit.star.keys
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/130-keys/questions.sql
--
-- It only reads: nothing in the database changes.
--
-- Why rewrite them: after orbit.star.keys, the fact table holds our keys (customer_key,
-- product_key ...) instead of the source's ids, so a join must use the keys. The answers stay
-- exactly the same: tests/test_star_keys.py runs the old questions (q1_star, q2_star in
-- sql/129-a-star-schema-for-the-shop/questions.sql) on the star with the source's ids, then
-- these on the star with our keys, and compares them row by row.
--
-- Words used below:
--   fact table       star.fact_order_items: one row per order item, with price and freight
--   surrogate key    our own number for a dimension row, such as product_key 8555
--   unknown member   the dimension row with key -1 ("unknown"); the calendar also has -2
--                    ("not yet"), where the delivery date of an order on its way points
--
-- The lines "-- query: name" mark the queries the tests run. A query ends at the first line
-- that ends with a semicolon, so no comment inside a query ends with one.

\echo '=== 1. Revenue per category per month (joins on our keys) ==='

-- query: q1_keyed
SELECT d.year_month,
       p.category,
       sum(f.price) AS revenue,
       count(*) AS items
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
GROUP BY 1, 2
ORDER BY 1, 3 DESC, 2;

\echo '=== 2. Revenue and people per customer state (joins on our keys) ==='
-- A person is one customer_key now: counting distinct keys counts people.

-- query: q2_keyed
SELECT c.state,
       sum(f.price) AS revenue,
       count(DISTINCT f.customer_key) AS people
FROM star.fact_order_items AS f
JOIN star.dim_customer AS c ON c.customer_key = f.customer_key
GROUP BY 1
ORDER BY 2 DESC, 1;

\echo '=== 3. Revenue per month of DELIVERY, with the orders still on their way ==='
-- The delivered_date_key of an order that has not arrived was NULL in the first build. A
-- plain JOIN to the calendar dropped those 2,454 items. Now they point to the row -2, whose
-- year_month says 'not yet', so the JOIN keeps them and the total is the shop's total.

-- query: q6_delivered
SELECT d.year_month AS delivered_in,
       count(*) AS items,
       sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_date AS d ON d.date_key = f.delivered_date_key
GROUP BY 1
ORDER BY 1;

\echo '=== 3b. The total of question 3 against the shop (both must be 13591643.70) ==='

-- query: q6_total
SELECT (SELECT sum(f.price)
        FROM star.fact_order_items AS f
        JOIN star.dim_date AS d ON d.date_key = f.delivered_date_key) AS star_total,
       (SELECT sum(price) FROM order_items) AS shop_total;
