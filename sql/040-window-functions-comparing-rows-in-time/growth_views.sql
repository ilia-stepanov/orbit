-- growth_views.sql: two saved queries about growth that everyone at Orbit can reuse.
--
-- How to run it, from the project folder (~/orbit):
--
--     docker exec -i orbit-postgres psql -U orbit -d orbit -v ON_ERROR_STOP=1 -1 \
--         < sql/040-window-functions-comparing-rows-in-time/growth_views.sql
--
--     -i                  pass the file from this computer into psql inside the container
--     -v ON_ERROR_STOP=1  stop at the first error instead of going on
--     -1                  run the whole file as ONE transaction: all of it, or nothing
--
-- What this file does:
--   1. It creates the view monthly_growth: one row per month with sales, with its orders,
--      revenue, how many days had sales, whether the month is complete, and its growth
--      against the month before (month over month) and against the same month a year before
--      (year over year), each with a flag that says whether the comparison is fair.
--   2. It creates the view second_orders: one row per person who ordered at least twice, with
--      their first and second order and the wait between them.
--
-- Words used below:
--   view                a saved query with a name; it stores no rows, and every read runs the
--                       query again on the current data ('CTEs, subqueries and views')
--   revenue             the sum of the item prices (order_items.price) of the orders placed in
--                       the month, without delivery costs; all order statuses count
--   LAG(x)              the value of x in the row before, in the order of OVER (...)
--   complete month      a month in which every day had at least one sale. Months at the edges
--                       of the data are cut, and their growth numbers mean nothing.
--   growth (percent)    100 * (new - old) / old
--   customer_unique_id  the person. customer_id is new for every order in the Olist data, so
--                       "the second order of a customer_id" does not exist.
--
-- Reloading the shop with `uv run python -m orbit.data.shop_db` deletes these views
-- (DROP TABLE ... CASCADE): run this file again afterwards. To delete them:
--     DROP VIEW monthly_growth, second_orders;

DROP VIEW IF EXISTS monthly_growth;
DROP VIEW IF EXISTS second_orders;

-- 1. monthly_growth
CREATE VIEW monthly_growth AS
WITH monthly AS (
    SELECT date_trunc('month', o.order_purchase_timestamp)::date AS month,
           count(DISTINCT o.order_id)                            AS orders,
           sum(i.price)                                          AS revenue,
           count(DISTINCT o.order_purchase_timestamp::date)      AS days_with_sales
    FROM orders AS o
    JOIN order_items AS i ON i.order_id = o.order_id
    GROUP BY 1
),
flagged AS (
    -- Every day of the month had a sale? The length of a month is the day number of its last
    -- day: (first day + 1 month - 1 day).
    SELECT m.*,
           m.days_with_sales = extract(day FROM m.month + interval '1 month' - interval '1 day')
               AS is_complete
    FROM monthly AS m
),
with_before AS (
    -- The row before counts only if it really is the month before: a month with no sale has
    -- no row, and LAG would jump over it (November 2016 has none).
    SELECT f.*,
           lag(f.month) OVER w = f.month - interval '1 month' AS before_is_previous_month,
           lag(f.revenue) OVER w                             AS revenue_row_before,
           lag(f.is_complete) OVER w                         AS complete_row_before
    FROM flagged AS f
    WINDOW w AS (ORDER BY f.month)
)
SELECT b.month,
       b.orders,
       b.revenue,
       b.days_with_sales,
       b.is_complete,
       CASE WHEN b.before_is_previous_month THEN b.revenue_row_before END
           AS previous_month_revenue,
       CASE WHEN b.before_is_previous_month
            THEN round(100 * (b.revenue - b.revenue_row_before)
                           / NULLIF(b.revenue_row_before, 0), 1)
       END AS mom_growth_pct,
       -- Fair: both months are complete, so the percent compares like with like.
       coalesce(b.before_is_previous_month AND b.is_complete AND b.complete_row_before, false)
           AS mom_is_fair,
       y.revenue                                                      AS year_ago_revenue,
       round(100 * (b.revenue - y.revenue) / NULLIF(y.revenue, 0), 1) AS yoy_growth_pct,
       coalesce(b.is_complete AND y.is_complete, false)               AS yoy_is_fair
FROM with_before AS b
-- The same month a year before, found by the calendar, not by counting 12 rows back.
LEFT JOIN flagged AS y ON y.month = b.month - interval '1 year';

COMMENT ON VIEW monthly_growth IS
    'Revenue (item prices) per month of purchase, with growth against the month before and '
    'the same month a year before. Trust a growth percent only where mom_is_fair or '
    'yoy_is_fair is true: both months complete (every day had a sale).';

-- 2. second_orders
CREATE VIEW second_orders AS
WITH person_orders AS (
    SELECT c.customer_unique_id                      AS person,
           o.order_id,
           o.order_purchase_timestamp                AS ordered_at,
           row_number() OVER w                       AS n,
           lag(o.order_id) OVER w                    AS previous_order_id,
           lag(o.order_purchase_timestamp) OVER w    AS previous_at
    FROM orders AS o
    JOIN customers AS c ON c.customer_id = o.customer_id
    -- order_id breaks ties between two orders of one person placed in the same second
    WINDOW w AS (PARTITION BY c.customer_unique_id
                 ORDER BY o.order_purchase_timestamp, o.order_id)
)
SELECT person,
       previous_order_id                                 AS first_order_id,
       previous_at                                       AS first_order_at,
       order_id                                          AS second_order_id,
       ordered_at                                        AS second_order_at,
       ordered_at - previous_at                          AS waited,
       round(extract(epoch FROM ordered_at - previous_at) / 86400, 2) AS waited_days
FROM person_orders
WHERE n = 2;

COMMENT ON VIEW second_orders IS
    'One row per person (customer_unique_id) with at least two orders: the first and the '
    'second order and the wait between them. 276 second orders came in the same second as '
    'the first one.';
