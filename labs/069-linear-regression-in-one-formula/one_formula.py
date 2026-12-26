"""Fit the delivery time with one formula, break the formula on purpose, and time it.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/069-linear-regression-in-one-formula/one_formula.py          # all parts
    uv run python labs/069-linear-regression-in-one-formula/one_formula.py cost     # part 4 only

Parts 1 to 3 read the shop's database (only read: nothing is written). Parts 4 and 5 use
random numbers made here, always the same ones (fixed seeds). No graphics card. About two
minutes in all, most of it in part 4.

It uses the finished code: src/scratch/linear/linear_regression.py (the line) and
src/orbit/models/delivery/duration.py (the delivery times), not your gym task.

What the script does:
    1. Loads one row per delivered order with its distance, its weight and its delivery time
       in days, and splits it by time (bought before 1 June 2018 = training set).
    2. Fits the line days = bias + w1 x km + w2 x kg on the training orders with the normal
       equation, compares it with scikit-learn, and scores it on the test orders: the mean
       squared error (MSE) and its square root (RMSE, in days), next to the baseline that
       always predicts the average of the training orders. Then the same with a third input.
    3. Adds a second column that says almost the same as the distance: the distance in miles
       plus a little random noise. Shows the weights blow up and change sign while the
       predictions stay the same, and the condition number that warned about it.
    4. Times the closed form as the number of columns d grows (Xᵀ X, solve, inverse, lstsq)
       and as the number of rows n grows, and prints the memory Xᵀ X needs.
    5. Compares solve and the inverse on a system whose answer is known: time and accuracy.

Words used below:
    input        a column the model reads: distance_km, weight_kg (also called a feature)
    target       the number to predict: delivery_days
    MSE          mean squared error: the average of (prediction - truth) squared, in days²
    RMSE         the square root of the MSE, in days: a typical size of an error
    baseline     the simplest prediction, here "every order takes the training average"
    X            the inputs with a column of ones in front (for the bias); Xᵀ is X transposed
    condition number   how many times a tiny change in the data can be blown up in the
                 answer (largest stretch / smallest stretch of a table); np.linalg.cond
    solve / inverse / lstsq   three NumPy ways to get the weights: solve the normal equation,
                 multiply by the inverse of Xᵀ X, or least squares on X itself
    median       the middle value of several timings after sorting them
"""

import sys

import numpy as np

from orbit.models.delivery.duration import (
    INPUTS,
    TARGET,
    load_delivery_times,
    split_delivery_times,
    to_arrays,
)
from scratch.complexity.measure import time_call
from scratch.linear.linear_regression import (
    LinearRegression,
    add_bias_column,
    condition_number,
    least_squares,
    mean_squared_error,
    normal_equation,
    root_mean_squared_error,
)

KM_PER_MILE = 1.609344  # one mile is exactly 1.609344 km


def part_1_data():
    """Load the delivery times and split them; print the sizes. Returns (train, test)."""
    print("1. The data: one row per delivered order with known distance and weight")
    times = load_delivery_times()
    train, test = split_delivery_times(times)
    print(f"   kept {len(times):,} orders: training {len(train):,}, test {len(test):,}")
    for name, part in (("training", train), ("test", test)):
        days = part[TARGET]
        print(f"   {name:>8}: delivery days mean {days.mean():.2f}, median {days.median():.2f}")
    return train, test


