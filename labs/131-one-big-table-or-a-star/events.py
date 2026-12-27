"""Click events whose fields keep changing: four ways to store them, and what breaks.

Iteration 'One big table or a star?'. Run from the project folder (~/orbit), with the database
container running and the made-up events in the table `events`:

    uv run python -m orbit.data.visits                                 # if `events` is missing
    uv run python labs/131-one-big-table-or-a-star/events.py           # about 2 minutes, 6 GB of memory
    uv run python labs/131-one-big-table-or-a-star/events.py --runs 3  # quicker, rougher

What the script does:
    1. It reads the 2,254,178 made-up events (page views, baskets, checkouts, payments) and
       gives them PROPERTIES, the extra fields that depend on the kind of event and that the
       app team keeps adding. Real: the product of a page view or basket, and the order of a
       payment with its amount, payment type and installments (from order_payments). Made up
       (seeded, so every run is the same): the list of products in the cart at checkout, an
       app version (the app "launches" on 14 May 2018), an experiment on checkout and payment
       (from 1 June), a coupon code at checkout (from 18 June) and, as the field that appears
       during the lab, a delivery option at checkout (from 16 July).
    2. It stores the events in four shapes, first only the events before 16 July (the "first
       load"), in PostgreSQL (schema lab131) and as Parquet files read by DuckDB:
         wide     one column per field, NULL where an event does not have it
         json     the fixed columns, plus one column `props` with the properties as JSON
         nested   (Parquet only) the properties grouped in structs (records inside a row)
                  and lists: checkout.cart is a list, payment.amount a typed field
         eav      entity-attribute-value: one row per (event, field name, value), every
                  value as text, next to a table of the fixed columns
       plus, in Parquet, a fifth: json stored as VARIANT (a binary type for JSON-like data that
       DuckDB splits into typed columns where it can).
    3. The "second load": the events from 16 July on, which bring the new field
       delivery_option. What each shape needs, what fails, and what fails SILENTLY.
    4. The size of each shape, and two typical questions asked of each (median of --runs runs,
       the shapes taking turns), with a check that all shapes give the same answers.

What it leaves behind (the page says how to remove it):
    PostgreSQL: lab131.ev_wide, ev_json, ev_core, ev_eav (about 1.4 GB in all) in the database
    that connect() opens. Files: data/labs/131-one-big-table-or-a-star/events/ (git-ignored).

Words used below:
    property      one extra field of an event, such as the coupon code of a checkout
    JSON          a text format for nested data: {"coupon_code": "VOLTA5", "cart": ["a", "b"]}
    jsonb         PostgreSQL's type for JSON stored parsed, in binary form ('Messy data in SQL')
    struct        a record inside a row: payment = {order_id, amount, payment_type, installments}
    list          several values of the same kind in one cell: cart = ['a', 'b', 'c']
    EAV           entity-attribute-value: a table of (which thing, which field, which value)
    seed          the starting number of a random generator: the same seed, the same numbers
    union_by_name DuckDB's setting that lines up the columns of several files by their names,
                  so that a column missing from one file becomes NULL there
"""

import argparse
import json
import random
import statistics
import time
import zlib
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import duckdb
import psycopg
import pyarrow as pa

from orbit.data.shop_db import connect
from orbit.pipelines.reports import format_table

WORK = Path("data/labs/131-one-big-table-or-a-star/events")
SCHEMA = "lab131"
SEED = 131


def brasilia_midnight(year: int, month: int, day: int) -> datetime:
    """Midnight on the shop's clock (Brasilia, UTC-3 in these months) as a UTC moment."""
    return datetime(year, month, day, 3, 0, tzinfo=UTC)


APP_LAUNCH = brasilia_midnight(2018, 5, 14)  # app_version appears
APP_VERSIONS = [  # (from, version)
    (brasilia_midnight(2018, 5, 14), "1.0"),
    (brasilia_midnight(2018, 6, 11), "1.1"),
    (brasilia_midnight(2018, 7, 9), "2.0"),
]
EXPERIMENT_START = brasilia_midnight(2018, 6, 1)  # experiment appears
COUPON_START = brasilia_midnight(2018, 6, 18)  # coupon_code appears
NEW_FIELD_START = brasilia_midnight(2018, 7, 16)  # delivery_option appears: the second load
COUPONS = ["VOLTA5", "FRETEGRATIS", "INVERNO10"]

