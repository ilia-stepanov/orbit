"""Find the delivery-time line by gradient descent: watch it fail on raw columns, fix it by
standardizing, and check the weights against the closed formula and scikit-learn.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py        # parts 0-6
    uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py long   # part 7 only

Parts 0 to 6 take about 20 seconds; part 7 walks 100,000 steps and takes about 60 seconds.
Parts 1 to 7 read the shop's database (only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/linear/linear_regression_gd.py (the walk, the
scaling), src/scratch/linear/linear_regression.py (the closed formula, the reference),
src/scratch/numbers/gradient_descent.py (the loop) and src/orbit/models/delivery/duration.py
(the delivery times), not your gym task.

What the script does:
    0. Walks the page's three made-up orders: with the distance in thousands of km, in km,
       and standardized (no database needed).
    1. Loads the delivery times, splits them by time, prints the average and the spread of
       the two inputs, and fits the closed-formula line that every walk must reach.
    2. Computes the gradient of the MSE three ways (one line of NumPy, a Python loop over
       the orders, and nudging) and times the first two.
    3. Walks on the raw columns (km and kg): predicts the largest learning rate from the
       steepness of the bowl, tries rates around it, and shows how far 10,000 steps get.
    4. Walks with the distance in thousands of km: a better unit, not yet the cure.
    5. Walks on standardized columns: the largest learning rate, the steps for many rates,
       the weights turned back into km and kg against the closed formula and scikit-learn,
       the test score, and the time.
    6. The stopping rule: how many steps each tolerance costs and how many digits it buys,
       and a "loss stopped changing" rule that stops too early.
    7. (only with "long") 100,000 steps on the raw columns, to check the prediction of
       part 3 that the walk would need millions.

Words used below:
    input        a column the model reads: distance_km, weight_kg (also called a feature)
    target       the number to predict: delivery_days
    MSE          mean squared error: the average of (prediction - truth) squared, in days²
    RMSE         the square root of the MSE, in days: a typical size of an error
    X            the inputs with a column of ones in front (for the bias)
    gradient     the list of slopes of the MSE, one per number of the line (bias, weights)
    learning rate  η (eta): every step moves the line by −η × gradient
    steepness    how fast the MSE rises in one direction away from the bottom: the a of a
                 bowl a × t². The steepest a sets the largest learning rate, 1 ÷ a; the
                 flattest a sets how slowly the walk crawls.
    standardize  (value - training average) ÷ training spread, column by column
    tolerance    the stopping rule: stop when the length of the gradient is at most this
    median       the middle value of several timings after sorting them
"""

import math
import sys
import warnings

import numpy as np

from orbit.models.delivery.duration import load_delivery_times, split_delivery_times, to_arrays
from scratch.complexity.measure import time_call
from scratch.linear.linear_regression import (
    LinearRegression,
    add_bias_column,
    mean_squared_error,
    root_mean_squared_error,
)
from scratch.linear.linear_regression_gd import (
    LinearRegressionGD,
    NotConvergedWarning,
    Standardizer,
    largest_stable_learning_rate,
    mse_gradient,
    mse_gradient_loop,
    mse_loss,
    steepness,
)
from scratch.numbers.derivatives import gradient_check
from scratch.numbers.gradient_descent import gradient_descent

# The walks that run out of steps or fly away warn; here that is the point, so the warnings
# are switched off and the table says why each walk stopped.
warnings.simplefilter("ignore", NotConvergedWarning)


def load():
    """Load and split the delivery times; return the training and test arrays."""
    train, test = split_delivery_times(load_delivery_times())
    x_train, y_train = to_arrays(train)  # columns: distance_km, weight_kg
    x_test, y_test = to_arrays(test)
    return x_train, y_train, x_test, y_test


def walk(x_with_bias, y, learning_rate, max_steps=10_000, tolerance=1e-6, change=None):
    """Gradient descent on the MSE of these columns from w = 0 (the loop of 'Gradient descent
    by hand', unchanged). Returns its Descent: point, loss, steps, stopped_because, path."""
    return gradient_descent(
        lambda w: mse_loss(x_with_bias, y, w),
        lambda w: mse_gradient(x_with_bias, y, w),
        start=np.zeros(x_with_bias.shape[1]),
        learning_rate=learning_rate,
        max_steps=max_steps,
        gradient_tolerance=tolerance,
        change_tolerance=change,
    )


