"""Compute "the usual day" for every day two ways: a correlated subquery and a window function.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python labs/047-why-did-the-number-drop/time_baseline.py
    uv run python labs/047-why-did-the-number-drop/time_baseline.py --runs 7

It takes about 45 seconds, most of it one slow query that is stopped after 30 seconds on
purpose. It only reads: the two tables it makes are TEMPORARY (they vanish when the script's
connection closes).

"The usual day" of a day is the average revenue of the same weekday in the 4 weeks before:
for Tuesday 3 April 2018, the average of the Tuesdays 27 March, 20, 13 and 6 March.

What this script does:
    1. Builds a temporary table of daily revenue (616 days) and one of revenue per seller and
       day (69,413 rows), the second with no index yet.
    2. Daily: computes the usual day with a correlated subquery (for each day, a small query
       that reads the days 7, 14, 21 and 28 days earlier), and with a window function (the
       average over the rows of the same weekday from 28 to 7 days before). It checks that
       both give the same answer, and that a window counted in ROWS instead of days does not.
    3. Daily: the MEDIAN of the four days instead of the average. A correlated subquery can
       compute it; PostgreSQL refuses a median as a window function, and the script prints
       its error.
    4. Per seller and day: the window function; the correlated subquery without an index
       (stopped after 30 seconds); then with an index on (seller_id, day).
    Every timing is the median of several runs, because other programs share the server.

Words used below:
    correlated subquery   a query in brackets inside another, which uses a column of the outer
                          query's current row (here d.day), so it runs once for every row
    window function       a calculation over other rows of the answer that keeps every row,
                          written f(...) OVER (...)
    PARTITION BY          inside OVER: split the rows into groups that do not see each other;
                          here one group per weekday (and per seller)
    RANGE BETWEEN interval '28 days' PRECEDING AND interval '7 days' PRECEDING
                          the window frame: the rows whose day lies from 28 to 7 days before
                          the current row's day. RANGE counts in values (days); ROWS would
                          count rows, and a missing day would shift it.
    percentile_cont(0.5) WITHIN GROUP (ORDER BY x)
                          PostgreSQL's median: the middle of the sorted values of x
    isodow                the day of the week as a number, Monday 1 to Sunday 7
    statement_timeout     a PostgreSQL setting that stops a query that runs longer than a limit
    index                 a sorted list of values that finds rows without reading the table
"""

import argparse
import statistics
import time

from orbit.data.shop_db import connect

# Step 1: the two temporary tables.
MAKE_DAILY = """
CREATE TEMP TABLE daily AS
SELECT o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY 1
"""
MAKE_SELLER_DAILY = """
CREATE TEMP TABLE seller_daily AS
SELECT i.seller_id, o.order_purchase_timestamp::date AS day, sum(i.price) AS revenue
FROM orders AS o JOIN order_items AS i ON i.order_id = o.order_id
GROUP BY 1, 2
"""

# Step 2, way 1: a correlated subquery. For every day d, the inner query looks up the four
# earlier days. It averages the ones that exist (a missing day is left out, not counted as 0).
DAILY_CORRELATED = """
SELECT d.day,
       (SELECT avg(p.revenue)
        FROM daily AS p
        WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28)) AS usual
FROM daily AS d
"""
# Way 2: a window function over the days of the same weekday, framed by days (RANGE).
DAILY_WINDOW = """
SELECT day,
       avg(revenue) OVER (PARTITION BY extract(isodow FROM day) ORDER BY day
                          RANGE BETWEEN interval '28 days' PRECEDING
                                    AND interval '7 days' PRECEDING) AS usual
FROM daily
"""
# The trap: the same window framed by ROWS, "the 4 rows of the same weekday before". When a
# weekday is missing (no sale that day), 4 rows back reaches further than 4 weeks.
DAILY_WINDOW_ROWS = """
SELECT day,
       avg(revenue) OVER (PARTITION BY extract(isodow FROM day) ORDER BY day
                          ROWS BETWEEN 4 PRECEDING AND 1 PRECEDING) AS usual
FROM daily
"""
# Step 3: the median of the four days, with a correlated subquery...
DAILY_MEDIAN_CORRELATED = """
SELECT d.day,
       (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY p.revenue)
        FROM daily AS p
        WHERE p.day IN (d.day - 7, d.day - 14, d.day - 21, d.day - 28)) AS usual
FROM daily AS d
"""
# ...and the same as a window function, which PostgreSQL refuses.
DAILY_MEDIAN_WINDOW = """
SELECT day,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY revenue)
           OVER (PARTITION BY extract(isodow FROM day) ORDER BY day) AS usual
FROM daily
"""

# Step 4: the same two ways per seller and day.
SELLER_CORRELATED = """
SELECT s.seller_id, s.day,
       (SELECT avg(p.revenue)
        FROM seller_daily AS p
        WHERE p.seller_id = s.seller_id
          AND p.day IN (s.day - 7, s.day - 14, s.day - 21, s.day - 28)) AS usual
FROM seller_daily AS s
"""
SELLER_WINDOW = """
SELECT seller_id, day,
       avg(revenue) OVER (PARTITION BY seller_id, extract(isodow FROM day) ORDER BY day
                          RANGE BETWEEN interval '28 days' PRECEDING
                                    AND interval '7 days' PRECEDING) AS usual
FROM seller_daily
"""


