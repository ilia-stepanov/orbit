"""What each way of asking costs: the time of gain, permutation, SHAP and drop-column
importance on our orders, with the number of threads said for every timing.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/cost.py

It takes about three minutes on our server. It reads the shop's database (only reads), uses
no graphics card and never opens the exam. Every time is the median of 3 runs
(median_seconds() of labs/147-.../common.py).

What the script does:
    1. Trains the page's model (43 trees of 15 leaves) and the oversized one of
       twins_and_noise.py (500 trees of 63 leaves), and XGBoost with the same columns.
    2. Times, on the 20,550 validation orders:
         - reading the gain and split counts (they are stored in the trees: no data needed)
         - one prediction of every order, with 1 and with 8 threads
         - SHAP values the "tree_path_dependent" way: shap.TreeExplainer, which hands the
           work to LightGBM's own code (predict(..., pred_contrib=True)), with 1 and 8
           threads (for the oversized model timed on 1,000 orders and scaled up: one thread
           needs minutes for all of them); the same for XGBoost (pred_contribs=True)
         - SHAP values the "interventional" way on 1,000 orders with 100 background orders
           (shap's own compiled code, one thread); shap refuses it for a model with
           category splits, so it runs on the same LightGBM trained on the numbers only
         - permutation importance: 15 columns x 10 shuffles = 150 predictions plus one
         - drop-column importance: one retraining (with early stopping); 15 of them are needed
    3. Prints each time and how many times one prediction it costs.

Words used below:
    thread          one line of work inside a program; LightGBM and XGBoost can split one
                    prediction over several threads (num_threads, nthread)
    background      for interventional SHAP: the orders that stand for "a typical order";
                    each explained order is compared with every one of them, so the time
                    grows with their number (shap's documentation: "anywhere from 100 to
                    1000 random background samples are good sizes")
    See shared.py and three_views.py for SHAP value, gain and permutation.
"""

import sys
from pathlib import Path

import shap
import xgboost

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import shared` works
# and `import common` (the lab of 'XGBoost, LightGBM and CatBoost', for median_seconds)
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))

from common import median_seconds
from shared import (
    CATEGORIES,
    FEATURES,
    NUMBERS,
    SEED,
    THREADS,
    Recipe,
    load,
    permutation,
    train_main,
    train_model,
    xgb_recipe,
)

BIG = {"learning_rate": 0.05, "num_leaves": 63, "min_child_samples": 20, "n_estimators": 500}


def show(name: str, seconds: float, one_prediction: float) -> None:
    """Print one timing in milliseconds or seconds, and its size against one prediction."""
    text = f"{seconds * 1000:8.1f} ms" if seconds < 10 else f"{seconds:8.2f} s "
    print(f"   {name:<62} {text}  ({seconds / one_prediction:7.1f} x one prediction)", flush=True)


def lightgbm_costs(name: str, model, X, shap_rows: int) -> None:
    """Prediction and tree_path_dependent SHAP of one LightGBM model, 1 and 8 threads.

    SHAP is timed on the first `shap_rows` orders and scaled to all orders of X (SHAP's time
    grows in proportion to the number of orders explained: each is explained on its own).
    """
    booster = model.booster_
    part = X.iloc[:shap_rows]
    scale = len(X) / len(part)
    base = median_seconds(lambda: booster.predict(X, num_threads=1))
    print(f"   {name}; SHAP timed on {len(part):,} orders, scaled to all {len(X):,}")
    show(
        "gain and split counts (read from the trees)",
        median_seconds(
            lambda: (booster.feature_importance("gain"), booster.feature_importance("split"))
        ),
        base,
    )
    for threads in (1, THREADS):
        show(
            f"predict, {threads} thread(s)",
            median_seconds(lambda t=threads: booster.predict(X, num_threads=t)),
            base,
        )
    for threads in (1, THREADS):
        seconds = median_seconds(
            lambda t=threads: booster.predict(part, pred_contrib=True, num_threads=t)
        )
        show(f"SHAP, LightGBM's pred_contrib, {threads} thread(s)", seconds * scale, base)
    # shap.TreeExplainer: the same LightGBM code underneath, with the model's own threads
    seconds = median_seconds(lambda: shap.TreeExplainer(model)(part))
    show(f"SHAP, shap.TreeExplainer(model)(X), model's {THREADS} threads", seconds * scale, base)


def main() -> None:
    print("1. The models")
    data = load()
    train, valid = data["train"], data["valid"]
    X = valid[FEATURES]
    model, n_trees = train_main(train)
    big, _ = train_model(
        Recipe("lightgbm", BIG, features=tuple(FEATURES), cats=tuple(CATEGORIES)), train, THREADS
    )
    xgb_model, xgb_trees = train_model(xgb_recipe(), train, THREADS)
    print(
        f"   page's model {n_trees} trees of 15 leaves; oversized 500 trees of 63 leaves; "
        f"XGBoost {xgb_trees} trees of depth 4; {len(X):,} validation orders"
    )

    print("\n2. The cost of each way of asking (medians of 3 runs)")
    lightgbm_costs(f"page's model ({n_trees} trees)", model, X, len(X))
    lightgbm_costs("oversized model (500 trees of 63 leaves)", big, X, 1000)

    booster = xgb_model.get_booster()
    print(f"   XGBoost ({xgb_trees} trees)")

    def matrix():
        # a fresh DMatrix (XGBoost's own table) every time: XGBoost keeps the predictions of
        # a DMatrix it has seen, so reusing one would time a lookup, not a prediction
        return xgboost.DMatrix(X, enable_categorical=True)

    booster.set_param({"nthread": 1})
    base = median_seconds(lambda: booster.predict(matrix()))
    for threads in (1, THREADS):
        booster.set_param({"nthread": threads})
        show(
            f"predict, {threads} thread(s)", median_seconds(lambda: booster.predict(matrix())), base
        )
        show(
            f"SHAP, XGBoost's pred_contribs, {threads} thread(s)",
            median_seconds(lambda: booster.predict(matrix(), pred_contribs=True)),
            base,
        )

    print(f"   page's model, other ways (base: one prediction of all {len(X):,} orders, 1 thread)")
    base = median_seconds(lambda: model.booster_.predict(X, num_threads=1))
    # Interventional SHAP: shap 0.54.1 refuses models with category splits ("Currently
    # TreeExplainer can only handle models with categorical splits when
    # feature_perturbation="tree_path_dependent""), so it is timed on the same LightGBM
    # trained on the 12 number columns only (no categories).
    numbers_model, _ = train_main(train, NUMBERS)
    small = valid[NUMBERS].iloc[:1000]
    background = train[NUMBERS].sample(100, random_state=SEED)
    explainer = shap.TreeExplainer(
        numbers_model, data=background, feature_perturbation="interventional"
    )
    seconds = median_seconds(lambda: explainer(small, check_additivity=False))
    show("SHAP interventional (numbers-only model), 1,000 orders x 100 background", seconds, base)
    print(f"      for all {len(X):,} orders that is about {seconds * len(X) / 1000:.0f} s")
    seconds = median_seconds(lambda: shap.TreeExplainer(numbers_model)(small))
    show("SHAP tree_path_dependent (numbers-only model), the same 1,000 orders", seconds, base)
    show(
        "permutation importance, 15 columns x 10 shuffles, 8 threads",
        median_seconds(lambda: permutation(model, valid)),
        base,
    )
    one = median_seconds(lambda: train_main(train))
    show("drop-column: ONE retraining with early stopping, 8 threads", one, base)
    show("drop-column: all 15 columns (15 retrainings, estimated)", 15 * one, base)


if __name__ == "__main__":
    main()
