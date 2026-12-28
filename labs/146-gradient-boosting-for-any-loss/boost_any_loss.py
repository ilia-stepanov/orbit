"""Gradient boosting for any loss. The boosting of 'Boosting on stumps' learns probabilities
with the log loss; then row sampling, early stopping, a race against the forest of 'A forest
of random trees' (accuracy, calibration, speed), how each of the two fails, a check against
scikit-learn, and the summer exam once.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/boost_any_loss.py

It takes about seventeen minutes on our server and uses up to 16 processes at once (JOBS below;
the server has 80 processors, shared). Parts 0 and 5c need no database; the other parts read
the shop's database (only read: nothing is written). No graphics card. OPENBLAS_NUM_THREADS=1
and OMP_NUM_THREADS=1 keep NumPy and scikit-learn on one thread per process, so the timings
say how many processes or threads were used. Every random draw has a seed: two runs print
the same numbers, except the timings.

It uses the finished code, src/scratch/tree/boosting.py and forest.py, not your gym task.

The three periods (the honest setup of 'Track every experiment'):
    fit         orders bought before 1 March 2018 (57,317): every model learns from these
    validation  orders of March to May 2018 (20,550): every choice is made here
    exam        orders of June to August 2018 (18,603): opened ONCE, in part 7, for the
                models chosen on validation, retrained on all orders before 1 June 2018

What the script does:
    0. Six made-up orders, one round of boosting with the log loss written out: the start
       (the log-odds of the share late), the probabilities, the pseudo-residuals y - p, the
       stump, its leaves as means and as Newton steps, the new probabilities; then
       scikit-learn's GradientBoostingClassifier on the same six orders.
    1. The late label with the log loss: max_depth 1 to 6 times min_samples_leaf 1, 200 and
       1,000, learning rate 0.1, up to 500 trees each; the validation log loss and AUC by
       stage. Chosen: the lowest validation log loss (the loss the model is trained on, a
       score that sees both the ranking and the calibration).
    2. Row sampling: the chosen settings with subsample 1.0, 0.8, 0.5 and 0.2, three seeds
       each: the best validation log loss and AUC, and the time per tree.
    3. Early stopping on the validation months: n_iter_no_change 5, 10, 20 and 50, tol 1e-4
       and 0: where it stops against the bottom of the staged curve.
    4. Boosting against the forest of 'A forest of random trees' (and the course's logistic
       regression) on validation: AUC, Leo's list (fair count), ECE, Brier score, log loss;
       paired bootstrap ranges; the time to fit and to predict.
    5. How each one fails: (a) boosting as trees are added, with the chosen settings and with
       deep trees and a large step; (b) the forest as trees are added; (c) bias and variance
       measured on made-up data where the truth is known, for one tree, two forests and
       boosting with 10 to 2,000 trees.
    6. Against scikit-learn: GradientBoostingClassifier with the same settings (the largest
       difference of the probabilities), HistGradientBoostingClassifier, and the speed of the
       three, one thread, medians of 3 runs.
    7. The exam, once: the chosen boosting, the chosen forest and the course's model,
       retrained on every order before June 2018.

Words used below:
    log loss       the punishment of a probability p for a label y: -ln p if late, -ln(1 - p)
                   if on time, averaged over the orders (natural logarithm; lower is better)
    pseudo-residual  the negative gradient of the loss at one order; y - p for the log loss
    Newton step    a leaf value from the slope and the curvature of the loss:
                   sum(y - p) / sum(p (1 - p)) over the leaf's orders
    subsample      the share of the orders each tree learns from, drawn without replacement
    early stopping stop adding trees when the validation loss has not improved by more than
                   tol for n_iter_no_change trees (scikit-learn's rule)
    AUC            ROC-AUC ('ROC-AUC by hand'): the chance that a random late order gets a
                   higher score than a random on-time order; 0.5 = a coin
    Leo's list     the riskiest 5% of the orders, whom Leo's team calls; "caught" = how many
                   of them were late. On validation 1,028 calls, on the exam 930
    fair count     when the 5% cut falls among orders with the same score, the tied orders
                   count in proportion (the expected number caught if they were called in a
                   random order); the course's caught_in_top() takes them in table order
    ECE            expected calibration error ('Is 70% really 70%? Calibration'), here on 10
                   bins with the same number of orders, as the product's evaluate.py
    Brier score    the mean of (p - y)^2 over the orders; lower is better
    bias, variance the two parts of a model's error that change with the model
                   ('Overfitting, bias and variance'): bias = how far the AVERAGE model (over
                   many training sets) is from the truth; variance = how much one model
                   moves around that average when the training set changes
"""

