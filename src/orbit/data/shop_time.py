"""The shop's clock and calendar: shop days, date spines, time windows and attribution.

How to run it, from the project folder (~/orbit), with the database container running:

    uv run python -m orbit.data.shop_time                                # 12 to 20 May 2018
    uv run python -m orbit.data.shop_time --first 2018-07-01 --last 2018-07-07
    uv run python -m orbit.data.shop_time --attribution                  # credit per channel
    POSTGRES_DB=orbit_045 uv run python -m orbit.data.shop_time          # another database

The events (visits) exist only after `uv run python -m orbit.data.visits` has made the table
events ('Product metrics: active users, retention, churn'). Without it, the report shows the
real orders only. The script only reads.

What this script does:
    1. It connects to the shop's database with connect() from shop_db.py.
    2. It prints the daily report of a range of shop days: one row for EVERY day of the range
       (a date spine), with the real orders of the day, and the events and visitors of the
       made-up visits. A day without data shows 0, and the days of the tracking outage are
       marked, so that a 0 is never mistaken for a quiet day.
    3. With --attribution it prints, for each traffic channel, how many sales it gets under
       three rules: first touch, last touch and last non-direct touch.

The small functions at the top do the same calculations in plain Python, on lists. The tests
in tests/test_shop_time.py use them on made-up examples, and check that the Python rules for
odd clock hours agree with PostgreSQL's.

Words used below:
    UTC             the world's reference clock; it never changes for summer
    time zone       a region with one clock, named like America/Sao_Paulo. The shop's clock is
                    Sao Paulo's (Brasilia time); a visitor's clock depends on their state.
    aware / naive   a Python datetime with a time zone is "aware": it is a real moment. One
                    without is "naive": a wall-clock reading that could be anywhere. Olist's
                    order times are naive; we read them as Brasilia time.
    shop day        the date of a moment on the shop's clock
    summer time     (daylight saving time) clocks one hour forward in summer. Sao Paulo did
                    it until February 2019: UTC-2 in summer, UTC-3 in winter. When the clocks
                    jump forward an hour is skipped; when they go back an hour happens twice.
    fold            Python's way to choose between the two readings of a doubled hour:
                    fold=0 is the first time the hour happens, fold=1 the second time
    date spine      a complete list of days, one per day, made without looking at the data
    window          here (click, click + 10 minutes]: later than the click, at most ten
                    minutes later
    as-of           "the latest value at or before this moment", like the price that was on
                    the label when you paid
    channel         where a visit came from: search, ads, social, direct, email
    attribution     choosing which channel gets the credit for a sale
"""

import argparse
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

from orbit.data.visits import FIRST_DAY, LAST_DAY, OUTAGE_DAYS, SHOP_TIME_ZONE, STATE_TIME_ZONES

# The rules of attribution this module knows, in the order of the printout.
RULES = ("first", "last", "last_non_direct")

# ---------------------------------------------------------------------------------------------
# Clocks and days.
# ---------------------------------------------------------------------------------------------


def _require_aware(moment: datetime) -> None:
    """Stop with an error if `moment` has no time zone: its day would be a guess."""
    if moment.tzinfo is None or moment.utcoffset() is None:
        raise ValueError(f"{moment} has no time zone: say which clock it was read on")


def local_day(moment: datetime, zone: str = SHOP_TIME_ZONE) -> date:
    """Return the date of a moment on the clock of `zone`.

    In:  an aware datetime (a real moment) and a zone name.
    Out: the date on that clock. 2018-04-02 03:20 UTC is 2 April in Sao Paulo (00:20) but
         1 April in Manaus (23:20). This is (moment AT TIME ZONE zone)::date in SQL.
    """
    _require_aware(moment)
    return moment.astimezone(ZoneInfo(zone)).date()


def state_day(moment: datetime, state: str) -> date:
    """Return the date of a moment on the clock of a Brazilian state, such as 'AM' or 'SP'."""
    return local_day(moment, STATE_TIME_ZONES[state])


