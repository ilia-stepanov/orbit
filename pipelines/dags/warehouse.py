"""The release step of the warehouse: build production from the released dbt project ('CI/CD for data').

Every day, as soon as the nightly load has finished the day (the DAG `nightly`, whose task
`report` updates the asset LAKE_ORDERS), this DAG runs `dbt build --target prod` of the RELEASED copy of the dbt project, the folder
data/warehouse/current that `python -m orbit.pipelines.release deploy` points at: never the
files someone is editing in warehouse/. When the build succeeded, it keeps the build's manifest
as production's state, which slim CI (scripts/ci.sh) compares every change with.

How to run it (with the settings of pipelines/airflow.sh):

    uv run python -m orbit.pipelines.release deploy    # once: release the commit of main
    pipelines/airflow.sh dags list                     # Airflow found this file: "warehouse"
    pipelines/airflow.sh dags test warehouse           # one run, here, now
    pipelines/airflow.sh dags unpause warehouse        # let the asset's events start it

What the file does:
    1. Imports only Airflow, the standard library and nightly_policy (for the alert): the
       dag-processor reads this file every 30 seconds, so nothing slow happens at its top.
    2. The DAG: started by the asset LAKE_ORDERS (orbit.pipelines.assets), the event that the
       nightly DAG's `report` task records when one more day of orders is in the lake, checked
       and reported ('Passing data and waiting for events'). Until that page it ran at 04:00,
       a guess: two hours for nothing on most nights, and a build without the day on the
       nights the partner's file came late. batch_asset_events=True: events that came while a
       build was queued or running are taken by ONE next build (Airflow 3.4 makes one run per
       event by default, which after a backfill of 90 days would mean 90 full builds). One run
       at a time, no catchup: the next build rebuilds everything anyway.
    3. Two tasks, one arrow:
         dbt_build      `python -m orbit.pipelines.release build`: dbt build --target prod of
                        the current release, the data tests and the snapshot included, the
                        unit tests left out (CI runs them). A failed model or test makes dbt
                        end with 1, and the task fails.
         publish_state  `python -m orbit.pipelines.release publish-state`: copy the manifest
                        of that build to data/warehouse/prod-manifest/. It runs only when
                        dbt_build succeeded (the trigger rule all_success), so production's
                        state never describes tables that a failed build did not make.
    4. A task that gives up raises an alert for a person (nightly_policy.OnCallNotifier, the
       alerts of 'Retries, alerts and limits'). One retry after 10 minutes covers a database
       that was restarting; a failed data test fails again, and a person must look.

Words used below:
    DAG             directed acyclic graph: tasks joined by one-way arrows with no loop
    BashOperator    Airflow's task that runs a shell command; it fails when the command ends
                    with an exit status other than 0, and is marked "skipped" on 99
    release         the copy of warehouse/ of one commit that passed CI, made by `deploy`
    manifest        target/manifest.json: dbt's description of every model and test
    production      the tables people read: the schemas analytics, analytics_staging,
                    analytics_intermediate and analytics_snapshots (dbt's target prod)
    schedule        when Airflow starts runs: here the events of an asset, not a clock
    asset           a piece of data that a task writes (its outlets) and DAGs wait for; each
                    update is an "asset event"
    catchup=False   after days without runs, start only the most recent one (it matters only
                    for clock schedules; kept so that a change back to a clock is safe)
"""

import sys
from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, AssetTriggeredTimetable

from orbit.pipelines.assets import LAKE_ORDERS
from orbit.pipelines.nightly_policy import OnCallNotifier

# The project folder (~/orbit): the commands run there, so that dbt finds the .env file with
# the password. The Python of the same virtual environment as Airflow.
PROJECT = Path(__file__).resolve().parents[2]
PYTHON = sys.executable

with DAG(
    dag_id="warehouse",
    description="Build production's dbt tables from the released project, when the day is ready",
    # Started when the nightly DAG has finished a day (an event of LAKE_ORDERS); the events
    # that piled up while a build was busy are taken together by the next one.
    schedule=AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True),
    start_date=pendulum.datetime(2026, 12, 1, tz="America/Sao_Paulo"),
    catchup=False,
    max_active_runs=1,
    tags=["orbit", "warehouse"],
    doc_md=__doc__,
    default_args={
        "retries": 1,  # one more try: a database that was restarting
        "retry_delay": timedelta(minutes=10),
        "execution_timeout": timedelta(hours=1),  # a build that hangs is stopped
        "on_failure_callback": OnCallNotifier("gave_up"),  # a person is told
    },
) as dag:
    # cwd: the folder the command runs in. env is not given, so the command gets the
    # environment of the worker (POSTGRES_DB, ORBIT_DATA ... as pipelines/airflow.sh start set).
    # The command does not end in .sh, so Airflow does not look for a template file.
    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{PYTHON} -m orbit.pipelines.release build",
        cwd=str(PROJECT),
    )
    publish_state = BashOperator(
        task_id="publish_state",
        bash_command=f"{PYTHON} -m orbit.pipelines.release publish-state",
        cwd=str(PROJECT),
    )

    dbt_build >> publish_state
