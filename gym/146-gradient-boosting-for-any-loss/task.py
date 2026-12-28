"""Your task for 'Gradient boosting for any loss': teach the boosting of 'Boosting on stumps' to
give probabilities. Each tree learns the slope of the log loss, its leaves take one Newton
step, and each tree may learn from a random share of the rows.

Fill in the four places marked "# YOUR CODE". Each needs one to four lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/146-gradient-boosting-for-any-loss

The tests say which function is still wrong. When all of them pass, run your boosting on the
page's six orders and on the shop (about half a minute; the shop part needs the database and
is skipped without it):

    uv run python gym/146-gradient-boosting-for-any-loss/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version, with the squared and the absolute error, early stopping, staged predictions and
labels of any kind, is in src/scratch/tree/boosting.py.

What this file does:
    1. sigmoid() turns a raw score (a log-odds) into a probability (given).
    2. start_value() is the best single raw score for all rows: the log-odds of the share
       of 1s                                                                   (gap 1).
    3. pseudo_residuals() is the negative slope of the log loss for every row: y - p
                                                                               (gap 2).
    4. newton_leaf_values() gives every leaf of a new tree one Newton step:
       sum(y - p) / sum(p (1 - p)) over the rows in that leaf                  (gap 3).
    5. BoostedClassifier.fit() runs the loop: pseudo-residuals, a random share of the rows
       (row sampling), a regression tree fit to them, Newton leaves, a shrunk step (gap 4);
       predict_proba() and staged_log_loss() read the model (given).
    6. main() runs everything on the six orders and on the shop (given).

Words used below:
    raw score, F    the model's number before it becomes a probability: the LOG-ODDS of a 1,
                    log(p / (1 - p)); 0 means p = 0.5, -2.6 means p = 0.07
    sigmoid         p = 1 / (1 + e^(-F)), from a raw score to a probability
    log loss        the punishment of a probability p for a label y (1 or 0):
                    -[y ln p + (1 - y) ln(1 - p)]; lower is better
    pseudo-residual the negative gradient (slope turned around) of the loss at one row: the
                    direction in which that row's raw score should move; for the log loss,
                    y - p ("the label minus the probability")
    Newton step     a step that uses the slope and the curvature of the loss; for a leaf of
                    the log loss, sum of (y - p) divided by sum of p (1 - p)
    leaf            a node of a tree that asks nothing; tree.apply(X) gives every row's leaf
                    number, and tree.nodes_.value[leaf, 0] is what the leaf adds
    learning rate   the factor every tree is multiplied by before it is added (shrinkage)
    subsample       the share of the rows each tree learns from, drawn at random without
                    replacement for every tree; 1.0 = all rows
    seed            the start number of a random generator: the same seed, the same draws
"""

import numpy as np

from scratch.tree.tree import RegressionTree

EPSILON = float(np.finfo(np.float64).eps)  # about 2.2e-16: keeps a share away from 0 and 1


def sigmoid(raw) -> np.ndarray:
    """p = 1 / (1 + e^(-raw)), safe for very large or very small raw (given).

    Example: sigmoid(0) = 0.5, sigmoid(-2) = 0.1192, sigmoid(1) = 0.7311.
    """
    return np.exp(-np.logaddexp(0.0, -np.asarray(raw, dtype=float)))


def start_value(y: np.ndarray) -> float:
    """The log-odds of the share of 1s: the raw score every row starts from.

    In:  y, the labels (1 or 0).
    Out: log(share / (1 - share)), with share = the mean of y kept between EPSILON and
         1 - EPSILON (np.clip), so that all-0 or all-1 labels do not give an infinite start.
    Example: 3 late orders of 6 give log(0.5 / 0.5) = 0.0; 6.6% late gives -2.65.
    """
    # YOUR CODE (gap 1): two lines, replacing the line below.
    return 0.0


def pseudo_residuals(y: np.ndarray, raw: np.ndarray) -> np.ndarray:
    """The negative gradient of the log loss for every row: y - p, with p = sigmoid(raw).

    Example: a late order (y = 1) at p = 0.5 gives +0.5; an on-time order at p = 0.2, -0.2.
    """
    # YOUR CODE (gap 2): one line, replacing the line below.
    return np.zeros(len(y))


def newton_leaf_values(leaf_of_row: np.ndarray, y: np.ndarray, p: np.ndarray, n_nodes: int):
    """One Newton step for every node: sum of (y - p) / sum of p (1 - p) over its rows.

    In:  leaf_of_row, the leaf number of every row (from tree.apply()); the labels y; the
         probabilities p = sigmoid(raw) before this tree; n_nodes, the number of nodes.
    Out: an array of n_nodes values. A node with no row (an inner node), or whose rows all
         have p (1 - p) = 0, gets 0.
    Example (the page's six orders, all at p = 0.5): the near leaf holds two on-time orders,
    (-0.5 - 0.5) / (0.25 + 0.25) = -2.0; the far leaf holds 3 late and 1 on time,
    (0.5 + 0.5 + 0.5 - 0.5) / (4 x 0.25) = +1.0.
    """
    values = np.zeros(n_nodes)
    # YOUR CODE (gap 3): three lines. np.bincount(leaf_of_row, weights=w, minlength=n_nodes)
    # adds up w for the rows of every node number. Compute the numerator (weights y - p) and
    # the denominator (weights p (1 - p)), then fill values where the denominator is above
    # 1e-150 with numerator / denominator (leave the others at 0).
    return values


