"""Tests for scratch.tree.forest, the random forest of 'A forest of random trees'.

The reference: scikit-learn's RandomForestClassifier and RandomForestRegressor. The two
forests draw different random numbers, so they are different forests of the same kind: they
cannot be compared tree by tree. They are compared by their SCORES on the same data, with a
tolerance (AUC, accuracy, the out-of-bag score, R^2). What can be checked exactly is checked
exactly:
- the bootstrap: the out-of-bag rows are the rows a tree never drew, and the out-of-bag
  prediction of a row is the average over exactly the trees that never drew it;
- the seeds: the same random_state grows the same forest, also in several processes;
- the shapes: predict_proba gives one row per order, one column per class, summing to 1;
- with every column and no bootstrap, a tree of the forest IS the tree of tree.py.

No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import r2_score, roc_auc_score

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.synthetic import synthetic_orders
from scratch.tree.forest import (
    ClassificationForest,
    RandomColumnsTree,
    RegressionForest,
    bootstrap_rows,
    resolve_max_features,
    seed_per_tree,
)
from scratch.tree.tree import ClassificationTree


def made_up_rows(seed: int, n: int = 600):
    """Three columns, a 0/1 label that depends on two of them with noise, and a number."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    y = (X[:, 0] - 0.7 * X[:, 1] + rng.normal(size=n) > 0.4).astype(int)
    target = 2.0 * np.sin(X[:, 0]) + X[:, 1] ** 2 + rng.normal(scale=0.5, size=n)
    return X, y, target


def shop_like(seed: int, n: int):
    """Made-up orders shaped like the shop's (holes in distance and weight included)."""
    orders = synthetic_orders(n=n, seed=seed)
    return orders[FEATURES].to_numpy(float), orders["late"].to_numpy().astype(int)


# --- the bootstrap and the out-of-bag rows -------------------------------------------------


def test_bootstrap_rows_marks_exactly_the_rows_never_drawn():
    rng = np.random.default_rng(3)
    rows, oob = bootstrap_rows(8, rng)
    assert len(rows) == 8 and rows.min() >= 0 and rows.max() < 8
    assert set(np.flatnonzero(oob)) == set(range(8)) - set(rows.tolist())


def test_out_of_bag_share_is_about_one_over_e():
    # The chance that a row is never drawn in n draws is (1 - 1/n)^n, close to 1/e = 0.368.
    n = 20_000
    shares = [bootstrap_rows(n, np.random.default_rng(s))[1].mean() for s in range(5)]
    assert abs(np.mean(shares) - (1 - 1 / n) ** n) < 0.005
    assert abs((1 - 1 / n) ** n - np.exp(-1)) < 1e-4


def test_bootstrap_rows_can_draw_fewer_rows():
    rows, oob = bootstrap_rows(100, np.random.default_rng(0), n_samples=10)
    assert len(rows) == 10 and oob.sum() >= 90


def test_out_of_bag_rows_of_each_tree_are_never_in_its_sample():
    X, y, _ = made_up_rows(0, n=300)
    forest = ClassificationForest(n_estimators=15, min_samples_leaf=3, random_state=1).fit(X, y)
    for rows in forest.estimators_samples_:
        assert len(rows) == len(X)
        drawn = np.zeros(len(X), dtype=bool)
        drawn[rows] = True
        assert 0.25 < 1 - drawn.mean() < 0.5  # about 37% left out


def test_oob_prediction_is_the_average_of_the_trees_that_never_saw_the_row():
    X, y, _ = made_up_rows(1, n=200)
    forest = ClassificationForest(
        n_estimators=25, min_samples_leaf=2, oob_score=True, random_state=7
    ).fit(X, y)
    for i in (0, 17, 99, 150):
        outside = [
            tree
            for tree, rows in zip(forest.estimators_, forest.estimators_samples_, strict=True)
            if i not in set(rows.tolist())
        ]
        assert forest.oob_counts_[i] == len(outside)
        expected = np.mean([forest._tree_output(t, X[i : i + 1])[0] for t in outside], axis=0)
        assert np.allclose(forest.oob_decision_function_[i], expected)
    seen = forest.oob_counts_ > 0
    accuracy = np.mean(np.argmax(forest.oob_decision_function_[seen], axis=1) == y[seen])
    assert forest.oob_score_ == pytest.approx(accuracy)


def test_a_row_drawn_by_every_tree_has_no_oob_prediction():
    X, y, _ = made_up_rows(2, n=40)
    forest = ClassificationForest(n_estimators=2, oob_score=True, random_state=0).fit(X, y)
    never = forest.oob_counts_ == 0
    assert never.any()  # with 2 trees, many rows were drawn by both
    assert np.isnan(forest.oob_decision_function_[never]).all()
    assert not np.isnan(forest.oob_decision_function_[~never]).any()


def test_oob_needs_bootstrap():
    with pytest.raises(ValueError):
        ClassificationForest(bootstrap=False, oob_score=True)


