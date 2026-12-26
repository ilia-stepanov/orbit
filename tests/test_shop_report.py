"""Tests for the shop report (src/orbit/data/shop_report.py).

Most tests need no database: they check the SQL text of the five questions against the rules
of 'SELECT and the order of execution', and the table printing with made-up rows and a fake
connection. The last test runs the report against the real database, and is skipped when
PostgreSQL cannot be reached (for example on a laptop without Docker).
"""

from decimal import Decimal

import pytest

from orbit.data.shop_report import (
    REPORT,
    format_table,
    format_value,
    print_report,
    run_query,
)


def words(sql: str) -> list[str]:
    """The words of a query in capital letters, without its -- comments."""
    lines = [line.split("--")[0] for line in sql.splitlines()]
    return " ".join(lines).upper().split()


# --- The SQL text of the five questions ------------------------------------------------------


def test_titles_are_unique():
    titles = [query.title for query in REPORT]
    assert len(titles) == len(set(titles))


@pytest.mark.parametrize("query", REPORT, ids=lambda query: query.title)
def test_limit_comes_with_order_by(query):
    # LIMIT without ORDER BY keeps whichever rows happen to come first: a random answer.
    sql = words(query.sql)
    if "LIMIT" in sql:
        assert "ORDER" in sql, "LIMIT without ORDER BY gives a different top on different days"


@pytest.mark.parametrize("query", REPORT, ids=lambda query: query.title)
def test_no_select_star(query):
    # A report names its columns: SELECT * would change when someone adds a column.
    assert "*" not in " ".join(words(query.sql)).replace("COUNT(*)", "")


@pytest.mark.parametrize("query", REPORT, ids=lambda query: query.title)
def test_no_aggregate_in_where(query):
    # The database refuses count(), sum() ... in WHERE: WHERE runs before the groups exist.
    sql = words(query.sql)
    if "WHERE" not in sql:
        return
    start = sql.index("WHERE")
    ends = [sql.index(word) for word in ("GROUP", "HAVING", "ORDER", "LIMIT") if word in sql]
    where_part = " ".join(sql[start : min(ends, default=len(sql))])
    for function in ("COUNT(", "SUM(", "AVG(", "MIN(", "MAX("):
        assert function not in where_part


def test_clauses_are_typed_in_the_usual_order():
    # SQL requires this written order; the order of execution is a different one.
    order = ["SELECT", "FROM", "WHERE", "GROUP", "HAVING", "ORDER", "LIMIT"]
    for query in REPORT:
        sql = words(query.sql)
        positions = [sql.index(word) for word in order if word in sql]
        assert positions == sorted(positions), query.title


def test_every_part_of_a_query_is_used_somewhere():
    text = " ".join(" ".join(words(query.sql)) for query in REPORT)
    for part in ("SELECT", "FROM", "WHERE", "GROUP BY", "HAVING", "ORDER BY", "LIMIT", "DISTINCT"):
        assert part in text


# --- Printing ---------------------------------------------------------------------------------


def test_format_value():
    assert format_value(99441) == "99,441"
    assert format_value(Decimal("13591643.70")) == "13,591,643.70"  # keeps the final zero
    assert format_value(Decimal("1.14")) == "1.14"
    assert format_value(None) == "NULL"
    assert format_value("SP") == "SP"
    assert format_value(True) == "True"


def test_format_table_aligns_numbers_right_and_text_left():
    table = format_table(["state", "orders"], [("SP", 41746), ("RJ", 12852), ("AC", 81)])
    assert table.splitlines() == [
        "state | orders",
        "------+-------",
        "SP    | 41,746",
        "RJ    | 12,852",
        "AC    |     81",
    ]


def test_format_table_without_rows():
    assert format_table(["orders"], []).splitlines() == ["orders", "------"]


class FakeColumn:
    """Stands in for psycopg's description of one column: it has a .name."""

    def __init__(self, name):
        self.name = name


class FakeConnection:
    """Stands in for a database connection: remembers the SQL, answers with fixed rows."""

    def __init__(self):
        self.sent = []

    def execute(self, sql):
        self.sent.append(sql)
        return self

    @property
    def description(self):
        return [FakeColumn("order_status"), FakeColumn("orders")]

    def fetchall(self):
        return [("delivered", 96478), ("shipped", 1107)]


def test_run_query_returns_column_names_and_rows():
    conn = FakeConnection()
    columns, rows = run_query(conn, "SELECT 1")
    assert columns == ["order_status", "orders"]
    assert rows == [("delivered", 96478), ("shipped", 1107)]
    assert conn.sent == ["SELECT 1"]


def test_print_report_sends_every_question(capsys):
    conn = FakeConnection()
    print_report(conn)
    assert conn.sent == [query.sql for query in REPORT]
    out = capsys.readouterr().out
    for query in REPORT:
        assert query.title in out
    assert "96,478" in out


# --- Against the real database (skipped without one) ------------------------------------------


def test_report_on_the_real_database():
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        answers = {query.title: run_query(conn, query.sql) for query in REPORT}
    _, statuses = answers["Orders by status"]
    assert sum(count for _, count in statuses) == 99441
    columns, (money,) = answers["Items, orders and money"]
    assert dict(zip(columns, money))["revenue"] == Decimal("13591643.70")
    _, sellers = answers["Sellers with the highest average price"]
    assert len(sellers) == 10 and all(items >= 100 for _, items, _, _ in sellers)
