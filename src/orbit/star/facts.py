"""Three more kinds of fact table for the star, with refunds and a second currency.

How to run it, from the project folder (~/orbit), with the database running, AFTER the build
and the keys:

    uv run python -m orbit.star.build      # the star ('A star schema for the shop')
    uv run python -m orbit.star.keys       # our surrogate keys ('Keys')
    uv run python -m orbit.star.facts      # this file

It takes a few seconds and prints what it built and checked. Every run deletes and rebuilds
this file's own tables, so running it twice leaves the same tables. After every new run of the
build and the keys, run it again. To undo what this file adds (and only that):

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP TABLE star.fact_payments,
        star.fact_order_fulfillment, star.fact_stock_daily, star.fact_home_page_features,
        star.fact_exchange_rates, star.dim_payment_type, star.dim_currency;"

What this script does, all inside ONE transaction (all of it is saved, or nothing):
    1. Deletes this file's tables if they exist (never the build's tables or the key map).
    2. Makes up what the shop's data lack (fact_sources.py: MADE UP, seeded): daily euro
       rates, payments made with a euro card, refunds, deliveries into a warehouse, and the
       products shown on the home page. They live in temporary tables until the commit.
    3. Two small dimensions with keys written in this file: dim_payment_type, dim_currency.
    4. fact_exchange_rates: one row per day and currency (made up), the rate of the day.
    5. fact_payments, a TRANSACTION fact table: one row per payment (103,886 real ones), plus
       one NEGATIVE row per refund (an adjustment row; the payment's own row is never changed).
       Every row has its amount in the payment's currency AND in reais at the day's rate.
    6. fact_order_fulfillment, an ACCUMULATING SNAPSHOT: one row per order (99,441), with the
       date of each milestone (bought, approved, handed to the carrier, delivered) and the time
       between them. The same SQL can rebuild the table as it stood at any moment, and update
       it month by month (replay() below, and the page's practice).
    7. fact_stock_daily, a PERIODIC SNAPSHOT: one row per product per day, for the 100 best
       sellers over 608 days: units received (made up), units sold (real), units on hand.
    8. fact_home_page_features, a FACTLESS fact table: one row per product shown on the home
       page per day (made up), with no number at all.
    9. Foreign keys, statistics, and the checks: every fact that has a source agrees with it,
       to the cent. If any check fails, everything is rolled back.

Words used below:
    fact table           a table of events or measurements, with keys to the dimensions and
                         numbers (measures) to add up
    grain                what one row of a table stands for, such as "one payment"
    transaction fact     one row per event, written once when it happens, never changed
    periodic snapshot    one row per thing per period (product per day), written at the end
                         of each period, also when nothing happened
    accumulating snapshot  one row per run of a process with fixed steps (an order), updated
                         each time the process reaches its next step (a milestone)
    factless fact table  a fact table with keys and no measures: the row itself is the fact
    adjustment row       a correction stored as a new row (a refund: a negative amount),
                         instead of changing the original row
    reporting currency   the one currency all totals are shown in: reais (BRL) here
    semi-additive        a measure that may be added up across some dimensions but not over
                         time, such as units on hand
"""

import argparse
import time
from datetime import date

from orbit.star import build, fact_sources, keys

# The tables this module owns, in the order they are deleted (facts first: they point to the
# dimensions). The build's tables and the key map are never touched.
TABLES = (
    "fact_payments",
    "fact_order_fulfillment",
    "fact_stock_daily",
    "fact_home_page_features",
    "fact_exchange_rates",
    "dim_payment_type",
    "dim_currency",
)

# Two small dimensions whose rows we write ourselves, like the calendar: the shop's five
# payment types and our two currencies. Their keys are fixed here, in the code, so they never
# move, and they need no key map (the key map remembers ids that keep arriving from a source).
# A payment type that is not in this list gets the unknown key -1, and a check reports it.
PAYMENT_TYPES = (
    (1, "boleto", "Brazilian payment slip, paid at a bank or online"),
    (2, "credit_card", "credit card"),
    (3, "debit_card", "debit card"),
    (4, "not_defined", "not recorded by the shop"),
    (5, "voucher", "voucher (a gift or credit note)"),
)
CURRENCIES = (
    (1, "BRL", "Brazilian real: the reporting currency"),
    (2, "EUR", "euro (made up: the real shop sold only in reais)"),
)


