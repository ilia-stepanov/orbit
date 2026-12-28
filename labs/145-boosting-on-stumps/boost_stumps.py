"""Boosting on stumps. Many one-question trees, each fit to the mistakes still left: watch the
error fall step by step, see what the learning rate does, draw what the model learned about
each input, compare with scikit-learn, and try the late label once on the summer exam.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/145-boosting-on-stumps/boost_stumps.py

It takes about eight minutes on our server. Part 0 needs no database; the other parts read the
shop's database (only read: nothing is written). No graphics card. OPENBLAS_NUM_THREADS=1 and
OMP_NUM_THREADS=1 keep NumPy and scikit-learn on one thread each, so the timings do not depend
on how busy the other processors of the server are. Nothing here is random: two runs print the
same numbers, except the timings.

It uses the finished code, src/scratch/tree/boosting.py, not your gym task.

The periods (the honest setup of 'Track every experiment'):
    fit         orders bought before 1 March 2018: every model learns from these
    validation  orders of March to May 2018: every choice is made here
    exam        orders of June to August 2018 (18,603): looked at ONCE, in part 6, for the one
                model chosen on validation, retrained on all orders before 1 June 2018

What the script does:
    0. Ten made-up orders (distance -> days of delivery): three rounds of boosting written out,
       row by row (start value, residuals, the stump, the update), then scikit-learn's
       GradientBoostingRegressor on the same ten orders.
    1. The days of delivery of the shop (the target of 'Grow the tree, then stop it'): the mean
       and the straight line as yardsticks, then 2,000 stumps with learning rate 0.1, the error
       on the fit orders and on validation after 0, 1, 2, 5, ... stumps, drawn as text.
    2. The learning rate (shrinkage): 0.01, 0.1, 0.5 and 1.0, each with up to 2,000 stumps: the
       best validation error, after how many stumps, and the error at the end.
    3. A model of stumps is a sum of one function per input: the check that it adds up, and
       the staircase of each input (distance, weight, promised days).
    4. Brakes and depth: min_samples_leaf for each stump (one strange order at 3,300 km),
       then deeper trees instead of stumps: max_depth 1, 2, 3 and 4, learning rate 0.1.
    5. Against scikit-learn: the same settings, the largest difference of the predictions, on
       raw and on float32-rounded inputs; the speed of both, medians of 3 runs, one thread.
    6. The late label (0/1) as a number with the squared error: choose the number of stumps on
       validation (AUC, Leo's list with ties counted fairly), next to the course's logistic
       regression; then the exam once; then the near/far question of the summer.

Words used below:
    stump          a decision tree with one question and two leaves (max_depth=1)
    residual       the true value minus the prediction so far
    learning rate  the factor each stump is multiplied by before it is added (shrinkage)
    stage          the model after its first m stumps; stage 0 is the mean alone
    RMSE           root mean squared error, a typical size of an error, in days
    AUC            ROC-AUC ('ROC-AUC by hand'): the chance that a random late order gets a
                   higher score than a random on-time order; 0.5 = a coin, 1 = perfect
    Leo's list     the riskiest 5% of the orders, whom Leo's team calls; "caught" = how many
                   of them were late. On validation 5% is 1,028 orders, on the exam 930
    fair count     when the 5% cut falls among orders with the same score, the course's
                   caught_in_top() takes them in table order (oldest first); the fair count
                   gives each tied order the same share of the places left (the expected value
                   of a random order of the ties), as 'Grow the tree, then stop it' did
"""

import statistics
import time

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor as SkGradientBoostingRegressor
from sklearn.linear_model import LinearRegression

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import build_pipeline, caught_in_top, load_examples
from scratch.metrics.roc import roc_auc_by_ranks
from scratch.tree.boosting import GradientBoostingRegressor, additive_parts

CALL_SHARE = 0.05  # Leo's team calls one order in twenty
STAGES = (0, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000, 2000)  # stages printed in the tables
RATES = (0.01, 0.1, 0.5, 1.0)  # the learning rates of part 2
MAX_STUMPS = 2000  # stumps per learning rate in parts 1 and 2
NEAR_KM = 263.634  # the first question of 'A decision tree: the best question'


def median_seconds(function, repeats: int = 3) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def rmse(truth: np.ndarray, guess) -> float:
    """Root mean squared error: the square root of the mean of (truth - guess)^2."""
    return float(np.sqrt(np.mean((truth - guess) ** 2)))


