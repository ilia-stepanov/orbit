"""The models of the lab 'A model that must explain itself', built the same way for every script.

This file is not run on its own: scorecard_lab.py, reasons.py and fairness.py import it, so the
three scripts score exactly the same models (every random step has the seed 151, and LightGBM
runs with deterministic=True).

What it holds:
    1. prepare(): the clients with their six readable inputs, split into training, validation
       and the exam (credit_data.py).
    2. fit_scorecard(): the scorecard of scorecard.py, with one rule a scorecard builder
       applies: an input whose weight comes out with the wrong sign (after the other inputs it
       would GIVE points for more risk) is dropped and the card is fitted again.
    3. tune_lightgbm(): LightGBM tuned modestly on the validation clients: 12 settings (4 tree
       sizes × 3 leaf brakes), each trained with early stopping on validation; the setting
       with the best validation AUC wins. With `monotone` it adds LightGBM's monotone
       constraints.
    4. The money of a decision: PRICES (assumptions agreed with finance), the profit of
       approving the clients below a chance of bad, and the cut-off that maximizes it on
       validation.
    5. scores(): AUC, Gini, ECE and Brier score of one model on one set of clients.

Words used below:
    black box      a model whose decision a person cannot follow from its parts: here
                   LightGBM on the 19 raw columns about credit use, hundreds of trees
    monotone constraint   a promise built into LightGBM: as this input grows (the others held
                   fixed), the chance of bad may only rise (+1) or only fall (-1)
    early stopping stop adding trees when the validation score has not improved for 200 trees,
                   and keep the best number of trees
    cut-off        the chance of bad (or for the scorecard, the score) at which a loan is
                   refused: approve when p < cut-off
    approval rate  the share of applicants approved; bad rate: the share of bad clients among
                   the approved
    AUC, Gini      the chance that a random bad client gets a higher risk than a random good
                   one ('ROC-AUC by hand'); Gini = 2 × AUC − 1, the same number on a 0-to-1
                   scale where 0 is a coin
    ECE            expected calibration error on 10 bins with the same number of clients
                   ('Is 70% really 70%? Calibration')
    Brier score    the mean of (p − y)², lower is better
"""

import sys
from dataclasses import dataclass
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that the lab's files import

from credit_data import (
    DIRECTION,
    INPUTS,
    LABEL,
    RAW_INPUTS,
    SEED,
    add_inputs,
    load_clients,
    split_clients,
)
from scorecard import Scorecard

from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.calibration import brier_score, expected_calibration_error
from scratch.metrics.roc import roc_auc_by_ranks

THREADS = 8  # LightGBM's threads (n_jobs), said with every timing

# The 12 settings tried for every LightGBM model: tree size × leaf brake.
GRID = [(leaves, brake) for leaves in (7, 15, 31, 63) for brake in (20, 100, 400)]

# The prices of one loan, assumptions agreed with Sam (finance), in units of money per loan:
# a loan repaid earns its interest, GAIN; a loan not repaid loses part of what was lent, LOSS.
GAIN = 1.0
LOSS = 4.0
BREAK_EVEN = GAIN / (GAIN + LOSS)  # 0.2: approve when the chance of bad is below this


def prepare() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """The three parts of the clients (train, validation, exam) with the readable inputs."""
    return split_clients(add_inputs(load_clients()))


def fit_scorecard(train: pd.DataFrame, directions: dict = DIRECTION) -> tuple[Scorecard, list[str]]:
    """Fit the scorecard; drop any input whose weight has the wrong sign, and fit again.

    In:  the training clients; the expected direction of every input.
    Out: the fitted Scorecard and the list of dropped inputs. With WoE = ln(goods ÷ bads), a
         safer band has a higher WoE, so every weight of the model of "bad" must be below 0;
         a weight of 0 or above means the input says nothing more once the others are in, or
         says it the wrong way round.
    """
    dropped = []
    kept = dict(directions)
    while True:
        card = Scorecard().fit(train[list(kept)], train[LABEL], kept)
        wrong = [c for c, w in card.coef.items() if w >= 0]
        if not wrong:
            return card, dropped
        dropped += wrong
        kept = {c: d for c, d in kept.items() if c not in wrong}


