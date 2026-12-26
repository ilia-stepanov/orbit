"""Row store against column store: the same questions to PostgreSQL and to DuckDB on Parquet.

Iteration 'Row store or column store?'. Run from the project folder (~/orbit), with the
database container running and the lake filled (practice steps 1 and 2 of the page):

    uv run python labs/088-row-store-or-column-store/measure.py            # every part
    uv run python labs/088-row-store-or-column-store/measure.py --part shop
    uv run python labs/088-row-store-or-column-store/measure.py --part rides --runs 3

Parts "shop" and "point" take a few seconds. Part "rides" loads the month of rides into a new
table of PostgreSQL the first time (about 20 seconds, 1.1 GB in the database), then measures.

What the script does:
    1. Part "shop": the heavy question "revenue per month of 2017".
       a. PostgreSQL, on the shop's tables orders and order_items: the size of the tables
          (pages of 8 kB, bytes per row), the pages the query reads (EXPLAIN (ANALYZE,
          BUFFERS)), and the time (median of --runs).
       b. DuckDB on the lake's Parquet files, one file per day (data/lake/orders/day=*/):
          bytes read, files read, time.
       c. DuckDB on the same rows in ONE Parquet file (written into --work), to see what
          hundreds of small files cost.
       d. Checks that all three give the same twelve answers, to the cent.
    2. Part "rides": the heavy question "trips and money per day of January 2019" over
       7,688,947 rides.
       a. PostgreSQL: the rides in a table lab088_rides (loaded once from the lake's CSV file
          with COPY), read with 2 helper processes (PostgreSQL's default) and with none.
       b. DuckDB on data/lake/rides/month=2019-01/rides.parquet, with all processor threads
          and with one thread; and once more after asking Linux to forget the file from its
          memory cache (a "cold" read from the disk).
       c. Checks that both give the same 31 answers.
    3. Part "point": the shop's own kind of work.
       a. Find one item by its key (order_id, order_item_id): PostgreSQL with its primary-key
          index, against DuckDB on the lake (no index: it must look through the column).
       b. Add one item: one INSERT and COMMIT in PostgreSQL (into a copy of order_items,
          lab088_items), one INSERT in a DuckDB database file, and "rewrite the day's Parquet
          file with one more row", which is how a lake adds a row.
    Every time is the median of several runs, because other programs share the server, and
    the files are in the operating system's memory cache unless the line says "cold".

What it leaves behind (the page says how to remove it):
    PostgreSQL: the tables lab088_rides (1.1 GB) and lab088_items, in the database that
    connect() opens (POSTGRES_DB in .env or the shell; normally orbit).
    Files: --work (default data/labs/088-row-store-or-column-store/, git-ignored).

Words used below:
    row store       a table kept row by row: all values of one row side by side (PostgreSQL)
    column store    a table kept column by column: all values of one column side by side
                    (Parquet, DuckDB)
    page            PostgreSQL's unit of storage: 8 kB; it always reads whole pages
    shared hit/read a page found in PostgreSQL's own memory (hit), or asked from the operating
                    system (read), which may have it in its own memory cache
    EXPLAIN (ANALYZE, BUFFERS)   PostgreSQL runs the query and reports its steps, rows, time
                    and the pages each step touched ('Indexes and query plans')
    profile         DuckDB's report of a query: time, bytes read from files, files, row groups
                    (orbit.pipelines.reports.profile)
    median          the middle value of the sorted times: one slow run does not move it
    posix_fadvise   a request to Linux about a file; POSIX_FADV_DONTNEED says "drop this file's
                    pages from your memory cache", so that the next read comes from the disk
"""

import argparse
import csv
import json
import os
import random
import statistics
import time
from datetime import date
from pathlib import Path

import duckdb

from orbit.data.shop_db import connect
from orbit.pipelines import orders_pipeline, reports, rides_stream

LAKE = reports.LAKE
WORK = Path("data/labs/088-row-store-or-column-store")
RIDES_CSV = LAKE / "rides" / "rides_2019-01.csv"  # the lake's month, sorted by pickup time

# The heavy question of the shop, asked to PostgreSQL. The shop keeps orders and their items in
# two tables, so the question needs a join; the lake keeps them joined already (one row per
# item with its order's purchase time), so DuckDB's version (reports.REVENUE_SQL) needs none.
SHOP_SQL = """
SELECT to_char(o.order_purchase_timestamp, 'YYYY-MM') AS month,
       count(*)                                     AS items,
       sum(i.price + i.freight_value)               AS revenue
FROM orders AS o
JOIN order_items AS i USING (order_id)
WHERE o.order_purchase_timestamp >= '2017-01-01' AND o.order_purchase_timestamp < '2018-01-01'
GROUP BY month
ORDER BY month
"""

