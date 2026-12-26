"""Break each assumption of a straight line on purpose, see its pattern in the residuals, and
then check the delivery line of 'Linear regression in one formula' the same way.

Run (from the project folder, ~/orbit):

    uv run python labs/071-what-a-straight-line-assumes/assumptions.py          # all parts
    uv run python labs/071-what-a-straight-line-assumes/assumptions.py made-up  # parts 1-5 only
    uv run python labs/071-what-a-straight-line-assumes/assumptions.py shop     # part 6 only

Parts 1 to 5 use made-up data from fixed seeds, so the truth is known and every run prints the
same numbers. Part 6 reads the shop's database (only reads: nothing is written), so the
database container must be running. No graphics card. About 5 seconds in all.

Every line is fitted with the closed formula of 'Linear regression in one formula'
(src/scratch/linear/linear_regression.py, the normal equation solved with np.linalg.solve).

What the script does:
    1. Linearity: data that follow a curve, fitted with a straight line. The residuals, averaged
       in bins of x, make a U. A transformed feature (x squared) removes the U.
    2. Constant variance: errors that grow with x. The residuals make a funnel. A single
       "plus or minus" band is too wide for small x and too narrow for large x. A weighted fit
       trusts the quiet rows more and finds the slope more exactly.
    3. Independent errors: errors that follow each other in time. Neighbouring residuals are
       correlated; the Durbin-Watson statistic says the same. The textbook "plus or minus" of
       the slope is then far too small: measured on 500 made-up series.
    4. Normality of errors: skewed errors. The weights stay right and their "plus or minus"
       stays honest; only the band around a single prediction is lopsided.
    5. Multicollinearity: two inputs that move together. The variance inflation factor (VIF)
       by hand, checked two other ways, and what it predicts: how much the weight wobbles.
    6. The real delivery line: residuals by distance, by predicted days, by month of purchase;
       neighbouring orders and days; the shape of the errors; the VIF of its inputs; and one
       fix for each problem, measured.

Words used below:
    residual     truth minus prediction for one row, y - ŷ: positive = the parcel took longer
                 than the line said. ('Linear regression in one formula' wrote the error the
                 other way, ŷ - y; for squared errors the sign does not matter, for the
                 pictures here it does.)
    bin          a group of rows with similar values of one column; here equal-count groups
                 (each bin holds the same number of rows), cut at the quantiles of that column
    spread       the standard deviation of the residuals in a bin: their typical distance from
                 the bin's mean
    band         prediction plus or minus 2 x the overall RMSE: where about 95% of the truths
                 should fall if the errors were well behaved
    lag-1 correlation   the correlation of each residual with the next one, in time order:
                 0 = neighbours unrelated, close to 1 = each residual repeats the one before
    Durbin-Watson the sum of squared differences of neighbouring residuals divided by the sum
                 of squared residuals: about 2 = unrelated, near 0 = following each other
    standard error (of a weight)   how much the weight would change from one sample of data
                 to another; the textbook formula assumes independent errors of one size
    R²           the share of a column's variance that a line explains: 1 - MSE / variance
    VIF          variance inflation factor of an input: 1 / (1 - R²) of that input regressed
                 on all the other inputs; the variance of its weight is VIF times bigger than
                 if the input were unrelated to the others
    seed         the starting number of a random generator: the same seed, the same numbers
"""

import sys

import numpy as np
import pandas as pd

from scratch.linear.linear_regression import (
    LinearRegression,
    add_bias_column,
    normal_equation,
    root_mean_squared_error,
)

SEEDS = 500  # how many made-up datasets the "what it costs" measurements draw
KM_PER_MILE = 1.609344  # one mile is exactly 1.609344 km, as in 'Linear regression in one formula'


# ----------------------------------------------------------------------------------------
# Small tools used by every part (the tests in tests/test_lab_071_assumptions.py check them)
# ----------------------------------------------------------------------------------------


