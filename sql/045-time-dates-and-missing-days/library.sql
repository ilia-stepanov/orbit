-- library.sql: the questions of 'Time, dates and missing days', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
--
-- Seven entries read the table events, which holds MADE-UP visits: run
-- `uv run python -m orbit.data.visits` first (it makes the same table every time, from the
-- seed 42). The others read only the real Olist tables.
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
-- Words used below: a date spine is a complete list of days made with generate_series (one
-- row per value from a start to a stop), to which the counts are LEFT JOINed, so that a day
-- without data shows 0 instead of being missing; the shop's day is a day on Brasilia time,
-- the clock of Sao Paulo: Olist's order times are already on it, and event_time (stored in
-- UTC, the world's reference clock) needs AT TIME ZONE 'America/Sao_Paulo'; summer time
-- (daylight saving time) put Sao Paulo at UTC-2 instead of UTC-3 from October to February
-- until 2019; a channel is where a visit came from; first touch, last touch and last
-- non-direct touch are three rules that give the credit for a sale to one channel.

-- name: daily_orders_including_days_without
-- question: How many orders were placed on each day of the Olist data, from the first day to
--   the last, including the days that had none?
-- rows: 774
WITH daily AS (
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders
    GROUP BY 1
)
SELECT g.d::date AS day, COALESCE(d.orders, 0) AS orders
FROM generate_series((SELECT min(day) FROM daily)::timestamp,
                     (SELECT max(day) FROM daily)::timestamp,
                     interval '1 day') AS g(d)
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY 1;

-- name: daily_orders_per_state_july_2018
-- question: How many orders did each customer state place on each day of July 2018, with 0
--   where a state had none?
-- rows: 837
WITH daily AS (
    SELECT o.order_purchase_timestamp::date AS day, c.customer_state AS state, count(*) AS orders
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE o.order_purchase_timestamp >= '2018-07-01' AND o.order_purchase_timestamp < '2018-08-01'
    GROUP BY 1, 2
)
SELECT g.d::date AS day, st.state, COALESCE(d.orders, 0) AS orders
FROM generate_series(timestamp '2018-07-01', timestamp '2018-07-31', interval '1 day') AS g(d)
CROSS JOIN (SELECT DISTINCT customer_state AS state FROM customers) AS st
LEFT JOIN daily AS d ON d.day = g.d::date AND d.state = st.state
ORDER BY 1, 2;

-- name: daily_events_with_empty_days
-- question: How many events and different visitors did the shop see on each of its days from
--   1 April to 31 July 2018, with 0 on the days without any events?
-- rows: 122
WITH daily AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day,
           count(*)                   AS events,
           count(DISTINCT visitor_id) AS visitors
    FROM events
    GROUP BY 1
)
SELECT g.d::date AS day,
       COALESCE(d.events, 0)   AS events,
       COALESCE(d.visitors, 0) AS visitors
FROM generate_series(timestamp '2018-04-01', timestamp '2018-07-31', interval '1 day') AS g(d)
LEFT JOIN daily AS d ON d.day = g.d::date
ORDER BY 1;

-- name: events_on_another_date_in_utc
-- question: How many events fall on a different date when the day is taken on the UTC clock
--   instead of the shop's clock?
-- rows: 1
SELECT count(*) FILTER (WHERE (event_time AT TIME ZONE 'UTC')::date
                           <> (event_time AT TIME ZONE 'America/Sao_Paulo')::date) AS events_on_another_date,
       count(*) AS events
FROM events;

-- name: busiest_hour_amazonas_two_clocks
-- question: At which hour of the day are the visitors from Amazonas (AM) busiest, on their
--   own clock (Manaus) and on the shop's clock?
-- rows: 2
(SELECT 'Manaus clock' AS clock,
        extract(hour FROM event_time AT TIME ZONE 'America/Manaus') AS busiest_hour,
        count(*) AS events
 FROM events WHERE state = 'AM'
 GROUP BY 1, 2
 ORDER BY events DESC LIMIT 1)
UNION ALL
(SELECT 'shop clock' AS clock,
        extract(hour FROM event_time AT TIME ZONE 'America/Sao_Paulo') AS busiest_hour,
        count(*) AS events
 FROM events WHERE state = 'AM'
 GROUP BY 1, 2
 ORDER BY events DESC LIMIT 1);

-- name: sao_paulo_clock_changes_2016_2026
-- question: When did the clock of Sao Paulo change between 2016 and 2026, and from which
--   offset to which?
-- rows: 7
WITH hours AS (
    SELECT g.t AS moment,
           (g.t AT TIME ZONE 'America/Sao_Paulo') - (g.t AT TIME ZONE 'UTC') AS utc_offset
    FROM generate_series(timestamptz '2016-01-01 00:00+00', timestamptz '2027-01-01 00:00+00',
                         interval '1 hour') AS g(t)
),
changes AS (
    SELECT moment, utc_offset, lag(utc_offset) OVER (ORDER BY moment) AS offset_before
    FROM hours
)
-- extract(epoch FROM interval) / 3600 turns an offset such as -03:00:00 into the number -3
SELECT moment                                          AS change_at_utc,
       (extract(epoch FROM offset_before) / 3600)::int AS hours_from_utc_before,
       (extract(epoch FROM utc_offset) / 3600)::int    AS hours_from_utc_after
