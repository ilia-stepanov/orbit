-- 3_lateral_and_friends.sql: LATERAL subqueries, and "people you may know" from mutual friends.
--
-- How to run it, from the project folder (~/orbit), after the made-up contacts exist and
-- clean_views.sql has run:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/046-messy-data-in-sql/3_lateral_and_friends.sql
--
-- It only reads. The first query fails ON PURPOSE (to show why LATERAL exists); psql prints
-- the error and goes on with the next query. What it does:
--   1. Shows the error of a subquery in FROM that uses a column of the table on its left,
--      and the same query with LATERAL, which works: each contact's most bought category.
--   2. Counts the contacts whose interests include a category they really bought.
--   3. Finds the three most expensive items of each category with LATERAL ... LIMIT 3.
--   4. Unpacks the arrays of friends into pairs (an "edge list"), and finds the mutual
--      friends of two people and the people each contact may know.
--
-- Words used below:
--   LATERAL        put before a subquery in FROM, it lets the subquery use the columns of
--                  the tables to its left; the subquery runs once for every row on the left
--   CROSS JOIN LATERAL   keeps only the rows for which the subquery returns something;
--   LEFT JOIN LATERAL ... ON true   keeps every row, with NULL when it returns nothing
--   edge list      a table of pairs (person, friend), one row per friendship and direction
--   mutual friend  someone who is a friend of both people
--   contacts_clean the tidy view of the MADE-UP contacts, from clean_views.sql

-- 1. Why LATERAL -----------------------------------------------------------------------------
-- question: (fails on purpose) Can a subquery in FROM use a column of the table to its left
--   without LATERAL?
SELECT c.contact_id, top.category
FROM customer_contacts AS c,
     (SELECT 'anything' AS category WHERE c.contact_id > 0) AS top
LIMIT 1;

-- question: Which category has each of the first five contacts bought most often?
SELECT c.contact_id, c.interests, top.category, top.items
FROM contacts_clean AS c
LEFT JOIN LATERAL (
    SELECT t.product_category_name_english AS category, count(*) AS items
    FROM customers AS cu
    JOIN orders AS o ON o.customer_id = cu.customer_id
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    WHERE cu.customer_unique_id = c.person          -- the column from the left: c.person
    GROUP BY 1
    ORDER BY 2 DESC, 1
    LIMIT 1
) AS top ON true
WHERE c.contact_id <= 5   -- LATERAL runs once per row: here 5 times (all 5,000: about a minute)
ORDER BY c.contact_id;

-- 2. Do people buy what they say they like? -------------------------------------------------
-- question: Of the contacts who named interests, how many named a category they really bought?
WITH bought AS (
    -- Every (person, category) pair that was really bought: one join for everyone at once.
    -- (A LATERAL subquery per contact would search all orders 4,504 times: far slower.)
    SELECT DISTINCT cu.customer_unique_id AS person, t.product_category_name_english AS category
    FROM customers AS cu
    JOIN orders AS o ON o.customer_id = cu.customer_id
    JOIN order_items AS i ON i.order_id = o.order_id
    JOIN products AS p ON p.product_id = i.product_id
    JOIN category_translation AS t ON t.product_category_name = p.product_category_name
)
SELECT count(*) AS contacts_with_interests,
       count(*) FILTER (WHERE hit) AS named_a_category_they_bought,
       round(100.0 * count(*) FILTER (WHERE hit) / count(*), 1) AS pct
FROM (
    SELECT c.contact_id,
           bool_or(b.category IS NOT NULL) AS hit   -- true if any interest was bought
    FROM contacts_clean AS c
    CROSS JOIN unnest(c.interests) AS interest
    LEFT JOIN bought AS b ON b.person = c.person AND b.category = interest
    GROUP BY c.contact_id
) AS per_contact;

-- 3. Top N per group with LATERAL ---------------------------------------------------------------
-- question: What are the three most expensive items sold in each of the categories toys,
--   telephony and computers?
SELECT cat.product_category_name_english AS category, top.price, top.order_id
FROM category_translation AS cat
CROSS JOIN LATERAL (
    SELECT i.price, i.order_id
    FROM products AS p
    JOIN order_items AS i ON i.product_id = p.product_id
    WHERE p.product_category_name = cat.product_category_name
    ORDER BY i.price DESC, i.order_id
    LIMIT 3
) AS top
WHERE cat.product_category_name_english IN ('toys', 'telephony', 'computers')
ORDER BY 1, 2 DESC;

-- 4. Mutual friends -------------------------------------------------------------------------
-- question: How many rows does the edge list have (one per friendship and direction), and how
--   many friendships is that?
SELECT count(*) AS edge_rows, count(*) / 2 AS friendships
FROM customer_contacts AS c
CROSS JOIN unnest(c.friends) AS friend;

-- question: Who are the mutual friends of contacts 1631 and 4807?
SELECT ARRAY(SELECT unnest(a.friends) INTERSECT SELECT unnest(b.friends) ORDER BY 1)
           AS mutual_friends
FROM customer_contacts AS a, customer_contacts AS b
WHERE a.contact_id = 1631 AND b.contact_id = 4807;

-- question: Which pairs of contacts are not friends but have the most mutual friends?
WITH edges AS (
    SELECT c.contact_id AS person, friend
    FROM customer_contacts AS c
    CROSS JOIN unnest(c.friends) AS friend
)
SELECT a.person AS one, b.person AS other, count(*) AS mutual_friends
FROM edges AS a
JOIN edges AS b ON b.friend = a.friend AND b.person > a.person  -- each pair once
WHERE NOT EXISTS (SELECT 1 FROM edges AS e WHERE e.person = a.person AND e.friend = b.person)
GROUP BY 1, 2
ORDER BY 3 DESC, 1, 2
LIMIT 5;

-- question: For each of the first five contacts, who is the person they may know: not yet a
--   friend, with the most mutual friends?
WITH edges AS (
    SELECT c.contact_id AS person, friend
    FROM customer_contacts AS c
    CROSS JOIN unnest(c.friends) AS friend
)
SELECT c.contact_id, c.friends, suggestion.other, suggestion.mutual_friends
FROM customer_contacts AS c
LEFT JOIN LATERAL (
    SELECT b.person AS other, count(*) AS mutual_friends
    FROM edges AS a
    JOIN edges AS b ON b.friend = a.friend
    WHERE a.person = c.contact_id
      AND b.person <> c.contact_id
      AND NOT b.person = ANY (c.friends)
    GROUP BY b.person
    ORDER BY 2 DESC, 1
    LIMIT 1
) AS suggestion ON true
WHERE c.contact_id <= 5
ORDER BY c.contact_id;
