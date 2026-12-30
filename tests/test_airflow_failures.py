"""Tests of retries, alerts and limits in the nightly DAG ('Retries, alerts and limits').

Run:  uv run pytest tests/test_airflow_failures.py

Nothing of Airflow is started and no database is needed. The DAG file is only read (Airflow's
DagBag), callbacks are called with a fake context (a few objects that look like Airflow's), and
alerts are posted to a small web server that the test starts on a free port of this computer.

What the tests check:
    1. Retry or give up: the verdict for each exit code of the nightly steps (a refused file and
       a failed data test give up at once; a missing file, a killed program, any other code
       retry), the exit codes agree with the modules (landing's 3, orders_pipeline's
       --refused-exit-code), and how urgent a failure is (page or ticket).
    2. Faults for practice: faults.toml makes the first tries fail, only on its days.
    3. Alerts: one JSON line per alert in the file; only the ones for a person are posted; a
       receiver that does not answer never breaks the pipeline; the text of an alert.
    4. The retry policy, the notifier and the deadline callback, with fake contexts.
    5. The DAG: retries, backoff, cap, time limit, retry policy and callbacks on every task;
       the pool for orders and check; the deadline; the settings from the environment;
       every check of expect picks up again (since 'Passing data and waiting for events',
       when expect became a sensor); rides with nothing to do is
       skipped; pipelines/airflow.sh init creates the pool.
    6. The trigger rules demo of the lab folder loads, with cleanup a teardown in one DAG.

Words used below:
    fake context   a dictionary with stand-ins for Airflow's task instance (ti) and run
                   (dag_run), enough for our callbacks
    monkeypatch    pytest's helper that changes something for one test and puts it back
    tmp_path       a fresh, empty folder for one test
"""

import asyncio
import json
import sys
import threading
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

from orbit.pipelines import failures, landing, nightly_steps, orders_pipeline

pytest.importorskip("airflow")

from airflow.sdk import RetryAction  # imported after the check that Airflow is installed

from orbit.pipelines import nightly_policy

PROJECT = Path(__file__).resolve().parents[1]
DAGS = PROJECT / "pipelines" / "dags"
LAB = PROJECT / "labs" / "169-retries-alerts-and-limits"


def settings_for(tmp_path, python=("python",)):
    """Settings whose data folder is a fresh temporary folder."""
    return nightly_steps.Settings(data=tmp_path / "data", python=tuple(python))


# --- 1. Retry or give up ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("step", "code", "action"),
    [
        ("orders", 4, failures.GIVE_UP),  # the file was refused by the data rules
        ("check", 1, failures.GIVE_UP),  # the data test found a problem in the lake
        ("expect", 3, failures.RETRY),  # the file has not come yet
        ("orders", 1, failures.RETRY),  # something else; may pass
        ("pickup", 1, failures.RETRY),  # the partner's API is busy or down
        ("report", -9, failures.RETRY),  # killed by signal 9
        ("rides", 1, failures.RETRY),
    ],
)
def test_decide(step, code, action):
    verdict = failures.decide(step, code)
    assert verdict.action == action
    assert verdict.reason
    assert verdict.runbook.startswith("#")


def test_exit_codes_agree_with_the_modules():
    assert failures.EXIT_MISSING == landing.EXIT_MISSING == 3
    assert nightly_steps.EXIT_REFUSED == 4
    assert failures.decide("rides", 1).runbook == "#rides-failed"


def test_urgency_follows_the_path_to_the_report():
    for step in ("pickup", "expect", "orders", "check", "report"):
        assert failures.urgency(step) == "page", step
    assert failures.urgency("rides") == "ticket"  # the report does not need rides
    assert failures.urgency(None) == "page"  # a late run
    assert failures.holds_back("orders") == {"orders", "check", "report"}


def test_orders_pipeline_refused_exit_code(tmp_path):
    bad = tmp_path / "orders_2018-08-01.csv"
    bad.write_text("wrong,header\n1,2\n")  # refused as a whole: the header is not the pipeline's
    args = ["--log-file", str(tmp_path / "log.txt"), "run", str(bad), "--lake", str(tmp_path)]
    assert orders_pipeline.main(args) == 1  # the default, as before
    assert orders_pipeline.main([*args, "--refused-exit-code", "4"]) == 4
    missing = [*args[:3], str(tmp_path / "orders_2018-08-02.csv"), *args[4:]]
    assert orders_pipeline.main([*missing, "--refused-exit-code", "4"]) == 1  # missing: not 4


# --- 2. Faults for practice -------------------------------------------------------------------