def caught_fair(labels: np.ndarray, scores: np.ndarray, share: float) -> float:
    """Leo's list with ties shared fairly: the late orders expected among the top `share`.

    The orders above the cut score count fully; of the orders exactly at the cut score, only
    as many as there are places left are called, so they count in proportion (the average
    over every random order of the ties).
    """
    k = round(share * len(labels))
    cut = np.sort(scores)[::-1][k - 1]  # the score of the k-th riskiest order
    above, at = scores > cut, scores == cut
    places = k - int(above.sum())
    return float(labels[above].sum() + places * labels[at].mean())


def curves(model, X, y, Xv, yv) -> tuple[list[float], list[float]]:
    """RMSE on the fit and validation rows after 0, 1, 2, ... stumps (stage 0 = the mean)."""
    fit = [rmse(y, model.init_)] + [rmse(y, p) for p in model.staged_predict(X)]
    val = [rmse(yv, model.init_)] + [rmse(yv, p) for p in model.staged_predict(Xv)]
    return fit, val


def text_chart(labels, series: dict[str, list[float]], low: float, high: float, rows: int = 10):
    """A small chart in characters: one column per label, one letter per series."""
    letters = {name: name[0] for name in series}
    width = 6
    for r in range(rows, -1, -1):
        level = low + (high - low) * r / rows
        line = f"   {level:5.2f} |"
        for i in range(len(labels)):
            here = [
                letters[n]
                for n, v in series.items()
                if round((min(max(v[i], low), high) - low) / (high - low) * rows) == r
            ]
            cell = "*" if len(here) > 1 else (here[0] if here else " ")
            line += cell.center(width)
        print(line.rstrip())
    print("         +" + "-" * (width * len(labels)))
    print("          " + "".join(str(lab).center(width) for lab in labels))


def draw_staircase(name: str, cuts: np.ndarray, levels: np.ndarray, grid: list[float], part):
    """Print an input's function at a few values, with a bar for its size (days)."""
    print(f"   {name}: {len(cuts)} distinct cut points; the function at some values:")
    for value in grid:
        f = float(part([value])[0])
        bar = ("+" if f >= 0 else "-") * round(abs(f) * 4)
        print(f"     {value:>9g}  {f:+7.3f}  {bar}")


# ---------------------------------------------------------------------------------------------


def part0() -> None:
    """Ten made-up orders, every step written out."""
    print("0. Ten made-up orders: distance (km) -> days of delivery; learning rate 0.5")
    distance = np.array([50, 120, 200, 300, 450, 600, 800, 1100, 1500, 2200], dtype=float)
    days = np.array([3, 6, 9, 12, 15, 18, 19, 24, 20, 24], dtype=float)
    X = distance[:, None]
    rate = 0.5
    model = GradientBoostingRegressor(n_estimators=3, learning_rate=rate).fit(X, days)
    prediction = np.full(len(days), model.init_)
    print(f"   start value: the mean of the days = {model.init_:.4g}")
    print("   distance " + " ".join(f"{d:>6g}" for d in distance))
    print("   days     " + " ".join(f"{d:>6g}" for d in days))
    for m, tree in enumerate(model.trees_, start=1):
        residual = days - prediction
        nodes = tree.nodes_
        threshold = nodes.threshold[0]
        left, right = nodes.value[nodes.left[0], 0], nodes.value[nodes.right[0], 0]
        step = rate * tree.predict(X)
        print(f"   round {m}:")
        print("     residual " + " ".join(f"{r:>6.3g}" for r in residual))
        print(
            f"     stump: distance <= {threshold:g}?  yes -> mean residual {left:.4g}, "
            f"no -> {right:.4g}; times {rate}: {rate * left:+.4g} / {rate * right:+.4g}"
        )
        prediction = prediction + step
        print("     new      " + " ".join(f"{p:>6.4g}" for p in prediction))
        print(
            f"     training MSE {model.train_loss_[m - 1]:.4f}, RMSE "
            f"{np.sqrt(model.train_loss_[m - 1]):.4f}"
        )
    sk = SkGradientBoostingRegressor(
        n_estimators=3, learning_rate=rate, max_depth=1, loss="squared_error", random_state=0
    ).fit(X, days)
    print(
        f"   scikit-learn, same settings: predictions equal to ours: "
        f"{bool(np.allclose(sk.predict(X), model.predict(X)))}; its train_score_ "
        f"{np.round(sk.train_score_, 4).tolist()}"
    )
    long = GradientBoostingRegressor(n_estimators=200, learning_rate=rate).fit(X, days)
    print(
        f"   after 200 stumps: training RMSE {np.sqrt(long.train_loss_[-1]):.4f} "
        "(the stumps end up copying every order: ten orders, nine possible cuts)"
    )


