"""Tests for 'Window functions: comparing rows in time': orbit.data.growth and growth_views.sql.

Most tests need no database: they check the small Python twins of the SQL (growth_pct, lag,
months_before, by_calendar) on made-up numbers, among them a series with a missing month like
November 2016 in the shop's data.

The last test needs the shop's database and is skipped when PostgreSQL cannot be reached. It
runs growth_views.sql inside a transaction and throws it away at the end (ROLLBACK), and
checks the views against the same numbers computed another way: monthly revenue straight from
the tables, and the growth computed in Python.
"""

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from orbit.data.growth import by_calendar, growth_pct, lag, months_before, show

PROJECT = Path(__file__).resolve().parents[1]
FOLDER = PROJECT / "sql" / "040-window-functions-comparing-rows-in-time"


def test_growth_pct_examples():
    assert growth_pct(Decimal(250), Decimal(200)) == Decimal("25.0")
    assert growth_pct(Decimal(150), Decimal(200)) == Decimal("-25.0")
    # The shop's March 2018 against February 2018: +16.5%.
    assert growth_pct(Decimal("983213.44"), Decimal("844178.71")) == Decimal("16.5")


def test_growth_pct_is_unknown_without_a_base():
    assert growth_pct(Decimal(5), None) is None  # no month before
    assert growth_pct(None, Decimal(5)) is None
    assert growth_pct(Decimal(5), Decimal(0)) is None  # NULLIF(old, 0): no division by zero


def test_lag_counts_places():
    assert lag([10, 20, 30]) == [None, 10, 20]
    assert lag([10, 20, 30], 2) == [None, None, 10]
    assert lag([10, 20, 30], 1, 0) == [0, 10, 20]  # the default, like LAG(x, 1, 0)


def test_months_before():
    assert months_before(date(2018, 1, 1), 1) == date(2017, 12, 1)
    assert months_before(date(2018, 3, 1), 12) == date(2017, 3, 1)
    assert months_before(date(2017, 1, 1), 13) == date(2015, 12, 1)


def test_a_missing_month_fools_lag_but_not_the_calendar():
    # Like the shop: October 2016 has sales, November 2016 has none, December 2016 has some.
    series = {date(2016, 10, 1): Decimal(100), date(2016, 12, 1): Decimal(5)}
    months = sorted(series)
    by_row = dict(zip(months, lag([series[m] for m in months]), strict=True))
    assert by_row[date(2016, 12, 1)] == Decimal(100)  # LAG: "the month before" is October
    assert by_calendar(series, 1)[date(2016, 12, 1)] is None  # truly: November, no sales


def test_show_hides_unfair_growth():
    assert show(Decimal("15.2"), True, False) == "+15.2%"
    assert show(Decimal("-4.6"), False, False) == ""
    assert show(Decimal("-4.6"), False, True) == "(-4.6%)"
    assert show(None, True, True) == ""


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


MONTHLY_REVENUE = """
SELECT date_trunc('month', o.order_purchase_timestamp)::date, sum(i.price)
FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY 1
"""


def test_the_views_agree_with_python():
    conn = shop_connection()
    try:
        # psycopg starts a transaction at the first command; nothing is committed.
        conn.execute((FOLDER / "growth_views.sql").read_text())
        view = {
            row[0]: row[1:]
            for row in conn.execute(
                "SELECT month, revenue, mom_growth_pct, yoy_growth_pct, mom_is_fair,"
                " yoy_is_fair FROM monthly_growth"
            )
        }
        revenue = dict(conn.execute(MONTHLY_REVENUE).fetchall())
        second = conn.execute(
            "SELECT count(*), count(DISTINCT person), min(waited) >= interval '0'"
            " FROM second_orders"
        ).fetchone()
    finally:
        conn.rollback()
        conn.close()

    # The same months and revenue as the tables, and the growth that Python computes by the
    # calendar: a missing month gives no growth, never the growth against the wrong month.
    assert {m: v[0] for m, v in view.items()} == revenue
    before, year_before = by_calendar(revenue, 1), by_calendar(revenue, 12)
    for month, (rev, mom, yoy, _, _) in view.items():
        assert mom == growth_pct(rev, before[month]), month
        assert yoy == growth_pct(rev, year_before[month]), month
    # The numbers of the page: no "month before" for December 2016, 17 fair month-over-month
    # comparisons and 6 fair year-over-year ones (February to July 2018).
    assert view[date(2016, 12, 1)][1] is None
    assert sum(v[3] for v in view.values()) == 17
    assert [m for m, v in sorted(view.items()) if v[4]] == [date(2018, m, 1) for m in range(2, 8)]
    # One second order per person, 2,997 people, and no negative wait.
    assert second == (2997, 2997, True)
