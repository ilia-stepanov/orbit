# Results: a second opinion, Dagster and Prefect

Measured on 30 December 2026 on the course server (DGX-1, no graphics card used), Python 3.12.16, with:

- **Airflow 3.4.1** (the project's own, installed by the lead), LocalExecutor with 32 worker processes, metadata in PostgreSQL 19 (container `orbit-postgres`, database `airflow_177`), started with `pipelines/airflow.sh start` (port 8294, `AIRFLOW_HOME` in a scratch folder);
- **Dagster 1.13.35**, dagster-webserver 1.13.35, dagster-dbt 0.29.35, dagster-postgres 0.29.35, added for each command with `uv run --with ...` (not installed in the project), history in PostgreSQL (database `dagster_177`), started with `dagster_lab.py start` (`dagster dev`, port 8292);
- **Prefect 3.9.9**, added with `uv run --with prefect==3.9.9`, its temporary local server (SQLite in `PREFECT_HOME`);
- dbt-core 1.12.8 with dbt-postgres 1.11.0; the shop in a copy of the database (`orbit_177`).

All three tools ran the SAME code: `orbit.pipelines.nightly_steps` (the commands of `pipelines/nightly.sh`). Each tool had its own data folder with the same 20 days of orders uploaded (`uv run python -m orbit.pipelines.landing upload 2018-08-DD --landing $ORBIT_DATA/landing/orders` for DD = 01..20), `ORBIT_TODAY=2018-08-11`, `ORBIT_RETRY_DELAY=3`. The server is shared: timings are medians.

Every command runs from `~/orbit` with:

```bash
DG="uv run --with dagster==1.13.35 --with dagster-webserver==1.13.35 --with dagster-dbt==0.29.35 --with dagster-postgres==0.29.35"
L=labs/177-a-second-opinion-dagster-and-prefect
export DAGSTER_HOME=<a folder> DAGSTER_DB=dagster_177 DAGSTER_PORT=8292 POSTGRES_DB=orbit_177
export ORBIT_DATA=<a folder> ORBIT_TODAY=2018-08-11 ORBIT_RETRY_DELAY=3
export ORBIT_WAREHOUSE_DIR=<a copy of warehouse/ taken at the start, so that changes made by others meanwhile did not move the numbers>
$DG python $L/dagster_lab.py setup
```

## 1. Start-up and memory

| | Result | Command |
|---|---|---|
| Dagster: `dagster dev` until the web page answers / the code is loaded | 7.5 s / 7.6 s (7.5 to 7.8, 5 starts) | `$DG python $L/dagster_lab.py stop; $DG python $L/dagster_lab.py start` |
| Dagster with `prepare_if_dev()` (dbt parse at every load) | 14.8 s (14.5 to 14.8, 3 starts) | `ORBIT_DAGSTER_PREPARE=1 ... start` |
| Airflow: `pipelines/airflow.sh start` until the API answers | 6.6 s (6.6, 6.6, 7.1) | `pipelines/airflow.sh stop; pipelines/airflow.sh start` |
| Dagster idle, PSS (RSS added up) | **669 MB** (840 MB) in 7 processes: dagster dev 103, webserver 133, daemon 114, code server 80 + 192 (gRPC), uv 41, helper 6 | `$DG python $L/dagster_lab.py memory` (3 times, 10 s apart: the same) |
| Airflow idle, PSS (RSS added up) | **921 MB** (5,799 MB) in 43 processes: api-server 217, dag-processor 172, scheduler with 32 workers 316, triggerer 216 | same command, with `AIRFLOW_HOME` set |
| Dagster, peak during a 10-day backfill | **3,845 MB** in 46 processes | `$DG python $L/dagster_lab.py peak --seconds 80` during `backfill` |
| Airflow, peak during a 10-day backfill | about 956 MB (289 + 208 + 242 + 217) | `peak --seconds 45` during `pipelines/airflow.sh backfill ...` |

PSS (proportional set size) counts each page of memory that several processes share in equal parts. Airflow's 32 workers are forked copies of the scheduler: their RSS added up (4,480 MB) counts the same pages 32 times; their PSS is 240 MB. Dagster starts every run and every step as a fresh Python process (spawn), which imports Dagster, dagster-dbt and our file again: 46 such processes at the peak.

What one fresh Dagster process pays before it does any work (3 times each, `python -X importtime`): `import dagster` 0.60 s, `import dagster_dbt` 1.18 s, our `nightly_assets.py` 0.24 s.

## 2. One day, runs one after another

Five days (6 to 10 August), each run started when the one before had ended.

| | Request to end | Run, start to end | Request to start | Gap between steps | Steps' own time |
|---|---|---|---|---|---|
| Airflow, DAG `nightly` (6 tasks, longest chain 5) | 6.76 s | **6.32 s** | 0.79 s (queued to started) | **0.93 s** | 2.08 s |
| Dagster, `nightly_job` (4 steps in a chain), default executor (a process per step) | 20.07 s | **15.69 s** | 4.38 s | **3.45 s** | 1.70 s |
| Dagster, `nightly_job_in_process` (`in_process_executor`) | 9.80 s | **2.33 s** | 7.47 s | **0.15 s** | 1.73 s |
| Dagster, default executor, with `prepare_if_dev()` (3 runs) | 60.09 s | **45.46 s** | 14.63 s | **10.58 s** | 1.77 s |
| Prefect 3.9.9, local run of the flow (tasks in threads of one process) | | **1.06 s** | | **0.01 s** | 1.00 s |
| `pipelines/nightly.sh` (from 'Airflow: the first DAG') | | 1.2 s | | | |

Commands: Airflow `pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-DD"}'` for DD = 06..10, one after another, then `uv run python -m orbit.pipelines.airflow_setup runs --last 5`. Dagster `$DG python $L/dagster_lab.py runs 2018-08-06 2018-08-07 2018-08-08 2018-08-09 2018-08-10` (add `--job nightly_job_in_process`; `ORBIT_DAGSTER_PREPARE=1` for the last row, set before `start` and before `runs`). Prefect: `PREFECT_HOME=<folder> uv run --with prefect==3.9.9 python $L/prefect_flow.py 2018-08-06 2018-08-07 2018-08-08 2018-08-09 2018-08-10` (5 runs and the temporary server's start and stop: 12.0 s in all).

"Request to start" for Dagster: from the moment the run was created (the GraphQL request) to `RUN_START`: the daemon takes queued runs every 5 s (`dequeue_interval_seconds`, default 5), then a new Python process starts the run (about 3 s). "Gap": the median time from the end of a step to the start of the next one: Airflow's scheduler loop (about 1 s); Dagster's new process per step (about 3.4 s: imports, loading our file and the dbt manifest).

The Prefect row is a local run: no deployment, no worker. A deployment adds a worker that polls its work pool for runs, and by default a new process for every flow run; not measured.

## 3. A backfill of ten days

`max_concurrent_runs` 10 in Dagster (`dagster.yaml`), `--max-active-runs 10` in Airflow; the steps that touch the lake in a pool of 4 slots in both (`orbit_lake`). From the request to the end of the last run.

| | Backfills | Request to the end of the last run | Median run |
|---|---|---|---|
| Airflow (`pipelines/airflow.sh backfill 2018-08-01 2018-08-10 --max-active-runs 10 --reprocess-behavior completed`) | 4 | **17.8 s** (13.5, 17.3, 18.4, 21.4) | 7.4 to 13.8 s |
| Dagster, default executor, runs started one after another | 3 | **66.8 s** (53.9, 66.8, 67.7) | 20.4 s |
| Dagster, `ORBIT_DAGSTER_EXECUTOR=in_process` | 3 | **51.0 s** (45.7, 51.0, 54.2) | 2.4 s |
| Dagster, in process, and `setup --threads` (`dequeue_use_threads: true`, 4 workers) | 4 | **40.6 s** (38.1, 40.2, 40.9, 41.8) | 2.6 s |

Command: `$DG python $L/dagster_lab.py backfill 2018-08-01 2018-08-10`. Airflow's time is from the backfill's `created_at` to the last run's `end_date` in the metadata database.

Where Dagster's time goes, in the last backfill: the runs were created **26.05 to 28.53 s** after the request (the backfill daemon looks for new backfills every 30 s: `DEFAULT_DAEMON_INTERVAL_SECONDS = 30` in `dagster/_daemon/controller.py`), started from 30.02 to 39.58 s (one after another without `--threads`: 1.8 s apart in an earlier backfill), the last one ended at 41.82 s. Every run made the 3 assets and ran the check (4 steps).

## 4. Failures, retries, alerts

Practice faults through `faults.toml` in `ORBIT_DATA` ('Retries, alerts and limits'), `ORBIT_RETRY_DELAY=3`, default executor; `$DG python $L/dagster_lab.py runs DAY`, then `events last`.

| Case | What Dagster did |
|---|---|
| `orders` fails its first 2 tries (exit 1), 2018-08-12 | `STEP_UP_FOR_RETRY` twice, waits 4.49 s and 8.25 s (3 s doubling, with jitter), each retry a new process; succeeded at try 3; run 34.76 s; nothing posted |
| `orders` refused (exit 4), 2018-08-13 | no retry (`allow_retries=False` from `failures.decide`); `lake_orders` failed at 6.92 s, run failed at 7.48 s; the run-failure sensor wrote the alert `[PAGE] dagster nightly_job: lake_orders gave up, day 2018-08-13 ...` **18.6 s** after the run ended (it looks every 30 s) |
| No file, 2018-08-22 | `orders_drop` tried 4 times (waits 5.66, 10.92, 20.69 s), failed at 50.08 s; `lake_orders`, the check and the report never started; after `landing upload 2018-08-22`, `reexecute RUN_ID` (strategy FROM_FAILURE) ran the 4 steps again: success, run 15.22 s |
| No file, 2018-08-25, then uploaded | the re-execution failed at `lake_orders`: exit 4, `11 of 86 rows (12.8%) broke the rules, more than the 10% allowed`, a real small day refused by the data rules, like 1 January in 'Run for a date: backfill and catchup' |
| `check` fails (exit 1), 2018-08-14 | the blocking asset check `did not pass` at 10.95 s; `orders_report` not made; run failed at 11.58 s |

Partition status after these runs (`$DG python $L/dagster_lab.py graph`): `orders_drop` 18 of 3,285 days made, 0 failed; `lake_orders` 16 made, 2 failed; `orders_report` 15 made, 3 failed (the day stopped by the check counts as failed for the report).

## 5. Sensors: a file that arrives, a report that is made

- `orders_file_arrived` on (`sensor orders_file_arrived on`), then a file uploaded: the run of that day was created **29.2 s** and **13.6 s** after the upload (2018-08-23, 2018-08-24), and finished 51.0 s and 36.0 s after it. A sensor is called every 30 s by default (`minimum_interval_seconds=30`). (Airflow's `expect` with checks every 10 s noticed the file 0.2 to 1.4 s after the upload, 'Passing data and waiting for events'; with the real 5 minutes, up to 5 minutes.)
- `report_made_build_warehouse` on: the moment it was switched on it asked for one build at once (the newest existing report). After one more day: `warehouse_job` created **6.40 s** after `orders_report` was made, started 15.68 s, ended 35.87 s. (Airflow: `dbt_build` started about 1.0 s after `report`.)
- A 10-day backfill with the sensor on: **1** warehouse build (created 64.9 s after the backfill's request, ended 92.0 s). The asset sensor reads only the newest event at each look. (Airflow with `batch_asset_events=True`: 3 builds, 'Passing data and waiting for events'.)

## 6. dbt as assets

`$DG python $L/dagster_lab.py graph` and `warehouse --runs 3`.

- **30 assets, 20 asset checks.** From the dbt manifest: 7 sources (`shop/*`, no arrows in), 7 staging, 4 intermediate, 7 marts, 1 snapshot. The ephemeral model `int_customer_addresses_as_of` is not an asset (it is never stored). 19 data tests became asset checks on their models (fact_order_items 7, int_orders_enriched 3, ...); our check on `lake_orders` is the 20th. The manifest held 20 tests, 2 unit tests (left out, `exclude="resource_type:unit_test"`), 1 semantic model and 11 metrics.
- The singular test `star_reconciles_with_the_shop` is NOT a check: dagster-dbt's log says `Logging an AssetObservation instead of an AssetCheckResult ... is a singular test with multiple dependencies. Configure an asset key in the test's dbt meta`.
- The two groups have **no arrow between them**: the dbt sources are the shop's tables in schema `public`, not the lake that the nightly job writes.
- `warehouse_job` (one step runs `dbt build` of every dbt asset): **20.65 s** (20.05, 20.65, 23.86) against **10.08 s** for `dbt build` alone, the same selection (`--exclude resource_type:unit_test`), median of 3. In one run: the step started at 7.97 s, dagster-dbt logged `Running dbt command` at 15.79 s, dbt finished at 28.10 s. Each run writes dbt's results into a new folder `dbt-target/warehouse-<run>-<id>`.

## 7. Lines of code

`uv run python $L/dagster_lab.py loc`: lines that hold code (no comments, docstrings or empty lines).

| Side | Files | Lines of code |
|---|---|---|
| Airflow | `pipelines/dags/nightly.py` 103, `pipelines/dags/warehouse.py` 37, `src/orbit/pipelines/assets.py` 29, `src/orbit/pipelines/nightly_policy.py` 132 | **301** |
| Dagster | `nightly_assets.py` | **186** |
| Prefect | `prefect_flow.py` (the flow, its tasks and the timing code) | 65 |

Not like for like: the Airflow side also has the run deadline (a Deadline Alert), a time limit per try, an alert on every retry kind, XCom hand-offs and the waiting sensor's settings; the Dagster file has no deadline and no time limit, and alerts only when a whole run failed.

## 8. A thousand pipelines

`AIRFLOW_HOME=<folder> uv run python $L/scale_lab.py airflow --n 1000` and `$DG python $L/scale_lab.py dagster --n 1000` (median of 3):

| | Result |
|---|---|
| Airflow DagBag, 1,000 files of one DAG (6 tasks) each | 2.09 s for all 1,000 |
| Airflow DagBag, one factory file making the 1,000 DAGs | 1.28 s |
| Dagster, Definitions with 1,000 groups of 6 daily-partitioned assets (6,000 assets), built and resolved | 5.19 s (1 group: 0.01 s) |

## 9. Traps found on the way

1. **Dagster's `.env` wins over the shell.** Started in `~/orbit`, Dagster loaded `.env` and our `POSTGRES_DB=orbit_177` became `orbit` inside every asset (seen with a one-asset test file; no run of the lab touched `orbit`). Dagster's code (`_inject_local_env_file` in `dagster/_cli/utils.py`) sets the file's values over the environment. dbt and `orbit.data.shop_db` do the opposite (the shell wins). The lab starts Dagster in `DAGSTER_HOME`, where there is no `.env`.
2. **`prepare_if_dev()` in every process.** dagster-dbt's documented pattern runs `dbt deps` and `dbt parse` whenever the file is loaded under `dagster dev` (the variable `DAGSTER_IS_DEV_CLI` is inherited by every run and step process): run 45.46 s instead of 15.69 s, 10.58 s between steps instead of 3.45 s.
3. **`uv run --with` makes a temporary environment** that uv deletes when its command ends. `dagster dev` started from inside another `uv run` lost its Python when the starting script ended, and every run failed with `Subprocess ... terminated unexpectedly with exit code 255`. The lab starts `dagster dev` with its own `uv run --with ...`.
4. A partitioned asset check is "in preview" (`PreviewWarning: Specifying a partitions_def on an AssetCheckSpec is currently in preview`).
5. `BulkActionStatus` (the state of a backfill) is not in Dagster's public API; the lab imports it from `dagster._core.execution.backfill`.
