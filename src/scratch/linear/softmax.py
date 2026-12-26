"""Many classes: softmax. From "yes or no" to "one of many", written by hand with NumPy
('Many classes: softmax').

Use it from Python:

    import numpy as np
    from scratch.linear.softmax import SoftmaxRegression, cross_entropy, softmax

    print(softmax([2.0, 1.0, 0.1]))          # about [0.659 0.242 0.099]: they add up to 1
    print(softmax([1000.0, 1001.0, 1002.0])) # about [0.090 0.245 0.665]: no overflow
    print(cross_entropy([[2.0, 1.0, 0.1]], [0]))  # about 0.417 = −ln(0.659)

    x = np.array([[0.0], [1.0], [2.0], [3.0], [4.0], [5.0]])  # one input per row
    y = np.array(["a", "a", "b", "b", "c", "c"])                # one class per row
    model = SoftmaxRegression().fit(x, y)
    print(model.predict_proba([[2.5]]))      # one probability per class, adding up to 1
    print(model.predict([[0.2], [4.8]]))     # ['a' 'c']: the class with the highest probability

What this file does:
    1. softmax_naive() turns scores into probabilities with the formula as written on paper:
       e^z ÷ the sum of e^z. It breaks on large scores (overflow: "inf" and "nan"); it is
       here to be broken on purpose.
    2. softmax() does the same safely: it subtracts the largest score of each row first,
       which changes nothing in the answer and keeps every e^ between 0 and 1.
    3. logsumexp() and log_softmax() give the logarithm of the sum of e^z, and the logarithm
       of each probability, without ever computing a probability that could round to 0.
    4. one_hot() turns class numbers into rows of zeros with a single 1.
    5. cross_entropy() says how wrong the scores are: −ln of the probability given to the
       right class, computed straight from the scores (log-sum-exp), so it needs no clip.
       cross_entropy_gradient_scores() gives its gradient along the scores: (P − Y) ÷ n.
    6. cross_entropy_of_weights() and cross_entropy_gradient() do the same for the weights
       of a linear model: the gradient is Xᵀ (P − Y) ÷ n, one slope per weight.
    7. SoftmaxRegression puts it together: it standardizes the inputs, walks downhill with
       gradient_descent() of 'Gradient descent by hand' (the loop is not written again), turns
       the weights back into the original units, and predicts probabilities and classes.

Words used below:
    class            one of the possible answers, such as one product category; K classes
    score (logit)    a number per class, any size: the higher, the more the model favours that
                     class; a row of K scores is z = (z_1, ..., z_K)
    softmax          softmax(z)_k = e^(z_k) ÷ (e^(z_1) + ... + e^(z_K)): K probabilities, each
                     between 0 and 1, adding up to 1; the largest score gets the largest share
    probability      a number from 0 to 1: how likely a class is; P is the table of them, one
                     row per example and one column per class
    label            the right class of a row, as a class number 0, 1, ..., K − 1
    one-hot row      a row of K numbers, all 0 except a 1 at the right class: class 2 of 4 is
                     (0, 0, 1, 0); Y is the table of them
    cross-entropy    the average over the rows of −ln(the probability given to the right class)
    log-sum-exp      ln(e^(z_1) + ... + e^(z_K)), computed as m + ln(Σ e^(z_k − m)) with m the
                     largest score: never overflows
    overflow         a number growing past the largest one the computer can hold (about
                     1.8e308 in float64, 3.4e38 in float32) and becoming "inf" (infinity)
    underflow        a positive number shrinking below the smallest one the computer can hold
                     and becoming exactly 0
    nan              "not a number": the result of inf ÷ inf, inf − inf or 0 ÷ 0
    X, W             X is the table of inputs with a column of ones in front (n rows, d + 1
                     columns); W holds one column of weights per class ((d + 1) × K), its first
                     row the K biases; the scores of all rows are X W
    gradient         the list of slopes of the loss, one per number of W; it points uphill
    axis             one direction of an array: axis=-1 is the last one, the classes of a row

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_linear_softmax.py compares everything with SciPy's softmax and logsumexp,
scikit-learn's LogisticRegression (with several classes and no penalty, alpha=0) and
PyTorch's cross_entropy, on the processor.
"""

