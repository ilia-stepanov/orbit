"""Tests for src/orbit/star/keys.py, the surrogate keys of the star schema.

The page is 'Keys'.

Most tests need no database: they check the rule that hands out new keys (in its Python twin,
assign_keys), that the key map is never deleted by the build, that the SQL hands out numbers
without a sequence, that the new fact table holds only our keys with no NULL and a foreign
key to every dimension, and that the special keys (-1 unknown, -2 not yet) can never be a
real key.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
builds the star, asks two questions, gives the star its keys, asks them again on the keys,
builds and keys again, and checks that every key stayed the same; then it throws everything
away (ROLLBACK): the database is left exactly as it was.
"""

import importlib.util
import re
from datetime import date
from pathlib import Path

import pytest

from orbit.star import build, keys

PROJECT = Path(__file__).resolve().parents[1]
FOLDER_129 = PROJECT / "sql" / "129-a-star-schema-for-the-shop"
FOLDER = PROJECT / "sql" / "130-keys"


def load_compare():
    """Import compare.py of 'A star schema for the shop' (its folder name has hyphens)."""
    spec = importlib.util.spec_from_file_location("compare_129", FOLDER_129 / "compare.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sql_steps() -> list[str]:
    """The SQL text of every step written as SQL (the dimension steps are Python functions)."""
    return [sql for _, sql in keys.STEPS if isinstance(sql, str)]


def test_new_ids_get_the_next_numbers_in_the_order_they_first_appear():
    seen = [(20170102, "b"), (20170101, "c"), (None, "a"), (20170101, "a2")]
    first = keys.assign_keys({}, seen)
    # first day, then the id itself; an id with no fact row (None) comes last
    assert first == {"a2": 1, "c": 2, "b": 3, "a": 4}
    # the same ids again: nothing new, nothing changes
    assert keys.assign_keys(first, seen) == {}
    # a new id that appeared EARLIER than all others still gets the next number, not 1:
    # numbers are handed out in the order ids reach the warehouse, and never move
    later = keys.assign_keys(first, [*seen, (20160101, "0000")])
    assert later == {"0000": 5}


def test_the_key_map_survives_every_build():
    assert "key_map" not in build.TABLES
    assert "key_map" not in build.STEP_START
    assert "CREATE TABLE IF NOT EXISTS star.key_map" in keys.STEP_KEY_MAP
    assert "DROP" not in keys.STEP_KEY_MAP


def test_new_keys_come_from_the_map_not_from_a_sequence():
    for dim in keys.DIMENSIONS:
        sql = keys.register_sql(dim)
        assert "NOT EXISTS" in sql and "row_number()" in sql
        for counter in ("nextval", "IDENTITY", "SERIAL", "ON CONFLICT"):
            assert counter not in sql.upper(), counter


def test_business_keys_as_one_text():
    customer, *_, profile = keys.DIMENSIONS
    assert customer.business_key_sql() == "d.customer_unique_id"
    assert profile.business_key_sql("x") == (
        "concat_ws('|', x.order_status, x.payment_types, x.paid_in_installments)"
    )


def test_the_new_fact_table_holds_only_our_keys_never_null():
    create = keys.STEP_FACT.split("INSERT")[0]
    for source_id in ("customer_unique_id", "product_id", "seller_id"):
        assert source_id not in create
    key_columns = re.findall(r"^\s+(\w+_key) (\w+)(.*)$", create, flags=re.MULTILINE)
    assert len(key_columns) == 7  # four dimensions and three date roles
    assert all("NOT NULL" in rest for _, _, rest in key_columns)


def test_a_foreign_key_and_an_orphan_check_for_every_key_column():
    referenced = re.findall(
        r"ADD FOREIGN KEY \((\w+)\) REFERENCES star\.(\w+)", keys.STEP_FACT_KEYS
    )
    expected = [(d.key, d.table) for d in keys.DIMENSIONS] + [
        (role, "dim_date") for role, _ in keys.DATE_ROLES
    ]
    assert referenced == expected
    checked = {what for what, _, _ in keys.CHECKS}
    assert {f"orphans in {column}" for column, _ in referenced} <= checked


def test_special_keys_can_never_be_real_keys():
    assert keys.UNKNOWN < 0 and keys.NOT_YET < 0 and keys.UNKNOWN != keys.NOT_YET
    assert build.date_key(date(1900, 1, 1)) > 0  # every real date key is positive
    # an order on its way points to "not yet"; the two dates that always exist to "unknown"
    assert dict(keys.DATE_ROLES)["delivered_date_key"] == keys.NOT_YET
    assert dict(keys.DATE_ROLES)["purchase_date_key"] == keys.UNKNOWN
    assert f"({keys.NOT_YET}, 'not yet'" in keys.STEP_DIM_DATE


def test_a_dimension_is_made_again_with_its_key_first():
    customer = keys.DIMENSIONS[0]
    columns = [("customer_unique_id", "text", True), ("city", "text", True)]
    sql = keys.dimension_key_sql(customer, columns)
    create = sql.split("CREATE TABLE")[1].split(");")[0]
    lines = [line.strip() for line in create.splitlines() if line.strip()]
    assert lines[1] == "customer_key integer NOT NULL,"  # the key comes first
    assert lines[2] == "customer_unique_id text,"  # the unknown row has no source id
    assert lines[3] == "city text NOT NULL"  # the unknown row says 'unknown' here
    assert "ADD PRIMARY KEY (customer_key)" in sql
    assert "ADD UNIQUE (customer_unique_id)" in sql  # still one row per person
    assert "VALUES (-1, 'unknown', 'unknown', 'unknown')" in sql
    # the order profile already has a column order_profile_key (the build's 1 to 49):
    # the new table has it once, filled from the key map
    profile = keys.DIMENSIONS[3]
    columns = [("order_profile_key", "smallint", True), ("order_status", "text", True)]
    sql = keys.dimension_key_sql(profile, columns)
    assert sql.split("CREATE TABLE")[1].split(");")[0].count("order_profile_key") == 1


def test_every_step_is_named_and_the_dimensions_come_before_the_new_fact_table():
    names = [name for name, _ in keys.STEPS]
    fact = names.index("fact_order_items with our keys")
    lookup = names.index("fact rows: look up our keys")
    dims = [i for i, n in enumerate(names) if n.startswith("dim_")]
    registers = [i for i, n in enumerate(names) if n.startswith("key map: new")]
    assert max(registers) < lookup < min(dims) and max(dims) < fact
    assert names[fact + 1] == "fact_order_items: foreign keys"
    for sql in sql_steps():
        for table in re.findall(r"CREATE TEMPORARY TABLE (\w+)", sql):
            assert table.startswith("stg_") and f"{table} ON COMMIT DROP" in sql


def test_the_keyed_questions_are_there():
    queries = load_compare().read_named_queries(FOLDER / "questions.sql")
    assert {"q1_keyed", "q2_keyed", "q6_delivered", "q6_total"} <= set(queries)
    for name in ("q1_keyed", "q2_keyed"):
        assert "_id" not in queries[name]  # joins on our keys only


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


KEY_MAP = "SELECT dimension, business_key, surrogate_key FROM star.key_map ORDER BY 1, 2"
FACT_PRINT = """
SELECT md5(string_agg(f::text, '|' ORDER BY order_id, order_item_id))
FROM star.fact_order_items AS f
"""
# Customers numbered by first purchase day: no customer may have an earlier first day than
# the customer with the key before it.
OUT_OF_ORDER = """
SELECT count(*) FROM (
    SELECT first_day, lag(first_day) OVER (ORDER BY customer_key) AS previous
    FROM (SELECT customer_key, min(purchase_date_key) AS first_day
          FROM star.fact_order_items GROUP BY customer_key) AS firsts
) AS pairs
WHERE first_day < previous
"""


def test_keys_stay_the_same_and_the_answers_do_not_change():
    conn = shop_connection()
    old = load_compare().read_named_queries(FOLDER_129 / "questions.sql")
    new = load_compare().read_named_queries(FOLDER / "questions.sql")
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        build.build(conn)
        before = {q: conn.execute(old[f"{q}_star"]).fetchall() for q in ("q1", "q2")}
        assert keys.apply(conn) is True
        after = {q: conn.execute(new[f"{q}_keyed"]).fetchall() for q in ("q1", "q2")}
        map_1 = conn.execute(KEY_MAP).fetchall()
        print_1 = conn.execute(FACT_PRINT).fetchone()[0]
        assert keys.apply(conn) is False  # a second run finds the keys and does nothing
        counts = keys.unknown_counts(conn)
        totals = conn.execute(new["q6_total"]).fetchone()
        out_of_order = conn.execute(OUT_OF_ORDER).fetchone()[0]
        build.build(conn)  # a new build: the source's ids again...
        keys.apply(conn)  # ...and the same keys from the key map
        map_2 = conn.execute(KEY_MAP).fetchall()
        print_2 = conn.execute(FACT_PRINT).fetchone()[0]
        seller = keys.register_alias(
            conn, "seller", "3504c0cb71d7fa48d967e0e4c94d59d9", "made-up-new-id"
        )
        alias = conn.execute(
            "SELECT surrogate_key FROM star.key_map WHERE business_key = 'made-up-new-id'"
        ).fetchone()[0]
        unknown_rows = conn.execute(
            "SELECT (SELECT count(*) FROM star.dim_customer WHERE customer_key = -1),"
            "       (SELECT count(*) FROM star.dim_product WHERE product_key = -1),"
            "       (SELECT count(*) FROM star.dim_seller WHERE seller_key = -1),"
            "       (SELECT count(*) FROM star.dim_date WHERE date_key IN (-1, -2))"
        ).fetchone()
    finally:
        conn.rollback()
        conn.close()
    assert before == after  # the same answers, on the source's ids and on our keys
    assert map_1 == map_2 and print_1 == print_2  # every key the same after a new build
    # Only the dimensions keys.py numbers itself: later modules (history, bridges, facts)
    # add rows of their own dimensions to the same key map.
    own = {d.name for d in keys.DIMENSIONS}
    assert len([row for row in map_1 if row[0] in own]) == 96096 + 32951 + 3095 + 49
    assert counts["delivered_date_key"] == 2454  # orders on their way: "not yet", not NULL
    assert counts["customer_key"] == counts["product_key"] == counts["seller_key"] == 0
    assert totals[0] == totals[1]  # the delivery-month report keeps every item
    assert out_of_order == 0
    assert alias == seller  # a renamed id keeps the old number
    assert unknown_rows == (1, 1, 1, 2)
