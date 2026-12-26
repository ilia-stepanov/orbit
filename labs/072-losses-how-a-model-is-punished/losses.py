"""Train the same straight line with different losses and watch what each one cares about:
the mean squared error, the mean absolute error, the Huber loss and the quantile loss.

Run (from the project folder, ~/orbit):

    uv run python labs/072-losses-how-a-model-is-punished/losses.py           # all parts
    uv run python labs/072-losses-how-a-model-is-punished/losses.py made-up   # parts 0-1 only
    uv run python labs/072-losses-how-a-model-is-punished/losses.py shop      # parts 2-3 only
    uv run python labs/072-losses-how-a-model-is-punished/losses.py solvers   # scikit-learn's
                                                     # default solver against "highs-ipm" (3 min)

Parts 0 and 1 use made-up numbers from fixed seeds, so the truth is known and every run
prints the same numbers. Parts 2 and 3 read the shop's database (only read: nothing is
written), so the database container must be running. No graphics card. About 100 seconds
in all: about 30 for parts 0 and 1 (most of it the 200 datasets of part 1c), about 70 for
parts 2 and 3 (eight walks of 8,000 steps over 77,453 orders, and scikit-learn's check).

Every line is found by gradient descent on standardized columns: Standardizer of
'Linear regression by gradient descent' (src/scratch/linear/linear_regression_gd.py) and the
loop gradient_descent() of 'Gradient descent by hand' (src/scratch/numbers/gradient_descent.py).
Only the loss and its slope change from one line to the next: they are written here.

What the script does:
    0. One number for ten delivery fees (the fees of 'Gradient descent by hand'): the best
       single guess under each loss, before and after one wild fee is added.
    1. Made-up data with a known true line and five wild values: the line found with each
       loss, its slope, its error on the clean points; then what the Huber loss's δ trades,
       and 200 made-up datasets that measure how much each loss's slope wobbles. A check
       against scikit-learn's HuberRegressor and SGDRegressor.
    2. The delivery line of 'Linear regression in one formula' (days from distance and
       weight) with each loss: the weights, the test RMSE and MAE, and what each line
       predicts on average (the mean or the median of the days).
    3. Quantile regression: the line for P90, the time that nine deliveries out of ten beat.
       Its coverage on the training and the test orders, by tenth of the distance, against
       P50 and the days the shop promised; the same line learned on the last month only.
       A check against scikit-learn's QuantileRegressor.

Words used below:
    residual     truth minus prediction for one row, e = y - ŷ: positive = the parcel took
                 longer than predicted (the convention of 'What a straight line assumes')
    loss         one number per row that says how bad its prediction is; the model makes
                 the average over the rows as small as possible
    slope        here: how much one row's loss changes when its prediction moves up by a
                 tiny amount (the derivative of the loss with respect to the prediction).
                 The gradient of the average loss with respect to the weights is
                 (1 / n) Xᵀ times these slopes (the chain rule of 'Slopes: the derivative').
    MSE          mean squared error: average of e²
    MAE          mean absolute error: average of |e| (|e| is e without its sign)
    Huber loss   e² / 2 for small residuals (|e| ≤ δ), a straight line δ|e| - δ²/2 beyond
    δ (delta)    the size where the Huber loss switches from the square to the straight line
    quantile loss (pinball loss)  τ e when the row is under-predicted (e ≥ 0), (1 - τ)|e|
                 when it is over-predicted; τ (tau) is the share of rows that should fall
                 below the line: 0.9 for P90
    P90, P50     the time that 90% (50%) of the parcels beat: the 0.9 (0.5) quantile
    coverage     the share of rows whose truth is at or below the predicted P90
    learning rate  η (eta): every step moves the weights by −η × gradient
    halving      the learning rate is cut in half after every round of steps, so that a walk
                 on a loss with a corner (MAE, quantile) settles instead of hopping across it
    seed         the starting number of a random generator: same seed, same numbers
"""

import sys
import time
import warnings
from collections.abc import Callable
from typing import NamedTuple

import numpy as np

from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.linear.linear_regression_gd import Standardizer
from scratch.numbers.gradient_descent import gradient_descent

# ----------------------------------------------------------------------------------------
# The losses, one row at a time. e is the residual y - ŷ (an array: one number per row).
# Each loss comes with its slope: d(loss) / d(prediction). Moving the prediction up makes
# the residual smaller by the same amount, so d/dŷ = -(d/de).
# ----------------------------------------------------------------------------------------


