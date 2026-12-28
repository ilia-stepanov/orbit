"""Your task for 'A decision tree: the best question': find the yes/no question that separates
late orders from on-time orders most cleanly.

Fill in the four places marked "# YOUR CODE". Each needs one or two lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/141-a-decision-tree-the-best-question

The tests say which function is still wrong. When all of them pass, run your functions on
the page's eight orders and on the shop's 77,867 training orders (a few seconds; the shop
part needs the database and is skipped without it):

    uv run python gym/141-a-decision-tree-the-best-question/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version, which also handles missing values and regression, is in src/scratch/tree/split.py.

What this file does:
    1. gini() measures how mixed a group is from its class counts: 1 - sum of p^2.  (gap 1)
    2. entropy() does the same in bits: - sum of p log2(p).                         (gap 2)
    3. best_threshold() sorts one column once and keeps running counts of each class; the
       class counts on both sides of every threshold come from them         (gap 3), and
       every threshold is scored with the information gain                  (gap 4).
    4. best_question() runs best_threshold() on every column and keeps the best; main()
       runs everything on the eight orders and on the shop (given).

Words used below:
    label, class   the answer of a row: 0 = on time, 1 = late
    counts         how many rows of each class a group has: [on time, late], e.g. [3, 1]
    share p        a class's count divided by the group's total: [3, 1] -> 0.75 and 0.25
    impurity       how mixed a group is: 0 when every row has the same label
    threshold      the cut point of the question "value <= threshold?": the midpoint
                   between two neighboring different values; True goes left
    gain           information gain = impurity of all the rows - (n_left / n) x impurity of
                   the left side - (n_right / n) x impurity of the right side
    one-hot        a row of 0s with a 1 in the column of its class: class 1 of 2 -> [0, 1]
    cumsum         NumPy's running total: np.cumsum([1, 0, 1]) = [1, 1, 2]; on a table with
                   axis=0, a running total of each column down the rows
    NaN            a missing value; this task leaves rows with a missing value out (main()
                   does it); the finished module tries them on both sides instead
"""

import numpy as np


def gini(counts) -> np.ndarray:
    """Gini impurity: 1 - sum over the classes of (count / total)^2.

    In:  counts of one group [on time, late], or a table with one group per row.
    Out: one impurity per group (a number for one group). Every group here has rows.
    Example: [3, 1] -> 1 - (0.75^2 + 0.25^2) = 1 - 0.625 = 0.375; [5, 5] -> 0.5; [4, 0] -> 0.
    """
    c = np.asarray(counts, dtype=np.float64)
    p = c / c.sum(axis=-1, keepdims=True)  # the share of each class in its group
    # YOUR CODE (gap 1): 1 - the sum of p squared over the classes (np.sum(..., axis=-1)).
    # One line, replacing the one below.
    return np.zeros(p.shape[:-1])


def entropy(counts) -> np.ndarray:
    """Entropy in bits: - sum over the classes of p log2(p); a class with p = 0 adds 0.

    Example: [3, 1] -> -(0.75 log2 0.75 + 0.25 log2 0.25) = 0.3113 + 0.5 = 0.8113;
             [5, 5] -> 1 bit; [4, 0] -> 0.
    """
    c = np.asarray(counts, dtype=np.float64)
    p = c / c.sum(axis=-1, keepdims=True)  # the share of each class in its group
    with np.errstate(divide="ignore", invalid="ignore"):  # log2(0) is -inf: silenced here
        # YOUR CODE (gap 2): the terms -p * np.log2(p), with 0 where p is 0 (np.where), then
        # their sum over the classes. Two lines, replacing the one below.
        return np.zeros(p.shape[:-1])


