"""Drill down into a drop of daily revenue: check the data first, then find where the drop is.

How to run it, from the project folder (~/orbit), with the database running:

    # the made-up case (run make_case.sql first), as the 06:00 report saw it, and as it is now
    uv run python labs/047-why-did-the-number-drop/drill.py --source case --as-of "2018-04-04 06:00"
    uv run python labs/047-why-did-the-number-drop/drill.py --source case

    # a real day of the shop: Wednesday 23 May 2018
    uv run python labs/047-why-did-the-number-drop/drill.py --source shop --day 2018-05-23

It only reads, and takes about a second.

The method is always the same, whatever the day and whatever the data:
    1. Is the drop unusual? Compare the day with the SAME WEEKDAY of the four weeks before
       (the "usual" day). Print the four, their median and their average.
    2. Check the data before believing it: how many rows the day has against a usual day, are
       there duplicates, did every batch arrive before the report ran, did a segment (a state,
       a seller) disappear completely although it sold on each of the four usual days?
    3. Split the change by segment, one dimension at a time (state, category, seller, time of
       day). For each segment: its revenue today, its usual revenue, the change, and its
       contribution in points: how many percentage points of the total change it explains.
       The points of all segments add up to the total change in percent.
    4. Print the segments that lost the most, and the rest in one line, for each dimension.

Words used below:
    usual           the average revenue of the same weekday in the 4 weeks before; for a
                    Tuesday, the 4 Tuesdays before it. We use the average and not the median
                    here because averages can be split: the usual of all states together is
                    the sum of the usual of each state. Medians cannot be split like that.
    median          the middle value after sorting; of 4 values, the average of the middle two
    segment         one value of a dimension: the state RS, the seller 4869f7..., a category
    dimension       a column to split by: customer state, category, seller, hours of the day
    contribution    (segment today - segment usual) / (total usual) * 100, in percentage
    (points)        points. Example: RS usually brings 2,191.69 of a usual Tuesday of
                    36,428.31; at 0 today it contributes (0 - 2,191.69) / 36,428.31 * 100 =
                    -6.02 points. All segments together give the total change in percent.
    batch           a group of rows that the loading job writes in one go; loaded_at is the
                    time a row arrived (made up in the case; the Olist data has none)
    source          where the rows come from: "shop" builds them from the shop's tables,
                    "case" reads the made-up reporting table drop_lab.sales
    %(day)s         a placeholder: psycopg (the library that talks to PostgreSQL) puts the
                    value in safely, so that a value can never be read as SQL
    FILTER (WHERE)  inside an aggregate: count or add only the rows that pass the test
    ANY(%(days)s)   true when the value equals one of the values of the list
"""

import argparse
import statistics
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta

WEEKS = 4  # how many earlier weeks make "the usual day"
SHOW = 5  # how many segments to print per dimension; the others are summed in one line

# Where the rows come from. Both give the same columns: one row per item sold.
SOURCES = {
    # The shop's own tables. The public Olist data has no load times: loaded_at is NULL.
    "shop": """
        SELECT i.order_id, i.order_item_id, o.order_purchase_timestamp AS purchased_at,
               NULL::timestamp AS loaded_at, c.customer_state,
               coalesce(t.product_category_name_english, p.product_category_name, '(unknown)')
                   AS category,
               i.seller_id, i.price
        FROM orders AS o
        JOIN order_items AS i ON i.order_id = o.order_id
        JOIN customers AS c ON c.customer_id = o.customer_id
        JOIN products AS p ON p.product_id = i.product_id
        LEFT JOIN category_translation AS t ON t.product_category_name = p.product_category_name
    """,
    # The made-up reporting table of make_case.sql. With --as-of, only the rows that had
    # arrived by then: what a report run at that moment could see.
    "case": """
        SELECT order_id, order_item_id, purchased_at, loaded_at, customer_state, category,
               seller_id, price
        FROM drop_lab.sales
        WHERE %(as_of)s::timestamp IS NULL OR loaded_at <= %(as_of)s::timestamp
    """,
}

