"""Build the shop's star schema: one table of order items in the middle, four tables around it.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python -m orbit.star.build

It takes a few seconds, prints how many rows each table got, and can be run again at any
time: every run builds the same tables from the shop's own tables. To undo everything:

    docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA star CASCADE;"

(That deletes the whole schema star, also the tables that later modules add to it. The
shop's nine tables in the schema public are never touched: this script only reads them.)

What this script does, all inside ONE transaction (all of it is saved, or nothing):
    1. It makes the schema star if it is missing, and deletes the six tables of this module if
       they exist, so that a second run starts from the same place as the first.
    2. Staging: it gathers what the shop knows about each order (who, status, how it was paid,
       its dates) and about each person (the address of their latest order) into two staging
       tables, which are deleted again when the transaction ends.
    3. Dimensions: it fills the five tables that describe: dim_customer (one row per person),
       dim_product (with the English category name), dim_seller, dim_date (a calendar of every
       day of the years in the data, with weekdays, ISO weeks, Brazil's holidays and the
       shop's big days such as Black Friday) and
       dim_order_profile (a junk dimension: every combination of status and payment that
       occurs).
    4. The fact table: fact_order_items, one row per item of an order (112,650 rows), with the
       numbers (price, freight) and a key to each dimension.
    5. Checks: the star must agree with the shop: as many items, the same money to the cent,
       one row per person, product and seller. If anything disagrees, it raises an error, and
       the transaction is rolled back, so the old tables stay as they were.
    6. It commits, and prints the row counts, the sizes and the time.

Words used below:
    schema            a named folder of tables inside one database. The shop's tables live in
                      the schema public; ours live in star, so a table is named
                      star.dim_customer. Like two drawers of the same cupboard.
    star schema       a fact table in the middle and dimension tables around it, each joined
                      to the middle by one key. Drawn, it looks like a star.
    fact table        the table of events, with the numbers to add up (here, one row per order
                      item, with its price and freight)
    dimension table   a table that describes the events: who, what, from whom, when. Reports
                      filter and group by its columns ("revenue per category per month").
    grain             what one row of a table stands for. Here: one item of one order, the
                      choice of 'Grain, facts and dimensions'.
    degenerate dimension   a dimension that has only its key and no table of its own: order_id
                      sits in the fact table, because everything else about the order went
                      into the other dimensions.
    junk dimension    one small table that holds the combinations of several small flags and
                      codes (status, payment types, paid in installments) instead of a tiny
                      table for each, or long text columns repeated on every fact row.
    staging table     a table where source data is gathered and cleaned on its way into the
                      model; used by several later steps, then thrown away (here: deleted at
                      the end of the transaction, ON COMMIT DROP)
    natural key       a key that comes from the source system, such as Olist's product_id.
                      This first build uses natural keys; the page 'Keys' replaces them with
                      keys under our own control.
    date key          the whole number YYYYMMDD of a day, such as 20171124 for 24 November
                      2017: readable, sortable, and the same in every build
    idempotent        running it twice leaves the same result as running it once
"""

import argparse
import time
from datetime import date, timedelta

# The tables this module owns, in the order they are deleted: the fact table first, because
# it points to the others. A later module (for example the one of 'History: slowly changing
# dimensions') owns its own tables and never deletes these.
TABLES = (
    "fact_order_items",
    "dim_order_profile",
    "dim_date",
    "dim_seller",
    "dim_product",
    "dim_customer",
)

# Brazil's national holidays with a fixed date in the years of the data (2016 to 2018), from
# Brazilian federal law: Lei 662/1949 as rewritten by Lei 10.607/2002 (1 January, 21 April,
# 1 May, 7 September, 2 November, 15 November, 25 December) and Lei 6.802/1980 (12 October).
# Not here: 20 November, which Lei 14.759 made a national holiday only in December 2023.
NATIONAL_HOLIDAYS = (
    (1, 1, "New Year's Day"),
    (4, 21, "Tiradentes Day"),
    (5, 1, "Labor Day"),
    (9, 7, "Independence Day"),
    (10, 12, "Our Lady of Aparecida"),
    (11, 2, "All Souls' Day"),
    (11, 15, "Republic Day"),
    (12, 25, "Christmas Day"),
)


