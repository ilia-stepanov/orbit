"""Tests of the nightly Airflow DAG and the code it calls ('Airflow: the first DAG').

Run:  uv run pytest tests/test_airflow_nightly_dag.py

Nothing of Airflow is started and no database is needed: the DAG file is only read, the way
Airflow's dag-processor reads it, and the steps run against a fake Python that records what it
was asked to do.

What the tests check:
    1. The DAG file loads: Airflow's DagBag (the object that reads a folder of DAG files) finds
       one DAG, `nightly`, with no import error; `python pipelines/dags/nightly.py` ends with 0
       (the "loader test" of Airflow's best practices); reading the file imports no heavy
       library (pandas, pyarrow, duckdb), because the dag-processor reads it every 30 seconds.
    2. The DAG is the DAG of 'A scheduler from scratch': the same six tasks with the same
       arrows as scratch.systems.scheduler.NIGHTLY and as nightly_steps.NEEDS, no cycle, and
       Airflow's own order is valid by our scheduler's rules.
    3. Its settings: 02:00 on the shop's clock, no catchup, one run at a time, a `day`
       parameter, PythonOperator tasks.
    4. nightly_steps: the day of a run (same rule as nightly.sh, checked against GNU date), the
       command of each step (same words as nightly.sh), the new months of rides, and run_step()
       with a fake Python: exit code 3 becomes StepFailed(code=3), the report and the marker.
    5. airflow_setup: the database name refuses the shop's database; the URL keeps a password
       with @ and / intact. pipelines/airflow.sh: bash accepts its syntax, and sourcing it sets
       the settings.

Words used below:
    DagBag        Airflow's reader of DAG files: dags (what it found) and import_errors
    fixture       a function whose result pytest hands to the tests that name it
    monkeypatch   pytest's helper that changes something (an environment variable) for one
                  test and puts it back afterwards
    tmp_path      a fresh, empty folder for one test
"""

import os
import shutil
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import pytest

from orbit.pipelines import airflow_setup, nightly_steps
from scratch.systems.scheduler import NIGHTLY, is_valid_order

PROJECT = Path(__file__).resolve().parents[1]
DAGS = PROJECT / "pipelines" / "dags"


# --- 1. The DAG file loads ---------------------------------------------------------------------


@pytest.fixture(scope="module")
def dagbag():
    """Airflow's DagBag over pipelines/dags/ (AIRFLOW_HOME comes from tests/conftest.py)."""
    pytest.importorskip("airflow")
    from airflow.dag_processing.dagbag import DagBag

    return DagBag(dag_folder=str(DAGS))


@pytest.fixture(scope="module")
def dag(dagbag):
    """The nightly DAG as Airflow read it."""
    return dagbag.dags["nightly"]


def test_dag_folder_loads_without_errors(dagbag):
    assert dagbag.import_errors == {}
    # Other DAGs live in the same folder ('CI/CD for data' added `warehouse`): a subset check.
    assert {"nightly", "warehouse"} <= set(dagbag.dags)


def test_dag_file_runs_as_a_script():
    # Airflow's "loader test": running the file must raise nothing (no missing library).
    done = subprocess.run(
        [sys.executable, str(DAGS / "nightly.py")],
        check=False,
        capture_output=True,
        text=True,
        cwd=PROJECT,
    )
    assert done.returncode == 0, done.stderr


def test_dag_file_imports_no_heavy_library():
    # Top-level code runs at every parse: the file must not import the libraries of the steps.
    code = (
        "import runpy, sys; runpy.run_path(sys.argv[1]);"
        "print(sorted(m for m in ('pandas', 'pyarrow', 'duckdb', 'polars') if m in sys.modules))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(DAGS / "nightly.py")],
        check=False,
        capture_output=True,
        text=True,
        cwd=PROJECT,
    )
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip().splitlines()[-1] == "[]"


# --- 2. The same DAG as 'A scheduler from scratch' ---------------------------------------------


def test_tasks_and_arrows_are_the_nightly_dag(dag):
    assert set(dag.task_ids) == set(NIGHTLY)
    for task_id, needs in NIGHTLY.items():
        assert dag.get_task(task_id).upstream_task_ids == set(needs), task_id


