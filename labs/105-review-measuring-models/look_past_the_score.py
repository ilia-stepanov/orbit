"""Look past the score: does the late-delivery model still work on slightly different data,
where does it fail, which mistakes does it make, and does it know when it does not know?

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/105-review-measuring-models/look_past_the_score.py

It takes about 20 seconds. It only reads the shop's database (nothing is written). No
graphics card. Every random step has a fixed seed (written next to it), so two runs print the
same numbers.

It uses the finished code of the phase and adds nothing to the product: the late-delivery
data, its three inputs, the split by time and the model of the phase
(src/orbit/models/delivery/), ROC-AUC by ranks and its bootstrap interval ('ROC-AUC by
hand', src/scratch/metrics/roc.py), the top of the list ('Precision and recall',
src/scratch/metrics/classification.py) and the expected calibration error ('Is 70% really
70%? Calibration', src/scratch/metrics/calibration.py).

What the script does:
    1. Loads the 96,470 delivered orders with their three inputs, the customer's state, the
       seller of the first item, and how many days early or late each parcel arrived. Trains
       the model of the phase on the 77,867 training orders and scores the 18,603 exam orders
       (June to August 2018).
    2. Distribution shift: how the exam orders differ from the training orders, input by
       input (the middle value, the share of exam orders outside the range seen in training),
       and one number for "how different": a model asked to tell a training order from an
       exam order (adversarial validation). Then concept drift: the late share by band of
       distance and of promised days, in training and in the exam.
    3. Slice analysis: the exam cut into slices (by distance, by promised days, by the
       customer's state, by how many training orders the seller had, by month). For each
       slice: its size, its late share, the model's mean probability, its ROC-AUC with a 95%
       bootstrap interval, and how much of Leo's list of 930 calls falls into it.
    4. Error analysis: the worst mistakes read one by one. The on-time orders the model put at
       the very top, the late orders it put at the very bottom, and what the false alarms and
       the misses of Leo's list have in common.
    5. Robustness: small changes to the exam's inputs (noise on the distance, a missing
       weight, promises three days shorter) and what they do to the ranking and to the
       probabilities.
    6. Uncertainty: train the model again on 50 bootstrap copies of the training orders; the
       spread of each exam order's probability over the 50 models says how sure the model is
       of it. Which orders get the widest spread, and what abstaining on them would change.

Words used below:
    exam            the test set: the 18,603 orders bought from 1 June 2018, kept for one
                    honest score
    distribution shift  the new data do not look like the training data (other inputs, another
                    share of late orders)
    concept drift   the same input means another risk: the link between the inputs and the
                    answer has changed
    adversarial validation  train a model to tell training rows from exam rows; an AUC near
                    0.5 means it cannot (the two look alike), near 1 that they differ a lot
    slice           a part of the exam chosen by a rule, such as "customers in Rio de Janeiro"
    ROC-AUC         the chance that a random late order gets a higher probability than a
                    random on-time order, ties counting one half ('ROC-AUC by hand')
    bootstrap       draw n orders from the n we have, with replacement, many times, and see how
                    much a score moves ('Is the difference real?')
    Leo's list      the 930 exam orders with the highest probability: one order in twenty, the
                    number of calls his team can make over the three months of the exam
    false alarm     an on-time order on the list; miss: a late order not on the list
    days late       the day the parcel arrived minus the promised day; below 0 means early
    abstain         let the model say "I do not decide this one" and pass it to a person
"""

import time

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.train import build_pipeline, late_probability
from scratch.metrics.calibration import expected_calibration_error
from scratch.metrics.classification import top_k
from scratch.metrics.roc import auc_interval, roc_auc_by_ranks

CALLS = 930  # Leo's list: one exam order in twenty (5% of 18,603)
DRAWS = 1_000  # bootstrap draws for each slice's AUC interval, as in 'ROC-AUC by hand'
SEED = 0  # the seed of every random step
REFITS = 50  # how many bootstrap copies of the model for the uncertainty part

# For each delivered order: the customer's state and the seller of its first item, with the
# seller's state. An order with items from several sellers counts under the seller of its
# first item, as in 'An honest exam: validation'.
EXTRA_SQL = """
SELECT o.order_id,
       c.customer_state,
       first_item.seller_id
FROM orders o
JOIN customers c USING (customer_id)
JOIN order_items first_item
  ON first_item.order_id = o.order_id AND first_item.order_item_id = 1
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
"""


