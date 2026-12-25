-- 5_second_orders.sql: every person's second order, and how long they waited for it.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/040-window-functions-comparing-rows-in-time/5_second_orders.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. Shows the trap: counted by customer_id, nobody ever ordered twice, because Olist gives a
--      new customer_id to every order. The person is customer_unique_id.
--   2. Numbers each person's orders in time and puts the previous order next to each one (LAG
--      inside PARTITION BY person). The second order is order number 2; the wait is its time
--      minus the time of the previous order.
--   3. Sorts the waits into buckets, and shows how many second orders came in the same second
--      as the first one.
--   4. Does the same from the other side with LEAD: the time until the NEXT order. A NULL
--      there means "has not ordered again (yet)".
--
-- Words used below:
--   customer_unique_id  the person; customer_id is new for every order in the Olist data
--   PARTITION BY person the window restarts for every person: LAG never looks at the orders of
--                       somebody else ('Window functions: ranking' teaches PARTITION BY)
--   ROW_NUMBER()        numbers the rows of each partition 1, 2, 3, ... in the order of OVER;
--                       taught in 'Window functions: ranking'
--   tie-breaker         a second column in ORDER BY (here order_id) that decides between rows
--                       with the same time, so that "first" and "second" are always the same
--   interval            a length of time, such as '27 days 21:00:00'
--   extract(epoch FROM i)  the length of an interval in seconds; / 86400 turns it into days
--   percentile_cont(0.5) WITHIN GROUP (ORDER BY x)  the median of x: the middle value when
--                       the values are sorted ('Messy data in SQL' teaches percentiles)

\echo '=== 1. The trap: orders per customer_id, and per person ==='
-- question: How many customers placed more than one order?
SELECT (SELECT count(*) FROM (SELECT customer_id FROM orders GROUP BY customer_id
                              HAVING count(*) > 1) AS x)               AS customer_ids_with_2_orders,
       (SELECT count(*) FROM (SELECT c.customer_unique_id
                              FROM orders AS o
                              JOIN customers AS c ON c.customer_id = o.customer_id
                              GROUP BY c.customer_unique_id
                              HAVING count(*) > 1) AS y)               AS people_with_2_orders,
       (SELECT count(DISTINCT customer_unique_id) FROM customers)      AS people;

\echo '=== 2. Each person''s second order and the wait before it (the first 5) ==='
-- question: When did each person place their second order, and how long after the first?
-- query: second_orders
WITH person_orders AS (
    SELECT c.customer_unique_id                                      AS person,
           o.order_id,
           o.order_purchase_timestamp                                AS ordered_at,
           row_number() OVER w                                       AS n,
           lag(o.order_purchase_timestamp) OVER w                    AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    -- order_id breaks ties: two orders of one person placed in the same second
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT person, previous_at AS first_at, ordered_at AS second_at, ordered_at - previous_at AS waited
FROM person_orders
WHERE n = 2          -- the WHERE is outside the window, so it runs after LAG: safe
ORDER BY second_at
LIMIT 5;

\echo '=== 3. How long people waited for their second order ==='
-- question: How many people placed a second order, and how long did they wait for it?
-- query: second_order_waits
WITH person_orders AS (
    SELECT c.customer_unique_id AS person,
           o.order_purchase_timestamp AS ordered_at,
           row_number() OVER w AS n,
           lag(o.order_purchase_timestamp) OVER w AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
),
seconds AS (
    SELECT ordered_at, previous_at, ordered_at - previous_at AS waited
    FROM person_orders
    WHERE n = 2
)
SELECT count(*)                                                                 AS second_orders,
       count(*) FILTER (WHERE waited = interval '0')                            AS same_second,
       count(*) FILTER (WHERE ordered_at::date = previous_at::date)             AS same_day,
       count(*) FILTER (WHERE ordered_at::date > previous_at::date
                          AND waited <= interval '30 days')                     AS later_day_up_to_30_days,
       count(*) FILTER (WHERE waited >  interval '30 days'
                          AND waited <= interval '90 days')                     AS days_31_to_90,
       count(*) FILTER (WHERE waited >  interval '90 days'
                          AND waited <= interval '180 days')                    AS days_91_to_180,
       count(*) FILTER (WHERE waited >  interval '180 days')                    AS over_180_days,
       round((percentile_cont(0.5) WITHIN GROUP (
                 ORDER BY extract(epoch FROM waited) / 86400))::numeric, 1)     AS median_days,
       round((percentile_cont(0.5) WITHIN GROUP (
                 ORDER BY extract(epoch FROM waited) / 86400)
              FILTER (WHERE ordered_at::date > previous_at::date))::numeric, 1) AS median_days_later_day
FROM seconds;

\echo '=== 4. The other side: LEAD, the time until the next order ==='
-- question: Of the people who placed a first order, how many ordered again?
WITH person_orders AS (
    SELECT c.customer_unique_id AS person,
           o.order_purchase_timestamp AS ordered_at,
           row_number() OVER w AS n,
           lead(o.order_purchase_timestamp) OVER w AS next_at   -- NULL: no later order
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT count(*)                                  AS first_orders,
       count(next_at)                            AS came_back,        -- count skips NULLs
       count(*) - count(next_at)                 AS not_yet_back,
       round(100.0 * count(next_at) / count(*), 2) AS came_back_pct
FROM person_orders
WHERE n = 1;