RIDES_TABLE_SQL = """
CREATE TABLE lab088_rides (
    vendorid integer, tpep_pickup_datetime timestamp, tpep_dropoff_datetime timestamp,
    passenger_count integer, trip_distance double precision, ratecodeid integer,
    store_and_fwd_flag text, pulocationid integer, dolocationid integer, payment_type integer,
    fare_amount numeric(10,2), extra numeric(10,2), mta_tax numeric(10,2),
    tip_amount numeric(10,2), tolls_amount numeric(10,2), improvement_surcharge numeric(10,2),
    total_amount numeric(10,2), congestion_surcharge numeric(10,2), airport_fee numeric(10,2)
)
"""

RIDES_PG_SQL = """
SELECT tpep_pickup_datetime::date AS day, count(*) AS trips, sum(total_amount) AS paid
FROM lab088_rides
GROUP BY day
ORDER BY day
"""


def median_ms(action, runs: int) -> float:
    """Run action() `runs` times; return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()
        action()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def pg_plan(conn, sql: str) -> dict:
    """Run EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) and add up what the scans read.

    Out: {"ms": execution time, "pages": shared hit + read pages of all scans,
          "hit": ..., "read": ..., "workers": helper processes launched}.
    """
    plan = conn.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) {sql}").fetchone()[0][0]
    hit = read = workers = 0
    stack = [plan["Plan"]]
    while stack:  # walk the tree of steps
        step = stack.pop()
        if "Scan" in step["Node Type"]:  # Seq Scan, Parallel Seq Scan, Index Scan ...
            hit += step.get("Shared Hit Blocks", 0)
            read += step.get("Shared Read Blocks", 0)
        workers = max(workers, step.get("Workers Launched", 0))
        stack.extend(step.get("Plans", []))
    return {
        "ms": plan["Execution Time"],
        "pages": hit + read,
        "hit": hit,
        "read": read,
        "workers": workers,
    }


def pg_table(conn, table: str) -> dict:
    """Size facts of a table: rows, pages of 8 kB, megabytes, average bytes per row."""
    rows, pages, size, row_bytes = conn.execute(
        f"SELECT (SELECT count(*) FROM {table}), pg_relation_size('{table}') / 8192, "
        f"pg_relation_size('{table}'), (SELECT avg(pg_column_size(t.*)) FROM {table} AS t)"
    ).fetchone()
    return {"rows": rows, "pages": pages, "mb": size / 1e6, "row_bytes": float(row_bytes)}


def show(title: str, rows: list[tuple]) -> None:
    """Print a small table of results with a title."""
    print(f"\n{title}")
    columns = ["what", "median ms", "read", "note"]
    print(reports.format_table(columns, rows))


def part_shop(lake: Path, work: Path, runs: int) -> dict:
    """Revenue per month of 2017: PostgreSQL against DuckDB (day files, one file)."""
    out = {}
    with connect() as conn:
        out["pg_orders"] = pg_table(conn, "orders")
        out["pg_items"] = pg_table(conn, "order_items")
        out["pg_plan"] = pg_plan(conn, SHOP_SQL)
        # prepare=False: psycopg turns a query it has run 5 times into a prepared statement
        # whose plan PostgreSQL keeps; a setting changed later (such as the number of helper
        # processes in part "rides") would then not reach that kept plan.
        pg_answer = conn.execute(SHOP_SQL, prepare=False).fetchall()
        out["pg_ms"] = median_ms(lambda: conn.execute(SHOP_SQL, prepare=False).fetchall(), runs)

    con = reports.connect(lake)
    first = time.perf_counter()
    lake_answer = reports.revenue_by_month(con, 2017)  # the first query of a new connection
    out["duck_first_ms"] = (time.perf_counter() - first) * 1000
    out["duck_ms"] = median_ms(lambda: reports.revenue_by_month(con, 2017), runs)
    out["duck_profile"] = reports.profile(
        con, reports.REVENUE_SQL.format(first="2017-01-01", last="2018-01-01")
    )

    # The same rows in ONE file: DuckDB copies its view into a single Parquet file.
    work.mkdir(parents=True, exist_ok=True)
    one = work / "shop_items.parquet"
    con.execute(
        f"COPY (SELECT * FROM orders ORDER BY day) TO '{one}' (FORMAT parquet, COMPRESSION zstd)"
    )
    single = duckdb.connect()
    single.execute(f"CREATE VIEW orders AS SELECT * FROM read_parquet('{one}')")
    sql = reports.REVENUE_SQL.format(first="2017-01-01", last="2018-01-01")
    one_answer = single.sql(sql).fetchall()
    out["one_ms"] = median_ms(lambda: single.sql(sql).fetchall(), runs)
    out["one_profile"] = reports.profile(single, sql)
    out["one_bytes"] = one.stat().st_size
    out["lake_parquet_bytes"] = sum(
        p.stat().st_size for p in lake.glob("orders/day=*/orders.parquet")
    )
    out["same_answers"] = [tuple(r) for r in pg_answer] == lake_answer == one_answer
    out["items_2017"] = sum(r[1] for r in lake_answer)
    out["revenue_2017"] = str(sum(r[2] for r in lake_answer))

    o, i, plan = out["pg_orders"], out["pg_items"], out["pg_plan"]
    print(
        f"PostgreSQL tables: orders {o['rows']:,} rows in {o['pages']:,} pages "
        f"({o['mb']:.1f} MB, {o['row_bytes']:.0f} bytes a row); order_items {i['rows']:,} rows "
        f"in {i['pages']:,} pages ({i['mb']:.1f} MB, {i['row_bytes']:.0f} bytes a row)"
    )
    show(
        f"Revenue per month of 2017 ({out['items_2017']:,} items, {out['revenue_2017']} reais; "
        f"same answers everywhere: {out['same_answers']})",
        [
            ("PostgreSQL, orders JOIN order_items", round(out["pg_ms"], 1),
             f"{plan['pages']:,} pages = {plan['pages'] * 8192 / 1e6:.1f} MB",
             f"EXPLAIN ANALYZE {plan['ms']:.1f} ms, hit {plan['hit']:,} read {plan['read']:,}"),
            ("DuckDB, lake: one Parquet file per day", round(out["duck_ms"], 1),
             f"{out['duck_profile']['bytes_read'] / 1e6:.1f} MB",
             f"{out['duck_profile']['files']} files; first query {out['duck_first_ms']:.0f} ms"),
            ("DuckDB, the same rows in one file", round(out["one_ms"], 1),
             f"{out['one_profile']['bytes_read'] / 1e6:.2f} MB",
             (f"file {out['one_bytes'] / 1e6:.1f} MB (day files together "
              f"{out['lake_parquet_bytes'] / 1e6:.1f} MB)")),
        ],
    )  # fmt: skip
    return out


def load_rides(conn) -> float:
    """Create lab088_rides and fill it from the lake's CSV month with COPY. Out: seconds."""
    start = time.perf_counter()
    conn.execute(RIDES_TABLE_SQL)
    copy_sql = "COPY lab088_rides FROM STDIN (FORMAT csv, HEADER true)"
    with conn.cursor() as cursor, cursor.copy(copy_sql) as copy, RIDES_CSV.open("rb") as file:
        while block := file.read(1 << 20):  # 1 MB at a time: the file is 695 MB
            copy.write(block)
    conn.commit()
    conn.execute("ANALYZE lab088_rides")  # statistics for the planner
    conn.commit()
    return time.perf_counter() - start


