"""Calibration: does "a 70% chance" really mean 7 in 10? Measured and repaired by hand
('Is 70% really 70%? Calibration').

A model is calibrated when its probabilities keep their promise: of all the orders it gives
about 0.07, about 7 in 100 are really late. This file measures how far a model is from that
promise and repairs its probabilities after training, without touching the model.

Use it from Python:

    import numpy as np
    from scratch.metrics.calibration import (
        IsotonicRegression, PlattScaling, brier_score, expected_calibration_error,
        reliability_table,
    )

    y = np.array([0, 0, 1, 0, 1, 1, 0, 1, 1, 1])                  # 1 = it rained
    p = np.array([.1, .1, .3, .3, .6, .6, .8, .8, .9, .9])       # the forecasts
    print(reliability_table(y, p, n_bins=5))  # per bin: count, mean forecast, share of rain
    print(expected_calibration_error(y, p, n_bins=5))  # 0.22: the gaps, weighted by count
    print(brier_score(y, p))                            # 0.162: the mean of (p - y) squared
    q = PlattScaling().fit(p, y).predict(p)             # a logistic curve on the log-odds
    r = IsotonicRegression().fit(p, y).predict(p)       # a staircase that only goes up

What this file does:
    1. bin_edges() cuts the line from 0 to 1 into bins, of equal width ("uniform") or with
       the same number of examples in each ("quantile"), as scikit-learn's calibration_curve.
    2. reliability_table() puts every example into its bin and gives, per bin, the count, the
       mean predicted probability and the share of examples that were really positive: the
       reliability diagram as a table. calibration_curve() returns its two columns as
       scikit-learn does (empty bins left out).
    3. expected_calibration_error() (ECE) and maximum_calibration_error() (MCE) turn the
       table into one number: the gaps between the two columns, weighted by the bin counts
       (ECE) or the largest gap (MCE).
    4. brier_score() is the mean squared distance between the probability and the answer, and
       brier_decomposition() splits it into reliability, resolution and uncertainty.
    5. logit() turns a probability into log-odds; PlattScaling fits a one-input logistic
       regression on the log-odds (two numbers, a and b) with the gradient descent of
       'Gradient descent by hand' and the log loss of 'Logistic regression by hand'.
    6. pool_adjacent_violators() and IsotonicRegression fit the best staircase that never goes
       down: the pool-adjacent-violators algorithm (PAV).

Words used below:
    probability     the model's number from 0 to 1 for "positive" (late, rain, click)
    label (y)       the true answer: 1 = positive, 0 = negative
    bin             a slice of the probability line, such as 0.1 to 0.2
    calibrated      in every bin, the share of positives equals the mean probability
    log-odds        logit(p) = ln(p / (1 - p)): the probability turned back into the score of
                    a logistic regression (0.5 -> 0, 0.88 -> 2, 0.12 -> -2)
    Platt scaling   a new probability sigmoid(a x logit(p) + b), with a and b learned on a
                    calibration set; a < 1 pulls a model that is too sure back towards the
                    middle, b moves every probability up or down
    isotonic        "never going down": a staircase fitted to the labels, as close as possible
                    in squared error, that may only rise from left to right
    violator        a step that is higher than the step after it; PAV merges the two into one
                    step at their weighted mean, and repeats until no violator is left
    calibration set examples with known answers, NOT used to train the model, on which a and
                    b (or the staircase) are learned
    weight          how many examples a value stands for (equal probabilities are merged into
                    one point that weighs as much as all of them)

The rule of scratch: NumPy only (plus the hand-written pieces of scratch.linear and
scratch.numbers). tests/test_scratch_metrics_calibration.py compares everything with
scikit-learn: calibration_curve, brier_score_loss, IsotonicRegression and
CalibratedClassifierCV(method="sigmoid" and "isotonic").
"""

from typing import NamedTuple

import numpy as np

from scratch.linear.logistic_regression import log_loss_gradient, log_loss_of_weights, sigmoid
from scratch.numbers.gradient_descent import gradient_descent

