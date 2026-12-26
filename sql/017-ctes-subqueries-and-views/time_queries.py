"""Time the queries of 'CTEs, subqueries and views', and compare how PostgreSQL runs them.

How to run it, from the project folder (~/orbit), after category_tree.sql and shop_views.sql:

    uv run python sql/017-ctes-subqueries-and-views/time_queries.py
    uv run python sql/017-ctes-subqueries-and-views/time_queries.py --runs 7 --slow-runs 3

It takes about two minutes: the correlated subquery alone needs about 20 seconds a run.
It only reads, except for refreshing the materialized view department_sales (which recomputes
the same rows).

What this script does:
    1. It reads the queries marked "-- query: name" in the practice files of this folder, so
       that it times exactly the SQL that the page shows.
    2. It runs each query once to warm up (the first run also loads the table's pages from disk
       into memory), then several more times, and prints the median time.
    3. It asks PostgreSQL for the plan of the subquery and the CTE versions and says whether the
       plans are the same, line for line.
    4. It times a plain view against the materialized view with the same query, and the
       refresh of the materialized view.

Words used below:
    median      the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One slow run
                (another program was busy) does not move it, as it would move the average.
    plan        the list of steps PostgreSQL chooses to run a query (read this table, then join,
                then group...). EXPLAIN prints it without running the query; 'Indexes and query
                plans' teaches how to read one. Here we only compare two plans as text.
    CTE         a named step of a query: WITH name AS (...)
    view        a saved query; reading it runs the query again
    materialized view   a saved query whose result is stored; reading it reads the stored rows
    psycopg     the Python library that talks to PostgreSQL
"""

import argparse
import statistics
import time
from pathlib import Path

from orbit.data.shop_db import connect

FOLDER = Path(__file__).resolve().parent
MARKER = "-- query: "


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
    """Collect the marked queries of every practice file in this folder into one dictionary."""
    queries: dict[str, str] = {}
    for path in sorted(FOLDER.glob("practice_*.sql")):
        queries.update(read_named_queries(path))
    return queries


def median_ms(conn, sql: str, runs: int) -> float:
    """Run `sql` once to warm up, then `runs` times; return the median time in milliseconds.

    fetchall() reads the whole answer, so the time includes sending the rows to Python.
    """
    times = []
    for run in range(runs + 1):
        start = time.perf_counter()  # a clock for measuring short times precisely
        cursor = conn.execute(sql)
        if cursor.description is not None:  # None: a command such as CALL, with no rows
            cursor.fetchall()
        if run > 0:  # run 0 is the warm-up run, not counted
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def plan(conn, sql: str) -> list[str]:
    """Return PostgreSQL's plan for `sql` as a list of lines, without running the query.

    COSTS OFF leaves out the estimated costs, so that two plans compare by their steps only.
    """
    return [row[0] for row in conn.execute(f"EXPLAIN (COSTS OFF) {sql}").fetchall()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timed runs of a fast query")
    parser.add_argument("--slow-runs", type=int, default=3, help="timed runs of the slow one")
    args = parser.parse_args()

    # Step 1: the queries, read from the practice files.
    q = all_queries()

    # autocommit=True: every statement is its own transaction, as when you type it in psql.
    with connect(autocommit=True) as conn:
        # Step 2: a correlated subquery against counting once with GROUP BY.
        print(f"Medians of {args.runs} runs ({args.slow_runs} for the correlated subquery):")
        slow = median_ms(conn, q["correlated_per_seller"], args.slow_runs)
        fast = median_ms(conn, q["grouped_per_seller"], args.runs)
        print(f"  correlated subquery, sellers with 100 items  {slow:10.1f} ms")
        print(f"  the same with GROUP BY, counted once         {fast:10.1f} ms")
        print(f"  the correlated one is {slow / fast:,.0f} times slower")
        # A correlated subquery that the primary key's index helps, against GROUP BY.
        indexed = median_ms(conn, q["correlated_per_order"], args.runs)
        grouped = median_ms(conn, q["grouped_per_order"], args.runs)
        print(f"  correlated, helped by an index (per order)   {indexed:10.1f} ms")
        print(f"  the same with GROUP BY                       {grouped:10.1f} ms")

        # Step 2 again: the long question as CTEs and as nested subqueries.
        cte = median_ms(conn, q["long_cte"], args.runs)
        nested = median_ms(conn, q["long_nested"], args.runs)
        print(f"  long question, five named steps (CTEs)       {cte:10.1f} ms")
        print(f"  long question, nested subqueries             {nested:10.1f} ms")
        # The same CTEs, but step 1 marked NOT MATERIALIZED: "do not store this step, copy its
        # query into every place that reads it", as the nested version does.
        inlined_sql = q["long_cte"].replace(
            "item_categories AS (", "item_categories AS NOT MATERIALIZED ("
        )
        inlined = median_ms(conn, inlined_sql, args.runs)
        print(f"  long question, CTEs, step 1 NOT MATERIALIZED {inlined:10.1f} ms")

        # Step 3: are the plans the same?
        once = plan(conn, q["per_order_cte"]) == plan(conn, q["per_order_subquery"])
        long_same = plan(conn, q["long_cte"]) == plan(conn, q["long_nested"])
        print("Plans:")
        print(f"  CTE used once = subquery in FROM?            {once}")
        print(f"  long question: CTE plan = nested plan?       {long_same}")
        inlined_same = plan(conn, inlined_sql) == plan(conn, q["long_nested"])
        print(f"  NOT MATERIALIZED plan = nested plan?         {inlined_same}")
        cte_scans = sum("CTE Scan" in line for line in plan(conn, q["long_cte"]))
        print(f"  steps that read a stored CTE ('CTE Scan')    {cte_scans}")

        # Step 4: a plain view against the materialized view of the same query. The plain view
        # is TEMP: it disappears when this connection closes.
        definition = conn.execute("SELECT pg_get_viewdef('department_sales')").fetchone()[0]
        conn.execute(f"CREATE OR REPLACE TEMP VIEW department_sales_live AS {definition}")
        live = median_ms(conn, "SELECT * FROM department_sales_live", args.runs)
        stored = median_ms(conn, "SELECT * FROM department_sales", args.runs)
        refresh = median_ms(conn, "CALL refresh_shop_summaries()", args.runs)
        print(f"Medians of {args.runs} runs:")
        print(f"  read the plain view (runs the query)         {live:10.1f} ms")
        print(f"  read the materialized view (7 stored rows)   {stored:10.2f} ms")
        print(f"  refresh the materialized view                {refresh:10.1f} ms")


if __name__ == "__main__":
    main()
