"""Your task for 'Boosting on stumps': build a model out of many one-question trees, each one
trained on the mistakes the others still make.

Fill in the four places marked "# YOUR CODE". Each needs two or three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/145-boosting-on-stumps

The tests say which function is still wrong. When all of them pass, run your boosting on the
page's ten orders and on the shop (about ten seconds; the shop part needs the database and
is skipped without it):

    uv run python gym/145-boosting-on-stumps/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version, with deeper trees, missing values, a loss object that 'Gradient boosting for any
loss' extends and the staircase of every input, is in src/scratch/tree/boosting.py.

What this file does:
    1. Boosted.fit() starts every row at the mean, then, again and again, fits a stump to the
       residuals and adds it, shrunk by the learning rate                     (gap 1).
    2. Boosted.predict() adds up the start value and every shrunk stump       (gap 2).
    3. staged_rmse() gives the error after 0, 1, 2, ... stumps, to watch it fall (gap 3).
    4. input_function() adds up the stumps that ask about one input: what the model learned
       about that input, a staircase                                          (gap 4);
       stump_parts() reads a stump's question and its two leaf values (given).
    5. main() runs everything on the ten orders and on the shop (given).

Words used below:
    stump           a decision tree with one question and two leaves; here RegressionTree
                    (max_depth=1) from src/scratch/tree/tree.py, which predicts the mean of
                    the training values on each side of its question
    residual        true value - prediction so far, for one row (negative = said too much)
    learning rate   the factor every stump is multiplied by before it is added; 0.1 means
                    each stump fixes a tenth of what it found (also called shrinkage)
    stage           the model after its first m stumps; stage 0 is the mean alone
    RMSE            root mean squared error: the square root of the mean of (y - prediction)^2,
                    a typical size of an error, in the units of y (days)
    additive model  a sum of one function per input; a model of stumps is one, because each
                    stump looks at one input only
"""

import numpy as np

from scratch.tree.tree import RegressionTree


class Boosted:
    """A model of stumps: init + learning_rate x (stump_1(x) + stump_2(x) + ... + stump_M(x))."""

    def __init__(self, n_stumps: int = 100, learning_rate: float = 0.1) -> None:
        self.n_stumps = n_stumps
        self.learning_rate = learning_rate
        self.init = 0.0  # the start value, set by fit()
        self.stumps: list[RegressionTree] = []  # the fitted stumps, in order

    def fit(self, X: np.ndarray, y: np.ndarray) -> "Boosted":
        """Fit the stumps one after another, each to the residuals still left. Returns self.

        In:  X, a table with one row per order and one column per input; y, one number per row.
        Example (the page's ten orders, learning rate 0.5): init = 15.0, the mean; the first
        stump asks "distance <= 375?" and its leaves hold the mean residuals -7.5 and +5.0, so
        the near orders move from 15.0 to 15.0 + 0.5 x (-7.5) = 11.25.
        """
        self.init = float(np.mean(y))
        prediction = np.full(len(y), self.init)  # every row starts at the mean
        self.stumps = []
        for _ in range(self.n_stumps):
            # YOUR CODE (gap 1): three lines, replacing the "stump = ..." line below.
            # - the residuals: what is still wrong for each row;
            # - a stump that learns them: RegressionTree(max_depth=1).fit(X, residuals);
            # - add it, times the learning rate, to every row's prediction.
            # The last line (self.stumps.append) stays: it keeps the stump.
            stump = RegressionTree(max_depth=1).fit(X, 0.0 * prediction)  # learns nothing
            self.stumps.append(stump)
        return self

    def predict(self, X: np.ndarray) -> np.ndarray:
        """The prediction for every row: init + learning_rate x the sum of all stumps.

        Example: after the three stumps of the page, an order at 50 km gets
        15.0 + 0.5 x (-7.5 - 3.5 - 5.0) = 7.0 days.
        """
        # YOUR CODE (gap 2): two lines, replacing the line below.
        return np.full(len(X), self.init)


def staged_rmse(model: Boosted, X: np.ndarray, y: np.ndarray) -> list[float]:
    """The RMSE of the model on (X, y) after 0, 1, 2, ..., M stumps: M + 1 numbers.

    Stage 0 is the mean alone (model.init for every row). Keep a running prediction and add one
    stump at a time, as fit() did, so the work is one pass over the stumps.
    Example (the ten orders, rate 0.5): 6.943, 4.481, 3.300, 2.490 (the square roots of the
    MSEs 48.2, 20.075, 10.8875 and 6.2).
    """
    prediction = np.full(len(y), model.init)
    errors = [float(np.sqrt(np.mean((y - prediction) ** 2)))]
    # YOUR CODE (gap 3): a loop over model.stumps, three lines: add the shrunk stump to the
    # running prediction, then append the RMSE of the new prediction.
    return errors


