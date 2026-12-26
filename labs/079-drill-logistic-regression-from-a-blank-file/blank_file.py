"""The model answer of 'Drill: logistic regression from a blank file', checked and timed.

Run (from the project folder, ~/orbit):

    uv run python labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py

It takes about 20 seconds. Parts 1 to 4 need nothing but NumPy and scikit-learn; parts 5 and 6
read the shop's database (only read: nothing is written) and are skipped, with a message, when
the database container is not running. No graphics card.

The model answer is written out in full below, exactly as on the page (Answers: practice), so
that this script works before you fill your blank file. Your blank file is
gym/079-drill-logistic-regression-from-a-blank-file/task.py; this script never reads it.

What the script does:
    1. Trains the model answer on 200 made-up rows and compares it with scikit-learn's
       LogisticRegression, with the penalty switched off (alpha=0) and with an L2 price; times
       both (median of 7).
    2. Runs the tests an interviewer wants to hear: the gradient check, the four orders worked
       out by hand, data that a line separates perfectly, and data with only one class.
    3. Times the gradient written as a loop over the rows against the vectorized line.
    4. Plants the five classic bugs in copies of the answer, one at a time, and prints the
       symptom each one shows: what you would see on your screen in the interview.
    5. Compares four stopping rules on the late-delivery orders (needs the database).
    6. Trains the model answer on the late-delivery orders, next to scikit-learn (needs the
       database).

Words used below:
    score          X w + b: one number per row
    sigmoid        σ(z) = 1 ÷ (1 + e^(−z)): a score into a probability between 0 and 1
    log loss       the average of −[y ln p + (1 − y) ln(1 − p)]: how wrong the probabilities are
    gradient       the slopes of the loss, one per weight and one for the bias
    L2 price       l2 × (the sum of the squared weights), added to the loss; the bias is free
    alpha          scikit-learn's price: its LogisticRegression adds 0.5 × alpha ÷ n × the sum
                   of the squared weights (version 1.10, read from help()), and uses alpha=1.0
                   by default. alpha=0 is no price; alpha = 2 × n × l2 is our price.
    gradient check the gradient formula compared with the slopes measured by nudging, by their
                   relative error |a − b| ÷ max(|a|, |b|)
    separable      a straight line puts every 1 on one side and every 0 on the other
    standardize    (value − training average) ÷ training spread, column by column
    median         the middle value of several timings after sorting them
    top 5%         the 930 exam orders with the highest probability of being late
"""

import warnings

import numpy as np
import psycopg
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression

from scratch.complexity.measure import time_call
from scratch.numbers.derivatives import gradient_check

# ============================================================ the model answer (as on the page)


def sigmoid(z):
    z = np.asarray(z, dtype=np.float64)
    e = np.exp(-np.abs(z))  # e^(−|z|): between 0 and 1, never overflows
    return np.where(z >= 0, 1 / (1 + e), e / (1 + e))  # the form that fits the sign


def log_loss(y, p):
    eps = np.finfo(np.float64).eps  # about 2.2e-16, the clip scikit-learn uses
    p = np.clip(p, eps, 1 - eps)  # never ln(0)
    return float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))


def loss_and_gradient(X, y, w, b, l2=0.0):
    n = len(y)
    p = sigmoid(X @ w + b)  # (n, d) @ (d,) + one number -> (n,)
    loss = log_loss(y, p) + l2 * np.sum(w**2)  # the price is on the weights, not the bias
    error = p - y  # (n,): probability minus truth
    grad_w = X.T @ error / n + 2 * l2 * w  # (d, n) @ (n,) -> (d,)
    grad_b = float(np.mean(error))  # the bias's column is all ones
    return loss, grad_w, grad_b


class LogisticRegression:
    def __init__(self, learning_rate=0.5, max_steps=10_000, tolerance=1e-6, l2=0.0):
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.l2 = l2

    def fit(self, X, y):
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64).ravel()  # a column (n, 1) or a list -> (n,)
        self.weights, self.bias = np.zeros(X.shape[1]), 0.0  # start: every p = 0.5
        self.steps, self.converged = 0, False
        while self.steps < self.max_steps:
            _, grad_w, grad_b = loss_and_gradient(X, y, self.weights, self.bias, self.l2)
            if np.sqrt(grad_w @ grad_w + grad_b**2) <= self.tolerance:
                self.converged = True  # flat enough: the bottom
                break
            self.weights = self.weights - self.learning_rate * grad_w  # minus: downhill
            self.bias = self.bias - self.learning_rate * grad_b
            self.steps += 1
        return self

    def predict_proba(self, X):
        return sigmoid(np.asarray(X, dtype=np.float64) @ self.weights + self.bias)

    def predict(self, X, threshold=0.5):
        return (self.predict_proba(X) > threshold).astype(int)


