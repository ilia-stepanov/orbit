"""Overfitting, bias and variance: a model too simple, a model too flexible, and their curves.

Run (from the project folder, ~/orbit):

    uv run python labs/102-overfitting-bias-and-variance/bias_variance.py          # everything
    uv run python labs/102-overfitting-bias-and-variance/bias_variance.py wave     # parts 0-4
    uv run python labs/102-overfitting-bias-and-variance/bias_variance.py shop     # parts 5-7
    uv run python labs/102-overfitting-bias-and-variance/bias_variance.py bias --n-train 40
                                         # part 1 alone, with your own training size or noise
                                         # (--n-train: inputs per set, default 20;
                                         #  --noise: spread of the noise, default 0.3)

Parts 0 to 4 use made-up data and need nothing but NumPy and scikit-learn (about 30 seconds).
Parts 5 to 7 read the shop's database (the PostgreSQL container `orbit-postgres` must be
running; nothing is written to it) and take about three minutes. No graphics card.

It uses the finished code of the course: src/scratch/linear/linear_regression.py (the line
by least squares, the MSE and RMSE), src/scratch/linear/regularization.py (ridge, the L2
price), src/scratch/linear/linear_regression_gd.py (Standardizer) and
src/orbit/models/delivery/duration.py (the delivery times and the cut by time).

What the script does:
    0. A made-up wave with a known truth: y = sin(2πx) + noise, 20 inputs at equal steps,
       noise with a spread of 0.3. One training set (seed 0) and one validation set (seed 1).
       Fits polynomials of degree 0 to 15 (curves with more and more bends) and prints the
       training error and the validation error for each degree: the validation curve.
    1. Bias and variance, computed: 2,000 fresh training sets of the same wave (seed 102),
       one polynomial of each degree per set. From the 2,000 curves it computes the bias²
       (how far the average curve is from the truth), the variance (how much the curves
       differ from their average) and the noise (0.3² = 0.09, known because we made it), and
       checks that their sum equals the error measured on fresh points.
    2. Learning curves on the wave: the error on the training set and on fresh points as the
       training set grows from 20 to 1,280 inputs, for a straight line (degree 1, too
       simple), degree 3 (about right) and degree 15 (too flexible); 500 sets per size.
    3. A price on the weights against variance: degree 15 on 20 inputs with ridge prices λ
       from 0 to 1 (the L2 price of 'Regularization: L1 and L2'); bias², variance and error.
    4. The reference: scikit-learn's validation_curve and learning_curve on the same data
       give the same numbers as our own loops.
    5. The shop: the delivery times of 'Linear regression in one formula' with three inputs
       (distance, weight, promised days), the 77,453 training orders bought before 1 June
       2018, split at random into 80% to learn from and 20% to validate on, five times
       (seeds 0 to 4). Models from too simple to too flexible: always the average, the
       straight line, and k nearest neighbours with k from 1000 down to 1. Training and
       validation RMSE, averaged over the five splits: the validation curve of the shop.
    6. Learning curves on the shop: the line and k nearest neighbours (k = 5 and k = 100)
       learned from 100 up to 61,963 orders, scored on the same validation orders.
    7. The same models validated by time instead (learn before May 2018, score on May):
       the gap changes sign, because May was an easier month for every model.
    (scikit-learn's validation_curve is also run on the shop for one split, as a check.)

Words used below:
    training set    the examples a model learns from
    validation set  examples kept aside to score the model; never used to learn
    MSE, RMSE       mean squared error, the average of (prediction − truth)²; RMSE is its
                    square root, back in the units of the target (days on the shop)
    polynomial of degree d   b + w₁ u + w₂ u² + … + w_d u^d: a curve with up to d − 1 bends;
                    degree 0 is a flat line (the average), degree 1 a straight line
    u               the input moved to the range −1 to 1 (u = 2x − 1), so that u to the 15th
                    power stays between −1 and 1 and the least-squares solve stays accurate
    capacity        how many different shapes a model can take: the degree here, 1 ÷ k for
                    nearest neighbours
    bias²           the squared distance between the average prediction (over many training
                    sets) and the truth: the error that stays however many sets you average
    variance        how much the predictions of models learned on different training sets
                    spread around their average: the error that comes from the luck of the set
    noise           the part of y that no model can predict from x (here the random 0.3)
    gap             validation error − training error (the generalization gap)
    k nearest neighbours   predict the average delivery time of the k training orders whose
                    inputs are closest; k = 1 copies one order, k = 1000 averages many
    seed            the start of a random number generator: the same seed, the same numbers
"""

