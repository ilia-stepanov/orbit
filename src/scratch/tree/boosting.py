"""Boosting, by hand: many small trees, each one trained on the mistakes still left ('Boosting on
stumps'), for any loss, with probabilities, row sampling and early stopping ('Gradient boosting
for any loss').

A forest ('A forest of random trees') grows many big trees side by side and lets them vote.
Boosting does the opposite: it grows small trees ONE AFTER ANOTHER, and each new tree learns
what the trees before it still get wrong. With the squared error, "what is still wrong" is the
RESIDUAL of every row: the true value minus the prediction so far. The recipe:

    1. Start from one number for every row: the mean of the training targets.
    2. Compute the residuals: y - prediction.
    3. Fit a small regression tree to the residuals (here a STUMP: a tree with one question).
    4. Add the tree's predictions to the prediction so far, multiplied by a small number, the
       LEARNING RATE (also called shrinkage), for example 0.1.
    5. Go back to 2, as many times as there are trees (n_estimators).

The prediction for a new row is the start value plus learning rate x (the sum of all trees).

For ANY loss (Friedman, 2001), the same recipe with three words changed:
    1. start from the loss's best single number (the mean for the squared error, the median
       for the absolute error, the log-odds of the share of 1s for the log loss);
    2. compute the NEGATIVE GRADIENT of the loss for every row, the PSEUDO-RESIDUALS: the
       direction in which each row's raw prediction should move to lower the loss (for the
       squared error they are the residuals, for the log loss y - p, for the absolute error
       the sign of y - F);
    3. fit a regression tree to them, then let the loss choose the best value for each leaf
       (the log loss: one Newton step, sum(y - p) / sum(p (1 - p)) over the leaf's rows; the
       absolute error: the median of the leaf's residuals).

Use it from Python:

    import numpy as np
    from scratch.tree.boosting import GradientBoostingRegressor, additive_parts

    X = np.array([[1.0], [2.0], [3.0], [4.0], [5.0], [6.0]])
    y = np.array([3.0, 4.0, 5.0, 9.0, 10.0, 11.0])
    model = GradientBoostingRegressor(n_estimators=3, learning_rate=0.5).fit(X, y)
    print(model.init_)                       # 7.0: the mean, the start for every row
    print(model.predict([[2.0]]))            # [4.125]: 7 - 0.5 x 3 - 0.5 x 1.5 - 0.5 x 1.25
    for stage in model.staged_predict([[2.0]]):
        print(stage)                         # [5.5], then [4.75], then [4.125]
    constant, parts = additive_parts(model)  # stumps: one step function per input column
    print(parts[0]([2.0, 5.0]))              # [-2.875  2.5625]: what column 0 adds

    from scratch.tree.boosting import GradientBoostingClassifier

    late = np.array([0, 0, 1, 0, 1, 1])
    clf = GradientBoostingClassifier(n_estimators=1, learning_rate=1.0, max_depth=1).fit(X, late)
    print(clf.init_)                         # 0.0: log(0.5 / 0.5), half of the rows are 1
    print(clf.predict_proba([[1.0]])[:, 1])  # [0.1192]: the leaf's Newton step -2.0, sigmoid
    model = GradientBoostingClassifier(
        n_estimators=500, subsample=0.5, random_state=0, n_iter_no_change=10
    ).fit(X_fit, y_fit, eval_set=(X_val, y_val))  # stops when validation stops improving

What this file does:
    1. The losses, as the four functions boosting needs: the start value, the loss, the
       negative gradient (the pseudo-residuals) and a hook that sets the leaf values of a new
       tree. SquaredError ('Boosting on stumps'), LogLoss for a yes/no label (the binomial
       deviance, with probabilities) and AbsoluteError (a loss that big mistakes cannot bend).
    2. GradientBoosting.fit(): the recipe above, with the regression tree of 'Grow the tree,
       then stop it' (max_depth=1 makes it a stump), keeping the training loss after every
       tree in train_loss_. Two options: SUBSAMPLE, each tree learns from a random share of
       the rows drawn without replacement (stochastic gradient boosting, Friedman 2002), and
       EARLY STOPPING, fit() watches the loss on validation rows after every tree and stops
       when it has not improved for n_iter_no_change trees (scikit-learn's rule).
    3. predict() and staged_predict(): the sum of the start value and the shrunken trees; the
       staged version gives the prediction after 1, 2, 3, ... trees, to watch the error fall
       on training rows and on validation rows.
    4. GradientBoostingRegressor: the squared error (or the absolute error) and stumps by
       default. GradientBoostingClassifier: the log loss, depth-3 trees by default (as
       scikit-learn), predict_proba() turning the raw sum into a probability with the sigmoid.
    5. additive_parts(): a model made of stumps is a sum of one function per input (each stump
       asks about one column only); this returns each input's function, a staircase, so you
       can draw what the model learned about the distance, the weight and the promise.

Words used below:
    boosting        building a model as a sum of many weak models, each fit after the others
                    to what they still get wrong
    weak learner    a model only a little better than guessing the average; here a stump
    stump           a decision tree with one question and two leaves (max_depth=1)
    residual        true value - prediction, for one row; negative = the model said too much
    raw prediction  the model's number before any conversion, called F; for the squared error
                    it is the prediction itself, for the log loss it is the LOG-ODDS of a 1,
                    log(p / (1 - p)), any number from minus to plus infinity
    sigmoid         p = 1 / (1 + e^(-F)): turns a raw prediction into a probability between 0
                    and 1 ('Logistic regression by hand'); 0 becomes 0.5
    log loss        the punishment of a probability p for a label y (1 or 0):
                    -[y ln p + (1 - y) ln(1 - p)]; scikit-learn's train_score_ for this loss
                    is twice it, the BINOMIAL DEVIANCE
    learning rate   the factor every tree is multiplied by before it is added (0 < rate <= 1);
                    smaller steps need more trees; also called SHRINKAGE
    stage           the model after its first m trees; stage 0 is the start value alone
    negative gradient   the direction in which each row's prediction should move to lower the
                    loss fastest; for the squared error (y - F)^2 / 2 it is y - F, the residual
    pseudo-residual the negative gradient of the loss at one row: what the next tree is fit to
    Newton step     a step that uses the slope AND the curvature (the second derivative) of
                    the loss: step = -slope / curvature; for the log loss in one leaf,
                    sum(y - p) / sum(p (1 - p))
    subsample       the share of the rows each tree learns from, drawn at random without
                    replacement for every tree (1.0 = all rows, the deterministic recipe)
    early stopping  stopping the trees when the loss on validation rows has not improved by
                    more than tol for n_iter_no_change trees in a row
    additive model  a prediction that is a sum of one function per input, with no term that
                    looks at two inputs at once: what a model of stumps is
    NaN             a missing value; the tree of 'Grow the tree, then stop it' sends it to the
                    side chosen in training, so boosting accepts it too (scikit-learn's
                    GradientBoostingRegressor and GradientBoostingClassifier refuse NaN; its
                    HistGradientBoosting models accept it)

The rule of scratch: NumPy only (and our own trees). tests/test_scratch_tree_boosting.py
compares the predictions, stage by stage, with scikit-learn's GradientBoostingRegressor with
the same settings (loss="squared_error", the same learning rate, max_depth and number of trees);
tests/test_scratch_tree_boosting_loss.py compares the log loss with GradientBoostingClassifier,
the absolute error with GradientBoostingRegressor(loss="absolute_error") and early stopping
with scikit-learn's n_iter_no_change, and checks what row sampling promises.
"""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from scratch.tree.tree import LEAF, RegressionTree

