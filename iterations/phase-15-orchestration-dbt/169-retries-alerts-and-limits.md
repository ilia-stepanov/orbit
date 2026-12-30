# 169 · Retries, alerts and limits

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** make the failures of the nightly DAG boring. A step that fails tries again by itself, after pauses that grow, but only when another try can help: a file refused by the data rules gives up at once. A person hears about it only when a step gives up, and only wakes up when the morning's report is at stake. A run that is too slow is noticed, a try that hangs is stopped, and a heavy step cannot take every worker. Every one of these is measured on real runs with failures made on purpose, and the page of instructions for whoever is woken at three in the morning is written: [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md).

**You will learn:** what Airflow's `retries`, `retry_delay`, `retry_exponential_backoff` and `max_retry_delay` do, with the formula of the pause, checked against our own pauses; which failures deserve a retry and which do not, and Airflow 3.4's retry policy, which decides from the error itself; why a retry of one task may never see a late file; `execution_timeout` for a try that hangs; Deadline Alerts, the Airflow 3 replacement of SLAs, and three surprises they held; callbacks and notifiers, and why `on_failure_callback` is the right place for an alert; pages and tickets, alert fatigue, on-call and how alerts are routed; how to watch the orchestrator itself, from outside; pools, `pool_slots` and the other concurrency limits, with a measurement; trigger rules (`all_success`, `all_done`, `one_failed`, `none_failed` and the rest), the trap of a cleanup task that turns a failed night green, and teardown tasks; and what goes into a runbook.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Airflow:** the scheduler of 'Airflow: the first DAG'. It reads **DAG files** (Python files that describe **tasks**, steps of work, and the arrows between them), starts a **DAG run** (one run of the whole DAG) every night, and remembers every run and every **task instance** (one task in one run) in its **metadata database**, the PostgreSQL database `airflow`. [`pipelines/airflow.sh`](../../pipelines/airflow.sh) holds its settings and starts and stops it.
- **The nightly DAG:** [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), six tasks for one day of data: `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there? exit code 3 if not), `orders` (load it into the **lake**, our folder of data files), `rides` (a new month of taxi rides, if one came), `check` (the data test over the lake) and `report` (the day's orders and revenue, then the marker file `_SUCCESS`). An **exit code** is the number a program gives back when it ends: 0 = it worked.
- **upstream_failed:** the state Airflow gives a task that never started because a task it needs failed ('A scheduler from scratch').
- **Idempotent:** a job is idempotent when running it twice leaves the same result as running it once ('Idempotency: safe to run twice'). Only an idempotent step may be retried safely.

> **From Olu, engineer on call:** Last week the partner's file came twenty minutes late, the nightly job failed at 2 a.m., and nobody knew until Sam asked at nine where the report was. The week before, my phone rang at 3 a.m. for a broken rides file that could have waited until lunch. I want the job to try again by itself, to wake me only when it has really given up and the report is at stake, and a page that tells me what to do when it does.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Break the nightly job on purpose and watch it recover, give up and alert | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Run for a date: backfill and catchup' and two from 'Airflow: the first DAG', the two pages whose DAG this page makes robust; one from 'When tools fail' (retries for an agent's tools, the same ideas one layer up) and one from 'Threads, processes and async' (the deadline callback of this page runs in an event loop); and two from further back, 'Run it every night: cron' and 'Generators, decorators and context managers', where exit codes and a first `retry` decorator came from. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 169` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **task** is one step of work; a **DAG** is a set of tasks joined by one-way arrows with no loop; a **retry** is running a failed step again.

**1.** *(review: 'Run for a date: backfill and catchup')* The quarter was reloaded from the partner's API (3 requests per second per key) with `--max-active-runs 10`, once with one `pickup` slot (`ORBIT_SOURCE_SLOTS=1`) and once with ten. What happened with ten?

- A. Everything was ten times faster and nothing failed
- B. The partner blocked the key at once, and no day was loaded
- C. 999 requests, 622 of them answered 429 (too many requests); 63 of 90 days, because 27 fetches gave up after 5 attempts; the repair was one slot and `--reprocess-behavior failed`
- D. Exactly the same as with one slot: Airflow ignores the setting

**Your answer:**

**2.** *(review: 'Run for a date: backfill and catchup')* That page named three layers that keep a reload free of duplicates. Which one did it call the one that matters?