import argparse
import time
import warnings

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression as ScikitLinearRegression
from sklearn.model_selection import learning_curve, validation_curve
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures

from scratch.linear.linear_regression import LinearRegression, mean_squared_error
from scratch.linear.linear_regression_gd import Standardizer
from scratch.linear.regularization import Ridge

# ---------------------------------------------------------------------------------------
# The made-up wave
# ---------------------------------------------------------------------------------------

NOISE = 0.3  # the spread (standard deviation) of the random part of y
N_TRAIN = 20  # inputs in one training set
DEGREES = range(16)  # degree 0 (the average) to 15 (a curve that can bend 14 times)
DRAWS = 2_000  # fresh training sets for the bias and variance of part 1
# Where the models are scored: 201 points at equal steps from 0 to 1, the same range as the
# training inputs. Staying inside that range keeps the question "how well does the model
# fill the space between its examples?" and not "how well does it guess outside them?".
GRID = np.linspace(0.0, 1.0, 201)


def truth(x):
    """The true curve, which a real problem never shows us: sin(2πx), one wave from 0 to 1.

    In: an array of inputs x between 0 and 1.  Out: the true y for each, between −1 and 1.
    """
    return np.sin(2 * np.pi * x)


def equal_steps(n: int) -> np.ndarray:
    """n inputs at equal steps from 0 to 1, both ends included: i ÷ (n − 1) for i = 0 … n − 1.

    Example: n = 5 gives 0, 0.25, 0.5, 0.75, 1. The inputs are the same in every training
    set (like measuring at the same 20 moments every day); only the noise changes.
    """
    return np.linspace(0.0, 1.0, n)


def noisy(x, rng: np.random.Generator) -> np.ndarray:
    """The answers a training or validation set sees: the truth plus fresh noise.

    In: inputs x and a random generator.  Out: truth(x) + a normal random number of
    spread NOISE for each input (rng.normal(0, NOISE, size): mean 0, spread 0.3 by default).
    """
    return truth(x) + rng.normal(0.0, NOISE, len(x))


def poly_columns(x, degree: int) -> np.ndarray:
    """The input columns of a polynomial: u, u², …, u^degree, with u = 2x − 1.

    In: inputs x (n numbers), a degree d ≥ 0.  Out: a table of shape (n, d).
    Degree 0 gives a table with no columns: the line is then its bias alone, the average.
    The polynomial is still a linear model: each column times a weight, added up, so the
    least-squares line of 'Linear regression in one formula' fits it unchanged.
    """
    u = 2 * np.asarray(x, dtype=float) - 1
    return (
        np.column_stack([u**p for p in range(1, degree + 1)]) if degree else np.empty((len(u), 0))
    )


def fit_poly(x, y, degree: int) -> LinearRegression:
    """Fit a polynomial of the given degree by least squares (our LinearRegression, lstsq).

    lstsq works on the table directly instead of forming Xᵀ X, which matters here: the
    columns u¹⁴ and u¹⁵ are nearly the same shape, and forming Xᵀ X would square that trouble.
    """
    return LinearRegression(method="lstsq").fit(poly_columns(x, degree), y)


