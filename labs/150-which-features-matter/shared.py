"""Shared pieces of the lab 'Which features matter': the orders, the model whose columns we
question, and two small helpers (a grouped shuffle and a printed table).

This file is not run on its own: three_views.py, twins_and_noise.py, drift.py and cost.py
import it. It only reads the shop's database (through the lab of 'XGBoost, LightGBM and
CatBoost'); nothing is written.

What it holds:
    1. load(): the 96,470 delivered orders with the richer inputs of the lab copy of
       'XGBoost, LightGBM and CatBoost' (labs/147-.../richer_inputs.py, imported, not copied)
       plus one column of pure noise that we add on purpose, and the three periods of this
       page: the training orders (bought before 1 March 2018), the validation months (March
       to May 2018) and the exam (June to August 2018). The slack is learned on the training
       orders only, as in that lab.
    2. The model of this page: LightGBM with the numbers and the categories of that lab, the
       recipe fixed there (learning rate 0.05, 15 leaves, at least 1,000 orders per leaf, the
       number of trees chosen by early stopping on the three months before March 2018), with
       the noise column as one more input. train_main() trains it with fit_predict()'s own
       train_model() from labs/147-.../common.py.
    3. permutation(): scikit-learn's permutation importance with the AUC as the score, and
       grouped_permutation(): the same idea for several columns shuffled together.
    4. show_table(): prints a table with aligned columns.

Words used below:
    feature             an input column of the model (here: distance_km, slack, ...)
    feature importance  a number per column that says how much the model "relies" on it;
                        this page computes it in several ways that answer different questions
    permutation         shuffling one column: its values are dealt out again to the rows in a
                        random order, so the column keeps its values but loses its link to
                        each order (and to the label)
    AUC                 the chance that a random late order gets a higher score than a random
                        on-time order ('ROC-AUC by hand'); 0.5 = a coin
    noise column        normal random numbers (mean 0, spread 1) drawn with a fixed seed: by
                        construction they say nothing about lateness
    slack               promised_days minus the usual delivery days for the order's distance
                        (the median of 20 distance bands of the training orders)
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import roc_auc_score

# The lab of 'XGBoost, LightGBM and CatBoost' holds the folds, the training function and the
# richer inputs; we import them instead of copying them, so both pages use the same code.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"))

from common import SEED, Recipe, blocks, train_model
from richer_inputs import (
    CATEGORIES,
    LGBM,
    RICH_ALL,
    RICH_NUMBERS,
    XGB,
    add_richer_inputs,
    add_slack,
)

from orbit.models.delivery.train import load_examples

VALIDATION = ("2018-03-01", "2018-06-01")  # the fourth fold of the backtest
EXAM_START = "2018-06-01"
THREADS = 8  # threads every library may use (the server has 80, shared); said with timings
NOISE = "noise"

# The columns of the page's model: the 14 inputs of "LightGBM + numbers + categories" in the
# lab of 'XGBoost, LightGBM and CatBoost', and the noise column.
FEATURES = list(RICH_ALL) + [NOISE]
NUMBERS = list(RICH_NUMBERS) + [NOISE]  # the same without the three categories (logistic)


def load() -> dict:
    """The orders and the three periods of the page.

    Out: a dict with
        orders      all 96,470 orders with the richer inputs and the noise column
        train       the orders bought before 1 March 2018 (57,317), with the slack
        valid       March to May 2018 (20,550), slack learned on `train`
        exam        June to August 2018 (18,603), slack learned on `train`
    """
    orders = add_richer_inputs(load_examples())  # two queries; only reads
    # The noise column: one normal random number per order, seed 0. It is drawn for every
    # order before any split, so train, validation and exam get the same kind of noise.
    rng = np.random.default_rng(SEED)
    orders[NOISE] = rng.normal(size=len(orders))
    train, valid = blocks(orders, *VALIDATION)
    exam = orders[orders["order_purchase_timestamp"] >= pd.Timestamp(EXAM_START)]
    # The slack is learned on the training orders only (their distance bands and medians),
    # then written into the validation and exam orders with those same bands.
    train_s, valid = add_slack(train, valid)
    _, exam = add_slack(train, exam)
    return {"orders": orders, "train": train_s, "valid": valid, "exam": exam}


def labels(frame: pd.DataFrame) -> np.ndarray:
    """The label late of every order, as 0 or 1."""
    return frame["late"].to_numpy().astype(int)


def main_recipe(features=FEATURES, **params) -> Recipe:
    """The recipe of the page's model, LightGBM with the lab's settings (and changes)."""
    cats = tuple(c for c in CATEGORIES if c in features)
    return Recipe("lightgbm", {**LGBM, **params}, early=True, features=tuple(features), cats=cats)


def train_main(train: pd.DataFrame, features=FEATURES, **params):
    """Train the page's model (or a variant) on `train`; returns (model, number of trees).

    The number of trees is chosen by early stopping on the three months before the end of
    `train` (December 2017 to February 2018 for the training orders), never on validation.
    """
    return train_model(main_recipe(features, **params), train, THREADS)


def xgb_recipe(features=FEATURES) -> Recipe:
    """XGBoost with the shared recipe of that lab (rate 0.05, depth 4, early stopping)."""
    cats = tuple(c for c in CATEGORIES if c in features)
    return Recipe("xgboost", dict(XGB), early=True, features=tuple(features), cats=cats)


def auc(model, frame: pd.DataFrame, features=FEATURES) -> float:
    """The AUC of a trained model on the orders of `frame`."""
    return float(roc_auc_score(labels(frame), model.predict_proba(frame[list(features)])[:, 1]))


def permutation(model, frame: pd.DataFrame, features=FEATURES, repeats=10, seed=0) -> pd.DataFrame:
    """Permutation importance of every column on the orders of `frame`.

    scikit-learn's permutation_importance() first scores the model on the orders as they are
    (here the AUC), then, for each column, shuffles that column `repeats` times and scores the
    model again each time. The importance of a column is the mean fall of the AUC; its spread
    (the standard deviation over the repeats) says how much the luck of the shuffle moves it.
        scoring="roc_auc"  the score is the AUC of the model's chance of late
        n_repeats          how many different shuffles per column
        random_state       the seed of the shuffles, so that a rerun gives the same numbers
        n_jobs=1           one process: the model itself uses THREADS threads to predict

    Out: a table indexed by column with `mean` and `std` of the AUC fall, and the AUC of
    every repeat in `drops` (a list).
    """
    result = permutation_importance(
        model,
        frame[list(features)],
        labels(frame),
        scoring="roc_auc",
        n_repeats=repeats,
        random_state=seed,
        n_jobs=1,
    )
    return pd.DataFrame(
        {
            "mean": result.importances_mean,
            "std": result.importances_std,
            "drops": list(result.importances),
        },
        index=list(features),
    )


def grouped_permutation(
    model, frame: pd.DataFrame, group: list, features=FEATURES, repeats=10, seed=0
) -> tuple[float, float]:
    """Shuffle the columns of `group` TOGETHER (the same new order of rows for all of them).

    Shuffling two twins together breaks the link of both to the label at once, so the model
    cannot fall back from one to the other. Out: the mean and the spread of the AUC fall.
    """
    rng = np.random.default_rng(seed)
    X = frame[list(features)].copy()
    y = labels(frame)
    base = roc_auc_score(y, model.predict_proba(X)[:, 1])
    drops = []
    for _ in range(repeats):
        order = rng.permutation(len(X))  # one new order of the rows, shared by the group
        shuffled = X.copy()
        for column in group:
            # the values in the new order, put back on the original rows; set_axis keeps the
            # column's type (a category stays a category, as LightGBM expects)
            shuffled[column] = X[column].iloc[order].set_axis(X.index)
        drops.append(base - roc_auc_score(y, model.predict_proba(shuffled)[:, 1]))
    return float(np.mean(drops)), float(np.std(drops))


def rank(values: pd.Series) -> pd.Series:
    """The rank of every column, 1 = the largest value (ties share the best rank)."""
    return values.rank(ascending=False, method="min").astype(int)


def show_table(frame: pd.DataFrame, formats: dict, index_name: str = "column") -> None:
    """Print a table with aligned columns; formats maps a column to a format like '{:.4f}'."""
    cells = {c: [formats.get(c, "{}").format(v) for v in frame[c]] for c in frame.columns}
    widths = {c: max(len(c), *(len(s) for s in cells[c])) for c in frame.columns}
    first = max(len(index_name), *(len(str(i)) for i in frame.index))
    print("   " + index_name.ljust(first) + "  " + "  ".join(c.rjust(widths[c]) for c in frame))
    for row, name in enumerate(frame.index):
        line = "  ".join(cells[c][row].rjust(widths[c]) for c in frame.columns)
        print("   " + str(name).ljust(first) + "  " + line)
