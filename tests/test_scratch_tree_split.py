"""Tests for scratch.tree.split, the best question of 'A decision tree: the best question'.

The reference: scikit-learn's DecisionTreeClassifier(max_depth=1) and
DecisionTreeRegressor(max_depth=1), trees with a single question. Their tree_ object holds
three nodes (0 = all rows, 1 = left, 2 = right): the column (feature), the threshold, the
impurity of each node, the number of rows (n_node_samples) and where missing values go
(missing_go_to_left). Our best_split() must find the same column and threshold, the same
impurity decrease (our gain), the same row counts and the same side for missing values, on
small random tables and on made-up orders shaped like the shop's (with holes).

One detail: scikit-learn's trees store the inputs as 32-bit numbers (np.float32), so its
thresholds are midpoints of values rounded to about 7 digits. The tests round the inputs the
same way first (to float32 and back), so that both sides see the same values.

No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from orbit.models.delivery.synthetic import synthetic_orders
from scratch.tree.split import (
    Split,
    best_split,
    best_split_by_trying_all,
    best_split_of_column,
    entropy,
    gini,
    impurity,
    information_gain,
    variance,
)

FEATURES = ["distance_km", "weight_kg", "promised_days"]

# The page's eight made-up orders, sorted by distance (1 = late).
DISTANCE8 = np.array([80, 150, 230, 400, 520, 700, 1100, 1900], dtype=float)
LATE8 = np.array([0, 0, 0, 1, 0, 1, 1, 0])


def as_float32(X: np.ndarray) -> np.ndarray:
    """The values scikit-learn's trees see: rounded to float32, then back to float64."""
    return np.asarray(X, dtype=np.float32).astype(np.float64)


def sklearn_stump(X, y, criterion="gini", min_samples_leaf=1, regression=False):
    """scikit-learn's one-question tree, as a dict of what the tests compare."""
    cls = DecisionTreeRegressor if regression else DecisionTreeClassifier
    tree = cls(max_depth=1, criterion=criterion, min_samples_leaf=min_samples_leaf, random_state=0)
    t = tree.fit(X, y).tree_
    n = t.n_node_samples
    return {
        "column": int(t.feature[0]),
        "threshold": float(t.threshold[0]),
        "decrease": float(t.impurity[0] - (n[1] * t.impurity[1] + n[2] * t.impurity[2]) / n[0]),
        "n_left": int(n[1]),
        "n_right": int(n[2]),
        "missing_left": bool(t.missing_go_to_left[0]),
        "impurity": float(t.impurity[0]),
        "tree": tree,
    }


def assert_same(ours: Split, sk: dict) -> None:
    """Our split and scikit-learn's: same question, same gain, same rows on each side."""
    assert ours.column == sk["column"]
    assert ours.threshold == pytest.approx(sk["threshold"], rel=1e-12, abs=1e-12)
    assert ours.gain == pytest.approx(sk["decrease"], rel=1e-7, abs=1e-12)
    assert ours.impurity == pytest.approx(sk["impurity"], rel=1e-9)
    assert (ours.n_left, ours.n_right) == (sk["n_left"], sk["n_right"])
    assert ours.missing_left == sk["missing_left"]


def random_table(seed: int, n: int = 300, columns: int = 4, classes: int = 2, holes: float = 0.0):
    """A random table whose labels depend on the first two columns, with optional holes.

    The values are rounded to 2 decimals (many equal values, as in real data) and then to
    float32 (the values scikit-learn sees)."""
    rng = np.random.default_rng(seed)
    X = np.round(rng.normal(size=(n, columns)) * 10, 2)
    score = X[:, 0] + 0.5 * X[:, 1] + rng.normal(scale=8, size=n)
    y = np.digitize(score, np.quantile(score, np.linspace(0, 1, classes + 1)[1:-1]))
    if holes:
        X[rng.random(size=X.shape) < holes] = np.nan
    return as_float32(X), y


def orders_table(seed: int, n: int = 3_000):
    """Made-up orders shaped like the shop's (distance, weight, promised days, a few holes)."""
    orders = synthetic_orders(n=n, seed=seed, holes=0.02)
    return as_float32(orders[FEATURES].to_numpy(dtype=np.float64)), orders[
        "late"
    ].to_numpy().astype(int)


# ------------------------------------------------------------------ impurity by hand


def test_gini_and_entropy_by_hand():
    assert gini([3, 1]) == pytest.approx(0.375)
    assert entropy([3, 1]) == pytest.approx(0.811278, abs=1e-6)
    assert gini([5, 5]) == pytest.approx(0.5)
    assert entropy([5, 5]) == pytest.approx(1.0)
    assert gini([10, 0]) == 0.0
    assert entropy([10, 0]) == 0.0
    assert gini([0, 0]) == 0.0  # an empty group
    assert entropy([1, 1, 1, 1]) == pytest.approx(2.0)  # four equal classes: 2 bits
    assert gini([1, 1, 1, 1]) == pytest.approx(0.75)  # 1 - 1/k


