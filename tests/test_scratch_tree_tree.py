"""Tests for scratch.tree.tree, the whole tree of 'Grow the tree, then stop it'.

The reference: scikit-learn's DecisionTreeClassifier and DecisionTreeRegressor. Their tree_
object stores a grown tree as arrays in preorder (root 0, then the left branch, then the right
branch), the same layout as our Nodes, so the two trees can be compared node by node: the
column, the threshold, the number of rows and the impurity of every node, the leaves, the
predictions, the leaf each row lands in (apply), and the cost-complexity pruning path.

Two details make an exact comparison possible:
- scikit-learn's trees store the inputs as float32 (about 7 digits); the tests round the
  inputs the same way first (as_float32), so that both sides see the same values.
- Ties. When two questions give exactly the same gain at a node, scikit-learn may pick the
  other one: it visits the columns in a random order, and it compares a shortcut of the gain
  whose last digit can round the other way. Ties are common deep in a tree (a node of 2 rows:
  every column that separates them makes both sides pure) and with classes (gains are made of
  whole counts, so two different cuts can give the same counts). So compare_trees() walks
  both trees together and, where the questions differ, checks that the two gains are equal (a
  tie, not a mistake) and stops comparing below that node. Where no tie was met, the trees and
  their predictions must be identical; with big nodes (brakes) no tie happens on these data.
- The pruning procedure is also tested on scikit-learn's own grown tree, copied into our
  Nodes (nodes_from_sklearn), so that ties in growing cannot hide a mistake in pruning.

No test needs a graphics card, a model or a database.
"""

import numpy as np
import pytest
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from orbit.models.delivery.synthetic import synthetic_orders
from scratch.tree.tree import LEAF, ClassificationTree, DecisionTree, Nodes, RegressionTree

FEATURES = ["distance_km", "weight_kg", "promised_days"]

# The eight made-up orders of the page (and of 'A decision tree: the best question').
DISTANCE8 = np.array([[80.0], [150.0], [230.0], [400.0], [520.0], [700.0], [1100.0], [1900.0]])
LATE8 = np.array([0, 0, 0, 1, 0, 1, 1, 0])

# The brakes tried in the comparisons, with scikit-learn's names.
BRAKES = [
    {},
    {"max_depth": 3},
    {"min_samples_split": 30},
    {"min_samples_leaf": 10},
    {"min_impurity_decrease": 0.005},
    {"max_depth": 6, "min_samples_leaf": 3},
]


def as_float32(X) -> np.ndarray:
    """The values scikit-learn's trees see: rounded to float32, then back to float64."""
    return np.asarray(X, dtype=np.float32).astype(np.float64)


def one_column(seed: int, n: int = 300, holes: float = 0.0):
    """A random column, a 0/1 label that depends on it with noise, and a number."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    y = (x + rng.normal(scale=1.0, size=n) > 0.3).astype(int)
    target = 2.0 * np.sin(x) + rng.normal(scale=0.5, size=n)
    if holes:
        x[rng.uniform(size=n) < holes] = np.nan
    return as_float32(x[:, None]), y, target


def three_columns(seed: int, n: int = 300):
    """Three random columns, a 0/1 label and a number that depend on the first two."""
    rng = np.random.default_rng(seed)
    X = as_float32(rng.normal(size=(n, 3)))
    y = (X[:, 0] - 0.5 * X[:, 1] + rng.normal(size=n) > 0).astype(int)
    target = 2.0 * X[:, 0] + X[:, 1] ** 2 + rng.normal(scale=0.5, size=n)
    return X, y, target


def sklearn_tree(regression: bool, **settings):
    """scikit-learn's tree with the same settings (random_state fixes its order of columns)."""
    cls = DecisionTreeRegressor if regression else DecisionTreeClassifier
    return cls(random_state=0, **settings)


def gain_at(left, right, n_samples, impurity, t) -> float:
    """The unweighted gain of the question at node t: impurity - weighted impurity of the sides."""
    a, b = left[t], right[t]
    return impurity[t] - (n_samples[a] * impurity[a] + n_samples[b] * impurity[b]) / n_samples[t]


