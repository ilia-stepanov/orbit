"""A whole decision tree, by hand: grow it, stop it, prune it ('Grow the tree, then stop it').

'A decision tree: the best question' wrote the part that finds the single best yes/no question
for a group of rows (split.py). This file asks that question again and again: the root's
question splits the rows in two, each side gets its own best question, and so on, until a
rule says "stop" and the group becomes a LEAF that predicts. A tree for a class (late or on
time) predicts the share of each class among the training rows of its leaf; a tree for a
number (the days a delivery takes) predicts their mean.

Use it from Python:

    import numpy as np
    from scratch.tree.tree import ClassificationTree, RegressionTree

    X = np.array([[80.0], [150.0], [230.0], [400.0], [520.0], [700.0], [1100.0], [1900.0]])
    y = np.array([0, 0, 0, 1, 0, 1, 1, 0])          # 1 = late
    tree = ClassificationTree().fit(X, y)           # no brakes: grows until every leaf is pure
    print(tree.n_leaves, tree.depth)                # 5 4
    print(tree.to_text(["distance"]))               # the questions, drawn as a tree
    print(tree.predict_proba([[300.0]]))            # [[1. 0.]]: the leaf of the 3 near orders

    small = ClassificationTree(max_depth=1).fit(X, y)     # a brake: one question only
    path = tree.cost_complexity_pruning_path(X, y)        # the alphas of the weakest links
    pruned = tree.pruned(path.alphas[1])                  # cut the first weakest link

What this file does:
    1. Nodes: the tree stored as a few NumPy arrays with one entry per node (the layout of
       scikit-learn's tree_), numbered in preorder: the root is 0, then its whole left side,
       then its whole right side. Why arrays and not one small object per node: see Nodes.
    2. DecisionTree.fit() grows the tree by RECURSION: _grow() makes a node, asks
       split.best_split() for its question, and calls itself on the rows of each side.
    3. The brakes (stopping rules) decide where it stops, the same four as scikit-learn:
       max_depth, min_samples_split, min_samples_leaf, min_impurity_decrease.
    4. apply() sends every row down the tree at once (one level per step, for all rows
       together) and returns its leaf; predict_proba() and predict() read the leaf.
    5. n_leaves, depth and to_text() describe the tree; to_text() draws it as text.
    6. Cost-complexity pruning (CART's "weakest link", scikit-learn's ccp_alpha): grow the
       full tree, then cut, again and again, the branch that buys the least impurity per
       leaf it adds. cost_complexity_pruning_path() lists the alphas where a cut happens;
       pruned(alpha) returns the tree for one alpha, chosen on validation rows.
    7. ClassificationTree and RegressionTree are DecisionTree with the right default
       criterion ("gini" and "squared_error").

Words used below:
    node, root, leaf   a place in the tree; the root sees all rows; a leaf asks nothing and
                       predicts from the training rows that ended there
    depth              the number of questions from the root to a node (root = 0); the depth
                       of a tree is that of its deepest leaf
    recursion          a function that calls itself on a smaller input, here on the rows of
                       one side; it stops at the BASE CASE, a leaf
    preorder           the order "node, then its left side, then its right side": every
                       subtree is one unbroken stretch of the node numbers
    impurity           how mixed a group is (split.py): Gini or entropy for classes, the
                       variance for a number ("squared_error")
    gain               the impurity decrease of a question (split.py)
    weighted gain      the gain times the node's share of all training rows, n_node / n: the
                       number min_impurity_decrease is compared with (as in scikit-learn)
    R(t)               the cost of node t as a leaf: n_t / n x impurity(t)
    R(T_t)             the cost of the branch below t: the sum of R over its leaves
    alpha              the price of one leaf in cost-complexity pruning:
                       cost(T) = sum of R over the leaves of T + alpha x (number of leaves)
    NaN                a missing value; split.py tries it on both sides, as scikit-learn

The rule of scratch: NumPy only. tests/test_scratch_tree_tree.py compares the trees with
scikit-learn's DecisionTreeClassifier and DecisionTreeRegressor: the same nodes, thresholds,
leaves and predictions with the same settings, and the same pruning path.
"""

