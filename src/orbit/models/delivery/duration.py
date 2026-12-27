"""How long a delivery takes, in days: the number that the linear models of phase 07 predict.

How to use it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.duration    # load, split, print a summary

    # or from your own code (the pages of 'Lines and curves: linear models by hand' do this):
    from orbit.models.delivery.duration import load_delivery_times, split_delivery_times, to_arrays
    times = load_delivery_times()               # one row per delivered order, inputs known
    train, test = split_delivery_times(times)   # the same cut by time as the late model
    x_train, y_train = to_arrays(train)         # NumPy arrays: inputs (n x 2) and days (n)

What this file does:
    1. It takes the delivered orders of load_orders() ('The first prediction') and the inputs
       of load_features() ('The first model, end to end'), and puts them side by side. It
       reuses both; it copies neither.
    2. It adds the target column `delivery_days`: the time from the moment the customer bought
       to the moment the customer received the parcel, in days, with the fraction of the day
       kept (a parcel that took 6 days and 12 hours has 6.5).
    3. It keeps only the orders whose chosen inputs are all known (by default the distance and
       the weight) and says how many it left out. A line needs a number in every cell.
    4. split_delivery_times() cuts them by purchase time with split_by_time() ('Look before
       you model'): bought before 1 June 2018 = training set, from then on = test set.
    5. to_arrays() turns a table into the two NumPy arrays that a model reads.

Exactly how the target is computed:
    delivery_days = (order_delivered_customer_date - order_purchase_timestamp) in seconds
                    / 86,400 (the seconds of one day)
    Both moments come from the table `orders`. Every one of the 96,470 delivered orders has
    both (load_orders() keeps only orders with a delivery date), and every difference is
    positive: from 0.53 days to 209.6 days, median 10.2 days, on the full shop.
    The two moments are clock times of the shop without a time zone. Brazil had summer time
    until 2019, so a delivery that crossed a change of the clock is one hour (0.04 days) too
    long or too short. We leave that as it is: it is far smaller than the spread of the target.

Which orders are kept, and why:
    - delivered, with a delivery date: the same 96,470 orders as the late-delivery model;
      a parcel still on its way has no delivery time yet, so it cannot teach anything.
    - all chosen inputs known: with the default inputs (distance_km, weight_kg), 492 orders are
      left out (476 have no distance because a zip code area has no map position, 16 have no
      weight). That leaves 95,978 orders: 77,453 for training, 18,525 for the test.
    Why leave them out instead of filling the holes: the closed formula of 'Linear regression
    in one formula' needs a number in every cell, and filling a hole with a typical value
    (the median, as the late-delivery model does) invents a fact for 0.5% of the orders. To
    keep the pages of the phase simple and comparable, every page of the phase uses the same
    95,978 orders. A page that wants another column passes `inputs=[...]`.

Words used below:
    target      the number a model predicts; here the delivery time in days. In the
                late-delivery model the target was a yes/no label, `late`; here it is a number.
    input       a column the model reads (also called a feature): known at the purchase
    DataFrame   pandas' table: named columns, one row per order
    NaN         "not a number": pandas' mark for a missing number (NULL in the database)
    NumPy array NumPy's block of numbers, which the hand-written models of src/scratch read
"""

from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd

from orbit.models.delivery.data import load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import CUT_DATE, split_by_time

if TYPE_CHECKING:  # True only for a type checker such as mypy, never when the code runs
    from psycopg import Connection

# The name of the target column: the delivery time in days.
TARGET = "delivery_days"

# The inputs of the line of phase 07, in this order: the distance from the farthest seller
# to the customer (km) and the total weight of the parcel (kg). Both come from features.py.
INPUTS = ["distance_km", "weight_kg"]

# One day in seconds: 24 hours x 60 minutes x 60 seconds.
SECONDS_PER_DAY = 86_400

# The two moments the target is made of.
BOUGHT = "order_purchase_timestamp"
RECEIVED = "order_delivered_customer_date"


def add_delivery_days(orders: pd.DataFrame) -> pd.DataFrame:
    """Add the target column `delivery_days` to a table of delivered orders, and return it.

    In:  a DataFrame with the datetime64 columns order_purchase_timestamp and
         order_delivered_customer_date (the DataFrame of load_orders() works as it is).
    Out: a copy with one more column, delivery_days, a decimal number of days:
         (received - bought) in seconds / 86,400. NaN where the delivery date is missing.
    Example: bought 2018-03-01 10:00, received 2018-03-07 22:00 -> 6.5 days.
    """
    timed = orders.copy()  # a copy, so the caller's DataFrame is not changed behind its back
    # Subtracting two dates gives a "timedelta" (a length of time); .dt.total_seconds() turns
    # each one into a number of seconds, including the hours and minutes.
    seconds = (timed[RECEIVED] - timed[BOUGHT]).dt.total_seconds()
    timed[TARGET] = seconds / SECONDS_PER_DAY
    return timed