# A probability is kept this far from 0 and 1 when it becomes a log-odds, as scikit-learn does
# (about 2.2e-16, the gap between 1.0 and the next float64 number): log(0) would be -infinity.
EPSILON = float(np.finfo(np.float64).eps)

# ---------------------------------------------------------------------------------------------
# 1. The losses: what boosting needs to know about each
# ---------------------------------------------------------------------------------------------


class SquaredError:
    """The squared error, as boosting uses it.

    Boosting needs four things from a loss, and every loss of this file gives the same four:
        initial_value(y)        the best single number for all rows, the start of the model
        loss(y, raw)            how bad the predictions are, one number (lower is better)
        negative_gradient(y, raw)   for every row, the direction that lowers the loss: what
                                the next tree is fit to (the pseudo-residuals)
        update_leaves(...)      a chance to change the leaf values of the new tree; the squared
                                error keeps them as they are (see below)
    """

    name = "squared_error"

    def initial_value(self, y: np.ndarray) -> float:
        """The mean of the targets: the single number with the smallest squared error."""
        return float(np.mean(y))

    def loss(self, y: np.ndarray, raw: np.ndarray) -> float:
        """The mean squared error, mean of (y - raw)^2 (the number in scikit-learn's train_score_)."""
        return float(np.mean((y - raw) ** 2))

    def negative_gradient(self, y: np.ndarray, raw: np.ndarray) -> np.ndarray:
        """The residuals y - raw.

        The loss of one row, written with a half to make the slope clean, is (y - F)^2 / 2. Its
        slope with respect to the prediction F is -(y - F). The NEGATIVE slope, the way down, is
        y - F: the residual. So "fit the next tree to the residuals" and "fit it to the negative
        gradient" are the same thing for this loss ('Gradient boosting for any loss' uses the
        second wording for every loss).
        """
        return y - raw

    def update_leaves(
        self, tree: RegressionTree, leaf_of_row: np.ndarray, y: np.ndarray, raw: np.ndarray
    ) -> None:
        """Change the leaf values of a new tree, in place; nothing to do for the squared error.

        The tree was fit to the residuals, so each leaf already holds the mean residual of its
        rows, which is the best step for those rows under the squared error. Other losses
        rewrite tree.nodes_.value here, using leaf_of_row (the leaf of every training row, from
        tree.apply()).
        """


