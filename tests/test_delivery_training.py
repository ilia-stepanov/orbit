"""Tests of the training code of the late-delivery model, on made-up orders with a known rule.

From 'Tests for machine learning code'. The real orders cannot tell whether the training code
is right, because nobody knows the rule behind them. Made-up orders (synthetic.py) can: we
wrote the rule (far orders and short promises are late more often), so the code must find
it, must find nothing when the labels are shuffled, and must give the same model twice. No
database: every test here runs in well under a second, about two seconds for the file.

Why the tolerances below are what they are:
    - On 20,000 made-up orders, the exam AUC of a model that learned nothing lies within
      0.5 +- 0.05 for every one of 300 seeds we tried (spread 0.0125); with 2,000 orders,
      77 of 300 seeds fell outside (labs/117-tests-for-machine-learning-code/flaky.py). A
      fixed seed makes each test give the same answer on every run; the wide band means
      that even another seed would not make it fail.
    - The same rows in the same order gave bit-identical weights in 5 runs, also with one
      thread; the same rows in another order moved the weights by about 5e-16 (sums of
      decimal numbers depend on their order). So "the same model" is checked to 1e-9, not
      exactly.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from orbit.models.delivery.checks import check_split
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.synthetic import synthetic_orders, true_probability
from orbit.models.delivery.train import late_probability, load_model, save_model, train


def exam_auc(trained):
    """ROC-AUC of a trained model on its own exam orders (the made-up ones after the cut)."""
    return roc_auc_score(trained.test[LABEL], late_probability(trained.model, trained.test))


def weights(trained):
    """The weights the logistic regression learned, one per input, on the scaled inputs."""
    return trained.model.named_steps["model"].coef_[0]


# --- Smoke test: does it run at all? ----------------------------------------------------------


def test_smoke_training_runs_end_to_end_on_a_small_made_up_table():
    trained = train(Settings(), synthetic_orders(n=500, seed=1))
    p = late_probability(trained.model, trained.test)
    assert len(p) == len(trained.test) > 0
    assert np.isfinite(p).all() and ((p > 0) & (p < 1)).all()  # holes were filled, no NaN


# --- Does it learn? ------------------------------------------------------------------------


def test_it_learns_the_made_up_rule():
    trained = train(Settings(), synthetic_orders(n=20_000, seed=1, holes=0))  # no NaN here
    test = trained.test
    # The best any model can do is the rule itself; ours should come within 0.01 of it.
    best = roc_auc_score(test[LABEL], true_probability(test["distance_km"], test["promised_days"]))
    assert exam_auc(trained) > 0.80
    assert exam_auc(trained) > best - 0.01
    distance, weight, promised = weights(trained)
    assert distance > 0.3 and promised < -0.5  # the directions of the rule
    assert abs(weight) < 0.1  # weight plays no part in the rule


def test_it_learns_nothing_from_shuffled_labels():
    orders = synthetic_orders(n=20_000, seed=2)
    rng = np.random.default_rng(2)
    orders[LABEL] = rng.permutation(orders[LABEL].to_numpy())  # same labels, wrong orders
    assert exam_auc(train(Settings(), orders)) == pytest.approx(0.5, abs=0.05)


def test_it_learns_nothing_when_the_labels_ignore_the_inputs():
    trained = train(Settings(), synthetic_orders(n=20_000, seed=3, signal=False))
    assert exam_auc(trained) == pytest.approx(0.5, abs=0.05)


def test_the_fill_values_come_from_the_training_orders_only():
    # Medians computed on all orders would let the exam leak into training.
    trained = train(Settings(), synthetic_orders(n=2_000, seed=4))
    learned = trained.model.named_steps["fill"].statistics_
    expected = trained.train[["distance_km", "weight_kg", "promised_days"]].median()
    np.testing.assert_allclose(learned, expected.to_numpy())


def test_training_keeps_the_exam_in_the_future():
    # The parts that train() really used, not what split_by_time() would give: a random
    # split inside train() is caught here.
    orders = synthetic_orders(n=2_000, seed=4)
    trained = train(Settings(), orders)
    assert check_split(orders, trained.train, trained.test) == []


def test_a_stronger_penalty_gives_smaller_weights():
    orders = synthetic_orders(n=2_000, seed=5)
    plain, strong = train(Settings(alpha=1.0), orders), train(Settings(alpha=1_000.0), orders)
    assert np.abs(weights(strong)).sum() < np.abs(weights(plain)).sum() / 2  # alpha is used


# --- Determinism: the same data and settings give the same model -----------------------------


def test_the_same_data_and_settings_give_the_same_model():
    orders = synthetic_orders(n=2_000, seed=6)
    first, second = train(Settings(), orders), train(Settings(), orders)
    np.testing.assert_allclose(weights(first), weights(second), rtol=1e-9, atol=1e-12)
    np.testing.assert_allclose(
        late_probability(first.model, first.test),
        late_probability(second.model, second.test),
        rtol=1e-9,
        atol=1e-12,
    )


def test_the_same_orders_in_another_row_order_give_the_same_model():
    orders = synthetic_orders(n=2_000, seed=6)
    shuffled = orders.sample(frac=1, random_state=0)  # same rows, another order
    np.testing.assert_allclose(
        weights(train(Settings(), orders)), weights(train(Settings(), shuffled)), atol=1e-9
    )


def test_the_made_up_orders_repeat_for_a_seed_and_change_with_it():
    pd.testing.assert_frame_equal(synthetic_orders(300, seed=9), synthetic_orders(300, seed=9))
    assert not synthetic_orders(300, seed=9).equals(synthetic_orders(300, seed=10))


# --- Saving and loading ------------------------------------------------------------------------


def test_saving_and_loading_gives_exactly_the_same_predictions(tmp_path):
    trained = train(Settings(), synthetic_orders(n=2_000, seed=8))
    path = tmp_path / "model.joblib"
    save_model(trained.model, path)
    loaded = load_model(path)
    before = late_probability(trained.model, trained.test)
    assert np.array_equal(late_probability(loaded, trained.test), before)  # bit for bit
    assert list(loaded.feature_names_in_) == ["distance_km", "weight_kg", "promised_days"]


# --- Wrong settings and wrong data stop the run loudly ------------------------------------------


def test_an_input_that_the_orders_do_not_have_stops_training():
    with pytest.raises(KeyError, match="promised_hours"):
        train(Settings(features=("distance_km", "promised_hours")), synthetic_orders(300))


def test_a_cut_outside_the_orders_stops_training():
    with pytest.raises(ValueError, match="leaves one part empty"):
        train(Settings(cut_date=pd.Timestamp("2030-01-01")), synthetic_orders(300))


def test_training_orders_that_are_all_on_time_stop_training():
    orders = synthetic_orders(n=300, seed=1)
    orders[LABEL] = 0  # nothing late: there is nothing to learn, and sklearn says so
    with pytest.raises(ValueError, match="class"):
        train(Settings(), orders)
