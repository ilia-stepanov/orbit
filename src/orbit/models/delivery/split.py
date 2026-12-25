"""Set the newest orders aside as the exam: one split by time, shared by every model of the phase.

How to use it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.split     # load, split, print both parts

    # or from your own code ('The first model, end to end' does this):
    from orbit.models.delivery.data import load_orders
    from orbit.models.delivery.split import split_by_time
    train, test = split_by_time(load_orders())

What this file does:
    1. It takes the delivered orders from load_orders() (one row per order, with the label
       `late`) and a cut date, by default CUT_DATE = 1 June 2018, 00:00.
    2. Every order bought BEFORE the cut goes into the training set; every order bought ON
       OR AFTER the cut goes into the test set. Nothing is shuffled and nothing is lost.
    3. Run as a program, it prints the size and the late share of both parts.

On the full shop (96,470 delivered orders, 6,534 late) the result is:
    training set  77,867 orders bought 15 Sep 2016 to 31 May 2018, 5,862 late (7.53%)
    test set      18,603 orders bought  1 Jun 2018 to 29 Aug 2018,   672 late (3.61%)
The test set is the newest 19.3% of the orders: the last three months of the data.

Why by time, and not at random: the model will be used on orders of the future. A random
split puts orders from the same weeks into both parts, so the model can learn "this week was
a bad week" from orders that, on the day of a real prediction, have not arrived yet. A split by
time trains on the past and tests on a later period that the model has never seen, as in real
use. 'Look before you model' measures the difference.

One limit, on purpose: the split uses the purchase time only. 2,438 training orders were
bought before the cut but delivered after it, so on 1 June 2018 their labels were not known
yet. The split keeps them, because the label is all that is missing at that moment, not a
view of the exam period's orders. A stricter split leaves a gap (a few weeks between the two
parts); 'Leakage: when the answer hides in the data' comes back to it.

Words used below:
    training set    the examples a model learns from
    test set        the examples kept aside, never seen while training, used once at the end
                    to measure how good the model is: the exam
    split by time   training set = older orders, test set = newer orders, cut at one date
    cut date        the moment that separates the two parts
    DataFrame       pandas' table: named columns, one row per example
    late share      the share of orders whose label `late` is 1: late orders / all orders
"""

import pandas as pd

from orbit.models.delivery.data import LABEL, load_orders

# The cut. Orders bought before this moment train the model; orders bought at or after it are
# the exam. Fixed in the code, so that every model of the phase is scored on the same orders.
# Why 1 June 2018: it leaves about four fifths of the orders for training and the last three
# whole months (June, July, August 2018) for the exam.
CUT_DATE = pd.Timestamp("2018-06-01 00:00:00")

# The column that says when an order happened: the moment the customer bought it. It is
# known for every order, and it is the moment the late-delivery model makes its prediction.
TIME_COLUMN = "order_purchase_timestamp"


def split_by_time(
    orders: pd.DataFrame, cut: pd.Timestamp | str = CUT_DATE, time_column: str = TIME_COLUMN
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the orders into a training set (before the cut) and a test set (from the cut on).

    In:  orders       a DataFrame with a date column `time_column`, filled in for every row
                      (the DataFrame from load_orders() works as it is)
         cut          the cut date: a pandas Timestamp or a text such as "2018-06-01"
         time_column  the column to cut on, by default the purchase time
    Out: (train, test), two DataFrames with all the columns of `orders`:
             train  the rows with time_column <  cut, in their original order
             test   the rows with time_column >= cut, in their original order
         Every row lands in exactly one part, and each row keeps its index (its row label in
         `orders`), so a row of either part can be found again in `orders`.

    It raises ValueError if a row has no time (it would fit in neither part and be lost
    without a word) or if one of the two parts would be empty (a cut outside the data).
    """
    cut = pd.Timestamp(cut)
    times = orders[time_column]
    missing = int(times.isna().sum())
    if missing:
        raise ValueError(f"{missing} rows have no {time_column}: they fit in neither part")
    before = times < cut  # a Series of True/False, one per row: True = bought before the cut
    train = orders[before]  # the rows where `before` is True
    test = orders[~before]  # ~ turns True into False and back: the other rows
    if train.empty or test.empty:
        raise ValueError(f"the cut {cut} leaves one part empty: pick a date inside the data")
    return train, test


def describe(part: pd.DataFrame, time_column: str = TIME_COLUMN) -> str:
    """One line about one part of the split: size, first and last purchase day, late orders.

    In:  a DataFrame of orders with the label column `late`.
    Out: a text such as "77,867 orders, 2016-09-15 to 2018-05-31, 5,862 late (7.53%)".
    """
    first = part[time_column].min().date()
    last = part[time_column].max().date()
    late = int(part[LABEL].sum())
    # The mean of a column of 0s and 1s is the share of 1s: here the late share.
    return f"{len(part):,} orders, {first} to {last}, {late:,} late ({part[LABEL].mean():.2%})"


if __name__ == "__main__":
    train, test = split_by_time(load_orders())
    print(f"cut date: {CUT_DATE}  (bought before it: training; at or after it: test)")
    print("training set:", describe(train))
    print("test set:    ", describe(test))
    print(f"test share of all orders: {len(test) / (len(train) + len(test)):.1%}")
