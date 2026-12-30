"""Orbit's nightly job and its warehouse in Dagster, thinking in ASSETS ('A second opinion: Dagster and Prefect').

The Airflow DAGs pipelines/dags/nightly.py and pipelines/dags/warehouse.py say WHAT TO RUN:
six tasks and their arrows, then two tasks of dbt. This file says WHAT SHOULD EXIST: the day's
file in the drop folder, the day's orders in the lake, the day's report, the months of rides,
and every table of the dbt project. Dagster works out the order from what each asset is made
from, and remembers, for every day, which assets exist and when they were made. The work is
the same: every asset calls the same functions of orbit.pipelines.nightly_steps as the Airflow
tasks do (the same commands as pipelines/nightly.sh), and the dbt assets run the same `dbt
build` of warehouse/. Nothing of orbit.pipelines was rewritten. This is a lab: Dagster is not
installed in the project, and nothing of the product depends on this file.

How to run it, from the project folder (~/orbit); labs/177-*/dagster_lab.py does all of this
for you and measures it:

    export DAGSTER_HOME=$PWD/data/dagster       # Dagster's folder: dagster.yaml, history
    export ORBIT_DATA=/tmp/orbit-177 ORBIT_TODAY=2018-08-11
    DG="uv run --with dagster==1.13.35 --with dagster-webserver==1.13.35 --with dagster-dbt==0.29.35 --with dagster-postgres==0.29.35"
    $DG dagster dev -f labs/177-a-second-opinion-dagster-and-prefect/nightly_assets.py -p 3000
    # one day, without the web page:
    $DG dagster asset materialize -f labs/177-*/nightly_assets.py --select 'group:nightly' --partition 2018-08-03

What the file does:
    1. The settings: retries (the same environment variables as the Airflow DAG), the shop's
       calendar as DAILY PARTITIONS (one partition per day of data, from 1 January 2018), and
       the dbt project (its manifest, the file in which dbt describes every model and test).
    2. step(): what every asset does: run one step of nightly_steps for the day of the
       partition, with the practice faults of 'Retries, alerts and limits' (faults.toml), and
       turn a failed step into a Dagster failure that may or may not be retried, by the same
       rules as Airflow's retry policy (orbit.pipelines.failures.decide).
    3. The assets of the night, group "nightly", partitioned by day:
         orders_drop    the day's file in the drop folder (steps pickup, then expect)
         lake_orders    the day's orders in the lake, CSV and Parquet (step orders), in the
                        pool orbit_lake (at most 4 at once, over all runs)
         orders_report  the day's report and its marker _SUCCESS (step report)
       and one ASSET CHECK, lake_orders_pass_the_data_test (step check, also in the pool): a
       test that belongs to the asset lake_orders. It is "blocking": when it fails, the report
       is not made. In Airflow `check` was a task like the others.
    4. lake_rides, group "rides", NOT partitioned: the months of taxi rides. It has nothing to
       do with one day of orders, so it gets its own job and schedule. A night with no new
       month makes no new version of it (Airflow marks that night's task "skipped").
    5. The dbt assets, from the dbt manifest: one asset per model, seed and snapshot, and one
       asset check per data test on a model (dagster-dbt does this by itself). Their function
       runs `dbt build` (models, tests, snapshot) for whichever of them a run selects; unit
       tests are left out, as in the release step of 'CI/CD for data'.
    6. Jobs, schedules and sensors:
         nightly_job + its schedule   the night's assets for one day, at 02:00 on the shop's
                                      clock, for the day before (as the Airflow DAG)
         nightly_job_in_process       the same, every step inside the run's own process
         rides_job + its schedule     lake_rides, at 02:00
         warehouse_job                every dbt asset
         orders_file_arrived          a SENSOR (a small function the daemon calls every 30 s):
                                      for each file of a day in the landing folder whose report
                                      does not exist yet, ask for a run of that day. It does
                                      the job of Airflow's waiting task `expect`, without
                                      holding a slot while it waits
         report_made_build_warehouse  an asset sensor: when orders_report gets a new version,
                                      run warehouse_job (Airflow: the warehouse DAG scheduled on
                                      the asset LAKE_ORDERS). Several new days between two looks
                                      give ONE build
         alert_on_failure             a run-failure sensor: a run that failed writes an alert
                                      for a person with failures.send (the alerts file, and
                                      ORBIT_ALERT_URL if set)
    7. Definitions: everything above, with the resource `dbt` (how to start dbt).

Words used below:
    asset           something that should exist in storage: a file, a folder, a table
    materialize     run an asset's function so that the asset exists (a new version of it)
    partition       one slice of an asset; here one day of data, named "2018-08-03"
    asset check     a test attached to one asset; its result is shown on the asset
    blocking        a failed blocking check stops the assets made from its asset in that run
    op              Dagster's word for one function it runs; every asset runs as one op
    job             a selection of assets (or ops) that runs together; a run is one run of it
    schedule        starts a job at fixed times (a cron line on a clock)
    sensor          a function the Dagster daemon calls every 30 s by default; it may ask for
                    runs (RunRequest) or say why not (SkipReason)
    resource        an object handed to assets, such as "how to start dbt"
    pool            a named number of slots shared by every run: an op in a pool runs only when
                    it gets a slot (set with `dagster instance concurrency set orbit_lake 4`)
    RetryPolicy     how often a failed op is tried again, and how long to wait in between
    manifest        target/manifest.json, dbt's description of every model, test and arrow
"""

