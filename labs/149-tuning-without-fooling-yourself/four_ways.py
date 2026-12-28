"""Tune the LightGBM challenger four ways with the same budget, and record every trial.

Run (from the project folder, ~/orbit), with the database container running and, to record
the trials, the MLflow tracking server of 'Track every experiment' (see the page):

    export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/four_ways.py

It takes about 25 minutes on our server (LightGBM with 8 threads, one trial after another).
It reads the shop's database once (only reads) and never opens the exam. Without
MLFLOW_TRACKING_URI it prints the same numbers and records nothing.

What the script does:
    1. Loads the delivered orders and cuts them into the four folds of the rolling backtest
       of 'XGBoost, LightGBM and CatBoost' (train before each block of three months, test on
       the block; June 2017 to May 2018).
    2. Scores the product's challenger (boosted.py's recipe) the same way: the point to beat.
    3. Runs five searches, each with the same budget of 240 fold-fits (60 full trials of four
       folds), each three times with the seeds 0, 1 and 2:
         a. grid search: the 60 points of tuning.GRID (three settings, the others default)
         b. random search: 60 trials, every setting of the seven drawn at random
         c. Bayesian optimization: 60 trials of Optuna's TPESampler with its defaults (the
            first 10 trials at random, then it proposes where the good trials were)
         d. successive halving: random settings, Optuna's SuccessiveHalvingPruner with
            min_resource=1 and reduction_factor=2 (a trial goes on after 1 fold, and again
            after 2, only if it is in the better half of the trials that got that far); as
            many trials as fit into 240 fold-fits
         e. Hyperband: the same with Optuna's HyperbandPruner (several brackets of successive
            halving that start at different numbers of folds)
       Every trial goes to MLflow (experiment late-delivery-tuning, one parent run per search).
    4. Prints, for every search, the best mean AUC after 40, 80, 120 and 240 fold-fits (the
       median of the three seeds), the number of trials, and the seconds the trials took.
    5. Prints the best settings of each search (seed 0) and their AUC fold by fold.
    6. Checks the bet of successive halving: across the 180 random trials, does the AUC after
       one fold (or two) put the trials in the same order as the mean of all four?
       (Spearman's rank correlation: 1 = the same order, 0 = no relation.)
    7. Asks which settings mattered, across the 180 random trials: fANOVA (a forest fit to
       the trials' scores, which splits the spread of the scores into a share per setting;
       Hutter, Hoos and Leyton-Brown, ICML 2014). Optuna 5.1's default evaluator is another
       one (PED-ANOVA), so the script names FanovaImportanceEvaluator itself.
    8. Compares two objectives: the best trial of Bayesian optimization (seed 0) by mean AUC
       and by mean log loss.
    9. Writes the summary to data/labs/149-tuning/four_ways.json. THE CANDIDATE for the exam
       is fixed here, before the exam: the best trial of Bayesian optimization with seed 0
       (the procedure that nested.py measures honestly).

Words used below: see tuning.py. "Best so far" after n fold-fits is the highest mean AUC of
the complete trials finished within the first n fold-fits.
"""

import json
import statistics
from dataclasses import dataclass

import numpy as np
import optuna
from scipy.stats import spearmanr
from tuning import (
    BUDGET,
    CHALLENGER,
    GRID,
    OUT,
    TRIALS,
    Backtest,
    TrialLog,
    lightgbm_params,
    objective,
    seconds_of,
    suggest,
    suggest_grid,
)

from orbit.models.delivery.train import load_examples

SEEDS = (0, 1, 2)
CHECKPOINTS = (40, 80, 120, 160, 240)  # fold-fits at which "best so far" is printed


@dataclass
class Search:
    """One way to search: how to make its study, which settings it picks, whether it prunes."""

    name: str
    sampler: object  # a function seed -> an Optuna sampler
    pick: object = suggest  # suggest (seven settings) or suggest_grid (the grid's three)
    pruner: object = None  # a function -> an Optuna pruner, or None (every trial runs 4 folds)


SEARCHES = [
    Search("grid", lambda seed: optuna.samplers.GridSampler(GRID, seed=seed), suggest_grid),
    Search("random", lambda seed: optuna.samplers.RandomSampler(seed=seed)),
    # TPE with Optuna 5.1's defaults: n_startup_trials=10 random trials first, then for every
    # new trial it splits the finished trials into the good and the rest and proposes the
    # settings most likely under "good" and least under "rest"; multivariate=None means
    # "True" for one objective: the seven settings are proposed together, not one by one.
    Search("bayesian (TPE)", lambda seed: optuna.samplers.TPESampler(seed=seed)),
    Search(
        "successive halving",
        lambda seed: optuna.samplers.RandomSampler(seed=seed),
        pruner=lambda: optuna.pruners.SuccessiveHalvingPruner(min_resource=1, reduction_factor=2),
    ),
    Search(
        "hyperband",
        lambda seed: optuna.samplers.RandomSampler(seed=seed),
        pruner=lambda: optuna.pruners.HyperbandPruner(
            min_resource=1, max_resource=4, reduction_factor=2
        ),
    ),
]