def squared_loss(e):
    """e²: an error of 3 days costs 9, an error of 30 days costs 900."""
    return e**2


def squared_slope(e):
    """d(e²)/dŷ = -2e: the push grows with the error (a 30-day error pushes 10 times harder
    than a 3-day one)."""
    return -2.0 * e


def absolute_loss(e):
    """|e|: an error of 3 days costs 3, an error of 30 days costs 30."""
    return np.abs(e)


def absolute_slope(e):
    """d|e|/dŷ = -sign(e): -1 for a parcel slower than predicted, +1 for a faster one, 0 at
    exactly 0 (|e| has a corner there; any number from -1 to 1 is a valid slope, a
    "subgradient", and we take 0). Every row pushes with the same force, however far off."""
    return -np.sign(e)


def huber_loss(e, delta):
    """e²/2 where |e| ≤ δ, δ|e| - δ²/2 beyond: a square near zero, a straight line far out.

    Example with δ = 1: e = 0.5 costs 0.125; e = 3 costs 1 × 3 - 0.5 = 2.5 (the square would
    say 4.5). The two pieces meet at |e| = δ with the same height (δ²/2) and the same slope.
    """
    small = np.abs(e) <= delta
    return np.where(small, 0.5 * e**2, delta * np.abs(e) - 0.5 * delta**2)


def huber_slope(e, delta):
    """d(Huber)/dŷ = -e clipped to [-δ, δ]: like the square for small errors, capped at δ."""
    return -np.clip(e, -delta, delta)


def pinball_loss(e, tau):
    """The quantile (pinball) loss: τ e if e ≥ 0 (too low a prediction), (τ - 1) e if e < 0.

    Example with τ = 0.9: a parcel 3 days slower than predicted (e = 3) costs 0.9 × 3 = 2.7;
    3 days faster (e = -3) costs 0.1 × 3 = 0.3. Being too low costs nine times more.
    """
    return np.where(e >= 0, tau * e, (tau - 1.0) * e)


def pinball_slope(e, tau):
    """d(pinball)/dŷ: -τ for a row above the line, 1 - τ for a row below, 0 exactly on it.

    Each row above pushes the line up with force τ, each row below pushes it down with force
    1 - τ. They balance when τ × (share above) = (1 - τ) × (share below), that is when a
    share τ of the rows is below the line: the τ quantile.
    """
    return np.where(e > 0, -tau, np.where(e < 0, 1.0 - tau, 0.0))


class Loss(NamedTuple):
    """A loss with a name, its value per row and its slope per row (both take residuals)."""

    name: str
    per_row: Callable[[np.ndarray], np.ndarray]
    slope: Callable[[np.ndarray], np.ndarray]
    smooth: bool  # True: the slope has no jump, so a fixed learning rate settles


def mse() -> Loss:
    """The squared loss: e² per row, the MSE on average."""
    return Loss("MSE", squared_loss, squared_slope, True)


def mae() -> Loss:
    """The absolute loss: |e| per row, the MAE on average."""
    return Loss("MAE", absolute_loss, absolute_slope, False)


def huber(delta: float) -> Loss:
    """The Huber loss with the switch point δ (in the units of the target, here days)."""
    return Loss(
        f"Huber δ={delta:g}",
        lambda e: huber_loss(e, delta),
        lambda e: huber_slope(e, delta),
        True,
    )


def quantile(tau: float) -> Loss:
    """The quantile (pinball) loss for the share τ: 0.9 gives the P90 line, 0.5 the median."""
    return Loss(
        f"quantile τ={tau:g}",
        lambda e: pinball_loss(e, tau),
        lambda e: pinball_slope(e, tau),
        False,
    )


# ----------------------------------------------------------------------------------------
# Fitting a line with any loss, by gradient descent on standardized columns
# ----------------------------------------------------------------------------------------


class Fit(NamedTuple):
    """A fitted line in the original units, and how the walk went."""

    bias: float
    weights: np.ndarray
    steps: int  # all steps of all rounds
    rounds: int  # how many rounds of steps were walked
    scaled: np.ndarray  # (bias, weights) on the standardized columns

    def predict(self, x) -> np.ndarray:
        """The line's value for every row of x (original units)."""
        return self.bias + np.asarray(x, dtype=np.float64).reshape(len(x), -1) @ self.weights


def mean_loss(loss: Loss, z, y, w) -> float:
    """The average loss of the line w on the rows z (standardized inputs, ones in front)."""
    return float(np.mean(loss.per_row(y - z @ w)))


