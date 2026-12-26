"""Likelihood and priors, measured: a coin, Orbit's sellers and Orbit's delivery line.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/076-likelihood-and-priors/likelihood_and_priors.py

It takes about five seconds. Parts 0 to 2 need no database; parts 3 to 6 read the shop's
database (only read: nothing is written). No graphics card.

It uses the finished code: src/scratch/linear/likelihood.py (likelihoods, the Beta belief, the
MAP of a line), src/scratch/linear/regularization.py (Ridge), src/scratch/linear/
linear_regression.py (the plain line) and src/orbit/models/delivery/ (orders, delivery times,
the split by time), not your gym task.

What the script does:
    0. The coin flipped three times, three heads: the likelihood of several chances p, the
       maximum likelihood estimate (MLE), and the MAP and posterior mean for three priors.
    1. The same three heads, then a fair computer coin flips on (seed 76) to 30, 300 and 3,000
       flips: MLE, MAP and posterior mean with the prior Beta(5, 5).
    2. Many repeats: 10,000 sequences for each number of flips, from a fair coin and from a
       bent coin (heads 80% of the time): the average error of each estimate, and how often
       the MLE says "always" or "never".
    3. Orbit's sellers: the late share of each seller, by MLE and by the posterior mean with a
       Beta prior centred on the shop's late share; the ten "best" sellers by each.
    4. The delivery line on km, kg and promised days (standardized, 77,453 training orders):
       least squares, the noise spread σ by maximum likelihood (the RMSE), and the Gaussian
       log-likelihood for several σ.
    5. MAP = ridge: the MAP weights found by gradient descent on −ln(posterior) against our
       Ridge with λ = σ² ÷ (n τ²) and scikit-learn's Ridge with alpha = σ² ÷ τ², for two
       beliefs τ; the steps and the time (median of 5).
    6. The prior matters less as data grows: one fixed belief (τ = 1 day per spread) on 30,
       300, 3,000 random training orders and on all of them: the price λ it turns into, the km
       weight of MLE and of MAP, and how far MAP is from MLE (median of 50 draws).

Words used below:
    likelihood      how probable the data we really saw are, for given numbers of the model
    MLE             maximum likelihood estimate: the numbers with the largest likelihood
    prior           the belief about the numbers before the data
    posterior       the belief after the data: prior × likelihood, scaled to add up to 1
    MAP             maximum a posteriori: the peak of the posterior
    posterior mean  the average of the posterior
    Beta(a, b)      a belief about a chance between 0 and 1; a and b act like heads and tails
                    seen before
    σ (sigma)       the spread (standard deviation) of the noise around the line, in days
    τ (tau)         the spread of the bell-curve belief about each weight, in days per spread
    weight per spread  the weight learned on a standardized input: days per standard deviation
    λ (lambda)      the ridge price of 'Regularization: L1 and L2': loss = MSE + λ × Σ w²
    RMSE            the square root of the mean squared error: a typical error in days
    median          the middle value of several timings or draws after sorting them
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge as ScikitRidge

from orbit.data.shop_db import connect
from orbit.models.delivery.data import load_orders
from orbit.models.delivery.duration import TARGET, load_delivery_times, split_delivery_times
from scratch.complexity.measure import time_call
from scratch.linear.likelihood import (
    bernoulli_likelihood,
    bernoulli_log_likelihood,
    coin_estimates,
    gaussian_log_likelihood,
    linear_map,
    noise_sigma_mle,
    prior_tau_from_ridge_lambda,
    ridge_lambda_from_prior,
)
from scratch.linear.linear_regression import LinearRegression, add_bias_column
from scratch.linear.linear_regression_gd import Standardizer
from scratch.linear.regularization import Ridge

INPUTS = ["distance_km", "weight_kg", "promised_days"]  # the three inputs of the line
PRIOR = (5.0, 5.0)  # Beta(5, 5): "probably close to fair", as if 4 heads and 4 tails seen


def part_0_three_heads():
    print("0. A coin flipped three times: heads, heads, heads")
    print("   chance p   likelihood p³   log-likelihood 3 ln p")
    for p in (0.5, 0.8, 0.9, 1.0):
        like = bernoulli_likelihood([1, 1, 1], p)
        print(f"   {p:>8}   {like:>13.3f}   {bernoulli_log_likelihood([1, 1, 1], p, eps=0):>21.4f}")
    print("   MLE = heads ÷ flips = 3 ÷ 3 = 1.0: 'it always lands heads'")
    print("   prior          MAP    posterior mean   posterior sd")
    for a, b in ((1.0, 1.0), (2.0, 2.0), PRIOR, (50.0, 50.0)):
        est = coin_estimates(3, 3, a, b)
        print(
            f"   Beta({a:g}, {b:g}){'':<{8 - len(f'{a:g}{b:g}')}} {est.map:.3f}"
            f"   {est.mean:>14.3f}   {est.sd:>12.3f}"
        )


def part_1_more_flips():
    print("\n1. The three heads, then a fair computer coin flips on (seed 76); prior Beta(5, 5)")
    rng = np.random.default_rng(76)
    flips = np.concatenate([[1, 1, 1], rng.integers(0, 2, size=2_997)])  # 1 = heads
    print("    flips   heads     MLE     MAP    mean      sd   MAP − MLE")
    for n in (3, 30, 300, 3_000):
        heads = int(flips[:n].sum())
        est = coin_estimates(heads, n, *PRIOR)
        print(
            f"   {n:>6,}  {heads:>6,}   {est.mle:.3f}   {est.map:.3f}   {est.mean:.3f}"
            f"   {est.sd:.3f}   {est.map - est.mle:>+9.3f}"
        )


def part_2_repeats():
    print("\n2. 10,000 sequences for each number of flips (seed 76): average |estimate − truth|")
    rng = np.random.default_rng(76)
    a, b = PRIOR
    for truth in (0.5, 0.8):
        print(f"   true chance of heads {truth}")
        print("    flips      MLE      MAP     mean   MLE says 0 or 1")
        for n in (3, 10, 30, 300, 3_000):
            heads = rng.binomial(n, truth, size=10_000)  # heads in each of 10,000 sequences
            mle = heads / n
            map_ = (heads + a - 1) / (n + a + b - 2)  # the peak of Beta(a + heads, b + tails)
            mean = (heads + a) / (n + a + b)  # its average
            extreme = np.mean((heads == 0) | (heads == n))
            print(
                f"   {n:>6,}   {np.mean(np.abs(mle - truth)):.4f}   "
                f"{np.mean(np.abs(map_ - truth)):.4f}   {np.mean(np.abs(mean - truth)):.4f}"
                f"   {extreme:>15.1%}"
            )


def part_3_sellers(conn):
    print("\n3. Orbit's sellers: the late share of each seller (all 96,470 delivered orders)")
    orders = load_orders(conn)[["order_id", "late"]]
    # One row per (order, seller): an order with two sellers counts for both.
    pairs = pd.DataFrame(
        conn.execute("SELECT DISTINCT order_id, seller_id FROM order_items").fetchall(),
        columns=["order_id", "seller_id"],
    )
    per_seller = (
        pairs.merge(orders, on="order_id")
        .groupby("seller_id")["late"]
        .agg(orders="size", late="sum")
    )
    share = orders["late"].mean()
    strength = 20.0  # the prior counts as 20 orders at the shop's late share
    a, b = strength * share, strength * (1 - share)
    per_seller["mle"] = per_seller["late"] / per_seller["orders"]
    per_seller["posterior_mean"] = (per_seller["late"] + a) / (per_seller["orders"] + a + b)
    few = per_seller["orders"] <= 3
    print(
        f"   sellers {len(per_seller):,}; shop late share {share:.4f}; "
        f"prior Beta({a:.2f}, {b:.2f}) (20 orders' worth)"
    )
    print(
        f"   sellers with at most 3 orders: {few.sum():,}; of them never late: "
        f"{(few & (per_seller['late'] == 0)).sum():,}, always late: "
        f"{(few & (per_seller['late'] == per_seller['orders'])).sum():,}"
    )
    tied = per_seller["late"] == 0
    print(
        f"   {tied.sum():,} sellers tie at the best MLE, late share 0; "
        f"{(tied & few).sum():,} of them have at most 3 orders"
    )
    # A ranking by MLE alone cannot tell the tied sellers apart: here the ties fall in the
    # order of the seller id, as a sort with no second rule would leave them.
    by_mle = per_seller.reset_index().sort_values(["mle", "seller_id"]).head(10)
    by_post = per_seller.reset_index().sort_values(["posterior_mean", "seller_id"]).head(10)
    for best, title in ((by_mle, "MLE"), (by_post, "posterior mean")):
        print(f"   ten 'most punctual' sellers by {title}: orders (late)")
        print(
            "      "
            + ", ".join(f"{o} ({lt})" for o, lt in zip(best["orders"], best["late"], strict=True))
        )
        print("      late share by MLE:       " + ", ".join(f"{m:.3f}" for m in best["mle"]))
        print(
            "      by posterior mean:        "
            + ", ".join(f"{m:.3f}" for m in best["posterior_mean"])
        )
    one = coin_estimates(0, 1, a, b)
    print(
        f"   one order, on time: MLE 0.000, posterior mean {one.mean:.3f}; "
        f"112 orders, none late: posterior mean {coin_estimates(0, 112, a, b).mean:.3f}"
    )
    return per_seller


def load_line():
    """The training orders of the delivery line: inputs standardized, and the delivery days.

    Only the training orders (bought before 1 June 2018): nothing on this page chooses a
    setting by the test, and the test stays unopened."""
    train, _ = split_delivery_times(load_delivery_times())
    x = Standardizer().fit_transform(train[INPUTS].to_numpy(dtype=float))
    return x, train[TARGET].to_numpy()


def part_4_gaussian(x, y):
    print(
        "\n4. The delivery line on km, kg, promised days (standardized), "
        f"{len(y):,} training orders"
    )
    line = LinearRegression().fit(x, y)
    errors = y - line.predict(x)
    sigma = noise_sigma_mle(errors)
    print(
        "   least squares, weights per spread: "
        + ", ".join(f"{w:.4f}" for w in line.weights)
        + f"; bias {line.bias:.4f}"
    )
    print(f"   σ by maximum likelihood = RMSE of the errors = {sigma:.4f} days")
    print("   σ (days)   Gaussian log-likelihood of the errors")
    for s in (6.0, 8.0, sigma, 10.0, 12.0):
        print(f"   {s:>8.4f}   {gaussian_log_likelihood(errors, s):>14,.1f}")
    return line, sigma


def part_5_map_is_ridge(x, y, sigma):
    print("\n5. MAP with a bell-curve belief τ = ridge with λ = σ² ÷ (n τ²)")
    n = len(y)
    xb = add_bias_column(x)
    for tau in (1.0, prior_tau_from_ridge_lambda(0.1, sigma, n)):
        lam = ridge_lambda_from_prior(sigma, tau, n)
        w, steps = linear_map(xb, y, sigma, tau)
        ours = Ridge(lam, standardize=False).fit(x, y)
        theirs = ScikitRidge(alpha=sigma**2 / tau**2).fit(x, y)
        gap_ours = max(abs(w[0] - ours.bias), np.abs(w[1:] - ours.weights).max())
        gap_theirs = max(abs(w[0] - theirs.intercept_), np.abs(w[1:] - theirs.coef_).max())
        timing = time_call(linear_map, xb, y, sigma, tau, repeats=5)
        print(
            f"   τ = {tau:.4f}: λ = {lam:.6f}, scikit-learn alpha = σ²/τ² = {sigma**2 / tau**2:,.2f}"
        )
        print(
            "      MAP by gradient descent: "
            + ", ".join(f"{v:.6f}" for v in w[1:])
            + f"; bias {w[0]:.6f}; {steps} steps, {timing.median * 1000:.1f} ms (median of 5)"
        )
        print("      Ridge (ours):             " + ", ".join(f"{v:.6f}" for v in ours.weights))
        print(f"      largest difference: ours {gap_ours:.1e}, scikit-learn {gap_theirs:.1e}")


def part_6_prior_and_data(x, y, sigma):
    print("\n6. One belief, τ = 1 day per spread, on more and more orders (50 draws, seed 76)")
    tau = 1.0
    rng = np.random.default_rng(76)
    print("    orders          λ   km weight MLE   km weight MAP   largest |MAP − MLE|")
    for n in (30, 300, 3_000, len(y)):
        km_mle, km_map, gaps = [], [], []
        for _ in range(1 if n == len(y) else 50):  # all orders: one "draw" is enough
            pick = rng.choice(len(y), size=n, replace=False)
            mle = LinearRegression().fit(x[pick], y[pick])
            lam = ridge_lambda_from_prior(sigma, tau, n)
            map_ = Ridge(lam, standardize=False).fit(x[pick], y[pick])
            km_mle.append(mle.weights[0])
            km_map.append(map_.weights[0])
            gaps.append(np.abs(map_.weights - mle.weights).max())
        print(
            f"   {n:>7,}   {lam:>8.5f}   {np.median(km_mle):>13.4f}   {np.median(km_map):>13.4f}"
            f"   {np.median(gaps):>19.4f}"
        )


def main():
    part_0_three_heads()
    part_1_more_flips()
    part_2_repeats()
    with connect() as conn:
        part_3_sellers(conn)
    x, y = load_line()
    _, sigma = part_4_gaussian(x, y)
    part_5_map_is_ridge(x, y, sigma)
    part_6_prior_and_data(x, y, sigma)


if __name__ == "__main__":
    main()