import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier as SkGradientBoostingClassifier
from sklearn.ensemble import HistGradientBoostingClassifier

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import build_pipeline, load_examples
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.calibration import brier_score, expected_calibration_error
from scratch.metrics.roc import roc_auc_by_ranks
from scratch.tree.boosting import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    LogLoss,
    sigmoid,
)
from scratch.tree.forest import ClassificationForest, RegressionForest
from scratch.tree.tree import RegressionTree

CALL_SHARE = 0.05  # Leo's team calls one order in twenty
JOBS = 16  # processes at once (the server has 80 processors, shared with other programs)
RATE = 0.1  # the learning rate of every boosted model below, except where a part says
MAX_TREES = 500  # trees per setting in part 1
DEPTHS = (1, 2, 3, 4, 6)  # max_depth tried in part 1
LEAVES = (1, 200, 1000)  # min_samples_leaf tried in part 1
FOREST = {"max_features": 3, "min_samples_leaf": 3200}  # chosen in 'A forest of random trees'
STAGES = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)  # stages printed in the tables
DATA: dict = {}  # the arrays, set before the processes start (fork copies them)


# ---------------------------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------------------------


def median_seconds(function, repeats: int = 3) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def caught_fair(labels: np.ndarray, scores: np.ndarray, share: float = CALL_SHARE) -> float:
    """Leo's list with ties shared fairly: the late orders expected among the top `share`.

    The orders above the cut score count fully; of the orders exactly at the cut score, only
    as many as there are places left are called, so they count in proportion (the average
    over every random order of the ties), as in 'Grow the tree, then stop it'.
    """
    k = round(share * len(labels))
    cut = np.sort(scores)[::-1][k - 1]  # the score of the k-th riskiest order
    above, at = scores > cut, scores == cut
    places = k - int(above.sum())
    return float(labels[above].sum() + places * labels[at].mean())


def log_loss(labels: np.ndarray, p: np.ndarray) -> float:
    """The mean log loss of probabilities p, kept inside [1e-15, 1 - 1e-15] (as scikit-learn)."""
    p = np.clip(p, 1e-15, 1 - 1e-15)
    return float(-np.mean(labels * np.log(p) + (1 - labels) * np.log(1 - p)))


def scores(labels: np.ndarray, p: np.ndarray) -> dict:
    """AUC, Leo's list (fair), ECE (10 equal-count bins), Brier and log loss of one model."""
    return {
        "auc": roc_auc_by_ranks(labels, p),
        "leo": caught_fair(labels, p),
        "ece": expected_calibration_error(labels, p, 10, "quantile"),
        "brier": brier_score(labels, p),
        "logloss": log_loss(labels, p),
    }


def show(name: str, s: dict, width: int = 26) -> None:
    """Print one row of scores."""
    print(
        f"   {name:<{width}} AUC {s['auc']:.4f}  Leo fair {s['leo']:6.1f}  ECE {s['ece']:.4f}  "
        f"Brier {s['brier']:.5f}  log loss {s['logloss']:.4f}"
    )


def paired_auc_range(labels, a, b, draws: int = 1000, seed: int = 0) -> tuple[float, float]:
    """95% paired bootstrap range of AUC(b) - AUC(a): the same redrawn orders for both."""
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(draws):
        rows = rng.integers(0, len(labels), len(labels))
        diffs.append(
            roc_auc_by_ranks(labels[rows], b[rows]) - roc_auc_by_ranks(labels[rows], a[rows])
        )
    return percentile_interval(diffs)


def pool(jobs: int = JOBS) -> ProcessPoolExecutor:
    """Worker processes started by fork: each one gets a copy of DATA without sending it."""
    return ProcessPoolExecutor(max_workers=jobs, mp_context=get_context("fork"))


# ---------------------------------------------------------------------------------------------
# Work done in the processes (top-level functions: a task travels by name)
# ---------------------------------------------------------------------------------------------


