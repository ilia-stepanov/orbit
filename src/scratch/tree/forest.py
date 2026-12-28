"""A random forest, by hand: many trees that vote ('A forest of random trees').

'Grow the tree, then stop it' grew one tree (tree.py). One tree is UNSTABLE: change a few
training rows and its questions change, and with them every prediction below. A random
forest grows many trees and averages them. Each tree is made different from the others in
two ways:
    1. it learns from its own BOOTSTRAP SAMPLE: n rows drawn at random, with replacement,
       from the n training rows (some rows twice or more, about 37% not at all);
    2. at EVERY question it may look at only a random few of the columns (max_features),
       drawn again at each node.
The forest's chance of "late" for an order is the average of the trees' chances. The rows a
tree never saw (its OUT-OF-BAG rows) give a free check: predict each training row with only
the trees that did not see it, and score those predictions (the out-of-bag score).

Use it from Python:

    import numpy as np
    from scratch.tree.forest import ClassificationForest, RegressionForest

    rng = np.random.default_rng(0)
    X = rng.normal(size=(500, 3))
    y = (X[:, 0] + rng.normal(size=500) > 0).astype(int)
    forest = ClassificationForest(n_estimators=100, max_features=1, min_samples_leaf=5,
                                  oob_score=True, random_state=0).fit(X, y)
    print(forest.predict_proba(X[:3]))      # three rows, two columns that sum to 1
    print(forest.oob_score_)                # the accuracy of the out-of-bag predictions
    forest8 = ClassificationForest(n_estimators=100, random_state=0, n_jobs=8).fit(X, y)
    # the same trees as with n_jobs=1: every tree has its own seed, wherever it is grown

What this file does:
    1. bootstrap_rows(): one bootstrap sample of row numbers, and which rows it left out.
    2. resolve_max_features(): scikit-learn's ways to say how many columns ("sqrt", "log2",
       None, a whole number, a share) turned into a whole number.
    3. RandomColumnsTree: the tree of tree.py with ONE change: _find_split() looks at a
       random few columns at every node instead of all of them. Nothing else is rewritten.
    4. RandomForest.fit(): one seed per tree (seed_per_tree()), each tree grown on its own
       bootstrap sample, one after another or in several processes (n_jobs); then the
       out-of-bag predictions and score.
    5. predict_proba() / predict(): the average of the trees.
    6. ClassificationForest and RegressionForest: the forest for classes (the trees vote by
       averaging their class shares) and for numbers (the trees' means are averaged).

Words used below:
    bootstrap sample   n rows drawn from n with replacement; row i is left out with chance
                       (1 - 1/n)^n, about 1/e = 0.368 for large n
    in-bag, out-of-bag the rows a tree learned from / the rows it never saw
    bagging            "bootstrap aggregating": train each model on its own bootstrap sample
                       and average them (Breiman, 1996)
    max_features       how many columns a node may look at; drawn at random, without
                       replacement, at every node (Breiman's random forest, 2001)
    seed               the start number of a random generator: the same seed gives the same
                       "random" numbers, so two runs grow the same forest
    process            a separate running program with its own memory; n_jobs > 1 grows trees
                       in several processes at once ('Threads, processes and async')
    pickling           turning a Python object into bytes to send it to another process

How it differs from scikit-learn's RandomForestClassifier (on purpose, for clarity):
    - scikit-learn does not copy the drawn rows: it gives each row a weight, the number of
      times it was drawn. We copy the rows (X[rows]), which gives the same impurities and
      gains; only min_samples_leaf counts differently (we count copies, scikit-learn counts
      distinct rows, its min_weight_fraction_leaf counts weights).
    - Both draw the columns of a node at random and, like scikit-learn, go on drawing past
      max_features while every column drawn so far is constant in the node. The random
      numbers themselves differ, so the two forests are different forests of the same kind:
      the tests compare their scores with a tolerance, not tree by tree.

The rule of scratch: NumPy and the standard library only. tests/test_scratch_tree_forest.py
checks the bootstrap and out-of-bag rows, the seeds, and the scores against scikit-learn's
RandomForestClassifier and RandomForestRegressor on the same data.
"""

