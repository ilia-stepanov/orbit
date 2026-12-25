"""Tests for orbit.data.table_sync: row hashes, upserts and table diffs.

Most tests check the SQL text and the Python row hash, and need no database. A fake connection
stands in for PostgreSQL where a function runs SQL. The last test runs everything against the
real database with temporary tables (they vanish when the connection closes), and is skipped
when PostgreSQL is not reachable.
"""

import hashlib
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from orbit.data import table_sync as ts

COLUMNS = ["order_id", "status", "delivered"]


# --- Names ------------------------------------------------------------------------------------


def test_name_accepts_plain_names_and_refuses_the_rest():
    assert ts.name("orders") == "orders"
    assert ts.name("sync041.order_feed") == "sync041.order_feed"
    for bad in ["Orders", "orders; DROP TABLE x", "a b", "1abc", "a.b.c", "o'rders", ""]:
        with pytest.raises(ValueError):
            ts.name(bad)


# --- Row hash ---------------------------------------------------------------------------------


def test_row_hash_is_md5_of_the_values_joined_with_the_separator():
    expected = hashlib.md5(b"A1\x1fshipped\x1f\\N").hexdigest()
    assert ts.row_hash(["A1", "shipped", None]) == expected


def test_row_hash_tells_null_from_empty_text():
    assert ts.row_hash(["A1", None]) != ts.row_hash(["A1", ""])


def test_row_hash_is_not_fooled_by_a_visible_separator_inside_values():
    assert ts.row_hash(["a|", "b"]) != ts.row_hash(["a", "|b"])
    assert ts.row_hash(["ab", "c"]) != ts.row_hash(["a", "bc"])


def test_value_text_writes_values_as_postgres_prints_them():
    assert ts.value_text(Decimal("10.50")) == "10.50"
    assert ts.value_text(True) == "true"
    assert ts.value_text(7) == "7"
    assert ts.value_text(date(2017, 10, 2)) == "2017-10-02"
    assert ts.value_text(datetime(2017, 10, 2, 10, 56, 33)) == "2017-10-02 10:56:33"
    assert ts.value_text(datetime(2017, 10, 2, 10, 56, 33, 500000)) == "2017-10-02 10:56:33.5"


def test_value_text_refuses_values_without_a_stable_text():
    with pytest.raises(TypeError):
        ts.value_text(0.1)
    with pytest.raises(TypeError):
        ts.value_text(datetime(2017, 10, 2, tzinfo=UTC))


def test_row_hash_sql_marks_nulls_and_uses_the_separator():
    sql = ts.row_hash_sql(["status", "delivered"], alias="o")
    assert sql == (
        "md5(concat_ws(chr(31), coalesce(o.status::text, '\\N'), coalesce(o.delivered::text, '\\N')))"
    )


# --- Latest version ---------------------------------------------------------------------------


def test_latest_rows_sql_uses_distinct_on_with_the_newest_first():
    sql = ts.latest_rows_sql("feed", ["order_id"], ["version DESC", "feed_id DESC"], COLUMNS)
    assert sql.startswith("SELECT DISTINCT ON (order_id) order_id, status, delivered")
    assert sql.endswith("ORDER BY order_id, version DESC, feed_id DESC")


def test_latest_rows_sql_refuses_a_strange_sort():
    with pytest.raises(ValueError):
        ts.latest_rows_sql("feed", ["order_id"], ["version DESC; DROP TABLE feed"], COLUMNS)


# --- Upsert -----------------------------------------------------------------------------------


def test_upsert_sql_updates_only_changed_rows():
    sql = ts.upsert_sql("wh", "batch", ["order_id"], COLUMNS)
    assert "ON CONFLICT (order_id) DO UPDATE SET status = EXCLUDED.status" in sql
    assert (
        "WHERE (t.status, t.delivered) IS DISTINCT FROM (excluded.status, excluded.delivered)"
        in sql
    )
    assert sql.endswith("RETURNING (old.order_id IS NULL) AS inserted")


def test_upsert_sql_without_the_filter_and_without_returning():
    sql = ts.upsert_sql("wh", "batch", ["order_id"], COLUMNS, only_changed=False, returning=False)
    assert "IS DISTINCT FROM" not in sql and "RETURNING" not in sql


def test_upsert_sql_with_only_key_columns_does_nothing_on_conflict():
    assert ts.upsert_sql("wh", "batch", ["order_id"], ["order_id"]).count("DO NOTHING") == 1


def test_merge_sql_inserts_updates_and_may_delete():
    sql = ts.merge_sql("wh", "batch", ["order_id"], COLUMNS, delete_missing=True)
    assert "ON t.order_id = s.order_id" in sql
    assert (
        "WHEN MATCHED AND (t.status, t.delivered) IS DISTINCT FROM (s.status, s.delivered)" in sql
    )
    assert "WHEN NOT MATCHED BY TARGET THEN INSERT (order_id, status, delivered)" in sql
    assert "WHEN NOT MATCHED BY SOURCE THEN DELETE" in sql
    assert sql.endswith("RETURNING merge_action()")
    assert "BY SOURCE" not in ts.merge_sql("wh", "batch", ["order_id"], COLUMNS)


