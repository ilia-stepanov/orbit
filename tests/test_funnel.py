"""Tests for 'Funnels and pivots': orbit.data.funnel and the SQL files of the iteration.

Most tests need no database. They check the arithmetic of conversions (step rates, the ratio
of sums against the plain average of ratios, with the shop's real monthly numbers), the text
of the funnel query, and the plain Python funnel on a few made-up events: a visit that goes
all the way, one that stops at the basket, and one that crosses midnight.

The last tests need the shop's database with the table events (made by
`uv run python -m orbit.data.visits`). They are skipped when PostgreSQL cannot be reached or
the table is missing. They compare the SQL funnel with the plain Python funnel on one day of
real events, and check the totals that the page shows.
"""

import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import pytest

from orbit.data.funnel import (
    SEGMENTS,
    STEPS,
    Funnel,
    funnel_in_python,
    funnel_sql,
    mean_of_ratios,
    overall_rate,
    percent,
    ratio_of_sums,
    report,
    step_rates,
)
from orbit.data.question_library import parse_library

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "043-funnels-and-pivots"

# The shop's months: (visitor-days with a payment, visitor-days with a page view).
MONTHS = [(6912, 82191), (6495, 124905), (6150, 147361), (5782, 159123)]


def at(hour: int, minute: int = 0, day: int = 14) -> datetime:
    """A moment on 14 May 2018 (or another day of May), in UTC, for the made-up events."""
    return datetime(2018, 5, day, hour, minute, tzinfo=UTC)


def test_step_rates_and_overall_rate():
    counts = (513580, 86621, 43619, 25293)  # the shop's funnel, steps in order
    rates = step_rates(counts)
    assert [round(r, 3) for r in rates] == [0.169, 0.504, 0.580]
    # The overall rate is the product of the step rates: the middle steps cancel out.
    assert overall_rate(counts) == pytest.approx(rates[0] * rates[1] * rates[2])
    assert percent(overall_rate(counts)) == "4.9%"


def test_step_rates_survive_an_empty_step():
    assert step_rates((10, 0, 0, 0)) == [0.0, None, None]
    assert overall_rate((0, 0, 0, 0)) is None
    assert percent(None) == "-"


def test_average_of_percentages_is_not_the_percentage_of_the_totals():
    # The page's example: 4.93% for all months together, 5.35% as the average of the months.
    assert round(100 * ratio_of_sums(MONTHS), 2) == 4.93
    assert round(100 * mean_of_ratios(MONTHS), 2) == 5.35
    # With groups of equal size the two agree.
    same_size = [(1, 10), (3, 10)]
    assert ratio_of_sums(same_size) == pytest.approx(mean_of_ratios(same_size))


def test_ratio_of_sums_is_the_weighted_average_of_the_rates():
    total = sum(bottom for _, bottom in MONTHS)
    weighted = sum((top / bottom) * (bottom / total) for top, bottom in MONTHS)
    assert ratio_of_sums(MONTHS) == pytest.approx(weighted)


def test_funnel_sql_refuses_an_unknown_column():
    with pytest.raises(ValueError):
        funnel_sql(by="visitor_id; DROP TABLE events")
    for column in SEGMENTS:
        assert f"{column} AS segment" in funnel_sql(by=column)


def test_funnel_sql_in_order_chains_every_step_back_to_the_page_view():
    sql = funnel_sql()
    assert "paid > checked_out AND checked_out > carted AND carted > viewed" in sql
    assert "America/Sao_Paulo" in sql  # the shop's day, not the UTC day
    assert "%(first_day)s" not in sql
    any_order = funnel_sql(in_order=False)
    assert "paid IS NOT NULL" in any_order and "carted > viewed" not in any_order
    assert "BETWEEN %(first_day)s AND %(last_day)s" in funnel_sql(days=True)


def test_python_funnel_on_made_up_visits():
    d = date(2018, 5, 14)
    events = [
        # A: views, basket, checkout, payment, in order.
        ("A", d, at(10), "page_view"),
        ("A", d, at(10, 2), "add_to_cart"),
        ("A", d, at(10, 3), "checkout"),
        ("A", d, at(10, 4), "payment"),
        ("A", d, at(9), "page_view"),  # an earlier view: the first view counts
        # B: views and a basket, then leaves.
        ("B", d, at(11), "page_view"),
        ("B", d, at(11, 5), "add_to_cart"),
        # C: a visit that began yesterday: the payment comes first, today's views later.
        ("C", d, at(0, 3), "payment"),
        ("C", d, at(20), "page_view"),
        # D: only views.
        ("D", d, at(12), "page_view"),
    ]
    assert funnel_in_python(events) == (4, 2, 1, 1)
    # In any order, C's payment counts too.
    assert funnel_in_python(events, in_order=False) == (4, 2, 1, 2)


