"""A price for large weights on Orbit's delivery line: L1 (lasso) and L2 (ridge), measured.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/075-regularization-l1-and-l2/price_on_weights.py

It takes about a minute. Part 0 needs no database; the other parts read the shop's
database (only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/linear/regularization.py (ridge, the soft threshold,
coordinate descent, the path, AIC and BIC, the penalized logistic regression),
src/scratch/linear/linear_regression.py (the plain line) and
src/orbit/models/delivery/duration.py (the delivery times and the split), not your gym task.

What the script does:
    0. The page's three orders: ridge and lasso by hand, and the soft threshold.
    1. Loads the delivery times of 'Linear regression in one formula' and builds nine input
       columns: distance (km), the same distance in miles with 0.05 miles of noise (a near-copy,
       as in that page), weight, promised days, and five columns of pure random noise (seed 75).
       Splits by time: training before 1 June 2018 (inside it, a training part before 1 May and
       a validation month, May 2018) and the test from June.
    2. The plain line on the nine columns: weights per spread.
    3. The regularization path: the weights of the lasso and of ridge for prices λ from 10 down
       to 0, as a table.
    4. Exact zeros: the lasso by coordinate descent against the lasso by plain gradient descent.
    5. Choosing λ by time: fit on the training part, score on May, keep the best λ, refit on
       the whole training period, and open the test once.
    6. AIC and BIC along the lasso path: which λ each would choose without a validation month.
    7. Few rows: lines learned from 30, 100 and 1,000 random training orders, scored on May,
       for each λ (median of 50 draws).
    8. The elastic net with near-copies, and the times: ridge by its formula, by gradient descent
       and by coordinate descent; our lasso against scikit-learn's (medians of 5).
    9. The yes/no model: four orders that a line separates perfectly, with and without an L2
       price (the case of 'Logistic regression by hand' where no best weights exist).

Words used below:
    input           a column the line reads; the target is the delivery time in days
    weight per spread  the weight learned on a standardized input: the days added when the
                    input grows by one spread (standard deviation); comparable across inputs
    λ (lambda)      the price per unit of weight: loss = MSE + price
    lasso (L1)      price = λ × the sum of the sizes of the weights (the bias pays nothing)
    ridge (L2)      price = λ × the sum of the squared weights (the bias pays nothing)
    elastic net     both prices; here l1 = l2 = λ ÷ 2
    path            the weights for many values of λ, from large to small
    validation      a period inside the training data, used to choose λ, so the test stays
                    unseen until the very end
    RMSE            the square root of the mean squared error: a typical error in days
    AIC, BIC        scores of a model that add a charge per weight to its training error
    median          the middle value of several timings or draws after sorting them
"""

import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import ElasticNet as ScikitElasticNet
from sklearn.linear_model import Lasso as ScikitLasso
from sklearn.linear_model import LogisticRegression as ScikitLogisticRegression

from orbit.models.delivery.duration import TARGET, load_delivery_times, split_delivery_times
from scratch.complexity.measure import time_call
from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.linear.linear_regression_gd import NotConvergedWarning, Standardizer
from scratch.linear.logistic_regression import LogisticRegression
from scratch.linear.regularization import (
    ElasticNet,
    Lasso,
    PenalizedLogisticRegression,
    Ridge,
    information_criteria,
    lambda_max,
    lasso_by_subgradient,
    regularization_path,
    ridge_normal_equation,
    soft_threshold,
)

# Some fits below run out of steps on purpose; the tables say so.
warnings.simplefilter("ignore", NotConvergedWarning)

NAMES = ["km", "miles", "kg", "promised", "noise1", "noise2", "noise3", "noise4", "noise5"]
KM_PER_MILE = 1.609344
VALIDATION_START = pd.Timestamp("2018-05-01")  # the validation month: May 2018
GRID = [10.0, 3.0, 1.0, 0.3, 0.1, 0.03, 0.01, 0.003, 0.001, 0.0]  # prices, largest first


def nine_columns(part: pd.DataFrame, seed_miles: int, seed_noise: int) -> np.ndarray:
    """The nine input columns of a part of the data (one row per order).

    In:  a DataFrame of load_delivery_times(); the seeds of the miles noise and of the noise
         columns (different seeds for the test, so its noise is new noise).
    Out: an array (rows, 9) in the order of NAMES.
    """
    km = part["distance_km"].to_numpy()
    # The near-copy of 'Linear regression in one formula': miles plus 0.05 miles of noise.
    miles = km / KM_PER_MILE + np.random.default_rng(seed_miles).normal(scale=0.05, size=len(km))
    # Five columns that have nothing to do with delivery: random numbers, spread 1.
    noise = np.random.default_rng(seed_noise).normal(size=(len(km), 5))
    return np.column_stack([km, miles, part["weight_kg"], part["promised_days"], noise])