class FakeConnection:
    """Stands in for a psycopg connection: remembers the SQL, returns the given rows."""

    def __init__(self, rows):
        self.rows = rows
        self.sent = []

    def execute(self, sql, params=None):
        self.sent.append(sql)
        return iter(self.rows)


def test_upsert_counts_inserts_and_updates_from_returning():
    conn = FakeConnection([(True,), (False,), (False,)])
    result = ts.upsert(conn, "wh", "batch", ["order_id"], COLUMNS)
    assert result == ts.UpsertResult(inserted=1, updated=2, deleted=0)
    assert "ON CONFLICT" in conn.sent[0]


def test_upsert_with_merge_counts_every_action():
    conn = FakeConnection([("INSERT",), ("UPDATE",), ("DELETE",), ("INSERT",)])
    result = ts.upsert(conn, "wh", "batch", ["order_id"], COLUMNS, "merge", delete_missing=True)
    assert result == ts.UpsertResult(inserted=2, updated=1, deleted=1)
    assert conn.sent[0].startswith("MERGE INTO wh")


def test_upsert_refuses_to_delete_with_on_conflict_and_unknown_methods():
    with pytest.raises(ValueError):
        ts.upsert(FakeConnection([]), "wh", "batch", ["order_id"], COLUMNS, delete_missing=True)
    with pytest.raises(ValueError):
        ts.upsert(FakeConnection([]), "wh", "batch", ["order_id"], COLUMNS, method="replace")


# --- Diff -------------------------------------------------------------------------------------


def test_diff_sql_is_a_full_join_that_names_the_changed_columns():
    sql = ts.diff_sql("old", "new", ["order_id"], COLUMNS)
    assert "FROM old AS o\nFULL JOIN new AS n ON o.order_id = n.order_id" in sql
    assert "CASE WHEN o.status IS DISTINCT FROM n.status THEN 'status' END" in sql
    assert "(o.status, o.delivered) IS DISTINCT FROM (n.status, n.delivered)" in sql
    assert "md5(" in ts.diff_sql("old", "new", ["order_id"], COLUMNS, compare="hash")
    with pytest.raises(ValueError):
        ts.diff_sql("old", "new", ["order_id"], COLUMNS, compare="eyes")


def test_diff_tables_counts_changes_and_columns():
    rows = [
        ("A4", "added", ""),
        ("A3", "removed", ""),
        ("A1", "changed", "status"),
        ("A2", "changed", "status, delivered"),
    ]
    diff = ts.diff_tables(FakeConnection(rows), "old", "new", ["order_id"], COLUMNS)
    assert (diff.added, diff.removed, diff.changed) == (1, 1, 2)
    assert diff.column_changes == {"status": 2, "delivered": 1}


# --- Against the real database (skipped without one) ------------------------------------------


def test_everything_on_the_real_database():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        conn.execute(
            "CREATE TEMP TABLE wh (order_id text PRIMARY KEY, status text, delivered date)"
        )
        conn.execute("CREATE TEMP TABLE batch (order_id text, status text, delivered date)")
        start = "INSERT INTO wh VALUES ('A1', 'created', NULL), ('A2', 'shipped', NULL), ('A3', 'x', NULL)"
        conn.execute(start)
        conn.execute("CREATE TEMP TABLE old AS TABLE wh")
        conn.execute(
            "INSERT INTO batch VALUES ('A1', 'shipped', NULL), ('A2', 'shipped', NULL), "
            "('A4', 'created', '2018-08-01')"
        )
        assert ts.upsert(conn, "wh", "batch", ["order_id"], COLUMNS) == ts.UpsertResult(1, 1)
        # A second run finds nothing to do: unchanged rows are not touched.
        assert ts.upsert(conn, "wh", "batch", ["order_id"], COLUMNS) == ts.UpsertResult(0, 0)
        diff = ts.diff_tables(conn, "old", "wh", ["order_id"], COLUMNS)
        assert (diff.added, diff.removed, diff.changed) == (1, 0, 1)
        # MERGE from the start again, deleting A3, which the batch lacks.
        conn.execute("TRUNCATE wh")
        conn.execute(start)
        result = ts.upsert(conn, "wh", "batch", ["order_id"], COLUMNS, "merge", delete_missing=True)
        assert result == ts.UpsertResult(inserted=1, updated=1, deleted=1)
        # The row hash in Python equals the one in the database, on real orders if loaded.
        has_orders = conn.execute("SELECT to_regclass('public.orders') IS NOT NULL").fetchone()[0]
        if has_orders:
            cols = ts.table_columns(conn, "orders")
            sql = f"SELECT {', '.join(cols)}, {ts.row_hash_sql(cols)} FROM orders LIMIT 500"
            for row in conn.execute(sql):
                assert ts.row_hash(row[:-1]) == row[-1]
        conn.rollback()