def part1(X, y, Xv, yv) -> dict:
    """Delivery days: yardsticks, then stumps with learning rate 0.1."""
    print("\n1. The days of delivery: purchase to arrival")
    print(
        f"   {len(y):,} fit orders (mean {y.mean():.2f} days), {len(yv):,} validation orders "
        f"(mean {yv.mean():.2f} days), all three inputs known"
    )
    print(f"   always the fit average:     validation RMSE {rmse(yv, y.mean()):.3f}")
    line = LinearRegression().fit(X, y)
    print(f"   straight line (3 inputs):   validation RMSE {rmse(yv, line.predict(Xv)):.3f}")
    runs = {}
    for rate in RATES:
        start = time.perf_counter()
        model = GradientBoostingRegressor(n_estimators=MAX_STUMPS, learning_rate=rate).fit(X, y)
        seconds = time.perf_counter() - start
        fit, val = curves(model, X, y, Xv, yv)
        runs[rate] = {"model": model, "fit": fit, "val": val, "seconds": seconds}
    run = runs[0.1]
    print(f"   learning rate 0.1, {MAX_STUMPS:,} stumps (fitted in {run['seconds']:.0f} s):")
    print("     stumps   RMSE fit   RMSE validation")
    for m in STAGES:
        print(f"     {m:>6,}   {run['fit'][m]:8.3f}   {run['val'][m]:15.3f}")
    best = int(np.argmin(run["val"]))
    print(f"     best on validation: {best:,} stumps, RMSE {run['val'][best]:.3f}")
    labels = [m for m in STAGES if m > 0]
    print("   the same as a picture (f = fit orders, v = validation, * = both):")
    text_chart(
        labels,
        {"fit": [run["fit"][m] for m in labels], "validation": [run["val"][m] for m in labels]},
        8.0,
        10.0,
    )
    return runs


def part2(runs: dict) -> None:
    """The learning rate and the number of stumps."""
    print("\n2. The learning rate (shrinkage), up to 2,000 stumps each")
    print(
        "     rate   best stumps   best val RMSE   val RMSE at 100   at 2,000   fit RMSE at 2,000"
    )
    for rate, run in runs.items():
        best = int(np.argmin(run["val"]))
        print(
            f"     {rate:<5}  {best:>11,}   {run['val'][best]:13.3f}   {run['val'][100]:15.3f}"
            f"   {run['val'][-1]:8.3f}   {run['fit'][-1]:17.3f}"
        )
    print("   validation RMSE at a few stages:")
    print("     stumps " + "".join(f"{r:>9}" for r in runs))
    for m in STAGES[1:]:
        print(f"     {m:>6,} " + "".join(f"{run['val'][m]:9.3f}" for run in runs.values()))


def widest_step(part, values: np.ndarray, target: np.ndarray) -> str:
    """The highest stretch of a staircase: where it is, how high, and the rows behind it."""
    cuts, levels = part.steps()
    i = int(np.argmax(levels))
    low = cuts[i - 1] if i > 0 else -np.inf
    high = cuts[i] if i < len(cuts) else np.inf
    rows = (values > low) & (values <= high)
    return (
        f"highest level {levels[i]:+.2f} days, for values in ({low:.6g}, {high:.6g}]: "
        f"{int(rows.sum()):,} fit orders there, mean {target[rows].mean():.1f} days"
    )