def residuals_of(line: LinearRegression, x, y) -> np.ndarray:
    """Truth minus prediction for every row: y - ŷ. In: a fitted line, inputs, truths."""
    return np.asarray(y, dtype=np.float64) - line.predict(x)


def binned(values, residuals, bins: int = 10) -> pd.DataFrame:
    """Group the rows into equal-count bins of `values` and describe the residuals in each.

    In:  values     the column to cut into bins (for example x, or the distance)
         residuals  one residual per row
         bins       how many bins (10 = deciles: each bin holds a tenth of the rows)
    Out: a DataFrame with one row per bin, from the smallest values to the largest:
         low, high  the smallest and largest value in the bin
         rows       how many rows fell in it
         mean       the average residual: about 0 everywhere if the line has the right shape
         spread     the standard deviation of the residuals: about equal everywhere if the
                    errors have a constant variance
    """
    frame = pd.DataFrame({"value": np.asarray(values), "residual": np.asarray(residuals)})
    # pd.qcut cuts at the quantiles, so each bin gets the same number of rows; labels=False
    # gives the bin number (0, 1, 2, ...) instead of a text label.
    frame["bin"] = pd.qcut(frame["value"], bins, labels=False, duplicates="drop")
    groups = frame.groupby("bin")
    return pd.DataFrame(
        {
            "low": groups["value"].min(),
            "high": groups["value"].max(),
            "rows": groups["residual"].size(),
            "mean": groups["residual"].mean(),
            "spread": groups["residual"].std(ddof=0),  # ddof=0: divide by n, as in our MSE
        }
    )


def sketch(mean: float, scale: float, width: int = 10) -> str:
    """A text picture of one number: '|' marks 0, '*' marks the number.

    In:  mean   the number to draw (a bin's mean residual)
         scale  the number that reaches the edge (the largest mean, in absolute value)
         width  how many characters each side of 0 has
    Out: a string of 2 x width + 1 characters, for example '     *    |          '.
    """
    cells = [" "] * (2 * width + 1)
    cells[width] = "|"
    position = width + round(width * mean / scale) if scale > 0 else width
    cells[max(0, min(2 * width, position))] = "*"
    return "".join(cells)


def bar(value: float, scale: float, width: int = 20) -> str:
    """A text bar whose length is value / scale of `width` characters: '########'."""
    return "#" * max(1, round(width * value / scale))


def lag1_correlation(residuals) -> float:
    """The correlation of residual i with residual i + 1 (rows already in time order).

    In:  the residuals, oldest first.  Out: a number from -1 to 1.
    Example: (1, 2, 1, -1, -2) pairs (1, 2), (2, 1), (1, -1), (-1, -2): mostly a big value
    next to a big value and a small one next to a small one, so the correlation is positive.
    """
    e = np.asarray(residuals, dtype=np.float64)
    return float(np.corrcoef(e[:-1], e[1:])[0, 1])


def durbin_watson(residuals) -> float:
    """The Durbin-Watson statistic: sum of (e_i - e_(i-1))² divided by sum of e_i².

    In:  the residuals, oldest first.  Out: a number from 0 to 4.
    About 2: neighbours unrelated; near 0: each residual close to the one before (positive
    correlation); near 4: they flip sign from one row to the next. It is about
    2 x (1 - lag-1 correlation) when the residuals average 0.
    Example: (1, 2, 1, -1, -2): differences 1, -1, -2, -1, squares 1 + 1 + 4 + 1 = 7;
    squares of the residuals 1 + 4 + 1 + 1 + 4 = 11; 7 / 11 = 0.64.
    """
    e = np.asarray(residuals, dtype=np.float64)
    return float(np.sum(np.diff(e) ** 2) / np.sum(e**2))  # np.diff: e[1:] - e[:-1]


def r_squared(y, prediction) -> float:
    """The share of the variance of y that the prediction explains: 1 - MSE / variance of y.

    It is what 'Linear regression in one formula' called "the share of the baseline's MSE
    removed": the baseline predicts the average of y, and its MSE is the variance of y.
    """
    y = np.asarray(y, dtype=np.float64)
    mse = np.mean((y - prediction) ** 2)
    return float(1.0 - mse / np.var(y))


