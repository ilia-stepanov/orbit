"""Check the dbt project against the old Python build: same tables, same rows, and the time.

How to run it, from the project folder (~/orbit), with the database running and BOTH builds
done (the Python build of 'A star schema for the shop' and the dbt project of 'dbt: SQL as
code'):

    uv run python -m orbit.star.build                                        # schema star
    uv run dbt build --project-dir warehouse --profiles-dir warehouse        # schema analytics
    uv run python -m orbit.pipelines.warehouse compare      # are the six tables equal?
    uv run python -m orbit.pipelines.warehouse time --runs 7   # how long does each build take?

Two more commands came with 'Tests, contracts and snapshots in dbt':

    uv run python -m orbit.pipelines.warehouse cost --runs 7     # what do the tests cost?
    uv run python -m orbit.pipelines.warehouse replay --every 30 # the snapshot, replayed

`compare` only reads. `time` and `cost` run builds again and again (each rebuilds its own
schema). `replay` rebuilds the schema analytics_replay from zero. None of them touches the
shop's tables in the schema public.

What this script does:
    1. compare: for each of the six tables of the star (fact_order_items, dim_customer, ...)
       it checks that star.<table> and analytics.<table> have the same columns, in the same
       order, with the same types, and the same rows: it counts the rows of each, and the rows
       that one has and the other lacks, with EXCEPT ALL in both directions. Equal means: the
       counts agree and both differences are 0.
    2. time: it runs `python -m orbit.star.build` and `dbt build` one after the other, N times
       each, measures each run from start to finish (with the start-up of Python and dbt,
       because that is what you wait for), and prints the median and the range; for dbt
       also its own time for building the models (from target/run_results.json), without
       the seconds dbt needs to start and read the project. --threads N tells dbt how many
       models it may build at the same time.
    3. cost: it runs four dbt commands in turns, N times each: `dbt run` (the models only),
       `dbt build` without the tests, the whole `dbt build` (models, unit tests, data tests,
       snapshot) and `dbt test` (the tests only), and prints the medians: the difference
       between the two builds is what the tests cost.
    4. replay: it pretends to run the snapshot of the customers' addresses every night (or
       every N days) since the shop opened: one `dbt snapshot` per night, each with the
       variable as_of = that night, so that it sees only the orders placed before it. The
       history goes into analytics_replay, never into the real analytics_snapshots. Then it
       compares that history with the one src/orbit/star/scd.py makes from every order
       ('History: slowly changing dimensions'): which versions both have, which the snapshot
       missed because they began and ended between two of its runs.

Words used below:
    EXCEPT ALL      SQL: the rows of the first query that are not in the second, counting
                    copies (a row twice on the left and once on the right leaves one copy).
                    0 rows in both directions means the two tables hold the same rows, each
                    as many times, whatever their order.
    dbt             the tool that builds tables from SQL files (models) in the right order
    median          the middle value of the sorted timings: one slow run does not move it
    subprocess      a separate program started from Python, here the two builds
    snapshot        dbt's way to keep the history of a table whose rows change: each run adds
                    a row for every changed thing and closes its old row
    version         one row of such a history: one address of one person, valid from one
                    moment (dbt_valid_from, included) to the next change (dbt_valid_to,
                    excluded); the current one ends at 9999-12-31
    dbtRunner       dbt's own Python entry point: it runs a dbt command inside this Python,
                    like typing it in the terminal, and says whether it succeeded
"""

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

# The project folder (~/orbit) and the dbt project inside it.
PROJECT = Path(__file__).resolve().parents[3]
DBT_PROJECT = PROJECT / "warehouse"

# The six tables that both builds make, the same names in both schemas. Written here rather
# than imported from orbit.star.build, so that this file can be read on its own; a test checks
# that the two lists agree.
TABLES = (
    "fact_order_items",
    "dim_order_profile",
    "dim_date",
    "dim_seller",
    "dim_product",
    "dim_customer",
)