def loss_gradient(loss: Loss, z, y, w) -> np.ndarray:
    """The gradient of the average loss: (1 / n) × zᵀ × (slope of every row).

    Row i's loss depends on the weights only through its prediction ŷᵢ = zᵢ · w, and ŷᵢ
    changes by zᵢⱼ when wⱼ grows by 1. So the slope along wⱼ is the average over the rows of
    (slope of row i) × zᵢⱼ: one dot product per column, all of them at once as zᵀ @ slopes.
    For the MSE this is (2 / n) zᵀ (z w − y), the gradient of 'Linear regression by gradient
    descent'.
    """
    return z.T @ loss.slope(y - z @ w) / len(y)


def fit_line(
    x,
    y,
    loss: Loss,
    learning_rate: float | None = None,
    steps_per_round: int = 500,
    rounds: int = 16,
    tolerance: float = 1e-6,
) -> Fit:
    """Fit ŷ = bias + x · weights by making the average `loss` as small as possible.

    In:  x (n × d) and y (n); the loss; the walk's settings:
         learning_rate    η of the first round. None (the default) chooses 0.5 for a smooth
                          loss (one step to the bottom of a round bowl of steepness 1,
                          'Linear regression by gradient descent'; the MSE flies away above
                          about 1) and 2.0 for a loss with a corner (each row's slope is at
                          most 1 there, so a step can never grow without end; a big start
                          crosses the flat bottom of the P90 bowl fast, and the halving
                          does the rest)
         steps_per_round  how many steps one round may take
         rounds           how many rounds at most; η is halved after every round that did
                          not reach flat ground
         tolerance        stop when the length of the gradient is at most this
    Out: a Fit in the original units.
    Why rounds: a smooth loss (MSE, Huber) has a gradient that shrinks near the bottom, so the
    steps shrink by themselves and the first round ends on flat ground. MAE and the quantile
    loss have a slope that jumps from one value to another at the bottom: the gradient never
    becomes small, and a fixed learning rate hops across the bottom for ever (the same wobble
    as the noisy steps of 'Batches, noise and bumpy ground'). Halving η after every round makes
    the hops shrink: after 16 rounds, η is 2 ÷ 2¹⁵ ≈ 0.00006.
    """
    if learning_rate is None:
        learning_rate = 0.5 if loss.smooth else 2.0
    x = np.asarray(x, dtype=np.float64).reshape(len(y), -1)
    y = np.asarray(y, dtype=np.float64)
    scaler = Standardizer()  # average and spread learned on these (training) rows only
    z = add_bias_column(scaler.fit_transform(x))
    w = np.zeros(z.shape[1])  # start from the flat line 0
    rate, steps, walked = learning_rate, 0, 0
    for _ in range(rounds):
        walk = gradient_descent(
            lambda v: mean_loss(loss, z, y, v),
            lambda v: loss_gradient(loss, z, y, v),
            start=w,
            learning_rate=rate,
            max_steps=steps_per_round,
            gradient_tolerance=tolerance,
        )
        w, steps, walked = walk.point, steps + walk.steps, walked + 1
        if walk.stopped_because == "diverged":
            raise RuntimeError(f"{loss.name}: the walk diverged; lower the learning rate")
        if walk.converged:  # flat ground: done
            break
        rate /= 2  # a corner at the bottom: smaller hops in the next round
    bias, weights = scaler.to_original_units(w[0], w[1:])
    return Fit(bias, weights, steps, walked, w)


# ----------------------------------------------------------------------------------------
# Small helpers for the printouts
# ----------------------------------------------------------------------------------------


def rmse(y, prediction) -> float:
    """Root mean squared error: the square root of the average squared residual."""
    return float(np.sqrt(np.mean((np.asarray(y) - prediction) ** 2)))


def mean_absolute_error(y, prediction) -> float:
    """The average size of the residuals, without their sign."""
    return float(np.mean(np.abs(np.asarray(y) - prediction)))


def coverage(y, prediction) -> float:
    """The share of rows whose truth is at or below the prediction (for a P90: about 0.9)."""
    return float(np.mean(np.asarray(y) <= prediction))


def best_constant(values, loss: Loss) -> float:
    """The single number c with the smallest average loss of (values - c), found on a grid.

    In: a few numbers and a loss. Out: the best c, to 0.001. A brute-force search, to show
    the answer without any formula: try every c from the smallest value to the largest in
    steps of 0.001 and keep the best (for the quantile loss, the first of equally good ones).
    """
    values = np.asarray(values, dtype=np.float64)
    grid = np.round(np.arange(values.min(), values.max() + 0.0005, 0.001), 3)
    losses = [np.mean(loss.per_row(values - c)) for c in grid]
    return float(grid[int(np.argmin(np.round(losses, 9)))])


