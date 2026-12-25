-- mock_round.sql: the model solutions of the mock round of 'Review: SQL basics', with the
-- traps next to them, so you can see both answers side by side.
--
-- Open this file only AFTER your own fifteen minutes: it holds the answers.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/019-review-sql-basics/mock_round.sql
-- It only reads: nothing in the database changes. It takes about 3 seconds.
--
-- What this file does:
--     1. Question 1: the top three categories by revenue in every customer state, without
--        window functions. 81 rows (27 states x 3); the same with a self-join; then a check
--        that nothing was lost.
--     2. Question 2: the days from 1 January 2017 to 31 August 2018 on which no order reached
--        a customer. NOT IN says 0 days (the trap); NOT EXISTS says 24.
--     3. Question 3: one row per state for a dashboard (orders, items, money paid, average
--        review score), first joined naively (every number wrong), then at the right grain.
--
-- Words used below:
--     CTE             a named step of a query: WITH name AS (...), read like a table
--     self-join       a join of a table (here a CTE) with itself, through two names
--     grain           what one row stands for: one order, one item, one payment
--     fan-out         a row that meets several partners in a join appears once for each
--     anti-join       the rows of one table that have no partner in another
--     NOT EXISTS      "the subquery finds no row": true or false, never unknown
--     NOT IN          "the value is not in this list"; never true when the list holds a NULL
--     generate_series PostgreSQL's function that makes a list of values, here one row per day
--     COALESCE        gives the first of its values that is not NULL

\pset null 'NULL'

-- =====================================================================================
-- Question 1. For every customer state, the three product categories that brought the
-- most revenue. Revenue = the item prices (order_items.price), without delivery costs,
-- of orders that were not canceled or unavailable. No window functions.
-- =====================================================================================

\echo '=== Question 1: the top three categories in every state ==='

WITH item_sales AS (
    -- Step 1: one row per item (the grain of revenue), with its state and its category.
    SELECT c.customer_state AS state,
           -- a label for every product: the English name, else the Portuguese one,
           -- else 'unknown' (610 products have no category at all)
           COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
           i.price
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id            -- one order per item: no fan-out
    JOIN customers AS c ON c.customer_id = o.customer_id   -- one customer per order
    JOIN products AS p ON p.product_id = i.product_id      -- one product per item
    -- LEFT JOIN: keep the products whose category has no English name, or no category
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    -- NOT IN with a short list we typed ourselves is safe: order_status is NOT NULL
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
),
revenue AS (
    -- Step 2: one row per (state, category). 1,393 rows.
    SELECT state, category, sum(price) AS revenue, count(*) AS items
    FROM item_sales
    GROUP BY state, category
)
-- Step 3: keep a row when fewer than 3 rows of the same state beat it. "Beat" means more
-- revenue, or the same revenue and a name earlier in the alphabet (the tie-breaker), so
-- every state gets exactly 3 rows even if two categories tie.
SELECT r.state, r.category, r.revenue, r.items
FROM revenue AS r
WHERE (SELECT count(*)
       FROM revenue AS b
       WHERE b.state = r.state
         AND (b.revenue > r.revenue OR (b.revenue = r.revenue AND b.category < r.category))) < 3
ORDER BY r.state, r.revenue DESC, r.category;

-- Another way to keep the top three: a self-join. Each row meets the rows of its own state
-- that beat it; a row with fewer than 3 such partners stays. Same 81 rows. PostgreSQL sorts
-- both sides by state (a merge join), so it compares only rows of the same state: about
-- 78 thousand pairs instead of the 1.9 million checks of the subquery above. Here we only
-- count the rows it keeps.
WITH item_sales AS (
    SELECT c.customer_state AS state,
           COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
           i.price
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    WHERE o.order_status NOT IN ('canceled', 'unavailable')
),
revenue AS (
    SELECT state, category, sum(price) AS revenue FROM item_sales GROUP BY state, category
),
top_three AS (
    SELECT r.state, r.category
    FROM revenue AS r
    LEFT JOIN revenue AS b                       -- LEFT: the first place has no partner
      ON b.state = r.state
     AND (b.revenue > r.revenue OR (b.revenue = r.revenue AND b.category < r.category))
    GROUP BY r.state, r.category
    HAVING count(b.category) < 3                 -- count(column): a missing partner counts 0
)
SELECT count(*) AS rows_kept_by_the_self_join FROM top_three;

-- Check: the revenue of all (state, category) rows plus the excluded orders must give back
-- the total of all items, 13,591,643.70, to the cent.
SELECT sum(i.price) FILTER (WHERE o.order_status NOT IN ('canceled', 'unavailable')) AS counted,
       sum(i.price) FILTER (WHERE o.order_status IN ('canceled', 'unavailable')) AS excluded,
       sum(i.price) AS all_items
FROM order_items AS i
JOIN orders AS o ON o.order_id = i.order_id;

-- =====================================================================================
-- Question 2. On which days from 1 January 2017 to 31 August 2018 did no order reach a
-- customer? "Reach" = order_delivered_customer_date falls on that day.
-- =====================================================================================