def date_key(day: date) -> int:
    """Turn a day into its date key, the whole number YYYYMMDD.

    In:  a date, such as date(2017, 11, 24).
    Out: 20171124. The SQL below makes the same number with to_char(day, 'YYYYMMDD')::int.
    """
    return day.year * 10_000 + day.month * 100 + day.day


def easter_sunday(year: int) -> date:
    """The date of Easter Sunday in a year of the Gregorian calendar (the one we use).

    In:  a year, such as 2017.
    Out: the date, such as date(2017, 4, 16).
    Easter is the first Sunday after the first full moon of spring, by the church's tables.
    This is the "anonymous Gregorian algorithm" (Meeus, Jones, Butcher), only whole-number
    arithmetic: // divides and drops the remainder, % keeps only the remainder.
    """
    a = year % 19  # where the year sits in the 19-year cycle of the moon
    b, c = divmod(year, 100)  # the century, and the year inside it
    d, e = divmod(b, 4)  # leap-year corrections of the centuries
    f = (b + 8) // 25
    g = (b - f + 1) // 3  # correction of the moon's cycle
    h = (19 * a + b - d - g + 15) % 30  # days from 21 March to the full moon, roughly
    i, k = divmod(c, 4)
    weekday_shift = (32 + 2 * e + 2 * i - h - k) % 7  # days from the full moon to Sunday
    m = (a + 11 * h + 22 * weekday_shift) // 451
    month, day = divmod(h + weekday_shift - 7 * m + 114, 31)
    return date(year, month, day + 1)


def black_friday(year: int) -> date:
    """The day after the fourth Thursday of November (Thanksgiving in the United States).

    In:  a year. Out: the date, such as date(2017, 11, 24).
    """
    first = date(year, 11, 1)
    first_thursday = 1 + (3 - first.weekday()) % 7  # weekday(): Monday 0 ... Thursday 3
    return date(year, 11, first_thursday + 21 + 1)


def special_days(first_year: int, last_year: int) -> list[tuple[date, str | None, str | None]]:
    """Every holiday and shop event of the years first_year to last_year, both included.

    In:  two years, such as 2016 and 2018.
    Out: a list of (day, holiday name or None, shop event name or None), sorted by day.
    - Holidays: the eight national ones above, and Good Friday (two days before Easter). Good
      Friday is not a national holiday: Lei 9.093/1995 lets each city declare up to four
      religious holidays, "including Good Friday", and most cities do; we mark it, as most
      of the country stops.
    - Shop events: days that change sales but are not holidays: Carnival Monday and Tuesday
      (48 and 47 days before Easter; not a national holiday by law, but most of the country
      stops) and Black Friday.
    """
    days: list[tuple[date, str | None, str | None]] = []
    for year in range(first_year, last_year + 1):
        for month, day, name in NATIONAL_HOLIDAYS:
            days.append((date(year, month, day), name, None))
        easter = easter_sunday(year)
        days.append((easter - timedelta(days=2), "Good Friday", None))
        days.append((easter - timedelta(days=48), None, "Carnival"))
        days.append((easter - timedelta(days=47), None, "Carnival"))
        days.append((black_friday(year), None, "Black Friday"))
    return sorted(days)


def mark_special_days(conn) -> None:
    """Write the holidays and shop events into star.dim_date (a step of the build).

    In:  a connection on which the step before has filled star.dim_date.
    Out: nothing; the columns holiday_name and shop_event are set on the special days.
    The years come from the calendar itself, so the list always covers the whole calendar.
    """
    first_year, last_year = conn.execute(
        "SELECT min(year), max(year) FROM star.dim_date"
    ).fetchone()
    rows = [
        (holiday, event, date_key(day))
        for day, holiday, event in special_days(first_year, last_year)
    ]
    with conn.cursor() as cursor:
        # executemany: the same UPDATE once for each row of the list, %s filled in safely
        cursor.executemany(
            "UPDATE star.dim_date SET holiday_name = %s, shop_event = %s WHERE date_key = %s",
            rows,
        )


