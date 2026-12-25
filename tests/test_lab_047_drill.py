"""Tests for the lab of iteration 047 (why did the number drop?).

They check the small Python functions of labs/047-why-did-the-number-drop/drill.py on rows
written by hand, without a database:
    compared_days()      the day and the same weekday of the 4 weeks before
    split_change()       today and the usual day of every segment
    points()             a change as percentage points of the total usual revenue
    compare_with_usual() the day against the average and the median of the usual days
The last test needs the shop's database and is skipped when PostgreSQL cannot be reached: it
checks that the SQL query of drill.py gives the same split as split_change() on a real day.
"""

import sys
from datetime import date
from pathlib import Path

import pytest

LAB = Path(__file__).parent.parent / "labs" / "047-why-did-the-number-drop"
sys.path.insert(0, str(LAB))  # so that "import drill" finds the lab's file

# This import must come after the line above.
import drill

TUESDAY = date(2018, 4, 3)


def test_compared_days_are_the_same_weekday():
    days = drill.compared_days(TUESDAY)
    assert days == [
        date(2018, 4, 3),
        date(2018, 3, 27),
        date(2018, 3, 20),
        date(2018, 3, 13),
        date(2018, 3, 6),
    ]
    assert {d.weekday() for d in days} == {1}  # all Tuesdays


def fake_rows():
    """A made-up shop with three states on five Tuesdays.

    RS sells 100 every week and nothing today (a whole segment gone); SP sells 400 every week
    and 380 today; AM is new today with 20.
    """
    rows = []
    for day in drill.compared_days(TUESDAY)[1:]:
        rows += [("RS", day, 100), ("SP", day, 300), ("SP", day, 100)]
    rows += [("SP", TUESDAY, 380), ("AM", TUESDAY, 20)]
    return rows


def test_split_change_finds_today_and_usual():
    segments = drill.split_change(fake_rows(), TUESDAY)
    by_name = {s.name: s for s in segments}
    assert by_name["RS"] == drill.Segment("RS", 0.0, 100.0)  # gone: today 0
    assert by_name["SP"] == drill.Segment("SP", 380.0, 400.0)
    assert by_name["AM"] == drill.Segment("AM", 20.0, 0.0)  # new: usual 0
    # The biggest loss comes first.
    assert [s.name for s in segments] == ["RS", "SP", "AM"]
    assert [s.change for s in segments] == [-100.0, -20.0, 20.0]


def test_points_add_up_to_the_total_change():
    segments = drill.split_change(fake_rows(), TUESDAY)
    total_today = sum(s.today for s in segments)  # 400
    total_usual = sum(s.usual for s in segments)  # 500
    total_pct = 100 * (total_today - total_usual) / total_usual  # -20%
    parts = [drill.points(s.change, total_usual) for s in segments]
    assert parts == pytest.approx([-20.0, -4.0, 4.0])
    assert sum(parts) == pytest.approx(total_pct)


def test_points_example_from_the_page():
    # RS in the made-up case: usual 2,191.69 of a usual Tuesday of 36,432.57, today 0.
    assert drill.points(-2191.69, 36432.57) == pytest.approx(-6.016, abs=0.001)


def test_compare_with_usual_average_and_median():
    # The four Tuesdays before 3 April 2018 and the day as the 06:00 report saw it.
    usual = [34732.56, 35749.47, 36074.24, 39173.99]
    result = drill.compare_with_usual(32792.31, usual)
    assert result["average"] == pytest.approx(36432.565)
    assert result["median"] == pytest.approx((35749.47 + 36074.24) / 2)
    assert result["vs_average_pct"] == pytest.approx(-9.99, abs=0.01)
    assert result["vs_median_pct"] == pytest.approx(-8.69, abs=0.01)
    assert (result["lowest"], result["highest"]) == (34732.56, 39173.99)


def test_money_format():
    assert drill.money(36432.565) == "36,432.57"
    assert drill.money(-0.5) == "-0.50"


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_sql_split_matches_python_on_a_real_day():
    day = date(2018, 5, 23)
    params = {"day": day, "days": drill.compared_days(day), "as_of": None}
    source = drill.SOURCES["shop"]
    segment = drill.DIMENSIONS["customer state"]
    with shop_connection() as conn:
        sql = drill.CONTRIBUTIONS.format(source=source, segment=segment, weeks=drill.WEEKS)
        from_sql = [(name, float(t), float(u)) for name, t, u, _, _ in conn.execute(sql, params)]
        raw = conn.execute(
            f"WITH sales AS ({source}) SELECT customer_state, purchased_at::date, price"
            " FROM sales WHERE purchased_at::date = ANY(%(days)s)",
            params,
        ).fetchall()
    from_python = [(s.name, s.today, s.usual) for s in drill.split_change(raw, day)]
    assert len(from_sql) == len(from_python) == 25
    for (n1, t1, u1), (n2, t2, u2) in zip(from_sql, from_python, strict=True):
        assert n1 == n2
        assert t1 == pytest.approx(t2) and u1 == pytest.approx(u2)