def compare_trees(ours, theirs, t: int = 0, s: int = 0, ties: list | None = None) -> list:
    """Walk our tree (node t) and scikit-learn's (node s) together; return the ties met.

    Every node pair must have the same rows and impurity, and be a leaf on both sides or on
    neither. Where the questions differ, the gains must be equal (a tie); the walk stops there.
    """
    ties = [] if ties is None else ties
    n, sk = ours.nodes_, theirs.tree_
    assert n.n_samples[t] == sk.n_node_samples[s]
    assert n.impurity[t] == pytest.approx(sk.impurity[s], rel=1e-9, abs=1e-12)
    our_leaf, their_leaf = n.left[t] == LEAF, sk.children_left[s] == -1
    assert our_leaf == their_leaf
    if our_leaf:
        assert n.value[t] == pytest.approx(sk.value[s].ravel(), rel=1e-12, abs=1e-12)
        return ties
    same = n.column[t] == sk.feature[s] and n.threshold[t] == pytest.approx(sk.threshold[s])
    if not same:
        ours_gain = gain_at(n.left, n.right, n.n_samples, n.impurity, t)
        their_gain = gain_at(sk.children_left, sk.children_right, sk.n_node_samples, sk.impurity, s)
        assert ours_gain == pytest.approx(their_gain, rel=1e-9, abs=1e-12)
        ties.append(int(n.n_samples[t]))
        return ties
    assert bool(n.missing_left[t]) == bool(sk.missing_go_to_left[s])
    compare_trees(ours, theirs, int(n.left[t]), int(sk.children_left[s]), ties)
    compare_trees(ours, theirs, int(n.right[t]), int(sk.children_right[s]), ties)
    return ties


def nodes_from_sklearn(fitted, ours: DecisionTree) -> DecisionTree:
    """Our tree object holding a copy of scikit-learn's grown tree (its tree_ arrays)."""
    sk = fitted.tree_
    leaf = sk.children_left == -1
    depth = np.zeros(sk.node_count, dtype=np.int64)
    for t in range(sk.node_count):  # preorder: a parent always comes before its children
        if not leaf[t]:
            depth[sk.children_left[t]] = depth[sk.children_right[t]] = depth[t] + 1
    ours.nodes_ = Nodes(
        left=np.where(leaf, LEAF, sk.children_left).astype(np.int64),
        right=np.where(leaf, LEAF, sk.children_right).astype(np.int64),
        column=np.where(leaf, LEAF, sk.feature).astype(np.int64),
        threshold=np.where(leaf, np.nan, sk.threshold),
        missing_left=sk.missing_go_to_left.astype(bool),
        value=sk.value[:, 0].copy(),  # (nodes, 1, classes) -> (nodes, classes)
        impurity=sk.impurity.copy(),
        n_samples=sk.n_node_samples.astype(np.int64),
        depth=depth,
    )
    ours.n_rows_ = int(sk.n_node_samples[0])
    ours.n_features_in_ = fitted.n_features_in_
    if hasattr(fitted, "classes_"):
        ours.classes_ = fitted.classes_
    return ours


# --- the page's small example ------------------------------------------------------------------


def test_the_eight_orders_grow_into_five_pure_leaves():
    tree = ClassificationTree().fit(DISTANCE8, LATE8)
    assert (tree.n_leaves, tree.depth, tree.nodes_.n_nodes) == (5, 4, 9)
    assert tree.nodes_.threshold[0] == 315.0  # the best question of the earlier page
    assert np.array_equal(tree.predict(DISTANCE8), LATE8)  # learned by heart: every row right
    assert tree.predict_proba([[300.0]]).tolist() == [[1.0, 0.0]]
    text = tree.to_text(["distance"])
    assert text.splitlines()[0] == "distance <= 315?  [8 rows, 37.50%]"
    assert "├── yes: leaf  [3 rows, 0.00%]" in text


def test_the_eight_orders_pruning_path_by_hand():
    path = ClassificationTree().cost_complexity_pruning_path(DISTANCE8, LATE8)
    # g of the weakest links, worked on the page: 0.09375, then 0.1125, then 0.16875.
    assert path.alphas == pytest.approx([0.0, 0.09375, 0.1125, 0.16875])
    assert path.impurities == pytest.approx([0.0, 0.1875, 0.3, 0.46875])
    assert path.n_leaves.tolist() == [5, 3, 2, 1]
    sk = DecisionTreeClassifier(random_state=0).cost_complexity_pruning_path(DISTANCE8, LATE8)
    assert path.alphas == pytest.approx(sk.ccp_alphas)
    assert path.impurities == pytest.approx(sk.impurities)