import os
import sys
from datetime import UTC, datetime
from pathlib import Path

import dagster as dg
from dagster_dbt import DbtCliResource, DbtProject, dbt_assets

from orbit.data.shop_db import read_env_file
from orbit.pipelines import failures, nightly_steps

# --- 1. The settings ------------------------------------------------------------------------

PROJECT = nightly_steps.PROJECT  # the project folder (~/orbit)


def _seconds(name: str, default: float) -> float:
    """An environment variable as a number of seconds, or the default (the Airflow names)."""
    return float(os.environ.get(name) or default)


# Retries: 3 more tries, the first after ORBIT_RETRY_DELAY seconds (5 minutes), each pause
# twice the one before (EXPONENTIAL), with a random part (PLUS_MINUS) so that 10 failed days
# do not all come back in the same second. Dagster has no cap on the pause (Airflow's
# max_retry_delay); with 3 retries the longest pause is 4 x 5 = 20 minutes anyway.
RETRY = dg.RetryPolicy(
    max_retries=int(_seconds("ORBIT_RETRIES", 3)),
    delay=_seconds("ORBIT_RETRY_DELAY", 300),
    backoff=dg.Backoff.EXPONENTIAL,
    jitter=dg.Jitter.PLUS_MINUS,
)

# One partition per day of data, on the shop's clock. hour_offset=2: the day 2018-08-03 is
# complete at 02:00 on 4 August in Sao Paulo, and the schedule built from this (part 6) runs at
# that moment for that day, as the Airflow DAG's data interval does. No end date: a new
# partition appears every night (on this server the list runs from 2018 to today).
DAYS = dg.DailyPartitionsDefinition(
    start_date="2018-01-01", timezone="America/Sao_Paulo", hour_offset=2
)

# dbt reads the password from the .env of the folder it runs in, and Dagster runs it inside
# warehouse/, where there is no .env. So the password (and the other database settings) of the
# project's .env go into this process's environment, which every run inherits; a variable the
# shell already set wins. Nothing is printed. (Careful: Dagster ITSELF loads the .env of the
# folder it is started in, and there the file wins over the shell: started in ~/orbit, a shell's
# POSTGRES_DB=orbit_copy became `orbit`. dagster_lab.py starts Dagster in DAGSTER_HOME.)
for _name, _value in read_env_file(PROJECT / ".env").items():
    if _name.startswith("POSTGRES_"):
        os.environ.setdefault(_name, _value)

