"""Regularization: a price for large weights, L2 (ridge) and L1 (lasso)
('Regularization: L1 and L2').

Use it from Python:

    import numpy as np
    from scratch.linear.regularization import Lasso, Ridge, soft_threshold

    x = np.array([[1.0], [2.0], [3.0]])    # one input per row: distance in thousands of km
    y = np.array([8.0, 12.0, 13.0])         # the answer per row: delivery time in days
    line = Ridge(1 / 3, standardize=False).fit(x, y)
    print(line.bias, line.weights)          # 7.667 [1.667]: the plain line had 6 and [2.5]
    print(soft_threshold(0.30, 0.10))       # 0.2: moved 0.1 towards zero
    print(soft_threshold(0.06, 0.10))       # 0.0: closer to zero than 0.1, so exactly zero
    print(Lasso(4.0, standardize=False).fit(x, y).weights)   # [0.]: the price beat the pull

What this file does:
    1. ridge_normal_equation() finds the ridge line in one formula: the normal equation of
       'Linear regression in one formula' with n × λ added to the diagonal of Xᵀ X, except in
       the corner of the bias, which is never penalized.
    2. ridge_loss() and ridge_gradient() give the same line's loss and gradient, so that
       gradient descent ('Gradient descent by hand') can find it step by step.
    3. soft_threshold() is the one step that gives L1 its exact zeros: move a number towards
       zero by a fixed amount, and stop at zero.
    4. coordinate_descent() finds the lasso and the elastic net: it improves one weight at a
       time with soft_threshold(), sweep after sweep, until no weight moves.
    5. lasso_by_subgradient() tries the lasso with plain gradient descent, to show why that
       never lands exactly on zero.
    6. Ridge, Lasso and ElasticNet put it together with fit() / predict() / .bias / .weights,
       like the LinearRegression of 'Linear regression in one formula'; by default they
       standardize the inputs first, because the price of a weight depends on its unit.
    7. regularization_path() fits the same model for a whole list of prices and returns the
       weights of each: how they shrink as the price goes up. lambda_max() is the price
       above which the lasso sets every weight to zero.
    8. information_criteria() gives AIC and BIC, which score a model by its error and its
       number of weights, without a validation set.
    9. PenalizedLogisticRegression is the yes/no model of 'Logistic regression by hand' with
       an L1 and/or L2 price, trained by gradient steps followed by soft_threshold().

The price, in this file (the course's convention):
    loss = MSE + l1 × (|w₁| + |w₂| + ...) + l2 × (w₁² + w₂² + ...)
    MSE is the mean squared error (an average over the n rows), w₁, w₂, ... are the weights
    and never the bias. Ridge is l1 = 0, l2 = λ; lasso is l1 = λ, l2 = 0; the elastic net has
    both. Because the MSE is an average, a price λ means the same whatever the number of rows.

How this maps to scikit-learn 1.10 (read from help() of each class):
    Ridge       minimizes ‖y − Xw‖² + alpha ‖w‖² (a sum, not an average):   alpha = n × λ
    Lasso       minimizes ‖y − Xw‖² ÷ (2n) + alpha ‖w‖₁ (half the MSE):     alpha = λ ÷ 2
    ElasticNet  ‖y − Xw‖² ÷ (2n) + alpha × r ‖w‖₁ + 0.5 × alpha × (1 − r) ‖w‖²:
                alpha = l1 ÷ 2 + l2, l1_ratio r = (l1 ÷ 2) ÷ alpha
    LogisticRegression  mean log loss + alpha × r ÷ n ‖w‖₁ + 0.5 × alpha × (1 − r) ÷ n ‖w‖²:
                alpha = n × l1 + 2 × n × l2, l1_ratio r = n × l1 ÷ alpha
    ‖v‖² is the sum of the squares of v, ‖v‖₁ the sum of its sizes (numbers without sign).

Words used below:
    weight, bias     the number an input is multiplied by, and the starting number of the line
    X                the table of inputs (n rows, d columns); with a column of ones in front
                     when the bias is learned as a weight
    λ (lambda)       the price per unit of weight; 0 gives the plain line of 'Linear regression
                     in one formula', a huge λ pushes every weight to 0
    L2 (ridge)       the price is λ × the sum of the squared weights: big weights cost a lot,
                     small ones almost nothing; it shrinks every weight but rarely to exactly 0
    L1 (lasso)       the price is λ × the sum of the sizes of the weights: every unit costs the
                     same; it sets weak weights to exactly 0
    elastic net      both prices at once
    sparse           with many weights exactly 0
    standardize      (value − column average) ÷ column spread, learned on the training rows:
                     every column gets average 0 and spread 1 (Standardizer of 'Linear
                     regression by gradient descent')
    centre           subtract the column average, so the column has average 0
    sweep            one pass of coordinate descent over every weight, one after the other
    soft threshold   S(a, t) = sign(a) × max(|a| − t, 0): a moved t towards zero, and zero if
                     it was closer than t
    path             the weights of the same model for many prices λ, from large to small

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_linear_regularization.py compares everything with scikit-learn's Ridge,
Lasso, ElasticNet, lasso_path and LogisticRegression.
"""

