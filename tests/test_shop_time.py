"""Tests for 'Time, dates and missing days': orbit.data.shop_time.

Most tests need no database: they give the small Python functions made-up moments, days and
visits, and check the answers worked out by hand: which day a moment falls on in Sao Paulo
and in Manaus, the 23-hour and 25-hour days of Brazil's old summer time, the zeros of a date
spine, the ends of a ten-minute window, an as-of lookup, and the three rules of attribution.

The last tests need the shop's database and are skipped when PostgreSQL cannot be reached.
They ask PostgreSQL to read the odd clock hours (a skipped one and a doubled one) and check
that wall_clock_to_utc gives the same moments, and that the daily report has one row per day
with 0 on the days without orders.
"""

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from orbit.data.shop_time import (
    as_of,
    attribute,
    count_in_range,
    credit_by_channel,
    date_spine,
    day_range,
    fill_missing_days,
    local_day,
    paid_within,
    state_day,
    wall_clock_to_utc,
)


def utc(*parts: int) -> datetime:
    """A moment in UTC, such as utc(2018, 4, 2, 3, 20) for 2018-04-02 03:20 UTC."""
    return datetime(*parts, tzinfo=UTC)


# --- Clocks and days ----------------------------------------------------------------------------


def test_one_moment_falls_on_two_days():
    # The event 10017 of the page: 00:20 on Monday in Sao Paulo, 23:20 on Sunday in Manaus.
    moment = utc(2018, 4, 2, 3, 20, 41)
    assert local_day(moment) == date(2018, 4, 2)
    assert state_day(moment, "AM") == date(2018, 4, 1)
    assert local_day(moment, "UTC") == date(2018, 4, 2)


def test_a_naive_moment_is_refused():
    with pytest.raises(ValueError):
        local_day(datetime(2018, 4, 2, 3, 20))


def test_summer_time_changes_the_distance_between_the_cities():
    # 15:00 UTC: Sao Paulo 13:00 and Manaus 11:00 in January 2018 (summer time), 12:00 and
    # 11:00 in July 2018, and 12:00 and 11:00 in January 2026 (no summer time since 2019).
    sao_paulo, manaus = ZoneInfo("America/Sao_Paulo"), ZoneInfo("America/Manaus")
    for moment, sao_paulo_hour in [
        (utc(2018, 1, 15, 15), 13),
        (utc(2018, 7, 15, 15), 12),
        (utc(2026, 1, 15, 15), 12),
    ]:
        assert moment.astimezone(sao_paulo).hour == sao_paulo_hour
        assert moment.astimezone(manaus).hour == 11


def test_wall_clock_to_utc_on_ordinary_summer_and_winter_days():
    assert wall_clock_to_utc(datetime(2018, 1, 15, 12)) == utc(2018, 1, 15, 14)  # UTC-2
    assert wall_clock_to_utc(datetime(2018, 7, 15, 12)) == utc(2018, 7, 15, 15)  # UTC-3


def test_the_skipped_and_the_doubled_hour_follow_postgresql():
    # Skipped: 00:30 on 15 October 2017 did not exist; the offset before the jump (-3).
    assert wall_clock_to_utc(datetime(2017, 10, 15, 0, 30)) == utc(2017, 10, 15, 3, 30)
    # Doubled: 23:30 on 17 February 2018 happened twice; the offset after the change (-3).
    assert wall_clock_to_utc(datetime(2018, 2, 17, 23, 30)) == utc(2018, 2, 18, 2, 30)


def test_wall_clock_to_utc_refuses_an_aware_value():
    with pytest.raises(ValueError):
        wall_clock_to_utc(utc(2018, 1, 1))


def test_days_of_23_24_and_25_hours():
    def hours(day: date) -> float:
        start, end = day_range(day)
        return (end - start) / timedelta(hours=1)

    assert hours(date(2017, 10, 15)) == 23
    assert hours(date(2017, 10, 16)) == 24
    assert hours(date(2018, 2, 17)) == 25
    assert hours(date(2018, 5, 14)) == 24
    assert day_range(date(2018, 5, 14)) == (utc(2018, 5, 14, 3), utc(2018, 5, 15, 3))


# --- Date spines --------------------------------------------------------------------------------


def test_date_spine_includes_both_ends():
    assert date_spine(date(2018, 5, 15), date(2018, 5, 17)) == [
        date(2018, 5, 15),
        date(2018, 5, 16),
        date(2018, 5, 17),
    ]
    assert len(date_spine(date(2018, 4, 1), date(2018, 7, 31))) == 122
    assert date_spine(date(2018, 5, 17), date(2018, 5, 15)) == []


def test_fill_missing_days_writes_zero_and_keeps_the_total():
    counts = {date(2018, 5, 15): 20461, date(2018, 5, 17): 18916}  # no row for the 16th
    filled = fill_missing_days(counts, date(2018, 5, 15), date(2018, 5, 17))
    assert filled == [
        (date(2018, 5, 15), 20461),
        (date(2018, 5, 16), 0),
        (date(2018, 5, 17), 18916),
    ]
    assert sum(n for _, n in filled) == sum(counts.values())
    # The average over the days is lower than the average over the rows.
    assert sum(n for _, n in filled) / len(filled) < sum(counts.values()) / len(counts)


def test_count_in_range_is_a_half_open_range():
    moments = [utc(2018, 5, 14, 3), utc(2018, 5, 14, 12), utc(2018, 5, 15, 3)]
    start, end = day_range(date(2018, 5, 14))
    assert count_in_range(moments, start, end) == 2  # the next midnight belongs to the next day


# --- Time windows and as-of ---------------------------------------------------------------------