def rmse(model, x, y) -> float:
    """The root mean squared error of a fitted model on rows x with answers y, in days."""
    return float(np.sqrt(np.mean((model.predict(x) - y) ** 2)))


def plain_or(lam: float, make):
    """A model for price lam: the plain line when lam is 0, else make(lam)."""
    return LinearRegression() if lam == 0 else make(lam)


def row(values, width: int = 8, digits: int = 3) -> str:
    """Numbers side by side, right-aligned; -0.0 is printed as 0.000."""
    return "".join(f"{v + 0.0:>{width}.{digits}f}" for v in values)


def part_0_three_orders():
    print("0. The three orders of 'Linear regression in one formula': x = 1, 2, 3, y = 8, 12, 13")
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    w = ridge_normal_equation(add_bias_column(x), y, 0.0)
    print(f"   plain line: bias {w[0]:.3f}, weight {w[1]:.3f}")
    w = ridge_normal_equation(add_bias_column(x), y, 1 / 3)
    print(f"   ridge λ = 1/3 (n λ = 1): bias {w[0]:.3f}, weight {w[1]:.3f}")
    for lam in (1.0, 3.0, 10 / 3, 4.0):
        line = Lasso(lam, standardize=False).fit(x, y)
        print(f"   lasso λ = {lam:.3f}: bias {line.bias:.3f}, weight {line.weights[0]:.3f}")
    print(f"   lambda_max {lambda_max(x, y):.4f}")
    for value in (0.30, -0.30, 0.06):
        print(f"   soft_threshold({value}, 0.1) = {soft_threshold(value, 0.1) + 0.0:.2f}")


def load():
    """The delivery times, the nine columns, and the four parts (training part, May, all
    training, test)."""
    times = load_delivery_times()
    train, test = split_delivery_times(times)
    x_train = nine_columns(train, seed_miles=1, seed_noise=75)
    x_test = nine_columns(test, seed_miles=2, seed_noise=76)
    y_train = train[TARGET].to_numpy()
    y_test = test[TARGET].to_numpy()
    early = (train["order_purchase_timestamp"] < VALIDATION_START).to_numpy()
    return x_train, y_train, x_test, y_test, early


def part_1_data(x_train, y_train, x_test, early):
    print("\n1. The data: nine inputs for each delivered order")
    print(f"   training {len(y_train):,} orders (before 1 June 2018), test {len(x_test):,}")
    print(
        f"   inside training: training part {early.sum():,} (before 1 May), May {(~early).sum():,}"
    )
    spread = x_train.std(axis=0)
    print("   spread  " + "".join(f"{name:>9}" for name in NAMES))
    print("           " + "".join(f"{s:>9.2f}" for s in spread))
    corr = np.corrcoef(x_train[:, 0], x_train[:, 1])[0, 1]
    print(f"   correlation of km and miles: {corr:.12f}")


def part_2_plain(xs, y_train):
    print("\n2. The plain line on the nine standardized columns: weights per spread (days)")
    line = LinearRegression().fit(xs, y_train)
    print("          " + "".join(f"{name:>9}" for name in NAMES))
    print("          " + row(line.weights, 9))


def part_3_path(x_train, y_train, xs):
    print("\n3. The regularization path on all 77,453 training orders: weights per spread")
    print(f"   lambda_max (every lasso weight is 0 at or above it): {lambda_max(xs, y_train):.4f}")
    grid = [lam for lam in GRID if lam > 0]
    for mix, title in ((1.0, "lasso (L1)"), (0.0, "ridge (L2)")):
        lambdas, weights = regularization_path(x_train, y_train, grid, mix=mix)
        print(f"   {title}")
        print("        λ " + "".join(f"{name:>9}" for name in NAMES) + "   zeros")
        for lam, w in zip(lambdas, weights, strict=True):
            print(f"   {lam:>6} " + row(w, 9) + f"   {int(np.sum(w == 0)):>5}")
    plain = LinearRegression().fit(xs, y_train).weights
    print("        0 " + row(plain, 9) + "   (the plain line)")