import warnings

import numpy as np

from scratch.linear.linear_regression import _as_table, _check, add_bias_column
from scratch.linear.linear_regression_gd import (
    NotConvergedWarning,
    Standardizer,
    mse_gradient,
    mse_loss,
)
from scratch.linear.logistic_regression import (
    _check_labels,
    log_loss_gradient,
    log_loss_of_weights,
    sigmoid,
)
from scratch.numbers.gradient_descent import gradient_descent


def _check_price(name: str, value: float) -> float:
    """A price must be a number of at least 0; return it as a float."""
    value = float(value)
    if not value >= 0:  # also catches NaN, for which every comparison is False
        raise ValueError(f"the price {name} must be 0 or more, got {value}")
    return value


# 1. Ridge in one formula -------------------------------------------------------------------


def ridge_normal_equation(x_with_bias, y, lam: float) -> np.ndarray:
    """The ridge weights from one formula: (Xᵀ X + n λ I₀) w = Xᵀ y.

    In:  x_with_bias  a table (n, d + 1) whose first column is ones
         y            the n answers
         lam          λ, the price per squared weight (0 gives the plain normal equation)
    Out: w, d + 1 numbers: w[0] is the bias, w[1:] the weights.
    I₀ is the identity (1 on the diagonal, 0 elsewhere) with a 0 in its first corner: the
    bias pays no price. Why n λ: the loss is MSE + λ × Σ w², an average plus a price; setting
    its gradient (2 ÷ n) Xᵀ (X w − y) + 2 λ I₀ w to zero and multiplying by n ÷ 2 gives the
    formula. (Written with a sum of squares instead of the MSE, the n disappears: the textbook
    (Xᵀ X + λ I) w = Xᵀ y, and scikit-learn's Ridge, whose alpha is our n × λ.)
    Example: the three orders x = 1, 2, 3, y = 8, 12, 13 with λ = 1/3 (so n λ = 1):
    Xᵀ X + I₀ = [[3, 6], [6, 15]], Xᵀ y = [33, 71]; solving gives w = (7.667, 1.667),
    against (6, 2.5) without the price: the weight shrank, the bias moved to keep the line
    through the middle of the points.
    Bonus: for any λ > 0, Xᵀ X + n λ I₀ can be solved even when two columns repeat each other
    exactly (as long as the column of ones is not repeated), where the plain formula cannot.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    _check(x, y)
    lam = _check_price("lam", lam)
    n, columns = x.shape
    price = np.eye(columns)  # the identity: 1 on the diagonal
    price[0, 0] = 0.0  # ... but not for the bias, which is never penalized
    return np.linalg.solve(x.T @ x + n * lam * price, x.T @ y)


# 2. Ridge step by step ---------------------------------------------------------------------


def ridge_loss(x_with_bias, y, w, lam: float) -> float:
    """MSE + λ × (the sum of the squared weights, bias left out), at w.

    Example: the three orders at w = (6, 2.5), λ = 1/3: MSE 0.5 + (1/3) × 6.25 = 2.583.
    """
    return mse_loss(x_with_bias, y, w) + lam * float(np.sum(np.asarray(w)[1:] ** 2))


def ridge_gradient(x_with_bias, y, w, lam: float) -> np.ndarray:
    """The gradient of ridge_loss: (2 ÷ n) Xᵀ (X w − y) + 2 λ w, with 0 for the bias.

    The price λ w² has the slope 2 λ w along each weight: every step pulls each weight
    towards 0 by a share of its own size (big weights are pulled hardest), which is why L2
    shrinks weights smoothly but never makes one exactly 0.
    """
    pull = 2.0 * lam * np.asarray(w, dtype=np.float64)
    pull[0] = 0.0  # no price on the bias
    return mse_gradient(x_with_bias, y, w) + pull


# 3. The soft threshold ---------------------------------------------------------------------


def soft_threshold(value, threshold):
    """S(a, t) = sign(a) × max(|a| − t, 0): move a towards zero by t, and stop at zero.

    In:  a number or an array, and a threshold t ≥ 0.
    Out: the same shape. Examples with t = 0.1: 0.30 → 0.20; −0.30 → −0.20; 0.06 → 0.0;
         −0.06 → 0.0. Every number between −t and t becomes exactly 0: that whole band is
         where L1 switches a weight off.
    """
    value = np.asarray(value, dtype=np.float64)
    shrunk = np.sign(value) * np.maximum(np.abs(value) - threshold, 0.0)
    return float(shrunk) if shrunk.ndim == 0 else shrunk


# 4. Lasso and elastic net by coordinate descent --------------------------------------------


def coordinate_descent(
    x,
    y,
    l1: float,
    l2: float = 0.0,
    start=None,
    max_sweeps: int = 10_000,
    tolerance: float = 1e-10,
) -> tuple[float, np.ndarray, int]:
    """Minimize MSE + l1 × Σ|w| + l2 × Σw² one weight at a time.

    In:  x           the inputs (n, d), any scale (the classes standardize first)
         y           the n answers
         l1, l2      the two prices (l1 = 0 gives ridge, l2 = 0 the lasso)
         start       optional starting weights (d numbers): the weights of a nearby price
                     make the path fast ("warm start"); default all zeros
         max_sweeps  the most sweeps allowed
         tolerance   stop when no weight moved by more than this in a whole sweep
    Out: (bias, weights, sweeps).
    How: the bias pays no price, so the columns and the answers are centred first (their
    averages subtracted); the best bias is then the answer's average minus the inputs'
    averages times the weights. For weight j, with every other weight held still:
        ρ = (1 ÷ n) × Σ x_ij × (the answer left over by the other weights, r_i)
        z = (1 ÷ n) × Σ x_ij²                     (1 for a standardized column)
        new w_j = S(ρ, l1 ÷ 2) ÷ (z + l2)
    Why: along w_j alone the loss is the bowl z w² − 2 ρ w plus the prices. Without the L1
    price the bottom is at ρ ÷ (z + l2). The L1 price adds a slope of ± l1 that pushes every
    weight towards 0 by the same amount; at w_j = 0 the data pulls with a slope of 2 |ρ|, so
    if 2 |ρ| ≤ l1 (|ρ| ≤ l1 ÷ 2) the price wins and the bottom is exactly at 0.
    The residual r = y − X w is kept up to date after each weight, so a sweep costs about
    2 × n × d multiplications, the same as one gradient.
    """
    x = _as_table(x)
    y = np.asarray(y, dtype=np.float64)
    _check(x, y)
    l1, l2 = _check_price("l1", l1), _check_price("l2", l2)
    n, d = x.shape
    x_mean, y_mean = x.mean(axis=0), y.mean()
    xc = x - x_mean  # centred columns: the bias drops out of the problem
    yc = y - y_mean
    z = np.sum(xc**2, axis=0) / n  # one number per column: its average square
    w = np.zeros(d) if start is None else np.array(start, dtype=np.float64)
    residual = yc - xc @ w  # what the current weights leave unexplained
    sweeps = 0
    while sweeps < max_sweeps:
        sweeps += 1
        largest_move = 0.0
        for j in range(d):
            if z[j] == 0.0:  # a constant column explains nothing: its weight stays 0
                w[j] = 0.0
                continue
            # ρ: how well column j explains what is left, counting its own current share.
            rho = xc[:, j] @ residual / n + z[j] * w[j]
            new = soft_threshold(rho, l1 / 2.0) / (z[j] + l2)
            move = new - w[j]
            if move != 0.0:
                residual -= move * xc[:, j]  # keep r = y − X w true for the next weight
                w[j] = new
                largest_move = max(largest_move, abs(move))
        if largest_move <= tolerance:
            break
    else:
        warnings.warn(
            f"coordinate descent used all {max_sweeps} sweeps without settling",
            NotConvergedWarning,
            stacklevel=2,
        )
    bias = float(y_mean - x_mean @ w)
    return bias, w, sweeps


def lambda_max(x, y) -> float:
    """The smallest lasso price at which every weight is exactly 0.

    In:  the inputs (n, d) (standardize them first to match Lasso(standardize=True)) and y.
    Out: λ_max = 2 × the largest |ρ_j| at w = 0, with ρ_j = (1 ÷ n) Σ (x_ij − x̄_j)(y_i − ȳ).
    Why: at w = 0, weight j stays at 0 when |ρ_j| ≤ λ ÷ 2 (coordinate_descent()); when that
    holds for every column, nothing moves. Above λ_max the line is flat: always the average.
    A path usually starts at λ_max and goes down by factors of 10.
    """
    x = _as_table(x)
    y = np.asarray(y, dtype=np.float64)
    rho = (x - x.mean(axis=0)).T @ (y - y.mean()) / len(y)
    return float(2.0 * np.max(np.abs(rho)))


# 5. Why plain gradient descent gives no exact zeros ----------------------------------------


def lasso_by_subgradient(
    x, y, l1: float, learning_rate: float = 0.1, steps: int = 2_000
) -> tuple[float, np.ndarray]:
    """The lasso by plain gradient descent, with sign(w) as the slope of |w|.

    In:  standardized inputs x (n, d), answers y, the price l1, the step size and the number
         of steps.  Out: (bias, weights) after the last step.
    The slope of l1 × |w| is + l1 for w > 0 and − l1 for w < 0 (at exactly 0 we use 0). A
    weight that should be 0 is pushed by η × l1 every step towards zero, overshoots to the
    other side, is pushed back, and so on: it rattles around zero by about η × l1 and lands
    on exactly 0.0 only by a rare accident of rounding. coordinate_descent(), which uses the
    soft threshold, sets it to 0.0 exactly. This function exists to show the difference.
    """
    x = _as_table(x)
    y = np.asarray(y, dtype=np.float64)
    xb = add_bias_column(x)
    _check(xb, y)
    w = np.zeros(xb.shape[1])
    for _ in range(steps):
        slope = mse_gradient(xb, y, w)
        slope[1:] += l1 * np.sign(w[1:])  # the slope of the price; the bias pays nothing
        w = w - learning_rate * slope
    return float(w[0]), w[1:]


# 6. The models -----------------------------------------------------------------------------


class _PenalizedLine:
    """What Ridge, Lasso and ElasticNet share: scaling, predict(), and the units of the weights.

    After fit():
        .bias, .weights    the line in the original units of the inputs (days per km ...),
                           as LinearRegression of 'Linear regression in one formula' gives it
        .scaled_bias, .scaled_weights   the same line on the standardized inputs: the weights
                           the price was paid on (equal to .bias / .weights without scaling)
        .scaler            the Standardizer learned on the training rows (None if not used)
    """

    def __init__(self, standardize: bool = True):
        self.standardize = standardize
        self.bias: float | None = None
        self.weights: np.ndarray | None = None
        self.scaled_bias: float | None = None
        self.scaled_weights: np.ndarray | None = None
        self.scaler: Standardizer | None = None

    def _scale(self, x) -> np.ndarray:
        """Standardize x with numbers learned on these (training) rows, if asked to."""
        x = _as_table(x)
        if self.standardize:
            self.scaler = Standardizer()
            return self.scaler.fit_transform(x)
        self.scaler = None
        return x

    def _store(self, bias: float, weights: np.ndarray) -> None:
        """Keep the scaled line, and turn it back into the original units."""
        self.scaled_bias, self.scaled_weights = float(bias), np.asarray(weights, dtype=float)
        if self.scaler is not None:
            bias, weights = self.scaler.to_original_units(bias, weights)
        self.bias, self.weights = float(bias), np.asarray(weights, dtype=float)

    def predict(self, x) -> np.ndarray:
        """The line's value for each row of x (original units): bias + row · weights."""
        if self.weights is None:
            raise RuntimeError("call fit() before predict()")
        x = _as_table(x)
        if x.shape[1] != len(self.weights):
            raise ValueError(f"the line has {len(self.weights)} inputs, the rows {x.shape[1]}")
        return self.bias + x @ self.weights


