"""Tests for orbit.data.visits: the generator of made-up visits.

No database is needed: the tests give the generator a few made-up orders and products and a
small number of made-up visitors, and check the rules the later iterations rely on: the same
seed gives the same events, every real order becomes exactly one payment at its own moment,
sessions are kept more than 30 minutes apart, nothing falls on the outage days, and the
patterns (returning visitors, streaks, drop-off in the funnel, the daily rhythm in local time)
are there.
"""

from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise
from zoneinfo import ZoneInfo

import pytest

from orbit.data.visits import (
    EVENT_TYPES,
    OUTAGE_DAYS,
    SESSION_GAP,
    SHOP_TIME_ZONE,
    STATE_TIME_ZONES,
    WINDOW_END,
    WINDOW_START,
    Event,
    Order,
    Product,
    Session,
    count_sessions,
    generate,
    keep_apart,
    local_to_utc,
    shop_day,
    summary,
)

SHOP = ZoneInfo(SHOP_TIME_ZONE)

PRODUCTS = [
    Product(f"p{n:03d}", category, sold)
    for n, (category, sold) in enumerate(
        [("toys", 50), ("toys", 5), ("garden", 20), ("garden", 1), (None, 0), ("books", 9)] * 5
    )
]


def make_orders() -> list[Order]:
    """Forty made-up orders of twenty people, a few outside the window, a few on outage days."""
    orders = []
    states = ["SP", "RJ", "AM", "AC", "BA"]
    start = datetime(2018, 3, 30, 10, 0)  # two days before the window
    for n in range(40):
        person = f"person{n % 20:02d}"
        when = start + timedelta(days=3 * n, hours=n % 11, minutes=7 * n)
        orders.append(
            Order(
                order_id=f"order{n:03d}",
                person=person,
                state=states[n % 20 % 5],
                purchased_at=when,
                product_ids=(PRODUCTS[n % 30].product_id,) if n % 7 else (),
            )
        )
    # Two orders of one person five minutes apart: their sessions must merge, not vanish.
    orders.append(Order("order900", "person03", "AM", datetime(2018, 6, 1, 20, 0), ("p001",)))
    orders.append(Order("order901", "person03", "AM", datetime(2018, 6, 1, 20, 5), ("p002",)))
    return orders


ORDERS = make_orders()


@pytest.fixture(scope="module")
def visits():
    return generate(ORDERS, PRODUCTS, seed=7, anon_visitors=1500)


def paid_inside(order: Order) -> bool:
    """True if the order's moment is inside the window and not on an outage day."""
    moment = order.purchased_at.replace(tzinfo=SHOP).astimezone(UTC)
    return WINDOW_START <= moment < WINDOW_END and shop_day(moment) not in OUTAGE_DAYS


def test_same_seed_same_events(visits):
    again = generate(ORDERS, PRODUCTS, seed=7, anon_visitors=1500)
    assert again.events == visits.events
    other = generate(ORDERS, PRODUCTS, seed=8, anon_visitors=1500)
    assert other.events != visits.events


def test_every_real_order_is_one_payment_at_its_moment(visits):
    payments = {e.order_id: e for e in visits.events if e.event_type == "payment"}
    expected = {o.order_id: o for o in ORDERS if paid_inside(o)}
    assert set(payments) == set(expected)
    for order_id, event in payments.items():
        order = expected[order_id]
        assert event.event_time == order.purchased_at.replace(tzinfo=SHOP).astimezone(UTC)
        assert event.visitor_id == order.person
    # Orders outside the window or on outage days are the ones reported as lost.
    in_window_orders = [
        o
        for o in ORDERS
        if WINDOW_START <= o.purchased_at.replace(tzinfo=SHOP).astimezone(UTC) < WINDOW_END
    ]
    assert visits.dropped_orders == len(in_window_orders) - len(expected)


def test_only_payments_name_an_order_and_only_views_and_baskets_a_product(visits):
    for e in visits.events:
        assert e.event_type in EVENT_TYPES
        assert (e.order_id is not None) == (e.event_type == "payment")
        assert (e.product_id is not None) == (e.event_type in ("page_view", "add_to_cart"))


def test_events_inside_window_and_never_on_outage_days(visits):
    for e in visits.events:
        assert WINDOW_START <= e.event_time < WINDOW_END
        assert e.event_time.tzinfo is not None
        assert shop_day(e.event_time) not in OUTAGE_DAYS
    days = {shop_day(e.event_time) for e in visits.events}
    assert len(days) > 100  # every other day of the window has events


