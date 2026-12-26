"""Tests for your task of 'Many classes: softmax'.

Run: uv run pytest gym/077-many-classes-softmax

What the tests check:
    1. softmax() gives the page's values, equals SciPy's softmax (a trusted one), and stays
       right for scores of ±1,000 without a warning.
    2. cross_entropy() gives the page's 0.4170, equals −ln of SciPy's softmax probabilities,
       and gives 800 for a sure, wrong row without a warning.
    3. cross_entropy_gradient() gives the page's one-row example and agrees with the gradient
       measured by nudging (gradient_check of 'Slopes: the derivative').
    4. fit() (given, it uses your gradient) gives the four orders the probabilities of the
       sigmoid model, and agrees with scikit-learn's LogisticRegression with several classes
       and its penalty switched off (alpha=0).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    SciPy         a well-known library of math tools; scipy.special.softmax is its softmax
    scikit-learn  the well-known library of ready-made models, used here as the reference
    approx        pytest.approx: equal up to tiny rounding differences
"""

import warnings

import numpy as np
import pytest
import scipy.special
from sklearn.linear_model import LogisticRegression
from task import (
    add_bias_column,
    cross_entropy,
    cross_entropy_gradient,
    fit,
    predict_proba,
    softmax,
)

from scratch.numbers.derivatives import gradient_check


def random_scores(spread, rows=40, classes=4, seed=77):
    """A table of random scores, rows × classes."""
    return np.random.default_rng(seed).normal(scale=spread, size=(rows, classes))


def made_up(rows=600, seed=77):
    """Two inputs of very different sizes and three classes."""
    rng = np.random.default_rng(seed)
    x = np.array([600.0, 25.0]) + rng.normal(size=(rows, 2)) * np.array([600.0, 8.0])
    z = x @ np.array([[0.002, -0.001, 0.0], [0.1, 0.0, -0.1]])
    p = scipy.special.softmax(z, axis=1)
    return x, np.array([rng.choice(3, p=row) for row in p])


# --- gap 1: softmax --------------------------------------------------------------------------


def test_softmax_values_of_the_page():
    assert softmax([[2.0, 1.0, 0.1]])[0] == pytest.approx([0.659001, 0.242433, 0.098566], abs=1e-6)


@pytest.mark.parametrize("spread", [1.0, 1000.0])
def test_softmax_equals_scipy_without_warnings(spread):
    z = random_scores(spread)
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # an overflow warning fails the test
        ours = softmax(z)
    np.testing.assert_allclose(ours, scipy.special.softmax(z, axis=1), rtol=1e-10, atol=1e-300)
    assert softmax([[1000.0, 1001.0, 1002.0]])[0] == pytest.approx(
        [0.090031, 0.244728, 0.665241], abs=1e-6
    )


# --- gap 2: the cross-entropy ----------------------------------------------------------------


def test_cross_entropy_of_the_page():
    assert cross_entropy([[2.0, 1.0, 0.1]], [0]) == pytest.approx(0.41703, abs=1e-5)
    assert cross_entropy([[2.0, 1.0, 0.1]], [2]) == pytest.approx(2.31703, abs=1e-5)


def test_cross_entropy_equals_scipy():
    z = random_scores(3.0)
    labels = np.random.default_rng(1).integers(0, 4, size=len(z))
    expected = -np.mean(scipy.special.log_softmax(z, axis=1)[np.arange(len(z)), labels])
    assert cross_entropy(z, labels) == pytest.approx(expected, rel=1e-10)


def test_cross_entropy_survives_a_sure_wrong_row():
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # "divide by zero in log" fails the test
        loss = cross_entropy([[0.0, -800.0]], [1])
    assert loss == pytest.approx(800.0), "compute it from the scores with log-sum-exp"


# --- gap 3: the gradient ---------------------------------------------------------------------


def test_gradient_of_the_page_row():
    g = cross_entropy_gradient(np.array([[1.0, 2.0]]), [0], np.zeros((2, 3)))
    np.testing.assert_allclose(g, [[-2 / 3, 1 / 3, 1 / 3], [-4 / 3, 2 / 3, 2 / 3]], atol=1e-12)


def test_gradient_agrees_with_nudging():
    x, labels = made_up(rows=200)
    xb = add_bias_column((x - x.mean(axis=0)) / x.std(axis=0))
    w = np.random.default_rng(3).normal(size=(3, 3))

    def loss(v):  # the cross-entropy written with SciPy, so this test checks gap 3 alone
        log_p = scipy.special.log_softmax(xb @ v.reshape(3, 3), axis=1)
        return -np.mean(log_p[np.arange(len(labels)), labels])

    check = gradient_check(
        loss,
        lambda v: cross_entropy_gradient(xb, labels, v.reshape(3, 3)).ravel(),
        w.ravel(),
    )
    assert check.ok, f"relative error {check.relative_error:.1e}: the formula is not the slope"


# --- all together: training ------------------------------------------------------------------


def test_two_classes_give_the_sigmoid_model_of_the_four_orders():
    x4 = np.array([[0.5], [1.0], [1.5], [2.0]])
    scaler, w, _ = fit(x4, np.array([0, 1, 0, 1]), n_classes=2)
    p_late = predict_proba(scaler, w, x4)[:, 1]
    assert p_late == pytest.approx([0.2039, 0.3884, 0.6116, 0.7961], abs=1e-4)


def test_fit_agrees_with_scikit_learn():
    x, labels = made_up()
    scaler, w, steps = fit(x, labels, n_classes=3, tolerance=1e-8)
    assert steps < 10_000, "the walk did not reach the bottom"
    reference = LogisticRegression(alpha=0.0, tol=1e-10, max_iter=10_000)
    reference.fit(scaler.transform(x), labels)
    np.testing.assert_allclose(w[0], reference.intercept_, atol=1e-4)
    np.testing.assert_allclose(w[1:], reference.coef_.T, atol=1e-4)
