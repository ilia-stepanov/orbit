# Design: the scheduling for a company with a thousand pipelines

Started in iteration 178, *Review: orchestration*, from [the template](template.md). This is the answer to "Design the orchestration for a company with a thousand pipelines", which comes in many forms in data engineering design rounds: "How would you run 1,000 Airflow DAGs?", "Our scheduler is slow and the night does not finish; what do you change?", "How do many teams share one scheduler?". A **pipeline** is a chain of steps that moves or builds data on a schedule (Orbit's nightly job is one). An **orchestrator** is the program that starts those steps in the right order and at the right time, retries them, and records what happened (Airflow, Dagster, Prefect; 'A scheduler from scratch').

The situation, from Maya's ticket: Orbit has one nightly DAG (a **DAG** is the picture of a pipeline's tasks and the arrows between them) and one warehouse DAG today. Rides, ads, the shop, finance and the machine learning platform each plan their own pipelines, and a company that size soon has a thousand. Maya wants the plan written before the teams start, so that the second team does not copy the first team's shortcuts a thousand times.

How to read this file:

- The parts in plain text are **facts from phase 15**, each with the page it comes from. All were measured on our one server with Orbit's two DAGs and the dbt project. They are evidence for the *method* and for the size of each cost, not measurements of a real company of a thousand pipelines.
- The parts in *italics* are **yours to decide**: the company's size, its promises, its budget, its clouds. The course does not know them. Write your choice and mark it *assumed*; in an interview, say it out loud as an assumption.
- The seven steps of the template fit an orchestration platform with words changed: the **data** are the inventory of pipelines and their sources; the **features** become **how a pipeline is described** (factories, configuration, assets, owners); the **model** becomes **the platform** (the orchestrator, its programs, executors, limits); **serving** becomes **releasing** (CI/CD, versions, publishing tables); **monitoring** keeps its name.
- At the end, **a model answer**: one way to fill this page, with every assumption marked. Read it only after you wrote yours.

## 0. The goal in one sentence

- **The business goal, in the words of the person who asked:** *for example "every team's tables are ready by the time people read them, a broken pipeline wakes the right person once, and no team can knock over a source or another team's night".*
- **What changes when it works:** readers trust the morning's numbers without asking; a team adds its hundredth pipeline without asking the platform team; a mistake reaches no reader, or is gone within minutes.
- **The task:** run about a thousand pipelines of many teams on a schedule or on events, in dependency order, within the night's window and each pipeline's promised time; share machines and sources fairly; alert the owner once when something gives up; let a change reach production only after checks; and say for every table who makes it, who reads it and whether it is fresh.
- **Is a big platform needed?** *How many pipelines are there really, of how many different shapes, and how many teams?* One machine ran Orbit's night with the LocalExecutor (Airflow's executor that runs each task as a process on the scheduler's computer) and 32 worker slots ('Airflow: the first DAG'). Start with what you have, and let the estimate below say when it no longer fits.

## 1. Requirements

*Each answer changes the design. Write yours, marked assumed.*