def load_data() -> pd.DataFrame:
    """The 96,470 delivered orders with the label, the three inputs and the slice columns.

    Out: one row per order, oldest purchase first, with the columns of load_orders(), the
         FEATURES, customer_state, seller_id and days_late (arrival day minus promised day).
    """
    orders = add_features(load_orders(), load_features())
    with connect() as conn:  # read only: one SELECT
        cursor = conn.execute(EXTRA_SQL)
        extra = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    data = orders.merge(extra, on="order_id", how="left", validate="one_to_one")
    # PostgreSQL averages the map points in parallel, so the last digits of a distance can
    # change from load to load ('Leakage: when the answer hides in the data'): round to a
    # millimetre so that two runs give the same numbers.
    data["distance_km"] = data["distance_km"].round(6)
    arrived = data["order_delivered_customer_date"].dt.normalize()  # the day, without the hour
    promised = data["order_estimated_delivery_date"].dt.normalize()
    data["days_late"] = (arrived - promised).dt.days  # > 0: late by that many days
    return data.reset_index(drop=True)


def shift_report(train: pd.DataFrame, exam: pd.DataFrame) -> None:
    """Part 2: how the exam differs from training, input by input, and as one number."""
    print("\n2. Distribution shift: the exam against the training orders")
    print("   input            train median  exam median  exam below train min  above train max")
    for col in FEATURES:
        lo, hi = train[col].min(), train[col].max()
        below = (exam[col] < lo).mean()  # missing values count as neither below nor above
        above = (exam[col] > hi).mean()
        print(
            f"   {col:15}  {train[col].median():12.2f}  {exam[col].median():11.2f}"
            f"  {below:20.2%}  {above:15.2%}   (train range {lo:g} to {hi:g})"
        )
    print(
        f"   late share: train {train[LABEL].mean():.2%}, exam {exam[LABEL].mean():.2%};"
        f" distance missing: train {train['distance_km'].isna().mean():.2%},"
        f" exam {exam['distance_km'].isna().mean():.2%}"
    )
    # Adversarial validation: the label is "is this an exam order?" (1) or a training order
    # (0). The same pipeline as the model of the phase learns it on a random half of all the
    # orders and is scored on the other half. If the inputs of the two periods looked alike,
    # it could not do better than a coin (AUC 0.5).
    both = pd.concat([train[FEATURES], exam[FEATURES]], ignore_index=True)
    is_exam = np.r_[np.zeros(len(train)), np.ones(len(exam))]
    rng = np.random.default_rng(SEED)  # seed 0: which half learns
    learn = rng.random(len(both)) < 0.5  # True for about half of the rows
    judge = build_pipeline().fit(both[learn], is_exam[learn])
    auc = roc_auc_by_ranks(is_exam[~learn], judge.predict_proba(both[~learn])[:, 1])
    print(f"   adversarial validation (tell training from exam, 3 inputs): AUC {auc:.4f}")
    # Concept drift: does the same input mean the same risk in both periods? The late share
    # by band of distance and of promised days, in training and in the exam.
    for col, edges, unit in [
        ("distance_km", [-1, 100, 500, 1000, 2000, np.inf], "km"),
        ("promised_days", [0, 7, 14, 21, 28, np.inf], "days"),
    ]:
        print(f"   late share by {col} band ({unit}):   train      exam")
        train_bands = pd.cut(train[col], edges)  # the band of each order, such as (100, 500]
        exam_bands = pd.cut(exam[col], edges)
        before = train[LABEL].groupby(train_bands, observed=False).mean()  # NaN if empty
        after = exam[LABEL].groupby(exam_bands, observed=False).mean()
        for band in before.index:
            # A band with no order in one period has no share: print "no orders" there.
            shares = [
                f"{x:9.2%}" if pd.notna(x) else "no orders" for x in (before[band], after[band])
            ]
            print(f"     {band!s:22} {shares[0]} {shares[1]}")


