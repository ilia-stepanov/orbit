"""Orbit's heavy reports, answered by DuckDB on the lake's Parquet files ('Row store or column store?').

Before this module, a report such as "revenue per month of 2017" was a query to PostgreSQL, the
database the shop itself runs on. PostgreSQL stores a table row by row, so a sum over one column
reads every whole row. The lake now holds the same data as Parquet files, stored column by
column, and DuckDB answers the reports from them, reading only the columns a report names.
PostgreSQL keeps serving the shop: single orders, payments, lookups by key.

How to run it, from the project folder (~/orbit), once the lake has Parquet files:

    # Fill the lake first (once): every past day of the shop, and the month of rides.
    uv run python -m orbit.pipelines.orders_pipeline backfill 2016-09-01 2018-10-31
    uv run python -m orbit.pipelines.rides_stream to-parquet

    # The reports.
    uv run python -m orbit.pipelines.reports revenue 2017          # revenue per month of 2017
    uv run python -m orbit.pipelines.reports rides-by-day 2019-01  # trips and money per day
    uv run python -m orbit.pipelines.reports top-zones 2019-01     # the ten busiest pickup zones
    uv run python -m orbit.pipelines.reports sql "SELECT count(*) FROM rides"   # any question

    # Add --profile to any of them: how long DuckDB took, how many bytes it read from the files,
    # how many files and row groups it read.
    uv run python -m orbit.pipelines.reports revenue 2017 --profile

Other code of Orbit uses it like this:

    from orbit.pipelines import reports
    con = reports.connect()                      # DuckDB, with the views orders and rides
    for month, items, revenue in reports.revenue_by_month(con, 2017):
        print(month, items, revenue)

What connect() does:
    1. Starts DuckDB inside this Python process, with a database that lives only in memory
       (nothing is written to disk; the data stays in the Parquet files).
    2. Creates three views (a view is a saved query that can be used like a table):
         orders  every file data/lake/orders/day=*/orders.parquet, plus a column "day" (a DATE)
                 taken from the folder's name: one row per item of an order
         rides   every file data/lake/rides/month=*/rides.parquet, plus a column "month" (text,
                 such as "2019-01"): one row per taxi trip
         zones   data/raw/taxi/taxi_zone_lookup.csv: zone number -> borough and zone name
       A view whose files do not exist yet is left out, so the reports that do not need it
       still work.

Words used below:
    DuckDB           a database that runs inside your own program (no server to start), made
                     for analytical questions; it reads Parquet and CSV files directly, stores
                     and processes data column by column, and works on batches of values at a
                     time ("vectorized"). Added to pyproject.toml for this phase.
    Parquet          a file format that stores a table column by column, with types and
                     compression ('File formats', 'Inside a Parquet file')
    hive partitioning  folders named name=value (day=2018-08-01); DuckDB turns each name into a
                     column, and skips the folders a filter on that column rules out
    partition pruning  skipping whole folders (or tables) that cannot hold a matching row
    projection       reading only the columns a query names
    row group        a block of rows inside a Parquet file; its footer notes the smallest and
                     largest value of every column per block, so a reader can skip blocks
    profile          DuckDB's report of what a query did: time, bytes read, files, row groups
"""

import argparse
import json
import sys
import tempfile
import time
from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb

# The project folder (~/orbit): this file is src/orbit/pipelines/reports.py.
PROJECT = Path(__file__).resolve().parents[3]
LAKE = PROJECT / "data" / "lake"
ZONES_FILE = PROJECT / "data" / "raw" / "taxi" / "taxi_zone_lookup.csv"

# The files of each view, inside the lake, and the type of its partition column. A pattern with
# * matches every folder; the temporary files of a run that is writing (.orders.parquet.tmp-...)
# do not end in .parquet, so a report never reads half a file.
VIEWS = {
    "orders": ("orders/day=*/orders.parquet", "day", "DATE"),
    "rides": ("rides/month=*/rides.parquet", "month", "VARCHAR"),
}

# The reports, as SQL. {first} and {last} are filled in with dates by the functions below
# (never with text typed by a user). The filter on the partition column (day, month) lets
# DuckDB skip every folder outside the range before it opens a single file.
REVENUE_SQL = """
SELECT strftime(day, '%Y-%m') AS month,   -- 2017-01, 2017-02, ...
       count(*)               AS items,   -- items sold (one row per item)
       sum(item_total)        AS revenue  -- price + freight, exact decimals
FROM orders
WHERE day >= DATE '{first}' AND day < DATE '{last}'
GROUP BY month
ORDER BY month
"""

