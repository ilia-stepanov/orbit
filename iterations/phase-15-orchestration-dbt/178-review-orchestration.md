# 178 · Review: orchestration

`DE` · `Review` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all twelve pages; then do the design exercise of this phase on paper, the scheduling for a company with a thousand pipelines, using everything the phase measured: which orchestrator and where it stops, factories that write DAGs from configuration, one scheduler or many, pools and queues, backfills, deadlines and alerts, assets and events, CI/CD, data contracts, ownership and cost; then prepare a true story about an incident in production, told in the four parts of the **STAR method**. You leave with a design file and a story template in `interview/`.

**You will learn:** how the twelve pages are one platform and one chain of measured decisions; what a **system design** answer looks like for an orchestration platform: requirements first, then an estimate with the phase's numbers, then the picture and the deep dives; which limits of Airflow show first at a thousand pipelines (parsing, the scheduler's loop, worker slots, the metadata database) and what each one costs; when one shared Airflow beats one per team, and when it does not; how many pipelines share a source without knocking it over; how a team waits for another team's table without guessing an hour; how a change reaches a thousand pipelines safely; what **incident response** is, in which order it goes, and why the harm is stopped before the cause is hunted; what a **root cause** is, how "five whys" finds one, and where that method fails; what a **blameless postmortem** is for; how to tell an incident in about two minutes, honestly, with numbers; and the answers to the three bank questions of this page.

**Words you need first:**

- **Pipeline, task, DAG:** a **pipeline** is a chain of steps that moves or builds data on a schedule; each step is a **task**; the picture of the tasks and the one-way arrows between them, with no loop, is a **DAG** (directed acyclic graph) ('A scheduler from scratch').
- **Orchestrator, Airflow:** an **orchestrator** starts tasks in the right order and at the right time, retries them and records what happened; **Airflow** is the one Orbit uses, made of a scheduler, a dag-processor (which reads the DAG files), an api-server, a triggerer and a metadata database ('Airflow: the first DAG').
- **Backfill, pool:** a **backfill** is a set of runs created on purpose for a range of past days ('Run for a date: backfill and catchup'); a **pool** is a named number of slots that tasks of any DAG must take before they run ('Retries, alerts and limits').
- **Asset:** a piece of data that a task declares it writes; a DAG scheduled on an asset starts when the asset is updated ('Passing data and waiting for events').
- **dbt, model, contract:** **dbt** builds tables inside the database from SQL files called **models**; a **contract** fixes a model's columns, types and keys ('dbt: SQL as code', 'Tests, contracts and snapshots in dbt').
- **Slim CI:** checking a change by building only the models it changed and those built from them, reading the rest from production ('CI/CD for data').
- **Incident, postmortem:** an **incident** is anything that hurts the people who use the data and needs someone to act; a **postmortem** is its written record afterwards ('A bad deploy: undo wrong data').

