"""Solve the same task on a month of taxi rides with pandas, Polars and DuckDB, and compare.

Iteration 'pandas, Polars and DuckDB'. Run from the project folder (~/orbit):

    uv run python labs/089-pandas-polars-and-duckdb/same_task.py              # every way, 5 runs
    uv run python labs/089-pandas-polars-and-duckdb/same_task.py --runs 3 --ways pandas,polars_lazy
    uv run python labs/089-pandas-polars-and-duckdb/same_task.py --one pandas  # one run, here
    uv run python labs/089-pandas-polars-and-duckdb/same_task.py --show        # print the answers

The task (the same for every tool):
    1. Read the rides of January 2019 (data/raw/taxi/yellow_tripdata_2019-01.parquet,
       7,696,617 rides), only the 4 columns the task needs.
    2. Drop the dirty rows: a pickup time outside January 2019, a fare of zero or less,
       a distance of zero or less.
    3. Group the rides by pickup zone and hour of the day: the number of rides and the
       sum of the fares, in whole cents (cents are whole numbers, so every tool must get
       exactly the same sums; sums of decimal numbers can differ in the last digit).
    4. Join the names of the zones from data/raw/taxi/taxi_zone_lookup.csv.
    5. A pivot: one row per borough (a part of New York), one column per hour, rides in
       the cells.
    6. A top ten: the ten (zone, hour) pairs with the most rides.

What the script does:
    1. For each way (the WAYS table below) it starts a FRESH Python process several times
       (`--one WAY`). Peak memory only grows during the life of a process, so two ways
       measured in one process would mix up their peaks.
    2. Inside that process the way solves the task and prints one line of JSON (a text
       format for data) with its time, its peak memory, the processor time it used, and
       its three answers.
    3. The parent checks that every way gave exactly the same three answers, and prints
       the median time and memory of each way. It also shows the trap in pandas' CSV
       reader that makes one of the answers different if you are not careful.

Words used below:
    DataFrame   a table in memory with named columns (pandas and Polars both have one).
    eager       every line runs at once and gives a finished table (pandas, Polars'
                DataFrame).
    lazy        the lines only describe the work; nothing runs until collect(), so the
                library can plan the whole job first (Polars' LazyFrame).
    VmHWM       "high water mark": the most memory the process has held in RAM at any
                moment; Linux writes it into /proc/self/status. MB here = 1,048,576 bytes.
    baseline    the memory of the process after the imports, before reading any data.
    CPU time    the time the processor cores spent working for the process, all cores
                added up. CPU time / wall time = how many cores were busy on average.
    thread      one line of work inside a program; several threads run on several cores
                at the same time.
"""

import argparse
import importlib
import json
import math
import os
import resource
import statistics
import subprocess
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
RIDES = PROJECT / "data" / "raw" / "taxi" / "yellow_tripdata_2019-01.parquet"
ZONES = PROJECT / "data" / "raw" / "taxi" / "taxi_zone_lookup.csv"
# A copy of the month in many row groups, written by this script (data/ is not in git).
GROUPS_COPY = PROJECT / "data" / "labs" / "089-pandas-polars-and-duckdb" / "rides_groups.parquet"
COLUMNS = ["tpep_pickup_datetime", "PULocationID", "trip_distance", "fare_amount"]
HOURS = list(range(24))


def vm_mb(field: str) -> float:
    """Read one memory line of /proc/self/status (VmHWM = peak, VmRSS = now), in MB."""
    with open("/proc/self/status", encoding="ascii") as status:
        for line in status:
            if line.startswith(field + ":"):
                return int(line.split()[1]) / 1024  # the file gives kB of 1,024 bytes
    raise RuntimeError(f"no {field} in /proc/self/status")


def cpu_seconds() -> float:
    """Processor time used by this process so far: user time + system time, all threads."""
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return usage.ru_utime + usage.ru_stime


# ---------------------------------------------------------------------------- pandas


def pandas_zones(keep_na_text: bool = True):
    """Read the zone names with pandas.

    keep_na_text=True reads the file as it is. With pandas' default (False here), the text
    "N/A" in the file becomes a missing value (NaN), because read_csv treats a list of
    texts ("", "NA", "N/A", "null", ...) as "no value" unless told not to.
    """
    import pandas as pd

    if keep_na_text:
        # keep_default_na=False: only an empty field is missing; "N/A" stays the text "N/A".
        return pd.read_csv(ZONES, keep_default_na=False, na_values=[""])
    return pd.read_csv(ZONES)