# ----------------------------------------------------------------------------------------
# Part 0: one number for ten fees
# ----------------------------------------------------------------------------------------

# The fees (reais) that the first ten buyers of the best-selling product paid, from
# 'Gradient descent by hand'.
FEES = [13.08, 20.02, 20.02, 13.08, 13.08, 13.08, 13.08, 13.08, 24.98, 13.08]


def part_0_one_number():
    """Print the best single number for the ten fees under each loss, with and without a wild fee."""
    print("0. One number for ten delivery fees ('Gradient descent by hand')")
    wild = FEES + [200.0]  # one fee typed with a wrong decimal point: 200 instead of 20.0
    print(f"   {'loss':<16}{'best c, ten fees':>18}{'with a fee of 200 added':>26}")
    for loss in (mse(), mae(), huber(1.0), huber(5.0), quantile(0.9)):
        print(
            f"   {loss.name:<16}{best_constant(FEES, loss):>18.3f}{best_constant(wild, loss):>26.3f}"
        )
    print(
        f"   mean {np.mean(FEES):.3f} -> {np.mean(wild):.3f}; median {np.median(FEES):.3f} -> {np.median(wild):.3f}"
    )
    print()


# ----------------------------------------------------------------------------------------
# Part 1: made-up data with five wild values
# ----------------------------------------------------------------------------------------

TRUE_BIAS, TRUE_SLOPE = 2.0, 0.5  # the truth of the made-up data: y = 2 + 0.5 x + noise
WILD = 5  # how many wild values are added
WILD_SIZE = 30.0  # how far above the truth they are


def made_up(rng: np.random.Generator, n: int = 100, wild: int = WILD):
    """n clean points y = 2 + 0.5 x + noise (spread 1), x from 0 to 10, plus `wild` points
    at the right end (x from 8 to 10) that sit 30 above the truth: parcels that were lost
    for a month. Out: x (all points), y (all points), and a mask that is True for clean
    points."""
    x = rng.uniform(0, 10, n)  # n positions spread evenly between 0 and 10
    y = TRUE_BIAS + TRUE_SLOPE * x + rng.normal(0, 1, n)  # the true line plus bell-shaped noise
    xw = rng.uniform(8, 10, wild)  # the wild points sit at the right end ...
    yw = TRUE_BIAS + TRUE_SLOPE * xw + WILD_SIZE + rng.normal(0, 1, wild)  # ... 30 too high
    # np.r_[a, b] glues two arrays end to end: the clean points first, then the wild ones.
    clean = np.r_[np.ones(n, bool), np.zeros(wild, bool)]
    return np.r_[x, xw], np.r_[y, yw], clean


