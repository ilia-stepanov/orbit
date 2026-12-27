"""Measure the grains of the shop, the double counting of mixed grains, and the kinds of measure.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python labs/128-grain-facts-and-dimensions/measure.py

It takes a few seconds and only reads. The two tables it makes are TEMPORARY: PostgreSQL deletes
them by itself when the script's connection closes, so there is nothing to undo. To run it on
another database than the main one, put its name in front: POSTGRES_DB=orbit_128 uv run ...

What this script does (each step prints one part, "=== N. ... ===", as Markdown tables):
    1. Counts the rows of four candidate grains of the shop: one order, one order item, one
       payment, one day of sales per product (and two more summaries for comparison).
    2. Counts what some grains cannot see: orders with no item, orders that mix categories or
       sellers, orders paid in more than one way.
    3. Builds a table at the grain "one order item" that also carries two numbers of the whole
       order (what the order paid, its review score), and shows what goes wrong when you add up
       or average those order-level numbers in it. Then shows two right ways.
    4. Additive, semi-additive and non-additive measures on the real shop: item prices by state,
       the orders on their way at the end of each day of March 2018, and three averages and
       distinct counts that give a wrong total when they are added up or averaged.
    5. Builds a small date dimension (one row per day, with weekday, ISO week, holidays and
       shop events) and uses it, then shows three traps of date functions.

Words used below:
    grain            what one row of a table stands for: one order, one item, one payment
    order-level      a number that belongs to the whole order, such as what it paid; it is
                     stored once per order, so it has the grain "one order"
    allocate         split an order-level number between the order's items by a written rule,
                     here in proportion to each item's price plus delivery
    additive         a measure that may be added up across every dimension (the item price)
    semi-additive    a measure that may be added up across some dimensions but not over time
                     (how many orders are on their way at midnight)
    non-additive     a measure that must never be added up: averages, ratios, distinct counts
    date dimension   a table with one row per calendar day and columns that describe the day
    TEMPORARY table  a table that only this connection sees and that disappears when the
                     connection closes
    numeric          PostgreSQL's exact decimal number, used for money; psycopg (the library
                     that talks to PostgreSQL) returns it as Python's Decimal
"""

from decimal import Decimal

from orbit.data.shop_db import connect

# --- Printing ------------------------------------------------------------------------------------


def fmt(value):
    """Write one value for a table: 112650 -> "112,650", Decimal("4.1051") -> "4.1051"."""
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, Decimal):
        whole, _, digits = str(value).partition(".")
        return f"{int(whole):,}" + (f".{digits}" if digits else "")
    return "" if value is None else str(value)


def show(conn, title, sql, params=None):
    """Run one query and print its result as a Markdown table under a small title.

    In:  an open connection, the title to print, the SQL text, and optional parameters.
    Out: nothing; it prints. cur.description holds the names of the result's columns.
    """
    cur = conn.execute(sql, params)
    names = [column.name for column in cur.description]
    print(f"\n{title}\n")
    print("| " + " | ".join(names) + " |")
    print("|" + "---|" * len(names))
    for row in cur.fetchall():
        print("| " + " | ".join(fmt(value) for value in row) + " |")


def part(number, title):
    """Print the heading of one part of the output."""
    print(f"\n=== {number}. {title} ===")


# --- 1. Four candidate grains ----------------------------------------------------------------------

GRAINS = """
SELECT grain, row_count FROM (
    SELECT 1 AS place, 'one order' AS grain, count(*) AS row_count FROM orders
    UNION ALL
    SELECT 2, 'one order that has items', count(DISTINCT order_id) FROM order_items
    UNION ALL
    SELECT 3, 'one order item', count(*) FROM order_items
    UNION ALL
    SELECT 4, 'one payment', count(*) FROM order_payments
    UNION ALL
    -- a summary: all the sales of one product on one day become one row
    SELECT 5, 'one day of sales per product', count(*) FROM (
        SELECT DISTINCT o.order_purchase_timestamp::date, i.product_id
        FROM order_items i JOIN orders o USING (order_id)) AS t
    UNION ALL
    SELECT 6, 'one day of sales per seller', count(*) FROM (
        SELECT DISTINCT o.order_purchase_timestamp::date, i.seller_id
        FROM order_items i JOIN orders o USING (order_id)) AS t
    UNION ALL
    SELECT 7, 'one day of sales per category', count(*) FROM (
        SELECT DISTINCT o.order_purchase_timestamp::date, p.product_category_name
        FROM order_items i JOIN orders o USING (order_id) JOIN products p USING (product_id)) AS t
    UNION ALL
    SELECT 8, 'one day (with at least one order)', count(DISTINCT order_purchase_timestamp::date)
    FROM orders
) AS grains
ORDER BY place                     -- UNION ALL alone promises no order: sort by our number
"""

