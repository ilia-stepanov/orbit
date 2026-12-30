# 168 · Run for a date: backfill and catchup

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** make every run of the nightly DAG belong to one day of data, written down by Airflow itself, instead of to the moment the run happens to start. Then use that to reload the first quarter of 2018, ninety days, with one command: without a single duplicate row (counted before and after a second reload), and without overloading the source (the partner's files, or its API with its limit of three requests a second, measured). On the way, meet the two hours a year when the clock lies: Sao Paulo's summer time, which started and ended inside the shop's data.

**You will learn:** what a logical date, a data interval and `run_after` are in Airflow 3, read off our own runs, and why a run started by hand may have no logical date at all; what a timetable is, and what the setting `interval` changed in our DAG; the difference between catchup (the scheduler filling the nights it missed, by itself) and a backfill (a person asking for a range of past days), and why Airflow 3 switched catchup off by default; `airflow backfill create` and its settings `--max-active-runs`, `--reprocess-behavior` and `--run-backwards`, and the trap in its `--from-date` (a bare date silently gave 89 wrong days instead of 90 right ones); the three layers that keep a reload free of duplicates; how to stop a backfill from hammering a source (limits on runs, on tasks, and on one task across all runs), measured; what daylight saving time does to a schedule and to a data interval, with the real night of 17 February 2018, when Sao Paulo's day lasted 25 hours; and why tasks should take their day from the run, never from the clock.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Airflow:** the scheduler of 'Airflow: the first DAG'. It reads **DAG files** (Python files that describe tasks and the arrows between them), starts a **DAG run** (one run of the whole DAG) on a schedule, and remembers every run and every **task instance** (one task in one run) in its **metadata database**, the PostgreSQL database `airflow`. [`pipelines/airflow.sh`](../../pipelines/airflow.sh) holds its settings and starts and stops it.
- **The nightly DAG:** [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), six tasks for one day of data: `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there?), `orders` (load it into the **lake**, our folder of data files, one folder per day), `rides`, `check` (the data test over the whole lake) and `report` (the day's orders and revenue, then the day's marker file `_SUCCESS`).
- **Idempotent:** a job is idempotent when running it twice leaves the same result as running it once. The orders step is: it replaces its day's folder as a whole, written under a temporary name and then renamed ('Idempotency: safe to run twice').
- **Time zone, UTC:** a **time zone** is the rule that turns the world's one clock, **UTC** (Coordinated Universal Time), into a local clock. The shop's is `America/Sao_Paulo`, three hours behind UTC today ('Time, dates and missing days').

> **From Sam, finance:** We found that the revenue of January to March 2018 in the lake was loaded with last year's rules, and I close the quarter on these numbers. Please reload those ninety days. Two things worry me. Last time someone reloaded days by hand, some of them were counted twice. And the partner's people told us that if we flood their service with requests again, they will block our key. I need the same numbers, loaded once, and a partner who still talks to us.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Plan the runs, backfill 90 days, backfill them again, count | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Airflow: the first DAG', whose DAG this page gives a date; one from 'A scheduler from scratch'; two from 'Idempotency: safe to run twice' (why reloading a day is safe at all); two from 'Run it every night: cron', which listed the problems this page solves; and two from further back, 'The right version at the right time' and 'Get data from an API', whose ideas (the moment a fact belongs to, and a source's rate limit) return here. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 168` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **task** is one step of work; a **DAG** is a set of tasks joined by one-way arrows with no loop; the **lake** is our folder of data files, with one folder per day.

**1.** *(review: 'Airflow: the first DAG')* On that page, when a run of the nightly DAG was given no day, which day of data did its tasks work on?

- A. The day before the run's `run_after` (the moment the run was due: 02:00 for a scheduled run, the moment of the click for a run started by hand), read on the shop's clock, America/Sao_Paulo; with `ORBIT_TODAY` set, the day before that
- B. The day of the run's start, on the server's clock (UTC)
- C. The newest file in the landing folder
- D. Always 3 August 2018

**Your answer:**

**2.** *(review: 'Airflow: the first DAG')* `pipelines/airflow.sh` sets `AIRFLOW__CORE__LOAD_EXAMPLES=False` and `AIRFLOW__CORE__EXECUTOR=LocalExecutor` as environment variables. How does Airflow read a variable with such a name?

- A. It ignores it; only `airflow.cfg` counts
- B. As the setting `key` of the section `[section]` of its settings file `airflow.cfg`: `AIRFLOW__SECTION__KEY`; a variable wins over the file, so every setting Orbit changes lives in one script in git
- C. As a password
- D. As the name of a DAG

**Your answer:**

**3.** *(review: 'Airflow: the first DAG')* What does `pipelines/airflow.sh dags test nightly -c '{"day": "2018-08-03"}'` do?

- A. It checks the DAG file for spelling mistakes and runs nothing
- B. It asks the scheduler to start a run tonight at 02:00
- C. It reads the DAG file and runs one whole DAG run right there, task after task, in one process, without the scheduler, with the parameter `day` set to 3 August
- D. It runs the tests in `tests/`

**Your answer:**

**4.** *(review: 'A scheduler from scratch')* Kahn's algorithm, run in rounds, cut the nightly job into **layers** (groups of tasks that need nothing from each other). What were the layers, and what do they say?

- A. One layer per task, six in all: no two tasks may ever run at the same time
- B. Two layers: the three orders steps, then the three others
- C. Layer 0: `pickup` and `rides`; then `expect`, `orders`, `check` and `report` one per layer. The tasks of one layer can run at the same time, so one run of the nightly job is never more than two tasks wide
- D. The layers are the days of data, one per layer

**Your answer:**

**5.** *(review: 'Idempotency: safe to run twice')* That page listed what makes a job not idempotent. What was wrong with `day = date.today()`, and what was the fix?

- A. Nothing; it is the right way to find the day
- B. It is slow; the fix is to cache it
- C. It breaks on leap years; the fix is a library
- D. A re-run of last night's job, done this morning, processes the wrong day; the fix is to pass the day in (the logical date: the day the data is for, not the day the job runs)

**Your answer:**

**6.** *(review: 'Idempotency: safe to run twice')* `check-output` (the data test over the lake) can report the problem `leftover_temp_file`. What does it mean?

- A. A day has too many rows
- B. The disk is full
- C. Two days have the same name
- D. A temporary file (written first, then renamed onto the real name) was left behind: a run was killed before its rename, so a crash happened; readers never see the file, and the next run of that day removes it

**Your answer:**

**7.** *(review: 'Run it every night: cron')* The page's table "Everything that goes wrong with cron" had a row "A sleeping server misses runs". What does cron do about the nights a server was switched off?

- A. Nothing: a night it was not running is skipped; cron does not catch up, and tools such as `anacron` or systemd timers with `Persistent=true` run a missed job once, for "now", not once for each missed day
- B. It runs every missed night when the server comes back
- C. It e-mails the owner a list of missed nights and runs them
- D. It runs the missed nights in reverse order

**Your answer:**

**8.** *(review: 'Run it every night: cron')* What does the manual of the cron daemon (`man 8 cron`) say happens to jobs when the clock changes for summer time?

- A. Cron refuses to start on such days
- B. All jobs of that day run twice
- C. Jobs move to UTC automatically
- D. When the clock jumps forward by less than 3 hours, the jobs of the skipped hour run right after the jump; when it goes back, the jobs of the repeated hour are not run again

**Your answer:**

**9.** *(review: 'The right version at the right time')* What is a **late-arriving fact**, and which version of a customer must it get?

- A. A fact with a wrong date; it is deleted
- B. A fact that reaches the warehouse after it happened (a till that was offline, a partner who sends last week's orders now); it must get the version of the customer valid at its own moment, not the current one
- C. A fact that arrives before its customer; it gets no customer at all
- D. A fact loaded after midnight; it gets tomorrow's version

**Your answer:**

**10.** *(review: 'Get data from an API')* The partner's API allows 3 requests per second per key and answers `429 Too Many Requests` with `Retry-After: 1` above that. Why did that page say that such a limit "must be planned for" in a backfill?

- A. Because a backfill needs a second API key
- B. Because the time is set by the limit, not by our speed: about 2 seconds per day for a day of a few pages, so 2,000 seconds for 1,000 days, and asking faster only collects 429 answers
- C. Because the partner refuses old days
- D. Because 429 means the data is wrong

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a run's date is in Airflow, what catchup and a backfill are and how they differ, how ninety days were reloaded without a duplicate, how to keep a backfill from overloading its source, what daylight saving time does to a schedule, and the rule that ties it all together. Every new word is explained the first time it appears. Every number comes from runs on this server with Airflow 3.4.1; the commands are in the practice and in the files it names.

### 1. A run belongs to a day of data

Think of a bank statement. The statement for March is printed on 1 April, but it is about March: if the bank prints it again in June, it is still the statement for March, with the same lines. A nightly pipeline works the same way. The run that starts at 02:00 on 4 August is **about 3 August**, the day that ended two hours before. The moment the run happens and the day it is about are two different things, and mixing them up is behind most of the mistakes on this page.

Airflow 3 writes down three times for every DAG run. Here they are for the run that the scheduler started on this server on the morning of 30 December 2026 (from the table `dag_run`, times in UTC):

| Field | Our run | What it means |
|---|---|---|
| `run_after` | 2026-12-30 05:00 | the moment the run was due: 02:00 on the shop's clock. The run's id is built from it: `scheduled__2026-12-30T05:00:00+00:00` |
| `data_interval_start` | 2026-12-29 05:00 | the start of the stretch of time the run is about |
| `data_interval_end` | 2026-12-30 05:00 | its end, equal to `run_after` |
| `logical_date` | 2026-12-29 05:00 | Airflow's name for the run's date: the start of the data interval, 29 December |

The **data interval** is the stretch of time a run is about, from `data_interval_start` (included) to `data_interval_end` (not included). The **logical date** is the start of that interval, and it is what Airflow uses as the run's identity: Airflow 3.4.1 keeps at most one run of a DAG per logical date (the table `dag_run` has a unique rule on the DAG's id and the logical date). In Airflow 2 the same idea was called `execution_date`, a name that confused everyone, because it is not when the run executes.

**What a timetable is, and what we changed.** A DAG's **timetable** is the object that says when runs are due and what interval each one covers. In Airflow 3 a plain cron line (the five time fields of a crontab line, here "at minute 0 of hour 2, every day") such as `schedule="0 2 * * *"`, the one of 'Airflow: the first DAG', becomes a `CronTriggerTimetable`: Airflow's upgrade guide says that "`create_cron_data_intervals` is now `False` by default", so "the `CronTriggerTimetable` will be used by default instead of the `CronDataIntervalTimetable`". Without more settings its runs are points in time: the data interval starts and ends at `run_after`, and the logical date is the moment of the run, 02:00 on 4 August. That is why the first DAG worked out its day itself, as "the day before `run_after`". This page writes the timetable out in [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py) and gives it an interval of one day:

```python
nightly_schedule = CronTriggerTimetable(
    "0 2 * * *", timezone="America/Sao_Paulo", interval=timedelta(days=1)
)  # in the DAG file it is written straight into DAG(schedule=...)
```

Read it out loud: "start a run at minute 0 of hour 2 every day, on the clock of Sao Paulo, and let each run be about the 24 hours before it." Now the logical date of the run due at 02:00 on 4 August is 02:00 on 3 August: the run carries its day of data with it, in Airflow's own records, on the web page and in the run's list. The cron line, the time zone and the tests of 'Airflow: the first DAG' did not change.

**Runs started by hand.** A run you start with `dags trigger` has `run_after` = the moment of the click. In Airflow 3 it gets a logical date only if you give one (`-l 2018-08-03T05:00:00+00:00`); without one, `logical_date` and the data interval are empty (we checked: practice step 3 shows the row). And when you give one, the upgrade guide warns: "do not assume that a manually triggered Dag run's `data_interval` is derived from" the logical date: Airflow ends that interval at the click. Code that reads `logical_date` without checking for "empty" breaks on the first run someone starts by hand. One more trap we hit: `dags trigger nightly -l 2018-08-03T05:00:00+00:00` created a run with that logical date, but because it lies before the DAG's `start_date` (1 December 2026), Airflow created **no task instance at all**, and the run turned green with nothing done. Airflow's code makes that exception only for backfill runs, which get their tasks whatever their date. For past days, use a backfill (or the parameter `day`).

**The day our tasks work on.** [`nightly_steps.pick_day()`](../../src/orbit/pipelines/nightly_steps.py) now reads the run's own dates, in this order:

1. the parameter `day`, if the run was given one (`-c '{"day": "2018-08-03"}'`): it wins, as before;
2. a run started by hand **with** a logical date: the calendar day of that logical date on the shop's clock;
3. a run of a backfill (part 3): the calendar day before the end of its data interval, on the shop's clock. `ORBIT_TODAY` (the practice setting "pretend today is ...") is ignored here, or ninety runs would all load the same day;
4. with `ORBIT_TODAY` set: the day before it (practice, as on the earlier pages);
5. otherwise the calendar day before the end of the data interval (or before `run_after` when there is no interval).

Why "the day before the end" and not "the day of the logical date"? For our 02:00 schedule both give the same day on every night: a test asks Airflow's timetable for every run from 2016 to 2027, 4,382 nights with all the summer-time changes of those years, and finds no night where they differ. Part 6 shows a schedule where they do differ, and why the end is the safer one.

### 2. Catchup: what the scheduler does with nights it missed

A DAG can miss nights: it was paused, the scheduler was stopped, the server was off for an update, or the DAG is new and its `start_date` (the first moment it may run) lies in the past. When the scheduler comes back, what should it do with those nights? That choice is called **catchup**:

- `catchup=True`: start one run for **every** missed night, oldest first, as far back as `start_date`. Like a newspaper subscriber back from holiday who gets every missed issue delivered at once.
- `catchup=False`: start only the **most recent** night, and forget the rest. The subscriber gets today's paper.

Airflow's documentation: "By default, missed scheduled run times between `start_date` and 'now' are not backfilled when a Dag is activated", and the upgrade guide: "The `catchup_by_default` Dag parameter is now `False` by default." In Airflow 2 the default was `True`, and a DAG with an old `start_date` would start hundreds of runs the moment someone unpaused it.

We asked the nightly DAG's own timetable, in the form the scheduler uses, what it would start on 29 December 2026 at 12:00 UTC, with its `start_date` of 1 December 2026 (`uv run python -m orbit.pipelines.backfill catchup --now 2026-12-29T12:00:00+00:00`):

```
start_date 2026-12-01 03:00:00+00:00, now 2026-12-29 12:00 UTC
catchup=False: 1 run(s) at once, due 2026-12-29 05:00 ... 2026-12-29 05:00 UTC
catchup=True: 29 run(s) at once, due 2026-12-01 05:00 ... 2026-12-29 05:00 UTC
```

That one run with `catchup=False` is exactly what 'Airflow: the first DAG' saw at its first unpause: the scheduler started the night of that morning's 02:00 and nothing before it. Orbit keeps `catchup=False`: our `start_date` is a date we picked, not a promise that every night since then must be loaded, and loading past days is a decision, which a person takes with a backfill. Teams that set `catchup=True` usually do it with a `start_date` they mean, on a DAG whose every night must exist (a daily partition that other tables need).

### 3. A backfill: past days, on purpose

A **backfill** is a set of runs created on purpose for a range of past days: "run the nightly job for every day from 1 January to 31 March 2018". Airflow's backfill page: "Backfill is when you create runs for past dates of a Dag." In Airflow 3 a backfill is an object in the metadata database (the tables `backfill` and `backfill_dag_run`), made by `airflow backfill create` (or a form on the web page), and its runs are started by the normal scheduler like any other run, with the `run_type` `backfill`. Cron had nothing of the kind: 'Run it every night: cron' could only offer "a loop" of `nightly.sh DAY`.

The command and its settings, as Airflow 3.4.1 prints them (`airflow backfill create --help`):

| Setting | What it does |
|---|---|
| `--dag-id nightly` | which DAG |
| `--from-date`, `--to-date` | the window (both ends included); see the trap below |
| `--max-active-runs N` | at most N runs of this backfill at the same time (10 when not given: the column's default in the table `backfill`). It is counted apart from the DAG's own `max_active_runs=1`, which keeps the scheduled nights one at a time |
| `--reprocess-behavior none\|failed\|completed` | what to do with a day that already has a run: `none` (the default) skips it ("if there's already a run for this logical date, do not create another, no matter the state", says the backfill page), `failed` runs it again only if its run failed, `completed` runs it again in every case. A day whose run is still running or queued is never doubled |
| `--run-backwards` | newest day first: useful when the recent days matter most |
| `--dry-run` | only print the logical dates it would create, and create nothing |
| `--dag-run-conf '{...}'` | parameters for every run |

Three more rules we met in the code of Airflow 3.4.1 and on the server: there can be **only one running backfill per DAG** ("Another backfill is running for Dag nightly. There can be only one running backfill per Dag."); the runs of a backfill **wait in `queued` while the DAG is paused**, like every other run ('Airflow: the first DAG' saw it with runs started by hand); and the window must lie in the past: days whose interval has not ended yet are left out.

**The trap in `--from-date`.** Airflow's documentation does not say what the window is compared with, and the obvious guess (the logical date) is wrong for our timetable. The dry runs on this server:

| What we typed | What Airflow read | Runs | Days of data |
|---|---|---|---|
| `--from-date 2018-01-01 --to-date 2018-03-31` | midnight **UTC** of both days | **89** | 31 December 2017 to 29 March 2018 |
| `pipelines/airflow.sh backfill 2018-01-01 2018-03-31` | `2018-01-02T00:00:00-02:00` to `2018-04-01T23:59:59-03:00` | **90** | 1 January to 31 March 2018 |

Two things went wrong with the bare dates. A date without a time is read as midnight on the UTC clock, which is 22:00 (in summer time) or 21:00 of the day before in Sao Paulo. And for a `CronTriggerTimetable` with an interval, Airflow 3.4.1 compares the window with each run's `run_after` (we read it in its code: the timetable aligns the window's start to the next tick, and stops when `run_after` passes the window's end), and the run for day D is due at 02:00 of D + 1. So a bare window shifts everything: the run for 31 December 2017 is due at 05:00 UTC on 1 January, inside the window, and the run for 31 March is due on 1 April, outside it. Nothing warns you: 89 runs, on the wrong days. That is why `pipelines/airflow.sh` got the command `backfill FIRST LAST [options]`: it asks [`orbit.pipelines.backfill window`](../../src/orbit/pipelines/backfill.py) for the two moments on the shop's clock (from midnight of the day after FIRST to the last second of the day after LAST, each written with its offset from UTC) and passes them on with your options. The lesson goes beyond Airflow: **always run a backfill with `--dry-run` first, and read the first and last day it lists.**

### 4. Ninety days without a duplicate

Sam's worry is real: a reload that adds rows instead of replacing them counts every day twice, and 'Idempotency: safe to run twice' showed a day's revenue 44% too high after one careless re-run. We backfilled 1 January to 31 March 2018 (90 days, with the end of summer time on 18 February inside), then backfilled the same days again, three ways, and counted the lake after each (`orbit.pipelines.reports sql`: DuckDB, the database program that reads files directly, over the lake's Parquet files, the column format of 'File formats'):

| Backfill | Runs created | Runs | Rows in the lake | Orders | Days | Rejected rows |
|---|---|---|---|---|---|---|
| 1. first load, `--max-active-runs 10` | 90 | 89 success, 1 failed | 24,016 | 21,029 | 89 | 979 |
| 2. the same command again (`--reprocess-behavior none`) | **0**: "already exists" 90 times | none | 24,016 | 21,029 | 89 | 979 |
| 3. `--reprocess-behavior failed` | 1 (1 January) | 1 failed | 24,016 | 21,029 | 89 | 979 |
| 4. `--reprocess-behavior completed` | 90 | 89 success, 1 failed | 24,016 | 21,029 | 89 | 979 |

Same numbers to the row after every reload, and six more reloads in part 5 changed nothing either. Check the sum against the source: the partner's 90 files of those days held 25,087 rows; 24,016 good + 979 rejected = 24,995, and the missing 92 are the whole file of 1 January.

**The day that failed.** 1 January failed in every backfill, at `orders`: "11 of 92 rows (12.0%) broke the rules, more than the 10% allowed: the file itself looks wrong". That is the guard of 'A small pipeline' doing its job on a quiet holiday with few orders. `check` and `report` were `upstream_failed` (never started, because a task above them failed) and the day got no marker, so nobody downstream reads a half-loaded day. `--reprocess-behavior failed` ran that one day again and it failed again: a backfill repeats work, it does not repair data. The fix is a decision about the file or the rule, and then one more `failed` reprocess.

Three layers keep a reload free of duplicates, from the outside in:

1. **Airflow keeps one run per logical date.** Backfill 2 created nothing: with `none`, a day that has a run is skipped, and the unique rule of `dag_run` would refuse a second run for the same logical date anyway. A reprocess does not add a run next to the old one: it clears the old run and runs it again, so `dag_run` still has one row per day (each task's earlier tries stay in `task_instance`, with a growing `try_number`: 9 for 1 January after its nine loads on this page).
2. **Each task replaces its own partition.** The orders step writes `day=2018-02-17/` as a whole, under a temporary name and then renamed: the cure of 'Idempotency: safe to run twice'. A second run of the day writes the same rows over the same folder.
3. **The inputs are delivered once and kept.** `pickup` moved the 91 files from the landing folder to the drop folder in the first run that picked up (on our server, the night the scheduler started right after the unpause), and wrote each one into the manifest (the list of every file ever picked up); every later pickup found an empty landing folder, and a file sent twice would have been recognized by its line in the manifest and not delivered again ('Run it every night: cron'). The reloads read the drops.

Take away layer 2 and layers 1 and 3 do not help: a task that appends would double the day on the first reprocess. Layer 2 is the one that matters; the other two make a mistake less likely.

**A check that must tolerate its neighbors.** One change was needed in the old code. `check` reads the whole lake, and `check_dataset()` reported any temporary file as `leftover_temp_file`, the sign of a crash. With ten days running at once, the check of one day can meet the temporary file of another day's `orders` step that is still writing, and fail a healthy run. `check_dataset()` got a setting `temp_grace` (and `check-output` the option `--temp-grace`): a temporary file changed less than that many seconds ago is a writer at work, not a leftover. The nightly check passes 60 seconds; writing a day takes under a second. The default stays 0, so `nightly.sh` and every earlier page behave as before.

### 5. Without overloading the source: throttling

A backfill turns a job that runs once a night into ninety jobs that want to run now. Our server does not mind; the **source** (the system the data comes from: the partner's landing folder, its API, a production database) may. A source that answered one nightly run politely may slow down for its real users, or block our key, when ninety runs ask at once. **Throttling** means slowing the requests down on purpose. Airflow has a limit at every level, from the widest to the narrowest:

| Limit | Where it is set | Counts | Default |
|---|---|---|---|
| `parallelism` | `[core]`, for the whole Airflow | task instances running on this Airflow | 32 |
| `max_active_runs` | the DAG (ours: 1); a backfill has its own, `--max-active-runs` | runs of the DAG (or of the backfill) running at once | DAG 16; backfill 10 |
| `max_active_tasks` | the DAG | task instances running at once **in each run** of the DAG (Airflow 3.4.1's description: "in each dag run") | 16 |
| `max_active_tis_per_dag` | one task | instances of **that** task running at once, over every run of the DAG | no limit |
| pools | a named number of slots that tasks of any DAG take | slots in use | 'Retries, alerts and limits' |

These are counted by the scheduler before it hands a task to the executor: a task over a limit waits in `scheduled`, it is not refused. The narrowest one is what protects a source, because only one of our six tasks touches it: `pickup`. Our DAG file sets it from an environment variable (shortened):

```python
SOURCE_SLOTS = int(os.environ.get("ORBIT_SOURCE_SLOTS") or "1")
pickup = PythonOperator(
    task_id="pickup", python_callable=run_step, max_active_tis_per_dag=SOURCE_SLOTS
)
```

So ten runs may load, check and report side by side, while at most one `pickup` talks to the partner at any moment. For the landing folder one slot is also a matter of correctness: two pickups moving the same files at the same moment would collide. The report's line "pickup: 1" in every backfill below is that limit, measured from the start and end times in `task_instance`.

**How many runs at once?** The same 90 days, reloaded with `--reprocess-behavior completed` and different `--max-active-runs` (from `uv run python -m orbit.pipelines.backfill report`; the setting 10 three times, its median shown):

| `--max-active-runs` | Wall time, first start to last end | A run, start to end (median) | Runs at once, at most | Tasks at once, at most |
|---|---|---|---|---|
| 1 | 609.67 s | 6.02 s | 1 | 2 |
| 4 | 155.67 s | 6.67 s | 4 | 5 |
| 10 (3 backfills: 90.30, 96.08, 89.82 s) | **90.30 s** | 9.36 s | 10 | 11 |
| 20 | 76.43 s | 14.28 s | 20 | 18 |

Two things to read. First, the wall time follows a simple rule: **wall time ≈ runs × time of one run ÷ runs at once**. Read it out loud: "the number of runs, times how long one run takes, divided by how many run at the same moment." With 4 at once: 90 × 6.67 s ÷ 4 = 150 s, against 155.67 s measured. With 10: 90 × 9.36 ÷ 10 = 84 s, against 89.82 to 96.08 s. With 1: 90 × 6.02 = 542 s, against 609.67 s: the scheduler took a moment to start each run after the one before ended. Second, each run got slower as more ran at once (6.02 s alone, 6.67 s at 4, 9.36 s at 10, 14.28 s at 20): they share one scheduler, whose loop now has more to do between two tasks ('Airflow: the first DAG' measured about a second per arrow), and one `pickup` slot. So twenty at once saved only 14 s against ten: past ten, the extra runs mostly waited for each other. Ten, Airflow's default for a backfill, is a good start here; on a bigger job the source, not our server, sets the number.

**What the partner sees.** The landing folder does not complain, so we pointed the nightly job at the partner's API instead (`ORBIT_ORDERS_SOURCE=api`): the stand-in of 'Get data from an API', which allows each key 3 requests per second and answers 429 above that. The same 90 days, `--max-active-runs 10`, once with one `pickup` slot and once with ten (from the partner's own access log and our client's log, `orders_api.log`):

| `ORBIT_SOURCE_SLOTS` | Fetches at once, at most | Requests the partner got | Answered 429 | Days fetched | `pickup`, median | Wall time |
|---|---|---|---|---|---|---|
| 1 | 1 | 562 | 91 (16%) | **90 of 90** | 2.40 s | 289.31 s |
| 10 | 10 | 999 | 622 (62%) | **63 of 90** | 14.65 s | 194.68 s |

Read the second line slowly. Ten fetches at once sent the partner almost twice as many requests for fewer days, and 62% of them were refused. Each fetch got slower, not faster (a median of 14.65 s against 2.40 s), because it spent its time waiting out 429 answers. And 27 days failed outright: their client "gave up after 5 attempt(s); last error: 429 rate limit: at most 3 requests per 1 s", so `pickup` failed and the four tasks below it were `upstream_failed`. The backfill "finished" sooner only because it did less. With one slot, the partner saw one client at a time; the 91 refusals are our client sending a day's pages faster than 3 a second and waiting out one `Retry-After` per day, which 'Get data from an API' measured too. The repair is the one of theory part 4: back to one slot, then `--reprocess-behavior failed`. It ran only the 27 failed days ("already there": 63), all succeeded with 174 requests and 29 answers 429, and the lake held 24,097 rows, 21,102 orders and 90 days, exactly what the one-slot backfill had loaded. (The API serves the shop's real rows, without the broken rows that `landing upload` mixes into its files for practice: hence 90 days here, and 24,097 rows instead of 24,016.)

To repeat the experiment (it takes about ten minutes, and the lake of this page's practice stays untouched because `ORBIT_DATA` points elsewhere): start the partner in one terminal, then restart Airflow with the API as the source in another.

```bash
# terminal 1: the partner's stand-in API, 3 requests per second per key; its log shows every answer
PARTNER_API_KEY=demo-key-168 uv run uvicorn orbit.pipelines.partner_api:app_from_env --factory --port 8000 2>&1 | tee /tmp/partner.log
# terminal 2: Airflow with the partner's API as the source, N pickup slots (try 1, then 10)
pipelines/airflow.sh stop
ORBIT_ORDERS_SOURCE=api PARTNER_API_KEY=demo-key-168 ORBIT_SOURCE_SLOTS=1 ORBIT_DATA=/tmp/orbit-168-api pipelines/airflow.sh start
pipelines/airflow.sh backfill 2018-01-01 2018-03-31 --max-active-runs 10 --reprocess-behavior completed
uv run python -m orbit.pipelines.backfill report      # when the backfill is done
grep -c '" 429 ' /tmp/partner.log                     # the answers 429 the partner sent
# the repair after a run with 10 slots: restart with ORBIT_SOURCE_SLOTS=1, then
pipelines/airflow.sh backfill 2018-01-01 2018-03-31 --reprocess-behavior failed
```

Wait half a minute after `start` before the backfill, so that Airflow reads the DAG file again with the new number of slots. At the end, stop the partner with Ctrl+C and restart Airflow without these variables.

The arithmetic of the limit says what to expect: 562 requests at most 3 per second need at least 562 ÷ 3 ≈ 187 s, whatever we do. No number of slots can beat the source's limit; more slots only turn waiting into refusals.

Three ways to be kind to a source, from the bluntest to the finest: fewer runs at once (`--max-active-runs`), fewer instances of the one task that touches it (`max_active_tis_per_dag`, or a pool shared with other DAGs that use the same source), and a client that paces itself and obeys `Retry-After` ('Get data from an API'). And one more, outside Airflow: ask the source's owners when to run. A backfill at night, when their users sleep, is cheaper for everyone.

### 6. Time zones and daylight saving time

**Daylight saving time** (summer time) moves a country's clocks one hour forward in spring and back in autumn. The **time zone database** (the list, kept by volunteers and shipped with every operating system and with Python, of every place's clock rules since 1970) says that Sao Paulo had it until 2019. Asked with `zdump -v -c 2017,2020 America/Sao_Paulo` (the time zone database's own tool; version 2026f on our server, and Python's `zoneinfo` agrees), the changes in the shop's years and after them are:

| Date | What the clock did in Sao Paulo | The day lasted |
|---|---|---|
| 15 October 2017 | at 00:00 it jumped to 01:00: the hour from 00:00 to 01:00 never happened | 23 hours |
| 18 February 2018 | at 00:00 it went back to 23:00 of 17 February: the hour from 23:00 to 24:00 of the 17th happened twice | 17 February: 25 hours |
| 4 November 2018 | forward again (the last start) | 23 hours |
| 17 February 2019 | back again; no change since | 25 hours |

The shop's data shows the first one. Orders placed between 00:00 and 01:00 on the nights around it, from the table `orders` of the shop's database: 4, 2, 5, **0**, 3, 6, 8 for 12 to 18 October 2017 (a query that only reads):

```bash
docker exec orbit-postgres psql -U orbit -d orbit -c "
  SELECT d::date AS night, (SELECT count(*) FROM orders WHERE order_purchase_timestamp >= d
                            AND order_purchase_timestamp < d + interval '1 hour') AS orders
  FROM generate_series('2017-10-12'::timestamp, '2017-10-18', '1 day') d"
```
 On 15 October nobody ordered in that hour, because it did not exist: a strong sign that Olist wrote its times on the Sao Paulo clock, as 'Time, dates and missing days' assumed.

**How Airflow handles it.** Airflow keeps every time in UTC: "Airflow stores datetime information in UTC internally and in the database." A DAG gets a time zone from its timetable (ours: `timezone="America/Sao_Paulo"`) or from a `start_date` made with pendulum (the date library Airflow uses), and its time zone page says: "Time zone aware Dags that use cron schedules respect daylight savings time." Our plan of the night it ended, from the DAG's own timetable (`uv run python -m orbit.pipelines.backfill plan 2018-02-15 2018-02-19`):

```
day of data  logical date (UTC)   logical (shop)          due (shop clock)        due (UTC)         hours  gap
2018-02-15   2018-02-15 04:00 UTC  2018-02-15 02:00:00-02  2018-02-16 02:00:00-02  2018-02-16 04:00
2018-02-16   2018-02-16 04:00 UTC  2018-02-16 02:00:00-02  2018-02-17 02:00:00-02  2018-02-17 04:00     24
2018-02-17   2018-02-17 05:00 UTC  2018-02-17 03:00:00-02  2018-02-18 02:00:00-03  2018-02-18 05:00     25  +1 h
2018-02-18   2018-02-18 05:00 UTC  2018-02-18 02:00:00-03  2018-02-19 02:00:00-03  2018-02-19 05:00     24
```

Read the third line: the run for 17 February is due at 02:00 on the shop's clock, as every night, but that is 05:00 UTC instead of 04:00, because the clock went back; 25 hours passed since the run before. The cron line follows the local clock, not a fixed number of hours. (`-02` and `-03` are the offsets from UTC: two or three hours behind.) A schedule written as "every 24 hours" (a `timedelta` instead of a cron line) would not: the documentation says such schedules "do not adjust for daylight savings time when scheduling subsequent runs", so a run that started at 02:00 in summer time would have come at 01:00 on the shop's clock from that night on.

**Why 02:00 is a safe hour here.** Sao Paulo changed its clocks at midnight, so the missing and the doubled hours were 00:00 to 01:00 and 23:00 to 24:00. A run at 02:00 is never in either. A run at 00:30 would have had no 00:30 on 15 October 2017, and one at 23:30 would have had two on 17 February 2018. Countries that change at 02:00 or 03:00 (most of Europe and North America) hit exactly the hours nightly jobs like: 'Run it every night: cron' read in `man 8 cron` what cron does then, and other schedulers do other things. The usual advice: keep nightly jobs out of the hours when the clocks change, or schedule on UTC.

**The trap inside the data interval.** Look at the logical date of 17 February in the plan: 03:00, not 02:00. The `interval` of a `CronTriggerTimetable` is subtracted as a fixed 24 hours of real time, so on a 25-hour day the interval cannot reach back to 02:00. The column `gap` of the plan says it: `+1 h`, an hour between the end of the run before's interval and the start of this one. We printed the data intervals of both nights, ours and those of the other kind of timetable, `CronDataIntervalTimetable`, whose interval runs from one tick of the cron line to the next (`backfill plan 2017-10-12 2017-10-16` and `backfill plan 2018-02-15 2018-02-19`, each also with `--data-intervals`):

| Day of data | Our timetable (trigger + 24 hours) | `CronDataIntervalTimetable("0 2 * * *")` |
|---|---|---|
| 14 October 2017 | 14 Oct 01:00 → 15 Oct 02:00, 24 h: **overlaps** the day before by 1 hour | 14 Oct 02:00 → 15 Oct 02:00, 23 h |
| 17 February 2018 | 17 Feb 03:00 → 18 Feb 02:00, 24 h: **a gap of 1 hour** after the day before | 17 Feb 02:00 → 18 Feb 02:00, 25 h |

(Times on the shop's clock.) With our timetable, the hour from 02:00 to 03:00 on 17 February 2018 belongs to no run at all, and the hour from 01:00 to 02:00 on 14 October 2017 belongs to two (the plan prints `-1 h`). The shop's data has 1 order in each of those hours (the same query as above, for those two hours). A pipeline that selected "the orders between `data_interval_start` and `data_interval_end`" would have lost one order in February and counted one twice in October, quietly. The data-interval timetable has no such hole: its intervals touch end to end, 23 or 25 hours long on those days.

Our tasks are safe for another reason: they never filter by the interval's times. A run is labeled with its day, the partner's file holds one calendar day of orders (00:00 to 24:00 on the shop's clock, whatever its length), and the lake keeps one folder per calendar day. That is **partitioning by date**: the data is cut along the same days that the runs are named after, so a run can only ever touch its own day. The interval is the label; the partition is the content.

**Why "the day before the end" and not "the day of the logical date".** With a schedule at midnight, the run due at 00:00 on 16 October 2017 has a logical date 24 real hours earlier: 23:00 on **14** October, because 15 October had only 23 hours. Taking the logical date's day would load the 14th twice and never the 15th. The day before the end of the interval, 16 October minus one calendar day, is 15 October: right. A test of [`tests/test_airflow_backfill.py`](../../tests/test_airflow_backfill.py) builds that midnight timetable and checks both answers. For our 02:00 schedule both rules agree on all 4,382 nights from 2016 to 2027.

### 7. The rule behind it all: a task is a function of its day

Everything on this page works because of one rule: **a task's result depends only on its day of data and on the input of that day, never on the moment it runs.** The orders task for 17 February reads the file of 17 February and replaces the folder of 17 February; run it tonight, next week or ninety times in a backfill, and the folder ends with the same rows. That is what "idempotent tasks on the logical date" means:

- **Take the day from the run**, never from the clock. `date.today()` inside a task is the classic bug of 'Idempotency: safe to run twice': rerun last night's job this morning and it loads the wrong day. Our tasks get their day from `pick_day()`, which reads the run's parameter, logical date or data interval.
- **Write only the day's own partition**, as a whole, atomically: replace, never append. A run that touches other days' data cannot be repeated safely, and two runs of different days at the same time would trip over each other.
- **Keep the inputs.** The drop folder keeps every file the partner sent, so any day can be rebuilt from it. (The landing folder's files moved to `processed/` after the first pickup; the reloads read the drops.)
- **No hidden state between days.** A task that needs "yesterday's result" (a running total, a "last loaded id") must read it from yesterday's partition, and then the days must run in order: Airflow's task setting `depends_on_past=True` says so, and backfills then refuse `--run-backwards` and refuse the reprocess behavior `none` (we read both rules in Airflow's code). Ours has none, so ten days could run at once.

Maxime Beauchemin, who started Airflow, called this way of working **functional data engineering** in the essay of this phase (2018): tasks that behave like pure functions (the same input gives the same output, with no side effects), tables cut into partitions that a run replaces whole instead of changing them row by row, and a history that can be rebuilt by running the tasks again. A backfill is where that promise is collected: with pure tasks and date partitions, "reload the quarter" is one command and a count; without them, it is a weekend of repairs.

### Key terms

| Term | Meaning |
|---|---|
| **Logical date** | The date a DAG run is about, used as its identity (one run per DAG and logical date): the start of its data interval; Airflow 2 called it execution_date; may be empty for a run started by hand |
| **Data interval** | The stretch of time a run is about, from data_interval_start (included) to data_interval_end (not included); for our DAG the 24 hours before the run was due |
| **run_after** | The moment a run was due: the time on the schedule, or the moment someone started it by hand |
| **Timetable** | The part of a DAG that says when runs are due and what interval each covers: CronTriggerTimetable (points in time, or a fixed interval before each tick), CronDataIntervalTimetable (from one tick to the next) |
| **Catchup** | What the scheduler does with runs it missed since start_date or the last run: catchup=True starts one per missed tick, catchup=False (the default in Airflow 3) only the latest |
| **Backfill** | Runs created on purpose for a range of past days (`airflow backfill create`), started by the scheduler with their own limit of runs at once |
| **Reprocess behavior** | What a backfill does with a day that already has a run: none (skip it), failed (run it again if it failed), completed (run it again always) |
| **Dry run** | A run of a command that only prints what it would do; for a backfill, the logical dates it would create |
| **Partition by date** | Storing data in one piece per day (our folders day=YYYY-MM-DD), so that a run replaces exactly its own day |
| **Throttling** | Slowing down the requests to a source on purpose, by limiting how many run at once or per second, so that it is not overloaded |
| **max_active_runs** | The most runs of a DAG at the same time; a backfill has its own (--max-active-runs, 10 by default) |
| **max_active_tasks** | The most task instances running at the same time in each run of a DAG (16 by default) |
| **max_active_tis_per_dag** | A setting of one task: the most instances of that task running at once over every run of the DAG; our throttle on `pickup` |
| **Daylight saving time** | Moving the clocks one hour forward in spring and back in autumn; Sao Paulo did it until 2019, at midnight |
| **Time zone database** | The list of every place's clock rules over the years, shipped with operating systems and Python (zoneinfo); ours is version 2026f |
| **Functional data engineering** | Beauchemin's name for pipelines of pure, idempotent tasks writing whole partitions, so that history can be rebuilt by running them again |

### Common mistakes

- Taking the day from the clock (`date.today()`, `now()`) inside a task: a retry, a rerun or a backfill loads the wrong day.
- Reading `logical_date` without checking for "empty": in Airflow 3 a run started by hand has none unless someone passes one.
- Typing bare dates into `airflow backfill create` and trusting the result: on our DAG it ran 89 days, each one off by a day or two. Always `--dry-run` first and read the first and last date.
- Setting `catchup=True` with an old `start_date` and unpausing: one run for every night since then, at once. Airflow 3's default is off for that reason.
- Backfilling a task that appends: every reprocess adds the day again. Make the task replace its partition first, then backfill.
- Selecting rows by the data interval's times when the interval is a fixed 24 hours in a zone with summer time: an hour lost on one night, an hour doubled on another. Load whole business days, or use a timetable whose intervals touch end to end.
- A schedule in the hours when the clocks change (00:00 in Sao Paulo then, 01:00 to 03:00 in Europe and North America): a run that never happens or happens twice.
- Throttling the whole backfill when only one task touches the source: `--max-active-runs 1` made ours take 609.67 s instead of 90.30 s; a limit on the one task kept the source at one request at a time and the rest at ten.
- Expecting `--reprocess-behavior failed` to fix a failed day: it runs the same task on the same input. Fix the input or the rule first.
- Leaving the DAG paused and waiting for a backfill: its runs stay `queued`.
- Changing a DAG's timetable without thinking of the runs it already has: the logical dates move. Our new interval moves every logical date one day back, so the first new night can get the logical date of the last old one; Airflow keeps one run per logical date, and its scheduler then logs "run already exists; skipping dagrun creation" (we read it in its code) instead of starting the night. Airflow's timetable page warns of the same thing for a switch to a data-interval timetable: it "will skip one scheduled run". If you need that night, backfill it.
- Starting a run by hand with a logical date before the DAG's `start_date`: Airflow creates no task in it, and the run turns green with nothing done. Use a backfill or the parameter.

### Read more

- Airflow documentation, [*Dag Runs*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/dag-run.html): data intervals, catchup, backfill and rerunning tasks. All Airflow pages linked here are for version 3.4.1, the one installed.
- Airflow documentation, [*Backfill*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/backfill.html): reprocess behaviors, concurrency, running backwards, paused DAGs, dry runs.
- Airflow documentation, [*Timetables*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/timetable.html): `CronTriggerTimetable` and its `interval`, `CronDataIntervalTimetable`, and what changing between them does.
- Airflow documentation, [*Time zones*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/timezone.html): UTC inside, time zone aware DAGs, cron schedules and daylight saving time.
- Airflow documentation, [*Upgrading to Airflow 3*](https://airflow.apache.org/docs/apache-airflow/stable/installation/upgrading_to_airflow3.html): `catchup_by_default`, `create_cron_data_intervals`, and manual runs and their logical date.
- IANA, [*Time Zone Database*](https://www.iana.org/time-zones): where the rules of every clock come from, and its news of changes.
- Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018, an essay on Medium), the essay of this phase: pure tasks, immutable partitions, and history rebuilt by running tasks again; the idea behind every safe backfill.

## Practice

Everything runs in one **terminal**, in the project folder: `cd ~/orbit`. No graphics card is needed. Airflow's tables are in its own database `airflow` from 'Airflow: the first DAG'; the shop's database `orbit` is not touched. The ninety days go into a practice folder, `/tmp/orbit-168`, so your `data/` folder keeps its lake.

What is new in the project (read the tops of the files; each one explains itself):

- [`src/orbit/pipelines/backfill.py`](../../src/orbit/pipelines/backfill.py): the window of a backfill on the shop's clock (`window`), the runs a backfill creates with their dates (`plan`), what the scheduler would start with catchup off and on (`catchup`), and how a backfill went, from the metadata database (`report`).
- [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py): the timetable with its one-day interval, the day of each run taken from the run itself, and the throttle on `pickup`. [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py): `pick_day()` with the rules of theory part 1, and the check's grace for temporary files.
- [`pipelines/airflow.sh`](../../pipelines/airflow.sh): the new command `backfill FIRST LAST [options]`, and the setting `ORBIT_SOURCE_SLOTS`.
- [`src/orbit/pipelines/orders_pipeline.py`](../../src/orbit/pipelines/orders_pipeline.py): `check-output --temp-grace SECONDS` (theory part 4).

### 1. Plan the runs before you make them (1 min)

These three commands ask the DAG's own timetable; Airflow does not need to be running:

```bash
uv run python -m orbit.pipelines.backfill window 2018-01-01 2018-03-31
uv run python -m orbit.pipelines.backfill plan 2018-02-15 2018-02-19
uv run python -m orbit.pipelines.backfill catchup
```

`window` prints the two moments that `airflow backfill create` needs for the days 1 January to 31 March: `2018-01-02T00:00:00-02:00 2018-04-01T23:59:59-03:00` (summer time at the start, not at the end). `plan` prints the table of theory part 6: find the night of 17 February, due at 05:00 UTC instead of 04:00, 25 hours after the run before, with the gap of `+1 h` in its data interval. Add `--data-intervals` to see the other timetable close the gap. `catchup` says what the scheduler would start right now with `catchup=False` (one run) and with `catchup=True` (one per night since 1 December 2026; the number grows by one every day you wait).

### 2. Ninety days in the landing folder, Airflow started (3 min)

Play the partner: upload the files of 1 January to 31 March 2018, and of 10 August (for the night the scheduler starts by itself after the unpause, as in 'Airflow: the first DAG'). `ORBIT_DATA` and `ORBIT_TODAY` are **environment variables** (named values a program inherits from the terminal that starts it): Airflow's programs pass them on to the tasks. On our server the 91 uploads took 58 s.

```bash
export ORBIT_DATA=/tmp/orbit-168 ORBIT_TODAY=2018-08-11
for i in $(seq 0 89); do                       # 90 days from 1 January 2018
    day=$(date -d "2018-01-01 +$i day" +%F)
    uv run python -m orbit.pipelines.landing upload $day --landing $ORBIT_DATA/landing/orders
done
uv run python -m orbit.pipelines.landing upload 2018-08-10 --landing $ORBIT_DATA/landing/orders
```

Start Airflow (run `pipelines/airflow.sh init` first if you skipped 'Airflow: the first DAG'), and unpause the DAG: the runs of a backfill wait in `queued` while it is paused. Then ask for a **dry run** (a run that only prints what it would do) twice, once through our command and once with bare dates:

```bash
pipelines/airflow.sh start
pipelines/airflow.sh dags unpause nightly
pipelines/airflow.sh backfill 2018-01-01 2018-03-31 --dry-run
pipelines/airflow.sh backfill create --dag-id nightly --from-date 2018-01-01 --to-date 2018-03-31 --dry-run
```

The first lists 90 logical dates, from `2018-01-01 04:00:00+00:00` to `2018-03-31 05:00:00+00:00` (04:00 UTC while summer time lasted, 05:00 UTC from 17 February on). The second lists 89, from `2017-12-31 04:00` to `2018-03-29 05:00`: the trap of theory part 3, on your screen.

### 3. Backfill the quarter, and read how it went (3 min)

```bash
pipelines/airflow.sh backfill 2018-01-01 2018-03-31          # --max-active-runs 10 by default
```

The command prints a line per run it creates and returns at once: the scheduler does the work. Watch it on the web page (the DAG `nightly`, the grid: ninety columns filling up, ten at a time, and one red one). When the grid is still, ask the metadata database how it went:

```bash
uv run python -m orbit.pipelines.backfill report
```

Ours, for the first load:

```
backfill 1 of nightly: runs due 2018-01-02 02:00 to 2018-04-02 02:59 UTC, max_active_runs 10, reprocess none
  runs 90: 89 success, 1 failed; days not run again (already there): 0
  wall time, first start to last end: 83.76 s
  a run, start to end (median): 7.79 s
  runs running at the same moment, at most: 10
  tasks running at the same moment, at most: 11 (pickup: 1)
  task      median     success  other
  orders       0.88 s       89      1
  check        0.75 s       89      1
  ...
```

The red run is 1 January (theory part 4); open the log of its `orders` task on the web page to read why. Now start a run by hand without a logical date, and look at the dates Airflow keeps for the newest runs (that one and two runs of the backfill) and for the backfill run of 17 February:

```bash
pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-10"}'
docker exec orbit-postgres psql -U orbit -d airflow -c "
  SELECT run_id, run_type, logical_date, data_interval_start, data_interval_end, run_after
  FROM dag_run ORDER BY id DESC LIMIT 3"
docker exec orbit-postgres psql -U orbit -d airflow -c "
  SELECT run_id, logical_date, data_interval_start, data_interval_end
  FROM dag_run WHERE run_id = 'backfill__2018-02-18T05:00:00+00:00'"
```

The manual run has an empty `logical_date` and no data interval; its tasks take the day from its parameter. The backfill run due at 05:00 UTC on 18 February has the logical date `2018-02-17 05:00:00+00`: the night of the 25-hour day.

### 4. Again, and count (2 min)

Count the quarter in the lake (DuckDB over the Parquet files, through the reports module of 'Row store or column store?'), backfill the same days twice more, and count again:

```bash
count() { uv run python -m orbit.pipelines.reports sql "SELECT count(*) AS rows, count(DISTINCT order_id) AS orders, count(DISTINCT day) AS days FROM orders WHERE day BETWEEN DATE '2018-01-01' AND DATE '2018-03-31'" --lake $ORBIT_DATA/lake; }
count
pipelines/airflow.sh backfill 2018-01-01 2018-03-31                                   # creates nothing
pipelines/airflow.sh backfill 2018-01-01 2018-03-31 --reprocess-behavior completed    # all 90 again
```

`count` is a small shell function (a named group of commands) so that the long query is typed once. Ours printed `24,016  21,029  89` before and after. The first backfill command ends quickly: every day "already exists". But Airflow counts even that empty backfill as running until the scheduler marks it complete (8.7 s later on ours), and only one backfill of a DAG may run at a time: typed at once, our second command was refused with `AlreadyRunningBackfill: Another backfill is running for Dag nightly. There can be only one running backfill per Dag.` Wait a few seconds and repeat it. It runs all ninety days again; wait until the grid is still (about a minute and a half on ours), then `count` again and `uv run python -m orbit.pipelines.backfill report`. Same rows, same orders, same days.

### 5. The tests, and stop (1 min)

```bash
uv run pytest tests/test_airflow_backfill.py tests/test_airflow_nightly_dag.py
pipelines/airflow.sh stop
```

[`tests/test_airflow_backfill.py`](../../tests/test_airflow_backfill.py) needs no running Airflow and no database: it asks Airflow's own timetable classes which runs they create, the way the scheduler does. It checks the window (with the offsets of summer time), the plan of the quarter (90 runs, one per day, always at 02:00 on the shop's clock, the 25-hour night), that the tasks' day equals the logical date's day on every night from 2016 to 2027, the midnight schedule that puts a logical date on the wrong day, `pick_day()` for backfill and manual runs, catchup off and on, the throttle on `pickup`, the gap and the overlap of our data intervals against the intervals of a `CronDataIntervalTimetable`, the check's grace for temporary files, and `airflow.sh backfill` refusing a missing day. The tests of 'Airflow: the first DAG' still pass unchanged. On ours: `44 passed` in about 7 seconds.

When you are done: `rm -rf /tmp/orbit-168`. The runs of the practice stay in Airflow's database, as the history of the DAG; to remove them too, `pipelines/airflow.sh dags delete nightly -y` deletes the DAG's records (the dag-processor reads the file again and the DAG comes back, with no runs).

### What you built

- Runs that belong to a day of data: a timetable with a one-day interval, and tasks that take their day from the run, never from the clock: [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py)
- Backfills by days of data, with a plan and a report: [`src/orbit/pipelines/backfill.py`](../../src/orbit/pipelines/backfill.py) and `pipelines/airflow.sh backfill FIRST LAST`
- A throttle on the one task that touches the source, over every run of the DAG: `ORBIT_SOURCE_SLOTS`
- A data test that tolerates days running side by side: `check-output --temp-grace`
- Tests that need no running Airflow: [`tests/test_airflow_backfill.py`](../../tests/test_airflow_backfill.py)
- An answer for Sam: "The first quarter is reloaded: 89 of 90 days, 24,016 rows, 21,029 orders, the same numbers after seven more full reloads, so nothing is counted twice. 1 January is refused by our own data check (12% of its rows are broken) and has no marker; we need your decision on that file. Only one task at a time touches the partner. We tried the same reload against their API: one fetch at a time loaded all 90 days with 562 requests; ten at once sent 999, had 62% refused and lost 27 days. So the reload talks to them one day at a time, and it is still done in about five minutes."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **DAG run** is one run of the whole DAG; its **logical date** is the date it is about (the start of its **data interval**, the stretch of time it covers); a **backfill** creates runs for past days on purpose; **catchup** is what the scheduler does with nights it missed.

**1.** The backfill run due at 02:00 on 18 February 2018 on the shop's clock (05:00 UTC): what are its logical date and its day of data?

- A. Logical date 18 February 05:00 UTC; day of data 18 February
- B. Logical date 17 February 02:00 on the shop's clock; day of data 16 February
- C. Logical date 17 February 05:00 UTC, which is 03:00 on the shop's clock (24 real hours before the run, on a day of 25 hours); day of data 17 February
- D. It has no logical date, because backfill runs have none

**Your answer:**

**2.** With `start_date` 1 December 2026, what would the scheduler start on 29 December at 12:00 UTC, with `catchup=False` and with `catchup=True`?

- A. Nothing in both cases: past nights are never run
- B. 29 runs with `catchup=False`, 1 with `catchup=True`
- C. One run per day since 2018 with `catchup=True`
- D. One run (the night of 29 December's 02:00) with `catchup=False`, the default in Airflow 3; 29 runs, one per night since 1 December, with `catchup=True`

**Your answer:**

**3.** `airflow backfill create --dag-id nightly --from-date 2018-01-01 --to-date 2018-03-31 --dry-run` listed 89 runs. Why not the 90 days of the quarter?

- A. A bare date is read as midnight UTC (the evening of the day before in Sao Paulo), and for our timetable Airflow compares the window with each run's `run_after`, which is 02:00 of the day after its day of data; the window caught the days 31 December 2017 to 29 March 2018
- B. Airflow skips holidays such as 1 January
- C. February 2018 had 27 days
- D. The partner had no file for one day

**Your answer:**

**4.** After the first backfill, the same command was given again, then once with `--reprocess-behavior completed`. What happened?

- A. The first made 90 new runs and doubled the lake; the second removed the copies
- B. Both made 90 new runs next to the old ones, and the lake grew each time
- C. The first created no run (every day "already exists"); the second ran all 90 days again, and the lake still had 24,016 rows, 21,029 orders and 89 days
- D. Both were refused because a backfill can only be run once

**Your answer:**

**5.** 1 January 2018 failed in every backfill. Why, and what did `--reprocess-behavior failed` do about it?

- A. Airflow does not run New Year's Day; the option forced it
- B. The scheduler crashed; the option restarted it
- C. The file was missing; the option fetched it
- D. Its `orders` task refused the file, because 11 of its 92 rows (12%) broke the rules and only 10% are allowed; the option ran that one day again and it failed again: a backfill repeats work, it does not repair data

**Your answer:**

**6.** Ten runs of the backfill ran at once, but the report said "pickup: 1" every time. What kept `pickup` to one at a time?

- A. The setting `max_active_tis_per_dag=SOURCE_SLOTS` on the `pickup` task (1 unless `ORBIT_SOURCE_SLOTS` says otherwise): at most that many instances of the task, over every run of the DAG, the backfill's included
- B. `catchup=False`
- C. The DAG's `max_active_runs=1`
- D. The partner's rate limit

**Your answer:**

**7.** With `--max-active-runs 4`, one run took a median of 6.67 s. Which estimate of the wall time does the rule of theory part 5 give for the 90 runs, and what was measured?

- A. 6.67 s, because the runs are parallel
- B. 90 × 6.67 s ÷ 4 ≈ 150 s; measured 155.67 s
- C. 90 × 6.67 s ≈ 600 s
- D. 4 × 6.67 s ≈ 27 s

**Your answer:**

**8.** What happened to the 02:00 schedule on the night Sao Paulo's summer time ended (17 to 18 February 2018)?

- A. The run was skipped, because 02:00 happened twice
- B. The run stayed at 02:00 on the shop's clock, which was 05:00 UTC instead of 04:00, so 25 hours passed since the run before: a cron line in the DAG's time zone follows the local clock
- C. The run moved to 01:00 on the shop's clock
- D. Two runs were started

**Your answer:**

**9.** With our timetable, the data interval of 16 February 2018 ends at 02:00 on the 17th, and the one of 17 February starts at 03:00. What does that hour mean, and why are our tasks not hurt by it?

- A. It is a gap that belongs to no run (the shop had 1 order in it); a task that selected rows by the interval's times would lose it, but ours load whole calendar days (one file and one folder per day) and only use the run to know which day
- B. It is a bug in our DAG file that loses one day
- C. It is the hour when the scheduler sleeps
- D. It doubles the orders of that hour in the lake

**Your answer:**

**10.** A run started by hand with `dags trigger nightly -c '{"day": "2018-08-10"}'` and no `-l`: what did the table `dag_run` show, and which day did its tasks take?

- A. A logical date of 10 August 2018, taken from the parameter
- B. The logical date of the last scheduled run
- C. An empty `logical_date` and no data interval (Airflow 3 gives a manual run a logical date only when you pass one); the tasks took the day from the parameter `day`, rule 1 of `pick_day()`
- D. The run was refused for lack of a logical date

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Logical date, data interval:** the date a pipeline run is about, and the stretch of time it covers; not the moment it runs.
- **Backfill:** runs for past days, created on purpose.
- **Catchup:** the scheduler starting the runs it missed, by itself.
- **Idempotent:** running it twice leaves the same result as running it once.

### Data engineering

**1. How do you backfill 90 days of data without creating duplicates?**

*What makes a task safe to repeat; what the scheduler adds; how you prove it.*

**2. What is the difference between catchup and a backfill?**

*Who starts the runs, for which days, and why Airflow 3 changed the default.*

**3. What is a logical date, and why should tasks be idempotent on it?**

*The three times of a run; where a task takes its day from; what goes wrong with the clock.*

**4. How do you keep a backfill from overloading the source system?**

*The limits at each level, which one protects the source, and what you measured.*

**5. How do time zones and daylight saving time affect scheduled pipelines?**

*Where to schedule, how cron behaves on the night the clocks change, and what happens to a data interval.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers five:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 254 | Backfill 90 days without duplicates | Theory part 4 (four backfills, the same counts, three layers), part 3 (the window), practice steps 3 and 4, and the model answer of interview question 1 |
| DE 293 | Throttling during a backfill | Theory part 5 (the limits, `max_active_tis_per_dag` on `pickup`, runs at once against wall time, the partner's 429 answers), and the model answer of interview question 4 |
| DE 296 | Idempotent tasks on the logical date | Theory parts 1 and 7 (the three times of a run, `pick_day()`, the rule "a task is a function of its day"), and the model answer of interview question 3 |
| DE 297 | Catchup vs backfill | Theory parts 2 and 3 (1 run against 29; the backfill's settings and rules), practice step 1, and the model answer of interview question 2 |
| DE 332 | Data intervals, time zones, daylight saving time | Theory part 6 (Sao Paulo's changes, the 25-hour night, the gap and the overlap in the data interval, the midnight trap), practice steps 1 and 3, and the model answer of interview question 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 168 | [Run for a date: backfill and catchup](phase-15-orchestration-dbt/168-run-for-a-date-backfill-and-catchup.md) | Build | 7/10 | 9/10 | 2027-08-16 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 3 and 4 (put the next free number in the first column):

```
| N | 168 · Run for a date: backfill and catchup | Backfill of the nightly DAG (Airflow 3.4.1, LocalExecutor), 90 days 2018-01-01..2018-03-31 from the landing folder, pickup limited to 1 at a time over all runs; then reprocess none / failed / completed | lake after the first load and after each of 7 full reloads: 24,016 rows, 21,029 orders, 89 days (1 Jan refused by the 10% rule); bare --from-date/--to-date: 89 runs on the wrong days | wall time: 609.67 s at 1 run at a time, 155.67 s at 4, 90.30 s at 10 (median of 3), 76.43 s at 20; partner API (3 req/s): 1 pickup slot 562 requests, 91 answered 429, 90/90 days; 10 slots 999 requests, 622 answered 429, 63/90 days | `pipelines/airflow.sh backfill 2018-01-01 2018-03-31 [--max-active-runs N] [--reprocess-behavior completed]`; `uv run python -m orbit.pipelines.backfill report` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list, and the practice folder `/tmp/orbit-168` is outside the project:

```bash
git status
git add -A
git commit -m "Iteration 168: run for a date: backfill and catchup"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Airflow: the first DAG', theory part 2: "a day given to the run ... wins; otherwise it takes the day before the run's `run_after` ... read in America/Sao_Paulo", with `ORBIT_TODAY` for practice. That page added that Airflow has "its own, better idea of a run's date, the logical date", which this page puts to work.
*Why not the others:* B: the server's clock runs on UTC, three hours ahead of the shop. C: the landing folder may hold many days. D: 3 August was only the day of one example run.

**2. B.** Taught in 'Airflow: the first DAG', in `pipelines/airflow.sh` ("Airflow reads a variable named AIRFLOW__SECTION__KEY as the setting `key` of the section [section] of airflow.cfg ... and a variable wins over the file"). This page adds one more setting there, `ORBIT_SOURCE_SLOTS`, and the command `backfill`.
*Why not the others:* A: the variables win over the file. C: only the database address holds a password, and it is never printed. D: DAGs come from the DAG files.

**3. C.** Taught in 'Airflow: the first DAG', practice step 2: "`airflow dags test` reads the DAG file and runs one DAG run right here, task after task, without the scheduler", with `-c` handing the run its parameters. A backfill, on this page, is the opposite: many runs, started by the real scheduler.
*Why not the others:* A: it runs the tasks for real. B: that is `dags trigger` (and the scheduler starts it as soon as the DAG is unpaused). D: `pytest` runs the tests.

**4. C.** Taught in 'A scheduler from scratch', theory part 6: "layer 0: pickup, rides; layer 1: expect; ...", and "A third worker would not help: there is never a third task ready." On this page ten runs at once give at most 11 tasks at once: ten runs, each at most two wide, with one `pickup` slot.
*Why not the others:* A: `pickup` and `rides` need nothing from each other. B: the layers follow the arrows, not the kind of step. D: a layer is a group of tasks inside one run.

**5. D.** Taught in 'Idempotency: safe to run twice', theory part 6: "'Today' from the clock: `day = date.today()` | a re-run of last night's job, done this morning, processes the wrong day | pass the day in, as our drop's name does (the logical date ...)". This page makes Airflow hand every run its day.
*Why not the others:* A: that is the bug. B and C: speed and leap years are not the problem; the moment of the run is.

**6. D.** Taught in 'Idempotency: safe to run twice', theory part 4: if the process is killed, "the temporary file stays behind: harmless, because no reader looks at it, and the next run of that day removes it. `check-output` reports it as `leftover_temp_file`". On this page, with days running side by side, a young temporary file can also be another day's writer at work, hence `--temp-grace`.
*Why not the others:* A, B and C: those are other problems, or none that the check knows.

**7. A.** Taught in 'Run it every night: cron', theory part 9: a laptop closed at 05:00, or a server down for its update, skips that night, because "cron does not catch up", and the cure named there: "catchup: every missed logical date is run when the scheduler is back". This page shows that catchup exists, and why Orbit leaves it off and uses a backfill.
*Why not the others:* B: that is Airflow's `catchup=True`, not cron. C: cron mails only a job's output, and our server has no mail program. D: no such behavior.

**8. D.** Taught in 'Run it every night: cron', theory part 3, from `man 8 cron`: "when the clock jumps forward by less than 3 hours, the jobs of the skipped hour run right after the jump; when it goes back, the jobs of the repeated hour are not run again". This page shows what Airflow does on the same nights.
*Why not the others:* A, B and C: cron runs on such days, once per job, on the server's clock.

**9. B.** Taught in 'The right version at the right time', theory part 7: "A late-arriving fact is a fact that reaches the warehouse after it happened"; it must get "the version valid at its own moment, not the current one". The same idea runs through this page: a run belongs to the day of its data, not to the moment it is loaded.
*Why not the others:* A: late data is still true data. C: that is a late-arriving dimension, which gets a placeholder row. D: versions follow the fact's moment, not the load's.

**10. B.** Taught in 'Get data from an API', theory part 3: "for a backfill of three years (1,000 days), 2 seconds per day is 2,000 seconds, about 35 minutes, and a limit like that must be planned for"; a good client "does not try to be faster than the limit". This page measures what ten fetches at once do against that limit.
*Why not the others:* A: one key is enough. C: the partner serves old days. D: 429 says "too many requests", nothing about the data.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory parts 1 and 6: the timetable subtracts its interval as 24 real hours, so the run due at 05:00 UTC on 18 February has the logical date 17 February 05:00 UTC, 03:00 on the shop's clock (the 17th lasted 25 hours); `pick_day()` takes the calendar day before the end of the interval, 17 February. Practice step 3 shows the row.
*Why not the others:* A: that is `run_after`, the moment the run was due, not its logical date. B: the logical date is 03:00, not 02:00, and the day is the 17th. D: backfill runs always have a logical date; the empty one belongs to runs started by hand without `-l`.

**2. D.** Theory part 2: `backfill catchup --now 2026-12-29T12:00:00+00:00` printed 1 run with `catchup=False` and 29 with `catchup=True`; "The `catchup_by_default` Dag parameter is now `False` by default."
*Why not the others:* A: `catchup=True` runs every missed night. B: the other way round. C: catchup reaches back to `start_date`, 1 December 2026, not to the data's years.

**3. A.** Theory part 3: the dry run printed `from_date = 2018-01-01 00:00:00+00:00` and the logical dates `2017-12-31 04:00` to `2018-03-29 05:00`; Airflow 3.4.1's trigger timetable compares the window with `run_after`. `pipelines/airflow.sh backfill` passes `2018-01-02T00:00:00-02:00` to `2018-04-01T23:59:59-03:00` and gets the 90 right days.
*Why not the others:* B: Airflow knows no holidays; 1 January was in the list of our own command. C: February 2018 had 28 days. D: a dry run does not look at files.

**4. C.** Theory part 4: the second command created no run ("already exists" 90 times, `--reprocess-behavior none`); `completed` cleared and ran all 90 again; the lake had 24,016 rows, 21,029 orders, 89 days after each, because each task replaces its own day.
*Why not the others:* A and B: Airflow keeps one run per logical date, and the orders step replaces its day instead of adding to it. D: a backfill can be repeated; only two running at the same time are refused.

**5. D.** Theory part 4: the log of `orders` said "11 of 92 rows (12.0%) broke the rules, more than the 10% allowed"; `check` and `report` were `upstream_failed`, the day got no marker, and the `failed` reprocess ran only that day, which failed again.
*Why not the others:* A: Airflow ran the day; our data check refused its file. B: the scheduler ran all 90 runs. C: the file was there; `expect` succeeded.

**6. A.** Theory part 5: `max_active_tis_per_dag=SOURCE_SLOTS` on `pickup` limits that one task over every run of the DAG; the report computes "pickup: 1" from the start and end times in `task_instance`.
*Why not the others:* B: catchup decides which missed nights the scheduler starts. C: the DAG's `max_active_runs` counts scheduled runs; the backfill has its own limit (10 here). D: the landing folder has no rate limit; the partner's API came only in the second experiment.

**7. B.** Theory part 5: wall time ≈ runs × time of one run ÷ runs at once = 90 × 6.67 s ÷ 4 ≈ 150 s; the report measured 155.67 s.
*Why not the others:* A: that is one run, not ninety. C: that would be one run at a time. D: that counts only four runs.

**8. B.** Theory part 6: the plan shows the run of 18 February due at `2018-02-18 02:00:00-03`, 05:00 UTC, with 25 hours since the run before; "Time zone aware Dags that use cron schedules respect daylight savings time."
*Why not the others:* A: the repeated hour was 23:00 to 24:00 of the 17th; 02:00 happened once. C: that is what a fixed `timedelta` schedule would do. D: one run per tick.

**9. A.** Theory part 6: the fixed 24-hour interval leaves the hour from 02:00 to 03:00 of 17 February in no interval (and makes the intervals of 13 and 14 October 2017 overlap by an hour); the shop had 1 order in each of those hours. Our tasks load one calendar day per file and per folder, and the run only names the day.
*Why not the others:* B: no day is lost; every day has its run. C: the scheduler is not involved. D: nothing is selected by the interval's times, so nothing is doubled.

**10. C.** Theory part 1 and practice step 3: the row of the run had an empty `logical_date`, `data_interval_start` and `data_interval_end`, and only `run_after`, the moment of the click; Airflow 3 gives a manual run a logical date only when you pass `-l`. Its tasks logged `day 2018-08-10, manual run`: the parameter `day`, rule 1 of `pick_day()`.
*Why not the others:* A: Airflow does not read our parameter; it is ours. B: every run has its own dates. D: Airflow 3 accepts manual runs without a logical date.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you backfill 90 days of data without creating duplicates?

- **Make every task idempotent on its partition:** the task for day D reads D's input and **overwrites D's partition** atomically (temp file + rename, `INSERT OVERWRITE PARTITION`, `DELETE`+`INSERT` of the day in one transaction, or `MERGE` on a key). Never append. Ours: one folder `day=YYYY-MM-DD` per day in the lake, replaced whole.
- **Take the day from the run, not the clock:** the **logical date / data interval** (or a parameter), so a rerun next month writes the same day.
- **Let the orchestrator keep one run per day:** Airflow keeps one DAG run per logical date (`UNIQUE (dag_id, logical_date)`); `airflow backfill create --reprocess-behavior none` skips days that already have a run, `failed` reruns only failures, `completed` reruns everything by clearing the existing runs, not adding new ones.
- **Get the window right:** `--dry-run` first, check the first and last logical dates. Ours: bare dates gave 89 wrong days (midnight UTC, compared with `run_after`); the window on the shop's clock gave exactly 90.
- **Protect the source and the neighbors:** `--max-active-runs`, a per-task limit or a pool on the task that hits the source; make shared checks tolerate concurrent days.
- **Prove it:** counts per day (rows, distinct keys) before and after a second backfill, reconciled with the source. Ours: 24,016 rows / 21,029 orders / 89 days after the first load and after every one of seven reloads; 24,016 good + 979 rejected + 92 rows of the one refused day = 25,087 rows sent.
- **Handle failures as data, not scheduling:** 1 January failed its quality gate (12% bad rows > 10%) every time; a reprocess repeats work, it does not repair the input.

#### 2. What is the difference between catchup and a backfill?

- **Catchup** is the scheduler's own behavior when a DAG has missed schedule ticks (new DAG with a past `start_date`, paused, scheduler down). `catchup=True`: one run per missed tick since `start_date` (or the last run); `catchup=False`: only the latest tick. **Default `False` in Airflow 3** (`catchup_by_default`), `True` in Airflow 2, which used to flood new DAGs with runs.
- **Backfill** is an explicit request for a range of past dates: `airflow backfill create --dag-id ... --from-date ... --to-date ...` (or the UI). In Airflow 3 it is a database object whose runs (`run_type=backfill`) the scheduler executes, with its own `--max-active-runs` (default 10, separate from the DAG's `max_active_runs`), `--reprocess-behavior`, `--run-backwards`, `--dry-run`; one active backfill per DAG; runs stay queued while the DAG is paused.
- **Measured:** start_date 1 December 2026, asked on 29 December: catchup off 1 run, on 29 runs.
- **When to use which:** catchup for DAGs whose every interval must exist and whose `start_date` is meaningful; backfills for deliberate reloads (bug fixes, new columns, a new pipeline over history), with limits and a dry run. Both need idempotent tasks.

#### 3. What is a logical date, and why should tasks be idempotent on it?

- **Three times per run:** `run_after` (when it is due / was triggered), the **data interval** `[data_interval_start, data_interval_end)` (the period the run covers), and the **logical date** = `data_interval_start`, the run's identity (Airflow 2's `execution_date`).
- **Ours:** run due 2026-12-30 05:00 UTC (02:00 in Sao Paulo), interval 29 → 30 December, logical date 29 December, run id `scheduled__2026-12-30T05:00:00+00:00`. A `CronTriggerTimetable` with `interval=timedelta(days=1)` makes the logical date fall on the day of data; without it, Airflow 3's default cron timetable gives zero-width intervals at the trigger time.
- **Manual runs:** in Airflow 3 a manual run may have **no logical date**; if given, its data interval still ends at the trigger time. Code must handle `None` and decide its rule explicitly (ours: parameter > logical date > end of interval).
- **Idempotent on it:** the task is a **pure function of its date and that date's input**: same date, same output, whenever and however often it runs. That is what makes retries, reruns, catchup and backfills safe (Beauchemin's **functional data engineering**: immutable, overwritten partitions; history rebuilt by rerunning tasks).
- **Anti-patterns:** `date.today()`/`now()` in tasks or data, appends, "last loaded id" state without `depends_on_past`, side effects without an idempotency key.

#### 4. How do you keep a backfill from overloading the source system?

- **Limits at every level:** `[core] parallelism` (32), DAG `max_active_runs` / backfill `--max-active-runs`, DAG `max_active_tasks` (16), per-task `max_active_tis_per_dag` (and `max_active_tis_per_dagrun`), and **pools** shared across DAGs that hit the same system. Over a limit, tasks wait in `scheduled`.
- **Throttle the task that touches the source, not the whole pipeline:** ours has `max_active_tis_per_dag=ORBIT_SOURCE_SLOTS` (default 1) on `pickup`, so ten runs transform side by side while at most one talks to the partner.
- **Measured:** wall time ≈ runs × run time ÷ concurrency: 90 days took 609.67 s at one run at a time, 155.67 s at 4, 90.30 s at 10, 76.43 s at 20; returns diminish because runs share the scheduler. Against the partner's API (3 requests/s per key): one fetch at a time: 562 requests, 16% answered 429, all 90 days; ten at once: 999 requests, 62% answered 429, 27 days failed after five tries, and each fetch was six times slower.
- **Client side:** respect `Retry-After`, exponential backoff with jitter, pace requests below the limit, timeouts, a retry budget; prefer bulk/export endpoints or a replica for history.
- **Operationally:** agree a window with the source's owners, run backwards if recent days matter most, start small (`--max-active-runs 1`, a week) and watch the source's latency and errors before widening.

#### 5. How do time zones and daylight saving time affect scheduled pipelines?

- **Store and compare in UTC; schedule in the business's zone when the business day matters.** Airflow stores UTC; a timetable or pendulum `start_date` gives the DAG its zone; cron schedules in that zone **follow the local clock**: our 02:00 run is 04:00 UTC in Sao Paulo's summer and 05:00 otherwise; on 17 February 2018 (25 hours) the gap between runs was 25 hours. `timedelta` schedules do not adjust.
- **Avoid the hours that do not exist or happen twice:** Sao Paulo changed at midnight (00:00 → 01:00 on 15 October 2017; 00:00 → 23:00 on 18 February 2018); the shop's data has 0 orders in the missing hour, against 2 to 8 on the nights around it. Europe and North America change at 01:00 to 03:00 local, exactly where nightly jobs sit; cron runs skipped-hour jobs after the jump and skips the repeated hour.
- **Data intervals on DST days:** a trigger timetable with a fixed 24-hour `interval` leaves a 1-hour **gap** (17 February 2018) and a 1-hour **overlap** (14 October 2017) between consecutive intervals; `CronDataIntervalTimetable` intervals are contiguous (23 h and 25 h). Selecting rows by interval timestamps would lose or double data (1 order in each of those hours).
- **Partition by the business date:** derive the calendar day in the business zone (we take the day before the interval's end) and load whole local days; a midnight schedule shows why the logical date's own day can be wrong (23:00 of 14 October for the run about 15 October).
- **Keep the time zone database current** (ours 2026f): governments change rules (Brazil abolished DST in 2019).

---

<!-- nav:start -->
**Previous:** [167 · Airflow: the first DAG](167-airflow-the-first-dag.md) · **Next:** [169 · Retries, alerts and limits](169-retries-alerts-and-limits.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 43 iterations)
<!-- nav:end -->
