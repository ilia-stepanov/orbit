"""Search too long on one validation block, and watch the winner look better than it is.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/overfit_validation.py

It takes about five minutes (LightGBM with 8 threads). It reads the shop's database once
(only reads), never opens the exam, and records nothing in MLflow (400 trials of a
demonstration would only crowd the experiment).

What the script does:
    1. Loads the orders and draws 400 random settings from the search space of tuning.py
       (Optuna's RandomSampler, seed 100: other draws than four_ways.py's).
    2. Trains each setting twice with 147's procedure: before December 2017 (scored on
       December 2017 to February 2018) and before March 2018 (scored on March to May 2018).
       It keeps every chance of late, so that it can score any part of a block later.
    3. Experiment A, the pure winner's curse: the March-May orders are split at random into
       two halves of the same months. Half A plays the validation set, half B the fresh one.
       For n = 1, 2, 5, ... 400 trials: pick n of the 400 at random, keep the one with the
       best AUC on half A (the winner), and look at its AUC on half B. Repeated 2,000 times
       per n and over 20 different random halvings, the averages show how far the winner's
       validation score runs ahead of its score on fresh orders as n grows.
    4. Experiment B, the same with time: validation = December to February, fresh = March
       to May (the next block, as in real life: you choose on the past and live in the next
       months).
    5. The size of the noise: how much the AUC of one setting differs between the two random
       halves, and the expected best of n draws of pure noise, for the formula on the page.

Words used below:
    trial            one setting of LightGBM, scored on the blocks
    winner           the trial with the best validation score among the n tried
    validation set   the orders used to choose the winner
    fresh orders     orders the choice never saw: they say what the winner is really worth
    winner's curse   the winner of many noisy scores is, on average, worse than its score:
                     it won partly because its noise was lucky
    gap              validation score of the winner minus its fresh score
"""

import sys
from pathlib import Path

import numpy as np
import optuna

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import tuning` works

from tuning import Backtest, suggest

from orbit.models.delivery.train import load_examples
from scratch.metrics.roc import roc_auc_by_ranks

N_TRIALS = 400
SIZES = (1, 2, 5, 10, 20, 50, 100, 200, 400)  # how many trials the search tries
DRAWS = 2_000  # random subsets of n trials per size, to average the luck of which n
HALVINGS = 20  # different random halvings of March-May for experiment A
SEED = 100


def winner_curve(val: np.ndarray, fresh: np.ndarray, rng: np.random.Generator) -> list[tuple]:
    """For each n in SIZES: the mean validation and fresh score of the winner of n trials.

    In:  val[i], fresh[i]: the validation and the fresh AUC of trial i; a random generator.
    Out: [(n, mean validation AUC of the winner, mean fresh AUC of the winner)], averaged
         over DRAWS random subsets of n trials (the subsets are drawn without replacement).
    """
    rows = []
    for n in SIZES:
        v, f = [], []
        for _ in range(DRAWS if n < len(val) else 1):
            pick = rng.choice(len(val), size=n, replace=False)
            best = pick[np.argmax(val[pick])]  # the winner: best on validation
            v.append(val[best])
            f.append(fresh[best])
        rows.append((n, float(np.mean(v)), float(np.mean(f))))
    return rows


def show(rows: list[tuple], base_gap: float) -> None:
    """Print one curve: n, the winner's validation and fresh AUC, the gap and its excess."""
    print(f"   {'trials':>6}  {'validation':>10}  {'fresh':>8}  {'gap':>7}  {'gap beyond n=1':>14}")
    for n, v, f in rows:
        print(f"   {n:6d}  {v:10.4f}  {f:8.4f}  {v - f:+7.4f}  {v - f - base_gap:+14.4f}")


def main() -> None:
    optuna.logging.set_verbosity(optuna.logging.WARNING)
    print("1. The orders and 400 random settings")
    orders = load_examples()  # one query; only reads
    backtest = Backtest.cut(orders).subset(["Dec 2017-Feb 2018", "Mar-May 2018"])
    sampler = optuna.samplers.RandomSampler(seed=SEED)
    study = optuna.create_study(direction="maximize", sampler=sampler)

    print("2. Each setting trained before December 2017 and before March 2018")
    dec_feb, mar_may = [], []
    for i in range(N_TRIALS):
        trial = study.ask()  # a new trial; the sampler draws its settings in suggest()
        result = backtest.run(suggest(trial), keep=True)
        study.tell(trial, result["auc"])
        dec_feb.append(result["folds"][0]["auc"])
        mar_may.append(result["p"][1])  # every chance of late of March-May, kept for step 3
        if (i + 1) % 100 == 0:
            print(f"   {i + 1} settings done", flush=True)
    y_dec = backtest.folds[0][3]
    y_mar = backtest.folds[1][3]
    print(f"   December-February: {len(y_dec):,} orders, {y_dec.sum():,} late")
    print(f"   March-May:         {len(y_mar):,} orders, {y_mar.sum():,} late")
    chances = np.vstack(mar_may)  # one row per trial, one column per March-May order

    print("\n3. Experiment A: two random halves of March-May (same months, pure luck)")
    rng = np.random.default_rng(SEED)
    curves, half_gaps = [], []
    for _ in range(HALVINGS):
        in_a = rng.permutation(len(y_mar)) < len(y_mar) // 2  # True for half A
        val = np.array([roc_auc_by_ranks(y_mar[in_a], p[in_a]) for p in chances])
        fresh = np.array([roc_auc_by_ranks(y_mar[~in_a], p[~in_a]) for p in chances])
        half_gaps.append(val - fresh)
        curves.append(winner_curve(val, fresh, rng))
    rows = [
        (n, float(np.mean([c[i][1] for c in curves])), float(np.mean([c[i][2] for c in curves])))
        for i, n in enumerate(SIZES)
    ]
    print(
        f"   halves of {in_a.sum():,} and {(~in_a).sum():,} orders; means over {HALVINGS} halvings"
    )
    show(rows, rows[0][1] - rows[0][2])

    print("\n4. Experiment B: validation December-February, fresh March-May (the next block)")
    val = np.array(dec_feb)
    fresh = np.array([roc_auc_by_ranks(y_mar, p) for p in chances])
    rows_b = winner_curve(val, fresh, rng)
    show(rows_b, rows_b[0][1] - rows_b[0][2])
    corr = np.corrcoef(val, fresh)[0, 1]
    print(f"   correlation of the two blocks' AUC over the 400 settings: {corr:.3f}")
    print(
        f"   best of 400 on March-May itself: {fresh.max():.4f}; mean of all 400: {fresh.mean():.4f}"
    )

    print("\n5. The size of the noise")
    sd_one = float(np.std(np.concatenate(half_gaps)) / np.sqrt(2))
    print(f"   one setting's AUC on a random half moves by about {sd_one:.4f} (standard deviation)")
    spread = float(np.std(val))
    print(
        f"   the 400 settings' AUC on December-February spread by {spread:.4f} (standard deviation)"
    )
    noise = np.random.default_rng(0).standard_normal((20_000, max(SIZES)))
    for n in (1, 5, 20, 60, 400):
        print(
            f"   best of {n:3d} draws of pure noise: on average {noise[:, :n].max(axis=1).mean():.2f} sd above 0"
        )


if __name__ == "__main__":
    main()
