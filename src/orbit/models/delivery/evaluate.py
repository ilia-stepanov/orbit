"""The exam of the late-delivery model as one typed result: evaluate() returns an Evaluation.

From 'Python that other people can read'. Before this file, the model's numbers lived in
two places: train.py's main() computed a few of them in between its print() lines, and the
numbers of the phase 'Is the model any good?' (ROC-AUC, the cost of Leo's list, the
calibration error) were computed only inside lab scripts. Now one function computes all of
them and returns them in one object; whoever called it decides what to print, test or record.

How to use it, from Python (no database needed):

    import numpy as np
    from orbit.models.delivery.evaluate import evaluate
    from orbit.models.delivery.settings import Settings

    labels = np.array([1, 0, 0, 1, 0, 0, 0, 0, 0, 0])
    probabilities = np.array([0.9, 0.6, 0.3, 0.2, 0.1, 0.1, 0.1, 0.05, 0.05, 0.01])
    result = evaluate(labels, probabilities, Settings(call_share=0.2, calibration_bins=2))
    print(result.auc, result.flagged, result.caught_in_top)   # 0.875 2 1

What this file does:
    1. calibration_error(): the expected calibration error (ECE) on bins that hold the same
       number of orders, the same number as 'Is 70% really 70%? Calibration' computed by hand
       with scratch.metrics.calibration (the tests compare the two).
       fair_caught() (from 'A stronger model takes over'): how many late orders Leo's list
       catches when several orders share the score at the cut, counted fairly; count_text()
       prints such a count.
    2. Evaluation: a frozen dataclass with every number of the exam, each with a type.
    3. evaluate(): from the true labels and the model's probabilities to an Evaluation, in
       the order the phase 'Is the model any good?' asks its questions: how many orders, the
       mistakes at the threshold, Leo's list and its cost, ranking (AUC), calibration.

Words used below:
    label           the right answer of an order: 1 = arrived late, 0 = on time
    probability     the model's number from 0 to 1 that an order will be late
    threshold       the line: an order is called late when its probability is ABOVE it
    Leo's list      the riskiest `call_share` of the orders (5%: 930 of the 18,603 exam orders),
                    the customers Leo's team calls
    ROC-AUC         the chance that a random late order gets a higher probability than a
                    random on-time order: 0.5 is guessing, 1.0 is perfect ('ROC-AUC by hand')
    ECE             expected calibration error: the gaps between the mean probability and the
                    share of late orders in each bin, weighted by the share of orders in the bin
    Brier score     the mean of (probability - label) squared: lower is better
    saving          the cost of calling nobody minus the cost of calling Leo's list, in reais,
                    with the prices of 'The threshold is a business decision'
    tie             two or more orders with exactly the same probability; a tree model gives
                    the same number to every order in one leaf, so it makes many ties
    fair count      the late orders Leo's list catches on average if the orders tied at the
                    cut were called in a random order ('Grow the tree, then stop it')
"""

from dataclasses import dataclass

import numpy as np
from numpy.typing import ArrayLike
from sklearn.metrics import brier_score_loss, roc_auc_score

from orbit.models.delivery.settings import DEFAULTS, Settings
from orbit.models.delivery.threshold import PRICES, CostMatrix, total_cost


def calibration_error(labels: ArrayLike, probabilities: ArrayLike, n_bins: int = 10) -> float:
    """The expected calibration error (ECE) on `n_bins` bins with the same number of orders.

    In:  the labels (0 or 1), the probabilities (same length), the number of bins.
    Out: ECE = the sum over the bins of (orders in the bin / all orders) x |share late in the
         bin - mean probability in the bin|. 0 means every bin keeps its promise.
    Example: 10 orders in 2 bins of 5; bin 1 has mean probability 0.1 and 1 late order
         (share 0.2), bin 2 mean 0.5 and 3 late (share 0.6): 0.5 x 0.1 + 0.5 x 0.1 = 0.1.

    The bin edges are the 0th, 10th, ..., 100th percentiles of the probabilities; a
    probability that falls exactly on an inner edge goes into the lower bin (the rule of
    scikit-learn's calibration_curve and of scratch.metrics.calibration).
    """
    y = np.asarray(labels, dtype=float)
    p = np.asarray(probabilities, dtype=float)
    edges = np.percentile(p, np.linspace(0, 100, n_bins + 1))
    # searchsorted on the inner edges counts the inner edges strictly below each probability:
    # that count is the probability's bin number, 0 to n_bins - 1.
    bins = np.searchsorted(edges[1:-1], p)
    count = np.bincount(bins, minlength=n_bins)
    full = count > 0  # with many equal probabilities a bin can stay empty: skip it
    mean_p = np.bincount(bins, weights=p, minlength=n_bins)[full] / count[full]
    share_late = np.bincount(bins, weights=y, minlength=n_bins)[full] / count[full]
    return float(np.sum(count[full] / len(p) * np.abs(share_late - mean_p)))


