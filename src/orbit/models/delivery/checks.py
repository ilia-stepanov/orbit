"""The checks a model needs instead of exact answers: on its data, and on its behavior.

From 'Tests for machine learning code'. A test of ordinary code compares an output with the
one right answer. A model has no such answer for an order: it gives a probability, and it is
wrong about many orders on purpose (it catches 76 of the 672 late exam orders). So its tests
check rules that must hold whatever the exact numbers are:

    data      what comes in is what the model was built for: the right columns and types,
              one row per order, labels 0 or 1, a believable share of late orders, inputs
              inside physical limits, a split by time without overlap
    behavior  what the trained model does: more promised days lower the probability, a
              longer distance raises it, the order's id changes nothing, and on the exam it
              ranks better than a floor written down in advance

This file holds the rules and their limits, each limit measured on the real shop and written
next to its reason; tests/test_delivery_data_and_behavior.py runs them on the real data, and
tests/test_delivery_checks.py shows on made-up orders that each rule catches what it should.

How to run it, from the project folder (~/orbit), with the database container running
(it only reads):

    uv run python -m orbit.models.delivery.checks     # measure the real data, list problems

It prints what it measured, then either "no problems" (exit status 0) or one line per
problem (exit status 1), so a script or a git hook can use it.

What this file does:
    1. LIMITS: the limits of the data checks, with the measured value behind each.
    2. check_examples(): every data rule on a table of examples (load_orders() +
       add_features()); returns the list of problems, empty when all is well.
    3. check_split(): the rules of the split by time.
    4. FLOORS: the lowest exam scores the finished model may have, chosen from the measured
       0.7343 and its bootstrap range.
    5. effect_of_change(): how much the model's probability moves when one input changes,
       for the behavior tests.
    6. measure(): the numbers behind the limits, for the report of main().
    7. feature_differences() and check_same_features() (from 'One feature, two codes:
       training-serving skew'): compare the inputs that training computed with the inputs
       that serving computed for the SAME orders, row by row; serving/delivery_consistency.py
       runs them on the real shop.

Words used below:
    example         one order with its inputs and its label (1 = late, 0 = on time)
    physical limit  a value no real order can pass: no two places in Brazil are more than
                    about 4,400 km apart, a parcel weighs more than nothing
    share           a count divided by the number of orders: 476 of 96,470 = 0.49%
    oddity          a value in the real data that is wrong but known (a map position in
                    the ocean); the rules allow a small measured share of them
    floor           the lowest score that is still accepted; below it, the check fails
    exit status     the number a program gives back when it ends; 0 means success
    skew            (training-serving skew) an input computed one way for training and
                    another way when the model serves; nothing crashes, answers get worse
    tolerance       how far two numbers may be apart and still count as equal
"""

import sys
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from pandas.api import types
from sklearn.pipeline import Pipeline

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES

# The columns every table of examples must have, and the kind of values each must hold.
# "text", "time", "whole" (whole numbers) and "number" (decimal numbers, NaN allowed).
SCHEMA = {
    "order_id": "text",
    "order_purchase_timestamp": "time",
    "order_estimated_delivery_date": "time",
    LABEL: "whole",
    "distance_km": "number",
    "weight_kg": "number",
    "promised_days": "number",
}


@dataclass(frozen=True)
class Limits:
    """The limits of the data checks. Each comment gives what the real shop measured.

    Measured with `uv run python -m orbit.models.delivery.checks` on 27 December 2026.
    """

    # At least this many examples: the real shop has 96,470. A broken join or WHERE would
    # lose thousands; the shop only grows.
    min_orders: int = 90_000
    # The share of late orders must lie in this band: 6.77% on the whole shop; the months
    # range from 0.75% to 19.0%, so a band for the whole table is wide on purpose. A flipped
    # label (93%) or a label that is always 0 (0%) falls far outside.
    late_share: tuple[float, float] = (0.03, 0.12)
    # At most this share of an input may be missing: distance 476 (0.49%), weight 16
    # (0.02%), promised days 0.
    max_missing: float = 0.01
    # Physical limits of each input, (lowest, highest):
    #   distance: 0 km (seller and customer in the same zip area) to 4,500 km
    #             (the farthest points of Brazil, Monte Caburai to Chui, are 4,398 km apart)
    #   weight:   1 gram to 300 kg (the heaviest real order weighs 184.4 kg)
    #   promised: 1 to 200 days (the real ones run from 3 to 156 days)
    ranges: tuple[tuple[str, float, float], ...] = (
        ("distance_km", 0.0, 4_500.0),
        ("weight_kg", 0.001, 300.0),
        ("promised_days", 1.0, 200.0),
    )
    # The share of rows allowed outside those limits, per input. The real shop has known
    # oddities: 4 orders farther than 4,500 km (8,678, 5,339, 5,339 and 4,792 km: zip areas
    # whose average map position lies outside Brazil, 11 of 19,015 areas) and 6 orders that
    # weigh 0 kg. That is 0.004% and 0.006%; 0.01% (about 10 orders) lets them pass and
    # fails when they grow to more than about twice as many.
    max_outside: float = 0.0001


