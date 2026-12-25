"""Tests for the NULL report and for the NULL rules that iteration 013 relies on.

Most tests need no PostgreSQL: they use SQLite, the small database that comes inside Python
(the module sqlite3), with a few rows in memory. SQLite follows the same SQL rules for NULL
as PostgreSQL: a comparison with NULL is unknown, count(column) skips NULLs, and NOT IN with
a NULL in its list keeps no row. One test at the end reads the real shop database, and is
skipped when the database is not running.
"""

import sqlite3
from pathlib import Path

import pytest

from orbit.data.nulls import (
    NullCount,
    format_report,
    null_count_sql,
    null_report,
    nullable_columns,
)
from orbit.data.shop_db import SHOP_TABLES, create_table_sql

TABLES = {table.name: table for table in SHOP_TABLES}
SQL_FOLDER = Path(__file__).resolve().parents[1] / "sql" / "013-null-the-value-that-is-not-there"


def test_nullable_columns_are_the_ones_without_not_null():
    assert nullable_columns(TABLES["orders"]) == [
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
    ]
    assert "product_id" not in nullable_columns(TABLES["products"])


def test_null_count_sql_counts_rows_and_each_nullable_column():
    sql = null_count_sql(TABLES["orders"])
    assert sql.startswith("SELECT count(*) AS row_count,")
    assert "count(*) - count(order_delivered_customer_date) AS order_delivered_customer_date" in sql
    assert sql.endswith("FROM orders;")
    # customers has only NOT NULL columns: nothing can be missing, no query at all
    assert null_count_sql(TABLES["customers"]) is None


def test_null_report_on_a_small_products_table():
    products = TABLES["products"]
    conn = sqlite3.connect(":memory:")
    conn.execute(create_table_sql(products))  # SQLite accepts PostgreSQL's type names
    conn.executemany(
        "INSERT INTO products (product_id, product_category_name, product_weight_g) "
        "VALUES (?, ?, ?)",
        [("p1", "pc_gamer", 500), ("p2", None, 300), ("p3", None, None)],
    )
    report = {r.column: r for r in null_report(conn, (products,))}
    assert report["product_category_name"] == NullCount("products", "product_category_name", 2, 3)
    assert report["product_weight_g"].nulls == 1
    assert report["product_photos_qty"].nulls == 3  # never filled in above


def test_format_report_lists_columns_with_nulls_and_the_full_ones():
    text = format_report(
        [NullCount("orders", "order_approved_at", 0, 10), NullCount("orders", "x", 3, 10)]
    )
    assert "30.00%" in text  # 3 of 10 rows
    assert "no NULL today (1): orders.order_approved_at" in text


def test_three_valued_logic():
    conn = sqlite3.connect(":memory:")
    # None is how Python shows SQL's NULL, the "unknown" answer
    assert conn.execute("SELECT NULL = NULL").fetchone() == (None,)
    assert conn.execute("SELECT NULL IS NULL").fetchone() == (1,)
    assert conn.execute("SELECT 1 IN (1, NULL), 3 IN (1, NULL)").fetchone() == (1, None)
    assert conn.execute("SELECT 3 NOT IN (1, 2), 3 NOT IN (1, NULL)").fetchone() == (1, None)
    # count(column) skips NULL, count(*) does not; avg divides by the values only
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.executemany("INSERT INTO t VALUES (?)", [(2,), (4,), (None,)])
    assert conn.execute("SELECT count(*), count(x), avg(x) FROM t").fetchone() == (3, 2, 3.0)


@pytest.fixture
def shop():
    """A tiny shop: three categories, and the categories of the items sold since July.

    'books' sold nothing. One sold item has a product without a category: a NULL in the list.
    """
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE categories (name TEXT PRIMARY KEY)")
    conn.execute("CREATE TABLE sold (category TEXT)")
    conn.executemany("INSERT INTO categories VALUES (?)", [("toys",), ("books",), ("garden",)])
    conn.executemany("INSERT INTO sold VALUES (?)", [("toys",), ("garden",), (None,)])
    return conn


def names(conn, sql):
    return sorted(row[0] for row in conn.execute(sql))


def test_not_exists_and_left_join_find_the_category_that_sold_nothing(shop):
    not_exists = """SELECT c.name FROM categories c
                    WHERE NOT EXISTS (SELECT 1 FROM sold s WHERE s.category = c.name)"""
    left_join = """SELECT c.name FROM categories c
                   LEFT JOIN sold s ON s.category = c.name WHERE s.category IS NULL"""
    assert names(shop, not_exists) == ["books"]
    assert names(shop, left_join) == ["books"]


def test_not_in_with_a_null_in_the_list_finds_nothing(shop):
    broken = "SELECT name FROM categories WHERE name NOT IN (SELECT category FROM sold)"
    repaired = """SELECT name FROM categories
                  WHERE name NOT IN (SELECT category FROM sold WHERE category IS NOT NULL)"""
    assert names(shop, broken) == []
    assert names(shop, repaired) == ["books"]


def test_the_sql_files_of_iteration_013_only_read():
    # The page tells the owner that these files change nothing in the database.
    files = sorted(SQL_FOLDER.glob("*.sql"))
    assert len(files) == 3
    for path in files:
        code = [line.split("--")[0].upper() for line in path.read_text().splitlines()]
        for word in ("INSERT ", "UPDATE ", "DELETE ", "DROP ", "CREATE ", "ALTER ", "TRUNCATE "):
            assert not any(word in line for line in code), f"{path.name} contains {word}"


def test_null_report_on_the_real_shop():
    """Needs the running database with the shop loaded; skipped otherwise."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit):
        pytest.skip("the shop's database is not reachable")
    with conn:
        report = {(r.table, r.column): r.nulls for r in null_report(conn)}
    assert report[("products", "product_category_name")] == 610
    assert report[("orders", "order_delivered_customer_date")] == 2965