from dataclasses import dataclass

import numpy as np

from scratch.tree.split import (
    CLASSIFICATION_CRITERIA,
    REGRESSION_CRITERIA,
    Split,
    best_split,
    entropy,
    gini,
)

# scikit-learn compares with a tiny tolerance: a node whose impurity is at most EPSILON is
# pure, and a split is kept when gain + EPSILON >= min_impurity_decrease. EPSILON is the gap
# between 1.0 and the next float64 number, about 2.2e-16 (rounding errors are of that size).
EPSILON = float(np.finfo(np.float64).eps)

LEAF = -1  # the child number and column number written for a leaf (scikit-learn uses -1 and -2)


# ---------------------------------------------------------------------------------------------
# 1. The tree as arrays
# ---------------------------------------------------------------------------------------------


@dataclass
class Nodes:
    """A grown tree: parallel arrays, entry i describes node i (numbered in preorder).

    Fields (n = the number of nodes, k = classes, or 1 for a number):
        left, right     the numbers of the two children; LEAF (-1) for a leaf
        column          the column the node asks about; LEAF for a leaf
        threshold       the question "value <= threshold?"; NaN for a leaf
        missing_left    where a missing value goes at this node (True = left)
        value           (n, k): what the node would predict as a leaf: the class shares of
                        its training rows, or [their mean]
        impurity        the impurity of the node's training rows
        n_samples       the number of training rows that reached the node
        depth           the number of questions above the node (root = 0)

    Why arrays rather than one small object per node (the gym task uses objects, which are
    easier to read):
        - predicting is fast: all rows go down one level per NumPy step, with no Python call
          per row and per node (apply());
        - a whole tree is eight arrays: easy to copy, save, and compare field by field with
          scikit-learn's tree_, which stores exactly these arrays in the same preorder;
        - preorder makes every branch one stretch of numbers, [t, end[t]): pruning a branch
          is one slice, and so is "every node below t";
        - the forest of 'A forest of random trees' keeps a list of such trees, and boosting
          ('Boosting on stumps', 'Gradient boosting for any loss') can overwrite the leaf
          values in `value` after apply() has told it which rows reached each leaf.
    Growing still uses recursion: the arrays are filled as the recursion visits the nodes.
    """

    left: np.ndarray
    right: np.ndarray
    column: np.ndarray
    threshold: np.ndarray
    missing_left: np.ndarray
    value: np.ndarray
    impurity: np.ndarray
    n_samples: np.ndarray
    depth: np.ndarray

    @property
    def n_nodes(self) -> int:
        """The number of nodes, questions and leaves together."""
        return len(self.left)

    @property
    def is_leaf(self) -> np.ndarray:
        """True for every node without children."""
        return self.left == LEAF

    def subtree_end(self) -> np.ndarray:
        """end[t]: one past the last node below t, so the branch of t is the nodes t ... end[t] - 1.

        In preorder, the right child's branch comes last, so end[t] = end[right[t]], and a
        leaf ends right after itself. Walking from the last node back fills it in one pass.
        """
        end = np.arange(1, self.n_nodes + 1)
        for t in range(self.n_nodes - 1, -1, -1):
            if self.left[t] != LEAF:
                end[t] = end[self.right[t]]
        return end

    def parent(self) -> np.ndarray:
        """parent[t]: the node above t; -1 for the root."""
        parent = np.full(self.n_nodes, -1)
        inner = np.flatnonzero(~self.is_leaf)
        parent[self.left[inner]] = inner
        parent[self.right[inner]] = inner
        return parent