FROM changes
WHERE utc_offset <> offset_before
ORDER BY moment;

-- name: orders_placed_on_summer_time
-- question: How many Olist orders were placed while Sao Paulo was on summer time (UTC-2), and
--   how many of them land on another UTC date if every order is shifted by a fixed 3 hours?
-- rows: 1
WITH o AS (
    SELECT order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo' AS named_zone,
           order_purchase_timestamp + interval '3 hours'             AS fixed_offset_utc
    FROM orders
)
SELECT count(*) FILTER (WHERE named_zone <> fixed_offset_utc AT TIME ZONE 'UTC') AS on_summer_time,
       count(*) FILTER (WHERE (named_zone AT TIME ZONE 'UTC')::date <> fixed_offset_utc::date)
                                                                              AS on_another_utc_date
FROM o;

-- name: shop_days_not_24_hours
-- question: Which days of the Olist period (September 2016 to October 2018) were not 24 hours
--   long on the shop's clock, and how long were they?
-- rows: 4
SELECT day, hours
FROM (
    SELECT g.d::date AS day,
           round(extract(epoch FROM ((g.d + interval '1 day') AT TIME ZONE 'America/Sao_Paulo')
                                  - (g.d AT TIME ZONE 'America/Sao_Paulo')) / 3600, 1) AS hours
    FROM generate_series(timestamp '2016-09-04', timestamp '2018-10-17', interval '1 day') AS g(d)
) AS days
WHERE hours <> 24
ORDER BY day;

-- name: page_views_paid_within_10_minutes
-- question: Of all page views, how many were followed by a payment of the same visitor within
--   ten minutes (later than the view, and at most ten minutes later)?
-- rows: 1
-- EXISTS stands in WHERE, so PostgreSQL runs it as a semi-join (well under a second); inside
-- count(*) FILTER (...) it would run once for each of the 2 million page views (12 seconds).
SELECT (SELECT count(*) FROM events WHERE event_type = 'page_view') AS page_views,
       (SELECT count(*)
        FROM events AS v
        WHERE v.event_type = 'page_view'
          AND EXISTS (SELECT 1 FROM events AS p
                      WHERE p.visitor_id = v.visitor_id
                        AND p.event_type = 'payment'
                        AND p.event_time >  v.event_time
                        AND p.event_time <= v.event_time + interval '10 minutes')) AS followed_by_a_payment;

-- name: payments_with_a_page_view_10_minutes_before
-- question: How many payments had a page view of the same visitor in the ten minutes before
--   them?
-- rows: 1
SELECT count(*) AS payments,
       count(*) FILTER (WHERE EXISTS (
           SELECT 1 FROM events AS v
           WHERE v.visitor_id = p.visitor_id
             AND v.event_type = 'page_view'
             AND v.event_time >= p.event_time - interval '10 minutes'
             AND v.event_time <  p.event_time)) AS with_a_page_view_before
FROM events AS p
WHERE p.event_type = 'payment';

-- name: last_non_direct_touch_per_payment
-- question: For each payment, which channel brought the visitor most recently, at or before
--   the payment, not counting direct visits? How many payments does each channel get?
-- rows: 5
SELECT COALESCE(t.channel, 'direct') AS last_non_direct_touch, count(*) AS payments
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

-- name: attribution_first_and_last_touch_by_channel
-- question: For each traffic channel, how many sales and how much money does it get when the
--   credit goes to the visitor's first touch, and when it goes to the last touch (the visit
--   that paid)?
-- rows: 5
WITH touches AS (
    SELECT p.order_id, f.channel AS first_touch, p.channel AS last_touch
    FROM events AS p
    CROSS JOIN LATERAL (
        SELECT e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id
        ORDER BY e.event_time, e.event_id
        LIMIT 1
    ) AS f
    WHERE p.event_type = 'payment'
),
money AS (
    SELECT order_id, sum(payment_value) AS revenue FROM order_payments GROUP BY order_id
),
credit AS (
    SELECT 'first' AS rule, first_touch AS channel, order_id FROM touches
    UNION ALL
    SELECT 'last', last_touch, order_id FROM touches
)
SELECT c.channel,
       count(*) FILTER (WHERE c.rule = 'first')              AS first_touch_sales,
       count(*) FILTER (WHERE c.rule = 'last')               AS last_touch_sales,
       round(sum(m.revenue) FILTER (WHERE c.rule = 'first')) AS first_touch_revenue,
       round(sum(m.revenue) FILTER (WHERE c.rule = 'last'))  AS last_touch_revenue
FROM credit AS c
LEFT JOIN money AS m ON m.order_id = c.order_id
GROUP BY c.channel
ORDER BY first_touch_sales DESC;
