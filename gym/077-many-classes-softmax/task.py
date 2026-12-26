"""Your task for 'Many classes: softmax': turn scores into probabilities for many classes.

Fill in the three places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/077-many-classes-softmax

The tests say which function is still wrong. When all of them pass, run your functions on
the page's examples (no database needed, about 2 seconds):

    uv run python gym/077-many-classes-softmax/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/linear/softmax.py.

What this file does:
    1. softmax() turns each row of scores into probabilities, safely for huge scores. (gap 1)
    2. cross_entropy() says how wrong the scores are, straight from the scores.     (gap 2)
    3. cross_entropy_gradient() gives the slopes: Xᵀ (P − Y) ÷ n.                    (gap 3)
    4. one_hot(), fit(), predict_proba(), predict() and main() are given.

Words used below:
    class            one of the possible answers (a product category); K classes
    score (logit)    one number per class, any size; a row of K scores is z
    softmax          e^(z_k) ÷ (e^(z_1) + ... + e^(z_K)): K probabilities adding up to 1
    max trick        subtract the row's largest score first: the answer does not change, and
                     every e^ is then between 0 and 1, so nothing overflows
    log-sum-exp      ln(e^(z_1) + ... + e^(z_K)) = m + ln(Σ e^(z_k − m)), m = the largest score
    cross-entropy    the average over the rows of −ln(probability of the right class)
                     = the average of log-sum-exp(z) − z_right
    label            the right class of a row, as a number 0, 1, ..., K − 1
    one-hot          a row of K zeros with a 1 at the right class; Y is the table of them
    X, xb, W         the inputs with a column of ones in front (n rows, d + 1 columns), and
                     one column of weights per class ((d + 1) × K); the scores are X W
    gradient         the list of slopes of the cross-entropy, one per weight; it points uphill
    axis=1           along each row (across the classes); keepdims=True keeps the result as
                     a column, so that it lines up with the table ('Broadcasting: math
                     without loops')
"""

import numpy as np

from scratch.linear.linear_regression_gd import Standardizer