def test_needs_of_the_product_equal_the_scratch_dag():
    assert {task: set(needs) for task, needs in nightly_steps.NEEDS.items()} == {
        task: set(needs) for task, needs in NIGHTLY.items()
    }


def test_no_cycle_and_airflow_order_is_valid(dag):
    dag.check_cycle()  # raises if the arrows make a loop
    order = [task.task_id for task in dag.topological_sort()]
    assert is_valid_order(NIGHTLY, order)
    assert {t.task_id for t in dag.roots} == {"pickup", "rides"}
    assert {t.task_id for t in dag.leaves} == {"report", "rides"}


# --- 3. The settings of the DAG ----------------------------------------------------------------


def test_dag_settings(dag):
    timetable = dag.timetable  # a cron line becomes a CronTriggerTimetable in Airflow 3
    assert type(timetable).__name__ == "CronTriggerTimetable"
    assert timetable.expression == "0 2 * * *"
    assert str(getattr(timetable.timezone, "name", timetable.timezone)) == "America/Sao_Paulo"
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    assert "day" in dag.params
    # Five PythonOperator tasks; `expect` became a sensor in 'Passing data and waiting for
    # events' (tests/test_airflow_events.py checks it).
    kinds = {task.task_id: type(task).__name__ for task in dag.tasks}
    assert kinds.pop("expect") == "PythonSensor"
    assert set(kinds.values()) == {"PythonOperator"}
    for task in dag.tasks:
        if task.task_id != "expect":
            assert task.op_kwargs == {"step": task.task_id}


# --- 4. nightly_steps --------------------------------------------------------------------------


def settings_for(tmp_path: Path, python=(sys.executable,), **changes) -> nightly_steps.Settings:
    """Settings that write into tmp_path."""
    return nightly_steps.Settings(data=tmp_path, python=tuple(python), **changes)


def test_settings_from_env_have_nightly_sh_defaults(tmp_path):
    settings = nightly_steps.Settings.from_env({"ORBIT_DATA": str(tmp_path)})
    assert settings.data == tmp_path
    assert settings.python == (sys.executable,)
    assert settings.tz == "America/Sao_Paulo"
    assert settings.source == "landing"
    assert settings.drops == tmp_path / "drops" / "orders"
    api = nightly_steps.Settings.from_env(
        {"ORBIT_ORDERS_SOURCE": "api", "ORBIT_PYTHON": "uv run python"}
    )
    assert api.drops.name == "orders_api"
    assert api.python == ("uv", "run", "python")


@pytest.mark.parametrize(
    ("moment", "day"),
    [
        ("2026-12-29T05:00:00+00:00", "2026-12-28"),  # 02:00 in Sao Paulo: the scheduled run
        ("2026-12-29T02:30:00+00:00", "2026-12-27"),  # 23:30 on the 28th in Sao Paulo
        ("2026-12-29T03:00:00+00:00", "2026-12-28"),  # midnight in Sao Paulo
        ("2018-08-04T12:00:00+00:00", "2018-08-03"),
    ],
)
def test_pick_day_is_yesterday_on_the_shops_clock(tmp_path, moment, day):
    settings = settings_for(tmp_path)
    assert nightly_steps.pick_day("", datetime.fromisoformat(moment), settings) == day


def test_pick_day_agrees_with_gnu_date(tmp_path):
    # nightly.sh: TZ=America/Sao_Paulo date -d "today -1 day" +%F, here for fixed moments.
    if subprocess.run(["date", "--version"], check=False, capture_output=True).returncode != 0:
        pytest.skip("GNU date is not available")
    settings = settings_for(tmp_path)
    for hour in range(0, 24 * 3, 5):
        moment = datetime(2026, 3, 1, tzinfo=UTC).timestamp() + hour * 3600
        today = subprocess.run(
            ["date", "-d", f"@{int(moment)}", "+%F"],
            env={**os.environ, "TZ": "America/Sao_Paulo"},
            check=False,
            capture_output=True,
            text=True,
        ).stdout.strip()
        expected = subprocess.run(
            ["date", "-d", f"{today} -1 day", "+%F"], check=False, capture_output=True, text=True
        ).stdout.strip()
        got = nightly_steps.pick_day(None, datetime.fromtimestamp(moment, UTC), settings)
        assert got == expected, moment