class _NodeLists:
    """The arrays of Nodes while the tree grows: Python lists, appended to node by node."""

    def __init__(self) -> None:
        self.left: list[int] = []
        self.right: list[int] = []
        self.column: list[int] = []
        self.threshold: list[float] = []
        self.missing_left: list[bool] = []
        self.value: list[np.ndarray] = []
        self.impurity: list[float] = []
        self.n_samples: list[int] = []
        self.depth: list[int] = []

    def add(self, value: np.ndarray, impurity: float, n: int, depth: int) -> int:
        """Append a new node, a leaf for now, and return its number."""
        self.left.append(LEAF)
        self.right.append(LEAF)
        self.column.append(LEAF)
        self.threshold.append(np.nan)
        self.missing_left.append(False)
        self.value.append(value)
        self.impurity.append(impurity)
        self.n_samples.append(n)
        self.depth.append(depth)
        return len(self.left) - 1

    def to_nodes(self) -> Nodes:
        """The finished arrays."""
        return Nodes(
            left=np.array(self.left, dtype=np.int64),
            right=np.array(self.right, dtype=np.int64),
            column=np.array(self.column, dtype=np.int64),
            threshold=np.array(self.threshold, dtype=np.float64),
            missing_left=np.array(self.missing_left, dtype=bool),
            value=np.array(self.value, dtype=np.float64),
            impurity=np.array(self.impurity, dtype=np.float64),
            n_samples=np.array(self.n_samples, dtype=np.int64),
            depth=np.array(self.depth, dtype=np.int64),
        )


@dataclass(frozen=True)
class PruningPath:
    """The cost-complexity pruning path of a full tree (scikit-learn: ccp_alphas, impurities).

    Entry 0 is the full tree (alpha 0). Entry i is the tree after the i-th weakest-link cut:
        alphas[i]       the alpha at which that cut pays for itself
        impurities[i]   the sum of R(leaf) = n_leaf / n x impurity(leaf) over its leaves
        n_leaves[i]     its number of leaves (the last entry is the root alone: 1 leaf)
    """

    alphas: np.ndarray
    impurities: np.ndarray
    n_leaves: np.ndarray


# ---------------------------------------------------------------------------------------------
# 2. The tree
# ---------------------------------------------------------------------------------------------


