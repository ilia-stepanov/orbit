-- 03_self_join_and_sets.sql: a table joined to itself, and the four set operations.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/012-joins-and-their-traps/03_self_join_and_sets.sql
--
-- The shop's tables are only read. Part 1 makes a small table of Orbit's staff as a
-- TEMPORARY table: it exists only until this psql session ends, which happens at the end
-- of the file. Nothing is left behind in the database, so there is nothing to undo.
--
-- What this file does:
--   1. A self-join: which people at Orbit earn more than their manager?
--   2. A self-join on the shop: people who placed more than one order.
--   3. UNION, UNION ALL, INTERSECT and EXCEPT on the cities of customers and sellers.
--   4. A look at the seller cities that no customer has: dirty join keys.
--
-- Words used below:
--   self-join     a join of a table with itself; the two copies get two different aliases
--                 (short names), so that the query can say which copy it means
--   alias         a short second name for a table inside one query: "staff e" and "staff m"
--   set operation a way to combine the RESULTS of two queries one under the other (not side
--                 by side, as a join does). Both queries must give the same number of
--                 columns, of matching types.
--   UNION / UNION ALL   both results together; UNION removes repeated rows, UNION ALL keeps all
--   INTERSECT     only the rows that are in both results
--   EXCEPT        the rows of the first result that are not in the second

\echo '=== 1. Self-join: who earns more than their manager? ==='
-- A made-up table of Orbit's staff (the people of docs/orbit-people.md). manager_id is the
-- id of the person's manager in the SAME table; Noor, the chief executive, has none (NULL).
-- Salaries are made up, in thousands of euros per year.
CREATE TEMPORARY TABLE staff (
    id         integer PRIMARY KEY,
    name       text    NOT NULL,
    job        text    NOT NULL,
    manager_id integer REFERENCES staff (id),   -- a foreign key into its own table
    salary     integer NOT NULL
);
INSERT INTO staff VALUES
    (1,  'Noor',  'Chief executive',                   NULL, 300),
    (2,  'Maya',  'Head of data',                      1,    180),
    (3,  'Leo',   'Head of customer support',          1,    150),
    (4,  'Priya', 'Head of the shop',                  1,    170),
    (5,  'Tomás', 'Head of rides',                     1,    165),
    (6,  'Kenji', 'Head of the machine learning platform', 1, 175),
    (7,  'Ravi',  'Head of ads',                       1,    160),
    (8,  'Ada',   'Security and privacy',              1,    165),
    (9,  'Sam',   'Finance',                           1,    160),
    (10, 'Ines',  'Product manager of the assistant',  3,    155),
    (11, 'Olu',   'Engineer on call',                  6,    185);

-- e is the copy of staff read as "the employee", m the copy read as "the manager".
-- The ON condition pairs each employee with the row of their manager.
SELECT e.name AS employee, e.salary, m.name AS manager, m.salary AS manager_salary
FROM staff e
JOIN staff m ON m.id = e.manager_id
WHERE e.salary > m.salary
ORDER BY e.name;

-- With LEFT JOIN, Noor stays in the list, with NULL as her manager.
SELECT e.name AS employee, m.name AS manager
FROM staff e
LEFT JOIN staff m ON m.id = e.manager_id
ORDER BY e.id;

\echo '=== 2. Self-join on the shop: people with more than one order ==='
-- Every order has its own customer_id, but the same person keeps the same
-- customer_unique_id. Pair every customer row with every OTHER row of the same person.
-- "c1.customer_id < c2.customer_id" keeps each pair once, and never pairs a row with itself.
SELECT count(*) AS pairs_of_orders_by_one_person
FROM customers c1
JOIN customers c2
  ON c2.customer_unique_id = c1.customer_unique_id
 AND c1.customer_id < c2.customer_id;

-- Without that condition: every row also meets itself, and every pair comes twice
-- (A with B and B with A). 99,441 + 2 x 3,939 = 107,319 rows.
SELECT count(*) AS rows_without_the_condition
FROM customers c1
JOIN customers c2 ON c2.customer_unique_id = c1.customer_unique_id;

\echo '=== 3. Set operations on cities ==='
-- UNION ALL: every customer city and every seller city, repeats included:
-- 99,441 + 3,095 = 102,536 rows.
SELECT count(*) AS union_all_rows
FROM (SELECT customer_city FROM customers
      UNION ALL
      SELECT seller_city FROM sellers) AS u;

-- UNION: the same, but every city only once. To do that the database must find the
-- repeats (by sorting or by a hash table), which costs time.
SELECT count(*) AS union_rows
FROM (SELECT customer_city FROM customers
      UNION
      SELECT seller_city FROM sellers) AS u;

-- INTERSECT: cities that have customers AND sellers.
SELECT count(*) AS intersect_rows
FROM (SELECT customer_city FROM customers
      INTERSECT
      SELECT seller_city FROM sellers) AS u;

-- EXCEPT: cities with customers but no seller, and the other way round.
-- The order matters: A EXCEPT B is not B EXCEPT A.
SELECT count(*) AS customer_cities_without_sellers
FROM (SELECT customer_city FROM customers
      EXCEPT
      SELECT seller_city FROM sellers) AS u;

SELECT count(*) AS seller_cities_without_customers
FROM (SELECT seller_city FROM sellers
      EXCEPT
      SELECT customer_city FROM customers) AS u;

\echo '=== 4. The seller cities that no customer has: look at them ==='
-- Many are not new cities but the same cities, typed differently by the sellers. A join on
-- city would silently miss them: a join key must be written exactly the same on both sides.
(SELECT seller_city FROM sellers
 EXCEPT
 SELECT customer_city FROM customers)
ORDER BY seller_city
LIMIT 12;