def vif(table) -> np.ndarray:
    """The variance inflation factor of every column of `table`, by hand.

    In:  a table of inputs, shape (n, d), WITHOUT the column of ones (d >= 2).
    Out: d numbers. For column j: fit a line that predicts column j from all the other
         columns (with a bias), take its R² (how much of column j the others explain), and
         return 1 / (1 - R²). 1 = the column is unrelated to the others; 10 = 90% of it is
         explained by them; it grows without limit as the column becomes a copy of the others.
    """
    table = np.asarray(table, dtype=np.float64)
    factors = []
    for j in range(table.shape[1]):
        target = table[:, j]  # the column to explain
        others = np.delete(table, j, axis=1)  # every other column
        line = LinearRegression().fit(others, target)
        factors.append(1.0 / (1.0 - r_squared(target, line.predict(others))))
    return np.array(factors)


def vif_from_correlations(table) -> np.ndarray:
    """The same VIFs another way: the diagonal of the inverse of the correlation matrix.

    A known identity of linear algebra (used here only as a check of vif()): if R is the d x d
    table of correlations between the columns, the j-th number on the diagonal of R⁻¹ equals
    1 / (1 - R²_j).
    """
    correlations = np.corrcoef(np.asarray(table, dtype=np.float64), rowvar=False)
    return np.diag(np.linalg.inv(correlations))


def weighted_fit(x, y, weights) -> np.ndarray:
    """A line fitted with a weight per row: rows with a bigger weight count more.

    In:  x (n x d inputs), y (n truths), weights (n positive numbers; usually 1 / variance of
         that row's error, so quiet rows count more than noisy ones).
    Out: w, with w[0] the bias and w[1:] the weights of the inputs.
    It minimizes the sum of weight_i x (y_i - ŷ_i)². Multiplying row i of X and y_i by
    sqrt(weight_i) turns that into an ordinary sum of squares, so the normal equation of
    'Linear regression in one formula' solves it.
    """
    root = np.sqrt(np.asarray(weights, dtype=np.float64))
    xb = add_bias_column(x) * root[:, None]  # [:, None]: one multiplier per row, every column
    return normal_equation(xb, np.asarray(y, dtype=np.float64) * root)


def slope_standard_error(residuals, x) -> float:
    """The textbook "plus or minus" of the slope of a line with one input.

    se(w) = σ / (√n x sd(x)): σ is the size of a typical error (the RMSE of the residuals),
    n the number of rows, sd(x) the standard deviation of x. It is right only if the errors
    are independent and all have the same size.
    """
    e = np.asarray(residuals, dtype=np.float64)
    return float(np.sqrt(np.mean(e**2)) / (np.sqrt(len(e)) * np.std(x)))


def ar1(rng: np.random.Generator, n: int, phi: float) -> np.ndarray:
    """A series of n numbers where each one is phi x the one before plus new noise.

    phi = 0: independent numbers; phi = 0.9: each number keeps 90% of the one before, so the
    series drifts slowly up and down. The new noise is scaled so the series has spread 1.
    """
    noise = rng.normal(scale=np.sqrt(1 - phi**2), size=n)
    series = np.empty(n)
    series[0] = rng.normal()  # the first number: spread 1, like all the others
    for t in range(1, n):
        series[t] = phi * series[t - 1] + noise[t]
    return series


def numbers(values, digits: int = 3) -> str:
    """Numbers as text with a fixed number of decimals, for example '[106.069, 1.001]'."""
    return "[" + ", ".join(f"{v:.{digits}f}" for v in values) + "]"