class DecisionTree:
    """A CART decision tree for classes (criterion "gini", "entropy") or numbers ("squared_error").

    The settings, with scikit-learn's names and defaults (None or 0 = no brake):
        criterion               how impurity is measured (split.py)
        max_depth               the most questions from the root to a leaf
        min_samples_split       a node with fewer rows is not split (at least 2)
        min_samples_leaf        a question may not leave fewer rows than this on a side
        min_impurity_decrease   a question must lower the impurity by at least this much,
                                as a weighted gain: n_node / n x gain
        ccp_alpha               the price per leaf of cost-complexity pruning, applied after
                                growing; 0 = no pruning
    Only whole numbers of rows are accepted (scikit-learn also accepts shares such as 0.01).

    After fit(): nodes_ (the arrays), n_features_in_, n_rows_ (the training rows), and for
    classes classes_ (the labels in sorted order; value columns follow this order).
    """

    def __init__(
        self,
        criterion: str = "gini",
        max_depth: int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        min_impurity_decrease: float = 0.0,
        ccp_alpha: float = 0.0,
    ) -> None:
        if criterion not in CLASSIFICATION_CRITERIA + REGRESSION_CRITERIA:
            raise ValueError(f"unknown criterion {criterion!r}")
        if max_depth is not None and max_depth < 0:
            raise ValueError("max_depth must be None or at least 0")
        if min_samples_split < 2 or min_samples_leaf < 1:
            raise ValueError("min_samples_split must be at least 2 and min_samples_leaf at least 1")
        if min_impurity_decrease < 0 or ccp_alpha < 0:
            raise ValueError("min_impurity_decrease and ccp_alpha cannot be negative")
        self.criterion = criterion
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.min_impurity_decrease = min_impurity_decrease
        self.ccp_alpha = ccp_alpha

    @property
    def is_classifier(self) -> bool:
        """True for a tree of classes, False for a tree of numbers."""
        return self.criterion in CLASSIFICATION_CRITERIA

    # --- growing ---------------------------------------------------------------------------

    def fit(self, X, y) -> "DecisionTree":
        """Grow the tree on the training rows, then prune it if ccp_alpha > 0. Returns self.

        In:  X, a table with one row per example and one column per input (NaN = missing);
             y, one label per row (any labels for classes) or one number per row.
        """
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("X must be a non-empty table with one row per label")
        if self.is_classifier:
            # Number the classes once (0, 1, ... in sorted order); every node counts them.
            self.classes_, target = np.unique(np.asarray(y), return_inverse=True)
            target = target.ravel()
        else:
            target = np.asarray(y, dtype=np.float64)
            if np.isnan(target).any():
                raise ValueError("y has missing values")
        self.n_features_in_ = X.shape[1]
        self.n_rows_ = len(X)
        lists = _NodeLists()
        self._grow(X, target, 0, lists)  # the recursion fills the lists, root first
        self.nodes_ = lists.to_nodes()
        if self.ccp_alpha > 0:
            self.nodes_ = _prune(self.nodes_, self.n_rows_, self.ccp_alpha)
        return self

    def _node_value(self, y: np.ndarray) -> tuple[np.ndarray, float]:
        """What a node predicts and how mixed it is, from the targets of its rows.

        Classes: the share of each class (counts / n) and the Gini or entropy of the counts.
        Numbers: [the mean] and the variance, the mean of (y - mean)^2.
        """
        if self.is_classifier:
            counts = np.bincount(y, minlength=len(self.classes_)).astype(np.float64)
            measure = gini if self.criterion == "gini" else entropy
            return counts / len(y), float(measure(counts))
        return np.array([y.mean()]), float(y.var())

    def _find_split(self, X: np.ndarray, y: np.ndarray) -> Split | None:
        """The best question for the rows of one node (split.py), or None.

        A forest ('A forest of random trees') can override this method to look at a random
        few columns only; the growing code does not change.
        """
        return best_split(X, y, self.criterion, self.min_samples_leaf)

    def _grow(self, X: np.ndarray, y: np.ndarray, depth: int, lists: _NodeLists) -> int:
        """Make the node for these rows and, unless a brake says stop, the nodes below it.

        In:  X and y, the rows that reached this node; depth, its number of questions from
             the root; lists, the arrays being filled.
        Out: the number of the node made (its children are numbered after it: preorder).
        """
        value, impurity = self._node_value(y)
        node = lists.add(value, impurity, len(y), depth)

        # The brakes that need no question: depth, too few rows, already pure. These are the
        # base cases of the recursion: the node stays a leaf.
        n = len(y)
        if (
            (self.max_depth is not None and depth >= self.max_depth)
            or n < self.min_samples_split
            or n < 2 * self.min_samples_leaf  # no question could leave enough rows on both sides
            or impurity <= EPSILON
        ):
            return node

        # The best question, and the brake that needs it: is the weighted gain big enough?
        split = self._find_split(X, y)
        if split is None or n / self.n_rows_ * split.gain + EPSILON < self.min_impurity_decrease:
            return node

        # The recursion: the same work on the rows of each side. Left first, then right, so
        # the numbers come out in preorder (the order of scikit-learn's tree_).
        goes_left = split.goes_left(X)
        lists.column[node] = split.column
        lists.threshold[node] = split.threshold
        lists.missing_left[node] = split.missing_left
        lists.left[node] = self._grow(X[goes_left], y[goes_left], depth + 1, lists)
        lists.right[node] = self._grow(X[~goes_left], y[~goes_left], depth + 1, lists)
        return node

    # --- predicting --------------------------------------------------------------------------

    def _check_fitted(self, X) -> np.ndarray:
        """X as a float table with the training's number of columns, or a clear error."""
        if not hasattr(self, "nodes_"):
            raise RuntimeError("call fit() first")
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or X.shape[1] != self.n_features_in_:
            raise ValueError(f"X must be a table with {self.n_features_in_} columns")
        return X

    def apply(self, X) -> np.ndarray:
        """The number of the leaf each row ends in.

        All rows start at the root. At every step, each row that is not yet in a leaf answers
        its node's question and moves to the left or right child: one NumPy step per level
        for all rows together, so at most `depth` steps. A missing value follows the node's
        missing_left.
        """
        X = self._check_fitted(X)
        nodes = self.nodes_
        at = np.zeros(len(X), dtype=np.int64)  # every row starts at the root, node 0
        moving = np.flatnonzero(~nodes.is_leaf[at])  # the rows not yet in a leaf
        while len(moving):
            here = at[moving]
            x = X[moving, nodes.column[here]]  # each row's value in its node's column
            with np.errstate(invalid="ignore"):  # NaN <= t is False; replaced on the next line
                left = np.where(np.isnan(x), nodes.missing_left[here], x <= nodes.threshold[here])
            at[moving] = np.where(left, nodes.left[here], nodes.right[here])
            moving = moving[~nodes.is_leaf[at[moving]]]
        return at

    def predict_proba(self, X) -> np.ndarray:
        """Classes only: the class shares of each row's leaf, one column per class (classes_)."""
        if not self.is_classifier:
            raise TypeError("predict_proba() is for a tree of classes")
        leaves = self.apply(X)
        return self.nodes_.value[leaves]

    def predict(self, X) -> np.ndarray:
        """The prediction for each row: the most common class of its leaf, or the leaf's mean.

        Two classes with the same share: the first in sorted order wins (as np.argmax and
        scikit-learn).
        """
        leaves = self.apply(X)  # first, so that an unfitted tree gets apply()'s clear error
        values = self.nodes_.value[leaves]
        if self.is_classifier:
            return self.classes_[np.argmax(values, axis=1)]
        return values[:, 0]

    # --- describing --------------------------------------------------------------------------

    @property
    def n_leaves(self) -> int:
        """The number of leaves (scikit-learn: get_n_leaves())."""
        return int(self.nodes_.is_leaf.sum())

    @property
    def depth(self) -> int:
        """The depth of the deepest leaf; 0 for a tree that is only a root (get_depth())."""
        return int(self.nodes_.depth.max())

    def to_text(
        self,
        names=None,
        max_depth: int | None = None,
        class_index: int = -1,
        unit: str = "",
    ) -> str:
        """The tree drawn as text, one node per line, the "yes" side first.

        In:  names, the column names (default "column 0", ...); max_depth, how deep to draw
             (deeper branches are summarized); class_index, which class share to print for a
             tree of classes (default the last class: "late" for 0/1 labels); unit, a word
             after the mean of a tree of numbers ("days").
        Out: lines such as
             distance_km <= 263.634?  [77,867 rows, 7.53%]
             ├── yes: promised_days <= 34.5?  [21,787 rows, 4.25%]
             │   ├── yes: leaf  [20,000 rows, 4.10%]
             ...
        Missing values go to the "no" side unless the line says "missing: yes".
        """
        nodes = self.nodes_
        label = names if names is not None else [f"column {j}" for j in range(self.n_features_in_)]

        def summary(t: int) -> str:
            n = f"{nodes.n_samples[t]:,} rows"
            if self.is_classifier:
                return f"[{n}, {nodes.value[t, class_index]:.2%}]"
            return f"[{n}, mean {nodes.value[t, 0]:.4g}{' ' + unit if unit else ''}]"

        def question(t: int) -> str:
            name = label[nodes.column[t]]
            if np.isinf(nodes.threshold[t]):
                text = f"{name} is present?"
            else:
                text = f"{name} <= {nodes.threshold[t]:.6g}?"
            return text + (" (missing: yes)" if nodes.missing_left[t] else "")

        lines: list[str] = []

        def draw(t: int, prefix: str, head: str) -> None:
            # One node, then its two children, each one level further in: recursion again.
            if nodes.left[t] == LEAF:
                lines.append(f"{prefix}{head}leaf  {summary(t)}")
                return
            if max_depth is not None and nodes.depth[t] >= max_depth:
                below = int(nodes.subtree_end()[t] - t - 1)
                lines.append(
                    f"{prefix}{head}{question(t)}  {summary(t)}  ... {below:,} nodes below"
                )
                return
            lines.append(f"{prefix}{head}{question(t)}  {summary(t)}")
            inner = prefix + ("" if not head else ("│   " if head.startswith("├") else "    "))
            draw(int(nodes.left[t]), inner, "├── yes: ")
            draw(int(nodes.right[t]), inner, "└── no:  ")

        draw(0, "", "")
        return "\n".join(lines)

    # --- pruning ---------------------------------------------------------------------------

    def pruning_path(self) -> PruningPath:
        """The cost-complexity pruning path of this fitted tree (see _weakest_links)."""
        if not hasattr(self, "nodes_"):
            raise RuntimeError("call fit() first")
        alphas, impurities, n_leaves, _ = _weakest_links(self.nodes_, self.n_rows_, None)
        return PruningPath(alphas, impurities, n_leaves)

    def cost_complexity_pruning_path(self, X, y) -> PruningPath:
        """As scikit-learn: grow the tree on (X, y) with these settings but no pruning, and
        return its pruning path. The tree itself is not changed."""
        full = self.copy(ccp_alpha=0.0).fit(X, y)
        return full.pruning_path()

    def pruned(self, ccp_alpha: float) -> "DecisionTree":
        """A copy of this fitted tree pruned with the price ccp_alpha per leaf.

        Cutting stops before the first weakest link whose alpha is larger than ccp_alpha, so
        the result is the subtree of the path with the largest alpha <= ccp_alpha (what
        scikit-learn's ccp_alpha does).
        """
        copy = self.copy(ccp_alpha=ccp_alpha)
        for name in ("classes_", "n_features_in_", "n_rows_"):
            if hasattr(self, name):
                setattr(copy, name, getattr(self, name))
        copy.nodes_ = _prune(self.nodes_, self.n_rows_, ccp_alpha)
        return copy

    def copy(self, **changes) -> "DecisionTree":
        """An unfitted tree of the same kind with the same settings, some of them changed."""
        settings = {
            "criterion": self.criterion,
            "max_depth": self.max_depth,
            "min_samples_split": self.min_samples_split,
            "min_samples_leaf": self.min_samples_leaf,
            "min_impurity_decrease": self.min_impurity_decrease,
            "ccp_alpha": self.ccp_alpha,
        }
        tree = DecisionTree.__new__(type(self))
        DecisionTree.__init__(tree, **(settings | changes))
        return tree

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(criterion={self.criterion!r}, max_depth={self.max_depth}, "
            f"min_samples_split={self.min_samples_split}, "
            f"min_samples_leaf={self.min_samples_leaf}, "
            f"min_impurity_decrease={self.min_impurity_decrease}, ccp_alpha={self.ccp_alpha})"
        )


