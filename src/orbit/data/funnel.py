"""The shop's funnel: how many shoppers reach each step on the way to a payment.

How to run it, from the project folder (~/orbit), with the database container running and the
table `events` made by `uv run python -m orbit.data.visits`:

    uv run python -m orbit.data.funnel                  # the whole shop, steps in order
    uv run python -m orbit.data.funnel --by device      # one funnel per device
    uv run python -m orbit.data.funnel --by channel     # one funnel per traffic channel
    uv run python -m orbit.data.funnel --any-order      # count a step even without the one before
    uv run python -m orbit.data.funnel --from 2018-05-01 --to 2018-05-31   # only these days
    uv run python -m orbit.data.funnel --sql            # print the query instead of running it

What this script does:
    1. It writes ONE query that counts, for every visitor and day, whether they reached each
       of the four steps: page_view, add_to_cart, checkout and payment. The unit of the funnel
       is "a visitor on a day" (on the shop's clock, Brasilia time). With --by, it is "a
       visitor on a day on one device" (or "from one channel").
    2. It runs the query on the shop's database. The query reads the 2.25 million events once
       and counts all four steps in the same pass: that is conditional aggregation.
    3. For every funnel it computes the conversion of each step (the share of the units of the
       step before that reached this step) and the overall conversion (payments / page views).
    4. It prints a small report, one line per funnel.

The same functions are used by the tests (tests/test_funnel.py), which need no database: they
check the arithmetic, the query text, and a plain Python funnel (`funnel_in_python`) that
counts the same thing as the SQL, on a few made-up events.

Words used below:
    funnel          the steps a shopper takes towards a goal (here: look, put in the basket,
                    go to the checkout, pay), with the number of shoppers that reach each step.
                    It gets narrower at every step, like a kitchen funnel.
    unit            what one shopper-at-a-step stands for; here a visitor on one day
    conversion rate the share of units that go from one step to the next, for example
                    checkouts / baskets; the overall conversion is payments / page views
    in order        a step counts only if it happened AFTER the step before it (the first
                    time of each step is later than the first time of the step before)
    any order       a step counts if it happened at all on that day
    conditional aggregation   counting (or summing) only the rows that meet a condition,
                    inside one GROUP BY: count(*) FILTER (WHERE ...) in PostgreSQL, or
                    sum(CASE WHEN ... THEN 1 ELSE 0 END) in any database
    ratio of sums   sum of the tops / sum of the bottoms: the honest total rate
    mean of ratios  the plain average of several rates: gives a small group the same weight
                    as a big one, so it usually differs from the ratio of sums
"""

import argparse
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from itertools import pairwise

from orbit.data.visits import EVENT_TYPES, SHOP_TIME_ZONE

# The four steps, in the order a shopper takes them.
STEPS = EVENT_TYPES  # ("page_view", "add_to_cart", "checkout", "payment")

# The columns a funnel may be split by. Only these names may go into the query: a name typed
# by a person is never pasted into SQL unchecked (that would let anyone run their own SQL).
SEGMENTS = ("device", "channel", "state")

# The short names of the columns that hold the first moment of each step, in the query.
FIRST_TIME = {
    "page_view": "viewed",
    "add_to_cart": "carted",
    "checkout": "checked_out",
    "payment": "paid",
}


@dataclass(frozen=True)
class Funnel:
    """One funnel: the segment it belongs to and how many units reached each step.

    segment   the value of the column it is split by (such as "mobile"), or "all"
    units     how many units (visitors on a day) the segment has
    counts    how many units reached each step, in the order of STEPS
    """

    segment: str
    units: int
    counts: tuple[int, ...]