class Ridge(_PenalizedLine):
    """A straight line with an L2 price: minimizes MSE + λ × Σ w² (the bias is free).

    Use: line = Ridge(0.1).fit(x, y); line.predict(new_x).
    Settings:
        lam            λ, the price (≥ 0)
        method         "solve" (default): ridge_normal_equation(); "gd": gradient descent on
                       ridge_loss() with gradient_descent() of 'Gradient descent by hand';
                       "cd": coordinate_descent() with l1 = 0. All three give the same line.
        standardize    True (default): pay the price on standardized weights
        learning_rate, max_steps, tolerance   for method "gd" only, as in LinearRegressionGD
    scikit-learn's Ridge(alpha=n × λ) gives the same line on the same (scaled) inputs.
    """

    def __init__(
        self,
        lam: float,
        method: str = "solve",
        standardize: bool = True,
        learning_rate: float = 0.1,
        max_steps: int = 100_000,
        tolerance: float = 1e-9,
    ):
        super().__init__(standardize)
        if method not in ("solve", "gd", "cd"):
            raise ValueError(f"method must be 'solve', 'gd' or 'cd', got {method!r}")
        self.lam = _check_price("lam", lam)
        self.method = method
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.steps: int | None = None  # how many steps or sweeps the search took

    def fit(self, x, y) -> "Ridge":
        """Learn the bias and the weights from inputs x (n × d) and answers y. Returns self."""
        xs = self._scale(x)
        y = np.asarray(y, dtype=np.float64)
        if self.method == "cd":
            bias, weights, self.steps = coordinate_descent(xs, y, 0.0, self.lam)
            self._store(bias, weights)
            return self
        xb = add_bias_column(xs)
        if self.method == "solve":
            w = ridge_normal_equation(xb, y, self.lam)
            self.steps = 0
        else:

            def loss(w: np.ndarray) -> float:
                return ridge_loss(xb, y, w, self.lam)

            def gradient(w: np.ndarray) -> np.ndarray:
                return ridge_gradient(xb, y, w, self.lam)

            walk = gradient_descent(
                loss,
                gradient,
                start=np.zeros(xb.shape[1]),
                learning_rate=self.learning_rate,
                max_steps=self.max_steps,
                gradient_tolerance=self.tolerance,
            )
            if not walk.converged:
                warnings.warn(
                    f"gradient descent stopped after {walk.steps} steps "
                    f"({walk.stopped_because}) without converging",
                    NotConvergedWarning,
                    stacklevel=2,
                )
            w, self.steps = walk.point, walk.steps
        self._store(w[0], w[1:])
        return self


