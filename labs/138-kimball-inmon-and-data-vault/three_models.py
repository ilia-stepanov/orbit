"""Kimball, Inmon and Data Vault: one small slice of the shop, modeled three ways and compared.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/138-kimball-inmon-and-data-vault/three_models.py

It takes a few seconds. It only READS the shop's database: everything it builds lives in DuckDB,
in memory, and disappears when the script ends, so there is nothing to undo. No graphics card.
The only random step (which made-up customers get a loyalty tier) uses the seed 138, so two runs
print the same numbers.

Options:
    --prefix 2c   which people form the slice: those whose customer_unique_id starts with
                  these letters ("2c" gives 390 people and 399 orders; "" takes the whole shop)
    --runs 7      time each question this many times and print the median (0 = no timing)

What the script does:
    1. Reads the slice from PostgreSQL: the orders of the chosen people with their address on
       each order, the order items, the products in them, the payments, and the table of
       category names. These copies are the "staging" tables (stg_*).
    2. Kimball: builds a star schema in the DuckDB schema `kimball`: four dimensions (date,
       customer with history, product) and two fact tables (order items, payments) that share
       the date and customer dimensions (conformed dimensions).
    3. Inmon: builds a normalized (third normal form) enterprise warehouse in `inmon`, then a
       data mart in `inmon_mart` built FROM that warehouse, and checks that the mart equals the
       Kimball star row for row.
    4. Data Vault: builds hubs, links and satellites in `dv` and fills them month by month,
       insert-only, with hash keys, load dates and record sources. Loads the last month twice
       to show that a second run adds nothing.
    5. Counts tables and rows in each model, runs the same two questions against each, checks
       that the answers agree, and prints the lines and joins each query needed.
    6. Kimball's drill-across: revenue of the items and money paid, per year, from two fact
       tables joined only through their shared date dimension.
    7. Two changes, applied to every model and counted: a new source (a made-up loyalty app)
       and a customer who moves. Prints how many tables were created or altered and how many
       existing rows had to be updated, then asks both questions again.

Words used below:
    slice              a small part of the data: here, everyone whose id starts with "2c"
    staging table      a plain copy of source data, before it is shaped into a model
    DuckDB             a database that runs inside the Python program, without a server; it
                       speaks almost the same SQL as PostgreSQL
    schema (database)  a named folder of tables inside one database: kimball.dim_customer
    dimension / fact   a table that describes (customer, product, date) / a table of events
                       with numbers to add up (one row per order item)
    surrogate key      a number made up by the warehouse to name a row (customer_key)
    conformed dimension  one dimension shared, with the same meaning, by several fact tables
    3NF                third normal form: every fact stored once, keyed by what it describes
    data mart          the tables one group of users queries, here a star
    hub / link / satellite  Data Vault's three kinds of table: the list of business keys /
                       the list of relationships between keys / the descriptions, with history
    business key       the id the business itself uses: order_id, customer_unique_id
    hash key           md5 of the business key, used as the hub's key: computed from the key
                       itself, so no lookup is needed to know it
    hash diff          md5 of all descriptive columns of a satellite row: if it is the same as
                       the newest stored row, nothing changed and nothing is inserted
    load date (load_dts)  when the row reached the warehouse; in this replay each record
                       arrives at the moment of its order
    record source      the name of the system a row came from: "shop.orders", "crm.loyalty"
    md5                a function that turns any text into 32 hexadecimal characters; the same
                       text always gives the same 32 characters
"""

import argparse
import random
import re
import statistics
import time

import duckdb
import pandas as pd

from orbit.data.shop_db import connect

# The end of time: the valid_to of a version that is still current.
END_OF_TIME = "TIMESTAMP '9999-12-31 00:00:00'"

# ---------------------------------------------------------------------------------------------
# 1. Read the slice from PostgreSQL (read-only).
# ---------------------------------------------------------------------------------------------

# One row per order of the chosen people, with the address written on that order. In Olist a
# person (customer_unique_id) gets a new customer_id for every order, and each customer_id row
# holds the address of that order: that is how a person's moves show up in the data.
ORDERS_SQL = """
SELECT o.order_id, c.customer_unique_id, c.customer_zip_code_prefix, c.customer_city,
       c.customer_state, o.order_status, o.order_purchase_timestamp
FROM orders o JOIN customers c USING (customer_id)
WHERE c.customer_unique_id LIKE %(pattern)s
"""
ITEMS_SQL = """
SELECT i.order_id, i.order_item_id, i.product_id, i.price, i.freight_value
FROM order_items i JOIN orders o USING (order_id) JOIN customers c USING (customer_id)
WHERE c.customer_unique_id LIKE %(pattern)s
"""
PAYMENTS_SQL = """
SELECT p.order_id, p.payment_sequential, p.payment_type, p.payment_installments, p.payment_value
FROM order_payments p JOIN orders o USING (order_id) JOIN customers c USING (customer_id)
WHERE c.customer_unique_id LIKE %(pattern)s
"""
# Only the products that appear in the slice's items.
PRODUCTS_SQL = """
SELECT DISTINCT p.product_id, p.product_category_name, p.product_weight_g
FROM products p JOIN order_items i USING (product_id) JOIN orders o USING (order_id)
     JOIN customers c USING (customer_id)
WHERE c.customer_unique_id LIKE %(pattern)s
"""
CATEGORIES_SQL = (
    "SELECT product_category_name, product_category_name_english FROM category_translation"
)


def read_slice(prefix: str) -> dict[str, pd.DataFrame]:
    """Read the five staging tables of the slice from the shop's database.

    In:  prefix, the first letters of customer_unique_id ("2c"); "" means everyone.
    Out: a dictionary {name: pandas DataFrame} with orders, items, payments, products and
         categories. Prices come as Python decimals and are turned into floats for DuckDB.
    """
    params = {"pattern": prefix + "%"}
    frames = {}
    with connect() as conn:
        for name, sql in [
            ("orders", ORDERS_SQL),
            ("items", ITEMS_SQL),
            ("payments", PAYMENTS_SQL),
            ("products", PRODUCTS_SQL),
            ("categories", CATEGORIES_SQL),
        ]:
            cur = conn.execute(sql, params if "%(pattern)s" in sql else None)
            columns = [d.name for d in cur.description]
            frames[name] = pd.DataFrame(cur.fetchall(), columns=columns)
    for name, column in [
        ("items", "price"),
        ("items", "freight_value"),
        ("payments", "payment_value"),
    ]:
        frames[name][column] = frames[name][column].astype(float)
    return frames


