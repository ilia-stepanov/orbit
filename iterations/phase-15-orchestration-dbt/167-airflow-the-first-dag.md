# 167 · Airflow: the first DAG

`DE` · `Evolve` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** hand Orbit's nightly job to Airflow, the scheduler most companies use. Write the six steps of `pipelines/nightly.sh` as one DAG file of six tasks that call the existing code, set Airflow up with one settings file and its own PostgreSQL database, and run the DAG twice over: once in one process with `airflow dags test`, then for real, started by Airflow's scheduler. Then open it up: see the four programs and the 32 worker processes running, follow one task from "scheduled" to "success" in the metadata database, measure what Airflow costs against the old script (6.2 s against 1.2 s a night) and where those seconds go, and measure why a DAG file must do almost nothing when it is read. Write the decision down, and switch the old cron line off.

**You will learn:** what Airflow is and where it comes from; what a DAG file, an operator, a task, a DAG run and a task instance are, and why a DAG file describes work instead of doing it; the parts of Airflow 3 (dag-processor, scheduler, executor, workers, api-server, triggerer, metadata database), what each one does and how they talk to each other, shown on our own runs; the life of a task instance, with its real timestamps; what an executor is, which executors Airflow has (Local, Celery, Kubernetes, Edge, several at once) and how to choose; why Orbit keeps Airflow's memory in PostgreSQL and not in SQLite, measured both ways; why top-level code in a DAG file must stay small, measured (22 ms against 477 ms, 2,880 times a day); what moved from `nightly.sh` into Airflow and what stayed; and how machine learning teams use Airflow or Kubeflow for their pipelines.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **uv:** the tool that installs Python and the libraries the project needs; `uv run ...` runs a command with them ('Setup and first LLM call'). The lead already ran `uv add apache-airflow dbt-core dbt-postgres`, so Airflow 3.4.1 is installed.
- **The nightly job:** [`pipelines/nightly.sh`](../../pipelines/nightly.sh), the shell script of 'Run it every night: cron'. For one day of data it runs six steps in one fixed line: `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there? exit code 3 if not), `orders` (load the file into the lake, our folder of data files), `rides` (load a new month of taxi rides, if one came), `check` (the data test over the orders in the lake) and `report` (the day's orders and revenue). An **exit code** is the number a program gives back when it ends: 0 = it worked. A crontab line (`0 5,7,9 * * *`, a line that tells **cron**, the program that starts commands at fixed times, when to run the script) starts it every night.
- **DAG, task, dependency:** a **task** is one step of work; "B needs A" is a **dependency**, drawn as an arrow A → B; tasks with arrows and no loop form a **DAG** (directed acyclic graph). 'A scheduler from scratch' wrote the nightly job as a DAG, `NIGHTLY`, and a small scheduler that runs it: a failed task holds back only the tasks below it, which get the status **upstream_failed**.
- **PostgreSQL:** the database server in the container `orbit-postgres` that holds the shop's tables in the database `orbit` ('Meet the data: load the shop into Postgres'). One server can hold several databases.
- **Idempotent:** a job is idempotent when running it twice leaves the same result as running it once ('Idempotency: safe to run twice').

> **From Maya, head of data:** Olu's scheduler proved the point: the report no longer dies because of a broken rides file. But it only runs when someone starts it, and when it ends, it forgets. I want the nightly job to start by itself, every run remembered, and a page where I can see last night and every night before it, instead of asking Olu to read log files. Kenji will want his training jobs on the same scheduler later, so let us set up the one everybody else uses: Airflow.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Start Airflow, run the DAG twice, look inside, switch cron off | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'A scheduler from scratch', whose DAG this page hands to Airflow; two from 'Run it every night: cron', whose script and crontab line Airflow replaces; one from 'Idempotency: safe to run twice' (why a scheduler may run a step again); one from 'A star schema for the shop'; and two from 'Workflow or agent?' and 'See what the agent did: tracing', whose ideas return in a scheduler's DAG and in its record of runs. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 167` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **task** is one step of work; a **DAG** is a set of tasks joined by one-way arrows with no loop; an **exit code** is the number a program gives back when it ends (0 = it worked).

**1.** *(review: 'A scheduler from scratch')* On the night whose file never came, `expect` failed with exit code 3. What did the scheduler of that page do with `orders`, `check`, `report` and `rides`?

- A. It stopped all of them, like `nightly.sh`
- B. It marked `orders`, `check` and `report` as `upstream_failed` (they never started, because a task above them failed) and still ran `rides`, which does not depend on `expect`
- C. It ran all of them anyway, so that the report showed zero orders
- D. It retried `expect` until the file came

**Your answer:**

**2.** *(review: 'A scheduler from scratch')* With pauses of known length, two workers (things that each run one task at a time) cut the night from 1.703 s to 1.102 s. Why would a third worker not help?

- A. Python can never run three threads
- B. The third worker would have to wait for a license
- C. The nightly DAG is never more than two tasks wide: at no moment are three tasks ready at once, so a third worker would always be idle
- D. Three workers would make the night slower than one

**Your answer:**

**3.** *(review: 'A scheduler from scratch')* That page listed what its scheduler cannot do, and what a real **orchestrator** adds. Which list is right?

- A. It cannot find a valid order; it cannot catch cycles; it cannot run two tasks at once
- B. It cannot run Python functions; it cannot run shell commands
- C. It has no clock (someone must call `run()`), no history (the result is gone when the program ends), no retries, alerts or limits, no runs for past days, no waiting for files or other pipelines
- D. Nothing: it does everything Airflow does

**Your answer:**

**4.** *(review: 'A scheduler from scratch')* Kahn's algorithm costs O(V + E). What are V and E, and their values for the nightly DAG?

- A. V is the number of tasks (vertices) and E the number of arrows (edges): 6 tasks and 4 arrows (pickup→expect, expect→orders, orders→check, check→report), so about 10 small steps
- B. V is the speed and E the error rate
- C. V is the number of workers and E the number of failures: 2 and 0
- D. V and E are two constants of Python; their values do not matter

**Your answer:**

**5.** *(review: 'Run it every night: cron')* The crontab line starts `nightly.sh` at 05:00, 07:00 and 09:00 on the server's clock (02:00, 04:00, 06:00 in Sao Paulo). Why three times a night?

- A. Because cron can only start a job three times a day
- B. To load three days at once
- C. Because the first two runs always fail
- D. The first run does the work; the later two find the day's marker `_SUCCESS` and stop at once, unless the first one failed (for example a late file): then they try again. Cheap retries, made of a schedule and a marker

**Your answer:**

**6.** *(review: 'Run it every night: cron')* How did that page say to remove the script's lines from your crontab (the list of your cron jobs) without touching your other lines?

- A. `crontab -r`
- B. `crontab -l | grep -v -x -F -f ~/orbit/pipelines/crontab.txt | crontab -`: list the crontab, keep every line that is not exactly one of the file's lines, and install the result. Never `crontab -r`, which removes the whole crontab without asking
- C. Delete `pipelines/crontab.txt` from the project
- D. Restart the server

**Your answer:**

**7.** *(review: 'Idempotency: safe to run twice')* The orders step can be run twice for the same day without putting that day's orders into the lake twice. What makes it safe?

- A. Each run replaces the folder of its day (`day=YYYY-MM-DD`) as a whole, written first under a temporary name and then renamed (one atomic step), and the day comes from the file's name, never from the clock
- B. It checks the clock and refuses to run twice on the same day
- C. It adds the rows again and a later step removes duplicates
- D. It keeps a lock for 24 hours after each run

**Your answer:**

**8.** *(review: 'A star schema for the shop')* `orbit.star.build` gathers source rows in staging tables (`stg_orders`, `stg_customers`) created `TEMPORARY ... ON COMMIT DROP`. What does that give?

- A. The staging tables are kept forever, for inspection
- B. They are written to disk twice, for safety
- C. Only the build's own connection sees them, and they disappear at the commit, so the schema `star` holds only the finished model
- D. Other users can read them while the build runs

**Your answer:**

**9.** *(review: 'Workflow or agent?')* When does that page advise a **workflow** (steps fixed in code) over an **agent** (a model that chooses its own steps)?

- A. When the steps are known: if you can write the steps down, a workflow handles them with one or two model calls, and its steps can be tested and read in the code
- B. Never: agents are always better
- C. Only when there is no model at all
- D. When the questions are open and nobody knows the steps in advance