def grid_point(settings: dict) -> dict:
    """Fit one boosted model on the fit orders; its validation log loss and AUC by stage."""
    X, y, Xv, yv = DATA["X"], DATA["y"], DATA["Xv"], DATA["yv"]
    start = time.perf_counter()
    model = GradientBoostingClassifier(learning_rate=RATE, **settings).fit(X, y, eval_set=(Xv, yv))
    seconds = time.perf_counter() - start
    aucs = [roc_auc_by_ranks(yv, raw) for raw in model.staged_raw_predict(Xv)]
    return {
        "settings": settings,
        "val_loss": np.array(model.validation_loss_),
        "train_loss": np.array(model.train_loss_),
        "auc": np.array(aucs),
        "seconds_per_tree": seconds / len(model.trees_),
    }


def bias_variance_run(task: tuple) -> dict:
    """One made-up training set (seed): every model's predictions on the test grid."""
    seed, models = task
    rng = np.random.default_rng(seed)
    X = rng.uniform(-3, 3, size=(DATA["n_toy"], 2))
    y = truth(X) + rng.normal(scale=DATA["noise"], size=len(X))
    out = {}
    for name, make in models:
        out[name] = make(seed).fit(X, y).predict(DATA["grid"])
    return out


def truth(X: np.ndarray) -> np.ndarray:
    """The made-up truth of part 5c: a smooth bump plus an interaction of the two inputs."""
    return np.sin(1.5 * X[:, 0]) + 0.5 * X[:, 0] * X[:, 1] / 3


def toy_models() -> list:
    """The models of part 5c, as (name, function seed -> unfitted model)."""
    return [
        ("one full tree", lambda s: RegressionTree()),
        ("forest, 100 full trees", lambda s: RegressionForest(100, random_state=s)),
        ("forest, 100 stumps", lambda s: RegressionForest(100, max_depth=1, random_state=s)),
        ("boosting stumps, 10", lambda s: GradientBoostingRegressor(10, RATE)),
        ("boosting stumps, 100", lambda s: GradientBoostingRegressor(100, RATE)),
        ("boosting stumps, 1000", lambda s: GradientBoostingRegressor(1000, RATE)),
        ("boosting depth 4, 100", lambda s: GradientBoostingRegressor(100, RATE, 4)),
        ("boosting depth 4, 2000", lambda s: GradientBoostingRegressor(2000, RATE, 4)),
    ]


# ---------------------------------------------------------------------------------------------
# The parts
# ---------------------------------------------------------------------------------------------


def part0() -> None:
    """Six made-up orders, one round of boosting with the log loss written out."""
    print("0. Six made-up orders: distance (km) -> late (1) or on time (0); learning rate 1")
    distance = np.array([100.0, 200.0, 300.0, 400.0, 500.0, 600.0])
    late = np.array([0, 0, 1, 0, 1, 1])
    X = distance[:, None]
    loss = LogLoss()
    start = loss.initial_value(late)
    raw = np.full(6, start)
    p = sigmoid(raw)
    print("   distance       " + " ".join(f"{d:>7g}" for d in distance))
    print("   late           " + " ".join(f"{v:>7d}" for v in late))
    print(f"   start: share late {late.mean():.2f}, log-odds ln(0.5 / 0.5) = {start:.4f}")
    print("   p = sigmoid(F) " + " ".join(f"{v:>7.4f}" for v in p))
    residual = loss.negative_gradient(late, raw)
    print("   y - p          " + " ".join(f"{v:>7.4f}" for v in residual))
    print(f"   log loss before the stump: {loss.loss(late, raw):.4f} (ln 2)")
    model = GradientBoostingClassifier(n_estimators=1, learning_rate=1.0, max_depth=1).fit(X, late)
    tree = model.trees_[0]
    threshold = tree.nodes_.threshold[0]
    left = distance <= threshold
    for side, rows in (("yes (near)", left), ("no (far)", ~left)):
        mean = residual[rows].mean()
        newton = residual[rows].sum() / (p[rows] * (1 - p[rows])).sum()
        best = (
            np.log(late[rows].mean() / (1 - late[rows].mean()))
            if 0 < late[rows].mean() < 1
            else None
        )
        best_text = f"{best - start:+.4f}" if best is not None else "-infinity (all on time)"
        print(
            f"   stump: distance <= {threshold:g}? {side}: {rows.sum()} orders, mean of y - p "
            f"{mean:+.4f} -> p {sigmoid(start + mean):.4f}; Newton step {newton:+.4f} -> p "
            f"{sigmoid(start + newton):.4f}; true share {late[rows].mean():.4f}, best step "
            f"{best_text}"
        )
    after = model.decision_function(X)
    print("   new p          " + " ".join(f"{v:>7.4f}" for v in sigmoid(after)))
    print(f"   log loss after the stump (Newton leaves): {loss.loss(late, after):.4f}")
    means = np.where(left, residual[left].mean(), residual[~left].mean())
    print(
        f"   log loss after the stump with the leaf means instead: "
        f"{loss.loss(late, start + means):.4f}"
    )
    sk = SkGradientBoostingClassifier(n_estimators=1, learning_rate=1.0, max_depth=1).fit(X, late)
    print(
        "   scikit-learn, same settings: probabilities "
        + " ".join(f"{v:.4f}" for v in sk.predict_proba(X)[:, 1])
        + f"; its train_score_ (deviance, twice the log loss) {sk.train_score_[0]:.4f}"
    )
    model = GradientBoostingClassifier(n_estimators=2, learning_rate=1.0, max_depth=1).fit(X, late)
    print(
        "   a second stump (learning rate 1): p "
        + " ".join(f"{v:.4f}" for v in model.predict_proba(X)[:, 1])
        + f", log loss {model.train_loss_[-1]:.4f}"
    )


