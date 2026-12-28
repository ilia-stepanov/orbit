"""Tests for your task of 'A forest of random trees'.

Run: uv run pytest gym/144-a-forest-of-random-trees

What the tests check:
    1. bootstrap_rows() draws n rows with replacement (repeats happen), marks exactly the
       rows never drawn, and leaves out about 37% of them.
    2. RandomColumnsTree looks at random columns: with one column per question, the first
       question of different trees is about different columns; with all columns, it is
       always the best column.
    3. predict_late() is the average of the trees, and predict_proba() has two columns that
       sum to 1 for every row.
    4. oob_late() averages exactly the trees that never drew a row; a row that every tree
       drew gets NaN.
    5. The same seed grows the same forest; another seed another forest.
    6. Against scikit-learn's RandomForestClassifier with the same settings: the AUC on new
       rows and the out-of-bag AUC are close (the random draws differ, so not identical).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, the reference here
    AUC           ROC-AUC: the chance that a random late row scores above a random on-time
                  row (0.5 = a coin); roc_auc_score computes it
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score
from task import Forest, RandomColumnsTree, bootstrap_rows, late_chance


def made_up_rows(seed: int, n: int = 600):
    """Three columns and a 0/1 label that depends mostly on column 0, a little on column 1."""
    rng = np.random.default_rng(seed)
    X = rng.normal(size=(n, 3))
    y = (1.5 * X[:, 0] - 0.5 * X[:, 1] + rng.normal(size=n) > 0.4).astype(int)
    return X, y


def test_bootstrap_draws_with_replacement_and_marks_the_rows_left_out():
    rows, oob = bootstrap_rows(10, np.random.default_rng(1))
    assert len(rows) == 10 and rows.min() >= 0 and rows.max() <= 9
    assert len(set(rows.tolist())) < 10, "with replacement, some rows are drawn twice"
    assert set(np.flatnonzero(oob)) == set(range(10)) - set(rows.tolist())


def test_about_37_percent_of_the_rows_are_out_of_bag():
    shares = [bootstrap_rows(10_000, np.random.default_rng(s))[1].mean() for s in range(5)]
    assert abs(np.mean(shares) - 0.368) < 0.01


def test_one_random_column_per_question_changes_the_first_question():
    X, y = made_up_rows(0)
    roots_one = {
        int(RandomColumnsTree(1, np.random.default_rng(s), max_depth=1).fit(X, y).nodes_.column[0])
        for s in range(20)
    }
    roots_all = {
        int(RandomColumnsTree(3, np.random.default_rng(s), max_depth=1).fit(X, y).nodes_.column[0])
        for s in range(20)
    }
    assert roots_all == {0}, "with every column, the root asks about the best one"
    assert roots_one == {0, 1, 2}, "with one random column, the roots differ"


def test_predict_late_is_the_average_of_the_trees():
    X, y = made_up_rows(1)
    forest = Forest(n_trees=7, max_features=2, min_samples_leaf=5, seed=0).fit(X, y)
    by_hand = np.mean([late_chance(t, X[:20]) for t in forest.trees], axis=0)
    assert np.allclose(forest.predict_late(X[:20]), by_hand)
    proba = forest.predict_proba(X[:20])
    assert proba.shape == (20, 2)
    assert np.allclose(proba.sum(axis=1), 1.0)
    assert (proba >= 0).all() and (proba <= 1).all()


def test_out_of_bag_uses_only_the_trees_that_never_saw_the_row():
    X, y = made_up_rows(2, n=200)
    forest = Forest(n_trees=15, max_features=1, min_samples_leaf=3, seed=4).fit(X, y)
    oob = forest.oob_late(X)
    for i in (0, 50, 123):
        outside = [t for t, mask in zip(forest.trees, forest.oob_masks, strict=True) if mask[i]]
        assert outside, "with 15 trees every row is left out by some tree"
        expected = np.mean([late_chance(t, X[i : i + 1])[0] for t in outside])
        assert np.isclose(oob[i], expected)


def test_a_row_drawn_by_every_tree_has_no_out_of_bag_chance():
    X, y = made_up_rows(3, n=100)
    forest = Forest(n_trees=1, seed=0).fit(X, y)
    oob = forest.oob_late(X)
    assert 0.25 < forest.oob_masks[0].mean() < 0.5, "about 37% of the rows are out of bag"
    assert np.isnan(oob[~forest.oob_masks[0]]).all()
    assert not np.isnan(oob[forest.oob_masks[0]]).any()


def test_the_same_seed_grows_the_same_forest():
    X, y = made_up_rows(4)
    a = Forest(n_trees=5, min_samples_leaf=5, seed=11).fit(X, y).predict_late(X)
    b = Forest(n_trees=5, min_samples_leaf=5, seed=11).fit(X, y).predict_late(X)
    c = Forest(n_trees=5, min_samples_leaf=5, seed=12).fit(X, y).predict_late(X)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


def test_close_to_scikit_learn():
    X, y = made_up_rows(5, n=2_000)
    X_new, y_new = made_up_rows(6, n=2_000)
    ours = Forest(n_trees=40, max_features=1, min_samples_leaf=5, seed=0).fit(X, y)
    theirs = RandomForestClassifier(
        n_estimators=40, max_features=1, min_samples_leaf=5, oob_score=True, random_state=0
    ).fit(X, y)
    auc_ours = roc_auc_score(y_new, ours.predict_late(X_new))
    auc_theirs = roc_auc_score(y_new, theirs.predict_proba(X_new)[:, 1])
    assert abs(auc_ours - auc_theirs) < 0.02
    oob = ours.oob_late(X)
    seen = ~np.isnan(oob)
    oob_theirs = roc_auc_score(y, theirs.oob_decision_function_[:, 1])
    assert abs(roc_auc_score(y[seen], oob[seen]) - oob_theirs) < 0.02
