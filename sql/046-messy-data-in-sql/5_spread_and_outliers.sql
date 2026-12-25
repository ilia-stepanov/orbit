-- 5_spread_and_outliers.sql: standard deviation, z-scores, outliers, and unusual days.
--
-- How to run it, from the project folder (~/orbit), after clean_views.sql has run (for the
-- view unusual_days):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/5_spread_and_outliers.sql
--
-- It only reads. What it does:
--   1. Computes the two standard deviations (of a population and of a sample) on 10, 20, 60.
--   2. Describes the spread of the item prices and the delivery costs (freight).
--   3. Counts the outliers of the prices with two rules: more than 3 standard deviations
--      above the average, and Tukey's fences (more than 1.5 times the IQR outside the
--      quartiles). Then the same inside each category, where "expensive" means something else.
--   4. Looks at strange freight: free delivery, and delivery dearer than the item.
--   5. Lists the unusual days: revenue more than 3 standard deviations away from the 28 days
--      before, and the median of those 28 days, found with LATERAL.
--
-- Words used below:
--   variance            the average of the squared distances from the average
--   standard deviation  the square root of the variance: a typical distance from the average
--   stddev_pop(x)       divides by n, the number of values (the values are everything)
--   stddev_samp(x)      divides by n - 1 (the values are a sample of something bigger);
--                       stddev(x) is the same as stddev_samp(x)
--   z-score             (value - average) / standard deviation: how many standard
--                       deviations a value is away from the average
--   outlier             a value far away from the others
--   IQR                 the interquartile range: 75th percentile minus 25th percentile
--   Tukey's fences      Q1 - 1.5 * IQR and Q3 + 1.5 * IQR; outside them is an outlier

-- 1. Two standard deviations ------------------------------------------------------------------
-- question: What are the population and the sample standard deviation of 10, 20 and 60?
SELECT avg(x) AS average,
       round(var_pop(x), 2) AS variance_pop,
       round(stddev_pop(x), 2) AS sd_pop,
       round(var_samp(x), 2) AS variance_samp,
       round(stddev_samp(x), 2) AS sd_samp
FROM (VALUES (10), (20), (60)) AS t (x);

-- 2. The spread of prices and freight -----------------------------------------------------------
-- question: What are the average, the standard deviation, the median and the quartiles of the
--   item prices and of the delivery costs?
SELECT 'price' AS what, round(avg(price), 2) AS average, round(stddev_samp(price), 2) AS sd,
       percentile_cont(ARRAY[0.25, 0.5, 0.75]) WITHIN GROUP (ORDER BY price) AS q1_median_q3,
       max(price) AS largest
FROM order_items
UNION ALL
SELECT 'freight', round(avg(freight_value), 2), round(stddev_samp(freight_value), 2),
       percentile_cont(ARRAY[0.25, 0.5, 0.75]) WITHIN GROUP (ORDER BY freight_value),
       max(freight_value)
FROM order_items;

-- 3. Outliers of the price, two rules ------------------------------------------------------------
-- question: How many items are outliers by the 3-standard-deviation rule, and how many by
--   Tukey's fences?
WITH s AS (
    SELECT avg(price) AS mean, stddev_samp(price) AS sd,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY price) AS q1,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY price) AS q3
    FROM order_items
)
SELECT round(s.mean + 3 * s.sd, 2)                                     AS three_sd_line,
       count(*) FILTER (WHERE i.price > s.mean + 3 * s.sd)             AS above_three_sd,
       s.q3 + 1.5 * (s.q3 - s.q1)                                      AS upper_fence,
       count(*) FILTER (WHERE i.price > s.q3 + 1.5 * (s.q3 - s.q1))    AS above_fence,
       count(*) FILTER (WHERE i.price < s.q1 - 1.5 * (s.q3 - s.q1))    AS below_fence,
       count(*)                                                        AS items
FROM order_items AS i
CROSS JOIN s
GROUP BY s.mean, s.sd, s.q1, s.q3;

