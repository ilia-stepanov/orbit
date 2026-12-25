-- 04_returning_customers.sql: joins and sums together: how many customers come back?
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/04_returning_customers.sql
--
-- The file only reads: it changes nothing in the database.
--
-- What this file does:
--   1. Counts the people (customer_unique_id) and how many of them placed more than one order.
--   2. Puts every person into a cohort: the month of their first order. For each cohort of
--      2017 it counts the people, and how many ordered again within 90 days.
--
-- Words used below:
--   cohort        a group of people who started at the same time, here: whose first order
--                 was in the same month
--   retention     the share of a cohort that comes back; 'Product metrics: active users,
--                 retention, churn' measures it properly, on visits to the shop
--   min()         the smallest value of a group; for timestamps, the earliest
--   date_trunc('month', t)   the timestamp t cut back to the first day of its month
--   interval '90 days'       a length of time that can be added to a timestamp
--   CASE WHEN ... THEN ... END   a value chosen by a condition; NULL when the condition fails
--   count(DISTINCT x)        counts the different values of x, so a person counted on many
--                 rows (one per order, after a join) is counted once

\echo '=== 1. People, and people with more than one order ==='
-- One row per person: their number of orders. The join orders -> customers repeats nothing:
-- customer_id is unique in customers.
SELECT count(*)                         AS people,
       count(*) FILTER (WHERE n > 1)    AS people_with_2_or_more_orders
FROM (SELECT c.customer_unique_id, count(*) AS n
      FROM orders o
      JOIN customers c ON c.customer_id = o.customer_id
      GROUP BY c.customer_unique_id) AS per_person;

\echo '=== 2. Cohorts of 2017: people, and people back within 90 days ==='
SELECT date_trunc('month', f.first_at)::date AS cohort,    -- ::date shows only the day
       count(DISTINCT f.person)              AS people,
       count(DISTINCT CASE
                        WHEN o.order_purchase_timestamp >  f.first_at
                         AND o.order_purchase_timestamp <= f.first_at + interval '90 days'
                        THEN f.person
                      END)                   AS back_within_90_days
FROM (
    -- One row per person: when was their first order?
    SELECT c.customer_unique_id AS person, min(o.order_purchase_timestamp) AS first_at
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
) AS f
-- Join back to ALL the orders of the person. This fans out on purpose: one row per order.
-- That is why the counts above use count(DISTINCT person), not count(*).
JOIN customers c ON c.customer_unique_id = f.person
JOIN orders o    ON o.customer_id = c.customer_id
WHERE f.first_at >= '2017-01-01' AND f.first_at < '2018-01-01'
GROUP BY 1                                                 -- 1: the first column, cohort
ORDER BY 1;