def test_paid_within_ten_minutes_and_its_ends():
    t = utc(2018, 5, 7, 19, 0)
    clicks = [
        ("a", t),  # paid 10:00 later: counts (the end is included)
        ("b", t),  # paid 10:01 later: too late
        ("c", t),  # paid at the same second: not later than the click
        ("d", t),  # someone else paid: not the same visitor
        ("e", t),  # paid twice within the window: still one True, not two
        ("f", t),  # paid before the click
    ]
    payments = [
        ("a", t + timedelta(minutes=10)),
        ("b", t + timedelta(minutes=10, seconds=1)),
        ("c", t),
        ("x", t + timedelta(minutes=1)),
        ("e", t + timedelta(minutes=2)),
        ("e", t + timedelta(minutes=2)),
        ("f", t - timedelta(minutes=1)),
    ]
    assert paid_within(clicks, payments) == [True, False, False, False, True, False]


def test_paid_within_finds_a_later_payment_after_an_earlier_one():
    t = utc(2018, 5, 7, 19, 0)
    payments = [("a", t - timedelta(minutes=5)), ("a", t + timedelta(minutes=3))]
    assert paid_within([("a", t)], payments) == [True]


def test_as_of_takes_the_latest_value_at_or_before():
    timeline = [(utc(2018, 5, 1, 10), "search"), (utc(2018, 5, 1, 12), "email")]
    assert as_of(timeline, utc(2018, 5, 1, 9)) is None
    assert as_of(timeline, utc(2018, 5, 1, 11)) == "search"
    assert as_of(timeline, utc(2018, 5, 1, 12)) == "email"  # "at or before" includes 12:00
    assert as_of(timeline, utc(2018, 6, 1)) == "email"


# --- Attribution --------------------------------------------------------------------------------

# The buyer of the page: four page views from social on 5 May, then a visit from search on
# 7 May that ends with the payment at 16:17:00 Brasilia time (19:17:00 UTC).
BUYER = [
    (utc(2018, 5, 5, 17, 35, 37), "social"),
    (utc(2018, 5, 5, 17, 38, 17), "social"),
    (utc(2018, 5, 7, 19, 15, 42), "search"),
    (utc(2018, 5, 7, 19, 17, 0), "search"),
]
PAID = utc(2018, 5, 7, 19, 17, 0)


def test_the_three_rules_on_the_buyer_of_the_page():
    assert attribute(BUYER, PAID, "first") == "social"
    assert attribute(BUYER, PAID, "last") == "search"
    assert attribute(BUYER, PAID, "last_non_direct") == "search"


def test_last_non_direct_skips_direct_visits():
    touches = [(utc(2018, 5, 1), "ads"), (utc(2018, 5, 3), "direct"), (utc(2018, 5, 4), "direct")]
    paid = utc(2018, 5, 4)
    assert attribute(touches, paid, "last") == "direct"
    assert attribute(touches, paid, "last_non_direct") == "ads"
    only_direct = [(utc(2018, 5, 1), "direct")]
    assert attribute(only_direct, utc(2018, 5, 2), "last_non_direct") == "direct"


def test_touches_after_the_payment_do_not_count():
    touches = [(utc(2018, 5, 1), "search"), (utc(2018, 5, 9), "email")]
    assert attribute(touches, utc(2018, 5, 2), "last") == "search"
    assert attribute(touches, utc(2018, 4, 30), "first") is None


def test_unknown_rule():
    with pytest.raises(ValueError):
        attribute(BUYER, PAID, "linear")


def test_every_rule_gives_out_every_sale_once():
    paths = [
        (BUYER, PAID),
        ([(utc(2018, 5, 1), "email"), (utc(2018, 5, 2), "direct")], utc(2018, 5, 2)),
        ([(utc(2018, 5, 1), "ads")], utc(2018, 5, 1)),
    ]
    for rule in ("first", "last", "last_non_direct"):
        assert sum(credit_by_channel(paths, rule).values()) == len(paths)
    assert credit_by_channel(paths, "first") == {"social": 1, "email": 1, "ads": 1}
    assert credit_by_channel(paths, "last") == {"search": 1, "direct": 1, "ads": 1}
    assert credit_by_channel(paths, "last_non_direct") == {"search": 1, "email": 1, "ads": 1}


# --- With the shop's database (skipped without one) ---------------------------------------------


def shop_connection():
    """Connect to the shop's database, or skip the test if it cannot be reached."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect

    try:
        return connect(connect_timeout=2)
    except (psycopg.OperationalError, SystemExit) as error:  # SystemExit: no password in .env
        pytest.skip(f"no shop database: {error}")


def test_odd_hours_agree_with_postgresql():
    conn = shop_connection()
    readings = [
        datetime(2017, 10, 15, 0, 30),  # skipped
        datetime(2018, 2, 17, 23, 30),  # doubled
        datetime(2018, 1, 15, 12, 0),  # summer
        datetime(2018, 7, 15, 12, 0),  # winter
    ]
    try:
        for wall in readings:
            row = conn.execute(
                "SELECT %s::timestamp AT TIME ZONE 'America/Sao_Paulo'", (wall,)
            ).fetchone()
            assert row[0] == wall_clock_to_utc(wall), wall
    finally:
        conn.close()


def test_daily_report_has_a_row_for_every_day():
    from orbit.data.shop_time import daily_report

    conn = shop_connection()
    try:
        # October 2016: the shop had just opened; 1 and 11 to 14 October have no orders.
        rows = daily_report(conn, date(2016, 10, 1), date(2016, 10, 14))
    finally:
        conn.close()
    assert [r["day"] for r in rows] == date_spine(date(2016, 10, 1), date(2016, 10, 14))
    assert [r["orders"] for r in rows][:2] == [0, 1]
    assert all(r["orders"] == 0 for r in rows[10:])
    assert all(r["note"] == "outside the visits" for r in rows)