# ---------------------------------------------------------------------------------------------
# A small helper that runs SQL and keeps count of what each change did.
# ---------------------------------------------------------------------------------------------


class Runner:
    """Runs SQL statements on one DuckDB connection and counts their effect, per model.

    For every statement it records its kind (CREATE, ALTER, INSERT, UPDATE) and the number of
    rows it inserted or updated, so that step 7 can say "Kimball had to update 31 rows".
    """

    def __init__(self, con):
        self.con = con
        self.log = []  # one (model, kind, rows) per statement, while recording is on
        self.recording = False

    def run(self, model: str, sql: str) -> int:
        """Run one statement; return the number of rows it changed (0 for CREATE/ALTER)."""
        result = self.con.execute(sql)
        kind = sql.split()[0].upper()
        rows = 0
        if kind in ("INSERT", "UPDATE", "DELETE"):
            rows = result.fetchone()[0]  # DuckDB answers a change with the number of rows
        if self.recording:
            self.log.append((model, kind, rows))
        return rows


# ---------------------------------------------------------------------------------------------
# Shared piece: the versions of each person's address.
# ---------------------------------------------------------------------------------------------

# A new version starts when an order carries an address (zip, city, state) different from the
# person's previous order. lag() looks at the previous order of the same person; lead() gives
# each version the start of the next one as its end. A version still in use ends at END_OF_TIME.
ADDRESS_VERSIONS = f"""
WITH seen AS (
    SELECT customer_unique_id, customer_zip_code_prefix AS zip_code_prefix,
           customer_city AS city, customer_state AS state, order_purchase_timestamp AS ts,
           lag(customer_zip_code_prefix || '|' || customer_city || '|' || customer_state)
               OVER (PARTITION BY customer_unique_id ORDER BY order_purchase_timestamp) AS before
    FROM stg_orders
), starts AS (
    SELECT * FROM seen
    WHERE before IS NULL OR before <> zip_code_prefix || '|' || city || '|' || state
)
SELECT customer_unique_id, zip_code_prefix, city, state, ts AS valid_from,
       lead(ts, 1, {END_OF_TIME}) OVER (PARTITION BY customer_unique_id ORDER BY ts) AS valid_to
FROM starts
"""

# ---------------------------------------------------------------------------------------------
# 2. Kimball: a star schema with conformed dimensions.
# ---------------------------------------------------------------------------------------------

KIMBALL_BUILD = [
    "CREATE SCHEMA kimball",
    # The date dimension: one row per day from the first to the last order, key 20171218.
    """CREATE TABLE kimball.dim_date AS
       SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER) AS date_key, CAST(d AS DATE) AS full_date,
              year(d) AS year, month(d) AS month, dayname(d) AS weekday
       FROM range((SELECT min(CAST(order_purchase_timestamp AS DATE)) FROM stg_orders),
                  (SELECT max(CAST(order_purchase_timestamp AS DATE)) FROM stg_orders)
                      + INTERVAL 1 DAY, INTERVAL 1 DAY) AS t(d)""",
    # The customer dimension, type 2: one row per version of a person's address, each with its
    # own surrogate key, its validity and a current flag.
    f"""CREATE TABLE kimball.dim_customer AS
        SELECT row_number() OVER (ORDER BY customer_unique_id, valid_from) AS customer_key,
               customer_unique_id, zip_code_prefix, city, state, valid_from, valid_to,
               valid_to = {END_OF_TIME} AS is_current
        FROM ({ADDRESS_VERSIONS})""",
    # The product dimension, flattened: the English category name is copied onto each product,
    # and a missing name becomes the Portuguese one, or 'unknown', once, here.
    """CREATE TABLE kimball.dim_product AS
       SELECT row_number() OVER (ORDER BY p.product_id) AS product_key, p.product_id,
              coalesce(t.product_category_name_english, p.product_category_name, 'unknown')
                  AS category,
              p.product_weight_g AS weight_g
       FROM stg_products p
       LEFT JOIN stg_categories t ON t.product_category_name = p.product_category_name""",
    # Fact 1, grain one order item. Loading it needs LOOKUPS: the customer version valid at the
    # moment of the order, and the product's surrogate key.
    """CREATE TABLE kimball.fact_order_item AS
       SELECT CAST(strftime(o.order_purchase_timestamp, '%Y%m%d') AS INTEGER) AS date_key,
              c.customer_key, p.product_key, o.order_id, i.order_item_id,
              i.price, i.freight_value
       FROM stg_items i
       JOIN stg_orders o ON o.order_id = i.order_id
       JOIN kimball.dim_customer c ON c.customer_unique_id = o.customer_unique_id
            AND o.order_purchase_timestamp >= c.valid_from
            AND o.order_purchase_timestamp < c.valid_to
       JOIN kimball.dim_product p ON p.product_id = i.product_id""",
    # Fact 2, grain one payment: a second business process with the SAME date and customer
    # dimensions. That sharing is what "conformed" means.
    """CREATE TABLE kimball.fact_payment AS
       SELECT CAST(strftime(o.order_purchase_timestamp, '%Y%m%d') AS INTEGER) AS date_key,
              c.customer_key, o.order_id, y.payment_sequential, y.payment_type,
              y.payment_installments, y.payment_value
       FROM stg_payments y
       JOIN stg_orders o ON o.order_id = y.order_id
       JOIN kimball.dim_customer c ON c.customer_unique_id = o.customer_unique_id
            AND o.order_purchase_timestamp >= c.valid_from
            AND o.order_purchase_timestamp < c.valid_to""",
]

# ---------------------------------------------------------------------------------------------
# 3. Inmon: a normalized enterprise warehouse, and a data mart built from it.
# ---------------------------------------------------------------------------------------------