def test_gini_and_entropy_on_many_groups_at_once():
    counts = np.array([[3, 1], [5, 5], [10, 0]])
    np.testing.assert_allclose(gini(counts), [0.375, 0.5, 0.0])
    np.testing.assert_allclose(entropy(counts), [0.811278, 1.0, 0.0], atol=1e-6)


def test_variance_and_impurity():
    assert variance([2, 4, 9]) == pytest.approx(26 / 3)
    assert impurity([0, 0, 0, 1]) == pytest.approx(0.375)
    assert impurity(["a", "a", "a", "b"], "entropy") == pytest.approx(0.811278, abs=1e-6)
    assert impurity([2, 4, 9], "squared_error") == pytest.approx(26 / 3)
    with pytest.raises(ValueError, match="unknown criterion"):
        impurity([0, 1], "accuracy")


def test_impurity_like_scikit_learn_root():
    X, y = random_table(0, classes=3)
    for criterion in ("gini", "entropy"):
        assert impurity(y, criterion) == pytest.approx(sklearn_stump(X, y, criterion)["impurity"])


def test_information_gain_by_hand():
    assert information_gain([0, 0, 1, 1], [True, True, False, False]) == pytest.approx(0.5)
    assert information_gain([0, 0, 1, 1], [True, False, True, False]) == pytest.approx(0.0)
    # The page: distance <= 315 on the eight orders.
    assert information_gain(LATE8, DISTANCE8 <= 315) == pytest.approx(0.16875)
    assert information_gain(LATE8, DISTANCE8 <= 315, "entropy") == pytest.approx(0.347590, abs=1e-6)


# ------------------------------------------------------------------ the page's examples


def test_the_eight_orders_of_the_page():
    s = best_split(DISTANCE8[:, None], LATE8)
    assert (s.column, s.threshold) == (0, 315.0)
    assert s.gain == pytest.approx(0.16875)
    assert (s.counts_left, s.counts_right) == ((3, 0), (2, 3))
    assert s.impurity == pytest.approx(0.46875)
    assert_same(s, sklearn_stump(DISTANCE8[:, None], LATE8))


def test_gini_and_entropy_can_disagree():
    x = np.arange(1, 9, dtype=float)
    y = np.array([0, 0, 0, 0, 1, 0, 0, 1])
    g = best_split_of_column(x, y, "gini")
    e = best_split_of_column(x, y, "entropy")
    assert (g.threshold, g.counts_left, g.counts_right) == (7.5, (6, 1), (0, 1))
    assert (e.threshold, e.counts_left, e.counts_right) == (4.5, (4, 0), (2, 2))
    assert g.threshold == sklearn_stump(x[:, None], y, "gini")["threshold"]
    assert e.threshold == sklearn_stump(x[:, None], y, "entropy")["threshold"]


def test_the_docstring_example():
    X = np.array([[120.0, 2.0], [900.0, 1.0], [300.0, 5.0], [1500.0, 3.0]])
    y = np.array([0, 1, 0, 1])
    s = best_split(X, y)
    assert (s.column, s.threshold, s.gain) == (0, 600.0, 0.5)
    np.testing.assert_array_equal(s.goes_left(X), [True, False, True, False])


# ------------------------------------------------------------------ against scikit-learn


@pytest.mark.parametrize("criterion", ["gini", "entropy", "log_loss"])
@pytest.mark.parametrize("seed", range(6))
def test_like_scikit_learn_without_holes(seed, criterion):
    X, y = random_table(seed, classes=2 + seed % 3)  # 2, 3 or 4 classes
    assert_same(best_split(X, y, criterion), sklearn_stump(X, y, criterion))


@pytest.mark.parametrize("criterion", ["gini", "entropy"])
@pytest.mark.parametrize("seed", range(6))
def test_like_scikit_learn_with_holes(seed, criterion):
    X, y = random_table(seed, holes=0.1)
    assert_same(best_split(X, y, criterion), sklearn_stump(X, y, criterion))


@pytest.mark.parametrize("seed", range(4))
def test_each_column_like_scikit_learn_with_holes(seed):
    X, y = random_table(seed + 10, holes=0.15)
    for j in range(X.shape[1]):
        ours = best_split_of_column(X[:, j], y, column=0)
        assert_same(ours, sklearn_stump(X[:, [j]], y))


