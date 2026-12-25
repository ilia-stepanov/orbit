"""Time the running totals and moving frames of 'Window functions: running totals'.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python sql/039-window-functions-running-totals/time_running_totals.py
    uv run python sql/039-window-functions-running-totals/time_running_totals.py --runs 7 --slow-runs 3

It takes about three minutes. It only reads the shop's tables. The only things it creates are
two temporary tables, daily_revenue and order_values, which only its own connection sees and
which disappear when the script ends.

What this script does:
    1. It stores the revenue of the 616 days in the temporary table daily_revenue, and times the
       running total of those days three ways: a window function, a correlated subquery and a
       self-join (the three ways of step 5 of practice_1_running_total.sql). The days are
       stored first so that the time is the running total's own work, not the roughly 150 ms that
       grouping the 112,650 items into days costs every way the same.
    2. It makes the temporary table order_values (one row per order: when it was placed and the
       sum of its item prices) and times a running total over all 98,666 orders with a window
       function, against a self-join on the first 1,000, 2,000 and 4,000 orders. The self-join
       does work that grows with the square of the number of rows.
    3. It times windows whose frame moves along the rows (the last 100 or 1,000 orders) with
       three aggregate functions: sum of numeric, max, and sum of float8 (floating-point
       numbers). PostgreSQL can take a leaving row out of a numeric sum by subtracting it; for
       max and for a float8 sum it cannot, and must add up the whole frame again for every row.

Words used below:
    median          the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One slow
                    run (another program was busy) does not move it, as it would move the average
    warm-up run     a first run that is not counted: it loads the table's pages into memory
    window function a calculation over a group of rows that keeps every row: OVER (...)
    frame           the rows a window function looks at for the current row
    correlated subquery   a query inside a query that runs once for every row of the outer one
    self-join       a join of a table with itself
    inverse transition    PostgreSQL's name for "take a row back out of a running result", such
                    as subtracting it from a sum; aggregate functions that have one are fast over
                    moving frames ("moving-aggregate mode" in the PostgreSQL docs)
    psycopg         the Python library that talks to PostgreSQL
"""

import argparse
import statistics
import time
from pathlib import Path

from orbit.data.shop_db import connect

FOLDER = Path(__file__).resolve().parent
MARKER = "-- query: "

# One row per day with a sale: the day and the sum of its item prices.
DAILY_REVENUE = """
CREATE TEMP TABLE daily_revenue AS
SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY 1
"""

# The running total of the days, three ways. Each returns (days, last running total).
DAYS_WINDOW = """
SELECT count(*), max(running_total) FROM (
    SELECT sum(revenue) OVER (ORDER BY day
                              ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
    FROM daily_revenue
) AS running
"""
DAYS_SUBQUERY = """
SELECT count(*), max(running_total) FROM (
    SELECT (SELECT sum(e.revenue) FROM daily_revenue AS e WHERE e.day <= d.day) AS running_total
    FROM daily_revenue AS d
) AS running
"""
DAYS_SELF_JOIN = """
SELECT count(*), max(running_total) FROM (
    SELECT d.day, sum(e.revenue) AS running_total
    FROM daily_revenue AS d
    JOIN daily_revenue AS e ON e.day <= d.day
    GROUP BY d.day
) AS running
"""

# One row per order: the moment it was placed and the sum of its item prices. TEMP: only this
# connection sees the table, and it is deleted when the connection closes.
ORDER_VALUES = """
CREATE TEMP TABLE order_values AS
SELECT o.order_id, o.order_purchase_timestamp AS placed_at, sum(i.price) AS order_value
FROM orders AS o
JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY o.order_id, o.order_purchase_timestamp
"""

# The running total over all orders, with a window function. order_id breaks ties between
# orders placed in the same second. The outer query returns one row, so the time is the work
# of the window, not of sending 98,666 rows to Python.
ORDERS_WINDOW = """
SELECT count(*), max(running_total) FROM (
    SELECT sum(order_value) OVER (ORDER BY placed_at, order_id
                                  ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
    FROM order_values
) AS running
"""

# The same with a self-join, on the first {n} orders only: every order is paired with itself
# and every earlier order, n * (n + 1) / 2 pairs.
ORDERS_SELF_JOIN = """
WITH first_orders AS (
    SELECT * FROM order_values ORDER BY placed_at, order_id LIMIT {n}
)
SELECT count(*), max(running_total) FROM (
    SELECT a.order_id, sum(b.order_value) AS running_total
    FROM first_orders AS a
    JOIN first_orders AS b ON (b.placed_at, b.order_id) <= (a.placed_at, a.order_id)
    GROUP BY a.order_id
) AS running
"""

