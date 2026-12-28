"""Data tests on the real shop and behavior tests of the finished late-delivery model.

From 'Tests for machine learning code'. These tests need the shop's database (PostgreSQL in
the container orbit-postgres; they only read). Without it they are skipped, as the other
database tests of the project are, unless the environment variable ORBIT_REQUIRE_DB=1 is
set: then a missing database is a failure. scripts/check_model.sh sets it, because a check
before a change that "passes" by skipping its most important tests protects nothing.

The examples are loaded once for the whole file (about 1.5 s) and the model of the course is
trained once on them (about 0.1 s); the whole file takes about 3 s.

    data       check_examples() and check_split() of checks.py on the real examples
    behavior   directional expectations (more promised days: lower probability; farther:
               higher), invariances (the id, the purchase time, the order of the columns and
               rows change nothing), and minimum functionality (the exam scores stay above
               the floors of checks.py and above a model that knows nothing)

Every size in the asserts is about a third of what was measured on 27 December 2026, so a
model that still behaves sensibly passes after new data or a new library version, and a model
whose rule broke fails. The measured values are in the comments.

The same tests judge a candidate of another kind ('A stronger model takes over'): with the
environment variable ORBIT_MODEL_KIND=lightgbm the fixture trains the boosted trees of
boosted.py instead of the logistic regression, and the page shows which tests it fails:

    ORBIT_MODEL_KIND=lightgbm uv run pytest tests/test_delivery_data_and_behavior.py
"""

import os

import numpy as np
import pandas as pd
import pytest

from orbit.models.delivery.checks import FLOORS, check_examples, check_split, effect_of_change
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.evaluate import evaluate
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import late_probability, train


@pytest.fixture(scope="module")
def examples():
    """The real examples (load_orders() + add_features()), loaded once for this file."""
    psycopg = pytest.importorskip("psycopg")
    from orbit.data.shop_db import connect
    from orbit.models.delivery.data import load_orders

    try:
        conn = connect(connect_timeout=2)
    except (psycopg.Error, SystemExit) as error:  # no server, or no .env with a password
        if os.environ.get("ORBIT_REQUIRE_DB") == "1":
            pytest.fail(f"ORBIT_REQUIRE_DB=1 but PostgreSQL is not reachable: {error}")
        pytest.skip(f"PostgreSQL is not reachable: {error}")
    with conn:
        return add_features(load_orders(conn), load_features(conn))


@pytest.fixture(scope="module")
def trained(examples):
    """The model of the course (Settings()), trained once on the real examples; or the kind
    named by ORBIT_MODEL_KIND ("lightgbm"), to put a candidate through the same tests."""
    return train(Settings(model_kind=os.environ.get("ORBIT_MODEL_KIND", "logistic")), examples)


@pytest.fixture(scope="module")
def exam(trained):
    """The exam orders with a known distance (476 of all orders have none, filled in)."""
    return trained.test[trained.test["distance_km"].notna()]


# --- Data tests on the real examples -----------------------------------------------------------


def test_the_real_examples_pass_every_data_rule(examples):
    assert check_examples(examples) == []


def test_the_real_split_has_no_overlap_and_the_exam_is_newer(examples):
    train_part, test_part = split_by_time(examples)
    assert check_split(examples, train_part, test_part) == []


# --- Behavior: directional expectations ---------------------------------------------------------


def test_more_promised_days_lower_the_probability(trained, exam):
    moved = effect_of_change(trained.model, exam, "promised_days", 5)
    assert (moved < 0).all()  # for every exam order, not on average
    assert np.median(moved) < -0.006  # measured: median -0.019 (from -0.0015 to -0.068)


def test_fewer_promised_days_raise_the_probability(trained, exam):
    moved = effect_of_change(trained.model, exam, "promised_days", -5)
    assert (moved > 0).all()
    assert np.median(moved) > 0.008  # measured: median +0.024


def test_a_longer_distance_raises_the_probability(trained, exam):
    moved = effect_of_change(trained.model, exam, "distance_km", 1_000)
    assert (moved > 0).all()
    assert np.median(moved) > 0.03  # measured: median +0.092 for 1,000 km more


# --- Behavior: invariances (what must NOT change the answer) -----------------------------------


def test_the_id_customer_and_purchase_time_change_nothing(trained):
    test = trained.test
    other = test.assign(
        order_id="another-id", customer_id="another-customer", order_purchase_timestamp=pd.NaT
    )
    np.testing.assert_allclose(
        late_probability(trained.model, other), late_probability(trained.model, test), atol=1e-12
    )


def test_the_order_of_the_columns_and_of_the_rows_changes_nothing(trained):
    test = trained.test
    p = pd.Series(late_probability(trained.model, test), index=test.index)
    reversed_columns = test[test.columns[::-1]]
    np.testing.assert_allclose(late_probability(trained.model, reversed_columns), p, atol=1e-12)
    shuffled = test.sample(frac=1, random_state=0)
    again = pd.Series(late_probability(trained.model, shuffled), index=shuffled.index)
    np.testing.assert_allclose(again.reindex(test.index), p, atol=1e-12)


def test_one_order_alone_gets_the_same_answer_as_in_a_batch(trained):
    test = trained.test.head(50)
    in_batch = late_probability(trained.model, test)
    alone = [late_probability(trained.model, test.iloc[[i]])[0] for i in range(len(test))]
    np.testing.assert_allclose(alone, in_batch, atol=1e-12)


def test_one_gram_more_moves_the_probability_by_almost_nothing(trained, exam):
    moved = effect_of_change(trained.model, exam, "weight_kg", 0.001)
    assert np.abs(moved).max() < 1e-4  # measured: below 0.00001 for every order


# --- Behavior: minimum functionality on the exam ----------------------------------------------


def test_the_exam_scores_stay_above_the_floors(trained):
    test = trained.test
    result = evaluate(test[LABEL], late_probability(trained.model, test), Settings())
    assert result.auc >= FLOORS.min_auc  # measured: 0.7343 (bootstrap 0.7178 to 0.7509)
    assert result.caught_in_top >= FLOORS.min_caught_in_top  # measured: 76 of 930


def test_the_model_beats_a_model_that_knows_nothing(trained):
    test = trained.test
    labels = test[LABEL]
    result = evaluate(labels, late_probability(trained.model, test), Settings())
    # A model that knows nothing gives every order the same probability: AUC 0.5, and a
    # list of 930 picked at random catches 930 x 672 / 18,603 = 33.6 late orders.
    random_catch = result.flagged * labels.mean()
    assert result.auc > 0.5 + 0.1
    assert result.caught_in_top > 1.5 * random_catch  # measured: 76, that is 2.26 times


def test_every_input_is_used(trained):
    # A weight of 0 would mean an input was lost (for example all NaN, filled with one value).
    model = trained.model.named_steps["model"]
    if not hasattr(model, "coef_"):  # boosted trees: every input asks at least one question
        assert (model.feature_importances_ > 0).all()
        return
    learned = model.coef_[0]
    assert dict(zip(FEATURES, np.abs(learned) > 0.01, strict=True)) == dict.fromkeys(
        FEATURES, True
    )  # measured: +0.50 distance, +0.087 weight, -0.45 promised days (scaled inputs)