def wall_clock_to_utc(wall_clock: datetime, zone: str = SHOP_TIME_ZONE) -> datetime:
    """Turn a wall-clock reading (naive) into a moment in UTC, the way PostgreSQL does it.

    In:  a naive datetime, such as an Olist order time, and the zone it was read in.
    Out: the aware moment in UTC: what wall_clock AT TIME ZONE zone gives in SQL.

    Most readings have one answer. Two kinds have not, and here Python's default and
    PostgreSQL disagree, so this function follows PostgreSQL's documented rule:
      - a skipped reading (the clocks jumped over it, such as 00:30 on 15 October 2017 in
        Sao Paulo) takes the offset from BEFORE the jump: 00:30 at UTC-3 is 03:30 UTC;
      - a doubled reading (the hour happened twice, such as 23:30 on 17 February 2018) takes
        the offset from AFTER the change: 23:30 at UTC-3 is 02:30 UTC on the 18th. Python's
        default (fold=0) would take the first time, at UTC-2: 01:30 UTC.
    """
    if wall_clock.tzinfo is not None:
        raise ValueError(f"{wall_clock} already has a time zone; pass the naive wall clock")
    tz = ZoneInfo(zone)
    first = wall_clock.replace(tzinfo=tz, fold=0)  # the reading with the earlier offset
    second = wall_clock.replace(tzinfo=tz, fold=1)  # the reading with the later offset
    if first.utcoffset() == second.utcoffset():  # an ordinary reading: one answer
        return first.astimezone(UTC)
    # The two offsets differ: the reading is doubled or skipped. A doubled reading comes back
    # unchanged after a trip to UTC and back; a skipped one does not (it does not exist).
    exists = first.astimezone(UTC).astimezone(tz).replace(tzinfo=None) == wall_clock
    if exists:
        return second.astimezone(UTC)  # doubled: the offset after the change
    return first.astimezone(UTC)  # skipped: fold=0 uses the offset before the jump


def day_range(day: date, zone: str = SHOP_TIME_ZONE) -> tuple[datetime, datetime]:
    """Return the moments (UTC) at which a day starts and ends on the clock of `zone`.

    In:  a date and a zone name.
    Out: (start, end), the local midnights of `day` and of the next day, so the day is the
         range start <= moment < end. Such a range lets the database use an index on the
         moment. Not every day lasts 24 hours: 15 October 2017 in Sao Paulo lasted 23 (its
         midnight was skipped), 17 February 2018 lasted 25.
    """
    start = wall_clock_to_utc(datetime(day.year, day.month, day.day), zone)
    following = day + timedelta(days=1)
    end = wall_clock_to_utc(datetime(following.year, following.month, following.day), zone)
    return start, end


# ---------------------------------------------------------------------------------------------
# Date spines.
# ---------------------------------------------------------------------------------------------


def date_spine(first: date, last: date) -> list[date]:
    """Return every date from `first` to `last`, both included, one per day.

    date_spine(date(2018, 5, 15), date(2018, 5, 17)) is [15 May, 16 May, 17 May]. An empty
    list when last is before first. In SQL: generate_series(first, last, interval '1 day').
    """
    return [first + timedelta(days=i) for i in range((last - first).days + 1)]


def fill_missing_days(counts: dict[date, int], first: date, last: date) -> list[tuple[date, int]]:
    """Put daily counts on a date spine: one row for every day, 0 where `counts` has none.

    In:  a dictionary {day: count} (only the days that had something, as a GROUP BY gives),
         and the first and last day of the report (from the business, not from the data).
    Out: [(day, count), ...] for every day from first to last. In SQL: the spine LEFT JOIN
         the counts, with COALESCE(count, 0).
    """
    return [(day, counts.get(day, 0)) for day in date_spine(first, last)]


# ---------------------------------------------------------------------------------------------
# Time windows and as-of lookups.
# ---------------------------------------------------------------------------------------------


def paid_within(
    clicks: list[tuple[str, datetime]],
    payments: list[tuple[str, datetime]],
    window: timedelta = timedelta(minutes=10),
) -> list[bool]:
    """For each click, say whether the same visitor paid within `window` after it.

    In:  clicks and payments as (visitor_id, moment) pairs, in any order; the window length.
    Out: one True or False per click, in the order of `clicks`: True if some payment of the
         same visitor is later than the click and at most `window` later. Each click is
         answered once, however many payments follow it (a semi-join, like EXISTS in SQL).

    How: the payments of each visitor are sorted once; for each click, bisect_right finds the
    first payment strictly after it (a binary search: halving the list until it is found),
    and only that one payment needs checking.
    """
    paid_at: dict[str, list[datetime]] = defaultdict(list)
    for visitor, moment in payments:
        paid_at[visitor].append(moment)
    for moments in paid_at.values():
        moments.sort()
    answers = []
    for visitor, clicked in clicks:
        moments = paid_at.get(visitor, [])
        i = bisect_right(moments, clicked)  # index of the first payment later than the click
        answers.append(i < len(moments) and moments[i] <= clicked + window)
    return answers