# The clip of logit(): the machine epsilon of float64, about 2.2e-16. scikit-learn clips the
# probabilities to [eps, 1 - eps] with the same number before it takes their log-odds.
EPSILON = float(np.finfo(np.float64).eps)

# ---------------------------------------------------------------------------------------------
# 0. Checking the input
# ---------------------------------------------------------------------------------------------


def _labels_and_probabilities(y_true, probabilities) -> tuple[np.ndarray, np.ndarray]:
    """The labels as 0/1 floats and the probabilities as floats, after checking them.

    Raises ValueError when the lengths differ, the input is empty, a label is not 0 or 1, or
    a probability lies outside [0, 1].
    """
    y = np.asarray(y_true, dtype=np.float64).ravel()
    p = np.asarray(probabilities, dtype=np.float64).ravel()
    if len(y) != len(p):
        raise ValueError(f"{len(y)} labels but {len(p)} probabilities")
    if len(y) == 0:
        raise ValueError("no examples")
    if not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("the labels must be 0 or 1")
    if not np.isfinite(p).all() or p.min() < 0 or p.max() > 1:
        raise ValueError("the probabilities must lie between 0 and 1")
    return y, p


# ---------------------------------------------------------------------------------------------
# 1. Bins
# ---------------------------------------------------------------------------------------------


def bin_edges(probabilities, n_bins: int = 10, strategy: str = "uniform") -> np.ndarray:
    """The n_bins + 1 edges of the bins, from the first to the last.

    In:  probabilities  the model's numbers (only used by "quantile")
         n_bins         how many bins (10 by default)
         strategy       "uniform": equal width, 0, 0.1, 0.2, ..., 1 for 10 bins;
                        "quantile": the same number of examples in each bin, the edges at
                        the 0th, 10th, ..., 100th percentile of the probabilities
    Out: an array of n_bins + 1 increasing numbers (with "quantile", equal probabilities can
         make two edges equal, which leaves a bin empty).
    Example: bin_edges(p, 4) = [0, 0.25, 0.5, 0.75, 1].
    """
    if n_bins < 1:
        raise ValueError(f"n_bins must be at least 1, got {n_bins}")
    if strategy == "uniform":
        return np.linspace(0.0, 1.0, n_bins + 1)
    if strategy == "quantile":
        p = np.asarray(probabilities, dtype=np.float64).ravel()
        return np.percentile(p, np.linspace(0, 100, n_bins + 1))
    raise ValueError(f"strategy must be 'uniform' or 'quantile', got {strategy!r}")


def assign_bins(probabilities, edges) -> np.ndarray:
    """The bin number (0, 1, ..., len(edges) - 2) of every probability.

    The rule of scikit-learn's calibration_curve: a probability that falls exactly on an
    inner edge goes into the LOWER bin (bin i holds edges[i] < p <= edges[i + 1]; the first
    bin also holds edges[0]). Probabilities below the first edge go into the first bin, those
    above the last edge into the last.
    Example: edges [0, 0.5, 1]: 0.2 -> 0, 0.5 -> 0, 0.7 -> 1.
    """
    edges = np.asarray(edges, dtype=np.float64)
    # searchsorted(inner edges, p) counts the inner edges that are strictly below p.
    return np.searchsorted(edges[1:-1], np.asarray(probabilities, dtype=np.float64))


class ReliabilityTable(NamedTuple):
    """The reliability diagram as a table: one entry per bin, empty bins included.

    lower, upper       the edges of each bin
    count              how many examples fell into it
    mean_predicted     their mean probability (nan when the bin is empty)
    fraction_positive  the share of them that were really positive (nan when empty)
    """

    lower: np.ndarray
    upper: np.ndarray
    count: np.ndarray
    mean_predicted: np.ndarray
    fraction_positive: np.ndarray

    @property
    def gap(self) -> np.ndarray:
        """Per bin: |share of positives - mean probability| (nan for an empty bin)."""
        return np.abs(self.fraction_positive - self.mean_predicted)