# The columns of a table as the database's catalog describes them: name, position and type.
# format_type() writes the full type, such as numeric(10,2) or smallint.
COLUMNS_SQL = """
SELECT a.attname, format_type(a.atttypid, a.atttypmod)
FROM pg_attribute AS a
JOIN pg_class AS c ON c.oid = a.attrelid
JOIN pg_namespace AS n ON n.oid = c.relnamespace
WHERE n.nspname = %s AND c.relname = %s AND a.attnum > 0 AND NOT a.attisdropped
ORDER BY a.attnum
"""


@dataclass(frozen=True)
class Comparison:
    """The result of comparing one table in two schemas."""

    table: str
    same_columns: bool  # same names, order and types
    left_rows: int  # rows in the first schema (star)
    right_rows: int  # rows in the second schema (analytics)
    only_left: int  # rows of star that analytics lacks (EXCEPT ALL)
    only_right: int  # rows of analytics that star lacks

    @property
    def equal(self) -> bool:
        """True when the two tables hold exactly the same rows with the same columns."""
        return (
            self.same_columns
            and self.left_rows == self.right_rows
            and self.only_left == 0
            and self.only_right == 0
        )


def dbt_command(*args: str) -> list[str]:
    """The command line that runs dbt on Orbit's project.

    In:  dbt's own arguments, such as "build" or "ls", "--select", "+dim_date".
    Out: a list for subprocess: [dbt, build, --project-dir, .../warehouse, --profiles-dir, ...].
    The dbt program is taken from the same virtual environment as this Python.
    """
    dbt = str(Path(sys.executable).with_name("dbt"))
    return [dbt, *args, "--project-dir", str(DBT_PROJECT), "--profiles-dir", str(DBT_PROJECT)]


def columns(conn, schema: str, table: str) -> list[tuple[str, str]]:
    """The (name, type) of every column of schema.table, in order. In: a connection."""
    return [tuple(row) for row in conn.execute(COLUMNS_SQL, (schema, table)).fetchall()]


def compare_table(conn, table: str, left: str = "star", right: str = "analytics") -> Comparison:
    """Compare left.table with right.table: columns, row counts, and EXCEPT ALL both ways.

    In:  a connection, the table's name, the two schemas.
    Out: a Comparison. The schema and table names come from this file, never from a user,
         which is why they can be put into the SQL text.
    """
    same_columns = columns(conn, left, table) == columns(conn, right, table)
    left_rows = conn.execute(f"SELECT count(*) FROM {left}.{table}").fetchone()[0]
    right_rows = conn.execute(f"SELECT count(*) FROM {right}.{table}").fetchone()[0]
    if not same_columns:
        # EXCEPT needs the same columns; without them the rows cannot be compared.
        return Comparison(table, False, left_rows, right_rows, -1, -1)
    only_left = conn.execute(
        f"SELECT count(*) FROM (SELECT * FROM {left}.{table} "
        f"EXCEPT ALL SELECT * FROM {right}.{table}) AS d"
    ).fetchone()[0]
    only_right = conn.execute(
        f"SELECT count(*) FROM (SELECT * FROM {right}.{table} "
        f"EXCEPT ALL SELECT * FROM {left}.{table}) AS d"
    ).fetchone()[0]
    return Comparison(table, True, left_rows, right_rows, only_left, only_right)


def compare(conn, left: str = "star", right: str = "analytics") -> list[Comparison]:
    """Compare all six tables. In: a connection and two schemas. Out: one Comparison each."""
    return [compare_table(conn, table, left, right) for table in TABLES]


def time_command(command: list[str], runs: int) -> list[float]:
    """Run a command `runs` times and return the seconds of each run, from start to finish.

    In:  the command as a list, the number of runs.
    Out: a list of seconds. A failed run stops everything with its error (check=True), so a
         broken build can never be timed as a fast one. Its output is thrown away.
    """
    seconds = []
    for _ in range(runs):
        started = time.perf_counter()
        subprocess.run(command, check=True, cwd=PROJECT, env=os.environ, capture_output=True)
        seconds.append(time.perf_counter() - started)
    return seconds


