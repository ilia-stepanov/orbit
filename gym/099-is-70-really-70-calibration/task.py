"""Your task for 'Is 70% really 70%? Calibration': measure the promise of a probability, and
repair it with a staircase that never goes down.

Fill in the three places marked "# YOUR CODE". Each needs one to five lines. Then run, from
the project folder (~/orbit):

    uv run pytest gym/099-is-70-really-70-calibration

The tests say which function is still wrong. When all of them pass, run your functions on
the page's ten forecasts and on the late-delivery model's exam (about 3 seconds; the shop
part needs the database and is skipped without it):

    uv run python gym/099-is-70-really-70-calibration/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/metrics/calibration.py.

What this file does:
    1. brier() is the mean squared distance between probability and answer.       (gap 1)
    2. ece() puts every probability into its bin, counts the orders, their mean
       probability and their share of late ones per bin, and adds up the gaps, each weighted
       by the share of orders in its bin: the expected calibration error.          (gap 2)
    3. pav() walks from left to right and merges a block with the block before it whenever
       the block before is higher: the pool-adjacent-violators algorithm.          (gap 3)
    4. quantile_edges(), staircase() and main() are given.

Words used below:
    label        the true answer of an order: 1 = late, 0 = on time
    probability  the model's number from 0 to 1 for "late"
    bin          a slice of the probability line; `edges` holds the n + 1 borders of n bins
    bin id       the number of the bin a probability falls into: 0, 1, ..., n - 1
    calibrated   in every bin, the share of late orders equals the mean probability
    ECE          expected calibration error: Σ (orders in bin / all orders) x |share late -
                 mean probability|, over the bins that hold at least one order
    Brier score  the mean of (probability - label) squared
    block        a run of neighbouring values that PAV has merged into one value, their
                 weighted mean
    violator     a block that is higher than the block after it; it breaks "never down"
    bincount     NumPy's counter: np.bincount([0, 2, 2], minlength=4) = [1, 0, 2, 0]; with
                 weights=[a, b, c] it adds up the weights per bin instead: [a, 0, b + c, 0]
"""

import numpy as np


def brier(y, p) -> float:
    """The Brier score: (1 / n) x Σ (p_i - y_i)².

    Example: a late order (y = 1) given 0.8 costs (0.8 - 1)² = 0.04; an on-time order (y = 0)
             given 0.8 costs 0.64; the two together: (0.04 + 0.64) / 2 = 0.34.
    """
    y, p = np.asarray(y, dtype=np.float64), np.asarray(p, dtype=np.float64)
    # YOUR CODE (gap 1): the mean of the squared differences. One line, replacing the next.
    return 0.0


def ece(y, p, edges) -> float:
    """The expected calibration error on the bins given by `edges`.

    Example: the page's ten forecasts in five bins of width 0.2 have the gaps 0.1, 0.2, 0.4,
             0.3, 0.1 with two forecasts each: ECE = 0.2 x (0.1 + 0.2 + 0.4 + 0.3 + 0.1) = 0.22.
    """
    y, p = np.asarray(y, dtype=np.float64), np.asarray(p, dtype=np.float64)
    edges = np.asarray(edges, dtype=np.float64)
    # YOUR CODE (gap 2), five or six lines, replacing the `return 0.0` below:
    #   - the bin of every probability: ids = np.searchsorted(edges[1:-1], p). It counts the
    #     inner edges strictly below p, so a probability exactly on an edge goes into the
    #     lower bin, as scikit-learn does;
    #   - per bin (k = len(edges) - 1 bins): the count, np.bincount(ids, minlength=k), the sum
    #     of the probabilities and the number of late orders (np.bincount with weights=p, and
    #     with weights=y);
    #   - over the bins whose count is above 0: mean probability = sum / count, share late =
    #     late / count, and ECE = Σ count / n x |share late - mean probability|.
    return 0.0