def reliability_table(
    y_true, probabilities, n_bins: int = 10, strategy: str = "uniform", edges=None
) -> ReliabilityTable:
    """Count, mean probability and share of positives in every bin.

    In:  y_true         the labels, 0 or 1
         probabilities  the model's probabilities of 1, same length
         n_bins, strategy  as bin_edges(); ignored when `edges` is given
         edges          your own bin edges (increasing, from the first to the last), for
                        bins that fit a model whose probabilities crowd into a small range
    Out: a ReliabilityTable. A calibrated model has mean_predicted == fraction_positive in
         every bin, up to the noise of small counts.
    Example: forecasts 0.1, 0.1 and 0.3 with rain 0, 0, 1 in the bin 0 to 0.4: count 3, mean
             forecast 0.167, share of rain 0.333.
    """
    y, p = _labels_and_probabilities(y_true, probabilities)
    if edges is None:
        edges = bin_edges(p, n_bins, strategy)
    edges = np.asarray(edges, dtype=np.float64)
    if len(edges) < 2 or np.any(np.diff(edges) < 0):
        raise ValueError("the edges must be at least two increasing numbers")
    k = len(edges) - 1
    ids = assign_bins(p, edges)
    count = np.bincount(ids, minlength=k)  # examples per bin
    sum_p = np.bincount(ids, weights=p, minlength=k)  # their probabilities, added up
    sum_y = np.bincount(ids, weights=y, minlength=k)  # their positives, counted
    with np.errstate(invalid="ignore", divide="ignore"):  # 0 / 0 = nan for empty bins
        mean_p = sum_p / count
        frac_y = sum_y / count
    return ReliabilityTable(edges[:-1], edges[1:], count, mean_p, frac_y)


def calibration_curve(
    y_true, probabilities, n_bins: int = 10, strategy: str = "uniform"
) -> tuple[np.ndarray, np.ndarray]:
    """(share of positives, mean probability) of every non-empty bin, as scikit-learn's
    sklearn.calibration.calibration_curve returns them (prob_true, prob_pred)."""
    table = reliability_table(y_true, probabilities, n_bins, strategy)
    full = table.count > 0
    return table.fraction_positive[full], table.mean_predicted[full]


# ---------------------------------------------------------------------------------------------
# 2. One number for the gaps: ECE and MCE
# ---------------------------------------------------------------------------------------------


def expected_calibration_error(
    y_true, probabilities, n_bins: int = 10, strategy: str = "uniform", edges=None
) -> float:
    """ECE = Σ over the bins of (n_b / n) × |share of positives_b − mean probability_b|.

    The gap of each bin, weighted by the share of the examples that fell into it: the
    average distance between what the model promised and what happened. 0 is perfect.
    This is the ECE of the probability of the positive class (the usual choice for a yes/no
    model); for many classes, Guo and others (2017) use the probability of the class the
    model picked instead. The number depends on the bins: always say which.
    Example: two bins, 6 examples with mean 0.2 and share 0.5, 4 with mean 0.9 and share 0.75:
             ECE = 0.6 × 0.3 + 0.4 × 0.15 = 0.24.
    """
    table = reliability_table(y_true, probabilities, n_bins, strategy, edges)
    full = table.count > 0
    weights = table.count[full] / table.count.sum()
    return float(np.sum(weights * table.gap[full]))


def maximum_calibration_error(
    y_true, probabilities, n_bins: int = 10, strategy: str = "uniform", edges=None
) -> float:
    """MCE = the largest gap |share of positives − mean probability| over the non-empty bins.

    The worst bin, whatever its size: useful when one bad bin is dangerous, noisy when a bin
    holds only a few examples.
    """
    table = reliability_table(y_true, probabilities, n_bins, strategy, edges)
    return float(np.max(table.gap[table.count > 0]))


# ---------------------------------------------------------------------------------------------
# 3. The Brier score and its three parts
# ---------------------------------------------------------------------------------------------


