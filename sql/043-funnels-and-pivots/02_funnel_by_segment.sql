-- 02_funnel_by_segment.sql: the funnel split by device and by traffic channel. Where do the
-- shoppers of each group give up?
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/02_funnel_by_segment.sql
--
-- The file only reads: nothing in the database changes. It takes about fifteen seconds.
--
-- What this file does:
--   1. One funnel per device (mobile, desktop, tablet), steps in order.
--   2. One funnel per traffic channel (search, ads, social, direct, email), steps in order.
--   3. Shows that a split changes the unit: the device rows hold more units than the shop has
--      visitor-days, because some visitors use two devices on one day.
--
-- Words used below:
--   segment      a group of units that share a value, such as "everything on mobile"
--   device       mobile, desktop or tablet; every event carries the device of its visit
--   channel      where a visit came from: search, ads, social, direct (typed the address)
--                or email; every event carries the channel of its visit
--   unit         here "a visitor on a day on one device" (or "from one channel"): a visitor
--                who came on mobile and on desktop on the same day is two units
--   in order     a step counts only if its first moment that day is later than the first
--                moment of the step before (see 01_funnel.sql, part 3)
--   min(x) FILTER (WHERE c)   the smallest x among only the rows where c is true
--   conversion   the share of units that went on to the next step, in percent
--   shop_day     the date on the shop's clock (Brasilia time), as in 01_funnel.sql
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. The funnel per device, steps in order ==='
-- question: For each device, how many visitor-days reached each step of the funnel in
--   order, and what were the conversions?
WITH units AS (
    -- one row per visitor, day and device, with the first moment of each step
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date             AS shop_day,
           device,
           min(event_time) FILTER (WHERE event_type = 'page_view')         AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart')       AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')          AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')           AS paid
    FROM events
    GROUP BY 1, 2, 3
),
steps AS (
    -- one row per device: how many units reached each step, in order
    SELECT device,
           count(viewed)                                                       AS page_view,
           count(*) FILTER (WHERE carted > viewed)                             AS add_to_cart,
           count(*) FILTER (WHERE checked_out > carted AND carted > viewed)    AS checkout,
           count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                              AND carted > viewed)                             AS payment
    FROM units
    GROUP BY device
)
SELECT device, page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / page_view, 1)    AS view_to_cart_pct,
       round(100.0 * checkout / add_to_cart, 1)     AS cart_to_checkout_pct,
       round(100.0 * payment / checkout, 1)         AS checkout_to_pay_pct,
       round(100.0 * payment / page_view, 2)        AS overall_pct
FROM steps
ORDER BY device;

\echo '=== 2. The funnel per channel, steps in order ==='
-- question: For each traffic channel, how many visitor-days reached each step of the funnel
--   in order, and what were the conversions?
-- The same query with channel in place of device.
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date             AS shop_day,
           channel,
           min(event_time) FILTER (WHERE event_type = 'page_view')         AS viewed,
           min(event_time) FILTER (WHERE event_type = 'add_to_cart')       AS carted,
           min(event_time) FILTER (WHERE event_type = 'checkout')          AS checked_out,
           min(event_time) FILTER (WHERE event_type = 'payment')           AS paid
    FROM events
    GROUP BY 1, 2, 3
),
steps AS (
    SELECT channel,
           count(viewed)                                                       AS page_view,
           count(*) FILTER (WHERE carted > viewed)                             AS add_to_cart,
           count(*) FILTER (WHERE checked_out > carted AND carted > viewed)    AS checkout,
           count(*) FILTER (WHERE paid > checked_out AND checked_out > carted
                              AND carted > viewed)                             AS payment
    FROM units
    GROUP BY channel
)
SELECT channel, page_view, add_to_cart, checkout, payment,
       round(100.0 * add_to_cart / page_view, 1)    AS view_to_cart_pct,
       round(100.0 * checkout / add_to_cart, 1)     AS cart_to_checkout_pct,
       round(100.0 * payment / checkout, 1)         AS checkout_to_pay_pct,
       round(100.0 * payment / page_view, 2)        AS overall_pct
FROM steps
ORDER BY overall_pct DESC;

\echo '=== 3. A split changes the unit ==='
-- The visitor-days of the whole shop, and the units of the device split and of the channel
-- split. A visitor who came on mobile in the morning and on desktop in the evening is one
-- visitor-day, but one unit of mobile and one of desktop.
SELECT (SELECT count(*) FROM (SELECT DISTINCT visitor_id,
                                    (event_time AT TIME ZONE 'America/Sao_Paulo')::date
                              FROM events) AS d)                AS visitor_days,
       (SELECT count(*) FROM (SELECT DISTINCT visitor_id,
                                    (event_time AT TIME ZONE 'America/Sao_Paulo')::date, device
                              FROM events) AS d)                AS device_units,
       (SELECT count(*) FROM (SELECT DISTINCT visitor_id,
                                    (event_time AT TIME ZONE 'America/Sao_Paulo')::date, channel
                              FROM events) AS d)                AS channel_units;