def text_plot(
    labels, series: dict[str, list[float]], top: float, bottom: float = 0.0, height: int = 12
) -> None:
    """Print a small picture of several curves, one column of characters per x value.

    In:  labels  the x values (printed under the picture, at most 4 characters each)
         series  {marker character: list of y values, one per label}
         top     the y value of the top row; anything higher is drawn as '^' on the top row
         bottom  the y value of the bottom row; anything lower is drawn as '_' on it
         height  the number of rows
    Two different markers in the same cell are drawn as '*'.
    """
    width = 5  # characters per x value
    rows = [[" "] * (width * len(labels)) for _ in range(height)]
    for marker, values in series.items():
        for i, value in enumerate(values):
            # Which row: 0 at the bottom, height − 1 at the top, by rounding to the nearest.
            level = round((value - bottom) / (top - bottom) * (height - 1))
            char = "^" if level > height - 1 else "_" if level < 0 else marker
            level = min(max(level, 0), height - 1)
            cell = rows[height - 1 - level]
            position = width * i + width // 2
            cell[position] = char if cell[position] in (" ", char) else "*"
    for r, row in enumerate(rows):
        y_value = top - (top - bottom) * r / (height - 1)
        print(f"   {y_value:6.2f} |{''.join(row)}")
    print("          +" + "-" * (width * len(labels)))
    print("           " + "".join(f"{label!s:^{width}}" for label in labels))


# ---------------------------------------------------------------------------------------
# Part 0: one training set, sixteen degrees
# ---------------------------------------------------------------------------------------


def part_0_validation_curve():
    """Training and validation MSE for degree 0 to 15 on one training set of 20 inputs."""
    print(
        f"\n0. The made-up wave: y = sin(2πx) + noise (spread {NOISE}); polynomials of degree 0 to 15"
    )
    x = equal_steps(N_TRAIN)
    y = noisy(x, np.random.default_rng(0))  # the one training set of this part (seed 0)
    y_val = noisy(GRID, np.random.default_rng(1))  # 201 validation points (seed 1)
    print(
        f"   training set: {N_TRAIN} inputs at equal steps (seed 0); validation: 201 fresh points (seed 1)"
    )
    print(
        f"   noise variance {NOISE}² = {NOISE**2:.4g}: the smallest expected MSE any model can reach"
    )
    print("   degree  training MSE  validation MSE  gap")
    train, val = [], []
    for d in DEGREES:
        model = fit_poly(x, y, d)
        train.append(mean_squared_error(y, model.predict(poly_columns(x, d))))
        val.append(mean_squared_error(y_val, model.predict(poly_columns(GRID, d))))
        print(f"   {d:>6}  {train[-1]:12.4f}  {val[-1]:14.4f}  {val[-1] - train[-1]:+.4f}")
    best = int(np.argmin(val))
    print(f"   lowest validation MSE at degree {best}: {val[best]:.4f}")
    print("   the validation curve (t = training MSE, v = validation MSE, * = both, ^ = above 0.6)")
    text_plot(list(DEGREES), {"t": train, "v": val}, top=0.6)


# ---------------------------------------------------------------------------------------
# Part 1: bias² + variance + noise, by refitting on many fresh training sets
# ---------------------------------------------------------------------------------------


def decompose(predictions: np.ndarray, test_mse: float) -> tuple[float, float, float]:
    """Split the expected error of many fitted curves into bias², variance and noise.

    In:  predictions  a table (draws × grid points): row r is the curve learned from set r
         test_mse     the MSE measured against fresh noisy answers, averaged over the draws
    Out: (bias², variance, bias² + variance + noise)
    bias²     = average over the grid of (average prediction − truth)²
    variance  = average over the grid of the variance of the predictions across the draws
    """
    average_curve = predictions.mean(axis=0)  # the curve you would get from infinitely many sets
    bias2 = float(np.mean((average_curve - truth(GRID)) ** 2))
    variance = float(np.mean(predictions.var(axis=0)))  # var over draws, then mean over grid
    return bias2, variance, bias2 + variance + NOISE**2


