-- practice_4_share_of_total.sql: what share of the whole, and of its group, each part makes.
--
-- How to run it, from the project folder (~/orbit), with the database running:
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit \
--         < sql/039-window-functions-running-totals/practice_4_share_of_total.sql
--
-- It only reads: nothing in the database changes. It takes about two seconds.
--
-- What this file does:
--   1. Each state's share of all revenue, and the running share of the biggest states
--      together (a cumulative share), in ONE query: GROUP BY makes one row per state, and
--      window functions over those rows add the totals.
--   2. How many of the 27 states make 80% of the revenue.
--   3. A share inside a group: what share of each month's revenue the category
--      health_beauty made (PARTITION BY the month).
--   4. The trap of filtering first: WHERE runs before window functions, so a filter changes
--      the "total" that a share is divided by.
--
-- Words used below:
--   share of total     a part divided by the whole: 5,202,955.05 / 13,591,643.70 = 38.28%
--   cumulative share   the running total of the shares, biggest first: "the top 3 states
--                      together make 63.37%"
--   sum(sum(price)) OVER ()   the inner sum() belongs to GROUP BY (one value per state); the
--                      outer sum() OVER () is a window function that adds up those values over
--                      all the grouped rows, and puts the result on every row
--   customer_state     the two-letter code of the customer's state: SP is Sao Paulo, RJ Rio de
--                      Janeiro, MG Minas Gerais
--   COALESCE(a, b, c)  the first of its values that is not NULL ('NULL: the value that is
--                      not there')

\echo '=== 1. Each state''s share of all revenue, and the running share, biggest first ==='
WITH shares AS (
    SELECT c.customer_state AS state,
           sum(i.price) AS revenue,
           -- The share: this state's revenue over the sum of all states' revenue.
           round(100 * sum(i.price) / sum(sum(i.price)) OVER (), 2) AS percent,
           -- The running share: add up the states from the biggest down. ROWS, so that two
           -- states with the same revenue would still be added one at a time.
           round(100 * sum(sum(i.price)) OVER (ORDER BY sum(i.price) DESC
                                               ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                 / sum(sum(i.price)) OVER (), 2) AS cumulative_percent
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_state
)
SELECT * FROM shares ORDER BY revenue DESC LIMIT 6;

\echo '=== 2. How many states make 80% of the revenue? ==='
WITH state_revenue AS (
    SELECT c.customer_state AS state, sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_state
),
running AS (
    SELECT state,
           100 * sum(revenue) OVER (ORDER BY revenue DESC
                                    ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
               / sum(revenue) OVER () AS cumulative_percent,
           -- The running share BEFORE this state was added: if it is still under 80, this
           -- state is needed to reach 80.
           100 * coalesce(sum(revenue) OVER (ORDER BY revenue DESC
                                             ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING), 0)
               / sum(revenue) OVER () AS before_this_state
    FROM state_revenue
)
SELECT count(*) FILTER (WHERE before_this_state < 80) AS states_needed_for_80_percent,
       count(*)                                       AS states
FROM running;

\echo '=== 3. The share of health_beauty in each month of 2018 ==='
WITH monthly AS (
    -- One row per (month, category). COALESCE gives the products without an English name
    -- a name, so that none of them is lost.
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           coalesce(t.product_category_name_english, p.product_category_name, 'unknown')
               AS category,
           sum(i.price) AS revenue
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN products AS p ON p.product_id = i.product_id
    LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    GROUP BY 1, 2
),
shares AS (
    SELECT month,
           category,
           revenue,
           -- PARTITION BY month: the denominator is the total of THIS month only.
           round(100 * revenue / sum(revenue) OVER (PARTITION BY month), 2) AS percent_of_month
    FROM monthly
)
-- Choose the category and the months only now, after the shares were computed on all rows.
SELECT month, revenue, percent_of_month
FROM shares
WHERE category = 'health_beauty' AND month >= '2018-01-01'
ORDER BY month;

\echo '=== 4. The trap of filtering first: Sao Paulo''s share, before and after a WHERE ==='
-- Right: compute the shares over all 27 states, then pick SP.
WITH shares AS (
    SELECT c.customer_state AS state,
           round(100 * sum(i.price) / sum(sum(i.price)) OVER (), 2) AS percent
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    GROUP BY c.customer_state
)
SELECT 'shares of all states, then pick SP' AS way, percent FROM shares WHERE state = 'SP'
UNION ALL
-- Wrong: WHERE keeps only SP and RJ BEFORE the window adds up the total, so the "total" is
-- SP + RJ, and SP's share jumps.
SELECT 'WHERE SP or RJ first, then the share',
       percent
FROM (
    SELECT c.customer_state AS state,
           round(100 * sum(i.price) / sum(sum(i.price)) OVER (), 2) AS percent
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    JOIN customers AS c ON c.customer_id = o.customer_id
    WHERE c.customer_state IN ('SP', 'RJ')
    GROUP BY c.customer_state
) AS filtered_first
WHERE state = 'SP';