def part1() -> dict:
    """The grid of depth x leaf size with the log loss; choose on validation."""
    print("\n1. The late label with the log loss: depth x min_samples_leaf, learning rate 0.1")
    yv = DATA["yv"]
    print(
        f"   fit orders {len(DATA['y']):,} ({DATA['y'].mean():.2%} late), validation "
        f"{len(yv):,} ({yv.mean():.2%} late); missing inputs kept (our trees send them to a side)"
    )
    base = log_loss(yv, np.full(len(yv), DATA["y"].mean()))
    print(f"   always the fit share of late orders: validation log loss {base:.4f}")
    grid = [
        {"max_depth": d, "min_samples_leaf": leaf, "n_estimators": MAX_TREES}
        for d in DEPTHS
        for leaf in LEAVES
    ]
    with pool() as workers:
        runs = list(workers.map(grid_point, grid))
    print(
        "   depth  leaf   best trees  val log loss  AUC there  best AUC (trees)   "
        "log loss at 500  train log loss at 500  ms per tree"
    )
    for run in runs:
        s, v, a = run["settings"], run["val_loss"], run["auc"]
        m = int(np.argmin(v))
        print(
            f"   {s['max_depth']:>5} {s['min_samples_leaf']:>5} {m + 1:>12} {v[m]:>13.4f} "
            f"{a[m]:>10.4f}   {a.max():.4f} ({int(np.argmax(a)) + 1:>3})   {v[-1]:>15.4f} "
            f"{run['train_loss'][-1]:>22.4f} {1000 * run['seconds_per_tree']:>12.1f}"
        )
    best = min(runs, key=lambda r: r["val_loss"].min())
    chosen = dict(best["settings"])
    chosen["n_estimators"] = int(np.argmin(best["val_loss"])) + 1
    print(f"   chosen (lowest validation log loss): {chosen}")
    print("   the chosen run by stage:  trees  val log loss  val AUC  train log loss")
    for m in STAGES:
        if m <= MAX_TREES:
            print(
                f"     {m:>27}  {best['val_loss'][m - 1]:.4f}        {best['auc'][m - 1]:.4f}   "
                f"{best['train_loss'][m - 1]:.4f}"
            )
    return {"chosen": chosen, "runs": runs}


def subsample_point(task: tuple) -> dict:
    """Part 2: one subsample share and one seed with the chosen settings."""
    settings, share, seed = task
    run = grid_point({**settings, "subsample": share, "random_state": seed})
    run["share"], run["seed"] = share, seed
    return run


