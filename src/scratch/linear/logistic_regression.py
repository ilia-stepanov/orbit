"""Logistic regression by hand: a straight line squeezed into a probability between 0 and 1,
trained with our own gradient descent ('Logistic regression by hand').

Use it from Python:

    import numpy as np
    from scratch.linear.logistic_regression import LogisticRegression

    x = np.array([[0.5], [1.0], [1.5], [2.0]])  # one input per row: thousands of km
    y = np.array([0, 1, 0, 1])                   # the answer per row: 1 = late, 0 = on time
    model = LogisticRegression().fit(x, y)
    print(model.bias, model.weights)             # about -2.27 [1.82]: the score of a row is
                                                 # -2.27 + 1.82 × thousands of km
    print(model.predict_proba([[1.25]]))         # about [0.5]: the probability of "late"
    print(model.predict([[0.4], [2.5]]))         # [0 1]: "late" when the probability > 0.5

What this file does:
    1. sigmoid() squeezes any number (a score) into a probability between 0 and 1, without
       overflowing for very large or very negative scores.
    2. log_loss() says how wrong a set of probabilities is: −ln of the probability given to
       what really happened, averaged over the rows. Probabilities are clipped away from 0
       and 1 first, so that ln(0) never turns the loss into infinity or "not a number".
    3. log_loss_gradient() gives its gradient, Xᵀ (p − y) ÷ n: one slope per weight.
    4. LogisticRegression puts it together: it standardizes the inputs, walks downhill with
       gradient_descent() of 'Gradient descent by hand' (the loop is not written again), turns
       the weights back into the original units, and predicts probabilities, yes/no answers
       with a threshold, and the decision boundary of a model with two inputs.

Words used below:
    input (feature)  a column the model reads, such as the distance; x
    label            the answer of a row: 1 (yes, late) or 0 (no, on time); y
    weight, bias     the number an input is multiplied by, and the starting number
    score (z)        bias + weight 1 × input 1 + ...: a straight-line number from minus
                     infinity to plus infinity (also called the logit)
    probability (p)  a number from 0 to 1: how likely the answer is 1; p = sigmoid(z)
    X, w             X is the table of inputs with a column of ones in front (n rows, d + 1
                     columns); w is (bias, weight 1, ...), so the scores are X w
    log loss         the average of −[y ln p + (1 − y) ln(1 − p)]: also called cross-entropy
    gradient         the list of slopes of the loss, one per number of w; it points uphill
    clip             replace numbers below a limit by the limit (and above a limit by it)
    threshold        the probability above which a row is called 1; 0.5 by default
    decision boundary  the inputs at which the probability equals the threshold: for a model
                     with two inputs, a straight line that splits the plane into "yes" and "no"
    ln, exp          the natural logarithm and its opposite, e to the power: ln(exp(z)) = z

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_linear_logistic_regression.py compares everything with scikit-learn's
LogisticRegression (regularization switched off with alpha=0), scikit-learn's log_loss and
SciPy's expit (its sigmoid).
"""

import warnings

import numpy as np

from scratch.linear.linear_regression import _as_table, add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning, Standardizer
from scratch.numbers.gradient_descent import Descent, gradient_descent

# The clip of log_loss(): the machine epsilon of float64, about 2.2e-16, the gap between 1 and
# the next larger number a float64 can hold. scikit-learn's log_loss clips to the same limit.
# −ln(EPSILON) = 36.04: no single row can cost more than that.
EPSILON = float(np.finfo(np.float64).eps)


def sigmoid(z):
    """Squeeze scores into probabilities: sigmoid(z) = 1 ÷ (1 + e^(−z)).

    In:  one number or an array of numbers, any size, positive or negative.
    Out: the same shape, every value between 0 and 1. sigmoid(0) = 0.5, sigmoid(2) = 0.881,
         sigmoid(−2) = 0.119; large positive scores give almost 1, large negative almost 0.
    Why two forms: e^(−z) overflows (grows past the largest float64, about 1.8e308) when z is
    below about −709, and NumPy then warns and works with "infinity". So we only ever compute
    e^(−|z|), which is between 0 and 1 for any z, and use the form that fits the sign:
        z ≥ 0:  1 ÷ (1 + e^(−z))          (the formula as written)
        z < 0:  e^z ÷ (1 + e^z)           (the same number: multiply the top and the bottom
                                           of the first form by e^z)
    """
    z = np.asarray(z, dtype=np.float64)
    small = np.exp(-np.abs(z))  # e^(−|z|): never larger than 1, so it never overflows
    p = np.where(z >= 0, 1.0 / (1.0 + small), small / (1.0 + small))
    return float(p) if p.ndim == 0 else p


