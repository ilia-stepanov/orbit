# 177 · A second opinion: Dagster and Prefect

`DE` · `Lab` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** get a second opinion on Orbit's scheduler before more teams depend on it. Rebuild the nightly job and the dbt warehouse in **Dagster**, a newer tool that describes the tables and files a pipeline should produce instead of the steps it should run, and run it for real: days as partitions, a failure, a retry, a backfill, sensors, the lineage of every table. Run the same night as a small **Prefect** flow. Measure all of it next to the Airflow DAGs of the pages before, on the same server and the same code, read the current documentation of both tools, decide which scheduler Orbit keeps, and write the decision down.

**You will learn:** the difference between task-centric orchestration (Airflow, Prefect: "run these steps in this order") and asset-centric orchestration (Dagster: "these tables should exist, made from those"); what a software-defined asset, a materialization, a partition, an asset check, a sensor, a job and a code location are in Dagster; the three long-running programs of a Dagster deployment (webserver, daemon, code server) and why `dagster dev` is not one; how dagster-dbt turns every dbt model into an asset and every data test into a check, and the two things it did not turn into checks; what each tool cost on our night, measured: start-up, memory at rest and under load, seconds per run, seconds between two steps, a ten-day backfill, the delay of an alert; why Dagster was slower here (a new Python process for every step, daemons that look every 30 seconds) and what made it faster; the traps we fell into (a `.env` file that beats the shell, a dbt parse in every process); what Prefect's flows, tasks, deployments, work pools and workers are; how a team runs a thousand pipelines; and how to make an honest trade-off between tools.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Airflow:** Orbit's scheduler since 'Airflow: the first DAG'. It reads **DAG files** (Python files that describe **tasks**, steps of work, and the arrows between them), starts a **DAG run** (one run of all the tasks, for one day of data) every night, and keeps its memory in its own PostgreSQL database `airflow`. [`pipelines/airflow.sh`](../../pipelines/airflow.sh) starts and stops it.
- **The nightly job:** the steps of [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py): `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there?), `orders` (load it into the **lake**, our folder of data files, one folder per day), `rides` (a new month of taxi rides, if one came), `check` (the data test over the lake) and `report` (the day's orders and revenue). The code of each step lives in [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py), which any scheduler can call.
- **dbt, the warehouse:** dbt is the tool that builds tables inside the database from SQL files called **models**, in the right order, and runs **data tests** on them ('dbt: SQL as code'). Our dbt project, the **warehouse**, is the folder [`warehouse/`](../../warehouse/); it builds the schemas `analytics*` of the database `orbit`.
- **Asset (in Airflow), partition, backfill:** an Airflow **asset** is a named piece of data that a task declares it writes; our `report` task writes `LAKE_ORDERS`, and that starts the warehouse DAG ('Passing data and waiting for events'). A **partition** is one slice of a table or a folder, here one day. A **backfill** is a run over a range of past days ('Run for a date: backfill and catchup').

> **From Kenji, head of the machine learning platform:** Before I move my training jobs onto Airflow, I want a second opinion. My team keeps hearing that Dagster "thinks in tables, not in tasks" and that Prefect is lighter. Please try one of them properly on our own nightly job, compare it with what we have on facts and not on blog posts, and write down which scheduler we keep and why. Then we decide once, and nobody reopens it every month.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | The night in Dagster: one day, a retry, a backfill, the lineage, then Prefect | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Six come from the Airflow pages that this trial measures against: 'Airflow: the first DAG' (executors), 'Run for a date: backfill and catchup' (two), 'Retries, alerts and limits' (two) and 'Passing data and waiting for events'. Two come from the dbt pages whose project Dagster loads: 'Tests, contracts and snapshots in dbt' and 'CI/CD for data'. Two come from further back: 'A star schema for the shop' (one transaction) and 'Threads, processes and async' (what a new process costs, which explains most of the numbers on this page). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 177` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **task** is one step of work; a **DAG** is a set of tasks joined by one-way arrows with no loop; a **DAG run** is one run of all of them, for one day of data.

**1.** *(review: 'Airflow: the first DAG')* An **executor** is the part of Airflow that decides how and where a task runs. Which executor gives every task a fresh container of its own, and what does that cost?

- A. The LocalExecutor: each task gets a container on this machine, at no cost
- B. The CeleryExecutor: a new container per task, with no start-up time because its workers are always on
- C. The KubernetesExecutor: a new pod (a container on Kubernetes, the system that runs containers on many machines) per task, so tasks cannot disturb each other, but every task first waits for its pod to start
- D. The EdgeExecutor: containers on the machine of the web page, free of charge

**Your answer:**

**2.** *(review: 'Run for a date: backfill and catchup')* What did Maxime Beauchemin, who started Airflow, call **functional data engineering**?

- A. Writing pipelines in a functional programming language such as Haskell
- B. One large task per night that changes rows in place, so that there are fewer files
- C. Tasks that behave like pure functions (the same input gives the same output, with no side effects), writing whole partitions that a rerun replaces, so that history can be rebuilt by running the tasks again
- D. Keeping every function of a pipeline under ten lines

**Your answer:**

**3.** *(review: 'Run for a date: backfill and catchup')* The nightly DAG's timetable is `CronTriggerTimetable("0 2 * * *", timezone="America/Sao_Paulo", interval=timedelta(days=1))`. What is the **data interval** (the stretch of time a run is about) of the run due at 02:00 on 4 August?

- A. Empty: it starts and ends at 02:00 on 4 August
- B. The 24 hours before the run was due: from 02:00 on 3 August to 02:00 on 4 August, so the run's logical date is 02:00 on 3 August
- C. The 24 hours after the run was due: from 02:00 on 4 August to 02:00 on 5 August
- D. The whole month of August up to the run

**Your answer:**

**4.** *(review: 'Retries, alerts and limits')* Airflow's retry policy adds **jitter** to the pause before each new try. Why?

- A. To make each pause longer than the one before
- B. To make the logs harder to predict, for security
- C. To stop retrying after a fixed number of tries
- D. So that many tasks that failed at the same moment (for example while a database restarted) do not all come back in the same second and knock it over again

**Your answer:**

**5.** *(review: 'Retries, alerts and limits')* `failures.urgency()` calls a failure of `orders` that gave up a **page** (wake the person on call) and a failure of `rides` a **ticket** (deal with it in working hours). On what does it decide?

- A. On how often each task failed in the past month
- B. On the DAG itself: a failure that holds back `report` (the task itself or any task above it) leaves the morning without its numbers, so it pages; nothing needs `rides`, so its failure can wait for daylight
- C. On the size of the task's log
- D. On the hour: failures before 06:00 are always tickets

**Your answer:**

**6.** *(review: 'Passing data and waiting for events')* The warehouse DAG is scheduled with `AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True)`. Why the setting `batch_asset_events=True`?

- A. Without it Airflow 3.4 starts one run of the consumer per asset event, so a backfill of 90 days would rebuild the whole warehouse 90 times; batched, the events that piled up while it was busy go into one build (8 days in one build, measured)
- B. Without it the warehouse would never start
- C. It makes the warehouse build in batches of 1,000 rows
- D. It makes Airflow wait until 04:00 and then take every event of the night

**Your answer:**

**7.** *(review: 'A star schema for the shop')* `orbit.star.build` deletes the star's tables, builds them again and checks them, all inside **one transaction** (a group of database changes that count all together or not at all). What does that give a person who reads the star during a rebuild?

- A. Faster queries, because the tables are cached
- B. Nothing: transactions only matter for money
- C. The half-built tables, so that they can follow the progress
- D. They wait, then see the new tables, never half of them; and if a step fails, nothing of the half-built star stays

**Your answer:**

**8.** *(review: 'Tests, contracts and snapshots in dbt')* What is the dbt test `star_reconciles_with_the_shop`, and when does it fail?