def part_0_three_orders():
    """The page's three orders (1, 2, 3 thousand km; 8, 12, 13 days) in three units."""
    print("0. The three orders of the page: the line is days = 6 + 2.5 x thousand km")
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    for label, table, standardize in (
        ("thousands of km", x, False),
        ("km", 1000 * x, False),
        ("standardized", x, True),
    ):
        scaled = Standardizer().fit_transform(table) if standardize else table
        xb = add_bias_column(scaled)
        steep, flat = steepness(xb)
        limit = largest_stable_learning_rate(xb)
        rate = 0.5 if standardize else 0.95 * limit  # standardized: the one-step rate
        line = LinearRegressionGD(learning_rate=rate, standardize=standardize).fit(table, y)
        per_thousand = line.weights[0] * (1000 if label == "km" else 1)
        print(
            f"   {label:>15}: steepest {steep:,.4g}, flattest {flat:.4g}, limit {limit:.4g}; "
            f"η = {rate:.4g}: {line.steps:,} steps ({line.stopped_because}), "
            f"bias {line.bias:.4f}, weight per thousand km {per_thousand:.4f}"
        )


def part_1_data(x_train, y_train, x_test):
    """Print the sizes, averages and spreads; fit and return the closed-formula line."""
    print("\n1. The data and the line every walk must reach")
    print(f"   training {len(x_train):,} orders, test {len(x_test):,}")
    for j, name in enumerate(("distance_km", "weight_kg")):
        col = x_train[:, j]
        print(
            f"   {name:>11}: training average {col.mean():9.2f}, spread {col.std():8.2f}, "
            f"largest {col.max():8.1f}"
        )
    corr = np.corrcoef(x_train.T)[0, 1]  # how much km and kg move together (-1 to 1)
    print(f"   correlation of km and kg on the training orders: {corr:+.4f}")
    closed = LinearRegression().fit(x_train, y_train)
    print(
        f"   closed formula: bias {closed.bias:.6f}, weights per km {closed.weights[0]:.8f}, "
        f"per kg {closed.weights[1]:.8f}"
    )
    best = mean_squared_error(y_train, closed.predict(x_train))
    base = float(np.var(y_train))  # MSE of always predicting the training average
    print(f"   training MSE: line {best:.2f}, baseline (training average) {base:.2f}")
    return closed, best, base


def part_2_gradient(x_train, y_train):
    """The gradient three ways, and the time of the formula against the loop."""
    print("\n2. The gradient of the MSE: (2 / n) Xᵀ (X w − y)")
    xb = add_bias_column(x_train)
    for w in (np.zeros(3), np.array([9.0, 0.006, 0.1])):
        formula = mse_gradient(xb, y_train, w)
        loop = mse_gradient_loop(xb, y_train, w)
        check = gradient_check(
            lambda v: mse_loss(xb, y_train, v), lambda v: mse_gradient(xb, y_train, v), w
        )
        print(
            f"   at w = {w.tolist()}: formula {np.round(formula, 3).tolist()}, "
            f"loop agrees to {np.abs(formula - loop).max():.1e}, "
            f"nudging: relative error {check.relative_error:.1e} (ok: {check.ok})"
        )
    w = np.zeros(3)
    fast = time_call(mse_gradient, xb, y_train, w, repeats=7)
    slow = time_call(mse_gradient_loop, xb, y_train, w, repeats=3)
    print(
        f"   time of one gradient on {len(y_train):,} orders: formula "
        f"{1000 * fast.median:.3f} ms, loop {1000 * slow.median:.0f} ms "
        f"({slow.median / fast.median:,.0f} times slower) (medians)"
    )


def steepness_report(label, xb):
    """Print the steepest and flattest direction of the bowl, and the predicted limit."""
    steep, flat = steepness(xb)
    limit = largest_stable_learning_rate(xb)
    print(
        f"   {label}: steepest {steep:,.6g}, flattest {flat:.6g}, ratio (condition number of "
        f"Xᵀ X) {steep / flat:,.6g}; predicted largest learning rate 1 ÷ {steep:,.6g} = "
        f"{limit:.6g}"
    )
    return steep, flat, limit


def try_rates(xb, y, rates, max_steps):
    """Walk with each learning rate; print the steps and why the walk stopped."""
    for rate in rates:
        d = walk(xb, y, rate, max_steps=max_steps)
        print(f"     η = {rate:<12.6g} {d.steps:>6,} steps, stopped: {d.stopped_because}")