def wrapped(sql: str) -> str:
    """Put a query inside one that adds up its answer.

    Why: the database must really compute every row's "usual" (a bare count(*) would let
    it skip the subquery), and only one small row comes back to Python, so the timing
    measures the database and not the transfer.
    Out: SQL that returns (number of rows, number of non-empty values, their sum rounded).
    """
    return f"SELECT count(*), count(usual), round(sum(usual)::numeric, 4) FROM ({sql}) AS t"


def median_ms(conn, sql: str, runs: int) -> tuple[float, tuple]:
    """Run `sql` once to warm up, then `runs` times.

    Out: the median time in milliseconds, and the answer of the last run.
    """
    conn.execute(sql).fetchone()  # warm-up: the first run also reads the pages into memory
    times, answer = [], None
    for _ in range(runs):
        start = time.perf_counter()  # a precise clock for short times
        answer = conn.execute(sql).fetchone()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), answer


def main() -> None:
    """Build the tables, time every way, check the answers, and print the results."""
    import psycopg  # the library that talks to PostgreSQL; for its error class

    parser = argparse.ArgumentParser(description="Correlated subquery against window.")
    parser.add_argument("--runs", type=int, default=5, help="timed runs of each query")
    parser.add_argument("--timeout", type=int, default=30, help="seconds for the slow query")
    args = parser.parse_args()

    with connect(autocommit=True) as conn:  # autocommit: every command stands alone
        # 1. The temporary tables. ANALYZE collects statistics for the planner.
        conn.execute(MAKE_DAILY)
        conn.execute(MAKE_SELLER_DAILY)
        conn.execute("ANALYZE daily")
        conn.execute("ANALYZE seller_daily")
        n_days = conn.execute("SELECT count(*) FROM daily").fetchone()[0]
        n_seller_days = conn.execute("SELECT count(*) FROM seller_daily").fetchone()[0]
        print(f"Medians of {args.runs} runs.")

        # 2. Daily: correlated subquery against window function.
        print(f"\nThe usual day for each of {n_days:,} days (average of the same weekday):")
        t_corr, a_corr = median_ms(conn, wrapped(DAILY_CORRELATED), args.runs)
        t_win, a_win = median_ms(conn, wrapped(DAILY_WINDOW), args.runs)
        print(f"  correlated subquery      {t_corr:8.1f} ms")
        print(f"  window function (RANGE)  {t_win:8.1f} ms")
        print(f"  same answer: {a_corr == a_win} ({a_corr[1]} days have a usual day)")
        differ = conn.execute(
            f"SELECT count(*) FROM ({DAILY_CORRELATED}) AS c JOIN ({DAILY_WINDOW_ROWS}) AS w"
            " USING (day) WHERE round(c.usual, 6) IS DISTINCT FROM round(w.usual, 6)"
        ).fetchone()[0]
        print(f"  a window in ROWS instead of days gives a different usual on {differ} days")

        # 3. The median: possible as a correlated subquery, refused as a window function.
        t_med, _ = median_ms(conn, wrapped(DAILY_MEDIAN_CORRELATED), args.runs)
        print(f"  median of the four, correlated subquery  {t_med:8.1f} ms")
        try:
            conn.execute(DAILY_MEDIAN_WINDOW)
            print("  median as a window function: accepted (a newer PostgreSQL?)")
        except psycopg.Error as error:
            print(f"  median as a window function: ERROR: {str(error).splitlines()[0]}")

        # 4. Per seller and day.
        print(f"\nThe usual day per seller and day ({n_seller_days:,} rows):")
        t_win, a_win = median_ms(conn, wrapped(SELLER_WINDOW), args.runs)
        print(f"  window function (RANGE)              {t_win:8.1f} ms")
        # Without an index, every row's subquery reads the whole table: about n * n rows.
        conn.execute(f"SET statement_timeout = '{args.timeout}s'")
        start = time.perf_counter()
        try:
            conn.execute(wrapped(SELLER_CORRELATED)).fetchone()
            seconds = time.perf_counter() - start
            print(f"  correlated subquery, no index        {seconds * 1000:8.1f} ms (one run)")
        except psycopg.errors.QueryCanceled:
            print(f"  correlated subquery, no index        stopped after {args.timeout} s")
        conn.execute("RESET statement_timeout")
        # With an index on (seller_id, day), each subquery finds its 4 rows directly.
        conn.execute("CREATE INDEX ON seller_daily (seller_id, day)")
        conn.execute("ANALYZE seller_daily")
        t_corr, a_corr = median_ms(conn, wrapped(SELLER_CORRELATED), args.runs)
        print(f"  correlated subquery, with an index   {t_corr:8.1f} ms")
        print(f"  same answer: {a_corr == a_win}")


if __name__ == "__main__":
    main()