INMON_BUILD = [
    "CREATE SCHEMA inmon",
    # One table per thing, each fact once (third normal form, 'Keys and normal forms').
    """CREATE TABLE inmon.customer AS
       SELECT customer_unique_id, min(order_purchase_timestamp) AS first_seen
       FROM stg_orders GROUP BY customer_unique_id""",
    # The history lives in its own table: one row per address version.
    f"CREATE TABLE inmon.customer_address AS {ADDRESS_VERSIONS}",
    """CREATE TABLE inmon.sales_order AS
       SELECT order_id, customer_unique_id, order_status,
              order_purchase_timestamp AS purchased_at
       FROM stg_orders""",
    """CREATE TABLE inmon.order_item AS
       SELECT order_id, order_item_id, product_id, price, freight_value FROM stg_items""",
    """CREATE TABLE inmon.product AS
       SELECT product_id, product_category_name AS category_name, product_weight_g AS weight_g
       FROM stg_products""",
    """CREATE TABLE inmon.category AS
       SELECT product_category_name AS category_name,
              product_category_name_english AS category_name_english
       FROM stg_categories""",
    """CREATE TABLE inmon.payment AS
       SELECT order_id, payment_sequential, payment_type, payment_installments, payment_value
       FROM stg_payments""",
]

# The dependent data mart: the same star as Kimball's, but built from the warehouse, never
# from the sources. In Inmon's design users query marts like this one.
INMON_MART_BUILD = [
    "CREATE SCHEMA inmon_mart",
    """CREATE TABLE inmon_mart.dim_customer AS
       SELECT row_number() OVER (ORDER BY customer_unique_id, valid_from) AS customer_key,
              customer_unique_id, zip_code_prefix, city, state, valid_from, valid_to,
              valid_to = TIMESTAMP '9999-12-31 00:00:00' AS is_current
       FROM inmon.customer_address""",
    """CREATE TABLE inmon_mart.dim_product AS
       SELECT row_number() OVER (ORDER BY p.product_id) AS product_key, p.product_id,
              coalesce(c.category_name_english, p.category_name, 'unknown') AS category,
              p.weight_g
       FROM inmon.product p LEFT JOIN inmon.category c ON c.category_name = p.category_name""",
    """CREATE TABLE inmon_mart.fact_order_item AS
       SELECT CAST(strftime(o.purchased_at, '%Y%m%d') AS INTEGER) AS date_key,
              c.customer_key, p.product_key, o.order_id, i.order_item_id,
              i.price, i.freight_value
       FROM inmon.order_item i
       JOIN inmon.sales_order o ON o.order_id = i.order_id
       JOIN inmon_mart.dim_customer c ON c.customer_unique_id = o.customer_unique_id
            AND o.purchased_at >= c.valid_from AND o.purchased_at < c.valid_to
       JOIN inmon_mart.dim_product p ON p.product_id = i.product_id""",
]

# ---------------------------------------------------------------------------------------------
# 4. Data Vault: hubs, links, satellites, loaded insert-only in batches.
# ---------------------------------------------------------------------------------------------


def hk(*columns: str) -> str:
    """SQL for a hash key: md5 of the business key(s), cleaned and joined with '||'.

    hk("customer_unique_id") gives md5(upper(trim(CAST(customer_unique_id AS VARCHAR)))).
    Cleaning (trim the spaces, upper case) makes ' 2c45ab ' and '2C45AB' the same key.
    """
    parts = [f"upper(trim(CAST({c} AS VARCHAR)))" for c in columns]
    return "md5(" + " || '||' || ".join(parts) + ")"


def hash_diff(*columns: str) -> str:
    """SQL for a hash diff: md5 of all descriptive columns, a NULL written as ''."""
    parts = [f"coalesce(CAST({c} AS VARCHAR), '')" for c in columns]
    return "md5(" + " || '||' || ".join(parts) + ")"


DV_CREATE = [
    "CREATE SCHEMA dv",
    # Hubs: one row per business key, ever. The hash key, the key itself, when it was first
    # seen and by which system.
    """CREATE TABLE dv.hub_customer (hk_customer VARCHAR PRIMARY KEY,
           customer_unique_id VARCHAR, load_dts TIMESTAMP, record_source VARCHAR)""",
    """CREATE TABLE dv.hub_order (hk_order VARCHAR PRIMARY KEY, order_id VARCHAR,
           load_dts TIMESTAMP, record_source VARCHAR)""",
    """CREATE TABLE dv.hub_product (hk_product VARCHAR PRIMARY KEY, product_id VARCHAR,
           load_dts TIMESTAMP, record_source VARCHAR)""",
    # Links: one row per relationship between hubs. An order item links an order and a product;
    # order_item_id (1, 2, 3 inside the order) is part of what makes the link row unique.
    """CREATE TABLE dv.link_order_customer (hk_order_customer VARCHAR PRIMARY KEY,
           hk_order VARCHAR, hk_customer VARCHAR, load_dts TIMESTAMP, record_source VARCHAR)""",
    """CREATE TABLE dv.link_order_item (hk_order_item VARCHAR PRIMARY KEY, hk_order VARCHAR,
           hk_product VARCHAR, order_item_id INTEGER, load_dts TIMESTAMP, record_source VARCHAR)""",
    # Satellites: the descriptions, with history. Key = (parent hash key, load date). Rows are
    # only ever inserted.
    """CREATE TABLE dv.sat_customer_address (hk_customer VARCHAR, load_dts TIMESTAMP,
           record_source VARCHAR, hash_diff VARCHAR, zip_code_prefix VARCHAR, city VARCHAR,
           state VARCHAR, PRIMARY KEY (hk_customer, load_dts))""",
    """CREATE TABLE dv.sat_order (hk_order VARCHAR, load_dts TIMESTAMP, record_source VARCHAR,
           hash_diff VARCHAR, order_status VARCHAR, purchased_at TIMESTAMP,
           PRIMARY KEY (hk_order, load_dts))""",
    """CREATE TABLE dv.sat_order_item (hk_order_item VARCHAR, load_dts TIMESTAMP,
           record_source VARCHAR, hash_diff VARCHAR, price DOUBLE, freight_value DOUBLE,
           PRIMARY KEY (hk_order_item, load_dts))""",
    """CREATE TABLE dv.sat_product (hk_product VARCHAR, load_dts TIMESTAMP, record_source VARCHAR,
           hash_diff VARCHAR, category_name VARCHAR, weight_g INTEGER,
           PRIMARY KEY (hk_product, load_dts))""",
    # An order can have several payments at once (payment_sequential 1, 2, ...): a
    # "multi-active" satellite, whose key adds that number.
    """CREATE TABLE dv.sat_order_payment (hk_order VARCHAR, payment_sequential INTEGER,
           load_dts TIMESTAMP, record_source VARCHAR, hash_diff VARCHAR, payment_type VARCHAR,
           payment_installments INTEGER, payment_value DOUBLE,
           PRIMARY KEY (hk_order, payment_sequential, load_dts))""",
    # A reference table: a small code list that does not need a hub.
    """CREATE TABLE dv.ref_category AS
       SELECT product_category_name AS category_name,
              product_category_name_english AS category_name_english
       FROM stg_categories""",
]


