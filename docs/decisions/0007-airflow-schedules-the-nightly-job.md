# 0007: Airflow schedules the nightly job; its metadata lives in PostgreSQL; LocalExecutor

**Date:** 2026-12-29 · **Status:** accepted · **Made on:** [Airflow: the first DAG](../../iterations/phase-15-orchestration-dbt/167-airflow-the-first-dag.md)

## Context

Since 'Run it every night: cron', Orbit's nightly job is the shell script [`pipelines/nightly.sh`](../../pipelines/nightly.sh), started by one crontab line ([`pipelines/crontab.txt`](../../pipelines/crontab.txt)) at 02:00, 04:00 and 06:00 shop time. The script runs six steps in one fixed line and does its own plumbing: a run lock (`flock`), a marker `_SUCCESS` per day, a history file `data/logs/nightly.log`, cheap retries by running again later in the night. 'A scheduler from scratch' wrote the same six steps as a DAG (tasks and arrows, `scratch.systems.scheduler.NIGHTLY`) and showed what the line costs: with a broken file of taxi rides, the script stopped and wrote no orders report, while a scheduler that follows the arrows wrote it. That scheduler has no clock, no memory of past runs and no web page.

## What changed

1. **Airflow 3.4.1** (`apache-airflow`, installed by the lead with `uv add`) runs the nightly job: [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), DAG `nightly`, six `PythonOperator` tasks with the arrows of `NIGHTLY` (checked by [`tests/test_airflow_nightly_dag.py`](../../tests/test_airflow_nightly_dag.py)), schedule `0 2 * * *` on the shop's clock (America/Sao_Paulo), `catchup=False`, `max_active_runs=1`, a parameter `day` for runs started by hand.
2. **The tasks call the existing code** through [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py), which starts the same modules with the same arguments as `nightly.sh` (landing, orders_pipeline, rides_stream, reports). Nothing in `orbit.pipelines` was rewritten.
3. **One settings file**, [`pipelines/airflow.sh`](../../pipelines/airflow.sh): `AIRFLOW_HOME=data/airflow` (git-ignored), DAG files from `pipelines/dags/`, no example DAGs, `LocalExecutor`, the web page on 127.0.0.1 only, the metadata database below; `init`, `start`, `status`, `stop`, and any other `airflow` command with these settings. Later pages add their settings there.
4. **The metadata database is PostgreSQL**: a database `airflow` in the existing container `orbit-postgres`, next to the shop's database `orbit` and never inside it, created by `pipelines/airflow.sh init` ([`src/orbit/pipelines/airflow_setup.py`](../../src/orbit/pipelines/airflow_setup.py) builds the address from `.env`; the driver is psycopg 3, Airflow 3.4's default).
5. **What Airflow replaces in the script:** the run lock (`max_active_runs=1`: a second run waits in the queue), the history file (the tables `dag_run` and `task_instance`), the "already done?" check (Airflow does not start a scheduled night twice), stopping at the first failure (a failed task holds back only the tasks below it; Airflow's default trigger rule `all_success`). The marker `_SUCCESS` stays, for other jobs to read; the report task writes it, so it now means "the day's orders are loaded, checked and reported", and a broken month of rides no longer holds it back.
6. **`pipelines/nightly.sh` and `pipelines/crontab.txt` stay** in the repo, unchanged, as the fallback and as the reference the DAG is compared with: the same modules, the same lake, the same report (314 orders, 347 items, R$ 49,517.58 for 3 August under both). They must not both be scheduled: the page tells the owner to remove the crontab line before unpausing the DAG.

## Why PostgreSQL and not SQLite

Airflow 3.4.1 supports SQLite (3.15.0 or newer), and its default configuration is LocalExecutor on SQLite: Airflow 3 removed the SequentialExecutor and says LocalExecutor "can be used with SQLite for local development use cases". Its database guide also says SQLite is for development and "should NEVER be used for production". We ran both, with the same DAG, one run at a time:

| Metadata database | Runs | A run, start to end (median) |
|---|---|---|
| PostgreSQL 19, database `airflow_167` | 7 | 6.23 s |
| SQLite 3.54, a file in `AIRFLOW_HOME` | 7 | 5.18 s |

SQLite was not slower here. We still choose PostgreSQL:

- The nightly job is the product, not a trial, and the documentation is clear about SQLite in production.
- SQLite lets one writer at a time change the file. With one run at a time we saw no problem, but 'Run for a date: backfill and catchup' reloads many days, and 'Retries, alerts and limits' adds pools and limits: more runs and tasks whose state changes at the same moment, written by four programs (api-server, scheduler, dag-processor, triggerer).
- PostgreSQL is already running (no new service), and readable with the tools of the course (`psql`, `orbit.pipelines.airflow_setup runs`).

**The known risk:** Airflow 3.4.1's documentation lists PostgreSQL 14 to 18; our container runs **PostgreSQL 19**. `airflow db migrate` created all 60 tables on it without a warning, and the 28 runs of this page (168 task instances, on the two databases together) were recorded without a single database error. If an Airflow upgrade refuses version 19, the fix is a second container with PostgreSQL 18 for Airflow alone.

## Why LocalExecutor

The executor is the part of the scheduler that decides how a task is run. LocalExecutor runs each task as a process on the scheduler's computer; it is Airflow's default, needs no other service, and Orbit has one server. It started 32 worker processes (`[core] parallelism`, default 32) next to the scheduler. CeleryExecutor (workers on other machines that take tasks from a queue in Redis or RabbitMQ) and KubernetesExecutor (one pod per task) need services we do not have and solve a problem we do not have yet: more work than one machine can do.

## What was measured

On this server, Airflow's database `airflow_167`, data in a practice folder, medians:

| What | Result | Command |
|---|---|---|
| `pipelines/airflow.sh start` until the web page answers | 6.7 s (6.6 to 7.2, 6 starts) | `pipelines/airflow.sh stop; pipelines/airflow.sh start` |
| Memory of the four programs (PSS, shared pages counted once) | api-server 220 MB, scheduler with its 32 workers 317 MB, dag-processor 175 MB, triggerer 222 MB | `/proc/PID/smaps_rollup` of each process group |
| A run of the DAG, start to end | 6.23 s (5.02 to 6.53, 7 runs) | `uv run python -m orbit.pipelines.airflow_setup runs --last 7` |
| of which the six tasks' own time | 1.88 s | same |
| from the end of a task to the start of the next one | 0.95 s | same |
| a run from queued to started | 0.51 s | same |
| `pipelines/nightly.sh DAY --force`, the same days | 1.2 s (`uv run python`), 1.0 s (the project's Python directly), 7 runs each | `data/logs/nightly.log`, `seconds=` |
| `airflow dags test nightly` (one run in one process, no scheduler) | 11.20 s for the command, 6.74 s for the run (5 runs) | `pipelines/airflow.sh dags test nightly -c '{"day": "2018-08-03"}'` |
| Reading the DAG file (`airflow dags report`) | 22.0 ms; with pandas, pyarrow and duckdb imported at the top: 476.7 ms; with a database query at the top: 61.3 ms (5 runs each) | `pipelines/airflow.sh dags report` |
| How often the dag-processor reads it | every 30 s (14 reads in 6.6 minutes), and once more at the start of every task | `data/airflow/run/dag-processor.log` |

## Decision

- **Airflow is Orbit's scheduler.** The nightly job runs as the DAG `nightly`; new pipelines are new files in `pipelines/dags/`, one DAG per file, calling code in `src/orbit/`.
- **Metadata in PostgreSQL**, database `airflow` in the existing container; **LocalExecutor**.
- **Accepted cost.** A night takes about 6 s under Airflow against about 1 s under `nightly.sh`: each arrow costs about a second while the scheduler notices that a task ended and starts the next. Four programs use about 0.9 GB of memory all day. For a job that runs once a night and must be visible, safe to rerun and limited to its own failures, that is cheap.

## Consequences

- The owner removes the crontab line of 'Run it every night: cron' before unpausing the DAG (the page shows the command; nothing is installed or removed by us). `nightly.sh` stays runnable by hand.
- Logs of every task are under `data/airflow/logs/dag_id=nightly/run_id=.../task_id=.../attempt=N.log`; the history of runs is in the tables `dag_run` and `task_instance` of the database `airflow`.
- Undo: `pipelines/airflow.sh stop`, `DROP DATABASE airflow;` in the container, `rm -rf data/airflow`, and put the crontab line back.

## What would change the decision

- **'A second opinion: Dagster and Prefect'** finds a tool that does Orbit's jobs better: then this record is replaced.
- **More work than one server can do**, or tasks that need other machines (the graphics cards of the training pipelines in 'Scheduling the pipelines'): then a second executor (Airflow 3 can use several at once, such as `LocalExecutor,KubernetesExecutor`), not a new scheduler.
- **An Airflow upgrade refuses PostgreSQL 19**: a PostgreSQL 18 container for Airflow's database alone.
