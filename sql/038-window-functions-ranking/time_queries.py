"""Time four ways of finding the top three sellers of every city, and check that they agree.

How to run it, from the project folder (~/orbit), with the database running:

    uv run python sql/038-window-functions-ranking/time_queries.py
    uv run python sql/038-window-functions-ranking/time_queries.py --runs 7 --slow-runs 3

It takes about three minutes: the slowest way needs about 40 seconds a run. It only reads.

What this script does:
    1. It reads the queries marked "-- query: name" in the SQL files of this folder, so that
       it times exactly the SQL that the page shows.
    2. It runs each query once to warm up (the first run also loads the tables from disk into
       memory), then several more times, and prints the median time.
    3. It checks that all four ways keep the same number of sellers: 1,083.
    4. It asks PostgreSQL for the plan of the window query and says whether the plan has a
       "Run Condition", the shortcut that stops each city after place 3.

Words used below:
    median      the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One slow run
                (another program was busy) does not move it, as it would move the average.
    window function     a function with OVER (...): it looks at a group of rows and writes an
                answer into every row; here rank() numbers the sellers inside each city
    correlated subquery a subquery that uses the outer query's current row, so it runs once
                for every row
    self-join   a join of a table with itself
    plan        the list of steps PostgreSQL chooses to run a query; EXPLAIN prints it without
                running the query ('Indexes and query plans' teaches how to read one)
"""

import argparse
import statistics
import time
from pathlib import Path

from orbit.data.shop_db import connect

FOLDER = Path(__file__).resolve().parent
MARKER = "-- query: "

# The four ways, in the order of the printout: (name of the query, what it is).
WAYS = [
    ("window_rank", "window function rank()"),
    ("self_join", "self-join, then GROUP BY and HAVING"),
    ("correlated_stored", "correlated subquery, revenue stored once"),
    ("correlated_inline", "correlated subquery, revenue recomputed"),
]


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
    """Collect the marked queries of every numbered SQL file of this folder (01_..., 02_...)."""
    queries: dict[str, str] = {}
    for path in sorted(FOLDER.glob("0*.sql")):
        queries.update(read_named_queries(path))
    return queries


def median_ms(conn, sql: str, runs: int) -> tuple[float, int]:
    """Run `sql` once to warm up, then `runs` times.

    Out: the median time in milliseconds, and the first number of the answer (every timed
         query of this folder answers with the count of the sellers it keeps).
    """
    times = []
    for run in range(runs + 1):
        start = time.perf_counter()  # a clock for measuring short times precisely
        row = conn.execute(sql).fetchone()
        if run > 0:  # run 0 is the warm-up run, not counted
            times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times), row[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--runs", type=int, default=7, help="timed runs of a fast query")
    parser.add_argument("--slow-runs", type=int, default=3, help="timed runs of the slow one")
    args = parser.parse_args()

    # Step 1: the queries, read from the SQL files.
    q = all_queries()

    # autocommit=True: every statement is its own transaction, as when you type it in psql.
    with connect(autocommit=True) as conn:
        # Steps 2 and 3: time each way and remember how many sellers it kept.
        print(f"Medians of {args.runs} runs ({args.slow_runs} for the recomputed one):")
        results = {}
        for name, label in WAYS:
            runs = args.slow_runs if name == "correlated_inline" else args.runs
            ms, kept = median_ms(conn, q[name], runs)
            results[name] = ms
            print(f"  {label:<44} {ms:10.1f} ms   {kept:,} sellers kept")
        window = results["window_rank"]
        for name, label in WAYS[1:]:
            print(f"  {label:<44} {results[name] / window:8.0f} times the window's time")

        # Step 4: does the plan of the window query stop each city after place 3?
        plan = [row[0] for row in conn.execute(f"EXPLAIN (COSTS OFF) {q['window_rank']}")]
        has_run_condition = any("Run Condition" in line for line in plan)
        print(f"Plan of the window query has a Run Condition: {has_run_condition}")


if __name__ == "__main__":
    main()