# A frame that moves: the last {size} orders before the current one, and the current one.
MOVING_FRAME = """
SELECT max(x) FROM (
    SELECT {aggregate} OVER (ORDER BY placed_at, order_id
                             ROWS BETWEEN {size} PRECEDING AND CURRENT ROW) AS x
    FROM order_values
) AS framed
"""


def read_named_queries(path: Path) -> dict[str, str]:
    """Read the queries marked with a line "-- query: name" from one SQL file.

    In:  the path of a .sql file. After each marker line, the query runs until the first line
         that ends with a semicolon.
    Out: a dictionary {name: query text}, the semicolon removed.
    """
    queries: dict[str, str] = {}
    name = None  # the name of the query being read, or None between queries
    lines: list[str] = []
    for line in path.read_text().splitlines():
        if line.startswith(MARKER):
            name, lines = line[len(MARKER) :].strip(), []
        elif name is not None:
            lines.append(line)
            if line.rstrip().endswith(";"):
                queries[name] = "\n".join(lines).rstrip().rstrip(";")
                name = None
    return queries


def all_queries() -> dict[str, str]:
    """Collect the marked queries of the practice files and of library.sql into one dictionary.

    The script itself does not need them; tests/test_running_totals.py uses this function to
    run the queries whose numbers the page shows.
    """
    queries: dict[str, str] = {}
    for path in [*sorted(FOLDER.glob("practice_*.sql")), FOLDER / "library.sql"]:
        queries.update(read_named_queries(path))
    return queries


def median_ms(conn, sql: str, runs: int, warm_up: bool = True) -> tuple[float, tuple]:
    """Run `sql` once to warm up (unless warm_up is False), then `runs` times.

    In:  an open connection, the query, the number of counted runs. The slow queries skip the
         warm-up run: their table is already in memory, and a run of theirs takes many seconds.
    Out: the median time in milliseconds, and the first row of the answer (to check that the
         different ways agree).
    """
    times = []
    row: tuple = ()
    first = 0 if warm_up else 1  # run 0 is the warm-up run, which is not counted
    for run in range(first, runs + 1):
        start = time.perf_counter()  # a clock for measuring short times precisely
        row = conn.execute(sql).fetchone()
        if run > 0:
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), row


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timed runs of a fast query")
    parser.add_argument("--slow-runs", type=int, default=3, help="timed runs of a slow one")
    args = parser.parse_args()

    # autocommit=True: every statement is its own transaction, as when you type it in psql.
    with connect(autocommit=True) as conn:
        # Step 1: the 616 days, stored once, then three ways of adding them up.
        conn.execute(DAILY_REVENUE)
        conn.execute("ANALYZE daily_revenue")  # statistics, so the planner plans well on it
        print(f"Running total of the 616 days, medians of {args.runs} runs:")
        for sql, label in [
            (DAYS_WINDOW, "window function"),
            (DAYS_SUBQUERY, "correlated subquery"),
            (DAYS_SELF_JOIN, "self-join"),
        ]:
            ms, row = median_ms(conn, sql, args.runs)
            print(f"  {label:22s} {ms:9.2f} ms   days {row[0]}, last total {row[1]}")

        # Step 2: one row per order.
        conn.execute(ORDER_VALUES)
        conn.execute("ANALYZE order_values")  # statistics, so the planner plans well on it
        print(
            f"Running total of the orders (window: {args.runs} runs, self-join: "
            f"{args.slow_runs} runs):"
        )
        ms, row = median_ms(conn, ORDERS_WINDOW, args.runs)
        print(f"  window function, all {row[0]:,} orders {ms:9.1f} ms   last total {row[1]}")
        for n in (1000, 2000, 4000):
            ms, row = median_ms(conn, ORDERS_SELF_JOIN.format(n=n), args.slow_runs, warm_up=False)
            pairs = n * (n + 1) // 2
            print(f"  self-join, first {n:,} orders  {ms:9.1f} ms   {pairs:,} pairs")

        # Step 3: frames that move along the 98,666 orders.
        print(f"A frame of the last N orders, over all orders ({args.slow_runs} runs):")
        for label, aggregate in [
            ("sum(order_value)  numeric", "sum(order_value)"),
            ("max(order_value)", "max(order_value)"),
            ("sum(order_value::float8)", "sum(order_value::float8)"),
        ]:
            for size in (100, 1000):
                sql = MOVING_FRAME.format(aggregate=aggregate, size=size)
                ms, _ = median_ms(conn, sql, args.slow_runs, warm_up=False)
                print(f"  {label:26s} N = {size:5,d} {ms:9.1f} ms")


if __name__ == "__main__":
    main()
