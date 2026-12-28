"""Small and large data: which model wins when the training orders are few, and when many?

From 'Review: trees and boosting'. The interview question "how do you choose a model for small
and for large data?" deserves a number from our own orders, not only a rule of thumb. This
script trains the course's logistic regression and two LightGBM recipes on random samples of
the training orders, from 1,000 orders up to all 57,317, and scores every model on the same
spring months (March to May 2018). A curve of the score against the number of training rows
is called a learning curve.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/154-review-trees-and-boosting/small_and_large.py

It takes about ten seconds. It reads the shop's database once (only reads: nothing is written)
and uses no graphics card. OPENBLAS_NUM_THREADS=1 keeps NumPy on one thread; LightGBM gets
8 threads (THREADS of 147's common.py), and OMP_NUM_THREADS=8 lets it use them. It never
opens the exam (June to August 2018).

What the script does:
    1. Loads the delivered orders and keeps the fold of the spring: training orders bought
       before 1 March 2018 (57,317), test orders bought from March to May 2018 (20,550).
       These are the "validation months" of the phase's pages and fold 4 of the backtest.
    2. For each size (1,000, 3,000, 10,000, 30,000 orders), draws 5 random samples of the
       training orders (seeds 0 to 4), without replacement; the size "all" is the whole
       57,317, once (nothing random is left to repeat).
    3. Trains three models on each sample, exactly as the lab of 'XGBoost, LightGBM and
       CatBoost' does (its common.py), and scores each on the same 20,550 spring orders:
         - the course's logistic regression (fill, scale, logistic regression);
         - LightGBM's shared recipe (learning rate 0.05, at most 15 leaves per tree, a leaf
           needs at least 20 orders, the LightGBM default);
         - the challenger's recipe (the same, but a leaf needs at least 1,000 orders: the
           model of 'A stronger model takes over').
       Both LightGBM recipes choose their number of trees by early stopping on the last
       three months of their own training sample, never on the spring.
    4. Prints, per size and model, the median AUC of the 5 samples with the lowest and the
       highest, and how many of the 5 samples each LightGBM recipe beat the logistic
       regression on.

Words used below:
    AUC             ROC-AUC: the chance that a random late order gets a higher score than a
                    random on-time order; 0.5 is a coin ('ROC-AUC by hand')
    sample          a random set of rows drawn from a larger set; "without replacement" means
                    each row can be drawn only once
    seed            the number a random draw starts from; the same seed gives the same sample
    learning curve  a model's score on fixed test rows, drawn against the number of rows it
                    learned from
    early stopping  growing trees one by one and keeping the number at which the score on
                    held-back rows was best ('Gradient boosting for any loss')
    median          the middle value when the values are sorted (of 5 values, the 3rd)
"""

import statistics
import sys
from pathlib import Path

import numpy as np

# The lab of 'XGBoost, LightGBM and CatBoost' holds the shared pieces: the folds, the way every
# model is trained (fit_predict) and the scores. We import them instead of copying them, so
# that this page measures exactly the way the phase did.
LAB_147 = Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"
sys.path.insert(0, str(LAB_147))  # so that `import common` finds 147's file

from common import FOLDS, Recipe, blocks, fit_predict, scores
from settings_study import BASE  # LightGBM's shared recipe

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.split import TIME_COLUMN
from orbit.models.delivery.train import load_examples

SIZES = [1_000, 3_000, 10_000, 30_000]  # numbers of training orders to sample
SEEDS = [0, 1, 2, 3, 4]  # five random samples per size

# The three models, as Recipe objects of 147's common.py ("early=True": the number of trees is
# chosen by early stopping on the last three months of the training orders).
MODELS = {
    "logistic regression (course)": Recipe("logistic"),
    "LightGBM, leaves >= 20": Recipe("lightgbm", dict(BASE), early=True),
    "LightGBM, leaves >= 1,000": Recipe(
        "lightgbm", {**BASE, "min_child_samples": 1000}, early=True
    ),
}


def spring_fold():
    """Step 1: the orders before 1 March 2018 (training) and March to May 2018 (test)."""
    orders = load_examples()  # reads the database (only reads): 96,470 delivered orders
    # The database does not promise to return the rows in the same order every time, and a
    # random sample depends on the order of the rows. Sorting by purchase time, then by order
    # id, gives the same order in every run, so the same seed draws the same orders.
    orders = orders.sort_values([TIME_COLUMN, "order_id"]).reset_index(drop=True)
    start, end = FOLDS[3]  # fold 4 of the backtest: ("2018-03-01", "2018-06-01")
    return blocks(orders, start, end)


def auc_of(recipe: Recipe, train, test) -> float:
    """Train one model on `train` and return its AUC on `test`."""
    p, _trees = fit_predict(recipe, train, test)  # the chances of late for the test orders
    return scores(test[LABEL].to_numpy().astype(int), p)["auc"]


def main() -> None:
    train, test = spring_fold()
    late = test[LABEL].mean()
    print("1. The fold of the spring")
    print(f"   training orders before 2018-03-01: {len(train):,}")
    print(f"   test orders March-May 2018: {len(test):,} ({late:.2%} late)")

    # Step 2 and 3: every size, every seed, every model. results[size][model] = list of AUCs.
    results: dict[str, dict[str, list[float]]] = {}
    for size in SIZES + ["all"]:
        label = f"{size:,}" if size != "all" else f"all {len(train):,}"
        results[label] = {name: [] for name in MODELS}
        seeds = SEEDS if size != "all" else [None]  # "all" has nothing random to repeat
        for seed in seeds:
            if seed is None:
                sample = train
            else:
                # a random sample of `size` training orders, each order at most once;
                # sort_index() puts them back in their original (time) order, which early
                # stopping needs to find "the last three months" of the sample
                sample = train.sample(n=size, replace=False, random_state=seed).sort_index()
            for name, recipe in MODELS.items():
                results[label][name].append(auc_of(recipe, sample, test))

    # Step 4: the table.
    print()
    print("2. AUC on March-May 2018 by number of training orders")
    print("   (median of 5 random samples, lowest to highest in brackets; 'all' is one run)")
    names = list(MODELS)
    for label, by_model in results.items():
        print(f"   {label:>12} orders")
        base = np.array(by_model[names[0]])
        for name in names:
            aucs = by_model[name]
            line = f"      {name:<30} {statistics.median(aucs):.4f}"
            if len(aucs) > 1:
                line += f"  ({min(aucs):.4f} to {max(aucs):.4f})"
            if name != names[0]:
                wins = int((np.array(aucs) > base).sum())
                line += f"  beats the logistic regression in {wins} of {len(aucs)}"
            print(line)


if __name__ == "__main__":
    main()
