"""How much worse the late-delivery model gets when the service computes an input differently.

The lab of 'One feature, two codes: training-serving skew'. Run it from the project folder
(~/orbit), with the database container running (it only reads; nothing is written):

    uv run python labs/123-one-feature-two-codes/measure_damage.py

It takes about a minute. Every number of the page's tables comes from its output, which is
copied into results.md next to this file.

What the script does:
    1. Loads the delivered orders and their TRAINING inputs (load_orders, load_features) and
       trains the model of the course on the orders before June 2018 (train(), the same
       model as `python -m orbit.models.delivery.train`: exam AUC 0.734282, 76 on Leo's list).
    2. Reads the raw facts of the 18,603 exam orders (June to August 2018) as a checkout page
       knows them, and checks each against the service's schema: none may be refused.
    3. Part 1, the variants. For the service's own path and for each variant of the second
       code (second_code.py), it computes the SERVED inputs of every exam order, asks the
       model, and scores the answers against what really happened: ROC-AUC, the late orders
       on Leo's list of 930, how many orders of that list changed, the calibration error and
       the average probability. Next to it: how many orders got another distance, and which
       checks would have noticed (the service's own notes, the data limits, the average,
       and the row-by-row consistency check).
    4. Part 2, the dose. The served distance multiplied by a factor, or given random noise,
       in steps: how the damage grows with the size of the difference.
    5. Part 3, why. The model's learned numbers (medians, averages, spreads, weights) and
       one order's probability under every variant.

Words used below:
    exam             the 18,603 orders bought from 1 June 2018, never seen in training; 672
                     of them (3.61%) arrived late
    served inputs    the inputs as a service computes them from the raw facts
    ROC-AUC          the chance that a random late order gets a higher probability than a
                     random on-time order (0.5 = a coin, 1 = perfect ranking)
    Leo's list       the 930 riskiest exam orders (5%), which Leo's team would call
    ECE              expected calibration error: how far the probabilities are from the real
                     share of late orders, on 10 bins of equal size (0 = every bin is right)
    consistency check   check_same_features() of checks.py: the same orders, training inputs
                     against served inputs, row by row
"""

import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from orbit.data.shop_db import connect
from orbit.models.delivery.checks import LIMITS, check_same_features, feature_differences
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.evaluate import evaluate
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.settings import DEFAULTS
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import build_pipeline, late_probability, train
from orbit.serving.delivery_consistency import load_requests, served_inputs, valid_orders
from orbit.serving.delivery_service import WARM_UP_ORDER, order_features, zip_map

sys.path.insert(0, str(Path(__file__).parent))  # so that the lab's own second_code imports
from second_code import VARIANTS, hand_written_features, median_zip_map

SEED = 123  # the seed of the random noise in part 2


def score(model, served: pd.DataFrame, labels: pd.Series, clean_list: set[int] | None):
    """The exam numbers of one set of served inputs.

    In:  the trained model, the served inputs (one row per exam order, in exam order), the
         labels in the same order, and the positions of the clean Leo's list (None for the
         clean run itself).
    Out: a dict with auc, caught (late orders on Leo's list), changed (orders of the list
         that are not on the clean list), ece and mean (the average probability), and the
         probabilities themselves under "p".
    """
    p = late_probability(model, served)
    result = evaluate(labels.to_numpy(), p, DEFAULTS)
    on_list = set(np.argsort(-p, kind="stable")[: result.flagged].tolist())
    return {
        "auc": result.auc,
        "caught": result.caught_in_top,
        "changed": 0 if clean_list is None else len(on_list - clean_list),
        "ece": result.calibration_error,
        "mean": result.mean_probability,
        "list": on_list,
        "p": p,
    }


def noticed_by(training: pd.DataFrame, served: pd.DataFrame) -> dict[str, str]:
    """Which checks would notice the served inputs, and what they would see.

    In:  the training inputs and the served inputs of the same orders.
    Out: one short text per check; "-" when the check sees nothing NEW (the training inputs
         of the same orders already have a few known oddities: one exam order farther than
         4,500 km, a few weightless parcels; only what the served inputs add counts):
    notes     the service's notes: how many more distances lie outside 0 to 4,500 km
    limits    the data rule of 'Tests for machine learning code' (more than 0.01% of the
              orders outside an input's physical limits), for inputs that break it only
              when served
    average   a dashboard that watches the average of each input: off by more than 5%
    rows      the consistency check: is any order's served input different from training's?
    """
    seen = {}
    ranges = {name: (low, high) for name, low, high in LIMITS.ranges}

    def outside(table: pd.DataFrame, name: str) -> int:
        """How many known values of the input lie outside its physical limits."""
        low, high = ranges[name]
        values = table[name].dropna()
        return int(((values < low) | (values > high)).sum())

    more_notes = outside(served, "distance_km") - outside(training, "distance_km")
    seen["notes"] = f"{more_notes:,}" if more_notes else "-"
    broken = [
        name
        for name in ranges
        if outside(served, name) / len(served) > LIMITS.max_outside
        and outside(training, name) / len(training) <= LIMITS.max_outside
    ]
    seen["limits"] = ", ".join(broken) or "-"
    moved = []
    for name in FEATURES:
        before, after = training[name].mean(), served[name].mean()
        if abs(after - before) > 0.05 * abs(before):
            moved.append(f"{name} {after / before - 1:+.0%}")
    seen["average"] = ", ".join(moved) or "-"
    seen["rows"] = "yes" if check_same_features(training, served) else "no"
    return seen