def part_3_raw(x_train, y_train, closed, best, base):
    """Raw columns: the stretched bowl. Returns the learning rate used for the long walk."""
    print("\n3. Raw columns (km, kg): the stretched bowl")
    xb = add_bias_column(x_train)
    _, flat, limit = steepness_report("bowl", xb)
    print("   learning rates around the limit (at most 2,000 steps each):")
    try_rates(
        xb, y_train, [0.5 * limit, 0.9 * limit, 0.99 * limit, 1.01 * limit, 1.1 * limit], 2000
    )

    rate = 0.99 * limit  # the largest rate that works, to give the walk every chance
    d = walk(xb, y_train, rate, max_steps=10_000)
    timing = time_call(walk, xb, y_train, rate, 1000, repeats=3)
    b, w = d.point[0], d.point[1:]
    print(f"   η = {rate:.4g} for 10,000 steps: stopped: {d.stopped_because}")
    print(
        f"     bias {b:.4f} (closed formula {closed.bias:.4f}), per km {w[0]:.6f} "
        f"({closed.weights[0]:.6f}), per kg {w[1]:.4f} ({closed.weights[1]:.4f})"
    )
    print(
        f"     training MSE {d.loss:.2f}: the best line has {best:.2f}, always the average "
        f"{base:.2f}; gradient length at the end {np.linalg.norm(d.path[-1].gradient):.3g}"
    )
    # Every step multiplies the distance along the flattest direction by 1 - 2 a η.
    factor = 1 - 2 * flat * rate
    per_digit = math.log(0.1) / math.log(factor)  # steps to shrink a distance 10 times
    per_step = timing.median / 1000
    print(
        f"     flattest direction: each step keeps {factor:.9f} of its distance; one more "
        f"correct digit takes {per_digit:,.0f} steps, {per_digit * per_step / 60:.0f} minutes "
        f"at {1000 * per_step:.2f} ms a step"
    )
    return rate, d


def part_4_thousands(x_train, y_train, closed):
    """The distance in thousands of km: a better unit, still a stretched bowl."""
    print("\n4. The distance in thousands of km, weight in kg")
    x = x_train / np.array([1000.0, 1.0])
    xb = add_bias_column(x)
    _, _, limit = steepness_report("bowl", xb)
    for rate in (0.5 * limit, 0.9 * limit, 0.99 * limit):
        d = walk(xb, y_train, rate, max_steps=100_000)
        err = abs(d.point[0] - closed.bias)
        print(
            f"     η = {rate:<8.4g} {d.steps:>7,} steps, stopped: {d.stopped_because}, "
            f"bias off by {err:.1e}"
        )


def part_5_standardized(x_train, y_train, x_test, y_test, closed):
    """Standardized columns: the round bowl, and the weights back in km and kg."""
    print("\n5. Standardized columns: (value - training average) ÷ training spread")
    scaler = Standardizer().fit(x_train)  # learned on the training orders only
    z_train, z_test = scaler.transform(x_train), scaler.transform(x_test)
    print(
        f"   averages {np.round(scaler.mean, 4).tolist()}, spreads {np.round(scaler.scale, 4).tolist()}"
    )
    print(
        f"   scaled training columns: averages {np.round(z_train.mean(0), 6).tolist()}, "
        f"spreads {np.round(z_train.std(0), 6).tolist()}"
    )
    print(
        f"   scaled test columns (with the TRAINING numbers): averages "
        f"{np.round(z_test.mean(0), 3).tolist()}, spreads {np.round(z_test.std(0), 3).tolist()}"
    )
    zb = add_bias_column(z_train)
    _, _, limit = steepness_report("bowl", zb)
    print("   learning rates (at most 10,000 steps each):")
    try_rates(zb, y_train, [0.01, 0.1, 0.3, 0.5, 0.7, 0.9, 0.99 * limit, 1.01 * limit], 10_000)

    line = LinearRegressionGD(learning_rate=0.5).fit(x_train, y_train)
    print(f"   LinearRegressionGD(learning_rate=0.5): {line.steps} steps, {line.stopped_because}")
    print(
        f"     scaled line: bias {line.descent.point[0]:.6f}, weights "
        f"{np.round(line.descent.point[1:], 6).tolist()}"
    )
    print(
        f"     back in km and kg: bias {line.bias:.6f}, per km {line.weights[0]:.8f}, "
        f"per kg {line.weights[1]:.8f}"
    )
    from sklearn.linear_model import LinearRegression as SkLinearRegression  # the reference

    sk = SkLinearRegression().fit(x_train, y_train)
    for name, b, w in (
        ("closed-formula line", closed.bias, closed.weights),
        ("scikit-learn line", sk.intercept_, sk.coef_),
    ):
        diff = max(abs(line.bias - b), *np.abs(line.weights - w))
        print(f"     largest difference from the {name}: {diff:.1e}")
    rmse = root_mean_squared_error(y_test, line.predict(x_test))
    rmse_closed = root_mean_squared_error(y_test, closed.predict(x_test))
    print(f"     test RMSE {rmse:.4f} days (closed formula {rmse_closed:.4f})")

    def fit_gd():
        return LinearRegressionGD(learning_rate=0.5).fit(x_train, y_train)

    def fit_closed():
        return LinearRegression().fit(x_train, y_train)

    t_gd = time_call(fit_gd, repeats=7)
    t_cf = time_call(fit_closed, repeats=7)
    print(
        f"     time to fit (median): gradient descent {1000 * t_gd.median:.2f} ms, "
        f"closed formula {1000 * t_cf.median:.2f} ms"
    )