def values_sql(rows: tuple[tuple, ...]) -> str:
    """Rows as a SQL VALUES list: ((1, 'a', 'b'),) -> "(1, 'a', 'b')". Only our own constants."""
    return ",\n       ".join("(" + ", ".join(repr(v) for v in row) + ")" for row in rows)


# ---------------------------------------------------------------------------------------------
# The SQL, step by step, in the order of STEPS at the end.
# ---------------------------------------------------------------------------------------------

STEP_START = "DROP TABLE IF EXISTS " + ", ".join(f"star.{t}" for t in TABLES) + " CASCADE;"

# Step 3: the two small dimensions, each with its unknown row (-1), as 'Keys' gave every
# dimension.
STEP_DIMENSIONS = f"""
CREATE TABLE star.dim_payment_type (
    payment_type_key smallint PRIMARY KEY,
    payment_type text UNIQUE,              -- the shop's own word; NULL only for unknown
    description text NOT NULL
);
INSERT INTO star.dim_payment_type VALUES
       {values_sql(PAYMENT_TYPES)},
       ({keys.UNKNOWN}, NULL, 'unknown');
CREATE TABLE star.dim_currency (
    currency_key smallint PRIMARY KEY,
    currency_code text UNIQUE,             -- the ISO 4217 code, such as EUR
    name text NOT NULL
);
INSERT INTO star.dim_currency VALUES
       {values_sql(CURRENCIES)},
       ({keys.UNKNOWN}, NULL, 'unknown');
"""

# Step 4: the daily rates (made up). One row per day and currency: how many reais one unit of
# the currency cost that day; 1 for the real itself, so that every payment finds a rate.
# This table is a periodic snapshot too: one row per currency per day.
STEP_RATES = """
CREATE TABLE star.fact_exchange_rates (
    date_key integer NOT NULL,
    currency_key smallint NOT NULL,
    brl_per_unit numeric(10, 4) NOT NULL,  -- reais for one unit of the currency, that day
    PRIMARY KEY (date_key, currency_key)
);
INSERT INTO star.fact_exchange_rates
SELECT to_char(r.day, 'YYYYMMDD')::int, c.currency_key, r.brl_per_unit
FROM stg_fx_rates AS r
JOIN star.dim_currency AS c ON c.currency_code = r.currency_code;
"""

# Step 5: the transaction fact table of payments.
# Grain: one row per movement of money for one payment of the shop: the payment itself
# (adjustment_number 0) or a later correction of it (1, 2, ...; here: refunds).
# - order_id and payment_sequential: the payment's id in the shop (degenerate dimensions).
# - customer_key: the person, from the key map's number in dim_customer: the person's CURRENT
#   row ('History: slowly changing dimensions' and 'The right version at the right time' make
#   it the row valid on the day).
# - date_key: the day the money moved. Olist records no time of payment, so a payment takes
#   its order's purchase day; a refund its own day.
# - amount: in the currency the buyer paid in (reais, or euros for the made-up euro cards);
#   negative for a refund. brl_per_unit: that day's rate. amount_brl: in reais.
#   For a payment, amount_brl is the shop's own payment_value, so the table adds up to the
#   shop to the cent; amount x rate can differ from it by a cent, because the euros were
#   rounded to the cent. For a refund, amount_brl = amount x the refund day's rate, rounded.
STEP_PAYMENTS = f"""
CREATE TABLE star.fact_payments (
    order_id text NOT NULL,                -- degenerate dimension: the shop's order id
    payment_sequential smallint NOT NULL,  -- 1, 2, ... within the order
    adjustment_number smallint NOT NULL,   -- 0: the payment; 1, 2, ...: corrections of it
    movement text NOT NULL CHECK (movement IN ('payment', 'refund')),
    customer_key integer NOT NULL,
    date_key integer NOT NULL,             -- the day the money moved
    payment_type_key smallint NOT NULL,
    currency_key smallint NOT NULL,
    installments smallint NOT NULL,        -- monthly parts of the payment: describes, not added
    amount numeric(10, 2) NOT NULL,        -- in the payment's currency; refunds negative
    brl_per_unit numeric(10, 4) NOT NULL,  -- the rate of date_key
    amount_brl numeric(12, 2) NOT NULL,    -- in reais, the reporting currency
    PRIMARY KEY (order_id, payment_sequential, adjustment_number)
);
INSERT INTO star.fact_payments
SELECT p.order_id,
       p.payment_sequential,
       0,
       'payment',
       COALESCE(dc.customer_key, {keys.UNKNOWN}),
       to_char(o.order_purchase_timestamp, 'YYYYMMDD')::int,
       COALESCE(pt.payment_type_key, {keys.UNKNOWN}),
       cur.currency_key,
       p.payment_installments,
       COALESCE(e.amount_eur, p.payment_value),   -- euros if paid by euro card, else reais
       r.brl_per_unit,
       p.payment_value                             -- the reais the shop booked
FROM order_payments AS p
JOIN orders AS o ON o.order_id = p.order_id
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN star.dim_customer AS dc ON dc.customer_unique_id = c.customer_unique_id
LEFT JOIN star.dim_payment_type AS pt ON pt.payment_type = p.payment_type
LEFT JOIN stg_euro_payments AS e
  ON e.order_id = p.order_id AND e.payment_sequential = p.payment_sequential
JOIN star.dim_currency AS cur
  ON cur.currency_code = CASE WHEN e.amount_eur IS NULL THEN 'BRL' ELSE 'EUR' END
JOIN stg_fx_rates AS r
  ON r.day = o.order_purchase_timestamp::date AND r.currency_code = cur.currency_code;
"""