- A. Each task replaces its own partition (the day's folder, written under a temporary name and renamed): without it, a task that appends would double the day on the first reprocess
- B. Airflow keeps one run per logical date
- C. The manifest of the landing folder
- D. The marker file `_SUCCESS`

**Your answer:**

**3.** *(review: 'Run for a date: backfill and catchup')* What does a reprocess (`--reprocess-behavior failed` or `completed`) do to the tables `dag_run` and `task_instance` for a day that already has a run?

- A. It clears the old run and runs it again: `dag_run` keeps one row per day, and each task's earlier tries stay in `task_instance` with a growing `try_number` (9 for 1 January after its nine loads)
- B. It adds a second run next to the old one, with a new logical date
- C. It deletes the old run and its tasks from the database
- D. Nothing: a reprocess only prints what it would do

**Your answer:**

**4.** *(review: 'Run for a date: backfill and catchup')* In that page's table of limits, what does the DAG setting `max_active_tasks` count?

- A. The tasks of all DAGs on this Airflow
- B. The runs of the DAG that may run at once
- C. The instances of one task over every run of the DAG
- D. The task instances running at once in each run of the DAG ("in each dag run", says Airflow 3.4.1's description)

**Your answer:**

**5.** *(review: 'Airflow: the first DAG')* On the night Airflow started by itself, `expect` failed with exit code 3. Airflow marked `orders`, `check` and `report` upstream_failed and still ran `rides`. Which trigger rule (the rule that says when a task may start) did that page name for it?

- A. `always`
- B. `all_success`: a task starts when all the tasks it needs have succeeded
- C. `one_failed`
- D. `none_skipped`

**Your answer:**

**6.** *(review: 'Airflow: the first DAG')* `pipelines/airflow.sh status` ends with what the api-server's health page (`/api/v2/monitor/health`) says. What is on it?

- A. The number of rows in the lake
- B. The state of the metadata database and the last heartbeat of each program (scheduler, triggerer, dag-processor) as the database records it, each with a status such as "healthy"
- C. The list of DAG files with their parse times
- D. The password of the web page

**Your answer:**

**7.** *(review: 'Run it every night: cron')* What does the exit code 137 of a step mean, by that page's table?

- A. The command was not found
- B. The step succeeded with warnings
- C. The day's file is missing
- D. The program was killed by signal 9 (`kill -9`): 128 + 9 = 137

**Your answer:**

**8.** *(review: 'Generators, decorators and context managers')* The `retry(times=3, exceptions=(ConnectionError,))` decorator of that page retried a made-up partner service. Which failures did it retry?

- A. Only the kinds named in `exceptions`; "a broken row is as broken on the second try", so other errors went through at once
- B. Every error, three times
- C. None: it only counted them
- D. Only errors that happened after the third call

**Your answer:**

**9.** *(review: 'When tools fail')* That page warned against retrying in two layers at once. What happens when our code retries a tool 3 times and the model then asks for the same call twice more?

- A. The two layers cancel out
- B. The model's retries are ignored
- C. The tool is called 5 times at most
- D. The attempts multiply: a broken search is hit up to 9 times for one question; retry in one layer only

**Your answer:**

**10.** *(review: 'Threads, processes and async')* A blocking call (`time.sleep()`, the ordinary `httpx.get()`) inside `async def` froze the event loop (the part of asyncio that switches between tasks). What fix did that page measure?

- A. Removing `async` from the whole program
- B. Adding more event loops
- C. `await asyncio.to_thread(...)`: the blocking call runs in a thread, and the event loop goes on with other tasks
- D. A larger `time.sleep()`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What should happen when a step fails at night, how Airflow retries and with which pauses, which failures deserve a retry, time limits and late runs, who is told and how, how to watch Airflow itself, limits that keep one job from taking every worker, trigger rules, and the runbook. Every new word is explained the first time it appears. Every number comes from runs on this server with Airflow 3.4.1, with failures made on purpose; the commands are in the practice.

### 1. What should happen at 3 a.m.

Think of a smoke alarm. One that stays silent in a fire is useless. One that shrieks every time you make toast is worse than useless: after a week, someone takes its battery out. A good alarm ignores the toast and wakes the house for a fire. Alerts for pipelines work the same way, and the name for the toast problem is **alert fatigue**: so many alerts that the person on call stops reading them, and misses the one that mattered.

So the nightly job's answer to "a step failed at 3 a.m." is a chain, and a person is only its last link:

1. **The step tries again by itself** (a **retry**), after a pause, a few times. Most night failures pass: a source that was busy, a file that came late, a network that hiccuped.
2. **Some failures give up at once**, because trying again cannot help: a file that breaks the data rules is as broken on the fourth try.
3. **When a step gives up, an alert goes out.** An **alert** is a message to a person that something needs them. It says what failed, for which day, why, and where the instructions are.
4. **The alert is routed by urgency.** A **page** wakes the person **on call** (the one whose turn it is to answer alerts, at night too; the word comes from the pagers, small radio receivers that beeped); a **ticket** waits for working hours.
5. **The person follows the runbook**, the page of instructions for each kind of alert, and does not have to think from scratch half asleep.

Olu's two stories are the two failures of a bad chain: a late file that nobody retried and nobody was told about, and a page for something that could wait. The rest of this page builds each link, and measures it.

### 2. Retries, and the pause between them

Airflow gives every task four settings for retries. We set them once for the whole DAG, in `default_args` (settings handed to every task of the DAG unless a task sets its own), from [`src/orbit/pipelines/nightly_policy.py`](../../src/orbit/pipelines/nightly_policy.py):

```python
retry_settings = {  # a part of what task_defaults() returns, with the real values
    "retries": 3,  # up to 3 more tries after the first (this page gave expect 5)
    "retry_delay": timedelta(minutes=5),  # the first pause
    "retry_exponential_backoff": 2.0,  # each pause about twice the one before
    "max_retry_delay": timedelta(hours=1),  # but never longer than this
}
```

A pause that doubles each time is called **exponential backoff**. It gives a passing problem time to pass, and it stops a struggling source from being hammered: one more try after 5 minutes, then 10, then 20. In Airflow 3.4.1 `retry_exponential_backoff` is a number, the multiplier: its description says "Set to 0 to disable (constant delay). Set to 2.0 for standard exponential backoff (delay doubles with each retry)".

**The formula.** We read it in Airflow's own code (`_compute_retry_deadline` in `airflow/models/taskinstance.py`). After try number n fails, the pause is:

```
low   = retry_delay × multiplierⁿ⁻¹
pause = min( max_retry_delay,  low + (a fixed number from the task's name and date) mod low )
```

Read it out loud: "the lowest pause is the first pause times the multiplier to the power n minus one; Airflow adds a part between zero and that lowest pause, which comes from a hash of the DAG's name, the task's name, the run's date and the try, and then cuts the result at the cap". A **hash** is a fixed-size number computed from text: the same text always gives the same number. So the pause after try n is somewhere between `low` and twice `low`, always the same for the same task, run and try (Airflow's comment: "deterministic per task instance"), and different for different tasks. That spread is **jitter**: it keeps a hundred tasks that failed together from all coming back at the same second, the reason 'A client that survives errors' gave for its own jitter.

A worked example with the real settings: after try 1, low = 5 min × 2⁰ = 5 min, so the pause is 5 to 10 minutes; after try 2, low = 5 × 2¹ = 10 min, pause 10 to 20; after try 3, 20 to 40; after try 4 (only `expect`, with its 5 retries, had one), low = 40 min, so 40 to 80 minutes, cut to 60 by the cap.

**Checked on real runs.** The same settings, shortened for the measurement: `ORBIT_RETRY_DELAY=4` seconds and `ORBIT_MAX_RETRY_DELAY=60` (environment variables that [`nightly_policy.settings()`](../../src/orbit/pipelines/nightly_policy.py) reads; the defaults are the real 300 and 3,600). The first run was the night the scheduler started by itself after the unpause: its day had no file, so `expect` failed six times (its 5 retries), and the waits between tries, from the table `task_instance`, were:

| After try | The formula's range (4 s first pause) | Waited (end of one try to start of the next) |
|---|---|---|
| 1 | 4 to 8 s | 7.1 s |
| 2 | 8 to 16 s | 11.0 s |
| 3 | 16 to 32 s | 16.8 s |
| 4 | 32 to 64 s | 56.9 s |
| 5 | 64 to 128 s, cut at 60 s | 60 s (Airflow's `retry_at` = the end of try 5 + exactly 60.000 s) |

Every wait fell in its range; the one after try 5 shows the cap. Each wait includes up to a second of the scheduler noticing that the pause is over ('Airflow: the first DAG' measured about a second per arrow).

**A flaky step that recovers.** Then we made `orders` fail its first two tries on purpose (a **fault injection**: breaking something in a controlled way to see what happens), with a file `faults.toml` in the data folder that [`orbit.pipelines.failures`](../../src/orbit/pipelines/failures.py) reads, on five days:

```toml
[orders]
fail_tries = 2     # tries 1 and 2 fail with exit code 1; try 3 runs normally
code = 1
days = ["2018-08-01", "2018-08-02", "2018-08-03", "2018-08-04", "2018-08-05"]
```

All five runs ended `success`, with three tries of `orders` each (`uv run python -m orbit.pipelines.failures recoveries --task orders --last 5`): a median wait of 4.9 s after try 1 (4.1 to 5.1) and 10.0 s after try 2 (9.8 to 10.1), and a median of **15.7 s** from the end of the first failed try to the end of the try that worked. With the real settings that is between 15 and 30 minutes. Nobody was told: each failed try wrote a line into `data/logs/alerts.jsonl` and sent nothing.

**Two rules for retries.** First, retry only a step that is idempotent: a retry runs the whole step again, so a step that appends rows would add them twice; ours replace their day ('Idempotency: safe to run twice'). Second, count the layers. The partner's API client already makes up to 5 attempts with its own backoff ('Get data from an API'); with 4 tries of `pickup` in Airflow, one bad night can send up to 4 × 5 = 20 rounds of requests. That is the multiplication of 'When tools fail', and acceptable here only because Airflow's pauses are minutes long and the client's are seconds.

### 3. Which failures deserve a retry

A retry helps a **transient** failure (one that may pass by itself) and wastes time on a **permanent** one (it comes back every time). For the nightly job, the step and its exit code say which, and [`failures.decide()`](../../src/orbit/pipelines/failures.py) holds the table:

| Step, exit code | What it means | Verdict |
|---|---|---|
| `orders`, 4 | the day's file was refused as a whole by the data rules (more than 10% broken rows, a wrong header) | **give up at once** |
| `check`, 1 | the data test found a problem in the lake | **give up at once** |
| `expect`, 3 | the day's file has not come yet | retry: the partner may still send it |
| any step, below 0 | the program was killed by a signal (`-9` in Python is the 137 of 'Run it every night: cron') | retry |
| any other code | a busy source, the network, a full disk, an unknown crash | retry: capped, so a failure that does not pass still ends with an alert |

Before this page the orders step ended with 1 for every failure, refused or not. It now asks for its own code: `orders_pipeline run ... --refused-exit-code 4` (a new option; without it the old 1 stays, so `nightly.sh` and every earlier page behave as before), and `nightly_steps.EXIT_REFUSED = 4`.

**How Airflow learns the verdict.** Airflow 3.4.1 has a **retry policy**: an object given to a task as `retry_policy=`, which Airflow asks, in the worker, after each failed try: "here is the error, what now?". Its docstring: it "evaluates the actual exception at failure time and returns a RetryDecision that can override the retry/fail decision and the retry delay". Ours, `NightlyRetryPolicy`, reads the exit code from our error `StepFailed` and answers `RetryDecision.fail(reason)` (give up now, even with retries left) or `RetryDecision.retry(reason)` (try again after the usual pause; a policy "can fail a task earlier but cannot extend past the configured maximum"). The reason is stored in the column `retry_reason` of `task_instance`, so the table of tries says why each try ended. The older way, still valid, is to raise `AirflowFailException` from the task: the policy's own note says that `AirflowFailException` and `AirflowSensorTimeout` "always fail the task immediately"; the policy keeps that decision in one table instead of inside every task.

Measured on the real refused day of 'Run for a date: backfill and catchup', 1 January 2018: `orders` started at 07:54:20.192, failed after 0.24 s, and the alert "orders gave up after 1 of 4 tries" was posted at 20.437, **a quarter of a second after the start**, with 3 retries unused. Without the policy, with the real settings, the same answer would have come after three useless retries and pauses of at least 5 + 10 + 20 = 35 minutes (at most 70, by the formula): 35 minutes later, for nothing.

**A third verdict: skip.** A task that finds nothing to do is neither a success nor a failure. `rides` with no new month of rides now raises `AirflowSkipException`, and the web page shows it **skipped** (pink) instead of a green square that did nothing. A skipped task counts as fine for the run.

(The policy has one more answer, `RetryAction.RESCHEDULE`, made for "a system outside Airflow ... not being ready yet": run the task again later without using a retry. Waiting properly for a file that comes at an unknown time is the subject of 'Passing data and waiting for events'.)

### 4. A retry runs only the failed task

Here is a trap we met in our own DAG. On the late night of Olu's ticket, `pickup` ran at 02:00, found no file of the day in the landing folder, and **succeeded** (there was nothing to move). `expect` failed with exit code 3. Its retries run **only `expect`**, never `pickup` again: so a file that the partner uploads at 02:20 lands in the landing folder, and every retry of `expect` looks in the drop folder and fails again. Retries alone would never have saved that night. (`nightly.sh` under cron had no such problem: its second run at 04:00 started the whole script again, pickup included.)

The fix of this page was one rule in the DAG's `run_step()`: **the retry of `expect` picks up again first**. Two pickups must never move the same files at the same moment, so `pickup` now runs under a lock, `nightly_steps.pickup_lock()`: a file in the logs folder locked with `flock`, the tool of `nightly.sh`'s run lock; the second pickup waits for the first.

Measured, with a day whose file was not uploaded (30 June 2018): `expect` failed its tries 1 and 2 (waits 5.4 s); we uploaded the file at 07:54:32.7, after try 2; try 3 started 12.2 s later, picked the file up, and succeeded; `orders`, `check` and `report` followed, and the run ended `success`. Nobody was paged.

A later page, 'Passing data and waiting for events', measured this way of waiting against others and turned `expect` into a **sensor** (a task made for waiting: it checks every few minutes, for at most a few hours, without counting each check as a failed try). The rule of this part stays: every check of the sensor picks up again first, under the same lock. The code you run in the practice is that later version; the retries measured on this page are what it replaced.

### 5. A try that hangs, and a run that is late

**A time limit for each try.** A step can also fail by never ending: a source that accepts the connection and never answers. `execution_timeout` is the longest one try may run; then Airflow stops it with `AirflowTaskTimeout`, and the try counts as failed (and is retried like any other). Ours is 30 minutes (`ORBIT_TASK_TIMEOUT`); the nightly steps take under a second each. Measured with a limit of 20 s and a `check` made to wait 40 s, twice: every try was stopped at **20.13 to 20.16 s**, three retries followed (waits 5.3, 11.5 and 21.6 s the first time, 5.6, 11.6 and 21.8 s the second), and after the fourth try one page said "check gave up after 4 of 4 tries, day 2018-08-12: the try ran longer than its time limit (execution_timeout) and was stopped", with the runbook section for a step that is too slow.

**A deadline for the whole run.** Olu's real question is different: "was the report there by morning?". A run can be late without any try hanging: four retries of 20 minutes, or a run waiting behind another. Airflow 2 had **SLAs** (service level agreements: a promised time, such as "the report by 06:00") for this, with `sla=` and `sla_miss_callback`. Airflow 3.0 removed them; its upgrade guide says: "SLAs: Deprecated and removed; replaced with Deadline Alerts." A **Deadline Alert** is a time by which a run must have finished, counted from a reference moment, and a function to call if it has not. Its page warns that Deadline Alerts "are new in Airflow 3.1 and should be considered experimental". The references in 3.4.1: when the run was queued (`DAGRUN_QUEUED_AT`), its logical date (`DAGRUN_LOGICAL_DATE`), a fixed moment, or the average time of recent runs. The callback is either an `AsyncCallback`, run by the **triggerer** (the Airflow program that waits for events), or a `SyncCallback`, run by the executor like a task.

Ours (`nightly_policy.run_deadline()`): finished **4 hours after the run was queued** (02:00 + 4 h = 06:00 on the shop's clock), else `deadline_missed()` runs in the triggerer and posts a page. Why not the logical date: a backfill run of 2018 would be "late" before it started.

Measured with a deadline of 30 s and two steps made to wait 15 s each (`ORBIT_RUN_DEADLINE=30`, three runs one after the other): the runs took 39.45, 35.90 and 35.54 s, and each alert came **2.35 s** (median; 2.16 to 2.47) after its deadline, while the run was still going. A normal run (6.31 s) gave no alert. And three surprises, which the theory did not tell us:

- **The queue counts.** Three runs started together waited for each other (one run at a time); the second and third got their alerts while still in `queued`, before their first task. Late is late, whatever the reason: the runbook says to look at the run before.
- **A failed run is late too.** Airflow removes the deadline only of a run that **succeeded** in time; its code says so ("This should only be used to remove deadlines which are associated with successful events"). Our failed runs of the morning all got a deadline alert 10 minutes later. Their tasks had already paged, so `deadline_missed()` now looks at the run's state and only writes a line for a failed run: one page per problem.
- **The callback runs in the triggerer**, one loop that waits for many things at once. Writing a file and posting over the network would block that loop, so the callback hands them to a thread with `asyncio.to_thread`, the fix of 'Threads, processes and async'. And after a change to the callback, the triggerer must be restarted (its docs: "The Triggerer will need to be restarted when a callback is added or changed").

### 6. Who is told: callbacks, pages and tickets

Airflow calls a **callback** (a function you hand it) when something happens to a task: `on_retry_callback` when a try failed and another one is coming; `on_failure_callback` when the task has failed for good; also `on_success_callback`, `on_execute_callback` and `on_skipped_callback`. In Airflow 3 the task callbacks run in the worker, right after the try ("Callback functions are executed after tasks are completed", says the callbacks page). A **notifier** is Airflow's class for "send a message" (`airflow.sdk.BaseNotifier`), and an instance of one can be a callback. Ours, `OnCallNotifier`, is used twice:

- `on_retry_callback=OnCallNotifier("retry")`: writes one line into `data/logs/alerts.jsonl`, marked `info`, and tells nobody.
- `on_failure_callback=OnCallNotifier("gave_up")`: writes the line and posts it to the address in `ORBIT_ALERT_URL`, a **webhook** (an address on a web server that accepts a message sent by another program).

On a real team, `ORBIT_ALERT_URL` would point at an alerting service (PagerDuty, Opsgenie, a chat channel), which rings the phone of whoever is on call. Nothing on this page leaves the server: `uv run python -m orbit.pipelines.failures receive` is a stand-in receiver that writes what it gets into a file.

**Measured: one alert per give-up, none for retries or for the tasks below.** On the night with no file, `expect` failed 6 times; the file got 5 `retry` lines, and the receiver got exactly one message, after the sixth try:

```
[PAGE] nightly: expect gave up after 6 of 6 tries, day 2026-12-29: the day's file has not come yet; the partner may still send it. Runbook: docs/runbooks/nightly.md#expect-the-file-has-not-come
```

`orders`, `check` and `report` became upstream_failed, and sent nothing: the scheduler sets that state without running them, so no callback fires. One problem, one page. (With the sensor of 'Passing data and waiting for events', the same night still ends with one page, `expect gave up after 1 of 4 tries ... the day's file has not come within the wait`: the sensor's checks are not tries, and its time limit is never retried. Practice step 3 shows it.)

**Page or ticket.** `failures.urgency()` decides from the DAG itself: a failure that holds back `report` (the task itself or any task above it) leaves the morning without its numbers, so it is a **page**; a failure of `rides`, which nothing needs, is a **ticket**. Measured with a broken month of rides: `rides` failed 4 tries (waits 7.1, 11.5, 25.3 s) and sent one message, `[TICKET] nightly: rides gave up after 4 of 4 tries`; the report of 6 August had been written 40 s earlier (372 orders, 430 items, R$ 65,860.42), and the run ended `failed`. That last word is a decision of this page (part 9): the run is red because something needs a person, and the alert says it can wait for daylight.

**On call, and how alerts are routed.** Being **on call** means carrying the phone for a week: answering pages at any hour, following the runbook, and handing over to the next person with notes. Routing rules decide who gets which alert:

- **by urgency**: pages to the person on call now, tickets to the team's queue for the morning;
- **by owner**: an alert of the nightly job goes to the data team's rotation, not to everyone;
- **by escalation**: an alerting service rings the **primary** (first) person; if nobody acknowledges within, say, 15 minutes, it rings the **secondary**, then a manager. An unanswered page must never die quietly.

What an alert must say, so that the person can act: what failed, for which day, why (the reason from the policy), how many tries were spent, and the link to the runbook section. Ours does all five in one line, readable on a phone.

### 7. Watching the orchestrator itself

Every alert above is sent by Airflow. If the scheduler dies, there are no failed tasks, no callbacks, no deadlines: the night is silent, and silence looks like success. A system that alerts cannot report its own death, so something **outside** it must watch it.

- **The health page.** The api-server's `/api/v2/monitor/health` reports the metadata database and the last **heartbeat** (a regular "I am alive" written to the database) of the scheduler, the triggerer and the dag-processor, each `healthy` or `unhealthy`. The scheduler is unhealthy when its last heartbeat is older than `scheduler_health_check_threshold` (30 s by default; it beats every `scheduler_heartbeat_sec`, 5 s).
- **A check from outside.** `uv run python -m orbit.pipelines.failures health --url http://127.0.0.1:8080` reads that page and sends a page if a part is not healthy, or if the api-server does not answer at all. It belongs on another machine, run by a timer every few minutes. The reverse version is a **dead man's switch**: Airflow pings an outside service every few minutes, and the service alerts when the pings stop.
- **Metrics.** Airflow can send numbers to a metrics system (StatsD or OpenTelemetry, switched on with `[metrics] statsd_on` or `otel_on`; both are off here): `scheduler_heartbeat`, `dag_processing.import_errors` ("Number of errors from trying to parse Dag files"), `ti_failures`, `dagrun.duration.success` and `.failed`, `pool.open_slots` and `pool.starving_tasks` ("Number of starving tasks in the pool"), `deadline_alerts.deadline_missed`. Graphs of these show the slow trends that no single alert catches: runs that get a little longer every week, a pool that is always full.

Measured: we killed only the scheduler with `kill -9` (signal 9, the way a crash or an out-of-memory kill ends a program, with no time to say goodbye) and ran the check every two seconds or so. Its last heartbeat was 5.8 s before the kill. The check said `scheduler unhealthy` **24.5 s after the kill**, which is 30.3 s after the last heartbeat (the 30 s threshold), and posted `[PAGE] nightly: Airflow is not healthy: scheduler (unhealthy)`. The triggerer and the dag-processor stayed healthy. `pipelines/airflow.sh start` (it starts only the programs that are stopped) brought the scheduler back, healthy 8 s later. So the worst case is about 35 s plus the time between two checks: with a check every 5 minutes, a dead scheduler pages within about 6 minutes, long before anyone would ask where the report is.

### 8. Limits: a heavy job cannot take every worker

'Run for a date: backfill and catchup' listed Airflow's limits, from the widest to the narrowest: `parallelism` (32 task instances on this Airflow), `max_active_runs` (runs of a DAG at once; a backfill has its own), `max_active_tasks` (task instances at once in each run, 16 by default), `max_active_tis_per_dag` (instances of one task over every run; our `pickup` has 1) and **pools**. A **pool** is a named number of **slots**, shared by every DAG; a task given `pool="orbit_lake"` runs only when it gets a slot, and waits in `scheduled` otherwise. Airflow's page: "Airflow pools can be used to limit the execution parallelism on arbitrary sets of tasks." Every task without a pool takes a slot of `default_pool`, "initialized with 128 slots". A heavy task can take more than one slot with `pool_slots=2`; when slots free up, waiting tasks get them by their `priority_weight`.

What a pool adds over the other limits: it is **shared across DAGs** and set **in the database, without changing code**. When Kenji's training DAG starts reading the lake too, its tasks join the same pool, and the lake never has more than N readers and writers, whatever runs at the same time. Our `orders` and `check`, the tasks that read and write the lake, take one slot each of `orbit_lake`; `pipelines/airflow.sh init` creates it with `ORBIT_LAKE_SLOTS` slots, 4 by default (`airflow pools set orbit_lake 4 "..."`; running init again resizes it).

**Measured.** A backfill of July 2018 (31 days) with `--max-active-runs 10`, with `orders` and `check` each made 3 s heavier by a fault (in real life: a big day, a slow disk), three times for each size of the pool (`uv run python -m orbit.pipelines.backfill report`, which now also prints the busiest moment of `orders` + `check` from `task_instance`, the method of that page's `PEAKS_SQL`):

| Slots of `orbit_lake` | Backfill, first start to last end | One run, start to end | `orders` + `check` running at once, at most | `orders` and `check`, from scheduled to started |
|---|---|---|---|---|
| 128 (no real limit) | 53.60 s | 13.35 s | 8 | 0.14 s |
| 4 (our default) | 74.04 s | 22.18 s | 4 | 2.80 s |
| 2 | 136.40 s | 38.94 s | 2 | 11.43 s |

Medians of three backfills each (for example 53.98, 53.60 and 53.11 s for 128 slots); all 279 runs ended `success`.

Read the table one column at a time. The pool did its job: the busiest moment never had more lake tasks than slots. 8 with 128 slots is the most that ten runs ever asked for, because `pickup` lets one run in at a time, so the runs reach the lake one after another. The price is waiting: a task without a slot waited in `scheduled`, so each run took longer and so did the whole backfill (74 s and 136 s instead of 54 s). Here the "heavy" work was a pause, so 8 at once cost the lake nothing; on a real disk or database, eight writers at once can be slower than four, or knock it over, and the pool is what protects it. So a pool is not a speed-up: it is a guard for a shared resource, and its size is a choice between that resource's comfort and the backfill's time. The nightly run never notices it: its `orders` and `check` run one after the other, one slot at a time. We kept 4: half of what ten runs ask for, room for a second DAG, and a July backfill in about a minute and a quarter. (A first try without the 3 s faults showed no difference at all: at most 4 lake tasks at once with 4 slots and with 128, because tasks of half a second hardly overlap. A limit only shows when the work under it is long enough.)

**A missing pool is a silent trap.** We deleted the pool and started a run: `orders` sat in `scheduled`, never started, and failed nothing, so nothing alerted. The only trace was a line in the scheduler's log, "Tasks using non-existent pool 'orbit_lake' will not be scheduled", once a second. When the pool came back, the run went on and ended green. So `pipelines/airflow.sh start` now creates the pool too, if it is missing (and leaves the size of one that exists alone). On a real team, pools are created by the same code that deploys Airflow, never by hand.

### 9. Trigger rules: when may a task start?

A task's **trigger rule** says when it may start, from the final states of the tasks it needs (its **upstream** tasks). Airflow 3.4.1 has thirteen; the ones you meet most:

| Trigger rule | The task starts when its upstream tasks are all finished and... | Typical use |
|---|---|---|
| `all_success` (the default) | all succeeded | normal steps: never work on a missing input |
| `all_failed` | all failed | a fallback path |
| `all_done` | (any state) | a cleanup that must run whatever happened |
| `one_failed` | at least one failed (it may start before the others finish) | an alert task, an early stop |
| `one_success` | at least one succeeded (may start early) | the first of several sources that answers |
| `none_failed` | none failed: they succeeded or were skipped | the step after a branch, where one path is skipped |
| `none_failed_min_one_success` | none failed, and at least one succeeded | joining branches |
| `always` | (no condition at all) | rarely right |

The others are `all_done_min_one_success`, `all_done_setup_success`, `one_done`, `none_skipped` and `all_skipped`.

**The trap of a cleanup task.** How does Airflow decide that a run failed? It looks at the **leaves** (the tasks nothing needs): failed or upstream_failed leaf, failed run. Add a cleanup task with `all_done` at the end of a chain, and it becomes the leaf, it succeeds after any failure, and the run turns green. We ran it: a tiny DAG in [`labs/169-retries-alerts-and-limits/trigger_rules_demo.py`](../../labs/169-retries-alerts-and-limits/trigger_rules_demo.py), where `load` always fails, with `report` (`all_success`) and `cleanup` (`all_done`) after it, an `alert` (`one_failed`) and a `fallback` (`all_failed`) followed by `after_fallback` (`none_failed`). With `airflow dags test`, both versions gave the same task states: `load` failed, `report` upstream_failed, `cleanup`, `alert`, `fallback` and `after_fallback` success. But the plain version ended **`state=success`**: a failed load, a green night. The second version marks `cleanup` as a **teardown** task (`cleanup.as_teardown()`), a cleaning task that Airflow leaves out when it decides the run's state; it ended **`state=failed`**, and `dags test` exited with 1. A failure-tolerant task at the end of a DAG must be a teardown, or the failure disappears from the grid.

**Our decision for the nightly DAG.** Every task keeps `all_success`: a step must never work on the output of a failed one (a report over half a day is worse than no report). `report` does not need `rides`, so a broken month of rides never holds the report back: it is written, and the run is still `failed`. We considered making the run green in that case and rejected it: the grid must show that something needs a person, and the urgency of the alert, a ticket, tells the person on call that it can wait. We added no seventh task: an alert task with `one_failed` would duplicate the callbacks, which already alert exactly once per give-up; and the tasks clean up after themselves (temporary files are renamed or removed by the next run of the day).

### 10. The runbook

A **runbook** is the page of instructions for each kind of alert, written in daylight for someone who is woken at night. Ours is [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md), and every alert links to its section. What goes into one:

- **What happens before anyone is woken** (retries, give-ups, time limits), so that the reader knows the alert is real.
- **How to read the alert**, word by word: page or ticket, task, tries, day, reason.
- **The first five minutes**, the same for every alert: acknowledge (so that the alerting service stops ringing the next person), open Airflow's web page, read the task's log, and the terminal commands that show the same (`pipelines/airflow.sh status`, `failures alerts`, `failures tries`, `airflow_setup runs`).
- **One section per kind of failure**, named in the alert: what it means, what to check, what to do, and what never to do at night (change the 10% rule, edit the lake by hand, change code).
- **How to run one day again** safely: `pipelines/airflow.sh backfill DAY DAY --reprocess-behavior failed` (the command of 'Run for a date: backfill and catchup', with the day twice), or *Clear* on the web page; safe because every step is idempotent.
- **When to wake someone else**: the partner for a missing file, Maya for a decision about data, Sam when the report will be late, the second person on call for a crash or an Airflow that will not start.
- **After the night**: five lines in the incident log, and a rule that an alert that needed no action is a bug of the alerting.

### Key terms

| Term | Meaning |
|---|---|
| **Retry** | Running a failed task again after a pause; `retries` = how many times after the first try |
| **Exponential backoff** | Each pause about twice the one before, up to a cap (`retry_exponential_backoff=2.0`, `max_retry_delay`) |
| **Jitter** | A spread added to each pause so that tasks that failed together do not come back together; in Airflow, a fixed amount from a hash of the task, run and try |
| **Transient and permanent failure** | One that may pass by itself (a busy source, a late file) and one that comes back every time (a refused file) |
| **Retry policy** | Airflow 3.4's object that decides from the error itself whether a failed try is retried, given up, or rescheduled |
| **execution_timeout** | The longest one try of a task may run; then Airflow stops it and the try fails |
| **SLA** | Service level agreement: a promised time ("the report by 06:00"); Airflow 2's `sla=` feature, removed in Airflow 3 |
| **Deadline Alert** | Airflow 3's replacement of SLAs: a time by which a run must have finished, counted from a reference, and a callback if it has not |
| **Alert** | A message to a person that something needs them: what failed, which day, why, the runbook section |
| **Page and ticket** | An alert that wakes the person on call now / one that waits for working hours |
| **Alert fatigue** | So many alerts that people stop reading them and miss the one that matters |
| **Callback** | A function Airflow calls when something happens to a task: on_failure_callback, on_retry_callback, ... |
| **Notifier** | Airflow's class for sending a message (`BaseNotifier`); an instance can be a callback |
| **On call** | Taking turns to answer alerts at any hour, with a primary and a secondary person and an escalation policy |
| **Pool** | A named number of slots shared by every DAG; a task in a pool runs only when it gets a slot |
| **Concurrency limit** | A cap on how many things run at once: parallelism, max_active_runs, max_active_tasks, max_active_tis_per_dag, pools |
| **Trigger rule** | When a task may start, from the states of its upstream tasks: all_success, all_done, one_failed, none_failed, ... |
| **Teardown task** | A cleaning task that runs after the work even when it failed, and is left out of the run's state |
| **Runbook** | The page of instructions for each kind of alert: what it means, what to check, what to do, whom to wake |
| **Dead man's switch** | An outside check that alerts when the regular "I am alive" signals of a system stop |

### Common mistakes

- Retrying everything the same way: a refused file retried three times pages 35 to 70 minutes late, for nothing. Decide per failure.
- Retrying a step that is not idempotent: each retry adds the rows again.
- Retrying one task and expecting the tasks above it to run again: they do not; our `expect` had to pick up again itself.
- Alerting on every failed try: alert fatigue. Write retries down; page on give-ups.
- Paging for everything: a broken month of rides at 3 a.m. is a ticket, not a page.
- An `all_done` cleanup task as the last task of a DAG: the run turns green after a failure. Make it a teardown.
- A deadline counted from the logical date in a DAG that runs backfills: every backfill run is "late" at once.
- Forgetting that a deadline counts the time in the queue, and that a failed run misses its deadline too.
- Alerting only from inside the orchestrator: when the scheduler dies, nothing alerts. Check its health from outside.
- A limit on runs when the real resource is shared by several DAGs: use a pool, and size it from a measurement.
- Creating a pool by hand: on a new Airflow it is missing, and its tasks wait in `scheduled` forever, without an alert. Create pools in the code that sets Airflow up.

### Read more

- Airflow documentation, [*Upgrading to Airflow 3*](https://airflow.apache.org/docs/apache-airflow/stable/installation/upgrading_to_airflow3.html): SLAs removed and replaced with Deadline Alerts. All Airflow pages linked here are for version 3.4.1, the one installed.
- Airflow documentation, [*Deadline Alerts*](https://airflow.apache.org/docs/apache-airflow/stable/howto/deadline-alerts.html): references, intervals, AsyncCallback and SyncCallback.
- Airflow documentation, [*Callbacks*](https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/logging-monitoring/callbacks.html): the five kinds of callback, and notifiers as callbacks.
- Airflow documentation, [*Pools*](https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/pools.html): slots, `default_pool`, `pool_slots`, priority weights.
- Airflow documentation, [*Metric Descriptions*](https://airflow.apache.org/docs/apache-airflow/stable/administration-and-deployment/logging-monitoring/metrics.html): StatsD and OpenTelemetry, and every metric named in part 7.
- Google, *Site Reliability Engineering* (2016), the chapter [*Being On-Call*](https://sre.google/sre-book/being-on-call/): how a team shares the pager without burning out.
- Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018, an essay on Medium), the essay of this phase: tasks that are pure functions of their day can be retried and rerun without fear, which is what this page relies on.

## Practice

Everything runs in two **terminals** (text windows where you type commands), both in the project folder: `cd ~/orbit`. No graphics card is needed. Airflow's tables are in its own database `airflow`; the shop's database `orbit` is not touched. The nights of this practice use a practice folder, `/tmp/orbit-169`, so your `data/` folder keeps its lake.

What is new in the project (read the tops of the files; each one explains itself):

- [`src/orbit/pipelines/failures.py`](../../src/orbit/pipelines/failures.py): retry or give up (`decide`), page or ticket (`urgency`), faults for practice (`faults.toml`), alerts (`send`, into `data/logs/alerts.jsonl` and to `ORBIT_ALERT_URL`), a stand-in receiver (`receive`), the tries of a run (`tries`, `recoveries`) and the health check (`health`). It needs no Airflow.
- [`src/orbit/pipelines/nightly_policy.py`](../../src/orbit/pipelines/nightly_policy.py): the same rules in Airflow's terms: the settings, `NightlyRetryPolicy`, `OnCallNotifier`, `deadline_missed()`, `task_defaults()`, `run_deadline()`.
- [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py): `default_args` and `deadline` from those, the pool `orbit_lake` for `orders` and `check`, `rides` skipped when there is nothing to do. This page also gave `expect` 5 retries that pick up again first; in the file you read now, `expect` is already the sensor of 'Passing data and waiting for events' (theory part 4), which picks up again before every check. [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py): `EXIT_REFUSED`, the pickup lock. [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py): `run --refused-exit-code`.
- [`pipelines/airflow.sh`](../../pipelines/airflow.sh): `init` creates the pool; the new settings are listed at its top. [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md): the runbook.

### 1. A receiver, short pauses, and Airflow (2 min)

In the **second terminal**, start the stand-in for the alerting service. It prints every alert it receives, and keeps them in a file:

```bash
uv run python -m orbit.pipelines.failures receive --port 8086 --out /tmp/orbit-169/received.jsonl
```

In the **first terminal**, play the partner (upload the files of the days you will use: July 2018 for the pool, 1 to 5 August for a flaky step, 1 January for a refused file, and 10 August for the night that the scheduler starts by itself when you unpause the DAG: with `ORBIT_TODAY=2018-08-11`, "pretend today is 11 August", that night is for the day before), then restart Airflow with pauses of seconds instead of minutes, a short wait for `expect` (a check every 10 s for at most 150 s, instead of every 5 minutes for 3 hours: `expect` is the sensor of a later page, 'Passing data and waiting for events'), and the receiver as the alert address. These are **environment variables** (named values a program inherits from the terminal that starts it); Airflow's programs pass them on to every task:

```bash
export ORBIT_DATA=/tmp/orbit-169 ORBIT_TODAY=2018-08-11
for day in 2018-01-01 $(seq -f "2018-07-%02g" 1 31) $(seq -f "2018-08-%02g" 1 5) 2018-08-10; do
    uv run python -m orbit.pipelines.landing upload $day --landing $ORBIT_DATA/landing/orders
done
export ORBIT_ALERT_URL=http://127.0.0.1:8086/alerts
export ORBIT_RETRY_DELAY=4 ORBIT_MAX_RETRY_DELAY=60 ORBIT_RUN_DEADLINE=600
export ORBIT_WAIT_POKE=10 ORBIT_WAIT_TIMEOUT=150
pipelines/airflow.sh stop
pipelines/airflow.sh init        # again: it creates the pool orbit_lake (4 slots), or resizes it
pipelines/airflow.sh start
pipelines/airflow.sh dags unpause nightly
```

The DAG's settings are read when Airflow reads the file, so restart Airflow whenever you change one of these variables. Check that the classification works without Airflow:

```bash
uv run python -m orbit.pipelines.failures classify orders 4
uv run python -m orbit.pipelines.failures classify expect 3
```

The first says `give up: the day's file was refused by the data rules ...` and `urgency if it gives up: page`; the second says `retry: the day's file has not come yet; the partner may still send it` (the sensor `expect` acts on the same verdict without spending a retry: exit code 3 means "not yet, check again later").

### 2. A flaky step recovers, quietly (2 min)

Make `orders` fail its first two tries on the five August days, and start five runs:

```bash
cat > $ORBIT_DATA/faults.toml <<'EOF'
[orders]
fail_tries = 2
code = 1
days = ["2018-08-01", "2018-08-02", "2018-08-03", "2018-08-04", "2018-08-05"]
EOF
for d in 01 02 03 04 05; do pipelines/airflow.sh dags trigger nightly -c "{\"day\": \"2018-08-$d\"}"; done
```

On the web page (<http://127.0.0.1:8080>, the DAG `nightly`, the grid) the `orders` square of each run turns yellow (up for retry) twice, then green. When all five are done (about two and a half minutes):

```bash
uv run python -m orbit.pipelines.failures recoveries --task orders --last 5
uv run python -m orbit.pipelines.failures alerts --last 4
rm $ORBIT_DATA/faults.toml
```

Ours: three tries per run, median waits 4.9 s and 10.0 s, recovered after 15.7 s (theory part 2). `alerts` shows `[INFO] ... failed try 2, will retry` lines marked `file only`, and the second terminal printed nothing: no person was told.

### 3. One that gives up at once, one that waits and then gives up (2 min)

```bash
pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-01-01"}'     # the refused day
pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-06-29"}'     # a day with no file
```

Within seconds the second terminal prints `[PAGE] nightly: orders gave up after 1 of 4 tries, day 2018-01-01: the day's file was refused by the data rules ...`. The second run's `expect` waits: between two checks its state is `up_for_reschedule` (waiting for its next check, holding no worker). Read its tries while it waits, twice, a few seconds apart:

```bash
uv run python -m orbit.pipelines.failures tries
```

`expect` stays on try 1, with the state `up_for_reschedule`, and its `started` time moves forward about every 11 s (each check starts it again: 10 s of pause and about a second for the scheduler to notice). Nothing is written to the alerts file while it waits: a check that finds no file is not a failed try. About two and a half minutes after its first check the time limit is over, and the second terminal prints its one page:

```
[PAGE] nightly: expect gave up after 1 of 4 tries, day 2018-06-29: the day's file has not come within the wait (the sensor's timeout). Runbook: docs/runbooks/nightly.md#expect-the-file-has-not-come
```

"1 of 4": all the checks were one try, and a sensor's timeout is never retried. Airflow writes each check that found nothing into its table `task_reschedule`: `docker exec orbit-postgres psql -U orbit -d airflow -c "SELECT count(*) FROM task_reschedule"` gave 14 on ours right after the page, and the 15th check, 155.3 s after the first, ended with the timeout. `orders`, `check` and `report` are upstream_failed, without alerts of their own. (To see the late file of theory part 4 instead, start the same day again with the trigger above, and while `expect` waits, upload its file: `uv run python -m orbit.pipelines.landing upload 2018-06-29 --landing $ORBIT_DATA/landing/orders`. Its next check picks the file up, and the run ends green with no alert: ours found the file 4.2 s after the upload, and `report` finished about 3.5 s later.)

### 4. The pool under a backfill (2 min)

Make the lake's tasks heavy, and backfill July with ten runs at once, first with a pool of 128 slots, then 2:

```bash
python3 -c "d=', '.join(f'\"2018-07-{i:02d}\"' for i in range(1,32)); open('$ORBIT_DATA/faults.toml','w').write(f'[orders]\nsleep = 3\ndays = [{d}]\n\n[check]\nsleep = 3\ndays = [{d}]\n')"
pipelines/airflow.sh pools set orbit_lake 128 "lake tasks"
pipelines/airflow.sh backfill 2018-07-01 2018-07-31 --max-active-runs 10 --reprocess-behavior completed
```

When the grid is still (about a minute), read the report, then do it again with 2 slots (this one takes about two and a half minutes):

```bash
uv run python -m orbit.pipelines.backfill report
pipelines/airflow.sh pools set orbit_lake 2 "lake tasks"
pipelines/airflow.sh backfill 2018-07-01 2018-07-31 --max-active-runs 10 --reprocess-behavior completed
```

(If the second backfill is refused with `AlreadyRunningBackfill`, the first is not marked complete yet: wait a few seconds and repeat it.) The line `tasks running at the same moment, at most: ... orders + check: N` is the pool at work: ours was 8 with 128 slots and 2 with 2, and the backfill took about 54 s and 136 s. Then put everything back: `rm $ORBIT_DATA/faults.toml` and `pipelines/airflow.sh init` (4 slots).

### 5. Trigger rules, the tests, and back to normal (2 min)

```bash
pipelines/airflow.sh dags test trigger_rules_plain -f labs/169-retries-alerts-and-limits/trigger_rules_demo.py | grep "DagRun Finished"
pipelines/airflow.sh dags test trigger_rules_teardown -f labs/169-retries-alerts-and-limits/trigger_rules_demo.py | grep "DagRun Finished"
uv run pytest tests/test_airflow_failures.py tests/test_airflow_nightly_dag.py tests/test_airflow_backfill.py
```

`dags test -f` reads one DAG from the given file, which is not in the DAG folder, so the real scheduler never sees it. The first ends `state=success` although `load` failed; the second, with a teardown, `state=failed` (theory part 9). [`tests/test_airflow_failures.py`](../../tests/test_airflow_failures.py) needs no running Airflow and no database: it checks the verdict of every exit code, the urgency, the faults, that only alerts for a person are posted (to a small web server it starts on a free port) and that a dead receiver never breaks the pipeline, the retry policy, the notifier and the deadline callback with a fake context (a stand-in for what Airflow hands a callback), the DAG's settings (retries, backoff, cap, time limit, pool, deadline), that every check of `expect` picks up again, the skipped `rides`, and the trigger rules demo. The tests of the two pages before still pass. On ours: `71 passed` in about 9 seconds.

Last, read the runbook once, in daylight: [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md). Then go back to normal: stop the receiver with Ctrl+C, and restart Airflow without the short settings:

```bash
unset ORBIT_ALERT_URL ORBIT_RETRY_DELAY ORBIT_MAX_RETRY_DELAY ORBIT_RUN_DEADLINE ORBIT_DATA ORBIT_TODAY
unset ORBIT_WAIT_POKE ORBIT_WAIT_TIMEOUT
pipelines/airflow.sh stop && pipelines/airflow.sh start
```

When you are done: `rm -rf /tmp/orbit-169`. The pool stays in Airflow's database, and it must: without it `orders` and `check` would never start (theory part 8). `pipelines/airflow.sh pools delete orbit_lake` removes it, and the next `pipelines/airflow.sh start` creates it again.

### What you built

- A DAG whose failures are boring: retries with exponential backoff and a cap, a retry policy that gives up at once on a refused file or a failed data test, a time limit per try, and a deadline for the run: [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), [`src/orbit/pipelines/nightly_policy.py`](../../src/orbit/pipelines/nightly_policy.py)
- Alerts only when a task gives up, routed as page or ticket, into a file and to a webhook, with a stand-in receiver, the tries of a run, and a health check from outside: [`src/orbit/pipelines/failures.py`](../../src/orbit/pipelines/failures.py)
- A retry of `expect` that can see a late file, under a pickup lock (since 'Passing data and waiting for events', every check of the sensor `expect` picks up again in the same way); `rides` skipped when it has nothing to do; the orders step's own exit code for a refused file
- The pool `orbit_lake` for the lake's tasks, measured under a backfill: [`pipelines/airflow.sh`](../../pipelines/airflow.sh) `init`, and `orders + check` in [`backfill report`](../../src/orbit/pipelines/backfill.py)
- A demo of trigger rules and teardown tasks: [`labs/169-retries-alerts-and-limits/trigger_rules_demo.py`](../../labs/169-retries-alerts-and-limits/trigger_rules_demo.py); tests that need no running Airflow: [`tests/test_airflow_failures.py`](../../tests/test_airflow_failures.py)
- The runbook: [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md)
- An answer for Olu: "The nightly job now retries by itself: up to 3 more tries, 5, 10, 20 minutes apart, capped at an hour. A late file is picked up again while the job waits for it; we measured a file uploaded during the wait, and the night ended green. You get one page when a step really gives up and the morning report is at stake; a broken rides month is a ticket for the morning. A refused file pages at once instead of 35 minutes later. A run not done by 06:00 pages too. Each page links to its section of the runbook, docs/runbooks/nightly.md."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **retry** is a new try of a failed task after a pause; an **alert** is a message to a person; a **page** wakes the person **on call**, a **ticket** waits for working hours; a **pool** is a named number of slots shared by every DAG.

**1.** With `retry_delay` 5 minutes and `retry_exponential_backoff=2.0`, how long is the pause after the second failed try, by the formula of Airflow 3.4.1's code?

- A. Exactly 10 minutes, always
- B. Between 10 and 20 minutes: the lowest pause is 5 × 2¹ = 10 minutes, and Airflow adds a part between zero and that, fixed by a hash of the task, the run and the try (jitter), then cuts at `max_retry_delay`
- C. Between 0 and 10 minutes, drawn at random at each retry
- D. 25 minutes, five times the first pause

**Your answer:**

**2.** What happened when the refused day, 1 January 2018, ran with the retry policy?

- A. `orders` gave up at its first try with 3 retries unused, and the alert "orders gave up after 1 of 4 tries" was posted about a quarter of a second after the try started; `check` and `report` became upstream_failed and sent nothing
- B. `orders` was retried 3 times, and the page came 35 minutes later
- C. `orders` was skipped, and the run was green
- D. The policy changed the data rule to accept the file

**Your answer:**

**3.** Why does the retry of `expect` pick up again before it checks for the file?

- A. Because the partner asks for it
- B. Because `pickup` always fails on late nights
- C. Because Airflow retries the whole run, and `pickup` must run twice
- D. Because a retry runs only the failed task: a file that came after `pickup` ran is still in the landing folder, and `expect` looks in the drop folder, so without a new pickup every retry would fail again

**Your answer:**

**4.** During the five runs with a flaky `orders` (its first two tries made to fail), what did the receiver of alerts get?

- A. Nothing: each failed try wrote an `info` line into `data/logs/alerts.jsonl`, and every run recovered at its third try (median 15.7 s after the first failure), so no task gave up
- B. Ten pages, one per failed try
- C. Five pages, one per run
- D. One page for the whole series

**Your answer:**

**5.** A Deadline Alert of 30 s, counted from when the run was queued, was tried on slow runs. Which observation is right?

- A. The alert came only after each run had finished
- B. Runs that waited in the queue were never alerted
- C. Each alert came about 2.35 s (median) after its deadline while the run was still going; runs still waiting in `queued` were alerted too; and failed runs missed their deadline as well, so the callback only writes a line for a failed run
- D. A normal 6-second run got an alert too

**Your answer:**

**6.** A month of rides had a broken header. What did the alerting do, and why?

- A. It paged at once, because every failure is urgent
- B. It sent nothing, because `rides` has no callback
- C. After 4 tries, one `[TICKET]`: nothing needs `rides`, the report of 6 August had been written 40 s earlier, so it can wait for working hours; the run was still marked `failed`
- D. It paged three times, once per retry

**Your answer:**

**7.** A backfill of July with ten runs at once, `orders` and `check` made 3 s heavier, ran with the pool `orbit_lake` at 128, 4 and 2 slots, three times each. What did the measurement show?

- A. The most `orders` + `check` running at once was 8, 4 and 2, never more than the slots; tasks without a slot waited in `scheduled` (medians 0.14, 2.80 and 11.43 s), and the backfill took about 54, 74 and 136 s
- B. The pool made no difference: the peak was the same each time
- C. With 2 slots the backfill failed, because tasks without a slot are refused
- D. The pool limited the runs, not the tasks: at most 2 runs at once

**Your answer:**

**8.** In the trigger rules demo, `load` failed in both DAGs and every other task got the same state. Why did one run end `success` and the other `failed`?

- A. Because `dags test` picks a state at random
- B. Because `report` succeeded in one of them
- C. Because `alert` (one_failed) marks the run failed
- D. In the plain DAG, `cleanup` (all_done) was a leaf that succeeded, so all leaves were green and so was the run; in the other, `cleanup` was a teardown, which Airflow leaves out of the run's state, so the upstream_failed `report` decided: failed

**Your answer:**

**9.** With `execution_timeout` 20 s, a `check` made to wait 40 s: what happened?

- A. The task ran for 40 s and succeeded
- B. Each try was stopped after about 20.1 s with `AirflowTaskTimeout`, three retries followed with growing waits, and after the fourth try one page said the try ran longer than its time limit
- C. Airflow killed the whole scheduler
- D. The run was marked skipped

**Your answer:**

**10.** Why does Orbit check Airflow's health page from outside Airflow?

- A. Because the health page is faster from outside
- B. Because when the scheduler dies, no task fails and no callback or deadline fires: the night is silent; only something outside can notice that the heartbeats stopped (ours said `scheduler unhealthy` 24.5 s after we killed it, 30.3 s after its last heartbeat)
- C. Because Airflow forbids checks from inside
- D. Because the health page needs a password

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Retry:** running a failed task again after a pause.
- **Alert, page, on call:** a message to a person; one that wakes the person whose turn it is to answer.
- **Airflow:** the scheduler most companies use; a pipeline is a DAG of tasks.
- **Runbook:** the instructions for each kind of alert.

### Data engineering

**1. A pipeline failed at 3 a.m. What happens next?**

*From the failed try to the person with the runbook, and the morning after.*

**2. How do you design retries for a pipeline? Which errors should not be retried?**

*The settings, the backoff, transient against permanent, idempotency, layers.*

**3. How do you monitor pipelines and their SLAs?**

*What to measure, deadlines, the Airflow 3 change, alerts that matter.*

**4. What are pools and concurrency limits in Airflow, and when do you use each?**

*Every level of limit; what a pool adds; how to size it.*

**5. Explain trigger rules in Airflow.**

*The default, the useful others, and the trap at the end of a DAG.*

**6. How do you monitor the orchestrator itself?**

*Health, heartbeats, metrics, and a check from outside.*

**7. Tell me about being on call. / Walk me through how you handled a failure at 3 a.m.**

*A story: the alert, the first minutes, the fix, and what you changed afterwards.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers seven:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 249 | Tell me about being on call | Theory parts 1 and 6 (on call, routing, escalation), the runbook, and the model answer of interview question 7 |
| DE 277 | How do you monitor pipelines and their SLAs? | Theory parts 5 to 7 (time limits, Deadline Alerts instead of SLAs, alerts, metrics) and the model answer of interview question 3 |
| DE 300 | Retries, SLAs and alerts in a pipeline | Theory parts 2 to 6 (backoff with the formula and our waits, the retry policy, deadlines, callbacks, pages and tickets) and the model answers of interview questions 2 and 3 |
| DE 315 | Pools and concurrency limits | Theory part 8 (every limit, the pool measured under a backfill) and the model answer of interview question 4 |
| DE 316 | Trigger rules | Theory part 9 (the table, the green-night trap measured, teardown tasks, our decision) and the model answer of interview question 5 |
| DE 317 | A failure at 3 a.m.: the runbook | Theory parts 1 and 10, [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md), and the model answer of interview question 1 |
| DE 335 | Monitoring the orchestrator | Theory part 7 (health page, heartbeats, metrics, a check from outside, measured) and the model answer of interview question 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 169 | [Retries, alerts and limits](phase-15-orchestration-dbt/169-retries-alerts-and-limits.md) | Build | 7/10 | 9/10 | 2027-08-17 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 to 4 (put the next free number in the first column):

```
| N | 169 · Retries, alerts and limits | The nightly DAG (Airflow 3.4.1) with failures made on purpose: retries with backoff (first pause 4 s, ×2, cap 60 s), a retry policy, alerts on give-up only, expect as a sensor (a check every 10 s, timeout 150 s), a 30 s Deadline Alert, a 20 s execution_timeout, the pool orbit_lake under a July backfill (10 runs at once, lake tasks +3 s) | flaky orders (2 failed tries, 5 runs): all recovered, median 15.7 s, 0 alerts posted; refused day: page 0.25 s after the try started; missing file: expect checked every 10 s on one try, gave up 155.3 s after its first check (timeout 150 s), 1 page; deadline alert 2.35 s after the deadline (median); dead scheduler paged 30.3 s after its last heartbeat; pool 4: at most 4 lake tasks at once, backfill 74.04 s | without the policy: the refused day pages after 35 to 70 min (real settings); pool 128: 8 lake tasks at once, 53.60 s; pool 2: 2 at once, 136.40 s (medians of 3) | `uv run python -m orbit.pipelines.failures recoveries --task orders --last 5`; `... failures tries`; `... failures alerts`; `... failures health`; `uv run python -m orbit.pipelines.backfill report` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list:

```bash
git status
git add -A
git commit -m "Iteration 169: Retries, alerts and limits"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Run for a date: backfill and catchup', theory part 5: with ten slots the partner got 999 requests, 622 (62%) answered 429, and 27 days failed because their client "gave up after 5 attempt(s)"; the repair was one slot and `--reprocess-behavior failed`. On this page those 5 attempts inside the client multiply with Airflow's own tries (theory part 2).
*Why not the others:* A: each fetch got slower (14.65 s against 2.40 s) and 27 days failed. B: the partner refused requests over the limit, it did not block the key. D: the setting changed how many fetches ran at once, from 1 to 10.

**2. A.** Taught in 'Run for a date: backfill and catchup', theory part 4: "Layer 2 is the one that matters": each task replaces its own partition. On this page it is what makes a retry safe: a retried step writes the same day over the same folder.
*Why not the others:* B and C: the other two layers, which "make a mistake less likely". D: the marker says a day is done; it does not prevent duplicates.

**3. A.** Taught in 'Run for a date: backfill and catchup', theory part 4: a reprocess "clears the old run and runs it again, so `dag_run` still has one row per day (each task's earlier tries stay in `task_instance`, with a growing `try_number`: 9 for 1 January)". This page reads those rows of tries to measure the waits between retries.
*Why not the others:* B: Airflow keeps one run per logical date. C: the earlier tries stay. D: that is `--dry-run`.

**4. D.** Taught in 'Run for a date: backfill and catchup', theory part 5: `max_active_tasks` counts "task instances running at once in each run of the DAG". This page adds the last row of that table, pools.
*Why not the others:* A: that is `parallelism`. B: that is `max_active_runs`. C: that is `max_active_tis_per_dag`, our limit on `pickup`.

**5. B.** Taught in 'Airflow: the first DAG', theory part 3: "exactly the rule of 'A scheduler from scratch', which Airflow calls the trigger rule `all_success` (start a task when all its parents succeeded)". This page explains the other trigger rules and keeps `all_success` for every nightly task.
*Why not the others:* A: `always` would have run `orders` without a file. C: `one_failed` starts a task when something above it failed. D: `none_skipped` would have started the tasks below a failure.

**6. B.** Taught in 'Airflow: the first DAG', practice step 1: `status` ends with "the heartbeat of each program as the metadata database records it: `"metadatabase":{"status":"healthy"},"scheduler":{"status":"healthy",...`". This page reads that page from outside Airflow, to notice a dead scheduler.
*Why not the others:* A: the lake is not Airflow's. C: that is `airflow dags report`. D: the password is in a file of `data/airflow`, never on the health page.

**7. D.** Taught in 'Run it every night: cron', theory part 4: "128 + n: killed by signal number n: 137 = 128 + 9, killed by `kill -9`". In Python a program killed by signal 9 has the exit code -9, and this page's `decide()` retries it: a killed program may run fine the next time.
*Why not the others:* A: that is 127. B: an exit code other than 0 is a failure. C: that is the 3 of `expect`.

**8. A.** Taught in 'Generators, decorators and context managers', theory: "Only the named kinds are retried: a broken row is as broken on the second try." This page applies the same idea to whole steps: a file refused by the data rules is not retried.
*Why not the others:* B: it retried only `ConnectionError` and the kinds it was given. C: it called the function again. D: it retried from the first failure.

**9. D.** Taught in 'When tools fail', theory part 3: "when two layers both retry, the attempts multiply ... a broken search is hit up to 9 times for one question". On this page the partner's client (5 attempts) and Airflow (4 tries of `pickup`) are two such layers: up to 20.
*Why not the others:* A, B and C: each layer starts all its attempts again for every attempt of the layer above, so they multiply (3 × 3 = 9), they do not add.

**10. C.** Taught in 'Threads, processes and async', theory: "the fix: await asyncio.to_thread(httpx.get)", 0.36 s instead of a frozen loop. This page's deadline callback runs in the triggerer's event loop and hands its file writing and posting to `asyncio.to_thread` for the same reason.
*Why not the others:* A: the server needs async to wait for many things at once. B: one loop per thread is the design; more loops do not unblock a blocked one. D: a longer sleep blocks longer.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 2: low = retry_delay × multiplierⁿ⁻¹ = 5 × 2¹ = 10 minutes after try 2; the pause is low plus a hash-fixed part below low, so 10 to 20 minutes, cut at `max_retry_delay` (1 hour). Our measured waits all fell in their ranges (11.0 s in 8 to 16 s with a first pause of 4 s).
*Why not the others:* A: the hash adds jitter. C: the lower end is the lowest pause, not 0, and the part is fixed, not random at each retry. D: the pause doubles, it is not multiplied by five.

**2. A.** Theory part 3: the policy answered `RetryDecision.fail` for exit code 4; the try started at 07:54:20.192, lasted 0.24 s, and the alert was posted at 20.437; the tasks below became upstream_failed, which fires no callback (part 6).
*Why not the others:* B: that is what would happen without the policy. C: skipping is for a task with nothing to do (`rides`). D: the policy decides about retries, never about the data rules.

**3. D.** Theory part 4: a retry runs only the failed task; `pickup` had succeeded with nothing to move, so a late file stayed in the landing folder. With the new pickup, a file uploaded during the retries was found by try 3, and the run ended green.
*Why not the others:* A: the partner has nothing to do with it. B: `pickup` succeeded on the late night. C: Airflow retries one task, not the run; that is exactly the problem.

**4. A.** Theory parts 2 and 6: `on_retry_callback` writes and tells nobody; only `on_failure_callback`, after a give-up, posts. All five runs recovered at try 3, with median waits of 4.9 and 10.0 s.
*Why not the others:* B and C: retries never page. D: no task gave up, so there was nothing to page about.

**5. C.** Theory part 5: alerts 2.16 to 2.47 s after the deadline (median 2.35), the queued runs alerted too (`DAGRUN_QUEUED_AT` counts the queue), and Airflow removes deadlines only of runs that succeeded in time, so `deadline_missed()` checks the run's state.
*Why not the others:* A: the alert came while the run was going, which is the point of a deadline. B: the queued runs were alerted. D: the normal run finished in 6.31 s, before its deadline, and got none.

**6. C.** Theory part 6: `urgency()` gives a ticket to a step that holds back no path to `report`; the report (372 orders, 430 items, R$ 65,860.42) was written 40 s before `rides` gave up; the run is red on purpose (part 9).
*Why not the others:* A: that is the alert fatigue of Olu's ticket. B: every task has the callbacks, from `default_args`. D: retries never page.

**7. A.** Theory part 8: the pool caps the lake's tasks at its slots, and the cap costs time: the medians of three backfills each were 53.60 s, 74.04 s and 136.40 s. 8 was the most that ten runs asked for with 128 slots, because `pickup` lets one run in at a time. A pool is a guard for a shared resource, not a speed-up.
*Why not the others:* B: the peak followed the pool's size. C: a task without a slot waits in `scheduled`, it is not refused. D: ten runs ran at once each time; the pool counts tasks.

**8. D.** Theory part 9: the run's state comes from its leaves, teardown tasks left out; in the plain DAG the leaves `cleanup`, `alert` and `after_fallback` all succeeded.
*Why not the others:* A: the result is the same at every run. B: `report` was upstream_failed in both. C: `alert` succeeded; a task's success never fails a run.

**9. B.** Theory part 5: `execution_timeout` stopped each try at 20.13 to 20.16 s; the waits were 5.3, 11.5 and 21.6 s; the fourth try ended the task, and the page carried the reason of the timeout.
*Why not the others:* A: the limit stops the try at 20 s. C: only the task's process is stopped. D: a stopped try is a failed try.

**10. B.** Theory part 7: a dead scheduler starts nothing, so nothing fails and nothing alerts; the health page shows the heartbeat getting old, and our outside check paged.
*Why not the others:* A: speed has nothing to do with it. C: Airflow allows it; the problem is that a dead program cannot send its own alert. D: the health page answers without a login.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. A pipeline failed at 3 a.m. What happens next?

- **Automatically, before anyone wakes:** the task **retries** with **exponential backoff** and a cap (ours: 3 retries, 5/10/20 minutes, max 1 hour), but only for **transient** failures; a **retry policy** fails fast on **permanent** ones (a file refused by the data rules: paged after 0.25 s instead of 35+ minutes). A late input is waited for, not retried: a **sensor** re-runs the pickup before each check, every 5 minutes for up to 3 hours (first built as retries of the check that re-ran the pickup, because a retry reruns only the failed task).
- **Alert on give-up, not on every try:** `on_failure_callback` fires once, after the last try; downstream `upstream_failed` tasks fire nothing. **Routed by urgency:** blocks the morning report → **page**; doesn't (rides) → **ticket**. The alert names task, day, tries, reason and a **runbook** link.
- **The person on call:** acknowledges, opens the UI and the task log, follows the runbook section (late file → contact partner; refused file → data owner decides; crash → secondary on call), reruns the day idempotently (`backfill DAY DAY --reprocess-behavior failed` or Clear with downstream), tells stakeholders if the report will be late.
- **Safety nets:** `execution_timeout` per try, a **Deadline Alert** for the run (06:00), and an **external health check** in case Airflow itself is down.
- **Afterwards:** a short incident note, a blameless postmortem for anything big, and fix the alerting itself if the page needed no action.

#### 2. How do you design retries for a pipeline? Which errors should not be retried?

- **Settings:** `retries`, `retry_delay`, `retry_exponential_backoff=2.0`, `max_retry_delay`; Airflow adds deterministic **jitter** (pause after try n in [d·2ⁿ⁻¹, 2·d·2ⁿ⁻¹), capped). Size the total window against the business deadline (5+10+20 = 35 to 70 min of retries before a page).
- **Retry transient:** timeouts, connection errors, 429/5xx, "input not there yet", a killed worker. **Don't retry permanent:** validation failures, schema/header errors, auth errors (401/403), bad parameters, a data test that found bad data. Make the distinction explicit: distinct **exit codes** or exception types, a **retry policy** (Airflow 3.4: `RetryDecision.fail/retry/reschedule`, reason stored per try) or `AirflowFailException`.
- **Prerequisites:** tasks must be **idempotent** (overwrite a partition, upsert by key), or retries duplicate data. Retry the right unit: a retry reruns only the task, so the task must include whatever it needs re-done (we first re-ran the pickup inside the check's retry, then moved the wait to a sensor that does it before every check).
- **Layers:** client-level retries (seconds) × orchestrator retries (minutes) multiply load; keep one fast layer and one slow layer, and know the product (5 × 4 = 20 rounds for our partner).
- **Waiting is not failing:** for "data not ready", prefer sensors / reschedule / deferrable waits over burning retries.

#### 3. How do you monitor pipelines and their SLAs?

- **Define the SLA in business terms:** "the daily report by 06:00", "freshness of table X under 2 hours", then measure against it.
- **Airflow 3:** SLAs (`sla=`, `sla_miss_callback`) were removed in 3.0; **Deadline Alerts** (3.1+, experimental) attach a deadline to a DAG run from a reference (`DAGRUN_QUEUED_AT`, `DAGRUN_LOGICAL_DATE`, fixed time, average runtime) plus an interval and an Async (triggerer) or Sync (executor) callback. Pitfalls we measured: queue time counts; failed runs also miss; logical-date references fire instantly for backfills; ~2.4 s detection lag.
- **Per task:** `execution_timeout` for hangs; run duration and task duration trends (`dagrun.duration.*`); retries count (`ti_failures`); freshness and row-count **data checks** as tasks (and dbt tests, 'Tests, contracts and snapshots in dbt').
- **Alerting:** alert on symptoms that matter to users (report late, data stale, task gave up), not on every retry; route by severity; every alert has a runbook; review noisy alerts.
- **Dashboards:** success rate, duration percentiles, time-to-recover, pool saturation, late-data counts.

#### 4. What are pools and concurrency limits in Airflow, and when do you use each?

- **`parallelism`** (32): task instances across the whole Airflow (per scheduler). **`max_active_runs`**: runs of a DAG (backfills have their own `--max-active-runs`). **`max_active_tasks`** (16): task instances per run. **`max_active_tis_per_dag`** / `max_active_tis_per_dagrun`: instances of one task. **Pools**: named slot counts shared across DAGs, `pool_slots` per task for weight, `priority_weight` decides who gets freed slots, `default_pool` has 128; tasks without a slot wait in `scheduled`.
- **Use a pool** when the constrained resource is shared by several DAGs (a database, an API quota, a lake, GPUs) and when ops must change the limit without a deploy. Use per-task limits for one task's own source (our `pickup` at 1).
- **Measured:** a July backfill (31 runs, 10 at once, lake tasks made 3 s long): a pool of 128 → at most 8 lake tasks at once, 54 s; 4 → 4 at once, 74 s, median wait for a slot 2.8 s; 2 → 2 at once, 136 s. The cap holds exactly; the price is queueing time. A **missing pool** is a silent trap: tasks sit in `scheduled` forever with only a scheduler warning, so create pools in deployment code.
- **Sizing:** from the resource's capacity (connections, rate limit) and a measurement of throughput vs slots; watch `pool.starving_tasks` / `pool.open_slots`.

#### 5. Explain trigger rules in Airflow.

- A trigger rule decides when a task runs given its upstream states. Default **`all_success`**. Others: `all_failed`, `all_done`, `all_done_min_one_success`, `all_done_setup_success`, `one_success`, `one_failed`, `one_done`, `none_failed`, `none_failed_min_one_success`, `none_skipped`, `all_skipped`, `always`.
- **Uses:** `all_done` for cleanup, `one_failed` for an alert/fallback branch, `none_failed` / `none_failed_min_one_success` to join after a **branch** where one path is skipped (with `all_success` the join would be skipped too), `all_failed` for a fallback.
- **Trap:** the DAG run state comes from the **leaves**; a failure-tolerant leaf (`all_done` cleanup, `one_failed` alert) succeeds and the run turns **green** although the work failed (we measured `state=success` with a failed load). Use **setup/teardown** (`as_teardown()`), which are excluded from the run state (measured `state=failed`), or keep a real leaf.
- **Our choice:** `all_success` everywhere in the nightly chain; independent branches (rides) don't block the report; alerting via callbacks rather than alert tasks.

#### 6. How do you monitor the orchestrator itself?

- **Health endpoint** (`/api/v2/monitor/health`): metadata DB status and heartbeats of scheduler, triggerer, dag-processor; unhealthy after the threshold (scheduler: 30 s, heartbeat every 5 s). Probe it from **outside** (another host, a cloud uptime check, Kubernetes liveness probes): ours paged 30.3 s after the killed scheduler's last heartbeat.
- **Dead man's switch:** a heartbeat DAG or the scheduler pings an external service; silence alerts. Catches "everything is down, including the alerting".
- **Metrics** (StatsD / OpenTelemetry): `scheduler_heartbeat`, `dag_processing.import_errors`, `dag_processing.total_parse_time`, `executor`/`pool` open, queued and starving slots, `ti_failures`, `dagrun.duration.*`, `deadline_alerts.deadline_missed`, triggerer capacity. Alert on import errors (a DAG silently disappears), on queued tasks piling up, on parse time growth.
- **The metadata database:** connections, size, slow queries; old rows cleaned with `airflow db clean`.
- **Logs** shipped centrally, so task logs survive worker loss.

#### 7. Tell me about being on call. / Walk me through how you handled a failure at 3 a.m.

This is a story question about you: prepare a real one, with the STAR shape (situation, task, action, result), and use these points to check it. Do not borrow a story you did not live; if you have none from work yet, tell this page's as a project you built.

- **Situation:** what you were on call for, how alerts reached you (rotation, primary/secondary, escalation), how noisy it was.
- **The night:** the alert you got, what it said, how you judged urgency (does it block something users need by the morning?).
- **Action:** the runbook steps, the logs and tables you read, the fix (rerun of a partition, contacting the source owner), whom you informed and when.
- **Result:** when the data was right again, and what you changed so it does not wake anyone again: a retry for a transient cause, fail-fast for a permanent one, a page downgraded to a ticket, a runbook section, a deadline.
- **On-call hygiene you can name:** alerts on symptoms not causes, every alert actionable with a runbook, handover notes, blameless postmortems, measuring pages per week. The project version: "Our nightly job used to fail silently on late files; I added backoff retries, a wait for late files that re-runs the pickup, a retry policy that fails fast on refused files (page in 0.25 s instead of 35+ min), urgency-based routing so a broken side input is a morning ticket, a 06:00 deadline, an external health check, and a runbook linked from every alert."

---

<!-- nav:start -->
**Previous:** [168 · Run for a date: backfill and catchup](168-run-for-a-date-backfill-and-catchup.md) · **Next:** [170 · Passing data and waiting for events](170-passing-data-and-waiting-for-events.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 42 iterations)
<!-- nav:end -->
