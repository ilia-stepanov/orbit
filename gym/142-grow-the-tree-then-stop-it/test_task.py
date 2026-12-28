"""Tests for your task of 'Grow the tree, then stop it'.

Run: uv run pytest gym/142-grow-the-tree-then-stop-it

What the tests check:
    1. should_stop() applies each brake (depth, too few rows to split, too few rows for two
       leaves, a pure node) and nothing else.
    2. grow() builds the page's tree on the eight orders: 5 leaves, depth 4, every training
       order right; and the brakes change it as they should.
    3. predict_proba_one() gives the page's answer (300 km -> 0.0) and the same probabilities
       as scikit-learn's DecisionTreeClassifier with the same settings, on random data with
       one input column (with one column, the two trees cannot differ by a tie).
    4. link_strength() gives the page's weakest links (0.09375 first), and pruning_alphas()
       the same alphas as scikit-learn's cost_complexity_pruning_path, on scikit-learn's own
       grown tree copied into Node objects.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs
                  them; a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    scikit-learn  the well-known library of ready-made models, the reference here
    float32       a number with about 7 digits; scikit-learn's trees store the inputs this
                  way, so the tests round the inputs to it first, for both sides
    approx        pytest.approx: equal up to tiny rounding differences
    parametrize   runs one test once for each value in a list (here: random seeds)
"""

import numpy as np
import pytest
from sklearn.tree import DecisionTreeClassifier
from task import (
    Brakes,
    Node,
    Split,
    depth_of,
    grow,
    leaves,
    link_strength,
    predict_proba,
    predict_proba_one,
    pruning_alphas,
    should_stop,
)

X8 = np.array([[80.0], [150.0], [230.0], [400.0], [520.0], [700.0], [1100.0], [1900.0]])
Y8 = np.array([0, 0, 0, 1, 0, 1, 1, 0])


def one_column(seed: int, n: int = 300):
    """One random input column (rounded to float32) and a 0/1 label that depends on it."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    y = (x + rng.normal(size=n) > 0.3).astype(int)
    return np.asarray(x[:, None], dtype=np.float32).astype(np.float64), y


def test_should_stop_each_brake():
    free = Brakes()
    assert not should_stop(40, 2, 0.3, free)
    assert should_stop(40, 2, 0.3, Brakes(max_depth=2))  # at the deepest allowed level
    assert not should_stop(40, 1, 0.3, Brakes(max_depth=2))
    assert should_stop(9, 0, 0.3, Brakes(min_samples_split=10))  # too few rows to ask
    assert not should_stop(10, 0, 0.3, Brakes(min_samples_split=10))
    assert should_stop(19, 0, 0.3, Brakes(min_samples_leaf=10))  # cannot leave 10 on each side
    assert not should_stop(20, 0, 0.3, Brakes(min_samples_leaf=10))
    assert should_stop(40, 0, 0.0, free)  # pure: nothing to clean
    assert should_stop(1, 0, 0.0, free)


def test_the_eight_orders():
    tree = grow(X8, Y8, Brakes())
    assert len(leaves(tree)) == 5 and depth_of(tree) == 4
    assert tree.split.threshold == 315.0
    assert predict_proba(tree, X8).tolist() == Y8.tolist()  # learned by heart
    assert predict_proba_one(tree, np.array([300.0])) == 0.0
    assert predict_proba_one(tree, np.array([2000.0])) == 0.0  # the far on-time order's leaf
    assert predict_proba_one(tree, np.array([650.0])) == 1.0


def test_the_brakes_change_the_tree():
    assert len(leaves(grow(X8, Y8, Brakes(max_depth=1)))) == 2
    assert len(leaves(grow(X8, Y8, Brakes(max_depth=0)))) == 1
    tree = grow(X8, Y8, Brakes(min_samples_leaf=2))
    assert min(leaf.n for leaf in leaves(tree)) >= 2
    assert len(leaves(grow(X8, Y8, Brakes(min_samples_split=6)))) == 2  # only the root asks


@pytest.mark.parametrize(
    "brakes",
    [Brakes(), Brakes(max_depth=3), Brakes(min_samples_leaf=10), Brakes(min_samples_split=40)],
)
@pytest.mark.parametrize("seed", range(3))
def test_like_scikit_learn(seed, brakes):
    X, y = one_column(seed)
    tree = grow(X, y, brakes)
    sk = DecisionTreeClassifier(
        max_depth=brakes.max_depth,
        min_samples_split=brakes.min_samples_split,
        min_samples_leaf=brakes.min_samples_leaf,
        random_state=0,
    ).fit(X, y)
    new = np.asarray(np.random.default_rng(seed + 50).normal(size=(200, 1)), dtype=np.float32)
    new = new.astype(np.float64)
    assert len(leaves(tree)) == sk.get_n_leaves()
    assert predict_proba(tree, new) == pytest.approx(sk.predict_proba(new)[:, 1])


def test_the_first_weakest_link_of_the_page():
    tree = grow(X8, Y8, Brakes())
    node = tree.right.left  # "distance <= 610?": 4 rows (3 late), 3 leaves below it
    assert link_strength(node, 8) == pytest.approx(0.09375)  # (4/8 x 0.375 - 0) / (3 - 1)
    assert link_strength(node.left, 8) == pytest.approx(0.125)  # "<= 460?": (2/8 x 0.5) / 1
    assert link_strength(tree.right, 8) == pytest.approx(0.1)  # "<= 1500?": (5/8 x 0.48) / 3
    assert link_strength(tree, 8) == pytest.approx(0.46875 / 4)


def from_sklearn(fitted, t: int = 0, depth: int = 0) -> Node:
    """scikit-learn's grown tree copied into your Node objects (to test the pruning alone)."""
    sk = fitted.tree_
    node = Node(float(sk.value[t, 0, 1]), int(sk.n_node_samples[t]), float(sk.impurity[t]), depth)
    if sk.children_left[t] != -1:
        a, b = sk.children_left[t], sk.children_right[t]
        n_left, n_right = int(sk.n_node_samples[a]), int(sk.n_node_samples[b])
        node.split = Split(
            int(sk.feature[t]),
            float(sk.threshold[t]),
            0.0,
            n_left,
            n_right,
            bool(sk.missing_go_to_left[t]),
            node.impurity,
            float(sk.impurity[a]),
            float(sk.impurity[b]),
        )
        node.left = from_sklearn(fitted, a, depth + 1)
        node.right = from_sklearn(fitted, b, depth + 1)
    return node


@pytest.mark.parametrize("seed", range(4))
def test_pruning_alphas_like_scikit_learn(seed):
    # scikit-learn grows the tree; your link_strength() prunes it. (Growing it with your
    # grow() could give another tree when two questions tie exactly in gain.)
    X, y = one_column(seed, n=200)
    fitted = DecisionTreeClassifier(random_state=0).fit(X, y)
    ours = pruning_alphas(from_sklearn(fitted))
    theirs = fitted.cost_complexity_pruning_path(X, y)
    assert ours == pytest.approx(theirs.ccp_alphas.tolist(), rel=1e-9, abs=1e-15)
    assert pruning_alphas(grow(X8, Y8, Brakes())) == pytest.approx([0.0, 0.09375, 0.1125, 0.16875])
