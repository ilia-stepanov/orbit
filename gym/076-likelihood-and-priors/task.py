"""Your task for 'Likelihood and priors': choose the best numbers by the data, or by the data
and a belief.

Fill in the three places marked "# YOUR CODE". Each needs one to four lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/076-likelihood-and-priors

The tests say which function is still wrong. When all of them pass, run your code on the
page's coin and on the real delivery times of the shop (this part needs the database
container; without it, the script says so and stops after the coin):

    uv run python gym/076-likelihood-and-priors/task.py

That takes a few seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/linear/likelihood.py.

What this file does:
    1. log_likelihood() says how probable a list of yes/no outcomes is under the chances p:
       the sum of ln(p) for each 1 and ln(1 − p) for each 0.                        (gap 1)
    2. coin_map() turns a Beta(a, b) belief and the flips into the belief after the flips,
       and returns its peak, the MAP estimate.                                       (gap 2)
    3. negative_log_posterior() scores the weights of a straight line: how unlikely its errors
       are as bell-curve noise of spread σ, plus how unlikely its weights are under the belief
       "each weight is near 0, with spread τ".                                       (gap 3)
    4. map_fit() walks downhill on your negative_log_posterior(), measuring its slopes by
       nudging, and returns the MAP weights (given).
    5. main() runs it all on the coin and on the shop, and compares your MAP line with the ridge
       formula of 'Regularization: L1 and L2' (given).

Words used below:
    likelihood       how probable the data we saw are, for given numbers of the model
    ln               the natural logarithm (np.log); ln of a product is the sum of the lns
    MLE              maximum likelihood estimate: the numbers with the largest likelihood
    prior            the belief before the data; posterior: the belief after the data
    MAP              maximum a posteriori: the peak of the posterior
    Beta(a, b)       a belief about a chance between 0 and 1; after h heads and t tails it
                     becomes Beta(a + h, b + t); its peak is (a − 1) ÷ (a + b − 2) when a, b > 1
    X, xb, w         xb is the table of inputs with a column of ones in front; w is the bias and
                     the weights; the predictions are xb @ w
    σ (sigma)        the spread of the noise around the line, in days
    τ (tau)          the spread of the belief about each weight
    λ (lambda)       the ridge price: loss = MSE + λ × Σ w²; a belief τ is the price
                     λ = σ² ÷ (n τ²)
"""

import numpy as np

EPSILON = float(np.finfo(np.float64).eps)  # the clip of the log loss: about 2.2e-16


def log_likelihood(outcomes, p) -> float:
    """Σ [y × ln(p) + (1 − y) × ln(1 − p)]: ln of how probable the outcomes y are.

    In:  outcomes, a list of 0 and 1; p, one chance for all rows (a coin) or one per row (a
         model's predictions).
    Out: one number ≤ 0. Example: three heads with p = 0.8: 3 × ln(0.8) = −0.6694.
    The log loss of 'Logistic regression by hand' is −(this) ÷ n.
    """
    y = np.asarray(outcomes, dtype=np.float64)
    p = np.clip(np.broadcast_to(np.asarray(p, dtype=np.float64), y.shape), EPSILON, 1 - EPSILON)
    # YOUR CODE (gap 1, one line, in place of the next line): the sum over the rows of
    # y * np.log(p) + (1 - y) * np.log(1 - p).
    total = 0.0  # a placeholder
    return float(total)


def coin_map(heads: int, flips: int, a: float, b: float) -> float:
    """The MAP chance of heads after `heads` out of `flips`, with the prior Beta(a, b).

    The posterior is Beta(a + heads, b + tails); its peak is (A − 1) ÷ (A + B − 2) for the
    posterior's two numbers A and B (both above 1 in every case on the page).
    Example: 3 heads of 3 with Beta(5, 5): Beta(8, 5), peak 7 ÷ 11 = 0.636.
    """
    # YOUR CODE (gap 2, two lines, in place of the next line): the posterior's two numbers
    # (tails = flips − heads), then the peak.
    return heads / flips  # a placeholder: the MLE, which ignores the belief