RIDES_BY_DAY_SQL = """
SELECT CAST(tpep_pickup_datetime AS DATE) AS day,
       count(*)                          AS trips,
       sum(total_amount)                 AS paid   -- dollars, exact decimals
FROM rides
WHERE month = '{month}'
GROUP BY day
ORDER BY day
"""

TOP_ZONES_SQL = """
SELECT r.PULocationID AS zone,
       z.Borough      AS borough,
       z.Zone         AS name,
       count(*)       AS pickups
FROM rides AS r
LEFT JOIN zones AS z ON z.LocationID = r.PULocationID   -- the zone's name, if known
WHERE r.month = '{month}'
GROUP BY ALL                                             -- every column that is not a count
ORDER BY pickups DESC, zone
LIMIT {n}
"""


def _quote(text: str) -> str:
    """Write a text as an SQL string literal: in quotes, with every quote inside doubled."""
    return "'" + text.replace("'", "''") + "'"


def connect(lake: Path = LAKE, zones_file: Path = ZONES_FILE, threads: int | None = None):
    """Start DuckDB in memory, with the views orders, rides and zones over the lake's files.

    In:  the lake folder; the zone list; threads: how many processor threads DuckDB may use
         (None: its default, one per processor thread of the machine).
    Out: an open DuckDB connection (duckdb.DuckDBPyConnection). Close it with .close(), or
         use it in a `with` block.
    """
    con = duckdb.connect()  # no file name: a database in memory, gone when the process ends
    if threads is not None:
        con.execute(f"SET threads = {int(threads)}")
    for view, (pattern, column, kind) in VIEWS.items():
        if not any(lake.glob(pattern)):  # no file yet: leave the view out
            continue
        files = _quote((lake / pattern).as_posix())
        # read_parquet with a pattern reads every matching file as one table.
        # hive_partitioning: add the column named in the folders (day=..., month=...);
        # hive_types: its type, instead of letting DuckDB guess it from the names.
        con.execute(
            f"CREATE VIEW {view} AS SELECT * FROM read_parquet({files}, "
            f"hive_partitioning = true, hive_types = {{'{column}': {kind}}})"
        )
    if zones_file.exists():
        con.execute(f"CREATE VIEW zones AS SELECT * FROM read_csv({_quote(zones_file.as_posix())})")
    return con


def revenue_by_month(con, year: int) -> list[tuple[str, int, Decimal]]:
    """Revenue per month of one year, from the view orders.

    In:  a connection from connect(); the year, such as 2017.
    Out: [("2017-01", 955, Decimal("137188.49")), ...]: month, items sold, sum of item_total.
    """
    sql = REVENUE_SQL.format(first=date(year, 1, 1), last=date(year + 1, 1, 1))
    return con.sql(sql).fetchall()


def _month(month: str) -> str:
    """Check that a month is written YYYY-MM (it goes into the SQL text); return it."""
    date.fromisoformat(f"{month}-01")  # raises ValueError for anything else
    return month


def rides_by_day(con, month: str) -> list[tuple[date, int, Decimal]]:
    """Trips and money paid per day of one month, from the view rides.

    In:  a connection; the month, such as "2019-01".
    Out: [(date(2019, 1, 1), 189195, Decimal("3214838.88")), ...]: day, trips, sum of
         total_amount.
    """
    return con.sql(RIDES_BY_DAY_SQL.format(month=_month(month))).fetchall()


def top_zones(con, month: str, n: int = 10) -> list[tuple[int, str, str, int]]:
    """The n busiest pickup zones of one month, with their names.

    In:  a connection (with the view zones for the names; without it the query fails); the
         month; how many zones.
    Out: [(237, "Manhattan", "Upper East Side South", 332541), ...].
    """
    return con.sql(TOP_ZONES_SQL.format(month=_month(month), n=int(n))).fetchall()