import math
import multiprocessing
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from scratch.tree.split import (
    CLASSIFICATION_CRITERIA,
    REGRESSION_CRITERIA,
    Split,
    best_split_of_column,
)
from scratch.tree.tree import DecisionTree

# ---------------------------------------------------------------------------------------------
# 1. The bootstrap sample
# ---------------------------------------------------------------------------------------------


def bootstrap_rows(
    n: int, rng: np.random.Generator, n_samples: int | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """One bootstrap sample: `n_samples` row numbers drawn from 0 ... n - 1 WITH replacement.

    In:  n, the number of training rows; rng, the random generator of this tree;
         n_samples, how many to draw (default n, as scikit-learn's max_samples=None).
    Out: (rows, out_of_bag): the drawn row numbers (a row can appear several times), and a
         True/False mask over the n rows, True for every row that was never drawn.
    Example: n = 8 might draw [3, 0, 3, 7, 1, 1, 5, 2]: rows 4 and 6 are out of bag.
    """
    rows = rng.integers(0, n, size=n if n_samples is None else n_samples)
    out_of_bag = np.bincount(rows, minlength=n) == 0
    return rows, out_of_bag


# ---------------------------------------------------------------------------------------------
# 2. How many columns per question
# ---------------------------------------------------------------------------------------------


def resolve_max_features(max_features, n_features: int) -> int:
    """The number of columns a node looks at, from scikit-learn's ways of saying it.

    "sqrt"   -> floor(sqrt(p)), at least 1 (scikit-learn's default for classification)
    "log2"   -> floor(log2(p)), at least 1
    None     -> p, every column: no column randomness, plain bagging
    a whole number k -> k (1 <= k <= p)
    a share s in (0, 1] -> floor(s x p), at least 1 (1.0 = every column, the default for
                regression in scikit-learn)
    Example with our 3 inputs: "sqrt" -> floor(1.73) = 1 column per question.
    """
    p = n_features
    if max_features is None:
        return p
    if max_features == "sqrt":
        return max(1, int(math.sqrt(p)))
    if max_features == "log2":
        return max(1, int(math.log2(p)))
    if isinstance(max_features, bool):
        raise TypeError("max_features cannot be True or False")
    if isinstance(max_features, int | np.integer):
        if not 1 <= max_features <= p:
            raise ValueError(f"max_features must be between 1 and {p}")
        return int(max_features)
    if isinstance(max_features, float) and 0.0 < max_features <= 1.0:
        return max(1, int(max_features * p))
    raise ValueError(f"unknown max_features {max_features!r}")


# ---------------------------------------------------------------------------------------------
# 3. A tree that looks at a random few columns at every question
# ---------------------------------------------------------------------------------------------


class RandomColumnsTree(DecisionTree):
    """The tree of tree.py, except that each node looks only at a random few columns.

    Extra settings:
        max_features   how many columns a node looks at (a whole number; see
                       resolve_max_features() for the other forms)
        random_state   a seed (a whole number) or a NumPy random generator
    Everything else (the brakes, predict_proba, apply, to_text) is DecisionTree's.
    """

    def __init__(self, criterion: str = "gini", max_features=None, random_state=None, **brakes):
        super().__init__(criterion, **brakes)
        self.max_features = max_features
        self.random_state = random_state

    def fit(self, X, y) -> "RandomColumnsTree":
        """Set up the random generator and the number of columns, then grow as tree.py does."""
        X = np.asarray(X, dtype=np.float64)
        self._rng = np.random.default_rng(self.random_state)  # a Generator passes through
        self._k = resolve_max_features(self.max_features, X.shape[1])
        return super().fit(X, y)

    def _find_split(self, X: np.ndarray, y: np.ndarray) -> Split | None:
        """The best question among a random few columns: the one method a forest changes.

        The columns are visited in a random order (a new order at every node). After
        max_features columns the search stops, unless every column visited so far was
        constant in this node (all values equal, none missing): then it goes on to the next
        column, as scikit-learn does, so that a node is not left a leaf only because the
        draw picked useless columns. A column that has values but no allowed question (for
        example because of min_samples_leaf) counts as visited. With max_features equal to
        the number of columns, it is tree.py's search (all columns in order, the first column
        wins an exact tie), so such a tree is exactly the tree of tree.py.
        """
        if self._k >= X.shape[1]:
            return super()._find_split(X, y)  # every column: tree.py's search, ties included
        n_classes = len(self.classes_) if self.is_classifier else None
        best = None
        visited = constant = 0
        for j in self._rng.permutation(X.shape[1]):
            if visited >= self._k and visited > constant:
                break  # enough columns, and at least one of them was not constant
            x = X[:, j]
            visited += 1
            if not np.isnan(x).any() and x.min() == x.max():
                constant += 1  # nothing to ask about this column here
                continue
            split = best_split_of_column(
                x, y, self.criterion, self.min_samples_leaf, int(j), n_classes
            )
            if split is not None and (best is None or split.gain > best.gain):
                best = split
        return best

    def copy(self, **changes) -> "RandomColumnsTree":
        """An unfitted tree with the same settings (used by the pruning methods of tree.py)."""
        settings = {
            "criterion": self.criterion,
            "max_depth": self.max_depth,
            "min_samples_split": self.min_samples_split,
            "min_samples_leaf": self.min_samples_leaf,
            "min_impurity_decrease": self.min_impurity_decrease,
            "ccp_alpha": self.ccp_alpha,
            "max_features": self.max_features,
            "random_state": self.random_state,
        }
        return RandomColumnsTree(**(settings | changes))


# ---------------------------------------------------------------------------------------------
# 4. Growing one tree of the forest (a top-level function, so that a process can run it)
# ---------------------------------------------------------------------------------------------

# The training rows of the worker processes. Each worker receives X and y ONCE, when it
# starts (_share_rows), instead of once per tree: send little, calculate a lot.
_ROWS: dict[str, np.ndarray] = {}


def _share_rows(X: np.ndarray, y: np.ndarray) -> None:
    """Run once in every worker process when it starts: keep the training rows."""
    _ROWS["X"], _ROWS["y"] = X, y


def seed_per_tree(random_state, n_trees: int) -> list[np.random.SeedSequence]:
    """One independent seed for every tree, all made from the forest's random_state.

    np.random.SeedSequence(42).spawn(3) gives three child seeds that are always the same for
    42 and do not overlap. Tree t uses child t for its rows and its columns, whatever process
    grows it, so n_jobs=1 and n_jobs=8 grow exactly the same forest (the idea of
    spawn_generators() in scratch.numbers.randomness). random_state=None takes
    fresh randomness from the computer: a different forest every time.
    """
    return np.random.SeedSequence(random_state).spawn(n_trees)


def _grow_tree(task: tuple) -> tuple[DecisionTree, np.ndarray]:
    """Grow tree t of the forest; returns (the fitted tree, its drawn row numbers).

    In:  task = (settings of the tree, the tree's seed, bootstrap or not, n_samples, X, y);
         X and y are None in a worker process, which takes them from _ROWS instead.
    """
    settings, seed, bootstrap, n_samples, X, y = task
    if X is None:
        X, y = _ROWS["X"], _ROWS["y"]
    rng = np.random.default_rng(seed)  # one generator: first the rows, then the columns
    if bootstrap:
        rows, _ = bootstrap_rows(len(X), rng, n_samples)
    else:
        rows = np.arange(len(X))
    tree = RandomColumnsTree(random_state=rng, **settings).fit(X[rows], y[rows])
    return tree, rows.astype(np.int32)  # int32: half the bytes to send back


# ---------------------------------------------------------------------------------------------
# 5. The forest
# ---------------------------------------------------------------------------------------------


class RandomForest:
    """Many RandomColumnsTrees, each on its own bootstrap sample, averaged.

    Settings, with scikit-learn's names:
        n_estimators    the number of trees (default 100)
        criterion       "gini" or "entropy" for classes, "squared_error" for numbers
        max_features    columns looked at per question: "sqrt", "log2", None (= all), a
                        whole number or a share (default "sqrt" for classes, 1.0 for numbers,
                        as scikit-learn 1.10)
        max_depth, min_samples_split, min_samples_leaf, min_impurity_decrease
                        the brakes of every tree (tree.py); default: none, full trees
        bootstrap       True: each tree on a bootstrap sample; False: each tree on all rows
                        (then only the column draws differ, and there is no out-of-bag row)
        max_samples     rows drawn per tree (default: n, as many as there are rows)
        oob_score       True: compute the out-of-bag predictions and score after fit()
        random_state    the seed of the whole forest (None = different every time)
        n_jobs          how many processes grow trees at once (1 = here, one after another;
                        -1 = one per processor). The trees do not change with n_jobs.
        start_method    how the processes are started ('Threads, processes and async'):
                        None = Python's default (fork on Linux up to Python 3.13, forkserver
                        from 3.14), or "fork", "forkserver", "spawn". fork copies this
                        program and is the fastest to start; forkserver and spawn start
                        clean processes that import the main script again (slower, but
                        safe in a program that already runs threads).

    After fit(): estimators_ (the trees), estimators_samples_ (the rows each tree drew),
    n_features_in_; with oob_score: oob_score_ and the out-of-bag predictions (see the two
    subclasses for their names).
    """

    def __init__(
        self,
        n_estimators: int = 100,
        criterion: str = "gini",
        max_features="sqrt",
        max_depth: int | None = None,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        min_impurity_decrease: float = 0.0,
        bootstrap: bool = True,
        max_samples: int | None = None,
        oob_score: bool = False,
        random_state=None,
        n_jobs: int = 1,
        start_method: str | None = None,
    ) -> None:
        if n_estimators < 1:
            raise ValueError("n_estimators must be at least 1")
        if oob_score and not bootstrap:
            raise ValueError("the out-of-bag score needs bootstrap=True")
        self.n_estimators = n_estimators
        self.criterion = criterion
        self.max_features = max_features
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.min_impurity_decrease = min_impurity_decrease
        self.bootstrap = bootstrap
        self.max_samples = max_samples
        self.oob_score = oob_score
        self.random_state = random_state
        self.n_jobs = n_jobs
        self.start_method = start_method

    # --- what the two kinds of forest do differently ----------------------------------------

    def _prepare_target(self, y) -> np.ndarray:
        """The labels as the trees see them (overridden)."""
        raise NotImplementedError

    def _tree_output(self, tree: DecisionTree, X: np.ndarray) -> np.ndarray:
        """One tree's prediction for the rows of X, one row per row (overridden)."""
        raise NotImplementedError

    def _score(self, y: np.ndarray, output: np.ndarray) -> float:
        """The out-of-bag score from the labels and the averaged outputs (overridden)."""
        raise NotImplementedError

    # --- growing -----------------------------------------------------------------------------

    def _tree_settings(self) -> dict:
        """The settings every tree of the forest gets."""
        return {
            "criterion": self.criterion,
            "max_features": self.max_features,
            "max_depth": self.max_depth,
            "min_samples_split": self.min_samples_split,
            "min_samples_leaf": self.min_samples_leaf,
            "min_impurity_decrease": self.min_impurity_decrease,
        }

    def fit(self, X, y) -> "RandomForest":
        """Grow n_estimators trees, each on its own bootstrap sample; then the out-of-bag score.

        In:  X, one row per example, one column per input (NaN = missing); y, one label or
             number per row.
        """
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("X must be a non-empty table with one row per label")
        target = self._prepare_target(y)
        self.n_features_in_ = X.shape[1]
        resolve_max_features(self.max_features, X.shape[1])  # a clear error now, not later
        settings = self._tree_settings()
        seeds = seed_per_tree(self.random_state, self.n_estimators)
        workers = (os.cpu_count() or 1) if self.n_jobs == -1 else self.n_jobs
        workers = min(workers, self.n_estimators)

        if workers <= 1:
            # Here, one tree after another: the data are passed directly, nothing is copied.
            tasks = [(settings, s, self.bootstrap, self.max_samples, X, target) for s in seeds]
            grown = [_grow_tree(task) for task in tasks]
        else:
            # In `workers` processes. Each process gets X and y once (initializer); a task is
            # only the settings and a seed, and the answer is a tree (a few arrays) and its
            # rows. pool.map keeps the order of the seeds, so tree t is always tree t.
            # start_method: None takes Python's default; get_context(None) returns it.
            tasks = [(settings, s, self.bootstrap, self.max_samples, None, None) for s in seeds]
            with ProcessPoolExecutor(
                max_workers=workers,
                mp_context=multiprocessing.get_context(self.start_method),
                initializer=_share_rows,
                initargs=(X, target),
            ) as pool:
                grown = list(pool.map(_grow_tree, tasks))

        self.estimators_ = [tree for tree, _ in grown]
        self.estimators_samples_ = [rows for _, rows in grown]
        if self.oob_score:
            self._set_oob(X, target)
        return self

    def _set_oob(self, X: np.ndarray, target: np.ndarray) -> None:
        """Out-of-bag predictions: each row averaged over the trees that never saw it.

        For every tree: find its out-of-bag rows (never drawn), predict only those, add the
        prediction to the row's total and count one more tree for the row. At the end, the
        total divided by the count is the row's out-of-bag prediction. A row that was drawn
        by every tree has no out-of-bag prediction: NaN, and it is left out of the score
        (with 100 trees the chance of that is 0.632^100, about 1 in 10^20).
        """
        n = len(X)
        total = None
        counts = np.zeros(n)
        for tree, rows in zip(self.estimators_, self.estimators_samples_, strict=True):
            oob = np.bincount(rows, minlength=n) == 0  # the rows this tree never saw
            output = self._tree_output(tree, X[oob])
            if total is None:
                total = np.zeros((n, output.shape[1]))
            total[oob] += output
            counts[oob] += 1
        with np.errstate(invalid="ignore", divide="ignore"):
            prediction = total / counts[:, None]  # 0 / 0 = NaN for a row never out of bag
        self.oob_counts_ = counts.astype(np.int64)
        seen = counts > 0
        self._oob_output = prediction
        self.oob_score_ = self._score(target[seen], prediction[seen])

    # --- predicting --------------------------------------------------------------------------

    def _check_fitted(self, X) -> np.ndarray:
        """X as a float table with the training's number of columns, or a clear error."""
        if not hasattr(self, "estimators_"):
            raise RuntimeError("call fit() first")
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or X.shape[1] != self.n_features_in_:
            raise ValueError(f"X must be a table with {self.n_features_in_} columns")
        return X

    def _average(self, X) -> np.ndarray:
        """The average of the trees' outputs for every row of X."""
        X = self._check_fitted(X)
        total = self._tree_output(self.estimators_[0], X)
        for tree in self.estimators_[1:]:
            total = total + self._tree_output(tree, X)
        return total / len(self.estimators_)

    def tree_outputs(self, X) -> np.ndarray:
        """Every tree's output separately: shape (trees, rows, outputs).

        For looking inside the forest: how the average settles as trees are added (a running
        mean over the first axis), or how much the trees disagree.
        """
        X = self._check_fitted(X)
        return np.stack([self._tree_output(tree, X) for tree in self.estimators_])

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(n_estimators={self.n_estimators}, "
            f"max_features={self.max_features!r}, max_depth={self.max_depth}, "
            f"min_samples_leaf={self.min_samples_leaf}, random_state={self.random_state})"
        )


class ClassificationForest(RandomForest):
    """A random forest for classes: the trees vote by averaging their class shares.

    After fit(): classes_ (the labels in sorted order), and with oob_score=True:
        oob_decision_function_   (rows, classes): each training row's out-of-bag class
                                 shares (NaN for a row no tree left out)
        oob_score_               the accuracy of the out-of-bag predictions (scikit-learn's
                                 default); for the AUC, score oob_decision_function_[:, 1]
    """

    def __init__(self, n_estimators: int = 100, criterion: str = "gini", **settings) -> None:
        if criterion not in CLASSIFICATION_CRITERIA:
            raise ValueError(f"a classification forest needs one of {CLASSIFICATION_CRITERIA}")
        settings.setdefault("max_features", "sqrt")
        super().__init__(n_estimators, criterion, **settings)

    def _prepare_target(self, y) -> np.ndarray:
        """Number the classes once for the whole forest (0, 1, ... in sorted order).

        A bootstrap sample can miss a rare class; its tree then knows fewer classes, and
        _tree_output() puts its shares into the right columns with the tree's classes_.
        """
        self.classes_, codes = np.unique(np.asarray(y), return_inverse=True)
        return codes.ravel()

    def _tree_output(self, tree: DecisionTree, X: np.ndarray) -> np.ndarray:
        """One tree's class shares, one column per class of the FOREST."""
        shares = np.zeros((len(X), len(self.classes_)))
        shares[:, tree.classes_] = tree.predict_proba(X)  # the tree's classes are codes
        return shares

    def _score(self, y: np.ndarray, output: np.ndarray) -> float:
        """Accuracy: the share of rows whose largest out-of-bag share is their class."""
        return float(np.mean(np.argmax(output, axis=1) == y))

    @property
    def oob_decision_function_(self) -> np.ndarray:
        """The out-of-bag class shares of every training row (scikit-learn's name)."""
        return self._oob_output

    def predict_proba(self, X) -> np.ndarray:
        """The average of the trees' class shares: (rows, classes), each row sums to 1."""
        return self._average(X)

    def predict(self, X) -> np.ndarray:
        """The class with the largest average share (the first in sorted order on a tie)."""
        return self.classes_[np.argmax(self.predict_proba(X), axis=1)]


class RegressionForest(RandomForest):
    """A random forest for numbers: the average of the trees' leaf means.

    After fit() with oob_score=True: oob_prediction_ (each training row's out-of-bag
    prediction) and oob_score_, the R^2 of those predictions: 1 - (sum of squared errors) /
    (sum of squared distances from the mean), 1 = perfect, 0 = no better than the mean.
    """

    def __init__(
        self, n_estimators: int = 100, criterion: str = "squared_error", **settings
    ) -> None:
        if criterion not in REGRESSION_CRITERIA:
            raise ValueError(f"a regression forest needs one of {REGRESSION_CRITERIA}")
        settings.setdefault("max_features", 1.0)  # scikit-learn 1.10's default: every column
        super().__init__(n_estimators, criterion, **settings)

    def _prepare_target(self, y) -> np.ndarray:
        """The numbers as floats; no missing value allowed."""
        target = np.asarray(y, dtype=np.float64)
        if np.isnan(target).any():
            raise ValueError("y has missing values")
        return target

    def _tree_output(self, tree: DecisionTree, X: np.ndarray) -> np.ndarray:
        """One tree's predictions as a column."""
        return tree.predict(X)[:, None]

    def _score(self, y: np.ndarray, output: np.ndarray) -> float:
        """R^2 = 1 - sum((y - prediction)^2) / sum((y - mean of y)^2)."""
        errors = np.sum((y - output[:, 0]) ** 2)
        spread = np.sum((y - y.mean()) ** 2)
        return float(1.0 - errors / spread)

    @property
    def oob_prediction_(self) -> np.ndarray:
        """The out-of-bag prediction of every training row (scikit-learn's name)."""
        return self._oob_output[:, 0]

    def predict(self, X) -> np.ndarray:
        """The average of the trees' predictions."""
        return self._average(X)[:, 0]