# --- 2. What a grain cannot see ---------------------------------------------------------------------

NO_ITEMS = """
SELECT order_status, count(*) AS orders_without_items
FROM orders o
WHERE NOT EXISTS (SELECT 1 FROM order_items i WHERE i.order_id = o.order_id)
GROUP BY order_status ORDER BY 2 DESC
"""

MIXED_ORDERS = """
SELECT count(*) FILTER (WHERE n_items > 1)      AS orders_with_several_items,
       count(*) FILTER (WHERE n_products > 1)   AS with_several_products,
       count(*) FILTER (WHERE n_categories > 1) AS with_several_categories,
       count(*) FILTER (WHERE n_sellers > 1)    AS with_several_sellers,
       (SELECT count(*) FROM (SELECT order_id FROM order_payments GROUP BY order_id
                              HAVING count(DISTINCT payment_type) > 1) AS t)
                                                AS paid_in_several_ways
FROM (SELECT i.order_id, count(*) AS n_items,
             count(DISTINCT i.product_id) AS n_products,
             count(DISTINCT p.product_category_name) AS n_categories,
             count(DISTINCT i.seller_id) AS n_sellers
      FROM order_items i JOIN products p USING (product_id)
      GROUP BY i.order_id) AS t
"""

# --- 3. Two grains in one table ----------------------------------------------------------------------

# The mixed table: one row per item (its own price and delivery), plus two numbers of the whole
# order copied onto every item row: order_paid (the order's payments added up) and
# order_review (the order's average review score). This is what a "convenient" wide export
# often looks like.
MAKE_MIXED = """
CREATE TEMPORARY TABLE items_mixed AS
WITH pay AS (SELECT order_id, sum(payment_value) AS paid FROM order_payments GROUP BY order_id),
     rev AS (SELECT order_id, avg(review_score) AS score FROM order_reviews GROUP BY order_id)
SELECT i.order_id, i.order_item_id, i.price, i.freight_value,
       pay.paid AS order_paid, round(rev.score, 2) AS order_review
FROM order_items i
JOIN pay USING (order_id)          -- one order has items but no payment: it drops out
LEFT JOIN rev USING (order_id)     -- some orders have no review: their score stays NULL
"""

MIXED_WRONG = """
SELECT count(*)                         AS rows_item_grain,
       count(DISTINCT order_id)         AS orders,
       sum(price)                       AS sum_price_right,
       sum(order_paid)                  AS sum_order_paid_wrong,
       round(avg(order_review), 4)      AS avg_review_wrong
FROM items_mixed
"""

# Right way 1: go up to the grain of the number first (one row per order), then add up.
MIXED_RIGHT = """
WITH per_order AS (
    SELECT order_id, min(order_paid) AS paid, min(order_review) AS review
    FROM items_mixed GROUP BY order_id      -- every item row of an order has the same values
)
SELECT count(*)              AS orders,
       sum(paid)             AS sum_paid_right,
       round(avg(review), 4) AS avg_review_right
FROM per_order
"""

# Right way 2: allocate. Split what the order paid between its items, in proportion to
# price + delivery, so that the shares are at the item grain and add up to the order again.
ALLOCATED = """
WITH shares AS (
    SELECT order_paid * (price + freight_value)
               / sum(price + freight_value) OVER (PARTITION BY order_id) AS exact_share
    FROM items_mixed
)
SELECT sum(exact_share)::numeric(14, 2) AS sum_exact_shares,
       sum(round(exact_share, 2))       AS sum_shares_rounded_to_cents
FROM shares
"""

# One order, to see it with your own eyes: 0008288a..., two items, one payment of 126.54.
ONE_ORDER = """
SELECT order_id, order_item_id, price, freight_value, order_paid, order_review
FROM items_mixed WHERE order_id LIKE '0008288a%' ORDER BY order_item_id
"""

# --- 4. Additive, semi-additive and non-additive ---------------------------------------------------