def log_loss(y, p, eps: float = EPSILON) -> float:
    """How wrong the probabilities p are for the labels y: the average log loss.

    loss of one row = −[y × ln(p) + (1 − y) × ln(1 − p)]
    In:  y    the labels, 0 or 1
         p    the probabilities of 1, same length
         eps  the clip: p is moved into [eps, 1 − eps] first (default: about 2.2e-16)
    Out: one number ≥ 0; 0 would mean certainty about every right answer.
    Example: a row that was late (y = 1) and got p = 0.8 costs −ln(0.8) = 0.223; with
    p = 0.1 it costs −ln(0.1) = 2.303. A row on time (y = 0) with p = 0.8 costs
    −ln(0.2) = 1.609.
    Why the clip: a probability that rounds to exactly 1 (sigmoid(37) already does in
    float64) gives ln(1 − p) = ln(0) = −infinity, and 0 × −infinity is "not a number": one
    such row would turn the average into nan without any error message.
    """
    y = np.asarray(y, dtype=np.float64)
    p = np.clip(np.asarray(p, dtype=np.float64), eps, 1.0 - eps)  # never exactly 0 or 1
    return float(np.mean(-(y * np.log(p) + (1.0 - y) * np.log(1.0 - p))))


def log_loss_of_weights(x_with_bias, y, w) -> float:
    """The log loss of the weights w: log_loss(y, sigmoid(X w)).

    In:  x_with_bias  a table (n, d + 1) whose first column is ones
         y            the n labels, 0 or 1
         w            d + 1 numbers: the bias, then the weights
    Out: one number, the average log loss of the n rows.
    """
    return log_loss(y, sigmoid(x_with_bias @ w))


def log_loss_gradient(x_with_bias, y, w) -> np.ndarray:
    """The gradient of the log loss at w: Xᵀ (p − y) ÷ n.

    In:  as log_loss_of_weights().
    Out: d + 1 numbers, one slope per number of w (the first is the slope along the bias).
    Why this shape: for one row, the chain z → p → loss has the slopes x_j (z along w_j),
    p (1 − p) (the sigmoid along z) and (p − y) ÷ (p (1 − p)) (the loss along p). Their
    product is (p − y) × x_j: the p (1 − p) cancels. Averaged over the rows, and written for
    every column at once, that is Xᵀ (p − y) ÷ n: the same shape as the gradient of the MSE,
    (2 ÷ n) Xᵀ (X w − y), with p in place of the prediction and no 2.
    Example: four rows x = 0.5, 1, 1.5, 2 with y = 0, 1, 0, 1, at w = (0, 0): every p is
    0.5, so p − y = (0.5, −0.5, 0.5, −0.5); the column of ones gives 0, the input column
    0.25 − 0.5 + 0.75 − 1 = −0.5; divided by 4: (0, −0.125).
    """
    p = sigmoid(x_with_bias @ w)  # one probability per row
    return x_with_bias.T @ (p - y) / len(y)  # Xᵀ (p − y): one sum per column, ÷ n


def _check_labels(x_with_bias: np.ndarray, y: np.ndarray) -> None:
    """Stop with a clear message when the data cannot train a yes/no model."""
    if len(x_with_bias) != len(y):
        raise ValueError(f"{len(x_with_bias)} rows of inputs but {len(y)} labels")
    if not np.isfinite(x_with_bias).all():
        raise ValueError("the inputs hold NaN or infinity: fill or drop those rows first")
    if not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("the labels must be 0 or 1")
    if y.min() == y.max():
        raise ValueError("the labels are all the same: there is nothing to tell apart")