# ---------------------------------------------------------------------------------------------
# The SQL of the build, step by step. Each step is (name, SQL), or (name, a Python function
# that gets the connection) for the one step that needs Python. They run in this order.
# ---------------------------------------------------------------------------------------------

# Step 1: start from the same place every time. CREATE SCHEMA IF NOT EXISTS does nothing when
# the schema is there. DROP TABLE IF EXISTS ... CASCADE deletes our six tables, and CASCADE
# also deletes what depends on them (a view or a foreign key of a later module), which is why
# the later modules must be run again after this one.
STEP_START = f"""
CREATE SCHEMA IF NOT EXISTS star;
DROP TABLE IF EXISTS {", ".join("star." + t for t in TABLES)} CASCADE;
"""

# Step 2a: staging, one row per order (99,441). Everything the model needs to know about an
# order, gathered once, because three later steps use it: the calendar (its first and last
# year), the junk dimension and the fact table.
# - customer_unique_id: the PERSON behind the order. Olist gives a new customer_id to every
#   order, so we look the person up in customers.
# - payment_types: the kinds of payment of the order in one text, in alphabetical order, such
#   as 'credit_card+voucher' (an order can be paid in parts). string_agg(DISTINCT x, '+' ORDER
#   BY x) glues the different values of a group together with '+'.
# - paid_in_installments: true when any payment of the order is split into more than one
#   monthly part (payment_installments > 1).
# One order has no payment row at all: it gets 'none' and false instead of NULL (COALESCE
# takes the first value that is not NULL), so that it still finds its row in the junk
# dimension.
# ON COMMIT DROP: the table is deleted when the transaction ends, so the schema star keeps only
# the finished model. It is TEMPORARY: only this connection sees it. DROP ... IF EXISTS first,
# so that a second build in the same connection (the tests do that) does not fail.
STEP_STAGE_ORDERS = """
DROP TABLE IF EXISTS stg_orders;
CREATE TEMPORARY TABLE stg_orders ON COMMIT DROP AS
WITH payments AS (
    SELECT order_id,
           string_agg(DISTINCT payment_type, '+' ORDER BY payment_type) AS payment_types,
           max(payment_installments) > 1 AS paid_in_installments
    FROM order_payments
    GROUP BY order_id
)
SELECT o.order_id,
       c.customer_unique_id,
       o.order_status,
       COALESCE(p.payment_types, 'none') AS payment_types,
       COALESCE(p.paid_in_installments, false) AS paid_in_installments,
       o.order_purchase_timestamp,
       o.order_delivered_customer_date,
       o.order_estimated_delivery_date,
       c.customer_zip_code_prefix,
       c.customer_city,
       c.customer_state
FROM orders AS o
JOIN customers AS c ON c.customer_id = o.customer_id
LEFT JOIN payments AS p ON p.order_id = o.order_id;
ANALYZE stg_orders;
"""

# Step 2b: staging, one row per person (96,096): the address of the person's LATEST order.
# One person's orders can carry different addresses (39 people ordered from more than one
# state), and a dimension of people can hold one address per person. We keep the newest one,
# and say so; keeping every version with its dates is the job of 'History: slowly changing
# dimensions'.
# DISTINCT ON (customer_unique_id) keeps the first row of each person in the ORDER BY: the
# newest purchase; order_id DESC breaks a tie between two orders of the same second, so that
# every build picks the same row.
STEP_STAGE_CUSTOMERS = """
DROP TABLE IF EXISTS stg_customers;
CREATE TEMPORARY TABLE stg_customers ON COMMIT DROP AS
SELECT DISTINCT ON (customer_unique_id)
       customer_unique_id,
       customer_zip_code_prefix,
       customer_city,
       customer_state
FROM stg_orders
ORDER BY customer_unique_id, order_purchase_timestamp DESC, order_id DESC;
"""

