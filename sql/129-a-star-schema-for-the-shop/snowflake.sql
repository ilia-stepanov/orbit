-- snowflake.sql: the product dimension "snowflaked" (split into a chain of tables), and the same
-- question asked of the snowflake and of the flat, star-shaped version.
--
-- How to run it, from the project folder (~/orbit), after `uv run python -m orbit.star.build`
-- and after the made-up category tree of 'CTEs, subqueries and views' is in the database:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/017-ctes-subqueries-and-views/category_tree.sql
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/129-a-star-schema-for-the-shop/snowflake.sql
--
-- Nothing stays in the database: the three tables below are TEMPORARY (only this connection
-- sees them, and PostgreSQL deletes them when the connection closes).
--
-- What this file does:
--   1. Builds the snowflake: products point to a table of categories, and the categories point
--      into category_tree, the made-up tree of 'CTEs, subqueries and views' (71 real
--      categories under 19 made-up groups under 6 made-up departments). To reach a product's
--      department, a query walks from the product to its category, then up the tree.
--   2. Builds the star's way: ONE flat product table, in which every product row carries its
--      category and its department as plain columns, worked out once when the table is built.
--   3. Asks "revenue per department" of both. Same rows; compare.py times them.
--
-- Words used below:
--   snowflake schema   a star schema whose dimensions are normalized: split into several
--                      tables linked by keys (product -> category -> group -> department), so
--                      the drawing branches out like a snowflake
--   flatten            copy the columns of the outer tables into the dimension itself, so one
--                      join reaches them (this is what a star does)
--   recursive CTE      a named step that calls itself, to walk a tree of unknown depth
--                      ('CTEs, subqueries and views')
--   department         the made-up top level under 'all': home, tech, style, leisure, family,
--                      business

-- setup: start
-- 1. The snowflake. sf_product keeps only the product and the key of its category;
-- sf_category keeps the category's names. The tree itself is the table category_tree.
DROP TABLE IF EXISTS sf_product, sf_category, flat_product;
CREATE TEMPORARY TABLE sf_category AS
SELECT product_category_name AS category_portuguese,
       product_category_name_english AS category_english
FROM category_translation;
CREATE TEMPORARY TABLE sf_product AS
SELECT product_id, product_category_name AS category_portuguese
FROM products;
ALTER TABLE sf_category ADD PRIMARY KEY (category_portuguese);
ALTER TABLE sf_product ADD PRIMARY KEY (product_id);

-- 2. The star's way: the flat product table. The walk down the tree runs ONCE, here, and every
-- product gets its department as a column. A category that is not in the tree (the 2 without
-- an English name) and the 610 products without a category get 'unknown'.
CREATE TEMPORARY TABLE flat_product AS
WITH RECURSIVE walk AS (
    SELECT category, category AS department FROM category_tree WHERE parent = 'all'
    UNION ALL
    SELECT c.category, w.department
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT p.product_id, p.category, COALESCE(w.department, 'unknown') AS department
FROM star.dim_product AS p
LEFT JOIN walk AS w ON w.category = p.category;
ALTER TABLE flat_product ADD PRIMARY KEY (product_id);
ANALYZE sf_category, sf_product, flat_product;
-- setup: end

\echo '=== Revenue per department: the snowflake (walk up the chain at query time) ==='
-- query: q5_snowflake
WITH RECURSIVE walk AS (
    SELECT category, category AS department FROM category_tree WHERE parent = 'all'
    UNION ALL
    SELECT c.category, w.department
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT COALESCE(w.department, 'unknown') AS department,
       sum(f.price) AS revenue,
       count(*) AS items
FROM star.fact_order_items AS f
JOIN sf_product AS p ON p.product_id = f.product_id
LEFT JOIN sf_category AS c ON c.category_portuguese = p.category_portuguese
LEFT JOIN walk AS w ON w.category = c.category_english
GROUP BY 1
ORDER BY 2 DESC, 1;

\echo '=== Revenue per department: the flat dimension (one join) ==='
-- query: q5_star
SELECT p.department,
       sum(f.price) AS revenue,
       count(*) AS items
FROM star.fact_order_items AS f
JOIN flat_product AS p ON p.product_id = f.product_id
GROUP BY 1
ORDER BY 2 DESC, 1;

\echo '=== What the flat table repeats: the department name on every product row ==='
SELECT department, count(*) AS product_rows
FROM flat_product
GROUP BY 1
ORDER BY 2 DESC;