def test_faults_fail_the_first_tries_on_their_days(tmp_path, monkeypatch):
    s = settings_for(tmp_path)
    s.data.mkdir(parents=True)
    (s.data / failures.FAULTS_FILE).write_text(
        '[orders]\nfail_tries = 2\ncode = 1\ndays = ["2018-08-05"]\n\n[report]\nsleep = 40\n'
    )
    slept = []
    monkeypatch.setattr(failures.time, "sleep", slept.append)
    for try_number in (1, 2):
        with pytest.raises(nightly_steps.StepFailed) as failed:
            failures.apply_fault("orders", "2018-08-05", s, try_number)
        assert failed.value.code == 1
    failures.apply_fault("orders", "2018-08-05", s, 3)  # try 3 runs normally
    failures.apply_fault("orders", "2018-08-06", s, 1)  # another day: no fault
    failures.apply_fault("report", "2018-08-06", s, 1)
    assert slept == [40.0]
    failures.apply_fault("check", "2018-08-05", s, 1)  # no fault for this step


def test_faults_refuse_an_unknown_step(tmp_path):
    s = settings_for(tmp_path)
    s.data.mkdir(parents=True)
    (s.data / failures.FAULTS_FILE).write_text("[dance]\nfail_tries = 1\n")
    with pytest.raises(ValueError):
        failures.load_faults(s)


# --- 3. Alerts --------------------------------------------------------------------------------


@pytest.fixture
def receiver():
    """A web server on a free port that keeps every JSON body posted to it."""
    got = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            got.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)  # port 0: any free port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}/alerts", got
    server.shutdown()
    server.server_close()


def test_send_posts_only_what_is_for_a_person(tmp_path, receiver):
    url, got = receiver
    s = settings_for(tmp_path)
    retry = failures.send({"kind": "retry", "task": "orders", "try": 1, "notify": False}, s, url)
    gave_up = failures.send(
        {"kind": "gave_up", "task": "orders", "try": 4, "tries": 4, "notify": True}, s, url
    )
    assert retry["delivered"] is None and gave_up["delivered"] is True
    assert [a["kind"] for a in got] == ["gave_up"]
    lines = failures.read_alerts(failures.alerts_path(s))
    assert [a["kind"] for a in lines] == ["retry", "gave_up"]  # both are in the file


def test_a_dead_receiver_does_not_break_the_pipeline(tmp_path):
    s = settings_for(tmp_path)
    alert = failures.send({"kind": "gave_up", "notify": True}, s, "http://127.0.0.1:9/x", 1.0)
    assert alert["delivered"] is False  # port 9 answers nothing
    assert failures.read_alerts(failures.alerts_path(s))[0]["delivered"] is False


def test_health_pages_when_the_scheduler_is_unhealthy(tmp_path, receiver):
    url, got = receiver
    page = {
        "metadatabase": {"status": "healthy"},
        "scheduler": {"status": "unhealthy", "latest_scheduler_heartbeat": "2026-12-30T08:28:55"},
    }

    class Health(BaseHTTPRequestHandler):  # a stand-in api-server with one health page
        def do_GET(self):
            body = json.dumps(page).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Health)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        s = settings_for(tmp_path)
        api = f"http://127.0.0.1:{server.server_address[1]}"
        assert failures.health(api, s, url) == 1
        assert got[0]["reason"] == "scheduler (unhealthy)"
        page["scheduler"]["status"] = "healthy"
        assert failures.health(api, s, url) == 0 and len(got) == 1  # healthy: no new alert
        assert failures.health("http://127.0.0.1:9", s, url) == 1  # no answer at all
    finally:
        server.shutdown()
        server.server_close()


def test_alert_text():
    text = failures.alert_text(
        {
            "kind": "gave_up",
            "urgency": "page",
            "dag": "nightly",
            "task": "orders",
            "try": 1,
            "tries": 4,
            "day": "2018-01-01",
            "reason": "refused",
            "runbook": "#orders-refused-the-file",
        }
    )
    assert text == (
        "[PAGE] nightly: orders gave up after 1 of 4 tries, day 2018-01-01: refused. "
        "Runbook: docs/runbooks/nightly.md#orders-refused-the-file"
    )


# --- 4. The retry policy, the notifier and the deadline callback ------------------------------