**Your answer:**

**10.** *(review: 'See what the agent did: tracing')* What are a **trace** and a **span** in the tracer of that page?

- A. A trace is a picture of the model's weights; a span is the width of the picture
- B. A trace is the list of tools; a span is the time limit of one tool
- C. A trace is one log line; a span is a group of log files
- D. A trace is the record of one whole run of the agent; a span is one timed step inside it (the whole run, one request to the model, one tool call), with what went in, what came out and how long it took

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What Airflow is, a DAG file and its operators, the parts of Airflow and how one task travels through them, executors, the metadata database and the choice of PostgreSQL, why a DAG file must be light, what moved from `nightly.sh` into Airflow, what Airflow costs, and Airflow for machine learning. Every new word is explained the first time it appears. Every number comes from runs on this server with Airflow 3.4.1; the commands are in the practice and in [docs/decisions/0007-airflow-schedules-the-nightly-job.md](../../docs/decisions/0007-airflow-schedules-the-nightly-job.md).

### 1. From our scheduler to Airflow

'A scheduler from scratch' ended with a list of what its scheduler lacked: a clock, a memory of past runs, retries, runs for past days, waiting for files. A tool that has all of that is an **orchestrator**. **Airflow** is the most widely used one: free, open source, written in Python. Its history page: "Airflow was started in October 2014 by Maxime Beauchemin at Airbnb"; it joined the Apache Software Foundation in 2016 and became one of its top-level projects in January 2019. (Beauchemin also wrote the essay of this phase, *Functional Data Engineering*.)

Airflow's idea is ours: write a pipeline as a DAG of tasks, and let a program start each task when the tasks it needs have succeeded. What Airflow adds is everything around that loop: a clock that starts runs on a schedule, a database that remembers every run, a web page, and parts that can be spread over many machines. Airflow 3 (the version installed here is 3.4.1) writes "Dag" in its own documentation; we keep "DAG", as on the earlier pages.

Think of a restaurant. The recipe book is the DAG files; the head chef reads the orders and decides which dish starts now (the **scheduler**); the cooks do the work (the **workers**); and the order board on the wall records every dish, who cooked it and when it was served (the **metadata database**). Each part is described below.

### 2. A DAG file: a description, not a program

A **DAG file** is a Python file that **describes** one DAG: its tasks, its arrows and its schedule. Ours is [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py). Shortened:

```python
with DAG(
    dag_id="nightly",
    schedule="0 2 * * *",  # 02:00 every day, a cron line as in crontab
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"),  # on the shop's clock
    catchup=False,  # no runs for the past nights ('Run for a date: backfill and catchup')
    max_active_runs=1,  # one run at a time: the job of nightly.sh's run lock
    params={"day": Param("", type="string")},  # a day handed to a run started by hand
) as dag:
    pickup = PythonOperator(
        task_id="pickup", python_callable=run_step, op_kwargs={"step": "pickup"}
    )
    ...  # expect, orders, rides, check, report the same way
    pickup >> expect >> orders >> check >> report  # the arrows; rides has none
```

The words:

- An **operator** is a kind of task, a template with settings. `PythonOperator` calls a Python function; `BashOperator` runs a shell command; `EmptyOperator` does nothing (the tests of 'A scheduler from scratch' used it to give Airflow the arrows). One operator with its settings is one **task**, named by its `task_id`.
- `>>` is Airflow's arrow: `pickup >> expect` means "expect needs pickup".
- `with DAG(...) as dag:` is a `with` block: every operator created inside it belongs to that DAG.
- `run_step()` is the function each task calls. It picks the day of the run and calls [`nightly_steps.run_step()`](../../src/orbit/pipelines/nightly_steps.py), which starts **the same modules with the same arguments as `nightly.sh`**. Nothing of `orbit.pipelines` was rewritten. A test checks the commands against the script's lines, and the report of 3 August was the same under both: 314 orders, 347 items, R$ 49,517.58, the numbers of 'A scheduler from scratch'.

Two more words for what happens when it runs. A **DAG run** is one run of the whole DAG, for example "the night of 3 August". A **task instance** is one task in one DAG run: `report` in the run of 3 August. The DAG file is written once; it gives a new DAG run every night, and six task instances in each.

The most important rule of this file: **Airflow reads it, it does not "run" it.** Reading it builds the description. The work happens later, when a task runs `run_step()`, in another process. Part 6 shows why that difference matters.

**The day of a run.** `nightly.sh` works on "yesterday on the shop's clock" unless given a day. The DAG keeps that rule: a day given to the run (`-c '{"day": "2018-08-03"}'`, a **parameter**) wins; otherwise it takes the day before the run's `run_after` (the moment the run was due: 02:00 for a run on the schedule, the moment of the click for a run started by hand), read in America/Sao_Paulo. A test checks it against `nightly.sh`'s own `date` command for 15 moments. Airflow has its own, better idea of a run's date, the **logical date**; 'Run for a date: backfill and catchup' replaces our rule with it.

### 3. The parts of Airflow, and one task's journey

Airflow 3 is several programs that share one database. Airflow's overview page names them; we started each one ourselves with [`pipelines/airflow.sh`](../../pipelines/airflow.sh) and saw them with `ps` (the command that lists running programs):

```
                 pipelines/dags/nightly.py
                           │ reads every 30 s
                           ▼
                   ┌───────────────┐   stores the DAG    ┌────────────────────────┐
                   │ dag-processor │ ──────────────────► │   metadata database    │
                   └───────────────┘                     │ (PostgreSQL: airflow)  │
                                                         │ dag, dag_run,          │
   ┌──────────────────────────────┐   reads and writes   │ task_instance, job ... │
   │ scheduler                    │ ◄──────────────────► └────────────────────────┘
   │   executor (LocalExecutor)   │                                  ▲
   │     ├─ worker process        │  task: "I started", "I ended"    │
   │     ├─ worker process  ────────────────────────► ┌────────────┐ │
   │     └─ ... (32)              │  (Execution API)  │ api-server │─┘
   └──────────────────────────────┘                   │ web page,  │ ◄── you, in a browser
                                                      │ REST API   │
   ┌───────────┐                                      └────────────┘
   │ triggerer │ (waits for events for "deferred" tasks; idle for now)
   └───────────┘
```

- **dag-processor.** Reads the DAG files of `pipelines/dags/`, builds each DAG, and stores it in the metadata database as JSON (a text format for data; ours is 9,361 characters). In Airflow 3 it is a separate program, and the upgrade guide says it "must now be started independently, even for local or development setups". Its log showed it reading `nightly.py` every 30 s: 14 reads in 6.6 minutes.
- **scheduler.** The head chef. In a loop it creates DAG runs when their time has come, and moves task instances along: a task whose parents have all succeeded becomes **scheduled**, and is handed to the executor (**queued**). It never runs a task itself.
- **executor.** How a task is run. Airflow's documentation: the executor "is a configuration property of the scheduler, not a separate component and runs within the scheduler process". Ours is the **LocalExecutor**: it runs each task as a process on this computer. `ps` showed it started 32 **worker** processes next to the scheduler (`airflow worker -- LocalExecutor: <idle>`), one per slot of `[core] parallelism`, whose default is 32.
- **worker.** The process that runs one task instance: it reads the DAG file again (34 ms, its log says), finds its task, and calls the operator. With the LocalExecutor a worker is a process of the scheduler; with other executors it lives on another machine (part 4).
- **api-server.** The web page (the **UI**, user interface) and the **REST API** (addresses that programs call over HTTP to list runs, start one, read a log). It also serves the **Execution API**, through which running tasks report "I started", "I succeeded", "I failed". In Airflow 2 this program was called the webserver; Airflow 3 renamed and rebuilt it.
- **triggerer.** Waits for events (a file that appears, a time that comes) on behalf of **deferred** tasks: tasks that hand their waiting over instead of holding a worker. None of our tasks does that yet ('Passing data and waiting for events'). The overview page calls it optional; we start it so that the set is complete.
- **metadata database.** Airflow's memory: every DAG, DAG run, task instance, state and time, the heartbeats of the programs, an audit log of commands. Ours has 60 tables (part 5).