def part_4_exact_zeros(xs, y_train):
    print("\n4. Exact zeros: the lasso at λ = 0.3, the five noise columns")
    print("   (8 columns: the miles column left out, so that both walks can reach the same line)")
    keep = [0, 2, 3, 4, 5, 6, 7, 8]
    x8 = xs[:, keep]
    line = Lasso(0.3, standardize=False).fit(x8, y_train)
    print("   coordinate descent (soft threshold): ", [float(w) + 0.0 for w in line.weights[3:]])
    print(f"      km {line.weights[0]:.4f}, exact zeros: {int(np.sum(line.weights == 0))} of 8")
    for eta in (0.1, 0.01):
        _, w = lasso_by_subgradient(x8, y_train, 0.3, learning_rate=eta, steps=2_000)
        print(
            f"   plain gradient descent, η = {eta}, 2,000 steps (η × λ = {eta * 0.3:.3f}): ",
            np.round(w[3:], 5).tolist(),
        )
        print(
            f"      km {w[0]:.4f}, exact zeros: {int(np.sum(w == 0))} of 8, "
            f"largest noise weight {np.abs(w[3:]).max():.5f}"
        )


def part_5_choose(x_train, y_train, x_test, y_test, early):
    print("\n5. Choosing λ by time: learn on the orders before May 2018, score on May")
    xa, ya, xv, yv = x_train[early], y_train[early], x_train[~early], y_train[~early]
    makers = {"lasso": lambda lam: Lasso(lam), "ridge": lambda lam: Ridge(lam)}
    print("   May RMSE (days)")
    print("        λ " + "".join(f"{lam:>8}" for lam in GRID))
    best = {}
    for name, make in makers.items():
        scores = [rmse(plain_or(lam, make).fit(xa, ya), xv, yv) for lam in GRID]
        best[name] = GRID[int(np.argmin(scores))]
        print(f"   {name:<6} " + row(scores, 8, 4) + f"   best λ {best[name]}")
    print("   then refit on all training orders with the chosen λ, and the test, once:")
    plain = LinearRegression().fit(x_train, y_train)
    print(f"   plain line           test RMSE {rmse(plain, x_test, y_test):.4f}")
    for name, make in makers.items():
        model = make(best[name]).fit(x_train, y_train)
        zeros = [NAMES[j] for j in np.flatnonzero(model.scaled_weights == 0)]
        print(
            f"   {name} λ = {best[name]:<6}   test RMSE {rmse(model, x_test, y_test):.4f}"
            f"   switched off: {zeros}"
        )
        print("      per spread " + row(model.scaled_weights, 8))


def part_6_criteria(x_train, y_train):
    print("\n6. AIC and BIC along the lasso path (all training orders; lower is better)")
    n = len(y_train)
    print(f"   n = {n:,}; one more weight costs 2 in AIC and ln(n) = {np.log(n):.2f} in BIC")
    print("        λ   weights≠0        AIC          BIC")
    results = []
    for lam in GRID:
        model = plain_or(lam, lambda v: Lasso(v)).fit(x_train, y_train)
        k = 1 + int(np.sum(model.weights != 0))  # the bias plus the weights that are not 0
        aic, bic = information_criteria(y_train, model.predict(x_train), k)
        results.append((lam, k, aic, bic))
        print(f"   {lam:>6}   {k - 1:>9}   {aic:>10.1f}   {bic:>10.1f}")
    print(
        f"   lowest AIC at λ = {min(results, key=lambda r: r[2])[0]}, "
        f"lowest BIC at λ = {min(results, key=lambda r: r[3])[0]}"
    )


def part_7_few_rows(x_train, y_train, early):
    print(
        "\n7. Few rows: lines learned from a few random orders of the training part, scored on May"
    )
    print("   (8 columns: the miles column left out; median May RMSE of 50 draws, seed 7)")
    keep = [0, 2, 3, 4, 5, 6, 7, 8]
    xa, ya = x_train[early][:, keep], y_train[early]
    xv, yv = x_train[~early][:, keep], y_train[~early]
    rng = np.random.default_rng(7)
    print("   orders     λ " + "".join(f"{lam:>8}" for lam in GRID))
    for size in (30, 100, 1_000):
        scores = {lam: [] for lam in GRID}
        for _ in range(50):
            pick = rng.choice(len(ya), size, replace=False)
            for lam in GRID:
                model = plain_or(lam, lambda v: Lasso(v)).fit(xa[pick], ya[pick])
                scores[lam].append(rmse(model, xv, yv))
        medians = [float(np.median(scores[lam])) for lam in GRID]
        print(f"   {size:>6} lasso " + row(medians, 8, 3))
    print(
        f"   always the training part's average: May RMSE {np.sqrt(np.mean((ya.mean() - yv) ** 2)):.3f}"
    )


