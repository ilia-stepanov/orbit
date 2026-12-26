"""Tests for orbit.data.join_check: the check of a join key before a join.

Most tests need no database: a fake connection hands back the four numbers that PostgreSQL
would send, and we check the SQL text that was built and how the numbers are read. The last
test talks to the real shop database, and is skipped when PostgreSQL cannot be reached.
"""

from decimal import Decimal

import psycopg
import pytest

from orbit.data.join_check import (
    SHOP_JOIN_KEYS,
    FanOutError,
    KeyReport,
    key_report,
    key_report_sql,
    require_unique,
)


class FakeResult:
    """Stands in for what conn.execute() returns: it has fetchone()."""

    def __init__(self, row):
        self.row = row

    def fetchone(self):
        return self.row


class FakeConnection:
    """Stands in for a psycopg connection: remembers the query, returns a fixed row."""

    def __init__(self, row):
        self.row = row
        self.queries = []

    def execute(self, query):
        self.queries.append(query)
        return FakeResult(self.row)


def as_text(query) -> str:
    """The SQL text of a psycopg SQL object, without a connection."""
    return query.as_string(None)


def test_sql_groups_by_every_key_column_in_quotes():
    text = as_text(key_report_sql("order_items", ["order_id", "order_item_id"]))
    assert 'FROM "order_items" GROUP BY "order_id", "order_item_id"' in text
    assert "count(*) FILTER (WHERE n > 1)" in text


def test_a_strange_name_stays_a_name():
    # A name with a quote and a semicolon must not end the query: it is quoted as a whole.
    text = as_text(key_report_sql('x"; DROP TABLE orders; --', ["id"]))
    assert '"x""; DROP TABLE orders; --"' in text


def test_a_key_needs_a_column():
    with pytest.raises(ValueError):
        key_report_sql("orders", [])


def test_key_report_reads_the_four_numbers():
    # sum() comes back from PostgreSQL as Decimal; the report holds plain whole numbers.
    conn = FakeConnection((Decimal(103886), 99440, 2961, 29))
    report = key_report(conn, "order_payments", ["order_id"])
    assert report == KeyReport("order_payments", ("order_id",), 103886, 99440, 2961, 29)
    assert isinstance(report.rows, int)
    assert not report.is_unique
    assert "2,961" in report.describe() and "up to 29" in report.describe()
    assert len(conn.queries) == 1


def test_require_unique_passes_a_unique_key():
    conn = FakeConnection((Decimal(99441), 99441, 0, 1))
    report = require_unique(conn, "customers", ["customer_id"])
    assert report.is_unique
    assert "Safe" in report.describe()


def test_require_unique_stops_a_repeated_key():
    conn = FakeConnection((Decimal(1000163), 19015, 17972, 1146))
    with pytest.raises(FanOutError, match="NOT unique"):
        require_unique(conn, "geolocation", ["geolocation_zip_code_prefix"])


def test_an_empty_table_is_unique():
    conn = FakeConnection((0, 0, 0, 0))
    assert key_report(conn, "staff", ["id"]).is_unique


def test_the_shop_keys_name_known_tables():
    from orbit.data.shop_db import SHOP_TABLES

    columns = {t.name: {c.name for c in t.columns} for t in SHOP_TABLES}
    for table, key in SHOP_JOIN_KEYS:
        assert set(key) <= columns[table], (table, key)


def shop_connection():
    """A connection to the shop database, or None when it cannot be reached."""
    try:
        from orbit.data.shop_db import connect

        return connect(connect_timeout=2)
    except (psycopg.Error, SystemExit):  # no .env or no running container: skip
        return None


def test_against_the_real_shop():
    conn = shop_connection()
    if conn is None:
        pytest.skip("PostgreSQL with the shop is not reachable")
    with conn:
        try:
            report = key_report(conn, "order_payments", ["order_id"])
        except psycopg.Error:
            pytest.skip("the shop's tables are not loaded")
        assert (report.rows, report.keys, report.repeated_keys) == (103886, 99440, 2961)
        assert require_unique(conn, "orders", ["order_id"]).rows == 99441