**A big change in Airflow 3: tasks do not touch the database.** The upgrade guide: "Task code can no longer directly import and use Airflow database sessions or models"; everything goes through "a dedicated Task Execution API". In Airflow 2 every task opened its own connection to the metadata database. Now only Airflow's own programs do, and a task talks to the api-server: fewer connections, and a task's code cannot reach Airflow's records directly.

**One task's journey, with the real times.** From the table `task_instance`, the run of 5 August (times of day in UTC, to the millisecond):

| Task | scheduled | queued | started | ended | state |
|---|---|---|---|---|---|
| `pickup` | 11:51:26.716 | 26.753 | 26.949 | 27.187 | success |
| `rides` | 11:51:26.716 | 26.753 | 26.949 | 27.113 | success |
| `expect` | 11:51:27.888 | 27.929 | 28.131 | 28.337 | success |
| `orders` | 11:51:29.484 | 29.520 | 29.712 | 30.324 | success |

Read the first line out loud: the scheduler saw that `pickup` needs nothing and marked it **scheduled**; 37 ms later the executor had it (**queued**); 196 ms after that a worker had started it (**running**); it ended **success** 0.24 s later. `pickup` and `rides` started in the same millisecond, side by side, as the layers of 'A scheduler from scratch' said they could. Then look at the gap: `pickup` ended at 27.187, but `expect` was scheduled only at 27.888. Part 8 comes back to those 0.7 s.

When a task fails, the same table says so. On the night Airflow started by itself (part 8), `expect` found no file and failed with exit code 3; `orders`, `check` and `report` were marked **upstream_failed** without ever starting, and `rides` ran: exactly the rule of 'A scheduler from scratch', which Airflow calls the trigger rule `all_success` (start a task when all its parents succeeded).

### 4. Executors: who runs the tasks

The **executor** decides **how and where** a task instance runs. The scheduler is the same in every case. Airflow 3.4.1 comes with three executors in its core list and more in **providers** (add-on packages of Airflow):

| Executor | Where a task runs | What it needs | Its documentation's verdict |
|---|---|---|---|
| **LocalExecutor** (ours, the default) | a process on the scheduler's computer, at most `parallelism` at once | nothing more | "Very easy to use, fast, very low latency, and few requirements for setup", but "Limited in capabilities and shares resources with the Airflow scheduler" |
| **CeleryExecutor** (also Edge, Batch: "queued") | on worker machines that take tasks from a shared queue | a message broker (Redis or RabbitMQ: a program that holds the queue) and the workers | workers are separate from the scheduler; "Shared workers have the noisy neighbor problem", tasks competing for the same machine |
| **KubernetesExecutor** (also ECS: "containerized") | in a new container (a pod, on Kubernetes, the system that runs containers on many machines) per task | a Kubernetes cluster | "Each Airflow task is isolated to one container so no noisy neighbor problem", but "There is latency on startup since the container or pod needs to deploy" |

An everyday picture: the LocalExecutor is a chef who cooks everything in his own kitchen; Celery is a team of cooks in other kitchens who take tickets from one rail; Kubernetes builds a fresh little kitchen for every dish and pulls it down afterwards.

Three more facts:

- **The SequentialExecutor is gone.** Airflow 2 had one that ran a single task at a time, for SQLite. The upgrade guide lists it as removed in Airflow 3: "Replaced by LocalExecutor, which can be used with SQLite for local development use cases."
- **Several executors at once.** "Starting with version 2.10.0, Airflow can now operate with a multi-executor configuration": `executor = LocalExecutor,KubernetesExecutor`, and each task may say which one it wants (light tasks locally, a training job in its own pod). The old fixed mixtures (LocalKubernetesExecutor, CeleryKubernetesExecutor) are "no longer supported starting from Airflow 3.0.0".
- **How to choose:** start with the LocalExecutor while one machine can do the work; move to Celery when you need more machines that are always on; to Kubernetes when tasks need different environments or must be isolated, and a few seconds of start-up per task do not matter. Orbit has one server and a nightly job of six short tasks: LocalExecutor.

### 5. The metadata database: what Airflow remembers

`airflow db migrate` (run by `pipelines/airflow.sh init`) created **60 tables**. The ones you will read most:

| Table | One row per | What we saw in it |
|---|---|---|
| `dag` | DAG | `nightly`, `is_paused`, `next_dagrun` = 2026-12-30 05:00 UTC (02:00 in Sao Paulo) |
| `dag_run` | run of a DAG | run id, state, `queued_at`, `start_date`, `end_date`, `conf` (the parameters: `{"day": "2018-08-05"}`) |
| `task_instance` | task of a run (and try) | the four times of the table above, state, `try_number`, `pid` (the worker's process id) |
| `job` | start of a program | one `running` row each for the scheduler, dag-processor and triggerer, with their heartbeats |
| `serialized_dag` | DAG | the JSON the dag-processor stored |
| `log` | command or event | `cli_dag_trigger`, `cli_dag_test`, ... an audit of who did what |

After 20 runs and 120 task instances the database took 11 MB.

**Where should this database live?** Airflow 3.4.1 supports PostgreSQL (versions 14 to 18), MySQL (8.0, 8.4) and SQLite (3.15.0 or newer). **SQLite** keeps a database in one file and needs no server; Airflow's own default is the LocalExecutor on SQLite. But its database guide says SQLite is for development and "should NEVER be used for production", and SQLite lets only one writer at a time change the file.

We ran the same DAG on both, seven runs each, one run at a time:

| Metadata database | A run, start to end (median of 7) |
|---|---|
| PostgreSQL 19, in the container `orbit-postgres` | 6.23 s |
| SQLite, a file in `AIRFLOW_HOME` | 5.18 s |

SQLite was not slower here, and we still chose PostgreSQL: the nightly job is the product, not a toy; the coming pages run many days and tasks at once ('Run for a date: backfill and catchup', 'Retries, alerts and limits'), written by four programs at the same moment; and PostgreSQL is already running. Orbit's Airflow uses a database of its own, `airflow`, in the same container as the shop's database `orbit`, never inside it. One risk is written down in the decision: Airflow's documentation lists PostgreSQL up to 18, and our container runs 19. All 60 tables were created without a warning, and every run on this page was recorded without a database error.

### 6. Why a DAG file must be light

The dag-processor reads every DAG file every `min_file_process_interval` seconds, 30 by default ("Updates to DAGs are reflected after this interval. Keeping this number low will increase CPU usage", says its description), and every worker reads the file again when its task starts. Everything at the **top level** of the file (outside the functions the tasks call) runs at every read. Airflow's best-practice page: "You should avoid writing the top level code which is not necessary to create Operators and build Dag relations between them", and "Specifically you should not run any database access, heavy computations and networking operations."

How many reads a day? **reads per day = seconds in a day ÷ interval**. Read it out loud as "the seconds of a day divided by the seconds between two reads": 86,400 ÷ 30 = **2,880** reads a day, before counting the workers.

We measured the read with `airflow dags report` (Airflow reads the folder once and prints how long each file took), five times each, in three versions of `nightly.py`:

| What is at the top of the file | One read (median of 5) | × 2,880 reads a day |
|---|---|---|
| ours: Airflow's classes and our small module of steps (standard library only) | 22.0 ms | 63 s |
| ours + `import duckdb, pandas, pyarrow.parquet` (the libraries the steps use) | 476.7 ms | 1,373 s, about 23 minutes of processor time |
| ours + a query to the shop's database (`SELECT count(*) FROM orders`) | 61.3 ms | 177 s, and 2,880 connections to the database |

The worked example for the second line: 2,880 × 0.4767 s = 1,373 s, almost 22 times as much as ours, for a file whose description did not change at all. And the database version fails to load whenever the database is down, which would make the DAG vanish from Airflow. The fix is the one our file uses: **only operators and arrows at the top; every import of a heavy library, every query and every call to another service inside the function the task runs**, where it costs once per run. Our `nightly_steps` module imports only Python's standard library at the top, and the tasks start the heavy modules (pyarrow, DuckDB) as separate programs. A test checks that reading the DAG file imports none of pandas, pyarrow, DuckDB or polars.

### 7. What moved from `nightly.sh` into Airflow

| `nightly.sh` did it with | Airflow does it with |
|---|---|
| a crontab line, `0 5,7,9 * * *` (server time) | `schedule="0 2 * * *"` with the shop's time zone in `start_date` |
| one fixed line of six steps; the first failure stops everything | six tasks and four arrows; a failure holds back only the tasks below it |
| the run lock (`flock`, exit code 75) | `max_active_runs=1`: a second run waits in the state `queued` |
| `data/logs/nightly.log`, one line per run | the tables `dag_run` and `task_instance`, the web page, one log file per task instance |
| "already done?" by the marker; extra runs at 04:00 and 06:00 as retries | Airflow never starts the same scheduled night twice; retries come with 'Retries, alerts and limits' |
| the marker `_SUCCESS` after the last step | **kept**, for other jobs to read; written by the `report` task, so a broken month of rides no longer holds it back |

What stays: `nightly.sh` and `crontab.txt` remain in the repo, unchanged, as the fallback that can still be run by hand. What must not stay is the crontab line: if cron and Airflow both start the night, the job runs twice. The practice shows how to check for it and remove it.

### 8. What Airflow costs, measured

Seven runs, each started when the one before had ended, on the same days (from `uv run python -m orbit.pipelines.airflow_setup runs`), against `nightly.sh DAY --force` seven times:

| | Median |
|---|---|
| A run of the DAG, start to end | **6.23 s** (5.02 to 6.53) |
| of it, the six tasks' own time added up | 1.88 s |
| from the end of a task to the start of the next one | 0.95 s |
| from "queued" to "started" (the run waited for the scheduler) | 0.51 s |
| `nightly.sh`, start to end (with `uv run python`, as cron runs it) | **1.2 s** |
| `pipelines/airflow.sh start` until the web page answers | 6.7 s (6.6 to 7.2, 6 starts) |
| memory of the four programs, all day | 220 + 317 + 175 + 222 MB, about 0.93 GB |

Where do the 6.2 s go? The longest chain has four arrows (pickup → expect → orders → check → report), and each arrow costs about a second: the scheduler works in a loop, and must notice that a task has ended before it schedules the next one. Its setting `scheduler_idle_sleep_time` (1 s) makes it sleep after a loop that found nothing to do. Four gaps of 0.95 s are 3.8 s; the tasks of the chain about 1.7 s; the rest is the start and the end of the run. Airflow makes our night five times slower, and it does not matter: the night has hours, not seconds. What we buy is the list of part 1, plus a failure that stays small.

One more thing the table hides: the first run after `start` took about 10 s, twice, because its first two tasks took about 5 s each instead of 0.2 s; every later task was quick again.

Three things we saw that the theory predicts:

- **A paused DAG.** New DAGs start **paused** (`dags_are_paused_at_creation`), and Airflow's own help says: "If DAG is paused then dagrun state will remain queued, and the task won't run." Our five runs started by hand waited in `queued` until `dags unpause nightly`, then ran one after the other (`max_active_runs=1`).
- **The night Airflow started by itself.** Right after the unpause, the scheduler created a run of its own, `scheduled__2026-12-29T05:00:00+00:00`: the 02:00 of that morning had already passed. It worked on "yesterday", 28 December 2026, found no file for that day, and failed at `expect` with exit code 3; the three tasks below it were `upstream_failed`. That is what cron would have done with the real date. Why Airflow starts the most recent night and not the earlier ones is the subject of 'Run for a date: backfill and catchup'.
- **A broken file of rides.** With a month of rides with the wrong header, `rides` failed and the five other tasks succeeded: the report of 8 August was written (315 orders, 360 items, R$ 51,360.50) and its marker too. Airflow marked the whole run `failed`, because one of its tasks failed: the web page shows a red run, and the report is there.

### 9. Airflow for machine learning, and Kubeflow

A training pipeline is a DAG too: build the features, train, evaluate, register the model if it is better. Many teams run it on the same Airflow as their data pipelines, which is Kenji's plan and the subject of 'Scheduling the pipelines'. The alternative made for machine learning is **Kubeflow Pipelines**: "a platform for building and deploying portable and scalable machine learning (ML) workflows using containers on Kubernetes-based systems", where a pipeline is a DAG of components and every component runs as one container. It shines when each step needs its own environment or graphics card and the company already runs Kubernetes; Airflow shines when the training must start after the data pipelines that feed it, on the scheduler the data team already runs. Airflow can start containers too (the KubernetesExecutor, or one operator per pod), so the choice is about the team and the platform more than about features.

### Key terms

| Term | Meaning |
|---|---|
| **Airflow** | An open-source orchestrator in Python, started at Airbnb in 2014: pipelines are DAGs of tasks, started on a schedule, with every run remembered |
| **DAG file** | A Python file that describes one DAG (tasks, arrows, schedule); Airflow reads it again and again, the work happens later in the tasks |
| **Operator** | A kind of task with its settings: PythonOperator calls a function, BashOperator runs a shell command; one operator in a DAG is one task |
| **DAG run** | One run of a whole DAG, for example the night of 3 August |
| **Task instance** | One task in one DAG run, with its state (scheduled, queued, running, success, failed, upstream_failed) and its times |
| **dag-processor** | The Airflow program that reads the DAG files (every 30 s by default) and stores the DAGs in the metadata database |
| **Scheduler** | The Airflow program that creates DAG runs on time and decides which task instances may run now, then hands them to the executor |
| **Executor** | The part of the scheduler that decides how and where a task runs: LocalExecutor (processes on this machine), CeleryExecutor (workers that take tasks from a queue), KubernetesExecutor (a pod per task) |
| **Worker** | The process (or machine) that runs a task instance; with the LocalExecutor, a child process of the scheduler |
| **api-server** | The Airflow 3 program that serves the web page, the REST API, and the Execution API through which tasks report their state |
| **Triggerer** | The Airflow program that waits for events on behalf of deferred tasks |
| **Metadata database** | Airflow's own database: DAGs, runs, task instances, states, times, heartbeats; ours is the PostgreSQL database `airflow` |
| **Top-level code** | Code of a DAG file outside the functions its tasks call; it runs at every read of the file, so it must be cheap |
| **AIRFLOW_HOME** | Airflow's folder: its settings file `airflow.cfg` and the logs of every task; ours is `data/airflow` |

### Common mistakes

- Doing work at the top of a DAG file: a query, a download, a heavy import. It runs 2,880 times a day and at every task start; 477 ms instead of 22 ms for a file that did not change.
- Thinking the executor is a separate program to start. It runs inside the scheduler; with the LocalExecutor so do the workers.
- Leaving the old crontab line in place after unpausing the DAG: the night runs twice, from two schedulers.
- Putting Airflow's tables into the business database (`orbit`): a separate database keeps them apart, and lets each be dropped, backed up or moved on its own.
- Expecting a run started by hand to run while the DAG is paused. It waits in `queued` until `dags unpause`.
- Reading a run's duration as the tasks' duration: here 1.88 s of work took 6.23 s, because each arrow costs about a second of scheduling.
- Taking SQLite into production because "it worked": it did, with one run at a time. The documentation's warning is about many writers at once.
- Opening the web page to the network with the simple login. Airflow's own warning in our log: the simple login keeps passwords in plain text; use a real login (FAB, Keycloak) for anything beyond one person on one computer.

### Read more

- Airflow documentation, [*Architecture Overview*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/overview.html): the required and optional parts, and how they talk to each other. All Airflow pages linked here are for version 3.4.1, the one installed.
- Airflow documentation, [*Executor*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/executor/index.html): local, queued and containerized executors, and several executors at once.
- Airflow documentation, [*Best Practices*](https://airflow.apache.org/docs/apache-airflow/stable/best-practices.html): top-level code, and how to test that a DAG file loads.
- Airflow documentation, [*Set up a Database Backend*](https://airflow.apache.org/docs/apache-airflow/stable/howto/set-up-database.html): supported databases, and why not SQLite in production.
- Airflow documentation, [*Upgrading to Airflow 3*](https://airflow.apache.org/docs/apache-airflow/stable/installation/upgrading_to_airflow3.html): the api-server, the separate dag-processor, the Task Execution API, the removed SequentialExecutor.
- Kubeflow documentation, [*Overview* of Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/).
- Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018, an essay on Medium), the essay of this phase, by the author of Airflow: tasks that can always be run again, which is what a scheduler that reruns them needs.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Airflow's tables go into a new database `airflow` in the PostgreSQL container; the shop's database `orbit` is not touched. The nights of this practice use a practice folder, `/tmp/orbit-167`, so your `data/` folder keeps its lake.

What is new in the project (read the tops of the files; each one explains itself):

- [`pipelines/airflow.sh`](../../pipelines/airflow.sh): the one settings file of Orbit's Airflow. It sets `AIRFLOW_HOME=data/airflow` (Airflow's folder; git ignores `data/`), the DAG folder `pipelines/dags/`, no example DAGs, the LocalExecutor, the web page on this computer only (port 8080), and the address of the database `airflow`, built from your `.env` without printing the password. `init`, `start`, `status` and `stop`; any other word is an `airflow` command with these settings.
- [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py): the DAG file. [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py): what each task calls, the same commands as `nightly.sh`. [`src/orbit/pipelines/airflow_setup.py`](../../src/orbit/pipelines/airflow_setup.py): creates the database `airflow`, and prints the last runs from the metadata database.

### 1. Start Airflow (3 min)

First, the practice folder: play the partner and upload eight days of orders into its landing folder (`landing upload`, from 'Run it every night: cron'). `ORBIT_DATA` tells the nightly steps which folder to use, and `ORBIT_TODAY` makes "today" 11 August 2018 for them, so that "yesterday" is a day with a file. Both are **environment variables** (named values that a program inherits from the terminal that starts it): Airflow's programs pass them on to the tasks.

```bash
export ORBIT_DATA=/tmp/orbit-167 ORBIT_TODAY=2018-08-11
for day in 03 04 05 06 07 08 09 10; do
    uv run python -m orbit.pipelines.landing upload 2018-08-$day --landing $ORBIT_DATA/landing/orders
done
```

Then create Airflow's database and tables, and start its four programs:

```bash
pipelines/airflow.sh init     # the database `airflow` (once) and Airflow's 60 tables
pipelines/airflow.sh start    # api-server, scheduler, dag-processor, triggerer
pipelines/airflow.sh status
```

What `start` printed on our server (our port was 8281; yours is 8080):

```
api-server: started (pid 3717602, output in .../airflow/run/api-server.log)
scheduler: started (pid 3717603, output in .../airflow/run/scheduler.log)
dag-processor: started (pid 3717604, output in .../airflow/run/dag-processor.log)
triggerer: started (pid 3717605, output in .../airflow/run/triggerer.log)
api-server answers after 7.2 s: http://127.0.0.1:8281
```

and `status` ends with the api-server's health page, the heartbeat of each program as the metadata database records it: `"metadatabase":{"status":"healthy"},"scheduler":{"status":"healthy",...`. Open <http://127.0.0.1:8080> in a browser on the server (or through an SSH tunnel, `ssh -L 8080:127.0.0.1:8080 you@server`). Airflow's simple login: the user `admin`, and the password it generated into `data/airflow/simple_auth_manager_passwords.json.generated`.

### 2. One run, in one process (2 min)

`airflow dags test` reads the DAG file and runs one DAG run right here, task after task, without the scheduler. It is the quickest way to try a DAG:

```bash
pipelines/airflow.sh dags list          # Airflow found the file: nightly, is_paused True
pipelines/airflow.sh dags test nightly -c '{"day": "2018-08-03"}'
```

If `dags list` says `No data found`, wait a few seconds: it lists what the dag-processor has stored, and the dag-processor has not read the file yet. `-c` hands the run its parameters as JSON (a text format for data): here the day. The end of what it printed on our server, shortened:

```
nightly: step report, day 2018-08-03, data /tmp/.../orbit_data_167
$ /home/ztadmin/orbit/.venv/bin/python -m orbit.pipelines.reports sql 'SELECT day, ...' --lake ...
day         orders  items    revenue
----------  ------  -----  ---------
2018-08-03     314    347  49,517.58
day 2018-08-03 done: marker .../lake/orders/day=2018-08-03/_SUCCESS
DagRun Finished: dag_id=nightly, ... run_duration=6.992728, state=success, run_type=manual
```

The same numbers as 'A scheduler from scratch' and as `nightly.sh`. Two lines may surprise you: the modules write their own log lines to stderr (the stream for messages), and Airflow labels every stderr line `error`, even an `INFO` line; and the very end may show a `MissingGreenlet` traceback from closing a database connection, after `state=success`: the exit code is still 0. Over five runs the command took 11.20 s and the run inside it 6.74 s (medians).

### 3. Runs by the scheduler, and what the database remembers (2 min)

Now let the real scheduler run the DAG. Start three runs by hand, then unpause the DAG:

```bash
for day in 04 05 06; do pipelines/airflow.sh dags trigger nightly -c "{\"day\": \"2018-08-$day\"}"; done
pipelines/airflow.sh dags unpause nightly
```

Watch them on the web page (the DAG `nightly`, the grid of runs). The three runs wait in `queued` while the DAG is paused, then run one after the other. Right after the unpause the scheduler also starts the night of this morning's 02:00 by itself; with `ORBIT_TODAY=2018-08-11` it works on 10 August and succeeds. (On our server, without `ORBIT_TODAY`, that run took the real "yesterday", found no file, and failed at `expect` with exit code 3: theory part 8.) Then read the metadata database:

```bash
uv run python -m orbit.pipelines.airflow_setup runs --last 7
```

`runs` reads the tables `dag_run` and `task_instance`. Our seven runs, each started when the one before had ended:

```
run_id                                     state    day          run s  queued s  1st task s  gap s  tasks s
manual__2026-12-29T11:54:35.685662+00:00   success  2018-08-07    6.35      1.07        0.09   0.97     1.90
manual__2026-12-29T11:54:23.866136+00:00   success  2018-08-06    5.02      0.79        0.10   0.80     1.81
...
medians over 7 successful runs:
  a run, start to end: 6.23 s
  from queued to started (the run waited for the scheduler): 0.51 s
  from the run's start to its first task's start: 0.08 s
  from a task's end to the start of the next task: 0.95 s
  the tasks' own time, added up: 1.88 s
```

The same rows straight from the database, with `psql` (PostgreSQL's terminal program) inside the container:

```bash
docker exec orbit-postgres psql -U orbit -d airflow -c "
  SELECT task_id, state, try_number, round(duration::numeric, 2) AS seconds,
         scheduled_dttm::time(3), queued_dttm::time(3), start_date::time(3), end_date::time(3)
  FROM task_instance WHERE run_id = (SELECT max(run_id) FROM dag_run WHERE run_type = 'manual')
  ORDER BY start_date"
```

You see the journey of theory part 3: scheduled, queued, started, ended, for every task of the run.

### 4. Look inside: the programs, a task's log, a light DAG file (2 min)

```bash
ps -eo pid,pgid,args | grep -E "airflow (api|sched|dag-p|trigg|worker|serve)" | grep -v grep | cut -c1-110
ls data/airflow/logs/dag_id=nightly/
pipelines/airflow.sh dags report
```

`ps` lists the programs with their **process group** (`pgid`: a program and the processes it starts; `stop` sends one signal to each group). Ours showed the api-server, the scheduler with `airflow serve-logs` and 32 lines `airflow worker -- LocalExecutor: <idle>` (the executor's workers, inside the scheduler's group), the dag-processor and the triggerer. Under `data/airflow/logs/dag_id=nightly/` there is one folder per run, one per task inside it, and one file per try: `attempt=1.log`, in JSON lines. Open one of `expect`: you find our command (`$ ... landing expect 2018-08-05 ...`), the module's lines, and Airflow's own lines such as `"Worker startup parse complete" ... "dag_file_parse_ms":34`, the worker reading the DAG file again.

`dags report` reads the DAG folder once and prints how long each file took: `nightly.py | 0:00:00.020627 | 1 | 6 | nightly` on ours (one DAG, six tasks, 21 ms). To see theory part 6 yourself, add the line `import duckdb, pandas, pyarrow.parquet` under the imports of `pipelines/dags/nightly.py`, run `pipelines/airflow.sh dags report` again (ours: 477 ms), and remove the line.

### 5. The tests, stop, and switch cron off (1 min)

```bash
uv run pytest tests/test_airflow_nightly_dag.py
```

[`tests/test_airflow_nightly_dag.py`](../../tests/test_airflow_nightly_dag.py) needs no running Airflow and no database: Airflow's **DagBag** (the object that reads a folder of DAG files, as the dag-processor does) must find `nightly` with no import error; the file must run as a plain script (Airflow's "loader test") and import no heavy library; its six tasks and arrows must be exactly `NIGHTLY` of 'A scheduler from scratch'; and `nightly_steps` must give the commands, the day and the exit codes of `nightly.sh`. On ours: `29 passed` in about 5 seconds. (Importing Airflow in a test creates `logs/` in `AIRFLOW_HOME`; [`tests/conftest.py`](../../tests/conftest.py), which pytest reads first, points it at `data/airflow` for every test.)

Stop Airflow (`stop` printed `stopped` four times after 1.9 s on ours):

```bash
pipelines/airflow.sh stop
```

Last, cron. If you installed the line of 'Run it every night: cron', the night would now run twice once the DAG is unpaused. Check, and remove only that line:

```bash
crontab -l | grep nightly.sh                                                   # is it there?
crontab -l | grep -v -x -F -f ~/orbit/pipelines/crontab.txt | crontab -        # remove only it
crontab -l                                                                      # check
```

(Never `crontab -r`: it removes your whole crontab without asking.) From now on, the night belongs to Airflow, while it runs: `pipelines/airflow.sh start` without `ORBIT_DATA` and `ORBIT_TODAY` works on your real `data/`, and the DAG stays unpaused in the database. When you are done with the practice folder: `rm -rf /tmp/orbit-167`. To undo everything of this page: `pipelines/airflow.sh stop`, then `docker exec orbit-postgres psql -U orbit -d postgres -c "DROP DATABASE airflow;"` and `rm -rf data/airflow`.

### What you built

- Orbit's nightly job as an Airflow DAG: six `PythonOperator` tasks with the arrows of 'A scheduler from scratch', on the shop's clock, one run at a time, calling the same commands as `nightly.sh`: [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py) and [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py)
- The one settings file of Orbit's Airflow, which later pages extend, with start, status and stop: [`pipelines/airflow.sh`](../../pipelines/airflow.sh); and the metadata database `airflow` in PostgreSQL, with a reader of its runs: [`src/orbit/pipelines/airflow_setup.py`](../../src/orbit/pipelines/airflow_setup.py)
- Tests that need no running Airflow: [`tests/test_airflow_nightly_dag.py`](../../tests/test_airflow_nightly_dag.py), and [`tests/conftest.py`](../../tests/conftest.py) for `AIRFLOW_HOME`
- The decision, with every measurement: [docs/decisions/0007-airflow-schedules-the-nightly-job.md](../../docs/decisions/0007-airflow-schedules-the-nightly-job.md)
- An answer for Maya: "The nightly job now runs on Airflow at 02:00 shop time, by itself. Every run and every step is on the web page and in the database `airflow`, with its log; a broken rides file turns the night red but the report is still written. It costs about 5 s more per night than the old script (6.2 s against 1.2 s) and about 0.9 GB of memory, and it is ready for Kenji's training jobs. The old cron line is switched off; the script stays as a fallback."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **Airflow** is an orchestrator, a scheduler that knows the jobs, their order, their schedule and their history; a **DAG file** describes one DAG of tasks; a **task instance** is one task in one run; the **metadata database** is Airflow's memory.

**1.** Which part of Airflow reads `pipelines/dags/nightly.py`, how often, and what does it do with what it reads?

- A. The scheduler, once a day at 02:00, and it runs the tasks at once
- B. The api-server, when someone opens the web page
- C. The triggerer, whenever a file changes
- D. The dag-processor, every 30 seconds by default (14 reads in 6.6 minutes in our log), and it stores the DAG it built in the metadata database

**Your answer:**

**2.** With the LocalExecutor, where is the executor, and where do our tasks run?

- A. The executor is a fifth program to start, and the tasks run in the api-server
- B. The executor runs inside the database, and the tasks run as SQL
- C. The executor is part of the scheduler process, and the tasks run in worker processes it starts on the same computer (`ps` showed 32 of them, one per slot of `parallelism`)
- D. The executor runs in the browser

**Your answer:**

**3.** A run of the DAG took 6.23 s, but its six tasks together only 1.88 s. Where did the rest go?

- A. Mostly into the gaps between tasks: about 0.95 s from the end of a task to the start of the next, while the scheduler's loop notices the end and schedules the child; the longest chain has four arrows, so about 3.8 s
- B. Into writing the lake twice
- C. Into the triggerer, which waited for each task
- D. Into downloading the DAG file from the internet

**Your answer:**

**4.** We added `import duckdb, pandas, pyarrow.parquet` at the top of the DAG file. What happened, and why does it matter?

- A. Nothing changed: imports are free
- B. The DAG ran faster at night
- C. Airflow refused the file
- D. One read of the file went from 22.0 ms to 476.7 ms; the file is read about 2,880 times a day (86,400 s ÷ 30 s) plus at every task start, so that is about 23 minutes of processor time a day for a description that did not change

**Your answer:**

**5.** What does the job of `nightly.sh`'s run lock (`flock`, exit code 75) in the DAG?

- A. A lock file in `data/airflow`
- B. The triggerer
- C. The marker `_SUCCESS`
- D. `max_active_runs=1`: a second run of the DAG waits in the state `queued` until the first one ends

**Your answer:**

**6.** Five runs had been started by hand while the DAG was paused. What happened at `dags unpause nightly` on our server?

- A. The five queued runs ran one after the other; then the scheduler created a run of its own for that morning's 02:00, which took the real "yesterday" (28 December 2026), found no file and failed at `expect`, with `orders`, `check` and `report` upstream_failed
- B. Nothing: runs started by hand are lost when a DAG is paused
- C. All five ran at the same time
- D. Airflow ran every night since 1 December, the start date

**Your answer:**

**7.** SQLite ran our DAG in 5.18 s a run and PostgreSQL in 6.23 s. Why does Orbit keep Airflow's memory in PostgreSQL?

- A. Because SQLite cannot store dates
- B. Because PostgreSQL was faster
- C. Because Airflow's documentation says SQLite "should NEVER be used for production", SQLite lets one writer at a time change the file, and the coming pages run many runs and tasks at once, written by four programs; PostgreSQL is already running
- D. Because Airflow 3 does not support SQLite at all

**Your answer:**

**8.** A month of rides had the wrong header. What did Airflow do?

- A. It stopped the whole run at `rides`, like `nightly.sh`
- B. `rides` failed and the other five tasks succeeded, so the report of 8 August and its marker were written; the run as a whole was marked `failed`, because one of its tasks failed
- C. It marked every task `upstream_failed`
- D. It retried `rides` until the file was fixed

**Your answer:**

**9.** In the table `task_instance`, `pickup` of 5 August has scheduled 26.716, queued 26.753, started 26.949, ended 27.187. What do those four times say?

- A. The task ran four times
- B. The scheduler found it could run (scheduled), the executor took it 37 ms later (queued), a worker started it 196 ms after that (running), and it succeeded 0.24 s later
- C. Four workers each ran a quarter of it
- D. They are the times of four different days

**Your answer:**

**10.** In Airflow 3, how does a running task tell Airflow that it succeeded?

- A. It writes a row into `task_instance` itself, over its own database connection
- B. It e-mails the scheduler
- C. Through the Task Execution API of the api-server: task code no longer opens Airflow's database at all; only Airflow's own programs do
- D. It writes the marker `_SUCCESS`, and Airflow looks for it

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **DAG, task:** a pipeline as tasks joined by one-way arrows with no loop.
- **Airflow:** the orchestrator most companies use; a pipeline is a DAG file in Python.
- **Executor:** the part of Airflow that decides how and where a task runs.
- **Metadata database:** Airflow's memory of every DAG, run and task.

### Data engineering

**1. Describe the architecture of Airflow.**

*The parts and what each one does; the journey of one task; what changed in Airflow 3.*

**2. Which executors does Airflow have, and how do you choose one?**

*Local, Celery, Kubernetes, several at once; what each needs and what it costs.*

**3. Why should the top-level code of a DAG file be minimal?**

*How often the file is read; what goes wrong; where the work belongs.*

**4. Why move a pipeline from cron to Airflow, and what does it cost?**

*What cron and a script cannot do; what Airflow adds; the measured price.*

**5. What happens between "a task finished" and "the next task started"?**

*States, the scheduler's loop, the executor, the gap we measured.*

### Machine learning engineering

**6. How do you orchestrate a machine learning pipeline: Airflow or Kubeflow?**

*A training pipeline as a DAG; when each tool fits.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers four:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 298 | Describe the architecture of Airflow | Theory part 3 (the parts, the picture, one task's journey with real times), practice steps 1, 3 and 4, and the model answer of interview question 1 |
| DE 299 | What executors does Airflow have, and how do you choose? | Theory part 4 (the table, the removed SequentialExecutor, several executors at once), practice step 4 (the 32 workers), and the model answer of interview question 2 |
| DE 305 | Why must the top-level code of a DAG file stay small? | Theory part 6 (2,880 reads a day; 22 ms against 477 ms and 61 ms), practice step 4, and the model answer of interview question 3 |
| ML 409 | How do you orchestrate machine learning pipelines (Airflow, Kubeflow)? | Theory part 9 and the model answer of interview question 6; the training pipeline itself is built in 'Scheduling the pipelines' |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 167 | [Airflow: the first DAG](phase-15-orchestration-dbt/167-airflow-the-first-dag.md) | Evolve | 7/10 | 9/10 | 2027-08-15 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 to 4 (put the next free number in the first column):

```
| N | 167 · Airflow: the first DAG | The nightly job as an Airflow 3.4.1 DAG (6 PythonOperator tasks), LocalExecutor, metadata in PostgreSQL; 7 runs one at a time against nightly.sh --force on the same days | run 6.23 s (5.02-6.53), tasks' own time 1.88 s, 0.95 s from a task's end to the next start; DAG file read 22.0 ms (477 ms with pandas/pyarrow/duckdb at the top) | nightly.sh 1.2 s; Airflow start 6.7 s, 0.93 GB for 4 programs; SQLite metadata 5.18 s a run | `uv run python -m orbit.pipelines.airflow_setup runs --last 7`; `pipelines/airflow.sh dags report` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list (git ignores it, Airflow's folder included):

```bash
git status
git add -A
git commit -m "Iteration 167: Airflow: the first DAG"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'A scheduler from scratch', theory part 7: the night of 4 August gave `expect` **failed** (exit 3), `orders`, `check` and `report` **upstream_failed**, and `rides` **success**. On this page Airflow did exactly the same on the night it started by itself, with the same status names.
*Why not the others:* A: stopping everything is what `nightly.sh` does, and what the DAG avoids. C: a task whose input is missing must not run. D: that scheduler has no retries; they come with 'Retries, alerts and limits'.

**2. C.** Taught in 'A scheduler from scratch', theory part 6: "A third worker would not help: there is never a third task ready. Adding workers helps only as far as the DAG is wide." On this page Airflow's LocalExecutor starts 32 workers, and our DAG still never uses more than two at once.
*Why not the others:* A: Python runs many threads; the limit is the DAG. B: no license is involved. D: idle workers do not slow the night.

**3. C.** Taught in 'A scheduler from scratch', theory part 9: a clock, a history, retries, alerts and limits, runs for past days, waiting for files and other pipelines; "A tool that does all of that ... is an orchestrator." This page adds the first two with Airflow.
*Why not the others:* A: a valid order, cycles and running tasks side by side are exactly what that scheduler does. B: its tasks are functions, and a function can start a command. D: it lacks everything in the list.

**4. A.** Taught in 'A scheduler from scratch', theory part 4: "the work grows with the number of tasks, V (for vertices), plus the number of arrows, E (for edges) ... the nightly job has V = 6 and E = 4 ... so about 10 small steps". Airflow sorts the same graph on this page.
*Why not the others:* B, C and D: V and E count the parts of the graph, nothing else.

**5. D.** Taught in 'Run it every night: cron', in the crontab file: "The first run does the work; the later two find the day's marker _SUCCESS and stop at once, unless the first one failed (a late file): then they try again." On this page Airflow takes over the schedule, and retries move to 'Retries, alerts and limits'.
*Why not the others:* A: cron can start a job every minute. B: each run works on one day. C: the first run normally succeeds.

**6. B.** Taught in 'Run it every night: cron', in `pipelines/crontab.txt` and its practice step 5: remove only these lines with `grep -v -x -F -f`, and "Never `crontab -r`: it removes your WHOLE crontab, without asking." This page uses the same command to switch the old line off.
*Why not the others:* A: that deletes every line. C: the file in the project is a copy; cron reads its own list. D: a restart keeps the crontab.

**7. A.** Taught in 'Idempotency: safe to run twice', theory parts 3 and 4: replace the day's partition as a whole, write it atomically (temporary file, then one rename), and take the day from the drop's name, "never from the clock". On this page Airflow may run a task again (a rerun, later a retry), and it is safe because the steps are idempotent.
*Why not the others:* B: a job that refuses to run again cannot be repaired. C: adding rows again is the failure that page showed. D: no such lock exists.

**8. C.** Taught in 'A star schema for the shop', theory part 7: "They are created `TEMPORARY ... ON COMMIT DROP`: only this connection sees them, and they disappear at the commit, so the schema `star` holds only the finished model." In the same spirit, this page keeps Airflow's tables in a database of their own, away from the shop's.
*Why not the others:* A: the page says big warehouses keep staging tables, but this build does not. B: they are written once. D: other connections cannot see a temporary table.

**9. A.** Taught in 'Workflow or agent?', theory part 8: an agent is the wrong solution "When you can write the steps down. 30 of our 36 messages had a known shape, and code handled them with one or two model calls. If the steps can be listed, list them", and "When you must test it or explain it". A DAG in Airflow is a workflow in exactly this sense: every step and arrow is written down before the night starts.
*Why not the others:* B: that page found where each one wins. C: a workflow may contain model calls. D: open questions are where the agent helps.

**10. D.** Taught in 'See what the agent did: tracing', theory part 2 and the page's goal: each run of the agent is recorded as a trace, with "one timed span for the whole run, one for every request to the model and one for every tool call, with what went in, what came out, the tokens, the time". Airflow's metadata database is the same idea for pipelines: a DAG run is like a trace, a task instance like a span, with its start, end and state.
*Why not the others:* A, B and C: a trace records one run; a span is one timed step of it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 3: the dag-processor "parses Dag files from a Dag bundle and serializes them into the metadata database", every `min_file_process_interval` (30 s) by default; our log showed 14 reads in 6.6 minutes.
*Why not the others:* A: the scheduler never reads DAG files to run them, and the file is read far more often than once a day. B: the api-server shows what is in the database. C: the triggerer waits for events of deferred tasks.

**2. C.** Theory parts 3 and 4: the executor "runs within the scheduler process"; the LocalExecutor runs tasks as processes on the scheduler's computer, and `ps` showed 32 workers, one per slot of `[core] parallelism`.
*Why not the others:* A: there is no executor program to start, and the api-server runs no tasks. B: the database only stores states. D: the browser shows the web page.

**3. A.** Theory part 8: 0.95 s median from a task's end to the next task's start, four arrows on the longest chain (pickup → expect → orders → check → report) make about 3.8 s, plus about 1.7 s of tasks on the chain and the run's start and end.
*Why not the others:* B: each step writes the lake once, as under `nightly.sh`. C: no task of ours uses the triggerer. D: the file is on disk.

**4. D.** Theory part 6: 22.0 ms against 476.7 ms (median of 5 reads); 86,400 ÷ 30 = 2,880 reads a day, and 2,880 × 0.4767 s = 1,373 s, about 23 minutes. Heavy imports belong inside the function the task calls.
*Why not the others:* A: importing pandas, pyarrow and DuckDB takes almost half a second. B: the tasks did the same work; only reading the file got slower. C: Airflow accepted the file; it only got slower.

**5. D.** Theory part 7: `max_active_runs=1` keeps one run of the DAG at a time; the others wait in `queued`, as our runs did.
*Why not the others:* A: Airflow keeps no lock file; the scheduler and its database decide. B: the triggerer waits for events of deferred tasks. C: the marker says a day is done; it never stopped two runs from overlapping.

**6. A.** Theory part 8: the queued runs ran one by one (`max_active_runs=1`), then the scheduled run of 05:00 UTC (02:00 in Sao Paulo) that morning was created and failed at `expect` for 28 December 2026, a day with no file. With `ORBIT_TODAY` set, as in the practice, it succeeds.
*Why not the others:* B: Airflow's help says the runs "remain queued". C: one run at a time. D: `catchup=False` starts no runs for the earlier nights ('Run for a date: backfill and catchup').

**7. C.** Theory part 5: the documentation's warning, one writer at a time, the pages to come, and a server that is already running. SQLite was not slower with one run at a time, and the page says so.
*Why not the others:* A: SQLite stores Airflow's dates fine. B: PostgreSQL was the slower one here. D: Airflow 3.4.1 supports SQLite (3.15.0 or newer) for development, and our run used it.

**8. B.** Theory part 8: `rides` failed; `pickup`, `expect`, `orders`, `check` and `report` succeeded; the report showed 315 orders, 360 items, R$ 51,360.50, and the marker was written by the report task; the run's state was `failed`.
*Why not the others:* A: Airflow holds back only the tasks below a failure, and nothing is below `rides`. C: only tasks downstream of a failure are `upstream_failed`. D: our tasks have no retries yet.

**9. B.** Theory part 3: the four times are the states of one task instance, in order: scheduled, queued, running (started), and success (ended).
*Why not the others:* A: `try_number` is 1: it ran once. C: one task instance runs in one worker. D: all four are on the same day, 0.47 s apart.

**10. C.** Theory part 3: "Task code can no longer directly import and use Airflow database sessions or models"; tasks talk to the api-server's Task Execution API.
*Why not the others:* A: that was Airflow 2. B: no e-mail is involved. D: the marker is our pipeline's file for other jobs; Airflow does not look at it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Describe the architecture of Airflow.

- **DAG files** in a folder (a **DAG bundle**; local by default, can be a git repository), one DAG per file, Python that only describes tasks and dependencies.
- **dag-processor:** parses the files every `min_file_process_interval` (30 s) and stores **serialized DAGs** in the **metadata database**. Separate from the scheduler since Airflow 3, so user code is never executed inside the scheduler.
- **scheduler:** creates **DAG runs** from each DAG's **timetable**, evaluates dependencies and trigger rules, moves **task instances** through `scheduled → queued`, enforces limits (`max_active_runs`, `parallelism`, pools), and hands work to the **executor**, which runs inside the scheduler process.
- **workers:** run the task instances; with the LocalExecutor child processes of the scheduler, with Celery long-running workers on other hosts, with Kubernetes a pod per task. A worker re-parses the DAG file, runs the operator, and reports state through the **Task Execution API**.
- **api-server:** the UI, the public **REST API**, and the Execution API. In Airflow 3 tasks never connect to the metadata database directly.
- **triggerer:** an asyncio event loop that runs **triggers** for **deferrable** tasks, so waiting does not hold a worker slot.
- **metadata database:** PostgreSQL or MySQL in production (SQLite only for development): `dag`, `dag_run`, `task_instance`, `job` heartbeats, XComs, connections, variables.
- **Our numbers:** four programs, 6.7 s to start, about 0.93 GB; a task goes scheduled → queued in 37 ms, queued → running in 196 ms; about 0.95 s from one task's end to the next one's start.

#### 2. Which executors does Airflow have, and how do you choose one?

- **LocalExecutor** (default in 3.x): tasks as subprocesses on the scheduler host, bounded by `[core] parallelism` (default 32; unlimited parallelism was removed in 3.0). Lowest latency, no extra infrastructure; shares the scheduler's CPU and memory, one machine.
- **CeleryExecutor** (queued): a broker (Redis, RabbitMQ) and a fleet of always-on workers; scales horizontally, queues to route tasks to worker types; noisy neighbors, workers to maintain, idle cost. **EdgeExecutor** (provider `edge3`): workers at remote sites that pull work over HTTP.
- **KubernetesExecutor** (containerized; ECS similar): a pod per task, per-task image and resources, isolation, scale to zero; seconds of pod start-up latency, needs a cluster.
- **Multiple executors** (2.10+): `executor = LocalExecutor,KubernetesExecutor`, chosen per task with `executor=`; replaces the hybrid executors removed in 3.0. **SequentialExecutor** was removed in 3.0.
- **Choice:** one machine and short tasks → Local (Orbit). Steady high volume, homogeneous tasks → Celery. Heterogeneous dependencies, GPUs, isolation, bursty load → Kubernetes, or mix: light tasks local, heavy ones in pods.

#### 3. Why should the top-level code of a DAG file be minimal?

- **The file is parsed constantly:** by the dag-processor every `min_file_process_interval` (30 s → 2,880 times a day) and again by each worker at task start. Everything outside the callables runs every time.
- **Measured:** our file 22 ms; with `pandas`, `pyarrow`, `duckdb` imported at the top 477 ms (2,880 × 0.477 s ≈ 23 CPU-minutes a day); with one database query 61 ms plus a connection per parse, and an import error whenever the database is down.
- **Consequences:** slow parsing delays scheduling, parse timeouts (`dagbag_import_timeout`, 30 s) drop the DAG with an import error, load on databases and APIs, and non-deterministic DAG shapes if the structure depends on external state.
- **Rules:** top level only builds operators and dependencies; heavy imports go inside the callable (or `@task` function); no DB, network, `Variable.get()` at top level (use Jinja templates so values are read at run time); keep the structure static or derived from config files in the repo; test with a DagBag load test and watch `airflow dags report`.

#### 4. Why move a pipeline from cron to Airflow, and what does it cost?

- **Cron** is time-based: no dependencies ("after X"), no history beyond log files, no retries or alerting except what the script does, no backfill, no visibility; a single script fixes the order but fails all-or-nothing (a broken rides file cost the report).
- **Airflow** adds the **DAG** (each task starts when its upstream succeeded; failures stay local), schedules with time zones, a **metadata database** of every run, a UI and per-task logs, concurrency control (`max_active_runs` replaced our `flock`), and later retries, alerts, backfills, sensors.
- **Cost, measured:** a night of 6.23 s against 1.2 s for the script (about 1 s of scheduling per arrow), 6.7 s to start, about 0.9 GB for four always-on processes, a database to run, and a new tool to learn. For a nightly job these are cheap; for a job that must react in milliseconds, a scheduler is the wrong tool.
- **Migration:** wrap existing idempotent steps instead of rewriting them, compare outputs (same report under both), keep the old script as fallback, and remove the cron entry so the job does not run twice.

#### 5. What happens between "a task finished" and "the next task started"?

- The **worker** finishes the operator and reports `success` through the Execution API; the api-server writes the state into `task_instance`.
- The **scheduler loop** (every iteration; it sleeps `scheduler_idle_sleep_time`, 1 s, after an idle loop) examines running DAG runs, evaluates each child's **trigger rule** (`all_success` by default) against the states of its parents, and sets the child to **scheduled**.
- It checks limits (`parallelism`, `max_active_tasks`, pools) and sends the task instance to the **executor**: **queued**.
- The executor gives it to a free worker, which starts a process, re-parses the DAG file and starts the task: **running**.
- **Measured:** scheduled → queued 37 ms, queued → running 196 ms, parent end → child start 0.95 s median, so the scheduling latency per arrow is about a second; that is why Airflow suits batch work in minutes and hours, not chains of sub-second steps.

#### 6. How do you orchestrate a machine learning pipeline: Airflow or Kubeflow?

- **The pipeline is a DAG:** extract and validate data → build features → train → evaluate against the current model → register / deploy if better; plus a schedule or an event (new data), retries, and lineage of which data trained which model.
- **Airflow:** general-purpose, already runs the data pipelines, so training can depend directly on the tables that feed it; heavy steps go to Kubernetes pods (KubernetesExecutor or a pod operator) or to a training service; experiment tracking and artifacts come from other tools (MLflow and the like).
- **Kubeflow Pipelines:** Kubernetes-native; each component is a container, so per-step images and GPUs come naturally; built for ML artifacts, metrics and caching of steps; requires and is tied to a Kubernetes cluster.
- **Choice:** if the data team already runs Airflow and training follows data pipelines, put training on Airflow (Orbit's plan, 'Scheduling the pipelines'); if the ML platform is built on Kubernetes and steps need heavy isolated environments, Kubeflow, often triggered by Airflow when the data is ready.

---

<!-- nav:start -->
**Previous:** [166 · A scheduler from scratch](166-a-scheduler-from-scratch.md) · **Next:** [168 · Run for a date: backfill and catchup](168-run-for-a-date-backfill-and-catchup.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 44 iterations)
<!-- nav:end -->