CORE = ["event_id", "visitor_id", "event_time", "event_type", "device", "channel", "state"]
# The properties as flat columns, in the order of the wide table. delivery_option comes last
# and only in the second load.
FLAT = [
    "product_id",
    "cart_products",
    "cart_size",
    "coupon_code",
    "order_id",
    "amount",
    "payment_type",
    "installments",
    "app_version",
    "experiment_name",
    "experiment_variant",
]
NEW = "delivery_option"

# ---------------------------------------------------------------------------------------------
# Step 1: the events and their properties.
# ---------------------------------------------------------------------------------------------


def bucket(visitor_id: str, salt: str, n: int) -> int:
    """A fixed number 0..n-1 for a visitor: the same visitor always lands in the same bucket.

    crc32 is a quick checksum of the text; with a different salt the buckets are independent.
    """
    return zlib.crc32(f"{salt}:{visitor_id}".encode()) % n


def make_events() -> list[dict]:
    """Read the events and give each its properties. Out: one dict per event, in time order.

    Each dict has the core columns and a dict "props" with only the properties the event has.
    """
    with connect() as conn:
        payments = {
            order_id: (amount, ptype, installments)
            for order_id, amount, ptype, installments in conn.execute(
                """SELECT order_id, sum(payment_value),
                          (array_agg(payment_type ORDER BY payment_value DESC, payment_type))[1],
                          max(payment_installments)
                   FROM order_payments GROUP BY order_id"""
            )
        }
        rows = conn.execute(
            f"SELECT {', '.join(CORE)}, product_id, order_id FROM events ORDER BY event_id"
        ).fetchall()
    rng = random.Random(SEED)
    pending: dict[str, list[str]] = {}  # each visitor's products added since their last checkout
    events = []
    for *core, product_id, order_id in rows:
        event = dict(zip(CORE, core))
        t, kind, visitor = event["event_time"], event["event_type"], event["visitor_id"]
        props: dict = {}
        if kind in ("page_view", "add_to_cart"):
            props["product_id"] = product_id
        if kind == "add_to_cart":
            pending.setdefault(visitor, []).append(product_id)
        if kind == "checkout":
            props["cart"] = pending.pop(visitor, [])
            if t >= COUPON_START and rng.random() < 0.12:
                props["coupon_code"] = rng.choice(COUPONS)
            if t >= NEW_FIELD_START:
                props[NEW] = "express" if rng.random() < 0.22 else "standard"
        if kind == "payment":
            props["order_id"] = order_id
            if order_id in payments:  # an order without a payment row gets only its id
                amount, ptype, installments = payments[order_id]
                props.update(amount=amount, payment_type=ptype, installments=installments)
        # The app: 60% of mobile and tablet visitors use it once it exists.
        if t >= APP_LAUNCH and event["device"] != "desktop" and bucket(visitor, "app", 10) < 6:
            props["app_version"] = [v for start, v in APP_VERSIONS if t >= start][-1]
        if t >= EXPERIMENT_START and kind in ("checkout", "payment"):
            props["experiment"] = {
                "name": "one_click_checkout",
                "variant": "AB"[bucket(visitor, "exp", 2)],
            }
        event["props"] = props
        events.append(event)
    return events


def flat(props: dict) -> dict:
    """The properties as the wide table's columns: lists as text, structs as two columns."""
    cart = props.get("cart")
    exp = props.get("experiment") or {}
    return {
        "product_id": props.get("product_id"),
        "cart_products": ",".join(cart) if cart else None,  # an empty cart: NULL
        "cart_size": len(cart) if cart is not None else None,
        "coupon_code": props.get("coupon_code"),
        "order_id": props.get("order_id"),
        "amount": props.get("amount"),
        "payment_type": props.get("payment_type"),
        "installments": props.get("installments"),
        "app_version": props.get("app_version"),
        "experiment_name": exp.get("name"),
        "experiment_variant": exp.get("variant"),
        NEW: props.get(NEW),
    }