def new_lightgbm(leaves: int, brake: int, monotone: list[int] | None = None, n_trees: int = 3000):
    """One LightGBM classifier with the lab's fixed settings.

    leaves       num_leaves, the most leaves of one tree
    brake        min_child_samples, the fewest training clients a leaf may hold
    monotone     monotone_constraints, one of +1, 0, -1 per input (None = no constraint)
    learning_rate 0.02, subsample 0.8 every round (subsample_freq=1), colsample_bytree 0.8:
                 each tree sees 80% of the clients and 80% of the inputs, drawn with the seed
    deterministic=True, force_row_wise=True: the same numbers on every run with the same threads
    """
    return lightgbm.LGBMClassifier(
        n_estimators=n_trees,
        learning_rate=0.02,
        num_leaves=leaves,
        min_child_samples=brake,
        subsample=0.8,
        subsample_freq=1,
        colsample_bytree=0.8,
        monotone_constraints=monotone,
        n_jobs=THREADS,
        random_state=SEED,
        deterministic=True,
        force_row_wise=True,
        verbose=-1,
    )


@dataclass
class Tuned:
    """A tuned LightGBM: the model, its inputs, its setting and the table of the 12 tries."""

    model: lightgbm.LGBMClassifier
    inputs: list[str]
    leaves: int
    brake: int
    trees: int
    tries: pd.DataFrame

    def probability_bad(self, X: pd.DataFrame) -> np.ndarray:
        """The chance of bad of every client, with the best number of trees."""
        return self.model.predict_proba(X[self.inputs])[:, 1]


def tune_lightgbm(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    inputs: list[str],
    monotone: list[int] | None = None,
    grid=GRID,
    n_trees: int = 3000,
) -> Tuned:
    """Try every setting of `grid` with early stopping on validation; keep the best AUC.

    In:  training and validation clients; the input columns; the monotone constraints or None;
         the list of (leaves, brake) settings; the most trees early stopping may reach.
    Out: a Tuned with the winning model (trained on the training clients only; its number of
         trees is the best round of early stopping) and the table of all tries.
    """
    rows, best = [], None
    for leaves, brake in grid:
        model = new_lightgbm(leaves, brake, monotone, n_trees)
        model.fit(
            train[inputs],
            train[LABEL],
            eval_X=validation[inputs],  # LightGBM 4.7's names for the early-stopping data
            eval_y=validation[LABEL],
            eval_metric="auc",
            callbacks=[lightgbm.early_stopping(200, verbose=False)],
        )
        p = model.predict_proba(validation[inputs])[:, 1]  # uses the best round
        auc = roc_auc_by_ranks(validation[LABEL], p)
        rows.append({"leaves": leaves, "brake": brake, "trees": model.best_iteration_, "AUC": auc})
        # ties keep the earlier (smaller) setting: strict ">"
        if best is None or auc > best[0]:
            best = (auc, model, leaves, brake)
    _, model, leaves, brake = best
    return Tuned(model, list(inputs), leaves, brake, model.best_iteration_, pd.DataFrame(rows))


def black_box(train, validation) -> Tuned:
    """LightGBM on the 19 raw columns about credit use, tuned on validation, no constraint."""
    return tune_lightgbm(train, validation, RAW_INPUTS)


def monotone_lightgbm(train, validation, inputs=INPUTS) -> Tuned:
    """LightGBM on the readable inputs, every one constrained in its expected direction."""
    return tune_lightgbm(train, validation, list(inputs), [DIRECTION[c] for c in inputs])