def print_bins(table: pd.DataFrame, unit: str = "", value_format: str = "{:.1f}") -> None:
    """Print a table of binned(): range, rows, mean residual with a sketch, spread with a bar."""
    scale_mean = float(table["mean"].abs().max())
    scale_spread = float(table["spread"].max())
    print(f"     {'bin of ' + unit:<22} {'rows':>6} {'mean':>7}  {'(0 = |)':<21} {'spread':>6}")
    for row in table.itertuples():
        span = f"{value_format.format(row.low)} to {value_format.format(row.high)}"
        print(
            f"     {span:<22} {row.rows:>6,} {row.mean:>+7.2f}  {sketch(row.mean, scale_mean)} "
            f"{row.spread:>6.2f} {bar(row.spread, scale_spread)}"
        )


# ----------------------------------------------------------------------------------------
# Parts 1 to 5: made-up data with a known truth
# ----------------------------------------------------------------------------------------


def part_1_linearity():
    """A curve fitted with a straight line: the U in the residuals, and the fix."""
    print("1. Linearity: the truth is y = 1 + 0.3 x² + noise, the line is y = b + w x")
    rng = np.random.default_rng(1)
    x = rng.uniform(0, 10, size=1000)  # 1,000 rows, x spread evenly from 0 to 10
    y = 1 + 0.3 * x**2 + rng.normal(scale=1.0, size=1000)  # noise of spread 1
    line = LinearRegression().fit(x, y)
    res = residuals_of(line, x, y)
    print(f"   straight line: y = {line.bias:.2f} + {line.weights[0]:.2f} x, RMSE {res.std():.2f}")
    print("   residuals (truth - line) by tenth of x:")
    print_bins(binned(x, res), "x")
    # The fix: give the line a transformed feature, x², next to x. The model is still linear
    # in its weights (b + w1 x + w2 x²), so the same formula fits it.
    both = np.column_stack([x, x**2])
    curve = LinearRegression().fit(both, y)
    res2 = residuals_of(curve, both, y)
    w1, w2 = curve.weights
    print(f"   with x² as a second input: y = {curve.bias:.2f} + {w1:.2f} x + {w2:.3f} x²")
    print(f"   RMSE {res2.std():.2f} (the noise has spread 1.00); residuals by tenth of x:")
    print_bins(binned(x, res2), "x")


def funnel_data(rng: np.random.Generator, n: int = 1000):
    """y = 2 + 0.5 x + noise whose spread grows with x: 0.2 + 0.3 x (0.2 at x = 0, 3.2 at 10)."""
    x = rng.uniform(0, 10, size=n)
    spread = 0.2 + 0.3 * x
    y = 2 + 0.5 * x + rng.normal(size=n) * spread
    return x, y, spread


def part_2_constant_variance():
    """Errors that grow with x: the funnel, the band that lies, and the weighted fit."""
    print("\n2. Constant variance: y = 2 + 0.5 x + noise, the noise grows from 0.2 to 3.2")
    x, y, _ = funnel_data(np.random.default_rng(2))
    line = LinearRegression().fit(x, y)
    res = residuals_of(line, x, y)
    rmse = float(np.sqrt(np.mean(res**2)))
    print(f"   line: y = {line.bias:.2f} + {line.weights[0]:.3f} x, RMSE {rmse:.2f}")
    print("   residuals by tenth of x (the spread column is the funnel):")
    table = binned(x, res)
    print_bins(table, "x")
    # The band: prediction plus or minus 2 x RMSE. With one error size everywhere it would
    # hold about 95% of the truths in every bin.
    inside = np.abs(res) <= 2 * rmse
    by_bin = pd.Series(inside).groupby(pd.qcut(x, 10, labels=False)).mean()
    print(f"   share of truths inside 'prediction ± 2 x RMSE' (± {2 * rmse:.2f}):")
    print(
        f"     all rows {inside.mean():.1%}; lowest tenth of x {by_bin.iloc[0]:.1%}, "
        f"highest tenth {by_bin.iloc[-1]:.1%}"
    )

    # What it costs, on 500 made-up datasets of the same kind: how much the slope moves.
    ordinary, weighted, formula = [], [], []
    for seed in range(SEEDS):
        xs, ys, ss = funnel_data(np.random.default_rng(1000 + seed))
        fit = LinearRegression().fit(xs, ys)
        ordinary.append(fit.weights[0])
        formula.append(slope_standard_error(residuals_of(fit, xs, ys), xs))
        # Weighted fit: weight = 1 / variance of the row's error. Here we know the spread
        # because we made the data; on real data it is estimated (see the page).
        weighted.append(weighted_fit(xs, ys, 1 / ss**2)[1])
    print(f"   {SEEDS} datasets, true slope 0.5:")
    print(
        f"     ordinary line: average slope {np.mean(ordinary):.4f}, real spread "
        f"{np.std(ordinary):.4f}, textbook ± {np.mean(formula):.4f}"
    )
    print(
        f"     weighted line: average slope {np.mean(weighted):.4f}, real spread "
        f"{np.std(weighted):.4f}"
    )


