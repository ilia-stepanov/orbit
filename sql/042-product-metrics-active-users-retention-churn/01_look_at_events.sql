-- 01_look_at_events.sql: a first look at the made-up visits in the table events.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.data.visits`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/042-product-metrics-active-users-retention-churn/01_look_at_events.sql
--
-- The file only reads: nothing in the database changes. It takes a few seconds.
--
-- What this file does:
--   1. Shows every event of one real buyer: two visits, the second one ends with the payment
--      of a real order.
--   2. Counts the events of each step, the visitors, and how many of them are real buyers.
--   3. Checks that the made-up payments agree with the real orders: every payment names a
--      real order, at exactly the moment the order was placed.
--
-- Words used below:
--   event        one row of events: one thing a visitor did at one moment
--   visitor_id   the person: a buyer's real customer_unique_id, or "v" and a number for a
--                made-up visitor who never buys
--   timestamptz  PostgreSQL's type for a moment in time; it is stored in UTC (the world's
--                reference clock) and shown on the clock that the session asks for
--   SET TIME ZONE  chooses that clock for this psql session only. We use Brasilia time,
--                the shop's clock, so that the times on the screen are the shop's times.
--                (Time zones get a whole iteration: 'Time, dates and missing days'.)
--   AT TIME ZONE   turns a moment without a time zone (Olist's order times) into a real
--                moment, by saying which clock it was read on
--   FILTER (WHERE ...)  after count(*): count only the rows for which the condition is true
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

SET TIME ZONE 'America/Sao_Paulo';

\echo '=== 1. Every event of one real buyer ==='
-- left(text, 8): the first 8 letters, enough to tell the ids apart on the screen.
SELECT event_id, event_time, event_type, device, channel, state,
       left(product_id, 8) AS product, left(order_id, 8) AS order_id
FROM events
WHERE visitor_id = '0034c76b7e6a17d738375b99afc2f01e'
ORDER BY event_time;

\echo '=== 2. Events per step, and who the visitors are ==='
SELECT event_type, count(*) AS events
FROM events
GROUP BY event_type
ORDER BY events DESC;

-- question: How many visitors does the shop have, and how many of them bought something?
SELECT count(DISTINCT visitor_id)                                    AS visitors,
       count(DISTINCT visitor_id) FILTER (WHERE visitor_id LIKE 'v%') AS made_up_visitors,
       count(DISTINCT visitor_id) FILTER (WHERE event_type = 'payment') AS buyers
FROM events;

\echo '=== 3. Do the payments agree with the real orders? ==='
-- Olist's order times have no time zone; we read them on Brasilia's clock (AT TIME ZONE),
-- which makes them real moments that can be compared with event_time.
SELECT count(*)                                                       AS payments,
       count(o.order_id)                                              AS with_a_real_order,
       count(*) FILTER (WHERE e.event_time =
                        o.order_purchase_timestamp AT TIME ZONE 'America/Sao_Paulo') AS same_moment
FROM events AS e
LEFT JOIN orders AS o ON o.order_id = e.order_id
WHERE e.event_type = 'payment';
