-- 04_pivot.sql: turn rows into columns. One row per month, one column per device, the way a
-- report or a spreadsheet shows it.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/04_pivot.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds. Part 4 fails
-- ON PURPOSE with a syntax error, to show that PostgreSQL has no PIVOT command; psql prints
-- the error and goes on.
--
-- What this file does:
--   1. The long form: one row per month and device, with the number of payments.
--   2. The same numbers pivoted with CASE WHEN: one row per month, one column per device.
--   3. The same pivot with PostgreSQL's FILTER, and a column per step of the funnel.
--   4. The PIVOT keyword of other databases, which PostgreSQL does not know.
--
-- Words used below:
--   long form    one row per combination (month, device) and one column per measure; easy
--                for a database, hard to read for a person
--   wide form    one row per month and one column per device; what a report shows
--   pivot        turning the values of one column (the devices) into columns of their own
--   conditional aggregation   an aggregate that only looks at the rows meeting a condition:
--                sum(CASE WHEN device = 'mobile' THEN 1 ELSE 0 END) counts the mobile rows
--   CASE WHEN c THEN a END   with no ELSE, gives NULL when c is false; count(x) skips NULLs,
--                so count(CASE WHEN c THEN 1 END) also counts the rows where c is true
--   payment      an event of the type payment: one real order of the shop, at its moment
--   shop month   date_trunc('month', ...) of the shop's day: the first day of the month
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. The long form: payments per month and device ==='
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       device,
       count(*) AS payments
FROM events
WHERE event_type = 'payment'
GROUP BY 1, 2
ORDER BY 1, 2;

\echo '=== 2. The pivot with CASE WHEN: one column per device ==='
-- question: How many payments did the shop get each month on mobile, on desktop and on
--   tablet, one column per device?
-- Every payment row goes into exactly one of the three sums: the CASE gives 1 in its own
-- device's column and 0 in the others. The last column is the total of the row.
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       sum(CASE WHEN device = 'mobile'  THEN 1 ELSE 0 END) AS mobile,
       sum(CASE WHEN device = 'desktop' THEN 1 ELSE 0 END) AS desktop,
       sum(CASE WHEN device = 'tablet'  THEN 1 ELSE 0 END) AS tablet,
       count(*)                                            AS all_devices
FROM events
WHERE event_type = 'payment'
GROUP BY 1
ORDER BY 1;

\echo '=== 3. The pivot with FILTER: one column per step of the funnel ==='
-- question: How many events of each step (page view, basket, checkout, payment) did each
--   month have, one column per step?
-- FILTER (WHERE ...) is PostgreSQL's shorter way to write the same conditional aggregation.
-- (These are EVENTS, not people: good for the load on the website, not for a funnel.)
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       count(*) FILTER (WHERE event_type = 'page_view')   AS page_views,
       count(*) FILTER (WHERE event_type = 'add_to_cart') AS baskets,
       count(*) FILTER (WHERE event_type = 'checkout')    AS checkouts,
       count(*) FILTER (WHERE event_type = 'payment')     AS payments
FROM events
GROUP BY 1
ORDER BY 1;

\echo '=== 4. PIVOT, the keyword of other databases (fails here on purpose) ==='
-- SQL Server, Oracle, Snowflake, BigQuery and DuckDB accept a PIVOT clause like this one.
-- PostgreSQL does not: it answers "syntax error at or near "("". In PostgreSQL, write the
-- pivot with CASE WHEN or FILTER, as above.
SELECT * FROM events PIVOT (count(*) FOR device IN ('mobile', 'desktop', 'tablet'));
