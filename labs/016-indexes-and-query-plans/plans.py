"""Make a slow query fast: read its plan, add an index, read the plan again, and measure.

Run (from the project folder, ~/orbit, with the database container running):

    uv run python labs/016-indexes-and-query-plans/plans.py

It takes about half a minute and prints seven parts. It works on the shop's database (the one
that `connect()` opens) and touches only the table `geolocation` (1,000,163 map positions of
Brazilian zip code areas). Every index it creates is named `lab016_...` and is dropped again at
the end, even if the script fails halfway, so the database is left as it was. The two tables it
makes in parts 6 and 7 are temporary: they vanish when the script ends.

What the script does:
    1. Reads the size of the table, and asks the database for the plan of the slow query
       "where is zip code area 01037?" without running it (EXPLAIN). It checks the estimated
       cost against the formula in the PostgreSQL documentation.
    2. Runs the query with EXPLAIN (ANALYZE, BUFFERS): the database really runs it and reports
       what happened (rows, pages read, milliseconds). Then 100 lookups of different zip codes
       from Python, as an app would send them.
    3. Creates an index on the zip code and does step 2 again. Then replaces it with a
       covering index (one that also holds the latitude and longitude) and does it once more.
    4. Two traps: a cast on the column hides the index; a filter written outside a query in
       brackets is still pushed down to the index.
    5. Selectivity: with an index on the latitude, asks for the positions south of four
       lines, from 0.2% of the rows to almost half of them, and shows which plan the database
       chooses for each. For the biggest share it also forces the index, to show why the
       database did not want it.
    6. Partition pruning: a temporary copy of `orders` split by year; a filter on the date
       reads one part only.
    7. The price of indexes: their size, and how much slower inserting 1,000,163 rows becomes.
    Every timing is the median of several runs, because other programs share the server.

Words used below:
    query plan      the steps the database chooses to answer a query: which table to read,
                    how (all of it, or through an index), in which order, how to combine
    EXPLAIN         SQL command that shows the plan; with ANALYZE it also runs the query and
                    adds what really happened; with BUFFERS it counts the pages it touched
    page            PostgreSQL stores a table in pages (blocks) of 8 kB, about 116 rows of
                    geolocation each; it reads and caches whole pages, never single rows
    shared hit/read a page found in PostgreSQL's own memory (hit), or asked from the operating
                    system, which may have it in its own memory or read it from disk (read)
    index           a separate, sorted structure that finds rows by a column's value without
                    reading the whole table, like the index at the back of a book
    B-tree          the kind of index PostgreSQL makes by default: a short, wide tree of pages
    covering index  an index that also stores the other columns a query needs, so that the
                    query is answered from the index alone (an "index-only scan")
    selectivity     the share of a table's rows that a filter keeps: 26 of 1,000,163 rows is
                    very selective, half of the rows is not
    parallel        PostgreSQL may split one scan among helper processes ("workers"); a
                    "Gather" step collects their results
    partition       one part of a table that is split by the value of a column, such as one
                    table per year of orders
    median         the middle value after sorting: of 3, 9, 4 ms it is 4 ms; one slow run,
                    caused by another program, does not move it
    JSON            a text format for data; EXPLAIN (FORMAT JSON) gives the plan as nested
                    dictionaries, which Python reads easily
"""

import argparse
import json
import statistics
import time

from orbit.data.shop_db import connect

# The slow query of this lab: the average map position of one zip code area. An app that
# shows a delivery estimate asks it for every shopper's zip code. 01037 is in São Paulo.
ZIP = "01037"
SLOW_QUERY = (
    "SELECT avg(geolocation_lat), avg(geolocation_lng) FROM geolocation "
    "WHERE geolocation_zip_code_prefix = %s"
)