import warnings

import numpy as np

from scratch.linear.linear_regression import _as_table, add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning, Standardizer
from scratch.numbers.gradient_descent import Descent, gradient_descent


def softmax_naive(z, axis: int = -1) -> np.ndarray:
    """Softmax exactly as the formula is written: e^z ÷ the sum of e^z. UNSAFE on purpose.

    In:  scores, one row per example (or a single row), and the axis of the classes.
    Out: probabilities of the same shape.
    Example: (2, 1, 0.1) gives (0.659, 0.242, 0.099). But e^1000 is "inf" in float64 (and
    e^89 already in float32), so (1000, 1001, 1002) gives inf ÷ inf = nan in every place,
    and (−1000, −1001, −1002) gives 0 ÷ 0 = nan. Use softmax() instead.
    The dtype of z is kept (float32 stays float32), so that both kinds of breakage show.
    """
    z = np.asarray(z)
    if not np.issubdtype(z.dtype, np.floating):
        z = z.astype(np.float64)  # whole numbers would otherwise stay whole numbers
    e = np.exp(z)  # can overflow to inf, or underflow to 0
    return e / np.sum(e, axis=axis, keepdims=True)


def _row_max(z: np.ndarray, axis: int) -> np.ndarray:
    """The largest score along the axis, kept as a size of 1, with inf and −inf replaced by 0.

    A row whose largest score is −inf (every class impossible) or +inf would otherwise give
    −inf − (−inf) = nan; scipy.special.logsumexp makes the same replacement.
    """
    m = np.max(z, axis=axis, keepdims=True)
    return np.where(np.isfinite(m), m, 0.0)


def softmax(z, axis: int = -1) -> np.ndarray:
    """Softmax, safe for any scores: subtract each row's largest score first.

    softmax(z)_k = e^(z_k − m) ÷ Σ_j e^(z_j − m),  m = the largest score of the row
    In:  scores, one row per example (or a single row), and the axis of the classes.
    Out: probabilities of the same shape, each between 0 and 1, each row adding up to 1.
    Why subtracting m changes nothing: e^(z − m) = e^z × e^(−m), and the factor e^(−m) is in
    every term of the top and of the bottom, so it cancels. Why it helps: after the shift the
    largest score is 0, so every e^ is between 0 and 1 (no overflow), and the bottom is at
    least e^0 = 1 (never 0 ÷ 0).
    Example: (1000, 1001, 1002) becomes (−2, −1, 0): e^ gives (0.135, 0.368, 1), the sum is
    1.503, and the probabilities are (0.090, 0.245, 0.665), the same as for (0, 1, 2).
    The dtype of z is kept (float32 stays float32); whole numbers become float64.
    """
    z = np.asarray(z)
    if not np.issubdtype(z.dtype, np.floating):
        z = z.astype(np.float64)
    e = np.exp(z - _row_max(z, axis))  # the largest becomes e^0 = 1, the others less
    return e / np.sum(e, axis=axis, keepdims=True)


def logsumexp(z, axis: int = -1, keepdims: bool = False) -> np.ndarray:
    """ln(e^(z_1) + ... + e^(z_K)) along the axis, safely: m + ln(Σ e^(z_k − m)).

    In:  scores, the axis to add along, and keepdims (keep that axis as a size of 1).
    Out: one number per row (a single number for a single row).
    Example: ln(e^1000 + e^1001 + e^1002): e^1000 overflows, but the safe form gives
    1002 + ln(e^(−2) + e^(−1) + e^0) = 1002 + ln(1.503) = 1002.4076.
    Why it matters: it is the bottom of the softmax in logarithms, ln Σ e^z, and the
    cross-entropy and log_softmax() are built from it.
    """
    z = np.asarray(z)
    if not np.issubdtype(z.dtype, np.floating):
        z = z.astype(np.float64)
    m = _row_max(z, axis)
    out = m + np.log(np.sum(np.exp(z - m), axis=axis, keepdims=True))
    return out if keepdims else np.squeeze(out, axis=axis)