-- question: What are the z-scores of the five most expensive items?
SELECT order_id, price,
       round((price - avg(price) OVER ()) / stddev_samp(price) OVER (), 1) AS z
FROM order_items
ORDER BY price DESC
LIMIT 5;

-- question: Inside each category, which categories have the most items above their own upper
--   fence, and where is that fence?
WITH items AS (
    SELECT coalesce(t.product_category_name_english, p.product_category_name, '(none)')
               AS category,
           i.price
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
),
fences AS (
    SELECT category,
           percentile_cont(0.25) WITHIN GROUP (ORDER BY price) AS q1,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY price) AS q3
    FROM items
    GROUP BY category
)
SELECT f.category,
       count(*)                                                AS items,
       round((f.q3 + 1.5 * (f.q3 - f.q1))::numeric, 2)         AS upper_fence,
       count(*) FILTER (WHERE i.price > f.q3 + 1.5 * (f.q3 - f.q1)) AS above_fence,
       round(100.0 * count(*) FILTER (WHERE i.price > f.q3 + 1.5 * (f.q3 - f.q1))
             / count(*), 1)                                    AS pct
FROM items AS i
JOIN fences AS f ON f.category = i.category
GROUP BY f.category, f.q1, f.q3
ORDER BY above_fence DESC
LIMIT 6;

-- question: How many items are above the fence of their own category, against the fence of all
--   items together?
WITH items AS (
    SELECT p.product_category_name AS category, i.price
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
),
per_category AS (
    -- The upper fence of each category (products without a category form one group, NULL).
    SELECT category,
           percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
           + 1.5 * (percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
                    - percentile_cont(0.25) WITHIN GROUP (ORDER BY price)) AS fence
    FROM items
    GROUP BY category
),
overall AS (
    -- The upper fence of all items together (277.4 reais).
    SELECT percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
           + 1.5 * (percentile_cont(0.75) WITHIN GROUP (ORDER BY price)
                    - percentile_cont(0.25) WITHIN GROUP (ORDER BY price)) AS fence
    FROM items
)
SELECT count(*) FILTER (WHERE i.price > c.fence) AS above_own_category_fence,
       count(*) FILTER (WHERE i.price > o.fence) AS above_overall_fence,
       count(*) FILTER (WHERE i.price > c.fence AND i.price <= o.fence) AS only_by_category,
       count(*) FILTER (WHERE i.price > o.fence AND i.price <= c.fence) AS only_overall
FROM items AS i
CROSS JOIN overall AS o
JOIN per_category AS c ON c.category IS NOT DISTINCT FROM i.category;

-- 4. Strange freight ------------------------------------------------------------------------
-- question: How many items had free delivery, and how many a delivery cost higher than the item?
SELECT count(*) FILTER (WHERE freight_value = 0)     AS free_delivery,
       count(*) FILTER (WHERE freight_value > price) AS freight_above_price,
       count(*)                                      AS items
FROM order_items;

-- 5. Unusual days ---------------------------------------------------------------------------
-- question: Which days had a revenue more than 3 standard deviations away from the 28 days
--   before them?
SELECT day, to_char(day, 'Dy') AS weekday, revenue, days_before, mean_before, sd_before, z
FROM unusual_days
WHERE is_unusual
ORDER BY day;

-- question: What was the median revenue of the 28 days before each unusual day? (A rolling
--   median: percentile_cont cannot run with OVER, so LATERAL computes it once per day.)
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT u.day, u.revenue, u.mean_before, before.median_before
FROM unusual_days AS u
CROSS JOIN LATERAL (
    SELECT round(percentile_cont(0.5) WITHIN GROUP (ORDER BY d.revenue)::numeric, 2)
               AS median_before
    FROM daily AS d
    WHERE d.day >= u.day - 28 AND d.day < u.day
) AS before
WHERE u.is_unusual
ORDER BY u.day;

-- question: What do the last days of the data look like? (Why is 29 August 2018 not flagged?)
SELECT day, revenue, days_before, mean_before, sd_before, z, is_unusual
FROM unusual_days
WHERE day >= '2018-08-24'
ORDER BY day;
