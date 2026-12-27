"""Tests for the record of every training run: tracking.py and sweep.py of the delivery model.

From 'Track every experiment'. No server, no database and no MLflow: the orders are made up,
and a FakeTracker with the same methods as the module `mlflow` stores every call in lists,
so a test can check exactly what WOULD have been sent. The one real network call
(check_server) goes to a port where nothing listens, to check the error message.
"""

import csv
import shutil
import subprocess
from contextlib import contextmanager
from dataclasses import fields
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery import sweep
from orbit.models.delivery import train as train_module
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.split import CUT_DATE
from orbit.models.delivery.tracking import (
    GitState,
    RunRecord,
    append_csv,
    check_server,
    data_fingerprint,
    git_state,
    import_mlflow,
    log_record,
    run_link,
    run_record,
    settings_from_params,
    settings_params,
    text_chart,
)
from orbit.models.delivery.train import end_to_end

CLEAN = GitState("a" * 40, dirty=False, changed_files=0, src_fingerprint="b" * 12)


def made_up_orders(start="2018-01-01", days=212, per_day=3, seed=0):
    """Orders from 1 January to 31 July 2018 (three a day): far ones tend to be late."""
    rng = np.random.default_rng(seed)
    n = days * per_day
    distance = rng.uniform(10, 3000, n)
    return pd.DataFrame(
        {
            "order_id": [f"o{i}" for i in range(n)],
            "order_purchase_timestamp": pd.date_range(start, periods=n, freq=f"{24 // per_day}h"),
            "distance_km": distance,
            "weight_kg": rng.uniform(0.1, 10, n),
            "promised_days": rng.integers(5, 30, n).astype(float),
            LABEL: (distance + rng.normal(0, 600, n) > 2000).astype(int),
        }
    )


class FakeTracker:
    """Stands in for the module `mlflow`: remembers every call instead of sending it."""

    def __init__(self):
        self.experiments, self.runs = [], []

    def set_experiment(self, experiment_name):
        self.experiments.append(experiment_name)

    @contextmanager
    def start_run(self, run_name):
        run = {"name": run_name, "params": {}, "metrics": {}, "tags": {}, "files": []}
        self.runs.append(run)
        yield SimpleNamespace(info=SimpleNamespace(run_id=f"run{len(self.runs):02d}"))
        run["ended"] = True  # the block ended: the run is closed

    def log_params(self, params):
        self.runs[-1]["params"] |= params

    def log_metrics(self, metrics):
        self.runs[-1]["metrics"] |= metrics

    def set_tags(self, tags):
        self.runs[-1]["tags"] |= tags

    def log_text(self, text, artifact_file):
        self.runs[-1]["files"].append((artifact_file, text))

    def log_artifact(self, local_path):
        assert Path(local_path).exists()  # MLflow would fail on a missing file too
        self.runs[-1]["files"].append((Path(local_path).name, None))


@pytest.fixture
def result(tmp_path):
    """One whole run (end_to_end) on the made-up orders, model file in a temporary folder."""
    return end_to_end(Settings(model_file=tmp_path / "m.joblib"), made_up_orders())


# --- git_state ------------------------------------------------------------------------------


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_git_state_sees_a_clean_and_a_dirty_tree(tmp_path):
    def git(*words):
        subprocess.run(["git", *words], cwd=tmp_path, check=True, capture_output=True)

    code = tmp_path / "src" / "orbit"
    code.mkdir(parents=True)
    git("init", "-q")
    (code / "a.py").write_text("x = 1\n")
    git("add", "src")
    git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "first")
    clean = git_state(tmp_path)
    assert len(clean.commit) == 40 and not clean.dirty and clean.changed_files == 0
    (tmp_path / "notes.md").write_text("a page\n")  # outside src/: does not count
    assert not git_state(tmp_path).dirty
    (code / "a.py").write_text("x = 2\n")  # a change that is not committed
    (code / "b.py").write_text("y = 1\n")  # and a new file
    dirty = git_state(tmp_path)
    assert dirty.commit == clean.commit and dirty.dirty and dirty.changed_files == 2
    assert dirty.src_fingerprint != clean.src_fingerprint  # the code itself changed


def test_git_state_outside_a_repository_says_unknown(tmp_path):
    state = git_state(tmp_path)
    assert state.commit == "unknown" and state.dirty


# --- data_fingerprint -----------------------------------------------------------------------


def test_fingerprint_is_stable_and_changes_with_any_value():
    orders = made_up_orders()
    features = ("distance_km", "weight_kg", "promised_days")
    first = data_fingerprint(orders, features)
    assert first == data_fingerprint(orders.copy(), features)
    assert len(first) == 16 and int(first, 16) >= 0  # 16 hexadecimal characters
    changed = orders.copy()
    changed.loc[5, "weight_kg"] += 0.001
    assert data_fingerprint(changed, features) != first
    relabeled = orders.copy()
    relabeled.loc[7, LABEL] = 1 - relabeled.loc[7, LABEL]
    assert data_fingerprint(relabeled, features) != first
    assert data_fingerprint(orders.iloc[::-1], features) != first  # row order counts
    assert data_fingerprint(orders, features[:2]) != first  # so do the columns


