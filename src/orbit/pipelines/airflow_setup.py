"""Airflow's metadata database for Orbit, and a look at what it remembers ('Airflow: the first DAG').

Airflow keeps everything it knows (every DAG, every run, every task, its state and its
times) in a database of its own, the METADATA DATABASE. Orbit's lives in a database called
`airflow` inside the PostgreSQL container that already holds the shop (never inside the shop's
database `orbit`): see docs/decisions/0007-airflow-schedules-the-nightly-job.md. The settings
file pipelines/airflow.sh uses this module; you rarely run it yourself.

How to run it, from the project folder (~/orbit):

    uv run python -m orbit.pipelines.airflow_setup create-db     # the database `airflow`, once
    uv run python -m orbit.pipelines.airflow_setup runs           # the last runs of the DAG
    uv run python -m orbit.pipelines.airflow_setup runs --dag nightly --last 10
    # db-url prints the connection address WITH the password: pipelines/airflow.sh reads it
    # into a variable; never print it on a screen that others can see.
    uv run python -m orbit.pipelines.airflow_setup db-url

What the module does:
    1. metadata_db_url(): the address Airflow connects to, built from the same .env as the
       shop's connection (user, password, host, port), with the database name `airflow`
       (AIRFLOW_DB to choose another one).
    2. create_database(): creates that database if it does not exist yet; refuses the shop's
       own database names.
    3. runs(): reads the tables dag_run and task_instance of the metadata database and prints
       the last runs of one DAG: how long each run took, how long it waited in the queue, how
       long its first task waited, the median gap between the end of a task and the start of
       the next one, the tasks' own time, and the medians over the runs that succeeded.

Words used below:
    metadata database  Airflow's own database: what ran, when, and how it ended
    dag_run            the table with one row per run of a DAG
    task_instance      the table with one row per task of a run (and per try)
    SQLAlchemy URL     the one-line address of a database that Airflow understands:
                       postgresql+psycopg://user:password@host:port/database; "+psycopg" names
                       the driver, the library that talks to PostgreSQL (psycopg 3)
    median             the middle value when the values are sorted: one slow run among five
                       does not move it, unlike the average
"""

from __future__ import annotations

import argparse
import os
import statistics
import sys

from orbit.data.shop_db import connection_settings

# Database names Airflow must never use: the shop's data, and PostgreSQL's own databases.
FORBIDDEN = {"orbit", "postgres", "template0", "template1"}


def database_name(env: dict[str, str] | None = None) -> str:
    """The name of Airflow's database: AIRFLOW_DB, or `airflow`. Refuses the shop's names."""
    env = os.environ if env is None else env
    name = env.get("AIRFLOW_DB") or "airflow"
    if name in FORBIDDEN:
        raise SystemExit(f"AIRFLOW_DB={name}: Airflow's tables must not go into that database")
    return name


def metadata_db_url(database: str | None = None) -> str:
    """The SQLAlchemy URL of Airflow's metadata database, password included.

    In:  the database name (default: database_name()).
    Out: postgresql+psycopg://USER:PASSWORD@HOST:PORT/DATABASE, with every part escaped (a
         password may contain @ or /, which would otherwise end the user's part).
    """
    from sqlalchemy import URL  # imported here: the tests of the other helpers need no SQLAlchemy

    settings = connection_settings()  # .env plus the environment, as for the shop
    return URL.create(
        "postgresql+psycopg",
        username=str(settings["user"]),
        password=str(settings["password"]),
        host=str(settings["host"]),
        port=int(settings["port"]),
        database=database or database_name(),
    ).render_as_string(hide_password=False)


def _connect(database: str):
    """A psycopg connection to one database of the container, with autocommit.

    autocommit=True: every command counts at once; CREATE DATABASE refuses to run inside a
    transaction.
    """
    import psycopg

    settings = {**connection_settings(), "dbname": database}
    return psycopg.connect(**settings, autocommit=True)


def create_database(name: str | None = None) -> bool:
    """Create Airflow's database if it is missing. Returns True if it was created now."""
    name = name or database_name()
    with _connect("postgres") as conn:  # `postgres`: the database that always exists
        found = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
        if found:
            return False
        # A database name cannot be a %s parameter; psycopg's sql.Identifier quotes it safely.
        from psycopg import sql

        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
        return True


