"""Your blank file for 'Drill: logistic regression from a blank file'.

This file is empty on purpose. It holds only what an interviewer would give you: the names
of the functions and the class, what goes in, what comes out, and the rules. Every body below
is `raise NotImplementedError`: replace it with your code, against a clock of fifteen
minutes. Close every other page first. Only NumPy: no scikit-learn, no SciPy, no PyTorch, and
no import from src/scratch/.

When the timer rings (or whenever you want to check a part), run, from the project folder
(~/orbit):

    uv run pytest gym/079-drill-logistic-regression-from-a-blank-file

The tests compare your answers with values worked out by hand, with the slopes measured by
nudging, and with scikit-learn's LogisticRegression. Run one group alone with -k: `-k sigmoid`,
`-k loss`, `-k gradient`, `-k fit`, `-k predict`, `-k separable` or `-k one_class`. The model
answer is at the end of the iteration page, under "Answers: practice".

What you write:
    1. sigmoid(): a score into a probability, safe for scores of any size.
    2. log_loss(): how wrong a set of probabilities is, safe when a probability is 0 or 1.
    3. loss_and_gradient(): the loss of a weight vector and a bias, and its gradient, with an
       optional L2 price on the weights.
    4. LogisticRegression: fit() by gradient descent with a stopping rule, predict_proba()
       and predict().

Words used below:
    X           the table of inputs, shape (n, d): n rows (examples), d columns (inputs)
    y           the labels, one per row: 1 (yes) or 0 (no)
    w, b        the weights, shape (d,), one per input, and the bias, one number
    score (z)   X w + b: one number per row, any size, positive or negative
    sigmoid     σ(z) = 1 ÷ (1 + e^(−z)): squeezes a score into a probability between 0 and 1
    probability p = σ(z): how likely the label is 1
    log loss    the average over the rows of −[y ln p + (1 − y) ln(1 − p)]
    gradient    the slopes of the loss, one per weight and one for the bias; it points uphill
    L2 price    l2 × (w₁² + w₂² + ... + w_d²): a cost on large weights; the bias is free
    learning rate  the number the gradient is multiplied by in one step, such as 0.5
    tolerance   how small the gradient's length must be to count as zero: 1e-6 is 0.000001
    threshold   the probability above which predict() says 1

The file imports nothing yet: your first line is `import numpy as np`.
"""

# ------------------------------------------------------------------------------- 1. sigmoid


def sigmoid(z):
    """Turn scores into probabilities: σ(z) = 1 ÷ (1 + e^(−z)).

    In:  z, one number or a NumPy array of any shape.
    Out: the same shape, every value between 0 and 1 (0 and 1 themselves are allowed for
         huge scores). σ(0) = 0.5, σ(2) = 0.8808, σ(−2) = 0.1192.
    Rule: no warning from NumPy and no NaN ("not a number") for scores as large as ±1,000.
    """
    raise NotImplementedError("1: write sigmoid()")


# ------------------------------------------------------------------------------ 2. log loss


def log_loss(y, p):
    """The average log loss of the probabilities p for the labels y.

    In:  y, the labels (0 or 1), shape (n,); p, the probabilities of 1, shape (n,).
    Out: one float, 0 or more: the average of −[y ln p + (1 − y) ln(1 − p)].
    Rule: a probability of exactly 0 or 1 must not give infinity or NaN: move p into
         [ε, 1 − ε] first, with a tiny ε (scikit-learn uses about 2.2e-16).
    Example: y = [1, 0], p = [0.8, 0.8] gives (−ln 0.8 − ln 0.2) ÷ 2 = 0.9163.
    """
    raise NotImplementedError("2: write log_loss()")


# --------------------------------------------------------------------- 3. loss and gradient


def loss_and_gradient(X, y, w, b, l2=0.0):
    """The loss of the weights w and the bias b on the rows X, y, and its gradient.

    In:  X, shape (n, d); y, shape (n,), 0 or 1; w, shape (d,); b, one number; l2, the price
         of the weights (0 or more).
    Out: (loss, grad_w, grad_b).
         loss    one float: the average log loss + l2 × (the sum of the squared weights)
         grad_w  shape (d,): the slope of that loss along each weight
         grad_b  one float: its slope along the bias
    Rule: the price is on the weights only, never on the bias. No Python loop over the rows.
    Example: X = [[0.5], [1], [1.5], [2]], y = [0, 1, 0, 1], w = [0], b = 0, l2 = 0 gives
         loss 0.6931, grad_w [−0.125], grad_b 0.0.
    """
    raise NotImplementedError("3: write loss_and_gradient()")


# ------------------------------------------------------------------------------ 4. the model


class LogisticRegression:
    """A yes/no model: probability of 1 = σ(X w + b), trained by gradient descent.

    Use: model = LogisticRegression().fit(X, y); model.predict_proba(new_X).
    """

    def __init__(self, learning_rate=0.5, max_steps=10_000, tolerance=1e-6, l2=0.0):
        """Keep the settings; train nothing yet.

        learning_rate  the size of a step against the gradient
        max_steps      the most steps fit() may take
        tolerance      fit() stops when the length of the whole gradient (all of grad_w and
                       grad_b together: the square root of the sum of their squares) is at
                       most this
        l2             the price of the weights, passed to loss_and_gradient()
        """
        raise NotImplementedError("4: write __init__()")

    def fit(self, X, y):
        """Learn w and b from X (n, d) and y; return self.

        Start from w = 0 and b = 0. At every step, compute the gradient; if its length is at
        most the tolerance, stop: converged. Otherwise take one step downhill. Stop after
        max_steps steps at the latest.
        y may come as shape (n,), as a column of shape (n, 1), or as a list of 0 and 1.
        Inputs are used as they come (scaling them is the caller's job).
        Must not crash, and must leave finite numbers, also when a straight line separates the
        two classes perfectly or when every label is the same.
        After fit():
            .weights    NumPy array, shape (d,)
            .bias       one float
            .steps      how many steps (updates of w and b) were taken
            .converged  True if it stopped because the gradient was small enough, else False
        """
        raise NotImplementedError("4: write fit()")

    def predict_proba(self, X):
        """The probability of 1 for each row of X: a NumPy array of shape (n,)."""
        raise NotImplementedError("4: write predict_proba()")

    def predict(self, X, threshold=0.5):
        """1 where the probability is above the threshold (strictly), 0 elsewhere.

        Out: a NumPy array of whole numbers, shape (n,).
        """
        raise NotImplementedError("4: write predict()")
