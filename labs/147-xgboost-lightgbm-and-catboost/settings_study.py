"""Which settings matter most? A small measured study on the backtest, one change at a time.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/settings_study.py

It takes about six minutes on our server (LightGBM and XGBoost with 8 threads, CatBoost with
8). It reads the shop's database once (only reads) and never opens the exam.

What the script does:
    1. Loads the delivered orders with the course's three inputs.
    2. Starts from LightGBM's shared recipe of race.py (learning rate 0.05, 15 leaves, the
       number of trees chosen by early stopping on the three months before each block) and
       changes ONE setting at a time, scoring each version on the four folds of the backtest:
         a. the learning rate, with early stopping choosing the trees each time; a fixed
            number of trees without early stopping; early stopping on the AUC
         b. the size of the trees: num_leaves (leaf-wise growth) and max_depth
         c. the leaf brake: min_child_samples (the fewest orders a leaf may hold)
         d. regularization: reg_lambda (the lambda of the leaf formula) and min_split_gain
            (the gamma: the least gain a question must bring)
         e. row and column sampling: subsample (with subsample_freq=1) and colsample_bytree
         f. the number of bins of the histograms: max_bin
         g. two remedies for the change of the summer (see the page): monotone constraints
            (the chance of late may only fall as the promise grows) and training only on
            the most recent months
    3. The same idea, shorter, for XGBoost (max_depth, min_child_weight) and CatBoost (depth,
       l2_leaf_reg), from their shared recipes.
    4. Prints, for every group, the spread of the mean AUC: the settings whose change moved the
       score most are the ones that matter on these orders. It also prints the best single
       change, which exam.py takes as "LightGBM, best setting of the study" (the rule is
       written here, before the exam is opened).

Words used below: see common.py. A "variant" is the shared recipe with one setting changed.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import Recipe, backtest, show_backtest

from orbit.models.delivery.train import load_examples

BASE = {"learning_rate": 0.05, "num_leaves": 15}  # LightGBM's shared recipe of race.py


def lgbm(early: bool = True, window: int | None = None, stop_on: str = "logloss", **change):
    """LightGBM's shared recipe with some settings changed."""
    return Recipe("lightgbm", {**BASE, **change}, early=early, window=window, stop_on=stop_on)