class ClassificationTree(DecisionTree):
    """A tree of classes: DecisionTree with criterion "gini" by default."""

    def __init__(self, criterion: str = "gini", **settings) -> None:
        if criterion not in CLASSIFICATION_CRITERIA:
            raise ValueError(f"a classification tree needs one of {CLASSIFICATION_CRITERIA}")
        super().__init__(criterion, **settings)


class RegressionTree(DecisionTree):
    """A tree of numbers: DecisionTree with criterion "squared_error"; a leaf predicts the mean."""

    def __init__(self, criterion: str = "squared_error", **settings) -> None:
        if criterion not in REGRESSION_CRITERIA:
            raise ValueError(f"a regression tree needs one of {REGRESSION_CRITERIA}")
        super().__init__(criterion, **settings)


# ---------------------------------------------------------------------------------------------
# 3. Cost-complexity pruning: the weakest link, again and again
# ---------------------------------------------------------------------------------------------


def _weakest_links(
    nodes: Nodes, n_rows: int, ccp_alpha: float | None
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Cut the weakest link again and again; the procedure of CART and scikit-learn.

    In:  the full tree, its number of training rows, and ccp_alpha (None = cut down to the
         root and record every step, for the path).
    Out: (alphas, impurities, n_leaves, kept): the path as in PruningPath, and `kept`, True for
         the nodes still in the tree after the last cut.

    The idea. Give every leaf a price alpha. The cost of a tree T is
        cost(T) = sum over the leaves of R(leaf) + alpha x (number of leaves),
    with R(t) = n_t / n x impurity(t). Turning the branch below node t into one leaf saves
    (leaves(t) - 1) leaves and raises the impurity part from R(T_t) to R(t). It pays when
        alpha >= g(t) = (R(t) - R(T_t)) / (leaves(t) - 1),
    the impurity each removed leaf was buying. The WEAKEST LINK is the node with the
    smallest g(t). Cut it, update the nodes above it, and repeat: g of each cut is the alpha
    of a step of the path. Ties: the node with the smallest number (as scikit-learn).
    """
    n = nodes.n_nodes
    r_node = nodes.n_samples * nodes.impurity / n_rows  # R(t) of every node
    end = nodes.subtree_end()  # the branch of t is t ... end[t] - 1
    parent = nodes.parent()
    leaf = nodes.is_leaf.copy()  # the leaves of the current (pruned) tree
    # R(T_t) and leaves(t) of every node, as sums over the leaves of its branch: a running
    # total over the preorder numbers, read at both ends of each branch.
    total_r = np.concatenate([[0.0], np.cumsum(np.where(leaf, r_node, 0.0))])
    total_leaves = np.concatenate([[0], np.cumsum(leaf)])
    r_branch = total_r[end] - total_r[np.arange(n)]
    n_leaves = total_leaves[end] - total_leaves[np.arange(n)]
    kept = np.ones(n, dtype=bool)
    candidate = ~leaf  # the questions still in the tree: the nodes that could be cut

    alphas, impurities, leaf_counts = [0.0], [float(r_branch[0])], [int(n_leaves[0])]
    while candidate[0]:  # until the root itself is a leaf
        g = np.full(n, np.inf)
        g[candidate] = (r_node[candidate] - r_branch[candidate]) / (n_leaves[candidate] - 1)
        t = int(np.argmin(g))  # the first smallest: the weakest link
        alpha = float(g[t])
        if ccp_alpha is not None and ccp_alpha < alpha:
            break  # the next cut costs more than the price of a leaf: stop
        # Cut: the branch below t leaves the tree, t becomes a leaf.
        kept[t + 1 : end[t]] = False
        candidate[t : end[t]] = False
        removed = n_leaves[t] - 1
        change = r_node[t] - r_branch[t]
        n_leaves[t], r_branch[t] = 1, r_node[t]
        a = parent[t]
        while a != -1:  # every node above t lost `removed` leaves and gained `change`
            n_leaves[a] -= removed
            r_branch[a] += change
            a = parent[a]
        alphas.append(alpha)
        impurities.append(float(r_branch[0]))
        leaf_counts.append(int(n_leaves[0]))
    return np.array(alphas), np.array(impurities), np.array(leaf_counts), kept


def _prune(nodes: Nodes, n_rows: int, ccp_alpha: float) -> Nodes:
    """The tree after cutting every weakest link with g(t) <= ccp_alpha, renumbered.

    The kept nodes stay in their order, which is still a preorder of the smaller tree; a node
    whose branch was cut becomes a leaf with the value, impurity and rows it already had.
    """
    *_, kept = _weakest_links(nodes, n_rows, ccp_alpha)
    new_number = np.cumsum(kept) - 1  # old node number -> new node number
    old = np.flatnonzero(kept)  # the old numbers of the kept nodes, in order
    # A kept node is a leaf when it was one, or when its children were cut away.
    # (np.maximum(..., 0) only avoids indexing with -1; those entries are leaves anyway.)
    left_child = np.maximum(nodes.left[old], 0)
    right_child = np.maximum(nodes.right[old], 0)
    leaf = (nodes.left[old] == LEAF) | ~kept[left_child]
    return Nodes(
        left=np.where(leaf, LEAF, new_number[left_child]),
        right=np.where(leaf, LEAF, new_number[right_child]),
        column=np.where(leaf, LEAF, nodes.column[old]),
        threshold=np.where(leaf, np.nan, nodes.threshold[old]),
        missing_left=np.where(leaf, False, nodes.missing_left[old]),
        value=nodes.value[old].copy(),
        impurity=nodes.impurity[old].copy(),
        n_samples=nodes.n_samples[old].copy(),
        depth=nodes.depth[old].copy(),
    )
