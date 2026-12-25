-- library.sql: the questions of 'Window functions: comparing rows in time', each with its
-- verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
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
-- Words used below: revenue is the sum of the item prices (order_items.price) of the orders
-- placed on a day or in a month, all order statuses, no delivery costs; LAG(x) is the value of
-- x in the row before, in the order of OVER (...); LEAD(x) in the row after; growth in percent
-- is 100 * (new - old) / old; a complete month is a month in which every day had a sale; a
-- person is customer_unique_id, because Olist gives every order a new customer_id.

-- name: revenue_day_over_day
-- question: What was the revenue of each day, and how did it change against the day before?
--   Only a real day before counts: after a day without sales the change is unknown.
-- rows: 616
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT day,
       revenue,
       CASE WHEN lag(day) OVER w = day - 1 THEN lag(revenue) OVER w END AS day_before,
       CASE WHEN lag(day) OVER w = day - 1
            THEN round(100 * (revenue - lag(revenue) OVER w) / NULLIF(lag(revenue) OVER w, 0), 1)
       END AS dod_pct
FROM daily
WINDOW w AS (ORDER BY day)
ORDER BY day;

-- name: revenue_same_day_last_week
-- question: What was the revenue of each day against the same weekday one week before?
-- rows: 616
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT t.day,
       t.revenue,
       w.revenue                                                     AS same_day_last_week,
       round(100 * (t.revenue - w.revenue) / NULLIF(w.revenue, 0), 1) AS wow_pct
FROM daily AS t
LEFT JOIN daily AS w ON w.day = t.day - 7
ORDER BY t.day;

-- name: average_revenue_per_weekday
-- question: What is the average daily revenue of each day of the week, over the complete
--   months from February 2017 to July 2018?
-- rows: 7
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2017-02-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1
)
SELECT extract(isodow FROM day) AS weekday_number, to_char(day, 'Dy') AS weekday,
       round(avg(revenue), 2) AS average_revenue
FROM daily
GROUP BY 1, 2
ORDER BY 1;

-- name: revenue_month_over_month
-- question: What was the revenue of each month, and its growth against the month before?
--   Is the month complete (every day had a sale)?
-- rows: 24
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           sum(i.price)                                          AS revenue,
           count(DISTINCT o.order_purchase_timestamp::date)      AS days_with_sales
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT month,
       revenue,
       days_with_sales = extract(day FROM month + interval '1 month' - interval '1 day') AS is_complete,
       CASE WHEN lag(month) OVER w = month - interval '1 month'
            THEN round(100 * (revenue - lag(revenue) OVER w) / NULLIF(lag(revenue) OVER w, 0), 1)
       END AS mom_pct
FROM monthly
WINDOW w AS (ORDER BY month)
ORDER BY month;

-- name: revenue_year_over_year
-- question: What was the revenue of each month against the same month one year before?
-- rows: 24
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
)
SELECT m.month,
       m.revenue,
       y.revenue                                                     AS revenue_year_before,
       round(100 * (m.revenue - y.revenue) / NULLIF(y.revenue, 0), 1) AS yoy_pct
FROM monthly AS m
LEFT JOIN monthly AS y ON y.month = m.month - interval '1 year'
ORDER BY m.month;

-- name: revenue_feb_to_jul_2018_vs_2017
-- question: How much more revenue did February to July 2018 bring than February to July
--   2017, in percent?
-- rows: 1
SELECT sum(i.price) FILTER (WHERE o.order_purchase_timestamp >= '2017-02-01'
                              AND o.order_purchase_timestamp <  '2017-08-01') AS feb_jul_2017,
       sum(i.price) FILTER (WHERE o.order_purchase_timestamp >= '2018-02-01'
                              AND o.order_purchase_timestamp <  '2018-08-01') AS feb_jul_2018,
       round(100 * (sum(i.price) FILTER (WHERE o.order_purchase_timestamp >= '2018-02-01'
                                           AND o.order_purchase_timestamp <  '2018-08-01')
                  / sum(i.price) FILTER (WHERE o.order_purchase_timestamp >= '2017-02-01'
                                           AND o.order_purchase_timestamp <  '2017-08-01') - 1), 1)
           AS yoy_pct
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id;

-- name: compound_monthly_revenue_growth
-- question: By how much did revenue grow per month on average, as a compound rate, from
--   February 2017 to July 2018?
-- rows: 1
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    WHERE o.order_purchase_timestamp >= '2017-02-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1
)
SELECT round(100 * (power((SELECT revenue FROM monthly ORDER BY month DESC LIMIT 1)
                        / (SELECT revenue FROM monthly ORDER BY month LIMIT 1),
                          1.0 / (count(*) - 1)) - 1), 1) AS compound_pct_per_month
FROM monthly;

-- name: second_order_per_person
-- question: For each person who ordered at least twice, when were the first and the second
--   order, and how long did they wait between them?
-- rows: 2997
WITH person_orders AS (
    SELECT c.customer_unique_id AS person,
           o.order_id,
           o.order_purchase_timestamp AS ordered_at,
           row_number() OVER w AS n,
           lag(o.order_purchase_timestamp) OVER w AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT person, order_id AS second_order_id, previous_at AS first_at, ordered_at AS second_at,
       ordered_at - previous_at AS waited
FROM person_orders
WHERE n = 2
ORDER BY person;

-- name: median_wait_before_second_order
-- question: How many people placed a second order, and what was the median wait in days
--   between their first and second order?
-- rows: 1
WITH person_orders AS (
    SELECT o.order_purchase_timestamp AS ordered_at,
           row_number() OVER w AS n,
           lag(o.order_purchase_timestamp) OVER w AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT count(*) AS people,
       round((percentile_cont(0.5) WITHIN GROUP (
           ORDER BY extract(epoch FROM ordered_at - previous_at) / 86400))::numeric, 1) AS median_days
FROM person_orders
WHERE n = 2;

-- name: share_of_people_who_ordered_again
-- question: Of all the people who placed an order, how many ordered again, and what share is
--   that?
-- rows: 1
WITH person_orders AS (
    SELECT row_number() OVER w AS n,
           lead(o.order_purchase_timestamp) OVER w AS next_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT count(*) AS people, count(next_at) AS ordered_again,
       round(100.0 * count(next_at) / count(*), 2) AS ordered_again_pct
FROM person_orders
WHERE n = 1;
