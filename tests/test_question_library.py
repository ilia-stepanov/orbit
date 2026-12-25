"""Tests for the question library (src/orbit/data/question_library.py) and the SQL of
'Window functions: ranking' (folder sql/038-window-functions-ranking).

Most tests need no database: they parse library files given as text, check that every
library.sql of the project reads without errors, and that time_queries.py finds the queries it
times.

The last two tests need the shop's database and are skipped when PostgreSQL cannot be reached.
They only read. One runs every query of this iteration's library.sql and compares its number
of rows. The
other compares PostgreSQL's ROW_NUMBER, RANK and DENSE_RANK with pandas, a Python library for
tables, which ranks the same numbers in its own way: rank(method="first"), "min" and "dense".
"""

import importlib.util
from pathlib import Path

import pytest

from orbit.data.question_library import load_library, parse_library

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "038-window-functions-ranking"

SAMPLE = """-- library.sql: a comment at the top, skipped.
-- name: two_numbers
-- question: Which two numbers come first?
--   The question goes on here.
-- rows: 2
SELECT 1 -- a comment inside the query stays
UNION ALL SELECT 2;

-- name: one_line
-- question: A query on one line.
-- rows: 1
SELECT 1;
"""


def test_parse_reads_names_questions_rows_and_sql():
    first, second = parse_library(SAMPLE, "sample.sql")
    assert first.name == "two_numbers"
    assert first.question == "Which two numbers come first? The question goes on here."
    assert first.rows == 2
    assert first.sql == "SELECT 1 -- a comment inside the query stays\nUNION ALL SELECT 2"
    assert first.source == "sample.sql"
    assert (second.name, second.rows, second.sql) == ("one_line", 1, "SELECT 1")


def test_parse_reads_the_other_order_of_keys_and_skips_notes():
    # The folder of 'Window functions: running totals' writes the question first, the name
    # as "query:", no rows, and a note under the name; the note must not join the name.
    text = """-- question: What is the total?
-- query: total
-- A note about the query, not part of the name.
SELECT 1;
"""
    (entry,) = parse_library(text, "other.sql")
    assert (entry.name, entry.question, entry.rows) == ("total", "What is the total?", None)


@pytest.mark.parametrize(
    "broken",
    [
        "-- name: x\n-- rows: 1\nSELECT 1;\n",  # no question
        "-- question: q\n-- rows: 1\nSELECT 1;\n",  # no name
        "-- name: x\n-- question: q\n-- rows: many\nSELECT 1;\n",  # rows is not a number
        "-- name: x\n-- question: q\n-- rows: 1\n",  # no query
        "-- name: x\n-- question: q\n-- rows: 1\nSELECT 1\n",  # no semicolon
        "-- just a comment\nSELECT 1;\n",  # a query without name and question
    ],
)
def test_parse_refuses_a_broken_entry(broken):
    with pytest.raises(ValueError):
        parse_library(broken, "broken.sql")


def test_load_refuses_a_name_used_twice(tmp_path):
    for folder in ("001-a", "002-b"):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "library.sql").write_text(SAMPLE)
    with pytest.raises(ValueError, match="two_numbers"):
        load_library(tmp_path)


def ranking_entries():
    """The entries of this iteration's library.sql."""
    return parse_library((FOLDER / "library.sql").read_text(), "library.sql")


def test_the_ranking_library_has_its_questions_with_rows():
    entries = ranking_entries()
    assert len(entries) == 8
    assert len({entry.name for entry in entries}) == 8
    assert all(entry.rows is not None for entry in entries)
    assert all(entry.question.endswith(("?", ".")) for entry in entries)
    top3 = {entry.name: entry.rows for entry in entries if entry.name.startswith("top3")}
    assert top3 == {
        "top3_sellers_by_revenue_per_city": 1083,
        "top3_sellers_by_orders_per_city": 1095,
    }


def test_the_whole_project_library_reads():
    # Every library.sql of the phase, together: they parse, and no name is used twice.
    names = {entry.name for entry in load_library()}
    assert {entry.name for entry in ranking_entries()} <= names


def load_time_queries():
    """Import sql/038-window-functions-ranking/time_queries.py, which is not in a package."""
    spec = importlib.util.spec_from_file_location("time_queries_038", FOLDER / "time_queries.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_every_timed_query_is_in_the_sql_files():
    module = load_time_queries()
    queries = module.all_queries()
    assert {name for name, _ in module.WAYS} <= set(queries)
    # Every timed query answers with one count, so the times compare the same work.
    assert all("count(*)" in queries[name] for name, _ in module.WAYS)


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_every_ranking_query_gives_its_rows():
    from orbit.data.question_library import check_entry

    conn = shop_connection()
    try:
        failures = {}
        for entry in ranking_entries():
            ok, report = check_entry(conn, entry)
            if not ok:
                failures[entry.name] = report
    finally:
        conn.close()
    assert failures == {}


def test_rankings_agree_with_pandas():
    pd = pytest.importorskip("pandas")
    conn = shop_connection()
    sql = """
        WITH seller_orders AS (
            SELECT s.seller_id, s.seller_state, s.seller_city,
                   count(DISTINCT i.order_id) AS orders
            FROM sellers AS s JOIN order_items AS i ON i.seller_id = s.seller_id
            GROUP BY s.seller_id, s.seller_state, s.seller_city
        )
        SELECT seller_id, seller_state, seller_city, orders,
               row_number() OVER (PARTITION BY seller_state, seller_city
                                  ORDER BY orders DESC, seller_id) AS row_number,
               rank()       OVER w AS rank,
               dense_rank() OVER w AS dense_rank
        FROM seller_orders
        WINDOW w AS (PARTITION BY seller_state, seller_city ORDER BY orders DESC)
    """
    try:
        cursor = conn.execute(sql)
        columns = [column.name for column in cursor.description]
        table = pd.DataFrame(cursor.fetchall(), columns=columns)
    finally:
        conn.rollback()
        conn.close()
    # pandas ranks inside each city with groupby(...).rank(). "first" numbers tied rows in
    # the order they appear, so the rows are sorted by seller_id first: the same tie-breaker.
    table = table.sort_values("seller_id")
    by_city = table.groupby(["seller_state", "seller_city"])["orders"]
    for method, column in (("first", "row_number"), ("min", "rank"), ("dense", "dense_rank")):
        expected = by_city.rank(method=method, ascending=False).astype(int)
        assert (expected == table[column]).all(), column
    # The numbers of the page: rows on places 1 to 3 for each function.
    kept = [int((table[c] <= 3).sum()) for c in ("row_number", "rank", "dense_rank")]
    assert kept == [1083, 1095, 1100]