def test_python_funnel_counts_a_visitor_once_per_day():
    events = [
        ("A", date(2018, 5, 14), at(10), "page_view"),
        ("A", date(2018, 5, 14), at(11), "page_view"),
        ("A", date(2018, 5, 15), at(10, day=15), "page_view"),
        ("A", date(2018, 5, 15), at(10, 1, day=15), "add_to_cart"),
    ]
    # Two units (two days), one of them with a basket.
    assert funnel_in_python(events) == (2, 1, 0, 0)


def test_report_has_one_line_per_funnel():
    text = report([Funnel("all", 513642, (513580, 86621, 43619, 25293))])
    lines = text.splitlines()
    assert len(lines) == 2 and "page_view" in lines[0]
    assert "513,580" in lines[1] and "16.9%" in lines[1] and "4.9%" in lines[1]


def test_library_entries_have_names_questions_and_rows():
    entries = parse_library((FOLDER / "library.sql").read_text(encoding="utf-8"), "043")
    assert len(entries) == 13
    assert all(entry.rows is not None for entry in entries)
    names = {entry.name for entry in entries}
    assert {"funnel_per_visitor_day", "conversion_device_channel_cube"} <= names


def test_sql_files_change_nothing_in_the_shop():
    # The practice files only read; the only table they make is a temporary one. Comment
    # lines and psql's \echo lines (titles) are left out, so that a word like "drop" in an
    # explanation does not count.
    for path in FOLDER.glob("*.sql"):
        lines = path.read_text(encoding="utf-8").upper().splitlines()
        code = "\n".join(line for line in lines if not line.lstrip().startswith(("--", "\\")))
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", code), path.name
        assert "CREATE TABLE" not in code, path.name


# ---------------------------------------------------------------------------------------------
# With the shop's database.
# ---------------------------------------------------------------------------------------------


def events_connection():
    """Connect to the shop's database, or skip when it or the table events is missing."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")
    if conn.execute("SELECT to_regclass('events')").fetchone()[0] is None:
        conn.close()
        pytest.skip("no table events: run `uv run python -m orbit.data.visits` first")
    return conn


def test_sql_funnel_agrees_with_python_on_one_day():
    from orbit.data.funnel import run_funnel

    day = date(2018, 5, 14)
    with events_connection() as conn:
        rows = conn.execute(
            """SELECT visitor_id, (event_time AT TIME ZONE 'America/Sao_Paulo')::date,
                      event_time, event_type
               FROM events
               WHERE event_time >= %s AND event_time < %s""",
            # 14 May on the shop's clock: 03:00 UTC to 03:00 UTC the next day
            (datetime(2018, 5, 14, 3, tzinfo=UTC), datetime(2018, 5, 15, 3, tzinfo=UTC)),
        ).fetchall()
        for in_order in (True, False):
            (sql,) = run_funnel(conn, in_order=in_order, first_day=day, last_day=day)
            assert sql.counts == funnel_in_python(rows, in_order=in_order)
    assert len(rows) > 10_000  # a busy Monday, not an empty day
    assert {row[1] for row in rows} == {day}
    assert timedelta(0) < max(r[2] for r in rows) - min(r[2] for r in rows)


def test_funnel_totals_on_the_page():
    from orbit.data.funnel import run_funnel

    with events_connection() as conn:
        (in_order,) = run_funnel(conn)
        (any_order,) = run_funnel(conn, in_order=False)
        by_device = run_funnel(conn, by="device")
    assert in_order.counts == (513580, 86621, 43619, 25293)
    assert any_order.counts == (513580, 86707, 43709, 25339)
    assert [f.segment for f in by_device] == ["desktop", "mobile", "tablet"]
    # A split changes the unit: the devices hold more page-view units than the shop.
    assert sum(f.counts[0] for f in by_device) > in_order.counts[0]
    assert STEPS[0] == "page_view"