def eav_rows(event_id: int, props: dict) -> list[tuple]:
    """The properties as entity-attribute-value rows: (event_id, attribute, position, value).

    Every value becomes text. A list gives one row per element (position 1, 2, ...); a struct
    gives one row per field, named "struct_field". Scalars get position 0.
    """
    out = []
    for key, value in props.items():
        if isinstance(value, list):
            out += [(event_id, "cart_product", i, v) for i, v in enumerate(value, start=1)]
        elif isinstance(value, dict):
            out += [(event_id, f"{key}_{k}", 0, str(v)) for k, v in value.items()]
        else:
            out.append((event_id, key, 0, str(value)))
    return out


def to_json(props: dict) -> str:
    """The properties as JSON text; amounts become JSON numbers (as an app would send them)."""
    return json.dumps(props, default=lambda d: float(d) if isinstance(d, Decimal) else str(d))


# ---------------------------------------------------------------------------------------------
# Step 2 and 3: store the events in PostgreSQL and in Parquet.
# ---------------------------------------------------------------------------------------------

PG_TABLES = {
    "ev_wide": """CREATE TABLE lab131.ev_wide (
        event_id bigint PRIMARY KEY, visitor_id text, event_time timestamptz, event_type text,
        device text, channel text, state text,
        product_id text, cart_products text, cart_size smallint, coupon_code text,
        order_id text, amount numeric(10,2), payment_type text, installments smallint,
        app_version text, experiment_name text, experiment_variant text)""",
    "ev_json": """CREATE TABLE lab131.ev_json (
        event_id bigint PRIMARY KEY, visitor_id text, event_time timestamptz, event_type text,
        device text, channel text, state text, props jsonb)""",
    "ev_core": """CREATE TABLE lab131.ev_core (
        event_id bigint PRIMARY KEY, visitor_id text, event_time timestamptz, event_type text,
        device text, channel text, state text)""",
    "ev_eav": """CREATE TABLE lab131.ev_eav (
        event_id bigint, attribute text, position smallint, value text,
        PRIMARY KEY (event_id, attribute, position))""",
}


def pg_load(conn, events: list[dict], wide_columns: list[str]) -> dict:
    """Copy events into the four PostgreSQL tables with COPY. Out: ms per table.

    wide_columns: the property columns the wide table's loader knows about.
    """
    ms = {}
    core = [[e[c] for c in CORE] for e in events]
    loads = {
        "ev_wide": (
            CORE + wide_columns,
            ([*c, *(flat(e["props"])[k] for k in wide_columns)] for c, e in zip(core, events)),
        ),
        "ev_json": (CORE + ["props"], ([*c, to_json(e["props"])] for c, e in zip(core, events))),
        "ev_core": (CORE, iter(core)),
        "ev_eav": (
            ["event_id", "attribute", "position", "value"],
            (row for e in events for row in eav_rows(e["event_id"], e["props"])),
        ),
    }
    for table, (columns, rows) in loads.items():
        start = time.perf_counter()
        with conn.cursor().copy(f"COPY {SCHEMA}.{table} ({', '.join(columns)}) FROM STDIN") as copy:
            for row in rows:
                copy.write_row(row)
        ms[table] = (time.perf_counter() - start) * 1000
    return ms


