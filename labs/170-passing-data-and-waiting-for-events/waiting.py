"""Measure what waiting for a late file costs, four ways ('Passing data and waiting for events').

Needs Airflow running with the lab's DAGs (dags/waiting_lab.py) as a second bundle. From the
project folder (~/orbit), in a terminal where the settings are set:

    export ORBIT_LAB_DAGS=labs/170-passing-data-and-waiting-for-events/dags
    pipelines/airflow.sh start
    source pipelines/airflow.sh                     # Airflow's settings in this shell too
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py setup
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_poke
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_reschedule
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_deferrable
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_retries
    uv run python labs/170-passing-data-and-waiting-for-events/waiting.py summary

What the script does:
    1. setup: creates the pool lab_wait (4 slots) and the connection fs_default (type "fs",
       no base folder) that FileSensor asks for, and unpauses the four lab DAGs.
    2. run DAG_ID [--runs 8] [--delay 60]: empties the inbox, starts RUNS runs of the DAG at
       once, each waiting for its own file; DELAY seconds later it writes all the files at the
       same moment, then waits until every run has finished. Every half second it reads the
       metadata database: how many of the runs' task instances are in each state, how many
       slots of the pool are taken (running or queued tasks of lab_wait), and how many worker
       processes of the LocalExecutor are busy (from `ps`). At the end it prints, and appends
       to results.jsonl:
         - the most task instances running, deferred, waiting in "scheduled" (no free slot)
           at one moment BEFORE the files came (the waiting itself);
         - slot-seconds: for how many seconds slots of the pool were held while waiting, added
           up over the runs (8 sensors holding a slot for 60 s = 480 slot-seconds);
         - how long after the files came each task finished (median and the slowest);
         - how many tries, reschedules (a short try that found nothing) and triggers it took.
    3. summary: one line per measurement in results.jsonl, medians per DAG.

Words used below:
    task instance   one task in one run; its state: scheduled (may run, waits for a slot),
                    queued (handed to the executor), running, deferred (waiting in the
                    triggerer), up_for_reschedule (a sensor between two short checks),
                    up_for_retry (failed, waiting for its next try), success, failed
    pool            a named number of slots; deferred tasks do not take one (Airflow's default)
    worker process  one of the LocalExecutor's processes that run tasks; "busy" when it runs one
    slot-seconds    slots held × seconds held, added up: the cost of waiting in worker time
    median          the middle value once the values are sorted
    working_set     Airflow 3.4 keeps one row of task_instance per TRY; the row of the current
                    try has working_set = true, the rows of earlier tries keep their state
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results.jsonl"
INBOX = Path(os.environ.get("ORBIT_LAB_INBOX") or "/tmp/orbit-170/inbox")
DAGS = ("wait_poke", "wait_reschedule", "wait_deferrable", "wait_retries")
POOL = "lab_wait"


def airflow(*args: str) -> None:
    """Run one `airflow` command with this Python (the project's), quietly; stop on failure."""
    subprocess.run([sys.executable, "-m", "airflow", *args], check=True, capture_output=True)


def connect():
    """A connection to Airflow's metadata database (AIRFLOW_DB), as orbit.pipelines.airflow_setup."""
    from orbit.pipelines.airflow_setup import _connect, database_name

    return _connect(database_name())


def setup() -> None:
    """The pool, the connection and the unpaused DAGs that the measurements need."""
    airflow("pools", "set", POOL, "4", "lab 170: four slots for the waiting tasks")
    subprocess.run(  # an error here only means that the connection exists already
        [sys.executable, "-m", "airflow", "connections", "add", "fs_default", "--conn-type", "fs"],
        check=False,
        capture_output=True,
    )
    for dag_id in DAGS:
        airflow("dags", "unpause", dag_id)
    print(f"pool {POOL} (4 slots), connection fs_default, DAGs unpaused: {', '.join(DAGS)}")


def trigger(dag_id: str, run_id: str, conf: dict) -> None:
    """Start one run of a DAG now, the way `airflow dags trigger` does, without a new process."""
    from airflow.api.common.trigger_dag import trigger_dag
    from airflow.utils.types import DagRunTriggeredByType

    trigger_dag(dag_id, run_id=run_id, conf=conf, triggered_by=DagRunTriggeredByType.CLI)


def busy_workers() -> int:
    """How many LocalExecutor worker processes are running a task now (their title says so)."""
    titles = subprocess.run(["ps", "-eo", "args"], check=False, capture_output=True, text=True)
    titles = titles.stdout
    return sum(
        1 for line in titles.splitlines() if "LocalExecutor" in line and "<idle>" not in line
    )


STATES_SQL = """
SELECT t.state, count(*) FROM task_instance t
WHERE t.dag_id = %(dag)s AND t.run_id LIKE %(prefix)s AND t.working_set GROUP BY t.state
"""
POOL_SQL = """
SELECT count(*) FROM task_instance
WHERE pool = %s AND state IN ('running', 'queued') AND working_set
"""
DONE_SQL = """
SELECT t.state, t.end_date, t.try_number,
       (SELECT count(*) FROM task_reschedule r WHERE r.ti_id = t.id) AS reschedules
FROM task_instance t WHERE t.dag_id = %(dag)s AND t.run_id LIKE %(prefix)s AND t.working_set
"""


def run(dag_id: str, runs: int, delay: float) -> dict:
    """Start RUNS runs of DAG_ID, drop their files after DELAY seconds, measure (see the top)."""
    INBOX.mkdir(parents=True, exist_ok=True)
    for old in INBOX.glob("*.csv"):
        old.unlink()  # every run waits for a file that is not there yet
    stamp = datetime.now(UTC).strftime("%H%M%S")
    prefix = f"lab_{stamp}_"
    names = [f"{dag_id}_{stamp}_{i}.csv" for i in range(runs)]
    for i, name in enumerate(names):
        trigger(dag_id, f"{prefix}{i}", {"file": name})
    started = time.time()
    print(f"{runs} runs of {dag_id} started; the files come in {delay:.0f} s")
    peaks = {"running": 0, "deferred": 0, "scheduled": 0, "pool": 0, "workers": 0}
    slot_seconds = 0.0
    dropped_at = None
    sql = {"dag": dag_id, "prefix": prefix + "%"}
    with connect() as conn:
        while True:
            now = time.time()
            if dropped_at is None and now - started >= delay:
                for name in names:  # all files at the same moment
                    (INBOX / name).write_text("order_id\n1\n")
                dropped_at = datetime.now(UTC)
                print(f"files written at {dropped_at:%H:%M:%S.%f}")
            states = dict(conn.execute(STATES_SQL, sql).fetchall())
            if dropped_at is None and now - started > 10:  # the waiting, once it has begun
                pool = conn.execute(POOL_SQL, (POOL,)).fetchone()[0]
                peaks["running"] = max(peaks["running"], states.get("running", 0))
                peaks["deferred"] = max(peaks["deferred"], states.get("deferred", 0))
                peaks["scheduled"] = max(peaks["scheduled"], states.get("scheduled", 0))
                peaks["pool"] = max(peaks["pool"], pool)
                peaks["workers"] = max(peaks["workers"], busy_workers())
                slot_seconds += pool * 0.5
            finished = states.get("success", 0) + states.get("failed", 0)
            if dropped_at is not None and finished == runs:
                break
            if now - started > delay + 600:
                print("gave up waiting for the runs", file=sys.stderr)
                break
            time.sleep(0.5)
        rows = conn.execute(DONE_SQL, sql).fetchall()
    after = [(end - dropped_at).total_seconds() for state, end, _, _ in rows if end]
    result = {
        "dag": dag_id,
        "runs": runs,
        "delay": delay,
        "at": stamp,
        "success": sum(1 for r in rows if r[0] == "success"),
        "peak_running": peaks["running"],
        "peak_deferred": peaks["deferred"],
        "peak_scheduled_no_slot": peaks["scheduled"],
        "peak_pool_slots": peaks["pool"],
        "peak_busy_workers": peaks["workers"],
        "slot_seconds_waiting": round(slot_seconds, 1),
        "after_file_median": round(statistics.median(after), 2) if after else None,
        "after_file_max": round(max(after), 2) if after else None,
        "tries_max": max(r[2] for r in rows),
        "reschedules": sum(r[3] for r in rows),
    }
    with RESULTS.open("a") as out:
        out.write(json.dumps(result) + "\n")
    print(json.dumps(result, indent=1))
    return result


def summary() -> None:
    """Medians per DAG over every measurement in results.jsonl."""
    rows = [json.loads(line) for line in RESULTS.read_text().splitlines() if line.strip()]
    keys = (
        "peak_running",
        "peak_deferred",
        "peak_scheduled_no_slot",
        "peak_pool_slots",
        "peak_busy_workers",
        "slot_seconds_waiting",
        "after_file_median",
        "after_file_max",
        "tries_max",
        "reschedules",
    )
    for dag_id in DAGS:
        mine = [r for r in rows if r["dag"] == dag_id]
        if not mine:
            continue
        medians = {k: statistics.median(r[k] for r in mine) for k in keys}
        line = ", ".join(f"{k} {v:g}" for k, v in medians.items())
        print(f"{dag_id} ({len(mine)} measurements, medians): {line}")


def main(argv: list[str] | None = None) -> int:
    """The command line: setup | run DAG_ID [--runs N] [--delay S] | summary."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("setup")
    go = commands.add_parser("run")
    go.add_argument("dag_id", choices=DAGS)
    go.add_argument("--runs", type=int, default=8)
    go.add_argument("--delay", type=float, default=60.0)
    commands.add_parser("summary")
    args = parser.parse_args(argv)
    if args.command == "setup":
        setup()
    elif args.command == "run":
        run(args.dag_id, args.runs, args.delay)
    else:
        summary()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
