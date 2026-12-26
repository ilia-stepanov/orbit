"""Linear regression by gradient descent: the same best line as the closed formula, found by
improving a guess step by step ('Linear regression by gradient descent').

Use it from Python:

    import numpy as np
    from scratch.linear.linear_regression_gd import LinearRegressionGD

    x = np.array([[1.0], [2.0], [3.0]])    # one input per row: distance in thousands of km
    y = np.array([8.0, 12.0, 13.0])         # the answer per row: delivery time in days
    line = LinearRegressionGD(learning_rate=0.5).fit(x, y)
    print(line.bias, line.weights)          # about 6.0 [2.5]: the line of the closed formula
    print(line.steps, line.stopped_because) # 1 gradient: one step, then the ground was flat

What this file does:
    1. mse_loss() and mse_gradient() give the mean squared error of a line and its gradient,
       (2 / n) Xᵀ (X w − y), in one line of NumPy each. mse_gradient_loop() computes the
       same gradient one order at a time, the way the formula is read out loud.
    2. Standardizer learns the average and the spread of every input column on the training
       rows only, turns any rows into "how many spreads from the average", and turns the
       weights learned on those scaled columns back into weights per km and per kg.
    3. largest_stable_learning_rate() says, before any step, the learning rate above which
       the walk flies away: 1 ÷ the steepness of the bowl in its steepest direction.
    4. LinearRegressionGD puts it together: it scales the inputs, walks downhill with
       gradient_descent() of 'Gradient descent by hand' (the loop is not written again here),
       turns the weights back into the original units, and warns when the walk did not
       converge.

Why a new module, and not a third method of LinearRegression in linear_regression.py:
    the closed formula has no settings to tune, while the walk has four (learning rate,
    steps, tolerance, scaling) and a result of its own (how many steps, why it stopped, the
    whole path). Putting them into one class would give the closed formula settings it
    ignores. The two classes have the same fit() / predict() / .bias / .weights, so a page
    can swap one for the other, and this module reuses add_bias_column() and the closed
    formula's module unchanged.

Words used below:
    input (feature)  a column the model reads, such as the distance; x in the formulas
    target           the number the model predicts, such as the delivery days; y
    weight, bias     the number an input is multiplied by, and the starting number of the line
    X                the table of inputs with a column of ones in front: n rows, d + 1 columns
    w                (bias, weight 1, weight 2, ...): the numbers being improved
    MSE              mean squared error: the average of (prediction − truth) squared
    gradient         the list of slopes of the MSE, one per number of w; it points uphill
    learning rate    η (eta): every step moves w by −η × gradient
    standardize      replace every value by (value − column average) ÷ column spread, so that
                     every column has average 0 and spread 1
    spread           the standard deviation: the square root of the average squared distance
                     from the average (NumPy's x.std(), the same as scikit-learn's
                     StandardScaler, which divides by n, not by n − 1)
    steepness        how fast the MSE rises when w moves away from the bottom in one direction:
                     the a of a bowl a × t² ('Gradient descent by hand')
    converged        the walk stopped because the ground was flat (the gradient was tiny),
                     not because it ran out of steps or flew away

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_linear_linear_regression_gd.py compares everything with scikit-learn's
LinearRegression and StandardScaler, and with the closed formula of linear_regression.py.
"""

import warnings

import numpy as np

from scratch.linear.linear_regression import _as_table, _check, add_bias_column
from scratch.numbers.gradient_descent import Descent, gradient_descent


def mse_loss(x_with_bias, y, w) -> float:
    """The mean squared error of the line w on the rows of x_with_bias.

    In:  x_with_bias  a table (n, d + 1) whose first column is ones
         y            the n answers
         w            d + 1 numbers: the bias, then the weights
    Out: one number, in squared units of the target (days²).
    Example: the three orders x = 1, 2, 3 (thousand km), y = 8, 12, 13, and w = (6, 2):
    predictions 8, 10, 12, errors 0, −2, −1, MSE (0 + 4 + 1) ÷ 3 = 1.667.
    """
    errors = x_with_bias @ w - y  # one error per row: prediction minus truth
    return float(np.mean(errors**2))


