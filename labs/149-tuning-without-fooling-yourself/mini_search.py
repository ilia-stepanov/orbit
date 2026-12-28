"""Your own search in fifteen lines: Bayesian optimization with successive halving.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/mini_search.py

It takes about 20 seconds. It reads the shop's database once (only reads), records nothing
and never opens the exam.

What the script does:
    1. Cuts the orders into the four folds of the rolling backtest (tuning.Backtest).
    2. Makes an Optuna study that maximizes the mean AUC, with the TPE sampler (Bayesian
       optimization: it proposes settings where the good trials were) and the successive
       halving pruner (a trial goes on after 1 fold, and after 2, only if it is in the
       better half of the trials that got that far).
    3. Runs 20 trials of the seven settings of tuning.suggest() and prints how many were
       stopped early, how many fold-fits they cost, and the best settings.

Words used below: see tuning.py. A study is one search; a sampler chooses the settings of the
next trial; a pruner stops a trial halfway.
"""

import optuna
from tuning import Backtest, objective

from orbit.models.delivery.train import load_examples

optuna.logging.set_verbosity(optuna.logging.WARNING)  # Optuna prints a line per trial otherwise
backtest = Backtest.cut(load_examples())  # the four folds, cut once
study = optuna.create_study(
    direction="maximize",  # a higher mean AUC is better
    sampler=optuna.samplers.TPESampler(seed=0),  # Bayesian optimization, Optuna's defaults
    pruner=optuna.pruners.SuccessiveHalvingPruner(min_resource=1, reduction_factor=2),
)
study.optimize(objective(backtest), n_trials=20)  # each trial reports after every fold
done = [t for t in study.trials if t.state.name == "COMPLETE"]  # the others were pruned
print(f"{len(done)} complete, {len(study.trials) - len(done)} pruned, {backtest.fits} fold-fits")
print(f"best mean AUC {study.best_value:.4f} in trial {study.best_trial.number}")
print({k: round(v, 3) if isinstance(v, float) else v for k, v in study.best_params.items()})
