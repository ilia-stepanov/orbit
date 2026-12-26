"""Your task for 'Logistic regression by hand': predict yes or no, will this order be late?

Fill in the four places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/073-logistic-regression-by-hand

The tests say which function is still wrong. When all of them pass, run your model on the
page's four orders and on the late-delivery data of the shop (this part needs the database
container; without it, the script says so and stops after the four orders):

    uv run python gym/073-logistic-regression-by-hand/task.py

That takes about 5 seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/linear/logistic_regression.py.

What this file does:
    1. sigmoid() squeezes a score into a probability, safely for huge scores.   (gap 1)
    2. log_loss() says how wrong the probabilities are, with the clip.          (gap 2)
    3. log_loss_gradient() gives the slopes: Xᵀ (p − y) ÷ n.                    (gap 3)
    4. fit() standardizes the inputs and walks downhill; you write the step.    (gap 4)
    5. predict_proba(), predict() and main() are given.

Words used below:
    input, label     a column the model reads (distance, weight, promised days), and the
                     answer of a row: 1 = late, 0 = on time
    score (z)        bias + weight 1 × input 1 + ...: any number
    probability (p)  sigmoid(score), between 0 and 1: how likely "late" is
    X, xb            the inputs with a column of ones in front: n rows, d + 1 columns
    w                (bias, weight 1, weight 2, ...): the numbers being learned
    log loss         the average of −[y ln p + (1 − y) ln(1 − p)]
    gradient         the list of slopes of the log loss, one per number of w; it points uphill
    learning rate    η: each step moves w by −η × gradient
    clip             np.clip(p, low, high) replaces numbers below low by low, above high by high
    standardize      (value − column average) ÷ column spread, learned on the training rows
"""

import numpy as np

from scratch.linear.linear_regression_gd import Standardizer

EPSILON = float(np.finfo(np.float64).eps)  # about 2.2e-16: the clip of the log loss


