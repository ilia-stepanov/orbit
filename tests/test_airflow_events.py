"""Tests of passing data and waiting for events in the nightly DAG ('Passing data and waiting for events').

Run:  uv run pytest tests/test_airflow_events.py

Nothing of Airflow is started and no database is needed: DAG files are only read (DagBag), and
the functions the tasks call run with fakes (a fake run, a fake task instance, a fake
nightly_steps.run_step).

What the tests check:
    1. The asset LAKE_ORDERS (orbit.pipelines.assets): its name and URI, the facts of an event
       (event_extra) and the days of a list of events (days_of).
    2. The nightly DAG: `report` has LAKE_ORDERS as its outlet; `expect` is a PythonSensor in
       mode "reschedule" that checks every 5 minutes and gives up after 3 hours, before the
       run's 4-hour deadline, and does not skip quietly (soft_fail off); the settings come from
       the environment.
    3. wait_for_file(), one check of `expect`: picks up, then checks; exit code 3 = not yet
       (False); another failure is raised; a found file ends the sensor with an XCom of the
       day and the file.
    4. run_step() returns the XComs: orders the day's folder and counts, rides the months,
       report the facts of the asset event, written into outlet_events too, with the counts
       pulled from orders.
    5. nightly_steps.loaded_counts() and read_report(); the alert of a sensor that timed out
       points at the runbook's section for a missing file.
    6. pipelines/airflow.sh: ORBIT_LAB_DAGS adds a second bundle of DAG files, and only then.
    7. The lab's DAG files load: four ways to wait, the consumers of LAKE_ORDERS (one run per
       event, and batched), the event-driven DAG with its watcher, the XCom sizes DAG.

Words used below:
    DagBag          Airflow's reader of DAG files: dags (what it found) and import_errors
    fake            a small stand-in object with only the fields the code reads
    monkeypatch     pytest's helper that replaces something for one test
    XCom            a small value a task hands on; a task's return value becomes one
"""

import json
import os
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from orbit.pipelines import assets, nightly_policy, nightly_steps

PROJECT = Path(__file__).resolve().parents[1]
DAGS = PROJECT / "pipelines" / "dags"
LAB = PROJECT / "labs" / "170-passing-data-and-waiting-for-events"


# --- 1. The asset -----------------------------------------------------------------------------


def test_lake_orders_asset():
    assert assets.LAKE_ORDERS.name == "orbit_lake_orders"
    assert assets.LAKE_ORDERS.uri == "x-orbit://lake/orders"  # x- : not rewritten by Airflow
    assert assets.LAKE_ORDERS.group == "orbit_lake"


def test_event_extra_has_the_keys_and_tolerates_missing_parts():
    extra = assets.event_extra(
        "2018-08-03",
        "/data/lake/orders/day=2018-08-03",
        {"orders": 314, "items": 347, "revenue": 49517.58},
        {"rows": 347, "rejected": 2},
    )
    assert tuple(extra) == assets.EVENT_KEYS
    assert extra["orders"] == 314 and extra["rejected"] == 2
    empty = assets.event_extra("2018-08-03", "/p", None, None)
    assert empty["orders"] is None and empty["rows"] is None
    json.dumps(extra)  # plain values only: Airflow stores the extra as JSON


def test_days_of_events_sorted_once_each():
    events = [
        SimpleNamespace(extra={"day": "2018-08-05"}),
        {"extra": {"day": "2018-08-03"}},
        SimpleNamespace(extra={"day": "2018-08-05"}),
        SimpleNamespace(extra={}),  # an event without a day is left out
    ]
    assert assets.days_of(events) == ["2018-08-03", "2018-08-05"]
    assert assets.days_of([]) == []


# --- 2. The nightly DAG -----------------------------------------------------------------------


@pytest.fixture(scope="module")
def dag():
    """The nightly DAG as Airflow's DagBag reads it."""
    from airflow.dag_processing.dagbag import DagBag

    bag = DagBag(dag_folder=str(DAGS / "nightly.py"))
    assert not bag.import_errors
    return bag.dags["nightly"]


def test_report_updates_the_asset_and_only_report(dag):
    outlets = {task.task_id: list(task.outlets) for task in dag.tasks}
    assert outlets.pop("report") == [assets.LAKE_ORDERS]
    assert all(not o for o in outlets.values())


def test_expect_is_a_rescheduling_sensor_that_gives_up_before_the_deadline(dag):
    expect = dag.get_task("expect")
    assert type(expect).__name__ == "PythonSensor"
    assert expect.mode == "reschedule"  # the worker is given back between two checks
    assert expect.poke_interval == 300
    assert expect.timeout == 3 * 3600
    assert expect.soft_fail is False  # a missing day must fail and page, never skip quietly
    deadline = dag.deadline[0] if isinstance(dag.deadline, list) else dag.deadline
    assert timedelta(seconds=expect.timeout) < deadline.interval  # one page: the file's
    assert expect.upstream_task_ids == {"pickup"}
    assert dag.get_task("orders").upstream_task_ids == {"expect"}


