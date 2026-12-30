# 170 · Passing data and waiting for events

`DE` · `Build` · [Phase 15: Pipelines on a schedule](README.md) · 30 minutes

**Goal:** teach the nightly DAG three manners. Hand small facts from one task to the next (the day, the folder of the day in the lake, the counts) through Airflow's XCom, and measure why only small facts belong there. Wait properly for a file that comes at an unknown time: measure four ways to wait (a sensor that holds its worker, one that gives it back between checks, one that hands its waiting to the triggerer, and the retries of 'Retries, alerts and limits'), and change the DAG's `expect` to the one the numbers favor. And let another DAG start when the day's orders are ready, instead of at a guessed hour: an asset that the `report` task updates, consumers that start on its events, a DAG started by an outside signal, and one task copied at run time for every day that came.

**You will learn:** what an XCom is, where Airflow 3.4 keeps it (a row of the metadata database, one per try), how a return value becomes one, TaskFlow's `@task`, and what an XCom of 50 MB costs, measured; why a task hands on a path and not the data; what a sensor is, its modes `poke` and `reschedule`, `poke_interval`, `timeout` and `soft_fail`, with the slots each way held while it waited; what a deferrable operator and the triggerer are, and why a deferred wait held no slot at all; why `expect` became a rescheduling sensor and not a deferrable one; assets, outlets, asset events and their `extra`, `schedule=[asset]`, and Airflow 3.4's new rule of one run per event (and `batch_asset_events`), with the seconds from the producer's success to the consumer's start; event-driven against schedule-driven scheduling, and an `AssetWatcher` that starts a DAG when a file appears; dynamic task mapping (`.expand`), counted on real runs; and the full answer to "the other team's data arrives late on some days: how does your pipeline cope?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Airflow:** the scheduler of 'Airflow: the first DAG'. It reads **DAG files** (Python files that describe **tasks**, steps of work, and the arrows between them), starts a **DAG run** (one run of the whole DAG) every night, and remembers every run and every **task instance** (one task in one run) in its **metadata database**, the PostgreSQL database `airflow`. Its programs: the **scheduler** (decides what runs now), the **workers** (the processes that run tasks, 32 at most here), the **api-server** (the web page, and the address through which running tasks report), the **dag-processor** (reads the DAG files) and the **triggerer** (waits for events). [`pipelines/airflow.sh`](../../pipelines/airflow.sh) holds their settings and starts and stops them.
- **The nightly DAG:** [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py), six tasks for one day of data: `pickup` (the partner's complete files from the landing folder to the drop folder), `expect` (is the day's file there?), `orders` (load it into the **lake**, our folder of data files, one folder per day), `rides` (a new month of taxi rides, if one came), `check` (the data test over the lake) and `report` (the day's orders and revenue, then the day's marker file `_SUCCESS`).
- **Retry, pool:** a **retry** is a new try of a failed task after a pause; a **pool** is a named number of **slots** shared by every DAG, and a task in a pool runs only when it gets one ('Retries, alerts and limits').

> **From Kenji, head of the machine learning platform:** My training job reads yesterday's orders, and it starts at 04:00 because the nightly job is "usually done by then". On most nights the day is ready at 02:10 and my job waits two hours for nothing; on the nights the partner's file is late, it trains on a day that is not there. Maya's warehouse build has the same guess in it. Please make our jobs start when the day is really ready, and make the nightly job wait for a late file properly instead of failing five times first.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | A late file, the day handed on, a consumer that starts by itself, four ways to wait | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Retries, alerts and limits' (the triggerer, a missing pool, and who is told when a task gives up), whose way of waiting for a late file this page measures and replaces; two from 'Run for a date: backfill and catchup' and three from 'Airflow: the first DAG', the pages that built the DAG; and two from further back, 'Run it every night: cron' (how a file shows that it is complete, which a file sensor relies on) and 'Threads, processes and async' (why one thread can wait for many things at once, which is how the triggerer works). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 170` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **task** is one step of work; a **DAG** is a set of tasks joined by one-way arrows with no loop; a **DAG run** is one run of all of them, for one day of data.

**1.** *(review: 'Retries, alerts and limits')* The nightly DAG's Deadline Alert calls `deadline_missed()` when a run is late. Where does that function run, and why does it hand its file writing and posting to `asyncio.to_thread`?

- A. In the triggerer, one program that waits for many things in one event loop (the part of asyncio that switches between waiting tasks); a blocking write or post would stall every other wait in that loop
- B. In the worker of the failed task, which has no time limit
- C. In the api-server, because only it may post to a webhook
- D. In the scheduler's loop, which must never be blocked

**Your answer:**

**2.** *(review: 'Retries, alerts and limits')* The pool `orbit_lake` was deleted on purpose and a run was started. What happened to `orders`?

- A. It failed at once with "pool not found", and the person on call was paged
- B. It ran in `default_pool` instead
- C. Airflow created the pool with 128 slots by itself
- D. It sat in `scheduled`, never started and never failed, so nothing alerted; only a line in the scheduler's log said "Tasks using non-existent pool 'orbit_lake' will not be scheduled"

**Your answer:**

**3.** *(review: 'Retries, alerts and limits')* On the night with no file, `expect` gave up after its sixth try. Which alerts went out?

- A. Six pages, one per try, and three more for `orders`, `check` and `report`
- B. None: a missing file is not worth an alert
- C. One page, from `expect`'s `on_failure_callback`; the five failed tries were only written down, and `orders`, `check` and `report` became upstream_failed without running, so no callback of theirs fired
- D. One page per task below `expect`

**Your answer:**

**4.** *(review: 'Run for a date: backfill and catchup')* `dags trigger nightly -l 2018-08-03T05:00:00+00:00` gave a run a logical date (Airflow's date of the day of data) before the DAG's `start_date` of 1 December 2026. What happened?

- A. Airflow refused the command
- B. The run loaded 3 August like a backfill run
- C. Airflow created the run with no task instance at all, and the run turned green with nothing done; for past days, use a backfill or the parameter `day`
- D. The run waited in `queued` until 1 December 2026

**Your answer:**

**5.** *(review: 'Run for a date: backfill and catchup')* The data test `check` reads the whole lake. Why did it need a grace of 60 seconds for temporary files once a backfill ran ten days at once?

- A. Because the lake's disk was too slow for ten runs
- B. Because the `orders` step of another day may be writing its temporary file at that very moment: a temporary file younger than the grace is a writer at work, not the leftover of a crash
- C. Because Airflow deletes temporary files after 60 seconds
- D. Because the partner uploads files with a `.tmp` name

**Your answer:**

**6.** *(review: 'Airflow: the first DAG')* That page started the triggerer with the other programs. What did it say the triggerer does, and which tasks of ours used it then?

- A. It starts the DAG runs on the schedule; every task used it
- B. It reads the DAG files every 30 seconds; only `pickup` used it
- C. It sends alerts; only `report` used it
- D. It waits for events (a file that appears, a time that comes) on behalf of "deferred" tasks, which hand their waiting over instead of holding a worker; none of our tasks did that yet, and Airflow's overview calls it optional

**Your answer:**

**7.** *(review: 'Airflow: the first DAG')* With the LocalExecutor, what does a worker process do when it is handed a task instance?

- A. It reads the DAG file again (34 ms in its log), finds its task, and calls the operator; it reports "started" and "succeeded" through the api-server's Execution API, not by writing to the metadata database itself
- B. It runs a copy of the scheduler
- C. It downloads the task from the metadata database as compiled code
- D. It waits for the dag-processor to send it the task's function

**Your answer:**

**8.** *(review: 'Airflow: the first DAG')* A run was started by hand with `-c '{"day": "2018-08-05"}'`. Where did Airflow keep that parameter?

- A. In the DAG file, rewritten by the scheduler
- B. In the task's log only
- C. In the column `conf` of the run's row in the table `dag_run`, as `{"day": "2018-08-05"}`
- D. In an environment variable of the worker

**Your answer:**

**9.** *(review: 'Run it every night: cron')* The partner uploads the day's file into the landing folder. Which signs did that page agree with the partner, so that `pickup` never takes a half-uploaded file?

- A. A temporary name while uploading (`orders_2018-08-03.csv.part`, renamed when complete), or a marker file `NAME.done` uploaded after it, or, for a partner who does neither, a settle time (no change for N seconds)
- B. The file's size must be over 1 MB
- C. The partner sends an e-mail when it is done
- D. `pickup` waits until 06:00, when every upload is finished

**Your answer:**

**10.** *(review: 'Threads, processes and async')* 100 calls that each wait 50 ms took 5.26 s one after another. How long did 100 async tasks (`async def` with `await`, all at once in one thread) take, and why?

- A. 5.26 s too: one thread can only do one thing at a time
- B. 0.32 s: while one task waits at an `await`, the event loop runs the others, so the 100 waits overlap; what is left is the work of the calls themselves
- C. 0.05 s exactly: async code removes every cost
- D. 50 s: async code adds a second per call

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How tasks hand each other small facts, how a task waits for something that comes at an unknown time (four ways, measured), why the nightly DAG's `expect` became a sensor, how one DAG starts another when its data is ready, how a DAG starts on a signal from outside, how one task is copied at run time, and the whole answer to late data from another team. Every new word is explained the first time it appears. Every number comes from runs on this server with Airflow 3.4.1; the commands are in the practice and in [labs/170-passing-data-and-waiting-for-events/](../../labs/170-passing-data-and-waiting-for-events/), with all the results in its [results.md](../../labs/170-passing-data-and-waiting-for-events/results.md).

### 1. Three things a night needs that arrows do not give

The arrows of the nightly DAG say **when** a task may start: after the tasks it needs have succeeded. Three things they do not say:

1. **What one task tells the next.** `orders` knows how many rows it loaded and where it put them; `report` would like to say so in its message. Think of a relay race: the arrow is "run when your teammate arrives", and the baton is what passes between them. Airflow's baton is the **XCom**. It must be light: a baton, not the runner's luggage.
2. **How to wait for something that comes at an unknown time.** The partner's file usually lands before 02:00, and on some nights at 02:40. Waiting for a parcel, you can stand at the door (holding yourself busy), look out every five minutes and do other things in between, or ask the neighbor to ring when it comes. Airflow has all three, and part 3 measures them.
3. **How another DAG knows that our data is ready.** Kenji's job starts at 04:00 on a guess. A newspaper subscription is better than "come to the kiosk at four": the paper comes when it is printed. Airflow's subscription is an **asset**, and part 6 measures how fast it delivers.

### 2. XCom: a small value from one task to the next

An **XCom** ("cross-communication") is a named value that a task stores for other tasks of the same run. Three ways to make one:

- **Return a value.** Whatever the function of a `PythonOperator` (or a `@task`) returns is stored under the key `return_value`. Airflow's XCom page: operators "auto-push their results into an XCom key called `return_value` if the `do_xcom_push` argument is set to `True`" (it is, by default).
- **A sensor's result.** A sensor's check may return `PokeReturnValue(is_done=True, xcom_value=...)`: "done, and here is what I found".
- **Push by hand**, `ti.xcom_push(key="rows", value=347)`; another task reads it with `ti.xcom_pull(task_ids="orders", key="rows")` (`ti` is the task instance Airflow hands the function).

**TaskFlow** is the shorter way to write this: tasks as Python functions marked `@task`, and passing one task's result to another draws the arrow and moves the value:

```python
from airflow.sdk import task