def insert_hub(table: str, hash_key: str, key: str, source_view: str, ts: str, source: str) -> str:
    """SQL that adds the business keys of a batch that the hub does not know yet.

    The first time a key is seen wins its load date: min(ts). Keys already in the hub are
    skipped (NOT EXISTS), which is what makes a second run of the same batch add nothing.
    """
    # Every column of the batch is written b.column: inside the NOT EXISTS, a bare
    # customer_unique_id would mean the HUB's column of that name, and the test would always
    # find a row (a first version of this script made that mistake and kept 4 people of 390).
    return f"""INSERT INTO dv.{table}
        SELECT {hk("b." + key)}, b.{key}, min(b.{ts}), '{source}' FROM {source_view} b
        WHERE NOT EXISTS (SELECT 1 FROM dv.{table} h WHERE h.{hash_key} = {hk("b." + key)})
        GROUP BY b.{key}"""


def insert_satellite(table, parent, parent_sql, columns, source_view, ts, source, extra_key=None):
    """SQL that adds a satellite row only where something changed.

    In:  the satellite's name, its parent hash key column and the SQL that computes it, the
         descriptive columns as (name in the satellite, SQL in the batch), the batch view, the
         load-date expression, the record source, and an optional extra key column (for the
         multi-active payments).
    Out: one INSERT statement. Inside the batch, a row is kept when its hash diff differs from
         the previous row of the same key (lag); the first row of a key in the batch is
         compared with the newest row already stored. Equal hash diff = no change = no row.
    """
    names = [n for n, _ in columns]
    exprs = [e for _, e in columns]
    key_cols = [parent] + ([extra_key[0]] if extra_key else [])
    key_exprs = [f"{parent_sql} AS {parent}"] + (
        [f"{extra_key[1]} AS {extra_key[0]}"] if extra_key else []
    )
    partition = ", ".join(key_cols)
    join = " AND ".join(f"l.{k} = n.{k}" for k in key_cols)
    return f"""INSERT INTO dv.{table} ({partition}, load_dts, record_source, hash_diff, {", ".join(names)})
        WITH incoming AS (
            SELECT DISTINCT {", ".join(key_exprs)}, {ts} AS load_dts,
                   {hash_diff(*exprs)} AS hash_diff,
                   {", ".join(f"{e} AS {n}" for n, e in columns)}
            FROM {source_view}
        ), numbered AS (
            SELECT *, lag(hash_diff) OVER (PARTITION BY {partition} ORDER BY load_dts) AS before
            FROM incoming
        ), latest AS (
            SELECT DISTINCT ON ({partition}) {partition}, hash_diff
            FROM dv.{table} ORDER BY {partition}, load_dts DESC
        )
        SELECT {", ".join("n." + k for k in key_cols)}, n.load_dts, '{source}', n.hash_diff,
               {", ".join("n." + c for c in names)}
        FROM numbered n LEFT JOIN latest l ON {join}
        WHERE coalesce(n.before, l.hash_diff) IS DISTINCT FROM n.hash_diff"""


def dv_batch_statements() -> list[str]:
    """The statements that load ONE batch (the views b_orders, b_items, b_payments, b_products).

    Each statement reads the batch and only its own target table: hubs, links and satellites
    could run side by side in any order, because a hash key is computed from the business key,
    never looked up.
    """
    ts = "order_purchase_timestamp"
    return [
        insert_hub(
            "hub_customer", "hk_customer", "customer_unique_id", "b_orders", ts, "shop.orders"
        ),
        insert_hub("hub_order", "hk_order", "order_id", "b_orders", ts, "shop.orders"),
        insert_hub(
            "hub_product", "hk_product", "product_id", "b_products", "first_ts", "shop.products"
        ),
        f"""INSERT INTO dv.link_order_customer
            SELECT {hk("b.order_id", "b.customer_unique_id")}, {hk("b.order_id")},
                   {hk("b.customer_unique_id")}, min(b.{ts}), 'shop.orders' FROM b_orders b
            WHERE NOT EXISTS (SELECT 1 FROM dv.link_order_customer l
                    WHERE l.hk_order_customer = {hk("b.order_id", "b.customer_unique_id")})
            GROUP BY b.order_id, b.customer_unique_id""",
        f"""INSERT INTO dv.link_order_item
            SELECT {hk("b.order_id", "b.order_item_id", "b.product_id")}, {hk("b.order_id")},
                   {hk("b.product_id")}, b.order_item_id, min(b.{ts}), 'shop.order_items'
            FROM b_items b
            WHERE NOT EXISTS (SELECT 1 FROM dv.link_order_item l
                    WHERE l.hk_order_item = {hk("b.order_id", "b.order_item_id", "b.product_id")})
            GROUP BY b.order_id, b.order_item_id, b.product_id""",
        insert_satellite(
            "sat_customer_address",
            "hk_customer",
            hk("customer_unique_id"),
            [
                ("zip_code_prefix", "customer_zip_code_prefix"),
                ("city", "customer_city"),
                ("state", "customer_state"),
            ],
            "b_orders",
            ts,
            "shop.orders",
        ),
        insert_satellite(
            "sat_order",
            "hk_order",
            hk("order_id"),
            [("order_status", "order_status"), ("purchased_at", ts)],
            "b_orders",
            ts,
            "shop.orders",
        ),
        insert_satellite(
            "sat_order_item",
            "hk_order_item",
            hk("order_id", "order_item_id", "product_id"),
            [("price", "price"), ("freight_value", "freight_value")],
            "b_items",
            ts,
            "shop.order_items",
        ),
        insert_satellite(
            "sat_product",
            "hk_product",
            hk("product_id"),
            [("category_name", "product_category_name"), ("weight_g", "product_weight_g")],
            "b_products",
            "first_ts",
            "shop.products",
        ),
        insert_satellite(
            "sat_order_payment",
            "hk_order",
            hk("order_id"),
            [
                ("payment_type", "payment_type"),
                ("payment_installments", "payment_installments"),
                ("payment_value", "payment_value"),
            ],
            "b_payments",
            ts,
            "shop.order_payments",
            extra_key=("payment_sequential", "payment_sequential"),
        ),
    ]