def part_8_net_and_times(x_train, y_train, xs):
    print("\n8. The elastic net with the near-copies, and the times (77,453 orders, 9 columns)")
    for sweeps in (100, 10_000):
        net = ElasticNet(0.15, 0.15, max_sweeps=sweeps).fit(x_train, y_train)
        print(f"   elastic net l1 = l2 = 0.15, at most {sweeps:>6} sweeps, used {net.sweeps}:")
        print("      per spread " + row(net.scaled_weights, 8))
    lasso = Lasso(0.15).fit(x_train, y_train).scaled_weights
    print("   lasso λ = 0.15, for comparison:")
    print("      per spread " + row(lasso, 8))
    reference = ScikitElasticNet(
        alpha=0.15 / 2 + 0.15, l1_ratio=(0.15 / 2) / 0.225, max_iter=10_000
    )
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        reference.fit(xs, y_train)
    print(
        f"   scikit-learn ElasticNet: km {reference.coef_[0]:.3f}, miles {reference.coef_[1]:.3f}, "
        f"{reference.n_iter_} rounds, warnings: {len(caught)}"
    )
    print("   times, median of 5 (64 threads of OpenBLAS; a shared server)")
    jobs = [
        ("ridge λ = 0.1, formula", lambda: Ridge(0.1).fit(x_train, y_train)),
        (
            "ridge λ = 0.1, gradient descent η = 0.4",
            lambda: Ridge(0.1, method="gd", learning_rate=0.4).fit(x_train, y_train),
        ),
        (
            "ridge λ = 0.1, coordinate descent",
            lambda: Ridge(0.1, method="cd").fit(x_train, y_train),
        ),
        ("lasso λ = 0.3, ours (coordinate descent)", lambda: Lasso(0.3).fit(x_train, y_train)),
        (
            "lasso λ = 0.3, scikit-learn Lasso(alpha=0.15)",
            lambda: ScikitLasso(alpha=0.15).fit(xs, y_train),
        ),
        ("lasso path, 9 prices, ours", lambda: regularization_path(x_train, y_train, GRID[:-1])),
    ]
    for name, job in jobs:
        timing = time_call(job, repeats=5)
        print(f"   {name:<48} {timing.median * 1000:>9.1f} ms")
    steps = Ridge(0.1, method="gd", learning_rate=0.4).fit(x_train, y_train).steps
    sweeps = Ridge(0.1, method="cd").fit(x_train, y_train).steps
    lasso_sweeps = Lasso(0.3).fit(x_train, y_train).sweeps
    print(
        f"   ridge by gradient descent took {steps} steps, by coordinate descent {sweeps} sweeps; "
        f"the lasso {lasso_sweeps} sweeps"
    )


def part_9_separable():
    print("\n9. Yes or no: four orders that a line separates perfectly (late = 0, 0, 1, 1)")
    x = np.array([[0.5], [1.0], [1.5], [2.0]])
    y = np.array([0.0, 0.0, 1.0, 1.0])
    plain = LogisticRegression(learning_rate=4.0, max_steps=10_000).fit(x, y)  # as on that page
    print(
        f"   no price, 10,000 steps: weight {plain.weights[0]:.2f} per thousand km, still growing"
    )
    print("   with an L2 price on the weight per thousand km (inputs not standardized):")
    for l2 in (0.1, 0.01, 0.001):
        model = PenalizedLogisticRegression(l2=l2, standardize=False).fit(x, y)
        reference = ScikitLogisticRegression(alpha=2 * 4 * l2, tol=1e-12).fit(x, y)
        print(
            f"   L2 price {l2:<6}: weight {model.weights[0]:7.3f} after {model.steps:>6} steps "
            f"(scikit-learn alpha = {2 * 4 * l2:.3f}: {reference.coef_[0, 0]:7.3f})"
        )


def main():
    part_0_three_orders()
    x_train, y_train, x_test, y_test, early = load()
    xs = Standardizer().fit_transform(x_train)
    part_1_data(x_train, y_train, x_test, early)
    part_2_plain(xs, y_train)
    part_3_path(x_train, y_train, xs)
    part_4_exact_zeros(xs, y_train)
    part_5_choose(x_train, y_train, x_test, y_test, early)
    part_6_criteria(x_train, y_train)
    part_7_few_rows(x_train, y_train, early)
    part_8_net_and_times(x_train, y_train, xs)
    part_9_separable()


if __name__ == "__main__":
    main()