# Step 3a: the customer dimension, one row per person. Its key is the person's id from Olist
# (a natural key, for now).
STEP_DIM_CUSTOMER = """
CREATE TABLE star.dim_customer (
    customer_unique_id text PRIMARY KEY,   -- the person; the same in all their orders
    zip_code_prefix text NOT NULL,         -- text, so that 01037 keeps its leading zero
    city text NOT NULL,
    state text NOT NULL                    -- two letters, such as SP
);
INSERT INTO star.dim_customer
SELECT customer_unique_id, customer_zip_code_prefix, customer_city, customer_state
FROM stg_customers;
"""

# Step 3b: the product dimension. The category name is decided here, once, for every report:
# the English name when the translation table has it; the Portuguese name for the 2 categories
# it lacks (pc_gamer and portateis_cozinha_e_preparadores_de_alimentos, 13 products); and
# 'unknown' for the 610 products without a category. A label instead of NULL, because a
# report that groups by category should show a row named 'unknown', not an empty name.
STEP_DIM_PRODUCT = """
CREATE TABLE star.dim_product (
    product_id text PRIMARY KEY,
    category text NOT NULL,                -- English name, or the rule above
    category_portuguese text,              -- Olist's own name; NULL when there is none
    weight_g integer,                      -- the product's size and weight, as Olist gives them
    length_cm integer,
    height_cm integer,
    width_cm integer,
    photos integer                         -- how many photos its page has
);
INSERT INTO star.dim_product
SELECT p.product_id,
       COALESCE(t.product_category_name_english, p.product_category_name, 'unknown'),
       p.product_category_name,
       p.product_weight_g,
       p.product_length_cm,
       p.product_height_cm,
       p.product_width_cm,
       p.product_photos_qty
FROM products AS p
LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name;
"""

# Step 3c: the seller dimension, a copy of sellers with shorter column names.
STEP_DIM_SELLER = """
CREATE TABLE star.dim_seller (
    seller_id text PRIMARY KEY,
    zip_code_prefix text NOT NULL,
    city text NOT NULL,
    state text NOT NULL
);
INSERT INTO star.dim_seller
SELECT seller_id, seller_zip_code_prefix, seller_city, seller_state
FROM sellers;
"""

