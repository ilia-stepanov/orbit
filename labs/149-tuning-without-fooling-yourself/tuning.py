"""Shared pieces of the lab 'Tuning without fooling yourself': the search space, the objective
on the rolling backtest, and the record of every trial in MLflow.

This file is not run on its own: four_ways.py, overfit_validation.py, nested.py and exam.py
import it. It reads nothing from the database itself.

What it holds:
    1. The search space: seven settings of LightGBM, each with the range a search may try,
       and the grid of 60 points for grid search.
    2. lightgbm_params(): from the values a search picked to the settings LightGBM reads.
    3. Backtest: the folds of the rolling backtest of 'XGBoost, LightGBM and CatBoost'
       (labs/147-.../common.py), cut once, and run(): score one choice of settings on some
       of them, fold by fold, with the same early stopping as that page. It can report the
       running score to Optuna after each fold, so that successive halving can stop a bad
       trial early, and it counts every fold it trains (the budget).
    4. TrialLog: writes every trial to the MLflow tracking server of 'Track every
       experiment', as a child run under one parent run per search.

Words used below:
    hyperparameter  a setting of a model that you choose before training (the number of
                    leaves, the learning rate), as opposed to the parameters the training
                    finds by itself (the questions and the leaf values of the trees)
    trial           one try of a search: one choice of settings, scored on the backtest
    search space    the settings a search may change, and the range of each
    log scale       a range read by ratios, not by steps: 0.01 to 0.3 on a log scale gives
                    as many tries between 0.01 and 0.03 as between 0.1 and 0.3
    fold            one block of three months of the backtest: train before it, test on it
    fold-fit        training and scoring one choice of settings on one fold: the unit of the
                    budget (a full trial costs four)
    objective       the number a search tries to make as good as possible: here the mean AUC
                    over the folds
    AUC             the chance that a random late order gets a higher score than a random
                    on-time order (0.5 = a coin), 'ROC-AUC by hand'
    Optuna          a Python library for hyperparameter search (Akiba et al., KDD 2019); a
                    study is one search, a sampler decides which settings to try next, a
                    pruner decides whether to stop a trial halfway
    MLflow          the tracking server of 'Track every experiment': it keeps every run with
                    its settings (params), scores (metrics) and labels (tags)
"""

import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import optuna
import pandas as pd

LAB_147 = Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"
sys.path.insert(0, str(LAB_147))  # so that `import common` finds 147's shared pieces

from common import FOLD_NAMES, FOLDS, Recipe, blocks, fit_predict, scores

from orbit.models.delivery.data import LABEL

# Where the scripts of this lab keep their summaries (data/ is git-ignored), so that exam.py
# can read what four_ways.py and nested.py found without running them again.
OUT = Path(__file__).resolve().parents[2] / "data" / "labs" / "149-tuning"
EXPERIMENT = "late-delivery-tuning"  # the MLflow experiment of every trial of this lab
TRIALS = 60  # the budget of grid search, random search and Bayesian optimization
BUDGET = TRIALS * len(FOLDS)  # the same budget counted in fold-fits: 240

# --- 1. The search space ---------------------------------------------------------------------

# The recipe of the product's challenger (src/orbit/models/delivery/boosted.py), from the
# settings study of 'XGBoost, LightGBM and CatBoost': the point every search is compared with.
CHALLENGER = {"learning_rate": 0.05, "num_leaves": 15, "min_child_samples": 1000}


