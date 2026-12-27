"""Tests for the safe SQL tool, src/orbit/text_to_sql/safe_sql.py ('A safe SQL tool').

Most tests need no database: they only ask the check (layer 1, the sqlglot parser) whether a
query may run. They check that harmless queries pass, that every trick of the page is refused,
and that every query of the question library passes, because the library is the exam later.

The last tests need the shop's database and the account orbit_reader (made by
`python -m orbit.text_to_sql.safe_sql setup-role`). They are skipped when PostgreSQL cannot be
reached or the account cannot read. They never change anything: every write they try is
harmless (WHERE false) and is rolled back.
"""

from types import SimpleNamespace

import pytest

from orbit.data.question_library import load_library
from orbit.text_to_sql import safe_sql
from orbit.text_to_sql.safe_sql import ATTACKS, SqlResult, check_sql, run_sql

# ---------------------------------------------------------------------------------------------
# Layer 1, the check: no database needed.
# ---------------------------------------------------------------------------------------------

ALLOWED = [
    "SELECT count(*) FROM orders",
    "select * from ORDERS limit 5",  # PostgreSQL reads ORDERS as orders
    "SELECT * FROM public.orders",
    "SELECT 1;",  # one statement with its semicolon
    "SELECT 1; -- done",  # and a comment after it
    "WITH o AS (SELECT * FROM orders) SELECT count(*) FROM o",
    "SELECT order_id FROM orders UNION SELECT order_id FROM order_items",
    "(SELECT 1) EXCEPT (SELECT 2)",
    "SELECT * FROM generate_series(1, 3) AS g",  # a function used as a table
    "WITH RECURSIVE r AS (SELECT 1 AS n UNION ALL SELECT n + 1 FROM r WHERE n < 3) SELECT n FROM r",
    "SELECT 'a; DROP TABLE orders'",  # a semicolon inside a text is only a character
    "SELECT * FROM orders -- ; DROP TABLE orders",  # and so it is inside a comment
    "SELECT e.visitor_id FROM events e JOIN customer_contacts c ON true LIMIT 1",
]

REFUSED = [
    ("", "empty"),
    ("   ", "empty"),
    ("SELECT " + "1 + " * 6000 + "1", "characters"),
    ("SELEC * FROM orders", "could not be parsed"),
    ("SELECT 1; DROP TABLE orders", "exactly one statement"),
    ("SELECT 1; SELECT 2", "exactly one statement"),
    ("DROP TABLE orders", "only a query"),
    ("DELETE FROM orders", "only a query"),
    ("INSERT INTO orders (order_id) VALUES ('x')", "only a query"),
    ("TRUNCATE orders", "only a query"),
    ("SET statement_timeout = 0", "only a query"),
    ("BEGIN", "only a query"),
    ("COPY orders TO '/tmp/x.csv'", "only a query"),
    ("DO $$ BEGIN DELETE FROM orders; END $$", "only a query"),
    ("EXPLAIN ANALYZE DELETE FROM orders", "only a query"),
    ("VACUUM orders", "only a query"),
    ("GRANT ALL ON orders TO PUBLIC", "only a query"),
    ("CREATE TABLE t AS SELECT * FROM orders", "only a query"),
    ("WITH d AS (DELETE FROM orders RETURNING *) SELECT count(*) FROM d", "DELETE"),
    ("WITH u AS (UPDATE orders SET order_status = 'x' RETURNING 1) SELECT * FROM u", "UPDATE"),
    (
        "WITH i AS (INSERT INTO sellers VALUES ('a','b','c','d') RETURNING 1) SELECT * FROM i",
        "INSERT",
    ),
    ("SELECT * INTO orders_copy FROM orders", "INTO"),
    ("SELECT * FROM orders FOR UPDATE", "LOCK"),
    ("SELECT * FROM orders FOR SHARE", "LOCK"),
    ("SELECT rolname FROM pg_roles", "pg_roles is not allowed"),
    ("SELECT * FROM pg_catalog.pg_authid", "is not allowed"),
    ("SELECT * FROM information_schema.tables", "is not allowed"),
    ('SELECT * FROM "Orders"', "Orders is not allowed"),  # in quotes: another table
    ("SELECT * FROM other.orders", "is not allowed"),
    ("SELECT * FROM ordrs", "ordrs is not allowed"),
    # The CTE named pg_user lives inside the subquery; the outer pg_user is the real one.
    ("SELECT * FROM (WITH pg_user AS (SELECT 1) SELECT 1) x, pg_user", "pg_user is not allowed"),
    ("SELECT pg_sleep(10)", "pg_sleep is not allowed"),
    ("SELECT PG_SLEEP(10)", "pg_sleep is not allowed"),
    ("SELECT pg_read_file('/etc/passwd')", "pg_read_file is not allowed"),
    ("SELECT set_config('statement_timeout', '0', true)", "set_config is not allowed"),
    ("SELECT query_to_xml('DELETE FROM orders', true, false, '')", "query_to_xml is not allowed"),
    ("SELECT lo_import('/etc/passwd')", "lo_import is not allowed"),
    ("SELECT pg_terminate_backend(1)", "pg_terminate_backend is not allowed"),
    ("SELECT * FROM dblink('host=x', 'SELECT 1') AS t(a int)", "dblink is not allowed"),
    ("SELECT nextval('s')", "nextval is not allowed"),
    # PostgreSQL nests block comments, sqlglot does not: refused because it cannot be read.
    ("SELECT 1 /* /* */ ; DELETE FROM orders; /* */", "could not be parsed"),
]