# ===================================================================================== helpers


def made_up_data(n=200, bias=-0.5, seed=79):
    """n rows of three inputs around 0 (spread about 1), labels drawn from a known model.

    The same recipe as the tests of the gym task: true weights (1.5, −2, 0.5) and the given
    true bias; each label is 1 with probability σ(true score).
    """
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, 3))
    y = (rng.random(n) < sigmoid(x @ np.array([1.5, -2.0, 0.5]) + bias)).astype(np.float64)
    return x, y


def scikit(x, y, alpha=0.0, tol=1e-10):
    """scikit-learn's LogisticRegression with the given price, its solver (lbfgs) run close to
    the bottom (tol, max_iter), so that the comparison tests our walk, not its stopping rule."""
    model = ScikitLogisticRegression(alpha=alpha, tol=tol, max_iter=10_000).fit(x, y)
    return model.coef_[0], float(model.intercept_[0])


def largest_difference(model, weights, bias):
    """The largest gap between our weights and bias and someone else's."""
    return float(max(np.max(np.abs(model.weights - weights)), abs(model.bias - bias)))


def packed(x, y, l2=0.0):
    """loss_and_gradient() as two functions of one vector v = (w₁, ..., w_d, b), the form
    gradient_check() of 'Slopes: the derivative' takes."""

    def loss(v):
        return loss_and_gradient(x, y, v[:-1], v[-1], l2)[0]

    def gradient(v):
        _, grad_w, grad_b = loss_and_gradient(x, y, v[:-1], v[-1], l2)
        return np.append(grad_w, grad_b)

    return loss, gradient


# ================================================================================= the parts


def part1_against_scikit_learn() -> None:
    print("1. The model answer against scikit-learn, 200 made-up rows, 3 inputs")
    x, y = made_up_data()
    print(f"   {int(y.sum())} of {len(y)} labels are 1")
    weights, bias = scikit(x, y)
    print(f"   scikit-learn, alpha=0:   weights {np.round(weights, 5).tolist()}, bias {bias:.5f}")
    for rate, tol in ((0.5, 1e-6), (1.0, 1e-6), (1.0, 1e-8)):
        model = LogisticRegression(learning_rate=rate, max_steps=20_000, tolerance=tol)
        model.fit(x, y)
        print(
            f"   ours, η = {rate}, tolerance {tol:.0e}: {model.steps:,} steps,"
            f" largest difference {largest_difference(model, weights, bias):.1e}"
        )
    l2 = 0.05
    priced = LogisticRegression(learning_rate=1.0, max_steps=20_000, tolerance=1e-8, l2=l2)
    priced.fit(x, y)
    w_l2, b_l2 = scikit(x, y, alpha=2 * len(y) * l2)
    print(
        f"   with l2 = {l2} (scikit-learn alpha = 2 × n × l2 = {2 * len(y) * l2:g}):"
        f" ours {np.round(priced.weights, 5).tolist()}, scikit-learn"
        f" {np.round(w_l2, 5).tolist()}; largest difference"
        f" {largest_difference(priced, w_l2, b_l2):.1e}"
    )
    ours = time_call(LogisticRegression(learning_rate=1.0).fit, x, y, repeats=7).median
    theirs = time_call(ScikitLogisticRegression(alpha=0.0).fit, x, y, repeats=7).median
    print(
        f"   time to train (median of 7): ours (η = 1, tolerance 1e-6) {ours * 1000:.1f} ms,"
        f" scikit-learn (alpha=0, default tol) {theirs * 1000:.1f} ms"
    )
    print()


