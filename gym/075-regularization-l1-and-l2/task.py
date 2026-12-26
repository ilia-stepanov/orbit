"""Your task for 'Regularization: L1 and L2': a price for large weights, two kinds.

Fill in the three places marked "# YOUR CODE". Each needs one to three lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/075-regularization-l1-and-l2

The tests say which function is still wrong. When all of them pass, run your code on the
page's three orders and on the real delivery times of the shop, with two near-copies of the
distance and five columns of pure noise (this part needs the database container; without it,
the script says so and stops after the three orders):

    uv run python gym/075-regularization-l1-and-l2/task.py

That takes a few seconds. The solution is at the end of the iteration page, under
"Answers: practice". The finished version is in src/scratch/linear/regularization.py.

What this file does:
    1. ridge_fit() finds the ridge line in one formula: (Xᵀ X + n λ I₀) w = Xᵀ y, with no
       price on the bias.                                                            (gap 1)
    2. soft_threshold() moves a number towards zero by t, and stops at zero.         (gap 2)
    3. lasso_fit() finds the lasso line by coordinate descent: one weight at a time, each
       update a soft threshold.                                       (gap 3: the update)
    4. main() runs both on the three orders and on the shop, and prints how the weights
       change with the price (given).

Words used below:
    weight, bias     the number an input is multiplied by, and the starting number of the line
    X, xb            the inputs; xb has a column of ones in front, for the bias
    n                the number of rows
    MSE              mean squared error: the average of (prediction − truth) squared
    λ (lam)          the price per unit of weight; the loss is MSE + price
    ridge (L2)       price = λ × the sum of the squared weights (never the bias)
    lasso (L1)       price = λ × the sum of the sizes of the weights (never the bias)
    I₀               the identity table (1 on the diagonal, 0 elsewhere) with a 0 in the
                     top-left corner, which belongs to the bias
    standardize      (value − column average) ÷ column spread, so every column has average 0
                     and spread 1 and every weight pays the same price per unit
    soft threshold   S(a, t) = sign(a) × max(|a| − t, 0): 0.30 with t = 0.1 gives 0.20,
                     0.06 gives exactly 0
    ρ (rho)          for one column, (1 ÷ n) × the sum of column value × what the other
                     weights left unexplained: how hard the data pulls on that weight
"""

import numpy as np


def add_bias_column(x: np.ndarray) -> np.ndarray:
    """Put a column of ones in front of a table of inputs (given)."""
    return np.column_stack([np.ones(len(x)), x])