def suggest(trial: optuna.Trial) -> dict:
    """Ask the trial for one value of each of the seven settings; returns them as a dict.

    The sampler behind the trial decides the values: at random (RandomSampler), from what
    earlier trials found (TPESampler), or the next point of a grid. log=True means the range
    is read on a log scale. The number of trees is not here: early stopping chooses it in
    every fold, on the three months before the fold's block.
    """
    return {
        # each tree adds this share of its own answer (LightGBM's default is 0.1)
        "learning_rate": trial.suggest_float("learning_rate", 0.01, 0.3, log=True),
        # the most leaves a tree may have (default 31)
        "num_leaves": trial.suggest_int("num_leaves", 3, 255, log=True),
        # the fewest training orders a leaf may hold (default 20)
        "min_child_samples": trial.suggest_int("min_child_samples", 5, 5000, log=True),
        # the lambda of the leaf formula: shrinks every leaf's value (default 0)
        "reg_lambda": trial.suggest_float("reg_lambda", 1e-3, 1e3, log=True),
        # the share of training orders each tree sees, drawn anew for every tree (default 1)
        "subsample": trial.suggest_float("subsample", 0.3, 1.0),
        # the share of the three inputs each tree may ask about (default 1)
        "colsample_bytree": trial.suggest_float("colsample_bytree", 0.3, 1.0),
        # how many bins the histogram of each input has (default 255)
        "max_bin": trial.suggest_int("max_bin", 15, 1023, log=True),
    }


# Grid search: 4 x 5 x 3 = 60 points over the three settings a person would pick first; the
# other four keep LightGBM's defaults. The grid holds the challenger's recipe (15, 1000, 0.05).
GRID = {
    "num_leaves": [7, 15, 31, 63],
    "min_child_samples": [20, 100, 300, 1000, 3000],
    "learning_rate": [0.02, 0.05, 0.1],
}


def suggest_grid(trial: optuna.Trial) -> dict:
    """The grid's version of suggest(): GridSampler hands out the 60 points one by one."""
    return {name: trial.suggest_categorical(name, values) for name, values in GRID.items()}


# --- 2. From the values of a search to LightGBM's settings -----------------------------------


def lightgbm_params(values: dict) -> dict:
    """The settings LightGBM reads, from the values a search picked.

    LightGBM samples rows only if subsample_freq > 0 (how often, in trees, it draws a new
    sample); with subsample below 1 we set it to 1, a new sample for every tree. The values
    are rounded to six significant digits so that a setting reads the same on the page, in
    MLflow and in LightGBM.
    """
    params = {k: (float(f"{v:.6g}") if isinstance(v, float) else v) for k, v in values.items()}
    if params.get("subsample", 1.0) < 1.0:
        params["subsample_freq"] = 1
    return params


# --- 3. The backtest -------------------------------------------------------------------------


@dataclass
class Backtest:
    """The orders cut into the folds of the backtest once, and a counter of fold-fits.

    folds   [(name, training orders, test orders, test labels)], oldest first
    fits    how many fold-fits run() has done since the counter was last set to 0
    """

    folds: list = field(default_factory=list)
    fits: int = 0

    @classmethod
    def cut(cls, orders: pd.DataFrame, periods: list = FOLDS, names: list = FOLD_NAMES):
        """Cut the orders into the folds `periods` ([(first day, first day after)])."""
        folds = []
        for name, (start, end) in zip(names, periods, strict=True):
            train, test = blocks(orders, start, end)
            folds.append((name, train, test, test[LABEL].to_numpy().astype(int)))
        return cls(folds)

    def subset(self, names: list[str]) -> "Backtest":
        """The same backtest with only some folds (by name), sharing the cut orders."""
        return Backtest([f for f in self.folds if f[0] in names])

    def run(self, values: dict, trial: optuna.Trial | None = None, keep: bool = False) -> dict:
        """Score one choice of settings on the folds, oldest first.

        In:  values  the settings a search picked (see suggest())
             trial   if given, the running mean AUC is reported to it after each fold, and
                     the trial is stopped (optuna.TrialPruned) when its pruner says so
             keep    also return each fold's chances of late (for overfit_validation.py)
        Out: {"folds": [scores of each fold], "auc": mean AUC, "logloss": mean log loss,
              "leo": mean of Leo's list (fair count), "p": [chances] if keep}

        Each fold is 147's procedure: early stopping on the three months before the block
        chooses the number of trees, then LightGBM is trained again on all the orders before
        the block and scores the block.
        """
        recipe = Recipe("lightgbm", lightgbm_params(values), early=True)
        found, chances = [], []
        for step, (_, train, test, y) in enumerate(self.folds, start=1):
            p, n_trees = fit_predict(recipe, train, test)
            self.fits += 1
            s = scores(y, p)
            s["trees"] = n_trees
            found.append(s)
            if keep:
                chances.append(p.astype(np.float32))
            if trial is not None:
                running = float(np.mean([f["auc"] for f in found]))
                trial.report(running, step)  # step = how many folds are done
                trial.set_user_attr("fold_aucs", [round(f["auc"], 6) for f in found])
                if trial.should_prune():
                    raise optuna.TrialPruned()
        result = {
            "folds": found,
            "auc": float(np.mean([f["auc"] for f in found])),
            "logloss": float(np.mean([f["logloss"] for f in found])),
            "leo": float(np.mean([f["leo"] for f in found])),
        }
        if keep:
            result["p"] = chances
        return result


