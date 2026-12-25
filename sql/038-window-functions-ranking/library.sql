-- library.sql: the questions of 'Window functions: ranking', each with its verified query.
--
-- This file is part of the question library of the phase "Questions in SQL": every question
-- of the shop, in plain English, next to the SQL that answers it and the number of rows that
-- the answer has. Later the assistant learns from these pairs, and is tested on them.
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
-- Words used below: revenue is the sum of the prices of a seller's items (all orders, no
-- delivery costs); a city is a city name together with its state; RANK lets tied rows share
-- a place and skips the next place, DENSE_RANK shares without skipping, ROW_NUMBER never
-- shares.

-- name: top3_sellers_by_revenue_per_city
-- question: Who are the three sellers with the highest revenue in each city? Sellers with
--   the same revenue share a place.
-- rows: 1083
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                           ORDER BY revenue DESC) AS place
    FROM seller_revenue
)
SELECT seller_state, seller_city, seller_id, revenue, place
FROM ranked
WHERE place <= 3
ORDER BY seller_state, seller_city, place, seller_id;

-- name: top3_sellers_by_orders_per_city
-- question: Who are the three sellers with the most orders in each city? Sellers with the
--   same number of orders share a place, so a city can have more than three.
-- rows: 1095
WITH seller_orders AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *, rank() OVER (PARTITION BY seller_state, seller_city
                           ORDER BY orders DESC) AS place
    FROM seller_orders
)
SELECT seller_state, seller_city, seller_id, orders, place
FROM ranked
WHERE place <= 3
ORDER BY seller_state, seller_city, place, seller_id;

-- name: sellers_with_top3_order_counts_per_city
-- question: In each city, which sellers have one of the three highest numbers of orders
--   (counting each different number once)?
-- rows: 1100
WITH seller_orders AS (
    SELECT s.seller_id, s.seller_city, s.seller_state, count(DISTINCT i.order_id) AS orders
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
ranked AS (
    SELECT *, dense_rank() OVER (PARTITION BY seller_state, seller_city
                                 ORDER BY orders DESC) AS place
    FROM seller_orders
)
SELECT seller_state, seller_city, seller_id, orders, place
FROM ranked
WHERE place <= 3
ORDER BY seller_state, seller_city, place, seller_id;

-- name: exactly_three_sellers_per_city_by_orders
-- question: Give exactly three sellers per city (fewer if the city has fewer): the ones with
--   the most orders; a tie goes to the seller with more revenue, then to the smaller seller id.
-- rows: 1083
WITH per_seller AS (
    SELECT s.seller_id, s.seller_city, s.seller_state,
           count(DISTINCT i.order_id) AS orders, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_city, s.seller_state
),
numbered AS (
    SELECT *, row_number() OVER (PARTITION BY seller_state, seller_city
                                 ORDER BY orders DESC, revenue DESC, seller_id) AS place
    FROM per_seller
)
SELECT seller_state, seller_city, seller_id, orders, revenue, place
FROM numbered
WHERE place <= 3
ORDER BY seller_state, seller_city, place;

-- name: second_highest_seller_revenue_per_state
-- question: What is the second highest seller revenue in each state? States with only one
--   seller have no answer.
-- rows: 18
WITH seller_revenue AS (
    SELECT s.seller_id, s.seller_state, sum(i.price) AS revenue
    FROM sellers AS s
    JOIN order_items AS i ON i.seller_id = s.seller_id
    GROUP BY s.seller_id, s.seller_state
)
SELECT DISTINCT seller_state, revenue AS second_highest_revenue
FROM (SELECT seller_state, revenue,
             dense_rank() OVER (PARTITION BY seller_state ORDER BY revenue DESC) AS place
      FROM seller_revenue) AS ranked
WHERE place = 2
ORDER BY seller_state;

-- name: second_highest_seller_revenue
-- question: What is the second highest revenue of any seller in the shop? Answer NULL if
--   there is none.
-- rows: 1
SELECT (SELECT DISTINCT revenue
        FROM (SELECT seller_id, sum(price) AS revenue
              FROM order_items GROUP BY seller_id) AS seller_revenue
        ORDER BY revenue DESC
        OFFSET 1 LIMIT 1) AS second_highest_revenue;

-- name: top_category_per_customer_state
-- question: Which product category sells the most items to the customers of each state?
--   Categories without an English name count under their Portuguese name, products without
--   a category under 'unknown'.
-- rows: 27
WITH state_category AS (
    SELECT c.customer_state,
           coalesce(t.product_category_name_english, p.product_category_name, 'unknown')
               AS category,
           count(*) AS items
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY c.customer_state, category
)
SELECT customer_state, category, items
FROM (SELECT *, rank() OVER (PARTITION BY customer_state ORDER BY items DESC) AS place
      FROM state_category) AS ranked
WHERE place = 1
ORDER BY customer_state, category;

-- name: states_with_fewest_sellers
-- question: Which three states have the fewest sellers? Include every state that ties with
--   the third one.
-- rows: 5
SELECT seller_state, count(*) AS sellers
FROM sellers
GROUP BY seller_state
ORDER BY sellers
FETCH FIRST 3 ROWS WITH TIES;
