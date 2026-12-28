"""Shared pieces of the lab 'XGBoost, LightGBM and CatBoost': the periods, the scores, and one
function that trains any of the racing models the same way.

This file is not run on its own: race.py, settings_study.py, richer_inputs.py and exam.py
import it. It reads nothing from the database itself.

What it holds:
    1. The periods of the rolling backtest (four blocks of three months before the exam) and
       the exam itself.
    2. The scores of one model on one block: AUC, Leo's list with the fair count, ECE, Brier
       score, log loss; and the paired bootstrap of a difference against the course model.
    3. fit_predict(): train one model (the course's logistic regression, our boosting from
       src/scratch, scikit-learn's HistGradientBoostingClassifier, XGBoost, LightGBM or
       CatBoost) on the orders before a date and give its chances of late for a later block.
       With early stopping, the number of trees is chosen on the three months right before
       the block, never on the block itself.

Words used below:
    backtest        testing a way of building a model on several past periods, each time
                    training only on what came before ("as if we had used it back then")
    fold            one of those periods: train before its start, test on its three months
    inner holdout   the last three months of a fold's training orders, held back to choose
                    the number of trees (early stopping); then the model is trained again
                    on all of the fold's training orders with that number of trees
    AUC             ROC-AUC ('ROC-AUC by hand'): the chance that a random late order gets a
                    higher score than a random on-time order; 0.5 = a coin
    Leo's list      the riskiest 5% of a block's orders, whom Leo's team calls; "caught" =
                    how many of them were late
    fair count      when the 5% cut falls among orders with the same score, the tied orders
                    count in proportion, the expected number caught if they were called in a
                    random order ('Grow the tree, then stop it')
    ECE             expected calibration error on 10 bins with the same number of orders, as
                    the product's evaluate.py ('Is 70% really 70%? Calibration')
    Brier score     the mean of (p - y)^2 over the orders; lower is better
    log loss        -ln p for a late order, -ln(1 - p) for an on-time one, averaged
    thread          one line of work inside a program; THREADS below is how many each library
                    may use, said with every timing
"""

import statistics
import time
from dataclasses import dataclass, field

import catboost
import lightgbm
import numpy as np
import pandas as pd
import xgboost
from sklearn.ensemble import HistGradientBoostingClassifier

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.train import build_pipeline
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.calibration import brier_score, expected_calibration_error
from scratch.metrics.roc import roc_auc_by_ranks
from scratch.tree.boosting import GradientBoostingClassifier as OurBoosting

# --- 1. The periods ---------------------------------------------------------------------------

# The four folds of the backtest: (first day of the test block, first day after it). Each fold
# trains on every order bought before its first day. The fourth fold is the validation months
# of the earlier pages (trained before 1 March 2018, tested on March to May).
FOLDS = [
    ("2017-06-01", "2017-09-01"),
    ("2017-09-01", "2017-12-01"),
    ("2017-12-01", "2018-03-01"),
    ("2018-03-01", "2018-06-01"),
]
FOLD_NAMES = ["Jun-Aug 2017", "Sep-Nov 2017", "Dec 2017-Feb 2018", "Mar-May 2018"]
# The exam: trained on every order before 1 June 2018, tested on every order from that day
# (18,603 orders, June to August 2018): the same exam as the course model's.
EXAM_START = CUT_DATE
INNER_MONTHS = 3  # the inner holdout for early stopping: the three months before a block
CALL_SHARE = 0.05  # Leo's team calls one order in twenty
THREADS = 8  # threads each library may use in the backtest (the server has 80, shared)
MAX_TREES = 3000  # the most trees any model may grow when early stopping chooses the number
PATIENCE = 50  # early stopping: stop after 50 trees without a better inner log loss
SEED = 0  # every random draw of every library starts from this seed