class ElasticNet(_PenalizedLine):
    """A straight line with both prices: minimizes MSE + l1 × Σ|w| + l2 × Σ w².

    Use: line = ElasticNet(l1=0.1, l2=0.05).fit(x, y).
    Found by coordinate_descent(). scikit-learn's ElasticNet(alpha=l1 ÷ 2 + l2,
    l1_ratio=(l1 ÷ 2) ÷ alpha) gives the same line on the same (scaled) inputs.
    After fit(), also .sweeps (how many sweeps coordinate descent took).
    """

    def __init__(
        self,
        l1: float,
        l2: float,
        standardize: bool = True,
        max_sweeps: int = 10_000,
        tolerance: float = 1e-10,
    ):
        super().__init__(standardize)
        self.l1 = _check_price("l1", l1)
        self.l2 = _check_price("l2", l2)
        self.max_sweeps = max_sweeps
        self.tolerance = tolerance
        self.sweeps: int | None = None

    def fit(self, x, y) -> "ElasticNet":
        """Learn the bias and the weights from inputs x (n × d) and answers y. Returns self."""
        xs = self._scale(x)
        bias, weights, self.sweeps = coordinate_descent(
            xs, y, self.l1, self.l2, max_sweeps=self.max_sweeps, tolerance=self.tolerance
        )
        self._store(bias, weights)
        return self