def log_softmax(z, axis: int = -1) -> np.ndarray:
    """The natural logarithm of each softmax probability: z_k − logsumexp(z).

    In:  scores. Out: the same shape, every value ≤ 0 (the ln of a number from 0 to 1).
    Example: (0, −800): the second probability is e^(−800) ÷ (1 + e^(−800)), about 4e-348,
    below the smallest float64 (about 5e-324), so np.log(softmax(z)) gives −inf for it.
    log_softmax gives −800, the right answer, because it never forms the tiny probability.
    """
    z = np.asarray(z)
    if not np.issubdtype(z.dtype, np.floating):
        z = z.astype(np.float64)
    return z - logsumexp(z, axis=axis, keepdims=True)


def one_hot(labels, n_classes: int | None = None) -> np.ndarray:
    """Turn class numbers into one-hot rows: a 1 at the class, 0 everywhere else.

    In:  labels, whole numbers from 0 to n_classes − 1; n_classes (by default the largest
         label + 1).
    Out: a float64 table of shape (number of labels, n_classes).
    Example: one_hot([2, 0], 3) = [[0, 0, 1], [1, 0, 0]].
    """
    labels = np.asarray(labels)
    if labels.ndim != 1 or not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("labels must be a 1-D list of whole numbers (class numbers)")
    if n_classes is None:
        n_classes = int(labels.max()) + 1
    if labels.min() < 0 or labels.max() >= n_classes:
        raise ValueError(f"labels must be between 0 and {n_classes - 1}")
    table = np.zeros((len(labels), n_classes))
    table[np.arange(len(labels)), labels] = 1.0  # row i gets a 1 in column labels[i]
    return table


def _scores_and_labels(scores, labels) -> tuple[np.ndarray, np.ndarray]:
    """Check and convert: scores as a float64 table (n, K), labels as n class numbers."""
    scores = np.asarray(scores, dtype=np.float64)
    if scores.ndim == 1:
        scores = scores.reshape(1, -1)  # a single row of K scores
    labels = np.asarray(labels)
    if labels.ndim == 0:
        labels = labels.reshape(1)
    if len(labels) != len(scores):
        raise ValueError(f"{len(scores)} rows of scores but {len(labels)} labels")
    if not np.issubdtype(labels.dtype, np.integer):
        raise ValueError("labels must be class numbers (whole numbers)")
    if labels.min() < 0 or labels.max() >= scores.shape[1]:
        raise ValueError(f"labels must be between 0 and {scores.shape[1] - 1}")
    return scores, labels


def cross_entropy(scores, labels) -> float:
    """How wrong the scores are: the average of −ln(probability of the right class).

    loss of one row = −ln softmax(z)_y = logsumexp(z) − z_y,  y = the right class
    In:  scores (logits), one row of K per example; labels, the right class number per row.
    Out: one number ≥ 0.
    Example: the row (2, 1, 0.1) with the right class 0: ln(e^2 + e^1 + e^0.1) − 2 =
    2.4170 − 2 = 0.4170 = −ln(0.659). With the right class 2: 2.4170 − 0.1 = 2.3170.
    Why from the scores: the probability is never formed, so it cannot round to 0 and give
    ln(0) = −inf: a row with scores (0, −800) and the right class 1 costs 800, as it should.
    No clip is needed (073's log loss needed one because it started from probabilities).
    """
    scores, labels = _scores_and_labels(scores, labels)
    right = scores[np.arange(len(labels)), labels]  # z_y: the score of the right class
    return float(np.mean(logsumexp(scores, axis=1) - right))


