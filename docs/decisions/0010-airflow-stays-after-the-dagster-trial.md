# 0010: Airflow stays Orbit's scheduler after a trial of Dagster (and a look at Prefect)

**Date:** 2026-12-30 · **Status:** accepted (the owner may overrule: see "If the owner prefers Dagster") · **Made on:** [A second opinion: Dagster and Prefect](../../iterations/phase-15-orchestration-dbt/177-a-second-opinion-dagster-and-prefect.md) · **Follows:** [0007](0007-airflow-schedules-the-nightly-job.md)

## Context

Decision 0007 made Airflow 3.4.1 Orbit's scheduler; the pages after it gave the nightly DAG backfills, retries and alerts, a waiting sensor, an asset (`LAKE_ORDERS`) that starts the warehouse DAG, and a release step that runs `dbt build`. [docs/architecture.md](../architecture.md) names Dagster and Prefect for a trial: "the tool named here stays unless the trial says otherwise". Dagster thinks in **assets** (the tables and files a pipeline should produce) where Airflow and Prefect think in **tasks** (the steps to run). Kenji wants one scheduler for the data and the training pipelines, and asked for the trial before he moves his jobs.

## What was tried

The nightly job and the warehouse were rebuilt in Dagster 1.13.35 (with dagster-dbt 0.29.35, dagster-postgres 0.29.35), in the lab [labs/177-a-second-opinion-dagster-and-prefect/](../../labs/177-a-second-opinion-dagster-and-prefect/), never installed in the project (`uv run --with ...`). The assets call the same code as the Airflow tasks (`orbit.pipelines.nightly_steps`): `orders_drop`, `lake_orders` and `orders_report` partitioned by day (3,285 days from 2018-01-01), the data test as a blocking asset check, `lake_rides` on its own, and every dbt model, snapshot and data test loaded from the dbt manifest (26 dbt assets, 19 checks). Both tools ran side by side on the same server, with the history of each in PostgreSQL. Prefect 3.9.9 ran the same steps as a small local flow; its deployments, work pools and workers were read in its current documentation, not run.

## What was measured

Every number and its command is in [results.md](../../labs/177-a-second-opinion-dagster-and-prefect/results.md). Medians:

| | Airflow 3.4.1 | Dagster 1.13.35 |
|---|---|---|
| Start until the web page answers | 6.6 s | 7.5 s (`dagster dev`) |
| Memory, idle (PSS) | 921 MB | 669 MB |
| Memory, peak during a 10-day backfill | about 0.96 GB | 3.85 GB (46 processes) |
| One day, run start to end | 6.32 s | 15.69 s (a process per step); 2.33 s (all steps in one process) |
| Gap between two steps | 0.93 s | 3.45 s; 0.15 s in one process |
| Request to the end of one run | 6.76 s | 20.07 s; 9.80 s in one process |
| Backfill of 10 days, 10 runs at once | 17.8 s | 66.8 s; 40.6 s tuned (one process per run, 4 runs launched at once) |
| A failure reaches the alerts file | 0.25 s ('Retries, alerts and limits') | 18.6 s (a run-failure sensor, every 30 s) |
| Day ready → warehouse build starts | about 1.0 s | 15.7 s (asset sensor every 30 s, then queue and launch) |
| `dbt build` through the tool | 11 to 15 s for the warehouse DAG ('Passing data and waiting for events') | 20.65 s, against 10.08 s for dbt alone |
| Lines of code (no comments) | 301 in 4 files | 186 in 1 file (no run deadline, no per-try time limit) |
| 1,000 pipelines of 6 steps: read their descriptions | 2.09 s (1,000 files), 1.28 s (one factory) | 5.19 s, in every run and step process |

What Dagster did better, seen in the lab:

- **The asset graph is the program.** The web page draws one picture of everything Orbit produces: the night's files, the lake, the report, every dbt model with its tests as checks. Each day of each asset is shown as made, failed or missing (`lake_orders`: 16 of 3,285 days made, 2 failed).
- **Tests live on the data.** The lake's data test is an asset check; a failed blocking check stopped the report and marked that day of the report as failed.
- **dbt fits without glue.** The 19 data tests on models became checks by themselves; the ephemeral model is (rightly) not an asset; a run can build any subset of models.
- **The picture showed a fact the DAGs hid:** the dbt sources are the shop's tables in `public`, not the lake. The warehouse DAG runs after the nightly load because of `LAKE_ORDERS`, but no table of the warehouse reads what that load writes (see Consequences).