# Step 5b: the refunds, as ADJUSTMENT ROWS. Each refund is a new row with a negative amount
# and the next adjustment number; the payment's own row (adjustment 0) is never updated. It
# copies the payment's person, type, currency and installments, and takes its own day and
# that day's rate. A euro refund gives the euros back; in reais it is worth what the euros
# are worth on the refund day, which is not what they were worth on the payment day.
STEP_REFUNDS = """
INSERT INTO star.fact_payments
SELECT f.order_id,
       f.payment_sequential,
       r.refund_number,
       'refund',
       f.customer_key,
       to_char(r.refund_date, 'YYYYMMDD')::int,
       f.payment_type_key,
       f.currency_key,
       f.installments,
       -r.amount,
       x.brl_per_unit,
       -round(r.amount * x.brl_per_unit, 2)
FROM stg_refunds AS r
JOIN star.fact_payments AS f
  ON f.order_id = r.order_id AND f.payment_sequential = r.payment_sequential
 AND f.adjustment_number = 0
JOIN star.fact_exchange_rates AS x
  ON x.date_key = to_char(r.refund_date, 'YYYYMMDD')::int AND x.currency_key = f.currency_key;
"""

# Step 6: the accumulating snapshot of orders. Grain: one row per order, for its whole life.
# - Five date keys, one per milestone: bought, approved (the payment accepted), handed to the
#   carrier, delivered, and the promised day. A milestone that has not happened yet: -2.
# - Lags (the time between milestones) as numbers: hours to approve, days from approval to
#   the carrier, from the carrier to the buyer, from purchase to delivery, and days late
#   (delivery day minus promised day; negative: early). NULL until both ends have happened:
#   NULL is allowed in a measure (averages skip it), never in a key.
# - items and order_value (price + freight of its items, from fact_order_items).
# - stage: the furthest milestone reached so far.
STEP_FULFILLMENT_TABLE = """
CREATE TABLE star.fact_order_fulfillment (
    order_id text PRIMARY KEY,             -- degenerate dimension; one row per order
    customer_key integer NOT NULL,
    stage text NOT NULL,                   -- purchased, approved, with carrier, delivered
    purchase_date_key integer NOT NULL,
    approved_date_key integer NOT NULL,    -- -2 until it happens
    carrier_date_key integer NOT NULL,     -- -2 until it happens
    delivered_date_key integer NOT NULL,   -- -2 until it happens
    estimated_delivery_date_key integer NOT NULL,
    items smallint NOT NULL,
    order_value numeric(12, 2) NOT NULL,   -- price + freight of the order's items
    hours_to_approve numeric(10, 2),       -- lags: NULL until both milestones happened
    days_approved_to_carrier numeric(8, 2),
    days_carrier_to_customer numeric(8, 2),
    days_to_deliver numeric(8, 2),
    days_late integer                      -- delivered day - promised day; negative: early
);
"""