# ---------------------------------------------------------------------------------------------
# cost: what the tests add to a build ('Tests, contracts and snapshots in dbt')
# ---------------------------------------------------------------------------------------------

# The four commands that `cost` times, by the name it prints. `--exclude-resource-type` leaves
# out a kind of node: test = data tests, unit_test = unit tests.
COST_COMMANDS = {
    "dbt run (models only)": ("run",),
    "dbt build, no tests": (
        "build",
        "--exclude-resource-type",
        "test",
        "--exclude-resource-type",
        "unit_test",
    ),
    "dbt build (all)": ("build",),
    "dbt test (tests only)": ("test",),
}


def dbt_elapsed() -> float:
    """dbt's own time for its last command, from target/run_results.json (no start-up)."""
    results = json.loads((DBT_PROJECT / "target" / "run_results.json").read_text())
    return results["elapsed_time"]


def summary(values: list[float]) -> str:
    """'median 6.98 s  range 6.83 to 7.24 s' for a list of seconds."""
    return f"median {statistics.median(values):5.2f} s   range {min(values):5.2f} to {max(values):5.2f} s"


# ---------------------------------------------------------------------------------------------
# replay: the snapshot of the customers' addresses, run night after night since the shop opened
# ---------------------------------------------------------------------------------------------

# The schema the replay builds into: the snapshot's schema comes from the variable
# snapshot_schema (see warehouse/snapshots/customer_addresses_snapshot.yml), and dbt puts
# "analytics_" in front. The real history, analytics_snapshots, is never touched.
REPLAY_SCHEMA = "replay"
SNAPSHOT = "customer_addresses_snapshot"

# The shop's addresses, one row per order: the person, the moment of purchase, the address.
# The feed of src/orbit/star/scd.py, in the order of int_customer_addresses_as_of (moment,
# then order_id), so that both pick the same order when two have the same moment.
ADDRESS_FEED_SQL = """
SELECT c.customer_unique_id, o.order_purchase_timestamp,
       c.customer_zip_code_prefix, c.customer_city, c.customer_state
FROM orders AS o JOIN customers AS c ON c.customer_id = o.customer_id
ORDER BY c.customer_unique_id, o.order_purchase_timestamp, o.order_id
"""

SNAPSHOT_SQL = f"""
SELECT customer_unique_id, zip_code_prefix, city, state, dbt_valid_from, dbt_valid_to
FROM analytics_{REPLAY_SCHEMA}.{SNAPSHOT}
"""


def replay_nights(first: date, last: date, every: int) -> list[date]:
    """The nights on which the replayed snapshot runs.

    In:  the first and the last day with orders, and the step in days (1 = every night).
    Out: the dates first + 1, first + 1 + every, ... and always last + 1 at the end, so that
         the final run sees every order. A run "on" a date sees the orders placed before
         midnight at its start (as_of = that date).
    Example: first 2016-09-04, last 2016-09-10, every 3 -> 09-05, 09-08, 09-11.
    """
    nights, night = [], first + timedelta(days=1)
    while night <= last:
        nights.append(night)
        night += timedelta(days=every)
    end = last + timedelta(days=1)
    if not nights or nights[-1] != end:
        nights.append(end)
    return nights


@dataclass(frozen=True)
class HistoryComparison:
    """The snapshot's history against scd.py's, version by version."""

    snapshot_versions: int  # rows of the replayed snapshot
    reference_versions: int  # versions scd.py makes from every order
    both: int  # versions equal in both (person, address, valid_from, valid_to)
    only_reference: int  # versions the snapshot does not have as they are
    only_snapshot: int  # versions of the snapshot that scd.py does not have
    people_changed: int  # people with more than one version in scd.py
    people_missed: int  # of them, people whose history the snapshot does not match


