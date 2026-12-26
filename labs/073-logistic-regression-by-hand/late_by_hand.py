"""The late-delivery model of 'The first model, end to end', written by hand: our logistic
regression next to scikit-learn's, on the same orders, the same three inputs and the same exam.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/073-logistic-regression-by-hand/late_by_hand.py

It takes about 40 seconds. Part 0 needs no database; parts 2 to 6 read the shop's database
(only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/linear/logistic_regression.py (sigmoid, log loss, its
gradient, the model), src/scratch/numbers/ (the gradient check and the descent loop) and
src/orbit/models/delivery/ (the orders, the three inputs, the split, the top-5% count), not
your gym task.

What the script does:
    0. The page's four made-up orders: probabilities, log loss and gradient at two guesses,
       the gradient checked by nudging, the trained model next to scikit-learn's, and its
       decision boundary.
    1. Safety: the sigmoid and the log loss written naively, next to ours, on scores of
       ±1,000 and on probabilities that round to exactly 1.
    2. Loads the delivered orders with the three inputs of the first model, splits them by
       time (1 June 2018), and fills the holes with the training medians, as its pipeline does.
    3. Checks the gradient formula on the shop against nudging, and times one gradient.
    4. Trains our model with several learning rates and counts the steps.
    5. Our model (η = 4) next to scikit-learn's LogisticRegression with the penalty switched
       off (alpha=0) and next to the first model of phase 02 (scikit-learn's defaults, with a
       small penalty): weights, log loss, the late orders among the riskiest 5% of the exam,
       and the time to train (median of 5).
    6. The decision boundary of a model with two inputs, distance and promised days: a table
       and a text sketch.
    7. Four made-up orders that a line separates perfectly: the weights never stop growing.

Words used below:
    label          late = 1 if the order arrived after the promised day, 0 if not
    input          a column the model reads: distance_km, weight_kg, promised_days
    score          bias + weights · inputs, any number; the probability is sigmoid(score)
    sigmoid        1 ÷ (1 + e^(−score)): squeezes any score into a number between 0 and 1
    log loss       the average of −ln(probability given to what really happened)
    gradient       the list of slopes of the log loss, one per weight: Xᵀ (p − y) ÷ n
    learning rate  η (eta): every step moves the weights by −η × gradient
    standardize    (value − training average) ÷ training spread, column by column
    scaled weight  a weight per spread of its input (learned on standardized inputs); the
                   original weight is per km, per kg, per day
    top 5%         the 930 exam orders with the highest probability of being late
    decision boundary  the inputs at which the probability equals the threshold
    median         the middle value of several timings after sorting them
"""

import warnings

import numpy as np
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import TOP_SHARE, build_pipeline, caught_in_top
from scratch.complexity.measure import time_call
from scratch.linear.linear_regression import add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning, steepness
from scratch.linear.logistic_regression import (
    LogisticRegression,
    log_loss,
    log_loss_gradient,
    log_loss_of_weights,
    sigmoid,
)
from scratch.numbers.derivatives import gradient_check

# Some walks below run out of steps on purpose; the tables say why each one stopped.
warnings.simplefilter("ignore", NotConvergedWarning)

# The page's four made-up orders: distance in thousands of km, and late (1) or not (0).
X4 = np.array([[0.5], [1.0], [1.5], [2.0]])
Y4 = np.array([0.0, 1.0, 0.0, 1.0])


def reference(x, y, tol=1e-10):
    """scikit-learn's plain logistic regression: standardized inputs, penalty switched off.

    alpha=0 switches the penalty off (scikit-learn 1.10; the older way, C=np.inf, is
    deprecated). tol and max_iter ask its solver (lbfgs) to stop only very close to the
    bottom, so that the comparison tests our walk, not its stopping rule.
    Out: (bias, weights) in the original units, the scaled bias and weights, the pipeline.
    """
    pipe = make_pipeline(
        StandardScaler(), ScikitLogisticRegression(alpha=0.0, tol=tol, max_iter=10_000)
    )
    pipe.fit(x, y)
    scaler, model = pipe[0], pipe[1]
    weights = model.coef_[0] / scaler.scale_  # per spread -> per unit of the input
    bias = model.intercept_[0] - float(np.sum(weights * scaler.mean_))
    return bias, weights, model.intercept_[0], model.coef_[0], pipe