def brier_score(y_true, probabilities) -> float:
    """Brier = (1 / n) × Σ (pᵢ − yᵢ)²: the mean squared distance between probability and answer.

    0 is perfect; always saying 0.5 gives 0.25; always saying the base rate r gives
    r × (1 − r). Equal to scikit-learn's brier_score_loss for a yes/no model.
    Example: p = 0.8 for a day with rain (y = 1) costs (0.8 − 1)² = 0.04; p = 0.8 for a dry
             day costs 0.64.
    """
    y, p = _labels_and_probabilities(y_true, probabilities)
    return float(np.mean((p - y) ** 2))


class BrierParts(NamedTuple):
    """Murphy's split of the Brier score on bins (Allan Murphy, 1973).

    reliability  Σ (n_b / n) (mean probability_b − share_b)²: how far the bins are from the
                 diagonal (smaller is better; 0 for a calibrated model)
    resolution   Σ (n_b / n) (share_b − overall share)²: how different the bins are from
                 each other (larger is better; 0 for a model that says the same to everybody)
    uncertainty  overall share × (1 − overall share): how hard the question is, whatever the
                 model (the Brier score of always saying the base rate)
    within_bin   what the bins cannot see: Brier − (reliability − resolution + uncertainty);
                 exactly 0 when all the probabilities of a bin are equal
    """

    reliability: float
    resolution: float
    uncertainty: float
    within_bin: float


def brier_decomposition(
    y_true, probabilities, n_bins: int = 10, strategy: str = "uniform", edges=None
) -> BrierParts:
    """Brier = reliability − resolution + uncertainty (+ within_bin), on the given bins."""
    y, p = _labels_and_probabilities(y_true, probabilities)
    table = reliability_table(y, p, n_bins, strategy, edges)
    full = table.count > 0
    w = table.count[full] / len(y)  # the share of the examples in each bin
    base = float(y.mean())  # the overall share of positives
    rel = float(np.sum(w * (table.mean_predicted[full] - table.fraction_positive[full]) ** 2))
    res = float(np.sum(w * (table.fraction_positive[full] - base) ** 2))
    unc = base * (1 - base)
    return BrierParts(rel, res, unc, brier_score(y, p) - (rel - res + unc))


# ---------------------------------------------------------------------------------------------
# 4. Platt scaling: a logistic regression on the log-odds
# ---------------------------------------------------------------------------------------------


def logit(probabilities, eps: float = EPSILON) -> np.ndarray:
    """The log-odds ln(p / (1 − p)), with p clipped into [eps, 1 − eps] so that 0 and 1 give
    large finite numbers instead of infinity. The opposite of the sigmoid: logit(sigmoid(z)) = z.

    Example: logit(0.5) = 0, logit(0.88) ≈ 2, logit(0.0769) ≈ −2.485.
    """
    p = np.clip(np.asarray(probabilities, dtype=np.float64), eps, 1.0 - eps)
    return np.log(p) - np.log1p(-p)


