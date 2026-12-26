"""Likelihood and priors: two ways to choose the best numbers, written by hand with NumPy
('Likelihood and priors').

Use it from Python:

    import numpy as np
    from scratch.linear.likelihood import coin_estimates, ridge_lambda_from_prior

    print(coin_estimates(heads=3, flips=3, a=5, b=5))
    # mle 1.0: three heads in three flips, so "it always lands heads";
    # map 0.636 = 7/11 and mean 0.615 = 8/13: with the belief Beta(5, 5) ("probably fair")
    print(ridge_lambda_from_prior(sigma=9.0, tau=1.0, n=77_453))
    # 0.00105: the ridge price λ that a bell-curve belief of spread 1 turns into

What this file does:
    1. bernoulli_likelihood() and bernoulli_log_likelihood() say how probable a list of yes/no
       outcomes is under given probabilities: a coin's, or a model's prediction per row. The
       log loss of 'Logistic regression by hand' is −bernoulli_log_likelihood() ÷ n.
    2. coin_mle() is the maximum likelihood estimate of a coin: heads ÷ flips.
       binomial_log_pmf() is the probability of "k heads in n flips" in any order.
    3. beta_log_pdf(), beta_posterior(), beta_mode(), beta_mean() and beta_variance() are the
       Beta belief about a coin: before the flips (the prior), after them (the posterior, in
       one line: Beta(a + heads, b + tails)), its peak (the MAP) and its average.
       coin_estimates() puts the three estimates of a coin side by side.
    4. gaussian_log_likelihood() and noise_sigma_mle() treat the errors of a straight line as
       bell-curve noise: the weights that make them most probable are the least-squares weights,
       and the best noise spread is the RMSE.
    5. gaussian_log_prior() and laplace_log_prior() are two beliefs about the weights before
       the data; ridge_lambda_from_prior(), prior_tau_from_ridge_lambda() and
       lasso_lambda_from_prior() turn them into the prices of 'Regularization: L1 and L2'.
    6. linear_negative_log_posterior(), its gradient and linear_map() find the MAP weights of a
       straight line by walking downhill on −ln(posterior) with gradient_descent() of
       'Gradient descent by hand': they equal the Ridge of 'Regularization: L1 and L2'.
    7. logistic_negative_log_posterior(), its gradient and logistic_map() do the same for the
       yes/no model: log loss + a bell-curve belief = logistic regression with an L2 price.

Words used below:
    probability        a number from 0 to 1: how likely something is
    likelihood         how probable the data we really saw are, for given numbers of the model
                       (a coin's chance p, or the weights of a line); the product over the rows
    log-likelihood     the natural logarithm (ln) of the likelihood: a sum instead of a product,
                       so it does not round to 0 with many rows
    MLE                the maximum likelihood estimate: the numbers with the largest likelihood
    prior              what we believe about the numbers before seeing the data, as a
                       probability for every possible value
    posterior          the belief after seeing the data: prior × likelihood, scaled to add up to 1
    MAP                the maximum a posteriori estimate: the value with the largest posterior,
                       the peak of the belief after the data
    posterior mean     the average of the belief after the data
    Bernoulli          one yes/no outcome with chance p of yes: P(1) = p, P(0) = 1 − p
    Beta(a, b)         a belief about a chance p between 0 and 1; a and b act like heads and
                       tails seen before (Beta(1, 1) is flat: every p equally believable)
    Gaussian           the bell curve: most values near the middle, few far away; σ (sigma) is
                       its spread (standard deviation); for the weights we call the spread τ (tau)
    Laplace            a curve with a sharp peak at 0 and heavier tails than the bell; its
                       scale b is the average distance from 0
    X, w               X is the table of inputs with a column of ones in front (n rows,
                       d + 1 columns); w is the bias and the d weights; the predictions are X w
    λ (lambda)         the price of 'Regularization: L1 and L2': loss = MSE + λ × Σ w² (ridge)
                       or MSE + λ × Σ |w| (lasso); the bias pays nothing

The rule of scratch: NumPy only (and Python's own math module for ln Γ), no machine learning
library. tests/test_scratch_linear_likelihood.py compares everything with SciPy's binom, beta,
norm, laplace and bernoulli, and with Ridge, Lasso and LogisticRegression (ours and
scikit-learn's).
"""

import math
from typing import NamedTuple

import numpy as np

