"""Your task for 'A forest of random trees': grow many trees, each on its own bootstrap sample and
with a random choice of columns at every question, average them, and score every training
order with only the trees that never saw it (out of bag).

Fill in the four places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/144-a-forest-of-random-trees

The tests say which function is still wrong. When all of them pass, run your forest on the
shop (about half a minute; the shop part needs the database and is skipped without it):

    uv run python gym/144-a-forest-of-random-trees/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version, with any labels, a forest for numbers, growing in several processes and scikit-
learn's rules for max_features, is in src/scratch/tree/forest.py.

What this file does:
    1. bootstrap_rows() draws one bootstrap sample of row numbers and marks the rows it left
       out (out of bag).                                                       (gap 1)
    2. RandomColumnsTree is the tree of 'Grow the tree, then stop it' (scratch.tree.tree)
       with one method changed: _find_split() looks at a random few columns.   (gap 2)
    3. Forest.fit() grows the trees, one seed per tree (given).
    4. Forest.predict_late() averages the trees' chances of late.              (gap 3)
    5. Forest.oob_late() gives every training row the average of the trees that never saw
       it.                                                                     (gap 4)
    6. main() runs the forest on eight orders and on the shop (given).

Words used below:
    bootstrap sample   n row numbers drawn at random WITH replacement from 0 ... n - 1: some
                       rows come twice or more, about 37% never
    out of bag (OOB)   the rows a tree never drew; for that tree they are new orders
    max_features       how many columns a node may look at; a new random choice at every node
    rng                a NumPy random generator, np.random.default_rng(seed); rng.integers(),
                       rng.choice() and rng.permutation() draw from it
    seed               the start number of a generator: the same seed, the same draws
    Split              the result of best_split_of_column() (scratch.tree.split): the column,
                       the threshold and the gain of the best question on one column
    late chance        a tree's predicted probability of "late" for an order: the share of
                       late training orders in the order's leaf
    np.bincount        counts how often each number appears: np.bincount([3, 0, 3], minlength=5)
                       is [1, 0, 0, 2, 0]
"""

import numpy as np

from scratch.tree.split import Split, best_split_of_column
from scratch.tree.tree import ClassificationTree

# ---------------------------------------------------------------------------------------------
# 1. The bootstrap sample
# ---------------------------------------------------------------------------------------------


