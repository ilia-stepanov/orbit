"""Do the five base models make different mistakes? Measured before combining anything.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/diversity.py

It takes about 15 seconds on our server. It reads the shop's database (only reads: nothing is
written), uses no graphics card and never opens the exam. OPENBLAS_NUM_THREADS=1 keeps NumPy
on one thread; OMP_NUM_THREADS=8 lets XGBoost, LightGBM and scikit-learn use 8 threads (not
1: the lab of 'XGBoost, LightGBM and CatBoost' found that 1 silently caps XGBoost).

What the script does:
    1. Loads the orders and makes the forward predictions of the five base models (see
       stack.py) on the four test blocks of the backtest: each block is predicted by a model
       trained on every order bought before it.
    2. Scores each base model alone on each block: AUC, and Leo's list with the fair count.
    3. How alike the base models are, averaged over the four blocks:
         - the correlation of their chances (do they give the same numbers?),
         - the correlation of their ranks (do they put the orders in the same order?),
         - the correlation of their errors, y - p (are they wrong on the same orders?);
           with 7% late orders this number is close to 1 for any two models, because y
           itself dominates y - p, so the script also gives
         - the correlation of their ranks among the late orders only: a late order with a
           low rank is a miss, so this says whether they miss the same late orders.
    4. Where each one is right when the others are wrong: Leo's list (the riskiest 5% of each
       block) of every model, the late orders on it, how many late orders only ONE model
       caught, and how much of one model's list is also on another's.

Words used below:
    correlation  a number from -1 to 1: 1 = when one goes up the other goes up in step,
                 0 = no straight-line relation (Pearson's correlation)
    rank         an order's position among the orders of its block, scaled to 0..1; the
                 correlation of ranks is Spearman's correlation
    error        y - p: the label (1 late, 0 on time) minus the model's chance of late
    Leo's list   the riskiest 5% of the block's orders, whom Leo's team calls; "caught" =
                 late orders on the list; fair count = tied orders counted in proportion
    tie          orders with exactly the same score; for the lists of part 4 a tie at the
                 5% cut is broken by a random draw (seed 0), and said so
"""

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import stack` works
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))  # and `import common`

from common import caught_fair, scores
from stack import (
    BASE_NAMES,
    FOLDS,
    forward_predictions,
    in_block,
    labels_of,
    load_orders,
    rank01,
)

SHORT = {  # short column names for the printed tables
    "logistic (course)": "LR",
    "logistic + slack": "LR+slack",
    "LightGBM": "LGBM",
    "forest (ours)": "forest",
    "XGBoost rich": "XGB rich",
}


def top_share(p: np.ndarray, share: float = 0.05, seed: int = 0) -> np.ndarray:
    """True for the riskiest `share` of the orders; ties at the cut broken by a random draw."""
    k = round(share * len(p))
    jitter = np.random.default_rng(seed).random(len(p))  # only decides among equal scores
    order = np.lexsort((jitter, -p))  # sort by score (high first), then by the random draw
    chosen = np.zeros(len(p), dtype=bool)
    chosen[order[:k]] = True
    return chosen


def show_matrix(title: str, matrix: np.ndarray) -> None:
    """Print a 5 x 5 table with the short names of the base models."""
    print(f"\n   {title}")
    print("   " + " " * 10 + "".join(f"{SHORT[n]:>10}" for n in BASE_NAMES))
    for name, row in zip(BASE_NAMES, matrix):
        print(f"   {SHORT[name]:<10}" + "".join(f"{v:>10.3f}" for v in row))


def main() -> None:
    print("1. The orders and the forward predictions of the five base models")
    orders = load_orders()
    preds = forward_predictions(orders, FOLDS)  # trains 5 models x 4 blocks
    print(f"   {len(orders):,} orders; base models: {', '.join(BASE_NAMES)}")

    print("\n2. Each base model alone (AUC of the four blocks, mean AUC, Leo's list fair, mean)")
    for name in BASE_NAMES:
        aucs, leos = [], []
        for block in FOLDS:
            s = scores(labels_of(in_block(orders, block)), preds[(name, block)])
            aucs.append(s["auc"])
            leos.append(s["leo"])
        print(
            f"   {name:<20} " + "  ".join(f"{a:.4f}" for a in aucs) + f"   mean {np.mean(aucs):.4f}"
            f"  Leo {np.mean(leos):6.1f}"
        )

    print("\n3. How alike are they? Correlations, averaged over the four blocks")
    n = len(BASE_NAMES)
    chance_c, rank_c, error_c = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    late_rank_c = np.zeros((n, n))
    for block in FOLDS:
        y = labels_of(in_block(orders, block))
        P = np.array([preds[(name, block)] for name in BASE_NAMES])
        chance_c += np.corrcoef(P) / len(FOLDS)
        rank_c += np.corrcoef(np.array([rank01(p) for p in P])) / len(FOLDS)
        error_c += np.corrcoef(y - P) / len(FOLDS)
        R = np.array([rank01(p) for p in P])
        late_rank_c += np.corrcoef(R[:, y == 1]) / len(FOLDS)  # the late orders only
    show_matrix("correlation of the chances of late (Pearson)", chance_c)
    show_matrix("correlation of the ranks (Spearman)", rank_c)
    show_matrix("correlation of the errors y - p", error_c)
    show_matrix("correlation of the ranks among the LATE orders only (alike misses?)", late_rank_c)

    print("\n4. Leo's lists (the riskiest 5% of each block; ties at the cut by a random draw)")
    caught = dict.fromkeys(BASE_NAMES, 0)
    alone = dict.fromkeys(BASE_NAMES, 0)
    overlap = np.zeros((n, n))
    any_caught = all_caught = late_total = calls = 0
    for block in FOLDS:
        y = labels_of(in_block(orders, block)).astype(bool)
        lists = {name: top_share(preds[(name, block)]) for name in BASE_NAMES}
        on_lists = np.array([lists[name] & y for name in BASE_NAMES])  # late AND called
        late_total += int(y.sum())
        calls += int(lists[BASE_NAMES[0]].sum())
        any_caught += int(on_lists.any(axis=0).sum())
        all_caught += int(on_lists.all(axis=0).sum())
        only_one = on_lists.sum(axis=0) == 1
        for i, name in enumerate(BASE_NAMES):
            caught[name] += int(on_lists[i].sum())
            alone[name] += int((on_lists[i] & only_one).sum())
            for j, other in enumerate(BASE_NAMES):
                overlap[i, j] += (lists[name] & lists[other]).sum()
    overlap /= calls  # the share of a model's calls that the other model also makes
    print(f"   four blocks: {late_total:,} late orders, {calls:,} calls per model")
    print(f"   {'model':<20} {'late caught':>12} {'caught by no other model':>26}")
    for name in BASE_NAMES:
        print(f"   {name:<20} {caught[name]:>12,} {alone[name]:>26,}")
    print(f"   late orders on at least one list: {any_caught:,}; on all five lists: {all_caught:,}")
    show_matrix("share of the row model's calls that the column model also makes", overlap)

    print("\n   fair count check (ties counted in proportion), Leo's list summed over the blocks:")
    for name in BASE_NAMES:
        total = sum(caught_fair(labels_of(in_block(orders, b)), preds[(name, b)]) for b in FOLDS)
        print(f"   {name:<20} {total:8.1f}")


if __name__ == "__main__":
    main()