from scratch.linear.linear_regression import _check
from scratch.linear.logistic_regression import EPSILON, _check_labels, sigmoid
from scratch.numbers.gradient_descent import gradient_descent

LN_2PI = math.log(2.0 * math.pi)  # ln(2π) = 1.8379, the constant of the bell curve


def _positive(name: str, value: float) -> float:
    """A spread or a Beta number must be above 0; return it as a float."""
    value = float(value)
    if not value > 0:  # also catches NaN, for which every comparison is False
        raise ValueError(f"{name} must be above 0, got {value}")
    return value


def _times_log(count, p):
    """count × ln(p), with 0 × ln(0) taken as 0 (a power p⁰ is 1, whatever p is)."""
    count = np.asarray(count, dtype=np.float64)
    p = np.asarray(p, dtype=np.float64)
    with np.errstate(divide="ignore", invalid="ignore"):  # ln(0) = −inf is handled below
        product = count * np.log(p)
    return np.where(count == 0, 0.0, product)


# 1. The likelihood of yes/no outcomes ------------------------------------------------------


def bernoulli_likelihood(outcomes, p) -> float:
    """How probable the outcomes are: the product of p for each 1 and (1 − p) for each 0.

    In:  outcomes  a list of 0 and 1 (tails / heads, on time / late)
         p         the chance of a 1: one number for a coin, or one number per row for a
                   model that predicts each row
    Out: one number between 0 and 1: L = Π p^y × (1 − p)^(1 − y).
    Example: three heads with p = 0.5: 0.5 × 0.5 × 0.5 = 0.125; with p = 0.8: 0.512; with
    p = 1: 1, the largest possible. For 1,000 rows the product rounds to 0 in float64 (it is
    below 1e-308): use bernoulli_log_likelihood() for real data.
    """
    return float(np.exp(bernoulli_log_likelihood(outcomes, p, eps=0.0)))


def bernoulli_log_likelihood(outcomes, p, eps: float = EPSILON) -> float:
    """ln of the likelihood: Σ [y × ln(p) + (1 − y) × ln(1 − p)], a sum instead of a product.

    In:  outcomes and p as in bernoulli_likelihood(); eps, the clip of the log loss of
         'Logistic regression by hand' (p is moved into [eps, 1 − eps]; eps = 0 means no clip)
    Out: one number ≤ 0 (the ln of a number between 0 and 1). −inf if something that happened
         was given the chance 0 (possible only with eps = 0).
    Link: the log loss of 'Logistic regression by hand' is exactly −(this) ÷ n, so the
    weights with the smallest log loss are the weights with the largest likelihood.
    Example: three heads with p = 0.8: 3 × ln(0.8) = 3 × (−0.2231) = −0.6694, and
    e^(−0.6694) = 0.512.
    """
    y = np.asarray(outcomes, dtype=np.float64)
    p = np.broadcast_to(np.asarray(p, dtype=np.float64), y.shape)  # a coin: one p for all
    if eps > 0:
        p = np.clip(p, eps, 1.0 - eps)  # never exactly 0 or 1, as in log_loss()
    return float(np.sum(_times_log(y, p) + _times_log(1.0 - y, 1.0 - p)))


# 2. The maximum likelihood estimate of a coin ----------------------------------------------


def coin_mle(heads: int, flips: int) -> float:
    """The chance of heads that makes `heads` out of `flips` most probable: heads ÷ flips.

    Why: the log-likelihood k ln(p) + (n − k) ln(1 − p) has the slope k ÷ p − (n − k) ÷ (1 − p),
    which is 0 at p = k ÷ n. Example: 3 heads in 3 flips gives 1.0 ("it always lands heads"),
    7 in 10 gives 0.7.
    """
    if flips <= 0 or not 0 <= heads <= flips:
        raise ValueError(f"need 0 ≤ heads ≤ flips and flips > 0, got {heads} of {flips}")
    return heads / flips


def log_binomial_coefficient(flips: int, heads: int) -> float:
    """ln of "n choose k", the number of orders in which k heads can fall in n flips.

    ln C(n, k) = ln Γ(n + 1) − ln Γ(k + 1) − ln Γ(n − k + 1), where Γ(m + 1) = m! (m factorial,
    1 × 2 × ... × m); math.lgamma gives ln Γ without computing huge factorials.
    Example: C(3, 2) = 3 (HHT, HTH, THH), ln 3 = 1.0986.
    """
    return math.lgamma(flips + 1) - math.lgamma(heads + 1) - math.lgamma(flips - heads + 1)


