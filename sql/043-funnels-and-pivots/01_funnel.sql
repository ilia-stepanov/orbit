-- 01_funnel.sql: how many shoppers reach each step on the way to a payment, and where they
-- give up. The conversion funnel from page view to payment, in one query.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`
-- (the script of 'Product metrics: active users, retention, churn' that makes the table events):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/01_funnel.sql
--
-- The file only reads: nothing in the database changes. It takes about half a minute.
--
-- What this file does:
--   1. Counts events and visitors per step: why counting events gives a meaningless funnel.
--   2. The funnel in one query, per visitor and day, with CASE WHEN (works in any database).
--   3. The same funnel with the steps in order (each step after the one before), written
--      with PostgreSQL's FILTER, and the few units that differ.
--   4. The same steps per visitor over the whole four months: another unit, another number.
--
-- Words used below:
--   funnel       the steps a shopper takes towards a goal (look, basket, checkout, pay), with
--                the number of shoppers that reach each step; it narrows at every step
--   unit         what is counted at each step; here "a visitor on a day" (visitor_id plus
--                the day on the shop's clock), unless a query says otherwise
--   shop_day     the date of an event on the shop's clock (Brasilia time):
--                (event_time AT TIME ZONE 'America/Sao_Paulo')::date. event_time is stored in
--                UTC, the world's reference clock, 3 hours ahead of Brasilia.
--   conversion   the share of units that went on to the next step: baskets / page views,
--                checkouts / baskets, payments / checkouts; overall: payments / page views
--   CASE WHEN c THEN a ELSE b END   gives a when the condition c is true, otherwise b
--   conditional aggregation   an aggregate function (count, sum, max) that only looks at the
--                rows meeting a condition: sum(CASE WHEN ... THEN 1 ELSE 0 END), or in
--                PostgreSQL count(*) FILTER (WHERE ...)
--   100.0 * a / b   a share in percent; 100.0 (with a decimal point) makes PostgreSQL divide
--                with decimals, where a / b of two whole numbers would be cut to 0
--   nullif(b, 0)    gives NULL when b is 0, so that a division by zero gives NULL, not an error
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. Events and visitors per step ==='
-- One visitor makes many page views, so the events of the steps cannot be compared: 25,442
-- payments out of 2,094,359 page views says nothing about how many PEOPLE paid.
SELECT event_type,
       count(*)                   AS events,
       count(DISTINCT visitor_id) AS visitors
FROM events
GROUP BY event_type
ORDER BY min(CASE event_type WHEN 'page_view' THEN 1 WHEN 'add_to_cart' THEN 2
                             WHEN 'checkout' THEN 3 ELSE 4 END);

\echo '=== 2. The funnel per visitor and day, in one query (CASE WHEN) ==='
-- question: How many visitor-days reached each step of the funnel (page view, basket,
--   checkout, payment), and what was the conversion of each step?
WITH units AS (
    -- step 1: one row per visitor and day, with 1 or 0 for "did this step happen that day".
    -- max(CASE WHEN ... THEN 1 ELSE 0 END) is 1 if at least one event of the unit is that step.
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date             AS shop_day,
           max(CASE WHEN event_type = 'page_view'   THEN 1 ELSE 0 END)     AS viewed,
           max(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END)     AS carted,
           max(CASE WHEN event_type = 'checkout'    THEN 1 ELSE 0 END)     AS checked_out,
           max(CASE WHEN event_type = 'payment'     THEN 1 ELSE 0 END)     AS paid
    FROM events
    GROUP BY 1, 2
),
steps AS (
    -- step 2: add up the 1s: the number of units that reached each step
    SELECT sum(viewed) AS page_view, sum(carted) AS add_to_cart,
           sum(checked_out) AS checkout, sum(paid) AS payment
    FROM units
)
-- step 3: the conversion of each step and the overall conversion, in percent
SELECT page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / nullif(page_view, 0), 1)   AS view_to_cart_pct,
       round(100.0 * checkout / nullif(add_to_cart, 0), 1)    AS cart_to_checkout_pct,
       round(100.0 * payment / nullif(checkout, 0), 1)        AS checkout_to_pay_pct,
       round(100.0 * payment / nullif(page_view, 0), 2)       AS overall_pct
FROM steps;

\echo '=== 3. The same funnel, steps in order (FILTER) ==='
-- question: How many visitor-days reached each step of the funnel in order, each step after
--   the step before it?
-- A step counts only if its FIRST moment that day is later than the first moment of the step
-- before, all the way back to the page view. min(...) FILTER (WHERE ...) is the earliest
-- moment among only the rows of that step (NULL if there is none), and a comparison with
-- NULL is never true, so a missing step stops the chain.
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date             AS shop_day,
           min(event_time) FILTER (WHERE event_type = 'page_view')         AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart')       AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')          AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')           AS paid
    FROM events
    GROUP BY 1, 2
)
SELECT count(viewed)                                                           AS page_view,
       count(*) FILTER (WHERE carted > viewed)                                 AS add_to_cart,
       count(*) FILTER (WHERE checked_out > carted AND carted > viewed)        AS checkout,
       count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                          AND carted > viewed)                                 AS payment
FROM units;

\echo '=== 3b. Why a few units drop out when the order matters ==='
-- Every unit that has a step without the steps before it on the same day starts just after
-- midnight: a visit that began at 23:50 goes on after 00:00, so its basket or payment falls on
-- the next day, while its page views stay on the day before.
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date             AS shop_day,
           min(event_time) FILTER (WHERE event_type = 'page_view')         AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart')       AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')          AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')           AS paid,
           min((event_time AT TIME ZONE 'America/Sao_Paulo')::time)        AS first_moment
    FROM events
    GROUP BY 1, 2
)
SELECT count(*)                                              AS units_out_of_order,
       count(*) FILTER (WHERE first_moment < time '00:30')    AS starting_before_00_30
FROM units
-- coalesce(x, false) turns an unknown (NULL) comparison into false
WHERE (carted IS NOT NULL AND NOT coalesce(carted > viewed, false))
   OR (checked_out IS NOT NULL AND NOT coalesce(checked_out > carted AND carted > viewed, false))
   OR (paid IS NOT NULL
       AND NOT coalesce(paid > checked_out AND checked_out > carted AND carted > viewed, false));

\echo '=== 4. The same steps per visitor, over all four months ==='
-- question: How many visitors reached each step of the funnel at least once in the four
--   months, and what share of them paid?
-- Another unit: a visitor counts once, whatever the number of days they came. The share is
-- much higher, because a visitor gets many days to reach the payment.
SELECT count(DISTINCT visitor_id)                                            AS page_view,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'add_to_cart')  AS add_to_cart,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'checkout')     AS checkout,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment')      AS payment,
       round(100.0 * count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment')
             / count(DISTINCT visitor_id), 2)                                 AS overall_pct
FROM events;