def run_search(search: Search, seed: int, backtest: Backtest) -> dict:
    """Run one search with one seed until it has spent the budget of fold-fits.

    Out: the study (Optuna's record of every trial), the fold-fits after each trial, the
         best trial's settings and AUC, the number of trials and the seconds they took.
    """
    study = optuna.create_study(
        direction="maximize",  # a higher mean AUC is better
        # a fixed name: HyperbandPruner puts each trial into a bracket from the study's name
        # and the trial's number, so a random name would make its runs differ every time
        study_name=f"{search.name}, seed {seed}",
        sampler=search.sampler(seed),
        pruner=search.pruner() if search.pruner else optuna.pruners.NopPruner(),
    )
    log = TrialLog(search.name, seed, {"budget_fold_fits": str(BUDGET)})
    backtest.fits = 0
    fits_after = []  # fold-fits used when each trial ended

    def after_trial(study: optuna.Study, trial: optuna.trial.FrozenTrial) -> None:
        """Called by Optuna after every trial: count, record, stop when the budget is spent."""
        fits_after.append(backtest.fits)
        log.trial(study, trial)
        if backtest.fits >= BUDGET:
            study.stop()

    # n_trials=None: the searches that prune run until after_trial stops them at the budget;
    # the others spend exactly 4 fold-fits per trial, so they stop after 60 trials.
    study.optimize(objective(backtest, search.pick), n_trials=None, callbacks=[after_trial])
    best = study.best_trial
    summary = {
        "values": lightgbm_params(best.params),
        "auc": best.value,
        "fits": backtest.fits,
        "trials": len(study.trials),
        "complete": sum(t.state == optuna.trial.TrialState.COMPLETE for t in study.trials),
        "seconds": seconds_of(study),
    }
    log.finish(summary)
    return {"study": study, "fits_after": fits_after, **summary}


def best_so_far(run: dict, budget: int) -> float:
    """The best mean AUC among the complete trials that ended within `budget` fold-fits."""
    values = [
        t.value
        for t, used in zip(run["study"].trials, run["fits_after"], strict=True)
        if used <= budget and t.state == optuna.trial.TrialState.COMPLETE
    ]
    return max(values) if values else float("nan")


def show_settings(values: dict) -> str:
    """The settings of a trial in one short line."""
    short = {
        "learning_rate": "rate",
        "num_leaves": "leaves",
        "min_child_samples": "min leaf",
        "reg_lambda": "lambda",
        "subsample": "rows",
        "colsample_bytree": "cols",
        "max_bin": "bins",
    }
    return ", ".join(
        f"{short.get(k, k)} {v:.3g}" if isinstance(v, float) else f"{short.get(k, k)} {v}"
        for k, v in values.items()
        if k != "subsample_freq"
    )