class LogisticRegression:
    """A yes/no model: probability of 1 = sigmoid(bias + weights · inputs).

    Use: model = LogisticRegression().fit(x, y); model.predict_proba(new_x).
    Settings:
        learning_rate  η, the size of a step against the gradient (1.0 by default). On
                       standardized inputs the log loss is at most a quarter as curved as the
                       mean squared error's bowl, so rates up to about 8 ÷ its steepest
                       steepness are safe from the first step; on the shop's three inputs
                       rates from 0.5 to 12 converged, and 16 bounced for ever.
        max_steps      the most steps allowed (10,000 by default)
        tolerance      stop when the length of the gradient is at most this (1e-6 by default),
                       measured on the scaled inputs
        standardize    True (default): learn on standardized inputs, then turn the weights
                       back into the original units
        threshold      the probability above which predict() says 1 (0.5 by default)
    There is no penalty on large weights: this is the plain model, which scikit-learn's
    LogisticRegression gives only with alpha=0 (its default, alpha=1.0, adds an L2 penalty).
    After fit():
        .bias, .weights    the score in the original units: z = bias + inputs · weights
        .descent           the whole walk (gradient_descent()'s result)
        .steps, .stopped_because, .converged   how the walk ended
        .scaler            the Standardizer learned on the training rows (None if not used)
    If the walk did not converge, fit() warns with NotConvergedWarning. One cause is special
    to this model: if a straight line separates the 1s from the 0s perfectly, no best weights
    exist (they grow for ever, making every probability ever surer); a penalty on large
    weights ('Regularization: L1 and L2') is the usual cure.
    """

    def __init__(
        self,
        learning_rate: float = 1.0,
        max_steps: int = 10_000,
        tolerance: float = 1e-6,
        standardize: bool = True,
        threshold: float = 0.5,
    ):
        if learning_rate <= 0:
            raise ValueError(f"the learning rate must be positive, got {learning_rate}")
        if not 0 < threshold < 1:
            raise ValueError(f"the threshold must be between 0 and 1, got {threshold}")
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.standardize = standardize
        self.threshold = threshold
        self.bias: float | None = None
        self.weights: np.ndarray | None = None
        self.scaler: Standardizer | None = None
        self.descent: Descent | None = None

    def fit(self, x, y) -> "LogisticRegression":
        """Learn the bias and the weights from inputs x (n × d) and labels y (0 or 1). Returns self."""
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
        _check_labels(x_with_bias, y)

        # 2. Walk downhill from w = 0 (every probability 0.5) with the loop of 'Gradient
        #    descent by hand'. The two small functions give it the loss and the gradient of
        #    this data at any point w.
        def loss(w: np.ndarray) -> float:
            return log_loss_of_weights(x_with_bias, y, w)

        def gradient(w: np.ndarray) -> np.ndarray:
            return log_loss_gradient(x_with_bias, y, w)

        self.descent = gradient_descent(
            loss,
            gradient,
            start=np.zeros(x_with_bias.shape[1]),
            learning_rate=self.learning_rate,
            max_steps=self.max_steps,
            gradient_tolerance=self.tolerance,
        )

        # 3. Split w into bias and weights, and turn them back into the original units. The
        #    score is a straight line in the inputs, so the conversion of the linear
        #    regression's Standardizer works unchanged.
        w = self.descent.point
        bias, weights = float(w[0]), w[1:]
        if self.scaler is not None:
            bias, weights = self.scaler.to_original_units(bias, weights)
        self.bias, self.weights = bias, weights

        # 4. Say so when the walk did not reach flat ground.
        if not self.descent.converged:
            if self.descent.stopped_because == "diverged":
                advice = "lower the learning rate"
            else:
                advice = (
                    "standardize the inputs, raise the learning rate or allow more steps; "
                    "if a line separates the classes perfectly, no best weights exist"
                )
            warnings.warn(
                f"gradient descent stopped after {self.descent.steps} steps "
                f"({self.descent.stopped_because}) without converging: {advice}",
                NotConvergedWarning,
                stacklevel=2,
            )
        return self

    def _ready(self, x) -> np.ndarray:
        """The rows x as a table, after checking that the model is trained and fits them."""
        if self.weights is None:
            raise RuntimeError("call fit() first")
        x = _as_table(x)
        if x.shape[1] != len(self.weights):
            raise ValueError(f"the model has {len(self.weights)} inputs, the rows {x.shape[1]}")
        return x

    def decision_function(self, x) -> np.ndarray:
        """The score of each row of x (original units): z = bias + row · weights."""
        return self.bias + self._ready(x) @ self.weights

    def predict_proba(self, x) -> np.ndarray:
        """The probability of 1 for each row of x: sigmoid(score).

        One number per row. (scikit-learn's predict_proba gives two columns, the
        probability of 0 and of 1; its [:, 1] is this.)
        """
        return sigmoid(self.decision_function(x))

    def predict(self, x, threshold: float | None = None) -> np.ndarray:
        """1 where the probability is above the threshold, 0 elsewhere.

        In:  rows x, and optionally a threshold (otherwise the model's, 0.5 by default).
        Out: one 0 or 1 per row. "Above", strictly, as scikit-learn does: at 0.5 a row whose
             probability is exactly 0.5 (score exactly 0) is called 0.
        """
        t = self.threshold if threshold is None else threshold
        return (self.predict_proba(x) > t).astype(int)

    def decision_boundary(self, first_input, threshold: float | None = None) -> np.ndarray:
        """For a model with two inputs: the value of the second input on the boundary.

        In:  values of the first input, and optionally a threshold (the model's by default).
        Out: for each, the value of the second input at which the probability equals the
             threshold. A row on one side of this line is called 1, on the other side 0.
        Why a straight line: probability = threshold exactly when the score equals the score
        whose sigmoid is the threshold, s = ln(t ÷ (1 − t)) (0 for t = 0.5). The score is
        bias + w1 × x1 + w2 × x2, so the boundary is x2 = (s − bias − w1 × x1) ÷ w2.
        Example: bias −3, weights (1, 0.5), threshold 0.5: x2 = (0 + 3 − x1) ÷ 0.5, so the
        point x1 = 2 is on the boundary at x2 = 2.
        """
        if self.weights is None:
            raise RuntimeError("call fit() first")
        if len(self.weights) != 2:
            raise ValueError("a boundary as a line exists for a model with exactly two inputs")
        t = self.threshold if threshold is None else threshold
        target_score = np.log(t / (1.0 - t))  # the score at which sigmoid gives t
        w1, w2 = self.weights
        if w2 == 0:
            raise ValueError("the second weight is 0: the boundary does not depend on it")
        return (target_score - self.bias - w1 * np.asarray(first_input, dtype=np.float64)) / w2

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