def part_1_made_up():
    """Fit one line per loss on made-up data with wild values; sweep δ; measure the wobble."""
    print(
        f"1. Made-up data: y = {TRUE_BIAS:g} + {TRUE_SLOPE:g} x + noise (spread 1), 100 clean points,"
    )
    print(f"   plus {WILD} wild points at x = 8 to 10, {WILD_SIZE:g} above the truth (seed 72)")
    x, y, clean = made_up(np.random.default_rng(72))
    xc, yc = x[clean], y[clean]
    truth = TRUE_BIAS + TRUE_SLOPE * xc

    # 1a. The same line, three losses: only the loss changes, the data and the walk do not.
    print(
        "   1a. One line per loss (error on clean points = RMSE against their y; the truth scores"
    )
    print(f"       {rmse(yc, truth):.3f} there, the noise)")
    print(
        f"       {'loss':<18}{'bias':>8}{'slope':>8}{'clean RMSE':>12}{'off the truth':>15}{'steps':>7}"
    )
    print(
        f"       {'truth':<18}{TRUE_BIAS:>8.3f}{TRUE_SLOPE:>8.3f}{rmse(yc, truth):>12.3f}{0:>15.3f}"
    )
    closed = LinearRegression().fit(x.reshape(-1, 1), y)  # the closed formula: MSE's reference
    for loss in (mse(), mae(), huber(1.0)):
        fit = fit_line(x, y, loss)
        off = rmse(truth, fit.predict(xc))  # how far the line is from the true line
        print(
            f"       {loss.name:<18}{fit.bias:>8.3f}{fit.weights[0]:>8.3f}"
            f"{rmse(yc, fit.predict(xc)):>12.3f}{off:>15.3f}{fit.steps:>7}"
        )
    clean_line = LinearRegression().fit(xc.reshape(-1, 1), yc)
    print(
        f"       closed formula, all points: bias {closed.bias:.3f}, slope {closed.weights[0]:.3f} (the MSE line)"
    )
    print(
        f"       closed formula, clean points only: bias {clean_line.bias:.3f}, slope {clean_line.weights[0]:.3f}"
    )

    # 1b. What δ trades: from MAE-like (small δ) to MSE-like (large δ).
    print("   1b. Huber's δ, from small to large")
    print(f"       {'δ':>6}{'slope':>8}{'clean RMSE':>12}{'rows on the square part':>25}")
    for delta in (0.1, 0.5, 1.0, 1.345, 2.0, 5.0, 10.0, 20.0, 40.0):
        fit = fit_line(x, y, huber(delta))
        inside = np.mean(np.abs(y - fit.predict(x)) <= delta)
        print(
            f"       {delta:>6g}{fit.weights[0]:>8.3f}{rmse(yc, fit.predict(xc)):>12.3f}{inside:>24.0%}"
        )

    # 1c. The price of resisting: how much the slope wobbles from one dataset to the next.
    print("   1c. 200 datasets (seeds 1000-1199): average and spread of the slope (truth 0.5)")
    print(
        f"       {'loss':<18}{'clean data: avg':>16}{'spread':>8}{'with 5 wild: avg':>18}{'spread':>8}"
    )
    losses = (mse(), huber(1.345), huber(1.0), mae())
    results = {loss.name: ([], []) for loss in losses}
    for seed in range(1000, 1200):
        x, y, clean = made_up(np.random.default_rng(seed))
        for loss in losses:
            # Fewer steps, because this is 200 × 8 fits: on the seed-72 data and three others
            # the slopes moved by less than 0.00001 against the full walk.
            quick = {"steps_per_round": 150, "rounds": 12}
            results[loss.name][0].append(fit_line(x[clean], y[clean], loss, **quick).weights[0])
            results[loss.name][1].append(fit_line(x, y, loss, **quick).weights[0])
    base = np.std(results["MSE"][0])
    for loss in losses:
        a, b = (np.array(v) for v in results[loss.name])
        print(
            f"       {loss.name:<18}{a.mean():>16.4f}{a.std():>8.4f}{b.mean():>18.4f}{b.std():>8.4f}"
            f"   spread on clean data ÷ MSE's: {a.std() / base:.2f}"
        )

    # 1d. scikit-learn as the reference.
    check_huber_with_sklearn()
    print()


def check_huber_with_sklearn():
    """Compare our Huber line with scikit-learn on the seed-72 data.

    HuberRegressor learns a scale σ together with the weights, and its loss with epsilon ε,
    for a fixed σ, is (2 / σ) × our Huber loss with δ = ε σ (multiply it out: σ × H_ε(e / σ)
    is e² / σ inside and 2ε|e| − ε²σ outside). So: fit HuberRegressor with alpha=0 (no price
    on the weights; its default is 0.0001), read its scale_, and fit our line with
    δ = 1.35 × scale_. The two lines must agree.
    SGDRegressor(loss="huber", epsilon=δ) uses our Huber loss as it is, but walks with one
    row per step and a shrinking learning rate, so it lands near, not on, the answer.
    """
    from sklearn.linear_model import HuberRegressor, SGDRegressor

    x, y, _ = made_up(np.random.default_rng(72))
    sk = HuberRegressor(epsilon=1.35, alpha=0.0, max_iter=1000, tol=1e-10).fit(x.reshape(-1, 1), y)
    delta = 1.35 * sk.scale_
    ours = fit_line(x, y, huber(delta), steps_per_round=2000)
    print(
        f"   1d. scikit-learn: HuberRegressor(epsilon=1.35, alpha=0) found scale {sk.scale_:.4f}, so δ = {delta:.4f}"
    )
    print(f"       HuberRegressor: bias {sk.intercept_:.6f}, slope {sk.coef_[0]:.6f}")
    print(
        f"       ours, δ = {delta:.4f}:  bias {ours.bias:.6f}, slope {ours.weights[0]:.6f}"
        f"  (largest difference {max(abs(sk.intercept_ - ours.bias), abs(sk.coef_[0] - ours.weights[0])):.1e})"
    )
    scaler = Standardizer()
    z = scaler.fit_transform(x.reshape(-1, 1))
    sgd = SGDRegressor(
        loss="huber", epsilon=1.0, penalty=None, max_iter=1000, tol=1e-6, random_state=0
    )
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # a ConvergenceWarning would only repeat what we print
        sgd.fit(z, y)
    sb, sw = scaler.to_original_units(sgd.intercept_[0], sgd.coef_)
    ours = fit_line(x, y, huber(1.0))
    print(
        f"       SGDRegressor(loss='huber', epsilon=1, penalty=None): bias {sb:.3f}, slope {sw[0]:.3f};"
        f" ours, δ = 1: bias {ours.bias:.3f}, slope {ours.weights[0]:.3f}"
    )