def part0_four_orders() -> None:
    print("0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1")
    xb = add_bias_column(X4)
    for w in (np.array([0.0, 0.0]), np.array([-1.0, 1.0])):
        p = sigmoid(xb @ w)
        print(
            f"   at bias {w[0]:+.0f}, weight {w[1]:+.0f}: probabilities {np.round(p, 4).tolist()},"
            f" log loss {log_loss_of_weights(xb, Y4, w):.4f},"
            f" gradient {np.round(log_loss_gradient(xb, Y4, w), 4).tolist()}"
        )
        check = gradient_check(
            lambda v: log_loss_of_weights(xb, Y4, v), lambda v: log_loss_gradient(xb, Y4, v), w
        )
        print(f"      nudging agrees: relative error {check.relative_error:.1e} (ok: {check.ok})")
    model = LogisticRegression(learning_rate=4.0).fit(X4, Y4)
    bias, weights, *_ = reference(X4, Y4)
    print(
        f"   ours (η = 4): {model.steps} steps ({model.stopped_because}), bias {model.bias:.4f},"
        f" weight {model.weights[0]:.4f}; scikit-learn (alpha=0): bias {bias:.4f},"
        f" weight {weights[0]:.4f}"
    )
    p = model.predict_proba(X4)
    print(
        f"   probabilities {np.round(p, 4).tolist()}, log loss {log_loss(Y4, p):.4f};"
        f" boundary at {-model.bias / model.weights[0]:.4f} thousand km"
    )
    print()


def part1_safety() -> None:
    print("1. Safety: naive formulas against ours")
    scores = np.array([-1000.0, -40.0, 0.0, 40.0, 1000.0])
    with np.errstate(all="warn"), warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        naive_a = 1.0 / (1.0 + np.exp(-scores))  # the formula as written
        naive_b = np.exp(scores) / (1.0 + np.exp(scores))  # the other way round
    print(f"   scores                 {scores.tolist()}")
    print(f"   1 / (1 + e^-z)         {naive_a.tolist()}")
    print(f"   e^z / (1 + e^z)        {naive_b.tolist()}")
    print(f"   ours                   {sigmoid(scores).tolist()}")
    print(f"   warnings from the two naive lines: {sorted({str(w.message) for w in caught})}")
    print(f"   sigmoid(36) = {sigmoid(36.0)!r}, sigmoid(37) = {sigmoid(37.0)!r}")
    y = np.array([1.0, 0.0])
    p = sigmoid(np.array([40.0, -3.0]))  # a sure, right "late", and an order on time
    with np.errstate(all="ignore"):
        naive_loss = np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p)))
    print(f"   labels [1, 0], probabilities {p.tolist()}")
    print(f"   naive log loss {naive_loss}, ours (clipped) {log_loss(y, p):.6f}")
    print()


def load_shop():
    """The orders, the three inputs, the split, and the holes filled with training medians."""
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)
    x_train = train[FEATURES].to_numpy(dtype=np.float64)
    x_test = test[FEATURES].to_numpy(dtype=np.float64)
    medians = np.nanmedian(x_train, axis=0)  # SimpleImputer(strategy="median"), by hand
    x_train = np.where(np.isnan(x_train), medians, x_train)
    x_test = np.where(np.isnan(x_test), medians, x_test)
    return train, test, x_train, x_test, medians