def profit(p_bad, bad, cutoff: float) -> dict:
    """The money of one rule, "approve when the chance of bad is below `cutoff`".

    In:  the chances of bad; the true labels (1 = bad); the cut-off.
    Out: approval rate, bad rate among the approved, and profit per applicant
         = (GAIN × goods approved − LOSS × bads approved) ÷ applicants.
    Example: 100 applicants, 70 approved of whom 7 bad: approval 0.70, bad rate 0.10,
             profit (63 × 1 − 7 × 4) ÷ 100 = 0.35 per applicant.
    """
    p, y = np.asarray(p_bad), np.asarray(bad)
    approved = p < cutoff
    n_bad = int(y[approved].sum())
    n_good = int(approved.sum()) - n_bad
    return {
        "approval": approved.mean(),
        "bad_rate": n_bad / max(int(approved.sum()), 1),
        "profit": (GAIN * n_good - LOSS * n_bad) / len(y),
    }


def best_cutoff(p_bad, bad) -> float:
    """The cut-off with the highest profit per applicant on these clients (use validation).

    Every distinct chance is tried as a cut-off (approve below it); with ties, the first
    (lowest) best cut-off wins.
    """
    p, y = np.asarray(p_bad), np.asarray(bad)
    candidates = np.unique(p)
    order = np.argsort(p, kind="stable")
    # profit of approving the k least risky clients, for every k, in one pass
    gains = np.where(y[order] == 1, -LOSS, GAIN)
    cumulative = np.concatenate([[0.0], np.cumsum(gains)])
    # approving everything below candidate c = the first searchsorted(p_sorted, c) clients
    k = np.searchsorted(p[order], candidates, side="left")
    return float(candidates[int(np.argmax(cumulative[k]))])


def scores(bad, p_bad) -> dict:
    """AUC, Gini, ECE (10 bins of equal size) and Brier score of one model."""
    auc = roc_auc_by_ranks(bad, p_bad)
    return {
        "AUC": auc,
        "Gini": 2 * auc - 1,
        "ECE": expected_calibration_error(bad, p_bad, n_bins=10, strategy="quantile"),
        "Brier": brier_score(bad, p_bad),
        "mean p": float(np.mean(p_bad)),
    }


def bootstrap_aucs(bad, chances: dict, draws: int = 1000, seed: int = 0) -> dict:
    """The AUC of several models on the same bootstrap draws of the clients.

    In:  the labels; {model name: chances of bad}; the number of draws; the seed.
    Out: {model name: array of `draws` AUCs}. Every draw picks n clients from the n at random
         with replacement and scores EVERY model on the same draw, so differences between two
         models are paired ('Is the difference real?').
    """
    y = np.asarray(bad)
    rng = np.random.default_rng(seed)
    out = {name: [] for name in chances}
    for _ in range(draws):
        rows = rng.integers(0, len(y), size=len(y))
        for name, p in chances.items():
            out[name].append(roc_auc_by_ranks(y[rows], np.asarray(p)[rows]))
    return {name: np.asarray(v) for name, v in out.items()}


def interval(values) -> tuple[float, float]:
    """The middle 95% of bootstrap values (2.5th and 97.5th percentiles)."""
    return percentile_interval(values, 0.95)


def refit_fixed(tuned: Tuned, train: pd.DataFrame, rows=None, seed: int = SEED):
    """Train the tuned setting again with exactly its number of trees (no early stopping).

    In:  a Tuned; the training clients; optional row positions (a bootstrap sample); a seed.
    Out: a fitted LGBMClassifier. With rows=None and the lab's seed, it is the tuned model
         itself, tree for tree (the same data, settings and seed), but without the extra
         trees early stopping grew past the best round: SHAP tools then read exactly the
         trees that score.
    """
    monotone = tuned.model.get_params()["monotone_constraints"]
    model = new_lightgbm(tuned.leaves, tuned.brake, monotone, n_trees=tuned.trees)
    model.set_params(random_state=seed)
    data = train if rows is None else train.iloc[rows]
    model.fit(data[tuned.inputs], data[LABEL])
    return model
