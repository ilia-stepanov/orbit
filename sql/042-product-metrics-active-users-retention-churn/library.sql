-- library.sql: the questions of 'Product metrics: active users, retention, churn', each with
-- its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
--
-- Most entries read the table events, which holds MADE-UP visits: run
-- `uv run python -m orbit.data.visits` first (it makes the same table every time, from the
-- seed 42). The last two entries read only the real Olist orders.
--
-- How to check every query of the library (it runs each one, read-only, and compares the
-- number of rows):
--
--     uv run python -m orbit.data.question_library
--
-- The format of one entry (src/orbit/data/question_library.py reads it):
--     -- name: a_short_name_with_underscores      (unique in the whole library)
--     -- question: the question in plain English  (may go on over the next comment lines)
--     -- rows: the number of rows of the answer, checked by hand once
--     the query, ending with a semicolon
--
-- Words used below: a visitor is active on a day if they have at least one event that day;
-- days and months are those of the shop's clock, Brasilia time, which is why every query reads
-- event_time AT TIME ZONE 'America/Sao_Paulo' (event_time is stored in UTC); DAU and MAU are
-- the different visitors active on a day and in a calendar month; stickiness is average DAU /
-- MAU; a cohort is the visitors whose first active day falls in the same month (or week);
-- day-N retention is the share of a cohort active exactly N days after its first day, counted
-- only among the visitors whose day N is inside the data; churned means active in a month and
-- not in the next one; a person is customer_unique_id, because Olist gives every order a new
-- customer_id.

-- name: visitors_and_buyers
-- question: How many visitors does the shop have, how many of them are made up, and how many
--   paid for an order?
-- rows: 1
SELECT count(DISTINCT visitor_id)                                      AS visitors,
       count(DISTINCT visitor_id) FILTER (WHERE visitor_id LIKE 'v%')   AS made_up_visitors,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment') AS buyers
FROM events;

-- name: daily_active_users
-- question: How many different visitors used the shop on each day?
-- rows: 119
SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day,
       count(DISTINCT visitor_id)                          AS dau
FROM events
GROUP BY 1
ORDER BY 1;