# The milestones of an order as they stood right before a moment: %(cutoff)s. A timestamp at
# or after the cutoff has not happened yet, so it becomes NULL; only orders bought before the
# cutoff exist. %(since)s picks the orders that something happened to since the previous
# load: bought, or reached a milestone, at or after `since` and before `cutoff` (a half-open
# interval [since, cutoff): each moment falls into exactly one load). With since = -infinity
# and cutoff = infinity (PostgreSQL's timestamps before and after every other), it is every
# order, as it is today.
FULFILLMENT_SELECT = f"""
SELECT o.order_id,
       COALESCE(dc.customer_key, {keys.UNKNOWN}) AS customer_key,
       CASE WHEN o.delivered IS NOT NULL THEN 'delivered'
            WHEN o.carrier IS NOT NULL THEN 'with carrier'
            WHEN o.approved IS NOT NULL THEN 'approved'
            ELSE 'purchased' END AS stage,
       to_char(o.purchased, 'YYYYMMDD')::int AS purchase_date_key,
       COALESCE(to_char(o.approved, 'YYYYMMDD')::int, {keys.NOT_YET}) AS approved_date_key,
       COALESCE(to_char(o.carrier, 'YYYYMMDD')::int, {keys.NOT_YET}) AS carrier_date_key,
       COALESCE(to_char(o.delivered, 'YYYYMMDD')::int, {keys.NOT_YET}) AS delivered_date_key,
       to_char(o.promised, 'YYYYMMDD')::int AS estimated_delivery_date_key,
       COALESCE(i.items, 0) AS items,
       COALESCE(i.order_value, 0) AS order_value,
       round(extract(epoch FROM o.approved - o.purchased) / 3600, 2) AS hours_to_approve,
       round(extract(epoch FROM o.carrier - o.approved) / 86400, 2) AS days_approved_to_carrier,
       round(extract(epoch FROM o.delivered - o.carrier) / 86400, 2) AS days_carrier_to_customer,
       round(extract(epoch FROM o.delivered - o.purchased) / 86400, 2) AS days_to_deliver,
       o.delivered::date - o.promised::date AS days_late
FROM (
    SELECT order_id,
           customer_id,
           order_purchase_timestamp AS purchased,
           CASE WHEN order_approved_at < %(cutoff)s::timestamp
                THEN order_approved_at END AS approved,
           CASE WHEN order_delivered_carrier_date < %(cutoff)s::timestamp
                THEN order_delivered_carrier_date END AS carrier,
           CASE WHEN order_delivered_customer_date < %(cutoff)s::timestamp
                THEN order_delivered_customer_date END AS delivered,
           order_estimated_delivery_date AS promised
    FROM orders
    WHERE order_purchase_timestamp < %(cutoff)s::timestamp
      AND (order_purchase_timestamp >= %(since)s::timestamp
           OR order_approved_at >= %(since)s::timestamp
              AND order_approved_at < %(cutoff)s::timestamp
           OR order_delivered_carrier_date >= %(since)s::timestamp
              AND order_delivered_carrier_date < %(cutoff)s::timestamp
           OR order_delivered_customer_date >= %(since)s::timestamp
              AND order_delivered_customer_date < %(cutoff)s::timestamp)
) AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN star.dim_customer AS dc ON dc.customer_unique_id = c.customer_unique_id
LEFT JOIN (
    SELECT order_id, count(*) AS items, sum(price + freight_value) AS order_value
    FROM star.fact_order_items
    GROUP BY order_id
) AS i ON i.order_id = o.order_id
"""

# The columns that a later load may change: all but the order id.
FULFILLMENT_UPDATED = (
    "customer_key",
    "stage",
    "purchase_date_key",
    "approved_date_key",
    "carrier_date_key",
    "delivered_date_key",
    "estimated_delivery_date_key",
    "items",
    "order_value",
    "hours_to_approve",
    "days_approved_to_carrier",
    "days_carrier_to_customer",
    "days_to_deliver",
    "days_late",
)