def test_the_docstring_example():
    tree = ClassificationTree().fit(DISTANCE8, LATE8)
    small = ClassificationTree(max_depth=1).fit(DISTANCE8, LATE8)
    assert (small.n_leaves, small.depth) == (2, 1)
    path = tree.cost_complexity_pruning_path(DISTANCE8, LATE8)
    assert tree.pruned(path.alphas[1]).n_leaves == 3


# --- the same trees as scikit-learn, up to exact ties -----------------------------------------


def check_same_predictions(ours, theirs, new: np.ndarray, ties: list) -> None:
    """Where no tie was met, the two trees are the same: same predictions and leaves."""
    if ties:
        return
    if ours.is_classifier:
        assert np.array_equal(ours.predict_proba(new), theirs.predict_proba(new))
    assert ours.predict(new) == pytest.approx(theirs.predict(new), rel=1e-12)
    assert np.array_equal(ours.apply(new), theirs.apply(new))  # same numbering: preorder
    assert (ours.n_leaves, ours.depth) == (theirs.get_n_leaves(), theirs.get_depth())


@pytest.mark.parametrize("brakes", BRAKES)
@pytest.mark.parametrize("criterion", ["gini", "entropy", "squared_error"])
@pytest.mark.parametrize("seed", range(4))
def test_one_column_like_scikit_learn(seed, criterion, brakes):
    X, y, target = one_column(seed)
    regression = criterion == "squared_error"
    if regression and "min_impurity_decrease" in brakes:
        brakes = {"min_impurity_decrease": 0.02}  # the variance of a number is larger
    labels = target if regression else y
    ours = DecisionTree(criterion, **brakes).fit(X, labels)
    theirs = sklearn_tree(regression, criterion=criterion, **brakes).fit(X, labels)
    ties = compare_trees(ours, theirs)
    new = as_float32(np.random.default_rng(seed + 100).normal(size=(500, 1)))
    check_same_predictions(ours, theirs, new, ties)
    if brakes in ({"max_depth": 3}, {"min_samples_split": 30}, {"min_samples_leaf": 10}):
        assert ties == []  # big nodes: no tie on these data


@pytest.mark.parametrize("seed", range(4))
def test_missing_values_like_scikit_learn(seed):
    X, y, target = one_column(seed, holes=0.1)
    new = as_float32(np.random.default_rng(seed).normal(size=(300, 1)))
    new[::7] = np.nan  # new rows with holes follow each node's missing side
    for ours, theirs, labels in (
        (ClassificationTree(max_depth=5), sklearn_tree(False, max_depth=5), y),
        (RegressionTree(min_samples_leaf=5), sklearn_tree(True, min_samples_leaf=5), target),
    ):
        ours.fit(X, labels)
        theirs.fit(X, labels)
        check_same_predictions(ours, theirs, new, compare_trees(ours, theirs))


@pytest.mark.parametrize("brakes", BRAKES)
@pytest.mark.parametrize("regression", [False, True])
@pytest.mark.parametrize("seed", range(5))
def test_three_columns_like_scikit_learn(seed, regression, brakes):
    X, y, target = three_columns(seed)
    labels = target if regression else y
    if regression and "min_impurity_decrease" in brakes:
        brakes = {"min_impurity_decrease": 0.02}
    ours = DecisionTree("squared_error" if regression else "gini", **brakes).fit(X, labels)
    theirs = sklearn_tree(regression, **brakes).fit(X, labels)
    ties = compare_trees(ours, theirs)  # any difference must be an exact tie
    new = as_float32(np.random.default_rng(seed + 100).normal(size=(500, 3)))
    check_same_predictions(ours, theirs, new, ties)
    if not brakes:  # a full tree learns its training rows by heart, whatever the ties
        assert ours.predict(X) == pytest.approx(theirs.predict(X))