def binomial_log_pmf(heads: int, flips: int, p: float) -> float:
    """ln P(k heads in n flips, in any order) = ln C(n, k) + k ln(p) + (n − k) ln(1 − p).

    It differs from the log-likelihood of one exact sequence only by ln C(n, k), which does not
    depend on p: both have their peak at the same p, the MLE.
    Example: 3 heads in 3 flips, p = 0.5: ln(1) + 3 ln(0.5) = −2.0794, so P = 0.125.
    """
    return log_binomial_coefficient(flips, heads) + float(
        _times_log(heads, p) + _times_log(flips - heads, 1.0 - p)
    )


# 3. The Beta belief about a coin -----------------------------------------------------------


def beta_log_pdf(p, a: float, b: float):
    """ln of the Beta(a, b) density at p: how believable each chance p is.

    density(p) = p^(a − 1) × (1 − p)^(b − 1) ÷ B(a, b), with
    B(a, b) = Γ(a) Γ(b) ÷ Γ(a + b), the number that makes the area under the curve 1.
    In:  p, one number or an array between 0 and 1; a, b > 0.
    Out: the same shape. Example: Beta(2, 2) at 0.5: B(2, 2) = 1 × 1 ÷ 6 = 1/6, so the density
    is 0.5 × 0.5 × 6 = 1.5 and its ln 0.4055; at 0.9: 0.9 × 0.1 × 6 = 0.54.
    """
    a, b = _positive("a", a), _positive("b", b)
    p = np.asarray(p, dtype=np.float64)
    log_b = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)  # ln B(a, b)
    out = _times_log(a - 1.0, p) + _times_log(b - 1.0, 1.0 - p) - log_b
    out = np.where((p < 0) | (p > 1), -np.inf, out)  # no chance outside 0..1
    return float(out) if out.ndim == 0 else out


def beta_posterior(a: float, b: float, heads: int, tails: int) -> tuple[float, float]:
    """The belief after the flips: Beta(a, b) and `heads`, `tails` give Beta(a + heads, b + tails).

    Why: posterior ∝ prior × likelihood = p^(a − 1) (1 − p)^(b − 1) × p^heads (1 − p)^tails
    = p^(a + heads − 1) (1 − p)^(b + tails − 1), which is again a Beta curve. The prior acts like
    a − 1 heads and b − 1 tails seen before (for the peak), or a and b (for the average).
    Example: Beta(5, 5) and three heads give Beta(8, 5).
    """
    a, b = _positive("a", a), _positive("b", b)
    if heads < 0 or tails < 0:
        raise ValueError(f"heads and tails must be 0 or more, got {heads} and {tails}")
    return a + heads, b + tails


def beta_mode(a: float, b: float) -> float:
    """The peak of Beta(a, b), the most believable p: (a − 1) ÷ (a + b − 2) when a, b > 1.

    The peak of a posterior is the MAP estimate. Example: Beta(8, 5): 7 ÷ 11 = 0.636.
    When a ≤ 1 < b the curve is highest at p = 0, when b ≤ 1 < a at p = 1. When both are ≤ 1
    there is no single peak (Beta(1, 1) is flat; below 1 it rises at both ends): ValueError.
    """
    a, b = _positive("a", a), _positive("b", b)
    if a > 1 and b > 1:
        return (a - 1.0) / (a + b - 2.0)
    if a <= 1 < b:
        return 0.0
    if b <= 1 < a:
        return 1.0
    raise ValueError(f"Beta({a}, {b}) has no single peak")


def beta_mean(a: float, b: float) -> float:
    """The average of Beta(a, b): a ÷ (a + b). Example: Beta(8, 5): 8 ÷ 13 = 0.615."""
    a, b = _positive("a", a), _positive("b", b)
    return a / (a + b)


def beta_variance(a: float, b: float) -> float:
    """The variance of Beta(a, b): a b ÷ ((a + b)² (a + b + 1)).

    The variance is the average squared distance from the average ('Randomness you can
    repeat'); its root, the standard deviation, says how unsure the belief still is.
    Example: Beta(8, 5): 40 ÷ (169 × 14) = 0.0169, standard deviation 0.130.
    """
    a, b = _positive("a", a), _positive("b", b)
    return a * b / ((a + b) ** 2 * (a + b + 1.0))


