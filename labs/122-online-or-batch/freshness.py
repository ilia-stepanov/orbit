"""How fresh is a nightly prediction when it is used, and which orders can it not know?

From 'Online or batch?'. Run it from the project folder (~/orbit). It only reads the shop's
database, and takes a few seconds:

    uv run python labs/122-online-or-batch/freshness.py
    uv run python labs/122-online-or-batch/freshness.py --start 2018-03-01 --end 2018-05-31

Settings (all optional): --start 2018-06-01 and --end 2018-07-31 (the nights looked at: the
summer of the exam, while the shop still had a full stream of new orders), --run-hour 2 (the
nightly job runs at 02:00 shop time, after the day it is for).

What the script does:
    1. For every night from --start to --end: how many orders were open at midnight (the
       nightly list), and how many new orders came during the next day. Those new orders are
       in no nightly list until the following night.
    2. For every order placed in the period: how many hours pass from the purchase until the
       nightly run that first judges it (the run at 02:00 after the day of the purchase), and
       how much of the promised time is gone by then. Online, the answer comes at the purchase.
    3. For the orders that were late: how many days before the promised date the first
       prediction came, online (at the purchase) and in batch (at the next night's run): the
       time Leo's team has to warn the customer.
    4. Could a nightly job prepare answers for the CHECKOUT, before the order exists? Only for
       inputs it can list ahead of time. The script counts how many new orders had a pair of
       zip code areas (customer, seller) that an earlier order already had, and how many pairs
       there are to list in all.

Words used below:
    freshness       how old a prediction is when it is used: the time since it was computed
    precomputed     made before anyone asks, and looked up when someone does
    open order      an order that was placed and is not delivered yet
    zip code area   the first five digits of a Brazilian postal code
    median, p90     the middle value, and the value 90 out of 100 stay under
"""

import argparse
from datetime import date, datetime, timedelta

import pandas as pd

from orbit.data.shop_db import connect
from orbit.models.delivery.batch import OPEN_ORDERS_WHERE, as_of

# Every order that was not canceled, with the zip code areas of its customer and sellers.
ORDERS_SQL = """
SELECT o.order_id, o.order_purchase_timestamp AS bought,
       o.order_estimated_delivery_date AS promised,
       o.order_delivered_customer_date AS delivered,
       c.customer_zip_code_prefix AS customer_zip, s.seller_zip_code_prefix AS seller_zip
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i USING (order_id)
JOIN sellers s     USING (seller_id)
WHERE o.order_status NOT IN ('canceled', 'unavailable')
"""


def first_run(bought: pd.Series, run_hour: int) -> pd.Series:
    """The time of the nightly run that first judges each order: run_hour o'clock on the day
    after the purchase (the run for the purchase day, which starts after that day ends)."""
    return bought.dt.normalize() + pd.Timedelta(days=1) + pd.Timedelta(hours=run_hour)


def main() -> None:
    """Steps 1 to 4, printed."""
    parser = argparse.ArgumentParser(description="Freshness of nightly predictions.")
    parser.add_argument("--start", type=date.fromisoformat, default=date(2018, 6, 1))
    parser.add_argument("--end", type=date.fromisoformat, default=date(2018, 7, 31))
    parser.add_argument("--run-hour", type=int, default=2)
    args = parser.parse_args()

    with connect() as conn:
        # Step 1: the nightly list and the next day's new orders, night by night.
        nights = []
        day = args.start
        while day <= args.end:
            (open_orders,) = conn.execute(
                f"SELECT count(*) FROM orders o {OPEN_ORDERS_WHERE}", {"as_of": as_of(day)}
            ).fetchone()
            nights.append({"day": day, "open": open_orders})
            day += timedelta(days=1)
        rows = conn.execute(ORDERS_SQL).fetchall()
    items = pd.DataFrame(
        rows, columns=["order_id", "bought", "promised", "delivered", "customer_zip", "seller_zip"]
    )
    orders = items.drop_duplicates("order_id").set_index("order_id")
    nights = pd.DataFrame(nights).set_index("day")
    # Orders placed during the day after each night: none of them is in that night's list.
    placed_day = orders["bought"].dt.date.value_counts()
    nights["new_next_day"] = [placed_day.get(d + timedelta(days=1), 0) for d in nights.index]
    print(f"nights {args.start} to {args.end} ({len(nights)} nights)")
    print(
        f"  orders open at midnight: median {nights['open'].median():,.0f} "
        f"(from {nights['open'].min():,} to {nights['open'].max():,})"
    )
    print(
        f"  new orders during the next day, in no list until the following night: median "
        f"{nights['new_next_day'].median():,.0f} (from {nights['new_next_day'].min():,} "
        f"to {nights['new_next_day'].max():,})"
    )

    # Step 2: how long after the purchase the first nightly prediction comes.
    start = datetime.combine(args.start, datetime.min.time())
    end = datetime.combine(args.end + timedelta(days=1), datetime.min.time())
    period = orders[(orders["bought"] >= start) & (orders["bought"] < end)].copy()
    period["first_run"] = first_run(period["bought"], args.run_hour)
    wait_h = (period["first_run"] - period["bought"]).dt.total_seconds() / 3600
    promise_h = (period["promised"] - period["bought"]).dt.total_seconds() / 3600
    used = wait_h / promise_h  # the share of the promised time gone before the batch judges it
    delivered_before = (period["delivered"] < period["first_run"]).sum()
    print(f"orders placed in the period: {len(period):,}")
    print(
        f"  hours from the purchase to the first nightly prediction: median {wait_h.median():.1f}, "
        f"p90 {wait_h.quantile(0.9):.1f}, longest {wait_h.max():.1f} (online: 0, at the purchase)"
    )
    print(
        f"  share of the promised time gone by then: median {used.median():.1%}, "
        f"p90 {used.quantile(0.9):.1%}; delivered before their first nightly prediction: "
        f"{delivered_before:,}"
    )

    # Step 3: the warning time for the orders that were late.
    late = period[period["delivered"] > period["promised"]]
    online_days = (late["promised"] - late["bought"]).dt.total_seconds() / 86400
    batch_days = (late["promised"] - late["first_run"]).dt.total_seconds() / 86400
    print(
        f"  late orders: {len(late):,}; days from the first prediction to the promised date: "
        f"online median {online_days.median():.1f}, batch median {batch_days.median():.1f} "
        f"(shortest: online {online_days.min():.1f}, batch {batch_days.min():.1f})"
    )

    # Step 4: could the night prepare the checkout's answers? Pairs of areas seen before.
    items = items.sort_values("bought")
    items["pair"] = items["customer_zip"] + "-" + items["seller_zip"]
    first_seen = items.groupby("pair")["bought"].min()  # when each pair first appeared
    period_items = items[items["order_id"].isin(period.index)]
    seen_before = period_items["pair"].map(first_seen) < period_items["bought"]
    order_seen = seen_before.groupby(period_items["order_id"]).all()  # every pair seen before
    customers, sellers = items["customer_zip"].nunique(), items["seller_zip"].nunique()
    print("checkout: could a nightly job have the answer ready before the order exists?")
    print(
        f"  new orders whose every (customer area, seller area) pair an earlier order had: "
        f"{order_seen.sum():,} of {len(order_seen):,} ({order_seen.mean():.1%})"
    )
    print(
        f"  pairs seen in the whole history: {items['pair'].nunique():,}; "
        f"customer areas x seller areas: {customers:,} x {sellers:,} = {customers * sellers:,}"
    )


if __name__ == "__main__":
    main()