def forget_from_cache(path: Path) -> None:
    """Ask Linux to drop a file's pages from its memory cache (works for files we own)."""
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.posix_fadvise(descriptor, 0, 0, os.POSIX_FADV_DONTNEED)  # 0, 0: the whole file
    finally:
        os.close(descriptor)


def part_rides(lake: Path, runs: int) -> dict:
    """Trips and money per day of January 2019: PostgreSQL against DuckDB."""
    out = {}
    with connect() as conn:
        exists = conn.execute("SELECT to_regclass('lab088_rides') IS NOT NULL").fetchone()[0]
        if not exists:
            out["load_seconds"] = load_rides(conn)
            print(f"loaded lab088_rides in {out['load_seconds']:.0f} s")
        out["table"] = pg_table(conn, "lab088_rides")
        pg_answer = conn.execute(RIDES_PG_SQL, prepare=False).fetchall()
        out["plan"] = pg_plan(conn, RIDES_PG_SQL)
        out["pg_ms"] = median_ms(lambda: conn.execute(RIDES_PG_SQL, prepare=False).fetchall(), runs)
        conn.execute("SET max_parallel_workers_per_gather = 0")  # no helper processes
        out["plan_1"] = pg_plan(conn, RIDES_PG_SQL)
        out["pg_1_ms"] = median_ms(
            lambda: conn.execute(RIDES_PG_SQL, prepare=False).fetchall(), runs
        )
        conn.rollback()  # ends the transaction; the setting goes with the session anyway

    file = rides_stream.parquet_path(lake, "2019-01")
    sql = reports.RIDES_BY_DAY_SQL.format(month="2019-01")
    con = reports.connect(lake)
    duck_answer = reports.rides_by_day(con, "2019-01")
    out["duck_ms"] = median_ms(lambda: reports.rides_by_day(con, "2019-01"), runs)
    out["duck_profile"] = reports.profile(con, sql)
    out["threads"] = con.sql("SELECT current_setting('threads')").fetchall()[0][0]
    cold = []
    for _ in range(3):
        forget_from_cache(file)
        start = time.perf_counter()
        reports.rides_by_day(con, "2019-01")
        cold.append((time.perf_counter() - start) * 1000)
    out["duck_cold_ms"] = statistics.median(cold)
    one = reports.connect(lake, threads=1)
    out["duck_1_ms"] = median_ms(lambda: reports.rides_by_day(one, "2019-01"), runs)
    out["file_bytes"] = file.stat().st_size
    out["same_answers"] = [tuple(r) for r in pg_answer] == duck_answer

    t, plan, plan_1, prof = out["table"], out["plan"], out["plan_1"], out["duck_profile"]
    print(
        f"\nPostgreSQL table lab088_rides: {t['rows']:,} rows in {t['pages']:,} pages "
        f"({t['mb']:.0f} MB, {t['row_bytes']:.0f} bytes a row); Parquet file "
        f"{out['file_bytes'] / 1e6:.1f} MB"
    )
    show(
        f"Trips and money per day of January 2019 (same answers: {out['same_answers']})",
        [
            (f"PostgreSQL, {plan['workers']} helper processes", round(out["pg_ms"]),
             f"{plan['pages']:,} pages = {plan['pages'] * 8192 / 1e6:.0f} MB",
             f"EXPLAIN ANALYZE {plan['ms']:.0f} ms; hit {plan['hit']:,} read {plan['read']:,}"),
            (f"PostgreSQL, {plan_1['workers']} helper processes", round(out["pg_1_ms"]),
             f"{plan_1['pages']:,} pages", f"EXPLAIN ANALYZE {plan_1['ms']:.0f} ms"),
            (f"DuckDB, {out['threads']} threads", round(out["duck_ms"], 1),
             f"{prof['bytes_read'] / 1e6:.1f} MB",
             f"row groups {prof['row_groups']} of {prof['row_groups_total']}"),
            ("DuckDB, 1 thread", round(out["duck_1_ms"], 1), "the same", ""),
            ("DuckDB, cold (file dropped from the cache)", round(out["duck_cold_ms"], 1),
             "the same", "median of 3"),
        ],
    )  # fmt: skip
    print(
        f"ratios: PostgreSQL / DuckDB = {out['pg_ms'] / out['duck_ms']:.0f}x with defaults, "
        f"{out['pg_1_ms'] / out['duck_1_ms']:.0f}x on one processor each; bytes "
        f"{plan['pages'] * 8192 / prof['bytes_read']:.0f}x"
    )
    return out