class CoinEstimates(NamedTuple):
    """Three answers to "what is this coin's chance of heads?", and how unsure the last two are."""

    heads: int
    flips: int
    mle: float  # heads ÷ flips: what the data alone say
    map: float  # the peak of the posterior Beta(a + heads, b + tails)
    mean: float  # the average of the posterior
    sd: float  # the standard deviation of the posterior: how unsure the belief still is


def coin_estimates(heads: int, flips: int, a: float = 1.0, b: float = 1.0) -> CoinEstimates:
    """MLE, MAP and posterior mean of a coin after `heads` out of `flips`, with prior Beta(a, b).

    Example: 3 of 3 with Beta(5, 5): mle 1.0, map 7/11 = 0.636, mean 8/13 = 0.615, sd 0.130.
    With the flat prior Beta(1, 1), the MAP equals the MLE: a flat belief adds nothing.
    """
    mle = coin_mle(heads, flips)
    post_a, post_b = beta_posterior(a, b, heads, flips - heads)
    return CoinEstimates(
        heads=heads,
        flips=flips,
        mle=mle,
        map=beta_mode(post_a, post_b),
        mean=beta_mean(post_a, post_b),
        sd=math.sqrt(beta_variance(post_a, post_b)),
    )


# 4. Bell-curve noise: the likelihood of a straight line ------------------------------------


def gaussian_log_likelihood(errors, sigma: float) -> float:
    """ln of how probable the errors are if each is bell-curve noise with average 0, spread σ.

    ln L = −(n ÷ 2) × ln(2π σ²) − Σ e² ÷ (2 σ²)
    In:  errors, the n differences truth − prediction; sigma, the spread of the noise (> 0).
    Out: one number. Only the second part depends on the weights of the line, and it is
    −(n ÷ (2 σ²)) × MSE: the weights with the smallest MSE have the largest likelihood. So least
    squares is the MLE when the noise is a bell curve.
    Example: errors (1, −1, 2) with σ = 1: −1.5 × 1.8379 − 6 ÷ 2 = −5.7568.
    """
    e = np.asarray(errors, dtype=np.float64)
    sigma = _positive("sigma", sigma)
    n = e.size
    return float(-0.5 * n * (LN_2PI + 2.0 * math.log(sigma)) - np.sum(e**2) / (2.0 * sigma**2))


def noise_sigma_mle(errors) -> float:
    """The noise spread with the largest likelihood: √(Σ e² ÷ n), the RMSE of the errors.

    Why: the slope of ln L along σ is −n ÷ σ + Σ e² ÷ σ³, which is 0 at σ² = Σ e² ÷ n. It
    divides by n, not n − 1, like the population variance of 'Randomness you can repeat'.
    Example: errors (1, −1, 2): √(6 ÷ 3) = 1.414.
    """
    e = np.asarray(errors, dtype=np.float64)
    return float(np.sqrt(np.mean(e**2)))


# 5. Beliefs about the weights, and the prices they turn into -------------------------------


def gaussian_log_prior(weights, tau: float) -> float:
    """ln of the bell-curve belief "each weight is near 0, with spread τ": Σ ln N(w; 0, τ²).

    = −(d ÷ 2) × ln(2π τ²) − Σ w² ÷ (2 τ²), for d weights.
    Example: weights (1, −2) with τ = 1: −1.8379 − 5 ÷ 2 = −4.3379.
    """
    w = np.asarray(weights, dtype=np.float64)
    tau = _positive("tau", tau)
    return float(-0.5 * w.size * (LN_2PI + 2.0 * math.log(tau)) - np.sum(w**2) / (2.0 * tau**2))


def laplace_log_prior(weights, scale: float) -> float:
    """ln of the Laplace belief "each weight is near 0, with a sharp peak": Σ ln(e^(−|w| ÷ b) ÷ 2b).

    = −d × ln(2 b) − Σ |w| ÷ b, for d weights and scale b (the average size of a weight).
    Example: weights (1, −2) with b = 1: −2 × 0.6931 − 3 = −4.3863.
    """
    w = np.asarray(weights, dtype=np.float64)
    scale = _positive("scale", scale)
    return float(-w.size * math.log(2.0 * scale) - np.sum(np.abs(w)) / scale)


