"""The data that Orbit's DAGs hand to each other, as Airflow assets ('Passing data and waiting for events').

A DAG that needs another DAG's table should not guess when that table is ready ("the nightly
job is usually done by 02:10, so start at 03:00"). It should start when the table IS ready.
Airflow 3 does this with ASSETS: a task names the asset it writes in `outlets=[...]`; when that
task succeeds, Airflow records an ASSET EVENT ("the asset was updated, here are a few facts");
a DAG whose `schedule=[...]` names the asset is started by that event. This module is the one
place where Orbit's assets are defined, so that the DAG that writes one and the DAGs that read
it use the same object:

    from orbit.pipelines.assets import LAKE_ORDERS

    # the producer: pipelines/dags/nightly.py, task `report`
    PythonOperator(task_id="report", ..., outlets=[LAKE_ORDERS])

    # a consumer: starts every time a day of orders is ready
    with DAG(dag_id="warehouse", schedule=[LAKE_ORDERS], ...): ...

What the module does:
    1. LAKE_ORDERS: the asset "the orders of one more day are in the lake, checked and
       reported". The nightly DAG's `report` task updates it: report runs only after `check`
       passed, and writes the day's marker _SUCCESS, so an event means "this day is ready".
    2. event_extra(): the small facts that travel with each event (the day, the folder of the
       day in the lake, the counts of the report), built from what the tasks pass on through
       XCom. A consumer reads them from `triggering_asset_events` instead of opening the lake
       to find out which day came.
    3. days_of(): the days named by a list of asset events, oldest first, without repeats:
       what a consumer works on.

Words used below:
    asset         Airflow 3's name for a piece of data that a task produces, named by a name
                  and a URI (called a "dataset" in Airflow 2.4 to 2.10)
    URI           a text address such as s3://bucket/path; Airflow only compares it, it never
                  opens it. A scheme that starts with "x-" is a made-up one that Airflow does
                  not check or rewrite (x-orbit://lake/orders)
    outlet        an asset a task declares it writes (`outlets=[...]`)
    asset event   the record "this asset was updated by this task of this run", with a small
                  dictionary of facts (`extra`); kept in the metadata database
    XCom          "cross-communication": a small value one task hands to another, kept in the
                  metadata database (the return value of a task is pushed automatically)
"""

from __future__ import annotations

from collections.abc import Iterable

from airflow.sdk import Asset

# 1. The orders of the lake: one more day each night. The URI is a made-up address (scheme
# x-orbit), because the folder differs from one computer to another (ORBIT_DATA): Airflow uses
# the URI only as an identity, and the folder of each day travels in the event's extra.
LAKE_ORDERS = Asset(
    name="orbit_lake_orders",
    uri="x-orbit://lake/orders",
    group="orbit_lake",
    extra={"owner": "data team", "written_by": "nightly.report"},
)

# The keys an event of LAKE_ORDERS carries, in this order (a test checks the producer).
EVENT_KEYS = ("day", "partition", "orders", "items", "revenue", "rows", "rejected")


def event_extra(day: str, partition: str, report: dict | None, loaded: dict | None) -> dict:
    """The facts that travel with one event of LAKE_ORDERS.

    In:  the day (YYYY-MM-DD); the day's folder in the lake (a path as text: consumers read
         the data from there, it never travels itself); report: what the report task read
         from the day's report (orders, items, revenue), or None; loaded: what the orders
         task handed on through XCom (rows, rejected), or None when it handed nothing.
    Out: a small dictionary of plain values (text and numbers), as Airflow stores it with the
         event; missing numbers are None.
    """
    report = report or {}
    loaded = loaded or {}
    return {
        "day": day,
        "partition": partition,
        "orders": report.get("orders"),
        "items": report.get("items"),
        "revenue": report.get("revenue"),
        "rows": loaded.get("rows"),
        "rejected": loaded.get("rejected"),
    }


def days_of(events: Iterable) -> list[str]:
    """The days named by asset events, oldest first, each once.

    In:  asset events as Airflow hands them to a consumer (objects with an `extra`
         dictionary), or plain dictionaries with the key "extra".
    Out: the sorted list of their "day" values; an event without a day is left out.
    """
    days = set()
    for event in events:
        extra = event.get("extra") if isinstance(event, dict) else getattr(event, "extra", None)
        if extra and extra.get("day"):
            days.add(extra["day"])
    return sorted(days)