def part_6_stopping(x_train, y_train, closed):
    """What each tolerance costs in steps, and what it buys in digits."""
    print("\n6. The stopping rule (standardized columns, η = 0.1)")
    for tol in (1e-1, 1e-2, 1e-4, 1e-6, 1e-8, 1e-10):
        line = LinearRegressionGD(learning_rate=0.1, tolerance=tol).fit(x_train, y_train)
        diff_b = abs(line.bias - closed.bias)
        diff_w = np.abs(line.weights - closed.weights).max()
        print(
            f"   gradient length ≤ {tol:<6.0e}: {line.steps:>4} steps, bias off by {diff_b:.1e}, "
            f"weights off by {diff_w:.1e}"
        )
    zb = add_bias_column(Standardizer().fit_transform(x_train))
    for rate in (0.1, 0.001):
        d = walk(zb, y_train, rate, max_steps=100_000, tolerance=0.0, change=1e-6)
        print(
            f"   loss changed by ≤ 1e-6, η = {rate}: {d.steps:,} steps, scaled bias "
            f"{d.point[0]:.4f} (bottom {y_train.mean():.4f}), MSE {d.loss:.4f}"
        )


def part_7_long(x_train, y_train, best, closed_bias):
    """100,000 steps on the raw columns: does the walk crawl as fast as predicted?"""
    print("\n7. Raw columns, 100,000 steps")
    xb = add_bias_column(x_train)
    _, flat = steepness(xb)
    rate = 0.99 * largest_stable_learning_rate(xb)
    # The median time of 1,000 steps in seconds is the time of one step in milliseconds.
    timing = time_call(walk, xb, y_train, rate, 1000, repeats=3).median
    d = walk(xb, y_train, rate, max_steps=100_000, tolerance=0.0)
    factor = 1 - 2 * flat * rate
    # By step 30,000 the two steeper directions have settled (the middle one, steepness 27.2,
    # keeps 1 - 2 x 27.2 x η of its distance per step: after 30,000 steps about a tenth of it,
    # and a hundredth of its extra MSE); what is left lies along the flattest direction, which shrinks by `factor` per step, so the
    # extra MSE (which grows with the distance squared) shrinks by factor² per step.
    at_30k = d.path[30_000].loss - best  # how much worse than the best line, at step 30,000
    for k in (30_000, 60_000, 100_000):
        excess = d.path[k].loss - best
        predicted = at_30k * factor ** (2 * (k - 30_000))
        print(
            f"   after {k:>7,} steps: bias {d.path[k].point[0]:.4f}, MSE above the best "
            f"{excess:.3f} (predicted from step 30,000: {predicted:.3f})"
        )
    off = abs(d.point[0] - closed_bias)
    per_digit = math.log(0.1) / math.log(factor)
    more = per_digit * math.log10(off / 1e-4)
    seconds = more * timing / 1000
    print(
        f"   the bias is still {off:.2f} days off; to bring it within 0.0001 at "
        f"{per_digit:,.0f} steps per digit: about {more / 1e6:.1f} million more steps, "
        f"{seconds / 3600:.1f} hours at {timing:.2f} ms a step (an estimate, not run)"
    )


def main() -> None:
    x_train, y_train, x_test, y_test = load()
    if sys.argv[1:] == ["long"]:
        closed = LinearRegression().fit(x_train, y_train)
        part_7_long(
            x_train, y_train, mean_squared_error(y_train, closed.predict(x_train)), closed.bias
        )
        return
    part_0_three_orders()
    closed, best, base = part_1_data(x_train, y_train, x_test)
    part_2_gradient(x_train, y_train)
    part_3_raw(x_train, y_train, closed, best, base)
    part_4_thousands(x_train, y_train, closed)
    part_5_standardized(x_train, y_train, x_test, y_test, closed)
    part_6_stopping(x_train, y_train, closed)


if __name__ == "__main__":
    main()