def part_2_line(train, test):
    """Fit the line on the training orders, compare with scikit-learn, score on the test."""
    print("\n2. The line days = bias + w1 x distance_km + w2 x weight_kg")
    x_train, y_train = to_arrays(train)
    x_test, y_test = to_arrays(test)
    line = LinearRegression().fit(x_train, y_train)
    print(f"   bias {line.bias:.4f} days, weights {np.round(line.weights, 6).tolist()}")
    print(
        f"   per 1,000 km: {1000 * line.weights[0]:.2f} days; per 10 kg: "
        f"{10 * line.weights[1]:.2f} days"
    )
    # The reference: scikit-learn, imported here only (src/scratch never imports it).
    from sklearn.linear_model import LinearRegression as SkLinearRegression

    ref = SkLinearRegression().fit(x_train, y_train)
    biggest = max(abs(line.bias - ref.intercept_), *np.abs(line.weights - ref.coef_))
    print(f"   scikit-learn: bias {ref.intercept_:.4f}, largest difference {biggest:.1e}")
    timing = time_call(line.fit, x_train, y_train, repeats=7)
    print(f"   fitting {len(x_train):,} rows x 3 columns: {1000 * timing.median:.2f} ms (median)")

    average = y_train.mean()  # the baseline: the training average, the same for every order
    for name, x, y in (("training", x_train, y_train), ("test", x_test, y_test)):
        mse = mean_squared_error(y, line.predict(x))
        base = mean_squared_error(y, np.full_like(y, average))
        print(
            f"   {name:>8}: line MSE {mse:.2f} (RMSE {np.sqrt(mse):.2f} days), "
            f"baseline MSE {base:.2f} (RMSE {np.sqrt(base):.2f} days), "
            f"{1 - mse / base:.1%} of the baseline's MSE removed"
        )
    pred = line.predict(x_test)
    print(f"   test: average prediction {pred.mean():.2f} days, average truth {y_test.mean():.2f}")
    # Three example orders of the test set, to see the line at work.
    for i in (0, 1, 2):
        print(
            f"   test order {i}: {x_test[i, 0]:,.0f} km, {x_test[i, 1]:.2f} kg -> "
            f"predicted {pred[i]:.1f} days, took {y_test[i]:.1f}"
        )

    three = INPUTS + ["promised_days"]
    x3, y3 = to_arrays(train, three)
    x3_test, y3_test = to_arrays(test, three)
    line3 = LinearRegression().fit(x3, y3)
    rmse3 = root_mean_squared_error(y3_test, line3.predict(x3_test))
    print(
        f"   with promised_days as a third input: weights "
        f"{np.round(line3.weights, 4).tolist()}, test RMSE {rmse3:.2f} days"
    )
    return line


def fit_with_miles(train, test, noise_miles: float, seed: int, method: str):
    """Fit days on (km, miles, kg), where miles = km / 1.609344 + noise; return the numbers."""
    rng = np.random.default_rng(seed)
    x_train, y_train = to_arrays(train)
    x_test, y_test = to_arrays(test)

    def with_miles(x):
        miles = x[:, 0] / KM_PER_MILE + rng.normal(scale=noise_miles, size=len(x))
        return np.column_stack([x[:, 0], miles, x[:, 1]])  # km, miles, kg

    a, b = with_miles(x_train), with_miles(x_test)
    xb = add_bias_column(a)
    w = normal_equation(xb, y_train) if method == "solve" else least_squares(xb, y_train)
    pred = add_bias_column(b) @ w
    return {
        "w_km": w[1],
        "w_miles": w[2],
        # The two weights together, in days per km: the miles weight counts 1/1.609344 per km.
        "per_km": w[1] + w[2] / KM_PER_MILE,
        "w_kg": w[3],
        "cond_x": condition_number(xb),
        "cond_gram": condition_number(xb.T @ xb),
        "rmse": root_mean_squared_error(y_test, pred),
        "first": pred[0],
    }


def part_3_twins(train, test):
    """Two columns that say almost the same thing: km, and miles plus a little noise."""
    print("\n3. Two columns that say almost the same thing: km, and miles = km / 1.609344 + noise")
    x_train, _ = to_arrays(train)
    plain = add_bias_column(x_train)
    print(
        f"   without miles: cond(X) {condition_number(plain):.3g}, "
        f"cond(Xᵀ X) {condition_number(plain.T @ plain):.3g}"
    )
    header = (
        "   noise (miles)  seed  method   w_km       w_miles    together/km  w_kg     "
        "cond(X)   cond(XᵀX)  test RMSE  1st prediction"
    )
    print(header)
    rows = [(n, 1, "solve") for n in (5.0, 0.5, 0.05)]
    rows += [(0.05, 2, "solve"), (0.05, 3, "solve"), (0.0, 1, "solve"), (0.0, 1, "lstsq")]
    for noise, seed, method in rows:
        r = fit_with_miles(train, test, noise, seed, method)
        print(
            f"   {noise:>13}  {seed:>4}  {method:<6} {r['w_km']:>9.5f}  {r['w_miles']:>9.5f}  "
            f"{r['per_km']:>11.5f}  {r['w_kg']:.5f}  {r['cond_x']:>8.3g}  {r['cond_gram']:>9.3g}  "
            f"{r['rmse']:>9.4f}  {r['first']:>8.3f}"
        )
    w_km_alone = LinearRegression().fit(x_train, train[TARGET]).weights[0]
    print(f"   without miles, the line has w_km {w_km_alone:.5f}")


