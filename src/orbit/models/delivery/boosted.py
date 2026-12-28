"""The boosted-trees version of the late-delivery model: LightGBM, behind the same interface.

From 'A stronger model takes over'. 'XGBoost, LightGBM and CatBoost' raced boosting libraries
on a rolling backtest (four blocks of three months before the exam); the LightGBM recipe with
the best mean AUC over the four blocks was "learning rate 0.05, 15 leaves per tree, at least
1,000 orders in every leaf, the number of trees chosen by early stopping". This file makes
that recipe a model the product can train, save, register and serve exactly like the
logistic regression: a scikit-learn Pipeline with fit() and predict_proba(), so that joblib,
the registry and the service need no new code for it.

How to use it (train.py calls it when Settings(model_kind="lightgbm")):

    uv run python -m orbit.models.delivery.train --model lightgbm --metrics

Or from Python, with any orders that have the three inputs and a purchase time:

    from orbit.models.delivery.boosted import fit_lightgbm
    model, trees = fit_lightgbm(train_orders, ("distance_km", "weight_kg", "promised_days"))
    model.predict_proba(new_orders[["distance_km", "weight_kg", "promised_days"]])

What this file does:
    1. LIGHTGBM_SETTINGS: the recipe, written once, with the reason for each number.
    2. build_lightgbm(): the untrained model with a given number of trees, as a Pipeline
       with one step called "model".
    3. choose_trees(): early stopping on the last three months before the cut: the model
       learns from the older orders, is scored after every new tree on the held-back months,
       and the best number of trees is kept. Never on the exam.
    4. fit_lightgbm(): choose the number of trees, then train again on ALL the training
       orders with that number (the same procedure as every block of the backtest).

Words used below:
    LightGBM          a library for gradient boosting from Microsoft (Ke et al., NeurIPS
                      2017): many small trees, each fit to what the trees before it still
                      get wrong; it grows each tree leaf by leaf
    gradient boosting a model that is a sum of small trees added one after another
    leaf              the end of a tree's chain of questions; every order that lands in it
                      gets the same number
    early stopping    stop adding trees when the score on held-back orders stops improving
    held-back months  the last three months of the training orders, kept out of the first
                      fit so that they can judge each number of trees
    log loss          the score early stopping watches: -ln p for a late order, -ln(1 - p) for
                      an on-time one, averaged; lower is better
    Pipeline          scikit-learn's chain of steps used as one object; here the chain has
                      one step, because LightGBM needs no filling and no scaling
    missing value     NaN, "not known" (476 orders have no distance, 16 no weight). LightGBM
                      learns, at every question, which side the unknown orders go to; the
                      logistic pipeline fills them with the training median instead
    thread            one line of work inside a program; one thread here (see below)
"""

from collections.abc import Sequence

import lightgbm
import pandas as pd
from sklearn.pipeline import Pipeline

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.split import TIME_COLUMN

# The recipe of 'XGBoost, LightGBM and CatBoost' (settings_study.py, the best single change of
# LightGBM on the backtest: mean AUC 0.6222 over the four blocks, against 0.6179 for the
# logistic regression). Each name is LightGBM's own.
LIGHTGBM_SETTINGS = {
    "learning_rate": 0.05,  # each tree adds 5% of its own answer: small steps, more trees
    "num_leaves": 15,  # at most 15 leaves per tree (LightGBM's default is 31)
    "min_child_samples": 1000,  # a leaf must hold at least 1,000 training orders
    # One thread for training and for answering: the training takes well under a second
    # anyway, and for one order at a time in the service one thread answered faster than 8
    # (measured on the page: starting 8 threads costs more than the work they share).
    "n_jobs": 1,
    "random_state": 0,  # no random step is switched on (no row or column sampling); set anyway
    "verbose": -1,  # LightGBM prints notes while it trains; -1 silences them
}
INNER_MONTHS = 3  # the held-back months for early stopping: the three before the cut
MAX_TREES = 3000  # the most trees early stopping may try
PATIENCE = 50  # stop after 50 trees in a row without a lower log loss on the held-back months
FILE_NAME = "lightgbm_model.joblib"  # its own file in models/delivery/, next to first_model


def build_lightgbm(n_trees: int) -> Pipeline:
    """The untrained boosted model with `n_trees` trees, as a one-step Pipeline.

    In:  n_trees, how many trees to grow (choose_trees() finds it).
    Out: Pipeline([("model", LGBMClassifier(...))]). The Pipeline wrapper keeps the product's
         interface: `model.named_steps["model"]`, `model.feature_names_in_` (the input
         names, which the service reads) and predict_proba() work as for the logistic one.
    """
    return Pipeline([("model", lightgbm.LGBMClassifier(n_estimators=n_trees, **LIGHTGBM_SETTINGS))])


def choose_trees(orders: pd.DataFrame, features: Sequence[str]) -> int:
    """Early stopping on the last INNER_MONTHS months of `orders`: the best number of trees.

    In:  the training orders (with TIME_COLUMN, the label and the inputs), the input names.
    Out: the number of trees at the lowest log loss on the held-back months.

    The held-back months start INNER_MONTHS months before the day after the newest order:
    for the course's cut (1 June 2018) that is 1 March 2018, so the first fit sees the orders
    before March and is judged on March to May, never on the exam.
    """
    end = (orders[TIME_COLUMN].max() + pd.Timedelta(days=1)).normalize()  # the cut day
    start = end - pd.DateOffset(months=INNER_MONTHS)
    older, held = orders[orders[TIME_COLUMN] < start], orders[orders[TIME_COLUMN] >= start]
    if older.empty or held.empty or held[LABEL].nunique() < 2:
        raise ValueError(
            f"early stopping needs orders before {start.date()} and both labels after it"
        )
    columns = list(features)
    model = build_lightgbm(MAX_TREES).named_steps["model"]
    model.set_params(metric="binary_logloss")  # the score watched on the held-back months
    # LightGBM 4.7 takes the held-back orders as eval_X and eval_y (eval_set is deprecated);
    # the callback stops after PATIENCE trees without a better score and remembers the best.
    model.fit(
        older[columns],
        older[LABEL],
        eval_X=(held[columns],),
        eval_y=(held[LABEL],),
        callbacks=[lightgbm.early_stopping(PATIENCE, verbose=False)],
    )
    return int(model.best_iteration_)  # LightGBM counts trees from 1


def fit_lightgbm(orders: pd.DataFrame, features: Sequence[str]) -> tuple[Pipeline, int]:
    """Choose the number of trees, then train on all of `orders` with that number.

    In:  the training orders and the input names.
    Out: (the fitted Pipeline, the number of trees). Training again on all the orders uses
         the newest three months too, which hold the most recent behavior of the shop.
    """
    n_trees = choose_trees(orders, features)
    model = build_lightgbm(n_trees)
    model.fit(orders[list(features)], orders[LABEL])
    return model, n_trees
