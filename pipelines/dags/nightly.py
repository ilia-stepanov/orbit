"""Orbit's nightly job as an Airflow DAG ('Airflow: the first DAG' and the pages after it).

The same six steps as pipelines/nightly.sh, for one day of data, as six TASKS with arrows
between them: each task starts when the tasks it needs have succeeded, and a broken step holds
back only the steps below it. Airflow starts a run every night at 02:00 on the shop's clock,
remembers every run in its metadata database, and shows them on its web page.

How to run it (with the settings of pipelines/airflow.sh; see the page for the first start):

    pipelines/airflow.sh dags list                     # Airflow found this file: "nightly"
    pipelines/airflow.sh dags test nightly -c '{"day": "2018-08-03"}'   # one run, here, now
    pipelines/airflow.sh dags unpause nightly          # let the scheduler start it at night
    pipelines/airflow.sh dags trigger nightly -c '{"day": "2018-08-03"}' # a run, by the scheduler
    pipelines/airflow.sh backfill 2018-01-01 2018-03-31   # one run per past day of data

What the file does:
    1. Imports only what it needs to DESCRIBE the DAG: Airflow's DAG, Param and PythonOperator,
       and our small module of steps (standard library only). The dag-processor reads this
       file again and again (every 30 seconds by default), so nothing slow may happen at its
       top level: no data read, no database opened, no heavy library imported.
    2. run_step(): what every task does when it runs: pick the day of the run from the run's
       own dates (its data interval), never from the clock, and run that step of
       nightly_steps (the same commands as nightly.sh).
    3. The DAG: its id, its schedule (02:00 every day on the shop's clock, each run about the
       24 hours before it), one scheduled run at a time, and a parameter `day` for runs
       started by hand.
    4. Six PythonOperator tasks, one per step, and the arrows between them: the DAG of 'A
       scheduler from scratch' (nightly_steps.NEEDS, checked by tests/test_airflow_nightly_dag.py).
       `pickup` is the one task that touches the source (the partner's landing folder, or its
       API): at most SOURCE_SLOTS of it run at once, over ALL runs of the DAG, so that a
       backfill of 90 days does not send 90 requests to the partner at the same moment, and two
       pickups never move the same files of the landing folder at once.
    5. What happens when a step fails ('Retries, alerts and limits'): every task tries again
       after a pause that doubles each time, up to a cap, and only for failures worth it
       (orbit.pipelines.nightly_policy and orbit.pipelines.failures: a file refused by the data
       rules gives up at once); a try that runs too long is stopped; a person is told only when
       a task gives up, or when a run is late (a Deadline Alert); `orders` and `check`, the
       tasks that work on the lake, take a slot of the pool orbit_lake, so that a big backfill
       cannot fill every worker with them. A night without a new month of rides marks
       `rides` "skipped" instead of "success". (That page also made the retry of `expect` pick
       up again first; part 6 replaced those retries with a sensor that does the same.)
    6. Waiting and passing data ('Passing data and waiting for events'): `expect` is a SENSOR
       (a task that waits until something is true). Every ORBIT_WAIT_POKE seconds (5 minutes)
       it picks up again and checks for the day's file; between two checks it gives its
       worker back (mode "reschedule"); after ORBIT_WAIT_TIMEOUT seconds (3 hours) it gives up
       and pages. It replaced the 5 retries of 'Retries, alerts and limits', which waited for
       a late file by failing. Small values travel from task to task through XCom: `expect`
       hands on the day and the file, `orders` the day's folder in the lake and its counts,
       `rides` the months it loaded, and `report` reads the counts of `orders`. When `report`
       succeeds, Airflow records an event of the asset LAKE_ORDERS ("one more day of orders
       is ready", with the day and the counts): DAGs scheduled on that asset start then,
       instead of at a guessed hour.

Words used below:
    DAG             directed acyclic graph: tasks joined by one-way arrows with no loop
    DAG file        a Python file that describes one DAG; Airflow reads it, it does not "run" it
    operator        a kind of task: PythonOperator calls a Python function, BashOperator runs a
                    shell command; one operator with its settings = one task
    task_id         a task's name, unique inside its DAG
    >>              Airflow's arrow: a >> b means "b needs a"
    schedule        when Airflow starts runs: here a timetable, CronTriggerTimetable, with a cron
                    line as in crontab ("0 2 * * *" = 02:00) read on the clock of `timezone`
    data interval   the stretch of time a run is about: interval=1 day makes it the 24 hours
                    before the run was due (data_interval_start to data_interval_end)
    logical date    Airflow's name for the start of the data interval: the run due at 02:00 on
                    4 August has the logical date 3 August 02:00, and is about 3 August
    catchup=False   when the scheduler starts (or the DAG is unpaused) after missed nights, it
                    starts only the most recent one, not one run per missed night; past days
                    are loaded on purpose, with a backfill ('airflow backfill create')
    max_active_runs at most this many scheduled runs of the DAG at the same time: 1 does the
                    job of nightly.sh's run lock. A backfill has its own limit,
                    --max-active-runs, and does not count against this one
    Param           a value a person can hand to a run when starting it (here: the day)
    run_after       the moment a run was due: the time on the schedule, or the moment someone
                    started it by hand
    run_type        Airflow's kind of run: "scheduled", "manual" or "backfill"
    max_active_tis_per_dag  a setting of one task: at most this many instances of the task run
                    at once, counted over every run of the DAG (scheduled and backfill)
    throttling      slowing the requests to a source on purpose, so that it is not overloaded
    retry           running a failed task again; retries = how many times after the first try
    default_args    settings given to every task of the DAG, unless a task sets its own
    pool            a named number of slots, shared by every DAG: a task in a pool runs only
                    when it gets a slot (pipelines/airflow.sh init creates orbit_lake)
    trigger rule    when a task may start, from the states of the tasks it needs: all_success
                    (the default: all of them succeeded) and others ('Retries, alerts and limits')
    skipped         a task state: it ran and found nothing to do, or was not needed
    sensor          a task that waits: it "pokes" (checks) now and then until the check is true
    reschedule      a sensor mode: each check is a short try, and the task leaves its worker
                    between two checks (state up_for_reschedule)
    XCom            a small value that a task hands on (its return value is pushed by itself);
                    Airflow keeps it in the metadata database, so only small values belong there
    asset           a piece of data that tasks produce (outlets) and DAGs wait for (schedule)
"""