@task
def days_ready(triggering_asset_events=None) -> list[str]:
    return ["2018-08-03", "2018-08-04"]  # stored as this task's XCom "return_value"


@task
def summarize(day: str) -> dict:
    return {"day": day}  # Airflow pulled the value for us and handed it in


summarize(days_ready())  # one call inside the other: the arrow, and the XCom between them
```

**What the nightly DAG hands on now.** We read the XComs of a real run in the metadata database (`labs/170-passing-data-and-waiting-for-events/xcom.py nightly`):

| Task | What it returned (its XCom) | Bytes |
|---|---|---|
| `pickup`, `check` | nothing | 0 |
| `rides` | nothing: skipped, no months of rides came | 0 |
| `expect` | `{"day": "2018-08-16", "file": ".../drops/orders/orders_2018-08-16.csv"}` | 125 |
| `orders` | `{"day": "2018-08-16", "rows": 353, "rejected": 11, "partition": ".../lake/orders/day=2018-08-16"}` | 151 |
| `report` | the same, plus the report's numbers: `"orders": 318, "items": 353, "revenue": 42217.31` | 201 |

`report` pulls the counts of `orders` (`ti.xcom_pull(task_ids="orders")`) and puts them, with the report's numbers, into the event of part 6. Notice what travels: the day's **folder** in the lake and a few numbers. The rows stay in the folder, and the next task that needs them reads them from there.

**Where an XCom lives.** In the metadata database. In Airflow 3.4 the table is `xcom_v2`, with the value in a column of type JSONB (PostgreSQL's binary form of JSON, the text format `{"rows": 347}`), and one row per task **try**: the model's own docstring says "XCom values stored per task attempt", and the XCom page warns that "XComs therefore can't be used to persist state across task retries". A task does not write the row itself: since Airflow 3 a running task talks only to the api-server ('Airflow: the first DAG'), so a value travels from the worker over HTTP to the api-server, which writes it into PostgreSQL, and back the same way when another task pulls it.

**How big may it be?** The page answers in words: XComs "are only designed for small amounts of data; do not use them to pass around large values, like dataframes". It gives no number, so we measured one. The lab DAG `xcom_sizes` pushes texts of random characters (random, so that PostgreSQL cannot shrink them by compression) through XCom and pulls them in the next task, three times for each size:

| Size of the value | Time of the task that pushes it | Bytes kept in `xcom_v2` | Time of the task that pulls it |
|---|---|---|---|
| 1 KB | 0.53 s | 1,012 | 1.39 s |
| 100 KB | 0.57 s | 100,008 | 1.43 s |
| 1 MB | 0.64 s | 1,000,008 | 1.50 s |
| 10 MB | 1.86 s | 10,000,008 | 1.89 s |
| 50 MB | 15.77 s | 50,000,008 | 5.12 s |

How to read it: nothing refused 50 MB, and every byte was kept (`pg_column_size`, PostgreSQL's count of the bytes it stores; random text does not compress). But the push took 15.77 s instead of 0.53 s, the pull 3.7 s more, and the metadata database (the one every part of Airflow reads all the time) grew by 50 MB for one try of one task; a mapped task with 100 copies, or a retry, multiplies that. The whole nightly run hands on 477 bytes.

**What to pass instead.** A **reference** to the data: a path, a partition (`lake/orders/day=2018-08-03`), a table name, a key in an object store (a service such as S3 that keeps files by name). The task that needs the data reads it from there, where it already is, in a format made for data. Airflow also lets you plug in an **XCom backend** (the code that stores XComs: "A backend is a subclass of `BaseXCom`"), for example its object storage backend, which keeps large values in files and only a reference in the database; the page: "object storage is recommended for efficiently handling larger data." Even then, a value that big is usually a sign that two tasks should share a table, not a message.

### 3. Waiting for a file: sensors, poke and reschedule

A **sensor** is a task whose job is to wait until something is true: a file exists, a row appeared in a table, a time has come. It **pokes** (checks) every `poke_interval` seconds, and ends with success when a check is true. Its other settings:

- `timeout`: how long it may wait in all. Airflow's page: "This timeout is measured from the first execution attempt, not per poke." At the timeout the sensor fails with `AirflowSensorTimeout`, and Airflow never retries that ('Retries, alerts and limits' quoted the retry policy: it "always fail[s] the task immediately").
- `soft_fail`: at the timeout, mark the task **skipped** instead of failed ("the sensor will be marked as `SKIPPED` instead of `FAILED` when the timeout is reached"). Useful for an input that is nice to have; dangerous for one that must come, because the tasks below a skipped task are skipped too, and the run is green.
- `mode`, the big choice:
  - **`poke`** (the default): the sensor is one long try that checks, sleeps in the worker, checks again. "The Sensor takes up a worker slot for its entire runtime."
  - **`reschedule`**: each check is a short try; when it is false, the task ends that try and asks to be started again `poke_interval` seconds later, and waits in the state **up_for_reschedule**. "The Sensor takes up a worker slot only when it is checking, and sleeps for a set duration between checks."

A **worker slot** is one of the places where the executor runs a task: our LocalExecutor has 32 (`parallelism`). A pool's slots ('Retries, alerts and limits') are taken the same way: a running task holds one, a task waiting between checks does not.

**Measured: four ways to wait for the same file.** The lab file [dags/waiting_lab.py](../../labs/170-passing-data-and-waiting-for-events/dags/waiting_lab.py) has four DAGs with one task each, all in a pool `lab_wait` of **4 slots** (a small shared resource, so that holding slots shows). [waiting.py](../../labs/170-passing-data-and-waiting-for-events/waiting.py) starts 8 runs of one of them, each waiting for its own file, writes the 8 files **60 seconds** later, and every half second reads the metadata database. Three measurements of each way, medians:

| Way (lab DAG) | Slots held at most while waiting | Waiting outside a slot | Slot-seconds while waiting | File noticed after (median, slowest) | Tries |
|---|---|---|---|---|---|
| Poke (`wait_poke`) | 4, the whole time | none: 4 more runs could not even start | 188 | 0.86 s, 2.35 s | 1 |
| Reschedule (`wait_reschedule`) | 4, only during the short checks | up_for_reschedule (80 checks rescheduled) | 22 | 1.34 s, 2.14 s | 1 |
| Deferrable (`wait_deferrable`) | 0 | 8 deferred, in the triggerer | 0 | 3.95 s, 4.68 s | 1 |
| Fail and retry (`wait_retries`) | 4, only during the tries | up_for_retry | 7 | 40.38 s, 41.08 s | 5 |

All checked every 5 s. The retries paused 4 to 8 s after the first try, then twice as long each time (with a random part, at most 60 s), so the fifth try came about 40 s after the file.

How to read the column **slot-seconds**: it adds up, every half second, how many slots of the pool were taken, times half a second. **slot-seconds = Σ (slots taken × 0.5 s)**, read out loud: "for each half second, the slots taken times half a second, all added up". A worked example: 4 sensors that each hold a slot for the 47 seconds between the first measurement and the files give 4 × 47 = 188 slot-seconds, close to the 188 measured for poke mode. It is the worker time that waiting took away from everything else.

What it means. **Poke** noticed the files fastest (0.86 s), but held every slot of the pool for the whole minute: the other 4 runs, and anything else in the pool, could not start at all. **Reschedule** gave back almost everything (22 slot-seconds against 188, about one eighth) and still noticed the file within 1.34 s, at the cost of many short tries (80 checks rescheduled, each one a small job for the scheduler). **Deferrable** held nothing, and all 8 runs waited at once; it noticed a little later (3.95 s), because the trigger looks every 5 s and the task then goes back into the queue for a worker to finish it. **Retries** noticed the file 40 s late, because a retry comes only after its pause, and its tries count as failures.

### 4. Deferrable operators and the triggerer

A **deferrable** operator can hand its waiting over. When its first check is false, it calls `self.defer(trigger=..., method_name="execute_complete")`: its try ends, the task goes into the state **deferred**, and the **trigger** (a small piece of Python that waits for one thing) is handed to the **triggerer**. Airflow's page: "When an operator defers, execution moves to the triggerer, where the trigger specified by the operator will run", and "the task no longer occupies a worker slot". When the trigger fires, the task is put back in the queue and a worker runs `execute_complete`, which finishes the job.

The triggerer is the parcel neighbor of part 1, and it can watch many doors at once, for a reason 'Threads, processes and async' measured: it runs every trigger in **one event loop** (the part of asyncio that switches between tasks that wait). The page: "Triggers are small, asynchronous pieces of Python code designed to run in a single Python process", and their `run` method "must be asynchronous". So a trigger must never block (no `time.sleep()`, no ordinary file copy or HTTP call) and must be cheap; and "You should assume that a trigger instance can run more than once" (after a triggerer restarts, for example), so it must be safe to repeat. A deferred task also takes no pool slot: "By default, tasks in a deferred state don't occupy pool slots."

Our lab used `FileSensor(deferrable=True)` from the standard provider (its check, in the worker, uses the connection `fs_default`, a stored setting that says which folder the paths start from; ours has none, and the paths are absolute). Its trigger, `FileTrigger`, looks for the file every `poke_interval` seconds inside the triggerer. In the table of part 3: 8 tasks deferred at once, 0 slots of the pool and 0 worker processes busy with them, against 4 slots held and 4 runs stuck for poke; the file noticed 3.95 s after it came (median), against 0.86 s for poke.

(Airflow can even start a task in the triggerer without going through a worker first, `start_from_trigger`, for operators that support it; the page notes that "XCom values won't be resolved at this stage".)

### 5. Which way the nightly `expect` waits now, and why

'Retries, alerts and limits' made `expect` wait for a late file by failing: 5 retries with pauses that double (5, 10, 20, 40 minutes, then the cap of 60), each retry picking up again first. It worked, and the measurement of part 3 shows what it cost. We compared the four ways on what matters for one nightly file:

| | Retries (until now) | Poke | Reschedule | Deferrable |
|---|---|---|---|---|
| Slots held while waiting | none between tries | one, all the time | one, only during each check | none |
| Notices the file after | up to the next pause: 40 s in the lab; up to 60 minutes with the real settings | at most `poke_interval` | at most `poke_interval` | at most the trigger's `poke_interval` |
| How long it waits in all | 135 to 190 minutes, set by the backoff's random part | `timeout`, exactly | `timeout`, exactly | `timeout`, exactly |
| What the grid and the alert file show | 5 "failed" tries, 5 alert lines | one running task | one task, up_for_reschedule | one deferred task |
| Retries left for a real crash | none (they were spent on waiting) | all | all | all |
| Can run our check (pickup, then look) | yes | yes | yes | no: the check moves files and may call the partner's API, blocking work that cannot run in the triggerer's loop, and must not run twice |

**The decision.** `expect` is now a `PythonSensor` in **reschedule** mode: every check runs `wait_for_file()`, which picks up again (under the pickup lock of 'Retries, alerts and limits') and then runs the same `expect` command as before; exit code 3 means "not yet" and returns `False`; a found file returns `PokeReturnValue(is_done=True, xcom_value={"day": ..., "file": ...})`. It checks every **5 minutes** (`ORBIT_WAIT_POKE=300`) for at most **3 hours** (`ORBIT_WAIT_TIMEOUT=10800`), and keeps the usual 3 retries for real crashes.

- **Not retries**, because a late file is not a failure: the sensor notices it within 5 minutes instead of up to an hour, waits exactly 3 hours instead of "135 to 190 minutes", writes no alert lines for normal waiting, and keeps its retries for crashes.
- **Not poke**, because it would hold a worker (and, in a backfill of late days, many workers) for hours; and its one long try would be stopped by `execution_timeout` (30 minutes) long before the 3 hours.
- **Not deferrable**, although it holds nothing at all, because our check is not a cheap look at a file: it is the pickup, which moves files, writes the manifest, and with `ORBIT_ORDERS_SOURCE=api` asks the partner's API. That work belongs in a worker. A deferrable version would need a second wait inside the triggerer (a `FileTrigger` on the landing folder) and still a worker for the pickup; for one waiting task per night it would save the 22 slot-seconds per 50 seconds of waiting, about one short check every 5 minutes. If Orbit one day waits for hundreds of files at once, a deferrable sensor on the landing folder in front of `pickup` is the change to make, and the measurement of part 3 is the reason.
- **Why 3 hours:** the run's deadline is 4 hours after it was queued (06:00 on the shop's clock). A sensor that gives up at about 05:00 pages once, saying that the file has not come, with an hour left to call the partner. With a timeout after the deadline, the person would get two pages for one problem: "late" first, then "missing".

**Measured on the real nightly DAG**, with short settings (a check every 10 s, a timeout of 120 s): three days were started without their file, and the file was uploaded 45 s later. Each time `expect` was rescheduled 4 times, succeeded 0.2 to 1.4 s after the upload (luck of timing: it can be up to one `poke_interval`, here 10 s, 5 minutes for real), and the day reached the warehouse 16 s after the upload. A day whose file never came (2018-08-17) failed at the timeout, 2 minutes after its first check, in its first try, with 11 checks; the tasks below became upstream_failed; one page was written, "expect gave up after 1 of 4 tries, day 2018-08-17: the day's file has not come within the wait (the sensor's timeout)", with the runbook's new section; no event, no consumer run.

### 6. One DAG starts another: assets

An **asset** is Airflow 3's name for a piece of data that tasks produce and DAGs wait for (Airflow 2.4 to 2.10 called it a **dataset**, hence "dataset-driven scheduling"). It has a name and a **URI** (an address such as `s3://bucket/orders`), which Airflow only compares and never opens. Ours is in [`src/orbit/pipelines/assets.py`](../../src/orbit/pipelines/assets.py):

