"""Made-up orders whose answer we know: the test data of the late-delivery model.

From 'Tests for machine learning code'. The real orders can only say how good the model is;
they cannot say whether the training code is right, because nobody knows the "true" rule
behind them. Made-up (synthetic) orders can: we write the rule ourselves, draw orders from it,
and check that the training code finds it again. They also need no database, so the tests
that use them run anywhere in a fraction of a second.

How to use it, from Python (no database needed):

    from orbit.models.delivery.synthetic import synthetic_orders
    orders = synthetic_orders(n=2_000, seed=1)      # the same 2,000 orders for seed 1, always
    noise = synthetic_orders(n=2_000, seed=1, signal=False)   # labels that ignore the inputs

What this file does:
    1. It draws n orders with the columns that load_orders() + add_features() give the
       model: order_id, customer_id, the purchase time and the promised day, the label `late`,
       and the three inputs distance_km, weight_kg and promised_days. Their sizes look like
       the shop's: distance around 450 km, weight around 0.8 kg, about 24 promised days.
    2. It decides each label with a known rule, TRUE_RULE: far orders are more often late,
       generously promised orders less often (a logistic curve, as in 'Logistic regression
       by hand'). With signal=False the label is a coin with the same share of late orders
       that ignores the inputs: there is nothing to learn.
    3. It leaves a few holes (NaN) in distance and weight, as the real data has.
    The purchase times run from 1 January to 29 August 2018, so the cut of the course
    (1 June 2018) leaves about 60% of the orders for training and 40% for the exam.

Words used below:
    synthetic data  data made up by a program from a rule we chose, instead of collected
    seed            the starting number of the random generator: the same seed gives the same
                    orders on every run and every computer ('Randomness you can repeat')
    logit           the score before the S-curve: probability = 1 / (1 + e^(-logit))
    NaN             "not a number": pandas' mark for a missing number
"""

import numpy as np
import pandas as pd

from orbit.models.delivery.data import LABEL

# The rule behind the made-up labels, as the weights of a logistic regression on the raw
# inputs: logit = start + per_1000_km x distance / 1000 + per_promised_day x (days - 24).
# Read it as: 1,000 km farther raises the score by 1.2; each promised day above 24 lowers it
# by 0.12. With start = -4.2 about 7.4% of the made-up orders are late (short promises
# and long distances push the average up), near the shop's 6.8%. Weight plays no part, on
# purpose: a test can check that the model leaves it almost alone.
TRUE_RULE = {"start": -4.2, "per_1000_km": 1.2, "per_promised_day": -0.12}

# The first and last purchase day of the made-up orders: around the cut of 1 June 2018.
FIRST_DAY = pd.Timestamp("2018-01-01")
DAYS = 240


def true_probability(distance_km: np.ndarray, promised_days: np.ndarray) -> np.ndarray:
    """The probability of "late" that TRUE_RULE gives each order (the answer the model seeks).

    Example: 450 km and 24 promised days give logit -4.2 + 1.2 x 0.45 + 0 = -3.66, so the
    probability is 1 / (1 + e^3.66) = 0.025; 2,000 km and 10 days give
    -4.2 + 2.4 + 1.68 = -0.12, probability 0.47.
    """
    logit = (
        TRUE_RULE["start"]
        + TRUE_RULE["per_1000_km"] * distance_km / 1000
        + TRUE_RULE["per_promised_day"] * (promised_days - 24)
    )
    return 1 / (1 + np.exp(-logit))


def synthetic_orders(
    n: int = 2_000, seed: int = 0, signal: bool = True, holes: float = 0.005
) -> pd.DataFrame:
    """Draw n made-up delivered orders with the columns the model's code expects.

    In:  n       how many orders
         seed    the seed of the random generator: same seed, same orders
         signal  True = labels from TRUE_RULE; False = labels that ignore the inputs (a coin
                 with the same overall share of late orders), so nothing can be learned
         holes   the share of distances and of weights left missing (NaN)
    Out: a DataFrame, one row per order, sorted by purchase time as load_orders() sorts, with
         order_id, customer_id, order_purchase_timestamp, order_estimated_delivery_date,
         late (0 or 1), distance_km, weight_kg, promised_days.
    """
    rng = np.random.default_rng(seed)  # every random number below comes from this generator
    # Purchase times: n moments spread at random over DAYS days, sorted, oldest first.
    seconds = np.sort(rng.uniform(0, DAYS * 86_400, n))
    bought = FIRST_DAY + pd.to_timedelta(seconds, unit="s")
    # The inputs. lognormal: most values small, a few large, never negative (like the shop).
    distance = rng.lognormal(mean=np.log(450), sigma=0.9, size=n).clip(0, 4_000)
    weight = rng.lognormal(mean=np.log(0.8), sigma=1.2, size=n).clip(0.01, 150)
    promised = rng.integers(5, 45, size=n).astype(float)
    p = true_probability(distance, promised)
    if not signal:
        p = np.full(n, p.mean())  # the same chance for everyone: the inputs tell nothing
    late = (rng.uniform(size=n) < p).astype(int)  # a weighted coin per order
    orders = pd.DataFrame(
        {
            "order_id": [f"made-up-{seed}-{i}" for i in range(n)],
            "customer_id": [f"customer-{i % (n // 2 + 1)}" for i in range(n)],
            "order_purchase_timestamp": bought,
            "order_estimated_delivery_date": bought.normalize()
            + pd.to_timedelta(promised, unit="D"),
            LABEL: late,
            "distance_km": distance,
            "weight_kg": weight,
            "promised_days": promised,
        }
    )
    # A few holes, at random rows, after the labels were drawn (as missing data in the shop:
    # the parcel was late or not whether or not we know its weight).
    for column in ("distance_km", "weight_kg"):
        orders.loc[rng.uniform(size=n) < holes, column] = np.nan
    return orders