# Every group of variants: (name of the group, {name of the variant: recipe}).
GROUPS = [
    (
        "a. learning rate and number of trees",
        {
            "rate 0.3, early stopping": lgbm(learning_rate=0.3),
            "rate 0.1, early stopping": lgbm(learning_rate=0.1),
            "rate 0.05, early stopping (base)": lgbm(),
            "rate 0.02, early stopping": lgbm(learning_rate=0.02),
            "rate 0.01, early stopping": lgbm(learning_rate=0.01),
            "rate 0.05, 50 trees, no stopping": lgbm(early=False, n_estimators=50),
            "rate 0.05, 300 trees, no stopping": lgbm(early=False, n_estimators=300),
            "rate 0.05, 1000 trees, no stopping": lgbm(early=False, n_estimators=1000),
            "rate 0.05, early stopping on AUC": lgbm(stop_on="auc"),
        },
    ),
    (
        "b. size of the trees",
        {
            "num_leaves 3": lgbm(num_leaves=3),
            "num_leaves 7": lgbm(num_leaves=7),
            "num_leaves 15 (base)": lgbm(),
            "num_leaves 31 (default)": lgbm(num_leaves=31),
            "num_leaves 63": lgbm(num_leaves=63),
            "num_leaves 255": lgbm(num_leaves=255),
            "max_depth 2 (num_leaves 63)": lgbm(num_leaves=63, max_depth=2),
            "max_depth 4 (num_leaves 63)": lgbm(num_leaves=63, max_depth=4),
        },
    ),
    (
        "c. leaf brake",
        {
            "min_child_samples 5": lgbm(min_child_samples=5),
            "min_child_samples 20 (default)": lgbm(),
            "min_child_samples 200": lgbm(min_child_samples=200),
            "min_child_samples 1000": lgbm(min_child_samples=1000),
            "min_child_samples 3000": lgbm(min_child_samples=3000),
        },
    ),
    (
        "d. regularization",
        {
            "reg_lambda 0 (default)": lgbm(),
            "reg_lambda 10": lgbm(reg_lambda=10.0),
            "reg_lambda 100": lgbm(reg_lambda=100.0),
            "reg_lambda 1000": lgbm(reg_lambda=1000.0),
            "min_split_gain 1": lgbm(min_split_gain=1.0),
            "min_split_gain 5": lgbm(min_split_gain=5.0),
        },
    ),
    (
        "e. row and column sampling",
        {
            "subsample 1.0 (default)": lgbm(),
            "subsample 0.8": lgbm(subsample=0.8, subsample_freq=1),
            "subsample 0.5": lgbm(subsample=0.5, subsample_freq=1),
            "subsample 0.2": lgbm(subsample=0.2, subsample_freq=1),
            "colsample_bytree 0.67 (2 of 3)": lgbm(colsample_bytree=0.67),
            "colsample_bytree 0.34 (1 of 3)": lgbm(colsample_bytree=0.34),
        },
    ),
    (
        "f. bins of the histograms",
        {
            "max_bin 7": lgbm(max_bin=7),
            "max_bin 15": lgbm(max_bin=15),
            "max_bin 63": lgbm(max_bin=63),
            "max_bin 255 (default)": lgbm(),
            "max_bin 1023": lgbm(max_bin=1023),
        },
    ),
    (
        "g. remedies for the summer",
        {
            "monotone (+, 0, -)": lgbm(monotone_constraints=[1, 0, -1]),
            "monotone (0, 0, -)": lgbm(monotone_constraints=[0, 0, -1]),
            "last 12 months only": lgbm(window=12),
            "last 6 months only": lgbm(window=6),
        },
    ),
    (
        "h. XGBoost (shared recipe: rate 0.05, depth 4)",
        {
            f"max_depth {d}": Recipe("xgboost", {"learning_rate": 0.05, "max_depth": d}, True)
            for d in (2, 4, 6, 8)
        }
        | {
            f"max_depth 4, min_child_weight {w}": Recipe(
                "xgboost", {"learning_rate": 0.05, "max_depth": 4, "min_child_weight": w}, True
            )
            for w in (10, 50)
        },
    ),
    (
        "i. CatBoost (shared recipe: rate 0.05, depth 4, start from the average)",
        {
            f"depth {d}": Recipe(
                "catboost", {"learning_rate": 0.05, "depth": d, "boost_from_average": True}, True
            )
            for d in (2, 4, 6, 8)
        }
        | {
            f"depth 4, l2_leaf_reg {r}": Recipe(
                "catboost",
                {"learning_rate": 0.05, "depth": 4, "boost_from_average": True, "l2_leaf_reg": r},
                True,
            )
            for r in (1, 30)
        },
    ),
]


def main() -> None:
    print("1. The orders")
    orders = load_examples()  # one query; only reads
    print(f"   {len(orders):,} delivered orders\n")
    print("2-3. One change at a time, scored on the four folds of the backtest")
    print(f"   {'variant':<36} {'AUC of folds 1-4':<34}   means over the four folds")
    spreads, best = [], ("", None, -1.0)
    for group, variants in GROUPS:
        print(f"\n   {group}")
        aucs = []
        for name, recipe in variants.items():
            result = backtest(recipe, orders)
            show_backtest(name, result, width=36)
            aucs.append(result["mean"]["auc"])
            # the rule for exam.py: the best single change of LightGBM's settings (groups a-f;
            # the remedies of group g are separate candidates of their own)
            changed_lightgbm = recipe.kind == "lightgbm" and group[0] in "abcdef"
            if changed_lightgbm and result["mean"]["auc"] > best[2]:
                best = (name, recipe, result["mean"]["auc"])
        spreads.append((group, max(aucs) - min(aucs), min(aucs), max(aucs)))
    print("\n4. How much each group of settings moved the mean backtest AUC (largest first)")
    for group, spread, low, high in sorted(spreads, key=lambda row: -row[1]):
        print(f"   {group:<70} {low:.4f} to {high:.4f}  (spread {spread:.4f})")
    print(f"\n   best single change of LightGBM (groups a-f): {best[0]}, mean AUC {best[2]:.4f}")
    print(f"   its settings: {best[1].params}, early stopping {best[1].early}")


if __name__ == "__main__":
    main()