# ----------------------------------------------------------------------------------------
# Parts 2 and 3: the delivery data
# ----------------------------------------------------------------------------------------


def load_shop():
    """The delivery times of 'Linear regression in one formula', split by time (read only)."""
    from orbit.models.delivery.duration import load_delivery_times, split_delivery_times

    return split_delivery_times(load_delivery_times())


def part_2_shop(train, test):
    """Fit the delivery line with each loss and score it on the training and the test orders.

    In: the training and test tables of split_delivery_times(). Out: the fits, by loss name.
    """
    from orbit.models.delivery.duration import to_arrays

    x, y = to_arrays(train)
    xt, yt = to_arrays(test)
    print("2. The delivery line, days = bias + w1 x km + w2 x kg, with each loss")
    print(
        f"   {len(y):,} training orders: days mean {y.mean():.2f}, median {np.median(y):.2f}; "
        f"{len(yt):,} test orders: mean {yt.mean():.2f}, median {np.median(yt):.2f}"
    )
    # Each line is scored on the training orders (what it learned from) and on the test orders.
    # "share below" = the share of the orders that took no longer than the line says.
    print(
        f"   {'line':<15}{'bias':>7}{'per km':>10}{'per kg':>8}{'steps':>6} |"
        f"{'train RMSE':>11}{'MAE':>7}{'avg pred':>9}{'below':>7} |{'test RMSE':>10}{'MAE':>7}{'below':>7}"
    )
    rows = [
        ("train mean", None, np.full(len(y), y.mean()), np.full(len(yt), y.mean())),
        ("train median", None, np.full(len(y), np.median(y)), np.full(len(yt), np.median(y))),
    ]
    fits = {}
    for loss in (mse(), huber(20.0), huber(5.0), huber(1.0), mae()):
        fit = fit_line(x, y, loss)
        fits[loss.name] = fit
        rows.append((loss.name, fit, fit.predict(x), fit.predict(xt)))
    for name, fit, p, pt in rows:
        if fit is None:  # one number for every order: the bias is that number
            line = f"{p[0]:>7.3f}{'':>10}{'':>8}{'':>6}"
        else:
            line = f"{fit.bias:>7.3f}{fit.weights[0]:>10.6f}{fit.weights[1]:>8.4f}{fit.steps:>6}"
        print(
            f"   {name:<15}{line} |{rmse(y, p):>11.3f}{mean_absolute_error(y, p):>7.3f}{p.mean():>9.2f}"
            f"{coverage(y, p):>7.1%} |{rmse(yt, pt):>10.3f}{mean_absolute_error(yt, pt):>7.3f}{coverage(yt, pt):>7.1%}"
        )
    closed = LinearRegression().fit(x, y)
    print(
        f"   closed formula (the MSE reference): bias {closed.bias:.3f}, per km {closed.weights[0]:.6f}, "
        f"per kg {closed.weights[1]:.4f}"
    )

    # The same comparison on a month inside the training period, to separate the losses from
    # the shift of the test months: learn before May 2018, score on May 2018.
    may = train["order_purchase_timestamp"] >= "2018-05-01"
    xa, ya = to_arrays(train[~may])
    xm, ym = to_arrays(train[may])
    print(
        f"   check inside the training period: learn on {len(ya):,} orders before May 2018, score on {len(ym):,} of May"
    )
    for loss in (mse(), huber(5.0), mae()):
        fit = fit_line(xa, ya, loss)
        pm = fit.predict(xm)
        print(
            f"     {loss.name:<14} May RMSE {rmse(ym, pm):.3f}, May MAE {mean_absolute_error(ym, pm):.3f}, "
            f"avg prediction {pm.mean():.2f} (May truth: mean {ym.mean():.2f}, median {np.median(ym):.2f})"
        )
    print()
    return fits


