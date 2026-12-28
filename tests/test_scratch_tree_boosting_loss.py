"""Tests for the losses, row sampling and early stopping of scratch.tree.boosting
('Gradient boosting for any loss').

The references, scikit-learn 1.10:
- GradientBoostingClassifier (loss="log_loss"): it starts from the log-odds of the share of
  1s (its init_ is a DummyClassifier(strategy="prior")), fits a regression tree to y - p at
  every stage, and sets each leaf to one Newton step, sum(y - p) / sum(p (1 - p)). The same
  recipe as ours, so the probabilities must agree stage by stage. Its train_score_ is the
  binomial deviance, twice our mean log loss.
- GradientBoostingRegressor(loss="absolute_error"): the median as the start, a tree fit to the
  signs of the residuals, the (lower) median of each leaf's residuals.
- Early stopping (n_iter_no_change): scikit-learn holds out validation_fraction of the rows
  with train_test_split(random_state=..., stratify=y for a classifier). The tests make the same
  split and give it to ours as eval_set, so both must stop after the same tree.
- Row sampling (subsample < 1): scikit-learn draws the rows with its own random generator, so
  the trees cannot be the same; the tests check what row sampling promises instead (the same
  seed gives the same model, each tree sees int(subsample x n) rows, the score is close to
  scikit-learn's).

As in tests/test_scratch_tree_boosting.py, the inputs are rounded to float32 first (what
scikit-learn's trees see). Ties need more care here than for the squared error: the first
tree of the log loss is fit to 1 - p or -p, two values only, and the trees of the absolute
error to signs, +1 and -1. Two different questions can then leave exactly the same counts on
each side, the same gain, and scikit-learn (which visits the columns in a random order) may
take the other one. With stumps this never happened in the tests; with depth-3 trees and no
brake it happened on 8 of 8 random tables (the training loss stayed equal to 1e-3, the
held-out AUC within 0.002). So the exact tests of deeper trees use a brake
(min_samples_leaf=20 or min_samples_split=40), and one test checks the tied case loosely.

No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from sklearn.ensemble import GradientBoostingClassifier as SkGradientBoostingClassifier
from sklearn.ensemble import GradientBoostingRegressor as SkGradientBoostingRegressor
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

from orbit.models.delivery.synthetic import synthetic_orders
from scratch.tree.boosting import (
    AbsoluteError,
    GradientBoosting,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    LogLoss,
    SquaredError,
    additive_parts,
    lower_median,
    sigmoid,
)

FEATURES = ["distance_km", "weight_kg", "promised_days"]


def as_float32(X) -> np.ndarray:
    """The values scikit-learn's trees see: rounded to float32, then back to float64."""
    return np.asarray(X, dtype=np.float32).astype(np.float64)


def labeled_table(seed: int, n: int = 400, columns: int = 3):
    """Random inputs and a 0/1 label drawn from a chance that depends on them (with an
    interaction), so that a model can learn something but not everything."""
    rng = np.random.default_rng(seed)
    X = as_float32(rng.normal(size=(n, columns)))
    chance = sigmoid(1.2 * X[:, 0] + X[:, 1] * X[:, -1] - 1.0)
    y = (rng.random(n) < chance).astype(int)
    return X, y


def sk_classifier(**settings) -> SkGradientBoostingClassifier:
    """scikit-learn's boosting for a yes/no label, with a fixed seed."""
    return SkGradientBoostingClassifier(random_state=0, **settings)


# --- the log loss, by hand ------------------------------------------------------------------


def test_the_docstring_example():
    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0], [6.0]])
    late = np.array([0, 0, 1, 0, 1, 1])
    clf = GradientBoostingClassifier(n_estimators=1, learning_rate=1.0, max_depth=1).fit(X, late)
    assert clf.init_ == 0.0
    # The stump asks "x <= 2.5?"; its yes leaf: two on-time rows at p = 0.5, so
    # (-0.5 - 0.5) / (0.25 + 0.25) = -2.0, and sigmoid(-2.0) = 0.1192.
    assert clf.trees_[0].nodes_.threshold[0] == 2.5
    assert clf.decision_function([[1.0]]) == pytest.approx([-2.0])
    assert clf.predict_proba([[1.0]])[:, 1] == pytest.approx([0.11920292])