def part_point(lake: Path, work: Path, runs: int) -> dict:
    """The shop's work: find one item by key, add one item. PostgreSQL against the lake."""
    out = {}
    rng = random.Random(88)
    with connect() as conn:
        keys = [
            row[0]
            for row in conn.execute(
                "SELECT order_id FROM order_items WHERE order_item_id = 1"
            ).fetchall()
        ]
        sample = rng.sample(keys, 200)
        lookup = "SELECT * FROM order_items WHERE order_id = %s AND order_item_id = 1"
        out["pg_plan"] = pg_plan(conn, lookup.replace("%s", f"'{sample[0]}'"))
        times = []
        for key in sample:  # 200 lookups of different items, as the shop's pages make them
            start = time.perf_counter()
            conn.execute(lookup, (key,)).fetchall()
            times.append((time.perf_counter() - start) * 1000)
        out["pg_lookup_ms"] = statistics.median(times)

    con = reports.connect(lake)
    duck_lookup = "SELECT * FROM orders WHERE order_id = ? AND order_item_id = 1"
    out["duck_lookup_ms"] = median_ms(
        lambda: con.execute(duck_lookup, [rng.choice(sample)]).fetchall(), runs
    )
    out["duck_lookup_profile"] = reports.profile(con, duck_lookup.replace("?", f"'{sample[1]}'"))

    # Adding one item. PostgreSQL: a copy of order_items with the same primary key.
    with connect(autocommit=True) as conn:  # autocommit: every statement is its own COMMIT
        conn.execute("DROP TABLE IF EXISTS lab088_items")
        conn.execute("CREATE TABLE lab088_items (LIKE order_items INCLUDING ALL)")
        conn.execute("INSERT INTO lab088_items SELECT * FROM order_items")
        insert = (
            "INSERT INTO lab088_items VALUES (%s, 1, 'p', 's', '2018-08-01 00:00:00', 9.90, 1.10)"
        )
        times = []
        for n in range(200):
            start = time.perf_counter()
            conn.execute(insert, (f"lab088{n:026d}",))
            times.append((time.perf_counter() - start) * 1000)
        out["pg_insert_ms"] = statistics.median(times)

    # DuckDB: its own database file, a table with the shop's items, one INSERT at a time.
    work.mkdir(parents=True, exist_ok=True)
    db_file = work / "items.duckdb"
    db_file.unlink(missing_ok=True)
    db = duckdb.connect(str(db_file))
    db.execute(
        "CREATE TABLE items AS SELECT * FROM read_parquet(?)", [str(work / "shop_items.parquet")]
    )
    times = []
    for n in range(200):
        start = time.perf_counter()
        db.execute(
            "INSERT INTO items (order_id, order_item_id, day) VALUES (?, 1, DATE '2018-08-01')",
            [f"lab088{n:026d}"],
        )
        times.append((time.perf_counter() - start) * 1000)
    out["duck_insert_ms"] = statistics.median(times)
    db.close()

    # The lake: one more row in a day means writing the day's Parquet file again.
    day_csv = lake / "orders" / "day=2018-08-01" / "orders.csv"
    with day_csv.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))  # the day's good rows, as text
    extra = dict(rows[0], order_id="lab088" + "0" * 26)
    target = work / "day=2018-08-01" / "orders.parquet"
    out["day_rows"] = len(rows)
    out["parquet_rewrite_ms"] = median_ms(
        lambda: orders_pipeline.write_orders_parquet(target, [*rows, extra]), max(runs, 20)
    )

    plan, prof = out["pg_plan"], out["duck_lookup_profile"]
    show(
        "Find one item by its key (order_id, order_item_id)",
        [
            ("PostgreSQL, primary-key index", round(out["pg_lookup_ms"], 3),
             f"{plan['pages']} pages", "median of 200 different items"),
            ("DuckDB, lake (616 day files)", round(out["duck_lookup_ms"], 1),
             f"{prof['bytes_read'] / 1e6:.1f} MB", f"{prof['files']} files"),
        ],
    )  # fmt: skip
    show(
        "Add one item",
        [
            ("PostgreSQL: INSERT + COMMIT", round(out["pg_insert_ms"], 3), "", "median of 200"),
            ("DuckDB database file: INSERT", round(out["duck_insert_ms"], 3), "", "median of 200"),
            (f"lake: rewrite the day's Parquet file ({out['day_rows']} + 1 rows)",
             round(out["parquet_rewrite_ms"], 2), "", "with fsync, as the pipeline writes"),
        ],
    )  # fmt: skip
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--part", choices=["shop", "rides", "point", "all"], default="all")
    parser.add_argument("--runs", type=int, default=7, help="runs per timing (median)")
    parser.add_argument("--lake", type=Path, default=LAKE)
    parser.add_argument("--work", type=Path, default=WORK, help="folder for the lab's files")
    parser.add_argument("--json", type=Path, help="also save every number into this file")
    args = parser.parse_args()
    print(f"{date.today()}  PostgreSQL database: {os.environ.get('POSTGRES_DB', 'from .env')}")
    results = {}
    if args.part in ("shop", "all", "point"):
        results["shop"] = part_shop(args.lake, args.work, args.runs)
    if args.part in ("rides", "all"):
        results["rides"] = part_rides(args.lake, args.runs)
    if args.part in ("point", "all"):
        results["point"] = part_point(args.lake, args.work, args.runs)
    if args.json:
        args.json.write_text(json.dumps(results, indent=2, default=str))


if __name__ == "__main__":
    main()