def negative_log_posterior(xb, y, w, sigma: float, tau: float) -> float:
    """−ln(likelihood of the errors) − ln(prior of the weights), for a straight line.

    In:  xb (n rows, first column ones), the n answers y, w (the bias, then the d weights),
         σ and τ.
    Out: one number, the smaller the better:
         Σ e² ÷ (2σ²) + (n ÷ 2) ln(2π σ²)   +   Σ w² ÷ (2τ²) + (d ÷ 2) ln(2π τ²)
         with e = y − xb @ w the errors; the bias w[0] gets no belief, so the second half uses
         only w[1:], and d is the number of those weights.
    Example: one row, xb = [[1, 1]], y = [3], w = (1, 1), σ = τ = 1: the error is 1, so
    0.5 + 0.9189 + 0.5 + 0.9189 = 2.8379.
    """
    xb = np.asarray(xb, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    w = np.asarray(w, dtype=np.float64)
    n, d = len(y), len(w) - 1
    # YOUR CODE (gap 3, about four lines, in place of the next line): the errors, then the
    # four parts of the formula above (np.log, np.pi, np.sum).
    return 0.0 * n * d  # a placeholder


def map_fit(x, y, sigma: float, tau: float, max_steps: int = 10_000) -> np.ndarray:
    """The MAP line: walk downhill on negative_log_posterior() (given).

    In:  inputs x (n, d, used as they are), answers y, σ, τ.
    Out: w, the bias and the d weights.
    The slopes are measured by nudging each number of w up and down by h (the central
    difference of 'Slopes: the derivative'): the walk needs nothing but your function. The
    step is 1 ÷ the bowl's steepest curvature, the largest eigenvalue of Xᵀ X ÷ σ² + I₀ ÷ τ².
    """
    xb = np.column_stack([np.ones(len(x)), np.asarray(x, dtype=np.float64)])
    y = np.asarray(y, dtype=np.float64)
    belief = np.eye(xb.shape[1]) / tau**2
    belief[0, 0] = 0.0  # no belief about the bias
    step = 1.0 / np.linalg.eigvalsh(xb.T @ xb / sigma**2 + belief)[-1]
    w = np.zeros(xb.shape[1])
    h = 1e-3  # the nudge; the bowl is a parabola, so the central difference is exact

    def nlp(v):
        return negative_log_posterior(xb, y, v, sigma, tau)

    for _ in range(max_steps):
        slopes = np.array([(nlp(w + h * e) - nlp(w - h * e)) / (2 * h) for e in np.eye(len(w))])
        if np.linalg.norm(slopes) <= 1e-6:  # flat: the bottom
            break
        w = w - step * slopes
    return w


def ridge_formula(x, y, lam: float) -> np.ndarray:
    """The ridge line of 'Regularization: L1 and L2': (Xᵀ X + n λ I₀) w = Xᵀ y (given)."""
    xb = np.column_stack([np.ones(len(x)), x])
    price = np.eye(xb.shape[1])
    price[0, 0] = 0.0
    return np.linalg.solve(xb.T @ xb + len(y) * lam * price, xb.T @ y)


def main() -> None:
    """Run your three functions on the coin and on the shop (given)."""
    # 1. The coin: three heads, then the numbers of heads the page's computer coin gave.
    print(f"three heads, p = 0.8: log-likelihood {log_likelihood([1, 1, 1], 0.8):.4f}", end="")
    print("  (page: -0.6694)")
    for heads, flips in ((3, 3), (16, 30), (146, 300)):
        print(f"{heads:>4} heads of {flips:>3}: MLE {heads / flips:.3f}, ", end="")
        print(f"MAP with Beta(5, 5) {coin_map(heads, flips, 5, 5):.3f}")
    print("(page: 1.000 / 0.636, 0.533 / 0.526, 0.487 / 0.487)")

    # 2. The shop: km, kg and promised days, standardized, training orders only.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.duration import load_delivery_times, split_delivery_times

    try:
        train, _ = split_delivery_times(load_delivery_times())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    x = train[["distance_km", "weight_kg", "promised_days"]].to_numpy(dtype=float)
    x = (x - x.mean(axis=0)) / x.std(axis=0)
    y = train["delivery_days"].to_numpy()
    n = len(y)
    plain = ridge_formula(x, y, 0.0)
    sigma = float(np.sqrt(np.mean((y - plain[0] - x @ plain[1:]) ** 2)))  # the MLE of σ
    print(f"\n{n:,} training orders; σ by maximum likelihood (the RMSE) = {sigma:.4f} days")
    for tau in (1.0, sigma / np.sqrt(n * 0.1)):
        lam = sigma**2 / (n * tau**2)
        w = map_fit(x, y, sigma, tau)
        ridge = ridge_formula(x, y, lam)
        print(f"τ = {tau:.4f} → λ = {lam:.6f}: MAP " + ", ".join(f"{v:.6f}" for v in w[1:]))
        print(f"{'':>26}ridge " + ", ".join(f"{v:.6f}" for v in ridge[1:]), end="")
        print(f"   largest difference {np.abs(w - ridge).max():.1e}")


if __name__ == "__main__":
    main()