def test_the_loss_functions_by_hand():
    loss = LogLoss()
    y = np.array([1.0, 0.0, 0.0, 0.0])
    assert loss.initial_value(y) == pytest.approx(np.log(0.25 / 0.75))
    raw = np.zeros(4)  # p = 0.5 for every row
    assert loss.loss(y, raw) == pytest.approx(np.log(2.0))  # -ln 0.5 for every row
    assert loss.negative_gradient(y, raw) == pytest.approx([0.5, -0.5, -0.5, -0.5])
    # The share of 1s, said to everybody, scores -[r ln r + (1 - r) ln(1 - r)].
    r = 0.0677
    start = np.full(4, LogLoss().initial_value(np.array([r])))
    assert sigmoid(start) == pytest.approx(np.full(4, r))
    assert loss.loss(np.array([1.0, 0.0]), np.log(np.array([r, r]) / (1 - r))) == pytest.approx(
        -(np.log(r) + np.log(1 - r)) / 2
    )
    # An all-0 label does not give an infinite start.
    assert np.isfinite(loss.initial_value(np.zeros(5)))


def test_the_sigmoid_does_not_overflow():
    with np.errstate(over="raise", invalid="raise"):  # an underflow to 0.0 is fine
        assert sigmoid([-1000.0, 0.0, 1000.0]) == pytest.approx([0.0, 0.5, 1.0])
    assert sigmoid(np.log(3.0)) == pytest.approx(0.75)


@pytest.mark.parametrize("loss", [SquaredError(), LogLoss()])
def test_the_negative_gradient_is_the_slope_of_the_loss_turned_around(loss):
    # Nudge one row's raw prediction by a tiny h: the loss changes by slope x h / n.
    rng = np.random.default_rng(0)
    y = (rng.random(20) < 0.4).astype(float)
    raw = rng.normal(size=20)
    h, n = 1e-6, len(y)
    negative = loss.negative_gradient(y, raw)
    for i in range(5):
        up, down = raw.copy(), raw.copy()
        up[i] += h
        down[i] -= h
        slope = (loss.loss(y, up) - loss.loss(y, down)) / (2 * h) * n
        # The squared error's loss() is the MSE, (y - F)^2 without the half: slope 2(F - y).
        factor = 2.0 if isinstance(loss, SquaredError) else 1.0
        assert -slope == pytest.approx(factor * negative[i], abs=1e-5)


def test_the_newton_leaf_beats_the_mean_of_the_pseudo_residuals():
    # One leaf holding every row: the mean of y - p against one Newton step, from p = 0.1,
    # when one row in five is a 1 (the best constant would be p = 0.2).
    y = np.array([1.0, 0.0, 0.0, 0.0, 0.0])
    raw = np.full(5, np.log(0.1 / 0.9))
    p = sigmoid(raw)
    mean_step = np.mean(y - p)
    newton_step = np.sum(y - p) / np.sum(p * (1 - p))
    assert newton_step == pytest.approx((1 - 0.5) / (5 * 0.09))  # 1.111; mean_step is 0.1
    loss = LogLoss()
    assert loss.loss(y, raw + newton_step) < loss.loss(y, raw + mean_step) < loss.loss(y, raw)
    # update_leaves() writes exactly that step into the leaf of a fitted tree.
    from scratch.tree.tree import RegressionTree

    tree = RegressionTree(max_depth=0).fit(np.zeros((5, 1)), y - p)
    loss.update_leaves(tree, tree.apply(np.zeros((5, 1))), y, raw)
    assert tree.nodes_.value[0, 0] == pytest.approx(newton_step)


def test_a_leaf_without_curvature_gets_zero():
    from scratch.tree.tree import RegressionTree

    tree = RegressionTree(max_depth=0).fit(np.zeros((3, 1)), np.zeros(3))
    y, raw = np.ones(3), np.full(3, 800.0)  # p is 1.0 exactly: p (1 - p) = 0
    LogLoss().update_leaves(tree, np.zeros(3, dtype=int), y, raw)
    assert tree.nodes_.value[0, 0] == 0.0