def ridge_lambda_from_prior(sigma: float, tau: float, n: int) -> float:
    """The ridge price λ that the bell-curve belief τ turns into: λ = σ² ÷ (n τ²).

    Why: −ln(posterior) = Σ e² ÷ (2σ²) + Σ w² ÷ (2τ²) + numbers that do not depend on w.
    Multiplied by 2σ² ÷ n (which does not move the bottom) it becomes
    MSE + (σ² ÷ (n τ²)) × Σ w², the ridge loss of 'Regularization: L1 and L2'.
    In scikit-learn's units (Ridge's alpha = n λ) that is alpha = σ² ÷ τ².
    Example: σ = 9 days, τ = 1 day per spread, n = 77,453: 81 ÷ 77,453 = 0.00105.
    """
    return _positive("sigma", sigma) ** 2 / (n * _positive("tau", tau) ** 2)


def prior_tau_from_ridge_lambda(lam: float, sigma: float, n: int) -> float:
    """The other way: the belief spread τ that a ridge price λ stands for, τ = σ ÷ √(n λ).

    Example: λ = 0.1, σ = 9, n = 77,453: 9 ÷ √7,745.3 = 0.102.
    """
    return _positive("sigma", sigma) / math.sqrt(n * _positive("lam", lam))


def lasso_lambda_from_prior(sigma: float, scale: float, n: int) -> float:
    """The lasso price λ that the Laplace belief b turns into: λ = 2 σ² ÷ (n b).

    Why: −ln(posterior) = Σ e² ÷ (2σ²) + Σ |w| ÷ b + numbers that do not depend on w;
    multiplied by 2σ² ÷ n: MSE + (2σ² ÷ (n b)) × Σ |w|.
    Example: σ = 9, b = 1, n = 77,453: 162 ÷ 77,453 = 0.00209.
    """
    return 2.0 * _positive("sigma", sigma) ** 2 / (n * _positive("scale", scale))


# 6. MAP of a straight line: ridge, found as a belief ---------------------------------------


def linear_negative_log_posterior(
    x_with_bias, y, w, sigma: float, scale: float, prior: str = "gaussian"
) -> float:
    """−ln(posterior) of a straight line, up to a number that does not depend on w.

    = −ln(likelihood of the errors y − X w) − ln(prior of the weights)
    In:  x_with_bias  the inputs (n, d + 1), first column ones
         y            the n answers
         w            the bias and the d weights; the bias gets no belief (any value is
                      equally believable: a "flat" prior), so only w[1:] enter the prior
         sigma        σ, the spread of the noise
         scale        τ for prior="gaussian" (the spread of the bell), b for "laplace"
    Out: one number; the smaller, the more believable w is after the data. (The left-out
         number is ln P(data), the same for every w: it does not move the bottom.)
    Gaussian:  Σ e² ÷ (2σ²) + Σ w² ÷ (2τ²) + constants  →  ridge with λ = σ² ÷ (n τ²)
    Laplace:   Σ e² ÷ (2σ²) + Σ |w| ÷ b + constants     →  lasso with λ = 2σ² ÷ (n b)
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    errors = y - x @ w
    if prior == "gaussian":
        log_prior = gaussian_log_prior(w[1:], scale)
    elif prior == "laplace":
        log_prior = laplace_log_prior(w[1:], scale)
    else:
        raise ValueError(f"prior must be 'gaussian' or 'laplace', got {prior!r}")
    return -gaussian_log_likelihood(errors, sigma) - log_prior


def linear_negative_log_posterior_gradient(x_with_bias, y, w, sigma: float, tau: float):
    """The gradient of the Gaussian −ln(posterior): Xᵀ (X w − y) ÷ σ² + w ÷ τ² (0 for the bias).

    It is the gradient of the ridge loss, (2 ÷ n) Xᵀ (X w − y) + 2 λ w, times n ÷ (2σ²).
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    pull = w / tau**2
    pull[0] = 0.0  # the bias has a flat prior: no pull towards 0
    return x.T @ (x @ w - np.asarray(y, dtype=np.float64)) / sigma**2 + pull