def part2_tests() -> None:
    print("2. The tests an interviewer wants to hear")
    x, y = made_up_data(n=7, seed=3)
    for l2 in (0.0, 0.1):
        loss, gradient = packed(x, y, l2)
        check = gradient_check(loss, gradient, np.array([0.4, -0.7, 0.2, 0.3]))
        print(f"   gradient check, 7 rows, l2 = {l2}: relative error {check.relative_error:.1e}")
    x4, y4 = np.array([[0.5], [1.0], [1.5], [2.0]]), np.array([0.0, 1.0, 0.0, 1.0])
    loss, grad_w, grad_b = loss_and_gradient(x4, y4, np.array([0.0]), 0.0)
    print(
        f"   the four orders at w = 0, b = 0: loss {loss:.4f}, grad_w {grad_w.round(4).tolist()},"
        f" grad_b {grad_b:.4f}   (by hand: 0.6931, [-0.125], 0.0)"
    )
    rng = np.random.default_rng(79)
    xs = rng.normal(size=(40, 2))
    xs = xs[np.abs(xs.sum(axis=1)) > 0.3]  # leave a gap around the line x₁ + x₂ = 0
    ys = (xs.sum(axis=1) > 0).astype(np.float64)
    for steps in (100, 1_000, 10_000):
        model = LogisticRegression(learning_rate=1.0, max_steps=steps).fit(xs, ys)
        print(
            f"   separable, {len(ys)} rows, {steps:>6,} steps: converged {model.converged},"
            f" weights {np.round(model.weights, 2).tolist()},"
            f" training rows right {int((model.predict(xs) == ys).sum())} of {len(ys)}"
        )
    x1, _ = made_up_data(n=30)
    one = LogisticRegression(max_steps=1_000).fit(x1, np.ones(30))
    print(
        f"   one class (30 rows, all 1), 1,000 steps: converged {one.converged},"
        f" bias {one.bias:.2f}, smallest probability {one.predict_proba(x1).min():.4f}"
    )
    print()


def gradient_loop(X, y, w, b):
    """The same gradient as loss_and_gradient(), with a Python loop over the rows."""
    n, d = X.shape
    grad_w, grad_b = np.zeros(d), 0.0
    for i in range(n):  # every row, one at a time
        z = b
        for j in range(d):
            z += X[i, j] * w[j]
        error = float(sigmoid(z)) - y[i]
        for j in range(d):
            grad_w[j] += error * X[i, j] / n
        grad_b += error / n
    return grad_w, grad_b


def part3_loop_against_vectorized() -> None:
    print("3. The gradient as a loop over the rows against one vectorized line")
    x, y = made_up_data(n=10_000)
    w, b = np.array([0.4, -0.7, 0.2]), 0.3
    loop_w, loop_b = gradient_loop(x, y, w, b)
    _, vec_w, vec_b = loss_and_gradient(x, y, w, b)
    gap = max(np.max(np.abs(loop_w - vec_w)), abs(loop_b - vec_b))
    t_loop = time_call(gradient_loop, x, y, w, b, repeats=3).median
    t_vec = time_call(loss_and_gradient, x, y, w, b, repeats=20).median
    print(
        f"   10,000 rows, 3 inputs: loop {t_loop * 1000:.1f} ms, vectorized (with the loss)"
        f" {t_vec * 1000:.3f} ms, {t_loop / t_vec:,.0f} times faster; they agree to {gap:.1e}"
    )
    print()