ADDITIVE = """
WITH by_state AS (
    SELECT c.customer_state AS state, sum(i.price) AS price
    FROM order_items i JOIN orders o USING (order_id) JOIN customers c USING (customer_id)
    GROUP BY 1
)
SELECT count(*) AS states, sum(price) AS sum_of_the_states,
       (SELECT sum(price) FROM order_items) AS shop_total
FROM by_state
"""

# The price is measured in each sale, not a property of the product: many products were sold at
# more than one price.
PRICES_PER_PRODUCT = """
SELECT count(*) AS products_sold,
       count(*) FILTER (WHERE prices > 1) AS sold_at_more_than_one_price
FROM (SELECT product_id, count(DISTINCT price) AS prices FROM order_items GROUP BY 1) AS t
"""

# Orders on their way at the end of a day: bought before midnight, delivered after it. Only
# orders that were delivered in the end (they have both times) count. This is a level, like the
# water in a bathtub: it can be read at any moment, but adding up the readings of 31 days
# means nothing.
IN_TRANSIT = """
WITH days AS (
    SELECT g::date AS d FROM generate_series(date '2018-03-01', date '2018-03-31',
                                             interval '1 day') AS g
),
o AS (
    SELECT order_purchase_timestamp AS bought, order_delivered_customer_date AS delivered
    FROM orders
    WHERE order_status = 'delivered' AND order_delivered_customer_date IS NOT NULL
),
levels AS (
    SELECT days.d,
           (SELECT count(*) FROM o WHERE bought < days.d + 1 AND delivered >= days.d + 1) AS n
    FROM days
)
SELECT sum(n)                                             AS sum_over_31_days_wrong,
       round(avg(n), 1)                                   AS average_level,
       (SELECT n FROM levels WHERE d = '2018-03-01')      AS level_on_1_march,
       (SELECT n FROM levels WHERE d = '2018-03-31')      AS level_on_31_march,
       min(n) AS lowest, max(n) AS highest
FROM levels
"""

IN_TRANSIT_BY_STATE = """
WITH o AS (
    SELECT c.customer_state AS state
    FROM orders o JOIN customers c USING (customer_id)
    WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
      AND o.order_purchase_timestamp < '2018-04-01'
      AND o.order_delivered_customer_date >= '2018-04-01'
)
SELECT count(DISTINCT state) AS states, count(*) AS sum_of_the_states_on_31_march,
       count(*) FILTER (WHERE state = 'SP') AS sao_paulo,
       count(*) FILTER (WHERE state = 'RJ') AS rio_de_janeiro
FROM o
"""

AVG_PRICE = """
WITH c AS (
    SELECT p.product_category_name AS category, avg(i.price) AS avg_price,
           sum(i.price) AS sum_price, count(*) AS items
    FROM order_items i JOIN products p USING (product_id)
    GROUP BY 1
)
SELECT count(*)                          AS categories,
       round(min(avg_price), 2)          AS cheapest_category_avg,
       round(max(avg_price), 2)          AS dearest_category_avg,
       round(avg(avg_price), 2)          AS average_of_averages_wrong,
       round(sum(sum_price) / sum(items), 2) AS sum_over_count_right
FROM c
"""

# Three categories to see why: the dearest, the cheapest, and the one with the most items.
AVG_PRICE_EXAMPLES = """
SELECT t.product_category_name_english AS category, count(*) AS items,
       round(avg(i.price), 2) AS avg_price
FROM order_items i JOIN products p USING (product_id)
JOIN category_translation t USING (product_category_name)
WHERE t.product_category_name_english IN ('computers', 'home_comfort_2', 'bed_bath_table')
GROUP BY 1 ORDER BY 3 DESC
"""

AVG_ORDER_VALUE = """
WITH o AS (
    SELECT o.order_id, date_trunc('month', o.order_purchase_timestamp) AS month,
           sum(p.payment_value) AS paid
    FROM orders o JOIN order_payments p USING (order_id)
    WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
    GROUP BY 1, 2
),
m AS (SELECT month, avg(paid) AS avg_paid, sum(paid) AS sum_paid, count(*) AS orders
      FROM o GROUP BY month)
SELECT count(*) AS months, sum(orders) AS orders,
       min(orders) AS smallest_month, max(orders) AS biggest_month,
       round(avg(avg_paid), 2)              AS average_of_monthly_averages_wrong,
       round(sum(sum_paid) / sum(orders), 2) AS sum_over_count_right
FROM m
"""

