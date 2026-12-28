"""Nested validation: measure the TUNING PROCEDURE honestly, on folds its search never saw.

Run (from the project folder, ~/orbit), with the database container running and, to record
the inner trials, the MLflow tracking server (see the page):

    export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/nested.py

It takes about 15 minutes (LightGBM with 8 threads). It reads the shop's database once (only
reads) and never opens the exam. Run four_ways.py first if you want step 4's comparison.

What the script does:
    1. Loads the orders and cuts the four folds of the backtest.
    2. The outer loop: the folds Sep-Nov 2017, Dec 2017-Feb 2018 and Mar-May 2018 in turn.
       (Jun-Aug 2017 cannot be an outer fold: before June 2017 there are about 11,000
       orders, too few for an inner search with early stopping.) For each outer fold:
         a. the inner search sees ONLY the folds before it (1, 2 and then 3 inner folds) and
            picks its best settings by their mean AUC there: grid search, random search and
            Bayesian optimization (TPE), 60 trials each, seed 0, as four_ways.py
         b. the winner is trained on every order before the outer block (147's procedure,
            early stopping included) and scored ONCE on the outer block
       The inner best score is what the search believed on the folds it saw; the outer score
       is what its winner was worth on a block it never saw. They are different months, so
       the outer score is compared with other models on the same outer blocks (step 3).
    3. The same outer folds for three models that were not tuned here: the course's
       logistic regression, LightGBM with its defaults (100 trees), and the challenger's
       recipe (boosted.py; careful: that recipe was chosen on 'XGBoost, LightGBM and
       CatBoost' while looking at these very folds, so its score here is optimistic too).
    4. The candidate of four_ways.py (the best of Bayesian optimization over all four folds)
       on the same three folds: chosen while looking at them, so optimistic.
    5. A paired bootstrap on the three outer blocks of (Bayesian procedure - challenger's
       recipe): 1,000 draws, each draws every block's orders again with replacement and
       averages the three differences of AUC.
    6. Writes the summary to data/labs/149-tuning/nested.json for exam.py.

Words used below: see tuning.py.
    outer fold     a block used only to score the winner of a search, never to choose it
    inner folds    the blocks before the outer fold, on which the search chooses
    nested         a search inside each outer fold: the score of the outer folds measures
                   "the procedure of tuning", not one lucky setting
"""

import json
import sys
from pathlib import Path

import numpy as np
import optuna

LAB_147 = Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"
sys.path.insert(0, str(LAB_147))  # so that `import common` finds 147's shared pieces

from common import Recipe, fit_predict, scores
from tuning import (
    CHALLENGER,
    GRID,
    OUT,
    TRIALS,
    Backtest,
    TrialLog,
    lightgbm_params,
    objective,
    suggest,
    suggest_grid,
)

from orbit.models.delivery.train import load_examples
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.roc import roc_auc_by_ranks

OUTER = ["Sep-Nov 2017", "Dec 2017-Feb 2018", "Mar-May 2018"]
METHODS = {
    "grid": (lambda: optuna.samplers.GridSampler(GRID, seed=0), suggest_grid),
    "random": (lambda: optuna.samplers.RandomSampler(seed=0), suggest),
    "bayesian (TPE)": (lambda: optuna.samplers.TPESampler(seed=0), suggest),
}


def inner_search(name: str, inner: Backtest, outer_name: str) -> optuna.Study:
    """Step 2a: one search of TRIALS trials on the inner folds; returns Optuna's study."""
    make_sampler, pick = METHODS[name]
    study = optuna.create_study(direction="maximize", sampler=make_sampler())
    log = TrialLog(f"nested {name}", 0, {"outer_fold": outer_name})
    study.optimize(objective(inner, pick), n_trials=TRIALS, callbacks=[log.trial])
    log.finish({"values": lightgbm_params(study.best_params), "auc": study.best_value, "fits": 0})
    return study


def fixed_models() -> dict:
    """Step 3: the models that were not tuned here, as 147's recipes."""
    return {
        "logistic regression (course)": Recipe("logistic"),
        "LightGBM defaults (100 trees)": Recipe("lightgbm", {}),
        "challenger's recipe (boosted.py)": Recipe("lightgbm", CHALLENGER, early=True),
    }


def paired_range(y_blocks: list, p_new: list, p_old: list, draws: int = 1000) -> tuple:
    """Step 5: the 95% range of the mean (over blocks) of AUC(new) - AUC(old), resampled.

    Each draw resamples every block's orders with replacement (the same rows for both
    models), computes the difference of AUC in each block and averages over the blocks.
    """
    rng = np.random.default_rng(0)
    found = []
    for _ in range(draws):
        diffs = []
        for y, a, b in zip(y_blocks, p_new, p_old, strict=True):
            rows = rng.integers(0, len(y), len(y))
            diffs.append(roc_auc_by_ranks(y[rows], a[rows]) - roc_auc_by_ranks(y[rows], b[rows]))
        found.append(np.mean(diffs))
    return percentile_interval(found)


