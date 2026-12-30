# Results: passing data and waiting for events

Measured on 30 December 2026 on the course server (DGX-1, no graphics card used), with Airflow 3.4.1 (task SDK 1.4.1, standard provider 1.23.0), LocalExecutor with 32 worker processes, metadata in PostgreSQL (the container `orbit-postgres`). Every command below runs from `~/orbit` with the settings of `pipelines/airflow.sh` in the shell (`source pipelines/airflow.sh`), after Airflow was started with the lab's DAGs:

```bash
export ORBIT_DATA=/tmp/orbit-170 ORBIT_TODAY=2018-08-13
export ORBIT_LAB_DAGS=labs/170-passing-data-and-waiting-for-events/dags ORBIT_LAB_INBOX=/tmp/orbit-170/inbox
export ORBIT_WAIT_POKE=10 ORBIT_WAIT_TIMEOUT=120 ORBIT_RETRY_DELAY=4
pipelines/airflow.sh stop && pipelines/airflow.sh start
```

(The measurement itself used a separate Airflow home, metadata database and data folder, so that the owner's were not touched; the settings were the same.)

## 1. Four ways to wait for a file

`uv run python labs/170-passing-data-and-waiting-for-events/waiting.py setup`, then three times each `waiting.py run DAG --runs 8 --delay 60`, then `waiting.py summary`. Each measurement starts 8 runs of one DAG of `dags/waiting_lab.py`, all in the pool `lab_wait` of 4 slots, writes the 8 files 60 s later, and reads the metadata database every 0.5 s. The raw lines are in [results.jsonl](results.jsonl).

| DAG | way | running at most | deferred at most | waiting for a slot at most | slot-seconds while waiting (3 runs) | file noticed after, median of medians | slowest | tries | checks rescheduled |
|---|---|---|---|---|---|---|---|---|---|
| `wait_poke` | `PythonSensor`, poke | 4 | 0 | 4 | 186, 188, 188 | 0.86 s | 2.35 s | 1 | 0 |
| `wait_reschedule` | `PythonSensor`, reschedule | 4 (during checks) | 0 | 4 (at the start) | 19.5, 25.5, 22.0 | 1.34 s | 2.14 s | 1 | 80, 76, 80 |
| `wait_deferrable` | `FileSensor(deferrable=True)` | 0 | 8 | 0 | 0, 0, 0 | 3.95 s | 4.68 s | 1 | 0 |
| `wait_retries` | fail and retry (4 s, doubling, cap 60 s) | 4 (during tries) | 0 | 0 | 5.5, 8.0, 7.0 | 40.38 s | 41.08 s | 5 | 0 |

Checks every 5 s, timeout 600 s. "Slot-seconds" adds, every 0.5 s, the slots of the pool taken (running tasks) times 0.5 s, from the start until the files are written. Poke kept 4 slots for the whole minute and 4 runs could not even start. Reschedule took a slot only for each short check. Deferrable took none: the 8 tasks waited in the triggerer. Retries noticed the file only at their fifth try, whose pause (doubling from 4 s, with a random part, at most 60 s) ended about 40 s after the file.

## 2. A late file and a missing file on the real nightly DAG

Checks every 10 s (`ORBIT_WAIT_POKE=10`), timeout 120 s (`ORBIT_WAIT_TIMEOUT=120`). Three days were started without their file (`pipelines/airflow.sh dags trigger nightly -c '{"day": "DAY"}'`), and the file was uploaded 45 s later (`uv run python -m orbit.pipelines.landing upload DAY --landing $ORBIT_DATA/landing/orders`); the times come from `task_instance`, `task_reschedule`, `asset_event` and `dag_run`.

| day | file uploaded | `expect` succeeded | checks rescheduled | `report` succeeded | asset event | warehouse's first task (`dbt_build`) started | warehouse finished |
|---|---|---|---|---|---|---|---|
| 2018-08-14 | 09:19:58.11 | 09:19:58.32 | 4 | 09:20:01.48 | 09:20:01.51 | 09:20:02.44 | 09:20:14.07 |
| 2018-08-15 | 09:21:26.66 | 09:21:28.09 | 4 | 09:21:32.26 | 09:21:32.29 | 09:21:33.24 | 09:21:45.34 |
| 2018-08-16 | 09:22:55.12 | 09:22:55.38 | 4 | 09:22:59.27 | 09:22:59.31 | 09:23:00.29 | 09:23:11.60 |

- From the upload to the success of `expect`: 0.21, 1.43 and 0.27 s. That is luck of timing: the next check can come up to one `poke_interval` later (10 s here, 5 minutes with the real settings).
- From `report`'s success to the asset event: 0.03 s each time.
- From `report`'s success to the start of the warehouse's `dbt_build`: **0.96, 0.98 and 1.02 s** (and 1.04 s for the first manual day, 2018-08-01, when the warehouse was idle). From the upload to a rebuilt warehouse: 16 s.
- 2018-08-17, never uploaded: the run was queued at 09:23:37; `expect` failed at 09:25:41 with `AirflowSensorTimeout` after 11 rescheduled checks, in its first try (no retry); `orders`, `check` and `report` became upstream_failed; one line in `$ORBIT_DATA/logs/alerts.jsonl`: `[PAGE] nightly: expect gave up after 1 of 4 tries, day 2018-08-17: the day's file has not come within the wait (the sensor's timeout). Runbook: docs/runbooks/nightly.md#expect-the-file-has-not-come`. No asset event and no consumer run followed.

## 3. Asset events and their consumers

`uv run python labs/170-passing-data-and-waiting-for-events/events.py unpause`, then `events.py assets --since 10m` after each step.

- **One day at a time** (the scheduled run of 2018-08-12, then 2018-08-01 to 2018-08-05 started one after the other with `dags trigger`): 6 events; `orders_ready` 6 runs and `orders_ready_batched` 6 runs, one event and one copy of `summarize` each. From the event to the consumer's run queued: median 0.59 to 0.62 s; to its first task: 0.93 s. The warehouse made 3 builds for the 5 manual days (1, 2 and 2 events), because one build (11 to 15 s) was still running when the next day was ready.
- **A backfill of ten days** (`pipelines/airflow.sh backfill 2018-08-01 2018-08-10 --max-active-runs 10 --reprocess-behavior completed`): the backfill's runs record events like any other run, 10 events between 09:17:36.46 and 09:17:50.53. `orders_ready` made 10 runs, one copy of `summarize` each. `orders_ready_batched` made 5 runs, with 1, 2, 3, 2 and 2 events (and as many copies of `summarize`). The warehouse made 3 builds, with 1, 8 and 1 events.
- An event's `extra`, for example: `{"day": "2018-08-03", "partition": ".../lake/orders/day=2018-08-03", "orders": 314, "items": 347, "revenue": 49517.58, "rows": 347, "rejected": 11}`.

## 4. A signal from outside: AssetWatcher

`uv run python labs/170-passing-data-and-waiting-for-events/events.py signal --times 5 --gap 20`: writes `ready.flag` into the inbox five times, 20 s apart. The watcher (`DirectoryFileDeleteTrigger`, a look every 5 s) deletes it and records an event of `partner_ready`, which starts `partner_signal`.

| flag | event after | run queued after | run finished after | flag deleted |
|---|---|---|---|---|
| 0 | 4.53 s | 4.98 s | 6.25 s | yes |
| 1 | 4.03 s | 5.05 s | 6.30 s | yes |
| 2 | 3.57 s | 3.97 s | 5.19 s | yes |
| 3 | 4.12 s | 4.79 s | 6.02 s | yes |
| 4 | 3.65 s | 3.71 s | 4.52 s | yes |

Medians: event 4.03 s, queued 4.79 s, finished 6.02 s.

## 5. What an XCom costs

`uv run python labs/170-passing-data-and-waiting-for-events/xcom.py run --runs 3`: the DAG `xcom_sizes` pushes random text of each size through XCom (`push`) and reads it in the next task (`pull`, which returns only its length). Medians of 3 runs, all successful:

| size | `push` duration | stored in `xcom_v2` (`pg_column_size`) | `pull` duration |
|---|---|---|---|
| 1 KB | 0.53 s | 1,012 B | 1.39 s |
| 100 KB | 0.57 s | 100,008 B | 1.43 s |
| 1 MB | 0.64 s | 1,000,008 B | 1.50 s |
| 10 MB | 1.86 s | 10,000,008 B | 1.89 s |
| 50 MB | 15.77 s | 50,000,008 B | 5.12 s |

Random text does not compress, so the database keeps every byte. Nothing refused 50 MB; it cost 15 s more to write and 3.7 s more to read than 1 KB, and 50 MB in the metadata database for one task try.

`uv run python labs/170-passing-data-and-waiting-for-events/xcom.py nightly`, the newest successful nightly run (2018-08-16):

| task | XCom | bytes |
|---|---|---|
| `pickup` | none | 0 |
| `rides` | none (skipped: no months) | 0 |
| `expect` | `{"day": "2018-08-16", "file": ".../drops/orders/orders_2018-08-16.csv"}` | 125 |
| `orders` | `{"day": "2018-08-16", "rows": 353, "rejected": 11, "partition": ".../lake/orders/day=2018-08-16"}` | 151 |
| `check` | none | 0 |
| `report` | `{"day": "2018-08-16", "rows": 353, "items": 353, "orders": 318, "revenue": 42217.31, "rejected": 11, "partition": "..."}` | 201 |

(The byte counts include the full path of the measurement's data folder.)
