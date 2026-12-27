-- open_end.sql: what should valid_to hold for the current version? NULL against 9999-12-31.
--
-- How to run it, from the project folder (~/orbit), after the history:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/132-history-slowly-changing-dimensions/open_end.sql
--
-- It only creates a TEMPORARY copy of the history, which disappears when psql ends.
--
-- What this file does:
--   1. Copies the history, with NULL instead of 9999-12-31 as the open end.
--   2. Finds the version valid at the moment of every order, three ways: on the copy with the
--      usual condition, on the copy with COALESCE, and on the real history.
--   3. Shows the "current" filter both ways.
--
-- Words used below:
--   open end    the valid_to of the current version, "valid until further notice"
--   half-open   valid_from <= t AND t < valid_to: the start is included, the end is not
--   COALESCE(x, y)  x, or y when x is NULL

DROP TABLE IF EXISTS history_null_end;
CREATE TEMPORARY TABLE history_null_end AS
SELECT customer_unique_id, state, valid_from,
       CASE WHEN is_current THEN NULL ELSE valid_to END AS valid_to
FROM star.dim_customer_history
WHERE customer_key <> -1;

\echo '=== Orders that find their version (99,441 orders in the shop) ==='
-- `t < NULL` is neither true nor false but "unknown", and a join keeps only true pairs.
SELECT
    (SELECT count(*) FROM orders AS o
     JOIN customers AS c ON c.customer_id = o.customer_id
     JOIN history_null_end AS h ON h.customer_unique_id = c.customer_unique_id
      AND h.valid_from <= o.order_purchase_timestamp AND o.order_purchase_timestamp < h.valid_to)
        AS null_end_plain,
    (SELECT count(*) FROM orders AS o
     JOIN customers AS c ON c.customer_id = o.customer_id
     JOIN history_null_end AS h ON h.customer_unique_id = c.customer_unique_id
      AND h.valid_from <= o.order_purchase_timestamp
      AND o.order_purchase_timestamp < COALESCE(h.valid_to, '9999-12-31'))
        AS null_end_with_coalesce,
    (SELECT count(*) FROM orders AS o
     JOIN customers AS c ON c.customer_id = o.customer_id
     JOIN star.dim_customer_history AS h ON h.customer_unique_id = c.customer_unique_id
      AND h.valid_from <= o.order_purchase_timestamp AND o.order_purchase_timestamp < h.valid_to)
        AS end_9999;

\echo '=== The versions valid on 2018-01-01: the same question in both tables ==='
SELECT
    (SELECT count(*) FROM history_null_end
     WHERE valid_from <= '2018-01-01' AND '2018-01-01' < valid_to) AS null_end_plain,
    (SELECT count(*) FROM history_null_end
     WHERE valid_from <= '2018-01-01' AND ('2018-01-01' < valid_to OR valid_to IS NULL))
        AS null_end_with_or,
    (SELECT count(*) FROM star.dim_customer_history
     WHERE customer_key <> -1 AND valid_from <= '2018-01-01' AND '2018-01-01' < valid_to)
        AS end_9999;