def best_threshold(x, y, impurity=gini) -> tuple[float, float, np.ndarray, np.ndarray]:
    """The best question "x <= threshold?" for one column, with one sort and running counts.

    In:  x, the values of one column (no NaN); y, the labels 0/1; impurity, gini or entropy.
    Out: (threshold, gain, counts on the left, counts on the right) of the best question;
         the threshold is nan and the gain 0 when all values are equal.
    Example: x = [80, 150, 230, 400, 520, 700, 1100, 1900], y = [0, 0, 0, 1, 0, 1, 1, 0]
             -> threshold 315.0, gain 0.16875, left [3, 0], right [2, 3].
    """
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=int)
    order = np.argsort(x, kind="stable")  # the ONE sort
    xs, onehot = x[order], np.eye(2)[y[order]]  # sorted values; one-hot labels, same order
    cum = np.cumsum(onehot, axis=0)  # cum[i - 1] = class counts of the first i sorted rows
    total = cum[-1]  # the class counts of all rows: [on time, late]
    cut = np.flatnonzero(xs[1:] > xs[:-1]) + 1  # cut after row i where the next value differs
    if len(cut) == 0:
        return float("nan"), 0.0, total, np.zeros(2)
    # YOUR CODE (gap 3): the class counts on each side of every cut, all cuts at once:
    # left = the running counts after row cut - 1 (cum[cut - 1]); right = total - left.
    # Two lines, replacing the one below. (left and right are tables: one row per cut.)
    left = right = np.zeros((len(cut), 2))
    # YOUR CODE (gap 4): the number of rows on each side (the sum of each row of left and of
    # right, axis=1), then the gain of every cut:
    # impurity(total) - (n_left * impurity(left) + n_right * impurity(right)) / len(y).
    # Two lines, replacing the one below.
    gain = np.zeros(len(cut))
    best = int(np.argmax(gain))  # the first cut with the largest gain
    threshold = xs[cut[best] - 1] / 2 + xs[cut[best]] / 2  # the midpoint, as scikit-learn
    return float(threshold), float(gain[best]), left[best], right[best]


def best_question(X, y, impurity=gini) -> tuple[int, float, float]:
    """The best question over every column: (column, threshold, gain) (given)."""
    X = np.asarray(X, dtype=np.float64)
    best = (-1, float("nan"), -np.inf)
    for j in range(X.shape[1]):
        threshold, gain, _, _ = best_threshold(X[:, j], y, impurity)
        if gain > best[2]:  # a later column must be strictly better to win
            best = (j, threshold, gain)
    return best


def main() -> None:
    """Run your functions on the page's eight orders and on the shop (given)."""
    # 1. The page's eight made-up orders, sorted by distance.
    distance = np.array([80, 150, 230, 400, 520, 700, 1100, 1900], dtype=float)
    late = np.array([0, 0, 0, 1, 0, 1, 1, 0])
    t, g, left, right = best_threshold(distance, late)
    print(
        f"eight orders  distance <= {t:.0f}, Gini gain {g:.5f}, left {left.astype(int)}, right {right.astype(int)}"
        "   (page: <= 315, 0.16875, [3 0] and [2 3])"
    )

    # 2. The shop: the 77,867 orders bought before 1 June 2018 (the training orders).
    import psycopg  # the PostgreSQL driver: imported here to recognize its errors

    from orbit.models.delivery.data import LABEL, load_orders
    from orbit.models.delivery.features import FEATURES, add_features, load_features
    from orbit.models.delivery.split import split_by_time

    try:
        orders = add_features(load_orders(), load_features())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    train, _ = split_by_time(orders)
    complete = train.dropna(subset=FEATURES)  # this task leaves rows with a hole out
    X = complete[FEATURES].to_numpy(dtype=np.float64)
    y = complete[LABEL].to_numpy().astype(int)
    print(f"the shop      {len(y):,} training orders with every input, {int(y.sum()):,} late")
    for name, impurity in (("Gini", gini), ("entropy", entropy)):
        for j, column in enumerate(FEATURES):
            t, g, left, right = best_threshold(X[:, j], y, impurity)
            share = right[1] / right.sum()  # the late share on the right side
            print(
                f"  {name:8} {column:14} <= {t:9.3f}   gain {g:.6f}   right side late {share:.2%}"
            )
        j, t, g = best_question(X, y, impurity)
        print(f"  {name:8} best question: {FEATURES[j]} <= {t:.3f}, gain {g:.6f}")


if __name__ == "__main__":
    main()
