"""Rare frauds in training: class weights, undersampling, and the repair of the probabilities.

From 'Rare classes'. Only about one training payment in 542 is a fraud. Two common ways to
make the model "pay more attention" to the frauds are to weight them up in the loss, or to
resample the training data so that frauds are less rare. Both push the model's probabilities
up: a model trained on data with more frauds believes frauds are more common. This file holds
the three small pieces the product keeps from that page: the "balanced" weights, a seeded
undersampling of the legitimate payments, and the prior-shift correction that maps the
pushed-up probabilities back to the real share of frauds.

How to use it, from Python (no download needed for these functions):

    import numpy as np
    from orbit.models.fraud.imbalance import balanced_weights, correct_prior, undersample

    y = np.array([0, 0, 0, 0, 0, 0, 0, 1])           # 1 = fraud
    print(balanced_weights(y))                       # {0: 0.571..., 1: 4.0}
    rows, beta = undersample(y, keep=0.5, seed=0)    # every fraud + half of the others
    p_s = np.array([0.5, 0.9])                       # probabilities of a model trained on rows
    print(correct_prior(p_s, beta))                  # back on the scale of the full data

What this file does:
    1. balanced_weights() computes scikit-learn's class_weight="balanced" by hand:
       n_samples / (n_classes x count of the class), for the classes 0 and 1.
    2. undersample() keeps every fraud and a random share `keep` of the legitimate payments
       (an exact number, chosen without replacement, with a seed), and returns the kept
       positions and beta, the share of legitimate payments kept.
    3. correct_prior() is the formula of Dal Pozzolo, Caelen, Johnson and Bontempi (2015):
       p = beta x p_s / (beta x p_s - p_s + 1). It turns a probability p_s of a model trained
       on the resampled data into the probability on data with the original share of frauds.
    4. weight_beta() gives the beta that does the same for a model trained with class weights:
       the weight of a legitimate payment divided by the weight of a fraud.

Words used below:
    class weight    how much one example of a class counts in the loss; {0: 1, 1: 10} makes
                    one fraud count like ten payments
    undersampling   training on fewer examples of the common class (dropping honest payments)
    beta            the share of legitimate payments kept (0.02 = 1 in 50); a fraud is always
                    kept, so the odds of fraud in the training data grow by 1 / beta
    odds            p / (1 - p): 0.2 is the odds 1 to 4, or 0.25
    prior shift     a change in the share of positives between two sets of data; here made on
                    purpose by resampling or weighting, and repaired by correct_prior()
"""

import numpy as np


def balanced_weights(y) -> dict[int, float]:
    """The class weights of scikit-learn's class_weight="balanced", computed by hand.

    In:  y, the training labels (0 = legitimate, 1 = fraud); both classes must appear.
    Out: {0: n / (2 x n_0), 1: n / (2 x n_1)}, where n is the number of examples and n_0, n_1
         the counts of each class. Each class then weighs n / 2 in total: half the loss each.
    Raises ValueError when a class is missing or y holds something other than 0 and 1.
    """
    y = np.asarray(y)
    if not np.isin(y, [0, 1]).all():
        raise ValueError("y must hold only 0 and 1")
    counts = np.bincount(y.astype(int), minlength=2)
    if (counts == 0).any():
        raise ValueError("both classes must appear in y")
    return {0: float(len(y) / (2 * counts[0])), 1: float(len(y) / (2 * counts[1]))}


def undersample(y, keep: float, seed: int = 0) -> tuple[np.ndarray, float]:
    """Keep every fraud and a random share `keep` of the legitimate payments.

    In:  y, the labels (0/1); keep, the share of legitimate payments to keep, above 0 and at
         most 1 (0.02 keeps 1 in 50); seed, for the random choice (the same seed gives the
         same rows).
    Out: (rows, beta): rows, the kept positions in y, sorted (so the time order is kept);
         beta, the share of legitimate payments really kept (round(keep x n_0) / n_0), the
         number correct_prior() needs.
    """
    if not 0 < keep <= 1:
        raise ValueError("keep must be above 0 and at most 1")
    y = np.asarray(y)
    positives = np.flatnonzero(y == 1)
    negatives = np.flatnonzero(y == 0)
    n_keep = max(1, round(keep * len(negatives)))
    rng = np.random.default_rng(seed)
    # replace=False: each legitimate payment is chosen at most once.
    chosen = rng.choice(negatives, size=n_keep, replace=False)
    rows = np.sort(np.concatenate([positives, chosen]))
    return rows, n_keep / len(negatives)


def correct_prior(p_s, beta: float) -> np.ndarray:
    """Map probabilities of a model trained on resampled data back to the original data.

    The formula (Dal Pozzolo and others, 2015): p = beta x p_s / (beta x p_s - p_s + 1).
    Keeping only a share beta of the legitimate payments multiplies the odds of fraud by
    1 / beta; this multiplies them back by beta. It never changes the order of the scores.

    In:  p_s, probabilities from 0 to 1 (a number or an array); beta, above 0 and at most 1
         (1 changes nothing).
    Out: the corrected probabilities, as a NumPy array of the same shape.
    """
    if not 0 < beta <= 1:
        raise ValueError("beta must be above 0 and at most 1")
    p_s = np.asarray(p_s, dtype=float)
    return beta * p_s / (beta * p_s - p_s + 1)


def weight_beta(class_weight: dict) -> float:
    """The beta for correct_prior() of a model trained with class weights.

    A weight w_1 on frauds and w_0 on legitimate payments acts, on average, like repeating
    every fraud w_1 / w_0 times as often as a legitimate payment, so beta = w_0 / w_1.

    In:  class_weight, a dict {0: w_0, 1: w_1} with positive weights, w_1 at least w_0.
    Out: w_0 / w_1 (for "balanced" on the training payments: 415 / 224,450 = 0.00185).
    """
    w0, w1 = float(class_weight[0]), float(class_weight[1])
    if w0 <= 0 or w1 < w0:
        raise ValueError("the weights must be positive, with the fraud weight at least w_0")
    return w0 / w1