def test_retry_policy():
    policy = nightly_policy.NightlyRetryPolicy()
    refused = policy.evaluate(nightly_steps.StepFailed("orders", 4), 1, 4)
    assert refused.action == RetryAction.FAIL and "refused" in refused.reason
    late = policy.evaluate(nightly_steps.StepFailed("expect", 3), 1, 6)
    assert late.action == RetryAction.RETRY and late.retry_delay is None  # the usual backoff
    assert policy.evaluate(ValueError("not a day"), 1, 4).action == RetryAction.FAIL
    assert policy.evaluate(TimeoutError("too slow"), 1, 4).action == RetryAction.DEFAULT


def fake_context(task_id="orders", try_number=4, max_tries=3, error=None):
    """A stand-in for Airflow's context: ti, dag_run, params, exception."""
    run = SimpleNamespace(
        run_type="manual",
        run_after=datetime(2026, 12, 30, 8, 0, tzinfo=UTC),
        data_interval_end=None,
        logical_date=None,
    )
    ti = SimpleNamespace(
        dag_id="nightly",
        run_id="manual__x",
        task_id=task_id,
        try_number=try_number,
        max_tries=max_tries,
    )
    return {"ti": ti, "dag_run": run, "params": {"day": "2018-01-01"}, "exception": error}