@pytest.mark.parametrize("seed", range(3))
def test_made_up_orders_with_holes(seed):
    orders = synthetic_orders(n=3_000, seed=seed, holes=0.02)
    X, y = as_float32(orders[FEATURES].to_numpy(dtype=np.float64)), orders["late"].to_numpy()
    for brakes in ({"max_depth": 3}, {"min_samples_leaf": 300}, {"min_impurity_decrease": 5e-4}):
        ours = ClassificationTree(**brakes).fit(X, y)
        theirs = sklearn_tree(False, **brakes).fit(X, y)
        ties = compare_trees(ours, theirs)
        if "min_impurity_decrease" not in brakes:
            assert ties == []  # big nodes: no tie here
        check_same_predictions(ours, theirs, X, ties)


def test_three_classes():
    rng = np.random.default_rng(7)
    X = as_float32(rng.normal(size=(400, 1)))
    y = np.digitize(X[:, 0] + rng.normal(scale=0.5, size=400), [-0.5, 0.5])  # 0, 1 or 2
    labels = np.array(["early", "late", "on time"])[y]  # text labels, sorted alphabetically
    ours = ClassificationTree(max_depth=3).fit(X, labels)
    theirs = sklearn_tree(False, max_depth=3).fit(X, labels)
    assert ours.classes_.tolist() == theirs.classes_.tolist()
    assert compare_trees(ours, theirs) == []
    assert np.array_equal(ours.predict_proba(X), theirs.predict_proba(X))
    assert np.array_equal(ours.predict(X), theirs.predict(X))


# --- cost-complexity pruning ------------------------------------------------------------------


@pytest.mark.parametrize("criterion", ["gini", "entropy", "squared_error"])
@pytest.mark.parametrize("seed", range(4))
def test_pruning_path_on_scikit_learns_own_tree(seed, criterion):
    # The pruning alone: scikit-learn grows the full tree, we copy it and compute the path.
    X, y, target = three_columns(seed)
    regression = criterion == "squared_error"
    labels = target if regression else y
    fitted = sklearn_tree(regression, criterion=criterion).fit(X, labels)
    ours = nodes_from_sklearn(fitted, DecisionTree(criterion)).pruning_path()
    theirs = fitted.cost_complexity_pruning_path(X, labels)
    assert len(ours.alphas) == len(theirs.ccp_alphas)
    assert ours.alphas == pytest.approx(theirs.ccp_alphas, rel=1e-9, abs=1e-15)
    assert ours.impurities == pytest.approx(theirs.impurities, rel=1e-9, abs=1e-15)
    assert ours.n_leaves[0] == fitted.get_n_leaves() and ours.n_leaves[-1] == 1


@pytest.mark.parametrize("regression", [False, True])
@pytest.mark.parametrize("seed", range(3))
def test_pruned_like_scikit_learn_ccp_alpha(seed, regression):
    X, y, target = three_columns(seed)
    labels = target if regression else y
    criterion = "squared_error" if regression else "gini"
    fitted = sklearn_tree(regression).fit(X, labels)
    full = nodes_from_sklearn(fitted, DecisionTree(criterion))
    path = full.pruning_path()
    new = as_float32(np.random.default_rng(seed).normal(size=(300, 3)))
    # On alphas of the path and halfway between two of them: the same subtree.
    alphas = np.r_[path.alphas[1:-1:3], (path.alphas[1:] + path.alphas[:-1])[::4] / 2]
    for alpha in alphas:
        ours = full.pruned(alpha)
        theirs = sklearn_tree(regression, ccp_alpha=alpha).fit(X, labels)
        assert compare_trees(ours, theirs) == []
        check_same_predictions(ours, theirs, new, [])