def stump_parts(stump: RegressionTree) -> tuple[int, float, float, float] | None:
    """A stump's question and leaves: (column, threshold, left value, right value), or None.

    None when the stump found no question (all its residuals were equal): a single leaf.
    The left value is the mean residual of the rows with value <= threshold.
    """
    nodes = stump.nodes_
    if nodes.n_nodes == 1:
        return None
    left, right = nodes.left[0], nodes.right[0]
    return (
        int(nodes.column[0]),
        float(nodes.threshold[0]),
        float(nodes.value[left, 0]),
        float(nodes.value[right, 0]),
    )


def input_function(model: Boosted, column: int, values) -> np.ndarray:
    """What the model adds for one input at each of these values: the staircase of the input.

    It is the sum, over the stumps that ask about this column, of learning_rate x (the left
    value where value <= threshold, else the right value). Stumps about other columns add
    nothing here. Because each stump looks at one column only, for every row:
        predict(row) = init + (single-leaf stumps x rate) + sum over columns of
                       input_function(column, row[column])
    Example (the ten orders, rate 0.5, three stumps): at 50 km,
    0.5 x (-7.5) + 0.5 x (-3.5) + 0.5 x (-5.0) = -8.0 days.
    """
    x = np.asarray(values, dtype=float)
    total = np.zeros(len(x))
    for stump in model.stumps:
        parts = stump_parts(stump)
        if parts is None or parts[0] != column:
            continue
        # YOUR CODE (gap 4): two lines. Unpack parts into (column, threshold, left, right),
        # then add learning_rate x (left where x <= threshold, else right) to total
        # (np.where(condition, a, b) picks a where the condition is True, b elsewhere).
    return total


def main() -> None:
    """Run your boosting on the page's ten orders and on the shop (given)."""
    # 1. The page's ten made-up orders: distance (km) -> days of delivery.
    distance = np.array([50, 120, 200, 300, 450, 600, 800, 1100, 1500, 2200], dtype=float)
    days = np.array([3, 6, 9, 12, 15, 18, 19, 24, 20, 24], dtype=float)
    X10 = distance[:, None]
    model = Boosted(n_stumps=3, learning_rate=0.5).fit(X10, days)
    print(f"ten orders  start {model.init}, predictions {np.round(model.predict(X10), 3)}")
    print(f"            RMSE by stage {np.round(staged_rmse(model, X10, days), 3)}")
    print(f"            f_distance(50 km) = {input_function(model, 0, [50.0])[0]:+.3f}")
    print("            (page: start 15.0; 7.0 ... 19.875; RMSE 6.943 4.481 3.3 2.49; -8.000)")

    # 2. The shop: the days from purchase to arrival, orders with all three inputs known.
    import psycopg  # the PostgreSQL driver: imported here to recognize its errors

    from orbit.models.delivery.features import FEATURES
    from orbit.models.delivery.train import load_examples

    try:
        orders = load_examples()
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    when = orders["order_purchase_timestamp"]
    took = (orders["order_delivered_customer_date"] - when).dt.total_seconds() / 86_400
    known = orders[FEATURES].notna().all(axis=1)
    fit = (when < "2018-03-01") & known
    val = (when >= "2018-03-01") & (when < "2018-06-01") & known
    X, y = orders.loc[fit, FEATURES].to_numpy(float), took[fit].to_numpy()
    Xv, yv = orders.loc[val, FEATURES].to_numpy(float), took[val].to_numpy()
    model = Boosted(n_stumps=300, learning_rate=0.1).fit(X, y)
    fit_rmse, val_rmse = staged_rmse(model, X, y), staged_rmse(model, Xv, yv)
    print(f"the shop    {len(y):,} fit orders, {len(yv):,} validation orders (March to May)")
    for m in (0, 1, 10, 100, 300):
        print(f"  {m:>3} stumps  RMSE fit {fit_rmse[m]:.3f}  validation {val_rmse[m]:.3f}")
    grid = [50, 200, 500, 1000, 2000]
    shape = input_function(model, 0, grid)
    print("  the distance staircase: " + ", ".join(f"{g} km {s:+.2f}" for g, s in zip(grid, shape)))


if __name__ == "__main__":
    main()
