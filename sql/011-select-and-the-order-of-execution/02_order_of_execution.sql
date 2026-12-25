-- 011 · SELECT and the order of execution: five errors on purpose, each with its fix.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -e < sql/011-select-and-the-order-of-execution/02_order_of_execution.sql
--
-- (psql: PostgreSQL's own tool for SQL; -e prints every query before its answer. When a query
-- fails, psql prints the ERROR and goes on with the next one.)
--
-- What this file does: it runs five queries that PostgreSQL refuses, and after each one the
-- query that works. Every error has the same cause: a part of the query uses something that
-- does not exist yet at the moment that part runs. The database runs the parts of a query
-- in this order (the "logical order of execution"), not in the order we type them:
--
--     1. FROM        take the rows of the table
--     2. WHERE       keep the rows that pass the test
--     3. GROUP BY    put the rows into groups
--     4. HAVING      keep the groups that pass the test
--     5. SELECT      compute the columns of the answer, and give them their names (AS)
--     6. DISTINCT    remove repeated rows of the answer
--     7. ORDER BY    sort the answer
--     8. LIMIT       keep the first rows
--
-- Words used below:
--   alias               a name given with AS, such as  price + freight_value AS total
--   aggregate function  a function that turns the rows of a group into one value:
--                       count(), sum(), avg(), min(), max()
-- Nothing is changed in the database: every query only reads.


-- Error 1: an alias in WHERE.
-- WHERE (step 2) runs before SELECT (step 5), so the name "total" does not exist yet.
SELECT order_id, price + freight_value AS total
FROM order_items
WHERE total > 6000;
-- Fix: write the expression itself in WHERE.
SELECT order_id, price + freight_value AS total
FROM order_items
WHERE price + freight_value > 6000;


-- Error 2: an aggregate function in WHERE.
-- WHERE (step 2) looks at one row at a time, before the groups exist (step 3): there is no
-- group yet whose rows count(*) could count.
SELECT customer_state, count(*) AS orders
FROM customers
WHERE count(*) > 10000
GROUP BY customer_state;
-- Fix: a test on a group belongs in HAVING (step 4).
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
HAVING count(*) > 10000;


-- Error 3: an alias in HAVING.
-- HAVING (step 4) also runs before SELECT (step 5). (Some other databases, such as MySQL,
-- allow this; PostgreSQL and the SQL standard do not.)
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
HAVING orders > 10000;
-- Fix: repeat the aggregate function. It is counted only once; repeating it costs nothing.
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
HAVING count(*) > 10000;


-- Error 4: a column that is neither grouped nor aggregated.
-- After GROUP BY customer_state (step 3) there is ONE row per state, but a state has many
-- cities: which one should the answer show? The database refuses to guess.
SELECT customer_state, customer_city, count(*) AS orders
FROM customers
GROUP BY customer_state;
-- Fix: group by both (one row per state AND city), or put the column into an aggregate
-- function, for example count(DISTINCT customer_city): how many different cities.
SELECT customer_state, count(DISTINCT customer_city) AS cities, count(*) AS orders
FROM customers
GROUP BY customer_state
ORDER BY orders DESC
LIMIT 3;


-- Error 5: DISTINCT, then ORDER BY a column that is no longer there.
-- DISTINCT (step 6) leaves one row per state; ORDER BY (step 7) cannot sort those rows by
-- city, because each of them stands for many cities.
SELECT DISTINCT customer_state
FROM customers
ORDER BY customer_city;
-- Fix: sort by something the answer has.
SELECT DISTINCT customer_state
FROM customers
ORDER BY customer_state
LIMIT 5;


-- And one that WORKS, for the same reason: an alias in ORDER BY.
-- ORDER BY (step 7) runs after SELECT (step 5), so the name "orders" exists.
SELECT customer_state, count(*) AS orders
FROM customers
GROUP BY customer_state
ORDER BY orders DESC
LIMIT 3;