# --- 4. Every trial in MLflow ----------------------------------------------------------------


class TrialLog:
    """Write every trial of a search to MLflow, if a tracking server is named.

    One parent run per search (its name says the method and the seed); every trial becomes a
    child run under it with its settings (params), its scores (metrics: the AUC of each fold
    it finished, the mean AUC, log loss, Leo's list) and its state (complete or pruned). With
    MLFLOW_TRACKING_URI unset, nothing is written and the scripts still print everything.
    """

    def __init__(self, method: str, seed: int | None, tags: dict | None = None):
        self.mlflow = None
        if not os.environ.get("MLFLOW_TRACKING_URI"):
            return
        os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")  # quiet the import note
        os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")
        import mlflow  # imported only when a server is named

        self.mlflow = mlflow
        mlflow.set_experiment(EXPERIMENT)  # created the first time
        name = method if seed is None else f"{method}, seed {seed}"
        self.parent = mlflow.start_run(run_name=name)
        mlflow.set_tags({"method": method, "seed": str(seed), **(tags or {})})

    def trial(self, study: optuna.Study, trial: optuna.trial.FrozenTrial) -> None:
        """Optuna calls this after every trial (a callback): one child run per trial."""
        if self.mlflow is None:
            return
        m = self.mlflow
        with m.start_run(run_name=f"trial {trial.number}", nested=True):
            m.log_params(trial.params)
            fold_aucs = trial.user_attrs.get("fold_aucs", [])
            metrics = {f"auc_fold_{i}": a for i, a in enumerate(fold_aucs, start=1)}
            metrics["folds_done"] = len(fold_aucs)
            metrics["seconds"] = trial.duration.total_seconds() if trial.duration else 0.0
            if trial.state == optuna.trial.TrialState.COMPLETE:
                metrics |= {
                    "mean_auc": trial.value,
                    "mean_logloss": trial.user_attrs["logloss"],
                    "mean_leo": trial.user_attrs["leo"],
                }
            m.log_metrics(metrics)
            m.set_tags({"state": trial.state.name.lower(), "trial": str(trial.number)})

    def finish(self, best: dict) -> None:
        """Write the best trial's settings and score on the parent run, and close it."""
        if self.mlflow is None:
            return
        self.mlflow.log_metrics({"best_mean_auc": best["auc"], "fold_fits": best["fits"]})
        self.mlflow.set_tags({f"best.{k}": str(v) for k, v in best["values"].items()})
        self.mlflow.end_run()


def objective(backtest: Backtest, pick=suggest):
    """The function Optuna maximizes: one trial = settings from `pick`, the mean backtest AUC.

    The mean log loss and Leo's list of the trial are kept as user attributes (notes Optuna
    stores with the trial), for MLflow and for the comparison of objectives.
    """

    def run_trial(trial: optuna.Trial) -> float:
        result = backtest.run(pick(trial), trial)
        trial.set_user_attr("logloss", result["logloss"])
        trial.set_user_attr("leo", result["leo"])
        return result["auc"]

    return run_trial


def seconds_of(study: optuna.Study) -> float:
    """The seconds the trials of a study took, added up (the time of the MLflow writes and of
    the sampler between trials is left out)."""
    return float(sum(t.duration.total_seconds() for t in study.trials if t.duration))


def clock() -> float:
    """A clock for durations, in seconds."""
    return time.perf_counter()
