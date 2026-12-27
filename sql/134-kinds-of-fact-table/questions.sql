-- questions.sql: ask the new fact tables the questions they were built for.
--
-- How to run it, from the project folder (~/orbit), after the build, the keys and the facts:
--
--     uv run python -m orbit.star.build
--     uv run python -m orbit.star.keys
--     uv run python -m orbit.star.facts
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/134-kinds-of-fact-table/questions.sql
--
-- It only reads: nothing in the database changes. Stock, refunds, euros and the home page
-- are MADE UP (src/orbit/star/fact_sources.py); payments, orders and sales are real.
--
-- What this file does:
--   1. The three kinds side by side: rows, and one real order in each.
--   2. Payments against items: drill across (each fact table summed on its own, then the
--      results joined by year), against joining the two fact tables directly (wrong).
--   3. The accumulating snapshot: where the orders are, the average time of each step, how
--      many were late, and the real oddities (handed to the carrier before approval).
--   4. The periodic snapshot: units on hand in March 2018, added up the wrong way (over days)
--      and the right ways (end of month, average); added across products on one day.
--   5. The factless table: products shown on the home page that sold nothing that day.
--   6. Refunds as adjustment rows: paid, refunded and net per month of 2018, and what an
--      UPDATE of the original payments would have done to March 2018 after it was closed.
--   7. Two currencies: which totals stay right and which do not.
--
-- Words used below:
--   transaction fact       one row per event (one payment), never changed
--   periodic snapshot      one row per thing per period (one product per day)
--   accumulating snapshot  one row per order, updated at each milestone
--   factless fact table    keys and no measures: the row is the fact
--   adjustment row         a correction stored as a new (negative) row
--   drill across           combine two fact tables through a shared dimension: sum each one
--                          on its own by that dimension, then join the small results
--   reporting currency     the currency all totals are shown in: reais (BRL)

\echo '=== 1. Three kinds of fact table, and one real order in each ==='
SELECT 'fact_order_items (transaction: one row per item)' AS fact_table, count(*) AS rows
FROM star.fact_order_items
UNION ALL SELECT 'fact_payments (transaction: one row per payment or refund)', count(*)
FROM star.fact_payments
UNION ALL SELECT 'fact_order_fulfillment (accumulating: one row per order)', count(*)
FROM star.fact_order_fulfillment
UNION ALL SELECT 'fact_stock_daily (periodic: one row per product per day)', count(*)
FROM star.fact_stock_daily
UNION ALL SELECT 'fact_home_page_features (factless: one row per product shown per day)', count(*)
FROM star.fact_home_page_features;

-- The first order of the Olist files: one item, paid in three parts (a card and two vouchers).
SELECT order_id, order_item_id, price, freight_value
FROM star.fact_order_items WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';
SELECT f.order_id, f.payment_sequential, f.movement, t.payment_type, f.amount, f.amount_brl
FROM star.fact_payments AS f
JOIN star.dim_payment_type AS t ON t.payment_type_key = f.payment_type_key
WHERE f.order_id = 'e481f51cbdc54678b7cc49136f2d6af7'
ORDER BY f.payment_sequential, f.adjustment_number;
SELECT order_id, stage, purchase_date_key, approved_date_key, carrier_date_key,
       delivered_date_key, estimated_delivery_date_key, items, order_value,
       hours_to_approve, days_approved_to_carrier, days_carrier_to_customer,
       days_to_deliver, days_late
FROM star.fact_order_fulfillment WHERE order_id = 'e481f51cbdc54678b7cc49136f2d6af7';

\echo '=== 2. Payments against items, per year of purchase ==='
-- Right: drill across. Each fact table is summed on its own by the shared calendar, and only
-- the two small results (one row per year) are joined.
WITH items AS (
    SELECT d.year, sum(f.price + f.freight_value) AS items_and_freight
    FROM star.fact_order_items AS f
    JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
    GROUP BY d.year
),
paid AS (
    SELECT d.year, sum(p.amount_brl) AS paid
    FROM star.fact_payments AS p
    JOIN star.dim_date AS d ON d.date_key = p.date_key
    WHERE p.movement = 'payment'
    GROUP BY d.year
)
SELECT year, items_and_freight, paid, paid - items_and_freight AS difference
FROM items FULL JOIN paid USING (year)
ORDER BY year;

-- Wrong: the two fact tables joined directly on the order. Every item row meets every
-- payment row of its order (an order with 1 item and 3 payments gives 3 rows), so both
-- sums grow (fan-out, 'Joins and their traps').
SELECT sum(f.price + f.freight_value) AS items_and_freight_joined,
       sum(p.amount_brl) AS paid_joined,
       count(*) AS rows_joined
FROM star.fact_order_items AS f
JOIN star.fact_payments AS p ON p.order_id = f.order_id AND p.movement = 'payment';