# --- the seeds -------------------------------------------------------------------------------


def test_the_same_seed_grows_the_same_forest():
    X, y = shop_like(0, 800)
    a = ClassificationForest(n_estimators=10, min_samples_leaf=5, random_state=42).fit(X, y)
    b = ClassificationForest(n_estimators=10, min_samples_leaf=5, random_state=42).fit(X, y)
    c = ClassificationForest(n_estimators=10, min_samples_leaf=5, random_state=43).fit(X, y)
    assert np.array_equal(a.predict_proba(X), b.predict_proba(X))
    assert not np.array_equal(a.predict_proba(X), c.predict_proba(X))
    for ra, rb in zip(a.estimators_samples_, b.estimators_samples_, strict=True):
        assert np.array_equal(ra, rb)


def test_processes_grow_the_same_forest_as_one_after_another():
    X, y = shop_like(1, 600)
    settings = {"n_estimators": 6, "min_samples_leaf": 4, "oob_score": True, "random_state": 5}
    here = ClassificationForest(n_jobs=1, **settings).fit(X, y)
    # forkserver: clean worker processes (pytest runs threads, and fork would warn)
    pool = ClassificationForest(n_jobs=2, start_method="forkserver", **settings).fit(X, y)
    assert np.array_equal(here.predict_proba(X), pool.predict_proba(X))
    assert here.oob_score_ == pool.oob_score_


def test_seed_per_tree_is_repeatable_and_different_for_each_tree():
    first = [np.random.default_rng(s).integers(0, 10**9) for s in seed_per_tree(1, 4)]
    again = [np.random.default_rng(s).integers(0, 10**9) for s in seed_per_tree(1, 4)]
    assert first == again and len(set(first)) == 4


# --- the shapes --------------------------------------------------------------------------------


def test_predict_proba_has_one_column_per_class_and_rows_sum_to_one():
    X, y, _ = made_up_rows(3, n=300)
    labels = np.array(["on time", "late"])[y]  # any labels, not only 0/1
    forest = ClassificationForest(n_estimators=20, min_samples_leaf=3, random_state=0)
    proba = forest.fit(X, labels).predict_proba(X[:50])
    assert proba.shape == (50, 2)
    assert np.allclose(proba.sum(axis=1), 1.0)
    assert list(forest.classes_) == ["late", "on time"]
    assert set(forest.predict(X[:50])) <= {"late", "on time"}


def test_a_class_missing_from_a_bootstrap_sample_keeps_its_column():
    # One row of class 2: most bootstrap samples miss it (a third of them do not).
    X, y, _ = made_up_rows(4, n=60)
    y = y.copy()
    y[0] = 2
    forest = ClassificationForest(n_estimators=12, random_state=0).fit(X, y)
    assert any(len(t.classes_) == 2 for t in forest.estimators_)
    proba = forest.predict_proba(X)
    assert proba.shape == (60, 3)
    assert np.allclose(proba.sum(axis=1), 1.0)


def test_tree_outputs_average_to_predict_proba():
    X, y, _ = made_up_rows(5, n=200)
    forest = ClassificationForest(n_estimators=8, random_state=0).fit(X, y)
    outputs = forest.tree_outputs(X)
    assert outputs.shape == (8, 200, 2)
    assert np.allclose(outputs.mean(axis=0), forest.predict_proba(X))


# --- the random columns ------------------------------------------------------------------------


def test_max_features_forms():
    assert resolve_max_features("sqrt", 3) == 1
    assert resolve_max_features("sqrt", 16) == 4
    assert resolve_max_features("log2", 8) == 3
    assert resolve_max_features(None, 3) == 3
    assert resolve_max_features(2, 3) == 2
    assert resolve_max_features(1.0, 3) == 3
    assert resolve_max_features(0.5, 3) == 1
    for wrong in (0, 4, 1.5, "half"):
        with pytest.raises(ValueError):
            resolve_max_features(wrong, 3)
    with pytest.raises(TypeError):
        resolve_max_features(True, 3)


def test_with_every_column_and_no_bootstrap_a_forest_tree_is_the_plain_tree():
    X, y = shop_like(2, 1_000)
    plain = ClassificationTree(min_samples_leaf=10).fit(X, y)
    forest = ClassificationForest(
        n_estimators=3, max_features=None, bootstrap=False, min_samples_leaf=10, random_state=0
    ).fit(X, y)
    for tree in forest.estimators_:
        assert np.array_equal(tree.nodes_.column, plain.nodes_.column)
        assert np.array_equal(tree.nodes_.threshold, plain.nodes_.threshold, equal_nan=True)
    assert np.allclose(forest.predict_proba(X), plain.predict_proba(X))