@pytest.mark.parametrize("criterion", ["gini", "entropy"])
@pytest.mark.parametrize("seed", range(3))
def test_like_scikit_learn_on_made_up_orders(seed, criterion):
    X, y = orders_table(seed)
    assert np.isnan(X).any()  # the holes are there
    assert_same(best_split(X, y, criterion), sklearn_stump(X, y, criterion))


@pytest.mark.parametrize("min_samples_leaf", [1, 5, 40])
def test_min_samples_leaf_like_scikit_learn(min_samples_leaf):
    X, y = random_table(3, holes=0.05)
    ours = best_split(X, y, min_samples_leaf=min_samples_leaf)
    assert min(ours.n_left, ours.n_right) >= min_samples_leaf
    assert_same(ours, sklearn_stump(X, y, min_samples_leaf=min_samples_leaf))


@pytest.mark.parametrize("seed", range(4))
def test_regression_like_scikit_learn(seed):
    rng = np.random.default_rng(seed)
    X, _ = random_table(seed, holes=0.05 * (seed % 2))
    target = np.round(np.nan_to_num(X[:, 0]) * 0.3 + rng.normal(size=len(X)), 1)
    ours = best_split(X, target, "squared_error")
    assert_same(ours, sklearn_stump(X, target, "squared_error", regression=True))
    assert ours.counts_left == ()  # no classes in a regression split


def test_rows_go_where_scikit_learn_sends_them():
    """goes_left() splits the rows as the fitted stump does, holes included, also on new rows."""
    X, y = orders_table(5)
    ours = best_split(X, y)
    tree = sklearn_stump(X, y)["tree"]
    new = as_float32(
        synthetic_orders(n=1_000, seed=99, holes=0.05)[FEATURES].to_numpy(dtype=np.float64)
    )
    for rows in (X, new):
        np.testing.assert_array_equal(ours.goes_left(rows), tree.apply(rows) == 1)  # leaf 1 = left


def test_a_new_hole_goes_to_the_bigger_side_when_training_had_none():
    rng = np.random.default_rng(7)
    x = np.round(rng.normal(size=200), 2)
    y = (x + rng.normal(scale=0.5, size=200) > 0.8).astype(int)
    ours = best_split(x[:, None], y)
    sk = sklearn_stump(as_float32(x[:, None]), y)
    assert ours.missing_left == (ours.n_left > ours.n_right) == sk["missing_left"]
    assert ours.goes_left(np.array([[np.nan]]))[0] == ours.missing_left


def test_the_present_or_missing_question():
    """When only the holes carry the signal, the best question is 'is the value present?'."""
    x = np.array([1.0, 1.0, 1.0, 1.0, np.nan, np.nan])
    y = np.array([0, 0, 0, 0, 1, 1])
    s = best_split_of_column(x, y)
    assert s.threshold == np.inf and not s.missing_left
    assert (s.counts_left, s.counts_right) == ((4, 0), (0, 2))
    assert_same(s, sklearn_stump(x[:, None], y))


# ------------------------------------------------------------------ the slow way and edge cases


@pytest.mark.parametrize("criterion", ["gini", "entropy"])
@pytest.mark.parametrize("seed", range(4))
def test_slow_way_finds_the_same_question(seed, criterion):
    X, y = random_table(seed, n=200)
    for j in range(X.shape[1]):
        threshold, gain = best_split_by_trying_all(X[:, j], y, criterion)
        fast = best_split_of_column(X[:, j], y, criterion)
        assert fast.threshold == threshold
        assert fast.gain == pytest.approx(gain, abs=1e-12)


def test_no_question_possible():
    assert best_split_of_column(np.array([3.0, 3.0, 3.0]), np.array([0, 1, 0])) is None
    assert best_split_of_column(np.array([np.nan, np.nan]), np.array([0, 1])) is None
    assert best_split(np.ones((4, 2)), np.array([0, 1, 0, 1])) is None
    assert best_split(np.arange(4.0)[:, None], np.array([0, 1, 0, 1]), min_samples_leaf=3) is None


def test_a_pure_group_has_no_gain():
    s = best_split(np.arange(6.0)[:, None], np.zeros(6, dtype=int))
    assert s.gain == 0.0 and s.impurity == 0.0


def test_bad_input_stops_with_a_clear_error():
    with pytest.raises(ValueError, match="one row per label"):
        best_split(np.arange(4.0), np.array([0, 1, 0, 1]))
    with pytest.raises(ValueError, match="unknown criterion"):
        best_split(np.ones((2, 1)), np.array([0, 1]), "accuracy")


def test_describe_reads_like_a_question():
    s = best_split(DISTANCE8[:, None], LATE8)
    assert s.describe(["distance_km"]).startswith(
        "distance_km <= 315 (gain 0.16875; 3 left | 5 right"
    )