What Airflow did better, seen in the lab:

- **Speed of the plumbing**: a second per arrow against 3.4 s, a backfill in 18 s against 41 to 67 s, a quarter of the memory under load, an alert in a fraction of a second.
- **It is already built and proven here**: retries with a policy, run deadlines, pools, a waiting sensor, asset-driven runs, a release step, a runbook, CI that loads the DAGs; 7 pages of tests and measurements.
- **Airflow 3 moves toward assets too**: `@asset` (Airflow 3.0) writes a DAG that produces one asset, and asset events carry a partition key since 3.2 (`CronPartitionTimetable`, `PartitionedAssetTimetable` in Airflow 3.4.1's `airflow.sdk`).

Traps found in Dagster (results.md, part 9): its `.env` loading overrides the shell's variables (a shell's `POSTGRES_DB=orbit_177` became `orbit`); dagster-dbt's documented `prepare_if_dev()` parses dbt again in every step process (45.46 s a run); partitioned asset checks are a preview feature; `dagster dev` is for local development only: production needs the webserver, the daemon and a code server per code location, deployed and watched separately.

## Decision

- **Airflow stays Orbit's scheduler.** The trial found no measurement that says otherwise: Dagster's gains are in how the work is described and shown, not in what the night needs (on time, retried, alerted, backfilled), and its plumbing was slower and heavier on every measure we took.
- **Keep the asset thinking inside Airflow.** Every table or file a task writes for others is declared as an outlet `Asset` (as `LAKE_ORDERS` is), so that Airflow's asset view shows the same lineage; a later page that needs partitioned assets uses Airflow 3.2's asset partitions before reaching for another tool.
- **Prefect is not tried further.** It is task-centric like Airflow and runs Python functions with almost no overhead (1.06 s a night in a local run, 0.01 s between tasks), but its asset lineage is marked as a Prefect Cloud feature in its documentation, and it would bring Orbit nothing that Airflow lacks today.
- **Nothing of the product changed.** The lab stays in `labs/`, Dagster and Prefect are not added to `pyproject.toml`.

## If the owner prefers Dagster

Moving would take, at least: a Dagster deployment (webserver, daemon, a code server; the history database; a service manager to restart them) instead of `pipelines/airflow.sh`; the lab's file turned into a code location in `src/orbit/` with tests; the retry policy, the run deadline and the alerts rewritten (Dagster has run-failure sensors and freshness checks, not deadline callbacks); the waiting sensor replaced by a sensor (every 30 s by default); the release step of 'CI/CD for data' as a job of dbt assets reading `data/warehouse/current`; `scripts/ci.sh` loading Dagster's definitions instead of the DagBag; the runbook and the alerts' links; a period with both running and comparing their outputs, as 'Airflow: the first DAG' did with `nightly.sh`; and a per-process cost to fix (`in_process_executor`, `dequeue_use_threads`, splitting code locations) before the night is as quick as today. That is the owner's call; this record does not make it.

## Consequences

- **Open question for the owner:** the warehouse is rebuilt after every nightly load, but no dbt model reads the lake. Either the day's orders should reach a table that dbt reads (then the dependency becomes real, and the lineage shows it), or the warehouse should run on its own schedule. Nothing changes until someone decides.
- The bank questions on orchestrators (DE 313, 322, 323) are answered from measurements on this server.

## What would change the decision

- Orbit grows to many teams with hundreds of tables whose owners need to see who reads what, and Airflow's asset view is not enough: then Dagster's asset graph and code locations per team are worth their cost, and the trial should be run again with a production deployment.
- Airflow's per-arrow latency starts to matter (chains of many short steps that must finish within minutes).
- A Dagster release removes the costs measured here (a process per step, sensors every 30 s, serial launching).