def part_3_independent_errors():
    """Errors that follow each other in time: correlated neighbours and a lying ± ."""
    print("\n3. Independent errors: 730 days; y = 5 + 2 x + error; x drifts slowly (0.95)")
    print("   lag-1 corr = correlation of each residual with the next; DW = Durbin-Watson")
    print(
        f"   {'errors':<34} {'lag-1 corr':>10} {'DW':>6} {'avg slope':>10} {'real spread':>12} "
        f"{'textbook ±':>11} {'ratio':>6}"
    )
    for phi, name in ((0.0, "independent (phi 0)"), (0.9, "each keeps 90% of yesterday's")):
        one = None
        slopes, formula = [], []
        for seed in range(SEEDS):
            rng = np.random.default_rng(3000 + seed)
            x = ar1(rng, 730, 0.95)  # an input that drifts: a busy season, a quiet one
            error = ar1(rng, 730, phi)  # errors that drift too when phi > 0
            y = 5 + 2 * x + error
            fit = LinearRegression().fit(x, y)
            res = residuals_of(fit, x, y)
            slopes.append(fit.weights[0])
            formula.append(slope_standard_error(res, x))
            if one is None:  # keep the first series to show its residual numbers
                one = (lag1_correlation(res), durbin_watson(res))
        ratio = np.std(slopes) / np.mean(formula)
        print(
            f"   {name:<34} {one[0]:>10.2f} {one[1]:>6.2f} {np.mean(slopes):>10.3f} "
            f"{np.std(slopes):>12.3f} {np.mean(formula):>11.3f} {ratio:>6.1f}"
        )


def part_4_normality():
    """Skewed errors: the weights and their ± stay right; the band does not."""
    print("\n4. Normality: y = 2 + 0.5 x + error, the error bell-shaped or skewed (spread 1)")
    print(
        f"   {'errors':<36} {'above +2σ':>9} {'below -2σ':>9} {'avg slope':>10} "
        f"{'real spread':>12} {'textbook ±':>11}"
    )
    for kind in ("bell-shaped (normal)", "skewed (exponential - 1)"):
        slopes, formula, above, below = [], [], [], []
        for seed in range(SEEDS):
            rng = np.random.default_rng(4000 + seed)
            x = rng.uniform(0, 10, size=1000)
            # The exponential distribution: many small values and a few big ones, mean 1 and
            # spread 1. Minus 1 gives mean 0: most errors a little negative, a few very positive.
            if kind.startswith("bell"):
                error = rng.normal(size=1000)
            else:
                error = rng.exponential(size=1000) - 1
            y = 2 + 0.5 * x + error
            fit = LinearRegression().fit(x, y)
            res = residuals_of(fit, x, y)
            sigma = np.sqrt(np.mean(res**2))
            slopes.append(fit.weights[0])
            formula.append(slope_standard_error(res, x))
            above.append(np.mean(res > 2 * sigma))  # truths far above the line
            below.append(np.mean(res < -2 * sigma))  # truths far below the line
        print(
            f"   {kind:<36} {np.mean(above):>9.2%} {np.mean(below):>9.2%} {np.mean(slopes):>10.4f} "
            f"{np.std(slopes):>12.4f} {np.mean(formula):>11.4f}"
        )
    print("   (a bell curve puts 2.28% of the errors above +2σ and 2.28% below -2σ)")