def test_one_column_per_question_makes_the_roots_differ():
    # Column 0 is by far the best question. With all columns every root asks about it;
    # with one random column per question, the roots ask about all three columns.
    X, y, _ = made_up_rows(6, n=400)
    roots_all = {
        RandomColumnsTree(max_features=3, random_state=s).fit(X, y).nodes_.column[0]
        for s in range(20)
    }
    roots_one = {
        RandomColumnsTree(max_features=1, random_state=s).fit(X, y).nodes_.column[0]
        for s in range(20)
    }
    assert roots_all == {0}
    assert roots_one == {0, 1, 2}


def test_a_constant_column_does_not_use_up_the_draw():
    # Column 1 is constant: with max_features=1 a node that draws it goes on to another
    # column, so the root always asks a real question.
    X, y, _ = made_up_rows(7, n=200)
    X = X.copy()
    X[:, 1] = 5.0
    for s in range(10):
        tree = RandomColumnsTree(max_features=1, max_depth=1, random_state=s).fit(X, y)
        assert tree.nodes_.column[0] in (0, 2)


def test_pruning_methods_work_on_a_forest_tree():
    X, y, _ = made_up_rows(8, n=200)
    tree = RandomColumnsTree(max_features=2, random_state=0).fit(X, y)
    path = tree.pruning_path()
    assert path.n_leaves[0] == tree.n_leaves and path.n_leaves[-1] == 1
    assert tree.pruned(path.alphas[-1]).n_leaves == 1


# --- against scikit-learn ----------------------------------------------------------------------


@pytest.mark.parametrize("max_features", [1, 2, 3])
def test_classification_scores_close_to_sklearn(max_features):
    X, y, _ = made_up_rows(10, n=3_000)
    Xt, yt, _ = made_up_rows(11, n=3_000)
    settings = {"n_estimators": 60, "max_features": max_features, "min_samples_leaf": 5}
    ours = ClassificationForest(oob_score=True, random_state=0, **settings).fit(X, y)
    theirs = RandomForestClassifier(oob_score=True, random_state=0, n_jobs=1, **settings)
    theirs.fit(X, y)
    auc_ours = roc_auc_score(yt, ours.predict_proba(Xt)[:, 1])
    auc_theirs = roc_auc_score(yt, theirs.predict_proba(Xt)[:, 1])
    assert abs(auc_ours - auc_theirs) < 0.015
    assert abs(np.mean(ours.predict(Xt) == yt) - theirs.score(Xt, yt)) < 0.02
    assert abs(ours.oob_score_ - theirs.oob_score_) < 0.02
    oob_auc_ours = roc_auc_score(y, ours.oob_decision_function_[:, 1])
    oob_auc_theirs = roc_auc_score(y, theirs.oob_decision_function_[:, 1])
    assert abs(oob_auc_ours - oob_auc_theirs) < 0.015


def test_shop_like_orders_with_holes_close_to_sklearn():
    X, y = shop_like(20, 6_000)
    Xt, yt = shop_like(21, 6_000)
    settings = {"n_estimators": 50, "max_features": "sqrt", "min_samples_leaf": 20}
    ours = ClassificationForest(random_state=0, **settings).fit(X, y)
    theirs = RandomForestClassifier(random_state=0, n_jobs=1, **settings).fit(X, y)
    auc_ours = roc_auc_score(yt, ours.predict_proba(Xt)[:, 1])
    auc_theirs = roc_auc_score(yt, theirs.predict_proba(Xt)[:, 1])
    assert abs(auc_ours - auc_theirs) < 0.02


def test_regression_scores_close_to_sklearn():
    X, _, target = made_up_rows(12, n=2_000)
    Xt, _, target_t = made_up_rows(13, n=2_000)
    settings = {"n_estimators": 40, "max_features": 1.0, "min_samples_leaf": 5}
    ours = RegressionForest(oob_score=True, random_state=0, **settings).fit(X, target)
    theirs = RandomForestRegressor(oob_score=True, random_state=0, n_jobs=1, **settings)
    theirs.fit(X, target)
    r2_ours = r2_score(target_t, ours.predict(Xt))
    r2_theirs = r2_score(target_t, theirs.predict(Xt))
    assert abs(r2_ours - r2_theirs) < 0.02
    assert abs(ours.oob_score_ - theirs.oob_score_) < 0.02
    assert ours.oob_prediction_.shape == (2_000,)


def test_regression_forest_defaults_to_every_column():
    forest = RegressionForest()
    assert forest.max_features == 1.0
    assert ClassificationForest().max_features == "sqrt"


def test_unfitted_and_wrong_shapes_fail_clearly():
    with pytest.raises(RuntimeError):
        ClassificationForest().predict_proba(np.zeros((2, 3)))
    X, y, _ = made_up_rows(9, n=50)
    forest = ClassificationForest(n_estimators=2, random_state=0).fit(X, y)
    with pytest.raises(ValueError):
        forest.predict_proba(np.zeros((2, 4)))
    with pytest.raises(ValueError):
        RegressionForest(criterion="gini")
    with pytest.raises(ValueError):
        ClassificationForest(criterion="squared_error")
