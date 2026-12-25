-- 1_three_valued_logic.sql: how NULL behaves in comparisons and filters.
--
-- How to run it, from the project folder (~/orbit), with the database container running:
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/013-null-the-value-that-is-not-there/1_three_valued_logic.sql
-- (docker exec -i: run psql inside the container and feed it this file; psql is PostgreSQL's
-- tool for typing SQL; -U orbit is the user, -d orbit the database.) It only reads: nothing
-- in the database changes.
--
-- What this file does:
--     1. It compares NULL with things, NULL included, and shows the answers.
--     2. It counts products in a category, and NOT in it, and finds that the two counts do
--        not add up to all the products: 610 products fall through both filters.
--     3. It finds those 610 with IS NULL, the only test that sees NULL.
--     4. It shows IS DISTINCT FROM, a comparison that treats NULL as a normal value.
--     5. It shows what IN and NOT IN do with a list that holds a NULL.
--
-- Words used below:
--     NULL          the mark for "no value here"; it means "unknown", so any comparison with
--                   it gives "unknown" too
--     three-valued  SQL's logic has three answers: true, false and unknown (shown as an empty
--     logic         cell, or as NULL)
--     WHERE         keeps only the rows for which the condition is TRUE; unknown is dropped
--     count(*)      the number of rows
--     FILTER        count(*) FILTER (WHERE ...) counts only the rows that pass the condition

-- psql shows NULL as an empty cell by default. Make it visible: print the word NULL instead.
\pset null 'NULL'

-- Step 1. Comparisons with NULL. Every one of the first four answers is NULL (unknown):
-- "is an unknown value equal to 1?" - we do not know. Not even NULL = NULL is true: two
-- unknown values are not known to be equal. Only IS NULL answers true or false.
SELECT NULL = 1        AS null_eq_1,
       NULL <> 1       AS null_ne_1,
       NULL = NULL     AS null_eq_null,
       NULL + 1        AS null_plus_1,       -- arithmetic with NULL gives NULL
       'shop' || NULL  AS text_and_null,     -- so does gluing texts together with ||
       NULL IS NULL    AS null_is_null;      -- true: the one test made for NULL

-- Step 2. The shop sells 32,951 products. Count the ones in the biggest category,
-- cama_mesa_banho ("bed, table and bath"), and the ones NOT in it. Every product is either in
-- it or not, so the two counts should add up to 32,951. They add up to 32,341.
SELECT count(*) FILTER (WHERE product_category_name =  'cama_mesa_banho') AS in_category,
       count(*) FILTER (WHERE product_category_name <> 'cama_mesa_banho') AS not_in_category,
       count(*)                                                           AS all_products
FROM products;

-- Step 3. The missing 610 are the products without a category. For them both conditions are
-- unknown, and WHERE (or FILTER) keeps only TRUE. = NULL finds nothing; IS NULL finds them.
SELECT count(*) FILTER (WHERE product_category_name = NULL)  AS with_eq_null,   -- always 0
       count(*) FILTER (WHERE product_category_name IS NULL) AS with_is_null    -- 610
FROM products;

-- The honest "not in that category" asks for the NULLs too:
SELECT count(*) AS not_in_category_or_unknown
FROM products
WHERE product_category_name <> 'cama_mesa_banho' OR product_category_name IS NULL;   -- 29,922

-- Step 4. IS DISTINCT FROM: "are these two different?", where NULL counts as a value like any
-- other. Two NULLs are not distinct; NULL and 1 are. It never answers unknown.
SELECT NULL IS DISTINCT FROM NULL AS null_vs_null,     -- false
       NULL IS DISTINCT FROM 1    AS null_vs_1,        -- true
       2    IS DISTINCT FROM 1    AS two_vs_1;         -- true
-- The same 29,922 products, in one condition:
SELECT count(*) AS not_distinct_way
FROM products
WHERE product_category_name IS DISTINCT FROM 'cama_mesa_banho';

-- Step 5. IN and NOT IN with a NULL in the list. x IN (a, b) means x = a OR x = b, and
-- x NOT IN (a, b) means x <> a AND x <> b. With a NULL in the list, one part is unknown:
--     1 IN (1, NULL)      = (1 = 1) OR (1 = NULL)       = true OR unknown   = true
--     3 IN (1, NULL)      = false OR unknown                                = unknown
--     3 NOT IN (1, 2)     = (3 <> 1) AND (3 <> 2)       = true AND true     = true
--     3 NOT IN (1, NULL)  = (3 <> 1) AND (3 <> NULL)    = true AND unknown  = unknown
-- So NOT IN with a NULL in its list is never true, for any value: it keeps no row at all.
SELECT 1 IN (1, NULL)      AS one_in,
       3 IN (1, NULL)      AS three_in,
       3 NOT IN (1, 2)     AS three_not_in,
       3 NOT IN (1, NULL)  AS three_not_in_with_null;