def add_bias_column(x: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of a table of inputs (given)."""
    return np.column_stack([np.ones(len(x)), x])


def one_hot(labels, n_classes: int) -> np.ndarray:
    """Rows of zeros with a single 1 at each label (given). one_hot([2, 0], 3) = [[0,0,1],[1,0,0]]."""
    table = np.zeros((len(labels), n_classes))
    table[np.arange(len(labels)), labels] = 1.0
    return table


def softmax(z) -> np.ndarray:
    """Each row of scores z (n × K) turned into probabilities, safe for any scores.

    Example: [[2, 1, 0.1]] gives [[0.659, 0.242, 0.099]]; [[1000, 1001, 1002]] gives
    [[0.090, 0.245, 0.665]], the same as [[0, 1, 2]].
    """
    z = np.asarray(z, dtype=np.float64)
    # YOUR CODE (gap 1, two or three lines): subtract each row's largest score,
    # z.max(axis=1, keepdims=True); take np.exp of the result; divide by its sum along
    # axis=1, again with keepdims=True.
    return np.full(z.shape, 1.0 / z.shape[1])


def cross_entropy(z, labels) -> float:
    """The average of −ln(probability of the right class), computed from the scores.

    Example: z = [[2, 1, 0.1]], labels = [0]: ln(e^2 + e^1 + e^0.1) − 2 = 2.4170 − 2 = 0.4170.
    Must stay finite for z = [[0, −800]], labels = [1]: the answer is 800.
    """
    z = np.asarray(z, dtype=np.float64)
    labels = np.asarray(labels)
    right = z[np.arange(len(labels)), labels]  # the score of the right class, one per row
    # YOUR CODE (gap 2, two or three lines): m = the largest score of each row (keepdims);
    # log-sum-exp = m + ln(sum of e^(z − m) along axis=1, keepdims); then return the mean of
    # (log-sum-exp − right) as a float. Careful: log-sum-exp is a column (n, 1) and right a
    # list (n,): flatten one of them (.ravel()) before subtracting.
    return float(np.log(z.shape[1])) + 0.0 * float(right.sum())


def cross_entropy_gradient(xb: np.ndarray, labels, w: np.ndarray) -> np.ndarray:
    """The gradient of the cross-entropy at W: Xᵀ (P − Y) ÷ n, a table of the shape of W.

    Example: one row xb = [[1, 2]] (a 1 for the bias and one input of 2), three classes,
    W = 0: P = (1/3, 1/3, 1/3); with the right class 0, P − Y = (−2/3, 1/3, 1/3), and the
    gradient is [[−0.667, 0.333, 0.333], [−1.333, 0.667, 0.667]].
    """
    # YOUR CODE (gap 3, two lines): P = softmax(xb @ w); Y = one_hot(labels, w.shape[1]);
    # return xb.T @ (P - Y) / len(labels).
    return np.zeros_like(w)


def cross_entropy_of_weights(xb: np.ndarray, labels, w: np.ndarray) -> float:
    """The cross-entropy of the weights W on the rows xb (given)."""
    return cross_entropy(xb @ w, labels)


def fit(x, labels, n_classes: int, learning_rate=4.0, max_steps=10_000, tolerance=1e-6):
    """Learn W ((d + 1) × K) by gradient descent on standardized inputs (given).

    Returns (scaler, w, steps): the Standardizer of the training rows, the weights on the
    scaled inputs (biases in row 0), and the number of steps taken.
    """
    x = np.asarray(x, dtype=np.float64)
    scaler = Standardizer().fit(x)  # averages and spreads of the training rows
    xb = add_bias_column(scaler.transform(x))
    w = np.zeros((xb.shape[1], n_classes))  # start: every class equally likely, 1 ÷ K
    steps = 0
    for steps in range(max_steps + 1):
        gradient = cross_entropy_gradient(xb, labels, w)
        if np.sqrt(np.sum(gradient**2)) <= tolerance:  # flat ground: the bottom
            break
        if steps == max_steps:  # out of steps
            break
        w = w - learning_rate * gradient  # the step of gradient descent
    return scaler, w, steps


def predict_proba(scaler: Standardizer, w: np.ndarray, x) -> np.ndarray:
    """The probability of every class for each row of x (given)."""
    return softmax(add_bias_column(scaler.transform(np.asarray(x, dtype=np.float64))) @ w)


def predict(scaler: Standardizer, w: np.ndarray, x) -> np.ndarray:
    """The class with the highest probability for each row (given)."""
    return np.argmax(predict_proba(scaler, w, x), axis=1)


def main() -> None:
    """Run your functions on the page's examples (given)."""
    z = np.array([[2.0, 1.0, 0.1]])
    print(
        f"softmax(2, 1, 0.1)       {np.round(softmax(z)[0], 4).tolist()}  (page: [0.659, 0.2424, 0.0986])"
    )
    big = np.array([[1000.0, 1001.0, 1002.0]])
    print(
        f"softmax(1000, 1001, 1002) {np.round(softmax(big)[0], 4).tolist()}  (page: [0.09, 0.2447, 0.6652])"
    )
    print(f"cross-entropy, right class 0: {cross_entropy(z, [0]):.4f}  (page: 0.4170)")
    print(
        f"cross-entropy of (0, -800), right class 1: {cross_entropy([[0.0, -800.0]], [1]):.1f}  (page: 800.0)"
    )
    g = cross_entropy_gradient(np.array([[1.0, 2.0]]), [0], np.zeros((2, 3)))
    print(f"gradient of one row at W = 0: {np.round(g, 3).tolist()}")

    # Two classes: the four orders of 'Logistic regression by hand' (thousands of km, late?).
    x4 = np.array([[0.5], [1.0], [1.5], [2.0]])
    scaler, w, steps = fit(x4, np.array([0, 1, 0, 1]), n_classes=2)
    p_late = predict_proba(scaler, w, x4)[:, 1]
    print(
        f"four orders, 2 classes: {steps} steps, probabilities of late {np.round(p_late, 4).tolist()}"
        "  (page: [0.2039, 0.3884, 0.6116, 0.7961], the same as the sigmoid model)"
    )

    # Three made-up classes on one input: small (0), medium (1) and large (2) parcels.
    rng = np.random.default_rng(77)
    sizes = np.concatenate([rng.normal(10, 4, 100), rng.normal(25, 4, 100), rng.normal(40, 4, 100)])
    labels = np.repeat([0, 1, 2], 100)
    scaler, w, steps = fit(sizes.reshape(-1, 1), labels, n_classes=3)
    accuracy = np.mean(predict(scaler, w, sizes.reshape(-1, 1)) == labels)
    print(f"three made-up classes: {steps} steps, training accuracy {accuracy:.2%}")


if __name__ == "__main__":
    main()
