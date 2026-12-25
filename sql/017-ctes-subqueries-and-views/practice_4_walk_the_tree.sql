-- practice_4_walk_the_tree.sql: walk the made-up category tree with recursive CTEs.
--
-- How to run it, from the project folder (~/orbit), AFTER category_tree.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/017-ctes-subqueries-and-views/practice_4_walk_the_tree.sql
--
-- The last part changes the tree on purpose, inside a transaction that it throws away at the
-- end (ROLLBACK), so when the file is done the tree is exactly as before. One query in that
-- part is meant to fail after 3 seconds.
--
-- What this file does:
--   1. Walks DOWN the tree from the root: every category with its depth and its path.
--   2. Counts the products of each department, whatever the depth of their category.
--   3. Walks UP the tree from one category to the root.
--   4. Makes a loop in the tree (a category that sits inside its own child), shows how the
--      CYCLE clause stops the walk, and how a walk without protection never ends.
--
-- Words used below:
--   recursive CTE   WITH RECURSIVE name AS (start UNION ALL step): the database runs the start
--                   query once, then runs the step again and again on the rows found last
--                   time, until a step finds no new rows. All the rows found are the result.
--   UNION ALL       put the rows of two queries one under the other, keeping repeats
--   depth           how many steps a category is from the root: 'all' is 0, 'home' is 1
--   ||              glue two texts together: 'all' || ' > ' || 'home' is 'all > home'
--   cycle           a loop: following the parents brings you back where you started

-- 1. Walk down. The start: the root (no parent). The step: the children of the rows found in
--    the previous round. We show the department "home" only, to keep the output short.
WITH RECURSIVE walk AS (
    SELECT category, 0 AS depth, category AS path
    FROM category_tree
    WHERE parent IS NULL
    UNION ALL
    SELECT c.category, w.depth + 1, w.path || ' > ' || c.category
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT depth, path
FROM walk
WHERE path LIKE 'all > home%'      -- LIKE 'x%': texts that start with x
ORDER BY path;

-- How many categories sit at each depth? (1 root, 6 departments, then groups and the real
-- categories, which sit at depth 2, 3 or 4.)
WITH RECURSIVE walk AS (
    SELECT category, 0 AS depth FROM category_tree WHERE parent IS NULL
    UNION ALL
    SELECT c.category, w.depth + 1
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT depth, count(*) AS categories FROM walk GROUP BY depth ORDER BY depth;

-- 2. Products per department. The start is now the six departments; every row carries its
--    department down the tree, so each real category ends up knowing its department.
-- query: products_per_department
WITH RECURSIVE walk AS (
    SELECT category, category AS department
    FROM category_tree
    WHERE parent = 'all'
    UNION ALL
    SELECT c.category, w.department
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT w.department, count(*) AS products
FROM products AS p
JOIN category_translation AS t ON t.product_category_name = p.product_category_name
JOIN walk AS w ON w.category = t.product_category_name_english
GROUP BY w.department
ORDER BY products DESC;

-- 3. Walk up, from one real category to the root: each round finds the parent of the row
--    found last time. 'steps' counts how far up we are.
WITH RECURSIVE up AS (
    SELECT category, parent, 0 AS steps
    FROM category_tree
    WHERE category = 'small_appliances'
    UNION ALL
    SELECT c.category, c.parent, up.steps + 1
    FROM category_tree AS c
    JOIN up ON c.category = up.parent
)
SELECT steps, category, parent FROM up ORDER BY steps;

-- 4. A loop, on purpose, inside a transaction that we throw away at the end.
BEGIN;

-- Put 'kitchen' inside 'small_appliances', which itself sits inside 'kitchen' (through
-- 'appliances'): now walking up from small_appliances goes round and round.
UPDATE category_tree SET parent = 'small_appliances' WHERE category = 'kitchen';

-- With protection: CYCLE category SET is_cycle USING visited remembers, for every row, the
-- categories already visited on its way (in a hidden column "visited"). A row whose category
-- was already visited gets is_cycle = true, and the walk does not go on from it.
WITH RECURSIVE up AS (
    SELECT category, parent
    FROM category_tree
    WHERE category = 'small_appliances'
    UNION ALL
    SELECT c.category, c.parent
    FROM category_tree AS c
    JOIN up ON c.category = up.parent
) CYCLE category SET is_cycle USING visited
SELECT category, parent, is_cycle FROM up;

-- Without protection: the walk never ends. statement_timeout stops any query that runs longer
-- than 3 seconds; SET LOCAL: only until the end of this transaction. Expect:
-- ERROR:  canceling statement due to statement timeout
SET LOCAL statement_timeout = '3s';
WITH RECURSIVE up AS (
    SELECT category, parent, 0 AS steps
    FROM category_tree
    WHERE category = 'small_appliances'
    UNION ALL
    SELECT c.category, c.parent, up.steps + 1
    FROM category_tree AS c
    JOIN up ON c.category = up.parent
)
SELECT count(*) FROM up;

-- Throw the change away: the tree is as before.
ROLLBACK;