def slice_table(
    exam: pd.DataFrame, on_list: np.ndarray, name: str, groups: pd.Series, order: list[str]
) -> None:
    """Part 3: one line per slice of the exam.

    In:  the exam orders with the columns `late` and `p` (the model's probability), a yes/no
         array `on_list` (the order is among Leo's 930 calls), a title, one slice label per
         exam order, and the slice labels in the order to print them.
    Out: printed lines. For each slice: orders, late orders, late share, mean probability,
         the ratio of the two (1.0 = right on average; 2.0 = twice too high), the ECE on 10
         equal-count bins (only for slices of 1,000 orders or more), the ROC-AUC with its 95%
         bootstrap interval (skipped when the slice has fewer than 10 late orders: the
         interval would say nothing), and Leo's list: how many calls land in the slice, how
         many of them are late, and the slice's recall (late orders called / late orders).
    """
    print(f"\n   by {name}")
    print(
        "   slice              orders   late  share  mean p  ratio    ECE    AUC  (95% interval)"
        "    calls caught recall"
    )
    for label in order:
        rows = (groups == label).to_numpy()  # True for the orders of this slice
        part = exam[rows]
        y, p = part[LABEL].to_numpy(), part["p"].to_numpy()
        calls = on_list[rows]
        late = int(y.sum())
        ratio = p.mean() / y.mean() if late else float("nan")
        ece = expected_calibration_error(y, p, 10, "quantile") if len(y) >= 1_000 else None
        if late >= 10 and late < len(y):
            auc = roc_auc_by_ranks(y, p)
            lo, hi = auc_interval(y, p, DRAWS, seed=SEED)
            auc_text = f"{auc:.4f} ({lo:.3f} to {hi:.3f})"
        else:
            auc_text = "  too few late orders  "
        caught = int((calls & (y == 1)).sum())
        recall = caught / late if late else float("nan")
        ece_text = f"{ece:.4f}" if ece is not None else "     -"
        print(
            f"   {label!s:17} {len(y):7,} {late:6,} {y.mean():6.2%} {p.mean():7.4f} {ratio:6.2f}"
            f" {ece_text:>6} {auc_text:>25} {int(calls.sum()):7,} {caught:6,} {recall:6.3f}"
        )


def slices(exam: pd.DataFrame, train: pd.DataFrame, on_list: np.ndarray) -> None:
    """Part 3: the slice tables, with the rules that make each slice."""
    print("\n3. Slice analysis: the exam, slice by slice (whole exam first)")
    everything = pd.Series("all", index=exam.index)
    slice_table(exam, on_list, "nothing (the whole exam)", everything, ["all"])
    # Distance bands in km (pd.cut puts each value into the band whose right edge is the first
    # at or above it); an order whose distance is unknown (no map position) is its own slice,
    # because the model fills it with the training median, 444 km.
    km = exam["distance_km"]
    names = ["0-100 km", "100-500 km", "500-1000 km", "1000-2000 km", "over 2000 km"]
    band = pd.cut(km, [-1, 100, 500, 1000, 2000, np.inf], labels=names).astype("object")
    band = band.where(km.notna(), "distance unknown")
    slice_table(exam, on_list, "distance", band, [*names, "distance unknown"])
    # Promised days: training never promised fewer than 8 days; the exam did.
    names = ["3-7 days", "8-14 days", "15-21 days", "22-28 days", "over 28 days"]
    days = pd.cut(exam["promised_days"], [0, 7, 14, 21, 28, np.inf], labels=names)
    slice_table(exam, on_list, "promised days", days.astype("object"), names)
    # The customer's state: the five largest, then the rest.
    big = ["SP", "RJ", "MG", "PR", "RS"]
    state = exam["customer_state"].where(exam["customer_state"].isin(big), "other 22 states")
    slice_table(exam, on_list, "customer's state", state, [*big, "other 22 states"])
    # The seller's history: how many training orders the seller of the first item had.
    history = exam["seller_id"].map(train["seller_id"].value_counts()).fillna(0)
    names = ["new seller", "1-9 orders", "10-99 orders", "100+ orders"]
    seller = pd.cut(history, [-1, 0, 9, 99, np.inf], labels=names)
    slice_table(exam, on_list, "seller's training orders", seller.astype("object"), names)
    month = exam["order_purchase_timestamp"].dt.strftime("%Y-%m")
    slice_table(exam, on_list, "month of purchase", month, sorted(month.unique()))