# The same months one by one: the small months have the higher averages.
AVG_ORDER_VALUE_BY_MONTH = """
SELECT to_char(date_trunc('month', o.order_purchase_timestamp), 'YYYY-MM') AS month,
       count(DISTINCT o.order_id) AS orders,
       round(sum(p.payment_value) / count(DISTINCT o.order_id), 2) AS avg_order_value
FROM orders o JOIN order_payments p USING (order_id)
WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
GROUP BY 1 ORDER BY 1
"""

DISTINCT_SELLERS = """
WITH x AS (
    SELECT date_trunc('month', o.order_purchase_timestamp) AS month, i.seller_id
    FROM orders o JOIN order_items i USING (order_id)
    WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
)
SELECT (SELECT sum(n) FROM (SELECT month, count(DISTINCT seller_id) AS n
                            FROM x GROUP BY month) AS t) AS sum_of_monthly_sellers_wrong,
       (SELECT count(DISTINCT seller_id) FROM x)          AS sellers_in_2017_right
"""

# --- 5. The date dimension ---------------------------------------------------------------------------

# One row per day from 1 September 2016 to 31 December 2018. Most columns come from date
# functions, computed ONCE here; the holidays and the shop's events cannot be computed by any
# function, so they are written by hand: the eight national holidays of Brazil in these years,
# plus Good Friday (it moves with Easter; it is a city holiday, kept in most of the country), and
# two days that matter to a shop. Carnival is not an official national holiday either, but most
# of the country stops, so it is an event here.
MAKE_DATES = """
CREATE TEMPORARY TABLE date_dim AS
SELECT d::date                                   AS full_date,      -- the key: one row per day
       extract(year FROM d)::int                 AS year,
       extract(quarter FROM d)::int              AS quarter,
       extract(month FROM d)::int                AS month,
       to_char(d, 'FMMonth')                     AS month_name,     -- FM: no padding spaces
       extract(isoyear FROM d)::int              AS iso_year,       -- the year its ISO week is in
       extract(week FROM d)::int                 AS iso_week,       -- ISO week, Monday to Sunday
       extract(isodow FROM d)::int               AS weekday_number, -- 1 Monday ... 7 Sunday
       to_char(d, 'FMDay')                       AS weekday_name,
       extract(isodow FROM d) IN (6, 7)          AS is_weekend,
       NULL::text                                AS holiday,
       NULL::text                                AS shop_event
FROM generate_series(date '2016-09-01', date '2018-12-31', interval '1 day') AS d
"""

HOLIDAYS = {
    "New Year": ["2017-01-01", "2018-01-01"],
    "Good Friday": ["2017-04-14", "2018-03-30"],
    "Tiradentes": ["2017-04-21", "2018-04-21"],
    "Labor Day": ["2017-05-01", "2018-05-01"],
    "Independence Day": ["2016-09-07", "2017-09-07", "2018-09-07"],
    "Our Lady of Aparecida": ["2016-10-12", "2017-10-12", "2018-10-12"],
    "All Souls' Day": ["2016-11-02", "2017-11-02", "2018-11-02"],
    "Republic Day": ["2016-11-15", "2017-11-15", "2018-11-15"],
    "Christmas": ["2016-12-25", "2017-12-25", "2018-12-25"],
}
EVENTS = {
    "Carnival": ["2017-02-27", "2017-02-28", "2018-02-12", "2018-02-13"],
    "Black Friday": ["2016-11-25", "2017-11-24", "2018-11-23"],
}

DATES_OVERVIEW = """
SELECT count(*) AS days, min(full_date) AS first_day, max(full_date) AS last_day,
       count(*) FILTER (WHERE is_weekend) AS weekend_days,
       count(holiday) AS holidays, count(shop_event) AS event_days
FROM date_dim
"""

# Daily revenue (item prices) put on the calendar. The LEFT JOIN keeps days with no sales,
# with 0. The period is 1 January 2017 to 31 August 2018, when the data is complete.
DAILY = """
CREATE TEMPORARY TABLE daily AS
SELECT d.*, COALESCE(s.revenue, 0) AS revenue, COALESCE(s.orders, 0) AS orders
FROM date_dim d
LEFT JOIN (SELECT o.order_purchase_timestamp::date AS full_date,
                  sum(i.price) AS revenue, count(DISTINCT o.order_id) AS orders
           FROM orders o JOIN order_items i USING (order_id)
           GROUP BY 1) AS s USING (full_date)
WHERE d.full_date BETWEEN '2017-01-01' AND '2018-08-31'
"""