def cross_entropy_gradient_scores(scores, labels) -> np.ndarray:
    """The gradient of cross_entropy() along every score: (P − Y) ÷ n.

    In:  as cross_entropy(). Out: a table of the same shape as the scores.
    Why: for one row, the loss is logsumexp(z) − z_y. The slope of logsumexp along z_k is
    e^(z_k) ÷ Σ e^z = p_k (its own softmax), and the slope of −z_y along z_k is −1 when k is
    the right class, 0 otherwise. So the slope is p_k − y_k, with y the one-hot row: the
    probability minus the truth, one per class. Averaged over n rows: ÷ n.
    Example: (2, 1, 0.1), right class 0: (0.659 − 1, 0.242 − 0, 0.099 − 0) =
    (−0.341, 0.242, 0.099). The minus on the right class: raising its score lowers the loss.
    """
    scores, labels = _scores_and_labels(scores, labels)
    p = softmax(scores, axis=1)
    p[np.arange(len(labels)), labels] -= 1.0  # P − Y: subtract 1 at the right class only
    return p / len(labels)


def cross_entropy_of_weights(x_with_bias, labels, w) -> float:
    """The cross-entropy of a linear model with weights W: cross_entropy(X W, labels).

    In:  x_with_bias  a table (n, d + 1) whose first column is ones
         labels       n class numbers from 0 to K − 1
         w            a table (d + 1, K): one column of weights per class, the biases first
    Out: one number, the average cross-entropy of the n rows.
    """
    return cross_entropy(x_with_bias @ w, labels)


def cross_entropy_gradient(x_with_bias, labels, w) -> np.ndarray:
    """The gradient of the cross-entropy along every weight: Xᵀ (P − Y) ÷ n.

    In:  as cross_entropy_of_weights().
    Out: a table (d + 1, K), the shape of W: one slope per weight.
    Why: the score of row i for class k is z_ik = Σ_j x_ij w_jk, so its slope along w_jk is
    x_ij (link 1); the slope of the loss along z_ik is (p_ik − y_ik) ÷ n (link 2, see
    cross_entropy_gradient_scores()). The chain rule multiplies them and adds over the rows:
    Σ_i x_ij (p_ik − y_ik) ÷ n, which is row j, column k of Xᵀ (P − Y) ÷ n. With two classes
    it is the gradient of 073's log loss, Xᵀ (p − y) ÷ n, written once per class.
    """
    return x_with_bias.T @ cross_entropy_gradient_scores(x_with_bias @ w, labels)


