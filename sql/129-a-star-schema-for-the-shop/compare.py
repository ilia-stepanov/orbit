"""Ask each business question of the shop's tables and of the star schema, and compare.

How to run it, from the project folder (~/orbit), after `uv run python -m orbit.star.build`
(and, for the snowflake pair, after category_tree.sql of 'CTEs, subqueries and views'):

    uv run python sql/129-a-star-schema-for-the-shop/compare.py
    uv run python sql/129-a-star-schema-for-the-shop/compare.py --runs 11
    uv run python sql/129-a-star-schema-for-the-shop/compare.py --explain q2

It only reads (the snowflake's tables are temporary and vanish with the connection). It takes
about half a minute.

What this script does:
    1. It reads the queries marked "-- query: name" from questions.sql and snowflake.sql in this
       folder. They come in pairs: q1_shop and q1_star ask the same question, one of the
       shop's tables and one of the star schema (q5: the snowflake and the flat table).
    2. For each pair, it checks that both give exactly the same rows, in the same order.
    3. It counts, for each query, its joins and its lines (without comments and empty lines).
    4. It runs each query once to warm up (the first run brings the tables into memory), then
       --runs more times, and prints the median time.
    5. With --explain q2, it prints the plan of both queries of pair q2 instead, as
       EXPLAIN (ANALYZE, BUFFERS) shows it.

Words used below:
    median            the middle value of the sorted times: of 12, 13 and 40 ms it is 13. One
                      slow run (another program was busy) does not move it. Others share this
                      server, so medians are the fair number.
    EXPLAIN ANALYZE   PostgreSQL runs the query and shows the plan it followed, with the real
                      time and rows of every step ('Indexes and query plans')
    BUFFERS           adds how many 8 kB pages each step read: "shared hit" from PostgreSQL's
                      memory, "read" from the disk or the operating system's cache
"""

import argparse
import re
import statistics
import time
from pathlib import Path

FOLDER = Path(__file__).resolve().parent
MARKER = "-- query: "
SETUP = re.compile(r"-- setup: start\n(.*?)-- setup: end", re.DOTALL)
PAIRS = ("q1", "q2", "q3", "q4", "q5")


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


def setup_sql(path: Path) -> str:
    """The part of a SQL file between "-- setup: start" and "-- setup: end" ('' if none)."""
    match = SETUP.search(path.read_text())
    return match.group(1) if match else ""


def count_joins(query: str) -> int:
    """How many joins a query has: the word JOIN, alone or in LEFT JOIN and the like."""
    return len(re.findall(r"\bJOIN\b", query, flags=re.IGNORECASE))


def count_lines(query: str) -> int:
    """How many lines of SQL a query has, without empty lines and lines that are only comments."""
    return sum(
        1 for line in query.splitlines() if line.strip() and not line.strip().startswith("--")
    )


def median_ms(conn, query: str, runs: int) -> float:
    """Run a query once to warm up, then `runs` times; return the median time in milliseconds."""
    conn.execute(query).fetchall()
    times = []
    for _ in range(runs):
        started = time.perf_counter()
        conn.execute(query).fetchall()
        times.append((time.perf_counter() - started) * 1000)
    return statistics.median(times)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare the shop's tables with the star.")
    parser.add_argument("--runs", type=int, default=7, help="timed runs per query (default 7)")
    parser.add_argument("--explain", metavar="PAIR", help="print the plans of one pair, e.g. q2")
    args = parser.parse_args()

    from orbit.data.shop_db import connect  # here, so that the tests can import this file

    queries = read_named_queries(FOLDER / "questions.sql")
    queries.update(read_named_queries(FOLDER / "snowflake.sql"))
    with connect(autocommit=True) as conn:  # autocommit: every query on its own, nothing held
        has_tree = conn.execute(
            "SELECT to_regclass('public.category_tree') IS NOT NULL"
        ).fetchone()[0]
        pairs = [p for p in PAIRS if p != "q5" or has_tree]
        if has_tree:
            conn.execute(setup_sql(FOLDER / "snowflake.sql"))  # the temporary snowflake tables
        else:
            print("No table category_tree: the snowflake pair q5 is skipped.\n")

        if args.explain:
            for name, query in queries.items():
                if name.startswith(args.explain + "_") and name != "q4_trap":
                    print(f"===== {name} =====")
                    plan = conn.execute("EXPLAIN (ANALYZE, BUFFERS) " + query).fetchall()
                    print("\n".join(row[0] for row in plan), "\n")
            return

        print(f"{'query':<14}{'rows':>6}{'joins':>7}{'lines':>7}{'median ms':>11}   same answer?")
        for pair in pairs:
            left, right = (n for n in queries if n.startswith(pair + "_") and n != "q4_trap")
            answers = {}
            for name in (left, right):
                query = queries[name]
                answers[name] = conn.execute(query).fetchall()
                ms = median_ms(conn, query, args.runs)
                print(
                    f"{name:<14}{len(answers[name]):>6}{count_joins(query):>7}"
                    f"{count_lines(query):>7}{ms:>11.1f}",
                    end="",
                )
                print("" if name == left else f"   {answers[left] == answers[right]}")
        trap = conn.execute(queries["q4_trap"]).fetchone()
        print(f"\nq4 with order_payments joined directly: revenue {trap[0]:,} on {trap[1]:,} rows")


if __name__ == "__main__":
    main()
