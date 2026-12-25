-- 05_subtotals.sql: totals and subtotals in one query, with GROUPING SETS, ROLLUP and CUBE.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/05_subtotals.sql
--
-- The file only reads: nothing in the database changes. It takes about fifteen seconds.
--
-- What this file does:
--   1. Payments and revenue per month and device, with a subtotal per month and a grand
--      total, using ROLLUP; GROUPING() names the subtotal rows.
--   2. Payments per device and channel with every subtotal, using CUBE, and a conversion
--      that stays right in every subtotal row.
--   3. GROUPING SETS: only the totals you ask for (per month, per device, and all).
--   4. A distinct count with ROLLUP: each subtotal counts the visitors again, so the total is
--      not the sum of the months.
--
-- Words used below:
--   grouping set   one list of columns to group by; GROUPING SETS ((a, b), (a), ()) runs three
--                  GROUP BYs in one query and stacks their rows. () means "no columns": one
--                  row for everything, the grand total.
--   ROLLUP (a, b)  the grouping sets (a, b), (a) and (): the detail, a subtotal per a, and the
--                  grand total; like the subtotals of a printed report, from detail to total
--   CUBE (a, b)    every combination: (a, b), (a), (b) and (); with n columns, 2^n sets
--   GROUPING(a)    1 in a row where a was NOT grouped by (a subtotal over all values of a),
--                  0 where it was; it tells a subtotal's NULL from a real NULL in the data
--   revenue        the money paid for the orders, from the real table order_payments
--   coalesce(x, y) gives x, or y when x is NULL
--   conversion     here: payments / visitor-days with a page view, computed from the SUMS of
--                  each row, so a subtotal row has the right rate, not an average of rates
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. ROLLUP: per month and device, a subtotal per month, a grand total ==='
-- question: How many payments and how much revenue did each month bring on each device, with
--   a subtotal for each month and a grand total?
WITH paid AS (
    -- one row per payment event, with the money of its real order. order_payments may have
    -- several rows per order (a voucher and a card), so they are added up per order first:
    -- joining them straight to the events would repeat each order (a fan-out).
    SELECT date_trunc('month', e.event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
           e.device,
           p.paid_value
    FROM events AS e
    JOIN (SELECT order_id, sum(payment_value) AS paid_value
          FROM order_payments GROUP BY order_id) AS p USING (order_id)
    WHERE e.event_type = 'payment'
)
SELECT CASE WHEN GROUPING(month) = 1 THEN 'all months' ELSE month::text END   AS month,
       CASE WHEN GROUPING(device) = 1 THEN 'all devices' ELSE device END      AS device,
       count(*)                                                               AS payments,
       round(sum(paid_value), 2)                                              AS revenue
FROM paid
GROUP BY ROLLUP (month, device)
ORDER BY GROUPING(month), 1, GROUPING(device), 2;

\echo '=== 2. CUBE: per device and channel, every subtotal, and a conversion in each row ==='
-- question: What was the conversion from page view to payment for every device and channel,
--   with a subtotal for each device, for each channel, and for everything?
-- The unit is a visitor on a day on one device and from one channel. The rate of each row is
-- computed from that row's sums, so the subtotal rows hold the right rate (a ratio of sums).
WITH units AS (
    SELECT visitor_id,
           (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS shop_day,
           device,
           channel,
           max(CASE WHEN event_type = 'page_view' THEN 1 ELSE 0 END) AS viewed,
           max(CASE WHEN event_type = 'payment'   THEN 1 ELSE 0 END) AS paid
    FROM events
    GROUP BY 1, 2, 3, 4
)
SELECT coalesce(device, 'all devices')    AS device,     -- no real NULLs in these columns,
       coalesce(channel, 'all channels')  AS channel,    -- so coalesce is safe here
       sum(viewed)                        AS viewed_units,
       sum(paid)                          AS paid_units,
       round(100.0 * sum(paid) / sum(viewed), 2) AS conversion_pct
FROM units
GROUP BY CUBE (device, channel)
ORDER BY GROUPING(device), 1, GROUPING(channel), 2;

\echo '=== 3. GROUPING SETS: only the totals you ask for ==='
-- question: How many payments did the shop get per month, per device, and in all, in one
--   query?
SELECT date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date AS month,
       device,
       count(*)                                                            AS payments,
       GROUPING(date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date,
                device)                                                    AS grouping_bits
FROM events
WHERE event_type = 'payment'
GROUP BY GROUPING SETS ((1), (device), ())
ORDER BY grouping_bits, 1, 2;

\echo '=== 4. A distinct count with ROLLUP ==='
-- question: How many different visitors came in each month, and in the four months
--   together?
-- Each grouping set counts its own distinct visitors. The total row counts every person once,
-- so it is 173,122, far less than the 214,857 of the four months added up: a person who came
-- in April and in May is in both months, but only once in the total.
SELECT coalesce(date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date::text,
                'all months')                                AS month,
       count(DISTINCT visitor_id)                            AS visitors
FROM events
GROUP BY ROLLUP (date_trunc('month', event_time AT TIME ZONE 'America/Sao_Paulo')::date)
ORDER BY 1;
