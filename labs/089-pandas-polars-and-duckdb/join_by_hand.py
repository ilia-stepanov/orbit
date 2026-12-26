"""Join two tables by hand, as two lists of dictionaries: a nested loop and a hash join.

Iteration 'pandas, Polars and DuckDB'. Run from the project folder (~/orbit):

    uv run python labs/089-pandas-polars-and-duckdb/join_by_hand.py
    uv run python labs/089-pandas-polars-and-duckdb/join_by_hand.py --max-nested 4000  # quicker

What the script does:
    1. Reads four of the shop's CSV files (data/raw/olist/) into lists of dictionaries,
       one dictionary per row, with Python's csv module: no pandas.
    2. Joins them with our hash join, inner and left, on three pairs of tables: one row
       on each side (orders and customers), one order with many items (orders and
       items, with orders that have no item), and many rows on both sides (items and
       payments). Each result is checked against pandas' merge.
    3. Groups the items by order without pandas (a dictionary of running totals) and
       checks it against pandas' groupby.
    4. Shows what happens to a missing key: our join (like SQL) never matches it,
       pandas' merge matches missing keys with each other.
    5. Times the nested-loop join and the hash join on growing numbers of orders and
       prints how the time grows.
    6. Prints DuckDB's plan for the same join, to show which join a database picks.

Words used below:
    join        put the rows of two tables side by side where a key (here an id) is equal.
    inner join  keeps only the pairs that match. left join: also every left row without a
                partner, with None in the right table's columns.
    key         the column the two tables are joined on (customer_id, order_id).
    nested loop for every left row, look at every right row: n x m comparisons.
    hash join   build a dictionary (a hash table) of one side by key, then look up each row
                of the other side in it: about n + m steps.
    build side  the table put into the dictionary; probe side: the table that looks up.
"""

import argparse
import csv
import random
import statistics
import time
import tracemalloc
from collections import defaultdict
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
OLIST = PROJECT / "data" / "raw" / "olist"


def read_rows(name: str, columns: list[str]) -> list[dict]:
    """Read one Olist CSV file into a list of dicts that keep only `columns` (all text)."""
    with open(OLIST / name, newline="", encoding="utf-8") as f:
        return [{c: row[c] for c in columns} for row in csv.DictReader(f)]


def nested_loop_join(left, right, key, how="inner"):
    """Join two lists of dicts by comparing every left row with every right row.

    In: left and right (lists of dicts), the key column, how = "inner" or "left".
    Out: a list of merged dicts. Time O(n x m): n left rows times m right rows.
    """
    right_columns = [c for c in right[0] if c != key] if right else []
    out = []
    for lrow in left:
        matched = False
        for rrow in right:  # the inner loop runs m times for EVERY left row
            # A missing key (None or "") never matches, as NULL never equals anything in SQL.
            if lrow[key] not in (None, "") and lrow[key] == rrow[key]:
                out.append({**lrow, **rrow})  # the two rows side by side, as one dict
                matched = True
        if how == "left" and not matched:
            out.append({**lrow, **dict.fromkeys(right_columns)})  # partner columns = None
    return out


def build(rows, key):
    """The build step: a dict from each key to the LIST of rows with that key.

    A list, because a key may appear on several rows (an order with three items): every
    one of them must meet its partners. Rows with a missing key are left out.
    """
    table = defaultdict(list)  # defaultdict(list): a missing key starts as []
    for row in rows:
        if row[key] not in (None, ""):
            table[row[key]].append(row)
    return table


def hash_join(left, right, key, how="inner"):
    """Join two lists of dicts with a hash table: build on one side, probe with the other.

    In: left and right (lists of dicts), the key column, how = "inner" or "left".
    Out: a list of merged dicts, the same rows as nested_loop_join (order may differ).
    Time O(n + m) on average: one pass to build, one pass to probe, each lookup O(1).
    Extra memory O(size of the build side).

    Inner join: build on the SMALLER side, so the dictionary is as small as possible.
    Left join: build on the right side, because every LEFT row must come out, matched or
    not, and the probe loop is where we see each left row once.
    """
    if how == "inner" and len(left) < len(right):
        # Build on the smaller (left) side and probe with the right; merge as left + right.
        table = build(left, key)
        return [{**lrow, **rrow} for rrow in right for lrow in table.get(rrow[key], [])]
    table = build(right, key)
    right_columns = [c for c in right[0] if c != key] if right else []
    out = []
    for lrow in left:  # the probe: one dictionary lookup per left row
        partners = table.get(lrow[key], [])  # every right row with this key, or none
        for rrow in partners:
            out.append({**lrow, **rrow})
        if how == "left" and not partners:
            out.append({**lrow, **dict.fromkeys(right_columns)})
    return out


