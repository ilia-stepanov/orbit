"""Runs that belong to a day of data: backfill windows, run plans, catchup, and backfill reports.

'Run for a date: backfill and catchup' builds this module. Every run of the nightly DAG
(pipelines/dags/nightly.py) is about ONE day of data, written down by Airflow as the run's
data interval: the run due at 02:00 on 4 August 2018 (shop clock) is about the 24 hours before
it, and its logical date (the start of that interval) is 3 August. A BACKFILL creates such runs
for past days on purpose; CATCHUP is what the scheduler does with nights it missed. This module
answers the questions around them, without starting Airflow:

How to run it, from the project folder (~/orbit):

    # Which --from-date and --to-date make `airflow backfill create` run exactly these days?
    uv run python -m orbit.pipelines.backfill window 2018-01-01 2018-03-31

    # The runs a backfill of these days creates: day of data, logical date, when each run is
    # due on the shop's clock and in UTC, the hours since the run before (summer time!), and
    # any gap or overlap between one run's data interval and the next
    uv run python -m orbit.pipelines.backfill plan 2018-02-14 2018-02-21
    uv run python -m orbit.pipelines.backfill plan 2018-02-14 2018-02-21 --data-intervals

    # What the scheduler would start right now with catchup=False and with catchup=True
    uv run python -m orbit.pipelines.backfill catchup

    # How a backfill went, from Airflow's metadata database: runs and their states, the wall
    # time, the busiest moment (runs at once), the median run, each task's median time
    uv run python -m orbit.pipelines.backfill report            # the latest backfill
    uv run python -m orbit.pipelines.backfill report --id 3

pipelines/airflow.sh uses `window` for its command `backfill FIRST LAST`.

What the module does:
    1. window(): turns "the days of data FIRST to LAST" into the two moments that
       `airflow backfill create` wants, on the shop's clock and written with their offset from
       UTC: midnight at the start of the day AFTER FIRST, and the last second of the day after
       LAST. Why the day after: Airflow 3.4.1 compares the window with the moment each run is
       DUE (run_after, the end of its data interval), not with its logical date, when the
       timetable has an interval (we saw it with --dry-run); the run for day D is due at
       02:00 of D + 1.
    2. nightly_timetable(): reads the DAG file and returns its timetable (the object that says
       when runs are due) in the form Airflow's scheduler uses.
    3. plan(): asks that timetable for every run between two days, as a backfill does, and
       describes each one, with any gap or overlap between one run's data interval and the
       next; the day of data comes from nightly_steps.pick_day(), the rule the tasks use.
       data_interval_timetable() builds the other kind of cron timetable, to compare.
    4. scheduled_runs(): the runs the scheduler would create from start_date up to "now", with
       catchup on or off: the same question the scheduler asks the timetable in its loop.
    5. report(): reads the tables backfill, backfill_dag_run, dag_run and task_instance of the
       metadata database (the database `airflow`, see airflow_setup.py): runs and states, wall
       time, median run, the most runs and tasks running at once (and pickups: the load on the
       source), each task's median time.

Words used below:
    data interval    the stretch of time a run is about: data_interval_start to
                     data_interval_end; Airflow's logical_date is its start
    run_after        the moment a run is due; for a scheduled or backfill run, the end of its
                     data interval
    timetable        the part of a DAG that says when runs are due and what interval each
                     one covers; a cron line becomes a CronTriggerTimetable
    backfill         runs created for a range of past logical dates, on purpose
    catchup          when the scheduler finds nights it missed (the DAG was paused or new),
                     catchup=True starts one run per missed night, catchup=False only the
                     latest one
    offset           how far a clock is from UTC at a moment: -02:00 in Sao Paulo's summer
                     until 2019, -03:00 otherwise
    peak concurrency the largest number of runs that were running at the same moment
"""

from __future__ import annotations

import argparse
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from orbit.pipelines import nightly_steps

PROJECT = nightly_steps.PROJECT
DAG_FILE = PROJECT / "pipelines" / "dags" / "nightly.py"
SHOP_TZ = "America/Sao_Paulo"


# --- 1. The window of a backfill --------------------------------------------------------------