-- Where the right difference comes from: orders paid with no item at all (the item fact
-- table cannot have them; the payment fact table has them).
SELECT count(DISTINCT p.order_id) AS paid_orders_without_items, sum(p.amount_brl) AS paid
FROM star.fact_payments AS p
WHERE p.movement = 'payment'
  AND NOT EXISTS (SELECT 1 FROM star.fact_order_items AS f WHERE f.order_id = p.order_id);

\echo '=== 3. The accumulating snapshot: where are the orders, how long does each step take? ==='
SELECT stage, count(*) AS orders FROM star.fact_order_fulfillment GROUP BY stage ORDER BY 2 DESC;

-- Lags are measures: averages skip the NULLs of orders that have not reached a step.
SELECT round(avg(hours_to_approve), 1) AS hours_to_approve,
       round(avg(days_approved_to_carrier), 1) AS days_to_carrier,
       round(avg(days_carrier_to_customer), 1) AS days_with_carrier,
       round(avg(days_to_deliver), 1) AS days_to_deliver,
       count(*) FILTER (WHERE days_late > 0) AS delivered_late,
       count(days_late) AS delivered,
       round(100.0 * count(*) FILTER (WHERE days_late > 0) / count(days_late), 1) AS pct_late
FROM star.fact_order_fulfillment;

-- The same lags per month of purchase, for one year: one GROUP BY, no self-join of events.
SELECT d.year_month,
       count(*) AS orders,
       round(avg(f.days_to_deliver), 1) AS days_to_deliver,
       round(100.0 * count(*) FILTER (WHERE f.days_late > 0) / count(f.days_late), 1) AS pct_late
FROM star.fact_order_fulfillment AS f
JOIN star.dim_date AS d ON d.date_key = f.purchase_date_key
WHERE d.year = 2018 AND d.month <= 8
GROUP BY d.year_month
ORDER BY d.year_month;

-- Real oddities of the source: steps in the wrong order give negative lags.
SELECT count(*) FILTER (WHERE days_approved_to_carrier < 0) AS carrier_before_approval,
       count(*) FILTER (WHERE days_carrier_to_customer < 0) AS delivered_before_carrier
FROM star.fact_order_fulfillment;

\echo '=== 4. The periodic snapshot: stock is a level, never add it up over days ==='
-- All 100 products, March 2018. Units sold and received are flows: their sum over the days
-- is right. Units on hand is a level: its sum over the 31 days means nothing.
SELECT sum(s.units_sold) AS sold_in_march,
       sum(s.units_received) AS received_in_march,
       sum(s.units_on_hand) AS on_hand_summed_over_days_wrong,
       sum(s.units_on_hand) FILTER (WHERE d.full_date = DATE '2018-03-31') AS on_hand_31_march,
       round(sum(s.units_on_hand) / count(DISTINCT d.date_key)::numeric, 1)
           AS average_on_hand_per_day
FROM star.fact_stock_daily AS s
JOIN star.dim_date AS d ON d.date_key = s.date_key
WHERE d.year_month = '2018-03';

-- Across products, on ONE day, the levels do add up: by category on 31 March 2018.
SELECT p.category, sum(s.units_on_hand) AS on_hand
FROM star.fact_stock_daily AS s
JOIN star.dim_product AS p ON p.product_key = s.product_key
WHERE s.date_key = 20180331
GROUP BY p.category
ORDER BY on_hand DESC
LIMIT 5;

-- One product, one week: the level moves with what comes in and what goes out.
SELECT s.date_key, s.units_received, s.units_sold, s.units_on_hand
FROM star.fact_stock_daily AS s
WHERE s.product_key = (
    SELECT product_key FROM star.fact_stock_daily
    GROUP BY product_key ORDER BY sum(units_sold) DESC, product_key LIMIT 1
)
  AND s.date_key BETWEEN 20180301 AND 20180307
ORDER BY s.date_key;

-- Days on which a product had nothing left at the end of the day.
SELECT count(*) AS product_days_sold_out, count(DISTINCT product_key) AS products
FROM star.fact_stock_daily WHERE units_on_hand = 0;

\echo '=== 5. The factless table: shown on the home page, and nothing sold ==='
-- The factless table says what was OFFERED; the stock snapshot says what SOLD. A LEFT JOIN
-- from the offers keeps the product-days with no sale.
SELECT count(*) AS featured_product_days,
       count(*) FILTER (WHERE COALESCE(s.units_sold, 0) = 0) AS featured_and_sold_nothing
FROM star.fact_home_page_features AS h
LEFT JOIN star.fact_stock_daily AS s
  ON s.product_key = h.product_key AND s.date_key = h.date_key;