def part2(chosen: dict) -> dict:
    """Row sampling (stochastic gradient boosting)."""
    print("\n2. Row sampling: each tree learns from a random share of the fit orders")
    settings = {k: v for k, v in chosen.items() if k != "n_estimators"}
    settings["n_estimators"] = MAX_TREES
    tasks = [(settings, share, seed) for share in (1.0, 0.8, 0.5, 0.2) for seed in (0, 1, 2)]
    with pool(12) as workers:
        runs = list(workers.map(subsample_point, tasks))
    print("   subsample  seed  best trees  val log loss  AUC there  ms per tree")
    for run in runs:
        v = run["val_loss"]
        m = int(np.argmin(v))
        print(
            f"   {run['share']:>9} {run['seed']:>5} {m + 1:>11} {v[m]:>13.4f} {run['auc'][m]:>10.4f}"
            f" {1000 * run['seconds_per_tree']:>12.1f}"
        )
    means = {}
    for share in (1.0, 0.8, 0.5, 0.2):
        mine = [r for r in runs if r["share"] == share]
        means[share] = float(np.mean([r["val_loss"].min() for r in mine]))
        print(
            f"   subsample {share}: mean best validation log loss {means[share]:.4f}, mean AUC "
            f"there {np.mean([r['auc'][np.argmin(r['val_loss'])] for r in mine]):.4f}, spread of "
            f"the best AUC over seeds {np.ptp([r['auc'][np.argmin(r['val_loss'])] for r in mine]):.4f}"
        )
    share = min(means, key=means.get)
    print(f"   lowest mean validation log loss: subsample {share}")
    return {"share": share, "runs": runs}


def boost_run(config: dict) -> dict:
    """Parts 3 and 5a in a process: one boosted model watched on the validation months."""
    X, y, Xv, yv = DATA["X"], DATA["y"], DATA["Xv"], DATA["yv"]
    model = GradientBoostingClassifier(**config).fit(X, y, eval_set=(Xv, yv))
    return {
        "config": config,
        "n": model.n_estimators_,
        "val_loss": np.array(model.validation_loss_),
        "train_loss": np.array(model.train_loss_),
        "auc": np.array([roc_auc_by_ranks(yv, r) for r in model.staged_raw_predict(Xv)]),
    }


def part3(chosen: dict) -> dict:
    """Early stopping on the validation months, against the bottom of the staged curve."""
    print("\n3. Early stopping on the validation months (the staged validation log loss)")
    settings = {k: v for k, v in chosen.items() if k != "n_estimators"}
    base = {**settings, "learning_rate": RATE, "n_estimators": 1000}
    configs = [base] + [
        {**base, "n_iter_no_change": k, "tol": tol} for k in (5, 10, 20, 50) for tol in (1e-4, 0.0)
    ]
    with pool(len(configs)) as workers:
        runs = list(workers.map(boost_run, configs))
    curve = runs[0]["val_loss"]
    m = int(np.argmin(curve))
    print(
        f"   the full curve, 1,000 trees: lowest validation log loss {curve[m]:.5f} at {m + 1} trees"
    )
    print("   n_iter_no_change   tol    stopped after  val log loss there  gap to the lowest")
    for run in runs[1:]:
        c = run["config"]
        there = run["val_loss"][-1]
        print(
            f"   {c['n_iter_no_change']:>16} {c['tol']:>6g} {run['n']:>16} {there:>19.5f} "
            f"{there - curve[m]:>+18.5f}"
        )
    return runs[0]


