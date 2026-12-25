-- 06_cancellation_rate.sql: the share of canceled orders on each day, leaving out banned
-- sellers. A classic interview task ("cancellation rate per day without banned users"),
-- written on the real orders of the shop.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/043-funnels-and-pivots/06_cancellation_rate.sql
--
-- The file only reads the real Olist tables: nothing in the database changes, and it does not
-- need the table events. It takes less than a second.
--
-- What this file does:
--   1. Makes up the list of banned sellers with a rule, because Olist has no such list: we
--      PRETEND that the shop bans a seller with at least 3 canceled orders, when more than a
--      quarter of the seller's orders were canceled. Three sellers match.
--   2. Computes the cancellation rate of each day from 1 to 10 August 2018, for all orders
--      and for the orders without a banned seller, side by side.
--
-- Words used below:
--   cancellation rate   canceled orders / all orders of the day, in percent
--   canceled            an order whose order_status is 'canceled'. (Olist also has
--                       'unavailable': the product was not available. We do not count it here;
--                       a real report must say which statuses it counts.)
--   banned seller       a seller the shop has blocked; their orders do not count in the rate
--   NOT EXISTS (...)    true when the query in brackets finds no row: here, "no item of this
--                       order comes from a banned seller". It is the safe way to leave rows out
--                       ('NULL: the value that is not there' showed why NOT IN is not)
--   avg(CASE WHEN c THEN 1 ELSE 0 END)   the share of rows where c is true: the average of
--                       1s and 0s. 2 canceled among 4 orders: (1 + 0 + 1 + 0) / 4 = 0.5
--   order_purchase_timestamp::date   the day of the order; Olist's times are already on
--                       the shop's clock, Brasilia time
--
-- The lines "-- question: ..." mark the questions that are also saved, with their query, in
-- library.sql in this folder: the phase's library of verified questions and answers.

\echo '=== 1. The banned sellers (made up by a rule) ==='
WITH seller_orders AS (
    -- one row per seller and order (an order with two items of one seller counts once)
    SELECT DISTINCT i.seller_id, o.order_id, o.order_status
    FROM orders AS o
    JOIN order_items AS i USING (order_id)
)
SELECT seller_id,
       count(*)                                           AS orders,
       count(*) FILTER (WHERE order_status = 'canceled')  AS canceled
FROM seller_orders
GROUP BY seller_id
HAVING count(*) FILTER (WHERE order_status = 'canceled') >= 3
   AND count(*) FILTER (WHERE order_status = 'canceled') * 4 > count(*)
ORDER BY canceled DESC, seller_id;

\echo '=== 2. The cancellation rate per day, with and without the banned sellers ==='
-- question: What was the cancellation rate of each day from 1 to 10 August 2018, for all
--   orders, and for the orders without a banned seller (a seller with at least 3 canceled
--   orders and more than a quarter of their orders canceled)?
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
    -- the orders of the ten days, each marked "has a banned seller" or not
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
       count(*)                                                           AS orders,
       round(100.0 * avg(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END), 2)
                                                                          AS rate_all_pct,
       count(*) FILTER (WHERE NOT banned_seller)                          AS orders_kept,
       round(100.0 * avg(CASE WHEN order_status = 'canceled' THEN 1 ELSE 0 END)
                       FILTER (WHERE NOT banned_seller), 2)               AS rate_without_banned_pct
FROM day_orders
GROUP BY day
ORDER BY day;