-- Featured days against other days, per product-day. The picks were random (made up), so a
-- difference here is chance, not the effect of the home page.
SELECT (h.product_key IS NOT NULL) AS featured,
       count(*) AS product_days,
       round(avg(s.units_sold), 3) AS units_sold_per_product_day
FROM star.fact_stock_daily AS s
LEFT JOIN star.fact_home_page_features AS h
  ON h.product_key = s.product_key AND h.date_key = s.date_key
GROUP BY 1
ORDER BY 1;

\echo '=== 6. Refunds as adjustment rows (made up) ==='
-- Every movement of money in the month it happened: payments positive, refunds negative.
SELECT d.year_month,
       sum(f.amount_brl) FILTER (WHERE f.movement = 'payment') AS paid,
       sum(f.amount_brl) FILTER (WHERE f.movement = 'refund') AS refunded,
       sum(f.amount_brl) AS net,
       count(*) FILTER (WHERE f.movement = 'refund') AS refunds
FROM star.fact_payments AS f
JOIN star.dim_date AS d ON d.date_key = f.date_key
WHERE d.year = 2018
GROUP BY d.year_month
ORDER BY d.year_month;

-- March 2018, as reported on 1 April 2018 and today. With adjustment rows the month is
-- closed: later refunds land in later months. If the refunds had been written over the
-- original payments (an UPDATE), March would have kept changing after it was reported.
WITH march_payments AS (
    SELECT order_id, payment_sequential, amount_brl
    FROM star.fact_payments
    WHERE movement = 'payment' AND date_key BETWEEN 20180301 AND 20180331
),
their_refunds AS (
    SELECT r.date_key, r.amount_brl
    FROM star.fact_payments AS r
    JOIN march_payments AS m
      ON m.order_id = r.order_id AND m.payment_sequential = r.payment_sequential
    WHERE r.movement = 'refund'
)
SELECT (SELECT sum(amount_brl) FROM star.fact_payments
        WHERE date_key BETWEEN 20180301 AND 20180331) AS march_with_adjustment_rows,
       (SELECT sum(amount_brl) FROM march_payments)
         + (SELECT COALESCE(sum(amount_brl), 0) FROM their_refunds WHERE date_key <= 20180331)
           AS march_by_update_reported_1_april,
       (SELECT sum(amount_brl) FROM march_payments)
         + (SELECT sum(amount_brl) FROM their_refunds) AS march_by_update_today;

\echo '=== 7. Two currencies (the euros are made up) ==='
-- Right: every total in the reporting currency (reais), from amount_brl.
-- Wrong: amount added across currencies (reais + euros).
SELECT sum(amount_brl) AS net_in_reais_right,
       sum(amount) AS reais_plus_euros_wrong
FROM star.fact_payments;

-- Right: each currency on its own, in its own money.
SELECT c.currency_code, f.movement, count(*) AS rows, sum(f.amount) AS in_its_currency,
       sum(f.amount_brl) AS in_reais
FROM star.fact_payments AS f
JOIN star.dim_currency AS c ON c.currency_key = f.currency_key
GROUP BY c.currency_code, f.movement
ORDER BY c.currency_code, f.movement;

-- Wrong: the euro payments converted at the LAST day's rate instead of each day's rate;
-- and recomputing amount x rate row by row instead of using the stored reais.
WITH last_rate AS (
    SELECT brl_per_unit FROM star.fact_exchange_rates
    WHERE currency_key = 2 ORDER BY date_key DESC LIMIT 1
)
SELECT sum(f.amount) AS euros,
       sum(f.amount_brl) AS reais_booked_right,
       round(sum(f.amount) * (SELECT brl_per_unit FROM last_rate), 2) AS at_last_rate_wrong,
       sum(round(f.amount * f.brl_per_unit, 2)) AS recomputed_row_by_row,
       count(*) FILTER (WHERE round(f.amount * f.brl_per_unit, 2) <> f.amount_brl)
           AS rows_a_cent_or_two_off
FROM star.fact_payments AS f
WHERE f.movement = 'payment' AND f.currency_key = 2;

-- Euro refunds: the buyer gets the same euros back, but they cost the shop the refund day's
-- reais, not the payment day's. The difference is an exchange gain or loss.
SELECT sum(r.amount) AS euros_refunded,
       sum(r.amount_brl) AS reais_on_refund_day,
       sum(round(r.amount * p.brl_per_unit, 2)) AS reais_on_payment_day,
       sum(r.amount_brl) - sum(round(r.amount * p.brl_per_unit, 2)) AS exchange_difference
FROM star.fact_payments AS r
JOIN star.fact_payments AS p
  ON p.order_id = r.order_id AND p.payment_sequential = r.payment_sequential
 AND p.adjustment_number = 0
WHERE r.movement = 'refund' AND r.currency_key = 2;
