-- angry_customers.sql: how many of the shop's customers are angry, and how much of that anger
-- comes with a late delivery. The numbers behind 'From a business goal to an ML task'.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/023-from-a-business-goal-to-an-ml-task/angry_customers.sql
--
--     -i   pass the file from this computer into psql inside the container
--
-- Each answer is printed under a short title (\echo prints a line of text), so you can see
-- which answer belongs to which step.
--
-- It only reads: the first command below switches the session to read-only, so the database
-- refuses any command that would change data. The whole file takes less than a second.
--
-- What this file does:
--   1. The business metric: the share of reviewed orders whose review gave 1 or 2 stars,
--      for the whole shop and for three groups of orders: delivered on time, delivered
--      late, not delivered.
--   2. The same share by how many days early or late the parcel came.
--   3. How long the shop waits for each answer: the delivery, the promise, the review.
--   4. How many orders a day the shop gets: the size of the job a model would have.
--
-- Words used below:
--   angry          our definition for this page: an order whose review gave 1 or 2 stars
--                  (out of 5). If an order has several reviews, its worst score counts.
--   late           the label of 'The first prediction': delivered on a later DAY than the
--                  promised day. Only delivered orders with a delivery date have it.
--   business metric  the number the company cares about; here, the share of angry orders.
--   grain          what one row stands for. order_reviews has one row per review, and 547
--                  orders have two or three reviews, so the reviews are first squeezed into
--                  one row per order (the CTE per_order) before any join.
--   CTE            a named step of a query: WITH name AS (...), read like a table.
--   FILTER         count(*) FILTER (WHERE ...) counts only the rows that pass the test inside.
--   percentile_cont(0.5)  the median: the middle value when all values are sorted.

-- Read-only for the rest of this session: a mistake below cannot change the shop.
SET default_transaction_read_only = on;
-- \pset footer off: do not print "(N rows)" under each answer.
\pset footer off

-- Step 1: the business metric, for the whole shop and per group of orders.
\echo '1. Angry orders (worst review 1 or 2 stars) per group; the last row is the whole shop'
-- Why count(p.order_id) and not count(*) for the reviewed orders: after the LEFT JOIN, an
-- order without a review has NULL in every column of per_order, and count(column) skips
-- NULLs. Orders without a review are "unknown", not "happy", so they stay out of the share.
WITH per_order AS (
    SELECT order_id, min(review_score) AS worst_score   -- one row per order: its worst review
    FROM order_reviews
    GROUP BY order_id
),
grouped AS (
    SELECT order_id,
           CASE
               WHEN order_status <> 'delivered' OR order_delivered_customer_date IS NULL
                   THEN '3 not delivered'
               WHEN order_delivered_customer_date::date > order_estimated_delivery_date::date
                   THEN '2 delivered late'
               ELSE '1 delivered on time'
           END AS order_group                            -- the number in front sorts the rows
    FROM orders
)
SELECT order_group,
       count(*)                                        AS orders,
       count(p.order_id)                               AS reviewed,
       count(*) FILTER (WHERE p.worst_score <= 2)      AS angry,
       round(100.0 * count(*) FILTER (WHERE p.worst_score <= 2)
             / count(p.order_id), 2)                   AS angry_pct
FROM grouped g
LEFT JOIN per_order p USING (order_id)
GROUP BY ROLLUP (order_group)        -- ROLLUP adds one more row: the total of all groups
ORDER BY order_group;                -- the total row has NULL as its group, so it comes last

-- Step 2: the angry share by how many days early or late the parcel came.
\echo '2. Angry share by how early or late the parcel came (delivered orders with a review)'
-- days_late is the delivered day minus the promised day: -3 means three days early,
-- 0 means on the promised day, 2 means two days late.
WITH per_order AS (
    SELECT order_id, min(review_score) AS worst_score
    FROM order_reviews
    GROUP BY order_id
),
delivered AS (
    SELECT order_id,
           order_delivered_customer_date::date - order_estimated_delivery_date::date AS days_late
    FROM orders
    WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL
)
SELECT CASE
           WHEN days_late <= -8 THEN 'a) 8 or more days early'
           WHEN days_late <= 0  THEN 'b) 0 to 7 days early'
           WHEN days_late = 1   THEN 'c) 1 day late'
           WHEN days_late <= 3  THEN 'd) 2 to 3 days late'
           WHEN days_late <= 7  THEN 'e) 4 to 7 days late'
           ELSE                      'f) 8 or more days late'
       END                                                      AS delivered,
       count(*)                                                 AS reviewed,
       round(100.0 * count(*) FILTER (WHERE p.worst_score <= 2)
             / count(*), 1)                                     AS angry_pct
FROM delivered d
JOIN per_order p USING (order_id)    -- an inner join: only orders that have a review
GROUP BY 1                           -- 1 = the first column of the SELECT
ORDER BY 1;

-- Step 3: how long until each answer is known, in days after the purchase (medians).
\echo '3. Days after the purchase (medians): the promise, the delivery, the answered review'
-- The promise is counted in whole days; the delivery and the review have a time of day,
-- so their difference is turned from seconds (epoch) into days.
SELECT round((percentile_cont(0.5) WITHIN GROUP (
           ORDER BY order_estimated_delivery_date::date - order_purchase_timestamp::date
       ))::numeric, 1)                                             AS promised_days,
       round((percentile_cont(0.5) WITHIN GROUP (
           ORDER BY extract(epoch FROM order_delivered_customer_date - order_purchase_timestamp)
                    / 86400                                        -- 86,400 seconds in a day
       ))::numeric, 1)                                             AS delivered_after_days
FROM orders
WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL;

SELECT round((percentile_cont(0.5) WITHIN GROUP (
           ORDER BY extract(epoch FROM r.review_answer_timestamp - o.order_purchase_timestamp)
                    / 86400
       ))::numeric, 1)                                             AS review_answered_after_days
FROM order_reviews r
JOIN orders o USING (order_id)
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL;

-- Step 4: the size of the job. Orders per day from January to August 2018 (the last full
-- months of the data), and the busiest day of all.
\echo '4. The size of the job: orders per day in 2018, and the busiest day'
SELECT count(*)                                                        AS orders,
       count(DISTINCT order_purchase_timestamp::date)                  AS days,
       round(count(*)::numeric / count(DISTINCT order_purchase_timestamp::date)) AS per_day
FROM orders
WHERE order_purchase_timestamp >= '2018-01-01' AND order_purchase_timestamp < '2018-09-01';

SELECT order_purchase_timestamp::date AS busiest_day, count(*) AS orders
FROM orders
GROUP BY 1
ORDER BY 2 DESC
LIMIT 1;
