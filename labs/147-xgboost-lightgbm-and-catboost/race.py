"""The race: XGBoost, LightGBM, CatBoost, our own boosting and scikit-learn's fast version
against the course's logistic regression, on the rolling backtest of the late-delivery orders.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/race.py

It takes about five minutes on our server. It reads the shop's database once (only reads:
nothing is written) and uses no graphics card. OPENBLAS_NUM_THREADS=1 keeps NumPy on one
thread. OMP_NUM_THREADS=8 caps the OpenMP threads (the thread pool that scikit-learn,
XGBoost and LightGBM share) at 8: do NOT set it to 1 here, because XGBoost then stays on
one thread whatever n_jobs says (threads_and_gpu.py measures it). Every library also gets
its threads explicitly (n_jobs, thread_count), and every timing says how many;
HistGradientBoosting is held to one thread for its timing with threadpoolctl. It never opens the exam:
exam.py does that, once, for every candidate together.

What the script does:
    1. Loads the 96,470 delivered orders with the three inputs of the course (distance_km,
       weight_kg, promised_days) and the label late.
    2. The race on the four folds of the backtest (train before each block of three months,
       test on the block): the AUC of every fold, the mean AUC, Leo's list (fair count), the
       ECE and the Brier score (means over the folds), for
         - the course's logistic regression,
         - our boosting from src/scratch (the settings chosen in 'Gradient boosting for any
           loss': 74 trees of depth 6, leaves of 1,000 orders, subsample 0.2),
         - scikit-learn's HistGradientBoostingClassifier with the same settings,
         - XGBoost, LightGBM and CatBoost with their own defaults,
         - the three libraries with one shared recipe: learning rate 0.05, trees of depth 4
           (LightGBM: 15 leaves), the number of trees chosen by early stopping on the three
           months before each block; and CatBoost once more with its own default start
           (boost_from_average=False: every order starts at a 50% chance).
    3. The time to train on the 57,317 orders before March 2018 and to score the 20,550 of
       March to May: medians of 3 runs, with 1 thread and with 8.

Words used below: see common.py (fold, inner holdout, AUC, Leo's list, fair count, ECE,
Brier score). "Defaults" are the settings a library uses when you give it none.
"""

import sys
from pathlib import Path

from threadpoolctl import threadpool_limits

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import (
    FOLD_NAMES,
    FOLDS,
    Recipe,
    backtest,
    blocks,
    chance_of_late,
    median_seconds,
    show_backtest,
    train_model,
)

from orbit.models.delivery.train import load_examples

# Our boosting with the settings chosen on the spring in 'Gradient boosting for any loss'.
OURS = {
    "n_estimators": 74,
    "max_depth": 6,
    "min_samples_leaf": 1000,
    "subsample": 0.2,
    "random_state": 0,
    "learning_rate": 0.1,
}
# scikit-learn's histogram boosting with the same settings; early_stopping=False because its
# "auto" would hold out a RANDOM 10% of the training orders, the wrong test for orders in time.
HISTGB = {
    "max_iter": 74,
    "max_depth": 6,
    "max_leaf_nodes": None,
    "min_samples_leaf": 1000,
    "learning_rate": 0.1,
    "early_stopping": False,
    "random_state": 0,
}
# The shared recipe: the same step and about the same size of tree for the three libraries.
SHARED = {
    "xgboost": {"learning_rate": 0.05, "max_depth": 4},
    "lightgbm": {"learning_rate": 0.05, "num_leaves": 15},
    # boost_from_average=True: start from the log-odds of the share of late orders, as XGBoost
    # and LightGBM do; CatBoost's default for the log loss is False (start from 0, a 50% chance)
    "catboost": {"learning_rate": 0.05, "depth": 4, "boost_from_average": True},
}