def product(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """a @ b: a named function, so that time_call() can time it with its arguments."""
    return a @ b


def solve_by_inverse(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """w = A⁻¹ b: build the whole inverse of A, then multiply (what NOT to do; timed here)."""
    return np.linalg.inv(a) @ b


def relative_distance(u: np.ndarray, v: np.ndarray) -> float:
    """|u - v| / |v|: how far u is from v, as a share of the length of v."""
    return float(np.linalg.norm(u - v) / np.linalg.norm(v))


def part_4_cost():
    """Time the closed form as the columns d grow, then as the rows n grow."""
    print("\n4. What the closed form costs (median of 5 timings each; 64 threads of OpenBLAS)")
    rows = 20_000
    print(f"   {rows:,} rows, d columns: the parts of the work, and the memory of Xᵀ X")
    print("       d      Xᵀ X      solve    inverse      lstsq   memory of Xᵀ X")
    rng = np.random.default_rng(69)
    for d in (10, 100, 500, 1_000, 2_000, 4_000):
        x = rng.normal(size=(rows, d))
        y = rng.normal(size=rows)
        # Xᵀ X is timed with a copied transpose: for some shapes (d = 500 here) NumPy's
        # x.T @ x takes a path in OpenBLAS that uses few threads and was 7 times slower.
        xt = np.ascontiguousarray(x.T)  # Xᵀ as its own block of memory
        gram, moments = xt @ x, xt @ y
        t_gram = time_call(product, xt, x, repeats=5).median
        t_solve = time_call(np.linalg.solve, gram, moments, repeats=5).median
        t_inv = time_call(solve_by_inverse, gram, moments, repeats=5).median
        if d <= 2_000:  # lstsq on 20,000 x 4,000 takes long; it is shown up to 2,000
            t_lstsq = time_call(np.linalg.lstsq, x, y, None, repeats=3).median
            lstsq = f"{1000 * t_lstsq:>8.1f} ms"
        else:
            lstsq = "  (not run)"
        print(
            f"   {d:>5,}  {1000 * t_gram:>7.2f} ms  {1000 * t_solve:>6.2f} ms  "
            f"{1000 * t_inv:>6.2f} ms  {lstsq}   {8 * d * d / 1e6:>8.1f} MB"
        )
    for d in (10_000, 100_000, 1_000_000):
        print(f"   {d:>9,} columns: Xᵀ X would need {8 * d * d / 1e9:,.1f} GB (8 bytes x d x d)")

    print("   10 columns, n rows: the whole fit (Xᵀ X, Xᵀ y and solve)")
    for n in (10_000, 100_000, 1_000_000, 10_000_000):
        x = rng.normal(size=(n, 11))  # 10 inputs and the column of ones
        x[:, 0] = 1.0
        y = rng.normal(size=n)
        t = time_call(normal_equation, x, y, repeats=5).median
        print(
            f"   {n:>12,} rows: {1000 * t:>8.2f} ms   (X itself takes {8 * 11 * n / 1e6:,.0f} MB)"
        )


def part_5_inverse():
    """solve against the inverse: time and accuracy on a system with a known answer."""
    print("\n5. solve against the inverse, on A w = b with a known answer w")
    rng = np.random.default_rng(5)
    for d, cond in ((2_000, 1e2), (2_000, 1e10)):
        # A made-up symmetric matrix with a chosen condition number: Q diag(s) Qᵀ, where Q is
        # a random turn and s runs from 1 down to 1/cond (like an Xᵀ X).
        q, _ = np.linalg.qr(rng.normal(size=(d, d)))
        a = (q * np.geomspace(1.0, 1.0 / cond, d)) @ q.T
        w_true = rng.normal(size=d)
        b = a @ w_true
        w_solve, w_inv = np.linalg.solve(a, b), solve_by_inverse(a, b)
        t_solve = time_call(np.linalg.solve, a, b, repeats=5).median
        t_inv = time_call(solve_by_inverse, a, b, repeats=5).median
        # error: how far the weights are from the known answer; residual: how badly they
        # fit their own equations (A w should be b).
        err_solve, err_inv = relative_distance(w_solve, w_true), relative_distance(w_inv, w_true)
        res_solve, res_inv = relative_distance(a @ w_solve, b), relative_distance(a @ w_inv, b)

        print(
            f"   d = {d:,}, condition number {cond:.0e}: solve {1000 * t_solve:.1f} ms, "
            f"inverse {1000 * t_inv:.1f} ms ({t_inv / t_solve:.1f}x)"
        )
        print(
            f"      error in w: solve {err_solve:.1e}, inverse {err_inv:.1e}; "
            f"residual |A w - b| / |b|: solve {res_solve:.1e}, inverse {res_inv:.1e}"
        )


if __name__ == "__main__":
    if sys.argv[1:] == ["cost"]:
        part_4_cost()
        part_5_inverse()
    else:
        train, test = part_1_data()
        part_2_line(train, test)
        part_3_twins(train, test)
        part_4_cost()
        part_5_inverse()
