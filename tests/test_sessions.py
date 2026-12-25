"""Tests for 'Sessions, streaks and overlaps': orbit.data.sessions and its library.sql.

Most tests need no database: they check the Python versions of the calculations on small
examples worked out by hand, and on a small world made up by the visits generator, where
the session count must agree with the generator's own count_sessions().

The last test needs the shop's database with the table events, and is skipped when
PostgreSQL cannot be reached or the table is missing. It runs the session counts of
library.sql and compares them with count_sessions() on the same rows.
"""

from datetime import UTC, date, datetime, timedelta

import pytest

from orbit.data.question_library import load_library
from orbit.data.sessions import (
    TIMED_ENTRIES,
    Click,
    Session,
    Streak,
    find_streaks,
    library_entries,
    merge_intervals,
    peak_concurrency,
    python_answers,
    split_sessions,
)
from orbit.data.visits import Order, Product, count_sessions, generate


def at(hh: int, mm: int, ss: int = 0, day: int = 2) -> datetime:
    """A UTC moment on May `day`, 2018, for short examples."""
    return datetime(2018, 5, day, hh, mm, ss, tzinfo=UTC)


# The visitor from Parana of the page, in UTC (the page shows Brasilia time, 3 hours behind).
PARANA = [
    at(13, 52, 3),
    at(13, 53, 54),
    at(0, 2, 15, day=3),
    at(0, 2, 35, day=3),
    at(0, 4, 18, day=3),
    at(0, 39, 50, day=3),
    at(0, 40, 2, day=3),
    at(0, 44, 17, day=3),
    at(1, 1, 31, day=3),
]


def test_split_sessions_by_three_rules():
    # The page: the same nine clicks give 4, 3 and 2 sessions.
    assert len(split_sessions(PARANA, timedelta(minutes=10))) == 4
    assert len(split_sessions(PARANA, timedelta(minutes=30))) == 3
    assert len(split_sessions(PARANA, timedelta(minutes=60))) == 2
    sessions = split_sessions(reversed(PARANA))  # any order: it sorts first
    assert sessions[1] == Session(at(0, 2, 15, day=3), at(0, 4, 18, day=3), 3)
    assert sessions[2].events == 4


def test_exactly_the_gap_stays_in_the_session():
    # "More than 30 minutes" starts a new session; exactly 30 minutes does not.
    assert len(split_sessions([at(10, 0), at(10, 30)])) == 1
    assert len(split_sessions([at(10, 0), at(10, 30, 1)])) == 2


def test_split_sessions_agrees_with_count_sessions():
    clicks = [Click("a", t) for t in PARANA] + [Click("b", at(9, 0)), Click("b", at(9, 45))]
    for minutes in (10, 30, 60):
        gap = timedelta(minutes=minutes)
        ours = len(split_sessions(PARANA, gap)) + len(split_sessions([at(9, 0), at(9, 45)], gap))
        assert ours == count_sessions(clicks, gap)


def test_find_streaks_gaps_and_islands():
    days = [date(2018, 5, d) for d in (25, 18, 19, 23, 24, 25)]  # unsorted, with a repeat
    assert find_streaks(days) == [
        Streak(date(2018, 5, 18), date(2018, 5, 19), 2),
        Streak(date(2018, 5, 23), date(2018, 5, 25), 3),
    ]
    # Across the end of a month: 30 May, 31 May and 1 June are three days in a row.
    month_end = [date(2018, 5, 30), date(2018, 5, 31), date(2018, 6, 1)]
    assert find_streaks(month_end) == [Streak(date(2018, 5, 30), date(2018, 6, 1), 3)]
    assert find_streaks([]) == []


def test_peak_counts_closed_intervals():
    assert peak_concurrency([(1, 3), (3, 5), (4, 6)]) == (2, 3)  # 3 is in both of the first two
    assert peak_concurrency([(1, 2), (3, 4)]) == (1, 1)
    assert peak_concurrency([(5, 5), (5, 5), (1, 9)]) == (3, 5)  # one-event sessions count
    assert peak_concurrency([]) == (0, None)


def test_peak_agrees_with_counting_every_moment():
    # A brute-force check: at every start, count the intervals open at that moment.
    intervals = [(s, s + length) for s, length in zip(range(0, 60, 3), [7, 0, 2, 9, 4] * 4)]
    brute = max(sum(1 for a, b in intervals if a <= t <= b) for t, _ in intervals)
    assert peak_concurrency(intervals)[0] == brute


def test_merge_intervals():
    assert merge_intervals([(7, 8), (2, 4), (1, 3), (4, 5)]) == [(1, 5), (7, 8)]
    assert merge_intervals([(1, 10), (2, 3)]) == [(1, 10)]  # one inside another
    assert merge_intervals([]) == []


PRODUCTS = [Product(f"p{n}", "toys", 10 - n) for n in range(5)]
ORDERS = [
    Order(
        f"o{n}",
        f"person{n % 4}",
        "SP",
        datetime(2018, 4, 3, 20, n) + timedelta(days=5 * n),
        ("p1",),
    )
    for n in range(20)
]


def test_python_answers_on_a_small_made_up_world():
    visits = generate(ORDERS, PRODUCTS, seed=11, anon_visitors=800)
    clicks = [Click(e.visitor_id, e.event_time) for e in visits.events]
    answers = python_answers(clicks)
    # The generator promises its own session count, and both Python ways must agree with it.
    assert answers["sessions_30"] == visits.sessions == answers["sessions_30_split"]
    # Pauses of 10 to 25 minutes inside sessions: a 10-minute rule cuts more sessions.
    assert answers["sessions_10"] > answers["sessions_30"] >= answers["sessions_60"]
    assert answers["visitors_with_3_day_streak"] > 0  # loyal visitors make streaks
    assert answers["peak"] >= 1 and answers["busy_periods"] >= 1


def test_the_library_has_the_timed_entries_with_rows():
    entries = library_entries()
    assert set(TIMED_ENTRIES) <= set(entries)
    for entry in entries.values():
        assert entry.rows is not None and "events" in entry.sql
    assert len(load_library()) >= len(entries)  # the whole library still reads


def shop_database():
    """Connect to the shop's database with the table events, or skip the test."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        conn = connect(connect_timeout=3)
    except (psycopg.Error, SystemExit) as error:
        pytest.skip(f"no shop database: {error}")
    if conn.execute("SELECT to_regclass('events')").fetchone()[0] is None:
        conn.close()
        pytest.skip("no table events: run uv run python -m orbit.data.visits")
    return conn


def test_sql_sessions_agree_with_count_sessions():
    from orbit.data.question_library import run_entry
    from orbit.data.sessions import read_clicks

    with shop_database() as conn:
        columns, rows = run_entry(conn, library_entries()["sessions_by_gap_10_30_60"])
        sql = dict(zip(columns, rows[0], strict=True))
        clicks = read_clicks(conn)
    for minutes in (10, 30, 60):
        assert sql[f"sessions_{minutes}_min"] == count_sessions(clicks, timedelta(minutes=minutes))