def part3(X, y, n_stumps: int):
    """The additive model: one staircase per input."""
    print(
        f"\n3. A model of stumps is a sum of one function per input (the best model of part 1: "
        f"{n_stumps} stumps, learning rate 0.1)"
    )
    model = GradientBoostingRegressor(n_estimators=n_stumps, learning_rate=0.1).fit(X, y)
    constant, parts = additive_parts(model)
    total = constant + sum(parts[j](X[:, j]) for j in parts)
    print(f"   constant {constant:.4f} (the mean of the fit orders, {model.init_:.4f})")
    print(
        "   largest gap between predict() and constant + f_distance + f_weight + f_promised "
        f"on the fit orders: {np.abs(total - model.predict(X)).max():.2g} days"
    )
    grids = {
        "distance_km": [10, 50, 100, 200, 300, 500, 800, 1200, 1600, 2000, 2500, 3000],
        "weight_kg": [0.1, 0.3, 0.5, 1, 2, 5, 10, 20, 30],
        "promised_days": [5, 10, 15, 20, 25, 30, 40, 60],
    }
    for j, name in enumerate(FEATURES):
        count = sum(1 for t in model.trees_ if t.nodes_.n_nodes > 1 and t.nodes_.column[0] == j)
        print(f"   {name}: asked by {count:,} of the {n_stumps} stumps")
        if j in parts:
            cuts, levels = parts[j].steps()
            draw_staircase(name, cuts, levels, grids[name], parts[j])
            print("     " + widest_step(parts[j], X[:, j], y))

    return model


def part4(X, y, Xv, yv) -> None:
    """Bigger leaves for the stumps, and deeper trees instead of stumps."""
    print("\n4. Brakes and depth, learning rate 0.1")
    print("   min_samples_leaf of each stump, up to 1,000 stumps:")
    print("     leaf size   best stumps   best val RMSE   f_distance: its highest step")
    for leaf in (1, 20, 100, 500, 2000):
        model = GradientBoostingRegressor(n_estimators=1000, min_samples_leaf=leaf).fit(X, y)
        _, val = curves(model, X, y, Xv, yv)
        best = int(np.argmin(val))
        model = GradientBoostingRegressor(n_estimators=best, min_samples_leaf=leaf).fit(X, y)
        _, parts = additive_parts(model)
        print(
            f"     {leaf:>9,}   {best:>11,}   {val[best]:13.3f}   "
            + widest_step(parts[0], X[:, 0], y).replace("highest level ", "")
        )
    print("   deeper trees instead of stumps, up to 500 trees:")
    print("     max_depth   best trees   best val RMSE   fit RMSE there   val RMSE at 500")
    for depth in (1, 2, 3, 4):
        model = GradientBoostingRegressor(n_estimators=500, max_depth=depth).fit(X, y)
        fit, val = curves(model, X, y, Xv, yv)
        best = int(np.argmin(val))
        print(
            f"     {depth:>9}   {best:>10}   {val[best]:13.3f}   {fit[best]:14.3f}   {val[-1]:15.3f}"
        )


def part5(X, y, Xv) -> None:
    """Against scikit-learn's GradientBoostingRegressor."""
    print("\n5. Against scikit-learn's GradientBoostingRegressor (loss='squared_error')")
    # random_state: scikit-learn visits the columns of each node in a random order, which
    # decides exact ties; fixing it makes the run repeatable. Three seeds show its effect.
    for name, A, B in (("raw inputs", X, Xv), ("float32-rounded inputs", None, None)):
        if A is None:
            A = X.astype(np.float32).astype(np.float64)
            B = Xv.astype(np.float32).astype(np.float64)
        for depth, n, seed in ((1, 500, 0), (3, 100, 0), (3, 100, 1), (3, 100, 2)):
            ours = GradientBoostingRegressor(n_estimators=n, max_depth=depth).fit(A, y)
            sk = SkGradientBoostingRegressor(
                n_estimators=n,
                learning_rate=0.1,
                max_depth=depth,
                loss="squared_error",
                random_state=seed,
            ).fit(A, y)
            gap_val = np.abs(ours.predict(B) - sk.predict(B))
            print(
                f"   {name}, max_depth={depth}, {n} trees, random_state={seed}: largest "
                f"difference on fit orders {np.abs(ours.predict(A) - sk.predict(A)).max():.2g} "
                f"days, on validation {gap_val.max():.2g} days ({int((gap_val > 1e-9).sum())} "
                f"orders differ); init {ours.init_:.6f} vs {float(sk.init_.constant_[0, 0]):.6f};"
                f" train_score_ largest gap "
                f"{np.abs(np.array(ours.train_loss_) - sk.train_score_).max():.2g}"
            )
    print("   speed, one thread, medians of 3 runs (100 stumps, then predicting 20,448 orders):")
    ours = median_seconds(lambda: GradientBoostingRegressor(n_estimators=100).fit(X, y))
    sk = median_seconds(
        lambda: SkGradientBoostingRegressor(n_estimators=100, max_depth=1, random_state=0).fit(X, y)
    )
    print(f"     fit      ours {ours * 1000:8.1f} ms   scikit-learn {sk * 1000:8.1f} ms")
    a = GradientBoostingRegressor(n_estimators=100).fit(X, y)
    b = SkGradientBoostingRegressor(n_estimators=100, max_depth=1, random_state=0).fit(X, y)
    ours = median_seconds(lambda: a.predict(Xv))
    sk = median_seconds(lambda: b.predict(Xv))
    print(f"     predict  ours {ours * 1000:8.1f} ms   scikit-learn {sk * 1000:8.1f} ms")


