-- library.sql: the questions of 'Why did the number drop?', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them. The
-- experiment of the iteration itself is in labs/047-why-did-the-number-drop/; these entries
-- read only the shop's own tables.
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
-- placed on a day, all order statuses, no delivery costs; "the usual day" is the same weekday
-- in each of the 4 weeks before (for a Tuesday, the 4 Tuesdays before it); a correlated
-- subquery is a query in brackets that uses a column of the outer row (here d.day), so it runs
-- once per row; percentile_cont(0.5) WITHIN GROUP (ORDER BY x) is the median of x, the middle
-- value; points are a segment's change divided by the total usual revenue, times 100, so that
-- the points of all segments add up to the total change in percent.

-- name: revenue_vs_usual_weekday
-- question: For each day, how did revenue compare with the median of the same weekday in the
--   four weeks before? The change is unknown when none of those four days had a sale.
-- rows: 616
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
with_usual AS (
    -- A correlated subquery: a median cannot be a window function in PostgreSQL.
    SELECT d.day,
           d.revenue,
           (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
            FROM daily AS p
            WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))::numeric AS usual
    FROM daily AS d
)
SELECT day,
       to_char(day, 'Dy') AS weekday,
       revenue,
       round(usual, 2) AS usual_median,
       round(100 * (revenue - usual) / NULLIF(usual, 0), 1) AS change_pct
FROM with_usual
ORDER BY day;

-- name: days_ten_percent_below_usual
-- question: On which days from March 2017 to July 2018 was revenue at least 10% below the
--   median of the same weekday in the four weeks before?
-- rows: 143
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
with_usual AS (
    SELECT d.day,
           d.revenue,
           (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
            FROM daily AS p
            WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28))::numeric AS usual
    FROM daily AS d
)
SELECT day,
       to_char(day, 'Dy') AS weekday,
       revenue,
       round(usual, 2) AS usual_median,
       round(100 * (revenue - usual) / usual, 1) AS change_pct
FROM with_usual
WHERE day BETWEEN '2017-03-01' AND '2018-07-31'   -- complete months, with 4 weeks before
  AND revenue <= 0.9 * usual
ORDER BY change_pct;

-- name: revenue_change_by_state_2018_05_23
-- question: On Wednesday 23 May 2018, how much did each customer state's revenue change
--   against its usual Wednesday (the average of the four Wednesdays before), and how many
--   points of the total change does each state explain?
-- rows: 25
WITH picked AS (
    SELECT c.customer_state AS segment,
           o.order_purchase_timestamp::date AS day,
           i.price
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp::date IN
          ('2018-05-23', '2018-05-16', '2018-05-09', '2018-05-02', '2018-04-25')
),
per_segment AS (
    SELECT segment,
           coalesce(sum(price) FILTER (WHERE day = '2018-05-23'), 0)      AS today,
           coalesce(sum(price) FILTER (WHERE day <> '2018-05-23'), 0) / 4 AS usual
    FROM picked
    GROUP BY segment
)
SELECT segment AS customer_state,
       today,
       round(usual, 2)                                         AS usual,
       round(today - usual, 2)                                 AS change,
       round(100 * (today - usual) / NULLIF(usual, 0), 1)      AS change_pct,
       round(100 * (today - usual) / sum(usual) OVER (), 2)    AS points
FROM per_segment
ORDER BY change, segment;