def part4(chosen: dict, share: float) -> dict:
    """Boosting against the forest and the course's model on validation."""
    print("\n4. On the validation months: boosting, the forest, the course's model")
    X, y, Xv, yv = DATA["X"], DATA["y"], DATA["Xv"], DATA["yv"]
    final = {**chosen, "subsample": share, "random_state": 0}
    boost = GradientBoostingClassifier(learning_rate=RATE, **final)
    pb = boost.fit(X, y).predict_proba(Xv)[:, 1]
    forest = ClassificationForest(100, random_state=0, n_jobs=JOBS, **FOREST)
    pf = forest.fit(X, y).predict_proba(Xv)[:, 1]
    logistic = build_pipeline().fit(DATA["fit"][FEATURES], DATA["fit"][LABEL])
    pl = logistic.predict_proba(DATA["val"][FEATURES])[:, 1]
    print(f"   boosting {final}")
    print(f"   forest {FOREST}, 100 trees, seed 0")
    rows = {"boosting": pb, "forest": pf, "logistic regression": pl}
    for name, p in rows.items():
        show(name, scores(yv, p))
    for a, b in (
        ("forest", "boosting"),
        ("logistic regression", "boosting"),
        ("logistic regression", "forest"),
    ):
        low, high = paired_auc_range(yv, rows[a], rows[b])
        diff = roc_auc_by_ranks(yv, rows[b]) - roc_auc_by_ranks(yv, rows[a])
        print(
            f"   {b} - {a}: AUC {diff:+.4f}, 95% paired bootstrap range {low:+.4f} to {high:+.4f}"
        )
    print(
        f"   share late on validation {yv.mean():.4f}; mean predicted: boosting {pb.mean():.4f}, "
        f"forest {pf.mean():.4f}, logistic {pl.mean():.4f}"
    )
    print("   time, medians of 3 runs, 57,317 fit orders, 20,550 to predict:")
    t = median_seconds(lambda: GradientBoostingClassifier(learning_rate=RATE, **final).fit(X, y))
    print(
        f"     boosting fit ({final['n_estimators']} trees, one after another, 1 process)  {t:7.2f} s"
    )
    for jobs in (1, JOBS):
        t = median_seconds(
            lambda j=jobs: ClassificationForest(100, random_state=0, n_jobs=j, **FOREST).fit(X, y)
        )
        print(
            f"     forest fit (100 trees, {jobs:>2} process(es))                         {t:7.2f} s"
        )
    t = median_seconds(lambda: boost.predict_proba(Xv))
    print(f"     boosting predict                                              {1000 * t:7.1f} ms")
    t = median_seconds(lambda: forest.predict_proba(Xv))
    print(f"     forest predict                                                {1000 * t:7.1f} ms")
    return {"final": final}


def forest_stage(task: tuple) -> dict:
    """Part 5b: a forest of 200 trees; its validation scores after the first m trees."""
    settings, seed = task
    X, y, Xv, yv = DATA["X"], DATA["y"], DATA["Xv"], DATA["yv"]
    forest = ClassificationForest(200, random_state=seed, **settings).fit(X, y)
    outputs = forest.tree_outputs(Xv)[:, :, 1]  # (trees, rows): each tree's chance of late
    running = np.cumsum(outputs, axis=0) / np.arange(1, len(outputs) + 1)[:, None]
    train = forest.tree_outputs(X)[:, :, 1]
    train_running = np.cumsum(train, axis=0) / np.arange(1, len(train) + 1)[:, None]
    out = {}
    for m in (1, 2, 5, 10, 20, 50, 100, 200):
        out[m] = (
            roc_auc_by_ranks(yv, running[m - 1]),
            brier_score(yv, running[m - 1]),
            log_loss(yv, running[m - 1]),
            log_loss(y, train_running[m - 1]),
        )
    return {"settings": settings, "stages": out}


def part5(chosen_run: dict) -> None:
    """How each one fails: curves as trees are added, and bias and variance measured."""
    print("\n5. How each one fails")
    print("   a) boosting as trees are added (validation log loss / AUC, train log loss)")
    deep = {"max_depth": 6, "min_samples_leaf": 1, "learning_rate": 0.5, "n_estimators": 1000}
    with pool(1) as workers:
        deep_run = workers.submit(boost_run, deep).result()
    for name, run in (
        ("chosen settings, rate 0.1", chosen_run),
        ("depth 6, leaf 1, rate 0.5", deep_run),
    ):
        v, t, aucs = run["val_loss"], run["train_loss"], run["auc"]
        m = int(np.argmin(v))
        print(f"     {name}: lowest validation log loss {v[m]:.4f} at {m + 1} trees")
        print("       trees  " + "  ".join(f"{s:>6}" for s in STAGES))
        print("       val LL " + "  ".join(f"{v[s - 1]:.4f}" for s in STAGES))
        print("       val AUC" + "  ".join(f"{aucs[s - 1]:.4f}" for s in STAGES))
        print("       fit LL " + "  ".join(f"{t[s - 1]:.4f}" for s in STAGES))
    print("   b) the forest as trees are added (seed 0)")
    tasks = [({"max_features": 1}, 0), (FOREST, 0)]
    with pool(2) as workers:
        runs = list(workers.map(forest_stage, tasks))
    for run in runs:
        name = (
            "full trees, max_features=1" if run["settings"] == {"max_features": 1} else str(FOREST)
        )
        print(f"     {name}")
        print("       trees    val AUC   val Brier  val log loss  fit log loss")
        for m, (auc, brier, ll, tll) in run["stages"].items():
            print(f"       {m:>5}    {auc:.4f}    {brier:.5f}   {ll:>10.4f}  {tll:>12.4f}")
    print("   c) bias and variance on made-up data where the truth is known")
    DATA["n_toy"], DATA["noise"] = 400, 0.5
    g = np.linspace(-2.5, 2.5, 21)
    DATA["grid"] = np.array([[a, b] for a in g for b in g])
    repeats = 32
    models = toy_models()
    # The models travel by name: each process rebuilds the list from toy_models().
    with pool() as workers:
        runs = list(workers.map(bias_variance_named, range(repeats)))
    f = truth(DATA["grid"])
    print(
        f"     {repeats} training sets of {DATA['n_toy']} rows, y = truth + noise (sd "
        f"{DATA['noise']}, so the noise part of the squared error is {DATA['noise'] ** 2:.2f}); "
        f"441 test points"
    )
    print("     model                     bias^2   variance   bias^2 + variance")
    for name, _ in models:
        preds = np.array([run[name] for run in runs])  # (repeats, points)
        mean = preds.mean(axis=0)
        bias2 = float(np.mean((mean - f) ** 2))
        variance = float(np.mean(preds.var(axis=0)))
        print(f"     {name:<25} {bias2:.4f}   {variance:.4f}     {bias2 + variance:.4f}")