def main() -> None:
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    print("1. The orders and the folds")
    orders = load_examples()  # one query; only reads
    backtest = Backtest.cut(orders)
    names = [f[0] for f in backtest.folds]
    print(f"   {len(orders):,} delivered orders; outer folds: {', '.join(OUTER)}")

    print("\n2. The outer loop: search on the folds before, score once on the outer fold")
    print(
        f"   {'search':<16} {'outer fold':<18} {'inner folds':>11}  {'inner best':>10}  {'outer':>7}"
    )
    nested = {m: {"inner": [], "outer": [], "p": [], "values": []} for m in METHODS}
    for outer_name in OUTER:
        inner = backtest.subset(names[: names.index(outer_name)])  # only the folds before
        outer = backtest.subset([outer_name])
        for method in METHODS:
            study = inner_search(method, inner, outer_name)
            values = lightgbm_params(study.best_params)
            result = outer.run(values, keep=True)  # trained before the block, scored on it
            row = nested[method]
            row["inner"].append(study.best_value)
            row["outer"].append(result["auc"])
            row["p"].append(result["p"][0])
            row["values"].append(values)
            print(
                f"   {method:<16} {outer_name:<18} {len(inner.folds):>11}  "
                f"{study.best_value:10.4f}  {result['auc']:7.4f}",
                flush=True,
            )
    # The inner and the outer columns are different months (the older folds are harder for
    # every model), so they are not compared with each other: the outer column is compared
    # with other models on the same outer folds (step 3).
    print("\n   mean over the three outer folds")
    for method, row in nested.items():
        print(
            f"   {method:<16} inner best {np.mean(row['inner']):.4f}   outer {np.mean(row['outer']):.4f}"
        )

    print("\n3. The same outer folds for models not tuned here")
    fixed = {}
    for name, recipe in fixed_models().items():
        aucs, kept = [], []
        for outer_name in OUTER:
            _, train, test, y = backtest.subset([outer_name]).folds[0]
            p, _ = fit_predict(recipe, train, test)
            aucs.append(scores(y, p)["auc"])
            kept.append(p)
        fixed[name] = {"outer": aucs, "p": kept}
        cells = "  ".join(f"{a:.4f}" for a in aucs)
        print(f"   {name:<34} {cells}   mean {np.mean(aucs):.4f}")
    for method, row in nested.items():
        cells = "  ".join(f"{a:.4f}" for a in row["outer"])
        print(f"   {'nested ' + method:<34} {cells}   mean {np.mean(row['outer']):.4f}")

    print("\n4. The candidate of four_ways.py on the same folds (chosen while seeing them)")
    path = OUT / "four_ways.json"
    candidate_auc = None
    if path.exists():
        values = json.loads(path.read_text())["candidate"]
        result = backtest.subset(OUTER).run(values)
        candidate_auc = result["auc"]
        cells = "  ".join(f"{f['auc']:.4f}" for f in result["folds"])
        print(f"   {'candidate (four_ways.py)':<34} {cells}   mean {candidate_auc:.4f}")
    else:
        print("   (run four_ways.py first)")

    print("\n5. Paired bootstrap on the outer blocks: nested Bayesian procedure - challenger")
    y_blocks = [backtest.subset([n]).folds[0][3] for n in OUTER]
    tpe, old = nested["bayesian (TPE)"], fixed["challenger's recipe (boosted.py)"]
    diff = np.mean(tpe["outer"]) - np.mean(old["outer"])
    low, high = paired_range(y_blocks, tpe["p"], old["p"])
    print(f"   mean difference {diff:+.4f}, 95% range {low:+.4f} to {high:+.4f}")

    OUT.mkdir(parents=True, exist_ok=True)
    summary = {
        "outer_folds": OUTER,
        "nested": {m: {k: r[k] for k in ("inner", "outer", "values")} for m, r in nested.items()},
        "fixed": {name: f["outer"] for name, f in fixed.items()},
        "candidate_on_outer": candidate_auc,
        "tpe_minus_challenger": {"mean": diff, "range": [low, high]},
    }
    (OUT / "nested.json").write_text(json.dumps(summary, indent=2))
    print(f"\n6. Written to {(OUT / 'nested.json').relative_to(OUT.parents[2])}")


if __name__ == "__main__":
    main()