class BoostedClassifier:
    """Boosting with the log loss: raw = start + learning_rate x (tree_1 + tree_2 + ...)."""

    def __init__(
        self,
        n_trees: int = 100,
        learning_rate: float = 0.1,
        max_depth: int = 3,
        min_samples_leaf: int = 1,
        subsample: float = 1.0,
        seed: int = 0,
    ) -> None:
        self.n_trees = n_trees
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.min_samples_leaf = min_samples_leaf
        self.subsample = subsample
        self.seed = seed
        self.start = 0.0  # set by fit()
        self.trees: list[RegressionTree] = []

    def fit(self, X: np.ndarray, y: np.ndarray) -> "BoostedClassifier":
        """Fit the trees one after another, each to the slope of the log loss. Returns self.

        In:  X, one row per order and one column per input (NaN = missing: the tree sends it
             to a side); y, 1 (late) or 0 (on time) per row.
        """
        y = np.asarray(y, dtype=float)
        n = len(y)
        n_rows = max(1, int(self.subsample * n))  # rows per tree, as scikit-learn counts them
        rng = np.random.default_rng(self.seed)
        self.start = start_value(y)
        raw = np.full(n, self.start)  # every row starts at the log-odds of the share of 1s
        self.trees = []
        for _ in range(self.n_trees):
            target = pseudo_residuals(y, raw)
            if n_rows < n:
                rows = np.sort(rng.choice(n, size=n_rows, replace=False))  # a random share
            else:
                rows = np.arange(n)  # all rows: nothing random
            # YOUR CODE (gap 4): four lines, replacing the "tree = ..." line below.
            # - a regression tree fit to the pseudo-residuals of the drawn rows only:
            #   RegressionTree(max_depth=..., min_samples_leaf=...).fit(X[rows], target[rows]);
            # - its leaves set to Newton steps, computed from the drawn rows only:
            #   tree.nodes_.value[:, 0] = newton_leaf_values(tree.apply(X[rows]), y[rows],
            #   sigmoid(raw[rows]), tree.nodes_.n_nodes);
            # - EVERY row's raw score moved by learning_rate x its leaf value (tree.predict(X)).
            tree = RegressionTree(max_depth=0).fit(X[rows], 0.0 * target[rows])  # learns nothing
            self.trees.append(tree)
        return self

    def raw_scores(self, X: np.ndarray) -> np.ndarray:
        """The log-odds for every row: start + learning_rate x the sum of the trees (given)."""
        total = sum((tree.predict(X) for tree in self.trees), np.zeros(len(X)))
        return self.start + self.learning_rate * total

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """The chance of a 1 for every row: sigmoid of the raw score (given)."""
        return sigmoid(self.raw_scores(X))


def log_loss(y: np.ndarray, p: np.ndarray) -> float:
    """The mean log loss of probabilities p for labels y (given)."""
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def staged_log_loss(model: BoostedClassifier, X: np.ndarray, y: np.ndarray) -> list[float]:
    """The log loss after 0, 1, 2, ... trees: one pass over the trees (given)."""
    raw = np.full(len(X), model.start)
    losses = [log_loss(y, sigmoid(raw))]
    for tree in model.trees:
        raw = raw + model.learning_rate * tree.predict(X)
        losses.append(log_loss(y, sigmoid(raw)))
    return losses


def auc(y: np.ndarray, scores: np.ndarray) -> float:
    """ROC-AUC by ranks ('ROC-AUC by hand'), ties sharing their ranks (given)."""
    from scratch.metrics.roc import roc_auc_by_ranks

    return roc_auc_by_ranks(y, scores)


def main() -> None:
    """Run your boosting on the page's six orders and on the shop (given)."""
    # 1. The page's six made-up orders: distance (km) -> late (1) or on time (0).
    X6 = np.array([[100.0], [200.0], [300.0], [400.0], [500.0], [600.0]])
    late6 = np.array([0, 0, 1, 0, 1, 1])
    one = BoostedClassifier(n_trees=1, learning_rate=1.0, max_depth=1).fit(X6, late6)
    print(
        f"six orders  start {one.start:.4f}, p after one stump {np.round(one.predict_proba(X6), 4)}"
    )
    two = BoostedClassifier(n_trees=2, learning_rate=1.0, max_depth=1).fit(X6, late6)
    print(f"            after two stumps {np.round(two.predict_proba(X6), 4)}")
    print(
        "            (page: 0.1192 twice, 0.7311 four times; then 0.0406 0.0406 0.4598 0.4598 0.9143 0.9143)"
    )

    # 2. The shop: the late label, fit before March 2018, scored on March to May.
    import psycopg  # the PostgreSQL driver: imported here to recognize its errors

    from orbit.models.delivery.features import FEATURES
    from orbit.models.delivery.train import load_examples

    try:
        orders = load_examples()
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    when = orders["order_purchase_timestamp"]
    fit = when < "2018-03-01"
    val = (when >= "2018-03-01") & (when < "2018-06-01")
    X, y = orders.loc[fit, FEATURES].to_numpy(float), orders.loc[fit, "late"].to_numpy(float)
    Xv, yv = orders.loc[val, FEATURES].to_numpy(float), orders.loc[val, "late"].to_numpy(float)
    print(f"the shop    {len(y):,} fit orders, {len(yv):,} validation orders (March to May)")
    # The page's choice: depth-6 trees with leaves of at least 1,000 orders, 74 trees.
    for share in (1.0, 0.2):
        model = BoostedClassifier(
            n_trees=74, max_depth=6, min_samples_leaf=1000, subsample=share, seed=0
        ).fit(X, y)
        losses = staged_log_loss(model, Xv, yv)
        p = model.predict_proba(Xv)
        print(
            f"  subsample {share}: validation log loss 0 trees {losses[0]:.4f}, 10 trees "
            f"{losses[10]:.4f}, 74 trees {losses[74]:.4f}; AUC {auc(yv, p):.4f}; mean chance "
            f"{p.mean():.4f} (share late {yv.mean():.4f})"
        )


if __name__ == "__main__":
    main()