- A. A generic test `unique` on every column of the fact table
- B. A singular test: one `.sql` file in `tests/` whose SELECT returns the pairs of numbers (items, revenue, freight, orders, people, products, sellers) on which the star and the shop disagree; it fails when the SELECT returns rows
- C. A unit test that runs a model on made-up rows
- D. A model contract that checks column types before the build

**Your answer:**

**9.** *(review: 'CI/CD for data')* Slim CI runs dbt with `--state` (a folder with production's manifest, dbt's description of every model and test). Why must that folder never be the same as `--target-path` (where the run writes its own files)?

- A. dbt refuses two flags that point to one folder, with an error
- B. It would make the run slower
- C. The run writes its own manifest into its target folder, so it would overwrite the manifest it is comparing with
- D. Production's manifest is read only

**Your answer:**

**10.** *(review: 'Threads, processes and async')* A service hands work to a **process pool** (a fixed group of worker processes). Why should the pool be made once, when the service starts, and not once per request?

- A. Starting workers costs time: with the start method spawn, each worker is a fresh Python that imports the script's modules again (about 0.37 s for a pool of 8 here), and that cost would be paid on every request
- B. Because of the GIL, a second pool would stop the first
- C. Python allows only one pool per program
- D. A pool made per request would share memory with the others and corrupt it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What task-centric and asset-centric orchestration are, what Dagster is made of, how our night and our dbt project look as assets, what each tool cost on the same night and why, how failures behaved, the traps, Prefect, how a company runs a thousand pipelines, and the decision. Every new word is explained the first time it appears. Every number comes from runs on this server on the same code (`nightly_steps`) and the same days of data, with Airflow 3.4.1, Dagster 1.13.35 (with dagster-dbt 0.29.35) and Prefect 3.9.9; the commands are in the practice and in [labs/177-a-second-opinion-dagster-and-prefect/](../../labs/177-a-second-opinion-dagster-and-prefect/), with all the results in its [results.md](../../labs/177-a-second-opinion-dagster-and-prefect/results.md). Dagster and Prefect were never installed in the project: every command adds them for itself with `uv run --with ...` (`uv` is the tool that installs the libraries the project needs; `--with` adds one more library for that one command).

### 1. Tasks or assets: two ways to describe the night

A scheduler (an **orchestrator**: a program that starts pieces of work in the right order, at the right time, and records what happened) needs a description of the work. There are two ways to write it.

**Task-centric:** "run these steps, in this order". Airflow's nightly DAG says: `pickup`, then `expect`, then `orders`, then `check`, then `report`. The steps are the main thing; what they produce is a side effect that Airflow does not know about unless you tell it (our `report` declares `LAKE_ORDERS`, the one asset of the DAG). A recipe card is task-centric: "boil the water, add the pasta, drain".

**Asset-centric:** "these things should exist, each made from those". The same night says: the day's file in the drop folder should exist; the day's orders in the lake are made from it; the day's report is made from the lake. The scheduler works out the steps from the arrows between the things. A menu with a list of ingredients per dish is asset-centric: the kitchen works out what to cook first.

An **asset**, in Dagster's words, "is an object in persistent storage, such as a table, file, or persisted machine learning model"; an **asset definition** is the code that describes it: its key (its name), what it is made from, and the function that makes it. Dagster used to call these **software-defined assets**, a name you still meet in talks and job ads. Making an asset, or one day of it, is a **materialization**.

What changes in practice is the question you can ask. Task-centric: "did last night's run succeed?". Asset-centric: "is the report of 3 August up to date, and what is it made from?". The second question is the one Kenji's training job really asks. Both kinds of tool can answer both questions with extra work; the difference is which answer comes for free.

### 2. Dagster in one page

A Dagster project is a Python file (or package) with a `Definitions` object: the assets, the jobs, the schedules and the sensors. Ours is [`nightly_assets.py`](../../labs/177-a-second-opinion-dagster-and-prefect/nightly_assets.py).

- **Asset:** a function with `@dg.asset`; `deps=[...]` lists what it is made from. It returns a `MaterializeResult` with **metadata** (facts shown on the web page: rows, revenue, a path).
- **Partition:** a slice of an asset. `DailyPartitionsDefinition(start_date="2018-01-01", timezone="America/Sao_Paulo", hour_offset=2)` gives one partition per day of data on the shop's clock, each complete at 02:00 the next morning, the same rule as the Airflow DAG's data interval. From 2018-01-01 to today that is 3,285 days.
- **Asset check:** a test attached to an asset; a **blocking** check stops everything made from that asset in the same run when it fails.
- **Job:** a selection of assets to make together (`define_asset_job`). **Schedule:** starts a job at fixed times. **Sensor:** a function Dagster calls every 30 seconds by default, which may ask for a run (a file appeared, an asset was made, a run failed).
- **Executor:** how the steps of a run are run. The default, the **multiprocess executor**, starts a fresh Python process for every step; the **in-process executor** runs all steps inside the run's own process.
- **Pool:** a named number of slots shared by all runs, like Airflow's pools (`dagster instance concurrency set orbit_lake 4`).
- **Code location:** a set of definitions loaded by its own **code server** process; a company gives each team its own.

The programs, from Dagster's *OSS deployment architecture* page: the **webserver** ("serves the user interface and responds to GraphQL queries", GraphQL being a way to ask a web server for exactly the fields you want), the **daemon** ("operates schedules, sensors, and run queuing"), and a **code server** per code location. A **run launcher** starts each run as a new process, and the history of runs and events is kept in a database (ours: PostgreSQL, a database `dagster`, beside Airflow's `airflow`). `dagster dev` (and its newer twin `dg dev`) starts all three in one terminal and is "intended for local development _only_", in the docs' words: a real deployment runs them as separate long-running services, the way `pipelines/airflow.sh` runs Airflow's four.

```text
  dagster dev ── webserver (web page, GraphQL)   port 3000
             ├── daemon (schedules, sensors, the run queue every 5 s, backfills every 30 s)
             └── code server (loads nightly_assets.py, answers "what assets exist?")
                       │
   each run:  new Python process ── each step: another new Python process (default executor)
```

### 3. Our night as assets, the warehouse as assets, and a missing arrow

Every asset calls the same function as the Airflow tasks, `nightly_steps.run_step`, through one helper `step(name, context)` that takes the day from the run's partition:

```python
@dg.asset(
    group_name="nightly",
    partitions_def=DAYS,
    deps=[orders_drop],  # made from the day's file: the arrow orders_drop -> lake_orders
    retry_policy=RETRY,
    pool="orbit_lake",  # at most 4 at once, like Airflow's pool
)
def lake_orders(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    step("orders", context)
    counts = nightly_steps.loaded_counts(context.partition_key, nightly_steps.Settings.from_env())
    return dg.MaterializeResult(metadata={"rows": counts["rows"], "rejected": counts["rejected"]})
```

Six tasks became four assets and one check. `orders_drop` does `pickup` and `expect` (the file is the thing; the two steps only make it be there). `lake_orders` loads the day. The data test became the blocking check `lake_orders_pass_the_data_test`. `orders_report` writes the report. `lake_rides` is not a day's asset (a month of rides comes when it comes), so it has no partitions and its own job at 02:00.

