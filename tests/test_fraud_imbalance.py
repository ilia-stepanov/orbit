"""Tests for the rare-class helpers of Orbit Pay's fraud model (src/orbit/models/fraud/imbalance.py).

No download needed: made-up labels and made-up payments. scikit-learn is the reference for
the "balanced" weights, and a logistic regression on made-up data checks that the prior-shift
correction brings an undersampled model's probabilities back to the full-data scale.
"""

import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from sklearn.utils.class_weight import compute_class_weight

from orbit.models.fraud.imbalance import (
    balanced_weights,
    correct_prior,
    undersample,
    weight_beta,
)


def test_balanced_weights_match_scikit_learn():
    y = np.array([0] * 224_450 + [1] * 415)  # the training payments of the page
    ours = balanced_weights(y)
    ref = compute_class_weight(class_weight="balanced", classes=np.array([0, 1]), y=y)
    assert ours[0] == pytest.approx(ref[0]) and ours[1] == pytest.approx(ref[1])
    assert ours[1] == pytest.approx(224_865 / 830)  # 270.92
    # each class weighs half of the examples in total
    assert 224_450 * ours[0] == pytest.approx(224_865 / 2)
    assert 415 * ours[1] == pytest.approx(224_865 / 2)


def test_balanced_weights_need_both_classes():
    with pytest.raises(ValueError):
        balanced_weights([0, 0, 0])
    with pytest.raises(ValueError):
        balanced_weights([0, 2, 1])


def test_undersample_keeps_every_fraud_and_the_right_share():
    y = np.array([1] * 10 + [0] * 1_000)
    rows, beta = undersample(y, keep=0.02, seed=0)
    assert (y[rows] == 1).sum() == 10  # every fraud
    assert (y[rows] == 0).sum() == 20  # 2% of 1,000
    assert beta == pytest.approx(0.02)
    assert np.all(np.diff(rows) > 0)  # sorted, no position twice


def test_undersample_is_repeatable_with_a_seed():
    y = np.array([0, 1] * 500)
    a, _ = undersample(y, keep=0.3, seed=7)
    b, _ = undersample(y, keep=0.3, seed=7)
    c, _ = undersample(y, keep=0.3, seed=8)
    assert np.array_equal(a, b) and not np.array_equal(a, c)


def test_undersample_rejects_a_bad_share():
    with pytest.raises(ValueError):
        undersample([0, 1], keep=0)
    with pytest.raises(ValueError):
        undersample([0, 1], keep=1.5)


def test_correct_prior_worked_example_and_identity():
    # the page's example: beta 0.02, p_s 0.5 -> 0.01 / 0.51 = 0.0196
    assert correct_prior(0.5, 0.02) == pytest.approx(0.01 / 0.51)
    p = np.linspace(0, 1, 11)
    assert np.allclose(correct_prior(p, 1.0), p)  # beta 1 changes nothing
    assert correct_prior(0.0, 0.1) == 0 and correct_prior(1.0, 0.1) == pytest.approx(1)


def test_correct_prior_is_an_intercept_shift_and_keeps_the_order():
    rng = np.random.default_rng(0)
    p_s = rng.uniform(0.001, 0.999, size=1_000)
    beta = 0.01
    shifted = 1 / (1 + np.exp(-(np.log(p_s / (1 - p_s)) + np.log(beta))))
    assert np.allclose(correct_prior(p_s, beta), shifted)
    order = np.argsort(p_s)
    assert np.all(np.diff(correct_prior(p_s, beta)[order]) >= 0)


def test_correct_prior_rejects_a_bad_beta():
    with pytest.raises(ValueError):
        correct_prior(0.5, 0)
    with pytest.raises(ValueError):
        correct_prior(0.5, 2)


def test_weight_beta():
    assert weight_beta({0: 1, 1: 10}) == pytest.approx(0.1)
    w = balanced_weights(np.array([0] * 224_450 + [1] * 415))
    assert weight_beta(w) == pytest.approx(415 / 224_450)
    with pytest.raises(ValueError):
        weight_beta({0: 1, 1: 0.5})


def test_correction_brings_an_undersampled_model_back():
    # made-up payments: one input, frauds about 1 in 100
    rng = np.random.default_rng(1)
    n = 100_000
    y = (rng.random(n) < 0.01).astype(int)
    x = rng.normal(size=(n, 1)) + 2.0 * y[:, None]
    full = LogisticRegression(alpha=0.0).fit(x, y).predict_proba(x)[:, 1]
    rows, beta = undersample(y, keep=0.05, seed=0)
    small = LogisticRegression(alpha=0.0).fit(x[rows], y[rows]).predict_proba(x)[:, 1]
    assert small.mean() > 5 * y.mean()  # pushed up: the model saw 1 fraud in 6
    fixed = correct_prior(small, beta)
    assert fixed.mean() == pytest.approx(y.mean(), rel=0.15)  # back near the real share
    assert np.median(np.abs(fixed - full)) < 0.002