# Step 3d: the date dimension, a calendar made by us, not read from the shop: one row for every
# day from 1 January of the first year in the data to 31 December of the last (2016 to 2018:
# 1,096 days). It covers the days with no order too, like the date spine of 'Time, dates and
# missing days', and holds the columns that 'Grain, facts and dimensions' asked for.
# - generate_series(first, last, interval '1 day') returns one row per day. The ends are of
#   type timestamp (without time zone): the shop's times are already on Brasília's clock.
# - to_char(day, 'YYYYMMDD')::int makes the date key; 'FMMonth' and 'FMDay' give the English
#   name of the month and the weekday. FM ("fill mode") removes the spaces to_char would add
#   to make every name nine letters long, so that weekday_name = 'Sunday' matches.
# - extract(isodow ...) numbers the weekdays the ISO way: Monday 1 ... Sunday 7. isoyear and
#   week give the ISO year and week (weeks from Monday to Sunday; 31 December 2018 is in week
#   1 of 2019).
# - holiday_name and shop_event start empty (NULL); the next step, mark_special_days, fills
#   them. is_holiday is a GENERATED column: PostgreSQL computes it from holiday_name itself,
#   so the two can never disagree.
STEP_DIM_DATE = """
CREATE TABLE star.dim_date (
    date_key integer PRIMARY KEY,          -- 20171124
    full_date date NOT NULL UNIQUE,        -- 2017-11-24
    year smallint NOT NULL,
    quarter smallint NOT NULL,             -- 1 to 4
    month smallint NOT NULL,               -- 1 to 12
    month_name text NOT NULL,              -- November
    year_month text NOT NULL,              -- 2017-11, sorts in time order as text
    day_of_month smallint NOT NULL,
    iso_year smallint NOT NULL,            -- the year the ISO week belongs to
    iso_week smallint NOT NULL,            -- 1 to 53
    iso_weekday smallint NOT NULL,         -- Monday 1 ... Sunday 7
    weekday_name text NOT NULL,            -- Friday
    is_weekend boolean NOT NULL,
    holiday_name text,                     -- NULL on an ordinary day
    is_holiday boolean GENERATED ALWAYS AS (holiday_name IS NOT NULL) STORED,
    shop_event text                        -- Carnival, Black Friday; NULL on other days
);
INSERT INTO star.dim_date (date_key, full_date, year, quarter, month, month_name, year_month,
                           day_of_month, iso_year, iso_week, iso_weekday, weekday_name,
                           is_weekend)
WITH bounds AS (
    SELECT date_trunc('year', min(order_purchase_timestamp)) AS first_day,
           date_trunc('year', greatest(max(order_purchase_timestamp),
                                       max(order_delivered_customer_date),
                                       max(order_estimated_delivery_date)))
               + interval '1 year' - interval '1 day' AS last_day
    FROM stg_orders
),
days AS (
    SELECT g.day::date AS d
    FROM bounds, generate_series(bounds.first_day, bounds.last_day, interval '1 day') AS g(day)
)
SELECT to_char(d, 'YYYYMMDD')::int,
       d,
       extract(year FROM d),
       extract(quarter FROM d),
       extract(month FROM d),
       to_char(d, 'FMMonth'),
       to_char(d, 'YYYY-MM'),
       extract(day FROM d),
       extract(isoyear FROM d),
       extract(week FROM d),
       extract(isodow FROM d),
       to_char(d, 'FMDay'),
       extract(isodow FROM d) IN (6, 7)
FROM days;
"""

# Step 3e: the junk dimension. Three small descriptions of an order (its status: 8 values; its
# payment types: 8, counting "none"; installments or not: 2) could make 8 x 8 x 2 = 128
# combinations, but only the 49 that really occur get a row. Each row gets a small number as
# its key, order_profile_key, numbered in alphabetical order of the combination. That number
# is made up by us, so it can change when a new combination appears in the data; the page
# 'Keys' deals with keys that must never change.
STEP_DIM_ORDER_PROFILE = """
CREATE TABLE star.dim_order_profile (
    order_profile_key smallint PRIMARY KEY,
    order_status text NOT NULL,            -- delivered, shipped, canceled, ...
    payment_types text NOT NULL,           -- credit_card, boleto, credit_card+voucher, ...
    paid_in_installments boolean NOT NULL,
    UNIQUE (order_status, payment_types, paid_in_installments)
);
INSERT INTO star.dim_order_profile
SELECT row_number() OVER (ORDER BY order_status, payment_types, paid_in_installments),
       order_status, payment_types, paid_in_installments
FROM (SELECT DISTINCT order_status, payment_types, paid_in_installments FROM stg_orders) AS combos;
"""

# Step 4: the fact table, one row per order item. It holds three kinds of columns:
# - the degenerate dimension: order_id (with order_item_id, the line number in the order);
# - keys to the dimensions: the person, the product, the seller, the order's profile, and
#   three dates, all three pointing to the same calendar dim_date (one table used in three
#   roles). delivered_date_key is NULL for an order that was not delivered;
# - the measures, the numbers to add up: price and freight_value.
# The foreign keys are added in the next step, after the rows are in.
STEP_FACT = """
CREATE TABLE star.fact_order_items (
    order_id text NOT NULL,                -- degenerate dimension: no table of its own
    order_item_id smallint NOT NULL,       -- 1, 2, 3 ... inside the order
    customer_unique_id text NOT NULL,
    product_id text NOT NULL,
    seller_id text NOT NULL,
    order_profile_key smallint NOT NULL,
    purchase_date_key integer NOT NULL,
    estimated_delivery_date_key integer NOT NULL,
    delivered_date_key integer,            -- NULL: not delivered
    price numeric(10, 2) NOT NULL,         -- what the buyer paid for the item, in reais
    freight_value numeric(10, 2) NOT NULL, -- the item's share of the delivery cost
    PRIMARY KEY (order_id, order_item_id)
);
INSERT INTO star.fact_order_items
SELECT i.order_id,
       i.order_item_id,
       o.customer_unique_id,
       i.product_id,
       i.seller_id,
       op.order_profile_key,
       to_char(o.order_purchase_timestamp, 'YYYYMMDD')::int,
       to_char(o.order_estimated_delivery_date, 'YYYYMMDD')::int,
       to_char(o.order_delivered_customer_date, 'YYYYMMDD')::int,  -- NULL stays NULL
       i.price,
       i.freight_value
FROM order_items AS i
JOIN stg_orders AS o ON o.order_id = i.order_id
JOIN star.dim_order_profile AS op
  ON op.order_status = o.order_status
 AND op.payment_types = o.payment_types
 AND op.paid_in_installments = o.paid_in_installments;
"""