def bias_variance_named(seed: int) -> dict:
    """Part 5c in a process: one training set, every model of toy_models()."""
    return bias_variance_run((seed, toy_models()))


def part6(chosen: dict) -> None:
    """Against scikit-learn's two boosting classifiers, on the orders with all inputs known."""
    print(
        "\n6. Against scikit-learn (orders with all three inputs known: its GradientBoosting refuses NaN)"
    )
    fit, val = DATA["fit"], DATA["val"]
    known_f = fit[FEATURES].notna().all(axis=1).to_numpy()
    known_v = val[FEATURES].notna().all(axis=1).to_numpy()
    X, y = DATA["X"][known_f], DATA["y"][known_f]
    Xv, yv = DATA["Xv"][known_v], DATA["yv"][known_v]
    X32, Xv32 = X.astype(np.float32).astype(float), Xv.astype(np.float32).astype(float)
    settings = {k: v for k, v in chosen.items()}
    print(
        f"   {len(y):,} fit orders, {len(yv):,} validation orders; settings {settings}, rate {RATE}"
    )
    ours = GradientBoostingClassifier(learning_rate=RATE, **settings).fit(X32, y)
    sk = SkGradientBoostingClassifier(learning_rate=RATE, random_state=0, **settings).fit(X32, y)
    po, ps = ours.predict_proba(Xv32)[:, 1], sk.predict_proba(Xv32)[:, 1]
    gap = np.abs(po - ps)
    print(
        f"   GradientBoostingClassifier, float32-rounded inputs: largest difference of the "
        f"chance of late {gap.max():.1e}; orders that differ by more than 1e-9: "
        f"{int((gap > 1e-9).sum())} of {len(yv):,}; fit orders: {np.abs(ours.predict_proba(X32)[:, 1] - sk.predict_proba(X32)[:, 1]).max():.1e}"
    )
    print(
        f"   validation AUC ours {roc_auc_by_ranks(yv, po):.4f}, GradientBoostingClassifier "
        f"{roc_auc_by_ranks(yv, ps):.4f}; training deviance at the end ours x2 "
        f"{2 * ours.train_loss_[-1]:.6f}, its train_score_ {sk.train_score_[-1]:.6f}"
    )
    for seed in (1, 2):
        other = SkGradientBoostingClassifier(learning_rate=RATE, random_state=seed, **settings).fit(
            X32, y
        )
        g = np.abs(po - other.predict_proba(Xv32)[:, 1])
        print(
            f"     scikit-learn random_state={seed}: largest difference {g.max():.1e}, orders that differ {int((g > 1e-9).sum())}"
        )
    hist_settings = {
        "learning_rate": RATE,
        "max_iter": settings["n_estimators"],
        "max_depth": settings["max_depth"],
        "max_leaf_nodes": None,
        "min_samples_leaf": settings["min_samples_leaf"],
        "early_stopping": False,
        "random_state": 0,
    }
    hist = HistGradientBoostingClassifier(**hist_settings).fit(X, y)
    ph = hist.predict_proba(Xv)[:, 1]
    print(
        f"   HistGradientBoostingClassifier(max_iter={settings['n_estimators']}, max_depth="
        f"{settings['max_depth']}, max_leaf_nodes=None, min_samples_leaf="
        f"{settings['min_samples_leaf']}, early_stopping=False): validation AUC "
        f"{roc_auc_by_ranks(yv, ph):.4f}, largest difference from ours {np.abs(ph - po).max():.3f}"
    )
    all_hist = HistGradientBoostingClassifier(**hist_settings).fit(DATA["X"], DATA["y"])
    print(
        f"   the same on ALL fit orders (it accepts NaN): validation AUC "
        f"{roc_auc_by_ranks(DATA['yv'], all_hist.predict_proba(DATA['Xv'])[:, 1]):.4f}"
    )
    print("   time, medians of 3 runs, one thread:")
    t_ours = median_seconds(
        lambda: GradientBoostingClassifier(learning_rate=RATE, **settings).fit(X32, y)
    )
    t_sk = median_seconds(
        lambda: SkGradientBoostingClassifier(learning_rate=RATE, random_state=0, **settings).fit(
            X32, y
        )
    )
    t_hist = median_seconds(lambda: HistGradientBoostingClassifier(**hist_settings).fit(X, y))
    print(
        f"     fit      ours {t_ours:8.2f} s   GradientBoosting {t_sk:7.2f} s   HistGradientBoosting {t_hist:6.2f} s"
    )
    p_ours = median_seconds(lambda: ours.predict_proba(Xv32))
    p_sk = median_seconds(lambda: sk.predict_proba(Xv32))
    p_hist = median_seconds(lambda: hist.predict_proba(Xv))
    print(
        f"     predict  ours {1000 * p_ours:7.1f} ms  GradientBoosting {1000 * p_sk:6.1f} ms  "
        f"HistGradientBoosting {1000 * p_hist:5.1f} ms"
    )


