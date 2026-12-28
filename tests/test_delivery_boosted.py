"""Tests for the boosted-trees version of the late-delivery model and the fair Leo's list.

From 'A stronger model takes over'. No database and no server: made-up orders from a known
rule (synthetic.py), and the fake registry of tests/test_delivery_registry.py.

    settings     model_kind is checked, and old records without it still mean "logistic"
    boosted.py   the number of trees is chosen on the three months before the cut, never on
                 the exam; the model learns the made-up rule; it saves, loads and keeps the
                 product's interface (feature_names_in_, predict_proba, a step "model")
    train.py     train(), end_to_end() and the command honor --model; the logistic run is
                 unchanged
    fair count   ties at the cut of Leo's list are shared; without ties nothing changes
    registry     a LightGBM version registers with its kind and seed note, and rebuilds
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from orbit.models.delivery import boosted, registry
from orbit.models.delivery import train as train_module
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.evaluate import count_text, evaluate, fair_caught
from orbit.models.delivery.settings import MODEL_FILE, Settings
from orbit.models.delivery.synthetic import synthetic_orders, true_probability
from orbit.models.delivery.tracking import settings_from_params, settings_params
from orbit.models.delivery.train import (
    caught_in_top,
    end_to_end,
    late_probability,
    load_model,
    parse_args,
    settings_from_args,
    train,
)

FEATURES = ("distance_km", "weight_kg", "promised_days")


@pytest.fixture(scope="module")
def orders():
    """20,000 made-up orders, January to August 2018 (about 12,600 before the cut)."""
    return synthetic_orders(n=20_000, seed=4)


@pytest.fixture(scope="module")
def boosted_run(orders):
    """The LightGBM model trained once on the made-up orders."""
    return train(Settings(model_kind="lightgbm"), orders)


# --- settings ---------------------------------------------------------------------------------


def test_the_default_kind_is_the_logistic_regression():
    assert Settings().model_kind == "logistic"


def test_an_unknown_kind_is_refused():
    with pytest.raises(ValueError, match="model_kind"):
        Settings(model_kind="forest")


def test_the_kind_travels_through_the_run_record():
    settings = Settings(model_kind="lightgbm")
    assert settings_params(settings)["model_kind"] == "lightgbm"
    assert settings_from_params(settings_params(settings)) == settings
    old_record = {k: v for k, v in settings_params(Settings()).items() if k != "model_kind"}
    assert settings_from_params(old_record).model_kind == "logistic"  # before the field


# --- boosted.py -------------------------------------------------------------------------------


def test_the_number_of_trees_is_chosen_without_the_exam(orders, monkeypatch):
    seen = []
    real_fit = boosted.lightgbm.LGBMClassifier.fit

    def spying_fit(self, X, y, **kwargs):
        seen.append((X.index, kwargs.get("eval_X")))
        return real_fit(self, X, y, **kwargs)

    monkeypatch.setattr(boosted.lightgbm.LGBMClassifier, "fit", spying_fit)
    run = train(Settings(model_kind="lightgbm"), orders)
    when = orders["order_purchase_timestamp"]
    exam_rows = set(orders.index[when >= pd.Timestamp("2018-06-01")])
    (first_rows, held), (refit_rows, _) = seen
    assert held is not None and not exam_rows & set(held[0].index)  # judged before June
    assert when[held[0].index].min() >= pd.Timestamp("2018-03-01")  # on March to May
    assert when[first_rows].max() < pd.Timestamp("2018-03-01")  # learned before March
    assert set(refit_rows) == set(run.train.index)  # then all training orders, no exam
    assert 1 <= run.n_trees < boosted.MAX_TREES


def test_it_learns_the_made_up_rule(boosted_run):
    test = boosted_run.test.dropna(subset=["distance_km"])  # the rule needs a distance
    auc = roc_auc_score(test[LABEL], late_probability(boosted_run.model, test))
    best = roc_auc_score(test[LABEL], true_probability(test["distance_km"], test["promised_days"]))
    assert auc > 0.75 and auc > best - 0.03  # measured: 0.827 against the rule's 0.832


def test_it_keeps_the_interface_of_the_product(boosted_run, tmp_path):
    model = boosted_run.model
    assert list(model.feature_names_in_) == list(FEATURES)
    assert "model" in model.named_steps and "fill" not in model.named_steps
    p = late_probability(model, boosted_run.test)
    assert ((p > 0) & (p < 1)).all()  # unknown distances and weights need no filling
    path = tmp_path / "m.joblib"
    train_module.save_model(model, path)
    np.testing.assert_array_equal(late_probability(load_model(path), boosted_run.test), p)


def test_training_twice_gives_the_same_model(orders, boosted_run):
    again = train(Settings(model_kind="lightgbm"), orders)
    assert again.n_trees == boosted_run.n_trees
    np.testing.assert_array_equal(
        late_probability(again.model, again.test), late_probability(boosted_run.model, again.test)
    )


def test_too_few_months_for_early_stopping_is_a_clear_error():
    few = synthetic_orders(n=300, seed=1)
    few = few[few["order_purchase_timestamp"] >= pd.Timestamp("2018-04-01")]
    with pytest.raises(ValueError, match="early stopping"):
        train(Settings(model_kind="lightgbm"), few)


# --- train.py ---------------------------------------------------------------------------------


def test_the_command_takes_the_kind_and_keeps_the_course_file_apart():
    assert settings_from_args(parse_args([])).model_kind == "logistic"
    assert settings_from_args(parse_args([])).model_file == MODEL_FILE
    boosted_settings = settings_from_args(parse_args(["--model", "lightgbm"]))
    assert boosted_settings.model_kind == "lightgbm"
    assert boosted_settings.model_file == MODEL_FILE.with_name(boosted.FILE_NAME)
    named = settings_from_args(parse_args(["--model", "lightgbm", "--model-file", "/tmp/x"]))
    assert str(named.model_file) == "/tmp/x"


def test_the_report_names_the_kind_only_for_trees(orders, tmp_path):
    logistic = end_to_end(Settings(model_file=tmp_path / "a.joblib"), orders)
    trees = end_to_end(Settings(model_kind="lightgbm", model_file=tmp_path / "b.joblib"), orders)
    first_logistic = train_module.report_lines(logistic)[0]
    assert first_logistic.startswith("trained on") and first_logistic.endswith(" ms")
    assert "lightgbm" in train_module.report_lines(trees)[0]
    assert trees.same_after_loading


# --- the fair count of Leo's list ---------------------------------------------------------------


def test_ties_at_the_cut_are_shared():
    labels = np.array([1, 1, 0, 0, 0])
    p = np.array([0.9, 0.5, 0.5, 0.5, 0.1])
    assert fair_caught(labels, p, 2) == pytest.approx(1 + 1 / 3)  # the docstring's example
    assert caught_in_top(pd.Series(labels), p, 0.4) == (2, 2)  # table order: the first 0.5
    assert caught_in_top(pd.Series(labels), p, 0.4, ties="fair")[1] == pytest.approx(4 / 3)


def test_without_ties_the_fair_count_is_the_old_whole_number():
    rng = np.random.default_rng(0)
    labels, p = rng.integers(0, 2, 1_000), rng.uniform(size=1_000)
    old = caught_in_top(pd.Series(labels), p, 0.05)[1]
    new = fair_caught(labels, p, 50)
    assert new == old and isinstance(new, int)  # 76 stays 76, printed as "76"
    assert count_text(new) == str(old) and count_text(128.6667) == "128.7"


def test_evaluate_counts_a_tree_model_fairly():
    labels = np.array([1, 0, 0, 0, 1, 0, 0, 0, 0, 0])
    p = np.array([0.3, 0.3, 0.3, 0.3, 0.3, 0.1, 0.1, 0.1, 0.1, 0.1])  # two leaves
    result = evaluate(labels, p, Settings(call_share=0.2))
    assert result.caught_in_top == pytest.approx(2 * 2 / 5)  # 2 places, 2 late of 5 tied
    assert caught_in_top(pd.Series(labels), p, 0.2)[1] == 1  # table order: the first two


def test_an_unknown_rule_for_ties_is_refused():
    with pytest.raises(ValueError, match="ties"):
        caught_in_top(pd.Series([1, 0]), np.array([0.2, 0.1]), 0.5, ties="random")


# --- the registry -----------------------------------------------------------------------------


def test_a_lightgbm_version_registers_and_rebuilds(tmp_path, orders):
    from test_delivery_registry import CLEAN, FakeRegistry, FakeTracker  # the fakes of 119

    tracker = FakeTracker()
    client = FakeRegistry(tracker, tmp_path / "artifacts")
    done = registry.register(
        Settings(model_kind="lightgbm"),
        orders=orders,
        client=client,
        tracker=tracker,
        snapshot_dir=tmp_path / "snapshots",
        cache=tmp_path / "cache",
        git=CLEAN,
    )
    version = client.get_model_version(registry.MODEL_NAME, done.version)
    assert version.tags["seed"] == registry.LIGHTGBM_SEED_NOTE
    assert "lib.lightgbm" in version.tags
    assert tracker.runs[done.run_id]["params"]["model_kind"] == "lightgbm"
    assert "lightgbm" in tracker.runs[done.run_id]["name"]
    registry.promote(done.version, registry.CHALLENGER, client=client, cache=tmp_path / "cache")
    listed = "\n".join(registry.list_lines(client=client))
    assert "@challenger" in listed and "lightgbm" in listed
    found = registry.rebuild(
        done.version, client=client, snapshot_dir=tmp_path / "snapshots", cache=tmp_path / "cache"
    )
    assert found.exact and found.settings.model_kind == "lightgbm"
    assert any(c.part.startswith("values") for c in found.comparisons)
