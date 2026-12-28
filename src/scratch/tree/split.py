"""The best yes-or-no question of a decision tree, by hand ('A decision tree: the best question').

A decision tree predicts by asking a chain of questions such as "is the distance at most
263.6 km?". Each question is a SPLIT: it sends every row (one order) to the left or to the
right. This file finds the single best question for a group of rows: the column and the
threshold that leave the two sides as "clean" (as unmixed) as possible. 'Grow the tree, then
stop it' asks this function again and again to grow a whole tree.

Use it from Python:

    import numpy as np
    from scratch.tree.split import best_split, gini, entropy

    print(gini([3, 1]), entropy([3, 1]))       # 0.375 and 0.8113: 3 on time, 1 late
    X = np.array([[120.0, 2.0], [900.0, 1.0], [300.0, 5.0], [1500.0, 3.0]])
    y = np.array([0, 1, 0, 1])                 # 1 = late
    split = best_split(X, y)                   # tries every column and every threshold
    print(split.column, split.threshold, split.gain)   # 0 600.0 0.5: "distance <= 600?"
    print(split.goes_left(X))                  # [ True False  True False]

What this file does:
    1. gini() and entropy() measure how mixed a group is from its class counts; variance()
       does the same for a number to predict (for regression trees, used later).
    2. impurity() and information_gain() score one group and one given split.
    3. best_split_of_column() finds the best threshold of one column in O(n log n): it sorts
       the column ONCE, then walks down the sorted rows keeping running counts of each class
       on the left (a cumulative sum), so every threshold is scored without counting again.
       Missing values (NaN) are tried on both sides, as scikit-learn does (see below).
    4. best_split() runs it on every column and keeps the best: the tree's question.
    5. best_split_by_trying_all() is the slow, obvious way for one column: for every
       threshold, split the rows and count both sides from scratch, O(n x thresholds).
       It is here to check the fast way and to measure the difference.

Missing values (NaN), the rule of this file, the same as scikit-learn 1.10's
DecisionTreeClassifier with splitter="best":
    - the threshold is chosen among the values that are present;
    - for every threshold, the rows with a missing value are tried once on the left and once
      on the right, and the better side is kept (`missing_left` in the result);
    - one more question is tried: "is the value present?", all present rows left and all
      missing rows right (threshold = +inf);
    - when the rows have no missing value in this column, a missing value met later (in a
      new order) goes to the side that had more rows.

Words used below:
    row, column     one example (an order) and one input (distance, weight, promised days)
    label, class    the answer to predict for a row; here 0 = on time, 1 = late
    split           a question "value <= threshold?" on one column; True goes left
    threshold       the cut point; we use the midpoint between two neighboring distinct
                    values, as scikit-learn does
    impurity        how mixed a group is: 0 when all rows have the same label
    Gini impurity   1 - sum of p_k squared, p_k = share of class k: the chance that two rows
                    drawn at random (with replacement) have different labels
    entropy         - sum of p_k log2(p_k): the average number of yes/no questions (bits)
                    needed to tell the label of a row of the group
    variance        the average squared distance of the values from their mean, the impurity
                    of a regression tree (criterion "squared_error")
    gain            information gain = impurity of the parent - the weighted impurity of
                    the two children (weights = share of rows on each side); scikit-learn
                    calls it the impurity decrease
    one-hot         a row of 0s with a 1 in the column of its class: class 1 of 3 -> [0, 1, 0]
    cumsum          NumPy's running total: np.cumsum([1, 0, 1]) = [1, 1, 2]
    NaN             "not a number": the mark for a missing value
    O(n log n)      the work grows a bit faster than n: the cost of sorting n numbers

The rule of scratch: NumPy only. tests/test_scratch_tree_split.py compares the results with
scikit-learn's DecisionTreeClassifier(max_depth=1) and DecisionTreeRegressor(max_depth=1):
the same column, threshold, impurity decrease, sides of the missing values and row counts.
"""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np

# The names of the impurity measures, as scikit-learn spells them. "log_loss" is scikit-
# learn's second name for "entropy" (the same number).
CLASSIFICATION_CRITERIA = ("gini", "entropy", "log_loss")
REGRESSION_CRITERIA = ("squared_error",)


# ---------------------------------------------------------------------------------------------
# 1. How mixed is a group? Gini impurity, entropy, variance
# ---------------------------------------------------------------------------------------------


