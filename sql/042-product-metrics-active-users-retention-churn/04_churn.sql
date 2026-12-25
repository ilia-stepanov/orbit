-- 04_churn.sql: who was active last month and not this month (churn), and where this month's
-- users come from (new, retained, resurrected).
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/04_churn.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds.
--
-- What this file does:
--   1. Monthly churn: of the visitors active in one month, how many were not active in the
--      next month. July is left out: its "next month" is not in the data.
--   2. The same split from the other side: every month's MAU is new + retained + resurrected
--      visitors, and the churned ones are those of last month who did not come back.
--
-- Words used below:
--   churned      active in the previous month, not active in this month
--   churn rate   churned / active in the previous month
--   retained     active in this month and in the previous month
--   new          active this month for the first time ever
--   resurrected  active this month, not in the previous month, but in some month before it
--   LEFT JOIN    keeps every row of the left table; where the right table has no partner,
--                its columns are NULL ('Joins and their traps')
--   interval '1 month'   one calendar month, added to a date
--   AT TIME ZONE 'America/Sao_Paulo'   reads a moment (stored in UTC) on the shop's clock,
--                Brasilia time, so that days and months are the shop's days and months
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. Monthly churn: active last month, not this month ==='
-- question: Of the visitors active in each month, how many and what share were not active in
-- the next month?
WITH monthly AS (
    -- one row per visitor and month in which they were active
    SELECT DISTINCT visitor_id, date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month
    FROM events
)
SELECT last.month                       AS month,
       count(*)                         AS active,
       count(*) FILTER (WHERE this.visitor_id IS NULL) AS churned_next_month,
       round(100.0 * count(*) FILTER (WHERE this.visitor_id IS NULL) / count(*), 1) AS churn_pct
FROM monthly AS last
LEFT JOIN monthly AS this
       ON this.visitor_id = last.visitor_id
      AND this.month = (last.month + interval '1 month')::date
WHERE last.month < date '2018-07-01'     -- July's next month is not in the data
GROUP BY last.month
ORDER BY last.month;

\echo '=== 2. Where each month''s users come from ==='
-- question: For each month, how many active visitors were new, retained or resurrected, and
-- how many of the previous month's visitors churned?
WITH monthly AS (
    SELECT DISTINCT visitor_id, date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month
    FROM events
),
first_month AS (
    SELECT visitor_id, min(month) AS first_month FROM monthly GROUP BY visitor_id
),
labelled AS (
    -- one row per visitor and active month, with a label
    SELECT m.month,
           CASE
               WHEN m.month = f.first_month THEN 'new'
               WHEN prev.visitor_id IS NOT NULL THEN 'retained'
               ELSE 'resurrected'
           END AS status
    FROM monthly AS m
    JOIN first_month AS f ON f.visitor_id = m.visitor_id
    LEFT JOIN monthly AS prev
           ON prev.visitor_id = m.visitor_id
          AND prev.month = (m.month - interval '1 month')::date
),
counts AS (
    SELECT month,
           count(*)                                       AS mau,
           count(*) FILTER (WHERE status = 'new')         AS new,
           count(*) FILTER (WHERE status = 'retained')    AS retained,
           count(*) FILTER (WHERE status = 'resurrected') AS resurrected
    FROM labelled
    GROUP BY month
)
SELECT c.month, c.mau, c.new, c.retained, c.resurrected,
       -- last month's users who are not retained this month have churned
       p.mau - c.retained AS churned
FROM counts AS c
LEFT JOIN counts AS p ON p.month = (c.month - interval '1 month')::date
ORDER BY c.month;