def fulfillment_upsert_sql(table: str = "star.fact_order_fulfillment", returning=False) -> str:
    """The SQL that loads the accumulating snapshot: insert new orders, update the others.

    In:  the table to load, and whether to return one row per order touched.
    Out: INSERT ... SELECT ... ON CONFLICT (order_id) DO UPDATE, an "upsert" ('Duplicates and
         upserts'): an order seen for the first time is inserted; an order already in the
         table gets its row rewritten with the milestones it has reached by now. That
         rewrite is what makes an accumulating snapshot different from the other two kinds.
         EXCLUDED is the row that was refused as a duplicate (the new version).
         With returning=True: RETURNING (old.order_id IS NULL) AS inserted. PostgreSQL 18
         added old and new to RETURNING: old is the row before the change, all NULL when the
         row was inserted. So the result says, row by row, inserted (true) or updated (false).
    Parameters to pass: since and cutoff (see FULFILLMENT_SELECT).
    """
    updates = ",\n    ".join(f"{c} = EXCLUDED.{c}" for c in FULFILLMENT_UPDATED)
    sql = f"INSERT INTO {table}\n{FULFILLMENT_SELECT}ON CONFLICT (order_id) DO UPDATE SET\n    "
    sql += updates
    if returning:
        sql += "\nRETURNING (old.order_id IS NULL) AS inserted"
    return sql


def load_fulfillment(conn) -> None:
    """Step 6b: load the whole accumulating snapshot at once, as it stands today."""
    conn.execute(fulfillment_upsert_sql(), {"since": "-infinity", "cutoff": "infinity"})


# Step 7: the periodic snapshot of stock. Grain: one row per product per day, for the
# warehouse's 100 products (made up) and every day of its period, also the days on which
# nothing happened (a snapshot is dense: no row would look like "no stock").
# - units_received: made-up deliveries; units_sold: the shop's REAL items, by purchase day.
#   Both are flows: they add up over days ("units sold in March").
# - units_on_hand: the level at the end of the day, the running total of received - sold
#   (a window function, 'Window functions: running totals'). A level: semi-additive.
STEP_STOCK = f"""
CREATE TABLE star.fact_stock_daily (
    product_key integer NOT NULL,
    date_key integer NOT NULL,
    units_received integer NOT NULL,       -- flow: adds up over days
    units_sold integer NOT NULL,           -- flow: adds up over days
    units_on_hand integer NOT NULL,        -- level at the end of the day: NEVER add over days
    PRIMARY KEY (product_key, date_key)
);
INSERT INTO star.fact_stock_daily
WITH stocked AS (SELECT DISTINCT product_id FROM stg_stock_receipts),
days AS (
    SELECT date_key, full_date FROM star.dim_date
    WHERE full_date BETWEEN DATE '{fact_sources.STOCK_FIRST}' AND DATE '{fact_sources.STOCK_LAST}'
),
sold AS (
    SELECT i.product_id, o.order_purchase_timestamp::date AS day, count(*) AS units
    FROM order_items AS i
    JOIN orders AS o ON o.order_id = i.order_id
    WHERE i.product_id IN (SELECT product_id FROM stocked)
    GROUP BY 1, 2
),
grid AS (
    SELECT s.product_id, d.date_key, d.full_date,
           COALESCE(r.units, 0) AS received, COALESCE(x.units, 0) AS sold
    FROM stocked AS s
    CROSS JOIN days AS d
    LEFT JOIN stg_stock_receipts AS r ON r.product_id = s.product_id AND r.day = d.full_date
    LEFT JOIN sold AS x ON x.product_id = s.product_id AND x.day = d.full_date
)
SELECT p.product_key, g.date_key, g.received, g.sold,
       sum(g.received - g.sold) OVER (PARTITION BY g.product_id ORDER BY g.full_date)
FROM grid AS g
JOIN star.dim_product AS p ON p.product_id = g.product_id;
"""

# Step 8: the factless fact table. Grain: one row per product shown on the home page per day
# (made up). No measure: the row itself says "this product was on the home page that day".
# It records what was OFFERED; the sales record what HAPPENED. Together they answer "what was
# shown and did not sell", which neither can answer alone.
STEP_FEATURES = """
CREATE TABLE star.fact_home_page_features (
    date_key integer NOT NULL,
    product_key integer NOT NULL,
    PRIMARY KEY (date_key, product_key)
);
INSERT INTO star.fact_home_page_features
SELECT to_char(f.day, 'YYYYMMDD')::int, p.product_key
FROM stg_features AS f
JOIN star.dim_product AS p ON p.product_id = f.product_id;
"""