def load_dv_month(runner: Runner, month: str) -> int:
    """Load one month of the slice into the vault; return the number of rows inserted.

    The batch views pick the orders bought in that month, their items, payments and products.
    A product's load date is the first order of the month that sold it.
    """
    con = runner.con
    con.execute(f"""CREATE OR REPLACE TEMP VIEW b_orders AS SELECT * FROM stg_orders
                    WHERE strftime(order_purchase_timestamp, '%Y-%m') = '{month}'""")
    con.execute("""CREATE OR REPLACE TEMP VIEW b_items AS
                   SELECT i.*, o.order_purchase_timestamp FROM stg_items i
                   JOIN b_orders o USING (order_id)""")
    con.execute("""CREATE OR REPLACE TEMP VIEW b_payments AS
                   SELECT y.*, o.order_purchase_timestamp FROM stg_payments y
                   JOIN b_orders o USING (order_id)""")
    con.execute("""CREATE OR REPLACE TEMP VIEW b_products AS
                   SELECT p.*, f.first_ts FROM stg_products p
                   JOIN (SELECT product_id, min(order_purchase_timestamp) AS first_ts
                         FROM b_items GROUP BY product_id) f USING (product_id)""")
    return sum(runner.run("dv", sql) for sql in dv_batch_statements())


# ---------------------------------------------------------------------------------------------
# 5. The same two questions, written against each model.
# ---------------------------------------------------------------------------------------------

# Question 1 (history): revenue of the items per customer state AT THE TIME OF THE ORDER.
# Question 2 (now and products): the five categories with the most revenue, counting the
# orders of the people who live in the state of São Paulo (SP) TODAY.
QUESTIONS = {
    ("Q1", "kimball"): """
SELECT c.state, sum(f.price) AS revenue
FROM kimball.fact_order_item f
JOIN kimball.dim_customer c ON c.customer_key = f.customer_key
GROUP BY c.state
ORDER BY revenue DESC, c.state""",
    ("Q1", "inmon"): """
SELECT a.state, sum(i.price) AS revenue
FROM inmon.order_item i
JOIN inmon.sales_order o ON o.order_id = i.order_id
JOIN inmon.customer_address a ON a.customer_unique_id = o.customer_unique_id
     AND o.purchased_at >= a.valid_from AND o.purchased_at < a.valid_to
GROUP BY a.state
ORDER BY revenue DESC, a.state""",
    ("Q1", "dv"): """
WITH address AS (
    SELECT hk_customer, state, load_dts AS valid_from,
           lead(load_dts, 1, TIMESTAMP '9999-12-31') OVER (
               PARTITION BY hk_customer ORDER BY load_dts) AS valid_to
    FROM dv.sat_customer_address
)
SELECT a.state, sum(si.price) AS revenue
FROM dv.link_order_item li
JOIN dv.sat_order_item si ON si.hk_order_item = li.hk_order_item
JOIN dv.link_order_customer lc ON lc.hk_order = li.hk_order
JOIN dv.sat_order so ON so.hk_order = li.hk_order
JOIN address a ON a.hk_customer = lc.hk_customer
     AND so.purchased_at >= a.valid_from AND so.purchased_at < a.valid_to
GROUP BY a.state
ORDER BY revenue DESC, a.state""",
    ("Q2", "kimball"): """
SELECT p.category, sum(f.price) AS revenue
FROM kimball.fact_order_item f
JOIN kimball.dim_customer c ON c.customer_key = f.customer_key
JOIN kimball.dim_customer now ON now.customer_unique_id = c.customer_unique_id
     AND now.is_current
JOIN kimball.dim_product p ON p.product_key = f.product_key
WHERE now.state = 'SP'
GROUP BY p.category
ORDER BY revenue DESC, p.category
LIMIT 5""",
    ("Q2", "inmon"): """
SELECT coalesce(c.category_name_english, p.category_name, 'unknown') AS category,
       sum(i.price) AS revenue
FROM inmon.order_item i
JOIN inmon.sales_order o ON o.order_id = i.order_id
JOIN inmon.customer_address now ON now.customer_unique_id = o.customer_unique_id
     AND now.valid_to = TIMESTAMP '9999-12-31'
JOIN inmon.product p ON p.product_id = i.product_id
LEFT JOIN inmon.category c ON c.category_name = p.category_name
WHERE now.state = 'SP'
GROUP BY 1
ORDER BY revenue DESC, category
LIMIT 5""",
    ("Q2", "dv"): """
WITH now AS (
    SELECT DISTINCT ON (hk_customer) hk_customer, state
    FROM dv.sat_customer_address ORDER BY hk_customer, load_dts DESC
), product AS (
    SELECT DISTINCT ON (hk_product) hk_product, category_name
    FROM dv.sat_product ORDER BY hk_product, load_dts DESC
)
SELECT coalesce(r.category_name_english, p.category_name, 'unknown') AS category,
       sum(si.price) AS revenue
FROM dv.link_order_item li
JOIN dv.sat_order_item si ON si.hk_order_item = li.hk_order_item
JOIN dv.link_order_customer lc ON lc.hk_order = li.hk_order
JOIN now n ON n.hk_customer = lc.hk_customer
JOIN product p ON p.hk_product = li.hk_product
LEFT JOIN dv.ref_category r ON r.category_name = p.category_name
WHERE n.state = 'SP'
GROUP BY 1
ORDER BY revenue DESC, category
LIMIT 5""",
}