# The dimensions to split by: a name for the report, and the SQL that gives the segment.
DIMENSIONS = {
    "customer state": "customer_state",
    "category": "category",
    "seller": "seller_id",
    # Four-hour blocks of the day: 00-04, 04-08, ... A drop in one block only looks like an
    # outage (the site or the payments were down for a while); a drop in every block does not.
    "hours of the day": "lpad((extract(hour FROM purchased_at)::int / 4 * 4)::text, 2, '0')"
    " || '-' || lpad((extract(hour FROM purchased_at)::int / 4 * 4 + 4)::text, 2, '0')",
}

# Step 1: the total of the day and of the same weekday in each of the 4 weeks before.
TOTALS = """
WITH sales AS ({source})
SELECT purchased_at::date AS day,
       sum(price)               AS revenue,
       count(*)                 AS item_rows,
       count(DISTINCT order_id) AS orders
FROM sales
WHERE purchased_at::date = ANY(%(days)s)
GROUP BY 1
ORDER BY 1
"""

# Step 2, duplicates: rows of the day minus different (order, item) pairs. 0 is clean.
DUPLICATES = """
WITH sales AS ({source})
SELECT count(*) - count(DISTINCT (order_id, order_item_id))
FROM sales
WHERE purchased_at::date = %(day)s
"""

# Step 2, load times: for each state, when the rows of the day arrived, and how many came
# after the report (06:00 the next morning). Read from ALL rows, not only from those that
# had arrived by --as-of: the point is to see what the report missed.
LOAD_TIMES = """
WITH sales AS ({source})
SELECT customer_state,
       count(*)                                          AS item_rows,
       max(loaded_at)                                    AS last_loaded_at,
       count(*) FILTER (WHERE loaded_at > %(report)s)    AS after_the_report
FROM sales
WHERE purchased_at::date = %(day)s
GROUP BY 1
ORDER BY max(loaded_at) DESC NULLS LAST
LIMIT 3
"""

# Step 2, gone segments: sold on each of the 4 usual days, nothing today. A whole state or
# a steady seller at exactly zero is rare in real life: it is either a data problem or a
# hard real change, and in both cases worth a look.
GONE = """
WITH sales AS ({source}),
picked AS (
    SELECT {segment} AS segment, purchased_at::date AS day, price
    FROM sales
    WHERE purchased_at::date = ANY(%(days)s)
)
SELECT segment,
       sum(price) / {weeks} AS usual
FROM picked
GROUP BY segment
HAVING count(DISTINCT day) FILTER (WHERE day <> %(day)s) = {weeks}  -- sold on all 4 usual days
   AND count(*) FILTER (WHERE day = %(day)s) = 0                    -- and not today
ORDER BY usual DESC
"""

# Step 3, the heart of the method: the change of each segment, and its contribution.
CONTRIBUTIONS = """
WITH sales AS ({source}),
picked AS (                     -- only the day and the same weekday of the 4 weeks before
    SELECT {segment} AS segment, purchased_at::date AS day, price
    FROM sales
    WHERE purchased_at::date = ANY(%(days)s)
),
per_segment AS (                -- one row per segment: today, and the usual day
    SELECT segment,
           coalesce(sum(price) FILTER (WHERE day = %(day)s), 0)            AS today,
           coalesce(sum(price) FILTER (WHERE day <> %(day)s), 0) / {weeks} AS usual
    FROM picked
    GROUP BY segment
)
SELECT segment,
       today,
       usual,
       today - usual                                    AS change,
       100 * (today - usual) / sum(usual) OVER ()       AS points   -- share of the total usual
FROM per_segment
ORDER BY change, segment
"""


@dataclass(frozen=True)
class Segment:
    """One segment of one dimension: its name, its revenue today and on a usual day."""

    name: str
    today: float
    usual: float

    @property
    def change(self) -> float:
        """Today minus usual: negative when the segment lost revenue."""
        return self.today - self.usual