# Step 9: referential integrity, enforced, after the inserts (one pass per key, as in the
# build).
FOREIGN_KEYS = {
    "fact_exchange_rates": (("date_key", "dim_date"), ("currency_key", "dim_currency")),
    "fact_payments": (
        ("customer_key", "dim_customer"),
        ("date_key", "dim_date"),
        ("payment_type_key", "dim_payment_type"),
        ("currency_key", "dim_currency"),
    ),
    "fact_order_fulfillment": (
        ("customer_key", "dim_customer"),
        ("purchase_date_key", "dim_date"),
        ("approved_date_key", "dim_date"),
        ("carrier_date_key", "dim_date"),
        ("delivered_date_key", "dim_date"),
        ("estimated_delivery_date_key", "dim_date"),
    ),
    "fact_stock_daily": (("product_key", "dim_product"), ("date_key", "dim_date")),
    "fact_home_page_features": (("date_key", "dim_date"), ("product_key", "dim_product")),
}
STEP_FOREIGN_KEYS = "".join(
    f"ALTER TABLE star.{table}\n    "
    + ",\n    ".join(f"ADD FOREIGN KEY ({c}) REFERENCES star.{d}" for c, d in pairs)
    + ";\n"
    for table, pairs in FOREIGN_KEYS.items()
)

STEP_ANALYZE = "ANALYZE " + ", ".join(f"star.{t}" for t in TABLES) + ";"

STEPS = (
    ("start: this module's old tables deleted", STEP_START),
    ("made up: rates, euros, refunds, stock, home page", fact_sources.load),
    ("dim_payment_type, dim_currency", STEP_DIMENSIONS),
    ("fact_exchange_rates (made up)", STEP_RATES),
    ("fact_payments: payments", STEP_PAYMENTS),
    ("fact_payments: refunds as adjustment rows", STEP_REFUNDS),
    ("fact_order_fulfillment", STEP_FULFILLMENT_TABLE),
    ("fact_order_fulfillment: load", load_fulfillment),
    ("fact_stock_daily", STEP_STOCK),
    ("fact_home_page_features", STEP_FEATURES),
    ("foreign keys", STEP_FOREIGN_KEYS),
    ("statistics", STEP_ANALYZE),
)

# ---------------------------------------------------------------------------------------------
# Checks: (what, the star's number, the number it must equal). The expected number comes from
# the shop's tables where the fact has a real source, and from the made-up staging tables
# where it has not.
# ---------------------------------------------------------------------------------------------