> **From Maya, head of data:** Today Orbit has two DAGs and one dbt project. By next year rides, ads, the shop, finance and Kenji's team will each have their own pipelines, and a company our size ends up with about a thousand. Before the second team copies the first team's shortcuts a thousand times, write down on paper how all of that should be scheduled, using what we measured this phase. And Olu says every interview panel asks about an incident you handled, so prepare a true one.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, eight lessons, the design round in four parts, the incident story | 5 min |
| [Practice](#practice) | Fill in the design on paper; write and say your incident story with a timer | 10 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the design, the story and the whole phase, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "Tell me about a production incident you handled" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten of its twelve pages, one question each, and none of them repeats a question those pages asked; the quiz after brings in the other two. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 178` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **DAG** is a pipeline's tasks joined by one-way arrows with no loop; **Airflow** is Orbit's orchestrator (the program that starts tasks in order, on time, and records what happened); a **worker slot** is one place where Airflow runs one task; **dbt** is the tool that builds tables from SQL files called models.

**1.** *(review: 'A scheduler from scratch')* That page compared its scheduler with Airflow on large made-up DAGs of 1,000 and 5,000 tasks. Which part took the time?

- A. Building Airflow's DAG object: 271 ms for 1,000 tasks and 5.9 s for 5,000 (five times the tasks, more than twenty times the time); the sort itself took milliseconds, 2.8 ms in Airflow and 1.9 ms in ours for 1,000 tasks
- B. The sort: Kahn's algorithm grows with the square of the number of tasks, so 5,000 tasks took minutes in both
- C. The check for loops: Airflow's `check_cycle()` took 5.9 s on 5,000 tasks, and ours never finished
- D. Nothing: both took under a millisecond at every size

**Your answer:**

**2.** *(review: 'Airflow: the first DAG')* An **executor** decides how and where Airflow runs a task. A team's tasks no longer fit on the scheduler's one machine; they all use the same libraries and must start quickly. Which choice follows that page's advice?

- A. From the LocalExecutor to the CeleryExecutor: worker machines that are always on and take tasks from a shared queue (held by a broker such as Redis or RabbitMQ); the KubernetesExecutor fits when tasks need different environments or must be isolated, and a few seconds of start-up per task do not matter
- B. Keep the LocalExecutor and raise `parallelism` to 1,000: one machine can run any number of tasks
- C. The SequentialExecutor, because it runs one task at a time and never overloads anything
- D. The KubernetesExecutor in every case, because a fresh container per task starts with no delay

**Your answer:**

**3.** *(review: 'Run for a date: backfill and catchup')* A task needs "yesterday's result": a running total to which each day adds. What did that page say this means for reruns and **backfills** (runs created on purpose for a range of past days)?

- A. Nothing: Airflow hands yesterday's result to the task by itself
- B. The task must read `date.today()` to find yesterday
- C. Ten days can still run at once, as long as each one writes its own folder
- D. It is hidden state between days: the task must read it from yesterday's partition (the folder of one day), the days must run in order (`depends_on_past=True`), and Airflow's backfill then refuses `--run-backwards` and the reprocess behavior `none`; Orbit's tasks have no such state, which is why ten days could run at once

**Your answer:**

**4.** *(review: 'Retries, alerts and limits')* A **page** (an alert that wakes the person on call) goes to the primary person on call, who does not acknowledge it. What did that page say the routing must do?

- A. Nothing more: the alert is in the log file, and the morning shift reads it
- B. Escalate: if nobody acknowledges within, say, 15 minutes, the alerting service rings the secondary person, then a manager; an unanswered page must never die quietly
- C. Send the same page to the primary again every minute until they answer
- D. Turn the page into a ticket (something for working hours), since nobody answered it

**Your answer:**

**5.** *(review: 'Passing data and waiting for events')* Orbit's nightly DAG starts at 02:00 (**schedule-driven**), while the warehouse and Kenji's training start on the event of the day's orders (**event-driven**). Why is the nightly DAG not made event-driven too?

- A. The partner promises a file every day, and a missing day must be noticed at a known time; an event-driven pipeline does not run when nothing comes, so silence would need a watch of its own (a deadline, a freshness check)
- B. Airflow 3.4 cannot start a DAG on an event from outside Airflow
- C. An event-driven pipeline always runs later than a schedule-driven one
- D. A schedule-driven DAG takes no worker slot while it waits for its data

**Your answer:**

**6.** *(review: 'dbt: SQL as code')* What does dbt itself do with the shop's rows when it builds the warehouse?

- A. It downloads them into Python, transforms them with pandas (a library for tables in Python), and uploads the result
- B. It copies them from the shop's database into a separate warehouse server
- C. Nothing with the rows themselves: it turns each model (one SELECT in a `.sql` file) into SQL such as `CREATE TABLE ... AS <the SELECT>` and sends it to the database, which does all the work: the T of ELT (extract, load, transform)
- D. It stores them in its own files in `target/`, from which the reports read

**Your answer:**

**7.** *(review: 'Rebuild everything or only what is new?')* The incremental model that appends with a watermark on `loaded_at` (the moment each row arrived) caught every late event, yet after 19 nights it held 1,122 events twice. Why, and which strategy got everything right?

- A. The loader wrote `loaded_at` wrongly; a lookback window of 3 days fixed it
- B. Microbatch counted those events twice; a view fixed it
- C. Its `>` should have been `>=`
- D. Append never looks at what the table already holds, so the 1,122 events sent a second time were added again; the merge on `event_id` with the same arrival watermark had 0 missing and 0 twice, at 0.40 s a night against 3.44 s for the full rebuild

**Your answer:**

**8.** *(review: 'Tests, contracts and snapshots in dbt')* For a dbt project of 500 models owned by several teams, that page tried **groups** (models with one owner) and **access**. What happened when a model was marked `private` to the group `finance`?

- A. dbt built it into a hidden schema that other teams cannot query
- B. Nothing: access is only a label in the documentation
- C. `dbt parse` refused another model's `ref` to it, "not allowed because the referenced node is private to the 'finance' group"; `protected` (the default) allows the whole project, `public` other projects too
- D. dbt removed the model from every lineage graph

**Your answer:**

**9.** *(review: 'CI/CD for data')* What is the difference between **continuous delivery** and **continuous deployment**, and which one does Orbit do?

- A. They are two names for the same thing
- B. Delivery: every change on main has passed the checks and can be released by one command, and a person decides when; deployment: every change that passes goes into production by itself, and nobody decides; Orbit does delivery (`release deploy` is one command a person runs)
- C. Delivery copies files to the server; deployment runs the tests
- D. Orbit does continuous deployment: every push to a branch builds production

**Your answer:**

**10.** *(review: 'A second opinion: Dagster and Prefect')* When `orders` was refused by the data rules, Airflow's alert came 0.25 s after the task gave up, and Dagster's (another orchestrator) 18.6 s after its run ended. Why?

- A. Dagster retried the refused file three times first
- B. Airflow calls the notifier in the worker the moment a task gives up; Dagster's run failure sensor is called by its daemon every 30 s and sees the run only after the whole run has failed
- C. Dagster sends its alerts by e-mail, which is slower
- D. Dagster's alerts wait for the run's deadline

**Your answer:**

## Theory

Part 1 puts the whole phase into one table. Part 2 draws eight lessons from it that carry over to any data platform. Parts 3 to 7 are the design round: the scheduling for a company with a thousand pipelines, in the order an interview goes (requirements and the estimate; the platform; sharing machines and sources; knowing on time; changing safely). Part 8 is the incident story: incident response, the root cause, the blameless postmortem and the STAR method. Every number comes from a page of the phase, measured on our one server with Orbit's two DAGs and its dbt project; this page measured nothing new. Every word is explained the first time it appears.

### 1. The phase in one table

Twelve pages, one platform. What each page taught, and the numbers that prove it. Words in the table: a **run** is one start of a DAG for one day of data; a **slot** is one place where a task can run; a **node** is anything dbt builds or runs (a model, a test, a snapshot).

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'A scheduler from scratch' | Write what each task needs; a program finds a valid order (topological sort), refuses loops, runs side by side, and holds a failure to the tasks below it | 6 valid orders of 720 for the night; 1 worker 1.703 s, 2 workers 1.102 s (the critical path); a broken month of rides: the report still written (276 orders), while `nightly.sh` stopped with no report |
| 'Airflow: the first DAG' | Airflow replaces cron and the script's own plumbing: programs that read, schedule, run and remember | a run 6.23 s against 1.2 s for `nightly.sh` (about 0.95 s per arrow); a DAG file read in 22.0 ms, 476.7 ms with heavy imports at the top; four programs 0.93 GB; 60 tables |
| 'Run for a date: backfill and catchup' | A run belongs to a day of data; a task is a function of its day, so a backfill is one command and a count | 90 days: 89 loaded, 1 refused by the data rules; the lake identical after every reload (24,016 rows); 10 runs at once 90.30 s, 1 at a time 609.67 s; the partner's API: 1 fetch at a time 90 of 90 days, 10 at once 63 of 90 and 62% refused; bare dates: 89 runs on the wrong days |
| 'Retries, alerts and limits' | Retry what may pass, give up on what cannot, page once, watch the orchestrator from outside, guard shared resources with pools | a refused day paged in 0.25 s; a flaky step recovered silently (median 15.7 s); a deadline alert 2.35 s after the deadline; a killed scheduler reported 24.5 s later; pool of 128, 4, 2 slots: 53.60, 74.04, 136.40 s; a missing pool: a task stuck with no alert |
| 'Passing data and waiting for events' | Hand small values on; wait without holding a slot; start downstream pipelines on the data's event | poke 188 slot-seconds, reschedule 22, deferrable 0; the warehouse starts about 1.0 s after the day is ready; a 10-day backfill: 10 runs one per event, 5 batched; 50 MB of XCom accepted |
| 'dbt: SQL as code' | Each table one SELECT in a file; `ref` draws the graph; dbt writes the SQL and the database does the work | the six star tables equal row for row; `star.build` 3.74 s against `dbt build` 6.98 s (3.20 s of models, the rest start-up) |
| 'Rebuild everything or only what is new?' | Incremental models are fast and easy to get wrong; filter by arrival, not by event time | 19 nights: full rebuild 3.44 s; append on event time 0.26 s and 23,285 missing; lookback 3 days 1.66 s and 1,928 missing; merge by arrival 0.40 s, 0 missing; ten times the history: 39.16 s against 0.30 s |
| 'Tests, contracts and snapshots in dbt' | Unit tests check the logic, contracts the shape, data tests tonight's rows; links are tests, not foreign keys | tests +58% of dbt's time; a fan-out of 117,601 rows passed the relationships tests, the contract's key stopped it; price × 1.004 caught only by the reconciliation; a foreign key dropped silently by a rebuild |
| 'CI/CD for data' | Every change checked before release; build what changed, read the rest from production; release only a commit that passed | slim CI 4 nodes in 5.70 s against 40 in 11.20 s; a change at the root 26 nodes, 10.09 s; a wrong filter stopped, production untouched; a removed contracted column only a warning until made an error |
| 'A bad deploy: undo wrong data' | Find the blast radius, roll back, drop the orphans, publish all at once, write the postmortem | a partial-key join: revenue 1.80 times; passed CI in new report models; blast radius 2 models, 4 tests, 2 exposures; recovery 12.21 s; schema swap 3.1 ms, rollback by swap 3.5 ms against 11.39 s |
| 'Define a number once: the semantic layer' | One definition per number, in code, asked for by name | "active customers" 6,154 against 18,288; 11 metrics; the assistant's exam 10 of 44, the same as before; MetricFlow the same numbers, 3.16 s against 0.27 s per request |
| 'A second opinion: Dagster and Prefect' | Task-centric against asset-centric; compare tools by running the same work | one run 6.32 s against 15.69 s; a 10-day backfill 17.8 s against 66.8 s; an alert 0.25 s against 18.6 s; 1,000 DAG files read in 2.09 s, one factory file in 1.28 s; a missing arrow between the night and the warehouse; Airflow stays |

### 2. Eight lessons the phase measured

Each lesson is a rule you can defend in any platform design, with the number behind it. Parts 3 to 7 use all eight.

1. **Write what each step needs, not when it runs.** cron's "at 03:00" was a hope; an arrow "after the file was picked up" is a fact. With arrows, a broken month of rides stopped only the rides, and the report was written ('A scheduler from scratch').
2. **An orchestrator is plumbing with a price, worth paying.** Airflow made the night five times slower (6.23 s against 1.2 s, about a second per arrow) and gave a clock, a history, retries and small failures in return ('Airflow: the first DAG'). At a thousand pipelines the price is paid in parsing, in the scheduler's loop and in slots: part 4.
3. **A task is a function of its day.** It takes its day from the run, replaces its day's partition whole, and keeps its inputs; then reloads change nothing (24,016 rows after every one of them), and a backfill is one command ('Run for a date: backfill and catchup'). This is the idea of the phase's paper, Beauchemin's *functional data engineering*.
4. **Retry what may pass, give up on what cannot, tell one person once.** A refused file paged in a quarter of a second instead of after 35 minutes of useless retries; a flaky step recovered without waking anyone; one problem, one page ('Retries, alerts and limits').
5. **Start on the data, and watch the silence.** The warehouse starts about a second after the day is ready instead of at a guessed hour; but an event-driven pipeline does not run when nothing comes, so a deadline watches for the missing day ('Passing data and waiting for events').
6. **Check before readers see it.** A data test after the swap only reports; the same test in CI protects ('CI/CD for data'). The contract's key stopped a fan-out while the table was filled ('Tests, contracts and snapshots in dbt').
7. **Green means "the checks someone wrote passed".** The drill's reports passed every check and showed 1.8 times the revenue; a rollback of code left the wrong tables behind ('A bad deploy: undo wrong data'). Lateness hides the same way: a lookback window missed 1,928 events with no error ('Rebuild everything or only what is new?').
8. **Decide with the same work, run side by side.** One word gave two numbers until both were defined in one place ('Define a number once: the semantic layer'); Dagster and Airflow were compared on the same night, the same code and the same server, not on feature lists ('A second opinion: Dagster and Prefect').

### 3. The design round: requirements and the estimate

"Design the scheduling for a company with a thousand pipelines" is the design exercise of this page. A **system design** answer is a conversation, not a lecture: the interviewer gives a vague goal, and you turn it into requirements, an estimate, a picture, and two or three deep dives, saying your assumptions out loud. The design file is [`interview/designs/scheduling-a-thousand-pipelines.md`](../../interview/designs/scheduling-a-thousand-pipelines.md), in the seven steps of the template, with the facts of this phase in plain text, your decisions in *italics*, and a model answer at the end.

**The requirements to ask about, and what each answer changes:**

| Ask | Why it changes the design | What this phase measured |
|---|---|---|
| How many pipelines, of how many shapes? | Forty shapes with settings become forty **factories** (part 4); a thousand hand-written files become a thousand chances to differ | one factory file made 1,000 DAGs, read in 1.28 s ('A second opinion: Dagster and Prefect') |
| How many teams, and who runs the platform? | Decides one shared scheduler or several, and who is woken for what | — |
| When must each output be ready? | Deadlines, priorities, and what deserves a page | a deadline alert fired 2.35 s after its time ('Retries, alerts and limits') |
| How big is the work, and where does it run? | Slots, machines, the executor | the night's six tasks took 1.88 s; Airflow's own gaps took the rest ('Airflow: the first DAG') |
| Which sources do many pipelines share, with which limits? | Pools sized from the source, not from the server | 10 fetches at once: 62% refused ('Run for a date: backfill and catchup') |
| How many pipelines read another team's table? | Assets and events instead of guessed hours | the warehouse started about 1.0 s after the day was ready ('Passing data and waiting for events') |
| How often must the past be rebuilt? | Backfills, idempotent partitions, source limits | 90 days in 90.30 s, the lake identical after every reload ('Run for a date: backfill and catchup') |

**The estimate.** Interviewers want to see that you can turn assumptions into sizes. Assume (and say so) 1,000 pipelines of 6 tasks each, the night's window from 00:00 to 05:00, and 5 minutes for an average task (most of it waiting for the warehouse to finish a query).

- **Task instances a night = pipelines × tasks per pipeline** = 1,000 × 6 = **6,000**.
- **Worker slots needed ≥ task instances × minutes per task ÷ minutes in the window.** Read it out loud: "the minutes of work, divided by the minutes we have, is how many tasks must run at every moment". 6,000 × 5 ÷ 300 = **100 slots**, busy the whole night; with room for the peak after midnight (*assumed* one and a half times), 150. The LocalExecutor on one machine has 32 by default (`parallelism`, which Airflow's settings count "per scheduler"): one machine is not enough, and part 4 says what is.
- **Parse time per round = files × seconds per file ÷ parsing processes.** The dag-processor reads every DAG file every 30 s, with 2 parsing processes by default (`[dag_processor] parsing_processes`). 1,000 light generated files took 2.09 s in all ('A second opinion: Dagster and Prefect'). If each file paid the 476.7 ms that heavy imports at the top cost the nightly file ('Airflow: the first DAG'): 1,000 × 0.4767 ÷ 2 = **238 s** per round, about eight times the 30 s between rounds. The processor would never catch up, a changed file would take minutes to appear, and a processor would always be busy.
- **The scheduler's gaps.** About 0.95 s per arrow on our server, and one run of 6 s took 14.28 s with 20 runs at once, because the runs share one scheduler's loop ('Run for a date: backfill and catchup'). Small next to 5-minute tasks; large for chains of many short tasks.
- **The metadata database.** 6,000 task instances a night × 365 = **2.19 million rows a year** in `task_instance`, plus their logs. Airflow has a command for it: `airflow db clean --clean-before-timestamp ...` ("Purge old records in metastore tables", its help says), run with a retention, for example 90 days (*assumed*).

### 4. The platform: the orchestrator, its limits, one scheduler or many

**Which orchestrator.** Orbit tried Dagster and Prefect against its Airflow DAGs and kept Airflow ([decision 0010](../../docs/decisions/0010-airflow-stays-after-the-dagster-trial.md)): about a second per arrow against 3.4 s, a ten-day backfill in 17.8 s against 66.8 s (40.6 s tuned), an alert in 0.25 s against 18.6 s, and seven pages of tests, alerts, runbooks and a release step already built on it. Dagster won the picture: every table and the state of every day of it, and a fact the DAGs hid (the warehouse does not read the lake). In an interview, say the choice and the condition that would change it: many teams who need "is this table fresh, and what is it made from?" more than speed per arrow.

**Where Airflow stops, and what to do at each limit:**

| Limit | How it shows | What helps |
|---|---|---|
| **Parsing** | changed DAGs appear late; a busy dag-processor | a light top level (22.0 ms against 476.7 ms per file); factories; more `parsing_processes`; a dag-processor per group of bundles (`airflow dag-processor --bundle-name ...`), so one team's slow files delay only that team |
| **The scheduler's loop** | tasks wait between "ready" and "started"; runs get slower when many run at once | more than one scheduler: Airflow's documentation says it "supports running more than one scheduler concurrently – both for performance reasons and for resiliency", with row locks in PostgreSQL |
| **Worker slots** | tasks wait in `scheduled` or `queued` | an executor with more machines (below); pools so that slots go where they matter |
| **The metadata database** | slow web page, slow scheduler, a growing disk | `airflow db clean`; a database server sized for it, with a standby copy |

**DAG factories.** Most of a thousand pipelines are the same shape with different settings: "copy table X from source Y every night", "build feature table Z after table W". A **DAG factory** is one file that reads a list of configurations (YAML or JSON next to the file) and makes one DAG per entry. Think of a cookie cutter: one shape, a thousand cookies, all identical, and a change to the cutter changes all of them at the next batch. A team adds a pipeline by adding five reviewed lines of configuration, not by copying a file. Measured: one factory file making 1,000 DAGs was read in 1.28 s, against 2.09 s for 1,000 separate files ('A second opinion: Dagster and Prefect'). Airflow's page on generating DAGs adds two rules: read the configuration from a file next to the DAG file, not from a database at parse time, and for many generated DAGs use `get_parsing_context()` so that a worker builds only the DAG it runs ("This optimization is most effective when the number of generated Dags is high"). The factory also fills in the owner, the tags, the promised time and the runbook link of every DAG, which parts 6 and 7 need.

**One scheduler or many.** "Scheduler" here means one Airflow **deployment**: one metadata database and the programs around it.

| | One Airflow for every team | One Airflow per team |
|---|---|---|
| Pools across teams (a source many teams read) | yes: one pool for everyone | no: each deployment has its own, and the source sees their sum |
| Assets across teams (team B starts on team A's table) | yes, inside Airflow | needs a signal between deployments (an asset watcher on a shared message, an API call) |
| Failure domain | one: a broken metadata database stops every team | one per team |
| Upgrades | one, for everyone at once | each team on its own clock |
| Access | every team's DAGs, connections and logs in one place, unless separated | separated by the walls between deployments |
| Running it | one platform team, one set of dashboards | N platforms to run, watch and upgrade |

The usual answer is the middle: **one shared platform per environment, split inside**, run by a platform team (two or more schedulers for speed and resilience, a DAG bundle per team, a dag-processor per group of bundles, pools and queues per resource), and a second deployment only where a hard wall is needed (data that only one team may touch, a separate cloud, a different country). Airflow 3.2 added a **multi-team mode** for this: the setting `[core] multi_team`, described as "different teams can have scoped access to their own resources while still sharing the same underlying deployment" (we read its description in Airflow 3.4.1's settings; this course has not tried it). 'A platform for many teams', in the phase 'The platform at scale', builds this kind of platform.

**The executor.** The table of 'Airflow: the first DAG', applied to 100 to 150 slots: the **CeleryExecutor** (worker machines that are always on and take tasks from **queues**, lists of waiting tasks held by a broker such as Redis) fits most of the work, with one queue per kind of machine: `default` for light tasks, a `heavy` queue on bigger machines, an `api` queue for tasks that call partners (a task picks its queue with `queue=`; Airflow's default queue is called `default`). The **KubernetesExecutor** gives a fresh container per task: right for tasks that need their own libraries or a graphics card, but "there is latency on startup", and 6,000 starts a night add up. Airflow can use both at once (a multi-executor setting), each task choosing.

### 5. Sharing the machines and the sources: pools, queues, priorities, backfills

A thousand pipelines meet at a few shared places: a partner's API, a production database, the lake, the warehouse. The orchestrator is where their meeting is controlled.

**Pools are for sources, not for speed.** A pool is shared by every DAG and set in the database, without changing code ('Retries, alerts and limits'). Size it from what the source can take. The partner's API allows 3 requests per second per key: with 10 fetches at once it received 999 requests for 63 days, refused 62% of them, and 27 days failed; with 1 fetch at a time it got 562 requests for 90 of 90 days ('Run for a date: backfill and catchup'). Read the source's limit out loud as "requests divided by requests per second": 562 ÷ 3 ≈ 187 s at least, whatever runs at once. Two hundred pipelines that call the same partner take one pool, `partner_api`, of 1 to 3 slots; `max_active_tis_per_dag` (one task's limit) protects the source only inside one DAG, and the source sees all DAGs together. A pool costs waiting: the July backfill took 53.60 s with 128 slots of `orbit_lake`, 74.04 s with 4 and 136.40 s with 2. And a pool that does not exist stops its tasks silently, so pools are created by the code that deploys Airflow, never by hand ('Retries, alerts and limits').

**Priorities** decide who gets a free slot first: Airflow's `priority_weight`, higher for the pipelines whose output has a promised time (the 06:00 report) than for those nobody reads before noon.

**Waiting must not hold slots.** A sensor in poke mode held 4 slots of the pool for the whole minute (188 slot-seconds) and stopped 4 other runs from starting; in reschedule mode 22; deferrable 0 ('Passing data and waiting for events'). With hundreds of pipelines waiting for files, poke mode alone could fill every slot of the platform with tasks that do nothing.

**Backfills** are the heaviest load a platform sees: one command creates hundreds of runs that all want to start now. The rules the phase measured:

1. **Dry run first, and read the first and the last day.** Bare dates created 89 runs on the wrong days, without a warning ('Run for a date: backfill and catchup'). At scale, backfills go through one script that does the dry run and shows the days.
2. **A limit of runs at once.** 90 days took 609.67 s one at a time, 90.30 s with 10 and 76.43 s with 20: past ten, runs mostly waited for each other. Read the rule out loud as "runs times the time of one run, divided by runs at once": 90 × 9.36 ÷ 10 ≈ 84 s, against 90.30 s measured.
3. **Idempotent partitions**, so that a rerun replaces instead of adding; reprocess only what failed (`--reprocess-behavior failed`).
4. **In the source's pool, at quiet hours**, and with the source's owners told in advance.
5. **Downstream readers batched**: a 10-day backfill started the warehouse 3 times, not 10, with `batch_asset_events=True` ('Passing data and waiting for events').

### 6. Knowing on time: events, deadlines, alerts, owners

**Team B reads team A's table.** The worst answer is a guessed hour ("team A is usually done by 04:00"): on the night team A is late, team B reads half a table. The phase's answer: team A's task declares the table as an **asset**, and team B's DAG is scheduled on that asset, batched. It starts about a second after the table is ready, whether that is 02:10 or 04:50, and never on a failed day, because Airflow records an event only when the task succeeds ('Passing data and waiting for events'). One warning from the Dagster trial: an asset arrow must also be a data arrow. Orbit's warehouse starts after every nightly load, but no model reads what the load wrote: the arrow was in time, not in data ('A second opinion: Dagster and Prefect'). At a thousand pipelines, a wrong arrow makes a pipeline wait for nothing, and a missing one lets it read stale data.

**Silence must be watched.** An event-driven pipeline does not run when nothing comes. So every promised time gets a **deadline alert** (Airflow 3's replacement for the removed SLAs), counted from when the run was queued, not from its logical date, or every backfill run would be "late" before it started ('Retries, alerts and limits'). Ours fired 2.35 s after its deadline.

**Alerts at a thousand pipelines.** Alert fatigue grows with the number of pipelines: a platform that pages for every retry wakes someone every night for nothing, and people start ignoring pages. The rules of 'Retries, alerts and limits', applied to many teams:

- **Retry the transient, give up at once on the permanent:** a refused file paged in 0.25 s; a flaky step recovered silently.
- **One page per problem:** the tasks below a failure are `upstream_failed` and send nothing; a failed run's deadline does not page a second time.
- **Page or ticket from the DAG itself:** a failure that holds back an output with a promised time pages; one that holds back nothing is a ticket for working hours.
- **Routed by owner, with escalation:** an alert goes to the owning team's rotation (from the owner the factory wrote), and to the secondary person if nobody acknowledges.
- **A runbook section per kind of alert**, linked from the alert.
- **An alert that needed no action is a bug** of the alerting, fixed like any other.
- **The orchestrator watched from outside:** a killed scheduler showed `unhealthy` 24.5 s later on the health page, and only a check outside Airflow can report it, because a dead scheduler sends nothing.

**Owners everywhere.** Every DAG has an owner team, every table another team reads has a contract and an owner, and every dashboard is a dbt **exposure** with an owner. When something breaks, the manifest's blast radius then ends at people, not at tables: the drill's ended at 2 exposures, Sam's board pack and Priya's dashboard ('A bad deploy: undo wrong data').

### 7. Changing a thousand pipelines safely, and what it costs

**CI/CD for everything.** Every change, a DAG file, a factory's configuration or a dbt model, goes through the checks of `scripts/ci.sh` before it can be released ('CI/CD for data'): ruff, the unit tests, an import test of every DAG file (a file that does not import makes Airflow drop its DAG without a word), `dbt parse`, and a slim dbt build into throwaway schemas. Slim CI is what makes the checks affordable at scale: a change near the leaves built 4 nodes in 5.70 s instead of 40 in 11.20 s; a change at the root still builds most of the graph (26 nodes). Production builds only from a released commit that passed; DAG files come from a Git bundle on main, which also records which version of the code each run used.

**Data contracts.** A **data contract** is an agreement between the team that produces data and the teams that read it: what comes, in which shape, by when, and what happens when it changes. It has two sides in this phase:

- **With a source outside the warehouse:** the delivery time and the shape agreed with the partner, checked on arrival: `expect` waits for the file, and `orders` refuses a file with more than 10% broken rows ('Passing data and waiting for events', 'Run for a date: backfill and catchup').
- **Between teams inside the warehouse:** a dbt contract on every model another team reads (its columns, types and keys), access groups so that private models stay private, and model versions when a breaking change must live next to the old version while readers move. One trap: a plain slim build treated a removed contracted column as a warning and exited 0; `--warn-error-options '{"error": ["UnversionedBreakingChange"]}'` made it an error ('CI/CD for data').

**Publishing all at once.** With many readers, tables should change together: write-audit-publish builds the new version where nobody reads, tests it, and swaps the schemas in one transaction (3.1 ms); a reader never saw a mix, while a build in place showed one for 0.74 s; and the old version stays for a rollback by swap in 3.5 ms instead of an 11.39 s rebuild ('A bad deploy: undo wrong data').

**One definition per number.** A thousand pipelines will compute "revenue" and "active customers" a thousand ways unless every number has one definition that everyone asks for by name ('Define a number once: the semantic layer'). When two teams disagree, put both definitions side by side with their numbers (6,154 against 18,288), ask what each is for, let the owner decide, give a different question a different name ("customers this month", 6,460 in August), and remove the copies.

**Cost.** The orchestrator itself is cheap (four programs in 0.93 GB, 'Airflow: the first DAG'); the money is in the work it starts and the people it wakes:

- **Worker-hours and warehouse time per pipeline and per team**, from the tags the factory wrote, so that each team sees its own bill.
- **Incremental models where tables grow by history:** with ten times the history, the full rebuild took 39.16 s a night and the tuned incremental model 0.30 s ('Rebuild everything or only what is new?').
- **Slots not held by waiting:** reschedule or deferrable sensors (22 or 0 slot-seconds against 188).
- **Slim CI** instead of rebuilding the warehouse for every change.
- **Pipelines nobody reads:** an asset with no consumer and a table with no exposure and no reads in `pg_stat_user_tables` are costs with no benefit; retire them, after asking their owner.
- **On-call time:** every page that needed no action costs a night's sleep; count them.

### 8. A production incident, told with the STAR method

"Tell me about a production incident you handled" is the plan's question for this page, and one of the most frequent behavioral questions in the banks: 50 data engineering interviews in 100, 40 AI engineering interviews in 100 ("a production incident you owned"), and 40 machine learning engineering interviews in 100 (a failure or an incident in production), by the banks' estimates. A **behavioral question** asks what you did in a real past situation, because what you did predicts what you will do.

**Incident response** is everything from the first sign to the moment things are right again. 'A bad deploy: undo wrong data' taught its five steps: **detect**, **triage and tell** (how bad, what it reaches, who must know), **mitigate** (take the harm away first), **verify**, **learn**. Google's book *Site Reliability Engineering*, in its chapter *Managing Incidents*, gives the order in one line: "Stop the bleeding, restore service, and preserve the evidence for root-causing." Think of a burst pipe at home: you close the water first, mop the floor second, and find out why the pipe burst third; nobody studies the pipe while the kitchen floods. The same chapter names the roles of a bigger response, which one person holds at once in a small team: **incident command** ("The incident commander holds the high-level state about the incident"), **operational work** ("The operations team should be the only group modifying the system during an incident"), **communication** ("the public face of the incident response task force") and **planning** (longer-term issues). And it says when to start: "It is better to declare an incident early and then find a simple fix and close out the incident than to have to spin up the incident management framework hours into a burgeoning problem." 'Mystery: the night of three incidents', in the phase 'The platform at scale', practices these roles.

**The root cause** is the cause that, once changed, stops this kind of incident from coming back. One way to find it is **five whys**: ask "why?" about the problem, then about the answer, and keep going until the answer is something you can change. Wikipedia credits the technique to Sakichi Toyoda, and it was used at Toyota. On the drill of 'A bad deploy: undo wrong data':

1. Why did the reports show 1.8 times the revenue? The report's base joined the order profiles on two of the three columns of their key, so credit card orders matched two profiles and their items appeared twice.
2. Why could the join be written that way? The report rebuilt a link that the fact table already had (each item with its profile's surrogate key, reconciled every night).
3. Why did CI not stop it? The new models had tests of their shape (a unique key per row, revenue not empty), and grouping hides a fan-out from key tests.
4. Why no test of the money? Nothing required one for a model that reports money.
5. Why did the wrong numbers survive the rollback? dbt never drops a table whose model is gone.

Two warnings from the same article: the method has been "criticized as a poor tool for root cause analysis", for the "tendency for investigators to stop at symptoms rather than going on to lower-level root causes", and for the "tendency to isolate a single root cause, whereas each question could elicit many different root causes". Real incidents have several **contributing causes**, as the drill did (the five above). Write them all, and stop asking "why?" at something the system can change, never at a person: "the analyst made a mistake" is not a cause you can fix; "nothing required a money test" is.

**A blameless postmortem** is the written record of the incident (summary, impact, timeline, causes, what went well and badly, where you were lucky, action items with owners), which "must focus on identifying the contributing causes of the incident without indicting any individual or team" ('A bad deploy: undo wrong data', [docs/incidents/README.md](../../docs/incidents/README.md)). The reason is practical: people report and explain their slips honestly only when they are not punished, and a system that let one slip through will let the next one through. In the story, blameless means you never name a colleague as the cause. It does not mean hiding your own part: if your change caused it, say so in the first sentences.

**The STAR method** for an incident:

| Part | What it holds | Share of the two minutes |
|---|---|---|
| **S**ituation | The system, what people saw go wrong, one number (readers, rows, hours, money) | about a tenth |
| **T**ask | Your role at that moment, with "I": on call, author of the change, owner of the table | about a tenth |
| **A**ction | The response in order: noticed and judged, told people, stopped the harm, found the cause, fixed it for good and verified | about three fifths |
| **R**esult | Time to detect, time to recover, what it reached; what changed so it cannot happen again; one lesson | about a fifth |

**What the interviewer listens for:** that you owned it ("I", and your own mistake said plainly); that you stopped the harm before hunting the cause; that you told the people who read the wrong data before they found out; that you found the cause in the system; that something lasting changed (a test, an alert, a runbook step, a release rule); numbers; and one sentence of what you learned. A story where "we" did everything, where a colleague is the villain, or where the fix was "I was more careful afterwards" loses most of the points.

**An example of the shape, from the course drill.** It was a drill, not a real incident: the mistake was released on purpose, in a copy of the database, and nobody read the wrong numbers. "In a project of my own, I ran a drill: a release added two revenue reports that showed 1.80 times the real revenue while every check passed. I compared the reports with the fact table, which a test ties to the shop every night, and found 1.801 times; the manifest named the two readers to tell. I rolled back to the last release that had passed CI (0.03 s to switch, 11.6 s to rebuild), found the two report tables still there and still wrong, and dropped them: recovery 12.2 s by the machine. The cause: a join on part of a key, which key tests cannot see in a grouped report. The fix: reports start from the fact table, and a new test ties every money report to it; it failed on the broken code in CI. I learned that green checks mean the checks someone wrote passed, and that a rollback of code is not a rollback of data." The full version, the prompts for **your own** story, and variants for "a failure" and "an incident you were on call for" are in [`interview/stories/a-production-incident.md`](../../interview/stories/a-production-incident.md). Your story must be your own: a real job, study or project. If you use this course, say in the first sentence that it is a project of your own and that the incident was a drill.

### Key terms

| Term | Meaning |
|---|---|
| **DAG factory** | One DAG file that reads a list of configurations and makes one DAG per entry, so that pipelines of the same shape stay identical and are added by configuration |
| **Deployment (of Airflow)** | One metadata database and the Airflow programs around it; a company may run one shared deployment or several |
| **Platform team** | The team that runs the shared orchestrator and its tools for the teams who write pipelines |
| **Queue (Celery)** | A named list of waiting tasks that only some workers take, for example a queue for bigger machines; a task picks its queue with `queue=` |
| **Data contract** | An agreement between the team that produces data and the teams that read it: what comes, in which shape, by when, and how changes are made |
| **Incident response** | What happens from the first sign of an incident to the moment things are right again: detect, triage and tell, mitigate, verify, learn |
| **Mitigation** | Taking the harm away before the cause is known: a rollback, a switch back, a paused pipeline |
| **Incident commander** | The person who holds the whole picture of an incident and decides who does what; in a small team, often the person on call |
| **Root cause** | The cause that, once changed, stops this kind of incident from coming back; usually one of several contributing causes |
| **Contributing cause** | One of the several things in the system that together let an incident happen |
| **Five whys** | Asking "why?" again about each answer until the answer is something the system can change |
| **Blameless postmortem** | The written record of an incident that looks for causes in the system and never names a person as the cause |
| **STAR method** | The four parts of a behavioral answer: Situation, Task, Action (the longest part), Result (with a number and what you learned) |

### Common mistakes

- Designing the platform before asking how many pipelines, of how many shapes, owned by whom, ready by when.
- Copying one DAG file a thousand times. Write a factory per shape and keep the top of every file light: heavy imports cost 476.7 ms a read instead of 22.0 ms.
- Sizing a pool from the server instead of the source. The partner refused 62% of the requests at 10 fetches at once.
- Waiting for another team's table at a guessed hour. Schedule on its asset, and check that the arrow is a real data arrow.
- Watching only failures. An event-driven pipeline that never starts sends nothing: give every promised time a deadline.
- Paging for every retry. Alert fatigue makes people miss the page that matters; page once, when a task gives up, for something with a deadline.
- One Airflow per team "for safety" when teams share sources and tables: the pools and assets stop working across the walls.
- Starting a big backfill without a dry run, a limit of runs at once and the source's pool.
- Hunting the root cause while wrong numbers are still in front of readers. Stop the harm first.
- A root cause that is a person ("the analyst made a mistake"). Ask why the system allowed it.
- An incident story told with "we", with a villain, or without numbers; or the course's drill told as a real incident.

### Read more

- Google, *Site Reliability Engineering*, chapters [*Managing Incidents*](https://sre.google/sre-book/managing-incidents/) (the roles, "stop the bleeding", declaring an incident early) and [*Postmortem Culture: Learning from Failure*](https://sre.google/sre-book/postmortem-culture/) (blameless postmortems).
- Airflow documentation, [*Scheduler*](https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/scheduler.html) (running more than one scheduler) and [*Dynamic Dag Generation*](https://airflow.apache.org/docs/apache-airflow/stable/howto/dynamic-dag-generation.html) (generating DAGs from configuration, `get_parsing_context()`), both for version 3.4.1, the one installed.
- Wikipedia, [*Five whys*](https://en.wikipedia.org/wiki/Five_whys): the technique and its criticism.
- Tech Interview Handbook, [*Behavioral interview questions*](https://www.techinterviewhandbook.org/behavioral-interview-questions/): the failure and mistake questions as companies ask them ("Tell me about a recent failure and what you learned from the experience").
- The paper of the phase: Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018), an essay on tasks that behave like pure functions over immutable partitions. Reread it now and ask what of it survives at a thousand pipelines: all of it, because every rerun, retry and backfill of part 5 depends on it.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Two files are ready for you: a design file and a story template. They are Markdown files: plain text with a few marks, such as `#` for a heading. The design file has the facts measured in this phase (with the page each comes from) and short prompts in *italics* where you write; the story template has prompts for your own story and a worked example from the course drill, clearly marked as a drill. Use only true facts about yourself. Nothing here needs Airflow, dbt, a graphics card or the database.

### 1. Set up (1 min)

1. Open [`interview/designs/scheduling-a-thousand-pipelines.md`](../../interview/designs/scheduling-a-thousand-pipelines.md) (the design, made from the template of 'From a business goal to an ML task') and [`interview/stories/a-production-incident.md`](../../interview/stories/a-production-incident.md) (the story template) in your editor.
2. Have a timer ready, and your phone's voice recorder if you can.

### 2. The design on paper (5 min)

The situation: Maya's ticket, the scheduling for an Orbit that has grown to a thousand pipelines (chains of tasks that run on a schedule).

1. **0 and 1, the goal and the requirements (1 min).** For each question in *italics*, write the answer you assume, marked *assumed*: pipelines and shapes, teams, promised times, the size of the work, shared sources, dependencies between teams.
2. **The estimate (1 min).** Put your numbers into the formulas of the file: task instances a night, worker slots, parse time per round, rows a year in the metadata database.
3. **4 and 5, the description and the platform (2 min).** Factories or files; the orchestrator and the condition that would change your choice; one Airflow or several, with what each costs; the executor and its queues; the pools and their sizes; how backfills are run.
4. **6, 7 and the risks (1 min).** How team B waits for team A's table; what pages and who; what a change must pass; one trade-off in four parts: decision, alternative, evidence, limit.

Only then read **A model answer** at the end of the file, and mark one thing it has that yours does not.

### 3. Your story, out loud (4 min)

1. **Choose (1 min).** Read the prompts under "Your situation" and pick one real incident from your own experience: something in production that broke, was wrong or was late, and that you noticed, answered or fixed. If you have none that fits, use the course drill only to practice the shape, out loud, saying "this was a drill in a project of my own".
2. **Write the bones (1 min).** One line per part of STAR, and one line per step of the Action (noticed and judged, told people, stopped the harm, found the cause, fixed it for good).
3. **Say it (2 min).** Start the timer and tell it out loud, in about two minutes. Write the seconds on the line "Time out loud". Then tick the checklist at the end of the file, and mark the one point you missed.

### What you built

- [`interview/designs/scheduling-a-thousand-pipelines.md`](../../interview/designs/scheduling-a-thousand-pipelines.md): your design of the scheduling for a thousand pipelines, in the seven steps of the template, with the facts of this phase, your assumptions, an estimate, the orchestrator and its limits, factories, one scheduler or many, pools, queues, backfills, events, deadlines, alerts, CI/CD, contracts, owners and cost, and a model answer to compare with
- [`interview/stories/a-production-incident.md`](../../interview/stories/a-production-incident.md): the bones of your own incident story in STAR, with its time out loud, variants for "a failure" and "an incident you were on call for", and the course drill as a worked example clearly marked as a drill
- An answer for Maya: keep Airflow, one shared platform per environment split by team (two schedulers, a bundle per team, queues by kind of machine), with a factory per shape of pipeline and a light top level in every file; pools sized from each shared source; backfills through one script with a dry run and a limit; readers of another team's table started on its asset, with a deadline for silence; one page per problem to the owning team, with a runbook; every change through slim CI and released from a passed commit; contracts on every table another team reads; and a bill per team.

**For the product:** nothing new in the code. What the phase leaves is the Airflow setup (`pipelines/airflow.sh`, the DAGs `nightly` and `warehouse`), the helpers in `src/orbit/pipelines/`, the dbt project in `warehouse/` with its tests, contracts, snapshot and semantic layer, the CI script and the release step, the runbooks and the incident log in `docs/`, the labs of its experiments in `labs/`, and their tests in `tests/`. This page adds the two files in `interview/`.

## Quiz after

These questions cover the design, the story and the whole phase; most join two or more pages. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **orchestrator** starts tasks in order and on time and records what happened (Orbit's is Airflow); a **pool** is a named number of slots that tasks of any DAG must take; an **asset** is a piece of data a task declares it writes, whose update can start other DAGs; a **contract** fixes a dbt model's columns, types and keys; **STAR** is Situation, Task, Action, Result.

**1.** *(review: 'Airflow: the first DAG', and theory part 3)* Assume 6,000 task instances a night, 5 minutes each on average, and a window of 5 hours. What does the estimate say, and what follows?

- A. At least 6,000 × 5 ÷ 300 = 100 slots busy all night (more for the peak); one machine with the LocalExecutor has 32 by default, counted per scheduler, so the work needs worker machines (Celery or Kubernetes) and more than one scheduler is worth considering
- B. 6,000 ÷ 32 = 188 nights, so a thousand pipelines cannot run on Airflow
- C. 6 slots: one per task of a pipeline, because pipelines run one after another
- D. Nothing can be estimated before the platform is built

**Your answer:**

**2.** *(review: 'Run for a date: backfill and catchup', 'Retries, alerts and limits', and theory part 5)* Two hundred pipelines in different DAGs call the same partner API, which allows 3 requests per second per key. How does the design keep them from overloading it?

- A. `max_active_tis_per_dag=1` on each DAG's fetching task
- B. More worker machines, so that each pipeline finishes its fetches sooner
- C. Retries with backoff only: refused requests come back later by themselves
- D. One pool, `partner_api`, of 1 to 3 slots, that every fetching task of every DAG takes, created by the code that deploys Airflow, with a client that obeys `Retry-After`; 10 fetches at once had 62% refused and 27 failed days, 1 at a time got 90 of 90 days

**Your answer:**

**3.** *(review: 'Run for a date: backfill and catchup', and theory part 5)* A team must rebuild a year of its tables after a bug fix. Which way of running the backfill follows the phase?

- A. `--from-date` and `--to-date` with bare dates and 365 runs at once, so it ends sooner
- B. Through one script that does a dry run and shows the first and last day, with at most about 10 runs at once, idempotent day partitions, the source's pool, quiet hours, `--reprocess-behavior failed` for repairs, and downstream readers batched
- C. A loop in the DAG file that creates a task per day
- D. Delete the tables first, then run the nightly DAG 365 times by hand

**Your answer:**

**4.** *(review: 'Passing data and waiting for events', 'A second opinion: Dagster and Prefect', and theory part 6)* Team B's report reads team A's table, which is "usually ready by 04:00". How should team B's DAG start?

- A. On team A's asset, batched: about a second after the table is ready and never on a failed day; with a deadline alert for the night nothing comes; and checked that the asset arrow is a real data arrow, not only one in time
- B. At 05:00, to leave a safe hour
- C. With a sensor in poke mode that checks the table all night
- D. Team A's DAG starts team B's DAG directly at its end, so team A knows every reader

**Your answer:**

**5.** *(review: 'Retries, alerts and limits', and theory part 6)* With a thousand pipelines, which way of alerting keeps the person on call useful?

- A. A page for every failed try, so that nothing is missed
- B. One alert channel for every team, read by whoever is awake
- C. Retries for transient failures and give-ups at once for permanent ones; one page per problem; page or ticket from what the failure holds back; routed to the owning team with escalation; a runbook link in every alert; a deadline per promised time; the orchestrator checked from outside; and every page that needed no action treated as a bug
- D. No alerts at night: the morning shift reads the grid

**Your answer:**

**6.** *(review: 'Tests, contracts and snapshots in dbt', 'CI/CD for data', and theory part 7)* Team A wants to remove a column that team B's reports read. What stops a silent break?

- A. Code review alone: a reviewer will notice the column is used somewhere
- B. A relationships test on the column
- C. Nothing can: team B must check its reports every morning
- D. A contract on the model team B reads, so the removal shows as a change of the contract; CI that makes a breaking change of a contracted model an error (a plain slim build only warned and exited 0); a new model version while readers move; and exposures that name the readers to tell

**Your answer:**

**7.** *(review: 'A bad deploy: undo wrong data', and theory part 7)* Many teams read the warehouse at any hour. Why does the design publish it with write-audit-publish instead of building in place?

- A. Because write-audit-publish needs no tests
- B. Readers never see a mix of old and new tables (in place, a reader saw one for 0.74 s, and a failed night leaves one that stays); a failing test stops the publish; the swap takes milliseconds (3.1 ms) and the old version stays for a rollback by swap (3.5 ms against 11.39 s); the costs are double space, state such as snapshots that cannot be swapped, and an audit only as good as the tests
- C. Because building in place is not possible with dbt
- D. Because it makes every model incremental

**Your answer:**

**8.** *(review: theory part 8)* Which telling of an incident is the strongest?

- A. "The board pack showed 1.8 times the revenue. I was on call. I checked the total against the fact table, told the two owners, rolled back, and dropped the tables the rollback left behind: wrong data gone in seconds. The cause was a join on part of a key, which key tests cannot see in a grouped report; now every money report has a test against the fact table. I learned that green checks mean the checks someone wrote passed."
- B. "A colleague broke the reports with a careless join, so I fixed his mistake and told our manager."
- C. "We had an incident, we all worked on it, and we fixed it quickly."
- D. "I spent the morning finding the exact line that caused it before touching anything, so that I would not lose evidence; the reports stayed up until I was sure."

**Your answer:**

**9.** *(review: 'A bad deploy: undo wrong data', and theory part 8)* Asking "why?" about the drill's doubled revenue, where should the chain stop?

- A. At "the analyst made a mistake": that is the person to retrain
- B. At "the join was wrong": once it is fixed, the incident is over
- C. At causes the system can change, and more than one: the report rebuilt a link the fact table had, its tests checked only its shape, nothing required a money test (now every money report has one), and a rollback leaves orphan tables (now a runbook step)
- D. At "dbt has a bug", since dbt built the wrong table

**Your answer:**

**10.** *(review: 'Define a number once: the semantic layer', and theory part 7)* With a thousand pipelines, two dashboards often show two numbers for one word. What does the design do?

- A. Ask the analysts to agree by e-mail, and keep both queries
- B. One definition per number in the semantic layer, asked for by name; both definitions side by side with their numbers (6,154 against 18,288 active customers), the owner decides, a different question gets a different name ("customers" per month, 6,460 in August), and the copies are removed
- C. Use the bigger number, because it is safer
- D. Let every team keep its own definition, as long as it is documented

**Your answer:**

## Interview questions

Start with question 1, the plan's question for this page: answer it out loud about your own experience, with a timer, in about two minutes, then compare with the model answer. If time is left, answer question 3, the design, in five minutes on paper.

A few words that appear below:

- **STAR:** Situation, Task, Action, Result, the shape of a behavioral answer.
- **Incident, postmortem:** something in production that hurts the people who use it and needs someone to act; its written record afterwards, blameless when it looks for causes in the system and not in a person.
- **Orchestrator, DAG:** the program that starts pipelines' tasks in order and on time; the picture of a pipeline's tasks and arrows.
- **Pool, asset:** a named number of slots shared by tasks of any DAG; a piece of data whose update can start other DAGs.

### Behavioral

**1. Tell me about a production incident you handled.**

*A real incident; your role in one sentence; the harm stopped first, with the time it took; who you told; the cause found by asking why, down to something the system could change; the lasting fix and how it was verified; time to detect, time to recover, what it reached; one lesson. "I", not "we"; no villain.*

**2. Tell me about a failure, or the worst mistake you made in production.**

*The mistake in one sentence, early, with "I"; what you did the moment you knew; why the process allowed it; what you changed so the next person cannot make it; what you now do every time.*

### System design

**3. Design the scheduling for a company with a thousand pipelines.**

*Requirements first (pipelines and shapes, teams, promised times, size of the work, shared sources, dependencies, reruns); the estimate (slots, parse time, metadata rows); the orchestrator and its limits; factories; one deployment or several; executor and queues; pools from the sources; backfills; assets and deadlines; alerts by owner; CI/CD and contracts; cost.*

**4. Should every team have its own Airflow, or should all teams share one?**

*What sharing gives (pools and assets across teams, one upgrade, one platform team) and costs (one failure domain, access between teams); the middle way (one platform split by bundles, schedulers, queues, multi-team mode; a second deployment only for a hard wall); what would change your mind.*

**5. Your scheduler is slow: DAG changes take minutes to appear and tasks wait long before they start. What do you look at?**

*Parse time per file and per round (heavy top-level imports, too few parsing processes, a processor per bundle); the scheduler's loop (more than one scheduler); slots and pools (starving tasks, sensors in poke mode); the metadata database (size, cleanup).*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 128 · AI 476 · ML 473 | Tell me about an incident in production that you handled or owned, or a failure in production | [Theory, part 8](#8-a-production-incident-told-with-the-star-method) (incident response, the roles, the root cause and five whys, the blameless postmortem, STAR, what the interviewer listens for, the course drill as an example), [`interview/stories/a-production-incident.md`](../../interview/stories/a-production-incident.md) with the variants for a failure and for on-call, and the model answers of [interview questions 1 and 2](#answers-interview-questions) |

The design also brings back the bank questions the pages of the phase answered one at a time: running tasks in dependency order ('A scheduler from scratch'), the architecture of Airflow ('Airflow: the first DAG'), backfilling without duplicates ('Run for a date: backfill and catchup'), a failure at 3 a.m. ('Retries, alerts and limits'), late data from another team ('Passing data and waiting for events'), what dbt is ('dbt: SQL as code'), incremental models and late data ('Rebuild everything or only what is new?'), tests and contracts ('Tests, contracts and snapshots in dbt'), CI/CD for data ('CI/CD for data'), undoing a bad deploy ('A bad deploy: undo wrong data'), one definition per number ('Define a number once: the semantic layer') and choosing an orchestrator ('A second opinion: Dagster and Prefect').

## Finish

1. Finish the two files: the design (with your assumptions marked, and one thing the model answer had that yours did not) and the story (its bones, its time out loud, and the checklist). Put a reminder in your calendar to tell the story again, out loud, in one day, three days and a week; each time, paste the old version under "Old versions".

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 178 | [Review: orchestration](phase-15-orchestration-dbt/178-review-orchestration.md) | Review | 7/10 | 8/10 | 2027-10-05 |
```

3. Nothing was measured on this page (every number comes from the pages of the phase), so there is no new row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your two files in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 178: review of phase 15, a thousand pipelines on paper, incident story"
git push
```

**Phase 15 is over.** You can now write a scheduler that orders tasks, refuses loops and holds a failure to the tasks below it; describe Airflow's programs and what each costs; run a day of data again, or ninety, without a duplicate and without overloading the source; make failures boring with retries, give-ups, one page and a runbook; wait for a file without holding a slot, and start a pipeline on another's data; build tables with dbt, prove them equal to the old ones, and choose between a rebuild and an incremental model with numbers; put unit tests, contracts and data tests where each belongs; check every change before release and build only what it touches; undo a bad deploy and write its blameless postmortem; define each number once; compare orchestrators on the same work; design the scheduling for a thousand pipelines; and tell an incident in two minutes. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 16, [*Features and data*](../phase-16-features-and-data/README.md).** The data platform now runs on a schedule; the next phase turns its tables into features a model can use, with the same habits: checks before use, and nothing that looks into the future.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'A scheduler from scratch', theory part 8 ("Speed"). Once a DAG exists, sorting it is cheap: Kahn's algorithm costs O(V + E), work that grows with the tasks plus the arrows, so 1,000 tasks took 2.8 ms in Airflow and 1.9 ms in ours. Building Airflow's DAG object was the slow part: 271 ms for 1,000 tasks, 5.9 s for 5,000. At a thousand pipelines this is one reason to keep each DAG small and each file light.
*Why not the others:* B: Kahn's algorithm grows with tasks plus arrows, not their square; the sort took milliseconds. C: that page timed the sort and the building of the DAG, and the building was the slow part; `check_cycle()` found the loop in every graph that had one. D: building 5,000 tasks took 5.9 s.

**2. A.** Taught in 'Airflow: the first DAG', theory part 4 ("How to choose"). Start with the LocalExecutor while one machine can do the work; move to Celery when you need more machines that are always on; to Kubernetes when tasks need different environments or isolation and a few seconds of start-up per task do not matter. Here the tasks share libraries and must start quickly: Celery.
*Why not the others:* B: `parallelism` only sets how many tasks Airflow allows; one machine's processors and memory do not grow with it. C: the SequentialExecutor was removed in Airflow 3. D: that page quotes the documentation: "There is latency on startup since the container or pod needs to deploy".

**3. D.** Taught in 'Run for a date: backfill and catchup', theory part 7 ("No hidden state between days"). A running total ties each day to the one before, so the days must run in order, and Airflow's backfill refuses both running backwards and skipping days that already have runs. The nightly tasks have no such state, which is why ten days of the quarter could run at once.
*Why not the others:* A: Airflow passes no results between runs; a task reads them from where they were written. B: `date.today()` is the classic bug of 'Idempotency: safe to run twice': a rerun loads the wrong day. C: running days at once is exactly what hidden state forbids.

**4. B.** Taught in 'Retries, alerts and limits', theory part 6 ("On call, and how alerts are routed"). Routing has three rules: by urgency, by owner, and by escalation. An alerting service rings the primary; if nobody acknowledges within, say, 15 minutes, it rings the secondary, then a manager. At a thousand pipelines, escalation is what keeps one missed phone from becoming a missed morning.
*Why not the others:* A: an unread log is the silence that page warned against. C: ringing the same person who does not answer does not reach anyone new. D: urgency is decided by what the failure holds back, not by whether someone answered.

**5. A.** Taught in 'Passing data and waiting for events', theory part 7 (the table "Schedule-driven or event-driven"). An event-driven pipeline does not run on a quiet day, so a missing file would produce no run and no alert. The partner promises a file per day, so the nightly DAG starts at a known time, waits with a sensor, and pages at a known time if nothing came; everything downstream starts on its asset.
*Why not the others:* B: an `AssetWatcher` starts a DAG on an event from outside, as the lab's `partner_signal` did (4.03 s after the flag file). C: event-driven starts as soon as the input comes, often earlier than a fixed time. D: a sensor in reschedule mode holds a slot only during each short check, whatever the schedule.

**6. C.** Taught in 'dbt: SQL as code', theory part 2. dbt "does not move data and does not compute anything itself": it wraps each model's SELECT in the statement that makes a view or a table and sends it to the database. That is the T of ELT: the data are loaded first, then transformed inside the warehouse. It is why dbt's own cost is a few seconds of start-up (6.98 s against 3.20 s of models), whatever the size of the tables.
*Why not the others:* A: the rows never pass through dbt's Python. B: dbt builds inside the same database (schemas `analytics*`), not on another server. D: `target/` holds dbt's compiled SQL and manifest, not the data.

**7. D.** Taught in 'Rebuild everything or only what is new?', theory part 5. The arrival watermark finds every late row, whatever day it happened; append then adds whatever it finds, including a row sent a second time. The merge on a unique key replaces the copy. So the safe default for events is a merge on a key with a watermark on arrival: right on every night, at 0.40 s (0.26 s tuned).
*Why not the others:* A: the lookback window missed 1,928 late events itself. B: microbatch is a different model; it missed late events, it did not double them. C: all rows of one night share one `loaded_at`, so `>=` would add the last night again.

**8. C.** Taught in 'Tests, contracts and snapshots in dbt', theory part 7 ("At five hundred models"). Groups give models one owner; access decides who may `ref` them: `private` only the group, `protected` the whole project, `public` other projects. `dbt parse` refused the forbidden `ref` before anything was built. At a thousand pipelines this is how a team's internal models stay internal while its contracted public models are what others read.
*Why not the others:* A: access controls `ref` in the project, not schemas or database permissions. B: the parse failed; it is enforced. D: the model stayed in the graph; only the reference from outside its group was refused.

**9. B.** Taught in 'CI/CD for data', theory part 2. In Martin Fowler's words, delivery means "the software can be released to production at any time", while continuous deployment means "every change goes through the pipeline and automatically gets put into production". The difference is a person. Orbit's `release deploy` is one command a person runs after the merge; the scheduler then builds production every day.
*Why not the others:* A: the difference is whether a person decides. C: both include the checks; neither is defined by copying. D: a branch never reaches production; only a commit that passed CI is released.

**10. B.** Taught in 'A second opinion: Dagster and Prefect', theory part 5. Airflow's task callbacks run in the worker right after the try, so the alert left as the task gave up. Dagster's run failure sensor is called by the daemon every 30 seconds and reacts only after the whole run has failed. At a thousand pipelines, the delay of an alert adds to every incident's time to detect.
*Why not the others:* A: the refused file was not retried in Dagster either (`Failure(allow_retries=False)`). C: both wrote to the same alerts file. D: Dagster has no run deadline like Airflow's Deadline Alerts; it offers freshness checks instead, which the trial did not build.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 3, with 'Airflow: the first DAG', part 4. Minutes of work divided by minutes available: 6,000 × 5 ÷ 300 = 100 tasks running at every moment, 150 with room for the peak. The LocalExecutor's 32 slots are counted per scheduler on one machine, so the work goes to worker machines, and two schedulers add speed and resilience.
*Why not the others:* B: divides tasks by slots and forgets the minutes of each task and the window; Airflow can run the work with more slots. C: pipelines run side by side, limited by slots and pools, not one after another. D: an estimate from stated assumptions is exactly what the interviewer asks for.

**2. D.** Theory part 5, with 'Run for a date: backfill and catchup', part 5 and 'Retries, alerts and limits', part 8. A pool is shared by every DAG, so the source sees at most its slots, whatever runs; `max_active_tis_per_dag` counts only one task of one DAG. The measured cost of ignoring the source: 999 requests for 63 days, 62% refused. And a missing pool stops its tasks silently, so it is created by the deployment code.
*Why not the others:* A: two hundred DAGs with one fetch each are still two hundred fetches at once. B: more machines send more requests at once, which is the problem. C: retries turn waiting into refusals; 27 days gave up after 5 attempts.

**3. B.** Theory part 5, with 'Run for a date: backfill and catchup', parts 3 to 5. Bare dates gave 89 runs on the wrong days; past ten runs at once, runs mostly waited for each other (90.30 s at 10, 76.43 s at 20); idempotent partitions make reruns replace instead of add; the source sets the real limit; batched readers turn 10 events into a few warehouse builds.
*Why not the others:* A: bare dates shift the window, and 365 runs at once overload the scheduler and the source. C: a loop at the top of a DAG file runs at every parse; backfills are runs, not tasks. D: deleting first leaves readers with nothing; replacing each day's partition is atomic.

**4. A.** Theory part 6, with 'Passing data and waiting for events', part 6 and 'A second opinion: Dagster and Prefect', part 3. The asset event comes only when team A's task succeeds, so team B never reads a failed day; batched, a pile-up becomes one run. A deadline watches for the night nothing comes, and the arrow must be in the data, not only in time.
*Why not the others:* B: a guessed hour breaks on the night team A is later still, and wastes the hour on every other night. C: poke mode holds a slot all night (188 slot-seconds for a minute of waiting in the lab). D: the producer starting every consumer is the older way that page replaced: the producer should only say what it wrote.

**5. C.** Theory part 6, with 'Retries, alerts and limits', parts 3 to 7. Each rule removes pages that need no person (retries, one page per problem, tickets) or makes the remaining page actionable (owner, escalation, runbook); deadlines and an outside health check cover what sends no failure at all.
*Why not the others:* A: that is alert fatigue: people stop reading, and miss the page that matters. B: nobody owns an alert that everyone sees. D: the 06:00 report would be found missing by its readers.

**6. D.** Theory part 7, with 'Tests, contracts and snapshots in dbt', parts 3 and 7, and 'CI/CD for data', part 4. The contract makes the shape visible in the diff and checked by dbt; `--warn-error-options` turns the breaking-change warning into an error before anything is built; a version lets the old shape live while readers move; exposures say whom to tell.
*Why not the others:* A: a reviewer of 40 lines cannot know every reader in other teams. B: a relationships test checks that keys match rows of another table, not that a column exists. C: that is finding out from the readers, after the break.

**7. B.** Theory part 7, with 'A bad deploy: undo wrong data', part 5. Build in place replaces tables one at a time, so readers can see a mix, and a failed build leaves one; write-audit-publish shows the old version until everything new has passed, then swaps all at once. Its costs are real and listed: space, state, and the tests you have.
*Why not the others:* A: the audit is the tests; without them nothing stops a bad version. C: dbt builds in place by default; that is what the drill measured. D: publishing and materializations are different questions.

**8. A.** Theory part 8. It has every part: the situation with a number, the role, the response in order (checked, told the owners, stopped the harm, then the cause), the cause in the system, a lasting change, the time, and a lesson, all with "I".
*Why not the others:* B: a villain and a manager; blameless means the cause is the system, and the interviewer imagines being that colleague. C: "we" hides what you did, with no cause, change or number. D: wrong numbers stayed in front of readers while the cause was hunted: stop the bleeding first, keep the evidence (the release and its manifest stay on disk anyway).

**9. C.** Theory part 8, with 'A bad deploy: undo wrong data', parts 2 to 4 and its postmortem. Stop at causes the system can change, and list several: each one became an action item with a kind (prevent, detect, recover). The new test failed on the broken code in CI, which is how you know the fix works.
*Why not the others:* A: a person is not a cause you can fix; the next person would make the same slip in the same system. B: fixing the join removes this mistake, not the next one of the same kind. D: dbt built exactly what the SQL said.

**10. B.** Theory part 7, with 'Define a number once: the semantic layer', parts 1 and 7. Most arguments about numbers are two definitions under one word; the owner decides, the other question gets its own name, and the copies go, so a thousand pipelines ask one place. The assistant's exam showed the change cost nothing (10 of 44, as before).
*Why not the others:* A: e-mail agreements drift; the copies stay. C: "bigger" is not a definition. D: documented copies still drift; that is how 6,154 and 18,288 appeared at one meeting.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Tell me about a production incident you handled.

Your answer must be your own story, from [`interview/stories/a-production-incident.md`](../../interview/stories/a-production-incident.md). What a strong answer has, in about two minutes:

- **Situation (10 to 15 seconds):** the system, what people saw, one number. "The revenue report that finance uses for the board pack showed 1.8 times the real revenue, the morning after a release."
- **Task (5 to 10 seconds):** "I was on call for the warehouse, and the release was mine."
- **Action (about 70 seconds), in the order of the response:** how you noticed and checked it was real; how bad you judged it and whom you told first; what took the harm away before you knew the cause, and how long it took; how you found the cause, including a guess that turned out wrong; the fix for good and how you verified it, and what you did about the data already read.
- **Result (about 25 seconds):** time to detect, time to recover, what it reached; what changed (a test, an alert, a runbook step, a release rule); the postmortem; one lesson ("green checks mean the checks someone wrote passed").
- **What makes it strong:** the order (harm first, cause second); communication before people found out; a cause in the system; a change that makes the next one impossible or caught sooner; honest numbers, including a long time to detect if it was long.
- **What makes it weak:** "we" everywhere, a colleague as the cause, a fix that is "I was more careful", no numbers, or a made-up story (follow-up questions find it).
- **If you use this course:** say in the first sentence that it is a project of your own and that the incident was a drill, released on purpose to practice the response; tell only what you did and measured.

#### 2. Tell me about a failure, or the worst mistake you made in production.

- **The shape:** the mistake in one sentence, early, with "I"; what you did the moment you knew (told people, undid it, measured the damage); why the process let one person's slip through; what you changed so that it cannot happen again; what you now do every time.
- **The course's example, told honestly as a drill:** "In a project of my own, I released two revenue reports whose base joined on two of the three columns of a key. Every check passed, and the reports showed 1.8 times the revenue. My mistake was writing tests of the reports' shape and none of their money. I rolled back, dropped the tables the rollback left behind, and released a fix that starts from the fact table, with a test that ties every money report to it; that test failed on my broken code in CI. Now every model I write that reports money gets a reconciliation test, and I review joins for the full key."
- **In a real job, add:** who was affected and how you told them; what it cost; who helped; what the team changed besides you.
- **What makes it strong:** the mistake is yours and clear; the response is fast and honest; the change is to the process, not only to your carefulness.

#### 3. Design the scheduling for a company with a thousand pipelines.

- **Requirements first:** how many pipelines of how many shapes, teams and a platform team, promised times, the size of the work and where it runs, shared sources and their limits, dependencies between teams, how often the past is rebuilt.
- **Estimate:** 1,000 × 6 = 6,000 task instances a night; at 5 minutes each in a 5-hour window, at least 100 slots busy (150 with peaks), more than one machine's 32; 1,000 light files parse in about 2 s, heavy ones would take about 238 s a round against a 30 s interval; 2.19 million `task_instance` rows a year, cleaned with `airflow db clean`.
- **Orchestrator:** Airflow, as Orbit's trial found (a second per arrow against 3.4 s, a backfill 17.8 s against 66.8 s, an alert 0.25 s against 18.6 s); Dagster if the state of every table matters more than speed.
- **Platform:** one shared deployment per environment, split inside: two schedulers, a bundle and a dag-processor per team or group, Celery workers with queues by kind of machine, Kubernetes for tasks that need their own environment; a second deployment only for a hard wall.
- **Description:** a factory per shape reading reviewed configuration; light top level; every task a function of its day; owners, tags, promised times and runbooks written by the factory.
- **Sharing:** pools sized from each source (the partner: 1 to 3 slots); priorities for promised outputs; sensors in reschedule or deferrable mode; backfills through one script with a dry run, a limit of about 10 runs, the source's pool and quiet hours.
- **Knowing on time:** readers of another team's table on its asset, batched; a deadline per promised time; one page per problem to the owning team with escalation and a runbook; the scheduler checked from outside.
- **Changing safely:** slim CI on every change, release from a passed commit, contracts on shared models with breaking changes as errors, write-audit-publish for the warehouse, one definition per number.
- **Cost:** a bill per team from the tags; incremental models where tables grow by history; retire pipelines nobody reads; count pages that needed no action.
- **Trade-off said out loud:** one shared deployment gives shared pools and assets and one upgrade, and puts every team in one failure domain; accepted, with two schedulers and a database with a standby.

#### 4. Should every team have its own Airflow, or should all teams share one?

- **Sharing gives:** pools that protect a source from everyone at once; assets across teams, so team B starts on team A's table; one upgrade; one platform team and one set of dashboards.
- **Sharing costs:** one failure domain (a broken metadata database stops everyone); one upgrade for all, whether a team is ready or not; access between teams must be separated inside (bundles, roles, Airflow 3.2's multi-team mode).
- **The usual answer:** one platform per environment, split inside, and a separate deployment only for a hard wall (data only one team may see, another cloud, another country).
- **What would change your mind:** teams that share no sources and no tables, very different upgrade needs, or a platform team too small to run one large deployment well.

#### 5. Your scheduler is slow: DAG changes take minutes to appear and tasks wait long before they start. What do you look at?

- **Parsing:** the time per file (`airflow dags report`, as 'Airflow: the first DAG' used): a light file read in 22.0 ms, the same file with heavy imports at the top in 476.7 ms. Move imports, queries and network calls into the task functions; generate DAGs with factories; raise `parsing_processes`; give big teams their own dag-processor per bundle.
- **The scheduler's loop:** the time from "scheduled" to "queued" to "started" in `task_instance`; runs that get slower as more run at once (6.02 s alone, 14.28 s with 20 at once); add a second scheduler.
- **Slots and pools:** tasks waiting in `scheduled` because a pool is full or missing (a missing pool stops tasks with no alert); sensors in poke mode holding slots; `parallelism` against the workers really available.
- **The metadata database:** its size and slow queries; `airflow db clean` with a retention.
- **Measure before and after each change**, as every page of this phase did.

<!-- nav:start -->
**Previous:** [177 · A second opinion: Dagster and Prefect](177-a-second-opinion-dagster-and-prefect.md) · **Next:** *Categories into numbers* (planned) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 33 iterations)
<!-- nav:end -->