def fair_caught(labels: ArrayLike, probabilities: ArrayLike, flagged: int) -> int | float:
    """The late orders among the `flagged` riskiest, with ties at the cut shared fairly.

    In:  the labels (0 or 1), the probabilities (same order), the length of the list.
    Out: the expected number of late orders on the list if the orders whose probability
         equals the cut were called in a random order. Orders above the cut count fully; of
         the orders AT the cut, only `places` (the places left on the list) are called, so
         each of them counts places / (orders at the cut), and the late ones among them add
         places x (share late among them).
         An int when the count is a whole number (always, when there are no ties: the
         logistic regression's 76 stays 76), else a float such as 128.7.
    Example: probabilities 0.9, 0.5, 0.5, 0.5, 0.1 with labels 1, 1, 0, 0, 0 and a list of 2:
         0.9 is above the cut (1 late); one place is left for three orders at 0.5, one of
         them late: 1 + 1 x 1/3 = 1.33. Taking the tied orders in table order would give 2.
    """
    y = np.asarray(labels).astype(int)
    p = np.asarray(probabilities, dtype=float)
    if flagged <= 0:
        return 0
    cut = np.sort(p)[::-1][flagged - 1]  # the probability of the last order on the list
    above, at = p > cut, p == cut
    places = flagged - int(above.sum())  # places left for the orders at the cut
    caught = int(y[above].sum()) + places * float(y[at].mean())
    return round(caught) if abs(caught - round(caught)) < 1e-9 else caught


def count_text(count: float) -> str:
    """A count of Leo's list as text: "76" for a whole number, "128.7" for a shared one."""
    return f"{count:.0f}" if abs(count - round(count)) < 1e-9 else f"{count:.1f}"


@dataclass(frozen=True)
class Evaluation:
    """Every number of one exam of the model. Frozen: a result is a record, not a draft."""

    orders: int  # how many orders the exam has (18,603)
    late: int  # how many of them were late (672)
    threshold: float  # the line used for `called` (0.5)
    called: int  # orders above the threshold: called late
    caught: int  # of those, really late
    right: int  # orders whose call (late or not) matched the label
    flagged: int  # the length of Leo's list (930)
    caught_in_top: int | float  # late orders on Leo's list, fair count (76)
    cost_of_list: float  # what calling Leo's list costs, in reais, with the prices
    cost_of_nobody: float  # what calling nobody costs, in reais
    auc: float  # ROC-AUC (0.7343)
    mean_probability: float  # the average probability on the exam (0.0896)
    calibration_error: float  # ECE on equal-size bins (0.0535)
    brier: float  # the Brier score (0.0373)

    @property
    def accuracy(self) -> float:
        """The share of orders whose call was right (a property: read it as result.accuracy)."""
        return self.right / self.orders

    @property
    def baseline_accuracy(self) -> float:
        """The accuracy of "every order is on time": the share of on-time orders."""
        return 1 - self.late / self.orders

    @property
    def saving(self) -> float:
        """Reais saved by calling Leo's list instead of nobody (positive = the list pays)."""
        return self.cost_of_nobody - self.cost_of_list


def evaluate(
    labels: ArrayLike,
    probabilities: ArrayLike,
    settings: Settings = DEFAULTS,
    prices: CostMatrix = PRICES,
) -> Evaluation:
    """Score the model's probabilities against the true labels: every number of the exam.

    In:  labels         1 = late, 0 = on time, one per order
         probabilities  the model's probability of "late", same orders, same order
         settings       the threshold, the share of calls and the number of calibration bins
         prices         the price of each of the four boxes (PRICES of threshold.py)
    Out: an Evaluation. Nothing is printed: the caller decides what to do with the numbers.

    Leo's list is counted fairly when orders are tied at the cut (fair_caught(); from 'A
    stronger model takes over'). Before, ties were broken by position (the earlier order
    won), which favored whichever late orders happened to come first in the table; for a
    model without ties, such as the logistic regression, the two counts are the same.
    """
    y = np.asarray(labels).astype(int)
    p = np.asarray(probabilities, dtype=float)
    if y.shape != p.shape or y.ndim != 1 or len(y) == 0:
        raise ValueError("labels and probabilities must be two flat arrays of the same length")
    late = int(y.sum())
    # The mistakes at the threshold. "Above", not "at or above": the rule of predict().
    called = p > settings.threshold
    # Leo's list: the round(share x orders) highest probabilities, ties at the cut shared.
    flagged = round(settings.call_share * len(y))
    tp = fair_caught(y, p, flagged)
    fp = flagged - tp
    return Evaluation(
        orders=len(y),
        late=late,
        threshold=settings.threshold,
        called=int(called.sum()),
        caught=int(np.sum(called & (y == 1))),
        right=int(np.sum(called == (y == 1))),
        flagged=flagged,
        caught_in_top=tp,
        cost_of_list=total_cost(tp, fp, late - tp, len(y) - late - fp, prices),
        cost_of_nobody=total_cost(0, 0, late, len(y) - late, prices),
        auc=float(roc_auc_score(y, p)),
        mean_probability=float(p.mean()),
        calibration_error=calibration_error(y, p, settings.calibration_bins),
        brier=float(brier_score_loss(y, p)),
    )