def part4_bugs() -> None:
    print("4. Five classic bugs, planted one at a time, and the symptom of each")
    x, y = made_up_data(bias=-2.5)  # fewer 1s, like late orders: the bias matters
    weights, bias = scikit(x, y)
    right = LogisticRegression(learning_rate=1.0).fit(x, y)
    best_loss = loss_and_gradient(x, y, right.weights, right.bias)[0]
    print(
        f"   200 rows, {int(y.sum())} labels are 1 ({y.mean():.1%}); the right answer:"
        f" {right.steps} steps, loss {best_loss:.4f}, difference from scikit-learn"
        f" {largest_difference(right, weights, bias):.1e}"
    )

    # Bug 1, the sign: a step up the hill, w + η × gradient (or the error written y − p).
    w, b, losses = np.zeros(3), 0.0, []
    for step in range(1_001):
        loss, grad_w, grad_b = loss_and_gradient(x, y, w, b)
        if step in (0, 10, 100, 1_000):
            losses.append(f"{loss:.3f}")
        w, b = w + 1.0 * grad_w, b + 1.0 * grad_b
    print(f"   sign flipped: loss at steps 0, 10, 100, 1,000: {', '.join(losses)} (it grows)")

    # Bug 2, no bias: the score is X w only.
    w = np.zeros(3)
    for _ in range(10_000):
        p = sigmoid(x @ w)
        w = w - 1.0 * x.T @ (p - y) / len(y)
    p = sigmoid(x @ w)
    print(
        f"   no bias: loss {log_loss(y, p):.4f} instead of {best_loss:.4f}; average probability"
        f" {p.mean():.3f} for a share of 1s of {y.mean():.3f}; weights {np.round(w, 2).tolist()}"
        f" instead of {np.round(weights, 2).tolist()}"
    )

    # Bug 3, no ÷ n: the gradient is n times too big, so the step is n times too long.
    loss, gradient = packed(x, y)

    def gradient_times_n(v):
        return gradient(v) * len(y)

    check = gradient_check(loss, gradient_times_n, np.array([0.4, -0.7, 0.2, 0.3]))
    for rows, xb, yb in ((4, x[:4], y[:4]), (200, x, y)):
        w, b = np.zeros(3), 0.0
        seen = []
        for step in range(2_001):
            loss_now, grad_w, grad_b = loss_and_gradient(xb, yb, w, b)
            if step in (1_998, 1_999, 2_000):
                seen.append(f"{loss_now:.3f}")
            w, b = w - 0.5 * grad_w * rows, b - 0.5 * grad_b * rows
        print(f"   no ÷ n, η = 0.5, {rows} rows: loss at steps 1,998 to 2,000: {', '.join(seen)}")
    print(f"      gradient check: relative error {check.relative_error:.3f} (1 − 1 ÷ 200 = 0.995)")

    # Bug 4, ln of 0: the textbook sigmoid and log loss with no clip, on separable data.
    rng = np.random.default_rng(79)
    xs = rng.normal(size=(40, 2))
    xs = xs[np.abs(xs.sum(axis=1)) > 0.3]
    ys = (xs.sum(axis=1) > 0).astype(np.float64)
    w, b, first_nan, last_good, fired = np.zeros(2), 0.0, None, None, None
    previous = np.inf
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the naive formulas warn; we want to see the numbers
        for step in range(20_000):
            p = 1 / (1 + np.exp(-(xs @ w + b)))  # the textbook sigmoid
            naive = np.mean(-(ys * np.log(p) + (1 - ys) * np.log(1 - p)))  # no clip
            if np.isnan(naive) and first_nan is None:
                first_nan = step
            if first_nan is None:
                last_good = naive
            if fired is None and abs(previous - naive) <= 1e-9:
                fired = step  # the rule "stop when the loss changed by at most 1e-9"
            previous = naive
            w, b = w - 4.0 * xs.T @ (p - ys) / len(ys), b - 4.0 * np.mean(p - ys)
    clipped = log_loss(ys, sigmoid(xs @ w + b))
    print(
        f"   no clip, separable data, η = 4: the naive loss is nan from step {first_nan:,} on"
        f" (last number {last_good:.2e}); after 20,000 steps the clipped loss is {clipped:.2e}"
    )
    print(
        "      the rule 'stop when the loss changed by at most 1e-9' fired:"
        f" {f'at step {fired:,}' if fired is not None else 'never, in 20,000 steps'}"
    )

    # Bug 5, shapes: labels as a column (n, 1) next to probabilities of shape (n,).
    column = y.reshape(-1, 1)
    p = sigmoid(x @ right.weights + right.bias)
    print(
        f"   y of shape (200, 1): p − y has shape {(p - column).shape}; the loss at the right"
        f" weights reads {log_loss(column, p):.4f} instead of {log_loss(y, p):.4f}, without"
        " any error"
    )
    try:
        w = np.zeros(3)
        w = w - 1.0 * x.T @ (p - column) / len(y)
    except ValueError as error:
        print(f"      and the step w − η × grad_w crashes: {error}")
    n = 77_867
    print(
        f"      for the {n:,} training orders, p − y would hold {n * n:,} numbers:"
        f" {n * n * 8 / 1e9:.1f} GB of float64"
    )
    print()


def load_shop():
    """The late-delivery orders, their three inputs (holes filled with training medians), the
    split by time, all standardized with the training averages and spreads."""
    from orbit.models.delivery.data import LABEL, load_orders
    from orbit.models.delivery.features import FEATURES, add_features, load_features
    from orbit.models.delivery.split import TIME_COLUMN, split_by_time

    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    x_train = train[FEATURES].to_numpy(dtype=np.float64)
    x_test = test[FEATURES].to_numpy(dtype=np.float64)
    medians = np.nanmedian(x_train, axis=0)  # SimpleImputer(strategy="median"), by hand
    x_train = np.where(np.isnan(x_train), medians, x_train)
    x_test = np.where(np.isnan(x_test), medians, x_test)
    mean, spread = x_train.mean(axis=0), x_train.std(axis=0)  # training numbers only
    return (
        train,
        test,
        (x_train - mean) / spread,
        (x_test - mean) / spread,
        train[LABEL].to_numpy(dtype=np.float64),
        test[LABEL].to_numpy(dtype=np.float64),
        train[TIME_COLUMN].to_numpy(),
    )