def sigmoid(raw) -> np.ndarray:
    """p = 1 / (1 + e^(-raw)), computed without overflow for very large or very small raw.

    Written as e^(-log(1 + e^(-raw))): np.logaddexp(0, -raw) is log(e^0 + e^(-raw)) computed
    safely, so raw = -1,000 gives 0 instead of a warning. Example: sigmoid(0) = 0.5,
    sigmoid(-2) = 0.1192, sigmoid(log(3)) = 0.75.
    """
    return np.exp(-np.logaddexp(0.0, -np.asarray(raw, dtype=np.float64)))


class LogLoss:
    """The log loss of a yes/no label (y is 1 or 0), with the raw prediction F as the log-odds.

    The model's probability of a 1 is p = sigmoid(F). Then, for one row:
        loss            -[y ln p + (1 - y) ln(1 - p)], written in F as ln(1 + e^F) - y F
        slope along F   p - y   (the sigmoid's own slope cancels, as in 'Logistic regression
                        by hand')
        curvature       p (1 - p)   (how fast the slope changes; at most 0.25, at p = 0.5)
    So the pseudo-residual, the negative slope, is y - p: "the label minus the probability".
    Example: a late order (y = 1) given p = 0.2 has pseudo-residual 0.8; an on-time order given
    p = 0.2 has -0.2.

    scikit-learn calls it HalfBinomialLoss inside and "log_loss" outside; its train_score_ for
    this loss is the BINOMIAL DEVIANCE, twice the mean log loss of loss() below.
    """

    name = "log_loss"

    def initial_value(self, y: np.ndarray) -> float:
        """The log-odds of the share of 1s: the single raw number with the smallest log loss.

        Example: 6.77% of the orders late gives log(0.0677 / 0.9323) = -2.62, and
        sigmoid(-2.62) = 0.0677 again. The share is kept between EPSILON and 1 - EPSILON so
        that a label that is all 0s or all 1s does not give an infinite start.
        """
        share = float(np.clip(np.mean(y), EPSILON, 1 - EPSILON))
        return float(np.log(share / (1 - share)))

    def loss(self, y: np.ndarray, raw: np.ndarray) -> float:
        """The mean log loss, mean of ln(1 + e^F) - y F (natural logarithms; lower is better).

        np.logaddexp(0, F) is ln(1 + e^F) without overflow. Always saying the share of 1s, r,
        scores -[r ln r + (1 - r) ln(1 - r)]: 0.2443 for r = 0.0677.
        """
        return float(np.mean(np.logaddexp(0.0, raw) - y * raw))

    def negative_gradient(self, y: np.ndarray, raw: np.ndarray) -> np.ndarray:
        """The pseudo-residuals y - p, with p = sigmoid(raw)."""
        return y - sigmoid(raw)

    def update_leaves(
        self, tree: RegressionTree, leaf_of_row: np.ndarray, y: np.ndarray, raw: np.ndarray
    ) -> None:
        """Set every leaf to one Newton step: sum of (y - p) / sum of p (1 - p) over its rows.

        The tree was fit to the pseudo-residuals y - p, so its leaves hold their MEAN, which is
        not the best step for the log loss: the mean of y - p treats a row at p = 0.5 and a
        row at p = 0.01 alike, though moving the log-odds by 1 changes the first p far more.
        The best value v for one leaf would make the sum of the slopes zero; one Newton step
        from v = 0 gives v = (sum of slopes turned around) / (sum of curvatures). This is what
        Friedman (2001) and scikit-learn do. Example: a leaf of two rows, both at p = 0.5,
        labels 0 and 0: (-0.5 - 0.5) / (0.25 + 0.25) = -2.0, so their log-odds fall by 2
        (times the learning rate). A leaf whose rows all have p of exactly 0 or 1 has no
        curvature; its value is set to 0, as in scikit-learn (no step can lower its loss).
        """
        p = sigmoid(raw)
        n_nodes = tree.nodes_.n_nodes
        # np.bincount adds up, for every node number, the values of the rows in that node.
        numerator = np.bincount(leaf_of_row, weights=y - p, minlength=n_nodes)
        denominator = np.bincount(leaf_of_row, weights=p * (1 - p), minlength=n_nodes)
        values = np.zeros(n_nodes)  # inner nodes get 0, as in scikit-learn: no row ends there
        safe = np.abs(denominator) > 1e-150
        values[safe] = numerator[safe] / denominator[safe]
        tree.nodes_.value[:, 0] = values