# Step 4b: the foreign keys. Each one makes the database refuse a fact row whose key is not in
# its dimension, so a report never loses a fact row in a join. They are added AFTER the
# insert: then PostgreSQL checks all rows of a key in one pass, instead of looking up seven
# dimensions for every one of the 112,650 rows as they arrive. On our server: 1.2 to 1.3 s
# for the insert and the seven keys together, against 3.5 to 3.8 s with the keys declared in
# CREATE TABLE (the page shows how this was measured).
STEP_FACT_KEYS = """
ALTER TABLE star.fact_order_items
    ADD FOREIGN KEY (customer_unique_id) REFERENCES star.dim_customer,
    ADD FOREIGN KEY (product_id) REFERENCES star.dim_product,
    ADD FOREIGN KEY (seller_id) REFERENCES star.dim_seller,
    ADD FOREIGN KEY (order_profile_key) REFERENCES star.dim_order_profile,
    ADD FOREIGN KEY (purchase_date_key) REFERENCES star.dim_date,
    ADD FOREIGN KEY (estimated_delivery_date_key) REFERENCES star.dim_date,
    ADD FOREIGN KEY (delivered_date_key) REFERENCES star.dim_date;
"""

# Step 4c: fresh statistics, so that PostgreSQL plans good queries on the new tables at once
# (the automatic cleaner would do it later; 'Meet the data: load the shop into Postgres').
STEP_ANALYZE = "ANALYZE " + ", ".join("star." + t for t in TABLES) + ";"

STEPS = (
    ("start: schema star, old tables deleted", STEP_START),
    ("staging: one row per order", STEP_STAGE_ORDERS),
    ("staging: one row per person", STEP_STAGE_CUSTOMERS),
    ("dim_customer", STEP_DIM_CUSTOMER),
    ("dim_product", STEP_DIM_PRODUCT),
    ("dim_seller", STEP_DIM_SELLER),
    ("dim_date", STEP_DIM_DATE),
    ("dim_date: holidays and shop events", mark_special_days),
    ("dim_order_profile", STEP_DIM_ORDER_PROFILE),
    ("fact_order_items", STEP_FACT),
    ("fact_order_items: foreign keys", STEP_FACT_KEYS),
    ("statistics", STEP_ANALYZE),
)

# Step 5: the checks. Each is (what, the star's number, the shop's number); the two numbers
# must be equal. They compare the model with the shop's own tables, so a mistake in a join
# (an item lost, or counted twice) cannot pass unseen. Such a check is a reconciliation.
CHECKS = (
    (
        "items",
        "SELECT count(*) FROM star.fact_order_items",
        "SELECT count(*) FROM order_items",
    ),
    (
        "revenue (sum of price)",
        "SELECT sum(price) FROM star.fact_order_items",
        "SELECT sum(price) FROM order_items",
    ),
    (
        "freight (sum of freight_value)",
        "SELECT sum(freight_value) FROM star.fact_order_items",
        "SELECT sum(freight_value) FROM order_items",
    ),
    (
        "orders with items",
        "SELECT count(DISTINCT order_id) FROM star.fact_order_items",
        "SELECT count(DISTINCT order_id) FROM order_items",
    ),
    (
        "people",
        "SELECT count(*) FROM star.dim_customer",
        "SELECT count(DISTINCT customer_unique_id) FROM customers",
    ),
    ("products", "SELECT count(*) FROM star.dim_product", "SELECT count(*) FROM products"),
    ("sellers", "SELECT count(*) FROM star.dim_seller", "SELECT count(*) FROM sellers"),
)