class Lasso(ElasticNet):
    """A straight line with an L1 price: minimizes MSE + λ × Σ|w| (the bias is free).

    Use: line = Lasso(0.05).fit(x, y); line.weights has exact zeros for the weak inputs.
    scikit-learn's Lasso(alpha=λ ÷ 2) gives the same line on the same (scaled) inputs.
    """

    def __init__(
        self,
        lam: float,
        standardize: bool = True,
        max_sweeps: int = 10_000,
        tolerance: float = 1e-10,
    ):
        super().__init__(lam, 0.0, standardize, max_sweeps, tolerance)
        self.lam = self.l1


# 7. The regularization path ----------------------------------------------------------------


def regularization_path(
    x, y, lambdas, mix: float = 1.0, standardize: bool = True
) -> tuple[np.ndarray, np.ndarray]:
    """The weights of the same model for every price in `lambdas`.

    In:  x, y         the training inputs and answers
         lambdas      the prices λ to try (any order)
         mix          the share of the price that is L1: l1 = mix × λ, l2 = (1 − mix) × λ;
                      1 (default) is the lasso, 0 is ridge, 0.5 an elastic net
         standardize  True (default): the weights are those on standardized inputs, the ones
                      the price was paid on and the only ones that can be compared
    Out: (lambdas sorted from largest to smallest, weights): weights has one row per price
         and one column per input.
    Each fit starts from the weights of the price before it (a "warm start"): neighbouring
    prices have nearly the same weights, so each needs only a few sweeps.
    """
    if not 0.0 <= mix <= 1.0:
        raise ValueError(f"mix must be between 0 and 1, got {mix}")
    x = _as_table(x)
    if standardize:
        x = Standardizer().fit_transform(x)
    lambdas = np.sort(np.asarray(lambdas, dtype=np.float64))[::-1]  # largest first
    rows = []
    w = None
    for lam in lambdas:
        _, w, _ = coordinate_descent(x, y, mix * lam, (1.0 - mix) * lam, start=w)
        rows.append(w.copy())
    return lambdas, np.array(rows)