def pandas_answers(rides, zones):
    """Steps 2 to 6 of the task with pandas, on a DataFrame of rides already read.

    In: the rides (4 columns) and the zone names, as pandas DataFrames.
    Out: (by_zone_hour, pivot, top_ten), three DataFrames.
    """
    import pandas as pd

    # Step 2: a boolean mask (one True/False per row), built from whole columns at once.
    pickup = rides["tpep_pickup_datetime"]
    clean = (
        (pickup >= pd.Timestamp("2019-01-01"))
        & (pickup < pd.Timestamp("2019-02-01"))
        & (rides["fare_amount"] > 0)
        & (rides["trip_distance"] > 0)
    )
    # .loc[mask, columns] keeps the rows where the mask is True. assign() adds two new
    # columns and returns a new DataFrame (pandas 3 never changes the old one in place).
    rides = rides.loc[clean, ["PULocationID"]].assign(
        hour=pickup[clean].dt.hour,  # 0 to 23
        fare_cents=(rides.loc[clean, "fare_amount"] * 100).round().astype("int64"),
    )
    # Step 3: group by two columns; named aggregation gives each result column a name.
    by_zone_hour = rides.groupby(["PULocationID", "hour"], as_index=False).agg(
        rides=("fare_cents", "size"),  # size = number of rows in the group
        fare_cents=("fare_cents", "sum"),
    )
    # Step 4: a left join (merge) on the zone id: every group keeps its row, even if the
    # zone were missing from the list.
    by_zone_hour = by_zone_hour.merge(
        zones[["LocationID", "Borough", "Zone"]],
        how="left",
        left_on="PULocationID",
        right_on="LocationID",
    ).drop(columns="LocationID")
    # Step 5: pivot_table groups by Borough and hour and puts the hours side by side.
    # fill_value=0: a borough without rides in some hour gets 0 instead of a missing value.
    pivot = by_zone_hour.pivot_table(
        index="Borough", columns="hour", values="rides", aggfunc="sum", fill_value=0
    )
    # Step 6: sort by rides (most first), ties by zone and hour, and keep ten rows.
    top_ten = by_zone_hour.sort_values(
        ["rides", "PULocationID", "hour"], ascending=[False, True, True]
    ).head(10)
    return by_zone_hour, pivot, top_ten


def way_pandas():
    """pandas: read the 4 columns from Parquet into memory, then steps 2 to 6."""
    import pandas as pd

    rides = pd.read_parquet(RIDES, columns=COLUMNS)
    return pandas_answers(rides, pandas_zones())


# ---------------------------------------------------------------------------- Polars


def polars_steps(frame, zones):
    """Steps 2 to 4 with Polars expressions; works the same on a DataFrame or a LazyFrame.

    An expression such as pl.col("fare_amount") > 0 describes work on a whole column;
    Polars runs it in its own compiled code, on several threads.
    """
    import polars as pl

    pickup = pl.col("tpep_pickup_datetime")
    return (
        frame.filter(
            (pickup >= pl.datetime(2019, 1, 1))
            & (pickup < pl.datetime(2019, 2, 1))
            & (pl.col("fare_amount") > 0)
            & (pl.col("trip_distance") > 0)
        )
        .with_columns(  # with_columns adds (or replaces) columns
            hour=pickup.dt.hour(),
            fare_cents=(pl.col("fare_amount") * 100).round().cast(pl.Int64),
        )
        .group_by("PULocationID", "hour")
        .agg(rides=pl.len(), fare_cents=pl.col("fare_cents").sum())  # pl.len() = rows
        .join(
            zones.select("LocationID", "Borough", "Zone"),
            left_on="PULocationID",
            right_on="LocationID",
            how="left",
        )
    )


def polars_finish(by_zone_hour):
    """Steps 5 and 6 with Polars, on a finished DataFrame (pivot exists only in eager mode)."""
    pivot = by_zone_hour.pivot(
        on="hour", index="Borough", values="rides", aggregate_function="sum"
    ).fill_null(0)  # a borough without rides in an hour: null -> 0
    top_ten = by_zone_hour.sort(
        ["rides", "PULocationID", "hour"], descending=[True, False, False]
    ).head(10)
    return by_zone_hour, pivot, top_ten