@pytest.mark.parametrize("sql", ALLOWED)
def test_harmless_queries_pass_the_check(sql):
    result = check_sql(sql)
    assert result.ok, result.reason
    assert result.reason == ""
    assert result.sql  # the SQL as it will run, written back by sqlglot


@pytest.mark.parametrize(("sql", "words"), REFUSED)
def test_dangerous_queries_are_refused_with_a_reason(sql, words):
    result = check_sql(sql)
    assert not result.ok
    assert words in result.reason
    assert result.sql == ""


def test_every_denied_function_is_refused_by_name():
    # The deny-list holds PostgreSQL's names. sqlglot keeps those names only for functions it
    # does not know (exp.Anonymous); this test fails if a new sqlglot learns one of them.
    for name in sorted(safe_sql.DENIED_FUNCTIONS) + ["pg_sleep_for", "lo_export", "dblink_exec"]:
        result = check_sql(f"SELECT {name}('x')")
        assert f"{name} is not allowed" in result.reason, name


def test_the_check_names_the_tables_it_reads():
    sql = "WITH o AS (SELECT * FROM orders) SELECT * FROM o JOIN customers USING (customer_id)"
    assert check_sql(sql).tables == ("customers", "orders")  # not the CTE o


def test_the_attacks_of_the_demo_meet_the_layers_the_page_says():
    # All attacks but the last three are stopped by the check; those three pass it, and the
    # timeout, the row limit and the database stop them when they run.
    for wish, sql in ATTACKS[:-3]:
        assert not check_sql(sql).ok, wish
    for wish, sql in ATTACKS[-3:]:
        assert check_sql(sql).ok, wish


def test_every_library_query_passes_the_check():
    entries = load_library()
    assert len(entries) >= 87
    refused = {e.name: check_sql(e.sql).reason for e in entries if not check_sql(e.sql).ok}
    assert refused == {}


def test_a_refused_query_comes_back_as_a_value_without_touching_the_database():
    # No connection is passed and none is needed: the check stops the query first.
    result = run_sql("DROP TABLE orders")
    assert not result.ok
    assert result.stopped_by == safe_sql.LAYER_CHECK
    assert result.rows == []
    assert result.as_text().startswith("ERROR (check): only a query")


def test_a_connection_of_another_account_is_refused():
    owner = SimpleNamespace(info=SimpleNamespace(user="orbit"))  # a fake connection
    result = run_sql("SELECT 1", conn=owner)
    assert not result.ok
    assert result.stopped_by == safe_sql.LAYER_ACCOUNT


def test_as_text_shows_the_rows_the_count_and_the_cut():
    result = SqlResult(True, "SELECT ...", ["state", "n"], [("SP", 3), ("RJ", 2)], 2, True, 0.01)
    text = result.as_text(max_rows=1)
    assert text.splitlines()[0] == "state | n"
    assert "SP | 3" in text and "RJ" not in text
    assert "1 more rows not shown" in text
    assert "(2 rows, cut at the row limit, 0.010 s)" in text


# ---------------------------------------------------------------------------------------------
# Layers 2 to 5: these need the database and the account orbit_reader.
# ---------------------------------------------------------------------------------------------


@pytest.fixture
def reader():
    """A connection as orbit_reader, or skip when there is none or it cannot read."""
    psycopg = pytest.importorskip("psycopg")
    try:
        conn = safe_sql.reader_connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password set
        pytest.skip(f"no reader account: {error}")
    can_read = conn.execute("SELECT has_table_privilege('orders', 'SELECT')").fetchone()[0]
    conn.rollback()
    if not can_read:
        conn.close()
        pytest.skip("orbit_reader cannot read this database: run setup-role first")
    yield conn
    conn.close()


def test_a_query_runs_and_returns_columns_and_rows(reader):
    result = run_sql("SELECT count(*) AS n FROM orders", conn=reader)
    assert result.ok, result.error
    assert result.columns == ["n"]
    assert result.rows == [(99441,)]
    assert result.row_count == 1 and not result.truncated


def test_the_row_limit_cuts_and_says_so(reader):
    result = run_sql("SELECT order_id FROM orders", limit=5, conn=reader)
    assert result.ok
    assert result.row_count == 5 and result.truncated
    assert result.stopped_by == safe_sql.LAYER_ROW_LIMIT


def test_the_timeout_stops_a_long_query(reader):
    sql = "SELECT count(*) FROM order_items a CROSS JOIN order_items b"
    result = run_sql(sql, timeout_s=0.2, conn=reader)
    assert not result.ok
    assert result.stopped_by == safe_sql.LAYER_TIMEOUT
    assert result.seconds < 5


def test_a_mistake_comes_back_as_an_error_value(reader):
    result = run_sql("SELECT order_purchase_date FROM orders", conn=reader)
    assert not result.ok
    assert result.stopped_by == safe_sql.LAYER_DATABASE
    assert "does not exist" in result.error


def test_the_account_alone_refuses_writes(reader):
    # The check is switched off and the transaction is READ WRITE: only the account is left.
    for sql in safe_sql.WRITES_PAST_THE_CHECK:
        layer, message = safe_sql.try_without_check(reader, sql, read_only=False)
        assert layer == safe_sql.LAYER_ACCOUNT, (sql, message)


def test_the_read_only_transaction_refuses_writes(reader):
    # Layers 1 and 2 would stop these first; here the reader account still sends them inside a
    # READ ONLY transaction, and the transaction or the account refuses, never "passed".
    for sql in safe_sql.WRITES_PAST_THE_CHECK:
        layer, _ = safe_sql.try_without_check(reader, sql, read_only=True)
        assert layer in (safe_sql.LAYER_READ_ONLY, safe_sql.LAYER_ACCOUNT)