def part7(final: dict, orders: pd.DataFrame) -> None:
    """The exam, once, for the models chosen on validation."""
    print("\n7. The exam, once: retrained on every order before 1 June 2018")
    when = orders[TIME_COLUMN]
    train, exam = orders[when < CUT_DATE], orders[when >= CUT_DATE]
    Xt, yt = train[FEATURES].to_numpy(float), train[LABEL].to_numpy().astype(int)
    Xe, ye = exam[FEATURES].to_numpy(float), exam[LABEL].to_numpy().astype(int)
    print(f"   {len(yt):,} training orders, {len(ye):,} exam orders ({ye.mean():.2%} late)")
    pb = GradientBoostingClassifier(learning_rate=RATE, **final).fit(Xt, yt).predict_proba(Xe)[:, 1]
    pf = (
        ClassificationForest(100, random_state=0, n_jobs=JOBS, **FOREST)
        .fit(Xt, yt)
        .predict_proba(Xe)[:, 1]
    )
    pl = build_pipeline().fit(train[FEATURES], train[LABEL]).predict_proba(exam[FEATURES])[:, 1]
    for name, p in (("boosting", pb), ("forest", pf), ("logistic regression (course)", pl)):
        show(name, scores(ye, p), 30)
    low, high = paired_auc_range(ye, pl, pb)
    print(
        f"   boosting - logistic on the exam: AUC {roc_auc_by_ranks(ye, pb) - roc_auc_by_ranks(ye, pl):+.4f}, 95% paired range {low:+.4f} to {high:+.4f}"
    )
    print(
        f"   mean predicted chance of late: boosting {pb.mean():.4f}, forest {pf.mean():.4f}, logistic {pl.mean():.4f}"
    )


def main() -> None:
    part0()
    orders = load_examples()  # one query; only reads
    when = orders[TIME_COLUMN]
    fit = orders[when < VALIDATION_START]
    val = orders[(when >= VALIDATION_START) & (when < CUT_DATE)]
    DATA.update(
        fit=fit,
        val=val,
        X=fit[FEATURES].to_numpy(float),
        y=fit[LABEL].to_numpy().astype(int),
        Xv=val[FEATURES].to_numpy(float),
        yv=val[LABEL].to_numpy().astype(int),
    )
    chosen = part1()["chosen"]
    share = part2(chosen)["share"]
    chosen_run = part3(chosen)
    final = part4(chosen, share)["final"]
    part5(chosen_run)
    part6(chosen)
    part7(final, orders)


if __name__ == "__main__":
    main()