def coverage_by_tenth(km, y, prediction) -> list[float]:
    """The coverage in each tenth of the distance (equal-count groups, as in 'What a straight
    line assumes'). Out: ten shares."""
    order = np.argsort(km, kind="stable")
    return [coverage(y[part], prediction[part]) for part in np.array_split(order, 10)]


def part_3_quantiles(train, test):
    """Fit the P50 and P90 lines, measure their coverage, and compare with the shop's promise.

    In: the training and test tables of split_delivery_times(). Prints only.
    """
    from orbit.models.delivery.duration import to_arrays

    x, y = to_arrays(train)
    xt, yt = to_arrays(test)
    print("3. Quantile regression: P50 and P90 lines (days from km and kg)")
    lines = {}
    print(
        f"   {'line':<16}{'bias':>8}{'per km':>10}{'per kg':>8}{'train cover':>13}{'test cover':>12}"
        f"{'avg test pred':>15}{'steps':>7}"
    )
    seconds = {}
    for tau in (0.5, 0.9):
        start = time.perf_counter()
        fit = fit_line(x, y, quantile(tau))
        seconds[tau] = time.perf_counter() - start
        lines[tau] = fit
        print(
            f"   {'P' + str(int(tau * 100)):<16}{fit.bias:>8.3f}{fit.weights[0]:>10.6f}{fit.weights[1]:>8.4f}"
            f"{coverage(y, fit.predict(x)):>12.1%}{coverage(yt, fit.predict(xt)):>12.1%}"
            f"{fit.predict(xt).mean():>15.2f}{fit.steps:>7}"
        )
    print(f"   (our walks took {seconds[0.5]:.1f} s and {seconds[0.9]:.1f} s)")
    p90, p90t = lines[0.9].predict(x), lines[0.9].predict(xt)
    print(
        f"   P90 of the training days as one number (no inputs): {np.quantile(y, 0.9):.2f} days; "
        f"it covers {coverage(yt, np.full(len(yt), np.quantile(y, 0.9))):.1%} of the test orders"
    )
    print(
        f"   (the test orders' own 90% point, known only afterwards: {np.quantile(yt, 0.9):.2f} days)"
    )

    # The shop's promise, for comparison: kept = arrived on or before the promised day.
    for name, part, pred in (("training", train, p90), ("test", test, p90t)):
        kept = 1 - part["late"].mean()
        print(
            f"   {name:>8}: promised days average {part['promised_days'].mean():.2f}, promise kept {kept:.1%}; "
            f"P90 line average {pred.mean():.2f} days, covers {coverage(part['delivery_days'], pred):.1%}"
        )
    shorter = np.mean(p90t < test["promised_days"].to_numpy())
    print(f"   test orders whose P90 is earlier than the promised day: {shorter:.1%}")

    # The shop's promise as a third input (known at checkout, 'Linear regression in one formula').
    three = ["distance_km", "weight_kg", "promised_days"]
    x3, _ = to_arrays(train, three)
    x3t, _ = to_arrays(test, three)
    with_promise = fit_line(x3, y, quantile(0.9))
    p3, p3t = with_promise.predict(x3), with_promise.predict(x3t)
    print(
        f"   P90 with promised_days as a third input: bias {with_promise.bias:.3f}, per km {with_promise.weights[0]:.6f}, "
        f"per kg {with_promise.weights[1]:.4f}, per promised day {with_promise.weights[2]:.4f}"
    )
    print(
        f"     train cover {coverage(y, p3):.1%}, test cover {coverage(yt, p3t):.1%}, "
        f"average test prediction {p3t.mean():.2f} days, mean pinball loss on the test "
        f"{np.mean(pinball_loss(yt - p3t, 0.9)):.3f} (two inputs: {np.mean(pinball_loss(yt - p90t, 0.9)):.3f})"
    )

    # Coverage by tenth of the distance, P90 line against "MSE line + one fixed margin".
    print("   coverage by tenth of the distance (training orders):")
    km = x[:, 0]
    mse_fit = fit_line(x, y, mse())
    margin = np.quantile(y - mse_fit.predict(x), 0.9)  # the 90% point of the MSE line's residuals
    rows = (
        ("P90 line", coverage_by_tenth(km, y, p90)),
        (f"MSE line + {margin:.2f}", coverage_by_tenth(km, y, mse_fit.predict(x) + margin)),
    )
    for name, shares in rows:
        print(f"     {name:<18}" + " ".join(f"{s:>5.0%}" for s in shares))
    print("   the same on the test orders:")
    km_t = xt[:, 0]
    for name, shares in (
        ("P90 line", coverage_by_tenth(km_t, yt, p90t)),
        (f"MSE line + {margin:.2f}", coverage_by_tenth(km_t, yt, mse_fit.predict(xt) + margin)),
    ):
        print(f"     {name:<18}" + " ".join(f"{s:>5.0%}" for s in shares))

    # The shift of time: the P90 line learned on the last training month only (the window
    # chosen on May in 'What a straight line assumes', without looking at the test).
    may = train["order_purchase_timestamp"] >= "2018-05-01"
    xm, ym = to_arrays(train[may])
    recent = fit_line(xm, ym, quantile(0.9))
    pr = recent.predict(xt)
    print(
        f"   P90 learned on May 2018 only ({len(ym):,} orders): bias {recent.bias:.3f}, per km {recent.weights[0]:.6f}, "
        f"per kg {recent.weights[1]:.4f}"
    )
    print(
        f"     test coverage {coverage(yt, pr):.1%}, average test prediction {pr.mean():.2f} days; by tenth of km: "
        + " ".join(f"{s:.0%}" for s in coverage_by_tenth(km_t, yt, pr))
    )
    months = test["order_purchase_timestamp"].dt.strftime("%Y-%m").to_numpy()
    for month in sorted(set(months)):
        m = months == month
        print(
            f"     {month}: all-months P90 covers {coverage(yt[m], p90t[m]):.1%}, May-only P90 {coverage(yt[m], pr[m]):.1%}"
        )

    check_quantile_with_sklearn(x, y, lines)
    print()