def group_by(rows, key, value):
    """GROUP BY without pandas: per key, the number of rows and the sum of `value`.

    One pass over the rows; a dict keeps a running [count, sum] per key. Sums are in
    whole cents (the prices are text such as "58.90"), so they are exact.
    """
    totals = {}
    for row in rows:
        cents = round(float(row[value]) * 100)
        if row[key] in totals:
            totals[row[key]][0] += 1
            totals[row[key]][1] += cents
        else:
            totals[row[key]] = [1, cents]
    return totals


def as_tuples(rows, columns):
    """Rows (dicts) -> sorted list of tuples of `columns`, for comparing results."""
    return sorted(tuple(r[c] for c in columns) for r in rows)


def pandas_merge(left, right, key, how, columns):
    """The same join with pandas' merge, turned into the same sorted tuples."""
    import pandas as pd

    merged = pd.DataFrame(left).merge(pd.DataFrame(right), on=key, how=how)
    # A left row without partner gets NaN in pandas; our join gives None. Make them equal.
    merged = merged.astype(object).where(merged.notna(), None)
    return as_tuples(merged.to_dict("records"), columns)


def median_time(func, runs):
    """Median of `runs` timings of func(), after one untimed warm-up run."""
    func()
    times = []
    for _ in range(runs):
        t0 = time.perf_counter()
        func()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)