# --- the log loss against scikit-learn -----------------------------------------------------


@pytest.mark.parametrize("learning_rate", [0.1, 0.5, 1.0])
@pytest.mark.parametrize("seed", range(3))
def test_stumps_with_log_loss_like_scikit_learn_stage_by_stage(seed, learning_rate):
    X, y = labeled_table(seed)
    X_new, _ = labeled_table(seed + 100, n=200)
    ours = GradientBoostingClassifier(
        n_estimators=60, learning_rate=learning_rate, max_depth=1
    ).fit(X, y)
    sk = sk_classifier(n_estimators=60, learning_rate=learning_rate, max_depth=1).fit(X, y)
    prior = float(sk.init_.class_prior_[1])
    assert ours.init_ == pytest.approx(np.log(prior / (1 - prior)))
    for a, b in zip(ours.staged_predict_proba(X_new), sk.staged_predict_proba(X_new), strict=True):
        assert a == pytest.approx(b, abs=1e-12)
    # scikit-learn's train_score_ is the binomial deviance: twice our mean log loss.
    assert 2 * np.array(ours.train_loss_) == pytest.approx(sk.train_score_)
    assert ours.decision_function(X_new) == pytest.approx(sk.decision_function(X_new), abs=1e-10)
    assert (ours.predict(X_new) == sk.predict(X_new)).all()


@pytest.mark.parametrize(
    "settings",
    [
        {"max_depth": 2},
        {"max_depth": 3, "min_samples_leaf": 20},
        {"max_depth": 3, "min_samples_split": 40},
        {"max_depth": 4, "min_samples_leaf": 20, "learning_rate": 0.3},
    ],
)
@pytest.mark.parametrize("seed", range(3))
def test_deeper_trees_with_log_loss_like_scikit_learn(seed, settings):
    X, y = labeled_table(seed)
    X_new, _ = labeled_table(seed + 100, n=200)
    ours = GradientBoostingClassifier(n_estimators=40, **settings).fit(X, y)
    sk = sk_classifier(n_estimators=40, **settings).fit(X, y)
    assert ours.predict_proba(X_new) == pytest.approx(sk.predict_proba(X_new), abs=1e-12)
    assert 2 * np.array(ours.train_loss_) == pytest.approx(sk.train_score_)


@pytest.mark.parametrize("seed", range(3))
def test_ties_in_deeper_trees_change_the_trees_but_hardly_the_model(seed):
    # With no brake, depth-3 trees on a 0/1 label meet ties: at the first stage every
    # pseudo-residual is 1 - p or -p, two values only, so two different questions can leave
    # exactly the same counts on each side. scikit-learn may take the other one (it visits
    # the columns in a random order). The models then differ row by row, but not in quality.
    X, y = labeled_table(seed)
    X_new, y_new = labeled_table(seed + 100, n=400)
    ours = GradientBoostingClassifier(n_estimators=40, max_depth=3).fit(X, y)
    sk = sk_classifier(n_estimators=40, max_depth=3).fit(X, y)
    assert 2 * ours.train_loss_[-1] == pytest.approx(sk.train_score_[-1], rel=1e-3)
    ours_auc = roc_auc_score(y_new, ours.predict_proba(X_new)[:, 1])
    assert ours_auc == pytest.approx(roc_auc_score(y_new, sk.predict_proba(X_new)[:, 1]), abs=0.01)


@pytest.mark.parametrize("seed", range(2))
def test_made_up_orders_with_log_loss_like_scikit_learn(seed):
    # Orders shaped like the shop's, late more often when the promise is short for the
    # distance; no holes, because scikit-learn's GradientBoostingClassifier refuses them.
    orders = synthetic_orders(n=1_000, seed=seed, holes=0.0)
    X = as_float32(orders[FEATURES].to_numpy(float))
    rng = np.random.default_rng(seed)
    chance = sigmoid(-2.5 + X[:, 0] / 800 - X[:, 2] / 15)
    y = (rng.random(len(X)) < chance).astype(int)
    ours = GradientBoostingClassifier(n_estimators=50, min_samples_leaf=5).fit(X, y)
    sk = sk_classifier(n_estimators=50, min_samples_leaf=5).fit(X, y)
    assert ours.predict_proba(X) == pytest.approx(sk.predict_proba(X), abs=1e-12)