import os
from datetime import timedelta

import pendulum
from airflow.providers.standard.operators.python import PythonOperator
from airflow.providers.standard.sensors.python import PythonSensor
from airflow.sdk import DAG, CronTriggerTimetable, Param, PokeReturnValue
from airflow.sdk.exceptions import AirflowSkipException

from orbit.pipelines import failures, nightly_policy, nightly_steps
from orbit.pipelines.assets import LAKE_ORDERS, event_extra

# How many `pickup` tasks may run at the same time, over all runs: 1 by default. The landing
# folder needs 1 (two pickups moving the same files collide); for the partner's API (source
# "api") it is the throttle. Read from the environment of pipelines/airflow.sh start, which the
# dag-processor and the workers share; reading a variable costs nothing at parse time.
SOURCE_SLOTS = int(os.environ.get("ORBIT_SOURCE_SLOTS") or "1")

# Retries, pauses, time limits, the deadline and the pool: environment variables with the values
# of the real night as defaults (nightly_policy.settings() lists them). Practice runs shorten them.
FAILURE = nightly_policy.settings()


def run_step(step, params, dag_run, ti, outlet_events=None):
    """Run one step of the nightly job for the day of this run.

    In:  step: the step's name; params, dag_run and ti: handed in by Airflow when the task
         runs (it fills in the arguments whose names it knows: params = the run's parameters,
         dag_run = the run itself, with its run_after, data_interval_end, run_type and
         logical_date; ti = this task instance, with its try_number and xcom_pull());
         outlet_events: for `report`, where the facts of the asset's event are written.
    Out: a small value, which Airflow keeps as the task's XCom "return_value": for orders,
         the day's folder in the lake and its counts; for rides, the number of months loaded;
         for report, the facts of the asset event; None for the others. A failed step raises
         StepFailed: the retry policy decides whether Airflow tries again (state up_for_retry)
         or gives up (failed; the tasks below it become upstream_failed). A night with no new
         month of rides raises AirflowSkipException.
    """
    settings = nightly_steps.Settings.from_env()  # ORBIT_DATA and friends, as nightly.sh
    day = nightly_policy.day_of(params, dag_run)  # the day of data, from the run's own dates
    run_type = getattr(dag_run.run_type, "value", dag_run.run_type)
    print(
        f"nightly: step {step}, day {day}, {run_type} run, try {ti.try_number}, data {settings.data}"
    )
    # Practice only: faults.toml in the data folder can make this try slow or failed.
    failures.apply_fault(step, day, settings, ti.try_number)
    done = nightly_steps.run_step(step, day, settings)
    if step == "rides":
        if done == 0:
            raise AirflowSkipException("no new month of rides: nothing to do")
        return done  # the number of months loaded, as the task's XCom
    if step == "orders":
        return nightly_steps.loaded_counts(day, settings)  # a path and two counts, not rows
    if step == "report":
        # The counts that `orders` handed on (None if that XCom is missing), the numbers of the
        # report, and the day's folder: the facts that travel with the event of LAKE_ORDERS.
        loaded = ti.xcom_pull(task_ids="orders")
        partition = str(settings.lake / "orders" / f"day={day}")
        extra = event_extra(day, partition, nightly_steps.read_report(day, settings), loaded)
        if outlet_events is not None:
            outlet_events[LAKE_ORDERS].extra = extra
        return extra
    return None