def part6(orders: pd.DataFrame) -> None:
    """The late label as a number; validation, then the exam once, then the summer flip."""
    print("\n6. The late label (1 = late, 0 = on time) as a number, with the squared error")
    when = orders[TIME_COLUMN]
    fit = orders[when < VALIDATION_START]
    val = orders[(when >= VALIDATION_START) & (when < CUT_DATE)]
    X, y = fit[FEATURES].to_numpy(float), fit[LABEL].to_numpy().astype(float)
    Xv, yv = val[FEATURES].to_numpy(float), val[LABEL].to_numpy().astype(int)
    print(
        f"   {len(y):,} fit orders ({y.mean():.2%} late), {len(yv):,} validation orders "
        f"(missing inputs kept: the stumps send them to a side)"
    )
    model = GradientBoostingRegressor(n_estimators=1000, learning_rate=0.1).fit(X, y)
    shown = (1, 2, 5, 10, 20, 50, 100, 200, 500, 1000)
    aucs, kept = [0.5], {}  # stage 0 (the mean alone) gives every order the same score
    for m, scores in enumerate(model.staged_predict(Xv), start=1):
        aucs.append(roc_auc_by_ranks(yv, scores))
        if m in shown:
            kept[m] = scores
    print("     stumps   AUC validation   Leo's list (table order)   fair")
    for m in shown:
        s = kept[m]
        print(
            f"     {m:>6,}   {aucs[m]:14.4f}   {caught_in_top(pd.Series(yv), s, CALL_SHARE)[1]:>24}"
            f"   {caught_fair(yv, s, CALL_SHARE):6.1f}"
        )
    chosen = int(np.argmax(aucs))
    s = next(p for m, p in enumerate(model.staged_predict(Xv), start=1) if m == chosen)
    print(
        f"   chosen on validation (highest AUC): {chosen} stumps, AUC {aucs[chosen]:.4f}, "
        f"Leo's list fair {caught_fair(yv, s, CALL_SHARE):.1f} "
        f"(table order {caught_in_top(pd.Series(yv), s, CALL_SHARE)[1]}), "
        f"{len(np.unique(s)):,} distinct scores"
    )
    print(
        f"   its predictions on validation: from {s.min():.4f} to {s.max():.4f}; below 0: "
        f"{(s < 0).sum():,} orders; above 1: {(s > 1).sum():,}"
    )
    logistic = build_pipeline().fit(fit[FEATURES], fit[LABEL])
    v = logistic.predict_proba(val[FEATURES])[:, 1]
    print(
        f"   logistic regression (course model) on validation: AUC "
        f"{roc_auc_by_ranks(yv, v):.4f}, Leo's list {caught_in_top(pd.Series(yv), v, CALL_SHARE)[1]}"
    )
    rng = np.random.default_rng(0)
    diffs = []
    for _ in range(1000):  # paired bootstrap: the same redrawn orders for both models
        rows = rng.integers(0, len(yv), len(yv))
        diffs.append(roc_auc_by_ranks(yv[rows], s[rows]) - roc_auc_by_ranks(yv[rows], v[rows]))
    low, high = np.percentile(diffs, [2.5, 97.5])
    print(
        f"   stumps - logistic on validation: AUC {aucs[chosen] - roc_auc_by_ranks(yv, v):+.4f}, "
        f"95% paired bootstrap range {low:+.4f} to {high:+.4f} (1,000 draws, seed 0)"
    )

    print("   the exam, once: both retrained on every order before 1 June 2018")
    train, exam = orders[when < CUT_DATE], orders[when >= CUT_DATE]
    Xt, yt = train[FEATURES].to_numpy(float), train[LABEL].to_numpy().astype(float)
    Xe, ye = exam[FEATURES].to_numpy(float), exam[LABEL].to_numpy().astype(int)
    final = GradientBoostingRegressor(n_estimators=chosen, learning_rate=0.1).fit(Xt, yt)
    e = final.predict(Xe)
    logistic = build_pipeline().fit(train[FEATURES], train[LABEL])
    le = logistic.predict_proba(exam[FEATURES])[:, 1]
    print(
        f"     stumps ({chosen}): exam AUC {roc_auc_by_ranks(ye, e):.4f}, Leo's list fair "
        f"{caught_fair(ye, e, CALL_SHARE):.1f} (table order "
        f"{caught_in_top(pd.Series(ye), e, CALL_SHARE)[1]}) of {round(CALL_SHARE * len(ye))}"
    )
    print(
        f"     logistic regression (course model): exam AUC {roc_auc_by_ranks(ye, le):.6f}, "
        f"Leo's list {caught_in_top(pd.Series(ye), le, CALL_SHARE)[1]}"
    )

    print("   why: what the stumps learned about the distance, and what the summer did")
    _, parts = additive_parts(final)
    d = parts[FEATURES.index("distance_km")]
    for value in (50, 150, 263, 300, 600, 1000, 1500, 2500):
        print(f"     f_distance({value:>4} km) = {float(d([value])[0]):+.4f}")
    distance_train = train["distance_km"].to_numpy(float)
    distance_exam = exam["distance_km"].to_numpy(float)
    near_t, near_e = distance_train <= NEAR_KM, distance_exam <= NEAR_KM
    print(
        f"     late share, training: near (<= {NEAR_KM} km) {yt[near_t].mean():.2%}, far "
        f"{yt[~near_t].mean():.2%}; exam: near {ye[near_e].mean():.2%}, far "
        f"{ye[~near_e].mean():.2%} (far includes the few orders without a distance, as in "
        "'A decision tree: the best question')"
    )
    print(
        "     by month (late share near | far | share of orders that are near | mean promise "
        "near | far):"
    )
    month = orders[TIME_COLUMN].dt.to_period("M")
    dist = orders["distance_km"]
    for period in pd.period_range("2018-01", "2018-08", freq="M"):
        rows = month == period
        near = rows & (dist <= NEAR_KM)
        far = rows & ~(dist <= NEAR_KM)  # unknown distances count as far, as above
        print(
            f"       {period}  {orders.loc[near, LABEL].mean():6.2%} | "
            f"{orders.loc[far, LABEL].mean():6.2%} | {near.sum() / rows.sum():6.2%} | "
            f"{orders.loc[near, 'promised_days'].mean():5.1f} | "
            f"{orders.loc[far, 'promised_days'].mean():5.1f} days"
        )
    # The truck drivers' strike in Brazil ran from 21 May to 1 June 2018 (Wikipedia): were
    # the orders bought in its days late more often than those of the weeks before?
    for name, start, end in (
        ("1-20 May 2018", "2018-05-01", "2018-05-21"),
        ("21-31 May 2018 (strike)", "2018-05-21", "2018-06-01"),
        ("1-15 June 2018", "2018-06-01", "2018-06-16"),
        ("16-30 June 2018", "2018-06-16", "2018-07-01"),
    ):
        rows = (orders[TIME_COLUMN] >= start) & (orders[TIME_COLUMN] < end)
        print(
            f"     bought {name:<24} {int(rows.sum()):>6,} orders, "
            f"{orders.loc[rows, LABEL].mean():6.2%} late, mean promise "
            f"{orders.loc[rows, 'promised_days'].mean():5.1f} days"
        )


def main() -> None:
    part0()
    orders = load_examples()  # one query; only reads
    days = (
        orders["order_delivered_customer_date"] - orders[TIME_COLUMN]
    ).dt.total_seconds() / 86_400
    known = orders[FEATURES].notna().all(axis=1)  # scikit-learn's boosting refuses NaN
    when = orders[TIME_COLUMN]
    fit = (when < VALIDATION_START) & known
    val = (when >= VALIDATION_START) & (when < CUT_DATE) & known
    X, y = orders.loc[fit, FEATURES].to_numpy(float), days[fit].to_numpy()
    Xv, yv = orders.loc[val, FEATURES].to_numpy(float), days[val].to_numpy()
    runs = part1(X, y, Xv, yv)
    part2(runs)
    part3(X, y, int(np.argmin(runs[0.1]["val"])))
    part4(X, y, Xv, yv)
    part5(X, y, Xv)
    part6(orders)


if __name__ == "__main__":
    main()