def linear_map(
    x_with_bias, y, sigma: float, tau: float, max_steps: int = 100_000, tolerance: float = 1e-6
) -> tuple[np.ndarray, int]:
    """The MAP weights of a straight line under a bell-curve belief, found by gradient descent.

    In:  the inputs (first column ones), the answers, σ, τ; the most steps; stop when the
         gradient's length is at most `tolerance`.
    Out: (w, steps): the bias and the weights, and how many steps the walk took.
    The walk is gradient_descent() of 'Gradient descent by hand'. Its step size is 1 ÷ the
    steepness of the bowl in its steepest direction, which here is the largest eigenvalue of
    Xᵀ X ÷ σ² + I₀ ÷ τ² (the bowl's curvature, the same in every point because the bowl is
    a parabola): a step that long never overshoots. It is not the ridge formula: the answer
    is found from −ln(posterior) alone, and the tests check that it equals Ridge.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    _check(x, y)
    sigma, tau = _positive("sigma", sigma), _positive("tau", tau)
    belief = np.eye(x.shape[1]) / tau**2
    belief[0, 0] = 0.0  # no belief about the bias
    curvature = x.T @ x / sigma**2 + belief
    steepest = float(np.linalg.eigvalsh(curvature)[-1])  # eigvalsh sorts from small to large

    def loss(w: np.ndarray) -> float:
        return linear_negative_log_posterior(x, y, w, sigma, tau)

    def gradient(w: np.ndarray) -> np.ndarray:
        return linear_negative_log_posterior_gradient(x, y, w, sigma, tau)

    walk = gradient_descent(
        loss,
        gradient,
        start=np.zeros(x.shape[1]),
        learning_rate=1.0 / steepest,
        max_steps=max_steps,
        gradient_tolerance=tolerance,
    )
    if not walk.converged:
        raise RuntimeError(f"the walk stopped without reaching the bottom: {walk.stopped_because}")
    return walk.point, walk.steps


# 7. MAP of the yes/no model: log loss + a bell-curve belief --------------------------------


def logistic_negative_log_posterior(x_with_bias, y, w, tau: float) -> float:
    """−ln(posterior) of logistic regression with a bell-curve belief τ on the weights.

    = −bernoulli_log_likelihood(y, sigmoid(X w)) − gaussian_log_prior(w[1:], τ)
    = n × log loss + Σ w² ÷ (2τ²) + a constant.
    Divided by n: log loss + (1 ÷ (2 n τ²)) × Σ w², the L2 price l2 = 1 ÷ (2 n τ²) of
    'Regularization: L1 and L2', and scikit-learn's LogisticRegression(alpha = 1 ÷ τ²).
    """
    w = np.asarray(w, dtype=np.float64)
    p = sigmoid(np.asarray(x_with_bias, dtype=np.float64) @ w)
    return -bernoulli_log_likelihood(y, p) - gaussian_log_prior(w[1:], tau)


def logistic_negative_log_posterior_gradient(x_with_bias, y, w, tau: float) -> np.ndarray:
    """Its gradient: Xᵀ (p − y) + w ÷ τ² (0 for the bias); n times the log loss gradient."""
    x = np.asarray(x_with_bias, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    pull = w / tau**2
    pull[0] = 0.0
    return x.T @ (sigmoid(x @ w) - np.asarray(y, dtype=np.float64)) + pull


def logistic_map(
    x_with_bias, y, tau: float, max_steps: int = 100_000, tolerance: float = 1e-8
) -> tuple[np.ndarray, int]:
    """The MAP weights of logistic regression under a bell-curve belief τ, by gradient descent.

    Out: (w, steps). Step size 1 ÷ (0.25 × the largest eigenvalue of Xᵀ X + 1 ÷ τ²): the
    sigmoid's slope p (1 − p) is at most 0.25, so the bowl is never steeper than that.
    Unlike the plain model of 'Logistic regression by hand', it has a bottom even on data a
    line separates perfectly: the belief stops the weights from growing for ever.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    _check_labels(x, y)
    tau = _positive("tau", tau)
    steepest = 0.25 * float(np.linalg.eigvalsh(x.T @ x)[-1]) + 1.0 / tau**2

    def loss(w: np.ndarray) -> float:
        return logistic_negative_log_posterior(x, y, w, tau)

    def gradient(w: np.ndarray) -> np.ndarray:
        return logistic_negative_log_posterior_gradient(x, y, w, tau)

    walk = gradient_descent(
        loss,
        gradient,
        start=np.zeros(x.shape[1]),
        learning_rate=1.0 / steepest,
        max_steps=max_steps,
        gradient_tolerance=tolerance,
    )
    if not walk.converged:
        raise RuntimeError(f"the walk stopped without reaching the bottom: {walk.stopped_because}")
    return walk.point, walk.steps
