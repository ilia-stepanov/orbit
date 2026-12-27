"""Tests for the functions that cut the late-delivery model's long main() into pieces.

From 'Python that other people can read': train(), end_to_end(), report_lines(),
parse_args(), settings_from_args() and main() of src/orbit/models/delivery/train.py. No
database: the orders are made up (forty orders, far ones late), passed in through the
`orders` argument or put in place of load_examples() with pytest's monkeypatch, and the
model file goes to a temporary folder.
"""

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery import train as train_module
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.settings import MODEL_FILE, Settings
from orbit.models.delivery.train import (
    end_to_end,
    late_probability,
    parse_args,
    report_lines,
    settings_from_args,
    train,
)


def made_up_orders(n=40, seed=0):
    """n made-up orders over 40 days from 2018-05-02: far orders tend to be late."""
    rng = np.random.default_rng(seed)
    distance = rng.uniform(10, 3000, n)
    return pd.DataFrame(
        {
            "order_id": [f"o{i}" for i in range(n)],
            "order_purchase_timestamp": pd.date_range("2018-05-02", periods=n, freq="D"),
            "distance_km": distance,
            "weight_kg": rng.uniform(0.1, 10, n),
            "promised_days": rng.integers(5, 30, n).astype(float),
            LABEL: (distance + rng.normal(0, 600, n) > 1800).astype(int),
        }
    )


def test_train_splits_at_the_cut_date_and_fits():
    orders = made_up_orders()
    trained = train(Settings(), orders)
    # 2018-05-02 + 30 days = 2018-06-01: 30 orders before the cut, 10 from it on.
    assert (len(trained.train), len(trained.test)) == (30, 10)
    assert trained.fit_seconds >= 0
    p = late_probability(trained.model, trained.test)
    assert ((p > 0) & (p < 1)).all()


def test_train_follows_the_settings():
    orders = made_up_orders()
    trained = train(Settings(cut_date=pd.Timestamp("2018-05-22"), alpha=0.0), orders)
    assert (len(trained.train), len(trained.test)) == (20, 20)
    assert trained.model.named_steps["model"].alpha == 0.0
    two = train(Settings(features=("distance_km", "weight_kg")), orders)
    assert list(two.model.feature_names_in_) == ["distance_km", "weight_kg"]


def test_end_to_end_writes_the_file_and_reports_every_step(tmp_path):
    path = tmp_path / "models" / "model.joblib"
    result = end_to_end(Settings(model_file=path), made_up_orders())
    assert path.exists() and result.model_bytes == path.stat().st_size
    assert result.same_after_loading
    assert result.evaluation.orders == 10
    assert list(result.new_orders.index) == ["to Recife", "to Campinas"]
    assert result.new_orders.columns[-1] == "late probability"


def test_report_lines_have_the_shape_the_earlier_pages_show(tmp_path):
    result = end_to_end(Settings(model_file=tmp_path / "m.joblib"), made_up_orders())
    lines = report_lines(result)
    assert lines[0].startswith("trained on 30 orders in ")
    assert lines[1].startswith("exam: 10 orders, ")
    assert lines[2].startswith("accuracy at threshold 0.5: ")
    assert lines[4].startswith("riskiest 5% (0 orders)")  # round(0.05 x 10) = 0
    assert lines[6].startswith(f"model file: {tmp_path / 'm.joblib'}, ")  # outside the project
    assert len(lines) == 9
    with_metrics = report_lines(result, metrics=True)
    assert with_metrics[:9] == lines
    assert with_metrics[9].startswith("ROC-AUC on the exam: ")
    assert len(with_metrics) == 12


def test_the_options_become_settings():
    defaults = settings_from_args(parse_args([]))
    assert defaults == Settings()  # no option: the model of the course
    changed = settings_from_args(
        parse_args(["--alpha", "10", "--cut-date", "2018-03-01", "--model-file", "/tmp/m.joblib"])
    )
    assert changed.alpha == 10.0
    assert changed.cut_date == pd.Timestamp("2018-03-01")
    assert str(changed.model_file) == "/tmp/m.joblib"
    assert changed.features == Settings().features  # what was not given keeps its default
    assert parse_args([]).model_file == MODEL_FILE


def test_parse_args_refuses_a_word_instead_of_a_number():
    with pytest.raises(SystemExit):  # argparse prints the problem and stops
        parse_args(["--alpha", "strong"])


def test_main_prints_the_report(monkeypatch, tmp_path, capsys):
    # main() would read the database: give it the made-up orders instead.
    monkeypatch.setattr(train_module, "load_examples", made_up_orders)
    train_module.main(["--model-file", str(tmp_path / "m.joblib"), "--metrics"])
    printed = capsys.readouterr().out
    assert printed.startswith("trained on 30 orders in ")
    assert "calibration: ECE " in printed
    assert set(FEATURES) <= set(printed.split())  # the table of the two made-up orders
