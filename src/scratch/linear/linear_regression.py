"""Linear regression in one formula: the best straight line, found by solving the normal equation
('Linear regression in one formula').

Use it from Python:

    import numpy as np
    from scratch.linear.linear_regression import LinearRegression, mean_squared_error

    x = np.array([[1.0], [2.0], [3.0]])   # one input per row: distance in thousands of km
    y = np.array([8.0, 12.0, 13.0])        # the answer per row: delivery time in days
    line = LinearRegression().fit(x, y)
    print(line.bias, line.weights)         # 6.0 [2.5]: days = 6 + 2.5 x thousands of km
    print(line.predict(x))                 # [ 8.5 11.  13.5]
    print(mean_squared_error(y, line.predict(x)))   # 0.5

What this file does:
    1. add_bias_column() puts a column of ones in front of the inputs, so that the bias (the
       starting number of the line) is learned as one more weight.
    2. normal_equation() finds the weights with the smallest mean squared error by solving
       the normal equation (Xᵀ X) w = Xᵀ y with np.linalg.solve, never with the inverse.
    3. least_squares() finds the same weights with np.linalg.lstsq, which works on X itself
       and copes better when two columns say almost the same thing.
    4. LinearRegression puts it together: fit() learns the bias and the weights, predict()
       draws the line through new rows.
    5. mean_squared_error() and root_mean_squared_error() say how far off the predictions
       are; condition_number() says how sensitive the solution is to tiny changes.

Words used below:
    input (feature)  a column the model reads, such as the distance; x in the formulas
    target           the number the model predicts, such as the delivery days; y
    weight           the number a model multiplies an input by: days added per km
    bias (intercept) the number the line starts from when every input is 0
    X                the table of inputs with the column of ones in front: n rows, d + 1 columns
    Xᵀ               X transposed: rows and columns swapped ('Matrices: tables that transform')
    MSE              mean squared error: the average of (prediction - truth) squared
    normal equation  (Xᵀ X) w = Xᵀ y: d + 1 equations whose solution w is the best line
    solve            find w from A w = b without forming the inverse of A (LU factorization:
                     the matrix is split into two triangles, which are solved row by row)
    condition number how many times a tiny change in the data can be blown up in the answer;
                     1 is perfect, about 10^16 means no correct digit is left in float64

Why not the inverse, w = (Xᵀ X)⁻¹ Xᵀ y? It is the same formula on paper, but on a computer
the inverse needs about three times the arithmetic of solve() (about twice the time on our
server) and loses more digits to rounding. The standard advice of numerical computing is:
solve, do not invert. The lab of the iteration measures both.

The rule of scratch: NumPy only, no machine learning library.
tests/test_scratch_linear_linear_regression.py compares everything with scikit-learn.
"""

import numpy as np


def _as_table(x) -> np.ndarray:
    """The inputs as a float64 table of shape (rows, columns); a 1-D list becomes one column."""
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x.reshape(-1, 1)  # [1, 2, 3] -> [[1], [2], [3]]: one input, three rows
    if x.ndim != 2:
        raise ValueError(f"the inputs must be a table (rows x columns), got shape {x.shape}")
    return x


def add_bias_column(x) -> np.ndarray:
    """Put a column of ones in front of the inputs.

    In:  a table of inputs, shape (n, d), or a 1-D list of n values (one input).
    Out: a table of shape (n, d + 1) whose first column is all ones.
    Example: [[2.0], [5.0]] -> [[1.0, 2.0], [1.0, 5.0]].
    Why: bias + w1 x1 + ... is then the dot product of (1, x1, ...) with (bias, w1, ...), so
    the bias is found by the same formula as every weight.
    """
    x = _as_table(x)
    return np.column_stack([np.ones(len(x)), x])


def _check(x_with_bias: np.ndarray, y: np.ndarray) -> None:
    """Stop with a clear message when the inputs cannot give a line."""
    if len(x_with_bias) != len(y):
        raise ValueError(f"{len(x_with_bias)} rows of inputs but {len(y)} answers")
    if not (np.isfinite(x_with_bias).all() and np.isfinite(y).all()):
        raise ValueError("the data holds NaN or infinity: fill or drop those rows first")