def test_pick_day_given_and_orbit_today(tmp_path):
    now = datetime(2026, 12, 29, 12, tzinfo=UTC)
    assert nightly_steps.pick_day("2018-08-03", now, settings_for(tmp_path)) == "2018-08-03"
    practice = settings_for(tmp_path, today="2018-08-04")
    assert nightly_steps.pick_day("", now, practice) == "2018-08-03"


@pytest.mark.parametrize("bad", ["2018-02-30", "2018-8-3", "yesterday", "2018-08-03x"])
def test_check_day_refuses_what_is_not_a_day(bad):
    with pytest.raises(ValueError):
        nightly_steps.check_day(bad)


def test_commands_are_the_words_of_nightly_sh(tmp_path):
    s = settings_for(tmp_path, python=("PY",))
    logs, drops = tmp_path / "logs", tmp_path / "drops" / "orders"
    assert nightly_steps.command("expect", "2018-08-03", s) == [
        *("PY", "-m", "orbit.pipelines.landing", "--log-file", str(logs / "landing.log")),
        *("expect", "2018-08-03", "--drops", str(drops)),
    ]
    assert nightly_steps.command("orders", "2018-08-03", s)[-5:] == [
        "run",
        str(drops / "orders_2018-08-03.csv"),
        "--lake",
        str(tmp_path / "lake"),
        "--parquet",
    ]
    assert nightly_steps.command("check", "2018-08-03", s)[3:] == [
        *("--log-file", str(logs / "orders_pipeline.log"), "check-output"),
        *("--lake", str(tmp_path / "lake")),
    ]
    api = settings_for(tmp_path, python=("PY",), source="api")
    fetch = nightly_steps.command("pickup", "2018-08-03", api)
    assert fetch[2] == "orbit.pipelines.orders_api" and "fetch" in fetch
    with pytest.raises(ValueError):
        nightly_steps.command("rides", "2018-08-03", s)


def test_every_module_in_the_commands_exists_in_nightly_sh(tmp_path):
    script = (PROJECT / "pipelines" / "nightly.sh").read_text()
    s = settings_for(tmp_path, python=("PY",))
    for step in ("pickup", "expect", "orders", "check"):
        words = nightly_steps.command(step, "2018-08-03", s)
        assert f"-m {words[2]}" in script
        assert words[5] in script  # the subcommand: pickup, expect, run, check-output


def test_new_ride_months(tmp_path):
    s = settings_for(tmp_path)
    taxi = tmp_path / "raw" / "taxi"
    taxi.mkdir(parents=True)
    old = taxi / "yellow_tripdata_2019-01.csv"
    new = taxi / "yellow_tripdata_2019-02.csv"
    old.write_text("x\n")
    new.write_text("x\n")
    done = tmp_path / "lake" / "rides" / "month=2019-01" / "rides.parquet"
    done.parent.mkdir(parents=True)
    done.write_text("parquet")
    os.utime(old, (1_000_000, 1_000_000))  # the CSV is older than its Parquet file
    assert nightly_steps.new_ride_months(s) == [new]
    os.utime(old, (4_000_000_000, 4_000_000_000))  # changed after the Parquet file was written
    assert nightly_steps.new_ride_months(s) == [old, new]


@pytest.fixture
def fake_python(tmp_path):
    """A stand-in for the project's Python: records its arguments, prints a fake report.

    It ends with the exit code in the file `exit_code` next to it (0 if there is none).
    """
    folder = tmp_path / "fake"
    folder.mkdir()
    script = folder / "python.py"
    script.write_text(
        "import sys, pathlib\n"
        "here = pathlib.Path(__file__).parent\n"
        "with open(here / 'calls.txt', 'a') as f:\n"
        "    f.write(' '.join(sys.argv[1:]) + '\\n')\n"
        "if 'orbit.pipelines.reports' in sys.argv:\n"
        "    print('day  orders\\n2018-08-03  314')\n"
        "code = here / 'exit_code'\n"
        "sys.exit(int(code.read_text()) if code.exists() else 0)\n"
    )
    return folder, (sys.executable, str(script))