def way_polars_eager():
    """Polars, eager: read the 4 columns into a DataFrame, then run each step at once."""
    import polars as pl

    rides = pl.read_parquet(RIDES, columns=COLUMNS)
    zones = pl.read_csv(ZONES)  # Polars keeps "N/A" as text unless told otherwise
    return polars_finish(polars_steps(rides, zones))


def way_polars_lazy():
    """Polars, lazy: describe steps 2 to 4 on scan_parquet, then collect() runs the plan.

    Because the plan is known before anything runs, Polars reads only the 4 columns and
    applies the filter while it reads (look at the plan with .explain()). In Polars 2,
    collect() uses its streaming engine by default: it works on pieces of the file.
    """
    import polars as pl

    plan = polars_steps(pl.scan_parquet(RIDES), pl.scan_csv(ZONES))
    return polars_finish(plan.collect())


# ---------------------------------------------------------------------------- DuckDB

# Steps 2 to 4 in SQL. {rides} is replaced by what to read: a Parquet file, or the name of
# a pandas DataFrame (DuckDB finds a Python variable of that name and reads it).
DUCKDB_SQL = """
    WITH clean AS (
        SELECT PULocationID,
               hour(tpep_pickup_datetime) AS hour,
               CAST(round(fare_amount * 100) AS BIGINT) AS fare_cents
        FROM {rides}
        WHERE tpep_pickup_datetime >= TIMESTAMP '2019-01-01'
          AND tpep_pickup_datetime <  TIMESTAMP '2019-02-01'
          AND fare_amount > 0
          AND trip_distance > 0
    )
    SELECT c.PULocationID, c.hour, count(*) AS rides, sum(c.fare_cents) AS fare_cents,
           z.Borough, z.Zone
    FROM clean c
    LEFT JOIN read_csv('{zones}') z ON z.LocationID = c.PULocationID
    GROUP BY c.PULocationID, c.hour, z.Borough, z.Zone
"""


def duckdb_answers(con, rides_sql: str):
    """Run steps 2 to 6 in DuckDB on one connection; the results come back as pandas."""
    con.execute(
        "CREATE OR REPLACE TEMP TABLE by_zone_hour AS "
        + DUCKDB_SQL.format(rides=rides_sql, zones=ZONES)
    )
    by_zone_hour = con.sql("SELECT * FROM by_zone_hour").df()  # .df() = to pandas
    # PIVOT: DuckDB's own statement for step 5. Missing cells come back as NULL.
    pivot = con.sql("PIVOT by_zone_hour ON hour USING sum(rides) GROUP BY Borough").df()
    top_ten = con.sql(
        "SELECT * FROM by_zone_hour ORDER BY rides DESC, PULocationID, hour LIMIT 10"
    ).df()
    return by_zone_hour, pivot, top_ten


def duckdb_connect():
    """Open a DuckDB database that lives in this process's memory (no file, no server)."""
    import duckdb

    con = duckdb.connect()  # no file name: an in-memory database, gone when we exit
    threads = os.environ.get("LAB_THREADS")
    if threads:
        con.execute(f"SET threads = {int(threads)}")
    return con


def way_duckdb_parquet():
    """DuckDB reads the Parquet file itself, inside the SQL query."""
    return duckdb_answers(duckdb_connect(), f"read_parquet('{RIDES}')")


def way_duckdb_pandas():
    """pandas reads the file; DuckDB runs the SQL on the pandas DataFrame in memory."""
    import pandas as pd

    rides = pd.read_parquet(RIDES, columns=COLUMNS)
    con = duckdb_connect()
    # register(): give the DataFrame a table name inside DuckDB. DuckDB reads pandas'
    # columns where they are in memory; it does not copy the table first.
    con.register("rides", rides)
    return duckdb_answers(con, "rides")


def way_duckdb_groups():
    """DuckDB on a copy of the month cut into many row groups (see make_groups_copy)."""
    return duckdb_answers(duckdb_connect(), f"read_parquet('{GROUPS_COPY}')")