def main(argv=None):
    """Run the six steps of the docstring."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--max-nested",
        type=int,
        default=8000,
        help="largest number of orders for the slow nested loop",
    )
    parser.add_argument("--runs", type=int, default=5, help="timed runs per number")
    args = parser.parse_args(argv)

    # Step 1: the shop's tables as lists of dicts.
    orders = read_rows("olist_orders_dataset.csv", ["order_id", "customer_id", "order_status"])
    customers = read_rows("olist_customers_dataset.csv", ["customer_id", "customer_state"])
    items = read_rows("olist_order_items_dataset.csv", ["order_id", "order_item_id", "price"])
    payments = read_rows(
        "olist_order_payments_dataset.csv", ["order_id", "payment_sequential", "payment_value"]
    )
    print(
        f"orders {len(orders):,}, customers {len(customers):,}, items {len(items):,}, "
        f"payments {len(payments):,} (lists of dicts, read with the csv module)"
    )

    # Step 2: our hash join against pandas' merge, on three kinds of key.
    print("\n=== Our hash join against pandas merge ===")
    cases = [
        (
            "orders x customers (one to one)",
            orders,
            customers,
            "customer_id",
            ["order_id", "customer_id", "customer_state"],
        ),
        (
            "orders x items (one to many)",
            orders,
            items,
            "order_id",
            ["order_id", "order_status", "order_item_id", "price"],
        ),
        (
            "items x payments (many to many)",
            items,
            payments,
            "order_id",
            ["order_id", "order_item_id", "payment_sequential", "payment_value"],
        ),
    ]
    for label, left, right, key, columns in cases:
        for how in ("inner", "left"):
            ours = as_tuples(hash_join(left, right, key, how), columns)
            same = ours == pandas_merge(left, right, key, how, columns)
            print(f"  {label:<34} {how:<6} {len(ours):>8,} rows   same as pandas: {same}")
            assert same

    # Step 3: GROUP BY without pandas, against pandas' groupby.
    import pandas as pd

    totals = group_by(items, "order_id", "price")
    frame = pd.DataFrame(items).assign(cents=lambda d: (d["price"].astype(float) * 100).round())
    theirs = frame.groupby("order_id")["cents"].agg(["size", "sum"])
    same = totals == {k: [int(n), int(s)] for k, (n, s) in theirs.iterrows()}
    biggest = max(totals.items(), key=lambda kv: kv[1][0])
    print(
        f"\n=== GROUP BY without pandas ===\n  items per order: {len(totals):,} orders, "
        f"the most items in one order: {biggest[1][0]}; same as pandas groupby: {same}"
    )
    assert same

    # Step 4: a missing key (made-up rows): SQL and our join never match it, pandas does.
    left = [{"k": "x", "a": 1}, {"k": None, "a": 2}]
    right = [{"k": None, "b": 10}, {"k": "x", "b": 20}]
    ours = hash_join(left, right, "k")
    theirs = pd.DataFrame(left).merge(pd.DataFrame(right), on="k").to_dict("records")
    print("\n=== A missing key (two made-up rows on each side) ===")
    print(f"  our hash join : {ours}")
    print(f"  pandas merge  : {theirs}")

    # Step 5: how the time grows. n orders and the customers of those orders, shuffled.
    print(
        f"\n=== Time against size (median of {args.runs} runs; nested loop up to "
        f"{args.max_nested:,} orders) ==="
    )
    by_id = {c["customer_id"]: c for c in customers}
    rng = random.Random(89)  # a fixed seed: the same shuffle every run
    sizes = [1000, 2000, 4000, 8000, 16000, 32000, 64000, len(orders)]
    print(
        f"  {'orders n':>9}{'comparisons n x n':>20}{'nested loop':>14}{'x per step':>11}"
        f"{'hash join':>12}{'x per step':>11}{'nested / hash':>15}"
    )
    previous = None
    for n in sizes:
        left = orders[:n]
        right = [by_id[o["customer_id"]] for o in left]
        rng.shuffle(right)
        hash_s = median_time(
            lambda left=left, right=right: hash_join(left, right, "customer_id", "left"), args.runs
        )
        nested_s = None
        if n <= args.max_nested:
            nested_runs = args.runs if n <= 4000 else 3  # the big ones take seconds each
            nested_s = median_time(
                lambda left=left, right=right: nested_loop_join(left, right, "customer_id", "left"),
                nested_runs,
            )
        step_n = step_h = ""
        if previous:
            step_h = f"{hash_s / previous[1]:.1f}x" if previous[0] == n // 2 else ""
            if nested_s and previous[2]:
                step_n = f"{nested_s / previous[2]:.1f}x"
        nested_txt = f"{nested_s * 1000:,.0f} ms" if nested_s else "-"
        ratio = f"{nested_s / hash_s:,.0f}x" if nested_s else "-"
        print(
            f"  {n:>9,}{n * n:>20,}{nested_txt:>14}{step_n:>11}"
            f"{hash_s * 1000:>10.1f} ms{step_h:>11}{ratio:>15}"
        )
        previous = (n, hash_s, nested_s)

    # For comparison: pandas' merge on the same two full tables (the DataFrames are made
    # before the clock starts; only the join is timed).
    left_df = pd.DataFrame(orders)
    right_df = pd.DataFrame(right).sample(frac=1, random_state=89)  # shuffled, as above
    merge_s = median_time(lambda: left_df.merge(right_df, on="customer_id", how="left"), args.runs)
    print(
        f"  pandas merge, the same {len(orders):,} orders: {merge_s * 1000:.1f} ms "
        f"(our hash join is {hash_s / merge_s:.0f} times slower)"
    )

    # The memory of the build side: the dictionary of all customers, by customer_id.
    tracemalloc.start()
    table = build(customers, "customer_id")
    size, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(
        f"  the hash table of {len(table):,} customers: {size / 1024 / 1024:.1f} MB "
        "(tracemalloc; the rows themselves are not copied, only referenced)"
    )

    # Step 6: which join does a real database choose? DuckDB's plan for the same join.
    import duckdb

    plan = duckdb.sql(
        f"EXPLAIN SELECT * FROM read_csv('{OLIST / 'olist_orders_dataset.csv'}') o "
        f"JOIN read_csv('{OLIST / 'olist_customers_dataset.csv'}') c USING (customer_id)"
    ).fetchall()[0][1]
    # The plan is drawn as boxes; keep the lines of the join's box, without the frame.
    frame = "│╭╮╰╯─┴┬├ "
    lines = [line.strip(frame) for line in plan.splitlines()]
    lines = [line for line in lines if "join" in line.lower() or "Conditions" in line]
    print("\n=== DuckDB's plan for orders JOIN customers (the join's box) ===")
    for line in lines:
        print("  " + line.strip(frame))


if __name__ == "__main__":
    main()
