-- make_case.sql: build the made-up case "yesterday's revenue is ten percent lower than usual".
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < labs/047-why-did-the-number-drop/make_case.sql
--
-- (-v ON_ERROR_STOP=1 stops at the first error; -1 runs the whole file as one transaction:
-- all of it happens, or nothing.) It takes about a second and can be run again at any time:
-- it starts by removing what an earlier run made.
--
-- What it changes: it creates a new SCHEMA (a separate folder of tables inside the same
-- database) called drop_lab, with three tables in it. It only READS the shop's tables
-- (orders, order_items, customers, products, category_translation): they are never changed.
-- To remove everything it made:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA drop_lab CASCADE"
--
-- The story. Orbit's nightly job copies each day's sales into a reporting table, one batch per
-- customer state, between 01:00 and 01:40 the next night. At 06:00 a report computes
-- yesterday's revenue. On Wednesday 4 April 2018 the report says: Tuesday 3 April brought
-- 10% less than a usual Tuesday. This file builds that situation.
--
-- What is REAL and what is PLANTED (made up on purpose):
--   real     every sale in drop_lab.sales: the Olist orders placed from Tuesday 6 March to
--            Tuesday 3 April 2018, with their real time, state, category, seller and price.
--            On the real data, 3 April 2018 was an ordinary Tuesday: 36,246.51 reais, 0.5%
--            below the average of the four Tuesdays before.
--   planted  the load times (loaded_at): the Olist data has none, so we make them up.
--   planted  cause 1, a DATA PROBLEM: the batch of Rio Grande do Sul (state RS) for 3 April
--            arrives at 09:12 instead of about 01:30, after the 06:00 report has run. The sales
--            happened; the report could not see them yet.
--   planted  cause 2, a REAL CHANGE: the seller with the most revenue in the slice
--            (4869f7a5..., who sells mostly watches) pauses all listings on the evening of
--            2 April. His four items of 3 April (642.00 reais) are removed: those sales never
--            happened.
--   planted  the table drop_lab.seller_events, a made-up log of the sellers' admin pages, in
--            which the pause can be found, next to two harmless events.
--
-- What this file does:
--   1. Removes the schema drop_lab if it exists, and creates it again, empty.
--   2. Copies the sales of the slice into drop_lab.sales, one row per item, with a made-up
--      load time per state.
--   3. Plants cause 1: the late batch of state RS.
--   4. Plants cause 2: removes the paused seller's sales from 3 April on.
--   5. Builds drop_lab.load_log, one row per batch (day and state), from the sales.
--   6. Builds drop_lab.seller_events.
--   7. Prints a short summary, so that you see that it worked.
--
-- Words used below:
--   schema          a named folder of tables inside one database; drop_lab.sales is the table
--                   sales in the schema drop_lab. The shop's tables live in the schema public.
--   CREATE TABLE AS a command that creates a table from the answer of a query
--   batch           a group of rows that a loading job writes in one go
--   loaded_at       when a row arrived in the reporting table (made up here)
--   interval        a length of time that can be added to a date, such as interval '9 hours'
--   ascii(text)     the number of the first letter of a text ('R' is 82); used below to give
--                   every state its own, fixed number of minutes, so that the made-up load
--                   times are the same in every run

-- 1. A fresh, empty schema.
DROP SCHEMA IF EXISTS drop_lab CASCADE;  -- CASCADE: also remove the tables inside it
CREATE SCHEMA drop_lab;

-- 2. The sales of the slice, one row per item, as a reporting table would hold them.
CREATE TABLE drop_lab.sales AS
SELECT i.order_id,
       i.order_item_id,                                   -- 1, 2, 3 ... inside each order
       o.order_purchase_timestamp AS purchased_at,
       c.customer_state,
       coalesce(t.product_category_name_english, p.product_category_name, '(unknown)')
           AS category,                                   -- the English name, if there is one
       i.seller_id,
       i.price,
       -- The made-up load time: the night after the sale, at 01:00 plus 0 to 39 minutes,
       -- a fixed number for each state (its two letters turned into a number, modulo 40).
       o.order_purchase_timestamp::date + 1 + time '01:00'
           + make_interval(mins => (ascii(c.customer_state) * 7
                                    + ascii(substr(c.customer_state, 2))) % 40)
           AS loaded_at
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN products AS p ON p.product_id = i.product_id
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
WHERE o.order_purchase_timestamp >= '2018-03-06'          -- Tuesday 6 March 2018
  AND o.order_purchase_timestamp < '2018-04-04';          -- up to the end of Tuesday 3 April

-- 3. PLANTED cause 1 (a data problem): the batch of state RS for 3 April arrives late, at
--    09:12 on 4 April, three hours after the 06:00 report.
UPDATE drop_lab.sales
SET loaded_at = timestamp '2018-04-04 09:12'
WHERE customer_state = 'RS'
  AND purchased_at >= '2018-04-03' AND purchased_at < '2018-04-04';

-- 4. PLANTED cause 2 (a real change): the biggest seller of the slice paused all listings on
--    the evening of 2 April, so on 3 April he sold nothing. His real items of that day are
--    removed: in this story they never happened.
DELETE FROM drop_lab.sales
WHERE seller_id = '4869f7a5dfa277a7dca6462dcf3b52b2'
  AND purchased_at >= '2018-04-03';

-- A key, so that the duplicate check of drill.py has something to rely on: one row per item.
ALTER TABLE drop_lab.sales ADD PRIMARY KEY (order_id, order_item_id);

-- 5. The load log: one row per batch (the sales of one day for one state), with the time the
--    batch arrived and how many rows it brought. Real loading jobs keep such a log.
CREATE TABLE drop_lab.load_log AS
SELECT purchased_at::date AS sales_day,
       customer_state,
       min(loaded_at)     AS loaded_at,
       count(*)           AS rows_loaded
FROM drop_lab.sales
GROUP BY 1, 2;

-- 6. A made-up log of the sellers' admin pages. Only the first row matters for the case;
--    the other two are ordinary events that change nothing.
CREATE TABLE drop_lab.seller_events (
    seller_id   text        NOT NULL,
    happened_at timestamp   NOT NULL,
    event       text        NOT NULL,
    note        text
);
INSERT INTO drop_lab.seller_events VALUES
    ('4869f7a5dfa277a7dca6462dcf3b52b2', '2018-04-02 22:47', 'listings_paused',
     'the seller paused all listings: "on holiday until further notice"'),
    ('7c67e1448b00f6e969d365cea6b010ab', '2018-04-01 10:15', 'prices_changed',
     'new prices on 3 listings'),
    ('da8622b14eb17ae2831f4ac5b9dab84a', '2018-03-28 16:02', 'listing_added',
     'one new listing');

-- 7. A short summary.
\echo '=== drop_lab is ready: rows, days and the two planted causes ==='
SELECT count(*)                          AS item_rows,
       count(DISTINCT order_id)          AS orders,
       min(purchased_at)::date           AS first_day,
       max(purchased_at)::date           AS last_day,
       count(*) FILTER (WHERE loaded_at > '2018-04-04 06:00')    AS rows_after_the_report,
       count(*) FILTER (WHERE seller_id = '4869f7a5dfa277a7dca6462dcf3b52b2'
                          AND purchased_at >= '2018-04-03')      AS paused_seller_rows_3_april
FROM drop_lab.sales;