def test_any_two_labels_and_their_order():
    X, y = labeled_table(4)
    words = np.where(y == 1, "late", "on time")  # sorted: "late" < "on time"
    ours = GradientBoostingClassifier(n_estimators=20).fit(X, words)
    sk = sk_classifier(n_estimators=20).fit(X, words)
    assert list(ours.classes_) == ["late", "on time"]
    assert ours.predict_proba(X) == pytest.approx(sk.predict_proba(X), abs=1e-12)
    assert (ours.predict(X) == sk.predict(X)).all()
    # The second column is the chance of the second label: here "on time".
    numbers = GradientBoostingClassifier(n_estimators=20).fit(X, y)
    assert ours.predict_proba(X)[:, 1] == pytest.approx(numbers.predict_proba(X)[:, 0])


def test_probabilities_are_probabilities_and_stages_end_at_the_model():
    X, y = labeled_table(5)
    model = GradientBoostingClassifier(n_estimators=30, learning_rate=0.5).fit(X, y)
    proba = model.predict_proba(X)
    assert ((proba >= 0) & (proba <= 1)).all()
    assert proba.sum(axis=1) == pytest.approx(np.ones(len(X)))
    *_, last = model.staged_predict_proba(X)
    assert last == pytest.approx(proba)
    *_, last_label = model.staged_predict(X)
    assert (last_label == model.predict(X)).all()
    assert model.train_loss_[-1] == pytest.approx(LogLoss().loss(y, model.decision_function(X)))


def test_stumps_with_log_loss_are_a_sum_of_staircases_of_the_log_odds():
    X, y = labeled_table(6)
    model = GradientBoostingClassifier(n_estimators=80, max_depth=1, learning_rate=0.3).fit(X, y)
    constant, parts = additive_parts(model)
    total = constant + sum(parts[j](X[:, j]) for j in parts)
    assert total == pytest.approx(model.decision_function(X), abs=1e-9)


def test_missing_values_are_accepted():
    orders = synthetic_orders(n=1_500, seed=2, holes=0.05)
    X = orders[FEATURES].to_numpy(float)
    assert np.isnan(X).any()
    rng = np.random.default_rng(2)
    y = (rng.random(len(X)) < 0.1 + 0.2 * np.isnan(X[:, 0])).astype(int)
    model = GradientBoostingClassifier(n_estimators=30).fit(X, y)
    proba = model.predict_proba(X)[:, 1]
    assert np.isfinite(proba).all()
    # The orders without a distance were made riskier, and the model saw it.
    assert proba[np.isnan(X[:, 0])].mean() > proba[~np.isnan(X[:, 0])].mean()


# --- the absolute error -----------------------------------------------------------------------


def test_the_lower_median():
    assert lower_median(np.array([4.0, 1.0, 3.0, 2.0])) == 2.0
    assert lower_median(np.array([5.0, 1.0, 3.0])) == 3.0
    loss = AbsoluteError()
    y = np.array([1.0, 2.0, 3.0, 10.0])
    assert loss.initial_value(y) == 2.5  # the start is the usual median
    assert loss.negative_gradient(y, np.full(4, 2.5)) == pytest.approx([-1, -1, 1, 1])
    assert loss.loss(y, np.full(4, 2.5)) == pytest.approx((1.5 + 0.5 + 0.5 + 7.5) / 4)


@pytest.mark.parametrize("seed", range(4))
def test_absolute_error_stumps_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    X = as_float32(rng.normal(size=(300, 3)))
    y = 3.0 * X[:, 0] + np.sin(X[:, 1]) + rng.standard_t(2, size=300)  # heavy tails
    ours = GradientBoostingRegressor(n_estimators=50, loss="absolute_error").fit(X, y)
    sk = SkGradientBoostingRegressor(
        loss="absolute_error", n_estimators=50, max_depth=1, random_state=0
    ).fit(X, y)
    assert ours.init_ == pytest.approx(float(sk.init_.constant_[0, 0]))
    X_new = as_float32(rng.normal(size=(100, 3)))
    for a, b in zip(ours.staged_predict(X_new), sk.staged_predict(X_new), strict=True):
        assert a == pytest.approx(b, abs=1e-12)
    assert ours.train_loss_ == pytest.approx(sk.train_score_)


