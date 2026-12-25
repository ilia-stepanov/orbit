"""Tests for the SQL of 'Window functions: running totals' (sql/039-window-functions-running-totals).

The first tests need no database. They read the SQL files as text and check that every query
the timing script needs is there, and that every entry of library.sql has a question, a name and
a query. Two small helper functions, a running total and a seven-calendar-day sum written in
plain Python, are checked on a few made-up days with a gap.

The last tests need the shop's database and are skipped when PostgreSQL cannot be reached. They
run revenue_trend.sql inside a transaction and throw it away at the end (ROLLBACK), compare the
view with the plain Python helpers day by day, run every entry of library.sql, and check the
numbers that the page shows.
"""

import importlib.util
import re
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "039-window-functions-running-totals"


def load_timing_script():
    """Import time_running_totals.py (the folder name has hyphens, so no plain import works)."""
    spec = importlib.util.spec_from_file_location(
        "time_running_totals", FOLDER / "time_running_totals.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def library_entries() -> list[tuple[str, str]]:
    """Read library.sql and return a list of (question, query name), in the order of the file."""
    entries, question = [], None
    for line in (FOLDER / "library.sql").read_text().splitlines():
        if line.startswith("-- question: "):
            question = line.removeprefix("-- question: ").strip()
        elif line.startswith("-- query: "):
            assert question, f"{line} has no question above it"
            entries.append((question, line.removeprefix("-- query: ").strip()))
            question = None
    return entries


def running_totals(values: list[Decimal]) -> list[Decimal]:
    """The running total of a list, in plain Python: [1, 2, 3] gives [1, 3, 6]."""
    totals, total = [], Decimal(0)
    for value in values:
        total += value
        totals.append(total)
    return totals


def calendar_window_sums(days: list[date], values: list[Decimal], width: int) -> list[Decimal]:
    """For each day, the sum of the values of the days from (day - width + 1) to that day.

    A day without a row adds nothing, as a day without sales. This is what
    RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW computes for width = 7.
    """
    by_day = dict(zip(days, values, strict=True))
    return [
        sum((by_day.get(day - timedelta(days=k), Decimal(0)) for k in range(width)), Decimal(0))
        for day in days
    ]


# --- Tests without a database ------------------------------------------------------------------


def test_running_totals_and_calendar_window_on_made_up_days():
    days = [date(2024, 1, 1), date(2024, 1, 2), date(2024, 1, 10), date(2024, 1, 11)]
    values = [Decimal(10), Decimal(20), Decimal(5), Decimal(1)]
    assert running_totals(values) == [10, 30, 35, 36]
    # On 10 January the seven days are 4 to 10 January: only 10 January itself has a row.
    # "The last 7 rows" would have added 1 and 2 January too.
    assert calendar_window_sums(days, values, 7) == [10, 30, 5, 6]


def test_every_checked_query_is_in_the_practice_files():
    queries = load_timing_script().all_queries()
    needed = {
        "rows_against_range",
        "default_against_rows_orders",
        "default_against_rows_days",
        "last_value_wrong",
        "share_with_order_by",
    }
    assert needed <= set(queries)


def test_every_library_entry_has_a_question_a_name_and_a_query():
    entries = library_entries()
    queries = load_timing_script().read_named_queries(FOLDER / "library.sql")
    names = [name for _, name in entries]
    assert len(entries) == 8
    assert len(set(names)) == len(names), "two entries have the same name"
    assert set(names) == set(queries)
    for question, name in entries:
        assert question.endswith("?"), f"{name}: a question ends with a question mark"
        assert "SELECT" in queries[name]


def test_library_frames_are_written_out():
    """Every ORDER BY inside an OVER (...) or a WINDOW of the library names its frame."""
    text = (FOLDER / "library.sql").read_text()
    for window in re.findall(r"(?:OVER|AS) \(([^()]*ORDER BY[^()]*)\)", text):
        assert re.search(r"\b(ROWS|RANGE|GROUPS)\b", window), f"no frame in: {window}"


# --- Tests with the shop's database --------------------------------------------------------------


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_the_view_agrees_with_plain_python():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        conn.execute((FOLDER / "revenue_trend.sql").read_text())
        rows = conn.execute(
            "SELECT day, revenue, running_total, year_to_date, revenue_7_days, avg_7_days,"
            " full_week FROM daily_revenue_trend ORDER BY day"
        ).fetchall()
    finally:
        conn.rollback()
        conn.close()
    days = [row[0] for row in rows]
    revenue = [row[1] for row in rows]
    assert len(rows) == 616
    assert [row[2] for row in rows] == running_totals(revenue)
    assert rows[-1][2] == Decimal("13591643.70")  # the total of all items, to the cent
    assert [row[4] for row in rows] == calendar_window_sums(days, revenue, 7)
    assert all(row[5] == round(row[4] / 7, 2) for row in rows)
    assert sum(not row[6] for row in rows) == 2  # 4 and 5 September 2016
    by_day = {row[0]: row for row in rows}
    assert by_day[date(2018, 1, 1)][3] == by_day[date(2018, 1, 1)][1]  # a new year starts at 0
    assert by_day[date(2017, 11, 24)][5] == Decimal("49159.88")  # Black Friday's average


def test_every_library_query_runs_and_gives_the_page_numbers():
    queries = load_timing_script().read_named_queries(FOLDER / "library.sql")
    conn = shop_connection()
    try:
        answers = {name: conn.execute(sql).fetchall() for name, sql in queries.items()}
    finally:
        conn.rollback()
        conn.close()
    assert all(answers.values()), "every question has at least one row of answer"
    assert answers["library_half_of_revenue"][0][0] == date(2018, 1, 19)
    states = answers["library_state_shares"]
    assert (states[0][0], states[0][2], states[2][3]) == ("SP", Decimal("38.28"), Decimal("63.37"))
    assert answers["library_states_for_80_percent"] == [(7,)]
    november = [row for row in answers["library_first_and_last_day"] if row[0] == date(2017, 11, 1)]
    assert november[0][4] == Decimal("31322.74")


def test_the_traps_of_the_page():
    queries = load_timing_script().all_queries()
    conn = shop_connection()
    try:
        orders = conn.execute(queries["default_against_rows_orders"]).fetchone()
        days = conn.execute(queries["default_against_rows_days"]).fetchone()
        last_value = conn.execute(queries["last_value_wrong"]).fetchone()
        shares = conn.execute(queries["share_with_order_by"]).fetchone()
        disagree = conn.execute(queries["rows_against_range"]).fetchall()
    finally:
        conn.rollback()
        conn.close()
    assert orders == (98666, 98050, 616, 98666)  # default frame: one value per day
    assert days == (616, 0)  # no ties among days, so no difference
    assert last_value == (616, 592)  # wrong on every day but the last of each month
    assert shares == (Decimal("100.00"), Decimal("446.68"))
    assert sum(row[1] for row in disagree) == 15  # ROWS and RANGE differ only at the gaps
