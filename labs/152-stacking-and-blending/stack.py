"""Shared pieces of the lab 'Stacking and blending': the base models, the blocks of time, the
predictions each base model makes on a block it has never seen, and the ways to combine them.

This file is not run on its own: diversity.py, combine.py, sklearn_stacking.py and exam.py
import it. It reads nothing from the database itself. It reuses the lab of 'XGBoost, LightGBM
and CatBoost' (labs/147-xgboost-lightgbm-and-catboost/common.py and richer_inputs.py): the
same folds, the same scores, the same way of training each library.

What it holds:
    1. The blocks of time: three-month blocks from March 2017 to the exam. A base model that
       predicts a block is always trained on EVERY order bought before the block, and on
       nothing else. Such a prediction is called "forward": it only looks back.
    2. The five base models, fixed before this lab from what earlier pages found:
         logistic (course)   the course's logistic regression, three inputs
         logistic + slack    the same with the slack (147's best logistic on the backtest)
         LightGBM            147's best single setting (15 leaves, rate 0.05, leaves of at
                             least 1,000 orders, early stopping), three inputs
         forest (ours)       our random forest from src/scratch ('A forest of random trees'),
                             with that page's choice: all three inputs at every question and
                             leaves of at least 5.58% of the training orders
         XGBoost rich        147's backtest winner: XGBoost with the slack, the extra numbers,
                             the seller's past late rate and three categories
    3. The ways to combine them: the mean of chances, the mean of ranks, a weighted mean of
       ranks with weights chosen on a holdout (blending), and a small logistic regression
       trained on the base models' predictions (stacking, the meta-model), with free weights
       or with weights that may not go below 0.

Words used below:
    base model         one of the models that are combined
    forward prediction a prediction for a block from a model trained only on orders bought
                       before the block (what we would have had at the time)
    out-of-fold (OOF)  a prediction for a row from a model that did not learn from that row
    meta-model         the model on top, trained on the base models' predictions (here a
                       logistic regression); "stacking" is the whole construction
    blending           combining with weights chosen on one held-out block of time
    rank               an order's position among the orders of its block, scaled to 0..1
                       (0 = the safest order of the block, 1 = the riskiest)
    logit              ln(p / (1 - p)), the log-odds: a chance turned into a number from
                       minus infinity to plus infinity (0.5 -> 0, 0.9 -> 2.2, 0.1 -> -2.2)
"""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.preprocessing import StandardScaler

# so that `import common` finds the lab of 'XGBoost, LightGBM and CatBoost' next to this one
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"))

from common import (
    EXAM_START,
    FOLDS,
    SEED,
    THREADS,
    Recipe,
    blocks,
    chance_of_late,
    train_model,
)
from richer_inputs import RICH_CANDIDATES, add_richer_inputs, prepare_for

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import TIME_COLUMN
from orbit.models.delivery.train import load_examples
from scratch.tree.forest import ClassificationForest

# --- 1. The blocks of time --------------------------------------------------------------------

# Every three-month block whose forward prediction we need. The first one, March to May 2017,
# is predicted by models trained on the 2,670 orders before March 2017 (the shop was small
# then); it is the only inner block fold 1 has. The next four are the test blocks of the
# backtest (the folds of 147); the exam is the last, opened only by exam.py.
INNER_FIRST = ("2017-03-01", "2017-06-01")
BACKTEST_BLOCKS = [INNER_FIRST, *FOLDS]
EXAM_BLOCK = (str(EXAM_START.date()), None)
INNER_BLOCKS = 3  # the meta-model learns from at most the three blocks before the test block


def load_orders() -> pd.DataFrame:
    """The 96,470 delivered orders with the course's inputs and the extra inputs of 147.

    Two queries to the shop's database (only reads). Sorted by the time of purchase, so that
    "the first rows" means "the oldest orders" (sklearn_stacking.py needs that).
    """
    orders = add_richer_inputs(load_examples())
    return orders.sort_values(TIME_COLUMN, kind="stable").reset_index(drop=True)


def in_block(orders: pd.DataFrame, block: tuple) -> pd.DataFrame:
    """The orders bought inside a block (start included, end excluded; end None = to the end)."""
    return blocks(orders, block[0], block[1])[1]


def before(orders: pd.DataFrame, day: str) -> pd.DataFrame:
    """The orders bought before a day."""
    return orders[orders[TIME_COLUMN] < pd.Timestamp(day)]


def labels_of(frame: pd.DataFrame) -> np.ndarray:
    """The labels of a table as whole numbers: 1 = late, 0 = on time."""
    return frame[LABEL].to_numpy().astype(int)