The warehouse needed almost no code. **dagster-dbt** (Dagster's library for dbt) reads dbt's **manifest** (dbt's description of every model, test and arrow, `manifest.json`) and makes one asset per model:

```python
@dbt_assets(manifest=WAREHOUSE.manifest_path, project=WAREHOUSE, exclude="resource_type:unit_test")
def warehouse(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    yield from dbt.cli(["build"], context=context).stream()
```

What it made, read back from the web page's API (`dagster_lab.py graph`): **30 assets and 20 checks**. 26 assets come from dbt: 7 sources (the shop's tables), 7 staging, 4 intermediate, 7 marts, 1 snapshot. The ephemeral model `int_customer_addresses_as_of` is not an asset, and rightly: dbt never stores it, it is pasted into the models that use it. 19 dbt data tests became checks on their models (`fact_order_items` has 7), our lake check is the 20th. Two things did not become checks: the 2 **unit tests** (left out on purpose, `exclude="resource_type:unit_test"`: they run in CI), and the **singular test** `star_reconciles_with_the_shop`, which reads several models; dagster-dbt's log said: "Logging an AssetObservation instead of an AssetCheckResult ... is a singular test with multiple dependencies". An **observation** is a record on an asset's page, not a pass or fail: the most important test of the warehouse would not stop anything unless we give it an asset key in its dbt settings.

**The missing arrow.** The graph has two islands: the night (`orders_drop → lake_orders → orders_report`, and `lake_rides`) and the warehouse (`shop/* → staging → intermediate → marts`), with **no arrow between them**. The dbt sources are the shop's tables in the schema `public`; nothing in the warehouse reads the lake. In Airflow the warehouse DAG starts after every nightly load, because `report` writes `LAKE_ORDERS`; the DAGs looked connected, and the picture of assets shows that the connection is only in time, not in data. Either the day's orders should reach a table that dbt reads, or the warehouse should not wait for the night. That is an open question for the owner, recorded in the decision; the trial found it, and nothing else on this phase had.

### 4. The same night, measured

Both tools ran side by side, each with its own data folder holding the same 20 days, on the same shared server (medians):

| | Airflow 3.4.1 | Dagster 1.13.35 |
|---|---|---|
| Start until the web page answers | 6.6 s | 7.5 s (`dagster dev`) |
| Memory at rest (PSS) | 921 MB, 43 processes | 669 MB, 7 processes |
| Memory at the peak of a 10-day backfill | about 956 MB | 3,845 MB, 46 processes |
| One day: run start to end | 6.32 s | 15.69 s; **2.33 s** with the in-process executor |
| Gap between the end of a step and the start of the next | 0.93 s | 3.45 s; 0.15 s in process |
| Request to the end of one run | 6.76 s | 20.07 s; 9.80 s in process |
| Backfill of 10 days, 10 runs at once | **17.8 s** | 66.8 s; 40.6 s tuned |
| Lines of code (no comments) | 301 in 4 files | 186 in 1 file |

For scale: `pipelines/nightly.sh` runs the same night in 1.2 s, and a local Prefect flow in 1.06 s (part 8). The steps' own work was about 2 s everywhere (2.08 s, 1.70 s): everything above it is the scheduler's plumbing.

**PSS** (proportional set size) counts memory that several processes share in equal parts. Airflow's 32 workers are forked copies of the scheduler (fork: a copy of a running process that shares its memory until one of them changes it): RSS (the memory each process can see, shared or not) added up would say 5,799 MB, which counts the same pages 32 times; PSS says 921.

**Why the gap is 3.45 s.** Read the default executor out loud: "for every step, start a fresh Python, import Dagster, import dagster-dbt, load our file and the dbt manifest, then run the step". Measured with `python -X importtime`: `import dagster` 0.60 s, `import dagster_dbt` 1.18 s, our file 0.24 s, about 2 s before any work, plus the start of Python and the run's bookkeeping. It is the spawn cost of 'Threads, processes and async', paid once per step. Four steps in a chain: 4 × about 3.4 s. Airflow's 0.93 s is its scheduler's loop (about once a second), with workers that are already running. With the in-process executor the steps share one process and the gap fell to 0.15 s, the run to 2.33 s; but the run itself still waited 7.47 s to start: the daemon picks queued runs every 5 s, then starts a new process for the run.

**Why the backfill is slower.** Dagster's time for the tuned backfill, read from its history: the 10 runs were **created 26 to 28 s after the request**, because the backfill daemon looks for new backfills every 30 s; they started from 30 to 40 s, one after another; the last ended at 41.8 s. Two settings helped: the in-process executor (66.8 → 51.0 s) and `dequeue_use_threads` with 4 workers (the run queue starting 4 runs at once: 51.0 → 40.6 s). The other side of the coin: 10 runs × 4 steps, each a fresh Python, made the peak 3.85 GB.

**Lines of code** are not like for like: the Airflow side also has a run deadline, a time limit per try, alerts on every kind of give-up and the waiting sensor; the Dagster file has none of those.

### 5. Failures, retries and alerts

The same practice faults as 'Retries, alerts and limits' (a file `faults.toml` in the data folder that makes a step fail on purpose), with a first pause of 3 s:

| Case | What Dagster did |
|---|---|
| `orders` fails its first 2 tries | 2 retries, after 4.49 s and 8.25 s (doubling, with jitter), each a new process; success at try 3; nothing posted |
| `orders` refused by the data rules (exit code 4) | no retry: our helper raises `Failure(allow_retries=False)` when `failures.decide` says another try cannot help; the run failed at 7.48 s; the alert reached the alerts file **18.6 s** after the run ended |
| no file (22 August) | `orders_drop` tried 4 times (waits 5.66, 10.92, 20.69 s), then failed; nothing below it started; after the upload, **re-execution from failure** (a new run of only the failed steps and what follows) succeeded in 15.22 s |
| the data test fails | the blocking check "did not pass", `orders_report` was not made, the run failed at 11.58 s |

A **retry policy** in Dagster (`RetryPolicy(max_retries=3, delay=..., backoff=EXPONENTIAL, jitter=PLUS_MINUS)`) is a close match of Airflow's: read the pause before try n+1 out loud as "the first pause times two to the power n minus one, plus or minus a random part"; with 3 s: about 3, 6, 12 s, measured 4.49 and 8.25 s. Dagster has no cap on the pause (Airflow's `max_retry_delay`).

Alerts are slower. Airflow called our notifier in the worker the moment a task gave up (0.25 s); Dagster's **run failure sensor** is called by the daemon every 30 s and sees the run only after the whole run failed. And there is no run deadline: Dagster offers freshness checks (an asset is late if not made by a time) instead of Airflow's Deadline Alerts, which we did not build.

**Partitions keep score.** After these runs the web page showed, per asset, which days were made and which failed: `orders_drop` 18 of 3,285 days made; `lake_orders` 16 made, 2 failed; `orders_report` 15 made, 3 failed (the day stopped by the check counts as failed for the report). Airflow's grid shows runs; this shows the state of each day of each thing, which is what someone asking "is 13 August there?" wants.

### 6. Sensors and the warehouse: started by data

Two sensors replaced Airflow's waiting:

- `orders_file_arrived` looks at the landing folder and asks for the run of a day whose file came and whose report does not exist (with a **run key**, a name that makes Dagster refuse to start the same request twice). After an upload, the run was created 29.2 s and 13.6 s later. Airflow's `expect` noticed a file 0.2 to 1.4 s after the upload with checks every 10 s, and up to 5 minutes with the real checks every 5 minutes.
- `report_made_build_warehouse`, an **asset sensor**, asks for the warehouse job when `orders_report` is made. One day: warehouse run created 6.40 s after the report, started 15.68 s after, done after 35.87 s. Airflow: about 1.0 s from `report` to `dbt_build`. A 10-day backfill gave **one** warehouse build (the sensor reads only the newest event at each look); Airflow's batched schedule gave 3. When switched on, the sensor at once asked for one build, for the newest report that already existed.

The warehouse job itself: **20.65 s** against **10.08 s** for `dbt build` alone, the same models and tests. In one run, the step process started at 7.97 s, dagster-dbt started dbt at 15.79 s, dbt finished at 28.10 s. For that price you get every model, test and row count on the web page, the model-level lineage, and the possibility to build any subset of models from the page.

### 7. Traps on the way

