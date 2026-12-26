"""Your task for 'Linear regression in one formula': the best straight line, with one formula.

Fill in the four places marked "# YOUR CODE". Each needs one to four lines. Then run, from the
project folder (~/orbit):

    uv run pytest gym/069-linear-regression-in-one-formula

The tests say which function is still wrong. When all of them pass, run your line on the
page's small example and on the real delivery times of the shop (this part needs the
database container; without it, the script says so and stops after the small example):

    uv run python gym/069-linear-regression-in-one-formula/task.py

That takes about 3 seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/linear/linear_regression.py.

What this file does:
    1. add_bias_column() puts a column of ones in front of the inputs.               (gap 1)
    2. LinearLine.fit() finds the bias and the weights by solving the normal equation
       (Xᵀ X) w = Xᵀ y with np.linalg.solve.                                         (gap 2)
    3. LinearLine.predict() draws the line through new rows: bias + x @ weights.     (gap 3)
    4. mean_squared_error() says how far off the predictions are.                    (gap 4)
    5. main() runs your code on the page's example, on the delivery times of the shop, and
       on two columns that say almost the same thing (given).

Words used below:
    input (feature)  a column the model reads, such as the distance in km
    target           the number to predict, such as the delivery time in days
    weight           the number an input is multiplied by: days added per km
    bias             the number the line starts from when every input is 0 (the intercept)
    X                the table of inputs with a column of ones in front: n rows, d + 1 columns
    X.T              X transposed (rows and columns swapped); @ is NumPy's matrix product
    normal equation  (Xᵀ X) w = Xᵀ y: the equations whose solution w = (bias, weights) gives
                     the smallest mean squared error
    np.linalg.solve  NumPy's function that finds w from A w = b, without an inverse
    MSE              mean squared error: the average of (prediction - truth) squared
"""

import numpy as np


def add_bias_column(x: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of a table of inputs.

    In:  a table of shape (n, d).  Out: a table of shape (n, d + 1), first column all ones.
    Example: [[2.0], [5.0]] -> [[1.0, 2.0], [1.0, 5.0]].
    """
    x = np.asarray(x, dtype=np.float64)
    # YOUR CODE (gap 1, one line): return a table whose first column is n ones and whose
    # other columns are x. np.ones(len(x)) makes n ones; np.column_stack([a, b]) puts columns
    # side by side.
    return x


class LinearLine:
    """prediction = bias + weights[0] x input 0 + weights[1] x input 1 + ..."""

    def __init__(self):
        self.bias = 0.0
        self.weights = np.zeros(0)

    def fit(self, x: np.ndarray, y: np.ndarray) -> "LinearLine":
        """Learn the bias and the weights from x (n rows, d inputs) and y (n answers).

        Example: x = [[1], [2], [3]], y = [8, 12, 13] gives bias 6.0 and weights [2.5].
        """
        xb = add_bias_column(x)  # n x (d + 1): the ones, then the inputs
        y = np.asarray(y, dtype=np.float64)
        # YOUR CODE (gap 2, about 4 lines, in place of the next line): compute Xᵀ X
        # (xb.T @ xb, a small square table) and Xᵀ y (xb.T @ y), solve (Xᵀ X) w = Xᵀ y with
        # np.linalg.solve (NOT with the inverse), then put w[0] into self.bias and the rest,
        # w[1:], into self.weights.
        self.bias, self.weights = 0.0, np.zeros(xb.shape[1] - 1)  # a placeholder: all zeros
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:
        """The line's value for every row of x: one prediction per row."""
        x = np.asarray(x, dtype=np.float64)
        # YOUR CODE (gap 3, one line): return the bias plus the matrix product of x with the
        # weights: (n x d) @ (d) gives n numbers.
        return np.zeros(len(x))


def mean_squared_error(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """The average of (prediction - truth) squared.

    Example: truth [8, 12, 13], predictions [8.5, 11, 13.5]: errors 0.5, -1, 0.5, squares
    0.25, 1, 0.25, average 0.5.
    """
    y_true = np.asarray(y_true, dtype=np.float64)
    y_pred = np.asarray(y_pred, dtype=np.float64)
    # YOUR CODE (gap 4, one line): return the mean of the squared differences as a float.
    return 0.0


def with_miles(x: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Columns km, miles, kg: the distance a second time, in miles, with noise of 0.05 miles.

    In: x with the columns distance_km and weight_kg; a random generator (given).
    """
    miles = x[:, 0] / 1.609344 + rng.normal(scale=0.05, size=len(x))
    return np.column_stack([x[:, 0], miles, x[:, 1]])


def main() -> None:
    """Run your line on the page's example and on the shop's delivery times (given)."""
    # 1. The page's example: three orders, distance in thousands of km, days on the way.
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    line = LinearLine().fit(x, y)
    print(f"small example: bias {line.bias:.2f}, weights {line.weights.round(2).tolist()}")
    print("               (page: bias 6.00, weights [2.5])")
    print(f"               MSE {mean_squared_error(y, line.predict(x)):.2f} (page: 0.50)")

    # 2. The real delivery times: distance and weight of each order, split by time.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.duration import (
        load_delivery_times,
        split_delivery_times,
        to_arrays,
    )

    try:
        train, test = split_delivery_times(load_delivery_times())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    x_train, y_train = to_arrays(train)  # columns: distance_km, weight_kg
    x_test, y_test = to_arrays(test)
    line = LinearLine().fit(x_train, y_train)
    print(
        f"shop: bias {line.bias:.3f} days, per km {line.weights[0]:.5f}, per kg "
        f"{line.weights[1]:.4f}  (page: 9.085, 0.00666, 0.1391)"
    )
    mse = mean_squared_error(y_test, line.predict(x_test))
    base = mean_squared_error(y_test, np.full_like(y_test, y_train.mean()))
    print(
        f"test RMSE {np.sqrt(mse):.2f} days, baseline (training average) "
        f"{np.sqrt(base):.2f} days  (page: 6.98 and 7.58)"
    )

    # 3. Two columns that say almost the same thing: km, and miles = km / 1.609344 + noise.
    for seed in (1, 2):
        rng = np.random.default_rng(seed)
        twin = LinearLine().fit(with_miles(x_train, rng), y_train)
        pred = twin.predict(with_miles(x_test, rng))
        rmse = np.sqrt(mean_squared_error(y_test, pred))
        print(
            f"with miles (seed {seed}): per km {twin.weights[0]:+.4f}, "
            f"per mile {twin.weights[1]:+.4f}, test RMSE {rmse:.4f}"
        )


if __name__ == "__main__":
    main()
