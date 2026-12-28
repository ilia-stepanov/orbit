"""The exam, opened ONCE, for every candidate of this lab in one table, with paired bootstrap
ranges against the course model.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/exam.py

It takes about eight minutes on our server (most of it the bootstrap: 1,000 draws for each
of 15 candidates). It reads the shop's database (only reads) and uses no graphics card.

The rule, written BEFORE the exam was opened (the protocol of the phase):
    - Every candidate is chosen on the rolling backtest only: its settings and inputs come
      from race.py, settings_study.py and richer_inputs.py, which never saw the exam.
    - The backtest winner is the candidate with the highest mean AUC over the four folds.
    - A candidate "beats the course model on the exam" only if the 95% paired bootstrap
      range of (its exam AUC - the course model's) does not lie entirely below 0 AND its
      Leo's list (fair count) is not below the course model's 76 by more than the range of
      that difference. This is the replacement rule 'A stronger model takes over' will use;
      this lab only reports it, the next page decides.
    - The exam is not used to choose anything here. A candidate that does well on the exam
      but badly on the backtest is reported, not picked.

What the script does:
    1. Loads the orders with the course's three inputs and the extra inputs of
       richer_inputs.py.
    2. Runs the backtest of every candidate again (the same numbers as the other scripts),
       so that this one table holds both columns.
    3. Trains every candidate on all orders before 1 June 2018 (77,867), the number of trees
       chosen by early stopping on March to May 2018 (the same procedure as in every fold),
       and scores the exam once: June to August 2018, 18,603 orders, 930 calls.
    4. The paired bootstrap of every candidate against the course model: AUC and Leo's list.
    5. Why the summer is hard for trees: how short the exam's promises are, measured against
       the promises the models learned from.

Words used below: see common.py and richer_inputs.py.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import (
    EXAM_START,
    Recipe,
    backtest,
    blocks,
    fit_predict,
    paired_ranges,
    scores,
)
from race import CANDIDATES as RACE
from richer_inputs import (
    RICH_CANDIDATES,
    add_richer_inputs,
    prepare_for,
)
from settings_study import BASE as LGBM_BASE

from orbit.models.delivery.train import load_examples

BEST_STUDY = {**LGBM_BASE, "min_child_samples": 1000}  # printed by settings_study.py, step 4

# The candidates, fixed before the exam: (name, recipe). The course model comes first.
CANDIDATES = [
    ("logistic regression (course)", RACE["logistic regression (course)"]),
    ("ours (src/scratch), 74 trees", RACE["ours (src/scratch), 74 trees"]),
    ("HistGradientBoosting, 74 trees", RACE["HistGradientBoosting, 74 trees"]),
    ("XGBoost shared recipe", RACE["XGBoost shared recipe"]),
    ("LightGBM shared recipe", RACE["LightGBM shared recipe"]),
    ("CatBoost shared recipe", RACE["CatBoost shared recipe"]),
    ("LightGBM, best setting of the study", Recipe("lightgbm", BEST_STUDY, early=True)),
    (
        "LightGBM monotone (+, 0, -)",
        Recipe("lightgbm", {**LGBM_BASE, "monotone_constraints": [1, 0, -1]}, early=True),
    ),
    ("LightGBM last 6 months only", Recipe("lightgbm", LGBM_BASE, early=True, window=6)),
    ("logistic + slack", RICH_CANDIDATES["logistic + slack"]),
    ("logistic + extra numbers", RICH_CANDIDATES["logistic + extra numbers"]),
    ("LightGBM + slack", RICH_CANDIDATES["LightGBM + slack"]),
    ("LightGBM + numbers + categories", RICH_CANDIDATES["LightGBM + numbers + categories"]),
    ("XGBoost + numbers + categories", RICH_CANDIDATES["XGBoost + numbers + categories"]),
    ("CatBoost + numbers + categories", RICH_CANDIDATES["CatBoost + numbers + categories"]),
]


def main() -> None:
    print("1. The orders, with the extra inputs of richer_inputs.py")
    orders = add_richer_inputs(load_examples())  # two queries; only reads
    train, exam = blocks(orders, str(EXAM_START.date()), None)
    print(
        f"   training {len(train):,} orders before {EXAM_START.date()}, exam {len(exam):,} "
        f"orders ({exam['late'].mean():.2%} late), Leo's list {round(0.05 * len(exam))} calls"
    )

    print("\n2-3. Backtest (means of four folds) and the exam, once")
    header = (
        f"   {'candidate':<36} {'backtest':>8} {'Leo':>6} | {'exam AUC':>8} {'Leo':>6} "
        f"{'ECE':>7} {'Brier':>8} {'trees':>5}"
    )
    print(header)
    rows = []
    for name, recipe in CANDIDATES:
        prepare = prepare_for(recipe)  # the slack (learned on each training part), words
        bt = backtest(recipe, orders, prepare)
        fit_part, exam_part = prepare(train, exam)
        p, n_trees = fit_predict(recipe, fit_part, exam_part)
        s = scores(exam_part["late"].to_numpy().astype(int), p)
        rows.append((name, bt["mean"], s, p))
        print(
            f"   {name:<36} {bt['mean']['auc']:8.4f} {bt['mean']['leo']:6.1f} | "
            f"{s['auc']:8.4f} {s['leo']:6.1f} {s['ece']:7.4f} {s['brier']:8.5f} "
            f"{'' if n_trees is None else n_trees:>5}",
            flush=True,
        )

    winner = max(rows, key=lambda row: row[1]["auc"])
    print(f"\n   backtest winner (highest mean AUC over the four folds): {winner[0]}")

    print("\n4. Paired bootstrap against the course model on the exam (1,000 draws, seed 0)")
    labels = exam["late"].to_numpy().astype(int)
    base = rows[0][3]
    for name, _, s, p in rows[1:]:
        r = paired_ranges(labels, base, p)
        d_auc = s["auc"] - rows[0][2]["auc"]
        d_leo = s["leo"] - rows[0][2]["leo"]
        beats = r["auc"][1] >= 0 and r["leo"][1] >= 0
        print(
            f"   {name:<36} AUC {d_auc:+.4f} ({r['auc'][0]:+.4f} to {r['auc'][1]:+.4f})   "
            f"Leo {d_leo:+6.1f} ({r['leo'][0]:+6.1f} to {r['leo'][1]:+6.1f})   "
            f"{'passes the rule' if beats else 'fails the rule'}",
            flush=True,
        )

    print("\n5. Why the summer is hard for trees: the promises")
    low = np.percentile(train["promised_days"], 5)
    print(
        f"   5th percentile of promised_days in training: {low:.0f} days; "
        f"exam orders below it: {(exam['promised_days'] < low).mean():.1%} "
        f"(training: 5.0% by definition)"
    )
    by_month = exam.groupby(exam["order_purchase_timestamp"].dt.month)["promised_days"].median()
    print(
        "   median promised_days on the exam by month:",
        ", ".join(f"month {m}: {v:.0f}" for m, v in by_month.items()),
    )


if __name__ == "__main__":
    main()
