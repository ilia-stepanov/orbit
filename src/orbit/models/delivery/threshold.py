"""Choose the decision threshold of the late-delivery model by what its mistakes cost.

From 'The threshold is a business decision'. The model gives every order a probability of
being late; somebody must choose the line above which Leo's team calls the customer. This
file puts a price on each of the four boxes (a cost matrix), adds up the cost of every
possible line, and finds the cheapest one, with or without a limit on the number of calls.

How to use it, from Python (no database needed):

    import numpy as np
    from orbit.models.delivery.threshold import PRICES, best_threshold, break_even

    y = np.array([1, 0, 1, 0, 0])                   # the truth: 1 = late
    p = np.array([0.9, 0.6, 0.3, 0.2, 0.1])         # the model's probabilities
    print(break_even(PRICES))                       # 0.0769: act above this, if p is calibrated
    point = best_threshold(y, p, PRICES)            # the cheapest line on these orders
    print(point.threshold, point.called, point.cost)
    point = best_threshold(y, p, PRICES, max_called=1)  # at most one call

What this file does:
    1. CostMatrix holds a price for each box; PRICES are the prices agreed with Leo (support)
       and Sam (finance) for the late-delivery warning. They are assumptions, written down so
       that anyone can change them and see what moves.
    2. total_cost() and expected_cost() give the cost of a set of decisions: the four counts
       times their prices, in total or per order.
    3. break_even() is the formula for calibrated probabilities: act when the probability of
       "late" is above C_FP' / (C_FP' + C_FN'), with the prices measured from the right answer
       of each row (regret()).
    4. cost_curve() sorts the orders once and gives the four counts and the cost for EVERY
       distinct line: call nobody, call the order with the highest probability, the two
       highest, ... call everybody. Orders with the same probability are called together.
    5. best_threshold() picks the cheapest line from that curve, optionally only among lines
       that call at most `max_called` orders (Leo's team has time for one order in twenty).

Words used below:
    threshold       the line: an order is called when its probability is AT OR ABOVE it (the
                    rule of scikit-learn's TunedThresholdClassifierCV; predict() and
                    'Precision and recall' use "strictly above": they differ only for an
                    order whose probability equals the threshold exactly)
    TP, FP, FN, TN  caught (late, called), false alarm (on time, called), missed (late, not
                    called), correctly ignored (on time, not called)
    cost matrix     one price per box, in reais (R$, the money of Brazil) per order
    expected cost   the average cost per order of a set of decisions
    regret          the extra cost of a box compared with the right decision for that order:
                    for a late order, FN - TP; for an on-time order, FP - TN
    calibrated      a probability that means what it says: of the orders given 0.08, about
                    8 in 100 are late ('Is 70% really 70%? Calibration')
    operating point the threshold that is used, with its four counts and its cost
    ArrayLike       the type hint (from numpy.typing) for anything NumPy can turn into an
                    array: a list, a NumPy array, a pandas column
"""

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
from numpy.typing import ArrayLike


@dataclass(frozen=True)
class CostMatrix:
    """The price of each of the four boxes, per order (frozen=True: it cannot be changed by
    accident after it is made; make a new one instead)."""

    tp: float  # caught: a late order whose customer was called
    fp: float  # false alarm: an on-time order whose customer was called
    fn: float  # missed: a late order whose customer was not called
    tn: float  # correctly ignored: an on-time order left alone

    def regret(self) -> "CostMatrix":
        """The same decisions priced from the right answer of each row.

        Subtract C_TP from the "late" row and C_TN from the "on time" row: the right answers
        cost 0, a miss costs C_FN - C_TP, a false alarm C_FP - C_TN. Every possible set of
        decisions gets cheaper by the same amount (late orders × C_TP + on-time orders × C_TN),
        so the cheapest threshold does not move.
        """
        return CostMatrix(tp=0.0, fp=self.fp - self.tn, fn=self.fn - self.tp, tn=0.0)


# The prices agreed with Leo (head of customer support) and Sam (finance), in reais per order.
# Assumptions, not measurements: Orbit's shop has no data on calls or on lost customers.
#   tn  0   nothing happens
#   fp  5   one call: about 5 minutes of an agent who costs about R$ 60 an hour with everything
#   fn  80  two "where is my parcel?" contacts (R$ 10 each) + an expected R$ 60 of lost future
#           profit (about 60% of late customers give 1 or 2 stars, 'From a business goal to an
#           ML task', and an angry customer is assumed to take R$ 100 of future profit away)
#   tp  20  the call (R$ 5) + R$ 15: the parcel is still late, but the customer knows the new
#           date and does not write to support; Leo assumes about 15% of them still get angry
PRICES = CostMatrix(tp=20.0, fp=5.0, fn=80.0, tn=0.0)

# Leo's team has time to call one order in twenty: 5% of the orders (930 of the 18,603 exam
# orders, as in 'The first model, end to end').
CALL_SHARE = 0.05


class CostCurve(NamedTuple):
    """Every distinct line, from "call nobody" (row 0) to "call everybody" (last row).

    Each field is a NumPy array with one value per line. Row i calls every order whose
    probability is at or above thresholds[i]; row 0 has threshold infinity (nobody is called).
    """

    thresholds: np.ndarray
    called: np.ndarray
    tp: np.ndarray
    fp: np.ndarray
    fn: np.ndarray
    tn: np.ndarray
    cost: np.ndarray  # the total cost of the line, in the units of the prices


