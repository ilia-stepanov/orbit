"""Your task for 'Linear regression by gradient descent': the same line, found step by step.

Fill in the four places marked "# YOUR CODE". Each needs one or two lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/070-linear-regression-by-gradient-descent

The tests say which function is still wrong. When all of them pass, run your code on the
page's three orders and on the real delivery times of the shop (this part needs the
database container; without it, the script says so and stops after the three orders):

    uv run python gym/070-linear-regression-by-gradient-descent/task.py

That takes about 10 seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/linear/linear_regression_gd.py.

What this file does:
    1. mse_gradient() gives the gradient of the mean squared error: (2 / n) Xᵀ (X w − y).  (gap 1)
    2. Standardizer.fit() learns the average and the spread of every column.               (gap 2)
    3. Standardizer.transform() scales rows with those numbers.                            (gap 3)
    4. Standardizer.to_original_units() turns the scaled line back into days per km and
       days per kg.                                                                        (gap 4)
    5. fit_line() walks downhill with gradient_descent() of 'Gradient descent by hand' (given:
       the loop is not written again), with or without scaling.
    6. main() runs it on the three orders and on the shop, without and with scaling (given).

Words used below:
    input, target    a column the model reads (distance, weight), and the number it predicts
                     (delivery days)
    weight, bias     the number an input is multiplied by, and the starting number of the line
    X, xb            the inputs with a column of ones in front: n rows, d + 1 columns
    w                (bias, weight 1, weight 2, ...): the numbers being improved
    MSE              mean squared error: the average of (prediction − truth) squared
    gradient         the list of slopes of the MSE, one per number of w; it points uphill
    learning rate    η: each step moves w by −η × gradient
    standardize      (value − column average) ÷ column spread: every column gets average 0
                     and spread 1
    spread           the standard deviation, NumPy's x.std(): the square root of the average
                     squared distance from the average
    axis=0           "down the rows": x.mean(axis=0) gives one average per column
"""

import numpy as np

from scratch.numbers.gradient_descent import gradient_descent