- **How many pipelines, of how many shapes?** *A thousand pipelines that are forty shapes with different settings (a table, a source, a schedule) are a different problem from a thousand hand-written ones.*
- **How many teams, and who runs the platform?** *Is there a platform team that owns the orchestrator, or does every team run its own?*
- **When must what be ready?** *The promised times (a report by 06:00, a feature table by 04:00), and which ones are worth waking someone for.*
- **How big is the work?** *Tasks per pipeline, minutes per task, the peak hour (most pipelines want "after midnight"); is the heavy work done inside the warehouse or Spark (the orchestrator only starts it), or inside the workers?*
- **The sources and their limits.** *Which systems many pipelines read (a partner's API, a production database), with their rate limits and their quiet hours.* The partner of 'Get data from an API' allows 3 requests per second per key.
- **Dependencies between teams.** *How many pipelines read another team's tables? Do they wait for them by time or by event?*
- **History and reruns.** *How often a range of past days must be rebuilt (a bug fix, a new column), and how far back.*
- **Limits:** *security (may team A see team B's connections and logs?), clouds, budget, regulations.*

## The estimate (back of the envelope)

*Put your numbers into the formulas. The rates were measured in this phase.*

| Formula | Measured rate | Your numbers | Result |
|---|---|---|---|
| task instances a night = pipelines × tasks per pipeline | Orbit's nightly DAG has 6 tasks ('Airflow: the first DAG') | *___ × ___* | *___* |
| worker slots needed ≥ (task instances × minutes per task) ÷ minutes in the window | LocalExecutor on one machine: 32 slots by default (`parallelism`, counted per scheduler) | *(___ × ___) ÷ ___* | *___ slots* |
| parse time per round = files × seconds per file ÷ parsing processes | a light file 22.0 ms, the same file with pandas, DuckDB and pyarrow imported at the top 476.7 ms ('Airflow: the first DAG'); 1,000 generated files read in 2.09 s, one factory file making 1,000 DAGs in 1.28 s ('A second opinion: Dagster and Prefect'); the dag-processor reads every file every 30 s, with 2 parsing processes by default | *___ × ___ ÷ ___* | *___ s, against a round of 30 s* |
| gap per arrow × arrows per run | about 0.95 s per arrow, from the scheduler's loop ('Airflow: the first DAG'); a run of 6 s alone took 14.28 s with 20 runs at once ('Run for a date: backfill and catchup') | *___ × ___* | *___ s of waiting per run* |
| backfill wall time ≈ runs × time of one run ÷ runs at once | 90 days: 609.67 s one at a time, 90.30 s at 10, 76.43 s at 20 ('Run for a date: backfill and catchup') | *___ × ___ ÷ ___* | *___* |
| source time ≥ requests ÷ requests per second | 562 requests at 3 per second need at least 187 s, whatever runs at once ('Run for a date: backfill and catchup') | *___ ÷ ___* | *___ s* |
| rows in `task_instance` a year = task instances a night × 365 | the metadata database had 60 tables and 11 MB after 20 runs ('Airflow: the first DAG'); `airflow db clean --clean-before-timestamp ...` purges old rows | *___ × 365* | *___ rows; keep ___ days* |

## 2. Metrics: how you know the platform works

- **On time:** the share of pipelines whose output was ready by its promised time, per team and per week. *Target: ___.*
- **Freshness:** for each table, the age of its newest data when someone reads it.
- **Failures:** runs that failed, tries that were retried and recovered by themselves (a flaky `orders` recovered in a median of 15.7 s and posted nothing, 'Retries, alerts and limits'), pages per week, and pages that needed no action (each one is a bug of the alerting).
- **Time to detect and time to recover:** from a failure or a bad release to the first alert, and from the alert to correct data ('A bad deploy: undo wrong data').
- **The platform itself:** the time from a task becoming ready to its start (0.51 s queued to started on our server, 'Airflow: the first DAG'), the parse time per round, starved tasks in each pool, the health of the scheduler (a dead scheduler was reported 24.5 s after it was killed, 'Retries, alerts and limits').
- **Cost:** worker-hours per pipeline and per team, warehouse compute per pipeline, and the pipelines nobody reads.

## 3. Data: the inventory of pipelines and their sources

- **One list of every pipeline**, with its owner team, its schedule or its triggering assets, its sources, the tables it writes, its promised time, its runbook, and who reads its output. *Where does that list live: in the configuration files of the factories, in the orchestrator's tags and owners, in a data catalog?*
- **The sources:** for each shared source, its limit and its owner. A data contract with each producer: what comes, in which shape, by when ('Passing data and waiting for events').
- **The readers:** dbt exposures (records of a dashboard, an app or a notebook that reads the warehouse, with an owner) put the people at the end of the graph; the drill's blast radius ended at 2 exposures, Sam's board pack and Priya's dashboard ('A bad deploy: undo wrong data').
- **Traps:** pipelines that read another team's table at a guessed hour; two pipelines writing the same table; a task that reads "today" from the clock instead of from its run (the `date.today()` bug, 'Idempotency: safe to run twice'); a pipeline that waits for a table no pipeline writes in data, only in time (the missing arrow between the night and the warehouse, 'A second opinion: Dagster and Prefect').

## 4. How a pipeline is described

- **Generated, not copied.** One **factory** per shape (a file that reads a list of configurations and makes one DAG per entry); a team adds a pipeline by adding a few lines of configuration that are reviewed like code ('A second opinion: Dagster and Prefect').
- **A light top level** in every DAG file: only operators and arrows; heavy imports, queries and network calls inside the task functions ('Airflow: the first DAG').
- **Every task a function of its day:** the day from the run, the day's own partition replaced whole, inputs kept ('Run for a date: backfill and catchup'). This is what makes retries, reruns and backfills safe at any scale.
- **Every table another pipeline reads is an asset** (Airflow's name for a piece of data that a task declares it writes), so its readers start on its event and the platform can draw who reads what ('Passing data and waiting for events').
- **Owner, tags, promised time and runbook on every DAG**, filled in by the factory, so that alerts can be routed and costs counted per team.

## 5. The platform: the orchestrator, its programs, its limits

- **Which orchestrator, and why:** *Airflow, Dagster or Prefect?* Orbit's trial kept Airflow: about a second per arrow against 3.4 s, a ten-day backfill in 17.8 s against 66.8 s (40.6 s tuned), an alert in 0.25 s against 18.6 s; Dagster won on the picture of every table and its state ([decision 0010](../../docs/decisions/0010-airflow-stays-after-the-dagster-trial.md), 'A second opinion: Dagster and Prefect').
- **Its limits, and what you do about each:** parsing (light files, factories, more parsing processes, a dag-processor per bundle); the scheduler's loop (more than one scheduler on PostgreSQL); worker slots (an executor with more machines); the metadata database (cleanup, a database server sized for it).
- **One scheduler or many:** *one Airflow for every team, one per team, or a few split by security or by how critical the work is?* Write what each costs: shared pools and assets against isolation and independent upgrades.
- **The executor:** LocalExecutor while one machine is enough; CeleryExecutor (always-on workers taking tasks from queues) or KubernetesExecutor (a fresh container per task, with seconds of start-up each) when it is not ('Airflow: the first DAG').
- **Sharing:** pools for every shared source and resource, sized from the source's limit ('Retries, alerts and limits'); queues for kinds of machine; priorities for the pipelines with promised times.
- **Waiting:** sensors in reschedule mode or deferrable, never poke for long waits (poke held 188 slot-seconds, reschedule 22, deferrable 0, 'Passing data and waiting for events').
- **Backfills:** a dry run first, a limit of runs at once, idempotent partitions, reprocess only what failed, a pool on the source ('Run for a date: backfill and catchup').

## 6. Releasing: CI/CD, versions, and publishing tables

- **CI for every change:** ruff, unit tests, an import test of every DAG file, `dbt parse`, a slim dbt build of what changed and its descendants into throwaway schemas ('CI/CD for data').
- **Release only a commit that passed**, from a released copy, never from someone's folder; DAG files from a Git bundle on main or an image built from a passed commit.
- **Contracts at the borders:** dbt contracts on every model another team reads, a removed column made an error in CI, model versions while readers move, access groups for private models ('Tests, contracts and snapshots in dbt', 'CI/CD for data').
- **Publish tables all at once:** write-audit-publish (build where nobody reads, test, swap schemas in one transaction) for the tables many people read ('A bad deploy: undo wrong data').
- **One definition per number:** the semantic layer, so that a thousand pipelines do not write "revenue" a thousand ways ('Define a number once: the semantic layer').

## 7. Monitoring and on-call

- **Alerts:** one page per problem, page or ticket by what the failure holds back, routed to the owning team's rotation with escalation, each with its runbook section ('Retries, alerts and limits').
- **Deadlines:** a deadline per promised time, counted from when the run was queued, not from its logical date ('Retries, alerts and limits'); silence watched too, because an event-driven pipeline does not run when nothing comes ('Passing data and waiting for events').
- **The orchestrator watched from outside:** its health page read by a check on another machine, or a dead man's switch ('Retries, alerts and limits').
- **Dashboards:** on-time share per team, failures and retries, starved tasks per pool, parse time, queue time, cost per team.
- **Incidents:** a postmortem for every wrong number that someone read, every rollback and every alert that did not fire ([docs/incidents/README.md](../../docs/incidents/README.md)).

## Risks and trade-offs

*Two or three decisions with a cost on both sides. Write each in four parts: the decision, the alternative, the evidence, the limit.*

- *One shared Airflow against one per team: ...*
- *Event-driven against schedule-driven for the readers of another team's table: ...*
- *Write-audit-publish against building in place: ...*

## Questions they may ask

- *Your scheduler takes minutes to notice a changed DAG file. Why, and what do you do?*
- *A team's backfill of a year starts at 09:00 and the partner's API starts refusing everybody. What should have stopped it?*
- *Team B's report was empty because team A's table was late. How does your design prevent it?*
- *How do you know which pipelines nobody needs any more?*
- *Why not Dagster?*

---

## A model answer

*One way to fill this page, for a made-up Orbit grown to a thousand pipelines; every number marked "assumed" is an assumption, every other number comes from phase 15. Read it after you wrote your own.*

- **Goal:** every team's tables ready by their promised time; one page per problem, to the owner; no team can overload a shared source or publish a half-built warehouse.
- **Requirements (assumed):** 1,000 pipelines in 40 shapes, owned by 12 teams; 6 tasks each on average; most must finish between 00:00 and 05:00 on the shop's clock; the heavy work runs inside the warehouse and Spark, so the average task is 5 minutes of waiting on them; 200 pipelines read the partner's API (3 requests per second per key); a platform team of three runs the orchestrator.
- **Estimate:** 1,000 × 6 = 6,000 task instances a night. Read the slots formula out loud as "task instances times minutes per task, divided by the minutes of the window": 6,000 × 5 ÷ 300 = 100 slots busy all night, 150 with room for peaks (*assumed* 1.5 times). One machine with 32 slots is not enough. Parsing: 1,000 generated light files took 2.09 s ('A second opinion: Dagster and Prefect'), well inside a 30-second round; if each file paid the 476.7 ms of heavy imports at the top, 1,000 × 0.4767 ÷ 2 processes = 238 s a round, eight times too slow. A year of task instances: 6,000 × 365 = 2.19 million rows in `task_instance`; keep 90 days (*assumed*) with `airflow db clean`.
- **Orchestrator:** Airflow, as decision 0010 found for Orbit; every table one pipeline writes for another is an asset. Dagster would be reconsidered if many teams need the state of every table more than speed per arrow.
- **One platform, split inside:** one Airflow per environment, run by the platform team: two schedulers on PostgreSQL (Airflow runs more than one scheduler at once for speed and for resilience, using row locks), one DAG bundle per team from Git, a dag-processor per group of bundles (`airflow dag-processor --bundle-name ...`), so a team's slow files delay only that team; Airflow's multi-team mode (a setting since 3.2, *not tried here*) for scoped access. Shared pools and assets work across teams only inside one deployment. A second deployment only for a hard security boundary (*assumed*: finance's pipelines with payment data).
- **Executor:** CeleryExecutor with queues: `default` for light tasks, `heavy` on bigger machines, `api` for tasks that call partners. KubernetesExecutor only for tasks that need their own environment, because each pod starts in seconds and 6,000 starts a night add up.
- **Factories:** 40 factory files, one per shape, reading reviewed YAML; owners, tags, promised times and runbook links filled in by the factory; CI fails a configuration without an owner.
- **Sharing:** a pool `partner_api` of 1 to 3 slots for all 200 pipelines that call the partner (10 fetches at once gave 62% refusals and 27 failed days, 1 at a time 90 of 90 days, 'Run for a date: backfill and catchup'); pools for the lake and the warehouse, like `orbit_lake` of 4 slots ('Retries, alerts and limits'); `priority_weight` higher for pipelines with a promised time; sensors in reschedule mode.
- **Backfills:** through one script that runs a dry run first and shows the first and last day (bare dates gave 89 runs on the wrong days), at most 10 runs at once (90.30 s against 609.67 s for 90 days; 20 saved only 14 s more), in the source's pool, off-peak, and `--reprocess-behavior failed` for repairs.
- **Events:** readers of another team's table are scheduled on its asset, batched (a 10-day backfill gave 10 runs per event, 5 batched); the warehouse starts about 1.0 s after the day is ready instead of at a guessed hour ('Passing data and waiting for events'); every asset arrow must also be a real data arrow (the trial found one that was only in time).
- **Alerts and deadlines:** retries with backoff and jitter for transient failures, give up at once for refused data (a page in 0.25 s); one page per problem, routed to the owning team, escalated after 15 minutes (*assumed*); a deadline alert per promised time (it fired 2.35 s after the deadline); the health page checked every 5 minutes from another machine.
- **Releasing:** `scripts/ci.sh`-style CI on every change (slim dbt build: 4 nodes in 5.70 s against 40 in 11.20 s); a removed contracted column is an error; deploy only a passed commit; write-audit-publish for the warehouse (schema swap 3.1 ms, rollback by swap 3.5 ms against an 11.39 s rebuild); exposures with owners for every dashboard.
- **Cost:** count worker-hours and warehouse time per team from the tags; incremental models where tables grow by history (a full rebuild 39.16 s a night against 0.30 s with ten times the history, 'Rebuild everything or only what is new?'); every quarter, retire pipelines whose assets and tables nobody reads.
- **Trade-off said out loud:** one shared Airflow gives shared pools, cross-team assets and one upgrade for everyone, and puts every team in one failure domain: a broken metadata database stops all twelve teams. Accepted, with two schedulers, a database with a standby, and a second deployment only where security needs a wall.