# The last runs of a DAG, with the times that matter. Every time is a timestamp with a time
# zone; EXTRACT(EPOCH FROM a - b) turns the difference into seconds.
#   gaps:    for every task that ran, the wait from the end of the task of the same run that
#            finished last before it started (for our DAG: its parent) to its own start: the
#            time Airflow took to notice that a task had finished and to start the next one
#   per_run: the median of those waits in each run (percentile_cont(0.5) is the median)
RUNS_SQL = """
WITH gaps AS (
    SELECT t.run_id, EXTRACT(EPOCH FROM t.start_date - before.end_date) AS gap
    FROM task_instance t
    CROSS JOIN LATERAL (
        SELECT max(p.end_date) AS end_date
        FROM task_instance p
        WHERE p.dag_id = t.dag_id AND p.run_id = t.run_id AND p.end_date <= t.start_date
    ) before
    WHERE t.dag_id = %(dag)s AND t.try_number > 0 AND before.end_date IS NOT NULL
),
per_run AS (
    SELECT run_id, percentile_cont(0.5) WITHIN GROUP (ORDER BY gap) AS gap
    FROM gaps GROUP BY run_id
)
SELECT r.run_id,
       r.state,
       r.run_type,
       r.conf ->> 'day' AS day,
       EXTRACT(EPOCH FROM r.end_date - r.start_date) AS run_seconds,
       EXTRACT(EPOCH FROM r.start_date - r.queued_at) AS queued_seconds,
       EXTRACT(EPOCH FROM min(t.start_date) - r.start_date) AS first_task_wait,
       g.gap AS gap_seconds,
       sum(t.duration) AS task_seconds
FROM dag_run r
LEFT JOIN task_instance t ON t.dag_id = r.dag_id AND t.run_id = r.run_id AND t.try_number > 0
LEFT JOIN per_run g ON g.run_id = r.run_id
WHERE r.dag_id = %(dag)s
GROUP BY r.id, g.gap
ORDER BY r.id DESC
LIMIT %(last)s
"""


def runs(dag_id: str = "nightly", last: int = 10) -> list[dict]:
    """The last runs of one DAG from the metadata database, newest first, as dictionaries."""
    with _connect(database_name()) as conn:
        cursor = conn.execute(RUNS_SQL, {"dag": dag_id, "last": last})
        names = [column.name for column in cursor.description]
        return [dict(zip(names, row, strict=True)) for row in cursor.fetchall()]


def _seconds(value) -> str:
    """A number of seconds with two decimals, or '-' when the database has none."""
    return "-" if value is None else f"{float(value):.2f}"


def print_runs(rows: list[dict]) -> None:
    """Print the runs as a table, then the medians of the runs that succeeded."""
    print(
        f"{'run_id':42s} {'state':8s} {'day':10s} {'run s':>7s} {'queued s':>9s}"
        f" {'1st task s':>11s} {'gap s':>6s} {'tasks s':>8s}"
    )
    for row in rows:
        print(
            f"{row['run_id'][:42]:42s} {row['state'] or '-':8s} {row['day'] or '-':10s}"
            f" {_seconds(row['run_seconds']):>7s} {_seconds(row['queued_seconds']):>9s}"
            f" {_seconds(row['first_task_wait']):>11s} {_seconds(row['gap_seconds']):>6s}"
            f" {_seconds(row['task_seconds']):>8s}"
        )
    good = [row for row in rows if row["state"] == "success" and row["run_seconds"] is not None]
    if good:
        print(f"\nmedians over {len(good)} successful runs:")
        for key, label in (
            ("run_seconds", "a run, start to end"),
            ("queued_seconds", "from queued to started (the run waited for the scheduler)"),
            ("first_task_wait", "from the run's start to its first task's start"),
            ("gap_seconds", "from a task's end to the start of the next task"),
            ("task_seconds", "the tasks' own time, added up"),
        ):
            values = [float(r[key]) for r in good if r[key] is not None]  # a test run has no queue
            if values:
                print(f"  {label}: {statistics.median(values):.2f} s")


def main(argv: list[str] | None = None) -> int:
    """The command line: db-url, create-db, runs."""
    parser = argparse.ArgumentParser(description="Airflow's metadata database for Orbit.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("db-url", help="print the SQLAlchemy URL (with the password)")
    sub.add_parser("create-db", help="create the database if it is missing")
    look = sub.add_parser("runs", help="the last runs of a DAG, from dag_run and task_instance")
    look.add_argument("--dag", default="nightly", help="the DAG's id (default: nightly)")
    look.add_argument("--last", type=int, default=10, help="how many runs (default: 10)")
    args = parser.parse_args(argv)

    if args.command == "db-url":
        print(metadata_db_url())
    elif args.command == "create-db":
        name = database_name()
        made = create_database(name)
        print(f"database {name}: {'created' if made else 'already there'}", file=sys.stderr)
    else:
        print_runs(runs(args.dag, args.last))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