MODELS = ["kimball", "inmon", "dv"]


def shape(sql: str) -> tuple[int, int, int]:
    """Count the lines (not empty), the JOINs and the tables named in one query."""
    lines = len([line for line in sql.strip().splitlines() if line.strip()])
    joins = len(re.findall(r"\bJOIN\b", sql))
    tables = len(set(re.findall(r"\b(?:kimball|inmon|dv)\.\w+", sql)))
    return lines, joins, tables


def answer(con, sql: str) -> list[tuple]:
    """Run a query and round the money to cents, so that the three models can be compared."""
    return [(r[0], round(r[1], 2)) for r in con.execute(sql).fetchall()]


def ask_all(con, label: str) -> None:
    """Run both questions on all three models, check that the answers agree, print them."""
    for q in ("Q1", "Q2"):
        answers = {m: answer(con, QUESTIONS[(q, m)]) for m in MODELS}
        same = answers["kimball"] == answers["inmon"] == answers["dv"]
        shown = ", ".join(f"{k} {v:,.2f}" for k, v in answers["kimball"][:5])
        print(f"  {label} {q} (same in all three: {same}): {shown}")


def median_ms(con, sql: str, runs: int) -> float:
    """Run a query `runs` times and return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        con.execute(sql).fetchall()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def model_size(con, schema: str) -> tuple[int, int, str]:
    """Count the tables of one DuckDB schema and the rows in all of them together.

    Out: (number of tables, rows in all of them, a short list "table rows, table rows").
    """
    tables = [
        r[0]
        for r in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = ? "
            "AND table_type = 'BASE TABLE' ORDER BY table_name",
            [schema],
        ).fetchall()
    ]
    counts = {t: con.execute(f"SELECT count(*) FROM {schema}.{t}").fetchone()[0] for t in tables}
    listing = ", ".join(f"{t} {n:,}" for t, n in counts.items())
    return len(tables), sum(counts.values()), listing


# ---------------------------------------------------------------------------------------------
# 7. Two changes: a new source, and a customer who moves.
# ---------------------------------------------------------------------------------------------


def make_crm(con, seed: int = 138) -> pd.DataFrame:
    """Make up the loyalty app's data: a tier for about 3 people in 10, and 3 people that the
    shop has never seen (they joined the app but have not ordered yet).

    The tiers are random (seed 138), not real Olist data. All rows reach the warehouse on
    2018-10-18, the day after the last order of the shop.
    """
    rng = random.Random(seed)
    people = [
        r[0]
        for r in con.execute("SELECT customer_unique_id FROM inmon.customer ORDER BY 1").fetchall()
    ]
    rows = [(p, rng.choice(["bronze", "silver", "gold"])) for p in people if rng.random() < 0.3]
    rows += [(f"crm-only-{n}", "bronze") for n in (1, 2, 3)]
    crm = pd.DataFrame(rows, columns=["customer_unique_id", "loyalty_tier"])
    crm["load_dts"] = pd.Timestamp("2018-10-18 00:00:00")
    return crm


NEW_SOURCE = {
    # Kimball: the dimension gets a new column, and every version of every app user is updated
    # in place (type 1). App users without an order become dimension rows of their own.
    "kimball": [
        "ALTER TABLE kimball.dim_customer ADD COLUMN loyalty_tier VARCHAR",
        """UPDATE kimball.dim_customer d SET loyalty_tier = s.loyalty_tier FROM stg_crm s
           WHERE s.customer_unique_id = d.customer_unique_id""",
        """INSERT INTO kimball.dim_customer (customer_key, customer_unique_id, valid_from,
               valid_to, is_current, loyalty_tier)
           SELECT (SELECT max(customer_key) FROM kimball.dim_customer)
                      + row_number() OVER (ORDER BY s.customer_unique_id),
                  s.customer_unique_id, s.load_dts, TIMESTAMP '9999-12-31', true, s.loyalty_tier
           FROM stg_crm s WHERE NOT EXISTS (SELECT 1 FROM kimball.dim_customer d
                                            WHERE d.customer_unique_id = s.customer_unique_id)""",
    ],
    # Inmon: the new facts get a new table (a tier depends on the person only, so 3NF puts it
    # next to the customer). The new people must be added to the customer table first, because
    # the warehouse is integrated: every person exists once. Then the mart is changed like
    # Kimball's star.
    "inmon": [
        """INSERT INTO inmon.customer
           SELECT customer_unique_id, load_dts FROM stg_crm s
           WHERE NOT EXISTS (SELECT 1 FROM inmon.customer c
                             WHERE c.customer_unique_id = s.customer_unique_id)""",
        """CREATE TABLE inmon.customer_loyalty (customer_unique_id VARCHAR PRIMARY KEY,
               loyalty_tier VARCHAR, valid_from TIMESTAMP)""",
        "INSERT INTO inmon.customer_loyalty SELECT customer_unique_id, loyalty_tier, load_dts FROM stg_crm",
        "ALTER TABLE inmon_mart.dim_customer ADD COLUMN loyalty_tier VARCHAR",
        """UPDATE inmon_mart.dim_customer d SET loyalty_tier = s.loyalty_tier
           FROM inmon.customer_loyalty s WHERE s.customer_unique_id = d.customer_unique_id""",
        """INSERT INTO inmon_mart.dim_customer (customer_key, customer_unique_id, valid_from,
               valid_to, is_current, loyalty_tier)
           SELECT (SELECT max(customer_key) FROM inmon_mart.dim_customer)
                      + row_number() OVER (ORDER BY s.customer_unique_id),
                  s.customer_unique_id, s.valid_from, TIMESTAMP '9999-12-31', true, s.loyalty_tier
           FROM inmon.customer_loyalty s
           WHERE NOT EXISTS (SELECT 1 FROM inmon_mart.dim_customer d
                             WHERE d.customer_unique_id = s.customer_unique_id)""",
    ],
    # Data Vault: a new satellite on the existing hub, with its own record source. New people
    # are new hub rows. Nothing that exists is touched.
    "dv": [
        """CREATE TABLE dv.sat_customer_crm (hk_customer VARCHAR, load_dts TIMESTAMP,
               record_source VARCHAR, hash_diff VARCHAR, loyalty_tier VARCHAR,
               PRIMARY KEY (hk_customer, load_dts))""",
        insert_hub(
            "hub_customer",
            "hk_customer",
            "customer_unique_id",
            "stg_crm",
            "load_dts",
            "crm.loyalty",
        ),
        f"""INSERT INTO dv.sat_customer_crm
            SELECT {hk("customer_unique_id")}, load_dts, 'crm.loyalty', {hash_diff("loyalty_tier")},
                   loyalty_tier FROM stg_crm""",
    ],
}


def move_statements(person: str) -> dict[str, list[str]]:
    """The statements that record one made-up move: `person` moves to Campinas, SP, on
    2018-10-20 at 09:00, as the loyalty app reports.
    """
    when = "TIMESTAMP '2018-10-20 09:00:00'"
    new = "'13010', 'campinas', 'SP'"
    return {
        # Type 2 in the star: close the current version (UPDATE), add the new one (INSERT).
        "kimball": [
            f"""UPDATE kimball.dim_customer SET valid_to = {when}, is_current = false
                WHERE customer_unique_id = '{person}' AND is_current""",
            f"""INSERT INTO kimball.dim_customer
                SELECT (SELECT max(customer_key) FROM kimball.dim_customer) + 1, '{person}',
                       {new}, {when}, TIMESTAMP '9999-12-31', true, loyalty_tier
                FROM kimball.dim_customer WHERE customer_unique_id = '{person}'
                ORDER BY valid_from DESC LIMIT 1""",
        ],
        # The same in the warehouse's history table, and again in the mart built from it.
        "inmon": [
            f"""UPDATE inmon.customer_address SET valid_to = {when}
                WHERE customer_unique_id = '{person}' AND valid_to = TIMESTAMP '9999-12-31'""",
            f"INSERT INTO inmon.customer_address VALUES ('{person}', {new}, {when}, TIMESTAMP '9999-12-31')",
            f"""UPDATE inmon_mart.dim_customer SET valid_to = {when}, is_current = false
                WHERE customer_unique_id = '{person}' AND is_current""",
            f"""INSERT INTO inmon_mart.dim_customer
                SELECT (SELECT max(customer_key) FROM inmon_mart.dim_customer) + 1, '{person}',
                       {new}, {when}, TIMESTAMP '9999-12-31', true, loyalty_tier
                FROM inmon_mart.dim_customer WHERE customer_unique_id = '{person}'
                ORDER BY valid_from DESC LIMIT 1""",
        ],
        # One new satellite row. No end date to close: the next row's load date is the end.
        "dv": [
            f"""INSERT INTO dv.sat_customer_address
                SELECT {hk(repr(person))}, {when}, 'crm.loyalty',
                       {hash_diff("'13010'", "'campinas'", "'SP'")}, {new}"""
        ],
    }


def summarize(runner: Runner, title: str) -> None:
    """Print, per model, what the recorded statements did, then clear the record."""
    print(f"\n{title}")
    print(
        f"  {'model':<10} {'tables created':>14} {'tables altered':>14} {'rows inserted':>13} {'rows updated':>12}"
    )
    for m in MODELS:
        log = [e for e in runner.log if e[0] == m]
        created = sum(1 for e in log if e[1] == "CREATE")
        altered = sum(1 for e in log if e[1] == "ALTER")
        inserted = sum(e[2] for e in log if e[1] == "INSERT")
        updated = sum(e[2] for e in log if e[1] == "UPDATE")
        print(f"  {m:<10} {created:>14} {altered:>14} {inserted:>13} {updated:>12}")
    runner.log = []


# ---------------------------------------------------------------------------------------------
# main(): everything in order.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    """Read the options, then run steps 1 to 7 of the text at the top, printing as it goes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prefix", default="2c", help="first letters of customer_unique_id")
    parser.add_argument("--runs", type=int, default=7, help="timing runs per query (0 = none)")
    args = parser.parse_args()

    # 1. The slice, from PostgreSQL into DuckDB (in memory).
    frames = read_slice(args.prefix)
    con = duckdb.connect()  # no file name: an in-memory database
    for name, frame in frames.items():
        con.register(f"df_{name}", frame)
        con.execute(f"CREATE TABLE stg_{name} AS SELECT * FROM df_{name}")
    o = frames["orders"]
    print(
        f"Slice '{args.prefix}': {o.customer_unique_id.nunique():,} people, {len(o):,} orders, "
        f"{len(frames['items']):,} items, {len(frames['products']):,} products, "
        f"{len(frames['payments']):,} payments"
    )
    runner = Runner(con)

    # 2 and 3. Kimball's star, Inmon's warehouse and its mart.
    for sql in KIMBALL_BUILD:
        runner.run("kimball", sql)
    for sql in INMON_BUILD + INMON_MART_BUILD:
        runner.run("inmon", sql)
    for table in ("dim_customer", "dim_product", "fact_order_item"):
        diff = con.execute(
            f"SELECT (SELECT count(*) FROM (SELECT * FROM kimball.{table} EXCEPT ALL "
            f"SELECT * FROM inmon_mart.{table})) + (SELECT count(*) FROM (SELECT * FROM "
            f"inmon_mart.{table} EXCEPT ALL SELECT * FROM kimball.{table}))"
        ).fetchone()[0]
        print(f"  Inmon's mart vs Kimball's star, {table}: {diff} rows differ")

    # 4. The vault, month by month.
    for sql in DV_CREATE:
        runner.run("dv", sql)
    months = [
        r[0]
        for r in con.execute(
            "SELECT DISTINCT strftime(order_purchase_timestamp, '%Y-%m') FROM stg_orders ORDER BY 1"
        ).fetchall()
    ]
    start = time.perf_counter()
    inserted = sum(load_dv_month(runner, m) for m in months)
    seconds = time.perf_counter() - start
    again = load_dv_month(runner, months[-1])  # the same batch a second time
    print(
        f"  Data Vault: {len(months)} monthly batches, {inserted:,} rows inserted in {seconds:.1f} s"
    )
    print(f"  loading the last month ({months[-1]}) again inserted {again} rows")
    hub_rows = con.execute("SELECT count(*) FROM dv.hub_customer").fetchone()[0]
    sat_rows = con.execute("SELECT count(*) FROM dv.sat_customer_address").fetchone()[0]
    dim_rows = con.execute("SELECT count(*) FROM kimball.dim_customer").fetchone()[0]
    print(
        f"  people: hub_customer {hub_rows:,} rows; address versions: sat_customer_address "
        f"{sat_rows:,}, dim_customer {dim_rows:,}, inmon.customer_address "
        f"{con.execute('SELECT count(*) FROM inmon.customer_address').fetchone()[0]:,}"
    )
    movers = con.execute(
        "SELECT customer_unique_id, city, state, valid_from FROM kimball.dim_customer "
        "WHERE customer_unique_id IN (SELECT customer_unique_id FROM kimball.dim_customer "
        "GROUP BY 1 HAVING count(DISTINCT state) > 1) ORDER BY 1, valid_from LIMIT 6"
    ).fetchall()
    for m in movers:
        print(f"    a person who moved: {m[0][:8]}... {m[1]}, {m[2]} from {m[3]}")
    # A check that SQL and Python agree on a hash key.
    import hashlib

    sample = o.customer_unique_id.iloc[0]
    in_sql = con.execute(f"SELECT {hk(repr(sample))}").fetchone()[0]
    print(
        f"  hash key of {sample[:8]}...: {in_sql} (Python hashlib agrees: {in_sql == hashlib.md5(sample.upper().encode()).hexdigest()})"
    )

    # 5. Size of each model, the questions, and their shape.
    print("\nThe three models")
    print(f"  {'model':<22} {'tables':>6} {'rows':>9}")
    for schema in ("kimball", "inmon", "inmon_mart", "dv"):
        n_tables, n_rows, listing = model_size(con, schema)
        print(f"  {schema:<22} {n_tables:>6} {n_rows:>9,}   {listing}")
    print("\nThe same two questions")
    ask_all(con, "before the changes:")
    # Question 1 again, but with TODAY's state of each person instead of the state at the
    # time of the order: the states whose revenue changes are the moves that history keeps.
    today = dict(
        answer(
            con,
            """SELECT now.state, sum(f.price) FROM kimball.fact_order_item f
               JOIN kimball.dim_customer c ON c.customer_key = f.customer_key
               JOIN kimball.dim_customer now ON now.customer_unique_id = c.customer_unique_id
                    AND now.is_current GROUP BY now.state""",
        )
    )
    then = dict(answer(con, QUESTIONS[("Q1", "kimball")]))
    changed = sorted(s for s in set(today) | set(then) if today.get(s, 0) != then.get(s, 0))
    shown = ", ".join(f"{s} {then.get(s, 0):,.2f} -> {today.get(s, 0):,.2f}" for s in changed)
    print(f"  Q1 by the state at the time of the order -> by today's state: {shown}")
    print(f"\n  {'query':<12} {'lines':>5} {'joins':>5} {'tables':>6} {'median ms':>10}")
    for q in ("Q1", "Q2"):
        for m in MODELS:
            sql = QUESTIONS[(q, m)]
            lines, joins, tables = shape(sql)
            ms = f"{median_ms(con, sql, args.runs):.2f}" if args.runs else "-"
            print(f"  {q + ' ' + m:<12} {lines:>5} {joins:>5} {tables:>6} {ms:>10}")
    print(
        "\n  JOINs needed to LOAD the item rows: Kimball fact_order_item "
        f"{shape(KIMBALL_BUILD[4])[1]}, Data Vault link_order_item and sat_order_item 0 "
        "(each reads the batch and its own table only)"
    )

    # 6. Drill-across: two facts, one conformed dimension, never joined fact to fact.
    print("\nDrill-across through the conformed date dimension (Kimball)")
    rows = con.execute("""
        WITH items AS (
            SELECT d.year, sum(f.price + f.freight_value) AS items_total
            FROM kimball.fact_order_item f JOIN kimball.dim_date d ON d.date_key = f.date_key
            GROUP BY d.year
        ), paid AS (
            SELECT d.year, sum(p.payment_value) AS paid_total
            FROM kimball.fact_payment p JOIN kimball.dim_date d ON d.date_key = p.date_key
            GROUP BY d.year
        )
        SELECT year, items_total, paid_total FROM items FULL JOIN paid USING (year) ORDER BY year
    """).fetchall()
    for year, items_total, paid_total in rows:
        print(
            f"  {year}: items + freight {items_total or 0:>12,.2f}   paid {paid_total or 0:>12,.2f}"
        )
    wrong = con.execute("""
        SELECT sum(f.price + f.freight_value) FROM kimball.fact_order_item f
        JOIN kimball.fact_payment p ON p.order_id = f.order_id""").fetchone()[0]
    print(
        f"  joining the two facts directly on order_id instead: items + freight = {wrong:,.2f} (fan-out)"
    )

    # 7. The changes.
    crm = make_crm(con)
    con.register("df_crm", crm)
    con.execute("CREATE TABLE stg_crm AS SELECT * FROM df_crm")
    print(
        f"\nA new source: the loyalty app sends {len(crm)} people with a tier (3 of them unknown to the shop)"
    )
    runner.recording = True
    for m in MODELS:
        for sql in NEW_SOURCE[m]:
            runner.run(m, sql)
    summarize(runner, "What the new source changed (tables created/altered, rows inserted/updated)")

    # The mover: the first app user (by id) who does not live in SP now.
    person = con.execute("""
        SELECT d.customer_unique_id FROM kimball.dim_customer d JOIN stg_crm s USING (customer_unique_id)
        WHERE d.is_current AND d.state IS NOT NULL AND d.state <> 'SP' ORDER BY 1 LIMIT 1""").fetchone()[
        0
    ]
    before = con.execute(
        f"SELECT city, state FROM kimball.dim_customer WHERE customer_unique_id = '{person}' AND is_current"
    ).fetchone()
    print(
        f"\nA customer moves: {person[:8]}... from {before[0]}, {before[1]} to campinas, SP on 2018-10-20"
    )
    for m, statements in move_statements(person).items():
        for sql in statements:
            runner.run(m, sql)
    summarize(runner, "What the move changed")
    runner.recording = False
    print()
    ask_all(con, "after the changes:")


if __name__ == "__main__":
    main()