def arrow_tables(events: list[dict], with_new: bool) -> dict[str, pa.Table]:
    """The events as in-memory tables (pyarrow) for each Parquet shape.

    with_new: whether the new field delivery_option is part of the schema (second load).
    """
    core = {
        "event_id": pa.array([e["event_id"] for e in events], pa.int64()),
        "visitor_id": pa.array([e["visitor_id"] for e in events], pa.string()),
        "event_time": pa.array([e["event_time"] for e in events], pa.timestamp("us", tz="UTC")),
        "event_type": pa.array([e["event_type"] for e in events], pa.string()),
        "device": pa.array([e["device"] for e in events], pa.string()),
        "channel": pa.array([e["channel"] for e in events], pa.string()),
        "state": pa.array([e["state"] for e in events], pa.string()),
    }
    flats = [flat(e["props"]) for e in events]
    types = {
        "cart_size": pa.int16(),
        "amount": pa.decimal128(10, 2),
        "installments": pa.int16(),
    }
    names = FLAT + ([NEW] if with_new else [])
    wide = dict(core)
    for name in names:
        wide[name] = pa.array([f[name] for f in flats], types.get(name, pa.string()))

    # Nested: structs and a list. A struct is NULL when the event does not have it.
    checkout_fields = [("cart", pa.list_(pa.string())), ("coupon_code", pa.string())]
    if with_new:
        checkout_fields.append((NEW, pa.string()))
    checkout_type = pa.struct(checkout_fields)
    payment_type = pa.struct(
        [
            ("order_id", pa.string()),
            ("amount", pa.decimal128(10, 2)),
            ("payment_type", pa.string()),
            ("installments", pa.int16()),
        ]
    )
    experiment_type = pa.struct([("name", pa.string()), ("variant", pa.string())])

    def checkout(p: dict):
        if "cart" not in p:
            return None
        value = {"cart": p["cart"], "coupon_code": p.get("coupon_code")}
        if with_new:
            value[NEW] = p.get(NEW)
        return value

    def payment(p: dict):
        if "order_id" not in p:
            return None
        return {k: p.get(k) for k in ("order_id", "amount", "payment_type", "installments")}

    props = [e["props"] for e in events]
    nested = dict(core)
    nested["product_id"] = pa.array([p.get("product_id") for p in props], pa.string())
    nested["app_version"] = pa.array([p.get("app_version") for p in props], pa.string())
    nested["checkout"] = pa.array([checkout(p) for p in props], checkout_type)
    nested["payment"] = pa.array([payment(p) for p in props], payment_type)
    nested["experiment"] = pa.array([p.get("experiment") for p in props], experiment_type)

    as_json = dict(core)
    as_json["props"] = pa.array([to_json(p) for p in props], pa.string())

    eav = [row for e in events for row in eav_rows(e["event_id"], e["props"])]
    eav_cols = list(zip(*eav))
    return {
        "wide": pa.table(wide),
        "json": pa.table(as_json),
        "nested": pa.table(nested),
        "core": pa.table(core),
        "eav": pa.table(
            {
                "event_id": pa.array(eav_cols[0], pa.int64()),
                "attribute": pa.array(eav_cols[1], pa.string()),
                "position": pa.array(eav_cols[2], pa.int16()),
                "value": pa.array(eav_cols[3], pa.string()),
            }
        ),
    }


def write_parquet(duck, tables: dict[str, pa.Table], part: int) -> None:
    """Write each shape's table as WORK/<shape>/part<part>.parquet (zstd), plus VARIANT."""
    for shape, table in tables.items():
        folder = WORK / shape
        folder.mkdir(parents=True, exist_ok=True)
        duck.register("t", table)
        select = (
            "SELECT * REPLACE (props::JSON AS props) FROM t"
            if shape == "json"
            else "SELECT * FROM t"
        )
        duck.execute(
            f"COPY ({select}) TO '{folder}/part{part}.parquet' (FORMAT parquet, COMPRESSION zstd)"
        )
        if shape == "json":  # the same JSON, stored as VARIANT
            (WORK / "variant").mkdir(exist_ok=True)
            duck.execute(
                f"COPY (SELECT * REPLACE (props::JSON::VARIANT AS props) FROM t)"
                f" TO '{WORK}/variant/part{part}.parquet' (FORMAT parquet, COMPRESSION zstd)"
            )
        duck.unregister("t")


# ---------------------------------------------------------------------------------------------
# Step 4: two typical questions, written for every shape. For DuckDB the table names are views
# over the Parquet files (see duck_views).
# ---------------------------------------------------------------------------------------------