```python
from airflow.sdk import Asset

LAKE_ORDERS = Asset(name="orbit_lake_orders", uri="x-orbit://lake/orders", group="orbit_lake")
```

The scheme `x-orbit` is made up on purpose: Airflow checks and rewrites the URIs of schemes it knows (`s3`, `file`, `postgres`), and leaves a scheme that starts with `x-` alone. The folder of each day travels in the event instead, because it differs from one computer to another.

Three pieces make it work:

1. **An outlet.** The `report` task declares `outlets=[LAKE_ORDERS]`: "I write this asset". `report` runs only after `check` passed and writes the day's marker, so its success means "one more day is ready".
2. **An asset event.** When the task **succeeds**, Airflow records an **asset event** in the table `asset_event`: which asset, which task of which run, when, and a small dictionary, `extra`, that the task filled (`outlet_events[LAKE_ORDERS].extra = {...}`): ours carries the day, the day's folder, the report's numbers and the counts of `orders`. The page: "Airflow marks an asset as `updated` only if the task completes successfully. If the task fails or if it is skipped, no update occurs".
3. **A consumer.** A DAG with `schedule=[LAKE_ORDERS]` is started by the event, and reads what started it from `triggering_asset_events` (for each asset, its events).

**Airflow 3.4 changed the counting.** Before, a consumer took all the events that had piled up in one run. The 3.4 page: "Asset-triggered Dags create one Dag run per event by default", and "Set `batch_asset_events=True` on the timetable to consume queued events together in one run" (`schedule=AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True)`). Two lab consumers, [dags/events_lab.py](../../labs/170-passing-data-and-waiting-for-events/dags/events_lab.py), `orders_ready` (the default) and `orders_ready_batched`, each turn their events into a list of days and copy a task once per day (part 8). Measured with [events.py](../../labs/170-passing-data-and-waiting-for-events/events.py) `assets`:

| What happened | Events | Runs of `orders_ready` (one per event) | Runs of `orders_ready_batched` (batched) | Runs of `warehouse` (batched, one at a time) |
|---|---|---|---|---|
| 5 days started one after the other (about 6 s apart) | 5 | 5 | 5 | 3 (1, 2 and 2 events) |
| A backfill of 10 days, 10 runs at once | 10, within 14 s | 10, one copy of `summarize` each | 5, with 1, 2, 3, 2 and 2 events (and as many copies) | 3, with 1, 8 and 1 events |