def compare_history(snapshot_rows: list[tuple], reference) -> HistoryComparison:
    """Compare the rows of a snapshot with the versions of src/orbit/star/scd.py.

    In:  snapshot_rows: (person, zip, city, state, dbt_valid_from, dbt_valid_to) tuples;
         reference: scd.Version objects (key, attrs, valid_from, valid_to, number).
    Out: a HistoryComparison. A version counts as "both" when the person, the three address
         columns and both moments are equal. The open end is 9999-12-31 on both sides.
    """
    snap = {(r[0], tuple(r[1:4]), r[4], r[5]) for r in snapshot_rows}
    ref = {(v.key, tuple(v.attrs), v.valid_from, v.valid_to) for v in reference}
    changed = {key for key, n in _count_by_key(ref).items() if n > 1}
    differing = {v[0] for v in ref ^ snap}
    return HistoryComparison(
        snapshot_versions=len(snap),
        reference_versions=len(ref),
        both=len(ref & snap),
        only_reference=len(ref - snap),
        only_snapshot=len(snap - ref),
        people_changed=len(changed),
        people_missed=len(changed & differing),
    )


def _count_by_key(versions: set[tuple]) -> dict[str, int]:
    """How many versions each person has. In: a set of (key, ...) tuples. Out: {key: n}."""
    counts: dict[str, int] = {}
    for v in versions:
        counts[v[0]] = counts.get(v[0], 0) + 1
    return counts


def replay(conn, every: int, verbose: bool = True) -> tuple[HistoryComparison, list[float]]:
    """Replay the snapshot night by night into analytics_replay, then compare with scd.py.

    In:  an open connection (autocommit is not needed: it commits its own DROP), the step in
         days, and whether to print progress.
    Out: the comparison and the seconds of each `dbt snapshot` run.
    1. Drop the replay schema, so that the history starts empty, as on the shop's first day.
    2. For each night, run `dbt snapshot --select customer_addresses_snapshot` with the
       variables as_of (the night) and snapshot_schema (replay), inside this Python
       (dbtRunner; a new one each night, because a runner keeps state between commands).
    3. Read the history and compare it with scd.versions_from_history() over every order.
    """
    from dbt.cli.main import dbtRunner  # here: importing this file must not load dbt

    from orbit.star import scd  # the reference of phase 12; only read, never changed

    conn.execute(f"DROP SCHEMA IF EXISTS analytics_{REPLAY_SCHEMA} CASCADE")
    conn.commit()
    first, last = conn.execute(
        "SELECT min(order_purchase_timestamp)::date, max(order_purchase_timestamp)::date "
        "FROM orders"
    ).fetchone()
    conn.commit()  # end the read, so that no transaction stays open while dbt works
    nights = replay_nights(first, last, every)
    seconds = []
    for i, night in enumerate(nights, start=1):
        variables = f"{{as_of: '{night.isoformat()}', snapshot_schema: {REPLAY_SCHEMA}}}"
        args = ["snapshot", "--select", SNAPSHOT, "--vars", variables, "--quiet"]
        args += ["--project-dir", str(DBT_PROJECT), "--profiles-dir", str(DBT_PROJECT)]
        started = time.perf_counter()
        result = dbtRunner().invoke(args)
        seconds.append(time.perf_counter() - started)
        if not result.success:
            raise RuntimeError(f"dbt snapshot failed for the night of {night}")
        if verbose and (i % 50 == 0 or i == len(nights)):
            print(f"  night {i:>4} of {len(nights)}: {night}", flush=True)
    snapshot_rows = conn.execute(SNAPSHOT_SQL).fetchall()
    feed = [(r[0], r[1], tuple(r[2:5])) for r in conn.execute(ADDRESS_FEED_SQL).fetchall()]
    return compare_history(snapshot_rows, scd.versions_from_history(feed)), seconds


