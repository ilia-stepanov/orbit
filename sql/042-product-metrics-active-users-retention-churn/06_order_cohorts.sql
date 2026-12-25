-- 06_order_cohorts.sql: retention on the REAL orders. Of the people who placed their first
-- order in a month of 2017, what share ordered again 1, 2, 3 and 6 months later?
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/06_order_cohorts.sql
--
-- The file only reads: nothing in the database changes. It needs only the shop's tables, not
-- the made-up events. It takes about a second.
--
-- 'Joins and their traps' counted, per monthly cohort, who came back within 90 days. This file
-- builds the usual cohort table instead: one row per cohort, one column per month since the
-- first order. Each cell is "active in month N" (placed at least one order in that calendar
-- month), the same idea as day-N retention, with months instead of days.
--
-- Words used below:
--   cohort       the people whose first order falls in the same calendar month
--   month N      the calendar month N months after the cohort's month; month 0 is the
--                cohort's own month
--   person       customer_unique_id; Olist gives a new customer_id to every order
--   (extract(year ...) * 12 + extract(month ...))   a month's number counted from year 0, so
--                that the difference of two of them is the number of months between them
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== Monthly order cohorts of 2017: the share who ordered again in month 1, 2, 3 and 6 ==='
-- question: For each monthly cohort of first orders in 2017, what share of the people ordered
-- again 1, 2, 3 and 6 months after their first month?
WITH order_months AS (
    -- step 1: one row per person and month in which they ordered
    SELECT DISTINCT c.customer_unique_id AS person,
           date_trunc('month', o.order_purchase_timestamp)::date AS month
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
),
cohorts AS (
    -- step 2: each person's first month
    SELECT person, min(month) AS cohort FROM order_months GROUP BY person
),
offsets AS (
    -- step 3: for every month a person ordered in, how many months after their first one
    SELECT c.cohort, c.person,
           (extract(year FROM m.month) * 12 + extract(month FROM m.month))
         - (extract(year FROM c.cohort) * 12 + extract(month FROM c.cohort)) AS month_n
    FROM cohorts AS c
    JOIN order_months AS m ON m.person = c.person
)
SELECT cohort,
       count(DISTINCT person) AS people,
       round(100.0 * count(DISTINCT person) FILTER (WHERE month_n = 1) / count(DISTINCT person), 2) AS m1_pct,
       round(100.0 * count(DISTINCT person) FILTER (WHERE month_n = 2) / count(DISTINCT person), 2) AS m2_pct,
       round(100.0 * count(DISTINCT person) FILTER (WHERE month_n = 3) / count(DISTINCT person), 2) AS m3_pct,
       round(100.0 * count(DISTINCT person) FILTER (WHERE month_n = 6) / count(DISTINCT person), 2) AS m6_pct
FROM offsets
WHERE cohort >= date '2017-01-01' AND cohort < date '2018-01-01'
GROUP BY cohort
ORDER BY cohort;