def lower_median(values: np.ndarray) -> float:
    """The middle value; for an even count, the LOWER of the two middle values.

    This is the 50th percentile scikit-learn's boosting uses for the leaves of the absolute
    error (its _weighted_percentile with all weights 1): [1, 2, 3, 4] gives 2, not 2.5.
    """
    ordered = np.sort(values)
    return float(ordered[(len(ordered) - 1) // 2])


class AbsoluteError:
    """The absolute error |y - F|: a loss that one huge mistake cannot dominate.

    'Losses: how a model is punished': a parcel lost for a month costs 10 times a 3-day miss
    here, not 100 times as under the squared error. For boosting:
        start           the median of y (the number with the smallest total absolute error)
        pseudo-residual the sign of y - F: +1 if the prediction is too low, -1 if too high
                        (the size of the miss does not count, only its direction)
        leaf value      the median of the residuals y - F of the leaf's rows (the tree was
                        fit to the signs, which say where to split but not how far to move)
    scikit-learn's loss="absolute_error"; it takes the lower middle value in a leaf with an
    even number of rows (lower_median()), and the usual median (the mean of the two middle
    values) for the start. We do the same, so the two agree.
    """

    name = "absolute_error"

    def initial_value(self, y: np.ndarray) -> float:
        """The median of the targets."""
        return float(np.median(y))

    def loss(self, y: np.ndarray, raw: np.ndarray) -> float:
        """The mean absolute error, mean of |y - raw| (scikit-learn's train_score_)."""
        return float(np.mean(np.abs(y - raw)))

    def negative_gradient(self, y: np.ndarray, raw: np.ndarray) -> np.ndarray:
        """The sign of y - raw: +1, -1, or 0 where the prediction is exactly right."""
        return np.sign(y - raw)

    def update_leaves(
        self, tree: RegressionTree, leaf_of_row: np.ndarray, y: np.ndarray, raw: np.ndarray
    ) -> None:
        """Set every leaf to the (lower) median of y - raw over the training rows that reached it."""
        residual = y - raw
        for leaf in np.flatnonzero(tree.nodes_.is_leaf):
            rows = leaf_of_row == leaf
            if rows.any():
                tree.nodes_.value[leaf, 0] = lower_median(residual[rows])


LOSSES = {"squared_error": SquaredError, "absolute_error": AbsoluteError, "log_loss": LogLoss}


# ---------------------------------------------------------------------------------------------
# 2. The model: a start value, a list of trees, a learning rate
# ---------------------------------------------------------------------------------------------


class GradientBoosting:
    """An additive model: init_ + learning_rate x (tree_1(x) + tree_2(x) + ... + tree_M(x)).

    Settings (scikit-learn's names):
        loss                an object like SquaredError or LogLoss (default: the squared error)
        n_estimators        M, the most trees, one after another
        learning_rate       the factor every tree is multiplied by (scikit-learn's default 0.1)
        max_depth           the depth of each tree; 1 = stumps (scikit-learn's default is 3)
        min_samples_split, min_samples_leaf   the brakes of each tree ('Grow the tree, then
                            stop it'), passed on unchanged
        subsample           the share of the rows each tree learns from (default 1.0 = all);
                            below 1, every tree draws int(subsample x n) rows at random,
                            without replacement: stochastic gradient boosting (Friedman, 2002)
        random_state        the seed of those draws (None = different every time); with
                            subsample=1.0 nothing is random and the seed does not matter
        n_iter_no_change    None (default) = always fit n_estimators trees; a number k = early
                            stopping: fit() needs eval_set, and stops after the first tree whose
                            validation loss is not lower, by more than tol, than at least one of
                            the k losses kept before it (scikit-learn's rule, see fit())
        tol                 the improvement that counts for early stopping (default 1e-4, as
                            scikit-learn; in the units of loss.loss())

    After fit():
        init_           the start value (the mean of the training targets, or the log-odds...)
        trees_          the fitted RegressionTree objects, in order
        n_estimators_   how many trees were fit (fewer than n_estimators after early stopping)
        train_loss_     the training loss after each tree (on the rows each tree learned from
                        when subsample < 1, as scikit-learn's train_score_)
        validation_loss_    with eval_set: the validation loss after each tree, the staged
                        score that early stopping watches
        n_features_in_  the number of input columns
    """

    def __init__(
        self,
        loss=None,
        n_estimators: int = 100,
        learning_rate: float = 0.1,
        max_depth: int | None = 1,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        *,
        subsample: float = 1.0,
        random_state=None,
        n_iter_no_change: int | None = None,
        tol: float = 1e-4,
    ) -> None:
        if n_estimators < 1:
            raise ValueError("n_estimators must be at least 1")
        if not 0.0 < learning_rate:
            raise ValueError("learning_rate must be above 0")
        if not 0.0 < subsample <= 1.0:
            raise ValueError("subsample must be above 0 and at most 1")
        if n_iter_no_change is not None and n_iter_no_change < 1:
            raise ValueError("n_iter_no_change must be None or at least 1")
        self.loss = loss if loss is not None else SquaredError()
        self.n_estimators = n_estimators
        self.learning_rate = learning_rate
        self.max_depth = max_depth
        self.min_samples_split = min_samples_split
        self.min_samples_leaf = min_samples_leaf
        self.subsample = subsample
        self.random_state = random_state
        self.n_iter_no_change = n_iter_no_change
        self.tol = tol

    def _new_tree(self) -> RegressionTree:
        """One weak learner: a regression tree with this model's depth and brakes."""
        return RegressionTree(
            max_depth=self.max_depth,
            min_samples_split=self.min_samples_split,
            min_samples_leaf=self.min_samples_leaf,
        )

    def _prepare_target(self, y) -> np.ndarray:
        """The targets as float numbers (the classifier turns its two labels into 0 and 1)."""
        y = np.asarray(y, dtype=np.float64)
        if np.isnan(y).any():
            raise ValueError("y has missing values")
        return y

    def fit(self, X, y, eval_set=None) -> "GradientBoosting":
        """Fit the trees one after another, each to what the trees before it still get wrong.

        In:  X, a table with one row per example and one column per input (NaN = missing);
             y, one number per row (0/1 labels for the log loss);
             eval_set, optional (X_val, y_val): validation rows; the loss on them is recorded
             after every tree in validation_loss_, and early stopping (n_iter_no_change)
             watches it.
        Out: self, with init_, trees_, n_estimators_, train_loss_ (and validation_loss_).
        """
        X = np.asarray(X, dtype=np.float64)
        if X.ndim != 2 or len(X) != len(y) or len(X) == 0:
            raise ValueError("X must be a non-empty table with one row per target")
        y = self._prepare_target(y)
        if self.n_iter_no_change is not None and eval_set is None:
            raise ValueError("early stopping (n_iter_no_change) needs eval_set=(X_val, y_val)")
        self.n_features_in_ = X.shape[1]
        if eval_set is not None:
            X_val = self._check_columns(np.asarray(eval_set[0], dtype=np.float64))
            y_val = self._prepare_target(eval_set[1])
            if len(X_val) != len(y_val) or len(X_val) == 0:
                raise ValueError("eval_set must be a non-empty (X_val, y_val) of equal length")
        n = len(y)
        n_inbag = max(1, int(self.subsample * n))  # rows per tree, as scikit-learn counts them
        rng = np.random.default_rng(self.random_state)
        # Step 1: every row starts at the same number, the loss's best constant (the mean).
        self.init_ = self.loss.initial_value(y)
        raw = np.full(n, self.init_)
        if eval_set is not None:
            raw_val = np.full(len(y_val), self.init_)
            self.validation_loss_: list[float] = []
            # Early stopping keeps the last k validation losses, starting at "infinitely bad".
            history = np.full(self.n_iter_no_change or 1, np.inf)
        self.trees_: list[RegressionTree] = []
        self.train_loss_: list[float] = []
        for m in range(self.n_estimators):
            # Step 2: what is still wrong, row by row (the residuals for the squared error,
            # y - p for the log loss): the pseudo-residuals.
            target = self.loss.negative_gradient(y, raw)
            if n_inbag < n:
                # Row sampling: this tree learns from a random share of the rows, drawn
                # without replacement; the other rows still get its prediction below.
                rows = np.sort(rng.choice(n, size=n_inbag, replace=False))
                tree = self._new_tree().fit(X[rows], target[rows])
                leaf_of_row = tree.apply(X)  # the leaf of EVERY training row
                self.loss.update_leaves(tree, leaf_of_row[rows], y[rows], raw[rows])
            else:
                rows = None
                # Step 3: a small tree learns them. Its leaves hold the mean of their rows.
                tree = self._new_tree().fit(X, target)
                leaf_of_row = tree.apply(X)  # which leaf each training row reached
                # The loss may set better leaf values (nothing for the squared error).
                self.loss.update_leaves(tree, leaf_of_row, y, raw)
            # Step 4: add the tree, shrunk by the learning rate, to every row's prediction.
            raw = raw + self.learning_rate * tree.nodes_.value[leaf_of_row, 0]
            self.trees_.append(tree)
            if rows is None:
                self.train_loss_.append(self.loss.loss(y, raw))
            else:  # scikit-learn's train_score_ with subsample < 1: the loss on the drawn rows
                self.train_loss_.append(self.loss.loss(y[rows], raw[rows]))
            if eval_set is not None:
                raw_val = raw_val + self.learning_rate * tree.predict(X_val)
                score = self.loss.loss(y_val, raw_val)
                self.validation_loss_.append(score)
                if self.n_iter_no_change is not None:
                    # scikit-learn's rule: go on while this tree's validation loss beats at
                    # least one of the last k kept losses by more than tol; then keep it in
                    # place of the oldest. Otherwise stop (this tree stays in the model).
                    if np.any(score + self.tol < history):
                        history[m % len(history)] = score
                    else:
                        break
        self.n_estimators_ = len(self.trees_)
        return self

    def _check_columns(self, X: np.ndarray) -> np.ndarray:
        """X itself, if it is a table with the training's number of columns; else a clear error."""
        if X.ndim != 2 or X.shape[1] != self.n_features_in_:
            raise ValueError(f"X must be a table with {self.n_features_in_} columns")
        return X

    def _check_fitted(self, X) -> np.ndarray:
        """X as a float table with the training's number of columns, or a clear error."""
        if not hasattr(self, "trees_"):
            raise RuntimeError("call fit() first")
        return self._check_columns(np.asarray(X, dtype=np.float64))

    def staged_raw_predict(self, X) -> Iterator[np.ndarray]:
        """The raw prediction after 1, 2, ..., M trees (a generator: one array per stage).

        The same running sum as fit(): start at init_, add learning_rate x tree(x) per tree.
        Stage 0 (the start value alone) is not yielded, as in scikit-learn.
        """
        X = self._check_fitted(X)
        raw = np.full(len(X), self.init_)
        for tree in self.trees_:
            raw = raw + self.learning_rate * tree.predict(X)
            yield raw

    def raw_predict(self, X) -> np.ndarray:
        """The raw prediction with all the trees: init_ + learning_rate x sum of tree(x)."""
        X = self._check_fitted(X)
        total = np.zeros(len(X))
        for tree in self.trees_:
            total += tree.predict(X)
        return self.init_ + self.learning_rate * total

    def predict(self, X) -> np.ndarray:
        """The prediction for every row; for the squared error, the raw prediction itself."""
        return self.raw_predict(X)

    def staged_predict(self, X) -> Iterator[np.ndarray]:
        """The prediction after 1, 2, ..., M trees: watch the error fall stage by stage."""
        yield from self.staged_raw_predict(X)

    def __repr__(self) -> str:
        extra = ""
        if self.subsample != 1.0:
            extra += f", subsample={self.subsample}, random_state={self.random_state}"
        if self.n_iter_no_change is not None:
            extra += f", n_iter_no_change={self.n_iter_no_change}, tol={self.tol}"
        return (
            f"{type(self).__name__}(loss={self.loss.name!r}, n_estimators={self.n_estimators}, "
            f"learning_rate={self.learning_rate}, max_depth={self.max_depth}, "
            f"min_samples_split={self.min_samples_split}, "
            f"min_samples_leaf={self.min_samples_leaf}{extra})"
        )


class GradientBoostingRegressor(GradientBoosting):
    """Boosting for a number; stumps (max_depth=1) unless told otherwise.

    loss: "squared_error" (default, the mean and the residuals of 'Boosting on stumps') or
    "absolute_error" (the median and the signs), or a loss object.
    """

    def __init__(
        self,
        n_estimators: int = 100,
        learning_rate: float = 0.1,
        max_depth: int | None = 1,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        *,
        loss="squared_error",
        subsample: float = 1.0,
        random_state=None,
        n_iter_no_change: int | None = None,
        tol: float = 1e-4,
    ) -> None:
        if isinstance(loss, str):
            if loss not in ("squared_error", "absolute_error"):
                raise ValueError('loss must be "squared_error" or "absolute_error"')
            loss = LOSSES[loss]()
        super().__init__(
            loss,
            n_estimators,
            learning_rate,
            max_depth,
            min_samples_split,
            min_samples_leaf,
            subsample=subsample,
            random_state=random_state,
            n_iter_no_change=n_iter_no_change,
            tol=tol,
        )


class GradientBoostingClassifier(GradientBoosting):
    """Boosting for a yes/no label with the log loss: probabilities through the sigmoid.

    The two labels (any two values, for example 0 and 1, or "on time" and "late") are sorted;
    the second one is the "1" whose probability the model gives (scikit-learn's rule).
    The raw prediction is the log-odds of that label; predict_proba() turns it into
    [P(first label), P(second label)] for every row. Depth-3 trees by default, as
    scikit-learn's GradientBoostingClassifier (stumps would make it an additive model of
    the log-odds, like logistic regression with staircases instead of straight lines).

    After fit(), in addition: classes_, the two labels in sorted order.
    """

    def __init__(
        self,
        n_estimators: int = 100,
        learning_rate: float = 0.1,
        max_depth: int | None = 3,
        min_samples_split: int = 2,
        min_samples_leaf: int = 1,
        *,
        subsample: float = 1.0,
        random_state=None,
        n_iter_no_change: int | None = None,
        tol: float = 1e-4,
    ) -> None:
        super().__init__(
            LogLoss(),
            n_estimators,
            learning_rate,
            max_depth,
            min_samples_split,
            min_samples_leaf,
            subsample=subsample,
            random_state=random_state,
            n_iter_no_change=n_iter_no_change,
            tol=tol,
        )

    def fit(self, X, y, eval_set=None) -> "GradientBoostingClassifier":
        """Number the two labels 0 and 1 (sorted order), then fit as GradientBoosting does."""
        labels = np.asarray(y)
        self.classes_ = np.unique(labels)
        if len(self.classes_) != 2:
            raise ValueError("GradientBoostingClassifier needs exactly two labels in y")
        if eval_set is not None:
            eval_set = (eval_set[0], self._codes(eval_set[1]))
        return super().fit(X, self._codes(labels), eval_set)

    def _prepare_target(self, y) -> np.ndarray:
        """The codes 0.0 and 1.0 (already made by _codes())."""
        return np.asarray(y, dtype=np.float64)

    def _codes(self, labels) -> np.ndarray:
        """0.0 for the first label of classes_, 1.0 for the second; an unknown label is an error."""
        labels = np.asarray(labels)
        known = np.isin(labels, self.classes_)
        if not known.all():
            raise ValueError(f"unknown label {labels[~known][0]!r}; known: {self.classes_}")
        return (labels == self.classes_[1]).astype(np.float64)

    def decision_function(self, X) -> np.ndarray:
        """The raw prediction: the log-odds of the second label (scikit-learn's name)."""
        return self.raw_predict(X)

    def predict_proba(self, X) -> np.ndarray:
        """(rows, 2): the probability of each label; the second column is sigmoid(raw)."""
        p = sigmoid(self.raw_predict(X))
        return np.column_stack([1 - p, p])

    def staged_predict_proba(self, X) -> Iterator[np.ndarray]:
        """predict_proba() after 1, 2, ..., M trees."""
        for raw in self.staged_raw_predict(X):
            p = sigmoid(raw)
            yield np.column_stack([1 - p, p])

    def predict(self, X) -> np.ndarray:
        """The label with the higher probability (the first one when both are exactly 0.5)."""
        return self.classes_[(self.raw_predict(X) > 0).astype(int)]

    def staged_predict(self, X) -> Iterator[np.ndarray]:
        """predict() after 1, 2, ..., M trees."""
        for raw in self.staged_raw_predict(X):
            yield self.classes_[(raw > 0).astype(int)]


# ---------------------------------------------------------------------------------------------
# 3. A model of stumps is a sum of one function per input
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class StepFunction:
    """What a model of stumps adds for one input column: a sum of steps, a staircase.

    Each stump that asks about this column adds `left` to every row with value <= threshold
    and `right` to the others (already multiplied by the learning rate); a missing value gets
    the side the stump chose in training. Fields, one entry per such stump:
        column          the input column
        thresholds      the stumps' cut points (+inf means "is the value present?")
        left, right     what each stump adds on its yes side and on its no side
        missing_left    where each stump sends a missing value (True = the yes side)
    """

    column: int
    thresholds: np.ndarray
    left: np.ndarray
    right: np.ndarray
    missing_left: np.ndarray

    def __call__(self, values) -> np.ndarray:
        """The function at these values of the column: the sum over its stumps."""
        x = np.asarray(values, dtype=np.float64).reshape(-1, 1)  # one row per value
        with np.errstate(invalid="ignore"):  # NaN <= t is False; replaced on the next line
            goes_left = np.where(np.isnan(x), self.missing_left, x <= self.thresholds)
        return np.where(goes_left, self.left, self.right).sum(axis=1)

    def steps(self) -> tuple[np.ndarray, np.ndarray]:
        """The staircase: the distinct finite cut points and the level on each stretch.

        Out: (cuts, levels) with len(levels) = len(cuts) + 1; levels[0] holds for values <=
        cuts[0], levels[i] between cuts[i - 1] and cuts[i], and levels[-1] above the last cut.
        """
        cuts = np.unique(self.thresholds[np.isfinite(self.thresholds)])
        if len(cuts) == 0:
            return cuts, self(np.array([0.0]))
        # One value inside each stretch: below the first cut, between cuts, above the last.
        inside = np.concatenate([[cuts[0] - 1.0], (cuts[:-1] + cuts[1:]) / 2, [cuts[-1] + 1.0]])
        return cuts, self(inside)


def additive_parts(model: GradientBoosting) -> tuple[float, dict[int, StepFunction]]:
    """Split a fitted model of stumps into a constant plus one StepFunction per input column.

    For every row x:  model.raw_predict(x) = constant + sum over columns j of parts[j](x[j]),
    exactly (up to rounding), because each stump looks at one column only. A stump that found
    no question (all residuals equal) is a single leaf; its value goes into the constant.
    A column that no stump asked about has no entry.

    In:  a fitted GradientBoosting whose trees all have depth 1 or 0.
    Out: (constant, parts), parts[j] being the StepFunction of column j.
    """
    if not hasattr(model, "trees_"):
        raise RuntimeError("call fit() first")
    rate = model.learning_rate
    constant = model.init_
    found: dict[int, list[tuple[float, float, float, bool]]] = {}
    for tree in model.trees_:
        nodes = tree.nodes_
        if nodes.n_nodes == 1:  # a root alone: the same value for every row
            constant += rate * float(nodes.value[0, 0])
            continue
        if tree.depth != 1:
            raise ValueError("additive_parts() needs stumps (max_depth=1)")
        left, right = nodes.left[0], nodes.right[0]
        assert left != LEAF and right != LEAF
        found.setdefault(int(nodes.column[0]), []).append(
            (
                float(nodes.threshold[0]),
                rate * float(nodes.value[left, 0]),
                rate * float(nodes.value[right, 0]),
                bool(nodes.missing_left[0]),
            )
        )
    parts = {}
    for column, stumps in sorted(found.items()):
        t, a, b, m = (np.array(field) for field in zip(*stumps, strict=True))
        parts[column] = StepFunction(column, t, a, b, m.astype(bool))
    return constant, parts
