"""Watch the accumulating snapshot of orders being updated, month by month.

How to run it, from the project folder (~/orbit), after the build, the keys and the facts:

    uv run python -m orbit.star.build
    uv run python -m orbit.star.keys
    uv run python -m orbit.star.facts
    uv run python sql/134-kinds-of-fact-table/replay.py

It takes about half a minute and changes nothing: it works in a temporary table and rolls
everything back at the end.

What this script does:
    1. Makes an empty copy of star.fact_order_fulfillment (a temporary table).
    2. Replays the life of the shop in time order: one load at the start of every month, from
       October 2016 to November 2018. Each load inserts the orders bought since the last load
       and UPDATES the rows of older orders that reached a new milestone (approved, handed to
       the carrier, delivered) since then. It prints, per load, how many rows were inserted
       and how many were updated.
    3. Compares the replayed table with the table that orbit.star.facts loaded in one go: they
       must have exactly the same rows.
    4. Shows one real order's row as it stood after each of its milestones.

Words used below:
    accumulating snapshot  a fact table with one row per order, rewritten each time the order
                           reaches its next milestone
    milestone              a fixed step of the process: bought, approved, handed to the
                           carrier, delivered
    upsert                 insert a row, or update it if a row with the same key exists
    cutoff                 the moment of a load: what happened after it is "not yet" (-2)
"""

import statistics
import time
from datetime import datetime, timedelta

from orbit.data.shop_db import connect
from orbit.star import facts

ORDER = "e481f51cbdc54678b7cc49136f2d6af7"  # the first order of the Olist files
SHOWN = (
    "stage",
    "approved_date_key",
    "carrier_date_key",
    "delivered_date_key",
    "hours_to_approve",
    "days_approved_to_carrier",
    "days_carrier_to_customer",
    "days_to_deliver",
    "days_late",
)


def main() -> None:
    """Replay the loads, compare, show one order; roll back."""
    with connect() as conn:
        first, last = conn.execute(
            "SELECT min(order_purchase_timestamp)::date,"
            " greatest(max(order_approved_at), max(order_delivered_carrier_date),"
            "          max(order_delivered_customer_date))::date FROM orders"
        ).fetchone()
        cutoffs = facts.month_starts(first, last)

        # 2. the monthly loads, timed three times (the median is printed)
        times = []
        for _ in range(3):
            started = time.perf_counter()
            loads = facts.replay(conn, cutoffs)
            times.append(time.perf_counter() - started)
        print("Monthly loads of the accumulating snapshot (one upsert per month):")
        print(f"  {'load at':<12}{'inserted':>10}{'updated':>10}{'rows now':>10}")
        total = 0
        for cutoff, inserted, updated in loads:
            total += inserted
            print(f"  {cutoff!s:<12}{inserted:>10,}{updated:>10,}{total:>10,}")
        inserted = sum(i for _, i, _ in loads)
        updated = sum(u for _, _, u in loads)
        print(f"  all {len(loads)} loads: {inserted:,} inserts, {updated:,} updates,", end=" ")
        print(f"median {statistics.median(times):.1f} s for all of them")

        # 3. the same rows as the one-go load?
        diff = facts.differences(conn, "replay_fulfillment", "star.fact_order_fulfillment")
        print(f"\nRows that differ from the table loaded in one go: {diff}")

        # 4. one order, after each of its milestones
        moments = conn.execute(
            "SELECT order_purchase_timestamp, order_approved_at, order_delivered_carrier_date,"
            " order_delivered_customer_date FROM orders WHERE order_id = %s",
            (ORDER,),
        ).fetchone()
        before = facts.order_as_of(conn, ORDER, moments[0])  # a cutoff is exclusive: no row
        print(f"\nOrder {ORDER[:8]}... at the moment it was bought, before the click: {before}")
        print("As it stood one second after each milestone:")
        print("  " + " | ".join(["moment".ljust(19), *SHOWN]))
        for moment in moments:
            row = facts.order_as_of(conn, ORDER, moment + timedelta(seconds=1))
            values = [str(row[c]) for c in SHOWN]
            print("  " + " | ".join([datetime.isoformat(moment, " ").ljust(19), *values]))
        conn.rollback()  # nothing is kept


if __name__ == "__main__":
    main()