def as_of(timeline: list[tuple[datetime, str]], moment: datetime) -> str | None:
    """Return the value of the latest entry at or before `moment`, or None if there is none.

    In:  a timeline of (moment, value) pairs SORTED by moment, such as a visitor's touches
         with their channels, and the moment to look at.
    Out: the value that was "current" at that moment. With touches at 10:00 (search) and
         12:00 (email), as_of(..., 11:00) is "search" and as_of(..., 12:00) is "email".
    """
    moments = [m for m, _ in timeline]
    i = bisect_right(moments, moment)  # how many entries are at or before the moment
    return timeline[i - 1][1] if i else None


def attribute(touches: list[tuple[datetime, str]], paid_at: datetime, rule: str) -> str | None:
    """Return the channel that gets the credit for one sale under one rule.

    In:  the touches of the buyer as (moment, channel) pairs SORTED by moment (in events,
         every event carries the channel of its visit), the moment of the payment, and the
         rule: "first", "last" or "last_non_direct".
    Out: the channel, or None if the buyer has no touch at or before the payment.
         first            the channel of the very first touch
         last             the channel of the latest touch at or before the payment (in events
                          the payment itself is a touch, so this is the visit that paid)
         last_non_direct  the latest touch at or before the payment that is not "direct";
                          if every touch was direct, "direct"
    """
    before = touches[: bisect_right([m for m, _ in touches], paid_at)]
    if not before:
        return None
    if rule == "first":
        return before[0][1]
    if rule == "last":
        return before[-1][1]
    if rule == "last_non_direct":
        not_direct = [channel for _, channel in before if channel != "direct"]
        return not_direct[-1] if not_direct else "direct"
    raise ValueError(f"unknown rule {rule!r}: use one of {RULES}")


def credit_by_channel(
    paths: list[tuple[list[tuple[datetime, str]], datetime]], rule: str
) -> Counter[str]:
    """Count the sales each channel gets under one rule.

    In:  one (touches, paid_at) pair per sale, as attribute() takes them, and the rule.
    Out: a Counter {channel: sales}. Under every rule the counts add up to the number of sales
         (each sale is given to exactly one channel); only who gets them changes.
    """
    credit: Counter[str] = Counter()  # a dictionary that counts: missing keys start at 0
    for touches, paid_at in paths:
        channel = attribute(touches, paid_at, rule)
        if channel is not None:  # a sale without any touch before it gets no channel
            credit[channel] += 1
    return credit


def count_in_range(moments: list[datetime], start: datetime, end: datetime) -> int:
    """Count the sorted `moments` with start <= moment < end, by binary search (no full scan).

    This is what an index on a moment does for WHERE moment >= start AND moment < end.
    """
    return bisect_left(moments, end) - bisect_left(moments, start)


# ---------------------------------------------------------------------------------------------
# The queries of the report.
# ---------------------------------------------------------------------------------------------

# One row for every shop day of the range. %(first)s and %(last)s are filled in by psycopg.
# The spine comes first; the orders (real, their times already on the shop's clock) and the
# events (stored in UTC, so turned to the shop's clock) are counted per day and LEFT JOINed.
DAILY_ORDERS_SQL = """
WITH spine AS (
    SELECT g.d::date AS day
    FROM generate_series(%(first)s::timestamp, %(last)s::timestamp, interval '1 day') AS g(d)
),
orders_per_day AS (
    SELECT order_purchase_timestamp::date AS day, count(*) AS orders
    FROM orders
    WHERE order_purchase_timestamp >= %(first)s::timestamp
      AND order_purchase_timestamp <  %(last)s::timestamp + interval '1 day'
    GROUP BY 1
)
SELECT s.day, COALESCE(o.orders, 0) AS orders
FROM spine AS s
LEFT JOIN orders_per_day AS o ON o.day = s.day
ORDER BY s.day
"""

# The events of each shop day. The day is turned into a range of moments once (local
# midnight AT TIME ZONE the shop's zone), so the index on event_time can be used.
DAILY_EVENTS_SQL = """
WITH events_per_day AS (
    SELECT (event_time AT TIME ZONE 'America/Sao_Paulo')::date AS day,
           count(*) AS events,
           count(DISTINCT visitor_id) AS visitors
    FROM events
    WHERE event_time >= %(first)s::timestamp AT TIME ZONE 'America/Sao_Paulo'
      AND event_time <  (%(last)s::timestamp + interval '1 day') AT TIME ZONE 'America/Sao_Paulo'
    GROUP BY 1
)
SELECT day, events, visitors FROM events_per_day
"""