LIMITS = Limits()


@dataclass(frozen=True)
class Floors:
    """The lowest exam scores the finished model may have (the behavior tests use them).

    The model scores ROC-AUC 0.7343 on the exam and puts 76 late orders on Leo's list of 930.
    A bootstrap of the exam (1,000 new exams drawn from it with replacement, seed 0) gives
    0.7178 to 0.7509 for the AUC and 60 to 92 for the list (95% ranges; the lowest of the
    1,000 draws: 0.6971 and 50). A floor inside that range would fail on a new month of
    perfectly normal data; a floor far below would let a broken model pass.
    """

    # 0.70: below the bootstrap range, far above a coin (0.5). Losing promised_days drops the
    # AUC to 0.41; losing weight to 0.731 (passes: the floor is not a sharp tool).
    min_auc: float = 0.70
    # 50 of 930: a random list catches 33.6 on average; the lowest bootstrap draw caught 50.
    min_caught_in_top: int = 50


FLOORS = Floors()


def _kind_problem(column: str, kind: str, values: pd.Series) -> str:
    """One problem if `values` do not hold the kind of values SCHEMA asks for, else ""."""
    is_kind = {
        "text": types.is_string_dtype,
        "time": types.is_datetime64_any_dtype,
        "whole": types.is_integer_dtype,
        "number": types.is_float_dtype,
    }[kind]
    return "" if is_kind(values) else f"{column} should hold {kind} values, has {values.dtype}"


def check_examples(orders: pd.DataFrame, limits: Limits = LIMITS) -> list[str]:
    """Every data rule on a table of examples. Out: the problems, an empty list if none.

    In:  the examples as load_orders() + add_features() give them (or made-up ones in the
         same form), and the limits (LIMITS by default).
    Out: one line of plain text per broken rule, for example
         "late should be 0 or 1, found [0, 1, 2]". Nothing is printed or raised: the caller
         decides (a test asserts the list is empty; main() prints it).
    """
    missing_columns = [column for column in SCHEMA if column not in orders.columns]
    if missing_columns:  # without the columns the other rules cannot even be read
        return [f"missing columns: {missing_columns}"]
    problems = [_kind_problem(c, kind, orders[c]) for c, kind in SCHEMA.items()]
    problems = [p for p in problems if p]
    if problems:  # the rules below compute with the values: wrong kinds would crash them
        return problems
    n = len(orders)
    if n < limits.min_orders:
        problems.append(f"only {n:,} orders, expected at least {limits.min_orders:,}")
    if n == 0:
        return problems
    repeated = int(orders["order_id"].duplicated().sum())
    if repeated:
        problems.append(f"{repeated} order_id values appear more than once")
    labels = set(orders[LABEL].dropna().unique().tolist())
    if not labels <= {0, 1} or orders[LABEL].isna().any():
        problems.append(f"{LABEL} should be 0 or 1, found {sorted(labels)}")
    else:
        share = float(orders[LABEL].mean())
        low, high = limits.late_share
        if not low <= share <= high:
            problems.append(f"late share {share:.2%} is outside {low:.0%} to {high:.0%}")
    for column in FEATURES:
        missing = float(orders[column].isna().mean())
        if missing > limits.max_missing:
            problems.append(f"{column}: {missing:.2%} missing, more than {limits.max_missing:.0%}")
    for column, low, high in limits.ranges:
        known = orders[column].dropna()
        outside = int(((known < low) | (known > high)).sum())
        if outside / n > limits.max_outside:
            problems.append(
                f"{column}: {outside} orders outside {low:g} to {high:g}"
                f" ({outside / n:.3%}, more than {limits.max_outside:.2%})"
            )
    # Time runs forward: the promised day is never before the day of purchase, and (where it
    # is there) the delivery never before the purchase. The real shop: 0 and 0.
    bought = orders["order_purchase_timestamp"]
    promised_early = int((orders["order_estimated_delivery_date"] < bought.dt.normalize()).sum())
    if promised_early:
        problems.append(f"{promised_early} orders were promised for a day before the purchase")
    if "order_delivered_customer_date" in orders.columns:
        early = int((orders["order_delivered_customer_date"] < bought).sum())
        if early:
            problems.append(f"{early} orders were delivered before they were bought")
    return problems