Speed: from `report`'s success to the asset event, 0.03 s; to the consumer's run being queued, about 0.6 s; to the warehouse's first task, **0.96 to 1.04 s** (four days, measured when the warehouse was idle). The backfill's runs record events like any other run, so a backfill starts the consumers too. With one run per event, ten days give ten runs; batched, a consumer takes what piled up while it was busy or between two looks of the scheduler. The warehouse, which may run once at a time (`max_active_runs=1`) and takes 11 to 15 s, took 8 days in one build.

**More ways to write a schedule on assets.** `schedule=(A & B)`: start when both have been updated since the last run ("triggered only after all of the specified assets have been updated"; Airflow 3.4 batches such a schedule by itself); `schedule=(A | B)`: when either is. `AssetOrTimeSchedule(timetable=..., assets=...)` runs "both on a timetable and when assets update", for a consumer that must also run on quiet days. An **AssetAlias** lets a task decide at run time which asset it wrote.

**The older ways, and why assets are better.** Before datasets, one DAG waited for another with an `ExternalTaskSensor` (a sensor that waits until a task of another DAG, for the same date, has succeeded) or started it with a `TriggerDagRunOperator` (a task that starts another DAG). The first ties the two DAGs to matching schedules (it looks for the other DAG's run of the same logical date) and must wait somewhere, in a slot or in the triggerer; the second makes the producer know, and start, every consumer. With an asset, the producer only says what it wrote, and any number of consumers subscribe; Airflow's web page shows, for each asset, which task writes it and which DAGs wait for it.

**The warehouse now waits for the day.** The warehouse DAG of 'CI/CD for data' (`pipelines/dags/warehouse.py`, which runs `dbt build` from the released project) started at 04:00. Its schedule is now `AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True)`, with the rest unchanged (no catchup, one run at a time, its retries and alerts): it starts about a second after the day's orders are ready, and the days that pile up while it builds go into one build, as the 8 days above did.

### 7. Event-driven or schedule-driven

A **schedule-driven** pipeline starts at fixed times, whatever the data is doing: our nightly DAG at 02:00. An **event-driven** pipeline starts when something happens: a file lands, a message arrives in a queue, a table is updated. The asset consumers of part 6 are already event-driven, inside Airflow: the event is a task's success. Airflow 3 can also take events from **outside**: an **AssetWatcher** is a trigger attached to an asset, and when the trigger fires, Airflow records an event of the asset, which starts its consumers. The event-driven page: "It monitors an external event source, such as a message queue, and triggers an asset update when a relevant event occurs", and only triggers built for it may be used ("only a subset that inherit from `BaseEventTrigger` are compatible"), because "Scheduling under such conditions can lead to infinite rescheduling": a trigger whose condition stays true (a file that stays there) would fire again and again.

The lab DAG `partner_signal` is started by a file: its asset has a watcher with `DirectoryFileDeleteTrigger` (standard provider), which watches the inbox every 5 s for `ready.flag`, deletes it, and fires. Measured with `events.py signal` (5 files, 20 s apart): the event came 4.03 s after the file (median; the watcher looks every 5 s), the run was queued after 4.79 s and finished after 6.02 s, and every flag was deleted, so each file started exactly one run.

| | Schedule-driven | Event-driven |
|---|---|---|
| Starts | at fixed times | when the data or a signal comes |
| Late input | the run fails or waits (a sensor) | the run starts later, by itself |
| Early input | waits for the clock | starts at once |
| Quiet day, no input | still runs (and can say "nothing came") | does not run: silence must be watched separately (a deadline, a freshness check) |
| Many inputs at once | one run per tick | one run per event, or batched |
| Easy to reason about | yes: "it runs at 02:00" | harder: when it runs depends on others |

Most real platforms mix them, as Orbit now does: the nightly DAG is schedule-driven (the partner promises a file per day, and a missing day must be noticed at a known time), and everything downstream of it is driven by its asset.

### 8. Dynamic task mapping: one task, copied at run time

Sometimes the number of tasks is known only when the run happens: the days in the events that started a consumer, the months of rides that came, the files in a folder. **Dynamic task mapping** writes the task once and copies it at run time, once per item of a list that an earlier task returned:

```python
summarize.expand(day=days_ready())  # one copy of summarize per day in the list
```

The mapping page: "Unlike a Python for-loop executed at DAG parse time, task mapping defers task creation until runtime", and "Right before a mapped task is executed the scheduler will create _n_ copies of the task, one for each input." Each copy has a **map_index** (0, 1, 2 ...; ours shows its day instead, with `map_index_template`), its own log, its own retries and its own XCom. `partial()` gives the settings that are the same for every copy, `expand()` the ones that differ. Limits: `max_map_length`, "the maximum number of tasks that `expand` can create – the default value is 1024"; `max_active_tis_per_dag` on a mapped task counts every copy in every run; and "If the input is empty (zero length), no new tasks will be created and the mapped task will be marked as `SKIPPED`."

Counted on our runs: in the backfill of ten days, `orders_ready` made 10 runs with 1 copy of `summarize` each, and `orders_ready_batched` 5 runs with 1, 2, 3, 2 and 2 copies: the same 10 days, cut differently, and the DAG file did not change.

Why not a `for` loop in the DAG file? A loop at the top of the file runs at every read of the file (2,880 times a day, 'Airflow: the first DAG'), must know the list at that moment (reading a folder or a database at parse time, which that page measured as costly), and changes the DAG's shape under the scheduler whenever the list changes. Mapping keeps the DAG file fixed and makes the copies inside one run.

### 9. The other team's data arrives late: the whole answer

Put together, this is what Orbit's pipeline does when the partner's file is late, each step measured on this page or the one before:

1. **Wait, with a limit.** `expect` checks every 5 minutes for 3 hours, picking up before each check, holding no worker in between (part 5). A file at 02:40 is loaded by about 02:45.
2. **Tell a person in time, once.** At 05:00 without a file, the sensor fails and pages: "the day's file has not come within the wait", with the runbook's section; there is still an hour before the 06:00 deadline, and nothing pages twice ('Retries, alerts and limits').
3. **Nothing builds on a missing day.** No `report` success, no asset event, so no consumer starts (part 6): Kenji's training and Maya's warehouse wait instead of reading half a day.
4. **Everything downstream starts when the day is ready**, a few seconds after `report`, whether that is 02:10 or 04:50 (part 6), instead of at a guessed hour.
5. **When the file comes after the timeout**, the day is run again with one command, `pipelines/airflow.sh backfill DAY DAY --reprocess-behavior failed` ('Run for a date: backfill and catchup'): safe, because every step replaces its day; its `report` then records the event, and the consumers run.
6. **Make lateness visible and agreed.** Agree a delivery time with the partner (a **data contract**: what comes, in which shape, by when), count the late nights, and say how late the data is wherever it is shown: the event's `extra` carries the day, and a freshness check (the newest day compared with today) belongs in the warehouse.
7. **Rows that are late inside the data** (yesterday's orders in today's file) are a different problem, solved where the tables are built: 'Rebuild everything or only what is new?' measured why a model must filter by arrival time, not by event time.
### Key terms

| Term | Meaning |
|---|---|
| **XCom** | "Cross-communication": a small value one task hands to another, kept in the metadata database (Airflow 3.4: table `xcom_v2`, one row per key and try) |
| **return_value** | The XCom key under which Airflow stores what a task's function returns, by itself |
| **TaskFlow** | Airflow's way of writing tasks as Python functions with `@task`; passing one task's result to another draws the arrow and moves the value through XCom |
| **XCom backend** | The code that stores XComs; a custom one (or the object storage backend) keeps large values in files and only a reference in the database |
| **Sensor** | A task that waits until a condition is true, checking ("poking") every `poke_interval` seconds, for at most `timeout` seconds |
| **Poke mode** | A sensor that runs as one long try and sleeps between checks, holding its worker slot (and pool slot) the whole time |
| **Reschedule mode** | A sensor whose every check is a short try; between checks it gives its slot back and waits in the state `up_for_reschedule` |
| **soft_fail** | A sensor setting: at the timeout, mark the task `skipped` instead of `failed` |
| **Deferrable operator** | A task that can hand its waiting to the triggerer (`self.defer(trigger=...)`) and leave the worker; it comes back on a worker when the trigger fires |
| **Trigger** | A small piece of async Python that waits for one thing (a file, a time, a message) inside the triggerer, and fires an event |
| **Triggerer** | The Airflow program that runs many triggers in one event loop; it also runs deadline callbacks and asset watchers |
| **Asset** | Airflow 3's name for a piece of data that tasks produce and DAGs wait for, named by a name and a URI (a "dataset" in Airflow 2.4 to 2.10) |
| **Outlet** | An asset a task declares it writes (`outlets=[...]`); when the task succeeds, Airflow records an asset event |
| **Asset event** | The record "this asset was updated, by this task of this run", with a small dictionary `extra` |
| **Dataset-driven scheduling** | Starting a DAG when the data it needs has been updated (`schedule=[asset]`), instead of at a fixed time |
| **batch_asset_events** | Airflow 3.4's setting of an asset schedule: take the events that piled up together in one run; without it, one run per event |
| **Event-driven scheduling** | Starting a DAG when something happens outside Airflow (a file, a message in a queue), through an `AssetWatcher` |
| **Schedule-driven scheduling** | Starting a DAG at fixed times (a cron line or another timetable), whatever the data is doing |
| **AssetWatcher** | A trigger attached to an asset: when it fires, Airflow records an event of the asset, which starts the DAGs scheduled on it |
| **Dynamic task mapping** | One task written once and copied at run time, once per item of a list an earlier task returned (`.expand(...)`); each copy has a `map_index` |
| **Late-arriving data** | Data that comes after the time it was expected; here, a partner's file after 02:00 |

### Common mistakes

- Putting data into XCom: a 50 MB XCom took 15.77 s to store (1 KB: 0.53 s) and lives in the metadata database, which every part of Airflow reads. Hand on a path or a partition, never the rows.
- Expecting an XCom to survive a retry: in Airflow 3.4 each try has its own XCom rows, and a new try starts without the old ones.
- A sensor in poke mode for a long wait: it holds a worker slot and a pool slot for hours, and blocks other tasks of the same pool (we measured 4 of 4 slots taken and 4 sensors that could not even start).
- A sensor without a timeout, or with a timeout after the run's deadline: it waits forever, or pages twice (once as "late", once as "missing").
- `soft_fail=True` on data that must come: the day is skipped, everything below it is skipped, the run is green, and nobody notices a missing day.
- Waiting for a late file with retries: every check is a "failure", the waits grow with the backoff, and the file waits up to the next pause; and the retries are no longer free for real failures.
- Heavy or blocking work inside a trigger: triggers share one event loop in the triggerer, must be async, and may run more than once.
- A consumer at a fixed hour after its producer ("the nightly job is usually done by 04:00"): it waits for nothing on good nights and reads a day that is not there on bad ones. Schedule it on the producer's asset.
- Forgetting that Airflow 3.4 starts one consumer run per asset event: after a backfill of 90 days, a consumer that rebuilds everything runs 90 times. Use `batch_asset_events=True` for such consumers.
- An event trigger whose condition stays true (a file that is not deleted): it fires again and again, and starts runs forever.
- Building tasks in a `for` loop at the top of the DAG file from data that changes: the loop runs at every read of the file, and the DAG changes shape under the scheduler. Map at run time with `.expand`.

### Read more

- Airflow documentation, [*XComs*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/xcoms.html): small values, `return_value`, custom and object storage backends. All Airflow pages linked here are for version 3.4.1, the one installed.
- Airflow documentation, [*Sensors*](https://airflow.apache.org/docs/apache-airflow/stable/core-concepts/sensors.html): poke and reschedule, `timeout`, `soft_fail`.
- Airflow documentation, [*Deferrable Operators & Triggers*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/deferring.html): how a task defers, what a trigger may do, pools and deferred tasks.
- Airflow documentation, [*Asset-Aware Scheduling*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/asset-scheduling.html): outlets, consumers, `triggering_asset_events`, conditions, `batch_asset_events`.
- Airflow documentation, [*Event-driven scheduling*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/event-scheduling.html): `AssetWatcher` and which triggers may drive it.
- Airflow documentation, [*Dynamic Task Mapping*](https://airflow.apache.org/docs/apache-airflow/stable/authoring-and-scheduling/dynamic-task-mapping.html): `expand`, `partial`, `max_map_length`, empty lists.
- The standard provider's documentation, [*FileSensor*](https://airflow.apache.org/docs/apache-airflow-providers-standard/stable/sensors/file.html): the file sensor and its deferrable mode.
- Maxime Beauchemin, *Functional Data Engineering: a modern paradigm for batch data processing* (2018, an essay on Medium), the essay of this phase: tasks as pure functions, each writing (and on a rerun, overwriting) its own immutable partition. Once data lives in partitions like that, a task has no reason to hand on rows: the partition's name is enough, which is what our XComs carry.
## Practice

Everything runs in two **terminals** (text windows where you type commands), both in the project folder: `cd ~/orbit`. No graphics card is needed. Airflow's tables are in its own database `airflow`. The nights of this practice use a practice folder, `/tmp/orbit-170`, so your `data/` folder keeps its lake. The only thing that touches the shop's database `orbit` is the warehouse DAG of 'CI/CD for data', which rebuilds its schemas `analytics*` there, as it does every night (nothing in `public` changes).

What is new in the project (read the tops of the files; each one explains itself):

- [`src/orbit/pipelines/assets.py`](../../src/orbit/pipelines/assets.py): the asset `LAKE_ORDERS`, the facts of its events (`event_extra`), the days of a list of events (`days_of`).
- [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py): `expect` is a `PythonSensor` in reschedule mode (`wait_for_file()`); `orders`, `rides` and `report` return small values (XComs); `report` has the outlet `LAKE_ORDERS` and fills its event. [`src/orbit/pipelines/nightly_steps.py`](../../src/orbit/pipelines/nightly_steps.py): `loaded_counts()`, `read_report()`, `report_path()`. [`src/orbit/pipelines/nightly_policy.py`](../../src/orbit/pipelines/nightly_policy.py): `ORBIT_WAIT_POKE`, `ORBIT_WAIT_TIMEOUT` (and no more `ORBIT_EXPECT_RETRIES`), the alert of a sensor that timed out.
- [`pipelines/dags/warehouse.py`](../../pipelines/dags/warehouse.py): started by `LAKE_ORDERS`, with `batch_asset_events=True`, instead of at 04:00.
- [`pipelines/airflow.sh`](../../pipelines/airflow.sh): `ORBIT_LAB_DAGS`, a second folder of DAG files for practice. [docs/runbooks/nightly.md](../../docs/runbooks/nightly.md): the section on a missing file.
- [labs/170-passing-data-and-waiting-for-events/](../../labs/170-passing-data-and-waiting-for-events/): the lab DAGs (`dags/waiting_lab.py`, `dags/events_lab.py`, `dags/xcom_lab.py`) and the scripts that measure them (`waiting.py`, `events.py`, `xcom.py`), with [results.md](../../labs/170-passing-data-and-waiting-for-events/results.md).

### 1. Airflow with the lab's DAGs and short waits (2 min)

Play the partner for 1 to 12 August, release the dbt project into the practice folder (the warehouse DAG builds from a release, 'CI/CD for data'), and restart Airflow with short waits and the lab's DAGs. These are **environment variables** (named values a program inherits from the terminal that starts it); Airflow's programs pass them on to every task:

```bash
export ORBIT_DATA=/tmp/orbit-170 ORBIT_TODAY=2018-08-13
export ORBIT_LAB_DAGS=labs/170-passing-data-and-waiting-for-events/dags ORBIT_LAB_INBOX=/tmp/orbit-170/inbox
export ORBIT_WAIT_POKE=10 ORBIT_WAIT_TIMEOUT=120 ORBIT_RETRY_DELAY=4
for day in $(seq -f "2018-08-%02g" 1 12); do
    uv run python -m orbit.pipelines.landing upload $day --landing $ORBIT_DATA/landing/orders
done
uv run python -m orbit.pipelines.release deploy --working-tree
pipelines/airflow.sh stop
pipelines/airflow.sh start
source pipelines/airflow.sh      # the same settings in this shell, for the lab's scripts
```

`ORBIT_WAIT_POKE=10` makes `expect` check every 10 s instead of every 5 minutes, and `ORBIT_WAIT_TIMEOUT=120` gives up after 2 minutes instead of 3 hours. Wait half a minute for the dag-processor to read the files, then let the scheduler start the DAGs:

```bash
uv run python labs/170-passing-data-and-waiting-for-events/events.py unpause
```

The scheduler starts at once the run of this morning's 02:00 (for the day before `ORBIT_TODAY`, 12 August). On the web page (<http://127.0.0.1:8080>), open *Assets*: `orbit_lake_orders` shows `nightly.report` as the task that writes it and `orders_ready`, `orders_ready_batched` and `warehouse` as the DAGs that wait for it. About ten seconds later all three have a run of their own, started by the event.

### 2. A late file: the sensor waits, then the day flows downstream (3 min)

Start the night of 14 August, whose file the partner has not sent:

```bash
pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-14"}'
```

In the grid, `expect` shows the state **up_for_reschedule** (waiting between two checks, holding no worker) and comes back every 10 s; its log grows by one check each time ("expect: the file of 2018-08-14 has not come yet"). After about 40 seconds, in the **second terminal**, play the late partner:

```bash
export ORBIT_DATA=/tmp/orbit-170
uv run python -m orbit.pipelines.landing upload 2018-08-14 --landing $ORBIT_DATA/landing/orders
```

Within 10 seconds `expect` turns green, then `orders`, `check` and `report`; a second after `report`, `orders_ready`, `orders_ready_batched` and `warehouse` start. Ours: `expect` succeeded 0.2 to 1.4 s after the upload, and the warehouse's first task started about 1 s after `report`. Then the night that never gets its file:

```bash
pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-17"}'
```

After two minutes, `expect` turns red with `AirflowSensorTimeout`, the tasks below it become upstream_failed, and `uv run python -m orbit.pipelines.failures alerts --last 1` shows the page: `expect gave up ... the day's file has not come within the wait (the sensor's timeout)`. No event, so no consumer ran.

### 3. What traveled: XComs, events, and a backfill (2 min)

```bash
uv run python labs/170-passing-data-and-waiting-for-events/xcom.py nightly
uv run python labs/170-passing-data-and-waiting-for-events/events.py assets --since 5m
```

The first prints, task by task, what the newest successful night handed on and its size in bytes (theory part 2). The second lists the events of `orbit_lake_orders` with their `extra`, and, for each consumer, its runs and how long after the event each started. Now ten days at once, the way a backfill sends them ('Run for a date: backfill and catchup'):

```bash
pipelines/airflow.sh backfill 2018-08-01 2018-08-10 --max-active-runs 10 --reprocess-behavior completed
```

When the grid is still (about half a minute), run `events.py assets --since 2m` again: `orders_ready` made one run per event, ten, with one mapped copy of `summarize` each; `orders_ready_batched` fewer runs, with as many copies as the days it took together; `warehouse` (one build at a time) fewer still (theory parts 6 and 8). Open one run of `orders_ready_batched` in the grid: `summarize` shows a little list of copies, named by their days.

### 4. Four ways to wait (2 min)

```bash
uv run python labs/170-passing-data-and-waiting-for-events/waiting.py setup
uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_poke
uv run python labs/170-passing-data-and-waiting-for-events/waiting.py run wait_deferrable
```

`setup` creates the pool `lab_wait` (4 slots) and the connection `fs_default`. Each `run` starts 8 runs that wait for their files, writes the files a minute later, and prints what the waiting held. While the first one waits, look at the pool on the web page (*Admin*, *Pools*): 4 running, 4 scheduled; while the second waits, 8 deferred and the pool empty. Ours: poke held 188 slot-seconds with 4 sensors that could not even start, deferrable none (theory part 3). `run wait_reschedule` and `run wait_retries` take another minute or two each, if you have them; `waiting.py summary` prints the medians of everything you ran.

### 5. A signal from outside, the tests, and back to normal (1 min)

```bash
uv run python labs/170-passing-data-and-waiting-for-events/events.py signal --times 3 --gap 10
uv run pytest tests/test_airflow_events.py tests/test_airflow_nightly_dag.py tests/test_airflow_failures.py tests/test_airflow_backfill.py tests/test_airflow_warehouse_dag.py
```

`signal` writes `ready.flag` into the inbox three times; each time the watcher in the triggerer deletes it and the DAG `partner_signal` runs (theory part 7). [`tests/test_airflow_events.py`](../../tests/test_airflow_events.py) needs no running Airflow and no database: it checks the asset and the facts of its events, that `report` writes it and `warehouse` waits for it, the sensor's settings (reschedule, 5 minutes, 3 hours, before the deadline, no soft fail), one check of `expect` with a fake `run_step` (not yet, found, a crash), the XComs of `run_step` with a fake `outlet_events`, the counts and the report's numbers, the alert of a timeout, the second bundle of `pipelines/airflow.sh`, and that the lab's DAG files load. The tests of the pages before pass too, two of them changed on purpose (`expect` is a sensor now, with 3 retries; the DAG folder holds `warehouse` too). On ours: 95 passed in 12.5 s.

Back to normal: restart Airflow without the short settings and the lab's folder, and remove the practice folder:

```bash
unset ORBIT_DATA ORBIT_TODAY ORBIT_LAB_DAGS ORBIT_LAB_INBOX ORBIT_WAIT_POKE ORBIT_WAIT_TIMEOUT ORBIT_RETRY_DELAY
pipelines/airflow.sh stop && pipelines/airflow.sh start
rm -rf /tmp/orbit-170
```

The lab's DAGs may stay listed on the web page for a while after their folder is no longer read; `pipelines/airflow.sh dags delete wait_poke -y` (and the same for the others) removes a DAG and its runs at once. The pool `lab_wait` and the connection `fs_default` go with `pipelines/airflow.sh pools delete lab_wait` and `pipelines/airflow.sh connections delete fs_default`.

### What you built

- An asset for the lake's orders, updated by the nightly `report` with the day, its folder and its counts in the event: [`src/orbit/pipelines/assets.py`](../../src/orbit/pipelines/assets.py), [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py)
- Small values handed from task to task through XCom: the day and the file from `expect`, the day's folder and counts from `orders`, the months from `rides`, the event's facts from `report`
- `expect` as a rescheduling sensor: a check every 5 minutes, no worker held in between, a page after 3 hours, an hour before the deadline; chosen against poke, deferrable and the old retries by a measurement: [labs/170-passing-data-and-waiting-for-events/](../../labs/170-passing-data-and-waiting-for-events/)
- The warehouse build started by the day's event, one build for the events that pile up: [`pipelines/dags/warehouse.py`](../../pipelines/dags/warehouse.py)
- Lab DAGs for four ways to wait, consumers with dynamic task mapping, an event-driven DAG with an `AssetWatcher`, and the price of a big XCom; tests that need no running Airflow: [`tests/test_airflow_events.py`](../../tests/test_airflow_events.py)
- An answer for Kenji: "Your job and Maya's warehouse build no longer start at 04:00. They start when the nightly job has finished the day: we measured about a second from the report to the warehouse's first task. On a late night the nightly job waits for the partner's file, checking every 5 minutes without holding a worker, and the day flows to you a few minutes after the file comes. If it has not come by 05:00, Olu is paged once, and your job does not run on a missing day. Schedule your DAG on the asset `orbit_lake_orders` (`schedule=[LAKE_ORDERS]`); each run's events tell you which days are new."
## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an **XCom** is a small value one task hands to another; a **sensor** is a task that waits until something is true; an **asset** is a piece of data that tasks write and other DAGs wait for; a **slot** is one of the places where a task runs (a pool has a fixed number of them).

**1.** Where does Airflow 3.4 keep an XCom, and how does it get there?

- A. In a file next to the DAG file, written by the dag-processor
- B. In the worker's memory, until the next task asks for it
- C. In the lake, beside the day's data
- D. In a row of the table `xcom_v2` of the metadata database, one per key and per try; the task sends it over HTTP to the api-server, which writes it into PostgreSQL

**Your answer:**

**2.** The lab DAG `xcom_sizes` pushed 50 MB of random text through XCom. What happened?

- A. Airflow refused it: an XCom may hold at most 48 KB
- B. PostgreSQL compressed it to a few kilobytes
- C. The pull failed with a timeout
- D. It worked: 50,000,008 bytes were kept, but the push took 15.77 s instead of 0.53 s for 1 KB, and the metadata database grew by 50 MB for one try

**Your answer:**

**3.** Eight runs of `wait_poke` (a sensor in poke mode) waited for their files in a pool of 4 slots. What did the measurement show?

- A. All 8 sensors waited at once and held no slot
- B. 8 slots were taken: Airflow made the pool bigger
- C. 4 slots were taken for the whole minute (188 slot-seconds), and the other 4 runs could not even start until those finished
- D. The sensors failed, because poke mode needs the triggerer

**Your answer:**

**4.** Why is the nightly `expect` a rescheduling sensor and not a deferrable one, although the deferrable wait held no slot at all?

- A. Because Airflow 3.4 has no deferrable file sensor
- B. Because a deferrable sensor cannot have a timeout
- C. Because each check of `expect` first runs the pickup, which moves files, writes the manifest and may call the partner's API: blocking work that belongs in a worker, not in the triggerer's one event loop; and one waiting task a night costs only a short check every 5 minutes
- D. Because the triggerer is not started by `pipelines/airflow.sh`

**Your answer:**

**5.** What would happen if `expect` had `soft_fail=True` and the file never came?

- A. At the timeout `expect` would be marked skipped, the tasks below it skipped too, the run green, and nobody paged: a missing day nobody notices
- B. The sensor would wait forever
- C. Airflow would page twice
- D. The run would fail as before, with a softer message

**Your answer:**

**6.** Why is the sensor's `timeout` 3 hours, when the run's deadline is 4 hours after it was queued?

- A. Because Airflow does not allow a timeout over 3 hours
- B. Because the partner's files always come within 3 hours
- C. So that the sensor gives up at about 05:00 and pages once, "the file has not come", with an hour left before the 06:00 deadline; a timeout after the deadline would page twice for one problem
- D. Because `execution_timeout` is 3 hours

**Your answer:**

**7.** A backfill of 10 days recorded 10 asset events within 14 seconds. How many runs did the lab consumer `orders_ready` (`schedule=[LAKE_ORDERS]`, nothing else) make in Airflow 3.4?

- A. 1: a consumer always takes every event that piled up
- B. 10: Airflow 3.4 makes one run per event by default; `orders_ready_batched`, with `batch_asset_events=True`, made 5
- C. 0: events of a backfill do not start consumers
- D. 20: one run per event and one per day

**Your answer:**

**8.** How long after `report` succeeded did the warehouse's first task start, measured on four days when the warehouse was idle?

- A. About 1 s (0.96 to 1.04 s)
- B. About 30 s
- C. About 5 minutes, the scheduler's next look
- D. About 2 hours, at 04:00 as before

**Your answer:**

**9.** The watcher of `partner_signal` uses `DirectoryFileDeleteTrigger`, which deletes `ready.flag` when it finds it. Why does Airflow allow only triggers built for watching (subclasses of `BaseEventTrigger`) in an `AssetWatcher`?

- A. Because other triggers are slower
- B. Because other triggers need a worker slot
- C. Because only those can read files
- D. Because a trigger whose condition stays true (a file that stays there) would fire again and again and start runs without end; deleting the flag makes each file start exactly one run

**Your answer:**

**10.** One run of `orders_ready_batched` was started by 3 events. How many copies of `summarize` did it make with `summarize.expand(day=days_ready())`, and what if `days_ready` had returned an empty list?

- A. 1 copy, which loops over the 3 days; an empty list fails the run
- B. 3 copies, one per day, each with its own log and map index; an empty list makes no copy, and the mapped task is marked skipped
- C. 3 copies, made when the dag-processor read the file; an empty list makes 1 copy
- D. 1024 copies, the limit; an empty list makes none

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Airflow:** the scheduler most companies use; a pipeline is a DAG of tasks.
- **XCom:** a small value one task hands to another, kept in Airflow's database.
- **Sensor:** a task that waits until something is true.
- **Asset:** a piece of data that tasks produce and other DAGs wait for.

### Data engineering

**1. The data from another team arrives late on some days. How does your pipeline cope?**

*Wait properly, with a limit; tell a person in time; start what depends on it when it is really there; never build on a missing day; rerun cleanly.*

**2. What is XCom in Airflow, and what are its limits?**

*What it is for, where it lives, how big, and what to pass instead.*

**3. What are sensors? Compare poke, reschedule and deferrable.**

*What each holds while it waits, how fast it notices, what it costs, when each fits.*

**4. How do you make one DAG start when another DAG's table is ready?**

*Assets (datasets), outlets, events; the older ways; what changed in Airflow 3.4.*

**5. Event-driven or schedule-driven pipelines: what is the difference, and when do you choose each?**

*A clock against a signal; the costs of each; mixing them.*

**6. What is dynamic task mapping, and when do you use it?**

*A task copied at run time, one per item; against a loop in the DAG file; the limits.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers six:

| Question | In our words | Where the answer is |
|---|---|---|
| DE 301 | XCom and its limits | Theory part 2 (what an XCom is, where it lives, the sizes measured, a path instead of data) and the model answer of interview question 2 |
| DE 302 | Sensors and deferrable operators | Theory parts 3 to 5 (poke, reschedule, deferrable and retries measured, the triggerer, our choice for `expect`) and the model answer of interview question 3 |
| DE 303 | Dependencies between DAGs, and datasets | Theory part 6 (assets, outlets, events, consumers, one run per event, measured; the older ways) and the model answer of interview question 4 |
| DE 304 | Dynamic task mapping | Theory part 8 (`.expand`, copies counted, limits) and the model answer of interview question 6 |
| DE 324 | Event-driven against schedule-driven | Theory part 7 (the two, `AssetWatcher` measured, mixing them) and the model answer of interview question 5 |
| DE 325 | Late data from upstream | Theory parts 5 and 9 (the late file measured end to end, the whole answer) and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 170 | [Passing data and waiting for events](phase-15-orchestration-dbt/170-passing-data-and-waiting-for-events.md) | Build | 7/10 | 9/10 | 2027-08-18 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from practice steps 2 to 5 (put the next free number in the first column):

```
| N | 170 · Passing data and waiting for events | The nightly DAG (Airflow 3.4.1) with XComs, expect as a rescheduling PythonSensor (check every 10 s, timeout 120 s for the measurement; 5 min and 3 h for real), report writing the asset orbit_lake_orders; consumers: warehouse (batched), two lab DAGs with dynamic task mapping, an AssetWatcher on a flag file; four ways to wait, 8 runs in a pool of 4 | late file: expect done 0.2 to 1.4 s after the upload, warehouse's first task 0.96 to 1.04 s after report; missing file: 1 page after 2 min, no event, no consumer run; backfill of 10 days: 10 runs per event, 5 batched, 3 warehouse builds; watcher: run queued 4.79 s after the flag (median); nightly XComs 477 B in all | waiting, 8 runs, pool 4: poke 188 slot-seconds and 4 runs stuck, noticed 0.86 s; reschedule 22, 1.34 s; deferrable 0, 3.95 s; retries 7, 40.38 s (medians of 3); XCom 50 MB: push 15.77 s against 0.53 s for 1 KB | `uv run python labs/170-passing-data-and-waiting-for-events/waiting.py summary`; `... events.py assets --since 10m`; `... events.py signal`; `... xcom.py run --runs 3` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git status` first: nothing under `data/` may be in the list:

```bash
git status
git add -A
git commit -m "Iteration 170: Passing data and waiting for events"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Retries, alerts and limits': the Deadline Alert's callback is an `AsyncCallback`, run by the triggerer, which runs everything in one event loop; a write to a file or a post to a webhook would block that loop, so `deadline_missed()` hands them to a thread with `asyncio.to_thread`. On this page the same rule holds for every trigger: async, cheap, never blocking (theory part 4).
*Why not the others:* B: a missed deadline is not a failed task, and no worker runs it. C: the api-server does not run callbacks. D: deadline callbacks do not run in the scheduler's loop.

**2. D.** Taught in 'Retries, alerts and limits': a task in a pool that does not exist is never scheduled and never fails; only a line in the scheduler's log says so, and nothing alerts. On this page a pool of 4 slots made the cost of waiting visible (theory part 3).
*Why not the others:* A: nothing failed, so nothing was paged. B: Airflow does not move the task to another pool. C: Airflow does not create pools by itself.

**3. C.** Taught in 'Retries, alerts and limits': alerts fire on give-up only, from `on_failure_callback` after the last try; the failed tries were written to the alerts file and sent nothing, and upstream_failed tasks never run, so no callback of theirs fires. On this page the sensor's timeout pages once in the same way (theory part 5).
*Why not the others:* A: tries that will be retried page nobody, and upstream_failed tasks fire nothing. B: a missing file blocks the morning report, so it pages. D: the tasks below never ran.

**4. C.** Taught in 'Run for a date: backfill and catchup': a run whose logical date is before `start_date` gets no task instances, so it turns green with nothing done; past days go through a backfill or the parameter `day`. This page starts its late days with the parameter `day` for that reason (practice step 2).
*Why not the others:* A: the command was accepted. B: no task ran. D: it did not wait; it ended at once.

**5. B.** Taught in 'Run for a date: backfill and catchup': with ten runs at once, one day's `orders` may be writing its temporary file while another day's `check` reads the lake; a temporary file younger than 60 s is a writer at work. The same care appears here: the backfill of practice step 3 runs ten days at once again.
*Why not the others:* A: the disk was not the problem. C: Airflow does not delete our files. D: the partner's temporary name is `.part`, in the landing folder, not in the lake.

**6. D.** Taught in 'Airflow: the first DAG': the triggerer waits for events on behalf of deferred tasks, and none of our tasks deferred yet. On this page the lab's deferrable `FileSensor`, the asset watcher and the deadline callback all live there (theory parts 4 and 7).
*Why not the others:* A: that is the scheduler. B: that is the dag-processor. C: alerts come from callbacks in the workers (and the deadline's in the triggerer), not from a task that "uses" the triggerer.

**7. A.** Taught in 'Airflow: the first DAG': the worker rereads the DAG file (34 ms in its log), finds the task and runs it, and reports through the api-server's Execution API. On this page XComs travel the same way: from the worker over HTTP to the api-server, which writes them (theory part 2).
*Why not the others:* B: there is one scheduler, and workers do not copy it. C: the database holds no code. D: the dag-processor only parses files and stores their serialized form.

**8. C.** Taught in 'Airflow: the first DAG': the `conf` of a run is a column of its row in `dag_run`. On this page XComs and asset events are rows of the same database, `xcom_v2` and `asset_event` (theory parts 2 and 6).
*Why not the others:* A: nobody rewrites the DAG file. B: the log may show it, but Airflow keeps it in the database. D: Airflow hands it to the task as `dag_run.conf`, not as an environment variable.

**9. A.** Taught in 'Run it every night: cron': a temporary name renamed when complete, a marker file, or a settle time. A file sensor relies on the same agreement: it checks that a file exists, not that it is complete (theory part 4).
*Why not the others:* B: a size says nothing about completeness. C: an e-mail is not something a program can check. D: a fixed hour is the guess this page replaces.

**10. B.** Taught in 'Threads, processes and async': 0.32 s against 5.26 s, because the waits overlap in one event loop. This is why one triggerer can watch many files at once (theory part 4).
*Why not the others:* A: one thread can wait for many things when it does not block. C: the calls still cost something. D: async adds very little.

### Answers: quiz after

**1. D.** Theory part 2: the table `xcom_v2`, a JSONB value, one row per try ("XCom values stored per task attempt"); since Airflow 3 a task talks only to the api-server, which writes the row. The nightly run's XComs took 125, 151 and 201 bytes.
*Why not the others:* A: the dag-processor reads DAG files; it stores no task results. B: the next task may run in another process, or hours later. C: the lake holds the data; the XCom holds the name of its folder.

**2. D.** Theory part 2: nothing refused 50 MB; it cost 15.77 s to push, 3.7 s more to pull, and 50 MB in the database every part of Airflow reads. The page's rule: hand on a path, not the data.
*Why not the others:* A: there is no such limit in Airflow 3.4 with PostgreSQL. B: random text does not compress: 50,000,008 bytes were kept. C: the pull succeeded, in 5.12 s.

**3. C.** Theory part 3: poke keeps one slot per sensor for its whole wait; with 4 slots and 8 runs, 4 sensors held them all and 4 runs were stuck. 188 slot-seconds is about 4 slots × 47 s.
*Why not the others:* A: that was the deferrable way (8 deferred, 0 slots). B: pools never grow by themselves. D: poke mode runs in the worker; it needs no triggerer.

**4. C.** Theory part 5: the check is the pickup, which belongs in a worker; for one task a night, reschedule costs a short check every 5 minutes (22 slot-seconds against 188 for poke in the lab). For hundreds of waits, a deferrable sensor on the landing folder would be the change.
*Why not the others:* A: the lab used `FileSensor(deferrable=True)`. B: deferrable sensors have timeouts too. D: `pipelines/airflow.sh` starts the triggerer.

**5. A.** Theory part 3: `soft_fail` marks the task skipped at the timeout, and the tasks below a skipped task are skipped too; the run is green. Fine for an input that is nice to have, dangerous for the day's orders.
*Why not the others:* B: the timeout still ends the wait. C: a skipped task pages nobody. D: the task is skipped, not failed.

**6. C.** Theory part 5: queued at 02:00, deadline at 06:00; a sensor that gives up at about 05:00 pages once with an hour left. Measured with short settings: the missing day paged after 2 minutes, once.
*Why not the others:* A: Airflow allows any timeout. B: the timeout exists because they do not. D: `execution_timeout` is 30 minutes, and a rescheduling sensor's checks are short tries.

**7. B.** Theory part 6: "Asset-triggered Dags create one Dag run per event by default" in Airflow 3.4. The batched consumer made 5 runs (1, 2, 3, 2 and 2 events), and the warehouse 3.
*Why not the others:* A: that was the rule before 3.4, now `batch_asset_events=True`. C: the backfill's events started all three consumers. D: there is one run per event, not more.

**8. A.** Theory part 6: report's success, then the event 0.03 s later, the run queued about 0.6 s later, the first task about 1 s after `report`. The day reached the warehouse 16 s after the late file was uploaded.
*Why not the others:* B and C: the scheduler reacts to the event within a second. D: that was the old guess, which the asset replaced.

**9. D.** Theory part 7: the event-driven page warns that ordinary triggers "can lead to infinite rescheduling"; `BaseEventTrigger` subclasses are built to fire once per event, ours by deleting the flag. Measured: 5 flags, 5 runs, every flag deleted.
*Why not the others:* A: speed is not the reason. B: triggers run in the triggerer, not in a slot. C: many triggers read files; the question is whether they fire again on the same thing.

**10. B.** Theory part 8: one copy per item of the list, made at run time by the scheduler, each with its own map index (ours shows the day), log, retries and XCom; an empty list makes no copy and the mapped task is skipped.
*Why not the others:* A: that is a loop inside one task, not mapping; an empty list does not fail. C: the copies are made at run time, not when the file is read. D: 1024 is the most `expand` may create, not the number it creates.

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. The data from another team arrives late on some days. How does your pipeline cope?

- **Wait properly, with a limit:** a **sensor** in **reschedule** mode (or **deferrable**) checks every 5 minutes for at most 3 hours, holding no worker between checks; it is not a retry loop, so real failures keep their retries. Ours re-runs the pickup before each check; measured with short settings, the day was loaded within a second or so of the file and reached the warehouse 16 s later.
- **Tell a person in time, once:** the sensor's **timeout** is set before the run's **deadline** (05:00 against 06:00), so the timeout pages once ("the file has not come"), with a runbook section and an hour left to call the other team. Never `soft_fail` on data that must come.
- **Nothing builds on a missing day:** downstream DAGs are scheduled on the producer's **asset**, so no success means no event and no run; nothing reads half a day. No consumer waits until a guessed hour either: they start about a second after the day is ready.
- **Rerun cleanly:** steps are **idempotent** (each replaces its partition), so a file that comes after the timeout is one backfill command for that day, and its event starts the consumers.
- **Make it visible and agreed:** a **data contract** with a delivery time, a count of late nights, a **freshness** check in the warehouse; and for rows that arrive late inside the data, incremental models filter by arrival time, not event time.

#### 2. What is XCom in Airflow, and what are its limits?

- A small value a task hands to later tasks of the same run: a task's return value is stored under `return_value`, TaskFlow (`@task`) passes it as an argument; `xcom_pull` reads it.
- Stored in the **metadata database** (Airflow 3.4: `xcom_v2`, JSONB, one row per key and **per try**, so not kept across retries), written through the api-server, never by the worker directly.
- Limits: meant for metadata, not data. No hard cap in PostgreSQL, but cost grows with size: we measured 50 MB taking 15.77 s to push (1 KB: 0.53 s) and adding 50 MB to the database every Airflow component uses, multiplied by mapped copies and retries.
- Pass a **reference** instead: a path, a partition, a table name, an object store key (ours: the day's folder and counts, 477 bytes for a whole run). For big values that must go through XCom, a custom or object storage **XCom backend** keeps the value in files and a reference in the database.

#### 3. What are sensors? Compare poke, reschedule and deferrable.

- A **sensor** waits until a condition is true: `poke_interval`, `timeout` (from the first try, never retried), `soft_fail` (skip instead of fail).
- **Poke:** one long try, sleeps in the worker; fastest to notice, but holds a worker slot and a pool slot the whole time. Measured: 8 runs, pool of 4: 4 slots held, 4 runs stuck, 188 slot-seconds.
- **Reschedule:** each check is a short try; between checks the task is `up_for_reschedule` and holds nothing: 22 slot-seconds, noticed in 1.34 s. Good for long waits with a check that must run in a worker.
- **Deferrable:** the task hands a **trigger** to the **triggerer** (one async event loop for many waits) and leaves the worker: 0 slots, 8 deferred at once, noticed in 3.95 s (the trigger's interval plus a trip back to a worker). Best for many waits; the trigger must be async, non-blocking and safe to run twice.
- Retrying a failing task is the worst way to wait: pauses grow, the file was noticed 40 s late, and every check counts as a failure.

#### 4. How do you make one DAG start when another DAG's table is ready?

- **Assets** (datasets in Airflow 2): the producer task declares `outlets=[asset]`; when it **succeeds**, Airflow records an **asset event** (with `extra`, such as the day and counts); consumers have `schedule=[asset]` and read `triggering_asset_events`. Failed or skipped tasks record nothing.
- Measured: about 1 s from the producer's success to the consumer's first task.
- **Airflow 3.4:** one consumer run per event by default; `AssetTriggeredTimetable(asset, batch_asset_events=True)` takes what piled up in one run. A 10-day backfill gave 10 runs, 5 batched, 3 builds of the warehouse (one at a time).
- Conditions: `A & B`, `A | B`, `AssetOrTimeSchedule` for a consumer that must also run on quiet days; `AssetAlias` when the asset is known only at run time.
- Older ways: `ExternalTaskSensor` (ties schedules together, waits somewhere) and `TriggerDagRunOperator` (the producer must know every consumer). Assets decouple them: the producer says what it wrote, consumers subscribe.

#### 5. Event-driven or schedule-driven pipelines: what is the difference, and when do you choose each?

- **Schedule-driven:** runs at fixed times; easy to reason about, notices a missing input at a known time, but waits for the clock when data is early and fails or waits when it is late.
- **Event-driven:** runs when something happens (an asset update, a file, a message in a queue); low latency and no guessed hours, but a quiet day produces no run, so silence needs its own check (a deadline, a freshness test), and timing depends on others.
- In Airflow 3: asset consumers are event-driven inside Airflow; an **AssetWatcher** with a `BaseEventTrigger` (a queue, a file deleted when found) brings outside events in. Measured: a flag file started a run in 4.79 s (median), one run per file.
- Mix them: the ingestion that a partner promises every day stays on a schedule (with a sensor and a deadline); everything downstream runs on the producer's events.

#### 6. What is dynamic task mapping, and when do you use it?

- One task written once and copied **at run time**, once per item of a list from an earlier task: `task.partial(...).expand(x=list_from_upstream)`. Each copy has a **map index**, its own log, retries and XCom.
- Use it when the number of items is known only during the run: the days in a batch of events, the files that came, the partitions to process. Ours: a batched run with 3 events made 3 copies of `summarize`; a 10-day backfill gave 10 copies in all, cut differently by the two consumers.
- Better than a `for` loop in the DAG file, which runs at every parse, must know the list at parse time and changes the DAG's shape under the scheduler.
- Limits: `max_map_length` (1024 by default), `max_active_tis_per_dag` counts all copies, an empty list skips the mapped task; very many tiny copies cost scheduler work, so map over chunks, not rows.

---

<!-- nav:start -->
**Previous:** [169 · Retries, alerts and limits](169-retries-alerts-and-limits.md) · **Next:** [171 · dbt: SQL as code](171-dbt-sql-as-code.md) · [Phase 15: Pipelines on a schedule](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first A/B test decides which model is better.* (The first A/B test, in 41 iterations)
<!-- nav:end -->