CANDIDATES = {
    "logistic regression (course)": Recipe("logistic"),
    "ours (src/scratch), 74 trees": Recipe("ours", OURS),
    "HistGradientBoosting, 74 trees": Recipe("histgb", HISTGB),
    "XGBoost defaults": Recipe("xgboost"),
    "LightGBM defaults": Recipe("lightgbm"),
    "CatBoost defaults": Recipe("catboost"),
    "XGBoost shared recipe": Recipe("xgboost", SHARED["xgboost"], early=True),
    "LightGBM shared recipe": Recipe("lightgbm", SHARED["lightgbm"], early=True),
    "CatBoost shared recipe": Recipe("catboost", SHARED["catboost"], early=True),
    "CatBoost shared, starting from 0": Recipe(
        "catboost", {**SHARED["catboost"], "boost_from_average": False}, early=True
    ),
}


def part2(orders) -> dict:
    """The race on the backtest: one row per candidate."""
    print("2. The race on the backtest (train before each block, test on its three months)")
    print("   folds:", ", ".join(f"{n} ({s} to {e})" for n, (s, e) in zip(FOLD_NAMES, FOLDS)))
    for start, end in FOLDS:
        train, test = blocks(orders, start, end)
        print(
            f"   fold {start[:7]}: {len(train):,} training orders "
            f"({train['late'].mean():.2%} late), {len(test):,} test orders "
            f"({test['late'].mean():.2%} late), Leo's list {round(0.05 * len(test))} calls"
        )
    print(f"   {'model':<34} {'AUC of folds 1-4':<34}   means over the four folds")
    results = {}
    for name, recipe in CANDIDATES.items():
        results[name] = backtest(recipe, orders)
        show_backtest(name, results[name])
    return results


def part3(orders) -> None:
    """Time to train on the fit orders before March 2018 and to score March to May."""
    print("\n3. Speed: train on 57,317 orders (before March 2018), score 20,550 (March-May)")
    print("   medians of 3 runs; our boosting, HistGradientBoosting and the logistic regression")
    print("   run on one thread; the libraries with 1 and with 8 threads")
    train, test = blocks(orders, *FOLDS[3])
    fixed300 = {
        "XGBoost, 300 trees depth 4": Recipe("xgboost", {**SHARED["xgboost"], "n_estimators": 300}),
        "LightGBM, 300 trees 15 leaves": Recipe(
            "lightgbm", {**SHARED["lightgbm"], "n_estimators": 300}
        ),
        "CatBoost, 300 trees depth 4": Recipe(
            "catboost", {**SHARED["catboost"], "iterations": 300}
        ),
    }
    timed = {
        "logistic regression (course)": (CANDIDATES["logistic regression (course)"], [1]),
        "ours (src/scratch), 74 trees": (CANDIDATES["ours (src/scratch), 74 trees"], [1]),
        "HistGradientBoosting, 74 trees": (CANDIDATES["HistGradientBoosting, 74 trees"], [1]),
        "XGBoost defaults (100 trees)": (CANDIDATES["XGBoost defaults"], [1, 8]),
        "LightGBM defaults (100 trees)": (CANDIDATES["LightGBM defaults"], [1, 8]),
        "CatBoost defaults (1000 trees)": (CANDIDATES["CatBoost defaults"], [1, 8]),
        **{name: (recipe, [1, 8]) for name, recipe in fixed300.items()},
    }
    for name, (recipe, thread_counts) in timed.items():
        for threads in thread_counts:
            # threadpool_limits holds the OpenMP pool to `threads` (scikit-learn's histogram
            # boosting reads no n_jobs; the libraries get theirs explicitly as well)
            with threadpool_limits(limits=threads, user_api="openmp"):
                fit = median_seconds(lambda r=recipe, t=threads: train_model(r, train, t))
                model, _ = train_model(recipe, train, threads)
                predict = median_seconds(lambda m=model, r=recipe: chance_of_late(m, r, test))
            print(
                f"   {name:<32} {threads} thread{'s' if threads > 1 else ' '}  "
                f"fit {fit:7.3f} s   predict {predict * 1000:7.1f} ms",
                flush=True,
            )


def main() -> None:
    print("1. The orders")
    orders = load_examples()  # one query; only reads
    print(f"   {len(orders):,} delivered orders, {orders['late'].mean():.2%} late\n")
    part2(orders)
    part3(orders)


if __name__ == "__main__":
    main()
