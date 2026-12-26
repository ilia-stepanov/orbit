-- 3_anti_joins.sql: find rows that have NO match in another table, in three ways,
-- and see the one way that breaks when there is a NULL.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/3_anti_joins.sql
-- It only reads: nothing in the database changes.
--
-- What this file does:
--     1. Orders that never got a review, in three ways: LEFT JOIN + IS NULL, NOT EXISTS,
--        NOT IN. All three say 768.
--     2. The classic interview question, customers who never ordered: in this shop every
--        customer row has an order, so all three ways say 0.
--     3. Priya's question: which categories sold nothing since 1 July 2018? NOT EXISTS says 5.
--        NOT IN says 0, because the list it compares with holds a NULL.
--     4. The repair for NOT IN: take the NULLs out of its list.
--     5. NOT IN also drops rows whose OWN value is NULL: products without an English category
--        name are 13 by NOT IN and 623 by NOT EXISTS.
--
-- Words used below:
--     anti-join     "the rows of A that have no partner in B"; the opposite of a join, which
--                   keeps the rows that do have one
--     LEFT JOIN     keeps every row of the left table; where nothing matches, the right
--                   columns are NULL. "WHERE right.key IS NULL" then keeps only the lonely rows
--     NOT EXISTS    "there is no row in the subquery": true or false, never unknown
--     NOT IN        "the value is not in this list"; unknown when the list holds a NULL
--     subquery      a query inside another query, in brackets
--     SELECT 1      inside EXISTS only the existence of a row matters, so we select a constant

\pset null 'NULL'

-- Step 1. Orders with no review. The review's order_id is NOT NULL (every review belongs to
-- an order), so there is no NULL anywhere, and the three ways agree.

-- Way 1: LEFT JOIN, then keep the rows where the review side stayed empty.
SELECT count(*) AS left_join_is_null
FROM orders o
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE r.order_id IS NULL;

-- Way 2: NOT EXISTS: keep the order if no review row points to it.
SELECT count(*) AS not_exists
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id);

-- Way 3: NOT IN: keep the order if its id is not in the list of reviewed order ids.
SELECT count(*) AS not_in
FROM orders o
WHERE o.order_id NOT IN (SELECT r.order_id FROM order_reviews r);

-- What kind of orders are they? Mostly delivered ones whose buyer never wrote a review.
SELECT order_status, count(*) AS orders_without_review
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_reviews r WHERE r.order_id = o.order_id)
GROUP BY order_status
ORDER BY count(*) DESC;

-- Step 2. Customers who never placed an order. In Olist a customer row is made for each order,
-- so the honest answer here is 0, three times. (The pattern is the same as in step 1.)
SELECT
    (SELECT count(*) FROM customers c
     LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.order_id IS NULL) AS left_join,
    (SELECT count(*) FROM customers c
     WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)) AS not_exists,
    (SELECT count(*) FROM customers c
     WHERE c.customer_id NOT IN (SELECT o.customer_id FROM orders o))              AS not_in;

-- Step 3. Priya's question: which categories (of the 71 with an English name) sold nothing
-- since 1 July 2018? "Sold" means: an item of an order bought on or after that day, whose
-- product is in that category. Some of the products sold in that time have NO category, so
-- the list of "categories that sold" holds a NULL.

-- NOT EXISTS: 5 categories.
SELECT t.product_category_name, t.product_category_name_english
FROM category_translation t
WHERE NOT EXISTS (
    SELECT 1
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    JOIN orders o   ON o.order_id = i.order_id
    WHERE o.order_purchase_timestamp >= '2018-07-01'
      AND p.product_category_name = t.product_category_name
)
ORDER BY 1;

-- NOT IN: 0 categories. Not an error, not a warning: an empty answer that looks like
-- "every category sold something".
SELECT t.product_category_name, t.product_category_name_english
FROM category_translation t
WHERE t.product_category_name NOT IN (
    SELECT p.product_category_name
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    JOIN orders o   ON o.order_id = i.order_id
    WHERE o.order_purchase_timestamp >= '2018-07-01'
)
ORDER BY 1;

-- The reason: the list holds NULL. Count the items sold since July without a category.
SELECT count(*) AS items_sold,
       count(*) FILTER (WHERE p.product_category_name IS NULL) AS items_without_category
FROM order_items i
JOIN products p ON p.product_id = i.product_id
JOIN orders o   ON o.order_id = i.order_id
WHERE o.order_purchase_timestamp >= '2018-07-01';

-- Step 4. The repair: take the NULLs out of the list, and NOT IN gives the same 5.
SELECT t.product_category_name, t.product_category_name_english
FROM category_translation t
WHERE t.product_category_name NOT IN (
    SELECT p.product_category_name
    FROM order_items i
    JOIN products p ON p.product_id = i.product_id
    JOIN orders o   ON o.order_id = i.order_id
    WHERE o.order_purchase_timestamp >= '2018-07-01'
      AND p.product_category_name IS NOT NULL
)
ORDER BY 1;

-- Step 5. NULL on the other side: products whose category has no English name. NOT IN skips
-- the 610 products without a category (NULL NOT IN (...) is unknown) and finds 13. NOT EXISTS
-- and LEFT JOIN count them as "no match" and find 623. Which is right depends on the
-- question: "categories we forgot to translate" (13) or "products we cannot show in English"
-- (623). Decide on purpose, and write IS NULL into the query when you mean it.
SELECT
    (SELECT count(*) FROM products p
     WHERE p.product_category_name NOT IN (SELECT product_category_name FROM category_translation))
        AS not_in,
    (SELECT count(*) FROM products p
     WHERE NOT EXISTS (SELECT 1 FROM category_translation t
                       WHERE t.product_category_name = p.product_category_name))
        AS not_exists,
    (SELECT count(*) FROM products p
     LEFT JOIN category_translation t ON t.product_category_name = p.product_category_name
     WHERE t.product_category_name IS NULL)
        AS left_join;