class PlattScaling:
    """New probability = sigmoid(a × x + b), with x = logit(old probability) (John Platt, 1999).

    A logistic regression with one input, the model's own log-odds, trained on a calibration
    set (examples with known answers that the model did NOT learn from). Two numbers:
        a  the slope: below 1 it pulls the log-odds towards 0, which tames a model that is
           too sure of itself; above 1 it pushes them apart (a model that is too shy); 1
           keeps them
        b  the shift: moves every log-odds, so every probability, up or down; it repairs a
           model that is too high or too low on average
    a = 1 and b = 0 leave the probabilities as they are. As long as a > 0, the order of the
    examples never changes, so the ROC-AUC stays exactly the same.

    Settings:
        targets         "platt" (default): Platt's soft targets, as scikit-learn: a positive
                        counts as (n_pos + 1) / (n_pos + 2) instead of 1, a negative as
                        1 / (n_neg + 2) instead of 0, which keeps a and b finite on a small
                        or perfectly separated calibration set; "labels": the plain 0 and 1
        input           "probability" (default): the inputs are probabilities, turned into
                        log-odds first; "score": they are already scores (log-odds, or any
                        number where higher means more likely), used as they are
        learning_rate, max_steps, tolerance   the walk of 'Gradient descent by hand'
    After fit(): .a, .b, and .descent (the whole walk).
    Note: scikit-learn stores the same curve as sigmoid(−(a' x + b')): its a' and b' are our a
    and b with the sign turned around.
    """

    def __init__(
        self,
        targets: str = "platt",
        input: str = "probability",
        learning_rate: float = 4.0,
        max_steps: int = 100_000,
        tolerance: float = 1e-10,
    ):
        if targets not in ("platt", "labels"):
            raise ValueError(f"targets must be 'platt' or 'labels', got {targets!r}")
        if input not in ("probability", "score"):
            raise ValueError(f"input must be 'probability' or 'score', got {input!r}")
        self.targets = targets
        self.input = input
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.a: float | None = None
        self.b: float | None = None
        self.descent = None

    def _x(self, values) -> np.ndarray:
        """The one input of the small logistic regression: the log-odds (or the raw score)."""
        v = np.asarray(values, dtype=np.float64).ravel()
        return logit(v) if self.input == "probability" else v

    def fit(self, values, y_true) -> "PlattScaling":
        """Learn a and b on the calibration set: values (probabilities or scores) and labels."""
        x = self._x(values)
        y = np.asarray(y_true, dtype=np.float64).ravel()
        if len(x) != len(y) or not np.isin(y, (0.0, 1.0)).all():
            raise ValueError("need one 0/1 label per value")
        if y.min() == y.max():
            raise ValueError("the calibration set needs both classes")

        # 1. The targets: plain labels, or Platt's soft labels (a bit below 1, a bit above 0).
        if self.targets == "platt":
            n_pos, n_neg = y.sum(), len(y) - y.sum()
            t = np.where(y == 1, (n_pos + 1) / (n_pos + 2), 1 / (n_neg + 2))
        else:
            t = y

        # 2. Standardize the one input (mean 0, spread 1), so that one learning rate fits
        #    every data set; a and b are turned back into the original units at the end.
        center, spread = x.mean(), x.std()
        spread = spread if spread > 0 else 1.0
        table = np.column_stack([np.ones_like(x), (x - center) / spread])  # [1, x scaled]

        # 3. Walk downhill on the log loss of 'Logistic regression by hand' (it works with
        #    soft targets too: its gradient is Xᵀ (p − t) ÷ n for any t between 0 and 1).
        self.descent = gradient_descent(
            lambda w: log_loss_of_weights(table, t, w),
            lambda w: log_loss_gradient(table, t, w),
            start=np.zeros(2),
            learning_rate=self.learning_rate,
            max_steps=self.max_steps,
            gradient_tolerance=self.tolerance,
        )
        w0, w1 = self.descent.point
        # 4. Back to the original units: w0 + w1 (x − center) / spread = a x + b.
        self.a = float(w1 / spread)
        self.b = float(w0 - w1 * center / spread)
        return self

    def predict(self, values) -> np.ndarray:
        """The calibrated probabilities sigmoid(a × x + b) for new values."""
        if self.a is None:
            raise RuntimeError("call fit() first")
        return sigmoid(self.a * self._x(values) + self.b)


# ---------------------------------------------------------------------------------------------
# 5. Isotonic regression: the best staircase that never goes down (PAV)
# ---------------------------------------------------------------------------------------------