PAYMENT = "FROM star.fact_payments WHERE movement = 'payment'"
REFUND = "FROM star.fact_payments WHERE movement = 'refund'"
STOCK_PERIOD = (
    f"o.order_purchase_timestamp >= DATE '{fact_sources.STOCK_FIRST}' "
    f"AND o.order_purchase_timestamp < DATE '{fact_sources.STOCK_LAST}' + 1"
)
# the level of each stock row must equal yesterday's level + received - sold
STOCK_IDENTITY = """
SELECT count(*) FROM (
    SELECT units_on_hand,
           COALESCE(lag(units_on_hand) OVER (PARTITION BY product_key ORDER BY date_key), 0)
             + units_received - units_sold AS expected
    FROM star.fact_stock_daily
) AS s
WHERE units_on_hand <> expected
"""
CHECKS = (
    ("payments: rows", f"SELECT count(*) {PAYMENT}", "SELECT count(*) FROM order_payments"),
    (
        "payments: reais, to the cent",
        f"SELECT sum(amount_brl) {PAYMENT}",
        "SELECT sum(payment_value) FROM order_payments",
    ),
    (
        "payments: euros (made up)",
        f"SELECT sum(amount) {PAYMENT} AND currency_key = 2",
        "SELECT sum(amount_eur) FROM stg_euro_payments",
    ),
    ("refunds: rows (made up)", f"SELECT count(*) {REFUND}", "SELECT count(*) FROM stg_refunds"),
    (
        "refunds: amounts in their currency",
        f"SELECT -sum(amount) {REFUND}",
        "SELECT sum(amount) FROM stg_refunds",
    ),
    (
        "payments refunded more than paid",
        (
            "SELECT count(*) FROM (SELECT 1 FROM star.fact_payments "
            "GROUP BY order_id, payment_sequential HAVING sum(amount) < 0) AS x"
        ),
        "SELECT 0",
    ),
    (
        "payments: unknown customer or type",
        f"SELECT count(*) {PAYMENT} AND (customer_key < 0 OR payment_type_key < 0)",
        "SELECT 0",
    ),
    (
        "fulfillment: rows",
        "SELECT count(*) FROM star.fact_order_fulfillment",
        "SELECT count(*) FROM orders",
    ),
    (
        "fulfillment: approved",
        "SELECT count(*) FROM star.fact_order_fulfillment WHERE approved_date_key > 0",
        "SELECT count(order_approved_at) FROM orders",
    ),
    (
        "fulfillment: handed to the carrier",
        "SELECT count(*) FROM star.fact_order_fulfillment WHERE carrier_date_key > 0",
        "SELECT count(order_delivered_carrier_date) FROM orders",
    ),
    (
        "fulfillment: delivered",
        "SELECT count(*) FROM star.fact_order_fulfillment WHERE delivered_date_key > 0",
        "SELECT count(order_delivered_customer_date) FROM orders",
    ),
    (
        "fulfillment: items",
        "SELECT sum(items) FROM star.fact_order_fulfillment",
        "SELECT count(*) FROM order_items",
    ),
    (
        "fulfillment: price + freight, to the cent",
        "SELECT sum(order_value) FROM star.fact_order_fulfillment",
        "SELECT sum(price + freight_value) FROM order_items",
    ),
    (
        "stock: units sold (real)",
        "SELECT sum(units_sold) FROM star.fact_stock_daily",
        "SELECT count(*) FROM order_items AS i JOIN orders AS o ON o.order_id = i.order_id "
        "WHERE i.product_id IN (SELECT product_id FROM stg_stock_receipts) AND " + STOCK_PERIOD,
    ),
    (
        "stock: units received (made up)",
        "SELECT sum(units_received) FROM star.fact_stock_daily",
        "SELECT sum(units) FROM stg_stock_receipts",
    ),
    (
        "stock: one row per product per day",
        "SELECT count(*) FROM star.fact_stock_daily",
        (
            "SELECT count(DISTINCT product_id) * "
            f"(DATE '{fact_sources.STOCK_LAST}' - DATE '{fact_sources.STOCK_FIRST}' + 1) "
            "FROM stg_stock_receipts"
        ),
    ),
    ("stock: level = yesterday + in - out", STOCK_IDENTITY, "SELECT 0"),
    (
        "stock: levels below zero",
        "SELECT count(*) FROM star.fact_stock_daily WHERE units_on_hand < 0",
        "SELECT 0",
    ),
    (
        "home page: rows (made up)",
        "SELECT count(*) FROM star.fact_home_page_features",
        "SELECT count(*) FROM stg_features",
    ),
    (
        "exchange rates: rows (made up)",
        "SELECT count(*) FROM star.fact_exchange_rates",
        "SELECT count(*) FROM stg_fx_rates",
    ),
)


def run_steps(conn, verbose: bool = False) -> None:
    """Run the steps on an open connection, without the commit.

    In:  a psycopg connection on which the star has our keys (build, then keys).
    Out: nothing; the tables exist inside the connection's open transaction.
    """
    if conn.execute("SELECT to_regclass('star.fact_order_items')").fetchone()[0] is None:
        raise RuntimeError("no star schema: run `uv run python -m orbit.star.build` first")
    if not keys.is_keyed(conn):
        raise RuntimeError("the star has no surrogate keys: run `uv run python -m orbit.star.keys`")
    for name, sql in STEPS:
        started = time.perf_counter()
        if callable(sql):
            sql(conn)  # a step written in Python
        else:
            conn.execute(sql)
        if verbose:
            print(f"  {name:<50} {time.perf_counter() - started:6.2f} s")


def check(conn) -> list[tuple[str, object, object]]:
    """Run every check, and raise an error if any pair of numbers differs.

    In:  a connection on which run_steps has run (the staging tables still exist).
    Out: the list of (what, star, expected), all equal.
    """
    results = [
        (what, conn.execute(star).fetchone()[0], conn.execute(expected).fetchone()[0])
        for what, star, expected in CHECKS
    ]
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        raise RuntimeError(f"the fact tables do not pass their checks: {wrong}")
    return results


def apply(conn, verbose: bool = False) -> list[tuple[str, object, object]]:
    """The whole module on an open connection, WITHOUT the commit: run_steps, then check."""
    run_steps(conn, verbose=verbose)
    return check(conn)


# ---------------------------------------------------------------------------------------------
# The accumulating snapshot over time: replay the milestones in time order.
# ---------------------------------------------------------------------------------------------