def funnel_sql(by: str | None = None, in_order: bool = True, days: bool = False) -> str:
    """Write the query of the funnel.

    In:  by        None for one funnel of the whole shop, or one of SEGMENTS for one funnel
                   per value of that column
         in_order  True: a step counts only after the step before it; False: in any order
         days      True: keep only the shop days from %(first_day)s to %(last_day)s, two
                   placeholders that psycopg fills in safely when the query runs
    Out: the SQL text. Its answer has the columns segment, units, page_view, add_to_cart,
         checkout, payment, one row per segment.
    Raises ValueError for a column that is not in SEGMENTS.
    """
    if by is not None and by not in SEGMENTS:
        raise ValueError(f"cannot split a funnel by {by!r}; choose one of {SEGMENTS}")
    segment = by if by else "'all'::text"  # a constant when there is no split
    # Step 1 of the query: one row per unit with the FIRST moment of each step (NULL if the
    # step never happened that day). min(...) FILTER (WHERE ...) is conditional aggregation:
    # the minimum over only the rows of that step.
    firsts = ",\n           ".join(
        f"min(event_time) FILTER (WHERE event_type = '{step}') AS {FIRST_TIME[step]}"
        for step in STEPS
    )
    # Step 2: count the units that reached each step. In order: each first moment must be
    # later than the one before, all the way back to the page view.
    counts = [f"count({FIRST_TIME[STEPS[0]]}) AS {STEPS[0]}"]
    for i, step in enumerate(STEPS[1:], start=1):
        if in_order:
            chain = " AND ".join(
                f"{FIRST_TIME[STEPS[j]]} > {FIRST_TIME[STEPS[j - 1]]}" for j in range(i, 0, -1)
            )
        else:
            chain = f"{FIRST_TIME[step]} IS NOT NULL"
        counts.append(f"count(*) FILTER (WHERE {chain}) AS {step}")
    count_lines = ",\n       ".join(counts)
    shop_day = f"(event_time AT TIME ZONE '{SHOP_TIME_ZONE}')::date"
    where = f"\n    WHERE {shop_day} BETWEEN %(first_day)s AND %(last_day)s" if days else ""
    return f"""WITH units AS (
    SELECT visitor_id,
           {shop_day} AS shop_day,
           {segment} AS segment,
           {firsts}
    FROM events{where}
    GROUP BY 1, 2, 3
)
SELECT segment,
       count(*) AS units,
       {count_lines}
FROM units
GROUP BY segment
ORDER BY segment"""


def run_funnel(
    conn,
    by: str | None = None,
    in_order: bool = True,
    first_day: date | None = None,
    last_day: date | None = None,
) -> list[Funnel]:
    """Run the funnel query on the shop's database.

    In:  an open connection (orbit.data.shop_db.connect()), the same `by` and `in_order` as
         funnel_sql, and optionally the first and last shop day to count (both included).
    Out: one Funnel per segment, in the order of the segment names.
    """
    if first_day is None and last_day is None:
        rows = conn.execute(funnel_sql(by, in_order)).fetchall()
    else:
        # A missing end means "from the first day of the data" or "to its last day".
        params = {"first_day": first_day or date.min, "last_day": last_day or date.max}
        rows = conn.execute(funnel_sql(by, in_order, days=True), params).fetchall()
    return [Funnel(str(row[0]), int(row[1]), tuple(int(n) for n in row[2:])) for row in rows]


def step_rates(counts: tuple[int, ...]) -> list[float | None]:
    """The conversion of each step: the units of a step divided by the units of the step before.

    In:  the counts of the steps, such as (513580, 86621, 43619, 25293).
    Out: one rate per step after the first, such as [0.1687, 0.5036, 0.5799];
         None where the step before has 0 units (a division by zero has no answer).
    """
    return [after / before if before else None for before, after in pairwise(counts)]


def overall_rate(counts: tuple[int, ...]) -> float | None:
    """The overall conversion: units of the last step / units of the first step (or None)."""
    return counts[-1] / counts[0] if counts[0] else None


def ratio_of_sums(parts: list[tuple[int, int]]) -> float:
    """The rate of all parts together: sum of the tops / sum of the bottoms.

    In:  (top, bottom) pairs, such as (payments, visitor-days) of each month.
    Out: one rate. Each part counts in proportion to its bottom: a big month weighs more.
    """
    return sum(top for top, _ in parts) / sum(bottom for _, bottom in parts)