def test_events_sorted_in_time(visits):
    times = [e.event_time for e in visits.events]
    assert times == sorted(times)


def test_sessions_are_what_the_30_minute_rule_finds(visits):
    # The generator's own count must equal what a sessionization query will find.
    assert count_sessions(visits.events) == visits.sessions
    # ... and with a 10-minute rule there are more: some sessions have long pauses inside.
    assert count_sessions(visits.events, gap=timedelta(minutes=10)) > visits.sessions


def test_payment_session_follows_the_funnel(visits):
    # Before each payment, the same visitor's session holds a view, a basket and a checkout.
    by_visitor = defaultdict(list)
    for e in visits.events:
        by_visitor[e.visitor_id].append(e)
    for events in by_visitor.values():
        for i, e in enumerate(events):
            if e.event_type != "payment":
                continue
            before = []
            for prev in reversed(events[:i]):
                if (
                    before[-1].event_time if before else e.event_time
                ) - prev.event_time > SESSION_GAP:
                    break
                before.append(prev)
            types = {p.event_type for p in before}
            assert {"page_view", "add_to_cart", "checkout"} <= types


def test_two_orders_close_together_merge_into_one_session(visits):
    events = [e for e in visits.events if e.visitor_id == "person03"]
    paid = [e for e in events if e.event_type == "payment"]
    assert {"order900", "order901"} <= {e.order_id for e in paid}
    t900 = next(e.event_time for e in paid if e.order_id == "order900")
    t901 = next(e.event_time for e in paid if e.order_id == "order901")
    between = [e for e in events if t900 <= e.event_time <= t901]
    gaps = [b.event_time - a.event_time for a, b in pairwise(between)]
    assert all(g <= SESSION_GAP for g in gaps)


def test_funnel_drops_off(visits):
    steps = Counter(e.event_type for e in visits.events)
    assert steps["page_view"] > steps["add_to_cart"] > steps["checkout"] > steps["payment"] > 0


def test_some_visitors_return_and_some_have_streaks(visits):
    days_of = defaultdict(set)
    for e in visits.events:
        days_of[e.visitor_id].add(shop_day(e.event_time))
    counts = Counter(len(d) for d in days_of.values())
    assert counts[1] > len(days_of) / 3  # many come only once
    assert sum(n for k, n in counts.items() if k >= 10) > 0  # a few come often

    def longest_streak(days: set[date]) -> int:
        best = run = 0
        for day in sorted(days):
            run = run + 1 if day - timedelta(days=1) in days else 1
            best = max(best, run)
        return best

    assert sum(longest_streak(d) >= 3 for d in days_of.values()) > 10


def test_daily_rhythm_is_in_local_time(visits):
    # More events at 20:00-22:59 than at 03:00-05:59 on the visitor's own clock.
    evening = night = 0
    for e in visits.events:
        hour = e.event_time.astimezone(ZoneInfo(STATE_TIME_ZONES[e.state])).hour
        evening += 20 <= hour <= 22
        night += 3 <= hour <= 5
    assert evening > 5 * night


def test_states_and_visitors(visits):
    assert all(e.state in STATE_TIME_ZONES for e in visits.events)
    ids = {e.visitor_id for e in visits.events}
    assert len(ids) == visits.visitors
    assert sum(visits.kinds.values()) == visits.visitors
    assert any(i.startswith("v") for i in ids) and any(i.startswith("person") for i in ids)
    assert "sessions" in summary(visits)


def test_local_to_utc():
    # 21:00 in Manaus (UTC-4) on 2 May 2018 is 01:00 UTC on 3 May.
    moment = local_to_utc(date(2018, 5, 2), 21 * 3600, ZoneInfo("America/Manaus"))
    assert moment == datetime(2018, 5, 3, 1, 0, tzinfo=UTC)
    assert shop_day(datetime(2018, 5, 17, 1, 30, tzinfo=UTC)) == date(2018, 5, 16)


def test_keep_apart_drops_a_made_up_session_too_close_to_a_payment():
    def session(minute: int, fixed: bool) -> Session:
        t = datetime(2018, 5, 1, 12, 0, tzinfo=UTC) + timedelta(minutes=minute)
        return Session([Event("x", t, "page_view", "mobile", "direct", "SP", "p")], fixed=fixed)

    kept = keep_apart([session(0, False), session(20, True), session(100, False)])
    assert [(s.start.minute, s.fixed) for s in kept] == [(20, True), (40, False)]