def normal_equation(x_with_bias, y) -> np.ndarray:
    """The weights with the smallest mean squared error, from the normal equation.

    In:  x_with_bias  a table of shape (n, d + 1) whose first column is ones
         y            the n answers
    Out: w, an array of d + 1 numbers: w[0] is the bias, w[1:] are the weights.
    It forms Xᵀ X (a small square table, (d + 1) x (d + 1)) and Xᵀ y (d + 1 numbers), then
    solves (Xᵀ X) w = Xᵀ y with np.linalg.solve. Cost: about n x (d + 1)² multiplications
    for Xᵀ X, then about (d + 1)³ / 3 for the solve.
    np.linalg.solve raises LinAlgError when Xᵀ X is exactly singular (no single answer); when
    it is only nearly singular, it returns huge weights without a word: check the condition
    number.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    _check(x, y)
    gram = x.T @ x  # Xᵀ X: (d + 1) x (d + 1), every column dotted with every column
    moments = x.T @ y  # Xᵀ y: every column dotted with the answers
    return np.linalg.solve(gram, moments)


def least_squares(x_with_bias, y) -> np.ndarray:
    """The same weights, found with np.linalg.lstsq, which works on X directly.

    In and out: as normal_equation().
    lstsq never forms Xᵀ X. It uses the singular value decomposition of X (X written as a
    turn, a stretch along each axis, and another turn), so it loses about half as many
    digits as the normal equation when columns nearly repeat each other; when they repeat
    exactly, it still gives one answer: the one with the smallest weights. rcond=None: stretches smaller
    than (machine precision x the larger side of X) x the largest stretch count as zero.
    """
    x = np.asarray(x_with_bias, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    _check(x, y)
    w, *_ = np.linalg.lstsq(x, y, rcond=None)  # it also returns residuals, rank, stretches
    return w


def mean_squared_error(y_true, y_pred) -> float:
    """The average of the squared differences between the truth and the predictions.

    In:  two lists of the same length.  Out: one number, in squared units (days²).
    Example: truth (8, 12, 13), predictions (8.5, 11, 13.5): errors 0.5, -1, 0.5,
    squares 0.25, 1, 0.25, average 1.5 / 3 = 0.5.
    """
    y_true = np.asarray(y_true, dtype=np.float64)
    y_pred = np.asarray(y_pred, dtype=np.float64)
    if y_true.shape != y_pred.shape:
        raise ValueError(f"shapes differ: {y_true.shape} and {y_pred.shape}")
    return float(np.mean((y_pred - y_true) ** 2))


def root_mean_squared_error(y_true, y_pred) -> float:
    """The square root of the MSE: back in the units of the target (days, not days²)."""
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def condition_number(table) -> float:
    """The largest stretch of a table divided by its smallest (np.linalg.cond, 2-norm).

    In:  a table, for example X with its bias column, or Xᵀ X.  Out: a number from 1 up.
    For Xᵀ X it is the square of the number for X: forming Xᵀ X squares the sensitivity.
    """
    return float(np.linalg.cond(np.asarray(table, dtype=np.float64)))


class LinearRegression:
    """A straight line (a flat plane with several inputs) fitted by the closed formula.

    prediction = bias + weights[0] x input 0 + weights[1] x input 1 + ...

    Use: line = LinearRegression().fit(x, y); line.predict(new_x).
    method="solve" (default) solves the normal equation; method="lstsq" uses np.linalg.lstsq.
    After fit(): line.bias (a number) and line.weights (one number per input).
    """

    def __init__(self, method: str = "solve"):
        if method not in ("solve", "lstsq"):
            raise ValueError(f"method must be 'solve' or 'lstsq', got {method!r}")
        self.method = method
        self.bias: float | None = None
        self.weights: np.ndarray | None = None

    def fit(self, x, y) -> "LinearRegression":
        """Learn the bias and the weights from inputs x (n x d) and answers y (n). Returns self."""
        x_with_bias = add_bias_column(x)
        find = normal_equation if self.method == "solve" else least_squares
        w = find(x_with_bias, y)
        self.bias, self.weights = float(w[0]), w[1:]  # first number: the bias; the rest: weights
        return self

    def predict(self, x) -> np.ndarray:
        """The line's value for each row of x: bias + the dot product of the row with weights."""
        if self.weights is None:
            raise RuntimeError("call fit() before predict()")
        x = _as_table(x)
        if x.shape[1] != len(self.weights):
            raise ValueError(f"the line has {len(self.weights)} inputs, the rows {x.shape[1]}")
        return self.bias + x @ self.weights