def compared_days(day: date, weeks: int = WEEKS) -> list[date]:
    """The day itself and the same weekday of each of the `weeks` weeks before it.

    Example: Tuesday 3 April 2018 gives 3 April, 27 March, 20 March, 13 March and 6 March.
    """
    return [day - timedelta(days=7 * k) for k in range(weeks + 1)]


def split_change(rows, day: date, weeks: int = WEEKS) -> list[Segment]:
    """The Python version of the query CONTRIBUTIONS, for the tests and for checking it.

    In:  rows of (segment, day, amount), for the day and the same weekday of the weeks before;
         the day; how many weeks make the usual day.
    Out: one Segment per segment, the biggest loss first (ties sorted by name).
    A segment that sold nothing today gets today = 0; a segment new today gets usual = 0.
    """
    today: dict[str, float] = defaultdict(float)
    before: dict[str, float] = defaultdict(float)
    for segment, row_day, amount in rows:
        if row_day == day:
            today[segment] += float(amount)
        else:
            before[segment] += float(amount)
    names = set(today) | set(before)
    segments = [Segment(name, today[name], before[name] / weeks) for name in names]
    return sorted(segments, key=lambda s: (s.change, s.name))


def points(change: float, total_usual: float) -> float:
    """The contribution of a change, in percentage points of the total usual revenue.

    Example: points(-2191.69, 36428.31) = -6.02. The points of all segments add up to the
    total change in percent, because the changes add up to the total change.
    """
    return 100 * change / total_usual


def compare_with_usual(today: float, usual_days: list[float]) -> dict[str, float]:
    """Step 1 in numbers: the day against the four usual days.

    In:  the revenue of the day, and the revenue of the same weekday of each week before.
    Out: the average and the median of the usual days, the change in percent against each,
         and the lowest and highest usual day (is today below all of them?).
    """
    average = statistics.fmean(usual_days)  # fmean: the average, as a float
    median = statistics.median(usual_days)
    return {
        "average": average,
        "median": median,
        "vs_average_pct": 100 * (today - average) / average,
        "vs_median_pct": 100 * (today - median) / median,
        "lowest": min(usual_days),
        "highest": max(usual_days),
    }


def money(x: float) -> str:
    """12345.6 -> '12,345.60': two decimals, commas between thousands."""
    return f"{x:,.2f}"


def print_split(segments: list[Segment], dimension: str, total_usual: float) -> None:
    """Print the segments that lost the most, then all the others summed in one line."""
    print(f"\n--- by {dimension} ({len(segments)} segments) ---")
    print(f"  {'segment':<34} {'today':>11} {'usual':>11} {'change':>11} {'pct':>6} {'points':>7}")
    shown, rest = segments[:SHOW], segments[SHOW:]
    lines = [(s.name[:34], s.today, s.usual) for s in shown]
    if rest:  # everything else together, so that the lines add up to the total
        name = f"(the other {len(rest)})"
        lines.append((name, sum(s.today for s in rest), sum(s.usual for s in rest)))
    for name, today, usual in lines:
        change = today - usual
        # pct: the change of the segment against its own usual; "new" when it had no usual.
        pct = f"{100 * change / usual:+.0f}%" if usual else "new"
        print(
            f"  {name:<34} {money(today):>11} {money(usual):>11} {money(change):>11}"
            f" {pct:>6} {points(change, total_usual):>+7.2f}"
        )


