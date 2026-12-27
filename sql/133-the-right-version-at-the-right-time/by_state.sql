-- by_state.sql: revenue per customer state, at the time of the order and by today's address.
--
-- How to run it, from the project folder (~/orbit), after build, keys, scd and as_of:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit < sql/133-the-right-version-at-the-right-time/by_state.sql
--
-- It only reads: nothing in the database changes.
--
-- What this file does:
--   1. The report two ways, from the star alone (no shop tables):
--      at the time of the order: fact_order_items.customer_version_key -> dim_customer_history
--      by today's address:       fact_order_items.customer_key -> dim_customer (type 1)
--      and the states where the two differ.
--   2. The same "today" answer through the history's current versions: the durable key joined
--      to the version with is_current. Both keys on one fact row give both views (type 7).
--   3. The three orders of d44ccec1... with both views side by side.
--
-- Words used below:
--   version key   customer_version_key: one number per version (one address of one person)
--   durable key   customer_key: one number per person, the same in all their versions
--   type 7        a fact table that carries both keys, so a report can choose "as it was"
--                 (through the version key) or "as it is" (through the durable key)

\echo '--- 1. revenue per state: at the time of the order, today, and the difference'
WITH at_the_time AS (
    SELECT h.state, sum(f.price) AS revenue
    FROM star.fact_order_items AS f
    JOIN star.dim_customer_history AS h ON h.customer_version_key = f.customer_version_key
    GROUP BY 1
),
today AS (
    SELECT d.state, sum(f.price) AS revenue
    FROM star.fact_order_items AS f
    JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
    GROUP BY 1
)
SELECT t.state, t.revenue AS at_the_time, n.revenue AS today, n.revenue - t.revenue AS difference
FROM at_the_time AS t
JOIN today AS n ON n.state = t.state
WHERE n.revenue <> t.revenue
ORDER BY abs(n.revenue - t.revenue) DESC;

\echo '--- 1b. how many states differ, how much money sits in another state today, the totals'
WITH at_the_time AS (
    SELECT h.state, sum(f.price) AS revenue
    FROM star.fact_order_items AS f
    JOIN star.dim_customer_history AS h ON h.customer_version_key = f.customer_version_key
    GROUP BY 1
),
today AS (
    SELECT d.state, sum(f.price) AS revenue
    FROM star.fact_order_items AS f
    JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
    GROUP BY 1
)
SELECT count(*) FILTER (WHERE n.revenue <> t.revenue) AS states_that_differ,
       sum(greatest(n.revenue - t.revenue, 0)) AS money_moved,
       sum(t.revenue) AS total_at_the_time,
       sum(n.revenue) AS total_today
FROM at_the_time AS t
JOIN today AS n ON n.state = t.state;

\echo '--- 2. "today" through the current versions of the history: differences from dim_customer'
SELECT count(*) AS items_with_another_state
FROM star.fact_order_items AS f
JOIN star.dim_customer_history AS cur ON cur.customer_key = f.customer_key AND cur.is_current
JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
WHERE cur.state <> d.state;

\echo '--- 3. person d44ccec1...: each order, the state at the time and the state today'
SELECT o.order_purchase_timestamp AS placed, f.price, f.customer_key, f.customer_version_key,
       h.city AS city_at_the_time, h.state AS state_at_the_time, d.state AS state_today
FROM star.fact_order_items AS f
JOIN orders AS o ON o.order_id = f.order_id
JOIN star.dim_customer_history AS h ON h.customer_version_key = f.customer_version_key
JOIN star.dim_customer AS d ON d.customer_key = f.customer_key
WHERE d.customer_unique_id = 'd44ccec15f5f86d14d6a2cfa67da1975'
ORDER BY placed;