def add_bias_column(x: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of a table of inputs (given, from the last iteration)."""
    return np.column_stack([np.ones(len(x)), x])


def mse_loss(xb: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    """The mean squared error of the line w (given)."""
    return float(np.mean((xb @ w - y) ** 2))


def mse_gradient(xb: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The gradient of the MSE at w: (2 / n) × Xᵀ (X w − y), one slope per number of w.

    Example: xb = [[1, 1], [1, 2], [1, 3]], y = [8, 12, 13], w = (6, 2): the errors X w − y
    are (0, −2, −1), Xᵀ times them is (−3, −7), and 2 ÷ 3 of that is (−2, −4.667).
    """
    # YOUR CODE (gap 1, one line): return 2 / n times xb.T @ (the errors xb @ w - y), with
    # n = len(y).
    return np.zeros(len(w))


class Standardizer:
    """(value − average) ÷ spread, column by column, with the numbers of the training rows."""

    def __init__(self):
        self.mean = None
        self.scale = None

    def fit(self, x: np.ndarray) -> "Standardizer":
        """Learn one average and one spread per column of x (n rows, d columns).

        Example: the distances [[1], [2], [3]]: average [2], spread [0.8165].
        """
        x = np.asarray(x, dtype=np.float64)
        # YOUR CODE (gap 2, two lines, in place of the next line): put the average of every
        # column into self.mean and its spread into self.scale. Use x.mean(axis=0) and
        # x.std(axis=0).
        self.mean, self.scale = np.zeros(x.shape[1]), np.ones(x.shape[1])  # a placeholder
        return self

    def transform(self, x: np.ndarray) -> np.ndarray:
        """Scale any rows (training, test, new) with the numbers learned by fit().

        Example: average 2, spread 0.8165: [[1], [2], [3]] -> [[-1.2247], [0], [1.2247]].
        """
        x = np.asarray(x, dtype=np.float64)
        # YOUR CODE (gap 3, one line): return x minus self.mean, divided by self.scale.
        # Broadcasting applies the d numbers to every row.
        return x

    def to_original_units(self, bias: float, weights: np.ndarray) -> tuple[float, np.ndarray]:
        """Turn a line learned on scaled columns into the same line in the original units.

        The scaled line is  b' + Σ w'_j × (x_j − mean_j) ÷ scale_j, so each original weight is
        w_j = w'_j ÷ scale_j and the bias is b = b' − Σ w_j × mean_j.
        Example: average 2, spread 0.8165, scaled line 11 + 2.0412 z  ->  6 + 2.5 x.
        """
        weights = np.asarray(weights, dtype=np.float64)
        # YOUR CODE (gap 4, two lines, in place of the next line): compute the original
        # weights (weights / self.scale) and the original bias (bias minus the sum of the
        # original weights times self.mean), and return both.
        return bias, weights


def fit_line(x, y, learning_rate, standardize=True, max_steps=10_000, tolerance=1e-6):
    """Fit bias and weights by gradient descent (given). Returns (bias, weights, descent).

    With standardize=True the walk happens on scaled columns and the line is turned back into
    the original units; descent is gradient_descent()'s result (.steps, .stopped_because ...).
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    scaler = Standardizer().fit(x) if standardize else None
    xb = add_bias_column(scaler.transform(x) if standardize else x)
    descent = gradient_descent(
        lambda w: mse_loss(xb, y, w),  # the loss at any point w
        lambda w: mse_gradient(xb, y, w),  # your gradient at any point w
        start=np.zeros(xb.shape[1]),  # start from bias 0 and weights 0
        learning_rate=learning_rate,
        max_steps=max_steps,
        gradient_tolerance=tolerance,  # stop when the gradient is this short: flat ground
    )
    bias, weights = float(descent.point[0]), descent.point[1:]
    if standardize:
        bias, weights = scaler.to_original_units(bias, weights)
    return bias, weights, descent


def largest_rate(xb: np.ndarray) -> float:
    """1 ÷ the steepness of the bowl in its steepest direction (given; theory part 4)."""
    return 1.0 / np.linalg.eigvalsh(xb.T @ xb / len(xb))[-1]


def main() -> None:
    """Run your code on the three orders and on the shop (given)."""
    # 1. The page's three orders: thousands of km, days on the way.
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    g = mse_gradient(add_bias_column(x), y, np.array([6.0, 2.0]))
    print(f"three orders: gradient at (6, 2) {np.round(g, 3).tolist()}  (page: [-2.0, -4.667])")
    bias, weights, d = fit_line(x, y, learning_rate=0.5)
    print(
        f"              standardized, η = 0.5: bias {bias:.3f}, weight {weights[0]:.3f} "
        f"after {d.steps} step(s)  (page: 6.000, 2.500 after 1)"
    )

    # 2. The shop: distance in km and weight in kg of 77,453 training orders.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.duration import (
        load_delivery_times,
        split_delivery_times,
        to_arrays,
    )

    try:
        train, _ = split_delivery_times(load_delivery_times())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    x_train, y_train = to_arrays(train)  # columns: distance_km, weight_kg

    rate = 0.99 * largest_rate(add_bias_column(x_train))  # the largest rate that works
    bias, weights, d = fit_line(x_train, y_train, rate, standardize=False)
    print(
        f"shop, raw km and kg, η = {rate:.3g}: {d.steps:,} steps ({d.stopped_because}), "
        f"bias {bias:.3f}, per km {weights[0]:.5f}, per kg {weights[1]:.4f}"
    )
    bias, weights, d = fit_line(x_train, y_train, learning_rate=0.5)
    print(
        f"shop, standardized, η = 0.5: {d.steps} steps ({d.stopped_because}), "
        f"bias {bias:.4f}, per km {weights[0]:.6f}, per kg {weights[1]:.5f}"
    )
    print("               (page: closed formula 9.0849, 0.006664, 0.13914)")


if __name__ == "__main__":
    main()