BY_KIND_OF_DAY = """
SELECT CASE WHEN shop_event = 'Black Friday' THEN 'Black Friday'
            WHEN holiday IS NOT NULL THEN 'public holiday'
            WHEN shop_event = 'Carnival' THEN 'Carnival'
            WHEN is_weekend THEN 'weekend'
            ELSE 'ordinary weekday' END   AS kind_of_day,
       count(*)                           AS days,
       round(avg(orders), 1)              AS orders_per_day,
       round(avg(revenue), 2)             AS revenue_per_day
FROM daily
GROUP BY 1 ORDER BY 4 DESC
"""

BY_WEEKDAY = """
SELECT weekday_number, weekday_name, count(*) AS days,
       round(avg(revenue), 2) AS revenue_per_day
FROM daily GROUP BY 1, 2 ORDER BY 1
"""

# Three traps of date functions that a calendar table answers once, the same for everyone.
TRAPS = """
SELECT d AS day,
       extract(year FROM d)::text    AS year,      -- ::text, so that 2017 is not printed 2,017
       extract(week FROM d)::int     AS week,
       extract(isoyear FROM d)::text AS iso_year,
       extract(dow FROM d)::int     AS dow_0_is_sunday,
       extract(isodow FROM d)::int  AS isodow_7_is_sunday,
       '[' || to_char(d, 'Day') || ']' AS day_name_padded
FROM unnest(ARRAY[date '2017-01-01', date '2018-12-30', date '2018-12-31']) AS d
"""


def main():
    """Run the five parts on the shop's database and print what they find."""
    with connect() as conn:
        part(1, "Four candidate grains (and some summaries): how many rows each")
        show(conn, "Rows per grain:", GRAINS)

        part(2, "What a grain cannot see")
        show(conn, "Orders that the item grain does not have at all:", NO_ITEMS)
        show(conn, "Orders that an order-level row cannot split cleanly:", MIXED_ORDERS)

        part(3, "Two grains in one table: order-level numbers on item rows")
        conn.execute(MAKE_MIXED)
        show(conn, "One order with two items, as the mixed table holds it:", ONE_ORDER)
        show(
            conn,
            "Adding up and averaging in the mixed table (WRONG for order numbers):",
            MIXED_WRONG,
        )
        show(conn, "Right way 1: one row per order first:", MIXED_RIGHT)
        show(conn, "Right way 2: allocate the order's payment to its items:", ALLOCATED)

        part(4, "Additive, semi-additive and non-additive measures")
        show(conn, "Additive: item prices added up by state give the shop's total:", ADDITIVE)
        show(
            conn,
            "A measure, not an attribute: products sold at several prices:",
            PRICES_PER_PRODUCT,
        )
        show(conn, "Semi-additive: orders on their way at midnight, March 2018:", IN_TRANSIT)
        show(conn, "The same level split by state on 31 March adds up:", IN_TRANSIT_BY_STATE)
        show(conn, "Non-additive: the average item price of the categories:", AVG_PRICE)
        show(conn, "Three of the categories:", AVG_PRICE_EXAMPLES)
        show(
            conn, "Non-additive: the average order value of the 12 months of 2017:", AVG_ORDER_VALUE
        )
        show(conn, "The 12 months one by one:", AVG_ORDER_VALUE_BY_MONTH)
        show(conn, "Non-additive: distinct sellers per month of 2017:", DISTINCT_SELLERS)

        part(5, "A date dimension")
        conn.execute(MAKE_DATES)
        # Write the hand-made columns: one UPDATE per name, with the dates as a list.
        # %s is a placeholder: psycopg puts the value in safely; ::date[] reads the list as dates.
        for column, names in (("holiday", HOLIDAYS), ("shop_event", EVENTS)):
            for name, days in names.items():
                conn.execute(
                    f"UPDATE date_dim SET {column} = %s WHERE full_date = ANY(%s::date[])",
                    (name, days),
                )
        show(conn, "The calendar table:", DATES_OVERVIEW)
        conn.execute(DAILY)
        show(
            conn,
            "Sales by kind of day, 2017-01-01 to 2018-08-31 (days with no sale = 0):",
            BY_KIND_OF_DAY,
        )
        show(conn, "Sales by weekday, the same period:", BY_WEEKDAY)
        show(conn, "Three traps of date functions:", TRAPS)


if __name__ == "__main__":
    main()