def error_analysis(exam: pd.DataFrame, on_list: np.ndarray) -> None:
    """Part 4: read the worst mistakes, and what each kind of mistake has in common."""
    print("\n4. Error analysis: the worst mistakes, one by one")
    columns = ["p", "distance_km", "weight_kg", "promised_days", "customer_state", "days_late"]
    ranked = exam.sort_values("p", ascending=False, kind="stable")  # riskiest first
    print("   the 8 on-time orders ranked highest (false alarms at the very top):")
    print(ranked[ranked[LABEL] == 0][columns].head(8).to_string(index=False, float_format="%.3f"))
    print("   the 8 late orders ranked lowest (the worst misses):")
    print(ranked[ranked[LABEL] == 1][columns].tail(8).to_string(index=False, float_format="%.3f"))
    # The four boxes of Leo's list, described by their medians.
    late = exam[LABEL].to_numpy() == 1
    boxes = {
        "caught (late, called)": on_list & late,
        "false alarm (on time, called)": on_list & ~late,
        "missed (late, not called)": ~on_list & late,
        "ignored (on time, not called)": ~on_list & ~late,
    }
    print("   Leo's list, box by box (medians; 'far' = over 1000 km, 'short' = under 15 days):")
    print(
        "   box                             orders   p      km    kg  promised  days late"
        "  far  short  SP"
    )
    for name, rows in boxes.items():
        part = exam[rows]
        print(
            f"   {name:30} {len(part):7,} {part['p'].median():.3f} {part['distance_km'].median():6.0f}"
            f" {part['weight_kg'].median():5.2f} {part['promised_days'].median():8.0f}"
            f" {part['days_late'].median():10.0f} {(part['distance_km'] > 1000).mean():5.0%}"
            f" {(part['promised_days'] < 15).mean():5.0%} {(part['customer_state'] == 'SP').mean():4.0%}"
        )
    missed = exam[~on_list & late]
    print(
        f"   the {len(missed)} misses: {(missed['days_late'] <= 3).mean():.0%} were 1 to 3 days late,"
        f" {(missed['days_late'] > 10).mean():.0%} more than 10 days;"
        f" {(missed['promised_days'] < 15).mean():.0%} had a promise under 15 days"
    )


def robustness(model, exam: pd.DataFrame) -> None:
    """Part 5: small changes to the exam's inputs, and what they do."""
    print("\n5. Robustness: small changes to the exam's inputs")
    y = exam[LABEL].to_numpy()
    rng = np.random.default_rng(SEED)  # seed 0: the noise and the rows that lose their weight

    def report(name: str, changed: pd.DataFrame, base: np.ndarray) -> None:
        """One line: AUC, mean probability, how many of Leo's 930 calls stay the same."""
        p = late_probability(model, changed)
        same = (top_k(p, CALLS) & top_k(base, CALLS)).sum()
        print(
            f"   {name:44} AUC {roc_auc_by_ranks(y, p):.4f}  mean p {p.mean():.4f}"
            f"  same calls {same:4,} of {CALLS}"
        )

    base = late_probability(model, exam)
    report("as it is", exam, base)
    noisy = exam.copy()
    noisy["distance_km"] = noisy["distance_km"] * (1 + rng.normal(0, 0.10, len(noisy)))
    report("distance off by about 10% (noise, spread 0.10)", noisy, base)
    holes = exam.copy()
    holes.loc[rng.random(len(holes)) < 0.10, "weight_kg"] = np.nan  # filled with the median
    report("weight missing for a random 10%", holes, base)
    shorter = exam.copy()
    shorter["promised_days"] = shorter["promised_days"] - 3
    report("every promise 3 days shorter", shorter, base)