def add_bias_column(x: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of a table of inputs (given)."""
    return np.column_stack([np.ones(len(x)), x])


def sigmoid(z):
    """1 ÷ (1 + e^(−z)) for every number of z, without overflow for huge scores.

    Example: sigmoid(0) = 0.5, sigmoid(2) = 0.881, sigmoid(−2) = 0.119, sigmoid(−1000) = 0.
    """
    z = np.asarray(z, dtype=np.float64)
    # YOUR CODE (gap 1, two lines): compute small = e^(−|z|) with np.exp(-np.abs(z)), which
    # never overflows; then return np.where(z >= 0, 1 / (1 + small), small / (1 + small)).
    return np.full(z.shape, 0.5)


def log_loss(y, p) -> float:
    """The average of −[y ln p + (1 − y) ln(1 − p)], with p clipped into [EPSILON, 1 − EPSILON].

    Example: y = [1], p = [0.8]: −ln(0.8) = 0.223. y = [0], p = [0.8]: −ln(0.2) = 1.609.
    """
    y = np.asarray(y, dtype=np.float64)
    p = np.asarray(p, dtype=np.float64)
    # YOUR CODE (gap 2, two lines): clip p with np.clip(p, EPSILON, 1 - EPSILON), then return
    # the mean of -(y * np.log(p) + (1 - y) * np.log(1 - p)) as a float.
    return 0.0


def log_loss_gradient(xb: np.ndarray, y: np.ndarray, w: np.ndarray) -> np.ndarray:
    """The gradient of the log loss at w: Xᵀ (p − y) ÷ n, one slope per number of w.

    Example: xb = [[1, 0.5], [1, 1], [1, 1.5], [1, 2]], y = [0, 1, 0, 1], w = (0, 0): every
    p is 0.5, p − y = (0.5, −0.5, 0.5, −0.5), Xᵀ (p − y) = (0, −0.5), ÷ 4 = (0, −0.125).
    """
    # YOUR CODE (gap 3, one or two lines): p = sigmoid(xb @ w), then return
    # xb.T @ (p - y) / len(y).
    return np.zeros(len(w))


def log_loss_of_weights(xb: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    """The log loss of the weights w on the rows xb (given)."""
    return log_loss(y, sigmoid(xb @ w))


def fit(x, y, learning_rate=4.0, max_steps=10_000, tolerance=1e-6):
    """Learn (bias, weights) by gradient descent on standardized inputs.

    Returns (bias, weights, steps): the bias and weights in the original units of x, and the
    number of steps taken. The loop is given except the step itself.
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    scaler = Standardizer().fit(x)  # averages and spreads of the training rows
    xb = add_bias_column(scaler.transform(x))
    w = np.zeros(xb.shape[1])  # start: bias 0, weights 0, every probability 0.5
    steps = 0
    for steps in range(max_steps + 1):
        gradient = log_loss_gradient(xb, y, w)
        if np.sqrt(np.sum(gradient**2)) <= tolerance:  # flat ground: the bottom
            break
        if steps == max_steps:  # out of steps
            break
        # YOUR CODE (gap 4, one line, in place of the next line): the step of gradient
        # descent, w minus the learning rate times the gradient.
        w = w + 0.0 * gradient  # a placeholder: it never moves
    bias, weights = scaler.to_original_units(float(w[0]), w[1:])  # back to km, kg, days
    return bias, weights, steps


def predict_proba(bias: float, weights: np.ndarray, x) -> np.ndarray:
    """The probability of "late" for each row of x (given)."""
    return sigmoid(bias + np.asarray(x, dtype=np.float64) @ weights)


def predict(bias: float, weights: np.ndarray, x, threshold: float = 0.5) -> np.ndarray:
    """1 where the probability is above the threshold, 0 elsewhere (given)."""
    return (predict_proba(bias, weights, x) > threshold).astype(int)


def main() -> None:
    """Run your model on the four orders and on the shop (given)."""
    # 1. The page's four orders: thousands of km, late or not.
    x = np.array([[0.5], [1.0], [1.5], [2.0]])
    y = np.array([0.0, 1.0, 0.0, 1.0])
    g = log_loss_gradient(add_bias_column(x), y, np.zeros(2))
    print(f"four orders: gradient at (0, 0) {np.round(g, 4).tolist()}  (page: [0.0, -0.125])")
    bias, weights, steps = fit(x, y)
    print(
        f"             bias {bias:.4f}, weight {weights[0]:.4f} after {steps} steps"
        f"  (page: -2.2705, 1.8164); boundary at {-bias / weights[0]:.3f} thousand km"
    )

    # 2. The shop: the three inputs of the first model, split by time.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.data import LABEL, load_orders
    from orbit.models.delivery.features import FEATURES, add_features, load_features
    from orbit.models.delivery.split import split_by_time
    from orbit.models.delivery.train import caught_in_top

    try:
        orders = add_features(load_orders(), load_features())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    train, test = split_by_time(orders)
    x_train = train[FEATURES].to_numpy(dtype=np.float64)
    x_test = test[FEATURES].to_numpy(dtype=np.float64)
    medians = np.nanmedian(x_train, axis=0)  # fill the holes with the training medians
    x_train = np.where(np.isnan(x_train), medians, x_train)
    x_test = np.where(np.isnan(x_test), medians, x_test)
    y_train = train[LABEL].to_numpy(dtype=np.float64)
    y_test = test[LABEL].to_numpy(dtype=np.float64)

    bias, weights, steps = fit(x_train, y_train)
    p_test = predict_proba(bias, weights, x_test)
    flagged, caught = caught_in_top(test[LABEL], p_test, 0.05)
    print(
        f"shop: {steps} steps; score = {bias:.4f} {weights[0]:+.6f} × km"
        f" {weights[1]:+.5f} × kg {weights[2]:+.5f} × days"
    )
    print(
        f"      test log loss {log_loss(y_test, p_test):.4f}, riskiest 5%: {caught} late of"
        f" {flagged}, called late at 0.5: {int(predict(bias, weights, x_test).sum())}"
    )
    print("      (page: 95 steps; -1.7721 +0.000846 +0.01764 -0.05513; 0.1689, 76 of 930, 3)")


if __name__ == "__main__":
    main()