def gini(counts) -> np.ndarray | float:
    """Gini impurity from class counts: 1 - sum over the classes of (count / total) squared.

    In:  counts, the number of rows of each class; a list [on time, late], or a 2-D array with
         one group per row (then one impurity per row comes out).
    Out: a number from 0 (one class only) to 1 - 1/k for k classes (0.5 for two equal halves).
    Example: [3, 1] -> shares 0.75 and 0.25 -> 1 - (0.5625 + 0.0625) = 0.375.
    An empty group (total 0) gets 0.
    """
    c = np.asarray(counts, dtype=np.float64)
    total = c.sum(axis=-1, keepdims=True)
    # The share of each class; an empty group divides by 1 instead of 0 (its shares are 0).
    p = c / np.where(total > 0, total, 1.0)
    result = np.where(total[..., 0] > 0, 1.0 - np.sum(p * p, axis=-1), 0.0)
    return float(result) if result.ndim == 0 else result


def entropy(counts) -> np.ndarray | float:
    """Entropy from class counts, in bits: - sum over the classes of p log2(p).

    In:  counts as for gini().
    Out: a number from 0 (one class only) to log2(k) (1 bit for two equal halves).
    Example: [3, 1] -> -(0.75 log2 0.75 + 0.25 log2 0.25) = 0.3113 + 0.5 = 0.8113.
    A class with 0 rows adds 0 (p log2 p goes to 0 as p goes to 0), so it is skipped.
    """
    c = np.asarray(counts, dtype=np.float64)
    total = c.sum(axis=-1, keepdims=True)
    p = c / np.where(total > 0, total, 1.0)
    # log2 of 0 is minus infinity; np.where keeps those terms at 0 (and silences the warning).
    with np.errstate(divide="ignore", invalid="ignore"):
        terms = np.where(p > 0, -p * np.log2(p), 0.0)
    result = np.sum(terms, axis=-1)
    return float(result) if result.ndim == 0 else result


def variance(values) -> float:
    """The impurity of a regression tree: the mean of (value - mean)^2 (0 for an empty group).

    Example: [2, 4, 9] -> mean 5 -> (9 + 1 + 16) / 3 = 8.667.
    """
    v = np.asarray(values, dtype=np.float64)
    return float(np.var(v)) if len(v) else 0.0


def _encode(y) -> tuple[np.ndarray, np.ndarray]:
    """The labels as class numbers 0, 1, ... in sorted order, and the classes themselves.

    Example: ["late", "on time", "late"] -> codes [0, 1, 0], classes ["late", "on time"].
    """
    classes, codes = np.unique(np.asarray(y), return_inverse=True)
    return codes.ravel(), classes


def _check_criterion(criterion: str) -> None:
    """Stop with a clear message on an unknown impurity measure."""
    if criterion not in CLASSIFICATION_CRITERIA + REGRESSION_CRITERIA:
        known = ", ".join(CLASSIFICATION_CRITERIA + REGRESSION_CRITERIA)
        raise ValueError(f"unknown criterion {criterion!r}; use one of {known}")


def impurity(y, criterion: str = "gini") -> float:
    """The impurity of one group of rows, from their labels (or values, for squared_error).

    Example: impurity([0, 0, 0, 1]) = gini([3, 1]) = 0.375;
             impurity([0, 0, 0, 1], "entropy") = 0.8113.
    """
    _check_criterion(criterion)
    if criterion == "squared_error":
        return variance(y)
    codes, classes = _encode(y)
    counts = np.bincount(codes, minlength=len(classes))
    return float(gini(counts) if criterion == "gini" else entropy(counts))


def information_gain(y, goes_left, criterion: str = "gini") -> float:
    """How much cleaner one split makes a group: the parent's impurity minus the children's.

    In:  y, the labels of the group; goes_left, True/False per row (the answer to the
         question); criterion, "gini", "entropy" or "squared_error".
    Out: gain = I(parent) - (n_left / n) I(left) - (n_right / n) I(right).
    Example: y = [0, 0, 1, 1], goes_left = [True, True, False, False]: the parent has Gini
             0.5, both children are pure (0), so the gain is 0.5 - 0 - 0 = 0.5.
    """
    y = np.asarray(y)
    left = np.asarray(goes_left, dtype=bool)
    n, n_left = len(y), int(left.sum())
    n_right = n - n_left
    children = (n_left * impurity(y[left], criterion) + n_right * impurity(y[~left], criterion)) / n
    return impurity(y, criterion) - children