def refit_many(
    degree: int, rng: np.random.Generator, n: int | None = None, draws: int = DRAWS, lam=None
):
    """Learn one curve on each of `draws` fresh training sets; return their predictions.

    In:  degree, a random generator, the training size n (None: N_TRAIN), the number of
         sets, and a ridge price lam (None: the plain least-squares fit).
    Out: (predictions on GRID, shape draws × 201; average training MSE; average test MSE)
    The test MSE of each draw is measured on fresh noisy answers at the grid points, so it is
    the real thing that bias² + variance + noise is supposed to equal.
    """
    x = equal_steps(N_TRAIN if n is None else n)
    columns, grid_columns = poly_columns(x, degree), poly_columns(GRID, degree)
    predictions = np.empty((draws, len(GRID)))
    train_mse, test_mse = [], []
    for r in range(draws):
        y = noisy(x, rng)
        model = (LinearRegression(method="lstsq") if lam is None else Ridge(lam)).fit(columns, y)
        predictions[r] = model.predict(grid_columns)
        train_mse.append(mean_squared_error(y, model.predict(columns)))
        test_mse.append(mean_squared_error(noisy(GRID, rng), predictions[r]))
    return predictions, float(np.mean(train_mse)), float(np.mean(test_mse))


def part_1_bias_variance():
    """Bias², variance and noise for every degree, from 2,000 fresh training sets."""
    print(
        f"\n1. Bias² + variance + noise: {DRAWS:,} fresh training sets of {N_TRAIN} inputs, "
        f"noise spread {NOISE} (seed 102)"
    )
    print("   degree  training MSE  test MSE  bias²    variance  noise  bias²+var+noise")
    rng = np.random.default_rng(102)
    rows = {}
    for d in DEGREES:
        predictions, train_mse, test_mse = refit_many(d, rng)
        bias2, variance, total = decompose(predictions, test_mse)
        rows[d] = (train_mse, test_mse, bias2, variance)
        print(
            f"   {d:>6}  {train_mse:12.4f}  {test_mse:8.4f}  {bias2:.4f}   {variance:.4f}    "
            f"{NOISE**2:.2f}   {total:.4f}"
        )
        if d in (1, 15):
            # How far apart the 2,000 curves are at two inputs: the middle and the right end.
            for xi in (0.5, 1.0):
                i = int(np.argmin(np.abs(GRID - xi)))
                low, high = np.percentile(predictions[:, i], [5, 95])
                print(
                    f"           at x = {GRID[i]:.3f} (truth {truth(GRID[i]):+.3f}): average "
                    f"prediction {predictions[:, i].mean():+.3f}, 90% of the curves between "
                    f"{low:+.3f} and {high:+.3f}"
                )
    best = min(rows, key=lambda d: rows[d][1])
    print(f"   lowest test MSE at degree {best}: {rows[best][1]:.4f}")
    print("   bias² (b) and variance (v) by degree, ^ = above 0.3")
    text_plot(
        list(DEGREES),
        {"b": [rows[d][2] for d in DEGREES], "v": [rows[d][3] for d in DEGREES]},
        top=0.3,
        height=10,
    )


# ---------------------------------------------------------------------------------------
# Part 2: learning curves on the wave
# ---------------------------------------------------------------------------------------


def part_2_learning_curves():
    """Average training and test MSE as the training set grows, for degrees 1, 3 and 15."""
    sizes = [20, 40, 80, 160, 320, 640, 1280]
    print("\n2. Learning curves on the wave: 500 training sets per size (seed 2)")
    rng = np.random.default_rng(2)
    curves = {}
    for d in (1, 3, 15):
        print(f"   degree {d}:  size  training MSE  test MSE  gap     bias²   variance")
        curves[d] = []
        for n in sizes:
            predictions, train_mse, test_mse = refit_many(d, rng, n=n, draws=500)
            bias2, variance, _ = decompose(predictions, test_mse)
            curves[d].append((train_mse, test_mse))
            print(
                f"             {n:>5}  {train_mse:11.4f}  {test_mse:8.4f}  {test_mse - train_mse:+.4f}  "
                f"{bias2:.4f}  {variance:.4f}"
            )
    for d in (1, 15):
        print(
            f"   learning curve of degree {d} (t = training MSE, v = test MSE, ^ = above 0.4; x: size)"
        )
        text_plot(
            sizes,
            {"t": [a for a, _ in curves[d]], "v": [b for _, b in curves[d]]},
            top=0.4,
            height=9,
        )