def main() -> None:
    optuna.logging.set_verbosity(optuna.logging.WARNING)  # Optuna prints a line per trial
    print("1. The orders and the folds")
    orders = load_examples()  # one query; only reads
    backtest = Backtest.cut(orders)
    print(f"   {len(orders):,} delivered orders; folds: {', '.join(f[0] for f in backtest.folds)}")
    print(f"   budget of every search: {BUDGET} fold-fits ({TRIALS} full trials of four folds)")

    print("\n2. The product's challenger (boosted.py's recipe), the point to beat")
    base = backtest.run(CHALLENGER)
    aucs = "  ".join(f"{f['auc']:.4f}" for f in base["folds"])
    print(f"   {show_settings(CHALLENGER)}: AUC {aucs}   mean {base['auc']:.4f}")

    print("\n3. Five searches, three seeds each (every trial recorded in MLflow if named)")
    runs = {}
    for search in SEARCHES:
        for seed in SEEDS:
            run = run_search(search, seed, backtest)
            runs[(search.name, seed)] = run
            print(
                f"   {search.name:<20} seed {seed}: best {run['auc']:.4f} after "
                f"{run['trials']} trials ({run['complete']} complete), {run['fits']} fold-fits, "
                f"{run['seconds']:.0f} s",
                flush=True,
            )

    # The summary is written at once, so that the candidate is fixed before anything else.
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {
        "challenger": {"values": CHALLENGER, "auc": base["auc"]},
        "searches": {
            f"{name}, seed {seed}": {k: run[k] for k in ("values", "auc", "fits", "trials")}
            for (name, seed), run in runs.items()
        },
        "candidate": runs[("bayesian (TPE)", 0)]["values"],
    }
    path = OUT / "four_ways.json"
    path.write_text(json.dumps(summary, indent=2))

    print("\n4. Best mean AUC so far, by fold-fits spent (median of the three seeds)")
    head = "  ".join(f"{c:>6}" for c in CHECKPOINTS)
    print(f"   {'search':<20} {head}   trials  seconds (median)")
    for search in SEARCHES:
        mine = [runs[(search.name, s)] for s in SEEDS]
        cells = "  ".join(
            f"{statistics.median(best_so_far(r, c) for r in mine):6.4f}" for c in CHECKPOINTS
        )
        trials = statistics.median(r["trials"] for r in mine)
        seconds = statistics.median(r["seconds"] for r in mine)
        print(f"   {search.name:<20} {cells}   {trials:6.0f}  {seconds:7.0f}")
    print(f"   (the challenger's recipe: {base['auc']:.4f})")
    print("   the best after 240 fold-fits, seed by seed (0 / 1 / 2):")
    for search in SEARCHES:
        finals = " / ".join(f"{runs[(search.name, s)]['auc']:.4f}" for s in SEEDS)
        print(f"   {search.name:<20} {finals}")

    print("\n5. The best settings of each search (seed 0), AUC fold by fold")
    for search in SEARCHES:
        run = runs[(search.name, 0)]
        again = backtest.run(run["values"])  # scored again, to show every fold
        aucs = "  ".join(f"{f['auc']:.4f}" for f in again["folds"])
        trees = "/".join(str(f["trees"]) for f in again["folds"])
        print(f"   {search.name:<20} {aucs}   mean {again['auc']:.4f}  trees {trees}")
        print(f"   {'':<20} {show_settings(run['values'])}")

    print("\n6. The bet of successive halving: does an early score order the trials like the full")
    random_trials = [
        t
        for s in SEEDS
        for t in runs[("random", s)]["study"].trials
        if t.state == optuna.trial.TrialState.COMPLETE
    ]
    folds = np.array([t.user_attrs["fold_aucs"] for t in random_trials])
    full = folds.mean(axis=1)
    for k in (1, 2, 3):
        rho = spearmanr(folds[:, :k].mean(axis=1), full).statistic
        print(f"   after {k} fold(s): Spearman {rho:.3f} with the mean of all four")
    top = np.argsort(-full)[:18]  # the best 10% of the 180 trials
    kept = np.argsort(-folds[:, 0])[: len(full) // 2]  # the half that survives fold 1
    print(
        f"   of the best 18 trials by the full mean, {len(set(top) & set(kept))} are in the"
        " better half after fold 1"
    )

    print("\n7. Which settings mattered (fANOVA importance over the 180 random trials)")
    pooled = optuna.create_study(direction="maximize")
    pooled.add_trials(random_trials)
    fanova = optuna.importance.FanovaImportanceEvaluator(seed=0)  # seed: the forest's draws
    for name, share in optuna.importance.get_param_importances(pooled, evaluator=fanova).items():
        print(f"   {name:<18} {share:6.1%}")

    print("\n8. Two objectives: the best trial of Bayesian optimization (seed 0) by each")
    tpe = runs[("bayesian (TPE)", 0)]["study"]
    complete = [t for t in tpe.trials if t.state == optuna.trial.TrialState.COMPLETE]
    by_auc = max(complete, key=lambda t: t.value)
    by_loss = min(complete, key=lambda t: t.user_attrs["logloss"])
    for name, t in (("by mean AUC", by_auc), ("by mean log loss", by_loss)):
        print(
            f"   {name:<17} trial {t.number:2d}: mean AUC {t.value:.4f}, mean log loss "
            f"{t.user_attrs['logloss']:.5f}, Leo (fair, mean) {t.user_attrs['leo']:.1f}"
        )

    print("\n9. The summary, and the candidate for the exam (fixed now)")
    tpe_best = runs[("bayesian (TPE)", 0)]
    print(
        f"   candidate = best trial of Bayesian optimization, seed 0: mean AUC {tpe_best['auc']:.4f}"
    )
    print(f"   {show_settings(summary['candidate'])}")
    print(f"   written to {path.relative_to(OUT.parents[2])}")


if __name__ == "__main__":
    main()