def window(first: date, last: date, tz: str = SHOP_TZ) -> tuple[datetime, datetime]:
    """The --from-date and --to-date of a backfill of the days first..last (both included).

    In:  the first and the last day of data; the shop's time zone.
    Out: (00:00 of the day after `first`, 23:59:59 of the day after `last`), both on the shop's
         clock, as datetimes with their time zone. Raises ValueError if last is before first.
    The runs for the days first..last are due at 02:00 of the days after them, and Airflow
    keeps the runs DUE inside the window (both ends included). Why not "--from-date FIRST
    --to-date LAST": Airflow reads a bare date as midnight UTC, and compares it with the
    moment a run is due: that gives the days FIRST - 1 to LAST - 2, two days wrong.
    """
    if last < first:
        raise ValueError(f"the last day {last} is before the first day {first}")
    zone = ZoneInfo(tz)
    one_day = timedelta(days=1)
    start = datetime.combine(first + one_day, time(0, 0), zone)
    end = datetime.combine(last + one_day, time(23, 59, 59), zone)
    return start, end


# --- 2. The DAG's timetable -------------------------------------------------------------------


def nightly_timetable(dag_file: Path = DAG_FILE):
    """The timetable of the nightly DAG, as the scheduler uses it.

    The DAG file builds a timetable of the Task SDK (the part of Airflow that DAG files use);
    Airflow's own encode and decode turn it into the scheduler's version, which can answer
    "which run comes next?". Airflow is imported here, not at the top, so that `window` works
    without it.
    """
    import runpy

    from airflow.serialization.decoders import decode_timetable
    from airflow.serialization.encoders import encode_timetable

    dag = runpy.run_path(str(dag_file))["dag"]  # read the DAG file, as the dag-processor does
    return decode_timetable(encode_timetable(dag.timetable))


def _infos(timetable, earliest: datetime, latest: datetime, catchup: bool = True):
    """Ask the timetable for one run after another, as the scheduler and a backfill do.

    In:  the timetable; the earliest and latest logical date allowed; catchup.
    Out: the DagRunInfo objects (run_after, data_interval) in order.
    """
    import pendulum
    from airflow.timetables.base import TimeRestriction

    restriction = TimeRestriction(
        pendulum.instance(earliest), pendulum.instance(latest), catchup=catchup
    )
    info = None
    while True:
        info = timetable.next_dagrun_info(
            last_automated_data_interval=info.data_interval if info else None,
            restriction=restriction,
        )
        if info is None:
            return
        yield info


# --- 3. The plan of a backfill ----------------------------------------------------------------


def data_interval_timetable(dag_file: Path = DAG_FILE):
    """The other kind of cron timetable, for comparison: CronDataIntervalTimetable.

    Same cron line and time zone as the nightly DAG, but each run's interval runs from one
    tick of the cron line to the next (23 or 25 hours on the nights the clocks change),
    instead of a fixed 24 hours before the tick.
    """
    from airflow.timetables.interval import CronDataIntervalTimetable

    ours = nightly_timetable(dag_file)
    zone = getattr(ours._timezone, "name", str(ours._timezone))  # the DAG's own time zone
    return CronDataIntervalTimetable(ours._expression, timezone=zone)


def plan(
    first: date, last: date, timetable=None, tz: str = SHOP_TZ, data_intervals: bool = False
) -> list[dict]:
    """The runs a backfill of the days first..last creates, one dictionary per run.

    In:  the first and last day of data; a timetable (None = the nightly DAG's own); the
         shop's time zone; data_intervals=True: use data_interval_timetable() instead, to
         compare (its window is compared with the logical date, so it is one day earlier).
    Out: keys day (the day of data, by the tasks' own rule), logical_utc, logical_shop (the
         logical date = the start of the data interval, in UTC and on the shop's clock),
         due_shop and due_utc (run_after = the end of the interval), hours (hours since the
         run before was due), gap (hours from the end of the run before's interval to the
         start of this one: 0 = they touch, more = a gap that belongs to no run, less = an
         overlap that belongs to two); hours and gap are None for the first run.
    """
    if data_intervals:
        timetable = timetable or data_interval_timetable()
        start, end = window(first - timedelta(days=1), last - timedelta(days=1), tz)
    else:
        timetable = timetable or nightly_timetable()
        start, end = window(first, last, tz)
    zone = ZoneInfo(tz)
    settings = nightly_steps.Settings(data=Path("."), python=("python",), tz=tz)
    rows, before = [], None
    for info in _infos(timetable, start, end):
        due = info.run_after
        rows.append(
            {
                "day": nightly_steps.pick_day(
                    "", due, settings, interval_end=info.data_interval.end, run_type="backfill"
                ),
                "logical_utc": info.logical_date.astimezone(UTC),
                "logical_shop": info.logical_date.astimezone(zone),
                "due_shop": due.astimezone(zone),
                "due_utc": due.astimezone(UTC),
                "hours": None
                if before is None
                else (due - before.run_after).total_seconds() / 3600,
                "gap": None
                if before is None
                else (info.data_interval.start - before.data_interval.end).total_seconds() / 3600,
            }
        )
        before = info
    return rows