# ---------------------------------------------------------------------------------------
# Part 3: ridge against variance
# ---------------------------------------------------------------------------------------


def part_3_ridge():
    """Degree 15 on 20 inputs, with ridge prices from 0 up: variance falls, bias² rises."""
    print(
        f"\n3. Degree 15 on {N_TRAIN} inputs with an L2 price λ (our Ridge; 2,000 sets per λ, seed 3)"
    )
    print("   λ        training MSE  test MSE  bias²   variance")
    rng = np.random.default_rng(3)
    for lam in (None, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1.0):
        predictions, train_mse, test_mse = refit_many(15, rng, lam=lam)
        bias2, variance, _ = decompose(predictions, test_mse)
        label = "0 (plain)" if lam is None else f"{lam:g}"
        print(f"   {label:<9} {train_mse:12.4f}  {test_mse:8.4f}  {bias2:.4f}  {variance:.4f}")


# ---------------------------------------------------------------------------------------
# Part 4: the same curves from scikit-learn
# ---------------------------------------------------------------------------------------


def part_4_reference():
    """scikit-learn's validation_curve and learning_curve against our loops, on one dataset."""
    print("\n4. The reference: scikit-learn's validation_curve and learning_curve")
    # validation_curve: the 20 training inputs of part 0 and its 201 validation points in
    # one table; cv = one (training rows, validation rows) pair, so no folds are drawn.
    x = equal_steps(N_TRAIN)
    y = noisy(x, np.random.default_rng(0))
    y_val = noisy(GRID, np.random.default_rng(1))
    u_all = (2 * np.r_[x, GRID] - 1).reshape(-1, 1)
    y_all = np.r_[y, y_val]
    split = [(np.arange(N_TRAIN), np.arange(N_TRAIN, len(y_all)))]
    # PolynomialFeatures(include_bias=False) makes the columns u, u², …; the pipeline feeds
    # them to scikit-learn's LinearRegression. scoring "neg_mean_squared_error" returns −MSE
    # (scikit-learn always maximizes a score, so errors come with a minus sign).
    pipe = make_pipeline(PolynomialFeatures(include_bias=False), ScikitLinearRegression())
    degrees = list(range(1, 16))  # degree 0 has no columns, which PolynomialFeatures refuses
    train_scores, val_scores = validation_curve(
        pipe,
        u_all,
        y_all,
        param_name="polynomialfeatures__degree",
        param_range=degrees,
        cv=split,
        scoring="neg_mean_squared_error",
    )
    ours_val = [
        mean_squared_error(y_val, fit_poly(x, y, d).predict(poly_columns(GRID, d))) for d in degrees
    ]
    ours_train = [
        mean_squared_error(y, fit_poly(x, y, d).predict(poly_columns(x, d))) for d in degrees
    ]
    worst = max(
        np.max(np.abs(-val_scores[:, 0] - ours_val)),
        np.max(np.abs(-train_scores[:, 0] - ours_train)),
    )
    print(f"   validation_curve, degrees 1-15: largest difference from part 0 = {worst:.1e}")
    for d in (1, 3, 15):
        print(
            f"     degree {d:>2}: scikit-learn training {-train_scores[d - 1, 0]:.4f}, validation "
            f"{-val_scores[d - 1, 0]:.4f}; ours {ours_train[d - 1]:.4f}, {ours_val[d - 1]:.4f}"
        )
    # learning_curve: a pool of 1,280 random inputs in a shuffled order (seed 4) and 201
    # validation points; with shuffle=False, learning_curve learns from the first n rows of
    # the training part, so our loop takes the same first n rows.
    rng = np.random.default_rng(4)
    pool_x = rng.uniform(0.0, 1.0, 1280)
    pool_y = noisy(pool_x, rng)
    u_all = (2 * np.r_[pool_x, GRID] - 1).reshape(-1, 1)
    y_all = np.r_[pool_y, y_val]
    split = [(np.arange(1280), np.arange(1280, len(y_all)))]
    sizes = [20, 40, 80, 160, 320, 640, 1280]
    for d in (1, 3):
        pipe = make_pipeline(
            PolynomialFeatures(degree=d, include_bias=False), ScikitLinearRegression()
        )
        used, train_scores, val_scores = learning_curve(
            pipe,
            u_all,
            y_all,
            train_sizes=sizes,
            cv=split,
            scoring="neg_mean_squared_error",
            shuffle=False,
        )
        ours = []
        for n in used:
            model = fit_poly(pool_x[:n], pool_y[:n], d)
            ours.append(mean_squared_error(y_val, model.predict(poly_columns(GRID, d))))
        difference = np.max(np.abs(-val_scores[:, 0] - ours))
        print(
            f"   learning_curve, degree {d}: validation MSE at sizes {[int(n) for n in used]}: "
            f"{np.round(-val_scores[:, 0], 4).tolist()}; largest difference from our loop {difference:.1e}"
        )
    # Degree 15 on the same random inputs, our loop only: with inputs at random places, the
    # first 20 leave gaps, and a curve that must pass near every point shoots off inside them.
    # (scikit-learn and our solver then disagree in the far digits: both answers are huge.)
    wild = [
        mean_squared_error(
            y_val, fit_poly(pool_x[:n], pool_y[:n], 15).predict(poly_columns(GRID, 15))
        )
        for n in sizes
    ]
    print(
        f"   degree 15 on the same random inputs (our loop): validation MSE {[float(f'{m:.4g}') for m in wild]}"
    )