def bootstrap_rows(n: int, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Draw n row numbers from 0 ... n - 1 with replacement; mark the rows never drawn.

    In:  n, the number of training rows; rng, the random generator of this tree.
    Out: (rows, out_of_bag): rows, the n drawn numbers (repeats allowed); out_of_bag, n
         True/False values, True for every row that does not appear in rows.
    Example: n = 8 might draw [3, 0, 3, 7, 1, 1, 5, 2]; then rows 4 and 6 are out of bag:
         out_of_bag = [F, F, F, F, T, F, T, F].
    """
    # YOUR CODE: draw the rows with rng.integers(0, n, size=n), then mark the rows that
    # were drawn zero times (np.bincount with minlength=n counts each row's draws).
    rows = np.arange(n)
    out_of_bag = np.zeros(n, dtype=bool)
    return rows, out_of_bag


# ---------------------------------------------------------------------------------------------
# 2. A tree that looks at a random few columns at every question
# ---------------------------------------------------------------------------------------------


class RandomColumnsTree(ClassificationTree):
    """The tree of scratch.tree.tree, except that each node looks at max_features random columns.

    ClassificationTree grows the tree by recursion and asks self._find_split(X, y) for the
    question of every node. Here only that method is new; everything else (the brakes,
    predict_proba, apply) is the finished tree's.
    """

    def __init__(self, max_features: int, rng: np.random.Generator, **brakes) -> None:
        super().__init__(**brakes)
        self.max_features = max_features
        self.rng = rng

    def _find_split(self, X: np.ndarray, y: np.ndarray) -> Split | None:
        """The best question among max_features columns drawn at random for this node.

        In:  X, the rows that reached this node; y, their labels as class numbers 0, 1.
        Out: the Split with the largest gain among the drawn columns, or None.
        """
        # YOUR CODE: draw max_features different column numbers at random with
        # self.rng.choice(how many columns there are, size=..., replace=False).
        columns = np.arange(X.shape[1])
        best = None
        for j in columns:
            split = best_split_of_column(
                X[:, j], y, self.criterion, self.min_samples_leaf, int(j), len(self.classes_)
            )
            if split is not None and (best is None or split.gain > best.gain):
                best = split  # the best question so far
        return best


def late_chance(tree: ClassificationTree, X: np.ndarray) -> np.ndarray:
    """One tree's chance of late (label 1) for every row of X.

    A bootstrap sample may hold no late order at all (rare with many rows); such a tree
    knows only class 0, and its chance of late is 0 for every row.
    """
    proba = tree.predict_proba(X)
    if 1 not in tree.classes_:
        return np.zeros(len(X))
    return proba[:, list(tree.classes_).index(1)]


# ---------------------------------------------------------------------------------------------
# 3. The forest
# ---------------------------------------------------------------------------------------------


class Forest:
    """n_trees RandomColumnsTrees, each on its own bootstrap sample; labels 0 (on time), 1 (late).

    Settings: n_trees; max_features (columns per question); min_samples_leaf (the brake of
    every tree, 1 = full trees); seed (the same seed grows the same forest).
    After fit(): trees (the fitted trees) and oob_masks (for each tree, True for its
    out-of-bag rows).
    """

    def __init__(
        self, n_trees: int = 50, max_features: int = 1, min_samples_leaf: int = 1, seed: int = 0
    ) -> None:
        self.n_trees = n_trees
        self.max_features = max_features
        self.min_samples_leaf = min_samples_leaf
        self.seed = seed

    def fit(self, X: np.ndarray, y: np.ndarray) -> "Forest":
        """Grow the trees (given). Each tree gets its own generator from one seed."""
        self.trees, self.oob_masks = [], []
        # SeedSequence(seed).spawn(k): k independent child seeds made from one seed
        # ('Randomness you can repeat'): tree t always gets the same draws.
        for child in np.random.SeedSequence(self.seed).spawn(self.n_trees):
            rng = np.random.default_rng(child)
            rows, out_of_bag = bootstrap_rows(len(X), rng)
            tree = RandomColumnsTree(
                self.max_features, rng, min_samples_leaf=self.min_samples_leaf
            ).fit(X[rows], y[rows])
            self.trees.append(tree)
            self.oob_masks.append(out_of_bag)
        return self

    def predict_late(self, X: np.ndarray) -> np.ndarray:
        """The forest's chance of late for every row: the average of the trees' chances."""
        # YOUR CODE: the mean over the trees of late_chance(tree, X), one number per row.
        return np.zeros(len(X))

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Two columns, as scikit-learn: the chance of on time and the chance of late (given)."""
        p = self.predict_late(X)
        return np.column_stack([1 - p, p])

    def oob_late(self, X: np.ndarray) -> np.ndarray:
        """Out of bag: each TRAINING row's average over the trees that never drew it.

        In:  X, the same training rows that fit() received, in the same order.
        Out: one chance of late per row; NaN for a row that every tree drew.
        """
        total = np.zeros(len(X))  # the sum of the out-of-bag chances of each row
        count = np.zeros(len(X))  # how many trees left each row out
        for tree, out_of_bag in zip(self.trees, self.oob_masks, strict=True):
            # YOUR CODE: add this tree's chances for its out-of-bag rows only to their
            # totals, and count one more tree for those rows.
            pass
        with np.errstate(invalid="ignore"):  # 0 / 0 gives NaN without a warning
            return total / count


# ---------------------------------------------------------------------------------------------
# 4. Run it
# ---------------------------------------------------------------------------------------------


def main() -> None:
    """Your bootstrap on eight orders, then your forest on the shop (given)."""
    rows, oob = bootstrap_rows(8, np.random.default_rng(0))
    names = np.array(list("ABCDEFGH"))
    print(f"eight orders  drawn {' '.join(names[rows])}, out of bag {' '.join(names[oob])}")

    import psycopg  # the PostgreSQL driver: imported here to recognize its errors

    from orbit.models.delivery.data import LABEL
    from orbit.models.delivery.features import FEATURES
    from orbit.models.delivery.train import load_examples
    from scratch.metrics.roc import roc_auc_by_ranks

    try:
        orders = load_examples()
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    when = orders["order_purchase_timestamp"]
    fit = orders[when < "2018-03-01"]
    val = orders[(when >= "2018-03-01") & (when < "2018-06-01")]
    X, y = fit[FEATURES].to_numpy(float), fit[LABEL].to_numpy().astype(int)
    Xv, yv = val[FEATURES].to_numpy(float), val[LABEL].to_numpy().astype(int)
    print(f"the shop      {len(y):,} fit orders, {len(yv):,} validation orders (March to May)")
    forest = Forest(n_trees=50, max_features=1, min_samples_leaf=800, seed=0).fit(X, y)
    one_tree = roc_auc_by_ranks(yv, late_chance(forest.trees[0], Xv))
    oob = forest.oob_late(X)
    seen = ~np.isnan(oob)
    print(f"  one tree of the forest:   validation AUC {one_tree:.4f}")
    print(
        f"  the forest of 50 trees:   validation AUC {roc_auc_by_ranks(yv, forest.predict_late(Xv)):.4f}"
    )
    print(
        f"  out of bag (fit orders):  AUC {roc_auc_by_ranks(y[seen], oob[seen]):.4f} "
        f"on {seen.mean():.2%} of the rows"
    )


if __name__ == "__main__":
    main()