def test_absolute_error_is_not_bent_by_one_huge_target():
    rng = np.random.default_rng(1)
    X = as_float32(rng.uniform(0, 10, size=(200, 1)))
    y = X[:, 0] + rng.normal(scale=0.5, size=200)
    y_bad = y.copy()
    y_bad[np.argmax(X[:, 0] > 5)] = 1_000.0  # one lost parcel
    moved = {}
    for name in ("squared_error", "absolute_error"):
        clean = GradientBoostingRegressor(n_estimators=100, loss=name, min_samples_leaf=10)
        dirty = GradientBoostingRegressor(n_estimators=100, loss=name, min_samples_leaf=10)
        grid = np.linspace(0, 10, 50)[:, None]
        moved[name] = np.abs(clean.fit(X, y).predict(grid) - dirty.fit(X, y_bad).predict(grid))
    assert moved["absolute_error"].max() < 1.0 < moved["squared_error"].max()


# --- early stopping ---------------------------------------------------------------------------


@pytest.mark.parametrize("tol", [0.0, 1e-4, 1e-3])
@pytest.mark.parametrize("seed", range(3))
def test_early_stopping_like_scikit_learn(seed, tol):
    X, y = labeled_table(seed, n=600)
    settings = {"n_estimators": 500, "max_depth": 2, "learning_rate": 0.3, "n_iter_no_change": 5}
    sk = sk_classifier(validation_fraction=0.2, tol=tol, **settings).fit(X, y)
    # The split scikit-learn makes inside fit(), made by hand.
    X_fit, X_val, y_fit, y_val = train_test_split(X, y, test_size=0.2, random_state=0, stratify=y)
    # scikit-learn compares tol with the deviance, twice our mean log loss: half the tol.
    ours = GradientBoostingClassifier(tol=tol / 2, **settings).fit(
        X_fit, y_fit, eval_set=(X_val, y_val)
    )
    assert ours.n_estimators_ == sk.n_estimators_ < 500
    assert ours.predict_proba(X) == pytest.approx(sk.predict_proba(X), abs=1e-12)
    # validation_loss_ is the staged score of the validation rows.
    staged = [LogLoss().loss(y_val, r) for r in ours.staged_raw_predict(X_val)]
    assert ours.validation_loss_ == pytest.approx(staged)


@pytest.mark.parametrize("seed", range(3))
def test_early_stopping_with_the_squared_error_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    X = as_float32(rng.normal(size=(500, 3)))
    y = 2.0 * np.sin(X[:, 0]) + X[:, 1] + rng.normal(scale=1.0, size=500)
    settings = {"n_estimators": 400, "learning_rate": 0.5, "n_iter_no_change": 4, "tol": 1e-3}
    sk = SkGradientBoostingRegressor(
        max_depth=1, validation_fraction=0.25, random_state=7, **settings
    ).fit(X, y)
    X_fit, X_val, y_fit, y_val = train_test_split(X, y, test_size=0.25, random_state=7)
    ours = GradientBoostingRegressor(**settings).fit(X_fit, y_fit, eval_set=(X_val, y_val))
    assert ours.n_estimators_ == sk.n_estimators_ < 400
    assert ours.predict(X) == pytest.approx(sk.predict(X), abs=1e-10)


def test_early_stopping_needs_validation_rows_and_without_it_nothing_changes():
    X, y = labeled_table(1)
    with pytest.raises(ValueError, match="eval_set"):
        GradientBoostingClassifier(n_iter_no_change=3).fit(X, y)
    plain = GradientBoostingClassifier(n_estimators=25).fit(X, y)
    watched = GradientBoostingClassifier(n_estimators=25).fit(X, y, eval_set=(X[:50], y[:50]))
    assert plain.predict_proba(X) == pytest.approx(watched.predict_proba(X))
    assert watched.n_estimators_ == 25 and len(watched.validation_loss_) == 25


# --- row sampling -----------------------------------------------------------------------------