# Q1: payments per experiment variant and payment type, with the money.
# In DuckDB, Q2 unnests the list inside SELECT: written as a join in FROM (`FROM t, unnest(...)`,
# the way PostgreSQL's version is written), the same question took several times longer here;
# step 5 times that form once too (the line "nested, unnest in FROM").
# Q2: the ten products found most often in carts at checkout.
SQL = {
    "wide": {
        "q1": """SELECT experiment_variant, payment_type, count(*) AS payments, sum(amount) AS paid
                 FROM lab131.ev_wide
                 WHERE event_type = 'payment' AND experiment_variant IS NOT NULL
                 GROUP BY 1, 2 ORDER BY 1, 2""",
        "q2": """SELECT u.product, count(*) AS carts
                 FROM lab131.ev_wide, unnest(string_to_array(cart_products, ',')) AS u(product)
                 WHERE event_type = 'checkout'
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
        "q2_duck": """SELECT product, count(*) AS carts
                 FROM (SELECT unnest(string_to_array(cart_products, ',')) AS product
                       FROM lab131.ev_wide WHERE event_type = 'checkout') AS u
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
    },
    "json": {
        "q1": """SELECT props -> 'experiment' ->> 'variant' AS variant,
                        props ->> 'payment_type' AS payment_type,
                        count(*) AS payments, sum((props ->> 'amount')::numeric) AS paid
                 FROM lab131.ev_json
                 WHERE event_type = 'payment' AND (props -> 'experiment') IS NOT NULL
                 GROUP BY 1, 2 ORDER BY 1, 2""",
        "q2_pg": """SELECT u.product, count(*) AS carts
                 FROM lab131.ev_json, jsonb_array_elements_text(props -> 'cart') AS u(product)
                 WHERE event_type = 'checkout'
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
        "q2_duck": """SELECT product, count(*) AS carts
                 FROM (SELECT unnest(json_extract_string(props, '$.cart[*]')) AS product
                       FROM lab131.ev_json WHERE event_type = 'checkout') AS u
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
    },
    "variant": {
        "q1": """SELECT props.experiment.variant::VARCHAR AS variant,
                        props.payment_type::VARCHAR AS payment_type,
                        count(*) AS payments, sum(props.amount::DECIMAL(10, 2)) AS paid
                 FROM lab131.ev_variant
                 WHERE event_type = 'payment' AND props.experiment IS NOT NULL
                 GROUP BY 1, 2 ORDER BY 1, 2""",
        "q2_duck": """SELECT product, count(*) AS carts
                 FROM (SELECT unnest(props.cart::VARCHAR[]) AS product
                       FROM lab131.ev_variant WHERE event_type = 'checkout') AS u
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
    },
    "nested": {
        "q1": """SELECT experiment.variant, payment.payment_type,
                        count(*) AS payments, sum(payment.amount) AS paid
                 FROM lab131.ev_nested
                 WHERE event_type = 'payment' AND experiment IS NOT NULL
                 GROUP BY 1, 2 ORDER BY 1, 2""",
        "q2_duck": """SELECT product, count(*) AS carts
                 FROM (SELECT unnest(checkout.cart) AS product
                       FROM lab131.ev_nested WHERE event_type = 'checkout') AS u
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
    },
    "eav": {
        # Turn the rows back into columns (a pivot): one row per event, one column per field.
        "q1": """WITH p AS (
                     SELECT event_id,
                            max(value) FILTER (WHERE attribute = 'experiment_variant') AS variant,
                            max(value) FILTER (WHERE attribute = 'payment_type') AS payment_type,
                            max(value) FILTER (WHERE attribute = 'amount') AS amount
                     FROM lab131.ev_eav
                     WHERE attribute IN ('experiment_variant', 'payment_type', 'amount')
                     GROUP BY event_id)
                 SELECT variant, payment_type, count(*) AS payments, sum(amount::numeric) AS paid
                 FROM p
                 WHERE variant IS NOT NULL AND amount IS NOT NULL
                 GROUP BY 1, 2 ORDER BY 1, 2""",
        "q2": """SELECT value AS product, count(*) AS carts
                 FROM lab131.ev_eav
                 WHERE attribute = 'cart_product'
                 GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10""",
    },
}