@pytest.mark.parametrize("seed", range(4))
def test_our_own_path_like_scikit_learn(seed):
    # Grown by us and by scikit-learn: with one column and a number to predict, the full trees
    # meet no tie here, so the two paths are the same.
    X, _, target = one_column(seed)
    ours = RegressionTree().cost_complexity_pruning_path(X, target)
    theirs = sklearn_tree(True).cost_complexity_pruning_path(X, target)
    assert ours.alphas == pytest.approx(theirs.ccp_alphas, rel=1e-6, abs=1e-12)
    assert ours.impurities == pytest.approx(theirs.impurities, rel=1e-9, abs=1e-12)
    pruned = RegressionTree(ccp_alpha=float(ours.alphas[len(ours.alphas) // 2])).fit(X, target)
    assert pruned.n_leaves == ours.n_leaves[len(ours.alphas) // 2]


def test_each_cut_raises_the_impurity_by_alpha_per_leaf_removed():
    # Along the path, each cut removes leaves and raises the summed impurity by g x leaves.
    X, y, _ = one_column(3)
    path = ClassificationTree().cost_complexity_pruning_path(X, y)
    raised = np.diff(path.impurities)
    removed = -np.diff(path.n_leaves)
    assert raised == pytest.approx(path.alphas[1:] * removed, rel=1e-9, abs=1e-15)
    assert np.all(np.diff(path.alphas) >= -1e-15)  # the weakest links get stronger


# --- the brakes, one by one -------------------------------------------------------------------


def test_each_brake_does_what_it_says():
    X, y, _ = three_columns(11, n=600)
    full = ClassificationTree().fit(X, y)
    assert np.array_equal(full.predict(X), y)  # no duplicates here: every row learned
    assert ClassificationTree(max_depth=2).fit(X, y).depth <= 2
    leafy = ClassificationTree(min_samples_leaf=25).fit(X, y).nodes_
    assert leafy.n_samples[leafy.is_leaf].min() >= 25
    split = ClassificationTree(min_samples_split=100).fit(X, y).nodes_
    assert split.n_samples[~split.is_leaf].min() >= 100
    assert ClassificationTree(max_depth=0).fit(X, y).n_leaves == 1  # the root only
    weighted = ClassificationTree(min_impurity_decrease=0.01).fit(X, y)
    n = weighted.nodes_
    for t in np.flatnonzero(~n.is_leaf):  # every kept question gains at least 0.01, weighted
        share = n.n_samples[t] / len(y)
        assert share * gain_at(n.left, n.right, n.n_samples, n.impurity, t) >= 0.01 - 1e-12
    assert weighted.n_leaves < full.n_leaves


def test_nodes_are_numbered_in_preorder():
    X, y, _ = three_columns(2)
    nodes = ClassificationTree(max_depth=5).fit(X, y).nodes_
    inner = np.flatnonzero(~nodes.is_leaf)
    assert np.array_equal(nodes.left[inner], inner + 1)  # the left child comes right after
    end = nodes.subtree_end()
    assert np.array_equal(nodes.right[inner], end[nodes.left[inner]])  # then the right branch
    assert end[0] == nodes.n_nodes
    assert nodes.parent()[0] == -1


# --- edge cases -------------------------------------------------------------------------------


def test_a_pure_or_constant_table_gives_a_single_leaf():
    X = np.ones((10, 2))
    assert ClassificationTree().fit(X, np.arange(10) % 2).n_leaves == 1  # nothing to ask
    assert ClassificationTree().fit(np.arange(10.0)[:, None], np.zeros(10)).n_leaves == 1
    reg = RegressionTree().fit(X, np.arange(10.0))
    assert reg.predict([[1.0, 1.0]]) == pytest.approx([4.5])
    assert reg.pruning_path().alphas.tolist() == [0.0]


def test_bad_input_and_settings_stop_with_a_clear_error():
    with pytest.raises(ValueError):
        DecisionTree(criterion="mse")
    with pytest.raises(ValueError):
        ClassificationTree(min_samples_leaf=0)
    with pytest.raises(ValueError):
        RegressionTree(criterion="gini")
    with pytest.raises(RuntimeError):
        ClassificationTree().predict([[1.0]])
    tree = ClassificationTree().fit(DISTANCE8, LATE8)
    with pytest.raises(ValueError):
        tree.predict([[1.0, 2.0]])
    with pytest.raises(TypeError):
        RegressionTree().fit(DISTANCE8, LATE8.astype(float)).predict_proba(DISTANCE8)


def test_to_text_summarizes_deep_branches():
    X, _, target = three_columns(1)
    tree = RegressionTree(max_depth=4).fit(X, target)
    text = tree.to_text(["a", "b", "c"], max_depth=1, unit="days")
    lines = text.splitlines()
    assert lines[0].startswith(("a <= ", "b <= ", "c <= ")) and "mean" in lines[0]
    assert "days" in lines[0] and "nodes below" in text
    assert len(lines) == 3  # the root and its two children, each summarized