def month_starts(first: date, last: date) -> list[date]:
    """The first day of every month after `first` up to the month after `last`.

    In:  two days, such as date(2016, 9, 4) and date(2016, 11, 2).
    Out: [date(2016, 10, 1), date(2016, 11, 1), date(2016, 12, 1)]: the moments at which a
         monthly load runs, the last one after `last`, so that everything is loaded.
    """
    starts, year, month = [], first.year, first.month
    while True:
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        starts.append(date(year, month, 1))
        if starts[-1] > last:
            return starts


def replay(conn, cutoffs: list, table: str = "replay_fulfillment") -> list[tuple]:
    """Load the accumulating snapshot step by step, as a nightly (here: monthly) job would.

    In:  an open connection after run_steps, and the moments of the loads in time order.
    Out: [(cutoff, rows inserted, rows updated)], one per load. The table `table` is made
         empty first (a temporary copy of fact_order_fulfillment's columns and primary key);
         each load upserts every order that was bought or reached a milestone since the load
         before. Afterwards, `table` should equal star.fact_order_fulfillment row for row:
         replaying the milestones in time order ends where loading everything at once does.
    """
    conn.execute(f"DROP TABLE IF EXISTS {table}")
    conn.execute(
        f"CREATE TEMPORARY TABLE {table} (LIKE star.fact_order_fulfillment INCLUDING ALL)"
        " ON COMMIT DROP"
    )
    loads, since = [], "-infinity"
    for cutoff in cutoffs:
        flags = conn.execute(
            fulfillment_upsert_sql(table, returning=True), {"since": since, "cutoff": cutoff}
        ).fetchall()
        inserted = sum(1 for (flag,) in flags if flag)
        loads.append((cutoff, inserted, len(flags) - inserted))
        since = cutoff
    return loads


def differences(conn, table_a: str, table_b: str) -> int:
    """How many rows are in one table and not in the other (0: the same rows)."""
    return conn.execute(
        f"SELECT count(*) FROM ((TABLE {table_a} EXCEPT ALL TABLE {table_b})"
        f" UNION ALL (TABLE {table_b} EXCEPT ALL TABLE {table_a})) AS d"
    ).fetchone()[0]


def order_as_of(conn, order_id: str, cutoff) -> dict | None:
    """One order's row of the accumulating snapshot as it stood at a moment.

    In:  an order id and a moment (a datetime, or 'infinity' for today).
    Out: {column: value}, or None if the order did not exist yet at that moment.
    """
    cursor = conn.execute(
        f"SELECT * FROM ({FULFILLMENT_SELECT}) AS s WHERE order_id = %(order_id)s",
        {"since": "-infinity", "cutoff": cutoff, "order_id": order_id},
    )
    row = cursor.fetchone()
    return None if row is None else dict(zip([c.name for c in cursor.description], row))


def row_counts(conn) -> dict[str, int]:
    """Count the rows of each table of this module. In: a connection. Out: {table: rows}."""
    return {t: conn.execute(f"SELECT count(*) FROM star.{t}").fetchone()[0] for t in TABLES}


def main() -> None:
    """Build the fact tables in the shop's database, commit, and print what was built."""
    parser = argparse.ArgumentParser(description="Build three kinds of fact table for the star.")
    parser.parse_args()  # no options; --help explains what the command does

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        print("Kinds of fact table (one transaction):")
        run_steps(conn, verbose=True)
        for what, star_value, expected in check(conn):
            print(f"  check {what:<42} star {star_value:>14,}  expected {expected:>14,}  ok")
        counts = row_counts(conn)
        sizes = {
            t: conn.execute(f"SELECT pg_total_relation_size('star.{t}')").fetchone()[0]
            for t in TABLES
        }
        conn.commit()  # the moment the new tables become visible to everyone
    print(f"\nCommitted in {time.perf_counter() - started:.1f} s. Rows and size on disk:")
    for table in TABLES:
        print(f"  star.{table:<26} {counts[table]:>9,} rows {sizes[table] / 1e6:8.2f} MB")
    print("\nAfter every new run of orbit.star.build and orbit.star.keys, run this again.")
    print("The euro rates, euro payments, refunds, stock deliveries and home page are MADE UP.")
    print(f"The build's tables are not touched: {', '.join(build.TABLES)}.")


if __name__ == "__main__":
    main()