def print_plan(rows: list[dict]) -> None:
    """Print the plan as a table: one line per run, then the number of runs."""
    print(
        f"{'day of data':11s}  {'logical date (UTC)':19s}  {'logical (shop)':22s}"
        f"  {'due (shop clock)':22s}  {'due (UTC)':16s}  hours  gap"
    )
    for r in rows:
        hours = "" if r["hours"] is None else f"{r['hours']:.0f}"
        # gap: blank when the intervals touch; "+1 h" = an hour in no interval, "-1 h" = in two
        gap = "" if not r["gap"] else f"{r['gap']:+.0f} h"
        print(
            f"{r['day']:11s}  {r['logical_utc']:%Y-%m-%d %H:%M} UTC"
            f"  {r['logical_shop'].isoformat(sep=' ')[:22]:22s}"
            f"  {r['due_shop'].isoformat(sep=' ')[:22]:22s}"
            f"  {r['due_utc']:%Y-%m-%d %H:%M}  {hours:>5s}  {gap}"
        )
    print(f"{len(rows)} runs")


# --- 4. Catchup -------------------------------------------------------------------------------


def scheduled_runs(timetable, start: datetime, now: datetime, catchup: bool) -> list[datetime]:
    """The run_after of every run the scheduler would create by `now`, from `start` on.

    In:  the timetable; the DAG's start_date; the moment to look from; catchup.
    Out: the moments the runs are due, oldest first. With catchup=False the timetable offers
         only the most recent tick that is not after now; with catchup=True every tick from
         start_date on.
    With catchup=False the timetable reads the real clock (Airflow's utcnow()), not `now`:
    mock.patch replaces that clock with `now` while we ask, so that "now" can be any moment.
    """
    from unittest import mock

    import pendulum

    moment = pendulum.instance(now)
    found = []
    with mock.patch("airflow.timetables.trigger.utcnow", return_value=moment):
        for info in _infos(timetable, start, now + timedelta(days=400), catchup):
            if info.run_after > moment:
                break  # the next run is in the future: the scheduler waits for it
            found.append(info.run_after)
    return found


# --- 5. The report of a backfill --------------------------------------------------------------

# One backfill: its settings, its runs, the busiest moment, and the reasons runs were NOT made.
#   events: +1 at every run's start, -1 at its end; the running sum is the number of runs
#   running at each moment, and its maximum is the peak concurrency.
REPORT_SQL = """
WITH runs AS (
    SELECT run_id, state, start_date, end_date FROM dag_run WHERE backfill_id = %(id)s
),
events AS (
    SELECT start_date AS at, 1 AS change FROM runs WHERE start_date IS NOT NULL
    UNION ALL
    SELECT end_date, -1 FROM runs WHERE end_date IS NOT NULL
),
running AS (
    SELECT sum(change) OVER (ORDER BY at, change) AS now_running FROM events
)
SELECT b.id, b.dag_id, b.from_date, b.to_date, b.max_active_runs, b.reprocess_behavior,
       b.created_at, b.completed_at,
       (SELECT count(*) FROM runs) AS runs,
       (SELECT count(*) FROM runs WHERE state = 'success') AS success,
       (SELECT count(*) FROM runs WHERE state = 'failed') AS failed,
       (SELECT EXTRACT(EPOCH FROM max(end_date) - min(start_date)) FROM runs) AS wall_seconds,
       (SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY EXTRACT(EPOCH FROM end_date - start_date))
          FROM runs WHERE state = 'success') AS median_run_seconds,
       (SELECT max(now_running) FROM running) AS peak_running,
       (SELECT count(*) FROM backfill_dag_run d
          WHERE d.backfill_id = b.id AND d.exception_reason IS NOT NULL) AS not_created
FROM backfill b
WHERE b.id = %(id)s
"""