def uncertainty(train: pd.DataFrame, exam: pd.DataFrame, p: np.ndarray) -> None:
    """Part 6: how sure is each probability? 50 models trained on bootstrap copies."""
    print(f"\n6. Uncertainty: {REFITS} models trained on bootstrap copies of the training orders")
    rng = np.random.default_rng(SEED)  # seed 0: which training orders each copy draws
    y = exam[LABEL].to_numpy()
    probs = np.empty((REFITS, len(exam)))
    for i in range(REFITS):
        rows = rng.integers(0, len(train), len(train))  # n orders drawn with replacement
        copy = train.iloc[rows]
        probs[i] = late_probability(build_pipeline().fit(copy[FEATURES], copy[LABEL]), exam)
    spread = probs.std(axis=0)  # one number per exam order: how much the 50 models disagree
    print(
        f"   spread of an order's probability over the {REFITS} models:"
        f" median {np.median(spread):.4f}, 90th percentile {np.quantile(spread, 0.9):.4f},"
        f" largest {spread.max():.4f}"
    )
    lo, hi = np.quantile(probs, [0.025, 0.975], axis=0)  # a 95% range per order
    print(f"   the 95% range of an order's probability: median width {np.median(hi - lo):.4f}")
    outside = (exam["promised_days"] < train["promised_days"].min()) | (
        exam["distance_km"] > train["distance_km"].max()
    )
    widest = spread >= np.quantile(spread, 0.99)  # the 1% the models agree on least
    print(
        f"   exam orders outside the training range (promise < 8 days or distance > max):"
        f" {outside.sum():,}; median spread {np.median(spread[outside]):.4f} against"
        f" {np.median(spread[~outside]):.4f} for the others"
    )
    part = exam[widest]
    print(
        f"   the 1% with the widest spread ({widest.sum()} orders): median promise"
        f" {part['promised_days'].median():.0f} days, median distance"
        f" {part['distance_km'].median():.0f} km, mean p {p[widest].mean():.3f},"
        f" late share {y[widest].mean():.2%}"
    )
    print(
        f"   orders promised 3 to 7 days (never seen in training): {(exam['promised_days'] < 8).sum():,},"
        f" mean p {p[exam['promised_days'] < 8].mean():.3f},"
        f" late share {y[exam['promised_days'] < 8].mean():.2%}"
    )
    # Abstaining, two rules: leave to a person (1) the 5% of orders with the widest spread,
    # (2) the orders whose inputs lie outside the training range. Score the model on the rest.
    keep = spread < np.quantile(spread, 0.95)
    print(
        f"   abstain on the 5% with the widest spread ({(~keep).sum():,} orders): AUC on the rest"
        f" {roc_auc_by_ranks(y[keep], p[keep]):.4f} (all orders {roc_auc_by_ranks(y, p):.4f});"
        f" late share of the left-out 5% {y[~keep].mean():.2%}"
    )
    keep = ~outside.to_numpy()
    print(
        f"   abstain on the {outside.sum():,} orders outside the training range: AUC on the"
        f" others {roc_auc_by_ranks(y[keep], p[keep]):.4f}; late share of the left-out"
        f" {y[~keep].mean():.2%}, of the others {y[keep].mean():.2%}"
    )


def main() -> None:
    """Run the six parts in order and print the time."""
    start = time.perf_counter()
    data = load_data()
    train, exam = split_by_time(data)  # before / from 1 June 2018
    exam = exam.reset_index(drop=True)  # number the exam rows 0, 1, 2, ... for the slices
    model = build_pipeline().fit(train[FEATURES], train[LABEL])  # the model of the phase
    exam["p"] = late_probability(model, exam)
    on_list = top_k(exam["p"].to_numpy(), CALLS).astype(bool)  # Leo's 930 calls
    y = exam[LABEL].to_numpy()
    print("1. The model of the phase on the exam")
    print(
        f"   {len(train):,} training orders, {len(exam):,} exam orders, {int(y.sum())} late;"
        f" AUC {roc_auc_by_ranks(y, exam['p'].to_numpy()):.6f};"
        f" Leo's list catches {int(y[on_list].sum())} of {int(y.sum())}"
    )
    shift_report(train, exam)
    slices(exam, train, on_list)
    error_analysis(exam, on_list)
    robustness(model, exam)
    uncertainty(train, exam, exam["p"].to_numpy())
    print(f"\n   time: {time.perf_counter() - start:.1f} s")


if __name__ == "__main__":
    with threadpool_limits(4):  # 4 threads for the number libraries, as in the leakage lab
        main()