def make_groups_copy():
    """Write the 4 columns of the month again, in row groups of 122,880 rows.

    The downloaded file keeps all 7,696,617 rides in ONE row group (a block of rows that
    a reader handles as one piece). DuckDB gives each thread whole row groups, so on the
    original file one thread does the reading. 122,880 rows is DuckDB's own row group size.
    """
    import pyarrow.parquet as pq

    if GROUPS_COPY.exists():
        return
    GROUPS_COPY.parent.mkdir(parents=True, exist_ok=True)
    table = pq.read_table(RIDES, columns=COLUMNS)
    # compression="gzip": the same codec as the downloaded file, so that the number of
    # row groups is the only difference that matters (only 4 columns are read anyway).
    pq.write_table(table, GROUPS_COPY, row_group_size=122_880, compression="gzip")
    groups = pq.ParquetFile(GROUPS_COPY).metadata.num_row_groups
    print(f"wrote {GROUPS_COPY.relative_to(PROJECT)}: {groups} row groups")


WAYS = {
    "pandas": way_pandas,
    "polars_eager": way_polars_eager,
    "polars_lazy": way_polars_lazy,
    "duckdb_parquet": way_duckdb_parquet,
    "duckdb_pandas": way_duckdb_pandas,
    "duckdb_groups": way_duckdb_groups,
}


# ---------------------------------------------------------------------------- answers


def records(frame):
    """Turn a pandas or Polars DataFrame into a list of dicts (one per row)."""
    if hasattr(frame, "to_dicts"):  # Polars
        return frame.to_dicts()
    return frame.reset_index().to_dict("records")  # pandas (the pivot keeps Borough in its index)


def canonical(by_zone_hour, pivot, top_ten):
    """Bring the three answers of any tool into one plain form, so they can be compared.

    by_zone_hour -> sorted list of [zone id, hour, rides, fare cents, borough, zone name]
    pivot        -> {borough: [rides at hour 0, ..., rides at hour 23]}
    top_ten      -> list of [zone id, zone name, hour, rides, fare cents]
    Missing values (NaN in pandas, None elsewhere) become None; missing pivot cells 0.
    """

    def text(value):
        return value if isinstance(value, str) else None  # NaN or None -> None

    def count(value):
        # A missing pivot cell is None (DuckDB) or NaN ("not a number"); both mean "no rides".
        if value is None or (isinstance(value, float) and math.isnan(value)):
            return 0
        return int(value)

    groups = sorted(
        [
            int(r["PULocationID"]),
            int(r["hour"]),
            int(r["rides"]),
            int(r["fare_cents"]),
            text(r["Borough"]),
            text(r["Zone"]),
        ]
        for r in records(by_zone_hour)
    )
    table = {}
    for r in records(pivot):
        cells = {str(k): v for k, v in r.items()}  # hour columns may be 7 or "7"
        table[str(text(r["Borough"]))] = [count(cells.get(str(h))) for h in HOURS]
    top = [
        [
            int(r["PULocationID"]),
            text(r["Zone"]),
            int(r["hour"]),
            int(r["rides"]),
            int(r["fare_cents"]),
        ]
        for r in records(top_ten)
    ]
    return {"groups": groups, "pivot": dict(sorted(table.items())), "top_ten": top}


def run_one(way: str) -> dict:
    """Run one way in this process and return its measurements and answers."""
    # Imports happen before the clock starts: we time the work, not Python's start.
    # importlib.import_module("x") does what `import x` does; we only need it loaded.
    if way.startswith("polars"):
        import polars as pl

        threads = pl.thread_pool_size()  # Polars' pool of threads (POLARS_MAX_THREADS)
    elif way.startswith("duckdb"):
        importlib.import_module("duckdb")
        importlib.import_module("pandas")  # DuckDB's results come back as pandas
        threads = int(os.environ.get("LAB_THREADS") or os.cpu_count())  # DuckDB's default
    else:
        importlib.import_module("pandas")
        threads = 1  # pandas' own work runs on one thread (reading Parquet uses more)
    import pyarrow

    if os.environ.get("LAB_THREADS"):
        pyarrow.set_cpu_count(int(os.environ["LAB_THREADS"]))  # pyarrow's reader too
    baseline = vm_mb("VmRSS")
    cpu0, t0 = cpu_seconds(), time.perf_counter()
    answers = WAYS[way]()
    seconds = time.perf_counter() - t0
    cpu = cpu_seconds() - cpu0
    return {
        "way": way,
        "threads": threads,
        "seconds": seconds,
        "cpu_seconds": cpu,
        "baseline_mb": baseline,
        "peak_mb": vm_mb("VmHWM"),
        "answers": canonical(*answers),
    }