def mean_of_ratios(parts: list[tuple[int, int]]) -> float:
    """The plain average of the parts' rates: each part counts the same, big or small.

    In:  (top, bottom) pairs. Out: the average of top / bottom over the pairs.
    """
    return sum(top / bottom for top, bottom in parts) / len(parts)


def funnel_in_python(
    events: list[tuple[str, date, datetime, str]], in_order: bool = True
) -> tuple[int, ...]:
    """The same funnel as the SQL, counted in plain Python, for the tests.

    In:  events as (visitor_id, shop_day, event_time, event_type), in any order.
    Out: how many (visitor, day) units reached each step, in the order of STEPS.
    """
    # Step 1: the first moment of each step, per unit (a dictionary of dictionaries).
    firsts: dict[tuple[str, date], dict[str, datetime]] = defaultdict(dict)
    for visitor_id, shop_day, moment, event_type in events:
        unit = firsts[(visitor_id, shop_day)]
        if event_type not in unit or moment < unit[event_type]:
            unit[event_type] = moment
    # Step 2: count the units that reached each step.
    counts = [0] * len(STEPS)
    for unit in firsts.values():
        if not in_order:
            # In any order: a step counts whenever it happened that day.
            for i, step in enumerate(STEPS):
                counts[i] += step in unit
            continue
        # In order: walk the steps and stop at the first one that is missing, or that is
        # not later than the step before; the later steps do not count for this unit.
        for i, step in enumerate(STEPS):
            if step not in unit or (i and not unit[step] > unit[STEPS[i - 1]]):
                break
            counts[i] += 1
    return tuple(counts)


def percent(rate: float | None) -> str:
    """Write a rate as a percentage with one decimal, such as 16.9%, or a dash for None."""
    return "-" if rate is None else f"{100 * rate:.1f}%"


def report(funnels: list[Funnel]) -> str:
    """Turn funnels into a small table of text: counts, step conversions and overall conversion."""
    names = ["view>cart", "cart>checkout", "checkout>pay"]
    header = f"{'segment':<10}" + "".join(f"{s:>12}" for s in STEPS)
    header += "".join(f"{n:>15}" for n in names) + f"{'overall':>10}"
    lines = [header]
    for f in funnels:
        line = f"{f.segment:<10}" + "".join(f"{n:>12,}" for n in f.counts)
        line += "".join(f"{percent(r):>15}" for r in step_rates(f.counts))
        lines.append(line + f"{percent(overall_rate(f.counts)):>10}")
    return "\n".join(lines)


def main() -> None:
    """Read the command line, run the funnel query (or print it), and print the report."""
    parser = argparse.ArgumentParser(description="The shop's funnel from page view to payment.")
    parser.add_argument("--by", choices=SEGMENTS, help="one funnel per value of this column")
    parser.add_argument(
        "--any-order", action="store_true", help="count a step even without the step before"
    )
    parser.add_argument("--from", dest="first_day", type=date.fromisoformat, help="first day")
    parser.add_argument("--to", dest="last_day", type=date.fromisoformat, help="last day")
    parser.add_argument("--sql", action="store_true", help="print the query, do not run it")
    args = parser.parse_args()
    in_order = not args.any_order
    if args.sql:
        print(funnel_sql(args.by, in_order, days=bool(args.first_day or args.last_day)) + ";")
        return
    from orbit.data.shop_db import connect  # imported here: --sql needs no database

    with connect() as conn:
        funnels = run_funnel(conn, args.by, in_order, args.first_day, args.last_day)
    unit = "a visitor on a day" + (f", per {args.by}" if args.by else "")
    print(f"funnel by {unit}, steps {'in order' if in_order else 'in any order'}")
    print(report(funnels))


if __name__ == "__main__":
    main()