def collinear_data(rng: np.random.Generator, n: int = 1000, noise: float = 0.1):
    """Three inputs: x1, x2 = x1 + a little noise (a near-copy), x3 unrelated. y = 1 + x1 + x2 + x3."""
    x1 = rng.normal(size=n)
    x2 = x1 + rng.normal(scale=noise, size=n)
    x3 = rng.normal(size=n)
    table = np.column_stack([x1, x2, x3])
    y = 1 + x1 + x2 + x3 + rng.normal(size=n)
    return table, y


def part_5_multicollinearity():
    """The VIF by hand, two checks, and the wobble of the weights it predicts."""
    print(
        "\n5. Multicollinearity: x2 = x1 + noise (spread 0.1), x3 unrelated; y = 1 + x1 + x2 + x3"
    )
    table, _ = collinear_data(np.random.default_rng(5))  # the inputs only
    print(f"   correlation of x1 and x2: {np.corrcoef(table[:, 0], table[:, 1])[0, 1]:.4f}")
    by_hand = vif(table)
    print(f"   VIF by hand (1 / (1 - R²) of each column on the others): {numbers(by_hand)}")
    check = numbers(vif_from_correlations(table))
    print(f"   VIF from the inverse of the correlation matrix:          {check}")
    # A third check with scikit-learn's own line and R² (a well-known library; this lab may
    # import it, src/scratch may not).
    from sklearn.linear_model import LinearRegression as SkLinearRegression

    sk = []
    for j in range(table.shape[1]):
        others = np.delete(table, j, axis=1)
        r2 = SkLinearRegression().fit(others, table[:, j]).score(others, table[:, j])
        sk.append(1 / (1 - r2))
    print(f"   VIF with scikit-learn's LinearRegression and R²:         {numbers(sk)}")
    try:  # statsmodels has a ready-made VIF; it is not a dependency of the project
        from statsmodels.stats.outliers_influence import variance_inflation_factor

        with_ones = add_bias_column(table)
        sm = [variance_inflation_factor(with_ones, j) for j in (1, 2, 3)]
        print(f"   VIF with statsmodels:                                    {numbers(sm)}")
    except ImportError:
        print("   statsmodels is not installed: that check is skipped")

    # What the VIF predicts: the weight of x1 wobbles sqrt(VIF) times more than it would if
    # x1 were unrelated to the others. Measured on 500 datasets, against the same data with
    # x2 made independent of x1 (noise huge compared with x1: here a fresh column).
    near, apart, rmse_near, rmse_apart = [], [], [], []
    for seed in range(SEEDS):
        rng = np.random.default_rng(5000 + seed)
        t, yy = collinear_data(rng)
        fit = LinearRegression().fit(t[:800], yy[:800])  # learn on 800 rows, score on 200
        near.append(fit.weights[0])
        rmse_near.append(root_mean_squared_error(yy[800:], fit.predict(t[800:])))
        t2 = t.copy()
        t2[:, 1] = rng.normal(size=len(t))  # x2 unrelated to x1 this time
        y2 = 1 + t2.sum(axis=1) + rng.normal(size=len(t))
        fit2 = LinearRegression().fit(t2[:800], y2[:800])
        apart.append(fit2.weights[0])
        rmse_apart.append(root_mean_squared_error(y2[800:], fit2.predict(t2[800:])))
    ratio = np.std(near) / np.std(apart)
    print(f"   {SEEDS} datasets, true weight of x1 = 1:")
    print(
        f"     x2 a near-copy of x1: weight of x1 averages {np.mean(near):.3f}, spread "
        f"{np.std(near):.3f}, smallest {np.min(near):.2f}, largest {np.max(near):.2f}; "
        f"test RMSE {np.mean(rmse_near):.3f}"
    )
    print(
        f"     x2 unrelated to x1:   weight of x1 averages {np.mean(apart):.3f}, spread "
        f"{np.std(apart):.3f}; test RMSE {np.mean(rmse_apart):.3f}"
    )
    print(f"     spread ratio {ratio:.1f}; square root of the VIF of x1: {np.sqrt(by_hand[0]):.1f}")