# The credit of every channel under the three rules, one row per channel.
ATTRIBUTION_SQL = """
WITH touches AS (
    SELECT f.channel AS first_touch, p.channel AS last_touch,
           COALESCE(n.channel, 'direct') AS last_non_direct
    FROM events AS p
    CROSS JOIN LATERAL (
        SELECT e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id
        ORDER BY e.event_time, e.event_id LIMIT 1
    ) AS f
    LEFT JOIN LATERAL (
        SELECT e.channel FROM events AS e
        WHERE e.visitor_id = p.visitor_id AND e.event_time <= p.event_time
          AND e.channel <> 'direct'
        ORDER BY e.event_time DESC, e.event_id DESC LIMIT 1
    ) AS n ON true
    WHERE p.event_type = 'payment'
)
SELECT c.channel,
       count(*) FILTER (WHERE t.first_touch = c.channel)     AS first_touch,
       count(*) FILTER (WHERE t.last_touch = c.channel)      AS last_touch,
       count(*) FILTER (WHERE t.last_non_direct = c.channel) AS last_non_direct
FROM touches AS t
CROSS JOIN (SELECT DISTINCT channel FROM events) AS c
GROUP BY c.channel
ORDER BY first_touch DESC
"""


def daily_report(conn, first: date, last: date) -> list[dict]:
    """Read the daily report of the shop days from `first` to `last` (both included).

    In:  an open connection and the two dates.
    Out: one dictionary per day: day, orders, events and visitors (None when the table events
         does not exist), and a note: "tracking outage" on the days of OUTAGE_DAYS, "no events"
         on another day without events, "outside the visits" for days outside April to July
         2018, when no visits were made up.
    """
    params = {"first": first, "last": last}
    rows = [
        {"day": day, "orders": orders} for day, orders in conn.execute(DAILY_ORDERS_SQL, params)
    ]
    # to_regclass gives NULL when no table of that name exists: then there are no events.
    has_events = conn.execute("SELECT to_regclass('events') IS NOT NULL").fetchone()[0]
    events = {}
    if has_events:
        events = {day: (n, v) for day, n, v in conn.execute(DAILY_EVENTS_SQL, params)}
    for row in rows:
        n, v = events.get(row["day"], (0, 0))
        inside = FIRST_DAY <= row["day"] <= LAST_DAY
        row["events"] = n if has_events else None
        row["visitors"] = v if has_events else None
        if not inside:
            row["note"] = "outside the visits"
        elif row["day"] in OUTAGE_DAYS:
            row["note"] = "tracking outage"
        elif has_events and n == 0:
            row["note"] = "no events"
        else:
            row["note"] = ""
    return rows


def show_daily(rows: list[dict]) -> str:
    """Format the daily report as a table of text, one line per day."""
    lines = [f"{'day':<12}{'weekday':<9}{'orders':>8}{'events':>9}{'visitors':>10}  note"]
    for r in rows:
        events = "-" if r["events"] is None else f"{r['events']:,}"
        visitors = "-" if r["visitors"] is None else f"{r['visitors']:,}"
        weekday = r["day"].strftime("%a")  # %a: the short name of the weekday, such as Mon
        lines.append(
            f"{r['day']!s:<12}{weekday:<9}{r['orders']:>8,}{events:>9}{visitors:>10}  {r['note']}"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--first", type=date.fromisoformat, default=date(2018, 5, 12))
    parser.add_argument("--last", type=date.fromisoformat, default=date(2018, 5, 20))
    parser.add_argument("--attribution", action="store_true", help="credit per channel")
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # imported here: the tests above need no database

    with connect() as conn:
        # Step 2: the daily report on a date spine.
        print(f"Shop days {args.first} to {args.last} (Brasilia time):")
        rows = daily_report(conn, args.first, args.last)
        print(show_daily(rows))
        if rows and rows[0]["events"] is None:
            print("No table events: run `uv run python -m orbit.data.visits` to make the visits.")
            return
        # Step 3: the credit of each channel.
        if args.attribution:
            print("\nSales per channel under three rules of attribution:")
            print(f"{'channel':<10}{'first':>8}{'last':>8}{'last non-direct':>17}")
            for channel, first, last, non_direct in conn.execute(ATTRIBUTION_SQL):
                print(f"{channel:<10}{first:>8,}{last:>8,}{non_direct:>17,}")


if __name__ == "__main__":
    main()
