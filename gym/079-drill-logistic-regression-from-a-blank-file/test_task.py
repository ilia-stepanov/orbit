"""Tests for your blank file of 'Drill: logistic regression from a blank file'.

Run: uv run pytest gym/079-drill-logistic-regression-from-a-blank-file
     (add -k sigmoid, -k loss, -k gradient, -k fit, -k predict, -k separable or -k one_class
     to run one group)

They need no database and no graphics card: every table is made here, from a fixed seed.

What the tests check (the tests an interviewer hopes to hear you name):
    1. sigmoid() gives the values worked out by hand, keeps the shape, and equals SciPy's
       expit (a well-known sigmoid) for scores from −1,000 to 1,000 without any warning.
    2. log_loss() equals scikit-learn's log_loss, and stays finite when a probability is
       exactly 0 or 1.
    3. loss_and_gradient() gives the four orders' numbers worked out by hand; its gradient
       agrees with the slopes measured by nudging (a gradient check), with and without the
       L2 price; the price is on the weights only; and the loss stays finite when the model
       is sure of huge scores.
    4. fit() reaches scikit-learn's weights with the penalty switched off (alpha=0), and with
       an L2 price; it accepts labels as a column or a list; it reports steps and convergence.
    5. predict_proba() and predict() give one number per row, in the right range.
    6. Data that a straight line separates perfectly, and data with only one class, do not
       crash the training and leave finite numbers.

Words used below:
    pytest    the tool that finds the functions whose names start with test_ and runs them; a
              test fails when one of its assert lines is false
    assert    "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    approx    pytest.approx(x, abs=...): equal to x up to the given difference
    seed      the start value of a random number generator: the same seed, the same numbers
    nudging   measuring a slope as (f(v + h) − f(v − h)) ÷ 2h for a tiny h, the central
              difference of 'Slopes: the derivative'
    relative error  |a − b| ÷ the larger of |a| and |b|: how far apart two gradients are,
              compared with their size; a right formula lands far below 1e-6
    alpha     scikit-learn's price on large weights; its LogisticRegression uses alpha=1.0 by
              default, so the comparison sets it on purpose: 0 for no price, 2 × n × l2 for
              our L2 price (scikit-learn 1.10 adds 0.5 × alpha ÷ n × the sum of the squared
              weights to the average log loss)
"""

import warnings
from contextlib import contextmanager

import numpy as np
import pytest
from scipy.special import expit
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression
from sklearn.metrics import log_loss as scikit_log_loss
from task import LogisticRegression, log_loss, loss_and_gradient, sigmoid

RNG_SEED = 79

# The four made-up orders of 'Logistic regression by hand': distance in thousands of km, late?
X4 = np.array([[0.5], [1.0], [1.5], [2.0]])
Y4 = np.array([0.0, 1.0, 0.0, 1.0])


def made_up_data(n=200, seed=RNG_SEED):
    """n rows of three inputs on similar scales, with labels drawn from a known model."""
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, 3))  # three inputs, each around 0 with a spread of about 1
    true_score = x @ np.array([1.5, -2.0, 0.5]) - 0.5
    y = (rng.random(n) < expit(true_score)).astype(np.float64)  # 1 with probability σ(score)
    return x, y


def reference_weights(x, y, alpha):
    """scikit-learn's answer: weights and bias, with its solver run very close to the bottom."""
    model = ScikitLogisticRegression(alpha=alpha, tol=1e-10, max_iter=10_000).fit(x, y)
    return model.coef_[0], float(model.intercept_[0])


def nudged_gradient(func, v, h=1e-5):
    """The gradient of func at v, measured by nudging each number of v up and down by h."""
    v = np.asarray(v, dtype=np.float64)
    g = np.zeros_like(v)
    for i in range(len(v)):
        up, down = v.copy(), v.copy()
        up[i] += h
        down[i] -= h
        g[i] = (func(up) - func(down)) / (2 * h)
    return g


def relative_error(a, b):
    """|a − b| ÷ the larger of |a| and |b| (lengths of the arrays)."""
    a, b = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    return float(np.linalg.norm(a - b) / max(np.linalg.norm(a), np.linalg.norm(b), 1e-300))


