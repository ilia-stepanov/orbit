-- hierarchy.sql: the made-up category tree in three shapes, and one question asked of each.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.star.bridges`:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/135-many-to-many-and-hierarchies/hierarchy.sql
--
-- It only reads. The tree is MADE UP ('CTEs, subqueries and views'): only its 71 leaves are
-- real Olist categories; the departments and groups above them are invented.
--
-- Words used below:
--   parent-child table  category_tree: one row per category with the name of its parent
--   recursive CTE       WITH RECURSIVE: a start, then a step repeated on the rows found last,
--                       until a round finds nothing new
--   closure table       star.category_closure: every (ancestor, descendant, depth) pair
--   flattened levels    star.category_levels: department, group and subgroup in fixed columns

\echo '1. The three shapes of one category, small_appliances'
SELECT category, parent FROM category_tree WHERE category = 'small_appliances';
SELECT * FROM star.category_levels WHERE category = 'small_appliances';
SELECT * FROM star.category_closure WHERE descendant = 'small_appliances' ORDER BY depth DESC;

\echo '2. Revenue of everything under home, way 1: flattened levels (one filter)'
SELECT sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_levels AS l ON l.category = p.category
WHERE l.department = 'home';

\echo '   way 2: parent-child table, walked down with a recursive CTE'
WITH RECURSIVE below AS (
    SELECT category FROM category_tree WHERE category = 'home'          -- start
    UNION
    SELECT c.category FROM category_tree AS c JOIN below AS b ON c.parent = b.category  -- step
)
SELECT sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
WHERE p.category IN (SELECT category FROM below);

\echo '   way 3: closure table (one join, no walk)'
SELECT sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_closure AS c ON c.descendant = p.category
WHERE c.ancestor = 'home';

\echo '3. Under kitchen: the closure needs no change; the flattened table needs the right COLUMN'
SELECT 'closure, ancestor = kitchen' AS how, sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_closure AS c ON c.descendant = p.category
WHERE c.ancestor = 'kitchen'
UNION ALL
SELECT 'levels, category_group = kitchen', sum(f.price)
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_levels AS l ON l.category = p.category
WHERE l.category_group = 'kitchen'
UNION ALL
SELECT 'levels, category_subgroup = kitchen (WRONG column)', sum(f.price)
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_levels AS l ON l.category = p.category
WHERE l.category_subgroup = 'kitchen';

\echo '4. Revenue per department from the flattened levels (adds up to the shop''s revenue)'
SELECT l.department, count(*) AS items, sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_levels AS l ON l.category = p.category
GROUP BY ROLLUP (1)
ORDER BY 3 DESC;

\echo '5. Revenue under every node of the tree at once, with the closure table (top 12)'
SELECT c.ancestor, max(c.depth) = 0 AS is_leaf,          -- nothing below it: a leaf
       sum(f.price) AS revenue
FROM star.fact_order_items AS f
JOIN star.dim_product AS p ON p.product_key = f.product_key
JOIN star.category_closure AS c ON c.descendant = p.category
GROUP BY c.ancestor
ORDER BY 3 DESC
LIMIT 12;

\echo '6. How ragged is the tree? Categories of dim_product by depth below the root'
SELECT depth, count(*) AS categories FROM star.category_levels GROUP BY depth ORDER BY depth;