def walk(x, y, rate, max_steps, stop, x_val=None, y_val=None, patience=20, min_delta=1e-7):
    """Gradient descent with one of four stopping rules; returns (w, b, steps).

    stop = "gradient"  the length of the gradient is at most 1e-6 (the model answer's rule)
           "loss"      the training loss changed by at most 1e-9 in one step
           "steps"     never stop early: exactly max_steps steps
           "early"     early stopping: after each step, the loss on the validation rows; stop
                       when it has not improved by more than min_delta for `patience` steps,
                       and keep the best weights. (Without min_delta, the step at which a very
                       flat validation loss is lowest can change from run to run with the
                       last digits of the sums.)
    """
    w, b = np.zeros(x.shape[1]), 0.0
    best = (np.inf, w, b, 0)
    previous = np.inf
    for step in range(max_steps):
        loss, grad_w, grad_b = loss_and_gradient(x, y, w, b)
        if stop == "gradient" and np.sqrt(grad_w @ grad_w + grad_b**2) <= 1e-6:
            return w, b, step
        if stop == "loss" and abs(previous - loss) <= 1e-9:
            return w, b, step
        previous = loss
        if stop == "early":
            val = log_loss(y_val, sigmoid(x_val @ w + b))
            if val < best[0] - min_delta:
                best = (val, w, b, step)
            elif step - best[3] >= patience:
                return best[1], best[2], best[3]
        w, b = w - rate * grad_w, b - rate * grad_b
    return w, b, max_steps


def part5_stopping_rules(shop) -> None:
    from orbit.models.delivery.train import TOP_SHARE, caught_in_top

    print("5. Four stopping rules on the late-delivery orders (standardized inputs, η = 4)")
    _, test, x_train, x_test, y_train, y_test, times = shop
    order = np.argsort(times, kind="stable")  # oldest first
    cut = int(0.8 * len(order))
    fit_rows, val_rows = order[:cut], order[cut:]  # the newest fifth of training: validation
    print(
        f"   early stopping trains on the oldest {len(fit_rows):,} training orders and watches"
        f" the newest {len(val_rows):,} ({y_train[val_rows].mean():.2%} late)"
    )
    rules = (
        ("gradient length at most 1e-6", "gradient", None),
        ("loss change at most 1e-9", "loss", None),
        ("fixed 20 steps", "steps", 20),
        ("early stopping, patience 20", "early", None),
    )
    for name, stop, steps in rules:
        if stop == "early":
            w, b, used = walk(
                x_train[fit_rows], y_train[fit_rows], 4.0, 10_000, stop,
                x_train[val_rows], y_train[val_rows],
            )  # fmt: skip
        else:
            w, b, used = walk(x_train, y_train, 4.0, steps or 10_000, stop)
        p = sigmoid(x_test @ w + b)
        _, caught = caught_in_top(test["late"], p, TOP_SHARE)
        print(
            f"   {name:30s} {used:>5} steps  test log loss {log_loss(y_test, p):.6f}"
            f"  top 5%: {caught} late  scaled weights {np.round(np.append(b, w), 4).tolist()}"
        )
    print()


def part6_shop(shop) -> None:
    from orbit.models.delivery.train import TOP_SHARE, caught_in_top

    print("6. The model answer on the late-delivery orders, next to scikit-learn (alpha=0)")
    _, test, x_train, x_test, y_train, y_test, _ = shop
    weights, bias = scikit(x_train, y_train)
    for rate in (0.5, 4.0):
        model = LogisticRegression(learning_rate=rate).fit(x_train, y_train)
        p = model.predict_proba(x_test)
        _, caught = caught_in_top(test["late"], p, TOP_SHARE)
        print(
            f"   ours, η = {rate}: {model.steps} steps, largest difference from scikit-learn"
            f" {largest_difference(model, weights, bias):.1e}, test log loss"
            f" {log_loss(y_test, p):.6f}, top 5%: {caught} of {int(y_test.sum())} late"
        )
    ours = time_call(LogisticRegression(learning_rate=4.0).fit, x_train, y_train, repeats=5)
    theirs = time_call(ScikitLogisticRegression(alpha=0.0).fit, x_train, y_train, repeats=5)
    print(
        f"   time to train (median of 5): ours (η = 4) {ours.median * 1000:.0f} ms,"
        f" scikit-learn {theirs.median * 1000:.0f} ms"
    )


def main() -> None:
    part1_against_scikit_learn()
    part2_tests()
    part3_loop_against_vectorized()
    part4_bugs()
    try:
        shop = load_shop()
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"5-6. skipped: the shop's database could not be read ({type(error).__name__})")
        return
    part5_stopping_rules(shop)
    part6_shop(shop)


if __name__ == "__main__":
    main()