# The dbt project: warehouse/ (ORBIT_WAREHOUSE_DIR to use another copy). dbt writes its
# manifest and run results into the data folder, not into warehouse/target, so that a run here
# never mixes with the dbt you run by hand.
WAREHOUSE = DbtProject(
    project_dir=Path(os.environ.get("ORBIT_WAREHOUSE_DIR") or PROJECT / "warehouse"),
    profiles_dir=Path(os.environ.get("ORBIT_WAREHOUSE_DIR") or PROJECT / "warehouse"),
    target_path=nightly_steps.Settings.from_env().data / "dagster" / "dbt-target",
)
# dagster-dbt's documentation calls WAREHOUSE.prepare_if_dev() here: under `dagster dev` it
# runs `dbt deps` and `dbt parse`, so that the manifest is always fresh. But every process that
# loads this file runs it again, and Dagster starts a new process for every run and for every
# step of a run: the lab measured about 10 s more per step. So it runs only when asked
# (ORBIT_DAGSTER_PREPARE=1, to measure it); otherwise `dagster_lab.py setup` (or `dbt parse`
# by hand) makes the manifest once, as a production server makes it when the code is deployed.
if os.environ.get("ORBIT_DAGSTER_PREPARE") == "1":
    WAREHOUSE.prepare_if_dev()


# --- 2. One step of the nightly job for one day ---------------------------------------------


def step(name: str, context: dg.AssetExecutionContext | dg.AssetCheckExecutionContext):
    """Run the step `name` of nightly_steps for the day of this run's partition.

    In:  the step's name (a key of nightly_steps.NEEDS) and Dagster's context of the run (its
         partition key is the day, such as "2018-08-03"; retry_number is 0 at the first try).
    Out: what nightly_steps.run_step returns (the number of months for rides, else None).
         A failed step raises dg.Failure. allow_retries=False for failures that another try
         cannot cure (failures.decide: a file refused by the data rules, a failed data test),
         so the RetryPolicy is not used for them; any other failure is tried again.
    """
    settings = nightly_steps.Settings.from_env()  # ORBIT_DATA and friends, as nightly.sh
    op = context.op_execution_context  # the same facts for an asset and for a check
    # The day: the run's partition; for an asset without partitions (rides), yesterday on the
    # shop's clock, as nightly.sh without a day.
    day = op.partition_key if op.has_partition_key else nightly_steps.pick_day("", _now(), settings)
    tries = op.retry_number + 1  # 1 = the first try
    context.log.info(f"step {name}, day {day}, try {tries}, run {op.run_id[:8]}")
    try:
        # Practice only: faults.toml in the data folder can make this try slow or failed.
        failures.apply_fault(name, day, settings, tries)
        return nightly_steps.run_step(name, day, settings)
    except nightly_steps.StepFailed as failed:
        verdict = failures.decide(name, failed.code)
        raise dg.Failure(
            description=f"{failed} ({verdict.action}: {verdict.reason})",
            metadata={"exit_code": failed.code, "runbook": failures.RUNBOOK + verdict.runbook},
            allow_retries=verdict.action == failures.RETRY,
        ) from failed


def _now() -> datetime:
    """This moment, with its time zone (UTC): for a run without a partition (rides)."""
    return datetime.now(UTC)


# --- 3. The assets of the night ---------------------------------------------------------------