-- name: dau_mau_stickiness_per_month
-- question: For each month, what were the average DAU, the MAU and the stickiness (average
--   DAU divided by MAU)?
-- rows: 4
WITH activity AS (
    -- one row per visitor and day: DISTINCT first makes the counts below much faster
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day
    FROM events
),
daily AS (
    SELECT shop_day, count(DISTINCT visitor_id) AS dau FROM activity GROUP BY shop_day
),
monthly AS (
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

-- name: retention_d1_d7_d30_by_monthly_cohort
-- question: What were the day-1, day-7 and day-30 retention of each monthly signup cohort
--   (the month of a visitor's first visit)? Count only visitors whose day N is in the data.
-- rows: 4
WITH activity AS (
    SELECT DISTINCT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS active_day
    FROM events
),
first_seen AS (
    SELECT visitor_id, min(active_day) AS first_day FROM activity GROUP BY visitor_id
),
per_visitor AS (
    SELECT f.visitor_id, f.first_day,
           bool_or(a.active_day - f.first_day = 1)  AS back_d1,
           bool_or(a.active_day - f.first_day = 7)  AS back_d7,
           bool_or(a.active_day - f.first_day = 30) AS back_d30
    FROM first_seen AS f
    JOIN activity AS a ON a.visitor_id = f.visitor_id
    GROUP BY f.visitor_id, f.first_day
),
data_end AS (
    SELECT max(active_day) AS last_day FROM activity
)
SELECT date_trunc('month', p.first_day)::date AS cohort,
       count(*)                               AS visitors,
       round(100.0 * count(*) FILTER (WHERE back_d1)
             / nullif(count(*) FILTER (WHERE p.first_day + 1 <= d.last_day), 0), 1)  AS d1_pct,
       round(100.0 * count(*) FILTER (WHERE back_d7)
             / nullif(count(*) FILTER (WHERE p.first_day + 7 <= d.last_day), 0), 1)  AS d7_pct,
       round(100.0 * count(*) FILTER (WHERE back_d30)
             / nullif(count(*) FILTER (WHERE p.first_day + 30 <= d.last_day), 0), 1) AS d30_pct
FROM per_visitor AS p
CROSS JOIN data_end AS d
GROUP BY 1
ORDER BY 1;

-- name: retention_d7_by_weekly_cohort
-- question: What was the day-7 retention of each weekly cohort of new visitors, for the whole
--   weeks from 2 April 2018 whose day 7 is in the data?
-- rows: 17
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

-- name: retention_on_day_7_or_later_april
-- question: Of the visitors who came first in April 2018, what share came back exactly on day
--   7, and what share came back on day 7 or any later day?
-- rows: 1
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

-- name: monthly_churn
-- question: Of the visitors active in each month, how many and what share were not active in
--   the next month? Leave out the last month, whose next month is not in the data.
-- rows: 3
WITH monthly AS (
    SELECT DISTINCT visitor_id,
           date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month
    FROM events
)
SELECT last.month                                    AS month,
       count(*)                                      AS active,
       count(*) FILTER (WHERE this.visitor_id IS NULL) AS churned_next_month,
       round(100.0 * count(*) FILTER (WHERE this.visitor_id IS NULL) / count(*), 1) AS churn_pct
FROM monthly AS last
LEFT JOIN monthly AS this
       ON this.visitor_id = last.visitor_id
      AND this.month = (last.month + interval '1 month')::date
WHERE last.month < (SELECT max(month) FROM monthly)
GROUP BY last.month
ORDER BY last.month;

-- name: monthly_new_retained_resurrected_churned
-- question: For each month, how many active visitors were new, retained (also active the
--   month before) or resurrected (back after a month away), and how many of the previous
--   month's visitors churned?
-- rows: 4
WITH monthly AS (
    SELECT DISTINCT visitor_id,
           date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month
    FROM events
),
first_month AS (
    SELECT visitor_id, min(month) AS first_month FROM monthly GROUP BY visitor_id
),
labelled AS (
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
SELECT c.month, c.mau, c.new, c.retained, c.resurrected, p.mau - c.retained AS churned
FROM counts AS c
LEFT JOIN counts AS p ON p.month = (c.month - interval '1 month')::date
ORDER BY c.month;

-- name: visitors_by_active_days_histogram
-- question: How many visitors were active on 1, 2, 3, 4 to 7, 8 to 14, 15 to 30 and more than
--   30 different days?
-- rows: 7
WITH per_visitor AS (
    SELECT visitor_id,
           count(DISTINCT (event_time AT TIME ZONE 'America/Sao_Paulo')::date) AS days
    FROM events
    GROUP BY visitor_id
)
SELECT CASE
           WHEN days <= 3  THEN days::text
           WHEN days <= 7  THEN '4-7'
           WHEN days <= 14 THEN '8-14'
           WHEN days <= 30 THEN '15-30'
           ELSE '31+'
       END      AS active_days,
       count(*) AS visitors,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM per_visitor
GROUP BY 1
ORDER BY min(days);

-- name: page_dwell_time_histogram
-- question: How long do visitors stay on a page before their next step in the same session
--   (dwell time), in buckets from under 10 seconds to 30 minutes?
-- rows: 6
WITH next_step AS (
    SELECT event_type,
           extract(epoch FROM
                   lead(event_time) OVER (PARTITION BY visitor_id ORDER BY event_time, event_id)
                   - event_time) AS seconds
    FROM events
)
SELECT CASE
           WHEN seconds < 10  THEN '1. under 10 s'
           WHEN seconds < 30  THEN '2. 10-30 s'
           WHEN seconds < 60  THEN '3. 30-60 s'
           WHEN seconds < 120 THEN '4. 1-2 min'
           WHEN seconds < 600 THEN '5. 2-10 min'
           ELSE '6. 10-30 min'
       END      AS dwell,
       count(*) AS page_views,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM next_step
WHERE event_type = 'page_view' AND seconds <= 30 * 60
GROUP BY 1
ORDER BY 1;

-- name: customers_by_number_of_orders
-- question: How many customers (people) placed 1, 2, 3 or more orders in the shop?
-- rows: 9
WITH per_person AS (
    SELECT c.customer_unique_id, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_unique_id
)
SELECT orders, count(*) AS customers
FROM per_person
GROUP BY orders
ORDER BY orders;

-- name: order_cohorts_2017_repeat_months
-- question: For each monthly cohort of first orders in 2017, what share of the people ordered
--   again 1, 2, 3 and 6 months after the month of their first order?
-- rows: 12
WITH order_months AS (
    SELECT DISTINCT c.customer_unique_id AS person,
           date_trunc('month', o.order_purchase_timestamp)::date AS month
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
),
cohorts AS (
    SELECT person, min(month) AS cohort FROM order_months GROUP BY person
),
offsets AS (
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