def main() -> None:
    """The command line: compare, time, cost or replay."""
    parser = argparse.ArgumentParser(description="Compare the dbt build with orbit.star.build.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("compare", help="are star.* and analytics.* the same tables?")
    timing = sub.add_parser("time", help="time both builds, N runs each, one after the other")
    timing.add_argument("--runs", type=int, default=5, help="runs of each build (default 5)")
    timing.add_argument("--threads", type=int, help="dbt's threads (default: profiles.yml, 4)")
    cost = sub.add_parser("cost", help="time dbt run, build without tests, build, test")
    cost.add_argument("--runs", type=int, default=5, help="runs of each command (default 5)")
    replaying = sub.add_parser("replay", help="run the address snapshot night after night")
    replaying.add_argument("--every", type=int, default=30, help="days between runs (1: nightly)")
    args = parser.parse_args()

    if args.command == "cost":
        # The four commands alternate run by run, so a busy moment of the server hits all.
        wall: dict[str, list[float]] = {name: [] for name in COST_COMMANDS}
        inside: dict[str, list[float]] = {name: [] for name in COST_COMMANDS}
        for _ in range(args.runs):
            for name, dbt_args in COST_COMMANDS.items():
                wall[name] += time_command(dbt_command(*dbt_args), 1)
                inside[name].append(dbt_elapsed())
        for name in COST_COMMANDS:
            print(f"{name:<22} start to finish {summary(wall[name])}")
            print(f"{'':<22} dbt's own time  {summary(inside[name])}   ({args.runs} runs)")
        return

    if args.command == "replay":
        from orbit.data.shop_db import connect

        with connect() as conn:
            result, seconds = replay(conn, args.every)
        print(
            f"\n{len(seconds)} runs of dbt snapshot (every {args.every} days): "
            f"{sum(seconds):.0f} s in all, {summary(seconds)} per run"
        )
        print(f"versions in the snapshot    {result.snapshot_versions:>7,}")
        print(f"versions from scd.py        {result.reference_versions:>7,}")
        print(f"  equal in both             {result.both:>7,}")
        print(f"  only from scd.py (missed) {result.only_reference:>7,}")
        print(f"  only in the snapshot      {result.only_snapshot:>7,}")
        print(f"people who moved            {result.people_changed:>7,}")
        print(f"  whose history differs     {result.people_missed:>7,}")
        return

    if args.command == "compare":
        from orbit.data.shop_db import connect  # here, so importing this file needs no database

        with connect() as conn:
            results = compare(conn)
        print(
            f"{'table':<20} {'columns':<8} {'star rows':>10} {'dbt rows':>10} "
            f"{'only star':>10} {'only dbt':>9}"
        )
        for r in results:
            print(
                f"{r.table:<20} {'same' if r.same_columns else 'DIFFER':<8} "
                f"{r.left_rows:>10,} {r.right_rows:>10,} {r.only_left:>10,} {r.only_right:>9,}"
            )
        verdict = all(r.equal for r in results)
        print("\nAll six tables are equal, row for row." if verdict else "\nNOT equal.")
        sys.exit(0 if verdict else 1)

    # time: both builds alternate run by run, so a busy moment of the server hits both.
    threads = ["--threads", str(args.threads)] if args.threads else []
    builds = {
        "orbit.star.build": [sys.executable, "-m", "orbit.star.build"],
        "dbt build": dbt_command("build", *threads),
    }
    seconds: dict[str, list[float]] = {name: [] for name in builds}
    inside_dbt: list[float] = []  # dbt's own time for the models, without its start-up
    for _ in range(args.runs):
        for name, command in builds.items():
            seconds[name] += time_command(command, 1)
        # run_results.json: the file dbt writes after every run, with the time of the run.
        results = json.loads((DBT_PROJECT / "target" / "run_results.json").read_text())
        inside_dbt.append(results["elapsed_time"])
    seconds["  of which models"] = inside_dbt
    for name, values in seconds.items():
        print(
            f"{name:<18} median {statistics.median(values):5.2f} s   "
            f"range {min(values):5.2f} to {max(values):5.2f} s   ({args.runs} runs)"
        )


if __name__ == "__main__":
    main()