1. **Dagster's `.env` beats the shell.** Started in `~/orbit`, Dagster loaded the project's `.env` (the git-ignored file with the database settings) and **its** values replaced the shell's: our `POSTGRES_DB=orbit_177` became `orbit` inside every asset. dbt and `orbit.data.shop_db` do the opposite (the shell wins). We caught it with a test asset before any run wrote anything. The lab starts Dagster in `DAGSTER_HOME`, a folder with no `.env`. A trap of this kind sends a test run into production's database.
2. **dbt parsed in every process.** dagster-dbt's documented pattern `prepare_if_dev()` runs `dbt parse` whenever the file is loaded under `dagster dev`, and every step process inherits that: a run took 45.46 s instead of 15.69 s. The lab parses once, in `setup`.
3. **A temporary environment that disappeared.** `uv run --with` builds a temporary environment that `uv` deletes when its command ends; a `dagster dev` started from inside another `uv run` lost its Python, and every run failed with exit code 255. The lab starts `dagster dev` with its own `uv run --with`.
4. Partitioned asset checks are a preview feature (`PreviewWarning`), and the state of a backfill (`BulkActionStatus`) is not in Dagster's public API.

None of these is a reason to reject Dagster; each cost an hour, and each would cost a team a bad night.

### 8. Prefect: a small real flow, the rest on paper

**Prefect** is task-centric like Airflow, but closer to plain Python: a **flow** is a function with `@flow`, a **task** a function with `@task` called inside it, and the arrows are the calls. Our night, [`prefect_flow.py`](../../labs/177-a-second-opinion-dagster-and-prefect/prefect_flow.py):

```python
@flow(name="nightly", log_prints=True)
def nightly(day: str):
    rides = step.submit("rides", day)  # starts at once, nothing waits for it
    pickup = step.submit("pickup", day)
    expect = step.submit("expect", day, wait_for=[pickup])
    orders = step.submit("orders", day, wait_for=[expect])
    check = step.submit("check", day, wait_for=[orders])
    report = step.submit("report", day, wait_for=[check])
```

`submit()` starts a task without waiting and returns a **future** (a handle to a result that will exist later); `wait_for` draws the arrow. The task `step` has `retries=3` and a `retry_condition_fn` that asks `failures.decide`, so a refused file is not retried. Run locally (the tasks in threads of one process, Prefect's default task runner, with a temporary local server keeping the history in SQLite), five days took **1.06 s** a run, 0.01 s between tasks, 12.0 s for all five with the server's start and stop.

That local run is the fair part. In production Prefect adds a **deployment** ("server-side representations of flows": a flow with its schedule and settings), a **work pool** (a queue of runs for one kind of machine) and a **worker** ("lightweight polling services that retrieve scheduled runs from a work pool and execute them", every 15 s by default; the `process` worker "executes flow runs in subprocesses"). We read those pages and did not run them, so their cost is not on this page. Prefect also has **assets** (`@materialize`), but its documentation marks the assets pages as a Prefect Cloud feature, the paid service. Prefect would give Orbit a lighter Airflow; it would not give the asset view, and Orbit's Airflow already does what the night needs.

### 9. A thousand pipelines

A company with more than a thousand pipelines meets problems that one nightly DAG never shows. What helps, in any of the three tools:

- **Generate, do not copy.** Most of a thousand pipelines are the same shape with different settings (a table, a source, a schedule). A **factory** (one file that reads a list of configurations and makes one DAG per entry) keeps them identical and reviewable. Measured: Airflow read 1,000 separate DAG files in 2.09 s, and one factory file making the same 1,000 DAGs in 1.28 s.
- **Keep the top of every file light.** Airflow's dag-processor reads every file again and again (every 30 s by default); 'Airflow: the first DAG' measured 22 ms for a light file against 477 ms with heavy imports at the top. A thousand heavy files is minutes of parsing per round.
- **Split by team.** Airflow: one folder or **DAG bundle** per team, owners and tags on every DAG, more than one scheduler for high availability. Dagster: one code location per team, each loaded by its own code server, so one team's broken file does not stop the others. Building 1,000 groups of 6 partitioned assets (6,000 assets) took Dagster 5.19 s, and with the default executor that load happens in every run and step process; splitting code locations is what keeps it small.
- **Share limits, not luck.** Pools for a source that many pipelines read, a queue limit on runs, retries with jitter so that a shared outage does not come back all at once.
- **Know who reads what.** With a thousand pipelines, "what breaks if I change this table?" is the daily question. This is where asset-centric tools shine: the lineage is the program. Airflow answers it only for the tables declared as assets; dbt answers it for the warehouse.

### 10. The trade-off and the decision

A **trade-off** is a choice where each option is better at something; an honest one names what each side wins, measured, and decides by what the company needs. Here:

- **Dagster won** on the description: one picture of everything Orbit produces, with the state of every day of every asset, the dbt models and their tests in the same graph, tests that live on the data, and a fact the DAGs hid (the warehouse does not read the lake). Its memory at rest was lower, its code shorter.
- **Airflow won** on everything the night needs: about a second per arrow against 3.4 s, a backfill in 18 s against 41 to 67 s, a quarter of the memory under load, an alert in a fraction of a second against 18.6 s, a run deadline, and seven pages of tests, alerts, a runbook and a release step already built on it.
- **Airflow 3 is moving toward assets too.** `@asset` (from Airflow 3.0) writes a DAG that produces one asset; since Airflow 3.2, asset events can carry a **partition key**, with `CronPartitionTimetable` and `PartitionedAssetTimetable` in the installed 3.4.1. Orbit can keep the asset thinking without changing tools.

**Decision** ([docs/decisions/0010-airflow-stays-after-the-dagster-trial.md](../../docs/decisions/0010-airflow-stays-after-the-dagster-trial.md)): **Airflow stays** Orbit's scheduler. Every table or file that a task writes for others is declared as an Airflow asset, as `LAKE_ORDERS` is; a later need for partitioned assets tries Airflow's asset partitions first. Prefect is not pursued. Nothing in the product changed: the lab stays in `labs/`, and neither tool was added to the project's libraries. The record also says what moving would take if the owner prefers Dagster, and what would reopen the question (many teams with hundreds of tables, chains of many short steps where a second per arrow matters, a Dagster release without the per-process cost).

### Key terms

| Term | Meaning |
|---|---|
| **Orchestrator** | A program that starts pieces of work in the right order and at the right time, retries them and records what happened: Airflow, Dagster, Prefect |
| **Task-centric orchestration** | Describing a pipeline as steps to run and arrows between them; what the steps produce is a side effect (Airflow, Prefect) |
| **Asset-centric orchestration** | Describing a pipeline as the things that should exist and what each is made from; the steps follow from those arrows (Dagster) |
| **Dagster** | An open-source orchestrator (Apache 2.0) built around assets; webserver, daemon and code servers, with its history in a database |
| **Software-defined asset** | Dagster's older name for an asset definition: code that describes one object in storage (a file, a table, a model), what it is made from, and how to make it |
| **Materialization** | Making an asset, or one partition of it, and recording that it was made, with its metadata |
| **Asset check** | A test attached to an asset; a blocking check stops what is made from the asset in the same run when it fails |
| **Partitions definition** | The rule that cuts an asset into slices, here one per day on the shop's clock (`DailyPartitionsDefinition`) |
| **Sensor (Dagster)** | A function the daemon calls every 30 s by default that may ask for runs: on a file, on an asset made (asset sensor), on a failed run (run failure sensor) |
| **Daemon (Dagster)** | The long-running program that runs schedules and sensors, takes runs from the queue (every 5 s) and turns backfills into runs (every 30 s) |
| **Code location** | A set of Dagster definitions loaded by its own code server process; usually one per team |
| **Executor (Dagster)** | How a run's steps are run: multiprocess (default, a new Python process per step) or in-process (all steps in the run's process) |
| **dagster-dbt** | Dagster's library that makes one asset per dbt model, source, seed and snapshot, and one asset check per data test |
| **Asset observation** | A record on an asset's page that is not a pass or fail; dagster-dbt logs a singular test with several models as one |
| **Re-execution from failure** | A new run of only the failed steps of a run and the steps after them |
| **Prefect** | An open-source orchestrator (Apache 2.0) where a flow is a Python function and tasks are the functions it calls |
| **Flow, task (Prefect)** | A function with `@flow`, whose run is a flow run; a function with `@task` called inside it, whose run is a task run |
| **Deployment, work pool, worker** | Prefect's production pieces: a flow with its schedule on the server; a queue of runs for one kind of machine; a program that polls a pool and runs what it finds |
| **PSS** | Proportional set size: a process's memory with shared pages divided among the processes that share them; adding PSS does not count shared memory twice |
| **Trade-off** | A choice where each option is better at something; an honest one is decided by measured facts about what the company needs |