# The median time of each task over the runs of the backfill. A run that was run again
# (cleared) keeps rows of its earlier tries in task_instance in Airflow 3.4.1, so only the
# newest row of every task of every run counts (DISTINCT ON keeps the first row of each
# group, in the order given: the highest try_number, then the latest change).
TASKS_SQL = """
WITH latest AS (
    SELECT DISTINCT ON (t.run_id, t.task_id) t.task_id, t.state, t.duration
    FROM task_instance t JOIN dag_run r ON r.dag_id = t.dag_id AND r.run_id = t.run_id
    WHERE r.backfill_id = %(id)s
    ORDER BY t.run_id, t.task_id, t.try_number DESC, t.updated_at DESC
)
SELECT task_id,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY duration)
           FILTER (WHERE state = 'success') AS median_seconds,
       count(*) FILTER (WHERE state = 'success') AS success,
       count(*) FILTER (WHERE state <> 'success') AS other
FROM latest
GROUP BY task_id ORDER BY median_seconds DESC NULLS LAST
"""


# The busiest moments of the TASKS of one backfill: how many task instances were running at
# the same moment, all tasks together, `pickup` alone (the one that touches the source), and
# `orders` + `check` (the tasks of the pool orbit_lake, 'Retries, alerts and limits').
# The same +1/-1 trick as above, on the newest try of every task of every run; CASE keeps
# the changes of some tasks only, for their own running sum. waited: how long the lake's tasks
# waited between "scheduled" (ready to run) and their start, the median, in seconds.
PEAKS_SQL = """
WITH latest AS (
    SELECT DISTINCT ON (t.run_id, t.task_id) t.task_id, t.start_date, t.end_date,
           t.scheduled_dttm
    FROM task_instance t JOIN dag_run r ON r.dag_id = t.dag_id AND r.run_id = t.run_id
    WHERE r.backfill_id = %(id)s
    ORDER BY t.run_id, t.task_id, t.try_number DESC, t.updated_at DESC
),
events AS (
    SELECT task_id, start_date AS at, 1 AS change FROM latest WHERE start_date IS NOT NULL
    UNION ALL
    SELECT task_id, end_date, -1 FROM latest WHERE end_date IS NOT NULL AND start_date IS NOT NULL
),
running AS (
    SELECT sum(change) OVER w AS tasks_running,
           sum(CASE WHEN task_id = 'pickup' THEN change ELSE 0 END) OVER w AS pickups_running,
           sum(CASE WHEN task_id IN ('orders', 'check') THEN change ELSE 0 END) OVER w
               AS lake_running
    FROM events
    WINDOW w AS (ORDER BY at, change)
)
SELECT max(tasks_running) AS peak_tasks, max(pickups_running) AS peak_pickups,
       max(lake_running) AS peak_lake,
       (SELECT percentile_cont(0.5) WITHIN GROUP (
                   ORDER BY EXTRACT(EPOCH FROM start_date - scheduled_dttm))
          FROM latest WHERE task_id IN ('orders', 'check')) AS lake_waited
FROM running
"""


def report(backfill_id: int | None = None) -> tuple[dict, list[dict]]:
    """One backfill from the metadata database: (its summary, its tasks' medians).

    In:  the backfill's id; None = the latest backfill.
    Out: a dictionary of REPORT_SQL's columns, and one dictionary per task.
    """
    from orbit.pipelines import airflow_setup

    with airflow_setup._connect(airflow_setup.database_name()) as conn:
        if backfill_id is None:
            row = conn.execute("SELECT max(id) FROM backfill").fetchone()
            if row is None or row[0] is None:
                raise SystemExit("no backfill in the metadata database yet")
            backfill_id = row[0]
        cursor = conn.execute(REPORT_SQL, {"id": backfill_id})
        names = [c.name for c in cursor.description]
        found = cursor.fetchone()
        if found is None:
            raise SystemExit(f"no backfill with id {backfill_id}")
        summary = dict(zip(names, found, strict=True))
        cursor = conn.execute(PEAKS_SQL, {"id": backfill_id})
        names = [c.name for c in cursor.description]
        summary.update(zip(names, cursor.fetchone(), strict=True))
        cursor = conn.execute(TASKS_SQL, {"id": backfill_id})
        names = [c.name for c in cursor.description]
        tasks = [dict(zip(names, r, strict=True)) for r in cursor.fetchall()]
    return summary, tasks