# ----------------------------------------------------------------------------------------
# Part 6: the delivery line of 'Linear regression in one formula'
# ----------------------------------------------------------------------------------------


def part_6_shop():
    """Check the real delivery line for each assumption, and measure one fix for each problem."""
    # Imported here so that parts 1 to 5 run without the database code.
    from orbit.models.delivery.duration import (
        INPUTS,
        load_delivery_times,
        split_delivery_times,
        to_arrays,
    )

    print("\n6. The delivery line: days = b + w1 x distance_km + w2 x weight_kg")
    times = load_delivery_times()
    train, test = split_delivery_times(times)  # rows stay in purchase order, oldest first
    x, y = to_arrays(train)
    x_test, y_test = to_arrays(test)
    line = LinearRegression().fit(x, y)
    res = residuals_of(line, x, y)
    rmse = float(np.sqrt(np.mean(res**2)))
    print(
        f"   {len(train):,} training orders: days = {line.bias:.4f} + {line.weights[0]:.6f} km "
        f"+ {line.weights[1]:.5f} kg; RMSE {rmse:.2f}; test RMSE "
        f"{root_mean_squared_error(y_test, line.predict(x_test)):.3f}"
    )

    print("\n   6a. Training residuals by tenth of the distance (linearity and the funnel):")
    print_bins(binned(x[:, 0], res), "km", "{:,.0f}")
    print("\n   6b. Training residuals by tenth of the predicted days:")
    print_bins(binned(line.predict(x), res), "predicted days", "{:.1f}")
    inside = pd.Series(np.abs(res) <= 2 * rmse).groupby(pd.qcut(x[:, 0], 10, labels=False))
    shares = inside.mean()
    print(
        f"   share inside 'prediction ± 2 x RMSE' (± {2 * rmse:.1f} days): all "
        f"{np.mean(np.abs(res) <= 2 * rmse):.1%}; shortest tenth of the distance "
        f"{shares.iloc[0]:.1%}, longest tenth {shares.iloc[-1]:.1%}"
    )

    print("\n   6c. The fix for the bend: a transformed distance (test RMSE, training residuals)")
    km, kg = train["distance_km"].to_numpy(), train["weight_kg"].to_numpy()
    km_t, kg_t = test["distance_km"].to_numpy(), test["weight_kg"].to_numpy()
    shapes = {
        "km (the line of 069)": (lambda d: d),
        "square root of km": np.sqrt,
        "log of (1 + km)": np.log1p,
    }
    for name, shape in shapes.items():
        a, b = np.column_stack([shape(km), kg]), np.column_stack([shape(km_t), kg_t])
        fit = LinearRegression().fit(a, y)
        means = binned(km, residuals_of(fit, a, y))["mean"].to_numpy()
        print(
            f"     {name:<22} test RMSE {root_mean_squared_error(y_test, fit.predict(b)):.3f}; "
            f"mean residual by tenth of km: {' '.join(f'{m:+.1f}' for m in means)}"
        )

    print("\n   6d. Time: mean residual by month of purchase (training line on every month)")
    every = pd.concat([train, test])
    x_all, y_all = to_arrays(every)
    month = every["order_purchase_timestamp"].dt.to_period("M").astype(str).to_numpy()
    by_month = pd.DataFrame({"month": month, "residual": residuals_of(line, x_all, y_all)})
    table = by_month.groupby("month")["residual"].agg(["size", "mean"])
    table = table[table["size"] >= 100]  # leave out months with a handful of orders
    scale = float(table["mean"].abs().max())
    for name, row in table.iterrows():
        part = "test" if name >= "2018-06" else "train"
        picture = sketch(row["mean"], scale)
        print(
            f"     {name} {part:<5} {int(row['size']):>6,} orders  {row['mean']:>+6.2f}  {picture}"
        )
    print(
        f"   neighbouring training orders (purchase order): lag-1 corr {lag1_correlation(res):.3f}, "
        f"Durbin-Watson {durbin_watson(res):.2f}"
    )
    day = train["order_purchase_timestamp"].dt.floor("D").to_numpy()
    daily = pd.Series(res).groupby(day).agg(["size", "mean"])
    daily = daily[daily["size"] >= 20]  # days with at least 20 orders, so the mean is stable
    print(
        f"   average residual per day ({len(daily)} days with 20+ orders): lag-1 corr of "
        f"neighbouring days {lag1_correlation(daily['mean'].to_numpy()):.2f}"
    )
    shuffled = np.random.default_rng(6).permutation(res)  # the same residuals, order destroyed
    print(f"   the same residuals in a random order: lag-1 corr {lag1_correlation(shuffled):.3f}")

    print("\n   6e. The fix for time: choose how many recent months to learn from, on May 2018")
    purchase = train["order_purchase_timestamp"]
    fit_part = (purchase < "2018-05-01").to_numpy()  # learn on orders before May ...
    check = ~fit_part  # ... and check on May, the last training month (the test is not used)
    for months in (None, 6, 3, 1):
        if months is None:
            keep, keep_final, name = fit_part, np.ones(len(train), bool), "all months"
        else:
            start = pd.Timestamp("2018-05-01") - pd.DateOffset(months=months)
            keep = fit_part & (purchase >= start).to_numpy()
            final_start = pd.Timestamp("2018-06-01") - pd.DateOffset(months=months)
            keep_final = (purchase >= final_start).to_numpy()
            name = f"last {months} month{'s' if months > 1 else ''}"
        trial = LinearRegression().fit(x[keep], y[keep])
        check_rmse = root_mean_squared_error(y[check], trial.predict(x[check]))
        final = LinearRegression().fit(x[keep_final], y[keep_final])  # the same window, up to June
        pred = final.predict(x_test)
        print(
            f"     {name:<14} May check RMSE {check_rmse:.2f}; refit up to June "
            f"({keep_final.sum():,} orders): test RMSE {root_mean_squared_error(y_test, pred):.2f}, "
            f"average error {np.mean(pred - y_test):+.2f} days"
        )

    print("\n   6f. The shape of the errors (normality)")
    skew = float(np.mean((res - res.mean()) ** 3) / np.std(res) ** 3)
    print(
        f"     skewness {skew:.2f} (0 for a bell curve); above +2σ {np.mean(res > 2 * rmse):.2%}, "
        f"below -2σ {np.mean(res < -2 * rmse):.2%} (a bell curve: 2.28% each)"
    )
    print(
        f"     largest residual {res.max():+.1f} days, smallest {res.min():+.1f}; "
        f"median {np.median(res):+.2f}"
    )

    print("\n   6g. Multicollinearity: the VIF of the inputs (training orders)")
    print(f"     {INPUTS}: {numbers(vif(x), 4)}")
    with_promise = ["distance_km", "weight_kg", "promised_days"]
    x3, _ = to_arrays(train, with_promise)
    print(f"     {with_promise}: {numbers(vif(x3))}")
    corr = np.corrcoef(x3[:, 0], x3[:, 2])[0, 1]
    print(f"     correlation of distance_km and promised_days: {corr:.3f}")
    miles = x[:, 0] / KM_PER_MILE + np.random.default_rng(1).normal(scale=0.05, size=len(x))
    twins = np.column_stack([x[:, 0], miles, x[:, 1]])
    twin_vif = ", ".join(f"{v:,.1f}" for v in vif(twins))
    print(f"     ['distance_km', 'miles (noise 0.05)', 'weight_kg']: [{twin_vif}]")


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "made-up"):
        part_1_linearity()
        part_2_constant_variance()
        part_3_independent_errors()
        part_4_normality()
        part_5_multicollinearity()
    if which in ("all", "shop"):
        part_6_shop()