# The indexes this lab creates, by name. All start with lab016_, so that cleaning up is easy.
INDEXES = {
    "lab016_geo_zip": "CREATE INDEX lab016_geo_zip ON geolocation (geolocation_zip_code_prefix)",
    "lab016_geo_zip_cover": (
        "CREATE INDEX lab016_geo_zip_cover ON geolocation (geolocation_zip_code_prefix) "
        "INCLUDE (geolocation_lat, geolocation_lng)"
    ),
    "lab016_geo_lat": "CREATE INDEX lab016_geo_lat ON geolocation (geolocation_lat)",
}


# ---------------------------------------------------------------------------------------------
# Reading plans. These functions need no database: the tests feed them a plan written by hand.
# ---------------------------------------------------------------------------------------------


def walk(node: dict):
    """Go through a plan node and all the nodes under it, top first, and yield each one.

    A plan in JSON is a tree: every node is a dictionary with a "Node Type" (such as
    "Seq Scan") and, if it has children, a list "Plans" of the nodes under it.
    """
    yield node
    for child in node.get("Plans", []):
        yield from walk(child)


def shape(plan: dict) -> str:
    """Write the node types of a plan from top to bottom, for example
    "Aggregate > Index Scan (lab016_geo_zip)". A parallel node gets the word "Parallel".
    "Gather" nodes (the step that collects the work of parallel helpers) are left out."""
    parts = []
    for node in walk(plan):
        kind = node["Node Type"]
        if kind in ("Gather", "Gather Merge"):
            continue
        if node.get("Parallel Aware"):
            kind = "Parallel " + kind
        if "Index Name" in node:
            kind += f" ({node['Index Name']})"
        if kind not in parts:  # a parallel plan repeats "Aggregate" (partial and final)
            parts.append(kind)
    return " > ".join(parts)


def facts(result: dict) -> dict:
    """Pull the load-independent facts and the time out of one EXPLAIN (ANALYZE, BUFFERS,
    FORMAT JSON) result.

    In: the dictionary for one query, with the keys "Plan", "Execution Time" and so on.
    Out: a dictionary with
        rows       rows the query returned from its scan (the node that reads the table)
        estimated  rows the planner expected from that scan, before running it; for a
                   parallel scan this is per process (the planner splits its estimate)
        processes  how many processes ran the scan (1, or 3 for a parallel scan: the main
                   process and two helpers)
        removed    rows the scan read and threw away because they failed the filter
        pages      8 kB pages touched, in memory or not (the top node counts its children)
        heap       pages of the table itself fetched by an index-only scan ("Heap Fetches")
        ms         milliseconds the database spent running the query
    Numbers per node are averages per "loop" (one run of the node); a parallel scan runs once
    in each of its processes, so we multiply by the loops to get totals.
    """
    plan = result["Plan"]
    scans = [n for n in walk(plan) if n["Node Type"].endswith("Scan")]
    scan = scans[0]  # the first scan from the top: the one that delivers the rows
    loops = scan.get("Actual Loops", 1)
    return {
        "rows": round(scan.get("Actual Rows", 0) * loops),
        "estimated": round(scan["Plan Rows"]),
        "processes": loops if scan.get("Parallel Aware") else 1,
        "removed": round(
            sum(n.get("Rows Removed by Filter", 0) * n.get("Actual Loops", 1) for n in scans)
        ),
        "pages": plan.get("Shared Hit Blocks", 0)
        + plan.get("Shared Read Blocks", 0)
        + plan.get("Local Hit Blocks", 0)
        + plan.get("Local Read Blocks", 0),
        "heap": sum(n.get("Heap Fetches", 0) for n in scans),
        "ms": result["Execution Time"],
    }


def seq_scan_cost(
    pages: int,
    rows: float,
    seq_page_cost: float,
    cpu_tuple_cost: float,
    cpu_operator_cost: float,
    conditions: int = 1,
) -> float:
    """The planner's estimated cost of reading a whole table and filtering it, from the
    PostgreSQL documentation (chapter "Using EXPLAIN"):

        cost = pages * seq_page_cost + rows * cpu_tuple_cost + rows * conditions * cpu_operator_cost

    In words: every page read costs 1, every row looked at costs 0.01, and every check of the
    WHERE condition on a row costs 0.0025 (the default settings). The unit is "one page read
    in order", not milliseconds.
    """
    return pages * seq_page_cost + rows * cpu_tuple_cost + rows * conditions * cpu_operator_cost


