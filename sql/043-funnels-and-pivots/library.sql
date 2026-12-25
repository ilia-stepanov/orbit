-- library.sql: the questions of 'Funnels and pivots', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
--
-- Most entries read the table events, which holds MADE-UP visits: run
-- `uv run python -m orbit.data.visits` first (it makes the same table every time, from the
-- seed 42). The last entry reads only the real Olist orders.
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
-- Words used below: the funnel has four steps, page_view, add_to_cart (the basket), checkout
-- and payment; its unit is a visitor on a day (a visitor-day), the day being that of the
-- shop's clock, Brasilia time, which is why every query reads event_time AT TIME ZONE
-- 'America/Sao_Paulo' (event_time is stored in UTC); "in order" means each step's first moment
-- that day is later than the first moment of the step before; a conversion is the share of
-- units that went on to the next step, in percent; a pivot turns the values of one column
-- into columns of their own; ROLLUP, CUBE and GROUPING SETS add subtotal rows; a payment
-- event is one real order.

-- name: funnel_per_visitor_day
-- question: How many visitor-days reached each step of the funnel (page view, basket,
--   checkout, payment), and what was the conversion of each step?
-- rows: 1
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date         AS shop_day,
           max(CASE WHEN event_type = 'page_view'   THEN 1 ELSE 0 END) AS viewed,
           max(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) AS carted,
           max(CASE WHEN event_type = 'checkout'    THEN 1 ELSE 0 END) AS checked_out,
           max(CASE WHEN event_type = 'payment'     THEN 1 ELSE 0 END) AS paid
    FROM events
    GROUP BY 1, 2
),
steps AS (
    SELECT sum(viewed) AS page_view, sum(carted) AS add_to_cart,
           sum(checked_out) AS checkout, sum(paid) AS payment
    FROM units
)
SELECT page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / nullif(page_view, 0), 1) AS view_to_cart_pct,
       round(100.0 * checkout / nullif(add_to_cart, 0), 1)  AS cart_to_checkout_pct,
       round(100.0 * payment / nullif(checkout, 0), 1)      AS checkout_to_pay_pct,
       round(100.0 * payment / nullif(page_view, 0), 2)     AS overall_pct
FROM steps;

-- name: funnel_per_visitor_day_in_order
-- question: How many visitor-days reached each step of the funnel in order, each step after
--   the step before it?
-- rows: 1
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date     AS shop_day,
           min(event_time) FILTER (WHERE event_type = 'page_view')   AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart') AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')    AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')     AS paid
    FROM events
    GROUP BY 1, 2
)
SELECT count(viewed)                                                    AS page_view,
       count(*) FILTER (WHERE carted > viewed)                          AS add_to_cart,
       count(*) FILTER (WHERE checked_out > carted AND carted > viewed) AS checkout,
       count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                          AND carted > viewed)                          AS payment
FROM units;

-- name: funnel_per_visitor_four_months
-- question: How many visitors reached each step of the funnel at least once in the four
--   months, and what share of them paid?
-- rows: 1
SELECT count(DISTINCT visitor_id)                                           AS page_view,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'add_to_cart') AS add_to_cart,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'checkout')    AS checkout,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment')     AS payment,
       round(100.0 * count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment')
             / count(DISTINCT visitor_id), 2)                                AS overall_pct
FROM events;

-- name: funnel_by_device
-- question: For each device, how many visitor-days reached each step of the funnel in
--   order, and what were the conversions?
-- rows: 3
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date     AS shop_day,
           device,
           min(event_time) FILTER (WHERE event_type = 'page_view')   AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart') AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')    AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')     AS paid
    FROM events
    GROUP BY 1, 2, 3
),
steps AS (
    SELECT device,
           count(viewed)                                                    AS page_view,
           count(*) FILTER (WHERE carted > viewed)                          AS add_to_cart,
           count(*) FILTER (WHERE checked_out > carted AND carted > viewed) AS checkout,
           count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                              AND carted > viewed)                          AS payment
    FROM units
    GROUP BY device
)
SELECT device, page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / page_view, 1) AS view_to_cart_pct,
       round(100.0 * checkout / add_to_cart, 1)  AS cart_to_checkout_pct,
       round(100.0 * payment / checkout, 1)      AS checkout_to_pay_pct,
       round(100.0 * payment / page_view, 2)     AS overall_pct