def test_wait_settings_from_the_environment():
    s = nightly_policy.settings({"ORBIT_WAIT_POKE": "5", "ORBIT_WAIT_TIMEOUT": "60"})
    assert s["wait_poke"] == timedelta(seconds=5) and s["wait_timeout"] == timedelta(seconds=60)
    assert "expect_retries" not in nightly_policy.settings({})


# --- 3. One check of expect -------------------------------------------------------------------


def load_dag_module():
    """pipelines/dags/nightly.py as a module, to call its functions."""
    import runpy

    return runpy.run_path(str(DAGS / "nightly.py"))


def fake_run():
    """A run started by hand without a logical date (the day comes from the parameter)."""
    return SimpleNamespace(
        run_type="manual",
        run_after=datetime(2026, 12, 30, 8, 0, tzinfo=UTC),
        data_interval_end=None,
        logical_date=None,
    )


PARAMS = {"day": "2018-08-03"}


def test_wait_for_file_not_yet_then_found(tmp_path, monkeypatch):
    from airflow.sdk import PokeReturnValue

    monkeypatch.setenv("ORBIT_DATA", str(tmp_path))
    module = load_dag_module()
    calls = []
    arrived = {"yes": False}

    def fake_run_step(step, day, settings):
        calls.append(step)
        if step == "expect" and not arrived["yes"]:
            raise nightly_steps.StepFailed("expect", 3)

    monkeypatch.setattr(nightly_steps, "run_step", fake_run_step)
    ti = SimpleNamespace(try_number=1)
    assert module["wait_for_file"](PARAMS, fake_run(), ti) is False
    assert calls == ["pickup", "expect"]  # every check picks up again first
    arrived["yes"] = True
    done = module["wait_for_file"](PARAMS, fake_run(), ti)
    assert isinstance(done, PokeReturnValue) and done.is_done
    assert done.xcom_value == {
        "day": "2018-08-03",
        "file": str(tmp_path / "drops" / "orders" / "orders_2018-08-03.csv"),
    }


def test_wait_for_file_raises_other_failures(tmp_path, monkeypatch):
    monkeypatch.setenv("ORBIT_DATA", str(tmp_path))
    module = load_dag_module()

    def broken(step, day, settings):
        if step == "pickup":
            raise nightly_steps.StepFailed("pickup", 1)

    monkeypatch.setattr(nightly_steps, "run_step", broken)
    with pytest.raises(nightly_steps.StepFailed):
        module["wait_for_file"](PARAMS, fake_run(), SimpleNamespace(try_number=1))


# --- 4. The XComs of run_step -----------------------------------------------------------------


class FakeOutletEvents(dict):
    """A stand-in for Airflow's outlet_events: outlet_events[asset].extra = {...}."""

    def __missing__(self, key):
        self[key] = SimpleNamespace(extra={})
        return self[key]


def test_run_step_returns_small_values_and_fills_the_event(tmp_path, monkeypatch):
    monkeypatch.setenv("ORBIT_DATA", str(tmp_path))
    module = load_dag_module()
    monkeypatch.setattr(
        nightly_steps, "run_step", lambda step, day, s: 2 if step == "rides" else None
    )
    pulled = []

    def xcom_pull(task_ids):
        pulled.append(task_ids)
        return {"day": "2018-08-03", "rows": 347, "rejected": 2}

    ti = SimpleNamespace(try_number=1, xcom_pull=xcom_pull)
    orders = module["run_step"]("orders", PARAMS, fake_run(), ti)
    assert orders["partition"].endswith("lake/orders/day=2018-08-03") and orders["rows"] == 0
    assert module["run_step"]("rides", PARAMS, fake_run(), ti) == 2
    assert module["run_step"]("check", PARAMS, fake_run(), ti) is None
    # The report of the day, as the report step writes it.
    report = tmp_path / "reports" / "orders_2018-08-03.txt"
    report.parent.mkdir(parents=True)
    report.write_text(
        "day         orders  items    revenue\n"
        "----------  ------  -----  ---------\n"
        "2018-08-03     314    347  49,517.58\n"
    )
    events = FakeOutletEvents()
    extra = module["run_step"]("report", PARAMS, fake_run(), ti, outlet_events=events)
    assert pulled == ["orders"]
    assert events[assets.LAKE_ORDERS].extra == extra
    assert extra["orders"] == 314 and extra["revenue"] == 49517.58 and extra["rows"] == 347


# --- 5. nightly_steps helpers and the alert of a timeout --------------------------------------