# ---------------------------------------------------------------------------------------------
# Talking to the database.
# ---------------------------------------------------------------------------------------------


def explain(conn, sql: str, params=(), analyze: bool = True) -> dict:
    """Ask for the plan of `sql` as JSON and return it.

    analyze=True runs the query (EXPLAIN ANALYZE): the result then holds real rows, pages and
    milliseconds. BUFFERS adds the page counts (PostgreSQL 18 and newer add them with ANALYZE
    anyway; we write it out so the command also works on older versions).
    analyze=False only plans the query: estimates, nothing is run.
    """
    options = "ANALYZE, BUFFERS, FORMAT JSON" if analyze else "FORMAT JSON"
    row = conn.execute(f"EXPLAIN ({options}) {sql}", params).fetchone()
    result = row[0]
    if isinstance(result, str):  # psycopg normally turns JSON into Python already
        result = json.loads(result)
    return result[0]


def measure(conn, sql: str, params=(), runs: int = 7) -> dict:
    """Run EXPLAIN ANALYZE `runs` times; return the facts of the last run with the median time.

    The facts (rows, pages) are the same in every run; only the time moves, so we keep its
    median and also the fastest and the slowest run, to show how noisy the server is."""
    times, result = [], None
    for _ in range(runs):
        result = explain(conn, sql, params)
        times.append(result["Execution Time"])
    out = facts(result)
    out.update(ms=statistics.median(times), ms_min=min(times), ms_max=max(times), runs=runs)
    out["shape"] = shape(result["Plan"])
    return out


def lookups(conn, zips: list[str]) -> float:
    """Send the slow query once for every zip code in `zips`, as an app would, and return the
    median milliseconds per query, measured in Python (so it includes the trip to the
    server and back, not only the database's own work)."""
    times = []
    for zip_code in zips:
        started = time.perf_counter()
        conn.execute(SLOW_QUERY, (zip_code,)).fetchone()
        times.append((time.perf_counter() - started) * 1000)
    return statistics.median(times)


def timed(conn, sql: str) -> float:
    """Run one SQL command and return how many seconds it took."""
    started = time.perf_counter()
    conn.execute(sql)
    return time.perf_counter() - started


def drop_lab_indexes(conn) -> None:
    """Drop every index this lab may have created (IF EXISTS: no error if it is not there)."""
    for name in INDEXES:
        conn.execute(f"DROP INDEX IF EXISTS {name}")


def size_mb(conn, relation: str) -> float:
    """Size on disk of a table or an index, in MB (1 MB = 1,000,000 bytes)."""
    return conn.execute("SELECT pg_relation_size(%s)", (relation,)).fetchone()[0] / 1e6


def print_facts(label: str, f: dict) -> None:
    """Print one measured query on two lines: its plan, then its numbers."""
    print(f"  {label}: {f['shape']}")
    per = f" per process, {f['processes']} processes" if f["processes"] > 1 else ""
    print(
        f"      rows {f['rows']:,} (estimated {f['estimated']:,}{per}), rows removed by filter "
        f"{f['removed']:,}, pages {f['pages']:,}, heap fetches {f['heap']:,}, "
        f"time {f['ms']:.3f} ms (median of {f['runs']}, {f['ms_min']:.3f} to "
        f"{f['ms_max']:.3f})"
    )


# ---------------------------------------------------------------------------------------------
# The seven parts.
# ---------------------------------------------------------------------------------------------


