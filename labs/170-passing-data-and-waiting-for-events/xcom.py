"""Measure what an XCom costs, by its size ('Passing data and waiting for events').

Needs Airflow running with the lab's DAGs (see waiting.py for the start). From ~/orbit, with
the settings of pipelines/airflow.sh in the shell (`source pipelines/airflow.sh`):

    uv run python labs/170-passing-data-and-waiting-for-events/xcom.py run --runs 3
    uv run python labs/170-passing-data-and-waiting-for-events/xcom.py nightly

What the script does:
    1. run: unpauses xcom_sizes, starts it RUNS times one after the other (each run pushes
       1 KB, 100 KB, 1 MB, 10 MB and 50 MB through XCom, see dags/xcom_lab.py), waits for
       each, and prints per size: the state of the push and the pull, how long each took (the
       task's duration in task_instance), and how many bytes the XCom takes in the table
       xcom_v2 (octet_length of the JSON text, and pg_column_size: the bytes PostgreSQL
       stores, after its own compression). Then the medians over the runs.
    2. nightly: the XComs of the newest run of the nightly DAG, task by task, with their size
       in bytes: what the real DAG hands on.

Words used below:
    XCom            a small value one task hands to another, kept in the metadata database
    JSONB           PostgreSQL's binary form of JSON, the type of xcom_v2.value
    pg_column_size  PostgreSQL's function that says how many bytes one stored value takes
    TOAST           PostgreSQL's way of storing a large value apart from its row, compressed
                    when it can be
    median          the middle value once the values are sorted
"""

from __future__ import annotations

import argparse
import statistics
import time
from datetime import UTC, datetime

from waiting import airflow, connect, trigger  # the helpers of the waiting measurement

SIZES_SQL = """
SELECT t.task_id, t.region_index AS map_index, t.state, t.duration,
       octet_length(x.value::text) AS json_bytes, pg_column_size(x.value) AS stored_bytes
FROM task_instance t
LEFT JOIN xcom_v2 x ON x.task_instance_id = t.id AND x.key = 'return_value'
WHERE t.dag_id = 'xcom_sizes' AND t.run_id = %s AND t.task_id IN ('push', 'pull')
  AND t.working_set
ORDER BY t.region_index, t.task_id
"""

NIGHTLY_SQL = """
SELECT t.task_id, t.state, octet_length(x.value::text) AS json_bytes, x.value::text AS value
FROM task_instance t
LEFT JOIN xcom_v2 x ON x.task_instance_id = t.id AND x.key = 'return_value'
WHERE t.dag_id = 'nightly' AND t.working_set
  AND t.run_id = (SELECT run_id FROM dag_run WHERE dag_id = 'nightly' AND state = 'success'
                  ORDER BY end_date DESC LIMIT 1)
ORDER BY t.start_date
"""

SIZES = [1_000, 100_000, 1_000_000, 10_000_000, 50_000_000]


def wait_for(conn, dag_id: str, run_id: str, limit: float = 600) -> str:
    """Wait until the run has finished; return its state ("success" or "failed")."""
    started = time.time()
    while time.time() - started < limit:
        row = conn.execute(
            "SELECT state FROM dag_run WHERE dag_id = %s AND run_id = %s", (dag_id, run_id)
        ).fetchone()
        if row and row[0] in ("success", "failed"):
            return row[0]
        time.sleep(1)
    return "timeout"


def run(runs: int) -> None:
    """Start xcom_sizes RUNS times, one after the other, and print the cost of each size."""
    airflow("dags", "unpause", "xcom_sizes")
    seen: dict[tuple[str, int], list[tuple]] = {}
    with connect() as conn:
        for i in range(runs):
            run_id = f"lab_xcom_{datetime.now(UTC):%H%M%S}_{i}"
            trigger("xcom_sizes", run_id, {"sizes": SIZES})
            state = wait_for(conn, "xcom_sizes", run_id)
            print(f"run {run_id}: {state}")
            for task_id, index, ti_state, duration, json_bytes, stored in conn.execute(
                SIZES_SQL, (run_id,)
            ).fetchall():
                print(
                    f"  {task_id:4} size {SIZES[index]:>10,}: {ti_state:8} "
                    f"{(duration or 0):6.2f} s  JSON {json_bytes or 0:>11,} B  "
                    f"stored {stored or 0:>11,} B"
                )
                seen.setdefault((task_id, index), []).append((ti_state, duration, stored))
    print("\nmedians over the runs:")
    for (task_id, index), rows in sorted(seen.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        durations = [d for _, d, _ in rows if d is not None]
        stored = [s for _, _, s in rows if s is not None]
        states = ",".join(sorted({s for s, _, _ in rows}))
        print(
            f"  {task_id:4} size {SIZES[index]:>10,}: {states:8} "
            f"duration {statistics.median(durations) if durations else 0:6.2f} s  "
            f"stored {int(statistics.median(stored)) if stored else 0:>11,} B"
        )


def nightly() -> None:
    """Print the XComs of the newest successful nightly run, with their sizes."""
    with connect() as conn:
        for task_id, state, json_bytes, value in conn.execute(NIGHTLY_SQL).fetchall():
            print(f"{task_id:8} {state:8} {json_bytes or 0:>5} B  {value}")


def main(argv: list[str] | None = None) -> int:
    """The command line: run [--runs N] | nightly."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    go = commands.add_parser("run")
    go.add_argument("--runs", type=int, default=3)
    commands.add_parser("nightly")
    args = parser.parse_args(argv)
    if args.command == "run":
        run(args.runs)
    else:
        nightly()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
