"""DAGs that start on events, not on a clock ('Passing data and waiting for events').

Three small DAGs, for the measurements of labs/170-passing-data-and-waiting-for-events/events.py.
Like waiting_lab.py, Airflow reads this file only when pipelines/airflow.sh is started with
ORBIT_LAB_DAGS set to this folder.

What the file does:
    1. orders_ready: scheduled on the asset LAKE_ORDERS (orbit.pipelines.assets), which the
       nightly DAG's `report` task updates. Each run reads the events that started it
       (triggering_asset_events), turns them into a list of days, and starts ONE MAPPED TASK
       PER DAY (dynamic task mapping, `.expand`): each copy reads that day's report.
    2. orders_ready_batched: the same, with batch_asset_events=True: events that piled up
       while the DAG was busy are taken together by ONE run (Airflow 3.4's default makes one
       run per event).
    3. partner_signal: EVENT-DRIVEN scheduling. Its asset has a WATCHER: a trigger in the
       triggerer that watches the inbox for a file named ready.flag, deletes it and records an
       asset event, which starts the DAG. Nobody's task updates this asset: the outside world
       does (here, a person or a script that writes the file).

Words used below:
    asset event              "this asset was updated", with a small dictionary of facts
    triggering_asset_events  what Airflow hands a run started by assets: for each asset, the
                             events that started it
    dynamic task mapping     one task written once, copied at run time once per item of a list
                             that an earlier task returned (`.expand(day=...)`); each copy has
                             a map_index (0, 1, 2 ...)
    TaskFlow                 Airflow's way of writing tasks as decorated Python functions
                             (`@task`); what one returns becomes its XCom, and passing it to
                             another task draws the arrow
    AssetWatcher             a trigger attached to an asset: when the trigger fires, Airflow
                             records an event of the asset
"""

import os
from pathlib import Path

import pendulum
from airflow.providers.standard.triggers.file import DirectoryFileDeleteTrigger
from airflow.sdk import DAG, Asset, AssetTriggeredTimetable, AssetWatcher, task

from orbit.pipelines import nightly_steps
from orbit.pipelines.assets import LAKE_ORDERS, days_of

INBOX = Path(os.environ.get("ORBIT_LAB_INBOX") or "/tmp/orbit-170/inbox")
START = pendulum.datetime(2026, 1, 1, tz="UTC")


@task
def days_ready(triggering_asset_events=None) -> list[str]:
    """The days named by the events that started this run, oldest first (an XCom list)."""
    events = []
    for asset, asset_events in (triggering_asset_events or {}).items():
        for event in asset_events:
            print(f"event of {asset}: {event.timestamp} from {event.source_run_id}: {event.extra}")
            events.append(event)
    days = days_of(events)
    print(f"{len(events)} event(s), days {days}")
    return days


@task(map_index_template="{{ day }}")  # the copy's name on the web page: its day
def summarize(day: str) -> dict:
    """One mapped copy: the numbers of one day's report, read from the report file."""
    report = nightly_steps.read_report(day, nightly_steps.Settings.from_env())
    print(f"{day}: {report}")
    return {"day": day, **(report or {})}


with DAG(
    dag_id="orders_ready",
    schedule=[LAKE_ORDERS],  # a run for every event of the asset (Airflow 3.4's default)
    start_date=START,
    catchup=False,
    tags=["lab170"],
):
    summarize.expand(day=days_ready())  # one copy of summarize per day in the list

with DAG(
    dag_id="orders_ready_batched",
    # The same asset, but events that came while a run was queued or running are taken
    # together by the next run, instead of one run each.
    schedule=AssetTriggeredTimetable(LAKE_ORDERS, batch_asset_events=True),
    start_date=START,
    catchup=False,
    max_active_runs=1,
    tags=["lab170"],
):
    summarize.expand(day=days_ready())


# The partner's "ready" signal: an asset that a watcher in the triggerer updates when the file
# ready.flag appears in the inbox (the trigger deletes the file, so that it fires once per file;
# a trigger that stays true would start runs forever).
PARTNER_READY = Asset(
    name="partner_ready",
    uri="x-orbit://partner/ready",
    watchers=[
        AssetWatcher(
            name="partner_ready_flag",
            trigger=DirectoryFileDeleteTrigger(
                directory=str(INBOX), filename="ready.flag", poke_interval=5.0
            ),
        )
    ],
)


@task
def react(triggering_asset_events=None) -> int:
    """Say which events started this run; return how many there were (an XCom number)."""
    count = 0
    for asset, asset_events in (triggering_asset_events or {}).items():
        for event in asset_events:
            print(f"event of {asset}: {event.timestamp}: {event.extra}")
            count += 1
    return count


with DAG(
    dag_id="partner_signal",
    schedule=[PARTNER_READY],
    start_date=START,
    catchup=False,
    tags=["lab170"],
):
    react()