def build_delivery_times(
    orders: pd.DataFrame, features: pd.DataFrame, inputs: list[str] | None = None
) -> tuple[pd.DataFrame, int]:
    """Put orders, inputs and target together, and keep the rows whose inputs are all known.

    In:  orders    the DataFrame of load_orders() (or a small made-up one with the columns
                   order_id, order_purchase_timestamp, order_delivered_customer_date)
         features  the DataFrame of load_features() (index: order_id, columns of FEATURES)
         inputs    the input columns that must be known; default INPUTS (distance, weight)
    Out: (times, left_out)
             times     every column of `orders`, the three columns of FEATURES, and
                       delivery_days; only the rows where every column of `inputs` and the
                       target are known; same order as `orders` (oldest purchase first) and
                       the same index labels
             left_out  how many rows were dropped because a value was missing
    No database: the tests call it on a few made-up rows.
    """
    inputs = list(INPUTS if inputs is None else inputs)
    unknown = [c for c in inputs if c not in FEATURES]
    if unknown:  # a typo in a column name should stop here, not give an empty table
        raise ValueError(f"unknown input columns {unknown}; choose from {FEATURES}")
    timed = add_delivery_days(add_features(orders, features))
    # notna().all(axis=1): True for a row whose inputs and target are all filled in.
    known = timed[inputs + [TARGET]].notna().all(axis=1)
    return timed[known], int((~known).sum())


def load_delivery_times(
    conn: "Connection[Any] | None" = None, inputs: list[str] | None = None
) -> pd.DataFrame:
    """Load one row per delivered order with known inputs and its delivery time in days.

    In:  optionally an open database connection (without it, load_orders() and
         load_features() each open their own); the input columns that must be known
         (default INPUTS: distance_km and weight_kg).
    Out: the DataFrame of build_delivery_times(): on the full shop with the default inputs,
         95,978 rows (492 of the 96,470 delivered orders have a missing input), oldest
         purchase first. Its main columns: order_id, order_purchase_timestamp,
         distance_km, weight_kg, promised_days, delivery_days.
    It only reads the database. About 2 seconds on our server.
    """
    times, _ = build_delivery_times(load_orders(conn), load_features(conn), inputs)
    return times


def split_delivery_times(
    times: pd.DataFrame, cut: pd.Timestamp | str = CUT_DATE
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the table by purchase time: the same cut as every model of the course.

    In:  the DataFrame of load_delivery_times(); optionally another cut date.
    Out: (train, test): bought before the cut / bought on or after it. With the default inputs
         and cut: 77,453 and 18,525 orders. It calls split_by_time() of split.py, unchanged.
    """
    return split_by_time(times, cut)


def to_arrays(
    times: pd.DataFrame, inputs: list[str] | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """The two NumPy arrays a model reads: the inputs and the target.

    In:  a DataFrame from load_delivery_times() or split_delivery_times(); the input columns
         (default INPUTS).
    Out: (x, y): x is a float64 array of shape (rows, number of inputs), one row per order and
         one column per input, in the order of `inputs`; y is a float64 array of shape
         (rows,), the delivery days.
    It raises ValueError if a value is missing: a hole would turn every sum into NaN.
    """
    inputs = list(INPUTS if inputs is None else inputs)
    x = times[inputs].to_numpy(dtype=np.float64)
    y = times[TARGET].to_numpy(dtype=np.float64)
    if np.isnan(x).any() or np.isnan(y).any():
        raise ValueError("missing values: build the table with these inputs first")
    return x, y


if __name__ == "__main__":
    orders = load_orders()
    times, left_out = build_delivery_times(orders, load_features())
    train, test = split_delivery_times(times)
    print(f"{len(orders):,} delivered orders; {left_out:,} left out (a missing input)")
    print(f"kept {len(times):,}: training {len(train):,}, test {len(test):,}")
    for name, part in (("training", train), ("test", test)):
        days = part[TARGET]
        print(
            f"{name:>8}: delivery days mean {days.mean():.2f}, median {days.median():.2f}, "
            f"smallest {days.min():.2f}, largest {days.max():.2f}"
        )
