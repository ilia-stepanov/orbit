"""Tests for src/scratch/linear/softmax.py ('Many classes: softmax').

Run: uv run pytest tests/test_scratch_linear_softmax.py

What the tests check, each against a reference:
    1. softmax(), logsumexp() and log_softmax() equal SciPy's softmax, logsumexp and
       log_softmax to 12 digits, on ordinary scores and on scores of ±1,000 (also in
       float32), without a single warning; softmax_naive() really breaks on large scores.
    2. one_hot() puts a single 1 in each row, at the right class.
    3. cross_entropy() equals PyTorch's torch.nn.functional.cross_entropy (on the processor,
       in float64) to 12 digits, also for rows whose probability rounds to 0; its gradient
       equals PyTorch's autograd and the gradient measured by nudging (gradient_check of
       'Slopes: the derivative'), and the check rejects a classic wrong gradient.
    4. With two classes, softmax is the sigmoid of 'Logistic regression by hand', and the
       cross-entropy is its log loss.
    5. SoftmaxRegression agrees with scikit-learn's LogisticRegression with several classes
       and the penalty switched off (alpha=0): biases and weights to 4 decimal places,
       probabilities to 5, the predicted classes exactly. scikit-learn regularizes by default
       (alpha=1.0), so alpha=0 is set explicitly.
    6. The weights of every input add up to 0 over the classes; labels can be names; bad input
       gives a clear error.

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them
    reference     a trusted library that computes the same thing: SciPy, PyTorch, scikit-learn
    approx        pytest.approx: equal up to tiny rounding differences
    float32       numbers of 4 bytes (about 7 correct digits), against float64's 8 bytes (16)
"""

import warnings

import numpy as np
import pytest
import scipy.special
import torch
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression

from scratch.linear.linear_regression import add_bias_column
from scratch.linear.logistic_regression import log_loss, sigmoid
from scratch.linear.softmax import (
    SoftmaxRegression,
    cross_entropy,
    cross_entropy_gradient,
    cross_entropy_gradient_scores,
    cross_entropy_of_weights,
    log_softmax,
    logsumexp,
    one_hot,
    softmax,
    softmax_naive,
)
from scratch.numbers.derivatives import gradient_check


def random_scores(rows=50, classes=4, spread=3.0, seed=77):
    """A table of random scores, rows × classes."""
    return np.random.default_rng(seed).normal(scale=spread, size=(rows, classes))


def made_up(rows=1_500, seed=77):
    """Three inputs of very different sizes (like grams, cm, photos) and 3 classes from a known model."""
    rng = np.random.default_rng(seed)
    x = np.array([600.0, 2.5, 25.0]) + rng.normal(size=(rows, 3)) * np.array([600.0, 5.0, 8.0])
    true_weights = np.array([[0.002, -0.001, 0.0], [0.1, 0.0, -0.1], [-0.05, 0.05, 0.0]])
    p = softmax(x @ true_weights + np.array([0.5, 0.0, -0.5]))
    labels = np.array([rng.choice(3, p=row) for row in p])
    return x, labels