def sql_for(shape: str, question: str, engine: str) -> str | None:
    """The SQL of one question for one shape and engine ('pg' or 'duck'), or None."""
    texts = SQL[shape]
    return texts.get(f"{question}_{engine}") or texts.get(question)


def duck_views(duck, union: bool = True) -> None:
    """Views over both loads' Parquet files, named like the PostgreSQL tables."""
    duck.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    names = {
        "ev_wide": "wide",
        "ev_json": "json",
        "ev_variant": "variant",
        "ev_nested": "nested",
        "ev_core": "core",
        "ev_eav": "eav",
    }
    for view, shape in names.items():
        files = f"['{WORK}/{shape}/part1.parquet', '{WORK}/{shape}/part2.parquet']"
        duck.execute(
            f"CREATE OR REPLACE VIEW {SCHEMA}.{view} AS SELECT * FROM read_parquet({files},"
            f" union_by_name = {str(union).lower()})"
        )


def normalize(rows) -> list[tuple]:
    """Answers of different shapes made comparable: numbers rounded to cents, as Decimal."""
    return [
        tuple(
            Decimal(str(round(float(v), 2))) if isinstance(v, (int, float, Decimal)) else v
            for v in row
        )
        for row in rows
    ]


def mb(size: int) -> str:
    """Bytes as megabytes (1 MB = 1,000,000 bytes)."""
    return f"{size / 1e6:,.1f} MB"