def main() -> None:
    # --- 1. the orders, the training inputs, the model ------------------------------------
    with connect() as conn:  # one connection for every read; nothing is written
        features = load_features(conn)
        orders = add_features(load_orders(conn), features)
        requests = load_requests(conn)
        from orbit.models.delivery.features import load_zip_positions

        zips = zip_map(load_zip_positions(conn))
        zips_median = median_zip_map(conn)
    trained = train(DEFAULTS, orders)
    model, exam = trained.model, trained.test
    print(f"trained on {len(trained.train):,} orders; exam {len(exam):,} orders, ", end="")
    print(f"{int(exam[LABEL].sum())} late ({exam[LABEL].mean():.2%})")

    # --- 2. the raw facts of the exam orders, checked by the service's schema --------------
    exam_ids = exam["order_id"].tolist()  # the exam's own order, so ties break as in train.py
    ids, valid, refused = valid_orders({i: requests[i] for i in exam_ids})
    print(f"raw exam orders checked by the service's schema: {len(valid):,} valid, ", end="")
    print(f"{len(refused)} refused")
    labels = exam.set_index("order_id").loc[ids, LABEL]
    training = features.loc[ids]  # the training inputs of the same orders

    # --- 3. part 1: the variants -------------------------------------------------------------
    clean_served = served_inputs(ids, valid, zips, order_features)
    clean = score(model, clean_served, labels, None)
    print("\npart 1: the same exam orders, the distance computed in different ways")
    header = (
        f"{'how the service computes it':<31} {'differ':>7} {'typical':>9} {'AUC':>8} "
        f"{'list':>5} {'moved':>6} {'ECE':>7} {'mean p':>7}  noticed by: notes | limits | "
        "average | rows"
    )
    print(header)

    def line(name: str, served: pd.DataFrame) -> None:
        """Score one set of served inputs and print its row."""
        r = score(model, served, labels, clean["list"])
        table = feature_differences(training, served)
        changed = table["differ"].max()  # orders where any input differs
        column = table["differ"].idxmax()
        # The median size of the difference, in the input's unit, over the orders where both
        # values are known and differ by more than the last digits ("-" if there are none).
        gap = (served[column] - training[column]).abs()
        gap = gap[gap > 1e-6]
        typical = f"{gap.median():.3g}" if len(gap) else "-"
        seen = noticed_by(training, served)
        print(
            f"{name:<31} {changed:>7,} {typical:>9} {r['auc']:>8.4f} {r['caught']:>5} "
            f"{r['changed']:>6} {r['ece']:>7.4f} {r['mean']:>7.4f}  {seen['notes']} | "
            f"{seen['limits']} | {seen['average']} | {seen['rows']}"
        )

    line("the service's path (one code)", clean_served)
    for name, how, _ in VARIANTS:
        z = zips_median if name == "median map point" else zips
        line(
            name,
            served_inputs(ids, valid, z, lambda o, m, how=how: hand_written_features(o, m, how)),
        )
    print("(differ: exam orders where an input differs from training, of 18,603; typical: the")
    print(" median size of that input's difference where both are known, km or days; list:")
    print(" late orders on Leo's list of 930; moved: orders of the list not on the clean list)")

    # --- 3b. the same variants on the validation months -----------------------------------
    # Some variants RAISE the exam scores. Is that a better model, or luck of the summer?
    # The honest test, as in 'Track every experiment': a model trained on the orders before
    # March 2018, scored on March to May, months the exam never touches.
    spring = train(
        replace(DEFAULTS, cut_date=VALIDATION_START), orders[orders.index.isin(trained.train.index)]
    )
    v_ids, v_valid, v_refused = valid_orders({i: requests[i] for i in spring.test["order_id"]})
    v_labels = spring.test.set_index("order_id").loc[v_ids, LABEL]
    flagged = round(DEFAULTS.call_share * len(v_ids))
    print(
        f"\npart 1b: validation months (trained on {len(spring.train):,} orders before March "
        f"2018, scored on {len(v_ids):,} orders of March to May, {int(v_labels.sum())} late; "
        f"list = the riskiest {flagged:,}; {len(v_refused)} refused)"
    )
    print(f"{'how the service computes it':<31} {'AUC':>8} {'list':>5} {'ECE':>7} {'mean p':>7}")
    v_clean = served_inputs(v_ids, v_valid, zips, order_features)
    rows = [("the service's path (one code)", v_clean)]
    for name, how, _ in VARIANTS:
        z = zips_median if name == "median map point" else zips
        rows.append(
            (
                name,
                served_inputs(
                    v_ids, v_valid, z, lambda o, m, how=how: hand_written_features(o, m, how)
                ),
            )
        )
    for name, served in rows:
        r = score(spring.model, served, v_labels, None)
        print(f"{name:<31} {r['auc']:>8.4f} {r['caught']:>5} {r['ece']:>7.4f} {r['mean']:>7.4f}")

    # --- 4. part 2: the dose -----------------------------------------------------------------
    print("\npart 2: the served distance multiplied by a factor, or with random noise")
    print(f"{'change':<24} {'AUC':>8} {'list':>5} {'moved':>6} {'ECE':>7} {'mean p':>7}")
    for k in (0.5, 0.621371, 0.9, 0.99, 1.0011, 1.01, 1.1, 1.5, 2.0, 10.0, 1000.0):
        served = clean_served.assign(distance_km=clean_served["distance_km"] * k)
        r = score(model, served, labels, clean["list"])
        print(
            f"{f'distance x {k:g}':<24} {r['auc']:>8.4f} {r['caught']:>5} {r['changed']:>6} "
            f"{r['ece']:>7.4f} {r['mean']:>7.4f}"
        )
    rng = np.random.default_rng(SEED)
    for sd in (1, 10, 50, 100, 300, 1000):
        noise = rng.normal(0, sd, len(clean_served))
        served = clean_served.assign(distance_km=(clean_served["distance_km"] + noise).clip(0))
        r = score(model, served, labels, clean["list"])
        print(
            f"{f'noise, spread {sd} km':<24} {r['auc']:>8.4f} {r['caught']:>5} "
            f"{r['changed']:>6} {r['ece']:>7.4f} {r['mean']:>7.4f}"
        )
    for days in (-1, 1):
        served = clean_served.assign(promised_days=clean_served["promised_days"] + days)
        r = score(model, served, labels, clean["list"])
        print(
            f"{f'promised days {days:+d}':<24} {r['auc']:>8.4f} {r['caught']:>5} "
            f"{r['changed']:>6} {r['ece']:>7.4f} {r['mean']:>7.4f}"
        )

    # --- 5. part 3: why ----------------------------------------------------------------------
    print("\npart 3: what the model learned (fill, scale, weights)")
    fill, scale, lr = (model.named_steps[s] for s in ("fill", "scale", "model"))
    for i, name in enumerate(FEATURES):
        print(
            f"  {name:<14} median {fill.statistics_[i]:9.3f}   average {scale.mean_[i]:9.3f}   "
            f"spread {scale.scale_[i]:9.3f}   weight per spread {lr.coef_[0][i]:+.4f}   "
            f"weight per unit {lr.coef_[0][i] / scale.scale_[i]:+.6f}"
        )
    print(f"  starting number (intercept) {lr.intercept_[0]:+.4f}")
    # A diagnosis only, never a way to choose a model: the same pipeline fitted on the exam
    # months themselves shows what the summer rewarded, and so why some bugs "helped" there.
    summer = build_pipeline().fit(exam[FEATURES], exam[LABEL]).named_steps["model"]
    print(
        "  the same pipeline fitted on the exam months (diagnosis only): weights per spread "
        + ", ".join(f"{n} {w:+.4f}" for n, w in zip(FEATURES, summer.coef_[0], strict=True))
    )
    print("\none order (2.5 kg, São Paulo to Recife, promised 15 days), every variant:")
    one = [WARM_UP_ORDER]
    inputs = order_features(one, zips)
    print(
        f"  {'the service path':<31} {inputs.iloc[0]['distance_km']:10.2f} km "
        f"{inputs.iloc[0]['promised_days']:4.0f} days  p = {late_probability(model, inputs)[0]:.4f}"
    )
    for name, how, _ in VARIANTS:
        z = zips_median if name == "median map point" else zips
        row = hand_written_features(one, z, how)
        print(
            f"  {name:<31} {row.iloc[0]['distance_km']:10.2f}    "
            f"{row.iloc[0]['promised_days']:4.0f} days  p = {late_probability(model, row)[0]:.4f}"
        )


if __name__ == "__main__":
    main()