def standardize(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(x − average) ÷ spread, column by column (given). Returns (scaled x, averages, spreads)."""
    mean, spread = x.mean(axis=0), x.std(axis=0)
    spread = np.where(spread > 0, spread, 1.0)  # a constant column is left as it is
    return (x - mean) / spread, mean, spread


def ridge_fit(x: np.ndarray, y: np.ndarray, lam: float) -> tuple[float, np.ndarray]:
    """The ridge line from one formula: solve (Xᵀ X + n λ I₀) w = Xᵀ y.

    In:  inputs x (n rows, d columns, used as they are), answers y, the price λ.
    Out: (bias, weights).
    Example: the three orders x = 1, 2, 3 (thousand km), y = 8, 12, 13 days, λ = 1/3 (so
    n λ = 1): Xᵀ X + I₀ = [[3, 6], [6, 15]], Xᵀ y = [33, 71], w = (7.667, 1.667).
    """
    xb = add_bias_column(np.asarray(x, dtype=np.float64))
    y = np.asarray(y, dtype=np.float64)
    columns = xb.shape[1]  # the bias column and one column per input
    # YOUR CODE (gap 1, about three lines, in place of the next line): make I₀ with
    # np.eye(columns) and set its corner [0, 0] to 0; then solve
    # (xb.T @ xb + n * lam * I₀) w = xb.T @ y with np.linalg.solve, where n = len(y).
    w = np.zeros(columns)  # a placeholder: bias 0, weights 0
    return float(w[0]), w[1:]


def soft_threshold(value, threshold):
    """S(a, t) = sign(a) × max(|a| − t, 0), for a number or a whole array.

    Examples with t = 0.1: 0.30 → 0.20, −0.30 → −0.20, 0.06 → 0.0, −0.06 → 0.0.
    """
    value = np.asarray(value, dtype=np.float64)
    # YOUR CODE (gap 2, one line, in place of the next line): np.sign(value) times
    # np.maximum(np.abs(value) - threshold, 0.0).
    return value


def lasso_fit(
    x: np.ndarray, y: np.ndarray, lam: float, max_sweeps: int = 10_000, tolerance: float = 1e-10
) -> tuple[float, np.ndarray]:
    """The lasso line, MSE + λ × Σ|w|, by coordinate descent.

    In:  inputs x (n, d, used as they are), answers y, the price λ.
    Out: (bias, weights).
    The bias pays no price, so the columns and the answers are centred (their averages
    subtracted); the bias is found at the end. Then, sweep after sweep, each weight j in turn
    gets the best value with every other weight held still:
        ρ = (1 ÷ n) × Σ x_ij × r_i  +  z_j × w_j       (r = the answers minus X w, so far)
        new w_j = S(ρ, λ ÷ 2) ÷ z_j                      (z_j = (1 ÷ n) × Σ x_ij², the column's
                                                          average square: 1 if standardized)
    """
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    n, d = x.shape
    x_mean, y_mean = x.mean(axis=0), y.mean()
    xc, yc = x - x_mean, y - y_mean  # centred: the bias drops out
    z = np.sum(xc**2, axis=0) / n  # each column's average square
    w = np.zeros(d)
    residual = yc.copy()  # what the weights leave unexplained: all of it while w = 0
    for _ in range(max_sweeps):
        largest_move = 0.0
        for j in range(d):
            # YOUR CODE (gap 3, two lines, in place of the next line): rho as in the
            # docstring, with xc[:, j], residual, n, z[j] and w[j]; then
            # new = soft_threshold(rho, lam / 2) / z[j].
            new = w[j] + 0.0 * z[j]  # a placeholder: the weight never moves
            move = new - w[j]
            residual -= move * xc[:, j]  # keep residual = yc − xc @ w true
            w[j] = new
            largest_move = max(largest_move, abs(move))
        if largest_move <= tolerance:  # no weight moved: the bottom is reached
            break
    return float(y_mean - x_mean @ w), w


def main() -> None:
    """Run your two lines on the three orders and on the shop (given)."""
    # 1. The page's three orders: thousands of km, days.
    x = np.array([[1.0], [2.0], [3.0]])
    y = np.array([8.0, 12.0, 13.0])
    bias, weights = ridge_fit(x, y, 1 / 3)
    print(f"three orders, ridge λ = 1/3: bias {bias:.3f}, weight {weights[0]:.3f}", end="")
    print("  (page: 7.667, 1.667)")
    for lam in (1.0, 4.0):
        bias, weights = lasso_fit(x, y, lam)
        print(f"three orders, lasso λ = {lam}: weight {weights[0]:.3f}", end="")
        print("  (page: 1.750 for λ = 1, 0.000 for λ = 4)")

    # 2. The shop: distance, the same distance in miles with a little noise, weight, promised
    #    days, and five columns of pure noise. Training orders only, standardized.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.duration import load_delivery_times, split_delivery_times

    try:
        train, _ = split_delivery_times(load_delivery_times())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    km = train["distance_km"].to_numpy()
    miles = km / 1.609344 + np.random.default_rng(1).normal(scale=0.05, size=len(km))
    noise = np.random.default_rng(75).normal(size=(len(km), 5))  # useless on purpose
    x = np.column_stack([km, miles, train["weight_kg"], train["promised_days"], noise])
    y = train["delivery_days"].to_numpy()
    xs, _, _ = standardize(x)
    names = ["km", "miles", "kg", "promised", "noise1", "noise2", "noise3", "noise4", "noise5"]
    print("\nweights per spread, 77,453 training orders (page: theory part 7)")
    print("        λ  model  " + "".join(f"{name:>9}" for name in names))
    for lam in (3.0, 0.3, 0.03):
        for model, fit in (("lasso", lasso_fit), ("ridge", ridge_fit)):
            _, weights = fit(xs, y, lam)  # (+ 0.0 below prints −0.0 as 0.000)
            print(f"{lam:>9}  {model}  " + "".join(f"{w + 0.0:>9.3f}" for w in weights))


if __name__ == "__main__":
    main()