### Common mistakes

- Comparing tools on blog posts or feature lists. Run the same work, on the same code and data, side by side, and measure what the company needs; read the current documentation of the versions you run.
- Comparing a tuned setup with a default one. Our Dagster backfill was 66.8 s by default and 40.6 s tuned; say which one a number is, and tune both or neither.
- Adding up RSS for programs that fork workers: Airflow's 5,799 MB was really 921 MB.
- Trusting `dagster dev` as a deployment. It is for local work; production needs the webserver, the daemon and the code servers as separate services, watched and restarted.
- Starting Dagster in a folder with a `.env` file: its values beat the shell's, and a test run can reach production's database.
- Parsing dbt in every process (`prepare_if_dev()` under `dagster dev`): parse once, at deploy time.
- Assuming every dbt test becomes a check: a singular test with several models becomes only an observation, and stops nothing.
- Reading "the DAGs are connected" as "the data is connected": the warehouse ran after the load, and read nothing of it.
- Moving the product after a trial that a measurement did not support. A trial that ends with "keep what we have" is a success, if it is written down.

### Read more

- Dagster documentation, [*Assets*](https://docs.dagster.io/guides/build/assets): what an asset and an asset definition are, dependencies, materialization.
- Dagster documentation, [*OSS deployment architecture*](https://docs.dagster.io/deployment/oss/oss-deployment-architecture): the webserver, the daemon, code servers, run launchers and the history database.
- Dagster documentation, [*Backfilling data*](https://docs.dagster.io/guides/build/partitions-and-backfills/backfilling-data) and [*Asset checks*](https://docs.dagster.io/guides/test/asset-checks).
- Dagster documentation, [*dagster-dbt reference*](https://docs.dagster.io/integrations/libraries/dbt/reference): models as assets, tests as checks, singular tests, `prepare_if_dev`.
- Prefect documentation, [*Flows*](https://docs.prefect.io/v3/concepts/flows), [*Deployments*](https://docs.prefect.io/v3/concepts/deployments), [*Workers*](https://docs.prefect.io/v3/concepts/workers) and [*Assets*](https://docs.prefect.io/v3/concepts/assets) (marked as a Prefect Cloud feature).
- Airflow documentation, [*Asset Definitions*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/assets.html): `@asset` and, since 3.2, asset partitions (version 3.4.1, the one installed).
- Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018, an essay on Medium), the essay of this phase. Its "immutable partitions" are what Dagster's partitioned assets make visible: one square per day of each table, made or not.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed, and Airflow can stay stopped: its numbers are on this page and in [results.md](../../labs/177-a-second-opinion-dagster-and-prefect/results.md). Dagster and Prefect are not installed in the project: each command adds them with `uv run --with`.

**What this practice creates, and how to undo it.** A PostgreSQL database `dagster` for Dagster's history (beside `orbit` and `airflow`, in the same container), the folder `data/dagster` (Dagster's settings and logs), and the practice folder `/tmp/orbit-177`. In the shop's database `orbit`, only the warehouse job of step 3 writes: it rebuilds the dbt schemas `analytics*` as every warehouse build does; nothing in `public` changes. Undo it all at the end of step 5.

The files of the lab (each explains itself at the top):

- [`nightly_assets.py`](../../labs/177-a-second-opinion-dagster-and-prefect/nightly_assets.py): the Dagster definitions: four assets, a check, the dbt assets, jobs, schedules, sensors.
- [`dagster_lab.py`](../../labs/177-a-second-opinion-dagster-and-prefect/dagster_lab.py): sets up, starts, stops and measures Dagster through its web page's API.
- [`prefect_flow.py`](../../labs/177-a-second-opinion-dagster-and-prefect/prefect_flow.py): the night as a Prefect flow, timed. [`scale_lab.py`](../../labs/177-a-second-opinion-dagster-and-prefect/scale_lab.py): a thousand pipelines in each tool.

### 1. Set up and start Dagster (3 min)

Set the settings as **environment variables** (named values that programs inherit from the terminal), play the partner for 1 to 14 August and for 1 January (a day the data rules refuse), then set up and start Dagster:

```bash
DG="uv run --with dagster==1.13.35 --with dagster-webserver==1.13.35 --with dagster-dbt==0.29.35 --with dagster-postgres==0.29.35"
L=labs/177-a-second-opinion-dagster-and-prefect
export DAGSTER_HOME=$PWD/data/dagster ORBIT_DATA=/tmp/orbit-177 ORBIT_TODAY=2018-08-11 ORBIT_RETRY_DELAY=3
for day in 2018-01-01 $(seq -f "2018-08-%02g" 1 14); do
    uv run python -m orbit.pipelines.landing upload $day --landing $ORBIT_DATA/landing/orders
done
$DG python $L/dagster_lab.py setup     # database `dagster`, dagster.yaml, dbt parse, pool orbit_lake = 4
$DG python $L/dagster_lab.py start     # dagster dev in the background, port 3000
```

`DAGSTER_HOME` is Dagster's own folder: `setup` writes its settings there (`dagster.yaml`: the history in the database `dagster`, at most 10 runs at once, telemetry off) and `start` runs Dagster inside it, away from the project's `.env` (theory part 7). `ORBIT_RETRY_DELAY=3` makes the first retry wait 3 s instead of 5 minutes. `start` prints two times: until the web page answers, and until our code is loaded (ours: 7.5 s and 7.6 s). Open <http://127.0.0.1:3000>, then *Assets*, then the lineage view: two groups, `nightly` (and `rides`) and the dbt models, and look for an arrow between them (theory part 3).

### 2. One day, a retry, a refusal (2 min)

Run three days one after another, timed, through the web page's API (as a click on *Materialize* would):

```bash
$DG python $L/dagster_lab.py runs 2018-08-06 2018-08-07 2018-08-08
$DG python $L/dagster_lab.py runs 2018-08-06 2018-08-07 2018-08-08 --job nightly_job_in_process
```

Each line shows a day's run: the time from the request, the run's own time, the wait to start, the gap between steps. Ours, medians of five: 15.69 s a run with a 3.45 s gap (a new process per step), and 2.33 s with a 0.15 s gap in one process. Now make `orders` fail its first two tries on 12 August (a fault file, as in 'Retries, alerts and limits'), and run the refused 1 January:

```bash
cat > $ORBIT_DATA/faults.toml <<'EOF'
[orders]
fail_tries = 2
code = 1
days = ["2018-08-12"]
EOF
$DG python $L/dagster_lab.py runs 2018-08-12 && $DG python $L/dagster_lab.py events last
rm $ORBIT_DATA/faults.toml
$DG python $L/dagster_lab.py runs 2018-01-01
sleep 35; uv run python -m orbit.pipelines.failures alerts --last 2
```

`events last` tells the run's story: `STEP_UP_FOR_RETRY` twice (ours after 4.49 s and 8.25 s), then success. 1 January fails at `lake_orders` with exit code 4 and no retry; within 30 s the run failure sensor writes a `[PAGE]` alert (ours: 18.6 s after the run ended).

### 3. A backfill, the warehouse, the lineage (2 min)

An **asset backfill** of ten days (one run per day, at most 10 at once), then the warehouse job and plain `dbt build`, then the graph:

```bash
$DG python $L/dagster_lab.py backfill 2018-08-01 2018-08-10
$DG python $L/dagster_lab.py warehouse --runs 1
$DG python $L/dagster_lab.py graph
```

The backfill prints when its runs were created and started: ours were created 26 to 28 s after the request (the backfill daemon looks every 30 s), and the whole took 66.8 s (Airflow 17.8 s). `warehouse` rebuilds the schemas `analytics*` in `orbit` twice, once through Dagster and once with dbt alone (ours: 20.65 s against 10.08 s). `graph` prints every asset, what it is made from, its checks, and the days made and failed: 30 assets, 20 checks, and no arrow from `orders_report` to any dbt source. On the web page, open `orders_report`: one square per day, made or failed.

### 4. Compare and read the decision (2 min)

```bash
$DG python $L/dagster_lab.py memory
uv run python $L/dagster_lab.py loc
```

`memory` adds up each process's PSS (ours at rest: 669 MB in 7 processes; Airflow's 921 MB when it runs). `loc` counts the lines of code on each side (Airflow 301, Dagster 186). Then read the decision record [0010](../../docs/decisions/0010-airflow-stays-after-the-dagster-trial.md): the measured table, what each tool did better, the decision, and what moving to Dagster would take.

### 5. Prefect, then stop and clean up (1 min)

Run the same night as a Prefect flow (with its temporary local server, which keeps its history in `PREFECT_HOME`; `PREFECT_SERVER_ANALYTICS_ENABLED=false` stops that server from sending anonymous usage data to Prefect, which it does by default), then stop Dagster and remove what the practice made:

```bash
PREFECT_HOME=$ORBIT_DATA/prefect PREFECT_SERVER_ANALYTICS_ENABLED=false uv run --with prefect==3.9.9 python $L/prefect_flow.py 2018-08-06 2018-08-07 2018-08-08
$DG python $L/dagster_lab.py stop
docker exec orbit-postgres psql -U orbit -d postgres -c "DROP DATABASE dagster"
rm -rf data/dagster /tmp/orbit-177
```

Prefect prints each run's time and the gap between tasks (ours: 1.06 s a run, 0.01 s). `stop` ends the whole group of Dagster's processes; `ps aux | grep dagster` should show nothing. The dbt schemas in `orbit` stay: they are the same ones the warehouse DAG builds every night.

### What you built

- The nightly job and the warehouse in Dagster, calling the same code as the Airflow DAG: four assets partitioned by day, a blocking check, 26 dbt assets with 19 checks, jobs, schedules, sensors: [`nightly_assets.py`](../../labs/177-a-second-opinion-dagster-and-prefect/nightly_assets.py)
- A driver that sets up, runs and measures it through the web page's API: [`dagster_lab.py`](../../labs/177-a-second-opinion-dagster-and-prefect/dagster_lab.py); the night as a Prefect flow: [`prefect_flow.py`](../../labs/177-a-second-opinion-dagster-and-prefect/prefect_flow.py); a thousand pipelines in each tool: [`scale_lab.py`](../../labs/177-a-second-opinion-dagster-and-prefect/scale_lab.py)
- Every number with its command: [results.md](../../labs/177-a-second-opinion-dagster-and-prefect/results.md); the decision: [docs/decisions/0010-airflow-stays-after-the-dagster-trial.md](../../docs/decisions/0010-airflow-stays-after-the-dagster-trial.md)
- An answer for Kenji: "We rebuilt the night and the warehouse in Dagster and ran both side by side. Dagster drew the better picture: every table, every day, every test, in one graph, and it showed us that the warehouse does not even read the lake. But on what your jobs need from a scheduler, Airflow was faster and lighter everywhere: a second between two steps instead of 3.4, a ten-day backfill in 18 s instead of 41 to 67, an alert in under a second instead of 18. Prefect ran the night in a second, but it is a task scheduler like Airflow and keeps its asset view in its paid cloud. Airflow stays; put your training jobs on it, scheduled on the asset `orbit_lake_orders`. The decision and what would reopen it are in docs/decisions/0010."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **asset** in Dagster is a thing in storage that should exist (a file, a table); a **partition** is one slice of it, here one day; a **run** is one execution of a job; an **executor** decides how a run's steps are run.

**1.** What is a software-defined asset in Dagster?

- A. A file that Dagster downloads from the internet before a run
- B. A task with a retry policy
- C. Code that describes one object in storage that should exist (a file, a table, a model), what it is made from and how to make it; Dagster works out the order of the steps from those "made from" arrows
- D. A row in Dagster's history database

**Your answer:**

**2.** With Dagster's default executor, a run of the night took 15.69 s against Airflow's 6.32 s, with 3.45 s between two steps. Why?

- A. Dagster's steps did more work (their own time was much longer)
- B. The default executor starts a fresh Python process for every step, which imports Dagster (0.60 s), dagster-dbt (1.18 s) and our file again before any work; with all steps in the run's own process the gap fell to 0.15 s
- C. Dagster's database was slower than Airflow's
- D. The retry policy waited between every two steps

**Your answer:**

**3.** A backfill of 10 days took 17.8 s in Airflow and 66.8 s in Dagster (40.6 s tuned). Where did Dagster's time go?

- A. The steps themselves were slow
- B. Dagster ran the ten days strictly one after another, never two at once
- C. dbt ran inside every run
- D. The backfill daemon looks for new backfills every 30 s, so the runs were created 26 to 28 s after the request; the runs were then launched one after another, each as a new process, with a new process for each step too

**Your answer:**

**4.** The lake's data test failed on 14 August. What did Dagster do?

- A. It retried the check forever
- B. It made the report anyway and added a warning
- C. Nothing: checks are only shown on the web page
- D. The blocking check was marked "did not pass", `orders_report` was not made, the run failed, and that day of the report counts as failed

**Your answer:**

**5.** The lab starts Dagster in `DAGSTER_HOME`, not in `~/orbit`. Why?

- A. Dagster refuses to start in a folder that is a git repository
- B. It starts faster there
- C. Dagster loads the `.env` file of the folder it starts in, and its values beat the shell's: a shell's `POSTGRES_DB=orbit_177` became `orbit`; `DAGSTER_HOME` has no `.env`
- D. The web page needs to write into its working folder

**Your answer:**

**6.** The asset graph showed two groups with no arrow between them. What did that reveal?

- A. A bug in dagster-dbt that drops arrows
- B. That the rides are never loaded
- C. That dbt models do not depend on each other
- D. That the dbt sources are the shop's tables in `public`, not the lake the nightly job writes: the warehouse is rebuilt after every load, but no table of it reads what the load wrote

**Your answer:**

**7.** What did dagster-dbt make of the dbt project's tests?

- A. The 19 data tests on models became asset checks; the singular reconciliation test, which reads several models, became only an observation (a record, not a pass or fail); the unit tests were left out by our selection
- B. Every test, unit tests included, became an asset of its own
- C. It ignored all tests: Dagster has its own
- D. Each test became a separate job

**Your answer:**

**8.** Which sentence about Prefect matches what this page found?

- A. Prefect is task-centric like Airflow (a flow is a Python function that calls tasks); the night ran locally in 1.06 s with 0.01 s between tasks; its asset pages are marked as a Prefect Cloud feature; deployments, work pools and workers were read in the docs, not run
- B. Prefect is asset-centric like Dagster, and its assets are free in every version
- C. Prefect cannot run without Kubernetes
- D. Prefect ran the night more slowly than Dagster's default executor

**Your answer:**

**9.** A company has more than a thousand pipelines. Which advice comes from this page?

- A. One file per pipeline, each importing what it needs at the top
- B. Move them all to Dagster, because it reads definitions faster
- C. Generate pipelines of the same shape from configuration with a factory, keep the top of every file light, split them by team (bundles in Airflow, code locations in Dagster), share limits with pools; Airflow read 1,000 DAG files in 2.09 s and one factory file in 1.28 s
- D. Put all of them into one DAG, so that there is one thing to watch

**Your answer:**

**10.** What did the trial decide, and why?

- A. Move the product to Dagster, because its picture of the assets is better
- B. Airflow stays: Dagster's gains were in describing and showing the work, while Airflow was faster and lighter on everything the night needs; the asset thinking is kept in Airflow by declaring outlet assets (and asset partitions since 3.2); the decision is recorded in `docs/decisions/`
- C. Run Airflow and Dagster side by side for ever
- D. Replace both with Prefect, the fastest in a local run

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Orchestrator:** a program that starts pieces of work in the right order and at the right time, and records what happened (Airflow, Dagster, Prefect).
- **DAG:** steps joined by one-way arrows with no loop; Airflow's name for one pipeline.
- **Asset:** a thing in storage that a pipeline produces (a table, a file, a model).

### Data engineering

**1. Compare Airflow, Dagster and Prefect. Which would you choose, and when?**

*Task-centric or asset-centric; what each is good at; measured costs; the team and what exists already.*

**2. What are assets in Dagster, and how do they differ from tasks?**

*An object in storage and the code that makes it; arrows between things, partitions, checks; what you get for free.*

**3. How do you manage more than a thousand DAGs?**

*Factories from configuration, light files, split by team, shared limits, lineage and ownership.*

**4. What is the difference between task-centric and asset-centric orchestration?**

*A recipe against a menu; which question each answers for free.*

**5. Your team wants to replace its scheduler with a newer one. How do you run a fair trial?**

*Same work, same code, side by side, measured; the docs of the versions you run; tuned or default; write the decision down.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers three:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 313 | Airflow, Dagster or Prefect: compare them | Theory parts 1, 4, 8 and 10 (the two ways to describe work, the measured table, Prefect's flow, the trade-off) and the model answer of interview question 1 |
| DE 322 | Assets in Dagster | Theory parts 2 and 3 (asset definitions, partitions, checks, the night and the dbt project as assets, the missing arrow) and the model answer of interview question 2 |
| DE 323 | Running more than a thousand DAGs | Theory part 9 (factories, light files, splitting by team, limits, lineage, measured) and the model answer of interview question 3 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 177 | [A second opinion: Dagster and Prefect](phase-15-orchestration-dbt/177-a-second-opinion-dagster-and-prefect.md) | Lab | 7/10 | 9/10 | 2027-10-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 to 5 (put the next free number in the first column):

```
| N | 177 · A second opinion: Dagster and Prefect | The nightly job (same nightly_steps code, same days) in Dagster 1.13.35 (4 daily-partitioned assets, a blocking check, 26 dbt assets via dagster-dbt 0.29.35) and in a local Prefect 3.9.9 flow, against the Airflow 3.4.1 DAGs | Dagster: run 15.69 s (gap 3.45 s; in process 2.33 s, gap 0.15 s); 10-day backfill 66.8 s (tuned 40.6 s); memory 669 MB at rest, 3,845 MB peak; alert 18.6 s after the run; warehouse job 20.65 s vs dbt alone 10.08 s; Prefect local run 1.06 s, gap 0.01 s | Airflow: run 6.32 s (gap 0.93 s); backfill 17.8 s; memory 921 MB at rest, about 956 MB peak; alert 0.25 s; decision: Airflow stays (docs/decisions/0010) | `$DG python labs/177-a-second-opinion-dagster-and-prefect/dagster_lab.py runs ...`, `... backfill 2018-08-01 2018-08-10`, `... warehouse --runs 3`, `... memory`; `uv run --with prefect==3.9.9 python labs/177-a-second-opinion-dagster-and-prefect/prefect_flow.py ...` (results.md) |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (it is in `.gitignore`):

```bash
git status
git add -A
git commit -m "Iteration 177: A second opinion: Dagster and Prefect"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Airflow: the first DAG': the KubernetesExecutor starts a pod per task; Airflow's docs say each task "is isolated to one container so no noisy neighbor problem", and that "there is latency on startup since the container or pod needs to deploy". Dagster's default executor makes the same trade with processes instead of pods: a new Python per step, isolated, 3.45 s between steps (theory part 4).
*Why not the others:* A: the LocalExecutor runs tasks as processes on this machine, not in containers. B: Celery's workers are always on and take tasks from a queue; they do not start a container per task. D: the EdgeExecutor is a queued executor like Celery, with workers on other machines; it starts no container per task.

**2. C.** Taught in 'Run for a date: backfill and catchup': pure tasks, whole partitions replaced on a rerun, history rebuilt by running the tasks again. Dagster's partitioned assets make that idea visible: one square per day of each table, made or failed (theory part 5).
*Why not the others:* A: the essay is about how pipelines behave, not about a programming language. B: changing rows in place is what the essay argues against. D: the length of functions is not the point.

**3. B.** Taught in 'Run for a date: backfill and catchup': "let each run be about the 24 hours before it"; the logical date is the start of the interval, 02:00 on 3 August. Dagster's `DailyPartitionsDefinition(..., hour_offset=2)` gives the same rule: the day of 3 August is complete at 02:00 on the 4th (theory part 2).
*Why not the others:* A: that was the timetable without `interval`, before that page. C: a run is about data that already happened. D: the interval is one day.

**4. D.** Taught in 'Retries, alerts and limits': jitter spreads the pauses so that tasks that failed together do not return together. Dagster's `RetryPolicy` has the same setting, `jitter=PLUS_MINUS` (theory part 5).
*Why not the others:* A: that is the backoff (doubling), not the jitter. B: jitter is not about security. C: that is the number of retries.

**5. B.** Taught in 'Retries, alerts and limits': a failure that holds back `report` pages; a failure of `rides`, which nothing needs, is a ticket. The Dagster lab reuses the same rules (`failures.decide`) for its retries and its alert (theory part 5).
*Why not the others:* A: the history of failures is not used. C: the log's size is not used. D: the hour is not used; the deadline is a separate alert.

**6. A.** Taught in 'Passing data and waiting for events': "Asset-triggered Dags create one Dag run per event by default" in Airflow 3.4; batched, the warehouse took 8 days in one build. Dagster's asset sensor reads only the newest event at each look: one build for a 10-day backfill (theory part 6).
*Why not the others:* B: the warehouse starts either way, once per event. C: the setting is about events, not rows. D: the warehouse no longer starts at a fixed hour.

**7. D.** Taught in 'A star schema for the shop': someone reading during a rebuild waits, then sees the new tables, never half of them; a failed step rolls everything back. dbt, and so Dagster's warehouse job, builds model by model without such a transaction, which is why 'A bad deploy: undo wrong data' needed write-audit-publish.
*Why not the others:* A: a transaction does not cache. B: transactions protect any group of changes. C: other sessions never see uncommitted tables.

**8. B.** Taught in 'Tests, contracts and snapshots in dbt': a singular test is a SELECT that returns the rows that are wrong. Because it reads several models, dagster-dbt logged it as an observation and not as a check (theory part 3).
*Why not the others:* A: that is a generic test. C: unit tests run a model on made-up rows; this one reads the real tables. D: a contract checks columns and types, not sums.

**9. C.** Taught in 'CI/CD for data': dbt's docs warn that the run would overwrite the manifest it compares with. The Dagster lab has the same care: its dbt runs write into their own folder in the data folder, never into `warehouse/target`.
*Why not the others:* A: dbt does not refuse; it overwrites. B: speed is not the problem. D: nothing makes the file read only.

**10. A.** Taught in 'Threads, processes and async': spawn starts a fresh Python that imports the modules again, so a pool is made once and reused. Dagster's default executor pays that cost for every step of every run, which is most of its 3.45 s between steps (theory part 4).
*Why not the others:* B: the GIL is per process and does not stop another pool. C: a program may have several pools. D: processes do not share memory unless asked to.

### Answers: quiz after

**1. C.** Theory part 1: an asset is "an object in persistent storage", and its definition is the code that describes it, what it is made from, and how to make it. `lake_orders` has `deps=[orders_drop]`, and Dagster runs `orders_drop` first.
*Why not the others:* A: Dagster downloads nothing; an asset is what the pipeline produces. B: a retry policy is a setting of an asset, not what it is. D: the history records materializations; the asset is the thing.

**2. B.** Theory part 4: the steps' own time was 1.70 s against 2.08 s; the difference is the new process per step: about 2 s of imports before any work. In one process the run took 2.33 s.
*Why not the others:* A: Dagster's steps took less of their own time, not more. C: the history database was not the slow part. D: no step failed, so nothing waited for a retry.

**3. D.** Theory part 4: the backfill daemon's 30 s look, then serial launches of new processes. The in-process executor (51.0 s) and four queue workers (40.6 s) shortened it.
*Why not the others:* A: the steps took about 2 s per day, as in Airflow. B: the runs did overlap (at most 10 at once); they were only launched one after another. C: the nightly job's runs do not run dbt.

**4. D.** Theory parts 2 and 5: a blocking check stops what is made from its asset in the same run; the run failed at 11.58 s, and the report's partition for that day counts as failed.
*Why not the others:* A: our check returns "did not pass" and is not retried. B: blocking means the report is not made. C: a blocking check stops the run's next steps.

**5. C.** Theory part 7: Dagster's `.env` loading sets the file's values over the environment; dbt and `shop_db` do the opposite. In `~/orbit` a test run would have reached `orbit`.
*Why not the others:* A: Dagster starts in any folder. B: the folder does not change the speed. D: the web page writes into `DAGSTER_HOME` wherever it is started.

**6. D.** Theory part 3: the dbt sources are `public`'s tables; the Airflow DAGs looked connected through `LAKE_ORDERS`, but only in time. The open question is in the decision record.
*Why not the others:* A: dagster-dbt draws every arrow the manifest has; this one does not exist. B: `lake_rides` is in the graph and was made. C: the dbt models have their arrows (staging, intermediate, marts).

**7. A.** Theory part 3: 19 checks from dbt's data tests, an `AssetObservation` for the singular test with several dependencies, unit tests excluded by `exclude="resource_type:unit_test"`.
*Why not the others:* B: tests become checks or observations, not assets. C: dagster-dbt turns them into checks. D: tests run inside the warehouse job's `dbt build`.

**8. A.** Theory part 8: a flow of tasks with `submit` and `wait_for`, run in threads of one process; the cloud badge on the assets pages; the production pieces on paper.
*Why not the others:* B: Prefect describes tasks, and its assets are marked as a Cloud feature. C: a local run and a `process` worker need no Kubernetes. D: it was the fastest of the three in a local run.

**9. C.** Theory part 9: factories, light files, splitting by team, pools, lineage. Measured: 2.09 s for 1,000 files, 1.28 s for one factory.
*Why not the others:* A: heavy imports at the top cost every round of parsing (22 ms against 477 ms per file). B: Dagster took 5.19 s to build 6,000 assets, in every run and step process. D: one huge DAG cannot be owned, paused or retried by team.

**10. B.** Theory part 10 and decision 0010: Airflow stays; the asset thinking is kept inside it; nothing in the product changed.
*Why not the others:* A: no measurement favored Dagster on what the night needs. C: two schedulers for one job double the work and the alerts. D: Prefect's local run is not a deployment, and it would not give the asset view.

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare Airflow, Dagster and Prefect. Which would you choose, and when?

- **Airflow** (started at Airbnb in 2014, Apache 2.0): **task-centric**, the most used, a huge set of providers (ready-made operators for other systems); Airflow 3 added `@asset`, asset-driven scheduling and, since 3.2, asset partitions. Strong on schedules, backfills, retries, pools, deadlines. On our night: 6.32 s a run, 0.93 s between steps, a ten-day backfill in 17.8 s.
- **Dagster** (Apache 2.0, first released 2018): **asset-centric**, the pipeline is a graph of **software-defined assets** with **partitions** and **asset checks**; dbt models become assets by themselves; the web page shows the state of every day of every table. On our night: 15.69 s a run by default (a new process per step), 2.33 s in process, a backfill 41 to 67 s, 3.85 GB at the peak; it showed us that our warehouse does not read the lake.
- **Prefect** (Apache 2.0, first released 2019): task-centric, plain Python functions as **flows** and **tasks**, **deployments**, **work pools** and polling **workers**; very light locally (1.06 s a run); its asset lineage is a Prefect Cloud feature.
- **Choose:** Airflow when it already runs and the team knows it, or for many integrations; Dagster when many teams own many tables and lineage and freshness per table matter more than seconds; Prefect for Python-heavy teams who want little ceremony. We kept Airflow after measuring.

#### 2. What are assets in Dagster, and how do they differ from tasks?

- An **asset** is an object in storage (a table, a file, a model); its **asset definition** is code that names it, lists what it is made from (`deps`) and makes it. Dagster derives the steps and their order from those arrows. A **materialization** is making it, recorded with **metadata** (rows, revenue).
- **Partitions** cut an asset into slices (our days, 3,285 from 2018); each day is made, failed or missing, and a **backfill** makes a range of them. **Asset checks** are tests on the asset; a **blocking** one stops what is downstream.
- Against tasks: a task is "a step that ran"; an asset is "a thing that exists, made from these". You get lineage, the state of each day and tests on data for free; you pay with more process overhead in Dagster's default setup (3.45 s per step for us). dagster-dbt made 26 assets and 19 checks from our dbt manifest with three lines of code.

#### 3. How do you manage more than a thousand DAGs?

- **Generate** them: one **DAG factory** reading configuration (YAML, a table), so that most DAGs are the same reviewed code. Measured: 1,000 DAG files read in 2.09 s, one factory in 1.28 s.
- **Keep parsing cheap:** no heavy imports or database calls at the top of DAG files (22 ms against 477 ms per file, re-read every 30 s); watch the dag-processor's parse times.
- **Split by team:** folders or **DAG bundles** per team, owners and tags, access per team; in Dagster, a **code location** per team, so one team's broken code does not take down the others.
- **Share resources fairly:** **pools** for shared sources, limits on runs, retries with jitter, more than one scheduler for availability, an executor that scales (Celery or Kubernetes).
- **Know who reads what:** declare **assets** (Airflow) or use an asset-centric tool, plus dbt's lineage; alerts that route to the owning team.

#### 4. What is the difference between task-centric and asset-centric orchestration?

- **Task-centric** (Airflow, Prefect): you describe steps and their order, like a recipe. The scheduler knows what ran; what was produced is up to you to declare.
- **Asset-centric** (Dagster): you describe the things that should exist and what each is made from, like a menu with ingredients. The scheduler knows what exists, how fresh it is, and what depends on it.
- Each answers one question for free: "did the run succeed?" against "is this table up to date, and what is it made from?". Both tools now borrow from each other (Airflow's assets and asset partitions, Dagster's ops and jobs).

#### 5. Your team wants to replace its scheduler with a newer one. How do you run a fair trial?

- **Same work, same code, same data, side by side:** we called the same `nightly_steps` from both tools, each with its own data folder of the same days, on one server.
- **Measure what the company needs**, as medians: start-up, memory at rest and at the peak (PSS, not RSS), seconds per run and per arrow, a backfill, the delay of an alert, the failure cases (retry, refusal, missing data, a failed test).
- **Read the current docs** of the versions you run, and say which numbers are defaults and which are tuned (66.8 s default, 40.6 s tuned).
- **Count the hidden costs:** deployment (three services for Dagster), migration of retries, alerts, deadlines, CI and runbooks, and the team's knowledge.
- **Decide and write it down,** including "keep what we have", with what would reopen the question; do not move the product on a trial that the numbers do not support.

---

<!-- nav:start -->
**Previous:** [176 · Define a number once: the semantic layer](176-define-a-number-once-the-semantic-layer.md) · **Next:** [178 · Review: orchestration](178-review-orchestration.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 34 iterations)
<!-- nav:end -->