def no_warnings(function, *args):
    """Call function(*args) and fail on any warning (overflow, divide by zero, invalid value)."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        return function(*args)


# --- 1. softmax, log-sum-exp, log_softmax ----------------------------------------------------


@pytest.mark.parametrize("spread", [1.0, 30.0, 1000.0])
def test_softmax_equals_scipy(spread):
    z = random_scores(spread=spread)
    ours = no_warnings(softmax, z)
    np.testing.assert_allclose(ours, scipy.special.softmax(z, axis=1), rtol=1e-12, atol=1e-300)
    np.testing.assert_allclose(ours.sum(axis=1), 1.0, rtol=1e-12)


def test_softmax_of_the_page_example_and_any_axis():
    assert softmax([2.0, 1.0, 0.1]) == pytest.approx([0.659001, 0.242433, 0.098566], abs=1e-6)
    assert softmax([1000.0, 1001.0, 1002.0]) == pytest.approx(softmax([0.0, 1.0, 2.0]))
    z = random_scores(rows=5, classes=3)
    np.testing.assert_allclose(softmax(z.T, axis=0), scipy.special.softmax(z.T, axis=0))


def test_softmax_keeps_float32_and_survives_large_float32_scores():
    z = np.array([[100.0, 101.0, 102.0]], dtype=np.float32)
    ours = no_warnings(softmax, z)
    assert ours.dtype == np.float32
    np.testing.assert_allclose(ours, scipy.special.softmax(z.astype(np.float64), axis=1), rtol=1e-6)


def test_the_naive_softmax_breaks_where_the_page_says():
    with np.errstate(all="ignore"):
        assert np.isnan(softmax_naive(np.array([1000.0, 1001.0, 1002.0]))).all()  # inf ÷ inf
        assert np.isnan(softmax_naive(np.array([-1000.0, -1001.0, -1002.0]))).all()  # 0 ÷ 0
        assert np.isnan(softmax_naive(np.array([100.0, 101.0, 102.0], dtype=np.float32))).all()
    # float64 still copes with 100: e^102 is about 2e44, far below 1.8e308.
    assert softmax_naive(np.array([100.0, 101.0, 102.0])) == pytest.approx(softmax([0.0, 1.0, 2.0]))


@pytest.mark.parametrize("spread", [1.0, 1000.0])
def test_logsumexp_and_log_softmax_equal_scipy(spread):
    z = random_scores(spread=spread)
    np.testing.assert_allclose(
        no_warnings(logsumexp, z, 1), scipy.special.logsumexp(z, axis=1), rtol=1e-12
    )
    np.testing.assert_allclose(
        no_warnings(log_softmax, z), scipy.special.log_softmax(z, axis=1), rtol=1e-12, atol=1e-12
    )
    assert logsumexp(z, axis=1, keepdims=True).shape == (len(z), 1)


def test_log_softmax_keeps_the_log_of_a_probability_that_rounds_to_zero():
    z = np.array([0.0, -800.0])
    assert softmax(z)[1] == 0.0  # e^(−800) is below the smallest float64
    assert log_softmax(z)[1] == pytest.approx(-800.0)
    assert logsumexp([1000.0, 1001.0, 1002.0]) == pytest.approx(1002.4076, abs=1e-4)


def test_rows_of_minus_infinity_do_not_give_nan():
    z = np.array([[0.0, -np.inf, 1.0], [-np.inf, -np.inf, -np.inf]])
    with np.errstate(divide="ignore"):  # ln(0) of the impossible row is −inf, as in SciPy
        np.testing.assert_allclose(logsumexp(z, axis=1), scipy.special.logsumexp(z, axis=1))
    np.testing.assert_allclose(softmax(z[:1]), scipy.special.softmax(z[:1], axis=1))


# --- 2. one-hot ------------------------------------------------------------------------------


def test_one_hot():
    np.testing.assert_array_equal(one_hot([2, 0], 3), [[0, 0, 1], [1, 0, 0]])
    table = one_hot(np.array([1, 3, 0, 3]))
    assert table.shape == (4, 4) and (table.sum(axis=1) == 1).all()
    np.testing.assert_array_equal(table.argmax(axis=1), [1, 3, 0, 3])
    with pytest.raises(ValueError):
        one_hot([0, 3], 3)
    with pytest.raises(ValueError):
        one_hot([0.0, 1.0])


# --- 3. cross-entropy and its gradient -------------------------------------------------------


def torch_cross_entropy(scores, labels):
    """PyTorch's cross-entropy from scores, in float64 on the processor, and its gradient."""
    t = torch.tensor(scores, dtype=torch.float64, requires_grad=True)
    loss = torch.nn.functional.cross_entropy(t, torch.tensor(labels, dtype=torch.long))
    loss.backward()
    return float(loss.detach()), t.grad.numpy()


@pytest.mark.parametrize("spread", [1.0, 100.0])
def test_cross_entropy_and_its_gradient_equal_pytorch(spread):
    z = random_scores(spread=spread)
    labels = np.random.default_rng(1).integers(0, z.shape[1], size=len(z))
    loss, grad = torch_cross_entropy(z, labels)
    assert no_warnings(cross_entropy, z, labels) == pytest.approx(loss, rel=1e-12)
    np.testing.assert_allclose(cross_entropy_gradient_scores(z, labels), grad, atol=1e-15)


def test_cross_entropy_of_the_page_rows():
    assert cross_entropy([[2.0, 1.0, 0.1]], [0]) == pytest.approx(0.41703, abs=1e-5)
    assert cross_entropy([[2.0, 1.0, 0.1]], [2]) == pytest.approx(2.31703, abs=1e-5)
    # A sure and wrong row: its probability rounds to 0, the loss from the scores stays 800.
    assert no_warnings(cross_entropy, np.array([[0.0, -800.0]]), [1]) == pytest.approx(800.0)
    g = cross_entropy_gradient_scores([[2.0, 1.0, 0.1]], [0])
    assert g[0] == pytest.approx([-0.340999, 0.242433, 0.098566], abs=1e-6)


def test_gradient_of_the_weights_agrees_with_nudging_and_pytorch():
    x, labels = made_up(rows=200)
    xb = add_bias_column((x - x.mean(axis=0)) / x.std(axis=0))
    w = np.random.default_rng(3).normal(size=(4, 3))
    check = gradient_check(
        lambda v: cross_entropy_of_weights(xb, labels, v.reshape(4, 3)),
        lambda v: cross_entropy_gradient(xb, labels, v.reshape(4, 3)).ravel(),
        w.ravel(),
    )
    assert check.ok, check.relative_error
    t = torch.tensor(w, dtype=torch.float64, requires_grad=True)
    loss = torch.nn.functional.cross_entropy(
        torch.tensor(xb) @ t, torch.tensor(labels, dtype=torch.long)
    )
    loss.backward()
    np.testing.assert_allclose(cross_entropy_gradient(xb, labels, w), t.grad.numpy(), atol=1e-14)


