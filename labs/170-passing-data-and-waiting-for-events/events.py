"""Measure DAGs started by assets and by an outside event ('Passing data and waiting for events').

Needs Airflow running with the lab's DAGs (see waiting.py for the start), the nightly DAG
unpaused, and the partner's files of the days in the landing folder. From ~/orbit, with the
settings of pipelines/airflow.sh in the shell (`source pipelines/airflow.sh`):

    uv run python labs/170-passing-data-and-waiting-for-events/events.py unpause
    pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-03"}'   # or a backfill
    uv run python labs/170-passing-data-and-waiting-for-events/events.py assets --since 10m
    uv run python labs/170-passing-data-and-waiting-for-events/events.py signal --times 5

What the script does:
    1. unpause: unpauses nightly, the three DAGs of dags/events_lab.py, and warehouse (the dbt
       build of 'CI/CD for data', which needs a release: `release deploy` first).
    2. assets [--since 10m]: every event of the asset LAKE_ORDERS recorded in that time
       (table asset_event), with the run of the nightly DAG that made it and its day; then,
       for each consumer DAG (orders_ready, orders_ready_batched, warehouse), its runs: how
       many events each run received (table dagrun_asset_event), how many mapped copies of
       `summarize` it started (one per day; warehouse has none), and how long after the event the run was queued and its first
       task started. Medians at the end.
    3. signal [--times 5] [--gap 20]: writes the file ready.flag into the inbox TIMES times,
       GAP seconds apart, and for each one waits for the run of partner_signal that it starts
       (the watcher in the triggerer deletes the file and records an asset event); prints the
       seconds from writing the file to the event, to the run being queued, and to its end.

Words used below:
    asset event     "this asset was updated" (by a task's outlet, or by a watcher)
    consumer        a DAG scheduled on an asset: started by its events
    mapped copy     one copy of a task made at run time by .expand(), one per item
    queued_at       when the scheduler created the run; start_date: when it began running
    median          the middle value once the values are sorted
"""

from __future__ import annotations

import argparse
import os
import statistics
import time
from datetime import UTC, datetime, timedelta
from pathlib import Path

from waiting import airflow, connect  # the helpers of the waiting measurement

INBOX = Path(os.environ.get("ORBIT_LAB_INBOX") or "/tmp/orbit-170/inbox")
CONSUMERS = ("orders_ready", "orders_ready_batched", "warehouse")

EVENTS_SQL = """
SELECT e.id, e.timestamp, e.source_run_id, e.extra->>'day' AS day, e.extra::text
FROM asset_event e JOIN asset a ON a.id = e.asset_id
WHERE a.name = 'orbit_lake_orders' AND e.timestamp >= %s ORDER BY e.timestamp
"""

RUNS_SQL = """
SELECT r.run_id, r.queued_at, r.start_date, r.state,
       count(DISTINCT d.event_id) AS events,
       min(e.timestamp) AS first_event, max(e.timestamp) AS last_event,
       (SELECT count(*) FROM task_instance t WHERE t.dag_id = r.dag_id AND t.run_id = r.run_id
          AND t.task_id = 'summarize' AND t.region_index >= 0 AND t.working_set) AS mapped,
       (SELECT min(t.start_date) FROM task_instance t
          WHERE t.dag_id = r.dag_id AND t.run_id = r.run_id AND t.working_set) AS first_task
FROM dag_run r
JOIN dagrun_asset_event d ON d.dag_run_id = r.id
JOIN asset_event e ON e.id = d.event_id
WHERE r.dag_id = %s AND e.timestamp >= %s
GROUP BY r.id ORDER BY r.queued_at
"""


def since(text: str) -> datetime:
    """'10m' or '2h' -> that long ago, in UTC."""
    unit = {"m": 60, "h": 3600}[text[-1]]
    return datetime.now(UTC) - timedelta(seconds=float(text[:-1]) * unit)


