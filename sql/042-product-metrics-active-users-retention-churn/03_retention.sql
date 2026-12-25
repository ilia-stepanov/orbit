-- 03_retention.sql: of the people who came for the first time in a month, how many came back
-- one day, seven days and thirty days later? (day-1, day-7 and day-30 retention by cohort)
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/03_retention.sql
--
-- The file only reads: nothing in the database changes. It takes about ten seconds.
--
-- What this file does:
--   1. The answer to the interview question: day-1, day-7 and day-30 retention for each
--      monthly cohort, counting only the visitors whose day 1, 7 or 30 is inside the data.
--   2. The same without that care, to see the trap: the young cohorts look as if nobody came
--      back, because their day 30 has not happened yet.
--   3. Weekly cohorts: the week whose day 7 falls on the days without events looks worse.
--   4. Two ways to say "came back on day 7": exactly on day 7, or on day 7 or any later day.
--
-- Words used below:
--   cohort       a group of people who started at the same time; here the visitors whose
--                first event falls in the same month (or week): the signup cohort
--   first_day    the date of a visitor's first event (our "signup": the shop has no accounts)
--   day N        the date N days after first_day; day 0 is first_day itself
--   day-N retention   the share of a cohort that is active exactly on day N
--   eligible     a visitor whose day N is not later than the last day of the data, so we
--                can see whether they came; only they belong in the share
--   active_day - first_day   in PostgreSQL, one date minus another is a whole number of days
--   count(*) FILTER (WHERE ...)   counts only the rows for which the condition is true
--   nullif(x, 0)   gives NULL when x is 0, so that a division by zero gives NULL, not an error
--   shop_day     the date of an event on the shop's clock (Brasilia time), as in
--                02_active_users.sql: (event_time AT TIME ZONE 'America/Sao_Paulo')::date
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. Day-1, day-7 and day-30 retention by monthly cohort ==='
-- question: What were the day-1, day-7 and day-30 retention of each monthly signup cohort?
WITH activity AS (
    -- step 1: one row per visitor and day on which they were active
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS active_day
    FROM events
),
first_seen AS (
    -- step 2: each visitor's first day, and the cohort it belongs to
    SELECT visitor_id, min(active_day) AS first_day
    FROM activity
    GROUP BY visitor_id
),
per_visitor AS (
    -- step 3: one row per visitor, with yes/no: active on day 1? on day 7? on day 30?
    -- The join gives one row per active day of the visitor (a fan-out on purpose);
    -- bool_or(...) is true if the condition is true on at least one of those rows.
    SELECT f.visitor_id, f.first_day,
           bool_or(a.active_day - f.first_day = 1)  AS back_d1,
           bool_or(a.active_day - f.first_day = 7)  AS back_d7,
           bool_or(a.active_day - f.first_day = 30) AS back_d30
    FROM first_seen AS f
    JOIN activity AS a ON a.visitor_id = f.visitor_id
    GROUP BY f.visitor_id, f.first_day
),
data_end AS (
    -- the last day of the data: a visitor whose day N is later cannot be judged yet
    SELECT max(active_day) AS last_day FROM activity
)
SELECT date_trunc('month', p.first_day)::date AS cohort,
       count(*)                               AS visitors,
       round(100.0 * count(*) FILTER (WHERE back_d1)
             / nullif(count(*) FILTER (WHERE p.first_day + 1 <= d.last_day), 0), 1)  AS d1_pct,
       round(100.0 * count(*) FILTER (WHERE back_d7)
             / nullif(count(*) FILTER (WHERE p.first_day + 7 <= d.last_day), 0), 1)  AS d7_pct,
       round(100.0 * count(*) FILTER (WHERE back_d30)
             / nullif(count(*) FILTER (WHERE p.first_day + 30 <= d.last_day), 0), 1) AS d30_pct,
       count(*) FILTER (WHERE p.first_day + 30 <= d.last_day) AS eligible_d30
FROM per_visitor AS p
CROSS JOIN data_end AS d
GROUP BY 1
ORDER BY 1;

\echo '=== 2. The trap: dividing by the whole cohort ==='
-- The same day-30 share, divided by ALL visitors of the cohort. Most of July's visitors have
-- no day 30 in the data yet, so July looks as if almost nobody comes back.
WITH activity AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS active_day
    FROM events
),
first_seen AS (
    SELECT visitor_id, min(active_day) AS first_day FROM activity GROUP BY visitor_id
)
SELECT date_trunc('month', f.first_day)::date AS cohort,
       count(DISTINCT f.visitor_id) AS visitors,
       round(100.0 * count(DISTINCT f.visitor_id) FILTER (WHERE a.active_day - f.first_day = 30)
             / count(DISTINCT f.visitor_id), 1) AS d30_pct_wrong
FROM first_seen AS f
JOIN activity AS a ON a.visitor_id = f.visitor_id
GROUP BY 1
ORDER BY 1;

\echo '=== 3. Weekly cohorts: day-7 retention ==='
-- date_trunc('week', d) gives the Monday of d's week. A visitor who came first on Tuesday
-- 26 June has day 7 on Tuesday 3 July: a day without events. So that week's day 7 looks low.
-- The weeks start on 2 April, the first Monday of the data, so that every week is whole.
WITH activity AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS active_day
    FROM events
),
first_seen AS (
    SELECT visitor_id, min(active_day) AS first_day FROM activity GROUP BY visitor_id
),
per_visitor AS (
    SELECT f.visitor_id, f.first_day, bool_or(a.active_day - f.first_day = 7) AS back_d7
    FROM first_seen AS f
    JOIN activity AS a ON a.visitor_id = f.visitor_id
    GROUP BY f.visitor_id, f.first_day
)
SELECT date_trunc('week', first_day)::date AS cohort_week,
       count(*)                            AS visitors,
       round(100.0 * count(*) FILTER (WHERE back_d7) / count(*), 1) AS d7_pct
FROM per_visitor
WHERE first_day >= date '2018-04-02' AND first_day + 7 <= date '2018-07-31'
GROUP BY 1
ORDER BY 1;

\echo '=== 4. Exactly on day 7, or on day 7 or later? (April cohort) ==='
-- question: For the April cohort, what share came back exactly on day 7, and what share came
-- back on day 7 or any later day?
WITH activity AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS active_day
    FROM events
),
first_seen AS (
    SELECT visitor_id, min(active_day) AS first_day FROM activity GROUP BY visitor_id
),
per_visitor AS (
    SELECT f.visitor_id,
           bool_or(a.active_day - f.first_day = 7)  AS on_day_7,
           bool_or(a.active_day - f.first_day >= 7) AS on_day_7_or_later
    FROM first_seen AS f
    JOIN activity AS a ON a.visitor_id = f.visitor_id
    WHERE f.first_day < date '2018-05-01'
    GROUP BY f.visitor_id
)
SELECT count(*) AS april_visitors,
       round(100.0 * count(*) FILTER (WHERE on_day_7) / count(*), 1)          AS exactly_day_7_pct,
       round(100.0 * count(*) FILTER (WHERE on_day_7_or_later) / count(*), 1) AS day_7_or_later_pct
FROM per_visitor;