def pav(values) -> np.ndarray:
    """The closest sequence to `values` (in squared error) that never goes down.

    Example: [1, 3, 2, 4] -> 3 is higher than the 2 after it (a violator) -> merge them into
             one block of value 2.5 -> [1, 2.5, 2.5, 4].
             [0, 1, 0, 0] -> merge 1 and 0 -> 0.5 (x2); then 0.5 and 0 -> 1/3 (x3) ->
             [0, 1/3, 1/3, 1/3].
    """
    block_value: list[float] = []  # the value (the mean) of each block so far
    block_size: list[int] = []  # how many of the values each block holds
    for v in np.asarray(values, dtype=np.float64):
        block_value.append(float(v))  # every new value starts as a block of its own
        block_size.append(1)
        while len(block_value) > 1 and block_value[-2] > block_value[-1]:
            # YOUR CODE (gap 3): merge the last two blocks into one. Its size is the sum of
            # the two sizes, its value the mean of all the values it holds:
            # (value_a x size_a + value_b x size_b) / (size_a + size_b). Remove the last block
            # and put the merged one in place of the one before it. Four lines, replacing the
            # `break` below (without them the loop would never end).
            break
    return np.repeat(block_value, block_size)


def quantile_edges(p, n_bins: int) -> np.ndarray:
    """Edges of n_bins bins with the same number of probabilities in each (given)."""
    return np.percentile(np.asarray(p, dtype=np.float64), np.linspace(0, 100, n_bins + 1))


def staircase(p, y) -> np.ndarray:
    """Isotonic regression with your pav(): sort the orders by probability, fit the labels
    with a staircase that never goes down, and put the fitted values back in the orders'
    own order (given). Equal probabilities are not merged here; the finished version in
    src/scratch/metrics/calibration.py merges them first, as scikit-learn does."""
    order = np.argsort(np.asarray(p), kind="stable")
    fitted = np.empty(len(order))
    fitted[order] = pav(np.asarray(y, dtype=np.float64)[order])
    return fitted


def main() -> None:
    """Run your functions on the page's ten forecasts and on the shop (given)."""
    # 1. The page's ten made-up forecasts of rain, five bins of width 0.2.
    y10 = np.array([0, 0, 1, 0, 1, 1, 0, 1, 1, 1])
    p10 = np.array([0.1, 0.1, 0.3, 0.3, 0.6, 0.6, 0.8, 0.8, 0.9, 0.9])
    print(
        f"ten forecasts  ECE {ece(y10, p10, np.linspace(0, 1, 6)):.4f}"
        f"  Brier {brier(y10, p10):.4f}   (page: 0.2200 and 0.1620)"
    )
    print(f"PAV [0, 1, 0, 0, 1, 0, 1, 1] -> {np.round(pav([0, 1, 0, 0, 1, 0, 1, 1]), 3).tolist()}")

    # 2. The shop: the model of the phase on its 18,603 exam orders.
    import psycopg  # the PostgreSQL driver: imported here to recognise its errors

    from orbit.models.delivery.data import LABEL, load_orders
    from orbit.models.delivery.features import FEATURES, add_features, load_features
    from orbit.models.delivery.split import split_by_time
    from orbit.models.delivery.train import build_pipeline, late_probability

    try:
        orders = add_features(load_orders(), load_features())
    except (psycopg.Error, SystemExit) as error:  # no database, or no .env with the password
        print(f"no database ({type(error).__name__}): the shop part is skipped")
        return
    train, test = split_by_time(orders)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    p = late_probability(model, test)  # one probability of "late" per exam order
    y = test[LABEL].to_numpy().astype(int)
    print(
        f"the exam       ECE {ece(y, p, quantile_edges(p, 10)):.4f}  Brier {brier(y, p):.5f}"
        f"   (page: 0.0535 and 0.03729)"
    )
    fitted = staircase(p, y)
    print(
        f"staircase on the exam's own labels (hindsight): {len(np.unique(fitted))} steps,"
        f" mean {fitted.mean():.4f} = share late {y.mean():.4f}, Brier {brier(y, fitted):.5f}"
    )


if __name__ == "__main__":
    main()
