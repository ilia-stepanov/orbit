-- 05_as_of_and_attribution.sql: which channel gets the credit for a sale?
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
-- (the table events is made by that script, 'Product metrics: active users, retention, churn'):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/045-time-dates-and-missing-days/05_as_of_and_attribution.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds.
--
-- What this file does:
--   1. Shows one buyer's touches and the three answers to "which channel sold this?".
--   2. Finds, for every payment, the visitor's latest event that did NOT come in directly,
--      at or before the payment: an as-of join, written with LATERAL.
--   3. Finds the same with a join followed by DISTINCT ON, to compare.
--   4. Gives every channel its credit by three rules: first touch, last touch and last
--      non-direct touch, in payments and in money.
--   5. Measures how far apart a buyer's first touch and their payment are.
--
-- Words used below:
--   channel          where a visit came from: search, ads, social, direct (typed the address
--                    or used a bookmark), email. In events every row of one visit (session)
--                    carries the channel of that visit. Made up by the generator.
--   touch            a visit of the buyer before the sale, with its channel
--   attribution      deciding which channel gets the credit for a sale
--   first touch      the credit goes to the channel of the visitor's very first event
--   last touch       the credit goes to the channel of the visit that ended in the payment
--                    (the payment event's own channel)
--   last non-direct touch   the latest touch at or before the payment whose channel is not
--                    "direct"; if every touch was direct, the sale stays "direct"
--   as-of join       for each row of one table, the LATEST row of another table AT OR BEFORE
--                    that row's time (here: the latest non-direct event before a payment)
--   LATERAL          a subquery in FROM that may use the columns of the tables before it,
--                    so it runs once for each of their rows; with ORDER BY ... LIMIT 1 it
--                    picks one row per outer row ('Messy data in SQL' teaches it in full)
--   ON true          the LATERAL subquery already chose the matching row, so the join itself
--                    needs no condition; LEFT JOIN ... ON true keeps a payment even when the
--                    subquery finds nothing
--   DISTINCT ON (x)  keeps the first row of every value of x, in the order of ORDER BY
--                    ('Duplicates and upserts')
--   revenue          sum(payment_value) of the order in order_payments (real Olist money)

SET TIME ZONE 'America/Sao_Paulo';

\echo '=== 1. One buyer: three rules, three answers ==='
SELECT event_time, event_type, channel
FROM events
WHERE visitor_id = '0034c76b7e6a17d738375b99afc2f01e'
ORDER BY event_time;
-- First touch: social (5 May). Last touch: search (the visit of 7 May that paid). Last
-- non-direct touch: search as well, because neither visit was direct.

\echo '=== 2. As-of join with LATERAL: the latest non-direct touch at or before each payment ==='
-- For each payment p, the subquery walks backwards from p's moment through the index on
-- (visitor_id, event_time) and stops at the first event whose channel is not direct.
SELECT COALESCE(t.channel, 'direct') AS last_non_direct_touch,
       count(*)                      AS payments
FROM events AS p
LEFT JOIN LATERAL (
    SELECT e.channel
    FROM events AS e
    WHERE e.visitor_id = p.visitor_id
      AND e.event_time <= p.event_time
      AND e.channel <> 'direct'
    ORDER BY e.event_time DESC, e.event_id DESC
    LIMIT 1
) AS t ON true
WHERE p.event_type = 'payment'
GROUP BY 1
ORDER BY payments DESC;

\echo '=== 3. The same with a join, then DISTINCT ON ==='
-- The join first makes every pair (payment, earlier non-direct event of the same visitor),
-- then DISTINCT ON keeps the latest event of each payment. Count the pairs it had to make.
SELECT count(*) AS pairs_before_picking
FROM events AS p
JOIN events AS e
  ON e.visitor_id = p.visitor_id
 AND e.event_time <= p.event_time
 AND e.channel <> 'direct'
WHERE p.event_type = 'payment';
SELECT count(*) AS payments_with_a_non_direct_touch
FROM (
    SELECT DISTINCT ON (p.event_id) p.event_id, e.channel
    FROM events AS p
    JOIN events AS e
      ON e.visitor_id = p.visitor_id
     AND e.event_time <= p.event_time
     AND e.channel <> 'direct'
    WHERE p.event_type = 'payment'
    ORDER BY p.event_id, e.event_time DESC, e.event_id DESC
) AS latest;

\echo '=== 4. Credit per channel: first touch, last touch, last non-direct touch ==='
-- question: For each traffic channel, how many payments and how much money does it get under
--   first-touch, last-touch and last-non-direct-touch attribution?
WITH touches AS (
    -- one row per payment, with its three answers
    SELECT p.order_id,
           f.channel                     AS first_touch,
           p.channel                     AS last_touch,
           COALESCE(n.channel, 'direct') AS last_non_direct
    FROM events AS p
    CROSS JOIN LATERAL (            -- the visitor's very first event
        SELECT e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id
        ORDER BY e.event_time, e.event_id
        LIMIT 1
    ) AS f
    LEFT JOIN LATERAL (             -- the latest non-direct event at or before the payment
        SELECT e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id
          AND e.event_time <= p.event_time
          AND e.channel <> 'direct'
        ORDER BY e.event_time DESC, e.event_id DESC
        LIMIT 1
    ) AS n ON true
    WHERE p.event_type = 'payment'
),
money AS (
    -- one row per order: add up its payments first, so the join below cannot repeat them
    SELECT order_id, sum(payment_value) AS revenue
    FROM order_payments
    GROUP BY order_id
),
credit AS (
    -- one row per payment and rule: "unpivot" the three answers into rows
    SELECT 'first touch' AS rule, first_touch AS channel, order_id FROM touches
    UNION ALL
    SELECT 'last touch', last_touch, order_id FROM touches
    UNION ALL
    SELECT 'last non-direct', last_non_direct, order_id FROM touches
)
SELECT c.channel,
       count(*) FILTER (WHERE c.rule = 'first touch')                    AS first_touch_sales,
       count(*) FILTER (WHERE c.rule = 'last touch')                     AS last_touch_sales,
       count(*) FILTER (WHERE c.rule = 'last non-direct')                AS last_non_direct_sales,
       round(sum(m.revenue) FILTER (WHERE c.rule = 'first touch'))       AS first_touch_revenue,
       round(sum(m.revenue) FILTER (WHERE c.rule = 'last touch'))        AS last_touch_revenue
FROM credit AS c
LEFT JOIN money AS m ON m.order_id = c.order_id
GROUP BY c.channel
ORDER BY first_touch_sales DESC;

\echo '=== 5. How far apart are the first touch and the payment? ==='
WITH paths AS (
    SELECT p.event_time - f.event_time AS wait,
           p.channel = f.channel       AS same_channel
    FROM events AS p
    CROSS JOIN LATERAL (
        SELECT e.event_time, e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id
        ORDER BY e.event_time, e.event_id
        LIMIT 1
    ) AS f
    WHERE p.event_type = 'payment'
)
SELECT count(*)                                              AS payments,
       count(*) FILTER (WHERE same_channel)                  AS first_and_last_the_same,
       count(*) FILTER (WHERE wait < interval '1 hour')      AS first_touch_less_than_1_hour_before,
       count(*) FILTER (WHERE wait > interval '30 days')     AS first_touch_more_than_30_days_before,
       -- percentile_cont(0.5): the median, the middle value of the sorted waits, in days
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM wait) / 86400))::numeric, 2)
                                                             AS median_days
FROM paths;
