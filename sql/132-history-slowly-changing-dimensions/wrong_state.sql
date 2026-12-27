-- wrong_state.sql: revenue per customer state, three ways. Type 1 moves money between states.
--
-- How to run it, from the project folder (~/orbit), after the build, the keys and the history:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/wrong_state.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. truth: each item counted in the state written on its own order (the shop's tables:
--      Olist wrote the address on every order).
--   2. type 1: each item counted in the state of the person's row in star.dim_customer, the
--      address of their LATEST order, the only one that dimension keeps.
--   3. type 2: each item counted in the state of the version of the person that was valid at
--      the moment of the purchase, from star.dim_customer_history. (This join by moment is a
--      preview only: the next page, 'The right version at the right time', teaches it and
--      gives the fact table the version's key.)
--   4. Compares: the states where type 1 differs from the truth, and how much money moves.
--
-- Words used below:
--   type 1     overwrite the old value: one row per person, the newest address
--   type 2     a new row (version) per change, each with valid_from (included) and valid_to
--              (excluded)
--   half-open  valid_from <= t AND t < valid_to: the moment of a change belongs to the new
--              version only, so every moment finds exactly one version

DROP TABLE IF EXISTS by_state;
CREATE TEMPORARY TABLE by_state AS
WITH truth AS (
    SELECT c.customer_state AS state, sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY 1
),
type_1 AS (
    SELECT d.state, sum(f.price) AS revenue
    FROM star.fact_order_items AS f
    JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
    GROUP BY 1
),
type_2 AS (
    SELECT h.state, sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    JOIN star.dim_customer_history AS h
      ON h.customer_unique_id = c.customer_unique_id
     AND h.valid_from <= o.order_purchase_timestamp
     AND o.order_purchase_timestamp < h.valid_to
    GROUP BY 1
)
SELECT t.state,
       t.revenue AS truth,
       COALESCE(a.revenue, 0) AS type_1,
       COALESCE(b.revenue, 0) AS type_2
FROM truth AS t
LEFT JOIN type_1 AS a ON a.state = t.state
LEFT JOIN type_2 AS b ON b.state = t.state;

\echo '=== The states where type 1 disagrees with the truth ==='
SELECT state, truth, type_1, type_1 - truth AS type_1_error, type_2 - truth AS type_2_error
FROM by_state
WHERE type_1 <> truth OR type_2 <> truth
ORDER BY abs(type_1 - truth) DESC;

\echo '=== Totals: how many states disagree, and how much money moves ==='
-- Money that moves: every moved real is counted once where it leaves and once where it
-- arrives, so the sum of the absolute errors is divided by 2.
SELECT count(*) FILTER (WHERE type_1 <> truth) AS states_wrong_type_1,
       round(sum(abs(type_1 - truth)) / 2, 2) AS moved_type_1,
       count(*) FILTER (WHERE type_2 <> truth) AS states_wrong_type_2,
       round(sum(abs(type_2 - truth)) / 2, 2) AS moved_type_2,
       sum(truth) AS total_truth, sum(type_1) AS total_type_1, sum(type_2) AS total_type_2
FROM by_state;

\echo '=== Person d44ccec1...: where each of their orders counts ==='
SELECT o.order_purchase_timestamp, c.customer_state AS truth,
       d.state AS type_1, h.state AS type_2
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
JOIN star.dim_customer AS d ON d.customer_unique_id = c.customer_unique_id
JOIN star.dim_customer_history AS h
  ON h.customer_unique_id = c.customer_unique_id
 AND h.valid_from <= o.order_purchase_timestamp AND o.order_purchase_timestamp < h.valid_to
WHERE c.customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975'
ORDER BY 1;