class SoftmaxRegression:
    """A model that picks one of K classes: probabilities = softmax(biases + inputs · weights).

    Also called multinomial logistic regression. Use:
        model = SoftmaxRegression().fit(x, y); model.predict_proba(new_x); model.predict(new_x)
    The labels y can be anything that can be sorted (numbers, names): fit() lists the
    different values in sorted order in .classes_, and class number k means .classes_[k].
    Settings:
        learning_rate  η, the size of a step against the gradient (1.0 by default). On
                       standardized inputs, rates up to 4 ÷ the steepest steepness of the
                       inputs are safe from the first step for any number of classes.
        max_steps      the most steps allowed (10,000 by default)
        tolerance      stop when the length of the gradient is at most this (1e-6 by default),
                       measured on the scaled inputs
        standardize    True (default): learn on standardized inputs, then turn the weights
                       back into the original units
    There is no penalty on large weights: this is the plain model, which scikit-learn's
    LogisticRegression gives only with alpha=0 (its default, alpha=1.0, adds an L2 penalty).
    After fit():
        .classes_          the K different labels, sorted; column k of every output is .classes_[k]
        .bias              K numbers, one bias per class (original units)
        .weights           a table (d, K): column k holds the weights of class k (original units)
        .descent           the whole walk (gradient_descent()'s result)
        .steps, .stopped_because, .converged   how the walk ended
        .scaler            the Standardizer learned on the training rows (None if not used)
    One fact to know: adding the same number to the scores of every class changes no
    probability, so many weight tables give the same model. The walk starts at W = 0, and
    every step keeps the K numbers of each row of W adding up to 0 (each row of P − Y adds up
    to 1 − 1 = 0), so the model always lands on the one solution whose rows add up to 0.
    scikit-learn's solver, also started at 0, lands on the same one.
    """

    def __init__(
        self,
        learning_rate: float = 1.0,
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
        self.classes_: np.ndarray | None = None
        self.bias: np.ndarray | None = None
        self.weights: np.ndarray | None = None
        self.scaler: Standardizer | None = None
        self.descent: Descent | None = None

    def fit(self, x, y) -> "SoftmaxRegression":
        """Learn one bias and one column of weights per class from inputs x (n × d) and labels y."""
        x = _as_table(x)
        y = np.asarray(y)
        if len(x) != len(y):
            raise ValueError(f"{len(x)} rows of inputs but {len(y)} labels")
        if not np.isfinite(x).all():
            raise ValueError("the inputs hold NaN or infinity: fill or drop those rows first")

        # 1. Number the classes: the sorted different labels, and each row's class number.
        self.classes_, labels = np.unique(y, return_inverse=True)
        if len(self.classes_) < 2:
            raise ValueError("the labels are all the same: there is nothing to tell apart")
        n_classes = len(self.classes_)

        # 2. Scale the inputs, with numbers learned on these (training) rows only.
        if self.standardize:
            self.scaler = Standardizer()
            x_walk = self.scaler.fit_transform(x)
        else:
            self.scaler = None
            x_walk = x
        x_with_bias = add_bias_column(x_walk)

        # 3. Walk downhill from W = 0 (every class equally likely, 1 ÷ K) with the loop of
        #    'Gradient descent by hand'. It works on a table W as well as on a list: the step
        #    is W − η × gradient, number by number, and the length of the gradient is the
        #    square root of the sum of all its squares.
        def loss(w: np.ndarray) -> float:
            return cross_entropy_of_weights(x_with_bias, labels, w)

        def gradient(w: np.ndarray) -> np.ndarray:
            return cross_entropy_gradient(x_with_bias, labels, w)

        self.descent = gradient_descent(
            loss,
            gradient,
            start=np.zeros((x_with_bias.shape[1], n_classes)),
            learning_rate=self.learning_rate,
            max_steps=self.max_steps,
            gradient_tolerance=self.tolerance,
        )

        # 4. Split W into the biases (first row) and the weights, and turn each class's
        #    column back into the original units with the Standardizer's formula.
        w = self.descent.point
        bias, weights = w[0].copy(), w[1:].copy()
        if self.scaler is not None:
            for k in range(n_classes):
                bias[k], weights[:, k] = self.scaler.to_original_units(bias[k], weights[:, k])
        self.bias, self.weights = bias, weights

        # 5. Say so when the walk did not reach flat ground.
        if not self.descent.converged:
            if self.descent.stopped_because == "diverged":
                advice = "lower the learning rate"
            else:
                advice = (
                    "standardize the inputs, raise the learning rate or allow more steps; "
                    "if the classes can be separated perfectly, no best weights exist"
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
        if x.shape[1] != self.weights.shape[0]:
            raise ValueError(f"the model has {self.weights.shape[0]} inputs, the rows {x.shape[1]}")
        return x

    def decision_function(self, x) -> np.ndarray:
        """The scores of each row of x: a table (n, K), z = bias + row · weights, per class."""
        return self.bias + self._ready(x) @ self.weights

    def predict_proba(self, x) -> np.ndarray:
        """The probability of every class for each row: softmax of the scores, (n, K).

        Column k belongs to .classes_[k], as in scikit-learn; every row adds up to 1.
        """
        return softmax(self.decision_function(x), axis=1)

    def predict(self, x) -> np.ndarray:
        """The class with the highest probability for each row (the highest score: the same)."""
        return self.classes_[np.argmax(self.decision_function(x), axis=1)]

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