def check_quantile_with_sklearn(x, y, lines, solver: str = "highs-ipm"):
    """Compare our P50 and P90 lines with scikit-learn's QuantileRegressor.

    In: the training inputs and days, our lines {τ: Fit}, and the solver to use.
    QuantileRegressor solves the same problem exactly, as a linear program (a problem with
    only straight-line pieces, which the solver library HiGHS solves to the last digit). Two
    of its defaults matter here (scikit-learn 1.10, checked with help()):
        alpha=1.0        it adds an L1 price on the weights by default; alpha=0 turns it off
                         and gives the plain quantile line
        solver="highs"   lets HiGHS choose its method; on our 77,453 orders it took about
                         175 s for the P90 line, about as long as solver="highs-ds" (its
                         simplex method) in a trial (run this file with "solvers" to time
                         it). solver="highs-ipm", the interior-point method of the same
                         library, gives the same line in about 11 s.
    """
    from sklearn.linear_model import QuantileRegressor
    from sklearn.metrics import mean_pinball_loss

    print(
        f"   check with scikit-learn's QuantileRegressor(alpha=0, solver='{solver}') on the same training orders"
    )
    for tau, ours in lines.items():
        start = time.perf_counter()
        sk = QuantileRegressor(quantile=tau, alpha=0.0, solver=solver).fit(x, y)
        seconds = time.perf_counter() - start
        ours_loss = mean_pinball_loss(y, ours.predict(x), alpha=tau)
        sk_loss = mean_pinball_loss(y, sk.predict(x), alpha=tau)
        print(
            f"     τ={tau}: scikit-learn bias {sk.intercept_:.4f}, per km {sk.coef_[0]:.6f}, per kg {sk.coef_[1]:.4f} "
            f"({seconds:.1f} s)"
        )
        print(
            f"            ours         bias {ours.bias:.4f}, per km {ours.weights[0]:.6f}, per kg {ours.weights[1]:.4f}"
        )
        print(
            f"            mean pinball loss: ours {ours_loss:.8f}, scikit-learn {sk_loss:.8f} "
            f"(difference {(ours_loss - sk_loss) / sk_loss:.1e} of it)"
        )


def time_solvers(train):
    """Time scikit-learn's two HiGHS methods, and our walk, on the P90 line (about 3 minutes)."""
    from orbit.models.delivery.duration import to_arrays

    x, y = to_arrays(train)
    start = time.perf_counter()
    ours = fit_line(x, y, quantile(0.9))
    print(f"our walk: {time.perf_counter() - start:.1f} s, {ours.steps} steps")
    for solver in ("highs", "highs-ipm"):
        check_quantile_with_sklearn(x, y, {0.9: ours}, solver)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "made-up"):
        part_0_one_number()
        part_1_made_up()
    if which in ("all", "shop"):
        train, test = load_shop()
        part_2_shop(train, test)
        part_3_quantiles(train, test)
    if which == "solvers":
        time_solvers(load_shop()[0])