@dg.asset(
    group_name="nightly",
    partitions_def=DAYS,
    retry_policy=RETRY,
    kinds={"python", "file"},
    description="The day's orders file in the drop folder (steps pickup, then expect).",
)
def orders_drop(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Pick up the partner's complete files, then check that the day's file is among them."""
    step("pickup", context)  # under nightly_steps' lock: one pickup at a time
    step("expect", context)  # exit code 3 when the file has not come: retried
    path = nightly_steps.Settings.from_env().drops / f"orders_{context.partition_key}.csv"
    return dg.MaterializeResult(metadata={"path": dg.MetadataValue.path(str(path))})


@dg.asset(
    group_name="nightly",
    partitions_def=DAYS,
    deps=[orders_drop],  # made from the day's file: the arrow orders_drop -> lake_orders
    retry_policy=RETRY,
    pool="orbit_lake",  # at most `dagster instance concurrency set orbit_lake 4` at once
    kinds={"python", "parquet"},
    description="The day's orders in the lake, CSV and Parquet (step orders).",
)
def lake_orders(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Load the day's file into the lake; record its folder and counts on the asset."""
    step("orders", context)
    counts = nightly_steps.loaded_counts(context.partition_key, nightly_steps.Settings.from_env())
    return dg.MaterializeResult(
        metadata={
            "partition": dg.MetadataValue.path(counts["partition"]),
            "rows": counts["rows"],  # good rows in the day's folder
            "rejected": counts["rejected"],  # rows set aside by the data rules
        }
    )


@dg.asset_check(
    asset=lake_orders,
    blocking=True,  # a failed test stops orders_report in the same run
    partitions_def=DAYS,  # the check runs in the run of each day, after lake_orders
    retry_policy=RETRY,
    pool="orbit_lake",
    description="The data test over every day of orders in the lake (step check).",
)
def lake_orders_pass_the_data_test(context: dg.AssetCheckExecutionContext):
    """Run the step check; it passes when the program ends with 0."""
    try:
        step("check", context)
    except dg.Failure as failed:  # a problem found in the lake: the check fails, not the run
        return dg.AssetCheckResult(passed=False, metadata=dict(failed.metadata or {}))
    return dg.AssetCheckResult(passed=True)


@dg.asset(
    group_name="nightly",
    partitions_def=DAYS,
    deps=[lake_orders],
    retry_policy=RETRY,
    kinds={"duckdb", "text"},
    description="The day's report (orders, items, revenue) and the marker _SUCCESS.",
)
def orders_report(context: dg.AssetExecutionContext) -> dg.MaterializeResult:
    """Write the day's report with DuckDB, then the marker; record its numbers on the asset."""
    step("report", context)
    numbers = nightly_steps.read_report(context.partition_key, nightly_steps.Settings.from_env())
    return dg.MaterializeResult(metadata=numbers or {})  # orders, items, revenue


# --- 4. The rides: not a day's asset -----------------------------------------------------------


@dg.asset(
    group_name="rides",
    retry_policy=RETRY,
    output_required=False,  # a night with no new month makes no new version
    kinds={"python", "parquet"},
    description="Every month of taxi rides in the lake (step rides).",
)
def lake_rides(context: dg.AssetExecutionContext):
    """Load every new month of rides; say so only when there was one."""
    months = step("rides", context)
    if months:
        yield dg.Output(None, metadata={"months_loaded": months})
    else:
        context.log.info("no new month of rides: nothing to do")


# --- 5. The dbt assets -------------------------------------------------------------------------


@dbt_assets(
    manifest=WAREHOUSE.manifest_path,
    project=WAREHOUSE,
    exclude="resource_type:unit_test",  # unit tests run in CI ('CI/CD for data')
)
def warehouse(context: dg.AssetExecutionContext, dbt: DbtCliResource):
    """`dbt build` of the selected dbt assets; dagster-dbt turns dbt's events into Dagster's."""
    yield from dbt.cli(["build"], context=context).stream()


# --- 6. Jobs, schedules and sensors ------------------------------------------------------------

nightly_job = dg.define_asset_job(
    "nightly_job", selection=dg.AssetSelection.groups("nightly"), partitions_def=DAYS
)
# The same assets with every step inside the run's own process (in_process_executor), instead
# of a new Python process per step (Dagster's default, the multiprocess executor): fewer
# seconds between steps, no steps side by side, and a crash of one step ends the whole run.
nightly_job_in_process = dg.define_asset_job(
    "nightly_job_in_process",
    selection=dg.AssetSelection.groups("nightly"),
    partitions_def=DAYS,
    executor_def=dg.in_process_executor,
)
rides_job = dg.define_asset_job("rides_job", selection=[lake_rides])
warehouse_job = dg.define_asset_job("warehouse_job", selection=[warehouse])

# 02:00 on the shop's clock, for the partition that has just ended (the day before).
nightly_schedule = dg.build_schedule_from_partitioned_job(nightly_job)
rides_schedule = dg.ScheduleDefinition(
    job=rides_job, cron_schedule="0 2 * * *", execution_timezone="America/Sao_Paulo"
)


@dg.sensor(job=nightly_job, minimum_interval_seconds=30)
def orders_file_arrived(context: dg.SensorEvaluationContext):
    """Ask for a run of every day whose file is in the landing folder and has no report yet.

    In:  Dagster's context (its instance knows which partitions of orders_report exist).
    Out: one RunRequest per such day. run_key = the day and the file's time: Dagster never
         starts two runs with the same run_key, so a file asks once, and a file uploaded
         again (a new time) asks again.
    """
    settings = nightly_steps.Settings.from_env()
    incoming = settings.data / "landing" / "orders" / "incoming"
    done = context.instance.get_materialized_partitions(orders_report.key)
    for path in sorted(incoming.glob("orders_????-??-??.csv")):
        day = path.stem.removeprefix("orders_")
        if day not in done and DAYS.has_partition_key(day):
            yield dg.RunRequest(run_key=f"{day}:{path.stat().st_mtime_ns}", partition_key=day)


@dg.asset_sensor(asset_key=orders_report.key, job=warehouse_job, minimum_interval_seconds=30)
def report_made_build_warehouse(context: dg.SensorEvaluationContext, asset_event):
    """A new version of orders_report (any day): build the warehouse once."""
    return dg.RunRequest(run_key=context.cursor)


# On from the start (the other sensors start stopped, Dagster's default): a failure must
# always reach a person.
@dg.run_failure_sensor(minimum_interval_seconds=30, default_status=dg.DefaultSensorStatus.RUNNING)
def alert_on_failure(context: dg.RunFailureSensorContext):
    """A run that failed: write the alert for a person, as Airflow's OnCallNotifier does."""
    failed = [e for e in context.get_step_failure_events()]
    task = failed[0].step_key if failed else None
    reason = failed[0].event_specific_data.error.message if failed else "the run failed"
    failures.send(
        {
            "kind": "gave_up",
            "dag": f"dagster {context.dagster_run.job_name}",
            "run": context.dagster_run.run_id,
            "task": task,
            "day": context.dagster_run.tags.get("dagster/partition"),
            "reason": reason.strip().splitlines()[0][:300],
            "urgency": failures.urgency(task),
            "runbook": "",
            "notify": True,
        },
        nightly_steps.Settings.from_env(),
    )


# The dbt program of the environment that runs this file (next to its Python).
DBT = str(Path(sys.executable).parent / "dbt")

# --- 7. Definitions: what Dagster loads from this file -----------------------------------------

# The executor of every run that names none (an asset backfill, a click on "Materialize"):
# Dagster's default (a process per step) unless ORBIT_DAGSTER_EXECUTOR=in_process.
EXECUTOR = (
    dg.in_process_executor
    if os.environ.get("ORBIT_DAGSTER_EXECUTOR") == "in_process"
    else dg.multiprocess_executor
)

defs = dg.Definitions(
    assets=[orders_drop, lake_orders, orders_report, lake_rides, warehouse],
    asset_checks=[lake_orders_pass_the_data_test],
    jobs=[nightly_job, nightly_job_in_process, rides_job, warehouse_job],
    schedules=[nightly_schedule, rides_schedule],
    sensors=[orders_file_arrived, report_made_build_warehouse, alert_on_failure],
    executor=EXECUTOR,
    # How to start dbt: the dbt of the project's environment, next to this Python.
    resources={"dbt": DbtCliResource(project_dir=WAREHOUSE, dbt_executable=DBT)},
)