def profile(con, sql: str) -> dict:
    """Run a query with DuckDB's profiler on, and return what it measured.

    In:  a connection; the SQL text.
    Out: {"seconds": time of the query inside DuckDB, "bytes_read": bytes read from the files,
          "files": files read, "row_groups": row groups read, "row_groups_total": row groups
          the query could have read, "rows": rows of the answer}.
    The profiler writes its report as JSON (a text format for nested data) into a temporary
    file, which is read and deleted here.
    """
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "profile.json"
        con.execute("SET enable_profiling = 'json'")
        con.execute(f"SET profiling_output = {_quote(out.as_posix())}")
        try:
            rows = con.sql(sql).fetchall()
        finally:
            con.execute("SET enable_profiling = 'no_output'")  # keep counting, write nothing
            con.execute("RESET profiling_output")
        report = json.loads(out.read_text(encoding="utf-8"))
    files = 0
    stack = list(report.get("operator", []))
    while stack:  # walk the tree of steps; the scans of Parquet files name their files
        step = stack.pop()
        files += int(step.get("extra_info", {}).get("Total Files Read", 0) or 0)
        stack.extend(step.get("children", []))
    query = report["query"]
    return {
        "seconds": query["total_time"],
        "bytes_read": report["io"]["total_bytes_read"],
        "files": files,
        "row_groups": query["total_row_groups_scanned"],
        "row_groups_total": query["total_row_groups_to_scan"],
        "rows": len(rows),
    }


def format_table(columns: list[str], rows: list[tuple]) -> str:
    """Write rows as a plain text table with a header, numbers aligned to the right.

    In:  the column names, the rows. Out: the lines of the table, joined with line breaks.
    Whole numbers get thousands separators (332,541); other values are written as they are.
    """

    def text(value) -> str:
        if isinstance(value, bool) or value is None:
            return str(value)
        if isinstance(value, int):
            return f"{value:,}"
        if isinstance(value, Decimal):
            return f"{value:,.2f}"
        return str(value)

    cells = [[text(value) for value in row] for row in rows]
    widths = [max([len(name), *(len(row[i]) for row in cells)]) for i, name in enumerate(columns)]
    numeric = [
        all(isinstance(row[i], (int, float, Decimal)) for row in rows) if rows else False
        for i in range(len(columns))
    ]

    def line(values: list[str]) -> str:
        return "  ".join(
            value.rjust(width) if right else value.ljust(width)
            for value, width, right in zip(values, widths, numeric, strict=True)
        ).rstrip()

    return "\n".join(
        [line(columns), line(["-" * width for width in widths])] + [line(row) for row in cells]
    )


def main(argv: list[str] | None = None) -> int:
    """The command line: revenue YEAR, rides-by-day MONTH, top-zones MONTH, or sql QUERY.

    Prints the answer as a table and the time it took. With --profile, also what DuckDB read.
    Returns the exit code: 0 when it worked, 1 when the lake lacks the files the report needs
    or the SQL is wrong.
    """
    # The options every report takes, written after the report's name: revenue 2017 --profile.
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--lake", type=Path, default=LAKE)
    common.add_argument("--threads", type=int, help="processor threads for DuckDB")
    common.add_argument("--profile", action="store_true", help="also print what DuckDB read")
    parser = argparse.ArgumentParser(description="Orbit's reports, by DuckDB on the lake.")
    commands = parser.add_subparsers(dest="command", required=True)

    def report(name: str, text: str) -> argparse.ArgumentParser:
        return commands.add_parser(name, help=text, parents=[common])

    report("revenue", "revenue per month of one year (orders)").add_argument("year", type=int)
    report("rides-by-day", "trips and money per day of one month").add_argument(
        "month", help="such as 2019-01"
    )
    top = report("top-zones", "the busiest pickup zones of one month")
    top.add_argument("month")
    top.add_argument("--n", type=int, default=10)
    report("sql", "any SQL over the views orders, rides, zones").add_argument("query")
    args = parser.parse_args(argv)

    if args.command == "revenue":
        sql = REVENUE_SQL.format(first=date(args.year, 1, 1), last=date(args.year + 1, 1, 1))
    elif args.command == "rides-by-day":
        sql = RIDES_BY_DAY_SQL.format(month=_month(args.month))
    elif args.command == "top-zones":
        sql = TOP_ZONES_SQL.format(month=_month(args.month), n=args.n)
    else:
        sql = args.query

    with connect(args.lake, threads=args.threads) as con:
        try:
            started = time.perf_counter()
            result = con.sql(sql)
            columns, rows = result.columns, result.fetchall()
            seconds = time.perf_counter() - started
            measured = profile(con, sql) if args.profile else None
        except duckdb.Error as error:  # a missing view (no files yet), a typo in the SQL
            print(f"report failed: {error}", file=sys.stderr)
            return 1
    print(format_table(columns, rows))
    print(f"({len(rows)} rows in {seconds * 1000:.1f} ms)")
    if measured:
        print(
            f"profile: {measured['seconds'] * 1000:.1f} ms inside DuckDB, "
            f"{measured['bytes_read']:,} bytes read, {measured['files']} files, "
            f"row groups {measured['row_groups']} of {measured['row_groups_total']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
