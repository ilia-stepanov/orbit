"""The exam, opened ONCE, for every combination of this lab, with paired bootstrap ranges
against the course model, and the honest question of the summer: does a mix that holds the
course model keep its exam score?

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/exam.py

It takes about a minute and a half on our server (most of it the bootstrap). It reads the shop's
database (only reads) and uses no graphics card.

The rule, written BEFORE the exam was opened (the protocol of the phase):
    - Every candidate comes from combine.py, which never saw the exam: the five base models
      and the nine combinations of its backtest table; nothing is changed after it ran.
      The leaky stacks of combine.py part 4 are not candidates.
    - The backtest winner is the combination with the highest mean AUC over the four folds.
    - A candidate "beats the course model on the exam" only if the 95% paired bootstrap
      range of (its exam AUC - the course model's) does not lie entirely below 0 AND its
      Leo's list (fair count) is not below the course model's 76 by more than the range of
      that difference: the rule of 'XGBoost, LightGBM and CatBoost' and of 'A stronger model
      takes over'.
    - A combination is a "hedge" if it gains on the spring (combine.py part 5: its paired
      AUC range against the course model on March to May 2018 lies entirely above 0) AND
      it does not lose the exam (its exam AUC range does not lie entirely below 0).
    - The exam is not used to choose anything. A combination that does well on the exam
      but was not the backtest winner is reported, not picked.

What the script does:
    1. Loads the orders and makes the forward predictions of the five base models on every
       block up to the exam: the exam (June to August 2018, 18,603 orders) is predicted by
       models trained on the 77,867 orders before 1 June 2018.
    2. Builds every combination exactly as combine.py does for a fold: the blend weights
       are chosen on March to May 2018 (the block before the exam), the meta-model learns
       from the three blocks before the exam (September 2017 to May 2018).
    3. Scores the exam once: AUC, Leo's list (fair count, 930 calls), ECE for chances.
    4. The paired bootstrap of every candidate against the course model, the rule and the
       hedge.
    5. A closer look: the AUC by month of the exam, and how alike the course model and the
       others rank the exam orders (Spearman correlation), against the backtest's.

Words used below: see stack.py and combine.py.
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import stack` works
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))  # and `import common`

from combine import combine_fold
from common import paired_ranges, scores
from stack import (
    BACKTEST_BLOCKS,
    BASE_NAMES,
    EXAM_BLOCK,
    FOLDS,
    TIME_COLUMN,
    forward_predictions,
    in_block,
    load_orders,
    rank01,
)

from scratch.metrics.roc import roc_auc_by_ranks

ALL_BLOCKS = [*BACKTEST_BLOCKS, EXAM_BLOCK]
LR = "logistic (course)"
# The spring result of combine.py part 5 (paired AUC range against the course model on March
# to May 2018), copied here before the exam was opened: True = the range lies above 0.
SPRING_GAIN = {
    "logistic + slack": True,
    "LightGBM": True,
    "forest (ours)": True,
    "XGBoost rich": True,
    "mean of chances, all five": True,
    "mean of ranks, all five": True,
    "mean of ranks, LR + LightGBM": True,
    "mean of ranks, LR + XGBoost rich": True,
    "blend (weights on the holdout)": True,
    "stack, free weights": True,
    "stack, weights >= 0": True,
    "stack >= 0 + promised_days": True,
}


def main() -> None:
    print("1. The orders and the forward predictions on every block up to the exam")
    orders = load_orders()
    preds = forward_predictions(orders, ALL_BLOCKS)
    exam = in_block(orders, EXAM_BLOCK)
    print(
        f"   exam: {len(exam):,} orders ({exam['late'].mean():.2%} late), "
        f"{round(0.05 * len(exam))} calls; trained on {len(orders) - len(exam):,} orders before"
    )

    print("\n2. Every combination, built as for a fold of the backtest")
    backtest = [combine_fold(orders, preds, block) for block in FOLDS]
    final = combine_fold(orders, preds, EXAM_BLOCK, ALL_BLOCKS)
    names = [n for n in final if not n.startswith("_")]
    w = " ".join(f"{v:.1f}" for v in final["blend (weights on the holdout)"][1]["weights"])
    print(f"   blend weights chosen on March-May 2018 (LR, LR+slack, LGBM, forest, XGB rich): {w}")
    for n in ("stack, free weights", "stack, weights >= 0", "stack >= 0 + promised_days"):
        print(f"   {n:<28} meta weights " + " ".join(f"{v:+.3f}" for v in final[n][1]["weights"]))

    print("\n3. Backtest (mean of four folds) and the exam, once")
    print(
        f"   {'candidate':<34} {'backtest':>8} {'Leo':>6} | {'exam AUC':>8} {'Leo':>6} {'ECE':>7}"
    )
    y = final["_y"][0]
    rows = {}
    for n in names:
        bt = [scores(fold["_y"][0], fold[n][0]) for fold in backtest]
        s = scores(y, final[n][0])
        rows[n] = (float(np.mean([b["auc"] for b in bt])), s)
        is_chance = "ranks" not in n and "blend" not in n
        ece = f"{s['ece']:7.4f}" if is_chance else "    -  "
        print(
            f"   {n:<34} {rows[n][0]:8.4f} {np.mean([b['leo'] for b in bt]):6.1f} | "
            f"{s['auc']:8.4f} {s['leo']:6.1f} {ece}",
            flush=True,
        )
    combos = [n for n in names if n not in BASE_NAMES]
    winner = max(combos, key=lambda n: rows[n][0])
    print(f"\n   backtest winner among the combinations (highest mean AUC): {winner}")

    print("\n4. Paired bootstrap against the course model on the exam (1,000 draws, seed 0)")
    base = final[LR][0]
    for n in names[1:]:
        r = paired_ranges(y, base, final[n][0])
        d_auc = rows[n][1]["auc"] - rows[LR][1]["auc"]
        d_leo = rows[n][1]["leo"] - rows[LR][1]["leo"]
        beats = r["auc"][1] >= 0 and r["leo"][1] >= 0
        hedge = SPRING_GAIN[n] and r["auc"][1] >= 0
        print(
            f"   {n:<34} AUC {d_auc:+.4f} ({r['auc'][0]:+.4f} to {r['auc'][1]:+.4f})   "
            f"Leo {d_leo:+6.1f} ({r['leo'][0]:+6.1f} to {r['leo'][1]:+6.1f})   "
            f"{'passes' if beats else 'fails'} the rule; {'a hedge' if hedge else 'no hedge'}",
            flush=True,
        )

    print("\n5a. AUC by month of the exam")
    months = exam[TIME_COLUMN].dt.month.to_numpy()
    print("   " + " " * 34 + "".join(f"{m:>9}" for m in ("June", "July", "August")))
    for n in names:
        aucs = [roc_auc_by_ranks(y[months == m], final[n][0][months == m]) for m in (6, 7, 8)]
        print(f"   {n:<34}" + "".join(f"{a:9.4f}" for a in aucs))

    print("\n5b. How alike the course model and each base model rank the orders (Spearman)")
    for n in BASE_NAMES[1:]:
        exam_c = np.corrcoef(rank01(final[LR][0]), rank01(final[n][0]))[0, 1]
        bt_c = np.mean([np.corrcoef(rank01(f[LR][0]), rank01(f[n][0]))[0, 1] for f in backtest])
        print(f"   {LR} vs {n:<20} backtest (mean) {bt_c:+.3f}   exam {exam_c:+.3f}")


if __name__ == "__main__":
    main()