def test_the_check_rejects_a_wrong_gradient():
    x, labels = made_up(rows=200)
    xb = add_bias_column((x - x.mean(axis=0)) / x.std(axis=0))
    w = np.random.default_rng(4).normal(size=(4, 3))

    def wrong(v):  # forgets to subtract the one-hot rows: Xᵀ P ÷ n
        return (xb.T @ softmax(xb @ v.reshape(4, 3), axis=1) / len(xb)).ravel()

    check = gradient_check(
        lambda v: cross_entropy_of_weights(xb, labels, v.reshape(4, 3)), wrong, w.ravel()
    )
    assert not check.ok


# --- 4. two classes: the sigmoid and the log loss --------------------------------------------


def test_two_classes_are_the_sigmoid_and_the_log_loss():
    z = random_scores(rows=30, classes=2)
    np.testing.assert_allclose(softmax(z)[:, 1], sigmoid(z[:, 1] - z[:, 0]), rtol=1e-12)
    labels = np.random.default_rng(2).integers(0, 2, size=30)
    assert cross_entropy(z, labels) == pytest.approx(
        log_loss(labels, sigmoid(z[:, 1] - z[:, 0])), rel=1e-10
    )
    assert softmax([0.5, 2.0])[1] == pytest.approx(sigmoid(1.5))


def test_two_class_model_equals_the_four_orders_of_logistic_regression():
    x = np.array([[0.5], [1.0], [1.5], [2.0]])
    model = SoftmaxRegression(learning_rate=4.0).fit(x, [0, 1, 0, 1])
    assert model.bias[1] - model.bias[0] == pytest.approx(-2.2705, abs=1e-4)
    assert model.weights[0, 1] - model.weights[0, 0] == pytest.approx(1.8164, abs=1e-4)
    assert model.predict_proba(x)[:, 1] == pytest.approx([0.2039, 0.3884, 0.6116, 0.7961], abs=1e-4)


# --- 5. the model against scikit-learn -------------------------------------------------------


def reference(x, labels):
    """scikit-learn's multinomial logistic regression, no penalty, solved very precisely.

    alpha=0 switches the penalty off (scikit-learn 1.10; C is deprecated there). With 3 or
    more classes its solver (lbfgs) minimizes the multinomial cross-entropy, as ours does.
    It is given standardized inputs; its weights are turned back into the original units.
    """
    mean, std = x.mean(axis=0), x.std(axis=0)
    model = ScikitLogisticRegression(alpha=0.0, tol=1e-10, max_iter=10_000)
    model.fit((x - mean) / std, labels)
    weights = model.coef_.T / std[:, None]  # (d, K), per unit of each input
    bias = model.intercept_ - mean @ weights
    return bias, weights, model


def test_model_agrees_with_scikit_learn():
    x, labels = made_up()
    ours = SoftmaxRegression(learning_rate=4.0, tolerance=1e-9).fit(x, labels)
    bias, weights, model = reference(x, labels)
    assert ours.converged
    np.testing.assert_allclose(ours.bias, bias, atol=1e-4)
    np.testing.assert_allclose(ours.weights, weights, atol=1e-4, rtol=1e-4)
    mean, std = x.mean(axis=0), x.std(axis=0)
    np.testing.assert_allclose(
        ours.predict_proba(x), model.predict_proba((x - mean) / std), atol=1e-5
    )
    np.testing.assert_array_equal(ours.predict(x), model.predict((x - mean) / std))


def test_scikit_learn_default_is_regularized():
    x, labels = made_up()
    plain = ScikitLogisticRegression(alpha=0.0, max_iter=10_000).fit(x / x.std(axis=0), labels)
    default = ScikitLogisticRegression(max_iter=10_000).fit(x / x.std(axis=0), labels)
    assert np.abs(plain.coef_ - default.coef_).max() > 1e-4


# --- 6. the rest -----------------------------------------------------------------------------


def test_weights_of_each_input_add_up_to_zero_and_names_work():
    x, labels = made_up(rows=600)
    names = np.array(["toys", "auto", "telephony"])[labels]
    model = SoftmaxRegression(learning_rate=4.0).fit(x, names)
    assert list(model.classes_) == ["auto", "telephony", "toys"]  # sorted, as in scikit-learn
    np.testing.assert_allclose(model.descent.point.sum(axis=1), 0.0, atol=1e-12)
    assert set(model.predict(x)) <= set(names)
    np.testing.assert_allclose(model.predict_proba(x[:5]).sum(axis=1), 1.0)
    assert model.decision_function(x[:5]).shape == (5, 3)


def test_clear_errors():
    with pytest.raises(RuntimeError):
        SoftmaxRegression().predict([[1.0]])
    with pytest.raises(ValueError):
        SoftmaxRegression().fit([[1.0], [2.0]], [1, 1])  # one class only
    with pytest.raises(ValueError):
        SoftmaxRegression().fit([[1.0], [np.nan]], [0, 1])
    with pytest.raises(ValueError):
        SoftmaxRegression(learning_rate=0.0)
    with pytest.raises(ValueError):
        cross_entropy([[1.0, 2.0]], [2])  # class 2 does not exist among 2 classes
    model = SoftmaxRegression().fit([[0.0], [1.0], [2.0], [3.0]], [0, 1, 0, 1])
    with pytest.raises(ValueError):
        model.predict([[1.0, 2.0]])