def print_report(summary: dict, tasks: list[dict]) -> None:
    """Print a backfill's summary and its tasks' medians."""

    def secs(value) -> str:
        return "-" if value is None else f"{float(value):.2f} s"

    s = summary
    print(
        f"backfill {s['id']} of {s['dag_id']}: runs due {s['from_date']:%Y-%m-%d %H:%M} to "
        f"{s['to_date']:%Y-%m-%d %H:%M} UTC, max_active_runs {s['max_active_runs']}, "
        f"reprocess {s['reprocess_behavior']}"
    )
    print(
        f"  runs {s['runs']}: {s['success']} success, {s['failed']} failed;"
        f" days not run again (already there): {s['not_created']}"
    )
    print(f"  completed: {s['completed_at'] or 'not yet'}")
    print(f"  wall time, first start to last end: {secs(s['wall_seconds'])}")
    print(f"  a run, start to end (median): {secs(s['median_run_seconds'])}")
    print(f"  runs running at the same moment, at most: {s['peak_running'] or 0}")
    print(
        f"  tasks running at the same moment, at most: {s.get('peak_tasks') or 0}"
        f" (pickup: {s.get('peak_pickups') or 0}, orders + check: {s.get('peak_lake') or 0})"
    )
    if s.get("lake_waited") is not None:
        print(f"  orders and check, from scheduled to started (median): {secs(s['lake_waited'])}")
    if tasks:
        print("  task      median     success  other")
        for t in tasks:
            print(
                f"  {t['task_id']:8s}  {secs(t['median_seconds']):>9s}  {t['success']:7d}"
                f"  {t['other']:5d}"
            )


# --- The terminal -----------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The command line: window, plan, catchup, report."""
    parser = argparse.ArgumentParser(description="Backfill windows, run plans and reports.")
    sub = parser.add_subparsers(dest="command", required=True)
    w = sub.add_parser("window", help="--from-date and --to-date for the days FIRST..LAST")
    p = sub.add_parser("plan", help="the runs a backfill of the days FIRST..LAST creates")
    for each in (w, p):
        each.add_argument("first", type=date.fromisoformat, help="first day of data, YYYY-MM-DD")
        each.add_argument("last", type=date.fromisoformat, help="last day of data, YYYY-MM-DD")
    p.add_argument(
        "--data-intervals",
        action="store_true",
        help="compare: the same cron line as a CronDataIntervalTimetable (tick to tick)",
    )
    c = sub.add_parser("catchup", help="what the scheduler would start now, catchup off and on")
    c.add_argument("--now", type=datetime.fromisoformat, help="pretend it is this moment")
    r = sub.add_parser("report", help="how a backfill went (metadata database)")
    r.add_argument("--id", type=int, help="the backfill's id (default: the latest)")
    args = parser.parse_args(argv)

    if args.command == "window":
        start, end = window(args.first, args.last)
        print(start.isoformat(), end.isoformat())  # read by pipelines/airflow.sh
    elif args.command == "plan":
        print_plan(plan(args.first, args.last, data_intervals=args.data_intervals))
    elif args.command == "catchup":
        import runpy

        dag = runpy.run_path(str(DAG_FILE))["dag"]
        now = args.now or datetime.now(UTC)
        if now.tzinfo is None:
            now = now.replace(tzinfo=UTC)
        timetable = nightly_timetable()
        print(f"start_date {dag.start_date}, now {now:%Y-%m-%d %H:%M} UTC")
        for catchup in (False, True):
            runs = scheduled_runs(timetable, dag.start_date, now, catchup)
            print(f"catchup={catchup}: {len(runs)} run(s) at once", end="")
            if runs:
                print(f", due {runs[0]:%Y-%m-%d %H:%M} ... {runs[-1]:%Y-%m-%d %H:%M} UTC")
            else:
                print()
    else:
        print_report(*report(args.id))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