def test_row_sampling_promises():
    X, y = labeled_table(2, n=500)
    a = GradientBoostingClassifier(n_estimators=30, subsample=0.5, random_state=3).fit(X, y)
    b = GradientBoostingClassifier(n_estimators=30, subsample=0.5, random_state=3).fit(X, y)
    c = GradientBoostingClassifier(n_estimators=30, subsample=0.5, random_state=4).fit(X, y)
    assert a.predict_proba(X) == pytest.approx(b.predict_proba(X))  # the same seed, the same model
    assert np.abs(a.predict_proba(X) - c.predict_proba(X)).max() > 1e-3  # another seed differs
    # Each tree learned from int(0.5 x 500) = 250 rows: the number of rows at its root.
    assert {int(t.nodes_.n_samples[0]) for t in a.trees_} == {250}
    # With subsample=1.0 nothing is random: the seed does not matter.
    d = GradientBoostingClassifier(n_estimators=30, random_state=1).fit(X, y)
    e = GradientBoostingClassifier(n_estimators=30, random_state=2).fit(X, y)
    assert d.predict_proba(X) == pytest.approx(e.predict_proba(X))
    # The training loss after each tree is measured on that tree's rows, as scikit-learn's.
    assert len(a.train_loss_) == 30
    assert "subsample=0.5" in repr(a)


def test_row_sampling_scores_like_scikit_learn():
    # Different random draws, so not the same trees: compare the held-out AUC over seeds.
    ours, theirs = [], []
    for seed in range(5):
        X, y = labeled_table(seed, n=1_400)
        X_fit, y_fit, X_new, y_new = X[:1_000], y[:1_000], X[1_000:], y[1_000:]
        settings = {"n_estimators": 80, "subsample": 0.5, "max_depth": 2}
        model = GradientBoostingClassifier(random_state=seed, **settings).fit(X_fit, y_fit)
        sk = SkGradientBoostingClassifier(random_state=seed, **settings).fit(X_fit, y_fit)
        ours.append(roc_auc_score(y_new, model.predict_proba(X_new)[:, 1]))
        theirs.append(roc_auc_score(y_new, sk.predict_proba(X_new)[:, 1]))
    assert abs(np.mean(ours) - np.mean(theirs)) < 0.02


def test_row_sampling_with_the_squared_error_keeps_the_leaf_means_of_the_drawn_rows():
    rng = np.random.default_rng(0)
    X = as_float32(rng.normal(size=(200, 2)))
    y = X[:, 0] + rng.normal(scale=0.1, size=200)
    model = GradientBoostingRegressor(
        n_estimators=1, learning_rate=1.0, subsample=0.3, random_state=0
    ).fit(X, y)
    tree = model.trees_[0]
    assert int(tree.nodes_.n_samples[0]) == 60
    # Every row moved by its leaf's value: the mean residual of the drawn rows in that leaf.
    assert model.predict(X) == pytest.approx(model.init_ + tree.predict(X))


# --- settings ---------------------------------------------------------------------------------


def test_bad_settings_and_labels_stop_with_a_clear_error():
    X, y = labeled_table(0, n=50)
    with pytest.raises(ValueError):
        GradientBoostingClassifier(subsample=0.0)
    with pytest.raises(ValueError):
        GradientBoostingClassifier(subsample=1.5)
    with pytest.raises(ValueError):
        GradientBoostingClassifier(n_iter_no_change=0)
    with pytest.raises(ValueError, match="two labels"):
        GradientBoostingClassifier().fit(X, np.arange(50) % 3)
    with pytest.raises(ValueError, match="unknown label"):
        GradientBoostingClassifier().fit(X, y, eval_set=(X[:5], np.full(5, 7)))
    with pytest.raises(ValueError):
        GradientBoostingRegressor(loss="huber")
    with pytest.raises(ValueError):
        GradientBoostingClassifier(n_estimators=2).fit(X, y).predict_proba(np.zeros((2, 5)))
    # The base class still takes any loss object.
    model = GradientBoosting(loss=AbsoluteError(), n_estimators=3).fit(X, X[:, 0])
    assert model.loss.name == "absolute_error" and model.n_estimators_ == 3