def check_split(
    orders: pd.DataFrame,
    train: pd.DataFrame,
    test: pd.DataFrame,
    time_column: str = "order_purchase_timestamp",
) -> list[str]:
    """The rules of the split by time. Out: the problems, an empty list if none.

    In:  all the examples, and the two parts that split_by_time() made from them.
    Out: problems if the parts share an order, lose or add one, if a part is empty, or if
         any training order is not older than every exam order (the exam must be the future).
    """
    problems = []
    if train.empty or test.empty:
        return ["one part of the split is empty"]
    shared = len(set(train["order_id"]) & set(test["order_id"]))
    if shared:
        problems.append(f"{shared} orders are in both the training set and the exam")
    if len(train) + len(test) != len(orders):
        problems.append(f"{len(train):,} + {len(test):,} orders is not all {len(orders):,}")
    newest_train, oldest_test = train[time_column].max(), test[time_column].min()
    if not newest_train < oldest_test:
        problems.append(f"a training order ({newest_train}) is not older than the exam's first")
    return problems


def effect_of_change(
    model: Pipeline,
    orders: pd.DataFrame,
    column: str,
    change: float,
    features: tuple[str, ...] = tuple(FEATURES),
) -> np.ndarray:
    """How much the probability of "late" moves for each order when one input changes.

    In:  a trained pipeline, orders with the input columns, the column to change, the amount
         to add to it (5 = five more promised days), and the model's input columns.
    Out: one number per order: probability after the change minus probability before. For
         the model of the course, 5 more promised days give a median of -0.019.
    The orders themselves are not changed (the function works on a copy).
    """
    changed = orders.copy()
    changed[column] = changed[column] + change
    columns = list(features)
    before = model.predict_proba(orders[columns])[:, 1]
    after = model.predict_proba(changed[columns])[:, 1]
    return np.asarray(after - before, dtype=float)


# How far a served input may be from its training value and still count as the same, for
# check_same_features(): one part in a billion of the value, or one billionth of a unit near 0.
# Two reads of the zip map differ by about 1e-12 km, because PostgreSQL adds the map points in
# a different order each time ('Which model is the real one? A registry'); a real difference,
# such as another radius of the Earth (+0.11%), is a hundred million times larger.
SAME_RTOL = 1e-9
SAME_ATOL = 1e-9


def feature_differences(
    training: pd.DataFrame,
    served: pd.DataFrame,
    features: tuple[str, ...] = tuple(FEATURES),
    rtol: float = SAME_RTOL,
    atol: float = SAME_ATOL,
) -> pd.DataFrame:
    """Compare, input by input, what training and serving computed for the same orders.

    In:  training  the inputs as training computed them (load_features(): index order_id)
         served    the inputs as the service computed them for the same orders (index order_id)
         features  the inputs to compare; rtol, atol: the tolerance (see SAME_RTOL)
    Out: one row per input (index: the input's name) with the columns
             compared         orders in both tables
             differ           orders whose two values are not the same: farther apart than
                              atol + rtol x |training value|, or known on one side only
             unknown_one_side of those, orders whose value is missing (NaN) on one side only
             largest          the largest difference between two known values (0 if none)
             example          one order that differs, as "order_id: training 812.4, served
                              813.3" ("" if none), so a person can look at it
    Both values missing (NaN on both sides) counts as the same: both sides did not know.
    Orders that are in only one of the tables are not compared here; check_same_features()
    reports them.
    """
    shared = training.index.intersection(served.index)
    rows = {}
    for name in features:
        a = training.loc[shared, name].to_numpy(dtype=float)
        b = served.loc[shared, name].to_numpy(dtype=float)
        a_missing, b_missing = np.isnan(a), np.isnan(b)
        one_side = a_missing != b_missing  # known on one side, unknown on the other
        both = ~a_missing & ~b_missing
        gap = np.zeros(len(a))
        gap[both] = np.abs(a[both] - b[both])
        # np.isclose's rule, written out: |a - b| <= atol + rtol * |a|
        far = both & (gap > atol + rtol * np.abs(np.where(both, a, 0.0)))
        differ = far | one_side
        example = ""
        if differ.any():
            first = int(np.flatnonzero(differ)[0])
            example = f"{shared[first]}: training {a[first]:.6g}, served {b[first]:.6g}"
        rows[name] = {
            "compared": len(shared),
            "differ": int(differ.sum()),
            "unknown_one_side": int(one_side.sum()),
            "largest": float(gap.max()) if len(gap) else 0.0,
            "example": example,
        }
    return pd.DataFrame.from_dict(rows, orient="index")