def run(conn, repeats: int) -> None:
    """Run the seven parts on an open connection and print what they find (see the top).

    `repeats` is how many times the slow steps (building an index, inserting a million rows)
    are timed; the median is printed."""
    # The 100 zip codes for the app-like lookups: always the same 100 (ordered by a
    # fingerprint of the code, md5, which looks random but never changes).
    zips = [
        r[0]
        for r in conn.execute(
            "SELECT DISTINCT geolocation_zip_code_prefix, md5(geolocation_zip_code_prefix) "
            "FROM geolocation ORDER BY 2 LIMIT 100"
        ).fetchall()
    ]

    # --- Part 1: the table, and the plan before running anything ---------------------
    print("=== Part 1: the table and the plan (EXPLAIN, nothing is run) ===")
    # pg_class is the database's own list of tables; relpages and reltuples are the
    # pages and rows it counted at the last ANALYZE: the numbers the planner works with.
    pages, rows = conn.execute(
        "SELECT relpages, reltuples FROM pg_class WHERE relname = 'geolocation'"
    ).fetchone()
    print(
        f"  geolocation: {rows:,.0f} rows in {pages:,} pages of 8 kB "
        f"({size_mb(conn, 'geolocation'):.1f} MB)"
    )
    plan = explain(conn, SLOW_QUERY, (ZIP,), analyze=False)["Plan"]
    print(f"  plan: {shape(plan)}, total cost {plan['Total Cost']:,.2f}")
    # The same plan without parallel helpers is a plain Seq Scan, whose cost the
    # documentation's formula gives exactly. SET only changes this one connection.
    conn.execute("SET max_parallel_workers_per_gather = 0")
    serial = explain(conn, SLOW_QUERY, (ZIP,), analyze=False)["Plan"]
    scan = next(n for n in walk(serial) if n["Node Type"] == "Seq Scan")  # the first Seq Scan
    conn.execute("RESET max_parallel_workers_per_gather")
    settings = {
        name: float(conn.execute(f"SHOW {name}").fetchone()[0])
        for name in ("seq_page_cost", "cpu_tuple_cost", "cpu_operator_cost")
    }
    formula = seq_scan_cost(pages, rows, **settings)
    print(
        f"  without parallel helpers: Seq Scan, cost {scan['Total Cost']:,.2f}, "
        f"estimated rows {scan['Plan Rows']:,}; the formula gives {formula:,.2f}"
    )

    # --- Part 2: run it, before any index --------------------------------------------
    print("\n=== Part 2: before (no index on the zip code) ===")
    before = measure(conn, SLOW_QUERY, (ZIP,))
    print_facts(f"zip {ZIP}", before)
    print(f"  100 different zip codes from Python: {lookups(conn, zips):.2f} ms per query (median)")

    # --- Part 3: an index, then a covering index --------------------------------------
    print("\n=== Part 3: with an index, then with a covering index ===")
    builds = []
    for _ in range(repeats):  # build it several times, for a median build time
        conn.execute("DROP INDEX IF EXISTS lab016_geo_zip")
        builds.append(timed(conn, INDEXES["lab016_geo_zip"]))
    print(
        f"  CREATE INDEX lab016_geo_zip: {statistics.median(builds):.2f} s (median of "
        f"{repeats}), {size_mb(conn, 'lab016_geo_zip'):.1f} MB"
    )
    after = measure(conn, SLOW_QUERY, (ZIP,))
    print_facts("with the index", after)
    # ctid is the hidden address of a row: (page number, place in the page). Counting the
    # different page numbers tells how many table pages hold the rows of our zip code.
    table_pages = conn.execute(
        "SELECT count(DISTINCT (ctid::text::point)[0]) FROM geolocation "
        "WHERE geolocation_zip_code_prefix = %s",
        (ZIP,),
    ).fetchone()[0]
    print(
        f"  the {after['rows']} rows of zip {ZIP} sit on {table_pages} table pages; "
        f"the other {after['pages'] - table_pages} pages are the index's"
    )
    print(f"  100 different zip codes from Python: {lookups(conn, zips):.2f} ms per query (median)")

    # Swap it for the covering index: the same key, plus the two columns the query reads.
    conn.execute("DROP INDEX lab016_geo_zip")
    cover_build = timed(conn, INDEXES["lab016_geo_zip_cover"])
    # VACUUM updates the "visibility map", the table's list of pages whose rows every
    # transaction may see. An index-only scan needs it to skip the table's pages.
    conn.execute("VACUUM geolocation")
    print(
        f"  CREATE INDEX lab016_geo_zip_cover: {cover_build:.2f} s, "
        f"{size_mb(conn, 'lab016_geo_zip_cover'):.1f} MB"
    )
    cover = measure(conn, SLOW_QUERY, (ZIP,))
    print_facts("with the covering index", cover)
    print(f"  100 different zip codes from Python: {lookups(conn, zips):.2f} ms per query (median)")
    print(
        f"  pages: {before['pages']:,} -> {after['pages']:,} -> {cover['pages']:,}; "
        f"time: {before['ms'] / cover['ms']:,.0f} times faster with the covering index"
    )

    # --- Part 4: two traps ---------------------------------------------------------------
    print("\n=== Part 4: a cast hides the index; a filter outside brackets is pushed down ===")
    cast = measure(
        conn,
        SLOW_QUERY.replace(
            "geolocation_zip_code_prefix = %s", "geolocation_zip_code_prefix::integer = %s"
        ),
        (int(ZIP),),
        runs=5,
    )
    print_facts("zip_code_prefix::integer = 1037", cast)
    pushed = measure(
        conn,
        (
            "SELECT * FROM (SELECT geolocation_zip_code_prefix, avg(geolocation_lat) AS lat "
            "FROM geolocation GROUP BY geolocation_zip_code_prefix) AS per_zip "
            "WHERE geolocation_zip_code_prefix = %s"
        ),
        (ZIP,),
        runs=5,
    )
    print_facts("filter outside a GROUP BY in brackets", pushed)

    # --- Part 5: selectivity ------------------------------------------------------------
    print("\n=== Part 5: selectivity (an index on the latitude) ===")
    # Latitude is how far south a place is (Brazil runs from about +5 to -34). Unlike the
    # zip code, the rows are NOT stored in the order of latitude: neighbours in the index
    # are scattered over the whole table. That is what makes a big share expensive.
    # Drop the covering index first: it holds the latitude too, and the database would read
    # all 40 MB of it instead of the new index. Its size is kept for part 7.
    cover_mb = size_mb(conn, "lab016_geo_zip_cover")
    conn.execute("DROP INDEX lab016_geo_zip_cover")
    conn.execute(INDEXES["lab016_geo_lat"])
    total = conn.execute("SELECT count(*) FROM geolocation").fetchone()[0]
    south = "SELECT avg(geolocation_lng) FROM geolocation WHERE geolocation_lat < %s"
    for limit in (-32, -29, -26, -23):
        share = (
            conn.execute(
                "SELECT count(*) FROM geolocation WHERE geolocation_lat < %s", (limit,)
            ).fetchone()[0]
            / total
        )
        f = measure(conn, south, (limit,), runs=5)
        print_facts(f"lat < {limit}, {share:.2%} of the rows", f)
    # Force the index for the biggest share: switch off the plain table scan and the
    # bitmap scan, for this connection only, so that only the index scan is left.
    conn.execute("SET enable_seqscan = off")
    conn.execute("SET enable_bitmapscan = off")
    forced = measure(conn, south, (-23,), runs=5)
    conn.execute("RESET enable_seqscan")
    conn.execute("RESET enable_bitmapscan")
    print_facts("lat < -23 with the index forced", forced)

    # --- Part 6: partition pruning ---------------------------------------------------------
    print("\n=== Part 6: partition pruning (a temporary copy of orders, one part per year) ===")
    # TEMP tables belong to this connection and vanish when it closes.
    conn.execute(
        "CREATE TEMP TABLE orders_by_year (LIKE orders) "
        "PARTITION BY RANGE (order_purchase_timestamp)"
    )
    for year in (2016, 2017, 2018):
        conn.execute(
            f"CREATE TEMP TABLE orders_{year} PARTITION OF orders_by_year "
            f"FOR VALUES FROM ('{year}-01-01') TO ('{year + 1}-01-01')"
        )
    conn.execute("INSERT INTO orders_by_year SELECT * FROM orders")
    conn.execute("VACUUM ANALYZE orders_by_year")  # statistics and visibility for the copy
    for year in (2016, 2017, 2018):
        print(f"  orders_{year}: {size_mb(conn, f'orders_{year}') * 1e6 / 8192:,.0f} pages")
    august = (
        "SELECT count(*) FROM orders_by_year WHERE order_purchase_timestamp >= "
        "'2018-08-01' AND order_purchase_timestamp < '2018-09-01'"
    )
    result = explain(conn, august)
    parts = [n["Relation Name"] for n in walk(result["Plan"]) if "Relation Name" in n]
    print(
        f"  August 2018: reads {parts}, {facts(result)['pages']:,} pages, "
        f"{facts(result)['rows']:,} orders"
    )
    result = explain(conn, "SELECT count(*) FROM orders_by_year WHERE order_status = 'canceled'")
    parts = [n["Relation Name"] for n in walk(result["Plan"]) if "Relation Name" in n]
    print(
        f"  status = 'canceled' (not the partition key): reads {parts}, "
        f"{facts(result)['pages']:,} pages"
    )

    # --- Part 7: what indexes cost ------------------------------------------------------
    print("\n=== Part 7: the price of indexes ===")
    print(
        f"  table {size_mb(conn, 'geolocation'):.1f} MB, index on the latitude "
        f"{size_mb(conn, 'lab016_geo_lat'):.1f} MB, covering index "
        f"{cover_mb:.1f} MB"
    )
    # A temporary copy of the table: insert all rows without indexes, then with the same
    # two indexes the lab built, and compare the times.
    conn.execute("CREATE TEMP TABLE geo_copy (LIKE geolocation)")
    plain, indexed = [], []
    for _ in range(repeats):
        conn.execute("TRUNCATE geo_copy")  # TRUNCATE empties a table at once
        plain.append(timed(conn, "INSERT INTO geo_copy SELECT * FROM geolocation"))
    conn.execute(
        "CREATE INDEX ON geo_copy (geolocation_zip_code_prefix) "
        "INCLUDE (geolocation_lat, geolocation_lng)"
    )
    conn.execute("CREATE INDEX ON geo_copy (geolocation_lat)")
    for _ in range(repeats):
        conn.execute("TRUNCATE geo_copy")
        indexed.append(timed(conn, "INSERT INTO geo_copy SELECT * FROM geolocation"))
    p, i = statistics.median(plain), statistics.median(indexed)
    print(
        f"  insert {total:,} rows: {p:.2f} s without indexes, {i:.2f} s with the two "
        f"indexes ({i / p:.1f} times as long; median of {repeats})"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repeats", type=int, default=3, help="runs for the slow timings")
    args = parser.parse_args()

    # autocommit=True: every command is its own transaction. CREATE INDEX could also run in a
    # transaction, but VACUUM (part 3) refuses to run inside one.
    with connect(autocommit=True) as conn:
        drop_lab_indexes(conn)  # leftovers of an earlier run that was stopped halfway
        try:
            run(conn, args.repeats)
        finally:
            # Clean up, also when a part fails or you press Ctrl+C: drop the indexes this lab
            # made on geolocation. (The temporary tables vanish with the connection.)
            drop_lab_indexes(conn)
            print("\nDropped every lab016_ index: the database is as it was.")


if __name__ == "__main__":
    main()