# 8. AIC and BIC ----------------------------------------------------------------------------


def information_criteria(y, prediction, parameters: int) -> tuple[float, float]:
    """AIC and BIC of a line fitted with squared errors: lower is better.

    In:  the answers y, the line's predictions on the same (training) rows, and the number of
         numbers the line learned (for a lasso: the bias plus the weights that are not 0).
    Out: (AIC, BIC), with
         AIC = n × ln(RSS ÷ n) + 2 × k
         BIC = n × ln(RSS ÷ n) + ln(n) × k
         RSS is the sum of the squared errors, k = parameters, ln the natural logarithm.
    Read it as: the first part rewards fitting the training rows; the second charges for
    every number learned, 2 each for AIC, ln(n) each for BIC (10.6 for 40,000 rows), so BIC
    prefers smaller models. Both drop a constant that is the same for every model of the
    same data, so only differences between models mean anything.
    """
    y = np.asarray(y, dtype=np.float64)
    prediction = np.asarray(prediction, dtype=np.float64)
    n = len(y)
    rss = float(np.sum((y - prediction) ** 2))
    fit_part = n * np.log(rss / n)
    return float(fit_part + 2 * parameters), float(fit_part + np.log(n) * parameters)


# 9. Logistic regression with a price -------------------------------------------------------