def test_notifier_sends_gave_up_and_only_writes_retry(tmp_path, monkeypatch, receiver):
    url, got = receiver
    monkeypatch.setenv("ORBIT_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("ORBIT_ALERT_URL", url)
    refused = nightly_steps.StepFailed("orders", 4)
    nightly_policy.OnCallNotifier("retry")(fake_context(try_number=1, error=refused))
    nightly_policy.OnCallNotifier("gave_up")(fake_context(error=refused))
    nightly_policy.OnCallNotifier("gave_up")(
        fake_context("rides", error=nightly_steps.StepFailed("rides", 1))
    )
    assert [(a["task"], a["urgency"]) for a in got] == [("orders", "page"), ("rides", "ticket")]
    first = got[0]
    assert first["day"] == "2018-01-01" and first["exit_code"] == 4 and first["tries"] == 4
    written = failures.read_alerts(tmp_path / "data" / "logs" / "alerts.jsonl")
    assert [a["kind"] for a in written] == ["retry", "gave_up", "gave_up"]
    assert written[0]["urgency"] == "info" and written[0]["notify"] is False


def test_a_try_stopped_by_its_time_limit_says_so():
    from airflow.sdk.exceptions import AirflowTaskTimeout

    error = AirflowTaskTimeout("Timeout, PID: 1")
    alert = nightly_policy.alert_from_context(fake_context("check", error=error), "gave_up")
    assert "time limit (execution_timeout)" in alert["reason"]
    assert alert["runbook"] == "#a-step-is-too-slow" and alert["urgency"] == "page"


def test_deadline_alert_does_not_page_twice_for_a_failed_run(tmp_path, monkeypatch):
    late = nightly_policy.deadline_alert(
        {"dag_run": {"dag_id": "nightly", "run_id": "r", "state": "running", "conf": {}}}, 30
    )
    assert late["notify"] is True and late["urgency"] == "page"
    failed = nightly_policy.deadline_alert({"dag_run": {"state": "failed"}}, 30)
    assert failed["notify"] is False
    monkeypatch.setenv("ORBIT_DATA", str(tmp_path / "data"))
    monkeypatch.delenv("ORBIT_ALERT_URL", raising=False)
    context = {"dag_run": {"dag_id": "nightly", "run_id": "r", "state": "running"}}
    asyncio.run(nightly_policy.deadline_missed(context=context, seconds=30))
    written = failures.read_alerts(tmp_path / "data" / "logs" / "alerts.jsonl")
    assert written[0]["kind"] == "deadline_missed" and "30 s" in written[0]["reason"]


# --- 5. The DAG -------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def dag():
    """The nightly DAG as Airflow's DagBag reads it."""
    from airflow.dag_processing.dagbag import DagBag

    return DagBag(dag_folder=str(DAGS)).dags["nightly"]


def test_every_task_retries_with_backoff_a_cap_and_a_time_limit(dag):
    for task in dag.tasks:
        assert task.retry_delay == timedelta(minutes=5), task.task_id
        assert task.retry_exponential_backoff == 2.0
        assert task.max_retry_delay == timedelta(hours=1)
        assert task.execution_timeout == timedelta(minutes=30)
        assert isinstance(task.retry_policy, nightly_policy.NightlyRetryPolicy)
        kinds = [c.kind for c in task.on_failure_callback] + [
            c.kind for c in task.on_retry_callback
        ]
        assert kinds == ["gave_up", "retry"]
    retries = {task.task_id: task.retries for task in dag.tasks}
    # expect no longer waits by failing: since 'Passing data and waiting for events' it is a
    # sensor with a timeout (tests/test_airflow_events.py), and its retries are the usual 3.
    assert retries == {"pickup": 3, "expect": 3, "orders": 3, "rides": 3, "check": 3, "report": 3}


def test_lake_tasks_share_a_pool_and_the_run_has_a_deadline(dag):
    pools = {task.task_id: task.pool for task in dag.tasks}
    assert pools["orders"] == pools["check"] == nightly_policy.LAKE_POOL == "orbit_lake"
    assert {pools[t] for t in ("pickup", "expect", "rides", "report")} == {"default_pool"}
    assert all(task.trigger_rule == "all_success" for task in dag.tasks)
    deadline = dag.deadline[0] if isinstance(dag.deadline, list) else dag.deadline
    assert deadline.interval == timedelta(hours=4)
    assert type(deadline.reference).__name__ == "DagRunQueuedAtDeadline"
    assert deadline.callback.path == "orbit.pipelines.nightly_policy.deadline_missed"


def test_settings_from_the_environment():
    s = nightly_policy.settings({"ORBIT_RETRY_DELAY": "4", "ORBIT_RETRIES": "1"})
    assert s["retry_delay"] == timedelta(seconds=4) and s["retries"] == 1
    assert s["wait_timeout"] == timedelta(hours=3) and s["deadline"] == timedelta(hours=4)
    defaults = nightly_policy.task_defaults({"ORBIT_TASK_TIMEOUT": "20"})
    assert defaults["execution_timeout"] == timedelta(seconds=20)


def load_dag_module():
    """pipelines/dags/nightly.py as a module, to call its run_step()."""
    import runpy

    return runpy.run_path(str(DAGS / "nightly.py"))


def test_every_check_of_expect_picks_up_again_and_empty_rides_is_skipped(tmp_path, monkeypatch):
    # 'Retries, alerts and limits' made the RETRY of expect pick up again first; 'Passing data
    # and waiting for events' turned expect into a sensor whose every check does the same.
    from airflow.sdk.exceptions import AirflowSkipException

    monkeypatch.setenv("ORBIT_DATA", str(tmp_path / "data"))
    module = load_dag_module()
    calls = []
    monkeypatch.setattr(nightly_steps, "run_step", lambda step, day, s: calls.append(step) or 0)
    run = fake_context()["dag_run"]
    params = {"day": "2018-08-05"}
    module["wait_for_file"](params, run, SimpleNamespace(try_number=1))
    assert calls == ["pickup", "expect"]
    with pytest.raises(AirflowSkipException):
        module["run_step"]("rides", params, run, SimpleNamespace(try_number=1))


def test_run_step_asks_orders_for_its_refused_exit_code(tmp_path):
    folder = tmp_path / "fake"
    folder.mkdir()
    script = folder / "python.py"
    script.write_text(
        "import sys, pathlib\n"
        "(pathlib.Path(__file__).parent / 'calls.txt').write_text(' '.join(sys.argv[1:]))\n"
    )
    s = settings_for(tmp_path, (sys.executable, str(script)))
    nightly_steps.run_step("orders", "2018-08-03", s)
    assert (folder / "calls.txt").read_text().endswith("--parquet --refused-exit-code 4")
    nightly_steps.run_step("pickup", "2018-08-03", s)  # under the pickup lock
    assert (s.logs / "pickup.lock").exists()


def test_airflow_sh_init_and_start_create_the_pool():
    text = (PROJECT / "pipelines" / "airflow.sh").read_text()
    init = text.split("    init)")[1].split(";;")[0]
    start = text.split("    start)")[1].split(";;")[0]
    assert 'airflow pools set orbit_lake "${ORBIT_LAKE_SLOTS:-4}"' in init
    # start: only when the pool is missing, so that a size set by hand stays
    assert "airflow pools get orbit_lake" in start and "pools set orbit_lake" in start


# --- 6. The trigger rules demo ----------------------------------------------------------------


def test_trigger_rules_demo_loads():
    from airflow.dag_processing.dagbag import DagBag

    bag = DagBag(dag_folder=str(LAB / "trigger_rules_demo.py"))
    assert not bag.import_errors
    plain, teardown = bag.dags["trigger_rules_plain"], bag.dags["trigger_rules_teardown"]
    assert plain.get_task("cleanup").trigger_rule == "all_done"
    assert not plain.get_task("cleanup").is_teardown
    assert teardown.get_task("cleanup").is_teardown
    assert plain.get_task("alert").trigger_rule == "one_failed"