# --- 2. The base models -----------------------------------------------------------------------

LGBM = {"learning_rate": 0.05, "num_leaves": 15, "min_child_samples": 1000}  # 147's best change
LEAF_SHARE = 3200 / 57317  # 'A forest of random trees' chose leaves of 3,200 of 57,317 orders
FOREST_TREES = 100


class OurForest:
    """Our random forest from src/scratch, with the choice of 'A forest of random trees'.

    That page chose min_samples_leaf=3200 on 57,317 training orders and max_features=3 (all
    three inputs at every question: bagging). Here the leaf size is the same SHARE of the
    training orders (5.58%), because a fold trained on 2,670 orders could not make a single
    leaf of 3,200. n_jobs=THREADS processes grow the trees (the trees do not depend on it).
    """

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "OurForest":
        leaf = max(20, round(LEAF_SHARE * len(X)))
        self.model = ClassificationForest(
            n_estimators=FOREST_TREES,
            max_features=3,
            min_samples_leaf=leaf,
            random_state=SEED,
            n_jobs=THREADS,
        ).fit(X.to_numpy(float), y)
        return self

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(X.to_numpy(float))


# The five base models. A Recipe is 147's description of how to train one model; "forest"
# is our own forest above.
BASES = {
    "logistic (course)": Recipe("logistic"),
    "logistic + slack": RICH_CANDIDATES["logistic + slack"],
    "LightGBM": Recipe("lightgbm", LGBM, early=True),
    "forest (ours)": "forest",
    "XGBoost rich": RICH_CANDIDATES["XGBoost + numbers + categories"],
}
BASE_NAMES = list(BASES)


def fit_predict_many(name: str, train: pd.DataFrame, frames: list[pd.DataFrame]) -> list:
    """Train base model `name` ONCE on `train` and give its chances of late for each frame.

    The slack (an input learned from the training orders) is learned on `train` only, by
    147's prepare_for(); every frame gets it from the same training orders.
    """
    recipe = BASES[name]
    prepare = prepare_for(Recipe("logistic") if recipe == "forest" else recipe)
    prepared = [prepare(train, frame) for frame in frames]
    fit_part = prepared[0][0] if prepared else prepare(train, train)[0]
    if recipe == "forest":
        model = OurForest().fit(fit_part[list(FEATURES)], labels_of(fit_part))
        return [model.predict_proba(test[list(FEATURES)])[:, 1] for _, test in prepared]
    model, _ = train_model(recipe, fit_part)
    return [chance_of_late(model, recipe, test) for _, test in prepared]


def forward_predictions(orders: pd.DataFrame, block_list: list, names=BASE_NAMES) -> dict:
    """Forward predictions of every base model on every block: {(name, block): chances}.

    For a block that starts on day d, the model is trained on every order bought before d.
    A block's prediction does not depend on which fold asks for it, so each is made once.
    """
    out = {}
    for block in block_list:
        train, test = before(orders, block[0]), in_block(orders, block)
        for name in names:
            out[(name, block)] = fit_predict_many(name, train, [test])[0]
    return out


# --- 3. The ways to combine -------------------------------------------------------------------


def rank01(p: np.ndarray) -> np.ndarray:
    """Each order's rank among the orders of its block, scaled to 0..1 (ties share a rank)."""
    ranks = pd.Series(p).rank(method="average").to_numpy()
    return (ranks - 1) / max(len(p) - 1, 1)


def mean_of_chances(preds: list[np.ndarray]) -> np.ndarray:
    """The plain average of the base models' chances of late."""
    return np.mean(preds, axis=0)


def mean_of_ranks(preds: list[np.ndarray], weights=None) -> np.ndarray:
    """The (weighted) average of the base models' ranks: a score for ordering, not a chance."""
    ranks = np.array([rank01(p) for p in preds])
    w = np.full(len(preds), 1 / len(preds)) if weights is None else np.asarray(weights)
    return w @ ranks


def weight_grid(n_models: int, step: float = 0.1) -> list[tuple]:
    """Every set of n weights from {0, 0.1, ..., 1} that adds up to 1 (1,001 sets for five)."""
    units = round(1 / step)
    grid = []
    for combo in itertools.product(range(units + 1), repeat=n_models - 1):
        if sum(combo) <= units:
            grid.append(tuple(c * step for c in combo) + ((units - sum(combo)) * step,))
    return grid