def blocks(orders: pd.DataFrame, start: str, end: str | None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the orders for one fold: (bought before start, bought from start to end).

    end=None means "every order from start on" (the exam).
    """
    when = orders[TIME_COLUMN]
    train = orders[when < pd.Timestamp(start)]
    test = orders[when >= pd.Timestamp(start)]
    if end is not None:
        test = test[test[TIME_COLUMN] < pd.Timestamp(end)]
    return train, test


def block_start(train: pd.DataFrame) -> pd.Timestamp:
    """The first day after the training orders: midnight after the last purchase."""
    return (train[TIME_COLUMN].max() + pd.Timedelta(days=1)).normalize()


# --- 2. The scores ----------------------------------------------------------------------------


def caught_fair(labels: np.ndarray, scores: np.ndarray, share: float = CALL_SHARE) -> float:
    """Leo's list with ties shared fairly: the late orders expected among the top `share`.

    The orders above the cut score count fully; of the orders exactly at the cut score, only
    as many as there are places left are called, so they count in proportion.
    """
    k = round(share * len(labels))
    cut = np.sort(scores)[::-1][k - 1]  # the score of the k-th riskiest order
    above, at = scores > cut, scores == cut
    places = k - int(above.sum())
    return float(labels[above].sum() + places * labels[at].mean())


def log_loss(labels: np.ndarray, p: np.ndarray) -> float:
    """The mean log loss, with p kept inside [1e-15, 1 - 1e-15] (as scikit-learn)."""
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(-np.mean(labels * np.log(p) + (1 - labels) * np.log(1 - p)))


def scores(labels: np.ndarray, p: np.ndarray) -> dict:
    """AUC, Leo's list (fair), ECE (10 equal-count bins), Brier score and log loss."""
    return {
        "auc": roc_auc_by_ranks(labels, p),
        "leo": caught_fair(labels, p),
        "ece": expected_calibration_error(labels, p, 10, "quantile"),
        "brier": brier_score(labels, p),
        "logloss": log_loss(labels, p),
    }


def paired_ranges(
    labels: np.ndarray, base: np.ndarray, other: np.ndarray, draws: int = 1000, seed: int = 0
) -> dict:
    """95% paired bootstrap ranges of AUC(other) - AUC(base) and Leo(other) - Leo(base).

    Every draw picks n orders with replacement and scores BOTH models on the same drawn
    orders ('Is the difference real?'), so an order that is easy for both stays easy for both.
    """
    rng = np.random.default_rng(seed)
    d_auc, d_leo = [], []
    for _ in range(draws):
        rows = rng.integers(0, len(labels), len(labels))
        y = labels[rows]
        d_auc.append(roc_auc_by_ranks(y, other[rows]) - roc_auc_by_ranks(y, base[rows]))
        d_leo.append(caught_fair(y, other[rows]) - caught_fair(y, base[rows]))
    return {"auc": percentile_interval(d_auc), "leo": percentile_interval(d_leo)}


def median_seconds(function, repeats: int = 3) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


# --- 3. Training any model the same way -------------------------------------------------------


@dataclass
class Recipe:
    """How to build one racing model.

    kind      "logistic", "ours", "histgb", "xgboost", "lightgbm" or "catboost"
    params    the library's own settings (names as the library spells them)
    early     True: choose the number of trees on the inner holdout (early stopping on the
              log loss), then train again on all the fold's orders with that number
    features  the input columns; the default is the course's three
    cats      the columns that are categories (words, such as a state), if any
    window    if set, train only on the last `window` months before the block (a remedy)
    stop_on   the score early stopping watches on the inner holdout: "logloss" or "auc"
    """

    kind: str
    params: dict = field(default_factory=dict)
    early: bool = False
    features: tuple = tuple(FEATURES)
    cats: tuple = ()
    window: int | None = None
    stop_on: str = "logloss"


def _xy(frame: pd.DataFrame, recipe: Recipe) -> tuple[pd.DataFrame, np.ndarray]:
    """The inputs (a DataFrame with the recipe's columns) and the labels (0 or 1)."""
    return frame[list(recipe.features)], frame[LABEL].to_numpy().astype(int)


def _library_model(recipe: Recipe, n_trees: int, threads: int):
    """A fresh, untrained model of one library with `n_trees` trees and `threads` threads.

    The settings that every library spells differently are set here once:
        XGBoost   n_jobs threads; enable_categorical lets it read pandas categories
        LightGBM  n_jobs threads; verbose=-1 silences its notes
        CatBoost  thread_count threads; allow_writing_files=False stops it from writing the
                  folder catboost_info/ into the current folder; cat_features names the
                  category columns; verbose=0 silences it
    """
    p = {k: v for k, v in recipe.params.items() if k not in ("n_estimators", "iterations")}
    if recipe.kind == "xgboost":
        return xgboost.XGBClassifier(
            n_estimators=n_trees, n_jobs=threads, random_state=SEED, enable_categorical=True, **p
        )
    if recipe.kind == "lightgbm":
        return lightgbm.LGBMClassifier(
            n_estimators=n_trees, n_jobs=threads, random_state=SEED, verbose=-1, **p
        )
    if recipe.kind == "catboost":
        return catboost.CatBoostClassifier(
            iterations=n_trees,
            thread_count=threads,
            random_seed=SEED,
            allow_writing_files=False,
            verbose=0,
            cat_features=list(recipe.cats) or None,
            **p,
        )
    raise ValueError(recipe.kind)


def _default_trees(recipe: Recipe) -> int:
    """The number of trees a library grows when we do not say: its own default."""
    return {"xgboost": 100, "lightgbm": 100, "catboost": 1000}[recipe.kind]


def choose_trees(recipe: Recipe, train: pd.DataFrame, threads: int = THREADS) -> int:
    """Early stopping on the inner holdout: the best number of trees for this recipe.

    The last INNER_MONTHS months of `train` are held back; the model learns from the orders
    before them, up to MAX_TREES trees, and stops after PATIENCE trees without a lower log
    loss (or higher AUC, if stop_on="auc") on the held-back months. Returns the number of
    trees at the best point.
    """
    start = block_start(train) - pd.DateOffset(months=INNER_MONTHS)
    inner, held = train[train[TIME_COLUMN] < start], train[train[TIME_COLUMN] >= start]
    X, y = _xy(inner, recipe)
    Xh, yh = _xy(held, recipe)
    if recipe.kind == "xgboost":
        model = _library_model(recipe, MAX_TREES, threads)
        model.set_params(early_stopping_rounds=PATIENCE, eval_metric=recipe.stop_on)
        model.fit(X, y, eval_set=[(Xh, yh)], verbose=False)
        return int(model.best_iteration) + 1  # best_iteration counts from 0
    if recipe.kind == "lightgbm":
        model = _library_model(recipe, MAX_TREES, threads)
        stop = lightgbm.early_stopping(PATIENCE, verbose=False)
        metric = {"logloss": "binary_logloss", "auc": "auc"}[recipe.stop_on]
        # LightGBM 4.7 takes the held-back orders as eval_X and eval_y (eval_set is deprecated)
        model.set_params(metric=metric)
        model.fit(X, y, eval_X=(Xh,), eval_y=(yh,), callbacks=[stop])
        return int(model.best_iteration_)  # LightGBM counts from 1
    if recipe.kind == "catboost":
        model = _library_model(recipe, MAX_TREES, threads)
        metric = {"logloss": "Logloss", "auc": "AUC"}[recipe.stop_on]
        model.set_params(od_type="Iter", od_wait=PATIENCE, eval_metric=metric)
        model.fit(X, y, eval_set=(Xh, yh), use_best_model=True)
        return int(model.get_best_iteration()) + 1  # counts from 0
    raise ValueError(f"no early stopping for {recipe.kind}")


def train_model(recipe: Recipe, train: pd.DataFrame, threads: int = THREADS):
    """Train one model of the recipe on `train`; returns (model, number of trees or None)."""
    if recipe.window is not None:  # a remedy: only the most recent months
        start = block_start(train) - pd.DateOffset(months=recipe.window)
        train = train[train[TIME_COLUMN] >= start]
    X, y = _xy(train, recipe)
    if recipe.kind == "logistic":  # the course's model: fill, scale, logistic regression
        return build_pipeline(**recipe.params).fit(X, y), None
    if recipe.kind == "ours":  # our boosting from src/scratch (NumPy only, one process)
        return OurBoosting(**recipe.params).fit(X.to_numpy(float), y), None
    if recipe.kind == "histgb":  # scikit-learn's histogram boosting
        return HistGradientBoostingClassifier(**recipe.params).fit(X, y), None
    # the number of trees: chosen by early stopping, or fixed in the settings, or the default
    fixed = recipe.params.get("n_estimators", recipe.params.get("iterations"))
    if recipe.early:
        n_trees = choose_trees(recipe, train, threads)
    else:
        n_trees = fixed or _default_trees(recipe)
    return _library_model(recipe, n_trees, threads).fit(X, y), n_trees


def chance_of_late(model, recipe: Recipe, test: pd.DataFrame) -> np.ndarray:
    """The model's chance of late for every order of `test`."""
    X, _ = _xy(test, recipe)
    if recipe.kind == "ours":
        X = X.to_numpy(float)
    return model.predict_proba(X)[:, 1]


def fit_predict(recipe: Recipe, train: pd.DataFrame, test: pd.DataFrame, threads: int = THREADS):
    """Train on `train`, predict `test`; returns (chances of late, number of trees or None)."""
    model, n_trees = train_model(recipe, train, threads)
    return chance_of_late(model, recipe, test), n_trees


def backtest(recipe: Recipe, orders: pd.DataFrame, prepare=None) -> dict:
    """Run one recipe on the four folds; the scores of each fold and their means.

    prepare(train, test) -> (train, test), if given, adds inputs that must be learned from
    the fold's training orders only (for example the slack of richer_inputs.py).
    """
    folds = []
    for start, end in FOLDS:
        train, test = blocks(orders, start, end)
        if prepare is not None:
            train, test = prepare(train, test)
        p, n_trees = fit_predict(recipe, train, test)
        s = scores(test[LABEL].to_numpy().astype(int), p)
        s["trees"] = n_trees
        folds.append(s)
    mean = {key: float(np.mean([f[key] for f in folds])) for key in ("auc", "leo", "ece", "brier")}
    return {"folds": folds, "mean": mean}


def show_backtest(name: str, result: dict, width: int = 34) -> None:
    """Print one row: the AUC of each fold, the mean AUC, Leo's list, ECE and Brier (means)."""
    aucs = "  ".join(f"{f['auc']:.4f}" for f in result["folds"])
    m = result["mean"]
    trees = [f["trees"] for f in result["folds"]]
    tree_text = "" if trees[0] is None else "  trees " + "/".join(str(t) for t in trees)
    print(
        f"   {name:<{width}} {aucs}   mean {m['auc']:.4f}  Leo {m['leo']:6.1f}  "
        f"ECE {m['ece']:.4f}  Brier {m['brier']:.5f}{tree_text}",
        flush=True,
    )