# ---------------------------------------------------------------------------------------------
# 2. The result: one question and what it does to the rows
# ---------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Split:
    """The best question found: "is column `column` <= `threshold`?" (True goes left).

    Fields:
        column          the number of the column (0 = the first input)
        threshold       the cut point, the midpoint between two neighboring present values;
                        +inf means "is the value present?" (present left, missing right)
        gain            information gain (scikit-learn's impurity decrease) of this question
        n_left, n_right the number of rows on each side, missing values included
        missing_left    where a missing value goes: True = left, False = right
        impurity        the impurity of all the rows before the question
        impurity_left, impurity_right   the impurity of each side
        counts_left, counts_right       the number of rows of each class on each side, in the
                        sorted order of the classes (for 0/1 labels: on time, late); empty for
                        a regression split (criterion "squared_error")
    """

    column: int
    threshold: float
    gain: float
    n_left: int
    n_right: int
    missing_left: bool
    impurity: float
    impurity_left: float
    impurity_right: float
    counts_left: tuple[int, ...] = ()
    counts_right: tuple[int, ...] = ()

    def goes_left(self, X) -> np.ndarray:
        """The answer for every row: True = left. X is a table (rows x columns) or one column.

        A present value goes left when value <= threshold; a missing value follows
        `missing_left`.
        """
        x = np.asarray(X, dtype=np.float64)
        x = x[:, self.column] if x.ndim == 2 else x
        missing = np.isnan(x)
        with np.errstate(invalid="ignore"):  # NaN <= threshold is False; replaced below
            left = x <= self.threshold
        return np.where(missing, self.missing_left, left)

    def describe(self, names=None) -> str:
        """One line in words, e.g.
        "distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)".
        """
        name = names[self.column] if names is not None else f"column {self.column}"
        question = "present" if np.isinf(self.threshold) else f"<= {self.threshold:.6g}"
        side = "left" if self.missing_left else "right"
        return (
            f"{name} {question} (gain {self.gain:.6g}; {self.n_left:,} left | "
            f"{self.n_right:,} right; missing go {side})"
        )


# ---------------------------------------------------------------------------------------------
# 3. The best threshold of one column: sort once, then running counts
# ---------------------------------------------------------------------------------------------


def _row_stats(y: np.ndarray, criterion: str, n_classes: int) -> np.ndarray:
    """What the running totals add up, one row per example.

    Classification: the one-hot row of its class (adding them up gives the class counts).
    Regression: [1, y, y^2] (adding up gives n, the sum and the sum of squares, enough for
    the variance: mean of squares - square of the mean).
    """
    if criterion == "squared_error":
        v = y.astype(np.float64)
        return np.column_stack([np.ones_like(v), v, v * v])
    return np.eye(n_classes)[y]  # row k of the identity matrix is the one-hot row of class k


def _impurity_of_stats(stats: np.ndarray, criterion: str) -> tuple[np.ndarray, np.ndarray]:
    """The number of rows and the impurity of each group, from its added-up stats (one per row)."""
    if criterion == "squared_error":
        n = stats[..., 0]
        safe = np.where(n > 0, n, 1.0)
        mean = stats[..., 1] / safe
        # Variance = mean of the squares - square of the mean (scikit-learn computes it the
        # same way); the max with 0 removes tiny negative numbers left by rounding.
        return n, np.maximum(stats[..., 2] / safe - mean * mean, 0.0)
    n = stats.sum(axis=-1)
    return n, (gini(stats) if criterion == "gini" else entropy(stats))