def choose_blend_weights(preds: list[np.ndarray], labels: np.ndarray, auc) -> tuple:
    """Blending: the weights of the grid whose weighted mean of ranks has the best AUC.

    preds are the base models' forward predictions on the holdout (the block right before
    the test block), labels its answers, auc the function that scores (147's AUC by ranks).
    The weights are chosen here and then used, unchanged, on the test block.
    """
    ranks = np.array([rank01(p) for p in preds])
    best, best_auc = None, -1.0
    for w in weight_grid(len(preds)):
        a = auc(labels, np.asarray(w) @ ranks)
        if a > best_auc + 1e-12:  # the first of equal weights wins: no tie games
            best, best_auc = w, a
    return best, best_auc


def logit(p: np.ndarray) -> np.ndarray:
    """ln(p / (1 - p)), with p kept inside [1e-6, 1 - 1e-6] so that nothing is infinite."""
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class MetaModel:
    """The meta-model of stacking: a logistic regression on the base models' logits.

    In fit(): one column per base model (its chances on rows it did not learn from),
    optionally one raw input next to them, and the labels of those rows. The columns are
    turned into logits and scaled (StandardScaler: average 0, spread 1), so that the weights
    can be compared: each weight says how much the meta-model leans on that column.

    The weights are found by minimizing the log loss plus the penalty 0.5 x alpha x (sum of
    the squared weights), alpha = 1: the objective of scikit-learn 1.10's LogisticRegression
    with its defaults (combine.py checks that both give the same weights). The minimizer is
    SciPy's L-BFGS-B, which accepts limits on each weight:
        positive=False  any weight, as scikit-learn
        positive=True   the weight of every base model at least 0 (the starting number,
                        the intercept, and the weight of a raw input stay free): the
                        meta-model may lean on a base model or ignore it, but never bet
                        AGAINST it
    """

    def __init__(self, positive: bool = True, with_raw: bool = False, alpha: float = 1.0):
        self.positive = positive
        self.with_raw = with_raw
        self.alpha = alpha

    def _table(self, preds: list[np.ndarray], raw: np.ndarray | None) -> np.ndarray:
        """The columns: the logits of the base predictions, then the raw input if asked."""
        columns = [logit(p) for p in preds]
        if self.with_raw:
            columns.append(np.nan_to_num(raw, nan=self.raw_median))
        return np.column_stack(columns)

    def fit(self, preds: list[np.ndarray], labels: np.ndarray, raw=None) -> "MetaModel":
        """Learn the scaling and the weights from the base predictions and the labels."""
        if self.with_raw:
            self.raw_median = float(np.nanmedian(raw))  # fills a missing raw value later
        table = self._table(preds, raw)
        self.scale = StandardScaler().fit(table)
        X, y = self.scale.transform(table), np.asarray(labels, dtype=float)
        d = X.shape[1]

        def loss_and_slope(w):
            # w[:d] are the weights, w[d] the intercept; p = sigmoid(X w + intercept)
            p = 1 / (1 + np.exp(-(X @ w[:d] + w[d])))
            p = np.clip(p, 1e-12, 1 - 1e-12)
            loss = -np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
            loss += 0.5 * self.alpha * np.sum(w[:d] ** 2)
            g = p - y  # the slope of the log loss along each row's raw score
            return loss, np.concatenate([X.T @ g + self.alpha * w[:d], [g.sum()]])

        # the limits: >= 0 for the columns of the base models; the raw input (if any) and
        # the intercept stay free, because a raw input may push either way
        n_bases = d - 1 if self.with_raw else d
        free = [(None, None)] * (d - n_bases + 1)
        limits = [(0.0, None)] * n_bases + free if self.positive else None
        found = minimize(
            loss_and_slope, np.zeros(d + 1), jac=True, method="L-BFGS-B", bounds=limits
        )
        self.coef, self.intercept = found.x[:d], found.x[d]
        return self

    def predict(self, preds: list[np.ndarray], raw=None) -> np.ndarray:
        """The meta-model's chance of late for rows with these base predictions."""
        X = self.scale.transform(self._table(preds, raw))
        return 1 / (1 + np.exp(-(X @ self.coef + self.intercept)))

    @property
    def weights(self) -> np.ndarray:
        """The meta-model's weight on each (scaled) column."""
        return self.coef


def inner_blocks_of(test_block: tuple, block_list: list) -> list:
    """The blocks the meta-model may learn from: up to INNER_BLOCKS blocks right before."""
    position = block_list.index(test_block)
    return block_list[max(0, position - INNER_BLOCKS) : position]
