# Runbook: the nightly job

A **runbook** is the page of instructions for whoever is **on call**: the person whose turn it is to answer alerts, at night too. This one is for Orbit's nightly job, the Airflow DAG [`pipelines/dags/nightly.py`](../../pipelines/dags/nightly.py) (a DAG is a set of tasks joined by arrows; Airflow is the scheduler that runs it every night at 02:00 on the shop's clock, America/Sao_Paulo). Written in 'Retries, alerts and limits'; the waiting of `expect` changed in 'Passing data and waiting for events'. Read it once in daylight, so that at 3 a.m. you only need to find your section.

The six tasks of one night, for one **day of data** (yesterday, on the shop's clock):

```
pickup -> expect -> orders -> check -> report        rides (on its own)
```

`pickup` moves the partner's complete files from the landing folder to the drop folder; `expect` checks that the day's file is there; `orders` loads it into the lake (our folder of data files, one folder per day); `check` is the data test over the whole lake; `report` writes the day's orders and revenue, then the day's marker file `_SUCCESS`, which finance and later jobs wait for. `rides` loads a new month of taxi rides, when one came; nothing needs it.

## What happens before anyone is woken

- **`expect` waits for a late file.** It is a sensor (a task that waits): every 5 minutes it picks up again and looks for the day's file, for at most 3 hours (until about 05:00, shop clock), without holding a worker in between ('Passing data and waiting for events'). A file that comes at 03:40 is loaded by about 03:45, and nobody hears about it.
- **A task that fails is tried again by itself.** Up to 3 more tries, after a pause of about 5 minutes that doubles each time (5, 10, 20 minutes, never more than 1 hour). Each failed try writes one line into `data/logs/alerts.jsonl` and tells nobody.
- **Some failures give up at once**, because trying again gives the same answer: a file refused by the data rules, a problem found by the data test. See [`src/orbit/pipelines/failures.py`](../../src/orbit/pipelines/failures.py), `decide()`.
- **A try that runs longer than 30 minutes is stopped** and counts as a failed try.
- **You are told only when a task gives up** (no try left, or a failure that does not pass), or **when a run is late**: not finished 4 hours after it was queued (02:00 + 4 h = 06:00, shop clock).

## What an alert looks like

One line, posted to the address in `ORBIT_ALERT_URL` (the alerting service that rings your phone) and written into `data/logs/alerts.jsonl`:

```
[PAGE] nightly: orders gave up after 1 of 4 tries, day 2018-01-01: the day's file was refused by the data rules (too many broken rows, or a wrong header); running again gives the same answer. Runbook: docs/runbooks/nightly.md#orders-refused-the-file
```

- **`[PAGE]`**: the day's report is missing. Act now: finance reads it in the morning.
- **`[TICKET]`**: something failed, but the report was written (today only `rides` can do that). Nothing to do at night; deal with it in working hours.
- **`nightly: orders gave up`**: which DAG, which task.
- **`after 1 of 4 tries`**: the task had 4 tries and used 1: the failure was of a kind that does not pass.
- **`day 2018-01-01`**: the day of data.
- **`Runbook: ...#...`**: the section of this page to read.

## The first five minutes, for every alert

1. **Acknowledge** the alert in the alerting service, so that it does not ring the next person.
2. **Open Airflow** in a browser: <http://127.0.0.1:8080> on the server, or through a tunnel from your laptop: `ssh -L 8080:127.0.0.1:8080 you@server`. Find the DAG `nightly`, the red run, the red square of the task.
3. **Read the task's log** (click the square, then *Logs*; one log per try). The first lines show the command; the last lines say why it ended.
4. **The same, in a terminal**, from `~/orbit`:

   ```bash
   pipelines/airflow.sh status                                  # are Airflow's programs running?
   uv run python -m orbit.pipelines.failures alerts --last 10   # what was written tonight
   uv run python -m orbit.pipelines.failures tries              # every try of the newest run
   uv run python -m orbit.pipelines.airflow_setup runs --last 5 # the last runs, with their times
   ls data/logs/                                                 # each module's own log file
   ```

5. Go to the section named by the alert.

## Orders refused the file

The orders step read the day's file and refused it as a whole: more than 10% of its rows broke the rules, or its header is wrong. Running it again gives the same answer, so Airflow did not retry. `check` and `report` did not run, and the day has no marker: nobody reads a half-loaded day.

1. Read the reason in the log of `orders` (for example "11 of 92 rows (12.0%) broke the rules"), and the rejected rows in `data/logs/orders_pipeline.log`.
2. This is a decision about data, not a repair at night. Do **not** change the 10% rule, and do not edit the file by hand.
3. Write to the partner (the file is theirs) and to **Maya, head of data** (whether to accept the day as it is), and tell **Sam, finance**, that the day's numbers will be late.
4. When a corrected file has come, or the decision is made, run the day again (see [Run one day again](#run-one-day-again)).

## Check found a problem

The data test over the whole lake failed: a broken row, a duplicate key, or a temporary file left by a crash (`leftover_temp_file`). It will fail again until someone looks, so Airflow did not retry.

1. Read the log of `check`: it names the problem and the first files and lines.
2. A `leftover_temp_file` of another day: that day's run crashed while writing. Run that day again (its orders step removes the leftover), then this day.
3. Anything else is a problem in data already loaded: page **Maya, head of data**; do not delete files from the lake.

## Expect: the file has not come

The day's file was not in the drop folder. `expect` looked every 5 minutes for 3 hours, picking up again before each look, in case the file came late; then it gave up with `AirflowSensorTimeout` (the alert says "has not come within the wait"). It never came. The page comes at about 05:00, an hour before the report is due.

1. Look in the landing folder: `ls data/landing/orders/incoming/`. A file ending in `.part` is still being uploaded; a file in `data/landing/orders/failed/` was refused by the pickup (its reason is in `data/landing/orders/manifest.csv`).
2. No file at all: the partner did not send it. Write to the partner's on-call contact. Nothing more to do at night: the report of that day will come when the file comes.
3. When the file has come, run the day again (see [Run one day again](#run-one-day-again)).

## Rides failed

A `[TICKET]`: `rides` failed all its tries, usually because a month of taxi rides has a broken file. The day's report was written; the run is red so that someone looks. In working hours: read the log of `rides` and `data/logs/rides_stream.log`, fix or remove the bad file in `data/raw/taxi/`, and run the day again.

## A step is too slow

A try ran longer than its time limit (30 minutes) and was stopped, every time. Usually the server is overloaded, a disk is full, or the source hangs.

1. `df -h` (is a disk full?), `uptime` (is the server overloaded?), `pipelines/airflow.sh status`.
2. Look at the task's log: where did it stop writing?
3. Fix the cause, then run the day again. If you cannot find the cause, page the data engineer of the week.

## A step failed for another reason

The task failed all its tries with an exit code that is not one of the known ones (for example `pickup` when the partner's API stayed down for an hour, or a crash in our code).

1. The log of the last try says why.
2. A source that is down (the partner's API): write to the partner; run the day again when it is back.
3. A crash in our code (a traceback in the log): do not change code at night. Page the data engineer of the week if the report must be out by the morning; otherwise open a ticket.

## A run is late

The run was not finished 4 hours after it was queued. It may still be running (a task waiting for retries, a slow step), or it may be stuck in `queued`.

1. In Airflow, is the run `running` or `queued`? A run that waits in `queued` behind another run (one run at a time) is late because of the run before it: look at that one.
2. A run in `running`: which task is it on, and on which try? Its log says why it is slow.
3. `orders` or `check` in `scheduled` for a long time, with no try started: is the pool there? `pipelines/airflow.sh pools list` must show `orbit_lake`. A task whose pool is missing never starts, and only the scheduler's log says so ("Tasks using non-existent pool 'orbit_lake' will not be scheduled"). `pipelines/airflow.sh start` creates a missing pool; the run then goes on by itself. All slots taken by a backfill? Then the night waits its turn: let it, or pause the backfill (Airflow's REST API, the address its web page uses too: `PUT /api/v2/backfills/ID/pause`, with the number of the backfill from `uv run python -m orbit.pipelines.backfill report`).
4. A run that already failed does not page you twice: its task has paged you already, and the deadline only writes a line into the alerts file.

## Airflow itself is down

Nothing runs, and no alert of the DAG can reach you: this alert comes from the health check outside Airflow (`uv run python -m orbit.pipelines.failures health`), which a timer on another computer should run every few minutes.

1. `pipelines/airflow.sh status`: which program is stopped? Its output is in `data/airflow/run/NAME.log`.
2. `pipelines/airflow.sh stop`, then `pipelines/airflow.sh start`. The scheduler starts the nights it missed (the most recent one, `catchup=False`).
3. Still down: is PostgreSQL up (`docker ps`)? Is the disk full? Page the data engineer of the week.

## Run one day again

Every step replaces its own day (it is **idempotent**: running it twice gives the same result as once), so running a day again never counts it twice.

- **A night that failed** (a scheduled run, or a day of a backfill): `pipelines/airflow.sh backfill DAY DAY --reprocess-behavior failed`, with the day of data twice, for example `pipelines/airflow.sh backfill 2018-01-01 2018-01-01 --reprocess-behavior failed`. It runs that day's run again, from the start.
- **From the web page**: click the red task, *Clear*, with *Downstream* checked: the task and the tasks below it run again in the same run.
- **A day that never had a run**: `pipelines/airflow.sh dags trigger nightly -c '{"day": "YYYY-MM-DD"}'`.

Never `airflow dags delete`, never delete folders of the lake, never edit `data/airflow/` by hand.

## When to wake someone else

| Situation | Who | When |
|---|---|---|
| The partner's file is missing or broken | the partner's on-call contact | at once, by e-mail; by phone only if the report is needed before 08:00 |
| A file refused by the rules; a problem in data already loaded | Maya, head of data | in the morning, unless the report is needed before 08:00 |
| The day's report will be late | Sam, finance | before 08:00, with the expected time |
| A crash in our code, Airflow down for more than 30 minutes, anything you do not understand | the data engineer of the week (the second person on call) | at once |

## After the night

Write five lines into the incident log of the team: what alerted, when, what you did, what fixed it, what would have prevented it. An alert that woke you and needed no action is a bug of the alerting: say so, so that it becomes a `[TICKET]` or disappears.