def test_loaded_counts_counts_rows_not_lines(tmp_path):
    s = nightly_steps.Settings(data=tmp_path, python=(sys.executable,))
    day = tmp_path / "lake" / "orders" / "day=2018-08-03"
    day.mkdir(parents=True)
    # Three rows, one with a line break inside quotes: three rows, four lines after the header.
    (day / "orders.csv").write_text('order_id,note\n1,a\n2,"two\nlines"\n3,c\n')
    counts = nightly_steps.loaded_counts("2018-08-03", s)
    assert counts == {"day": "2018-08-03", "partition": str(day), "rows": 3, "rejected": 0}


def test_read_report_missing_and_empty(tmp_path):
    s = nightly_steps.Settings(data=tmp_path, python=(sys.executable,))
    assert nightly_steps.read_report("2018-08-03", s) is None
    path = nightly_steps.report_path("2018-08-03", s)
    path.parent.mkdir(parents=True)
    path.write_text("day  orders  items  revenue\n---  ---  ---  ---\n(0 rows)\n")
    assert nightly_steps.read_report("2018-08-03", s) is None


def test_alert_of_a_sensor_timeout_says_the_file_has_not_come():
    from airflow.sdk.exceptions import AirflowSensorTimeout

    run = fake_run()
    ti = SimpleNamespace(dag_id="nightly", run_id="r", task_id="expect", try_number=1, max_tries=3)
    context = {"ti": ti, "dag_run": run, "params": PARAMS, "exception": AirflowSensorTimeout("x")}
    alert = nightly_policy.alert_from_context(context, "gave_up")
    assert alert["runbook"] == "#expect-the-file-has-not-come"
    assert "has not come" in alert["reason"] and alert["urgency"] == "page"


# --- 6. pipelines/airflow.sh and the lab's bundle ---------------------------------------------


def source_airflow_sh(extra_env: dict) -> dict:
    """The environment after `source pipelines/airflow.sh`, with a preset database address."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AIRFLOW", "ORBIT_LAB"))}
    env.update({"AIRFLOW__DATABASE__SQL_ALCHEMY_CONN": "sqlite://", **extra_env})
    done = subprocess.run(
        ["bash", "-c", f"source {PROJECT / 'pipelines' / 'airflow.sh'} && env"],
        env=env,
        check=True,
        capture_output=True,
        text=True,
    )
    return dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)


def test_lab_dags_add_a_second_bundle_only_when_asked():
    assert "AIRFLOW__DAG_PROCESSOR__DAG_BUNDLE_CONFIG_LIST" not in source_airflow_sh({})
    values = source_airflow_sh({"ORBIT_LAB_DAGS": str(LAB / "dags")})
    bundles = json.loads(values["AIRFLOW__DAG_PROCESSOR__DAG_BUNDLE_CONFIG_LIST"])
    assert [b["name"] for b in bundles] == ["dags-folder", "lab"]
    assert bundles[0]["kwargs"] == {}  # the first one is pipelines/dags (DAGS_FOLDER)
    assert bundles[1]["kwargs"] == {"path": str(LAB / "dags")}


# --- 7. The lab's DAG files -------------------------------------------------------------------


@pytest.fixture(scope="module")
def lab_bag():
    from airflow.dag_processing.dagbag import DagBag

    return DagBag(dag_folder=str(LAB / "dags"))


def test_lab_dags_load(lab_bag):
    assert lab_bag.import_errors == {}
    assert set(lab_bag.dags) == {
        "wait_poke",
        "wait_reschedule",
        "wait_deferrable",
        "wait_retries",
        "orders_ready",
        "orders_ready_batched",
        "partner_signal",
        "xcom_sizes",
    }


def test_four_ways_to_wait(lab_bag):
    wait = {d: lab_bag.dags[d].get_task("wait") for d in lab_bag.dags if d.startswith("wait_")}
    assert wait["wait_poke"].mode == "poke"
    assert wait["wait_reschedule"].mode == "reschedule"
    assert wait["wait_deferrable"].deferrable is True
    assert wait["wait_retries"].retries == 11
    assert {task.pool for task in wait.values()} == {"lab_wait"}


def test_consumers_of_the_asset(lab_bag):
    one_each = lab_bag.dags["orders_ready"].timetable
    batched = lab_bag.dags["orders_ready_batched"].timetable
    assert one_each.batch_asset_events is False  # Airflow 3.4's default: a run per event
    assert batched.batch_asset_events is True
    summarize = lab_bag.dags["orders_ready"].get_task("summarize")
    assert "MappedOperator" in type(summarize).__name__  # copied at run time, one per day
    watched = lab_bag.dags["partner_signal"].timetable.asset_condition
    assert [w.name for w in watched.objects[0].watchers] == ["partner_ready_flag"]