def run_fresh(way: str, threads: int | None) -> dict:
    """Start a new Python process for one run of a way, and read its JSON line."""
    env = dict(os.environ)
    if threads:
        env["LAB_THREADS"] = str(threads)
        env["POLARS_MAX_THREADS"] = str(threads)  # read by Polars when it is imported
    out = subprocess.run(
        [sys.executable, __file__, "--one", way],
        env=env,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out.strip().splitlines()[-1])


def show_na_trap():
    """Show what pandas' default CSV reader does to the zone list, and to the pivot."""
    import pandas as pd

    print("\n=== The trap: pandas' default read_csv and the text 'N/A' ===")
    default = pandas_zones(keep_na_text=False)
    print("  zones 264 and 265 read with pd.read_csv(ZONES):")
    print("  " + default.tail(2).to_string().replace("\n", "\n  "))
    rides = pd.read_parquet(RIDES, columns=COLUMNS)
    _, pivot_bad, _ = pandas_answers(rides, default)
    _, pivot_good, _ = pandas_answers(rides, pandas_zones(keep_na_text=True))
    lost = int(pivot_good.loc["N/A"].sum())
    print(
        f"  pivot rows: {len(pivot_bad)} with the default, {len(pivot_good)} with "
        f"keep_default_na=False; the rides of borough 'N/A' ({lost:,}) vanish, "
        "because groupby and pivot_table drop missing keys by default"
    )


def main(argv=None):
    """Parse the command line; run one way here, or every way in fresh processes."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--one", choices=WAYS, help="run one way in this process")
    parser.add_argument("--ways", default=",".join(WAYS), help="comma-separated ways")
    parser.add_argument("--runs", type=int, default=5, help="fresh processes per way")
    parser.add_argument("--threads", type=int, default=0, help="0 = the tools' default")
    parser.add_argument("--show", action="store_true", help="print the answers of pandas")
    args = parser.parse_args(argv)

    if args.one:  # inside a fresh process: one run, one line of JSON
        print(json.dumps(run_one(args.one)))
        return
    if args.show:
        answers = run_one("pandas")["answers"]
        print("pivot (rides per borough and hour):")
        print("  " + " " * 14 + " ".join(f"{h:>6}" for h in HOURS))
        for borough, cells in answers["pivot"].items():
            print(f"  {borough:<14}" + " ".join(f"{c:>6}" for c in cells))
        print("top ten (zone id, zone, hour, rides, fare in cents):")
        for row in answers["top_ten"]:
            print("  ", row)
        print(
            f"groups (zone, hour): {len(answers['groups']):,}; rides kept: "
            f"{sum(g[2] for g in answers['groups']):,}"
        )
        return

    ways = args.ways.split(",")
    if "duckdb_groups" in ways:
        make_groups_copy()
    label = f"{args.threads} thread(s)" if args.threads else "the tools' default threads"
    print(f"{RIDES.name}: same task, {args.runs} fresh process(es) per way, {label}")
    print(
        f"{'way':<16}{'time s':>8}{'vs pandas':>11}{'CPU s':>8}{'cores busy':>12}"
        f"{'baseline MB':>13}{'peak MB':>9}{'threads':>9}"
    )
    reference = None
    pandas_time = None
    for way in ways:
        runs = [run_fresh(way, args.threads) for _ in range(args.runs)]
        # Every run of every way must give exactly the same three answers.
        for run in runs:
            if reference is None:
                reference = run["answers"]
            elif run["answers"] != reference:
                raise SystemExit(f"{way}: the answers differ from the first way's!")
        med = {
            k: statistics.median(r[k] for r in runs)
            for k in ("seconds", "cpu_seconds", "baseline_mb", "peak_mb")
        }
        if way == "pandas":
            pandas_time = med["seconds"]
        ratio = f"{pandas_time / med['seconds']:.1f}x" if pandas_time else "-"
        print(
            f"{way:<16}{med['seconds']:>8.2f}{ratio:>11}{med['cpu_seconds']:>8.2f}"
            f"{med['cpu_seconds'] / med['seconds']:>12.1f}{med['baseline_mb']:>13.0f}"
            f"{med['peak_mb']:>9.0f}{runs[0]['threads']:>9}"
        )
        spread = sorted(round(r["seconds"], 2) for r in runs)
        print(f"{'':<16}(times of the runs, sorted: {spread})")
    print(
        f"same three answers from every way and every run: yes "
        f"({len(reference['groups']):,} (zone, hour) groups, "
        f"{sum(g[2] for g in reference['groups']):,} rides kept)"
    )
    show_na_trap()


if __name__ == "__main__":
    main()
