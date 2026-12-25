-- shop_views.sql: saved queries that everyone at Orbit can reuse.
--
-- How to run it, from the project folder (~/orbit), AFTER category_tree.sql:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/017-ctes-subqueries-and-views/shop_views.sql
--
--     -i                  pass the file from this computer into psql inside the container
--     -v ON_ERROR_STOP=1  stop at the first error instead of going on
--     -1                  run the whole file as ONE transaction: all of it, or nothing
--
-- What this file does:
--   1. It creates the function category_path(name): the path of a category from the top of
--      the tree, such as 'all > home > kitchen > appliances > small_appliances'.
--   2. It creates the view product_departments: one row for every product, with its English
--      category, its made-up department, how deep the category sits, and its path.
--   3. It creates the materialized view department_sales: items, orders and revenue for each
--      department, computed once and stored, plus a unique index that allows refreshing it
--      while others read it.
--   4. It creates the procedure refresh_shop_summaries(), which recomputes department_sales.
--
-- Words used below:
--   CTE                a named step of a query, written WITH name AS (...) before the main query
--   recursive CTE      a CTE that reads its own rows: it starts from some rows and repeats a step
--                      until the step finds nothing new. Here it walks the category tree.
--   view               a saved query with a name. It stores no rows: every time someone reads it,
--                      the database runs the saved query again, on the current data.
--   materialized view  a saved query whose RESULT is stored, like a table. It is fast to read
--                      but shows the data of its last REFRESH, not of now.
--   function           a named piece of code that takes values and returns a value; it can be
--                      used inside any SELECT, like count() or lower()
--   procedure          a named piece of code that does work and returns nothing; it is started
--                      with CALL, on its own, not inside a SELECT
--   CREATE OR REPLACE  create it, or replace the old version if one exists (so the file can be
--                      run again)
--   NULL               the database's mark for "no value here"
--
-- Everything here reads the shop's tables. Reloading the shop with
-- `uv run python -m orbit.data.shop_db` deletes the views (DROP TABLE ... CASCADE): run this
-- file again afterwards. To delete everything this file made:
--     DROP PROCEDURE refresh_shop_summaries; DROP MATERIALIZED VIEW department_sales;
--     DROP VIEW product_departments; DROP FUNCTION category_path;

-- Step 1: the function. It walks UP the tree, from the category to the root, one parent at a
-- time, and glues the names together from the top down.
--   LANGUAGE sql  the body is plain SQL (PostgreSQL also accepts other languages, such as
--                 PL/pgSQL, which adds IF and loops)
--   STABLE        the function only reads the database and changes nothing, so the database
--                 may call it fewer times inside one query
CREATE OR REPLACE FUNCTION category_path(name text) RETURNS text
LANGUAGE sql STABLE
AS $$
    WITH RECURSIVE up AS (
        -- the starting row: the category itself, 0 steps from where we started
        SELECT category, parent, 0 AS steps
        FROM category_tree
        WHERE category = name
        UNION ALL
        -- the repeated step: the parent of the row found last time, one step further up
        SELECT c.category, c.parent, up.steps + 1
        FROM category_tree AS c
        JOIN up ON c.category = up.parent
    )
    -- the root has the most steps, so sort by steps from most to fewest to read top-down
    SELECT string_agg(category, ' > ' ORDER BY steps DESC) FROM up
$$;

-- Step 2: the view. DROP first, because CREATE OR REPLACE VIEW cannot change the columns of an
-- existing view. CASCADE: the materialized view below reads this view, so it goes too (and is
-- made again in step 3).
DROP VIEW IF EXISTS product_departments CASCADE;
CREATE VIEW product_departments AS
WITH RECURSIVE walk AS (
    -- the starting rows: the six departments, the categories directly under the root 'all'.
    -- Each one is its own department, at depth 1.
    SELECT category, category AS department, 1 AS depth, 'all > ' || category AS path
    FROM category_tree
    WHERE parent = 'all'
    UNION ALL
    -- the repeated step: the children of the rows found last time. A child keeps its parent's
    -- department, sits one level deeper, and adds its name to the path (|| glues texts).
    SELECT c.category, w.department, w.depth + 1, w.path || ' > ' || c.category
    FROM category_tree AS c
    JOIN walk AS w ON c.parent = w.category
)
SELECT
    p.product_id,
    p.product_category_name AS category_pt,         -- the Portuguese name, as in products
    t.product_category_name_english AS category,    -- the English name, a leaf of the tree
    -- 623 products have no category (610) or one without an English name (13). LEFT JOIN keeps
    -- them, with NULL in the columns of the tree; COALESCE(x, 'unknown') turns that NULL into
    -- 'unknown', so that no product disappears from the view.
    coalesce(w.department, 'unknown') AS department,
    w.depth,
    w.path
FROM products AS p
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
LEFT JOIN walk AS w ON w.category = t.product_category_name_english;

-- Step 3: the materialized view. The query runs once now, and its rows are stored. Reading
-- department_sales later reads these 7 stored rows instead of joining 112,650 items again.
-- One item row = one item sold, so counting rows counts items and summing price sums revenue.
CREATE MATERIALIZED VIEW department_sales AS
SELECT
    d.department,
    count(*) AS items_sold,
    count(DISTINCT i.order_id) AS orders,
    sum(i.price) AS revenue,
    round(avg(i.price), 2) AS avg_item_price
FROM order_items AS i
JOIN product_departments AS d ON d.product_id = i.product_id
GROUP BY d.department;

-- A unique index on department (each department appears once). REFRESH MATERIALIZED VIEW
-- CONCURRENTLY needs one: with it, the database can compare the old rows with the new ones and
-- swap only the differences, so people can keep reading during the refresh.
CREATE UNIQUE INDEX department_sales_department ON department_sales (department);

-- Step 4: the procedure. One name that anyone (or a scheduler, later in the course) can CALL
-- to bring the stored numbers up to date. LANGUAGE plpgsql: PostgreSQL's own language for
-- procedures, with BEGIN ... END around the steps.
CREATE OR REPLACE PROCEDURE refresh_shop_summaries()
LANGUAGE plpgsql
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY department_sales;
END
$$;
