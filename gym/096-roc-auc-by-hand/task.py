"""Your task for 'ROC-AUC by hand': one number for the whole ranking, found three ways.

Fill in the three places marked "# YOUR CODE". Each needs two to four lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/096-roc-auc-by-hand

The tests say which function is still wrong. When all of them pass, run your functions on
the page's eight orders and on the late-delivery model's exam (about 3 seconds; the shop
part needs the database and is skipped without it):

    uv run python gym/096-roc-auc-by-hand/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/metrics/roc.py.

What this file does:
    1. auc_by_pairs() is the definition: the share of (late, on-time) pairs in which the
       late order has the higher score, ties counting one half.                   (gap 1)
    2. auc_by_ranks() finds the same number from the ranks: U = rank sum of the late
       orders - n_pos (n_pos + 1) / 2, and AUC = U / (n_pos x n_neg).              (gap 2)
    3. roc_points() walks down the list sorted by score with running counts and returns
       the points of the ROC curve.                                                (gap 3)
    4. rank_with_ties(), auc_trapezoid() and main() are given.

Words used below:
    label      the true answer of an order: 1 = late (the "positive" class), 0 = on time
    score      the model's number for the order (here a probability of "late"); higher
               means "more likely late"
    pair       one late order and one on-time order; "won" when the late one has the
               higher score, half won when the two scores are equal (a tie)
    rank       the place of a score in the sorted list, 1 for the smallest; equal scores
               share the mean of their places: [0.2, 0.6, 0.6, 0.9] -> [1, 2.5, 2.5, 4]
    n_pos      the number of late orders; n_neg the number of on-time orders
    TPR        true positive rate: of the late orders, the share called late (= recall)
    FPR        false positive rate: of the on-time orders, the share called late
    ROC curve  the points (FPR, TPR) for every threshold, from (0, 0) to (1, 1)
    AUC        the area under the ROC curve
    cumsum     NumPy's running total: np.cumsum([1, 0, 1]) = [1, 1, 2]
    mask       an array of True/False; s[y == 1] keeps the scores of the late orders
"""

import numpy as np


def rank_with_ties(values) -> np.ndarray:
    """The rank of every value, 1 for the smallest; ties share their mean rank (given)."""
    v = np.asarray(values, dtype=np.float64)
    order = np.argsort(v, kind="stable")
    v_sorted = v[order]
    starts = np.r_[0, np.flatnonzero(np.diff(v_sorted) != 0) + 1]  # where each run starts
    ends = np.r_[starts[1:], len(v)]  # one past where it ends
    ranks = np.empty(len(v))
    ranks[order] = np.repeat((starts + 1 + ends) / 2, ends - starts)  # mean place of the run
    return ranks


def auc_by_pairs(y, scores) -> float:
    """ROC-AUC by its definition: look at every (late, on-time) pair.

    In:  y, 0 or 1 per order; scores, one number per order.
    Out: (pairs where the late score is higher + 0.5 x pairs that tie) / (n_pos x n_neg).
    Example: late scores [0.9, 0.7], on-time scores [0.8, 0.1]: 0.9 beats both, 0.7 beats
             one -> 3 of 4 pairs -> 0.75.
    """
    y, s = np.asarray(y), np.asarray(scores, dtype=np.float64)
    late, on_time = s[y == 1], s[y == 0]
    # YOUR CODE (gap 1): count the pairs won, ties as one half, into `won`. Two loops work
    # (for a in late: for b in on_time: ...); so does NumPy: late[:, None] > on_time is a
    # table of True/False with one row per late order, and np.sum() counts its Trues.
    won = 0.0
    return float(won / (len(late) * len(on_time)))


def auc_by_ranks(y, scores) -> float:
    """ROC-AUC from the ranks: U / (n_pos x n_neg), with U = rank sum - n_pos (n_pos + 1) / 2.

    Example: the page's eight orders: the late ranks are 8, 6 and 4.5, their sum 18.5,
             U = 18.5 - 3 x 4 / 2 = 12.5, AUC = 12.5 / (3 x 5) = 0.8333.
    """
    y = np.asarray(y)
    n_pos = int(np.sum(y == 1))  # late orders
    n_neg = len(y) - n_pos  # on-time orders
    # YOUR CODE (gap 2): the ranks of all the scores (rank_with_ties(scores)), the sum of the ranks
    # of the late orders (a mask), then U = rank sum - n_pos (n_pos + 1) / 2. Three lines.
    u = 0.0
    return float(u / (n_pos * n_neg))


def roc_points(y, scores) -> tuple[np.ndarray, np.ndarray]:
    """The ROC curve: (fpr, tpr), one point per distinct score, starting at (0, 0).

    Example: y [1, 0, 1, 0], scores [0.9, 0.8, 0.7, 0.1] ->
             fpr [0, 0, 0.5, 0.5, 1], tpr [0, 0.5, 0.5, 1, 1].
    """
    y, s = np.asarray(y), np.asarray(scores, dtype=np.float64)
    order = np.argsort(-s, kind="stable")  # from the highest score down
    s_sorted = s[order]
    # YOUR CODE (gap 3): put the labels in the same order (y_sorted = y[order]), then walk
    # down the sorted list with running counts: tp = how many late orders were passed after
    # each position (np.cumsum of y_sorted), fp = how many on-time orders (np.cumsum of
    # 1 - y_sorted). Three lines, replacing the two below.
    tp = np.zeros(len(y))
    fp = np.zeros(len(y))
    # Equal scores cross the threshold together: keep the last position of each run (given).
    last_of_run = np.r_[np.diff(s_sorted) != 0, True]
    tp, fp = np.r_[0, tp[last_of_run]], np.r_[0, fp[last_of_run]]
    # Counts to rates: divide by all on-time and all late orders (given). max(..., 1) only
    # avoids a division by 0 while the gap is empty.
    return fp / max(fp[-1], 1), tp / max(tp[-1], 1)


def auc_trapezoid(x, y) -> float:
    """The area under the points (x, y): strips of width x[i+1] - x[i] and height the mean
    of their two ends (given)."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    return float(np.sum(np.diff(x) * (y[:-1] + y[1:]) / 2))


def main() -> None:
    """Run your functions on the page's eight orders and on the shop (given)."""
    # 1. The page's eight made-up orders: 3 late, 5 on time, a tie at 0.6.
    y8 = np.array([1, 0, 1, 0, 1, 0, 0, 0])
    s8 = np.array([0.9, 0.8, 0.7, 0.6, 0.6, 0.4, 0.3, 0.2])
    fpr, tpr = roc_points(y8, s8)
    print(
        f"eight orders  pairs {auc_by_pairs(y8, s8):.4f}  ranks {auc_by_ranks(y8, s8):.4f}"
        f"  trapezoids {auc_trapezoid(fpr, tpr):.4f}   (page: 0.8333 three times)"
    )

    # 2. The shop: the model of the phase on its 18,603 exam orders.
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
    y = test[LABEL].to_numpy().astype(int)
    fpr, tpr = roc_points(y, p)
    print(
        f"the exam      pairs {auc_by_pairs(y, p):.4f}  ranks {auc_by_ranks(y, p):.4f}"
        f"  trapezoids {auc_trapezoid(fpr, tpr):.4f}   (page: 0.7343 three times)"
    )


if __name__ == "__main__":
    main()