# ---------------------------------------------------------------------------------------
# The shop
# ---------------------------------------------------------------------------------------

INPUTS = ["distance_km", "weight_kg", "promised_days"]
KS = [1000, 300, 100, 30, 10, 3, 1]  # from the smoothest to the most flexible
SEEDS = range(5)


def rmse(y, prediction) -> float:
    """Root mean squared error in days (our mean_squared_error, then the square root)."""
    return float(np.sqrt(mean_squared_error(y, prediction)))


def load_shop() -> pd.DataFrame:
    """The delivery times of the 77,453 training orders (bought before 1 June 2018).

    Imported here, not at the top, so that the wave parts run without a database.
    The test orders from June on are not touched by this page: they stay for the exam.
    """
    from orbit.models.delivery.duration import load_delivery_times, split_delivery_times

    times = load_delivery_times(inputs=INPUTS)
    train, _test = split_delivery_times(times)
    return train


def random_split(n: int, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Shuffle the row numbers 0 … n − 1 with a seed; 20% to validate on, 80% to learn from."""
    order = np.random.default_rng(seed).permutation(n)
    n_val = n // 5
    return order[n_val:], order[:n_val]  # (learn rows, validation rows)


def score_models(x_learn, y_learn, x_val, y_val, ks=KS) -> dict[str, tuple[float, float]]:
    """Training and validation RMSE of the average, the line and k nearest neighbours.

    In:  inputs and answers to learn from and to validate on (inputs not yet standardized).
    Out: {model name: (training RMSE, validation RMSE)}.
    The inputs are standardized with the numbers of the learning rows only (Standardizer),
    so that one spread of distance (about 590 km) and one spread of promised days (about
    8 days) count alike in the distance between two orders.
    """
    scaler = Standardizer().fit(x_learn)
    z_learn, z_val = scaler.transform(x_learn), scaler.transform(x_val)
    # The average: the same number, the mean of the learning orders, for every order.
    out = {
        "average": (
            rmse(y_learn, np.full(len(y_learn), y_learn.mean())),
            rmse(y_val, np.full(len(y_val), y_learn.mean())),
        )
    }
    # The line: our least-squares LinearRegression on the three standardized inputs.
    line = LinearRegression().fit(z_learn, y_learn)
    out["line"] = (rmse(y_learn, line.predict(z_learn)), rmse(y_val, line.predict(z_val)))
    for k in ks:
        # KNeighborsRegressor(k): the prediction for an order is the plain average delivery
        # time of the k learning orders nearest to it (straight-line distance in the three
        # standardized inputs). n_jobs=4: use four processor cores, not all of the shared server.
        knn = KNeighborsRegressor(n_neighbors=k, n_jobs=4).fit(z_learn, y_learn)
        # On its own learning rows, each order is its own nearest neighbour: that is why k = 1
        # has almost no training error (only orders with exactly the same inputs differ).
        out[f"k = {k}"] = (rmse(y_learn, knn.predict(z_learn)), rmse(y_val, knn.predict(z_val)))
    return out


def part_5_shop_validation_curve(train: pd.DataFrame):
    """The validation curve of the shop: average, line, k nearest neighbours; five splits."""
    x, y = train[INPUTS].to_numpy(), train["delivery_days"].to_numpy()
    print(f"\n5. The shop: {len(y):,} training orders (bought before 1 June 2018), inputs {INPUTS}")
    print(
        f"   delivery days: median {np.median(y):.1f}, 99th percentile {np.percentile(y, 99):.1f}, "
        f"longest {y.max():.1f}"
    )
    print("   random split 80% / 20%, five times (seeds 0-4); RMSE in days, average of the five")
    results = []
    start = time.perf_counter()
    for seed in SEEDS:
        learn, val = random_split(len(y), seed)
        results.append(score_models(x[learn], y[learn], x[val], y[val]))
    print(f"   ({time.perf_counter() - start:.0f} s for the five splits)")
    print("   model         training RMSE  validation RMSE  gap     validation RMSE of each split")
    names = list(results[0])
    mean_train = {m: np.mean([r[m][0] for r in results]) for m in names}
    mean_val = {m: np.mean([r[m][1] for r in results]) for m in names}
    for m in names:
        each = " ".join(f"{r[m][1]:.2f}" for r in results)
        print(
            f"   {m:<12} {mean_train[m]:14.3f}  {mean_val[m]:15.3f}  {mean_val[m] - mean_train[m]:+.3f}  {each}"
        )
    print(
        "   the validation curve (t = training RMSE, v = validation RMSE, _ = below 6; left = simplest)"
    )
    labels = ["avg", "line"] + [f"k={k}" if k < 1000 else "k=1k" for k in KS]
    text_plot(
        labels,
        {"t": [mean_train[m] for m in names], "v": [mean_val[m] for m in names]},
        top=13.0,
        bottom=6.0,
        height=15,
    )
    return x, y


def part_6_shop_learning_curves(x, y):
    """Learning curves on the shop: line, k = 5 and k = 100, from 100 to 61,963 orders."""
    sizes = [100, 300, 1_000, 3_000, 10_000, 30_000, 61_963]
    print("\n6. Learning curves on the shop: learn from the first n orders of a shuffled 80%")
    print("   (validation: the same 20%; five splits, seeds 0-4; RMSE in days, averages)")
    table = {name: [] for name in ("line", "k = 5", "k = 100")}
    for n in sizes:
        rows = []
        for seed in SEEDS:
            learn, val = random_split(len(y), seed)
            part = learn[:n]  # the learning rows are already in a random order
            rows.append(score_models(x[part], y[part], x[val], y[val], ks=[5, 100]))
        for name, curve in table.items():
            # The averages over the five splits of (training RMSE, validation RMSE).
            curve.append((np.mean([r[name][0] for r in rows]), np.mean([r[name][1] for r in rows])))
    for name, curve in table.items():
        print(f"   {name}:")
        print("      orders  training RMSE  validation RMSE  gap")
        for n, (tr, va) in zip(sizes, curve):
            print(f"      {n:>6,}  {tr:13.3f}  {va:15.3f}  {va - tr:+.3f}")
    for name in ("line", "k = 5"):
        print(f"   learning curve of {name} (t = training, v = validation; x: thousands of orders)")
        labels = [f"{n / 1000:.3g}" for n in sizes]
        text_plot(
            labels,
            {"t": [a for a, _ in table[name]], "v": [b for _, b in table[name]]},
            top=11.0,
            bottom=6.0,
            height=11,
        )


def part_7_by_time(train: pd.DataFrame):
    """Validation by time: learn before 1 May 2018, score on May. The gap changes sign."""
    print("\n7. Validated by time instead: learn on the orders before 1 May 2018, score on May")
    early = train["order_purchase_timestamp"] < pd.Timestamp("2018-05-01")
    a, v = train[early], train[~early]
    print(f"   learn {len(a):,} orders, validate on {len(v):,} May orders")
    out = score_models(
        a[INPUTS].to_numpy(),
        a["delivery_days"].to_numpy(),
        v[INPUTS].to_numpy(),
        v["delivery_days"].to_numpy(),
        ks=[100, 1],
    )
    print("   model      training RMSE  May RMSE  gap")
    for m, (tr, va) in out.items():
        print(f"   {m:<9} {tr:14.3f}  {va:8.3f}  {va - tr:+.3f}")


def shop_reference(x, y):
    """scikit-learn's validation_curve for k nearest neighbours on split 0, as a check."""
    learn, val = random_split(len(y), 0)
    scaler = Standardizer().fit(x[learn])
    z = scaler.transform(x)
    ks = [100, 10, 1]
    # scoring "neg_root_mean_squared_error": −RMSE; cv: our split 0 as the one (learn, validate) pair.
    train_scores, val_scores = validation_curve(
        KNeighborsRegressor(n_jobs=4),
        z,
        y,
        param_name="n_neighbors",
        param_range=ks,
        cv=[(learn, val)],
        scoring="neg_root_mean_squared_error",
    )
    ours = score_models(x[learn], y[learn], x[val], y[val], ks=ks)
    print("\n   check: scikit-learn's validation_curve on split 0 (k = 100, 10, 1)")
    for i, k in enumerate(ks):
        print(
            f"     k = {k:>3}: scikit-learn training {-train_scores[i, 0]:.3f}, validation "
            f"{-val_scores[i, 0]:.3f}; ours {ours[f'k = {k}'][0]:.3f}, {ours[f'k = {k}'][1]:.3f}"
        )


def main():
    """Run the parts asked for on the command line (see the top of the file)."""
    global N_TRAIN, NOISE  # the two settings of the wave that --n-train and --noise change
    parser = argparse.ArgumentParser(description="Overfitting, bias and variance")
    parser.add_argument("parts", nargs="?", default="all", choices=["all", "wave", "shop", "bias"])
    parser.add_argument("--n-train", type=int, default=N_TRAIN, help="inputs per training set")
    parser.add_argument("--noise", type=float, default=NOISE, help="spread of the noise")
    args = parser.parse_args()
    N_TRAIN, NOISE = args.n_train, args.noise
    warnings.filterwarnings("ignore", category=FutureWarning)  # keep the output readable
    if args.parts == "bias":  # part 1 alone, for your own settings (practice step 4)
        part_1_bias_variance()
    if args.parts in ("wave", "all"):
        part_0_validation_curve()
        part_1_bias_variance()
        part_2_learning_curves()
        part_3_ridge()
        part_4_reference()
    if args.parts in ("shop", "all"):
        train = load_shop()
        x, y = part_5_shop_validation_curve(train)
        shop_reference(x, y)
        part_6_shop_learning_curves(x, y)
        part_7_by_time(train)


if __name__ == "__main__":
    main()