def assets(start: datetime) -> None:
    """Print the events of LAKE_ORDERS since `start` and what each consumer did with them."""
    with connect() as conn:
        events = conn.execute(EVENTS_SQL, (start,)).fetchall()
        print(f"{len(events)} event(s) of orbit_lake_orders since {start:%H:%M:%S} UTC")
        for _, at, run_id, day, extra in events:
            print(f"  {at:%H:%M:%S.%f} day {day} from {run_id}: {extra}")
        for dag_id in CONSUMERS:
            runs = conn.execute(RUNS_SQL, (dag_id, start)).fetchall()
            queued, first = [], []
            print(f"{dag_id}: {len(runs)} run(s)")
            for run_id, q, s, state, n, e1, e2, mapped, task in runs:
                q_after = (q - e2).total_seconds()
                t_after = (task - e2).total_seconds() if task else None
                queued.append(q_after)
                if t_after is not None:
                    first.append(t_after)
                print(
                    f"  {run_id}: {state}, {n} event(s), {mapped} mapped summarize; queued "
                    f"{q_after:.2f} s and first task {t_after if t_after is None else round(t_after, 2)} s "
                    "after its last event"
                )
            if runs:
                print(
                    f"  medians: queued {statistics.median(queued):.2f} s, first task "
                    f"{statistics.median(first) if first else float('nan'):.2f} s after the event"
                )


def unpause() -> None:
    """Unpause the producer, the consumers and partner_signal."""
    for dag_id in ("nightly", *CONSUMERS, "partner_signal"):
        airflow("dags", "unpause", dag_id)
    print(f"unpaused: nightly, {', '.join(CONSUMERS)}, partner_signal")


def signal(times: int, gap: float) -> None:
    """Write ready.flag TIMES times and measure how fast partner_signal starts each time."""
    INBOX.mkdir(parents=True, exist_ok=True)
    flag = INBOX / "ready.flag"
    to_event, to_queued, to_end = [], [], []
    with connect() as conn:
        for i in range(times):
            before = conn.execute(
                "SELECT count(*) FROM dag_run WHERE dag_id = 'partner_signal'"
            ).fetchone()[0]
            written = datetime.now(UTC)
            flag.write_text(f"ready {i}\n")
            row = None
            for _ in range(240):  # at most 120 s
                row = conn.execute(
                    "SELECT queued_at, end_date, state, (SELECT max(e.timestamp) FROM "
                    "asset_event e JOIN asset a ON a.id = e.asset_id WHERE a.name = "
                    "'partner_ready') FROM dag_run WHERE dag_id = 'partner_signal' "
                    "ORDER BY queued_at DESC LIMIT 1 OFFSET 0"
                ).fetchone()
                count = conn.execute(
                    "SELECT count(*) FROM dag_run WHERE dag_id = 'partner_signal'"
                ).fetchone()[0]
                if count > before and row[2] in ("success", "failed"):
                    break
                time.sleep(0.5)
            queued, ended, state, event = row
            to_event.append((event - written).total_seconds())
            to_queued.append((queued - written).total_seconds())
            to_end.append((ended - written).total_seconds())
            print(
                f"flag {i}: event after {to_event[-1]:.2f} s, run queued after "
                f"{to_queued[-1]:.2f} s, run {state} after {to_end[-1]:.2f} s; "
                f"flag file still there: {flag.exists()}"
            )
            time.sleep(gap)
    print(
        f"medians: event {statistics.median(to_event):.2f} s, queued "
        f"{statistics.median(to_queued):.2f} s, finished {statistics.median(to_end):.2f} s"
    )


def main(argv: list[str] | None = None) -> int:
    """The command line: unpause | assets [--since 10m] | signal [--times N] [--gap S]."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("unpause")
    a = commands.add_parser("assets")
    a.add_argument("--since", default="10m")
    s = commands.add_parser("signal")
    s.add_argument("--times", type=int, default=5)
    s.add_argument("--gap", type=float, default=20.0)
    args = parser.parse_args(argv)
    if args.command == "unpause":
        unpause()
    elif args.command == "assets":
        assets(since(args.since))
    else:
        signal(args.times, args.gap)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