def mse_gradient(x_with_bias, y, w) -> np.ndarray:
    """The gradient of the MSE at w: (2 / n) × Xᵀ (X w − y).

    In:  as mse_loss().
    Out: d + 1 numbers, one slope per number of w (the first is the slope along the bias).
    Read it as "two over n, times X transposed, times the errors": Xᵀ times the errors is,
    for every column of X, the sum of each error times that row's value in the column.
    Example: the three orders at w = (6, 2): errors (0, −2, −1); the column of ones gives
    0 − 2 − 1 = −3, the distance column 0 × 1 − 2 × 2 − 1 × 3 = −7; times 2 ÷ 3:
    (−2, −4.667). Both negative: raising the bias or the weight lowers the MSE.
    Cost: about 2 × n × (d + 1) multiplications, two passes over X.
    """
    errors = x_with_bias @ w - y  # X w − y: n errors
    return 2.0 / len(y) * (x_with_bias.T @ errors)  # Xᵀ (errors): one sum per column


def mse_gradient_loop(x_with_bias, y, w) -> np.ndarray:
    """The same gradient, one row and one column at a time: the formula read out loud.

    slope along w_j = (2 / n) × Σ over the rows i of (prediction_i − y_i) × X[i, j]
    In and out: as mse_gradient(). About 700 times slower on the shop's 77,453 orders
    (Python loops instead of NumPy's compiled ones); it exists to show what the one line of
    mse_gradient() does, and the tests check that both agree.
    """
    x_with_bias = np.asarray(x_with_bias, dtype=np.float64)
    n, columns = x_with_bias.shape
    gradient = np.zeros(columns)
    for i in range(n):  # every order ...
        prediction = sum(x_with_bias[i, j] * w[j] for j in range(columns))
        error = prediction - y[i]
        for j in range(columns):  # ... adds its error times its value to every column's sum
            gradient[j] += error * x_with_bias[i, j]
    return 2.0 / n * gradient