def test_fingerprint_ignores_columns_the_run_did_not_use():
    orders = made_up_orders()
    other = orders.assign(order_status="delivered")
    features = ("distance_km",)
    assert data_fingerprint(orders, features) == data_fingerprint(other, features)


# --- text_chart -----------------------------------------------------------------------------


def test_text_chart_puts_the_riskiest_group_first():
    labels = np.array([1, 1, 0, 0, 0, 0, 1, 0, 0, 0])
    probabilities = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05])
    lines = text_chart(labels, probabilities, groups=5, width=10).splitlines()
    assert len(lines) == 6  # a title and five groups
    assert "mean p 0.850" in lines[1] and "late     2 (100.0%)" in lines[1]
    assert lines[1].endswith("#" * 10)  # the longest bar is full width
    assert "late     0" in lines[2] and lines[4].endswith("#" * 5)


# --- params and the way back ----------------------------------------------------------------


def test_settings_params_hold_every_field_as_text():
    params = settings_params(Settings())
    assert set(params) == {f.name for f in fields(Settings)}
    assert params["features"] == "distance_km,weight_kg,promised_days"
    assert params["cut_date"] == "2018-06-01"
    assert params["alpha"] == "1.0"
    assert params["model_file"] == "models/delivery/first_model.joblib"
    assert all(isinstance(v, str) for v in params.values())


@pytest.mark.parametrize(
    "settings",
    [
        Settings(),
        Settings(
            features=("distance_km", "promised_days"),
            alpha=100.0,
            cut_date=pd.Timestamp("2018-03-01"),
            threshold=0.2,
            call_share=0.06,
            calibration_bins=5,
            model_file=Path("/tmp/elsewhere/m.joblib"),
        ),
    ],
)
def test_settings_come_back_from_their_params(settings):
    assert settings_from_params(settings_params(settings)) == settings


def test_missing_params_keep_their_defaults():
    rebuilt = settings_from_params({"alpha": "10.0"})
    assert rebuilt.alpha == 10.0 and rebuilt.cut_date == Settings().cut_date


# --- run_record -----------------------------------------------------------------------------


def test_run_record_holds_settings_scores_code_and_data(result):
    record = run_record(result, name="test run", period="exam", git=CLEAN)
    e = result.evaluation
    assert record.name == "test run"
    assert record.params == settings_params(result.trained.settings)
    for name in ("auc", "caught_in_top", "calibration_error", "brier", "orders", "late"):
        assert record.metrics[name] == pytest.approx(float(getattr(e, name)))
    assert record.metrics["saving"] == pytest.approx(e.saving)
    assert record.metrics["model_bytes"] == result.model_bytes
    assert all(isinstance(v, float) for v in record.metrics.values())
    assert record.tags["period"] == "exam"
    assert record.tags["git.commit"] == "a" * 40 and record.tags["git.dirty"] == "false"
    assert record.tags["git.src_fingerprint"] == "b" * 12
    assert record.tags["data.train_rows"] == str(len(result.trained.train))
    assert record.tags["data.test_first_day"] >= "2018-06-01"
    assert len(record.tags["data.fingerprint"]) == 16
    assert set(record.texts) == {"report.txt", "chart.txt"}
    assert "ROC-AUC on the exam" in record.texts["report.txt"]  # the report with --metrics


def test_extra_tags_are_added(result):
    record = run_record(result, git=CLEAN, extra_tags={"sweep": "s1"})
    assert record.tags["sweep"] == "s1"


# --- log_record and the CSV -----------------------------------------------------------------


def test_log_record_sends_everything_into_one_closed_run(result):
    record = run_record(result, name="r", git=CLEAN)
    tracker = FakeTracker()
    run_id = log_record(record, result.trained.settings.model_file, tracker)
    assert run_id == "run01" and tracker.experiments == ["late-delivery"]
    (run,) = tracker.runs
    assert run["name"] == "r" and run["ended"]
    assert run["params"] == record.params and run["metrics"] == record.metrics
    assert run["tags"] == record.tags
    assert [name for name, _ in run["files"]] == ["report.txt", "chart.txt", "m.joblib"]


def test_log_record_without_a_model_file(result):
    tracker = FakeTracker()
    log_record(RunRecord("r", {"a": "1"}, {"m": 1.0}, {}), None, tracker, experiment="other")
    assert tracker.experiments == ["other"] and tracker.runs[0]["files"] == []


def test_append_csv_writes_a_header_once_and_one_row_per_run(tmp_path):
    path = tmp_path / "runs" / "runs.csv"
    for alpha in ("1.0", "10.0"):
        append_csv(RunRecord("r", {"alpha": alpha}, {"auc": 0.7342815}, {"period": "exam"}), path)
    with path.open() as handle:
        rows = list(csv.DictReader(handle))
    assert [r["params.alpha"] for r in rows] == ["1.0", "10.0"]
    assert rows[0]["metrics.auc"] == "0.734282" and rows[0]["tags.period"] == "exam"