FROM steps
ORDER BY device;

-- name: funnel_by_channel
-- question: For each traffic channel, how many visitor-days reached each step of the funnel
--   in order, and what were the conversions?
-- rows: 5
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date     AS shop_day,
           channel,
           min(event_time) FILTER (WHERE event_type = 'page_view')   AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart') AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')    AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')     AS paid
    FROM events
    GROUP BY 1, 2, 3
),
steps AS (
    SELECT channel,
           count(viewed)                                                    AS page_view,
           count(*) FILTER (WHERE carted > viewed)                          AS add_to_cart,
           count(*) FILTER (WHERE checked_out > carted AND carted > viewed) AS checkout,
           count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                              AND carted > viewed)                          AS payment
    FROM units
    GROUP BY channel
)
SELECT channel, page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / page_view, 1) AS view_to_cart_pct,
       round(100.0 * checkout / add_to_cart, 1)  AS cart_to_checkout_pct,
       round(100.0 * payment / checkout, 1)      AS checkout_to_pay_pct,
       round(100.0 * payment / page_view, 2)     AS overall_pct
FROM steps
ORDER BY overall_pct DESC;

-- name: conversion_per_month_average_vs_total
-- question: What was the conversion from page view to payment of each month, and how does
--   the plain average of the monthly rates compare with the rate of all months together?
-- rows: 6
WITH visitor_days AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day,
           bool_or(event_type = 'page_view')                   AS viewed,
           bool_or(event_type = 'payment')                     AS paid
    FROM events
    GROUP BY 1, 2
),
monthly AS (
    SELECT date_trunc('month', shop_day)::date AS month,
           count(*) FILTER (WHERE paid)        AS paid_days,
           count(*) FILTER (WHERE viewed)      AS viewed_days
    FROM visitor_days
    GROUP BY 1
)
SELECT month::text, paid_days, viewed_days,
       round(100.0 * paid_days / viewed_days, 2) AS conversion_pct
FROM monthly
UNION ALL
SELECT 'average of months', NULL, NULL, round(avg(100.0 * paid_days / viewed_days), 2)
FROM monthly
UNION ALL
SELECT 'all months', sum(paid_days), sum(viewed_days),
       round(100.0 * sum(paid_days) / sum(viewed_days), 2)
FROM monthly
ORDER BY 1;

-- name: payments_per_month_by_device_pivot
-- question: How many payments did the shop get each month on mobile, on desktop and on
--   tablet, one column per device?
-- rows: 4
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       sum(CASE WHEN device = 'mobile'  THEN 1 ELSE 0 END) AS mobile,
       sum(CASE WHEN device = 'desktop' THEN 1 ELSE 0 END) AS desktop,
       sum(CASE WHEN device = 'tablet'  THEN 1 ELSE 0 END) AS tablet,
       count(*)                                            AS all_devices
FROM events
WHERE event_type = 'payment'
GROUP BY 1
ORDER BY 1;

-- name: events_per_month_by_step_pivot
-- question: How many events of each step (page view, basket, checkout, payment) did each
--   month have, one column per step?
-- rows: 4
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       count(*) FILTER (WHERE event_type = 'page_view')   AS page_views,
       count(*) FILTER (WHERE event_type = 'add_to_cart') AS baskets,
       count(*) FILTER (WHERE event_type = 'checkout')    AS checkouts,
       count(*) FILTER (WHERE event_type = 'payment')     AS payments
FROM events
GROUP BY 1
ORDER BY 1;