def test_run_step_failure_keeps_the_exit_code(tmp_path, fake_python):
    folder, python = fake_python
    (folder / "exit_code").write_text("3")
    with pytest.raises(nightly_steps.StepFailed) as failed:
        nightly_steps.run_step("expect", "2018-08-03", settings_for(tmp_path, python))
    assert failed.value.code == 3
    assert "exit code 3" in str(failed.value)


def test_run_step_orders_then_report_writes_report_and_marker(tmp_path, fake_python):
    folder, python = fake_python
    s = settings_for(tmp_path, python)
    marker = s.marker("2018-08-03")
    marker.parent.mkdir(parents=True)
    marker.touch()  # an old marker of an earlier run
    nightly_steps.run_step("orders", "2018-08-03", s)
    assert not marker.exists()  # the day is not done until the report step
    nightly_steps.run_step("report", "2018-08-03", s)
    report = tmp_path / "reports" / "orders_2018-08-03.txt"
    assert "2018-08-03  314" in report.read_text()
    assert not report.with_name(report.name + ".tmp").exists()
    assert marker.exists()
    calls = (folder / "calls.txt").read_text().splitlines()
    assert calls[0].startswith("-m orbit.pipelines.orders_pipeline")
    assert calls[1].startswith("-m orbit.pipelines.reports sql")


def test_run_step_rides_with_no_new_month_runs_nothing(tmp_path, fake_python):
    folder, python = fake_python
    nightly_steps.run_step("rides", "2018-08-03", settings_for(tmp_path, python))
    assert not (folder / "calls.txt").exists()


def test_run_step_refuses_unknown_step_and_bad_day(tmp_path):
    with pytest.raises(ValueError):
        nightly_steps.run_step("dance", "2018-08-03", settings_for(tmp_path))
    with pytest.raises(ValueError):
        nightly_steps.run_step("expect", "2018-02-30", settings_for(tmp_path))


# --- 5. airflow_setup and pipelines/airflow.sh -------------------------------------------------


def test_database_name_refuses_the_shop():
    assert airflow_setup.database_name({}) == "airflow"
    assert airflow_setup.database_name({"AIRFLOW_DB": "airflow_test"}) == "airflow_test"
    for name in ("orbit", "postgres"):
        with pytest.raises(SystemExit):
            airflow_setup.database_name({"AIRFLOW_DB": name})


def test_metadata_db_url_escapes_the_password(monkeypatch):
    from sqlalchemy.engine import make_url

    monkeypatch.setenv("POSTGRES_USER", "orbit")
    monkeypatch.setenv("POSTGRES_PASSWORD", "p@ss/w:rd#1")
    monkeypatch.delenv("AIRFLOW_DB", raising=False)
    url = make_url(airflow_setup.metadata_db_url())
    assert url.drivername == "postgresql+psycopg"
    assert url.password == "p@ss/w:rd#1"
    assert url.database == "airflow"
    assert url.username == "orbit"


def test_airflow_sh_syntax():
    if shutil.which("bash") is None:
        pytest.skip("no bash")
    done = subprocess.run(["bash", "-n", str(PROJECT / "pipelines" / "airflow.sh")], check=False)
    assert done.returncode == 0


def test_sourcing_airflow_sh_sets_the_settings():
    # A preset database address: sourcing then needs neither uv nor the password.
    env = {
        k: v for k, v in os.environ.items() if not k.startswith("AIRFLOW") or k == "AIRFLOW_HOME"
    }
    env.pop("AIRFLOW_HOME", None)
    env["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] = "sqlite://"
    done = subprocess.run(
        ["bash", "-c", f"source {PROJECT / 'pipelines' / 'airflow.sh'} && env"],
        env=env,
        check=False,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    values = dict(line.split("=", 1) for line in done.stdout.splitlines() if "=" in line)
    assert values["AIRFLOW_HOME"] == str(PROJECT / "data" / "airflow")
    assert values["AIRFLOW__CORE__DAGS_FOLDER"] == str(DAGS)
    assert values["AIRFLOW__CORE__LOAD_EXAMPLES"] == "False"
    assert values["AIRFLOW__CORE__EXECUTOR"] == "LocalExecutor"
    assert values["AIRFLOW__API__HOST"] == "127.0.0.1"
    assert values["AIRFLOW__DATABASE__SQL_ALCHEMY_CONN"] == "sqlite://"