def best_split_of_column(
    x,
    y,
    criterion: str = "gini",
    min_samples_leaf: int = 1,
    column: int = 0,
    n_classes: int | None = None,
) -> Split | None:
    """The best threshold of one column, found in one sort and one pass.

    In:  x, the values of the column (NaN = missing); y, the labels: class numbers 0, 1, ...
         (any labels when called alone: they are numbered here) or the numbers to predict for
         "squared_error"; criterion; min_samples_leaf, the fewest rows a side may have
         (1 = any split; 'Grow the tree, then stop it' uses it as a brake); column, the
         number written into the result; n_classes, the number of classes when y is
         already numbered (best_split passes it, so that every column counts the same classes).
    Out: the Split with the largest gain, or None when no threshold exists (all values equal
         and none missing, all missing, or every split leaves a side too small).

    How: sort the present values once. Cutting after the i-th sorted row puts the first i rows
    on the left. A running total (cumsum) of the one-hot rows gives, for every i at once, the
    class counts on the left; the right side is the total minus the left. Only cuts between
    two DIFFERENT values are thresholds: equal values must go the same way.
    Ties in gain: the first candidate wins: missing values on the right before on the left,
    then the smaller threshold (the order in which scikit-learn looks at them).
    """
    _check_criterion(criterion)
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y)
    if criterion in CLASSIFICATION_CRITERIA and n_classes is None:
        y, classes = _encode(y)
        n_classes = len(classes)
    k = n_classes or 0

    # 1. Present and missing rows; sort the present ones by their value (one sort).
    present = ~np.isnan(x)
    if not present.any():
        return None
    order = np.argsort(x[present], kind="stable")
    xs = x[present][order]
    stats = _row_stats(y[present][order], criterion, k)
    stats_missing = _row_stats(y[~present], criterion, k).sum(axis=0)
    has_missing = bool((~present).any())

    # 2. Running totals: cum[i - 1] = the stats of the first i sorted rows.
    cum = np.cumsum(stats, axis=0)
    total_present = cum[-1]
    n_rows, parent_impurity = _impurity_of_stats(total_present + stats_missing, criterion)

    # 3. The cut positions: after row i where the next value is different (i = 1 ... m - 1).
    cut = np.flatnonzero(xs[1:] > xs[:-1]) + 1
    left = cum[cut - 1]
    right = total_present - left
    thresholds = xs[cut - 1] / 2 + xs[cut] / 2  # the midpoint, written as scikit-learn does

    # 4. The candidates: missing values on the right (plus "present or not?"), then on the left.
    lefts, rights, ths, miss_left = [left], [right + stats_missing], [thresholds], [False]
    if has_missing:
        lefts.append(total_present[None, :])  # "is the value present?": all present left
        rights.append(stats_missing[None, :])
        ths.append(np.array([np.inf]))
        miss_left.append(False)
        lefts.append(left + stats_missing)
        rights.append(right)
        ths.append(thresholds)
        miss_left.append(True)
    sizes = [len(t) for t in ths]
    L, R = np.concatenate(lefts), np.concatenate(rights)
    T = np.concatenate(ths)
    M = np.repeat(miss_left, sizes)

    # 5. Score every candidate: gain = parent - weighted impurity of the two sides.
    n_left, imp_left = _impurity_of_stats(L, criterion)
    n_right, imp_right = _impurity_of_stats(R, criterion)
    gain = parent_impurity - (n_left * imp_left + n_right * imp_right) / n_rows
    allowed = (n_left >= min_samples_leaf) & (n_right >= min_samples_leaf)
    if not allowed.any():
        return None
    best = int(np.argmax(np.where(allowed, gain, -np.inf)))  # argmax keeps the first best

    # 6. Where a missing value goes: the side tried, or, with no missing value in training,
    #    the side with more rows (what scikit-learn does for new orders with a hole).
    missing_left = bool(M[best]) if has_missing else bool(n_left[best] > n_right[best])
    classify = criterion in CLASSIFICATION_CRITERIA
    return Split(
        column=column,
        threshold=float(T[best]),
        gain=float(gain[best]),
        n_left=round(n_left[best]),
        n_right=round(n_right[best]),
        missing_left=missing_left,
        impurity=float(parent_impurity),
        impurity_left=float(imp_left[best]),
        impurity_right=float(imp_right[best]),
        counts_left=tuple(round(c) for c in L[best]) if classify else (),
        counts_right=tuple(round(c) for c in R[best]) if classify else (),
    )


# ---------------------------------------------------------------------------------------------
# 4. The best question over all columns
# ---------------------------------------------------------------------------------------------


def best_split(X, y, criterion: str = "gini", min_samples_leaf: int = 1) -> Split | None:
    """The best question over every column: run best_split_of_column() on each, keep the best.

    In:  X, a table with one row per example and one column per input (NaN = missing);
         y, one label (or number, for "squared_error") per row.
    Out: the Split with the largest gain, or None when no column can be split.
    Two columns with exactly the same gain: the first column wins. (scikit-learn looks at the
    columns in a random order, so its choice between exact ties depends on random_state.)
    """
    _check_criterion(criterion)
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or len(X) != len(y):
        raise ValueError("X must be a table with one row per label")
    n_classes = None
    if criterion in CLASSIFICATION_CRITERIA:
        y, classes = _encode(y)  # number the classes once, the same for every column
        n_classes = len(classes)
    best = None
    for j in range(X.shape[1]):
        split = best_split_of_column(X[:, j], y, criterion, min_samples_leaf, j, n_classes)
        if split is not None and (best is None or split.gain > best.gain):
            best = split
    return best


# ---------------------------------------------------------------------------------------------
# 5. The slow way, for checking and measuring
# ---------------------------------------------------------------------------------------------


def best_split_by_trying_all(x, y, criterion: str = "gini") -> tuple[float, float] | None:
    """The best threshold of one column the obvious way: count both sides again every time.

    In:  x, the values of one column (rows with NaN are left out here); y, the labels.
    Out: (threshold, gain) of the best "x <= threshold" question, or None.
    Cost: one pass over all n rows for each of the m thresholds, O(n x m): with a distinct
    value in almost every row, about n^2. best_split_of_column() finds the same in O(n log n).
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y)
    present = ~np.isnan(x)
    x, y = x[present], y[present]
    values = np.unique(x)  # the distinct values, sorted
    best = None
    for low, high in pairwise(values):  # each two neighboring distinct values
        threshold = low / 2 + high / 2
        gain = information_gain(y, x <= threshold, criterion)  # counts every row again
        if best is None or gain > best[1]:
            best = (float(threshold), float(gain))
    return best