-- name: payments_and_revenue_month_device_rollup
-- question: How many payments and how much revenue did each month bring on each device, with
--   a subtotal for each month and a grand total?
-- rows: 17
WITH paid AS (
    SELECT date_trunc('month', e.event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
           e.device,
           p.paid_value
    FROM events AS e
    JOIN (SELECT order_id, sum(payment_value) AS paid_value
          FROM order_payments GROUP BY order_id) AS p USING (order_id)
    WHERE e.event_type = 'payment'
)
SELECT CASE WHEN GROUPING(month) = 1 THEN 'all months' ELSE month::text END AS month,
       CASE WHEN GROUPING(device) = 1 THEN 'all devices' ELSE device END    AS device,
       count(*)                                                             AS payments,
       round(sum(paid_value), 2)                                            AS revenue
FROM paid
GROUP BY ROLLUP (month, device)
ORDER BY GROUPING(month), 1, GROUPING(device), 2;

-- name: conversion_device_channel_cube
-- question: What was the conversion from page view to payment for every device and channel,
--   with a subtotal for each device, for each channel, and for everything?
-- rows: 24
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date       AS shop_day,
           device,
           channel,
           max(CASE WHEN event_type = 'page_view' THEN 1 ELSE 0 END) AS viewed,
           max(CASE WHEN event_type = 'payment'   THEN 1 ELSE 0 END) AS paid
    FROM events
    GROUP BY 1, 2, 3, 4
)
SELECT coalesce(device, 'all devices')            AS device,
       coalesce(channel, 'all channels')          AS channel,
       sum(viewed)                                AS viewed_units,
       sum(paid)                                  AS paid_units,
       round(100.0 * sum(paid) / sum(viewed), 2)  AS conversion_pct
FROM units
GROUP BY CUBE (device, channel)
ORDER BY GROUPING(device), 1, GROUPING(channel), 2;

-- name: payments_per_month_per_device_and_total
-- question: How many payments did the shop get per month, per device, and in all, in one
--   query?
-- rows: 8
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       device,
       count(*)                                                            AS payments,
       GROUPING(date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date,
                device)                                                    AS grouping_bits
FROM events
WHERE event_type = 'payment'
GROUP BY GROUPING SETS ((1), (device), ())
ORDER BY grouping_bits, 1, 2;

-- name: visitors_per_month_and_in_all
-- question: How many different visitors came in each month, and in the four months
--   together?
-- rows: 5
SELECT coalesce(date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date::text,
                'all months')                     AS month,
       count(DISTINCT visitor_id)                 AS visitors
FROM events
GROUP BY ROLLUP (date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date)
ORDER BY 1;

-- name: cancellation_rate_per_day_without_banned_sellers
-- question: What was the cancellation rate of each day from 1 to 10 August 2018, for all
--   orders, and for the orders without a banned seller (a seller with at least 3 canceled
--   orders and more than a quarter of their orders canceled)?
-- rows: 10
WITH seller_orders AS (
    SELECT DISTINCT i.seller_id, o.order_id, o.order_status
    FROM orders AS o
    JOIN order_items AS i USING (order_id)
),
banned AS (
    SELECT seller_id
    FROM seller_orders
    GROUP BY seller_id
    HAVING count(*) FILTER (WHERE order_status = 'canceled') >= 3
       AND count(*) FILTER (WHERE order_status = 'canceled') * 4 > count(*)
),
day_orders AS (
    SELECT o.order_purchase_timestamp::date AS day,
           o.order_status,
           EXISTS (SELECT 1
                   FROM order_items AS i
                   JOIN banned AS b USING (seller_id)
                   WHERE i.order_id = o.order_id) AS banned_seller
    FROM orders AS o
    WHERE o.order_purchase_timestamp >= timestamp '2018-08-01'
      AND o.order_purchase_timestamp <  timestamp '2018-08-11'
)
SELECT day,
       count(*)                                                                    AS orders,
       round(100.0 * avg(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END), 2) AS rate_all_pct,
       count(*) FILTER (WHERE NOT banned_seller)                                   AS orders_kept,
       round(100.0 * avg(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
                       FILTER (WHERE NOT banned_seller), 2)                        AS rate_without_banned_pct
FROM day_orders
GROUP BY day
ORDER BY day;