def wait_for_file(params, dag_run, ti):
    """One check of `expect`: pick up again, then is the day's file in the drop folder?

    In:  what Airflow hands a task (see run_step).
    Out: PokeReturnValue(is_done=True, xcom_value={"day", "file"}) when the file is there:
         the sensor ends with success and hands the day and the file on through XCom;
         False when it is not there yet: in mode "reschedule" the task leaves its worker and
         Airflow starts the next check ORBIT_WAIT_POKE seconds later. Any other failure (the
         pickup crashed, exit code 1) raises StepFailed, and the usual retries apply.
    Why it picks up first: a file the partner uploaded after `pickup` ran is still in the
    landing folder (with ORBIT_ORDERS_SOURCE=api: still at the partner); the pickup, under
    its lock, is safe to repeat.
    """
    settings = nightly_steps.Settings.from_env()
    day = nightly_policy.day_of(params, dag_run)
    failures.apply_fault("expect", day, settings, ti.try_number)
    nightly_steps.run_step("pickup", day, settings)
    try:
        nightly_steps.run_step("expect", day, settings)
    except nightly_steps.StepFailed as failed:
        if failed.code == failures.EXIT_MISSING:  # 3: not there yet; check again later
            print(f"expect: the file of {day} has not come yet")
            return False
        raise
    found = settings.drops / f"orders_{day}.csv"
    return PokeReturnValue(is_done=True, xcom_value={"day": day, "file": str(found)})


with DAG(
    dag_id="nightly",
    description="Orbit's nightly job: orders of one day, new rides, check, report",
    # 02:00 every day on the shop's clock (Sao Paulo had summer time until 2019: the cron line
    # follows the clock, so the run is at 04:00 UTC in summer and 05:00 UTC in winter).
    # interval: each run is about the 24 hours before it, so its logical date (the start of
    # that interval) falls on the day of data: the run of 02:00 on 4 August is "3 August".
    schedule=CronTriggerTimetable(
        "0 2 * * *", timezone="America/Sao_Paulo", interval=timedelta(days=1)
    ),
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    params={
        # "" = the day before the run was due, on the shop's clock (as nightly.sh without a day).
        "day": Param(
            "",
            type="string",
            pattern=r"^(\d{4}-\d{2}-\d{2})?$",
            description="The day of data, YYYY-MM-DD; empty = yesterday on the shop's clock",
        ),
    },
    tags=["orbit", "pipelines"],
    doc_md=__doc__,
    # Every task: retries with a pause that doubles up to a cap, a time limit per try, the
    # retry policy, and the callbacks that write (and on giving up, send) alerts.
    default_args=nightly_policy.task_defaults(),
    # A run not finished ORBIT_RUN_DEADLINE seconds (4 hours) after it was queued is late:
    # the triggerer calls nightly_policy.deadline_missed. (Airflow 2's SLAs did this.)
    deadline=nightly_policy.run_deadline(),
) as dag:
    # One task per step. op_kwargs: the arguments our function gets from us (the step's name);
    # Airflow adds params and dag_run itself.
    pickup = PythonOperator(
        task_id="pickup",
        python_callable=run_step,
        op_kwargs={"step": "pickup"},
        max_active_tis_per_dag=SOURCE_SLOTS,  # the throttle on the source, over all runs
    )
    # expect waits for a late file as a sensor: a check every 5 minutes, the worker given back
    # in between (mode "reschedule"), at most 3 hours from its first check; then it fails with
    # AirflowSensorTimeout, which is never retried, and pages ('Passing data and waiting for
    # events' measured it against the retries it replaced and against a deferrable sensor).
    expect = PythonSensor(
        task_id="expect",
        python_callable=wait_for_file,
        mode="reschedule",
        poke_interval=FAILURE["wait_poke"],
        timeout=FAILURE["wait_timeout"],
    )
    # orders and check read and write the lake: each takes one slot of the pool orbit_lake,
    # shared by every DAG, so that a backfill of 90 days cannot fill all 32 workers with them.
    orders = PythonOperator(
        task_id="orders",
        python_callable=run_step,
        op_kwargs={"step": "orders"},
        pool=FAILURE["lake_pool"],
    )
    rides = PythonOperator(task_id="rides", python_callable=run_step, op_kwargs={"step": "rides"})
    check = PythonOperator(
        task_id="check",
        python_callable=run_step,
        op_kwargs={"step": "check"},
        pool=FAILURE["lake_pool"],
    )
    # report writes the day's marker; when it succeeds, Airflow records an event of the asset
    # LAKE_ORDERS, which starts every DAG scheduled on it (outlets: the assets a task writes).
    report = PythonOperator(
        task_id="report",
        python_callable=run_step,
        op_kwargs={"step": "report"},
        outlets=[LAKE_ORDERS],
    )

    # The arrows: the five orders steps in a line. `rides` gets no arrow: it needs nothing,
    # and nothing needs it, so the scheduler may start it at the same time as `pickup`.
    # Every task keeps the trigger rule all_success (start only when every task it needs
    # succeeded): a step must never work on the missing output of a failed one. When rides
    # fails, the report is still written (it does not need rides) and the run is "failed",
    # which is right: something needs a person, and the alert says it can wait until morning.
    pickup >> expect >> orders >> check >> report