def run_steps(conn, verbose: bool = False) -> None:
    """Run the steps of the build, in order, on an open connection. Nothing is committed here.

    In:  a psycopg connection (its transaction starts at the first command); verbose=True
         prints each step with its time.
    Out: nothing; the tables exist inside the connection's open transaction.
    """
    for name, sql in STEPS:
        started = time.perf_counter()
        if callable(sql):
            sql(conn)  # a step written in Python (mark_special_days)
        else:
            conn.execute(sql)
        if verbose:
            print(f"  {name:<42} {time.perf_counter() - started:6.2f} s")


def check(conn) -> list[tuple[str, object, object]]:
    """Compare the star with the shop, and raise an error if any pair of numbers differs.

    In:  a connection on which run_steps has run.
    Out: the list of (what, star's number, shop's number), all of them equal.
    """
    results = []
    for what, star_sql, shop_sql in CHECKS:
        star_value = conn.execute(star_sql).fetchone()[0]
        shop_value = conn.execute(shop_sql).fetchone()[0]
        results.append((what, star_value, shop_value))
    wrong = [r for r in results if r[1] != r[2]]
    if wrong:
        # An exception inside the transaction: the caller rolls back, nothing is saved.
        raise RuntimeError(f"the star schema does not agree with the shop: {wrong}")
    return results


def row_counts(conn) -> dict[str, int]:
    """Count the rows of each table of this module. In: a connection. Out: {table: rows}."""
    return {t: conn.execute(f"SELECT count(*) FROM star.{t}").fetchone()[0] for t in TABLES}


def table_sizes(conn) -> dict[str, int]:
    """The size on disk of each table with its indexes, in bytes (pg_total_relation_size)."""
    return {
        t: conn.execute(f"SELECT pg_total_relation_size('star.{t}')").fetchone()[0] for t in TABLES
    }


def build(conn, verbose: bool = False) -> dict[str, int]:
    """The whole build on an open connection, WITHOUT the commit: steps, then checks.

    In:  a psycopg connection. The caller decides: commit (main does) or roll back (the tests).
    Out: {table: number of rows}.
    """
    run_steps(conn, verbose=verbose)
    check(conn)
    return row_counts(conn)


def main() -> None:
    """Build the star schema in the shop's database, commit, and print what was built."""
    parser = argparse.ArgumentParser(description="Build the shop's star schema (schema star).")
    parser.parse_args()  # no options; --help explains what the command does

    from orbit.data.shop_db import connect  # here, so that importing this file needs no database

    started = time.perf_counter()
    with connect() as conn:
        print("Building the star schema (one transaction):")
        run_steps(conn, verbose=True)
        for what, star_value, shop_value in check(conn):
            print(f"  check {what:<32} star {star_value:>14,}  shop {shop_value:>14,}  ok")
        counts, sizes = row_counts(conn), table_sizes(conn)
        conn.commit()  # the one moment at which the new tables become visible to everyone
    print(f"\nCommitted in {time.perf_counter() - started:.1f} s. Rows and size on disk:")
    for table in reversed(TABLES):
        print(f"  star.{table:<20} {counts[table]:>9,} rows {sizes[table] / 1e6:8.1f} MB")
    print("\nRun it again at any time: it rebuilds the same tables.")
    print("Modules added by later iterations must then be run again after it.")
    print(
        'Undo: docker exec -it orbit-postgres psql -U orbit -d orbit -c "DROP SCHEMA star CASCADE;"'
    )


if __name__ == "__main__":
    main()