def main() -> None:
    part0_four_orders()
    part1_safety()

    print("2. The data: the first model's orders, inputs and split")
    train, test, x_train, x_test, medians = load_shop()
    y_train = train[LABEL].to_numpy(dtype=np.float64)
    y_test = test[LABEL].to_numpy(dtype=np.float64)
    print(
        f"   training {len(y_train):,} orders, {int(y_train.sum()):,} late ({y_train.mean():.2%});"
        f" test {len(y_test):,}, {int(y_test.sum())} late ({y_test.mean():.2%})"
    )
    print(f"   holes filled with the training medians {np.round(medians, 2).tolist()}")
    scaled = (x_train - x_train.mean(0)) / x_train.std(0)
    xb = add_bias_column(scaled)
    steepest, flattest = steepness(xb)
    print(f"   standardized inputs: steepest {steepest:.4f}, flattest {flattest:.4f}")
    print()

    print("3. The gradient Xᵀ (p − y) ÷ n on 77,867 orders (standardized inputs)")
    for w in (np.zeros(4), np.array([-2.0, 0.5, 0.1, -0.4])):
        check = gradient_check(
            lambda v: log_loss_of_weights(xb, y_train, v),
            lambda v: log_loss_gradient(xb, y_train, v),
            w,
        )
        print(
            f"   at w = {w.tolist()}: formula {np.round(check.formula, 5).tolist()},"
            f" nudging: relative error {check.relative_error:.1e} (ok: {check.ok})"
        )
    t = time_call(log_loss_gradient, xb, y_train, np.zeros(4), repeats=20).median
    print(f"   one gradient: {t * 1000:.2f} ms (median of 20)")
    print()

    print("4. Learning rates (at most 2,000 steps each, tolerance 1e-6; the best bias is -2.597)")
    print(
        f"   limit at the start, where every probability is 0.5: 8 / steepest = {8 / steepest:.2f}"
    )
    for rate in (0.5, 1.0, 2.0, 4.0, 8.0, 12.0, 16.0):
        model = LogisticRegression(learning_rate=rate, max_steps=2_000).fit(x_train, y_train)
        print(
            f"   η = {rate:<5} {model.steps:>5,} steps, stopped: {model.stopped_because:<9}"
            f" training log loss {model.descent.loss:.6f};"
            f" bias after the first step {model.descent.path[1].point[0]:+.3f}"
        )
    print()

    print("5. Ours (η = 4) against scikit-learn")
    ours = LogisticRegression(learning_rate=4.0).fit(x_train, y_train)
    tight = LogisticRegression(learning_rate=4.0, tolerance=1e-9).fit(x_train, y_train)
    sk_bias, sk_weights, sk_scaled_bias, sk_scaled, sk_pipe = reference(x_train, y_train)
    first = build_pipeline().fit(train[FEATURES], train[LABEL])  # phase 02: the defaults
    first_model, first_scaler = first[-1], first[1]  # the model and the StandardScaler
    first_weights = first_model.coef_[0] / first_scaler.scale_
    first_bias = first_model.intercept_[0] - float(np.sum(first_weights * first_scaler.mean_))
    print(
        f"   ours: {ours.steps} steps ({ours.stopped_because}); with tolerance 1e-9: {tight.steps};"
        f" scikit-learn's solver (lbfgs, tol 1e-10): {sk_pipe[1].n_iter_[0]} rounds"
    )
    rows = [
        ("ours, tolerance 1e-6", ours.descent.point, ours.bias, ours.weights),
        ("ours, tolerance 1e-9", tight.descent.point, tight.bias, tight.weights),
        ("scikit-learn, alpha=0", np.r_[sk_scaled_bias, sk_scaled], sk_bias, sk_weights),
        (
            "first model (alpha=1.0)",
            np.r_[first_model.intercept_[0], first_model.coef_[0]],
            first_bias,
            first_weights,
        ),
    ]
    print("   scaled: bias, per spread of km, kg, days | original: bias, per km, per kg, per day")
    for name, scaled_w, bias, weights in rows:
        print(
            f"   {name:<24} {np.round(scaled_w, 6).tolist()} | {bias:.6f},"
            f" {np.round(weights, 8).tolist()}"
        )
    print(
        "   largest difference from scikit-learn (scaled):"
        f" ours {np.max(np.abs(ours.descent.point - np.r_[sk_scaled_bias, sk_scaled])):.1e},"
        f" tight {np.max(np.abs(tight.descent.point - np.r_[sk_scaled_bias, sk_scaled])):.1e}"
    )
    models = [
        ("ours", ours.predict_proba(x_train), ours.predict_proba(x_test), ours.predict(x_test)),
        (
            "scikit-learn, alpha=0",
            sk_pipe.predict_proba(x_train)[:, 1],
            sk_pipe.predict_proba(x_test)[:, 1],
            sk_pipe.predict(x_test),
        ),
        (
            "first model (alpha=1.0)",
            first.predict_proba(train[FEATURES])[:, 1],
            first.predict_proba(test[FEATURES])[:, 1],
            first.predict(test[FEATURES]),
        ),
    ]
    for name, p_train, p_test, called in models:
        flagged, caught = caught_in_top(test[LABEL], p_test, TOP_SHARE)
        print(
            f"   {name:<24} log loss: training {log_loss(y_train, p_train):.6f},"
            f" test {log_loss(y_test, p_test):.6f}; top {TOP_SHARE:.0%} ({flagged}):"
            f" {caught} late; called late at 0.5: {int(called.sum())};"
            f" average probability: training {p_train.mean():.2%}, test {p_test.mean():.2%}"
        )
    print(
        f"   largest difference of test probabilities, ours - scikit-learn:"
        f" {np.max(np.abs(models[0][2] - models[1][2])):.1e}"
    )
    t_ours = time_call(
        lambda: LogisticRegression(learning_rate=4.0).fit(x_train, y_train), repeats=5
    )
    t_sk = time_call(lambda: reference(x_train, y_train, tol=1e-4), repeats=5)
    t_first = time_call(lambda: build_pipeline().fit(train[FEATURES], train[LABEL]), repeats=5)
    print(
        f"   time to train (median of 5): ours {t_ours.median * 1000:.0f} ms"
        f" ({ours.steps} steps), scikit-learn alpha=0 {t_sk.median * 1000:.0f} ms,"
        f" first model's pipeline {t_first.median * 1000:.0f} ms"
    )
    t_step = time_call(
        lambda: (
            log_loss_of_weights(xb, y_train, np.zeros(4)),
            log_loss_gradient(xb, y_train, np.zeros(4)),
        ),
        repeats=20,
    ).median
    print(f"   one step of ours (loss + gradient): {t_step * 1000:.2f} ms (median of 20)")
    print()

    print("6. Two inputs: promised_days and distance_km")
    # The days first: decision_boundary() then gives the km on the boundary for given days.
    two = [FEATURES.index("promised_days"), FEATURES.index("distance_km")]
    pair = LogisticRegression(learning_rate=4.0).fit(x_train[:, two], y_train)
    p_test = pair.predict_proba(x_test[:, two])
    top_threshold = float(np.sort(p_test)[::-1][round(TOP_SHARE * len(p_test)) - 1])
    flagged, caught = caught_in_top(test[LABEL], p_test, TOP_SHARE)
    print(
        f"   score = {pair.bias:.4f} {pair.weights[0]:+.6f} × days {pair.weights[1]:+.6f} × km;"
        f" {pair.steps} steps"
    )
    print(
        f"   top {TOP_SHARE:.0%} of the exam: {caught} late of {flagged};"
        f" the 930th probability is {top_threshold:.4f}; called late at 0.5:"
        f" {int(pair.predict(x_test[:, two]).sum())}"
    )
    print("   promised days | km on the boundary at 0.5 | km at the top-5% threshold")
    days = np.array([5.0, 10.0, 15.0, 20.0, 25.0, 30.0, 40.0])
    for d, at_half, at_top in zip(
        days,
        pair.decision_boundary(days, 0.5),
        pair.decision_boundary(days, top_threshold),
        strict=True,
    ):
        print(f"   {d:>13.0f} | {at_half:>25,.0f} | {at_top:>26,.0f}")
    print("   sketch at the top-5% threshold: L = called late, . = not (rows: km, columns: days)")
    columns = np.arange(4, 46, 2.0)
    header = "".join(f"{c:<4.0f}" if c % 8 == 4 else "    " for c in columns)
    print(f"   {'days':>9}  {header}".rstrip())
    for km in (4000, 3500, 3000, 2500, 2000, 1500, 1000, 500, 0):
        grid = np.column_stack([columns, np.full(len(columns), km)])  # (days, km) rows
        marks = np.where(pair.predict(grid, threshold=top_threshold) == 1, "L", ".")
        print((f"   {km:>6,} km  " + "".join(f"{m}   " for m in marks)).rstrip())
    print()

    print("7. Four orders that a line separates perfectly: x = 0.5, 1, 1.5, 2, late = 0, 0, 1, 1")
    y_sep = np.array([0.0, 0.0, 1.0, 1.0])
    for steps in (100, 1_000, 10_000, 100_000):
        model = LogisticRegression(learning_rate=4.0, max_steps=steps).fit(X4, y_sep)
        print(
            f"   after {steps:>7,} steps: weight {model.weights[0]:8.2f},"
            f" log loss {model.descent.loss:.2e}, stopped: {model.stopped_because}"
        )
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        sk = ScikitLogisticRegression(alpha=0.0).fit(X4, y_sep)
    print(
        f"   scikit-learn alpha=0: weight {sk.coef_[0][0]:.2f} after {sk.n_iter_[0]} rounds;"
        f" warnings: {[type(w.message).__name__ for w in caught]}"
    )
    sk_default = ScikitLogisticRegression().fit(X4, y_sep)
    print(f"   scikit-learn default (alpha=1.0): weight {sk_default.coef_[0][0]:.2f}")


if __name__ == "__main__":
    main()