def pool_adjacent_violators(values, weights=None) -> np.ndarray:
    """The non-decreasing sequence closest to `values` in weighted squared error.

    In:  values   numbers in their order along the x axis (for calibration: the 0/1 labels
                  sorted by the model's probability)
         weights  how much each value counts (all 1 by default)
    Out: one fitted number per value, never going down from left to right.
    How: walk from left to right, making every value a block of its own. Whenever the last
         block is LOWER than the block before it (a violator), merge the two into one block
         whose value is their weighted mean, and check again with the block before. A merged
         block is the average of the values it holds.
    Example: [1, 3, 2, 4] -> 3 > 2 is a violator -> merge to 2.5 -> [1, 2.5, 2.5, 4].
             [0, 1, 0, 0, 1] -> [0, 1/3, 1/3, 1/3, 1].
    """
    v = np.asarray(values, dtype=np.float64).ravel()
    w = np.ones_like(v) if weights is None else np.asarray(weights, dtype=np.float64).ravel()
    if len(w) != len(v):
        raise ValueError(f"{len(v)} values but {len(w)} weights")
    if np.any(w <= 0):
        raise ValueError("the weights must be positive")
    block_value: list[float] = []  # the value (weighted mean) of each block so far
    block_weight: list[float] = []  # the total weight of each block
    block_size: list[int] = []  # how many of the values each block holds
    for value, weight in zip(v, w):
        block_value.append(float(value))
        block_weight.append(float(weight))
        block_size.append(1)
        # While the last block is lower than the one before it, merge the two.
        while len(block_value) > 1 and block_value[-2] > block_value[-1]:
            total = block_weight[-2] + block_weight[-1]
            merged = (
                block_value[-2] * block_weight[-2] + block_value[-1] * block_weight[-1]
            ) / total
            size = block_size[-2] + block_size[-1]
            del block_value[-1], block_weight[-1], block_size[-1]
            block_value[-1], block_weight[-1], block_size[-1] = merged, total, size
    return np.repeat(block_value, block_size)


class IsotonicRegression:
    """A staircase from the model's probability to a calibrated one, that only goes up.

    fit(x, y): sort the examples by x, merge examples with the same x into one point (the
    mean of their labels, weighing as many as they are), and run pool_adjacent_violators():
    the steps are the shares of positives of groups of neighbours, as fine as the data allow
    while never going down. It keeps the corners of the staircase (the first and the last x
    of every step) as knots, like scikit-learn.
    predict(x): clip x into the range seen in fit (below the smallest x: the first step; above
    the largest: the last) and read the staircase; between two knots of different steps it
    draws a straight line, as scikit-learn's IsotonicRegression does (np.interp).
    No shape is assumed except "never down", so it can repair any monotone distortion, but it
    needs many examples (scikit-learn advises well over 1,000) and makes ties: examples in the
    same step get the same probability, so the ROC-AUC can move a little.
    After fit(): .x_knots, .y_knots.
    """

    def __init__(self):
        self.x_knots: np.ndarray | None = None
        self.y_knots: np.ndarray | None = None

    def fit(self, x, y) -> "IsotonicRegression":
        """Learn the staircase from inputs x (the model's probabilities) and targets y."""
        x = np.asarray(x, dtype=np.float64).ravel()
        y = np.asarray(y, dtype=np.float64).ravel()
        if len(x) != len(y) or len(x) == 0:
            raise ValueError("need one target per input, and at least one")
        # 1. Sort by x (stable, so that equal x keep their order).
        order = np.argsort(x, kind="stable")
        x, y = x[order], y[order]
        # 2. Merge equal x: one point per distinct x, at the mean of its targets.
        unique_x, start = np.unique(x, return_index=True)
        counts = np.diff(np.r_[start, len(x)])
        means = np.add.reduceat(y, start) / counts
        # 3. The best non-decreasing fit, each point weighing as many examples as it holds.
        fitted = pool_adjacent_violators(means, counts)
        # 4. Keep the corners: drop a point whose fitted value equals both neighbours'.
        keep = np.ones(len(fitted), dtype=bool)
        keep[1:-1] = (fitted[1:-1] != fitted[:-2]) | (fitted[1:-1] != fitted[2:])
        self.x_knots, self.y_knots = unique_x[keep], fitted[keep]
        return self

    def predict(self, x) -> np.ndarray:
        """The staircase's value at x (clipped into the fitted range)."""
        if self.x_knots is None:
            raise RuntimeError("call fit() first")
        x = np.clip(np.asarray(x, dtype=np.float64), self.x_knots[0], self.x_knots[-1])
        return np.interp(x, self.x_knots, self.y_knots)
