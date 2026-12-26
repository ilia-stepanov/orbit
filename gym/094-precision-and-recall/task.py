"""Your task for 'Precision and recall': sort predictions into four boxes, and score them.

Fill in the four places marked "# YOUR CODE". Each needs one to four lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/094-precision-and-recall

The tests say which function is still wrong. When all of them pass, run your functions on
the page's ten orders and on the late-delivery model's exam (about 3 seconds; the shop part
needs the database and is skipped without it):

    uv run python gym/094-precision-and-recall/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/metrics/classification.py.

What this file does:
    1. confusion_counts() counts the four boxes: caught, false alarm, missed, ignored. (gap 1)
    2. precision() is TP / (TP + FP).                                                 (gap 2)
    3. recall() is TP / (TP + FN).                                                    (gap 3)
    4. f1() is 2TP / (2TP + FP + FN), the harmonic mean of the two.                   (gap 4)
    5. at_threshold(), top_k(), accuracy() and main() are given.

Words used below:
    label          the true answer of an order: 1 = late (the "positive" class we look for),
                   0 = on time
    prediction     the model's answer for the order, 1 or 0
    TP             true positive, "caught": predicted 1, truth 1
    FP             false positive, "false alarm": predicted 1, truth 0
    FN             false negative, "missed": predicted 0, truth 1
    TN             true negative, "correctly ignored": predicted 0, truth 0
    precision      of the orders called late, the share that really were late
    recall         of the orders that really were late, the share called late
    F1             2TP / (2TP + FP + FN): one number that is high only if both are high
    zero_division  the number to return when a score would divide 0 by 0, for example the
                   precision of a model that called nothing late (TP + FP = 0)
    mask           an array of True/False, one per order; (a == 1) & (b == 1) is True where
                   both hold, and np.sum() of a mask counts its Trues
    threshold      the probability above which an order is called late
"""

from typing import NamedTuple

import numpy as np


class Counts(NamedTuple):
    """The four boxes (given): how many orders landed in each."""

    tp: int
    fp: int
    fn: int
    tn: int


def at_threshold(scores, threshold: float = 0.5) -> np.ndarray:
    """1 where the probability is strictly above the threshold, 0 elsewhere (given)."""
    return (np.asarray(scores, dtype=np.float64) > threshold).astype(np.int64)


def top_k(scores, k: int) -> np.ndarray:
    """1 for the k orders with the highest probabilities, 0 for the others (given)."""
    flagged = np.zeros(len(scores), dtype=np.int64)
    flagged[np.argsort(-np.asarray(scores), kind="stable")[:k]] = 1
    return flagged


def confusion_counts(y_true, y_pred) -> Counts:
    """Count the four boxes of a yes/no model.

    In:  y_true, the true labels; y_pred, the model's answers; both 0 or 1, one per order.
    Out: Counts(tp, fp, fn, tn).
    Example: truth [1, 1, 0, 0], answers [1, 0, 1, 0] -> Counts(tp=1, fp=1, fn=1, tn=1).
    """
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    # YOUR CODE (gap 1): count each box with a mask and np.sum(), wrapped in int(), e.g.
    # tp = int(np.sum((y_true == 1) & (y_pred == 1))). Four lines, then return Counts(...).
    return Counts(0, 0, 0, 0)


def precision(tp: int, fp: int, zero_division: float = 0.0) -> float:
    """TP / (TP + FP); zero_division when the model called nothing late (TP + FP = 0).

    Example: 2 caught and 2 false alarms -> 2 / 4 = 0.5.
    """
    # YOUR CODE (gap 2): two lines, the 0 / 0 case first.
    return 0.0


def recall(tp: int, fn: int, zero_division: float = 0.0) -> float:
    """TP / (TP + FN); zero_division when no order was late (TP + FN = 0).

    Example: 2 caught and 1 missed -> 2 / 3 = 0.6667.
    """
    # YOUR CODE (gap 3): two lines, the 0 / 0 case first.
    return 0.0


def f1(tp: int, fp: int, fn: int, zero_division: float = 0.0) -> float:
    """2TP / (2TP + FP + FN); zero_division only when TP, FP and FN are all 0.

    Example: 2 caught, 2 false alarms, 1 missed -> 4 / 7 = 0.5714, the harmonic mean of
    precision 0.5 and recall 0.6667.
    """
    # YOUR CODE (gap 4): two lines, the 0 / 0 case first.
    return 0.0


def accuracy(tp: int, fp: int, fn: int, tn: int) -> float:
    """(TP + TN) / all: the share of right answers (given)."""
    return (tp + tn) / (tp + fp + fn + tn)


def report(name: str, c: Counts) -> str:
    """One line: the four counts and the four scores (given)."""
    return (
        f"{name:20} TP {c.tp:4}  FP {c.fp:6,}  FN {c.fn:4}  TN {c.tn:6,} |"
        f" precision {precision(c.tp, c.fp):.4f}  recall {recall(c.tp, c.fn):.4f}"
        f"  F1 {f1(c.tp, c.fp, c.fn):.4f}  accuracy {accuracy(*c):.4f}"
    )


def main() -> None:
    """Run your functions on the page's ten orders and on the shop (given)."""
    # 1. The page's ten made-up orders: 3 late; the model flags 4, of them 2 late.
    truth = np.array([1, 1, 1, 0, 0, 0, 0, 0, 0, 0])
    flagged = np.array([1, 1, 0, 1, 1, 0, 0, 0, 0, 0])
    print(report("ten orders", confusion_counts(truth, flagged)))
    print(" " * 20 + " (page: TP 2, FP 2, FN 1, TN 5; precision 0.5, recall 0.6667, F1 0.5714)")

    # 2. The shop: the first late-delivery model of 'The first model, end to end'.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.data import LABEL, load_orders
    from orbit.models.delivery.features import FEATURES, add_features, load_features
    from orbit.models.delivery.split import split_by_time
    from orbit.models.delivery.train import build_pipeline, late_probability

    try:
        orders = add_features(load_orders(), load_features())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    train, test = split_by_time(orders)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = late_probability(model, test)  # one probability of "late" per exam order
    y = test[LABEL].to_numpy()
    for name, called in (
        ("threshold 0.5", at_threshold(p, 0.5)),
        ("Leo's 930 calls", top_k(p, 930)),
        ("threshold 0.1", at_threshold(p, 0.1)),
    ):
        print(report(name, confusion_counts(y, called)))
    print(" " * 20 + " (page: TP 2 / 76 / 469; precision 0.6667 / 0.0817 / 0.0747;")
    print(" " * 20 + "  recall 0.0030 / 0.1131 / 0.6979)")


if __name__ == "__main__":
    main()