def main() -> None:
    """Read the options, run the checks and the drill-down, and print the report."""
    from orbit.data.shop_db import connect  # imported here: the tests need no database

    parser = argparse.ArgumentParser(description="Drill down into a drop of daily revenue.")
    parser.add_argument("--source", choices=sorted(SOURCES), default="case")
    parser.add_argument("--day", type=date.fromisoformat, help="default: 2018-04-03 for case")
    parser.add_argument("--as-of", help="case only: count the rows loaded by this time")
    args = parser.parse_args()
    if args.day is None:
        if args.source != "case":
            parser.error("--day is needed for --source shop, for example --day 2018-05-23")
        args.day = date(2018, 4, 3)
    day = args.day
    days = compared_days(day)
    report_time = datetime.combine(day + timedelta(days=1), datetime.min.time()).replace(hour=6)
    source = SOURCES[args.source]
    params = {"day": day, "days": days, "as_of": args.as_of, "report": report_time}
    seen = f"as of {args.as_of}" if args.as_of else "with every row loaded so far"
    print(f"Source: {args.source}, {seen}. Day: {day:%A %d %B %Y}.")

    with connect() as conn:
        # 1. Is it unusual? The day against the same weekday of the 4 weeks before.
        rows = conn.execute(TOTALS.format(source=source), params).fetchall()
        by_day = {r[0]: r for r in rows}
        today = float(by_day[day][1]) if day in by_day else 0.0
        usual_days = [float(by_day[d][1]) if d in by_day else 0.0 for d in days[1:]]
        cmp = compare_with_usual(today, usual_days)
        print("\n=== 1. Is it unusual? ===")
        for d in days:
            revenue, _rows, orders = by_day[d][1:] if d in by_day else (0, 0, 0)
            mark = "  <- the day" if d == day else ""
            print(f"  {d}  {money(float(revenue)):>11}  {orders:>4} orders{mark}")
        print(
            f"  usual (average of {WEEKS}): {money(cmp['average'])}, "
            f"change {cmp['vs_average_pct']:+.1f}%"
        )
        print(
            f"  median of {WEEKS}: {money(cmp['median'])}, change {cmp['vs_median_pct']:+.1f}%;"
            f" the usual days ranged from {money(cmp['lowest'])} to {money(cmp['highest'])}"
        )

        # 2. Check the data first.
        print("\n=== 2. Check the data first ===")
        usual_rows = statistics.fmean(by_day[d][2] if d in by_day else 0 for d in days[1:])
        today_rows = by_day[day][2] if day in by_day else 0
        print(f"  item rows: {today_rows} today, {usual_rows:.1f} on a usual day")
        duplicates = conn.execute(DUPLICATES.format(source=source), params).fetchone()[0]
        print(f"  duplicate rows today: {duplicates}")
        if args.source == "shop":
            print("  load times: the public Olist data has none, so this check cannot be done")
        else:
            print(f"  latest batches of the day (the report ran at {report_time:%Y-%m-%d %H:%M}):")
            all_rows = {**params, "as_of": None}  # every row, also those that came late
            for state, n, last, late in conn.execute(LOAD_TIMES.format(source=source), all_rows):
                flag = f"  <- {late} rows arrived after the report" if late else ""
                print(f"    {state}: {n} rows, last loaded {last:%Y-%m-%d %H:%M}{flag}")
        for dimension in ("customer state", "seller"):
            sql = GONE.format(source=source, segment=DIMENSIONS[dimension], weeks=WEEKS)
            gone = conn.execute(sql, params).fetchall()
            # Print the biggest few; a long list is summed up in a count.
            names = ", ".join(f"{n} (usual {money(float(u))})" for n, u in gone[:SHOW])
            more = f", and {len(gone) - SHOW} more" if len(gone) > SHOW else ""
            print(
                f"  {dimension}s that sold on all {WEEKS} usual days and not today: "
                f"{names or 'none'}{more}"
            )

        # 3 and 4. Split the change, one dimension at a time.
        print(
            f"\n=== 3. Where is the change? (total {money(today - cmp['average'])}, "
            f"{cmp['vs_average_pct']:+.2f}%) ==="
        )
        for dimension, segment_sql in DIMENSIONS.items():
            sql = CONTRIBUTIONS.format(source=source, segment=segment_sql, weeks=WEEKS)
            segments = [
                Segment(str(name), float(t), float(u))
                for name, t, u, _change, _points in conn.execute(sql, params)
            ]
            print_split(segments, dimension, cmp["average"])
        print(
            "\nPoints = (segment today - segment usual) / total usual * 100; the lines of each"
            " table add up to the total change."
        )


if __name__ == "__main__":
    main()