\echo '=== Question 2: days without a delivery ==='

-- The trap: NOT IN. The list of delivery days holds NULL for the 2,965 orders that were
-- never delivered, so "day NOT IN (...)" is never true, and the answer is 0 days.
WITH calendar AS (
    -- one row per day; timestamp literals, so that no time zone is involved
    SELECT d::date AS day
    FROM generate_series(timestamp '2017-01-01', timestamp '2018-08-31', interval '1 day') AS g(d)
)
SELECT count(*) AS days_by_not_in
FROM calendar
WHERE day NOT IN (SELECT o.order_delivered_customer_date::date FROM orders AS o);

-- The model solution: NOT EXISTS compares day by day and never meets the NULLs as list items.
-- The column "bought" shows how many orders were placed that day: the first four days of
-- 2017 had none at all, so a calendar made from the orders themselves would miss them.
WITH calendar AS (
    SELECT d::date AS day
    FROM generate_series(timestamp '2017-01-01', timestamp '2018-08-31', interval '1 day') AS g(d)
)
SELECT cal.day,
       to_char(cal.day, 'Dy') AS weekday,                       -- Mon, Tue, ... Sun
       (SELECT count(*) FROM orders AS o
        WHERE o.order_purchase_timestamp::date = cal.day) AS bought
FROM calendar AS cal
WHERE NOT EXISTS (SELECT 1 FROM orders AS o
                  WHERE o.order_delivered_customer_date::date = cal.day)
ORDER BY cal.day;

-- The edge case of the calendar: days taken from the purchases instead of generate_series.
-- 604 of the 608 days had a purchase; the other 4 vanish, and the answer shrinks to 20.
WITH purchase_days AS (
    SELECT DISTINCT order_purchase_timestamp::date AS day
    FROM orders
    WHERE order_purchase_timestamp >= '2017-01-01' AND order_purchase_timestamp < '2018-09-01'
)
SELECT count(*) AS days_with_a_purchase,
       count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM orders AS o
                                          WHERE o.order_delivered_customer_date::date = pd.day))
           AS of_them_without_delivery
FROM purchase_days AS pd;

-- Why Sundays: deliveries per day of the week (1 = Monday ... 7 = Sunday).
SELECT extract(isodow FROM order_delivered_customer_date) AS weekday, count(*) AS deliveries
FROM orders
WHERE order_delivered_customer_date IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- =====================================================================================
-- Question 3. One row per customer state for a dashboard: orders, items sold, money paid
-- (order_payments) and the average review score. Show the five states that paid the most.
-- =====================================================================================

\echo '=== Question 3: a dashboard row per state ==='

-- The trap: join everything, then aggregate. An order with 2 payments and 3 items stands on
-- 6 rows: its payments are added 3 times, its items counted twice, and orders without items
-- or payments disappear. Every column is wrong, each in its own way.
SELECT c.customer_state AS state,
       count(DISTINCT o.order_id) AS orders,
       count(i.order_item_id) AS items,
       sum(p.payment_value) AS paid,
       round(avg(r.review_score), 2) AS avg_score
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN order_payments AS p ON p.order_id = o.order_id
JOIN order_items AS i ON i.order_id = o.order_id
LEFT JOIN order_reviews AS r ON r.order_id = o.order_id
GROUP BY c.customer_state
ORDER BY paid DESC
LIMIT 5;

-- The model solution: bring every table to the grain "one row per order" first, then join
-- each step to orders with a LEFT JOIN (one row per order on both sides: nothing repeats,
-- nothing is dropped).
WITH paid AS (
    SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id
),
items AS (
    SELECT order_id, count(*) AS items FROM order_items GROUP BY order_id
),
score AS (
    -- 547 orders have 2 or 3 reviews: give each order one score, their average
    SELECT order_id, avg(review_score) AS score FROM order_reviews GROUP BY order_id
)
SELECT c.customer_state AS state,
       count(*) AS orders,                          -- one row per order now
       COALESCE(sum(it.items), 0) AS items,         -- an order without items counts 0
       sum(pd.paid) AS paid,
       round(avg(s.score), 2) AS avg_score          -- avg skips orders without a review
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN paid AS pd ON pd.order_id = o.order_id
LEFT JOIN items AS it ON it.order_id = o.order_id
LEFT JOIN score AS s ON s.order_id = o.order_id
GROUP BY c.customer_state
ORDER BY paid DESC NULLS LAST, state                -- state: a tie-breaker
LIMIT 5;

-- Check (reconcile): over all states, the same steps must give back the trusted totals:
-- 99,441 orders, 112,650 items, 16,008,872.12 paid.
WITH paid AS (
    SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id
),
items AS (
    SELECT order_id, count(*) AS items FROM order_items GROUP BY order_id
)
SELECT count(*) AS orders, sum(it.items) AS items, sum(pd.paid) AS paid
FROM orders AS o
LEFT JOIN paid AS pd ON pd.order_id = o.order_id
LEFT JOIN items AS it ON it.order_id = o.order_id;