class OperatingPoint(NamedTuple):
    """One chosen line: call the orders at or above `threshold`, with its counts and cost."""

    threshold: float
    called: int
    tp: int
    fp: int
    fn: int
    tn: int
    cost: float  # total
    cost_per_order: float  # total / number of orders: the expected cost of one order


def _check(y_true: ArrayLike, scores: ArrayLike) -> tuple[np.ndarray, np.ndarray]:
    """The labels as 0/1 integers and the scores as floats; a ValueError if they do not fit."""
    y = np.asarray(y_true)
    s = np.asarray(scores, dtype=float)
    if y.shape != s.shape or y.ndim != 1:
        raise ValueError("y_true and scores must be two flat arrays of the same length")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("y_true must hold only 0 (on time) and 1 (late)")
    if np.isnan(s).any():
        raise ValueError("scores must not hold NaN")
    return y.astype(int), s


def total_cost(tp: int, fp: int, fn: int, tn: int, prices: CostMatrix) -> float:
    """C_TP × TP + C_FP × FP + C_FN × FN + C_TN × TN: the four counts times their prices.

    Example with PRICES: TP 76, FP 854, FN 596, TN 17,077 (Leo's list of 930 calls) gives
    20 × 76 + 5 × 854 + 80 × 596 + 0 = 53,470 reais.
    """
    return prices.tp * tp + prices.fp * fp + prices.fn * fn + prices.tn * tn


def expected_cost(
    y_true: ArrayLike, scores: ArrayLike, threshold: float, prices: CostMatrix
) -> float:
    """The average cost per order when every order with a score at or above `threshold` is
    called. In: the labels (1 = late), the scores, the threshold, the prices. Out: a number."""
    y, s = _check(y_true, scores)
    called = s >= threshold
    tp = int(np.sum(called & (y == 1)))
    fp = int(np.sum(called & (y == 0)))
    fn = int(np.sum(~called & (y == 1)))
    tn = int(np.sum(~called & (y == 0)))
    return total_cost(tp, fp, fn, tn, prices) / len(y)


def break_even(prices: CostMatrix) -> float:
    """The probability above which acting is cheaper than not acting, for ONE order whose
    probability p of "late" is calibrated:

        cost of calling     = p × C_TP + (1 - p) × C_FP
        cost of not calling = p × C_FN + (1 - p) × C_TN
        calling is cheaper when p > (C_FP - C_TN) / ((C_FP - C_TN) + (C_FN - C_TP))

    With PRICES: 5 / (5 + 60) = 0.0769. A ValueError if acting never pays or always pays
    (the bottom is 0 or a regret is negative).
    """
    r = prices.regret()
    if r.fp < 0 or r.fn < 0 or r.fp + r.fn == 0:
        raise ValueError("a mistake must cost at least as much as the right answer")
    return r.fp / (r.fp + r.fn)


def cost_curve(y_true: ArrayLike, scores: ArrayLike, prices: CostMatrix) -> CostCurve:
    """The four counts and the cost of every distinct line, in one sort and one pass.

    In:  the labels (1 = late), the scores (probabilities), the prices.
    Out: a CostCurve with len(distinct scores) + 1 rows.
    How: sort the orders from the highest score down; the running sum of the labels is the
    number of late orders among the top k (TP), and k - TP is FP. Only the last position of
    each group of equal scores is kept, because a line cannot separate two equal scores.
    """
    y, s = _check(y_true, scores)
    order = np.argsort(-s, kind="stable")  # highest first; "stable" keeps ties in input order
    s_sorted, y_sorted = s[order], y[order]
    tp_run = np.cumsum(y_sorted)  # late orders among the top 1, 2, ..., n
    fp_run = np.cumsum(1 - y_sorted)  # on-time orders among them
    # True at the last position of each group of equal scores (the next score is lower).
    last = np.r_[s_sorted[1:] != s_sorted[:-1], True]
    tp = np.r_[0, tp_run[last]]  # row 0: nobody is called
    fp = np.r_[0, fp_run[last]]
    thresholds = np.r_[np.inf, s_sorted[last]]
    late, on_time = int(y.sum()), int(len(y) - y.sum())
    fn, tn = late - tp, on_time - fp
    cost = prices.tp * tp + prices.fp * fp + prices.fn * fn + prices.tn * tn
    return CostCurve(thresholds, tp + fp, tp, fp, fn, tn, cost.astype(float))


def best_threshold(
    y_true: ArrayLike, scores: ArrayLike, prices: CostMatrix, max_called: int | None = None
) -> OperatingPoint:
    """The cheapest line, optionally among the lines that call at most `max_called` orders.

    In:  the labels, the scores, the prices, and the most calls allowed (None = no limit).
    Out: an OperatingPoint. When two lines cost the same, the one with fewer calls wins.
    "Call nobody" is always allowed, so there is always an answer.
    """
    curve = cost_curve(y_true, scores, prices)
    cost = curve.cost
    if max_called is not None:
        cost = np.where(curve.called <= max_called, cost, np.inf)  # forbid the longer lists
    i = int(np.argmin(cost))  # argmin returns the first of equal values: the fewest calls
    n = int(curve.called[-1])
    return OperatingPoint(
        threshold=float(curve.thresholds[i]),
        called=int(curve.called[i]),
        tp=int(curve.tp[i]),
        fp=int(curve.fp[i]),
        fn=int(curve.fn[i]),
        tn=int(curve.tn[i]),
        cost=float(curve.cost[i]),
        cost_per_order=float(curve.cost[i]) / n,
    )