def check_same_features(
    training: pd.DataFrame,
    served: pd.DataFrame,
    features: tuple[str, ...] = tuple(FEATURES),
    rtol: float = SAME_RTOL,
    atol: float = SAME_ATOL,
) -> list[str]:
    """The consistency check: training and serving must compute the same inputs.

    In:  the two tables of inputs for the same orders (index order_id), as in
         feature_differences().
    Out: the problems, an empty list if none; for example
         "distance_km: 18,603 of 18,603 orders differ, largest difference 4.95
          (o-17: training 812.4, served 813.3)". Nothing is printed or raised.
    A row-by-row comparison of the same orders catches what a check of ranges or averages
    cannot: a distance 0.11% too long stays inside every limit and moves no average much.
    """
    problems = []
    only_training = training.index.difference(served.index)
    only_served = served.index.difference(training.index)
    if len(only_training):
        problems.append(f"{len(only_training):,} orders have training inputs but no served ones")
    if len(only_served):
        problems.append(f"{len(only_served):,} orders have served inputs but no training ones")
    table = feature_differences(training, served, features, rtol, atol)
    for name, row in table.iterrows():
        if row["differ"]:
            unknown = row["unknown_one_side"]
            problems.append(
                f"{name}: {row['differ']:,} of {row['compared']:,} orders differ"
                + (f" ({unknown:,} known on one side only)" if unknown else "")
                + f", largest difference {row['largest']:.3g} ({row['example']})"
            )
    return problems


def measure(orders: pd.DataFrame, limits: Limits = LIMITS) -> dict[str, Any]:
    """The numbers behind the limits, measured on a table of examples (for main()'s report).

    Out: a dict such as {"orders": 96470, "late share": 0.0677, "distance_km missing": 476,
         "distance_km outside": 4, ...}.
    """
    numbers: dict[str, Any] = {
        "orders": len(orders),
        "repeated order_id": int(orders["order_id"].duplicated().sum()),
        "labels": sorted(orders[LABEL].unique().tolist()),
        "late share": round(float(orders[LABEL].mean()), 4),
    }
    # The late share month by month, for the months with at least 100 orders (the first
    # months of the shop have 1 or 2 orders, whose share says nothing).
    month = orders["order_purchase_timestamp"].dt.strftime("%Y-%m")
    by_month = orders.groupby(month)[LABEL].agg(["size", "mean"])
    by_month = by_month[by_month["size"] >= 100]["mean"]
    numbers["late share, lowest month"] = f"{by_month.idxmin()} {by_month.min():.4f}"
    numbers["late share, highest month"] = f"{by_month.idxmax()} {by_month.max():.4f}"
    for column, low, high in limits.ranges:
        values = orders[column]
        numbers[f"{column} missing"] = int(values.isna().sum())
        numbers[f"{column} smallest"] = round(float(values.min()), 3)
        numbers[f"{column} largest"] = round(float(values.max()), 3)
        numbers[f"{column} outside {low:g} to {high:g}"] = int(
            ((values < low) | (values > high)).sum()
        )
    # Two oddities of dates the model does not use (no rule checks them): measured, not
    # tested, so that a reader knows they exist.
    if "order_delivered_carrier_date" in orders.columns:
        carrier = orders["order_delivered_carrier_date"]
        bought = orders["order_purchase_timestamp"]
        numbers["handed to carrier before purchase"] = int((carrier < bought).sum())
        delivered = orders["order_delivered_customer_date"]
        numbers["delivered before handed to carrier"] = int((delivered < carrier).sum())
    return numbers


def main() -> int:
    """Load the real examples, print the measured numbers and the problems; return 0 or 1."""
    # Imported here, not at the top: only this command needs the database code.
    from orbit.models.delivery.data import load_orders
    from orbit.models.delivery.features import add_features, load_features
    from orbit.models.delivery.split import split_by_time

    orders = add_features(load_orders(), load_features())
    for name, value in measure(orders).items():
        print(f"{name:<34} {value}")
    train, test = split_by_time(orders)
    problems = check_examples(orders) + check_split(orders, train, test)
    print("\n".join(problems) if problems else "no problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
