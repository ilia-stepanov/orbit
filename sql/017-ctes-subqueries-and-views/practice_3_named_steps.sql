-- practice_3_named_steps.sql: one long question, written as named steps (CTEs), and the same
-- question written as subqueries inside subqueries.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/017-ctes-subqueries-and-views/practice_3_named_steps.sql
--
-- It only reads: nothing in the database changes.
--
-- The question (Priya, head of the shop): "Which ten categories bring the most money, how many
-- orders do they have, and how do customers rate them?"
--
-- What this file does:
--   1. Answers it with five named steps that read from top to bottom.
--   2. Answers it again with nested subqueries, to compare. Both print the same ten rows.
--   3. Shows that a CTE used once is the same query as a subquery in FROM: same answer as the
--      subquery version in practice_2_subqueries.sql.
--
-- Words used below:
--   CTE (common table expression)  a named step: WITH name AS (query). Later steps and the
--                                  main query read it by its name, like a table.
--   fan-out                        a join that repeats rows: an order with 3 items appears 3
--                                  times, so its review would be counted 3 times
--   DISTINCT                       keep each different row once
--
-- The lines "-- query: name" mark the queries that time_queries.py, in this folder, times.

-- 1. Five named steps. Each one does one thing and has a name that says what it holds.
-- query: long_cte
WITH
-- Step 1: every item sold, with the English name of its category (one row per item).
item_categories AS (
    SELECT i.order_id, i.price, t.product_category_name_english AS category
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
),
-- Step 2: money and number of orders for each category.
category_revenue AS (
    SELECT category, sum(price) AS revenue, count(DISTINCT order_id) AS orders
    FROM item_categories
    GROUP BY category
),
-- Step 3: each (order, category) pair once. An order with 3 items of one category must count
-- once for that category's score, not 3 times (the fan-out trap).
order_categories AS (
    SELECT DISTINCT order_id, category FROM item_categories
),
-- Step 4: one score per order. A few orders have more than one review: average them first.
order_scores AS (
    SELECT order_id, avg(review_score) AS score
    FROM order_reviews
    GROUP BY order_id
),
-- Step 5: the average score of each category, over its orders.
category_scores AS (
    SELECT oc.category, round(avg(s.score), 2) AS avg_score
    FROM order_categories AS oc
    JOIN order_scores AS s ON s.order_id = oc.order_id
    GROUP BY oc.category
)
-- The answer: put the money and the scores side by side, biggest money first.
SELECT r.category, r.revenue, r.orders, s.avg_score
FROM category_revenue AS r
JOIN category_scores AS s ON s.category = r.category
ORDER BY r.revenue DESC
LIMIT 10;

-- 2. The same question as nested subqueries. Read it from the inside out. Notice that the join
--    of items, products and translations is written twice, because a subquery has no name that
--    another part of the query could reuse.
-- query: long_nested
SELECT r.category, r.revenue, r.orders, s.avg_score
FROM (
    SELECT t.product_category_name_english AS category,
           sum(i.price) AS revenue,
           count(DISTINCT i.order_id) AS orders
    FROM order_items AS i
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY t.product_category_name_english
) AS r
JOIN (
    SELECT oc.category, round(avg(sc.score), 2) AS avg_score
    FROM (
        SELECT DISTINCT i.order_id, t.product_category_name_english AS category
        FROM order_items AS i
        JOIN products AS p ON p.product_id = i.product_id
        JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    ) AS oc
    JOIN (
        SELECT order_id, avg(review_score) AS score
        FROM order_reviews
        GROUP BY order_id
    ) AS sc ON sc.order_id = oc.order_id
    GROUP BY oc.category
) AS s ON s.category = r.category
ORDER BY r.revenue DESC
LIMIT 10;

-- 3. A CTE used once, next to query 3 of practice_2_subqueries.sql: the same small table of
--    items per order, now with a name. PostgreSQL runs the two in exactly the same way.
-- query: per_order_cte
WITH per_order AS (
    SELECT order_id, count(*) AS items
    FROM order_items
    GROUP BY order_id
)
SELECT round(avg(items), 3) AS items_per_order
FROM per_order;