def main() -> None:
    """Run the four steps and print what each shape cost and did."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--runs", type=int, default=5, help="runs per median (default 5)")
    args = parser.parse_args()
    begin = time.perf_counter()

    print("=== 1. The events and their properties ===")
    events = make_events()
    first = [e for e in events if e["event_time"] < NEW_FIELD_START]
    second = [e for e in events if e["event_time"] >= NEW_FIELD_START]
    counts: dict[str, int] = {}
    for e in events:
        for key in e["props"]:
            counts[key] = counts.get(key, 0) + 1
    print(
        f"  {len(events):,} events: first load {len(first):,} (to 15 July), second load {len(second):,}"
    )
    print(
        format_table(
            ["property", "events that have it"], sorted(counts.items(), key=lambda kv: -kv[1])
        )
    )
    for kind, fields in (("page_view", 2), ("checkout", 4), ("payment", 6)):  # rich examples
        example = next(e for e in second if e["event_type"] == kind and len(e["props"]) >= fields)
        print(f"  a {kind}: {to_json(example['props'])}")

    print("\n=== 2. First load: four shapes ===")
    duck = duckdb.connect()
    with connect() as conn:
        conn.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
        for table, ddl in PG_TABLES.items():
            conn.execute(f"DROP TABLE IF EXISTS {SCHEMA}.{table}")
            conn.execute(ddl)
        ms = pg_load(conn, first, FLAT)
        conn.commit()
        print("  PostgreSQL COPY, ms: " + ", ".join(f"{t} {v:,.0f}" for t, v in ms.items()))
    write_parquet(duck, arrow_tables(first, with_new=False), part=1)
    print(f"  Parquet: {WORK}/<shape>/part1.parquet")

    print("\n=== 3. Second load: the new field delivery_option arrives ===")
    with connect() as conn:
        # wide: the loader sends the new column; the table does not have it.
        try:
            with conn.cursor().copy(
                f"COPY {SCHEMA}.ev_wide ({', '.join(CORE + FLAT + [NEW])}) FROM STDIN"
            ) as copy:
                copy.write_row([1] * (len(CORE) + len(FLAT) + 1))
        except psycopg.Error as error:  # any database error: print what PostgreSQL says
            print(
                f"  wide, loader not changed: {type(error).__name__}: {str(error).splitlines()[0]}"
            )
            conn.rollback()
        lost = sum(1 for e in second if NEW in e["props"])
        print(
            f"  wide, loader that keeps only known columns: {lost:,} values of {NEW} dropped silently"
        )
        start = time.perf_counter()
        conn.execute(f"ALTER TABLE {SCHEMA}.ev_wide ADD COLUMN {NEW} text")
        conn.commit()
        print(
            f"  wide, fixed: ALTER TABLE ... ADD COLUMN {NEW} took {(time.perf_counter() - start) * 1000:.1f} ms"
        )
        ms = pg_load(conn, second, FLAT + [NEW])
        conn.commit()
        print(
            "  second load, PostgreSQL COPY, ms: "
            + ", ".join(f"{t} {v:,.0f}" for t, v in ms.items())
        )
        typo = conn.execute(
            f"SELECT count(*) FILTER (WHERE (props ->> 'delivery_opiton') IS NOT NULL),"
            f" count(*) FILTER (WHERE (props ->> '{NEW}') IS NOT NULL)"
            f" FROM {SCHEMA}.ev_json WHERE event_type = 'checkout'"
        ).fetchone()
        print(
            f"  json: nothing to change; a typo in the key ('delivery_opiton') finds {typo[0]:,} rows, no error; the right key {typo[1]:,}"
        )
        before = conn.execute(
            f"SELECT count(*) FROM {SCHEMA}.ev_json WHERE event_type = 'checkout'"
            f" AND (props ->> '{NEW}') IS NULL"
        ).fetchone()[0]
        print(
            f"  json: {before:,} checkouts have no {NEW}: from before it existed, or not sent? The data cannot say"
        )
        new_attr = conn.execute(
            f"SELECT count(*) FROM {SCHEMA}.ev_eav WHERE attribute = '{NEW}'"
        ).fetchone()[0]
        print(f"  eav: nothing to change; {new_attr:,} new rows with attribute '{NEW}'")
        for table in PG_TABLES:
            conn.execute(f"ANALYZE {SCHEMA}.{table}")
        conn.commit()
    write_parquet(duck, arrow_tables(second, with_new=True), part=2)
    # Reading both files: the first file has no delivery_option, the second has it.
    for shape, column in (("wide", NEW), ("nested", f"checkout.{NEW}")):
        files = f"['{WORK}/{shape}/part1.parquet', '{WORK}/{shape}/part2.parquet']"
        for union in (False, True):
            try:
                n = duck.sql(
                    f"SELECT count({column}) FROM read_parquet({files}, union_by_name = {str(union).lower()})"
                ).fetchall()[0][0]
                result = f"{n:,} values of {NEW}"
            except duckdb.Error as error:  # print what DuckDB says
                result = f"{type(error).__name__}: {str(error).splitlines()[0][:110]}"
            print(f"  parquet {shape}, both files, union_by_name={union}: {result}")
    reversed_files = f"['{WORK}/nested/part2.parquet', '{WORK}/nested/part1.parquet']"
    n = duck.sql(f"SELECT count(checkout.{NEW}) FROM read_parquet({reversed_files})").fetchall()[0][
        0
    ]
    print(f"  parquet nested, the newer file listed first, union_by_name=False: {n:,} values")
    # SELECT * names no field, so nothing fails: the struct comes back without the new
    # field, as the first file has it.
    files = f"['{WORK}/nested/part1.parquet', '{WORK}/nested/part2.parquet']"
    kind = duck.sql(f"SELECT typeof(checkout) FROM read_parquet({files}) LIMIT 1").fetchall()[0][0]
    rows_new = duck.sql(
        f"SELECT count(*) FROM (SELECT * FROM read_parquet({files})) AS t"
        f" WHERE event_time >= '{NEW_FIELD_START.isoformat()}' AND checkout IS NOT NULL"
    ).fetchall()[0][0]
    print(
        f"  parquet nested, SELECT * over both files, union_by_name=False: checkout is {kind};"
        f" {rows_new:,} new checkouts read without their {NEW}, no error"
    )

    print("\n=== 4. Size ===")
    rows = []
    with connect() as conn:

        def pg(table: str) -> tuple[int, int, int]:
            return conn.execute(
                f"SELECT (SELECT count(*) FROM {SCHEMA}.{table}), pg_relation_size('{SCHEMA}.{table}'),"
                f" pg_total_relation_size('{SCHEMA}.{table}')"
            ).fetchone()

        sizes = {t: pg(t) for t in PG_TABLES}
    files = {
        s: sum(p.stat().st_size for p in (WORK / s).glob("*.parquet"))
        for s in ("wide", "json", "variant", "nested", "core", "eav")
    }
    rows.append(
        (
            "wide",
            f"{sizes['ev_wide'][0]:,}",
            mb(sizes["ev_wide"][1]),
            mb(sizes["ev_wide"][2]),
            mb(files["wide"]),
        )
    )
    rows.append(
        (
            "json",
            f"{sizes['ev_json'][0]:,}",
            mb(sizes["ev_json"][1]),
            mb(sizes["ev_json"][2]),
            mb(files["json"]),
        )
    )
    rows.append(("json as VARIANT", "", "", "", mb(files["variant"])))
    rows.append(("nested", "", "", "", mb(files["nested"])))
    rows.append(
        (
            "eav (core + eav rows)",
            f"{sizes['ev_core'][0]:,} + {sizes['ev_eav'][0]:,}",
            mb(sizes["ev_core"][1] + sizes["ev_eav"][1]),
            mb(sizes["ev_core"][2] + sizes["ev_eav"][2]),
            mb(files["core"] + files["eav"]),
        )
    )
    print(format_table(["shape", "rows", "pg table", "pg with indexes", "parquet"], rows))
    with connect() as conn:
        core_only = conn.execute(f"SELECT pg_relation_size('{SCHEMA}.ev_core')").fetchone()[0]
    print(
        f"  (the fixed columns alone, ev_core: {mb(core_only)} in PostgreSQL, {mb(files['core'])} in Parquet)"
    )

    print(f"\n=== 5. Two typical questions, median of {args.runs} runs ===")
    duck_views(duck, union=True)
    results = []
    with connect() as conn:
        for question in ("q1", "q2"):
            answers, times = {}, {}
            ways = {}
            for shape in SQL:
                for engine in ("pg", "duck"):
                    sql = sql_for(shape, question, engine)
                    if sql is None or (engine == "pg" and shape in ("nested", "variant")):
                        continue
                    if engine == "pg":
                        ways[(shape, engine)] = lambda s=sql: conn.execute(
                            s, prepare=False
                        ).fetchall()
                    else:
                        ways[(shape, engine)] = lambda s=sql: duck.sql(s).fetchall()
            for way, action in ways.items():
                answers[way] = normalize(action())
                times[way] = []
            for _ in range(args.runs):
                for way, action in ways.items():
                    start = time.perf_counter()
                    action()
                    times[way].append((time.perf_counter() - start) * 1000)
            reference = answers[("wide", "pg")]
            for (shape, engine), t in times.items():
                results.append(
                    (
                        question,
                        shape,
                        engine,
                        f"{statistics.median(t):,.1f}",
                        answers[(shape, engine)] == reference,
                    )
                )
            print(
                f"  {question} answer (wide, PostgreSQL): {reference[:4]}{' ...' if len(reference) > 4 else ''}"
            )
    from_form = """SELECT u.product, count(*) AS carts
                   FROM lab131.ev_nested, unnest(checkout.cart) AS u(product)
                   WHERE event_type = 'checkout'
                   GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 10"""
    same = normalize(duck.sql(from_form).fetchall()) == answers[("wide", "pg")]
    t = []
    for _ in range(args.runs):
        start = time.perf_counter()
        duck.sql(from_form).fetchall()
        t.append((time.perf_counter() - start) * 1000)
    results.append(("q2", "nested, unnest in FROM", "duck", f"{statistics.median(t):,.1f}", same))
    print(format_table(["question", "shape", "engine", "median ms", "same answer"], results))
    print(f"\nWhole run: {time.perf_counter() - begin:.0f} s")


if __name__ == "__main__":
    main()
