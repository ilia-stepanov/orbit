"""Orbit Pay's plain fraud model: put the columns on one scale, then a logistic regression.

How to use it, from the project folder (~/orbit), once the data is downloaded
(see orbit/models/fraud/data.py):

    from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
    from orbit.models.fraud.model import build_pipeline, fraud_probability
    train, exam = split_by_time(load_payments())
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = fraud_probability(model, exam)      # one probability of "fraud" per exam payment

What this file does:
    1. build_pipeline() returns the untrained model: scikit-learn's StandardScaler, then
       scikit-learn's LogisticRegression with its default settings, except max_iter.
    2. fraud_probability() gives the trained model's probability of fraud for each payment.

Why this model: it is the plainest model that gives a probability, the same kind as the
late-delivery model of the phase, and it trains on 224,865 payments in about a second. Its
settings, in scikit-learn 1.10:
    alpha=1.0      the default: LogisticRegression REGULARIZES by default. It adds the price
                   0.5 x alpha x (sum of the squared weights) / n_samples to the log loss
                   (an L2 price, 'Regularization: L1 and L2'); with n = 224,865 payments
                   this price is tiny. alpha=0 is the plain, unregularized model. (`C`, the
                   old name, equal to 1 / alpha, is deprecated since 1.10.)
    l1_ratio=0.0   the default: the price is pure L2 (squares), not L1
    solver="auto"  the default: scikit-learn picks the algorithm that minimizes the loss
                   (here L-BFGS, a fast cousin of gradient descent)
    max_iter=1000  instead of the default 100: the most rounds the solver may take; 100 can
                   stop it before it has finished on this data (a ConvergenceWarning)
    class_weight=None  the default: a fraud counts as much as a legitimate payment in the
                   loss ('Rare classes' tries weighting the frauds up)

Words used below:
    pipeline        a chain of steps trained and used as one object
    StandardScaler  turns each column into (value - training average) / training spread
                    (the spread is the standard deviation), so all 29 columns have the same
                    size; Amount (up to 25,691 euros) would otherwise dwarf V1-V28
    logistic regression  a score = bias + Σ weight x column, squeezed by the sigmoid into a
                    probability from 0 to 1 ('Logistic regression by hand')
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.fraud.data import FEATURES


def build_pipeline(alpha: float = 1.0, class_weight=None) -> Pipeline:
    """The untrained plain fraud model: StandardScaler, then LogisticRegression.

    In:  alpha, the strength of the L2 price (1.0 is scikit-learn's default; 0 = none);
         class_weight, None (every payment counts the same) or, for 'Rare classes',
         "balanced" or a dict such as {0: 1, 1: 100}.
    Out: a scikit-learn Pipeline with the steps "scale" and "model"; call .fit(X, y).
    """
    return Pipeline(
        [
            ("scale", StandardScaler()),
            ("model", LogisticRegression(alpha=alpha, class_weight=class_weight, max_iter=1000)),
        ]
    )


def fraud_probability(model: Pipeline, payments: pd.DataFrame) -> np.ndarray:
    """The trained model's probability that each payment is a fraud.

    In:  a trained pipeline, and payments with the columns of FEATURES.
    Out: one number from 0 to 1 per payment: predict_proba() gives two columns, the
         probability of legitimate (0) and of fraud (1); [:, 1] keeps the second.
    """
    return model.predict_proba(payments[FEATURES])[:, 1]
