-- 02_active_users.sql: how many people use the shop each day and each month (DAU, MAU), and
-- how often they come (stickiness).
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/02_active_users.sql
--
-- The file only reads: nothing in the database changes. It takes about ten seconds.
--
-- What this file does:
--   1. Counts the daily active users of two weeks of May: the weekly rhythm, and a day that
--      has no row at all.
--   2. Puts, for each month, the average DAU, the MAU and the stickiness side by side.
--   3. Shows why MAU is not the sum of the DAUs: the same person is counted on many days.
--
-- Words used below:
--   active       a visitor is active on a day if they have at least one event that day
--                (any event: a page view is enough)
--   DAU          daily active users: the number of DIFFERENT visitors active on one day
--   MAU          monthly active users: the number of different visitors active at least
--                once in one calendar month
--   stickiness   average DAU / MAU: the share of the month's users that come on an average
--                day; 0.10 means "on a typical day, one in ten of this month's users comes"
--   shop_day     the date of an event on the shop's clock (Brasilia time):
--                (event_time AT TIME ZONE 'America/Sao_Paulo')::date. event_time is stored
--                in UTC, the world's reference clock, which is 3 hours ahead of Brasilia;
--                without this, an event at 22:00 in Sao Paulo would count on the next day.
--   count(DISTINCT x)   counts each different value of x once
--   date_trunc('month', d)   the first day of d's month: groups days into months
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. DAU of two weeks of May ==='
-- question: How many different visitors used the shop on each day of 10 to 23 May 2018?
WITH activity AS (
    SELECT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day
    FROM events
)
SELECT shop_day,
       to_char(shop_day, 'Dy')    AS weekday,
       count(DISTINCT visitor_id) AS dau
FROM activity
WHERE shop_day BETWEEN date '2018-05-10' AND date '2018-05-23'
GROUP BY shop_day
ORDER BY shop_day;

\echo '=== 2. Average DAU, MAU and stickiness per month ==='
-- question: For each month, what were the average DAU, the MAU and the stickiness (DAU / MAU)?
WITH activity AS (
    -- one row per visitor and day: DISTINCT first makes the counts below much faster
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day
    FROM events
),
daily AS (
    -- one row per day: its number of different visitors
    SELECT shop_day, count(DISTINCT visitor_id) AS dau
    FROM activity
    GROUP BY shop_day
),
monthly AS (
    -- one row per month: its number of different visitors
    SELECT date_trunc('month', shop_day)::date AS month, count(DISTINCT visitor_id) AS mau
    FROM activity
    GROUP BY 1
)
SELECT m.month,
       count(d.shop_day)            AS days_with_events,
       round(avg(d.dau))            AS avg_dau,
       m.mau,
       round(avg(d.dau) / m.mau, 3) AS stickiness
FROM monthly AS m
JOIN daily AS d ON date_trunc('month', d.shop_day) = m.month
GROUP BY m.month, m.mau
ORDER BY m.month;

\echo '=== 3. MAU is not the sum of the DAUs (June) ==='
-- The sum of 30 DAUs counts a person once for every day they came; MAU counts them once.
WITH june AS (
    SELECT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day
    FROM events
    WHERE (event_time AT TIME ZONE 'America/Sao_Paulo')::date
          BETWEEN date '2018-06-01' AND date '2018-06-30'
)
SELECT (SELECT sum(dau) FROM (SELECT count(DISTINCT visitor_id) AS dau
                              FROM june GROUP BY shop_day) AS daily) AS sum_of_daily_users,
       (SELECT count(DISTINCT visitor_id) FROM june)                AS mau;