@contextmanager
def no_warnings(advice):
    """A block in which any warning from NumPy (an overflow, ln of 0, ...) fails the test."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # turn every warning into an error ...
        try:
            yield
        except (RuntimeWarning, FloatingPointError) as warning:
            pytest.fail(f"NumPy warned: {warning}. {advice}")  # ... and report it with advice


# --- 1. sigmoid ------------------------------------------------------------------------------


def test_sigmoid_values_worked_out_by_hand():
    assert float(sigmoid(0.0)) == pytest.approx(0.5)
    assert float(sigmoid(2.0)) == pytest.approx(0.8808, abs=1e-4)
    assert float(sigmoid(-2.0)) == pytest.approx(0.1192, abs=1e-4)
    table = np.array([[0.0, 2.0, -2.0], [1.0, -1.0, 3.0]])
    got = np.asarray(sigmoid(table))
    assert got.shape == (2, 3), f"sigmoid keeps the shape: (2, 3), got {got.shape}"


def test_sigmoid_is_safe_for_large_scores():
    z = np.linspace(-1000.0, 1000.0, 2001)
    with no_warnings(
        "e^(−z) overflows for z below about −709, and e^z above 709: compute e^(−|z|), "
        "which is never above 1, and pick the form by the sign of z"
    ):
        got = np.asarray(sigmoid(z))
    assert not np.isnan(got).any(), "sigmoid gave NaN for some large score"
    assert np.allclose(got, expit(z), rtol=1e-12, atol=1e-300), "sigmoid differs from SciPy's expit"


# --- 2. log loss -----------------------------------------------------------------------------


def test_log_loss_matches_scikit_learn():
    rng = np.random.default_rng(RNG_SEED)
    y = rng.integers(0, 2, size=50).astype(np.float64)
    p = rng.uniform(0.01, 0.99, size=50)
    assert log_loss(y, p) == pytest.approx(scikit_log_loss(y, p), abs=1e-12)
    assert log_loss(np.array([1.0, 0.0]), np.array([0.8, 0.8])) == pytest.approx(0.9163, abs=1e-4)


def test_log_loss_is_finite_when_a_probability_is_0_or_1():
    with no_warnings("ln(0) is −infinity: clip p into [ε, 1 − ε] first"):
        sure_and_right = log_loss(np.array([1.0, 0.0]), np.array([1.0, 0.0]))
        sure_and_wrong = log_loss(np.array([1.0, 0.0]), np.array([0.0, 1.0]))
    assert np.isfinite(sure_and_right) and np.isfinite(sure_and_wrong), (
        f"got {sure_and_right} and {sure_and_wrong}: a probability of exactly 0 or 1 must not "
        "give infinity or NaN; clip p into [ε, 1 − ε] before the logarithm"
    )
    assert sure_and_right == pytest.approx(0.0, abs=1e-9), "sure and right should cost about 0"
    assert sure_and_wrong > 30, "sure and wrong should cost a lot: about −ln(ε), 34 to 37"


# --- 3. loss and gradient ----------------------------------------------------------------------


def test_loss_and_slopes_on_the_four_orders_by_hand():
    loss, grad_w, grad_b = loss_and_gradient(X4, Y4, np.array([0.0]), 0.0)
    assert loss == pytest.approx(np.log(2), abs=1e-9), "at w = 0, b = 0 every p is 0.5: ln 2"
    assert np.asarray(grad_w).shape == (1,), f"one slope per weight: (1,), got {np.shape(grad_w)}"
    assert float(np.asarray(grad_w)[0]) == pytest.approx(-0.125, abs=1e-9), (
        "grad_w should be Xᵀ (p − y) ÷ n = (0.25 − 0.5 + 0.75 − 1) ÷ 4 = −0.125; a positive "
        "number means the sign is flipped, −0.5 means you did not divide by n"
    )
    assert float(grad_b) == pytest.approx(0.0, abs=1e-9)
    loss, grad_w, grad_b = loss_and_gradient(X4, Y4, np.array([1.0]), -1.0)
    assert loss == pytest.approx(0.6136, abs=1e-4)
    assert float(np.asarray(grad_w)[0]) == pytest.approx(0.0211, abs=1e-4)
    assert float(grad_b) == pytest.approx(0.0578, abs=1e-4), (
        "grad_b should be the average of p − y: (0.3775 − 0.5 + 0.6225 − 0.2689) ÷ 4 = 0.0578"
    )


@pytest.mark.parametrize("l2", [0.0, 0.1])
def test_gradient_matches_nudging(l2):
    # Sizes that all differ (7 rows, 3 inputs) and a bias that is not 0, so that a wrong axis,
    # a forgotten bias or a missing 1 ÷ n cannot hide.
    rng = np.random.default_rng(RNG_SEED)
    x = rng.normal(size=(7, 3))
    y = np.array([1.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1.0])
    v = np.array([0.4, -0.7, 0.2, 0.3])  # three weights, then the bias

    def loss_only(vec):
        return float(loss_and_gradient(x, y, vec[:3], vec[3], l2)[0])

    _, grad_w, grad_b = loss_and_gradient(x, y, v[:3], v[3], l2)
    formula = np.append(np.asarray(grad_w, dtype=np.float64), float(grad_b))
    error = relative_error(formula, nudged_gradient(loss_only, v))
    assert error <= 1e-6, (
        f"the gradient check failed (relative error {error:.2g}, l2 = {l2}). Common causes: the "
        "sign (it is p − y, not y − p), a missing ÷ n, the bias slope (the average of p − y), "
        "or, with l2 > 0, the price's slope 2 × l2 × w missing from grad_w"
    )


def test_loss_puts_the_l2_price_on_the_weights_only():
    rng = np.random.default_rng(RNG_SEED)
    x = rng.normal(size=(9, 2))
    y = (rng.random(9) < 0.5).astype(np.float64)
    w, b, l2 = np.array([0.8, -1.5]), 2.0, 0.25
    loss0, grad_w0, grad_b0 = loss_and_gradient(x, y, w, b, 0.0)
    loss1, grad_w1, grad_b1 = loss_and_gradient(x, y, w, b, l2)
    assert loss1 - loss0 == pytest.approx(l2 * np.sum(w**2), abs=1e-12), (
        "the price should add l2 × (w₁² + w₂²) to the loss, and nothing for the bias"
    )
    assert np.allclose(np.asarray(grad_w1) - np.asarray(grad_w0), 2 * l2 * w), (
        "the price's slope along each weight is 2 × l2 × w"
    )
    assert float(grad_b1) == pytest.approx(float(grad_b0), abs=1e-12), "the bias is not priced"


def test_loss_is_finite_when_the_model_is_very_sure():
    # Scores of several thousands: some rows sure and right, some sure and wrong.
    x = np.array([[-3.0], [-1.0], [1.0], [3.0]])
    y = np.array([0.0, 1.0, 0.0, 1.0])
    with no_warnings("use the safe sigmoid, and clip p before ln"):
        loss, grad_w, grad_b = loss_and_gradient(x, y, np.array([1000.0]), 0.0)
    assert np.isfinite(loss), f"the loss should stay a finite number, got {loss}"
    assert np.isfinite(np.asarray(grad_w)).all() and np.isfinite(grad_b)


# --- 4. fit --------------------------------------------------------------------------------------


def test_fit_reaches_scikit_learns_weights():
    x, y = made_up_data()
    model = LogisticRegression(learning_rate=1.0, max_steps=20_000, tolerance=1e-8)
    assert model.fit(x, y) is model, "fit() should return self, so that calls can be chained"
    weights, bias = reference_weights(x, y, alpha=0.0)
    assert np.asarray(model.weights).shape == (3,), "one weight per input: shape (3,)"
    assert np.allclose(model.weights, weights, atol=1e-5) and model.bias == pytest.approx(
        bias, abs=1e-5
    ), (
        f"yours: {np.round(model.weights, 5)}, {model.bias:.5f}; scikit-learn (alpha=0): "
        f"{np.round(weights, 5)}, {bias:.5f}. Is every step w − η × grad_w (and the same for "
        "b), and does the loop stop only when the whole gradient is small?"
    )
    assert model.converged is True, "the walk should report that it converged"
    assert 0 < model.steps < 20_000, f"steps should count the updates, got {model.steps}"


def test_fit_with_an_l2_price_reaches_scikit_learns_weights():
    x, y = made_up_data()
    l2 = 0.05
    model = LogisticRegression(learning_rate=1.0, max_steps=20_000, tolerance=1e-8, l2=l2)
    model.fit(x, y)
    # Ours: average log loss + l2 × Σ w². scikit-learn: + 0.5 × alpha ÷ n × Σ w². Equal when
    # alpha = 2 × n × l2 = 20 here.
    weights, bias = reference_weights(x, y, alpha=2 * len(y) * l2)
    assert np.allclose(model.weights, weights, atol=1e-5), (
        f"yours: {np.round(model.weights, 5)}; scikit-learn: {np.round(weights, 5)}. Is the "
        "price l2 × Σ w² (slope 2 × l2 × w), and does fit() pass l2 to loss_and_gradient()?"
    )
    assert model.bias == pytest.approx(bias, abs=1e-5), "the bias is not priced"
    plain = LogisticRegression(learning_rate=1.0, max_steps=20_000, tolerance=1e-8).fit(x, y)
    assert np.linalg.norm(model.weights) < np.linalg.norm(plain.weights), "L2 shrinks the weights"


def test_fit_accepts_labels_as_a_column_or_a_list():
    x, y = made_up_data(n=60)
    settings = {"learning_rate": 0.5, "max_steps": 300, "tolerance": 1e-6}
    flat = LogisticRegression(**settings).fit(x, y)
    for labels, name in (
        (y.reshape(-1, 1), "a column of shape (60, 1)"),
        ([int(v) for v in y], "a list of 0 and 1"),
    ):
        other = LogisticRegression(**settings).fit(x, labels)
        assert np.allclose(other.weights, flat.weights, atol=1e-12), (
            f"labels given as {name} changed the weights. With y of shape (n, 1), p − y is an "
            "(n, n) table (broadcasting): turn y into shape (n,) first, with .ravel()"
        )


# --- 5. predict ----------------------------------------------------------------------------------


def test_predict_proba_and_predict_shapes():
    x, y = made_up_data(n=80)
    model = LogisticRegression(max_steps=500).fit(x, y)
    p = np.asarray(model.predict_proba(x))
    assert p.shape == (80,), f"one probability per row: shape (80,), got {p.shape}"
    assert ((p >= 0) & (p <= 1)).all(), "probabilities lie between 0 and 1"
    labels = np.asarray(model.predict(x))
    assert labels.shape == (80,), f"one answer per row: shape (80,), got {labels.shape}"
    assert set(np.unique(labels)) <= {0, 1}, "predict() answers 0 or 1"
    assert np.issubdtype(labels.dtype, np.integer), f"whole numbers, got {labels.dtype}"
    assert np.array_equal(labels, (p > 0.5).astype(int)), "1 exactly where p > 0.5"
    strict = np.asarray(model.predict(x, threshold=0.9))
    assert strict.sum() < labels.sum(), "a higher threshold calls fewer rows 1"
    assert np.asarray(model.predict_proba(x[:1])).shape == (1,), "one row in, one number out"


# --- 6. separable data and one class -------------------------------------------------------------


def test_separable_data_does_not_crash():
    # Every row with x₁ + x₂ > 0 is a 1, every other row a 0: a straight line separates them,
    # so no best weights exist and the weights grow for as long as the walk goes on.
    rng = np.random.default_rng(RNG_SEED)
    x = rng.normal(size=(40, 2))
    x = x[np.abs(x.sum(axis=1)) > 0.3]  # leave a gap around the line
    y = (x.sum(axis=1) > 0).astype(np.float64)
    model = LogisticRegression(learning_rate=1.0, max_steps=2_000).fit(x, y)
    assert np.isfinite(model.weights).all() and np.isfinite(model.bias), (
        "the weights should stay finite numbers"
    )
    assert np.array_equal(model.predict(x), y.astype(int)), "every training row on its side"
    assert model.converged is False and model.steps == 2_000, (
        "on separable data the gradient never reaches the tolerance: fit() should stop at "
        f"max_steps and say converged=False (got steps={model.steps}, "
        f"converged={model.converged})"
    )


def test_one_class_does_not_crash():
    x, _ = made_up_data(n=30)
    model = LogisticRegression(max_steps=1_000).fit(x, np.ones(30))
    assert np.isfinite(model.weights).all() and np.isfinite(model.bias)
    assert (np.asarray(model.predict(x)) == 1).all(), "with only 1s, the model predicts 1"
