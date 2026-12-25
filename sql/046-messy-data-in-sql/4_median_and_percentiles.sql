-- 4_median_and_percentiles.sql: the middle value, percentiles, and the median order value per
-- category.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/4_median_and_percentiles.sql
--
-- It only reads, and needs only the shop's own tables. One query fails ON PURPOSE (a median
-- as a window function); psql prints the error and goes on. What it does:
--   1. Compares the average and the median on five small numbers, and percentile_cont with
--      percentile_disc on four.
--   2. Describes the prices of all 112,650 items: average, median, quartiles, 90th and 99th
--      percentile, and the most frequent price (the mode).
--   3. Answers the interview question: the median order value per category.
--   4. Shows that a median cannot be a window function, and the medians per group instead.
--   5. Takes the median of a length of time: how long deliveries took.
--
-- Words used below:
--   median           the middle value when the values are sorted; half are below, half above
--   percentile       the value below which a given share of the values lie: the 90th
--                    percentile has 90% of the values below it
--   quartiles        the 25th, 50th and 75th percentiles; the 50th is the median
--   percentile_cont(f) WITHIN GROUP (ORDER BY x)   the percentile f (0.5 = median), in
--                    between two values when it falls between them ("continuous")
--   percentile_disc(f) WITHIN GROUP (ORDER BY x)   the same, but always one of the real
--                    values ("discrete")
--   mode()           the most frequent value
--   order value per category   for each order and category: the sum of the prices of the
--                    order's items in that category

-- 1. Small numbers first ----------------------------------------------------------------------
-- question: What are the average and the median of 10, 20, 30, 40 and 1000?
SELECT avg(x) AS average,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY x) AS median
FROM (VALUES (10), (20), (30), (40), (1000)) AS t (x);

-- question: What do percentile_cont and percentile_disc give as the median of 10, 20, 30, 40?
SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY x) AS median_cont,
       percentile_disc(0.5) WITHIN GROUP (ORDER BY x) AS median_disc,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY x) AS p90_cont
FROM (VALUES (10), (20), (30), (40)) AS t (x);

-- 2. The prices of all items ------------------------------------------------------------------
-- question: What are the average, the median, the quartiles, the 90th and 99th percentiles and
--   the most frequent price of the items sold?
SELECT count(*)                                                    AS items,
       round(avg(price), 2)                                        AS average,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY price)          AS median,
       percentile_cont(ARRAY[0.25, 0.5, 0.75, 0.9, 0.99])
           WITHIN GROUP (ORDER BY price)                           AS p25_p50_p75_p90_p99,
       mode() WITHIN GROUP (ORDER BY price)                        AS most_frequent,
       count(*) FILTER (WHERE price > (SELECT avg(price) FROM order_items)) AS above_average
FROM order_items;

-- 3. The interview question -----------------------------------------------------------------
-- question: What is the median order value in each category (the categories with the most
--   orders first)?
WITH order_category AS (
    -- One row per order and category: the sum of the prices of its items in that category.
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.order_id,
           sum(i.price) AS order_value
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
)
SELECT category,
       count(*)                                                          AS orders,
       round(avg(order_value), 2)                                        AS average,
       round(percentile_cont(0.5) WITHIN GROUP (ORDER BY order_value)::numeric, 2) AS median,
       round(avg(order_value) / percentile_cont(0.5) WITHIN GROUP (ORDER BY order_value)
                                ::numeric, 2)                            AS average_over_median
FROM order_category
GROUP BY category
ORDER BY orders DESC
LIMIT 12;

-- question: How many categories are there, counting the untranslated ones and "(none)", and
--   how many (order, category) rows?
WITH order_category AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.order_id
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
)
SELECT count(DISTINCT category) AS categories, count(*) AS order_category_rows
FROM order_category;

-- 4. A median is not a window function ----------------------------------------------------------
-- question: (fails on purpose) Can percentile_cont be used with OVER (...)?
SELECT price, percentile_cont(0.5) WITHIN GROUP (ORDER BY price) OVER () AS median
FROM order_items
LIMIT 1;

-- question: Next to each of five items, what is the median price of its category? (A median
--   per group, joined back to the rows.)
WITH category_median AS (
    SELECT p.product_category_name,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY i.price) AS median_price
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    GROUP BY 1
)
SELECT i.order_id, p.product_category_name, i.price, m.median_price
FROM order_items AS i
JOIN products AS p ON p.product_id = i.product_id
JOIN category_median AS m ON m.product_category_name = p.product_category_name
ORDER BY i.order_id
LIMIT 5;

-- 5. The median of a length of time -------------------------------------------------------------
-- question: How long did delivered orders take from purchase to the customer: average, median
--   and 90th percentile?
SELECT count(*) AS delivered,
       date_trunc('second', avg(order_delivered_customer_date - order_purchase_timestamp))
           AS average,
       date_trunc('second', percentile_cont(0.5) WITHIN GROUP (
           ORDER BY order_delivered_customer_date - order_purchase_timestamp)) AS median,
       date_trunc('second', percentile_cont(0.9) WITHIN GROUP (
           ORDER BY order_delivered_customer_date - order_purchase_timestamp)) AS p90
FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL;