def test_run_link_is_the_ui_address():
    link = run_link("abc", "2", "http://127.0.0.1:5050/")
    assert link == "http://127.0.0.1:5050/#/experiments/2/runs/abc"


# --- the server checks ----------------------------------------------------------------------


def test_import_mlflow_refuses_without_a_server_address(monkeypatch):
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
    with pytest.raises(SystemExit, match="MLFLOW_TRACKING_URI is not set"):
        import_mlflow()


def test_check_server_says_clearly_when_nothing_answers():
    with pytest.raises(SystemExit, match="no MLflow tracking server answers"):
        check_server("http://127.0.0.1:9", timeout=0.5)  # port 9: nothing listens there


# --- the sweep ------------------------------------------------------------------------------


def test_grid_has_twenty_different_runs_on_the_validation_cut(tmp_path):
    settings = sweep.grid(tmp_path)
    assert len(settings) == 20
    assert len({(s.features, s.alpha) for s in settings}) == 20
    assert {s.cut_date for s in settings} == {pd.Timestamp("2018-03-01")}
    assert len({s.model_file for s in settings}) == 20
    assert {len(s.features) for s in settings} == {2, 3}


def test_run_names_say_what_changed():
    assert sweep.run_name(Settings()) == "alpha=1, all three inputs"
    left = Settings(features=("distance_km", "promised_days"), alpha=100.0)
    assert sweep.run_name(left) == "alpha=100, without weight_kg"


def test_validation_orders_drop_the_exam_months():
    orders = made_up_orders()
    known = sweep.validation_orders(orders)
    assert (known["order_purchase_timestamp"] < CUT_DATE).all()
    assert len(known) < len(orders)


def test_run_sweep_records_twenty_runs_and_never_sees_the_exam(monkeypatch, tmp_path):
    monkeypatch.setattr(train_module, "time_one_order", lambda *args, **kwargs: 0.0)  # faster
    monkeypatch.setattr(sweep, "git_state", lambda: CLEAN)
    tracker = FakeTracker()
    csv_path = tmp_path / "runs.csv"
    runs = sweep.run_sweep(made_up_orders(), tracker, "s1", csv_path, print_lines=False)
    assert len(runs) == len(tracker.runs) == 20
    for run in tracker.runs:
        assert run["tags"]["period"] == "validation" and run["tags"]["sweep"] == "s1"
        assert run["tags"]["data.test_first_day"] >= "2018-03-01"
        assert run["tags"]["data.test_last_day"] < "2018-06-01"  # the exam never appears
        assert run["files"][-1][0].startswith("model_")
    assert all(r.record_seconds >= 0 and r.send_seconds >= 0 for r in runs)
    with csv_path.open() as handle:
        assert len(list(csv.DictReader(handle))) == 20
    assert "median of 20 runs" in sweep.overhead_lines(runs)[0]


def test_runs_table_formats_the_search_result():
    frame = pd.DataFrame(
        {
            "run_id": ["x", "y"],
            "tags.mlflow.runName": ["alpha=1, all three inputs", "alpha=100, without weight_kg"],
            "metrics.auc": [0.66035, 0.66941],
            "metrics.caught_in_top": [265.0, 271.0],
            "metrics.saving": [12085.0, 12475.0],
            "metrics.calibration_error": [0.0352, 0.0372],
            "tags.period": ["validation", "validation"],
        }
    )
    table = sweep.runs_table(frame)
    assert "run" in table.splitlines()[0] and "saving R$" in table.splitlines()[0]
    assert "12,475" in table and "0.6694" in table and "run_id" not in table
    assert sweep.runs_table(frame.iloc[0:0]) == "(no runs found)"


# --- the --track option of train.py ---------------------------------------------------------


def test_train_tracks_only_when_asked(monkeypatch, tmp_path, capsys):
    from orbit.models.delivery import tracking

    calls = []
    monkeypatch.setattr(train_module, "load_examples", made_up_orders)
    monkeypatch.setattr(tracking, "import_mlflow", lambda: calls.append("import"))
    monkeypatch.setattr(tracking, "check_server", lambda: calls.append("check"))
    monkeypatch.setattr(tracking, "track", lambda result: "http://server/#/run")
    model = str(tmp_path / "m.joblib")
    train_module.main(["--model-file", model])
    plain = capsys.readouterr().out
    assert calls == [] and "recorded" not in plain
    train_module.main(["--model-file", model, "--track"])
    tracked = capsys.readouterr().out
    assert calls == ["import", "check"]
    plain_lines, tracked_lines = plain.splitlines(), tracked.splitlines()
    assert tracked_lines[-1] == "recorded: http://server/#/run"
    assert len(tracked_lines) == len(plain_lines) + 1  # one line more, nothing else changes
    assert tracked_lines[1:6] == plain_lines[1:6]  # the exam lines (timings aside)
