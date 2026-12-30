"""Tests of the release DAG pipelines/dags/warehouse.py ('CI/CD for data').

Run:  uv run pytest tests/test_airflow_warehouse_dag.py

Nothing of Airflow is started and no database is needed: the DAG file is only read, as
Airflow's dag-processor reads it.

What the tests check:
    1. The file loads: Airflow's DagBag finds the DAG `warehouse` with no import error in this
       file, and `python pipelines/dags/warehouse.py` ends with 0 (Airflow's "loader test").
    2. Its shape: two BashOperator tasks, dbt_build then publish_state, the state kept only
       after a build that succeeded (trigger rule all_success).
    3. Its commands: the release module's build and publish-state, run in the project folder
       with the Python of the project.
    4. Its schedule: started by the nightly DAG's asset LAKE_ORDERS, with the events that pile
       up taken together ('Passing data and waiting for events'; until then: 04:00 every day);
       no catchup; one run at a time; a person is told when a task gives up.

Words used below:
    DagBag        Airflow's reader of DAG files: dags (what it found) and import_errors
    fixture       a function whose result pytest hands to the tests that name it
"""

import subprocess
import sys
from pathlib import Path

import pytest

PROJECT = Path(__file__).resolve().parents[1]
DAGS = PROJECT / "pipelines" / "dags"
FILE = DAGS / "warehouse.py"


@pytest.fixture(scope="module")
def dagbag():
    """Airflow's DagBag over pipelines/dags/ (AIRFLOW_HOME comes from tests/conftest.py)."""
    pytest.importorskip("airflow")
    from airflow.dag_processing.dagbag import DagBag

    return DagBag(dag_folder=str(DAGS))


@pytest.fixture(scope="module")
def dag(dagbag):
    """The warehouse DAG as Airflow read it."""
    return dagbag.dags["warehouse"]


# --- 1. The file loads -------------------------------------------------------------------------


def test_the_dag_file_loads_without_errors(dagbag):
    assert str(FILE) not in dagbag.import_errors
    assert "warehouse" in dagbag.dags
    assert dagbag.dags["warehouse"].fileloc == str(FILE)


def test_the_dag_file_runs_as_a_script():
    done = subprocess.run(
        [sys.executable, str(FILE)], check=False, capture_output=True, text=True, cwd=PROJECT
    )
    assert done.returncode == 0, done.stderr


def test_reading_the_file_imports_no_dbt_and_no_heavy_library():
    # The dag-processor reads the file again and again: dbt is started by the task, not here.
    code = (
        "import runpy, sys; runpy.run_path(sys.argv[1]); "
        "print(','.join(m for m in ('dbt', 'pandas', 'duckdb', 'pyarrow') if m in sys.modules))"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(FILE)], check=True, capture_output=True, text=True
    )
    assert done.stdout.strip().splitlines()[-1:] in ([], [""])


# --- 2. and 3. Its tasks and commands ------------------------------------------------------------


def test_two_tasks_build_then_keep_the_state(dag):
    assert set(dag.task_ids) == {"dbt_build", "publish_state"}
    build, publish = dag.get_task("dbt_build"), dag.get_task("publish_state")
    assert build.downstream_task_ids == {"publish_state"}
    assert publish.upstream_task_ids == {"dbt_build"}
    # all_success: the state is kept only when the build succeeded
    assert getattr(publish.trigger_rule, "value", publish.trigger_rule) == "all_success"


def test_the_tasks_run_the_release_module_in_the_project_folder(dag):
    for task_id, command in (("dbt_build", "build"), ("publish_state", "publish-state")):
        task = dag.get_task(task_id)
        assert type(task).__name__ == "BashOperator"
        assert task.bash_command.endswith(f"-m orbit.pipelines.release {command}")
        assert task.bash_command.startswith(sys.executable)
        assert Path(task.cwd) == PROJECT
        assert not task.bash_command.strip().endswith(".sh")  # no template file lookup


def test_the_release_build_is_the_prod_target_without_unit_tests():
    from orbit.pipelines import release

    command = release.prod_build_command(Path("/x/releases/abc"))
    assert command[1:6] == ["build", "--target", "prod", "--exclude-resource-type", "unit_test"]
    assert command[command.index("--project-dir") + 1] == "/x/releases/abc"
    assert command[command.index("--target-path") + 1] == "/x/releases/abc/target"


# --- 4. Its schedule ---------------------------------------------------------------------------


def test_it_starts_when_the_nightly_load_has_finished_the_day(dag, dagbag):
    from orbit.pipelines.assets import LAKE_ORDERS

    timetable = dag.timetable
    assert type(timetable).__name__ == "AssetTriggeredTimetable"
    assert timetable.batch_asset_events is True  # one build for the events that piled up
    assert timetable.asset_condition == LAKE_ORDERS  # the asset of orbit.pipelines.assets
    nightly = dagbag.dags.get("nightly")
    if nightly is not None:  # the producer: the nightly DAG's report task writes the asset
        assert list(nightly.get_task("report").outlets) == [LAKE_ORDERS]


def test_no_catchup_one_run_at_a_time_and_an_alert(dag):
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    build = dag.get_task("dbt_build")
    assert build.retries == 1
    callbacks = build.on_failure_callback
    callbacks = callbacks if isinstance(callbacks, list) else [callbacks]
    assert any(type(c).__name__ == "OnCallNotifier" for c in callbacks)