def steepness(x_with_bias) -> tuple[float, float]:
    """How steep the bowl of the MSE is in its steepest and in its flattest direction.

    In:  x_with_bias, a table (n, d + 1) whose first column is ones.
    Out: (steepest, flattest). Along any direction u of length 1, the MSE rises like
         a × t² when w moves t away from the bottom, with a = uᵀ (Xᵀ X ÷ n) u. The largest and
         smallest a are the largest and smallest stretch of the small table Xᵀ X ÷ n (its
         eigenvalues; np.linalg.eigvalsh finds them for a symmetric table). Their ratio is
         the condition number of Xᵀ X of 'Linear regression in one formula'.
    Example: the three orders (x = 1, 2, 3): Xᵀ X ÷ 3 = [[1, 2], [2, 4.667]], whose stretches
    are 5.546 and 0.120: a bowl 46 times steeper one way than the other.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    stretches = np.linalg.eigvalsh(x.T @ x / len(x))  # sorted from smallest to largest
    return float(stretches[-1]), float(stretches[0])


def largest_stable_learning_rate(x_with_bias) -> float:
    """The learning rate above which gradient descent on the MSE flies away: 1 ÷ steepest.

    In:  x_with_bias, as steepness().  Out: one number.
    Why: on a bowl a × t², one step multiplies the distance to the bottom by 1 − 2 a η
    ('Gradient descent by hand'); that factor falls below −1, and the walk diverges, when
    η > 1 ÷ a. The steepest direction sets the limit for every direction.
    Example: the three orders: 1 ÷ 5.546 = 0.180. The shop's raw inputs (km and kg):
    1 ÷ 723,292 = 0.00000138; the same inputs standardized: 1 ÷ 1.0087 = 0.991.
    """
    steepest, _ = steepness(x_with_bias)
    return 1.0 / steepest


class Standardizer:
    """Put every input column on the same scale: average 0, spread 1.

    scaled value = (value − average) ÷ spread, the average and spread learned on the
    training rows only (fit), then applied unchanged to any rows (transform): the test rows
    and new orders get the training numbers, never their own.
    After fit(): .mean and .scale, one number per column. A column whose spread is 0 (the
    same value in every row) gets the scale 1, as in scikit-learn's StandardScaler, so that
    nothing is divided by zero.
    """

    def __init__(self):
        self.mean: np.ndarray | None = None
        self.scale: np.ndarray | None = None

    def fit(self, x) -> "Standardizer":
        """Learn the average and the spread of every column of x (n, d). Returns self.

        Example: the distances 1, 2, 3: average 2, spread √((1 + 0 + 1) ÷ 3) = 0.8165.
        """
        x = _as_table(x)
        self.mean = x.mean(axis=0)  # one average per column
        spread = x.std(axis=0)  # one spread per column (divides by n, as StandardScaler)
        self.scale = np.where(spread > 0, spread, 1.0)  # a constant column stays as it is
        return self

    def transform(self, x) -> np.ndarray:
        """Scale rows with the numbers learned by fit(): (x − mean) ÷ scale, column by column.

        Example: with average 2 and spread 0.8165, the distances 1, 2, 3 become
        −1.2247, 0, 1.2247. Broadcasting ('Broadcasting: math without loops') applies the
        d averages and d spreads to every row without a loop.
        """
        if self.mean is None:
            raise RuntimeError("call fit() on the training rows before transform()")
        x = _as_table(x)
        if x.shape[1] != len(self.mean):
            raise ValueError(f"fitted on {len(self.mean)} columns, got {x.shape[1]}")
        return (x - self.mean) / self.scale

    def fit_transform(self, x) -> np.ndarray:
        """fit() and transform() on the same rows: use it on the training rows only."""
        return self.fit(x).transform(x)

    def to_original_units(self, bias: float, weights) -> tuple[float, np.ndarray]:
        """Turn a line learned on scaled columns into the same line on the original columns.

        In:  the bias and the weights learned on standardized inputs.
        Out: (bias, weights) for the original inputs: the same predictions, in days per km
             and days per kg.
        Why: the scaled line is  b' + Σ w'_j × (x_j − mean_j) ÷ scale_j.  Multiply out:
             each original weight is  w_j = w'_j ÷ scale_j,  and the bias is
             b = b' − Σ w_j × mean_j.
        Example: the three orders, scaled line 11 + 2.0412 × z: w = 2.0412 ÷ 0.8165 = 2.5,
        b = 11 − 2.5 × 2 = 6, the line 6 + 2.5 x of the closed formula.
        """
        if self.mean is None:
            raise RuntimeError("call fit() before to_original_units()")
        original_weights = np.asarray(weights, dtype=np.float64) / self.scale
        original_bias = float(bias - np.sum(original_weights * self.mean))
        return original_bias, original_weights


class NotConvergedWarning(UserWarning):
    """Raised as a warning when the walk stopped without reaching flat ground."""


class LinearRegressionGD:
    """A straight line fitted by gradient descent on the mean squared error.

    prediction = bias + weights[0] × input 0 + weights[1] × input 1 + ...

    Use: line = LinearRegressionGD().fit(x, y); line.predict(new_x).
    Settings:
        learning_rate  η, the size of a step against the gradient (0.1 by default). With
                       standardize=True the walk flies away above at most 1 (exactly 1 when
                       no two columns move together, less when some do: on the shop's km
                       and kg, 0.991); largest_stable_learning_rate() computes the limit.
        max_steps      the most steps allowed (10,000 by default)
        tolerance      the stopping rule: stop when the length of the gradient is at most
                       this (1e-6 by default), measured on the scaled columns
        standardize    True (default): learn on standardized columns and turn the weights
                       back into the original units; False: walk on the raw columns
    After fit():
        .bias, .weights    the line in the original units, as LinearRegression of
                           linear_regression.py gives it
        .descent           the whole walk (gradient_descent()'s result: path, loss, ...)
        .steps, .stopped_because, .converged   how the walk ended
        .scaler            the Standardizer learned on the training rows (None if not used)
    If the walk did not converge, fit() warns with NotConvergedWarning and says what to try.
    """

    def __init__(
        self,
        learning_rate: float = 0.1,
        max_steps: int = 10_000,
        tolerance: float = 1e-6,
        standardize: bool = True,
    ):
        if learning_rate <= 0:
            raise ValueError(f"the learning rate must be positive, got {learning_rate}")
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.standardize = standardize
        self.bias: float | None = None
        self.weights: np.ndarray | None = None
        self.scaler: Standardizer | None = None
        self.descent: Descent | None = None

    def fit(self, x, y) -> "LinearRegressionGD":
        """Learn the bias and the weights from inputs x (n × d) and answers y (n). Returns self."""
        x = _as_table(x)
        y = np.asarray(y, dtype=np.float64)

        # 1. Scale the inputs, with numbers learned on these (training) rows only.
        if self.standardize:
            self.scaler = Standardizer()
            x_walk = self.scaler.fit_transform(x)
        else:
            self.scaler = None
            x_walk = x
        x_with_bias = add_bias_column(x_walk)
        _check(x_with_bias, y)

        # 2. Walk downhill from w = 0 with the loop of 'Gradient descent by hand'. The two
        #    small functions give it the loss and the gradient of this data at any point w.
        def loss(w: np.ndarray) -> float:
            return mse_loss(x_with_bias, y, w)

        def gradient(w: np.ndarray) -> np.ndarray:
            return mse_gradient(x_with_bias, y, w)

        self.descent = gradient_descent(
            loss,
            gradient,
            start=np.zeros(x_with_bias.shape[1]),
            learning_rate=self.learning_rate,
            max_steps=self.max_steps,
            gradient_tolerance=self.tolerance,
        )

        # 3. Split w into bias and weights, and turn them back into the original units.
        w = self.descent.point
        bias, weights = float(w[0]), w[1:]
        if self.scaler is not None:
            bias, weights = self.scaler.to_original_units(bias, weights)
        self.bias, self.weights = bias, weights

        # 4. Say so when the walk did not reach flat ground: its weights are not the best line.
        if not self.descent.converged:
            limit = largest_stable_learning_rate(x_with_bias)
            if self.descent.stopped_because == "diverged":
                advice = f"lower the learning rate below {limit:.3g} (1 ÷ the steepest direction)"
            else:
                advice = "standardize the inputs, raise the learning rate or allow more steps"
            warnings.warn(
                f"gradient descent stopped after {self.descent.steps} steps "
                f"({self.descent.stopped_because}) without converging: {advice}",
                NotConvergedWarning,
                stacklevel=2,
            )
        return self

    @property
    def steps(self) -> int:
        """How many steps the walk took."""
        return self._walk().steps

    @property
    def stopped_because(self) -> str:
        """Why the walk stopped: "gradient", "diverged" or "max_steps"."""
        return self._walk().stopped_because

    @property
    def converged(self) -> bool:
        """True when the walk stopped on flat ground (gradient length at most the tolerance)."""
        return self._walk().converged

    def _walk(self) -> Descent:
        if self.descent is None:
            raise RuntimeError("call fit() first")
        return self.descent

    def predict(self, x) -> np.ndarray:
        """The line's value for each row of x (original units): bias + row · weights."""
        if self.weights is None:
            raise RuntimeError("call fit() before predict()")
        x = _as_table(x)
        if x.shape[1] != len(self.weights):
            raise ValueError(f"the line has {len(self.weights)} inputs, the rows {x.shape[1]}")
        return self.bias + x @ self.weights
