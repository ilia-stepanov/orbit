"""Time two ways of finding "the previous order" of each person and of each seller.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python sql/040-window-functions-comparing-rows-in-time/time_previous_order.py
    uv run python sql/040-window-functions-comparing-rows-in-time/time_previous_order.py --runs 7

It takes about a minute (the self-join per seller needs about 6 seconds a run). It only reads.

What this script does:
    1. For each person (customer_unique_id), it finds the time of their previous order in two
       ways: with LAG, and with a self-join (each order joined to all earlier orders of the
       same person, keeping the latest). It checks that both give the same answer.
    2. It does the same for each seller: the previous order the seller received.
    3. For each pair it runs both queries once to warm up, then several times, and prints the
       median times, and how many pairs of rows the self-join had to look at.

Words used below:
    LAG(x)          the value of x in the row before, inside each group (PARTITION BY) and in
                    the order of OVER (... ORDER BY ...). The database sorts the rows once and
                    walks through them.
    self-join       a table joined to itself. Here every order meets every earlier order of the
                    same person (or seller): a group of n orders makes n * (n - 1) / 2 pairs.
    median          the middle value of the sorted times: one slow run (another program was
                    busy) does not move it, as it would move the average
    checksum        one number computed from a whole answer (here: how many orders have a
                    previous one, and the sum of the times between them), to compare two
                    answers without printing them
"""

import argparse
import statistics
import time

from orbit.data.shop_db import connect

# The rows to work on: one row per (person, order) and one row per (seller, order).
PEOPLE = """
    SELECT c.customer_unique_id AS who, o.order_id, o.order_purchase_timestamp AS at
    FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
"""
SELLERS = """
    SELECT DISTINCT i.seller_id AS who, o.order_id, o.order_purchase_timestamp AS at
    FROM order_items AS i JOIN orders AS o ON o.order_id = i.order_id
"""

# Way 1: LAG. One sort by (who, at, order_id), then each row reads the row before it.
WITH_LAG = """
WITH r AS ({rows})
SELECT count(previous_at), sum(extract(epoch FROM at - previous_at))
FROM (SELECT at, lag(at) OVER (PARTITION BY who ORDER BY at, order_id) AS previous_at
      FROM r) AS t
"""

# Way 2: a self-join. Each order is paired with every earlier order of the same who
# ((b.at, b.order_id) < (a.at, a.order_id) compares the time first, then the order_id, the
# same order as the LAG version), and max() keeps the latest of them.
WITH_SELF_JOIN = """
WITH r AS ({rows})
SELECT count(previous_at), sum(extract(epoch FROM at - previous_at))
FROM (SELECT a.order_id, a.who, a.at, max(b.at) AS previous_at
      FROM r AS a
      LEFT JOIN r AS b ON b.who = a.who AND (b.at, b.order_id) < (a.at, a.order_id)
      GROUP BY a.order_id, a.who, a.at) AS t
"""

# How many rows, groups and pairs: n * (n - 1) / 2 pairs for a group of n orders.
SIZES = """
WITH r AS ({rows})
SELECT sum(n), count(*), max(n), sum(n * (n - 1) / 2)
FROM (SELECT who, count(*) AS n FROM r GROUP BY who) AS g
"""


def median_ms(conn, sql: str, runs: int) -> tuple[float, tuple]:
    """Run `sql` once to warm up, then `runs` times.

    Out: the median time in milliseconds, and the answer (the checksum row) of the last run.
    """
    times, answer = [], None
    for run in range(runs + 1):
        start = time.perf_counter()  # a clock for measuring short times precisely
        answer = conn.execute(sql).fetchone()
        if run > 0:  # run 0 is the warm-up run, not counted
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), answer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=5, help="timed runs of each query")
    args = parser.parse_args()

    # autocommit=True: every query is its own transaction, as when you type it in psql.
    with connect(autocommit=True) as conn:
        print(f"Medians of {args.runs} runs:")
        for label, rows in (("person", PEOPLE), ("seller", SELLERS)):
            orders, groups, biggest, pairs = conn.execute(SIZES.format(rows=rows)).fetchone()
            lag_ms, lag_answer = median_ms(conn, WITH_LAG.format(rows=rows), args.runs)
            join_ms, join_answer = median_ms(conn, WITH_SELF_JOIN.format(rows=rows), args.runs)
            print(
                f"  previous order of each {label}: {orders:,} rows in {groups:,} groups"
                f" (the biggest has {biggest:,}); the self-join looks at {pairs:,} pairs"
            )
            print(f"    LAG        {lag_ms:9.1f} ms")
            print(f"    self-join  {join_ms:9.1f} ms")
            print(
                f"    same answer: {lag_answer == join_answer}"
                f" ({lag_answer[0]:,} orders have a previous one)"
            )


if __name__ == "__main__":
    main()