class PenalizedLogisticRegression:
    """The yes/no model of 'Logistic regression by hand' with an L1 and/or L2 price.

    loss = mean log loss + l1 × Σ|w| + l2 × Σ w²   (the bias is free)
    Trained by "proximal gradient descent": a plain gradient step on the log loss plus the L2
    price, then soft_threshold(w, η × l1) on every weight, which is the L1 price's own step and
    gives exact zeros, as in coordinate descent.
    Use: model = PenalizedLogisticRegression(l2=0.01).fit(x, y); model.predict_proba(new_x).
    scikit-learn: LogisticRegression(alpha=n × l1 + 2 × n × l2, l1_ratio=n × l1 ÷ alpha).
    Settings: l1, l2 (the prices), learning_rate (1.0), max_steps (100,000), tolerance
    (stop when no weight moved by more than tolerance × learning_rate in a step), standardize.
    After fit(): .bias, .weights (original units), .scaled_bias, .scaled_weights, .steps.
    """

    def __init__(
        self,
        l1: float = 0.0,
        l2: float = 0.0,
        learning_rate: float = 1.0,
        max_steps: int = 100_000,
        tolerance: float = 1e-9,
        standardize: bool = True,
    ):
        self.l1 = _check_price("l1", l1)
        self.l2 = _check_price("l2", l2)
        if learning_rate <= 0:
            raise ValueError(f"the learning rate must be positive, got {learning_rate}")
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.standardize = standardize
        self.bias: float | None = None
        self.weights: np.ndarray | None = None
        self.scaled_bias: float | None = None
        self.scaled_weights: np.ndarray | None = None
        self.scaler: Standardizer | None = None
        self.steps: int | None = None

    def loss(self, x_with_bias, y, w) -> float:
        """The penalized loss at w, on rows that are already scaled and have the ones column."""
        weights = np.asarray(w)[1:]
        return (
            log_loss_of_weights(x_with_bias, y, w)
            + self.l1 * float(np.sum(np.abs(weights)))
            + self.l2 * float(np.sum(weights**2))
        )

    def fit(self, x, y) -> "PenalizedLogisticRegression":
        """Learn the bias and the weights from inputs x (n × d) and labels y (0 or 1)."""
        x = _as_table(x)
        y = np.asarray(y, dtype=np.float64)
        if self.standardize:
            self.scaler = Standardizer()
            x = self.scaler.fit_transform(x)
        else:
            self.scaler = None
        xb = add_bias_column(x)
        _check_labels(xb, y)
        eta = self.learning_rate
        w = np.zeros(xb.shape[1])
        for step in range(1, self.max_steps + 1):
            # 1. A gradient step on the smooth part: the log loss and the L2 price.
            slope = log_loss_gradient(xb, y, w)
            slope[1:] += 2.0 * self.l2 * w[1:]
            new = w - eta * slope
            # 2. The L1 price's step: move every weight (not the bias) towards 0 by η × l1.
            new[1:] = soft_threshold(new[1:], eta * self.l1)
            moved = float(np.max(np.abs(new - w)))
            w = new
            if moved <= self.tolerance * eta:
                break
        else:
            warnings.warn(
                f"proximal gradient descent used all {self.max_steps} steps without settling",
                NotConvergedWarning,
                stacklevel=2,
            )
        self.steps = step
        self.scaled_bias, self.scaled_weights = float(w[0]), w[1:].copy()
        bias, weights = float(w[0]), w[1:]
        if self.scaler is not None:
            bias, weights = self.scaler.to_original_units(bias, weights)
        self.bias, self.weights = float(bias), np.asarray(weights, dtype=float)
        return self

    def decision_function(self, x) -> np.ndarray:
        """The score of each row of x (original units): bias + row · weights."""
        if self.weights is None:
            raise RuntimeError("call fit() first")
        return self.bias + _as_table(x) @ self.weights

    def predict_proba(self, x) -> np.ndarray:
        """The probability of 1 for each row of x: sigmoid(score)."""
        return sigmoid(self.decision_function(x))
