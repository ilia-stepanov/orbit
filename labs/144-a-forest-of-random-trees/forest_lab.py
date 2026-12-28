"""A forest of random trees. One tree is unstable; a hundred trees, each on its own bootstrap
sample and with a random choice of columns at every question, averaged, are not. This lab
measures that on the late-delivery orders, gets a free score from the out-of-bag orders,
chooses the forest's settings on March to May, compares with scikit-learn, opens the summer
exam once, and then looks at why the summer is hard for every tree.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/144-a-forest-of-random-trees/forest_lab.py

It takes about twelve minutes on our server and uses up to 16 processes at once (JOBS below;
our server has 80 processors). Part 0 needs no database; the other parts read the shop's
database (only read: nothing is written). No graphics card. OPENBLAS_NUM_THREADS=1 and
OMP_NUM_THREADS=1 keep NumPy and scikit-learn on one thread per process, so that the
timings say how many processes or threads were used. Every forest has a seed: two runs
print the same numbers, except the timings.

It uses the finished code, src/scratch/tree/forest.py, not your gym task.

The three periods (the honest setup of 'Track every experiment'):
    fit         orders bought before 1 March 2018 (57,317): every forest learns from these
    validation  orders of March to May 2018 (20,550): every choice is made here
    exam        orders of June to August 2018 (18,603): opened ONCE, in part 6, for the one
                forest chosen on validation, retrained on all orders before 1 June 2018

What the script does:
    0. A bootstrap sample of eight orders by hand: which rows are drawn, which are left out
       (out of bag), and the share left out, (1 - 1/n)^n, for 8 and for 57,317 rows.
    1. One tree is unstable: 20 times, remove 1% of the fit orders at random (573 orders)
       and grow the tree again. Where does the new tree first ask a different question, and
       how much do its predictions for the validation orders move? The same for a forest.
    2. The settings: max_features 1, 2, 3 (with only 3 inputs, this choice matters) times
       min_samples_leaf from 1 to 3,200, 100 trees each, on validation. For each: the
       average single tree, how alike the trees are (their correlation), and the forest.
       The best validation AUC is chosen.
    3. A forest of 200 full trees (scikit-learn's default settings) and a forest of the
       chosen settings, as trees are added from 1 to 200: validation AUC, accuracy, Leo's
       list (fair count with ties) and the out-of-bag AUC. Then the out-of-bag score
       against a random hold-out of the same months, and against the validation months.
    4. The chosen forest against the depth-5 tree of 'Grow the tree, then stop it' and the
       course's logistic regression on validation, with paired bootstrap ranges.
    5. Against scikit-learn's RandomForestClassifier: the same settings, the scores, and
       the time to grow, ours one after another and in processes, theirs with n_jobs
       threads (medians of 3).
    6. The exam, once. Then, after the choice and not used for it, why the summer is hard:
       the exam AUC as trees are added, by month, by max_features; what the forest
       predicts for near and far orders against what happened; and what changed in the
       data in mid-2018 (promised days, delivery times, near and far orders by month).
    7. A forest for a number: the days of a delivery, against the regression tree of
       'Grow the tree, then stop it'.

Words used below:
    bootstrap sample   n rows drawn at random WITH replacement from n rows
    out of bag (OOB)   the rows a tree never drew; the OOB prediction of a row averages
                       only the trees that never saw it
    max_features       how many columns a node may look at, drawn at random at every node
    min_samples_leaf   the fewest training rows a leaf may keep (a brake of tree.py)
    AUC                ROC-AUC ('ROC-AUC by hand'): the chance that a random late order gets
                       a higher score than a random on-time order; 0.5 = a coin
    Leo's list         the riskiest 5% of the orders, whom Leo's team calls; "caught" = how
                       many were late. On validation 1,028 calls, on the exam 930
    fair count         trees give many orders the same score; when the 5% cut falls inside
                       such a tie, "fair" counts the tied orders in proportion (the expected
                       number caught if the tied orders were called in a random order); the
                       course's caught_in_top() takes them in table order instead
    correlation (rho)  how alike two trees' predictions are, from -1 to 1 (1 = the same)
    process            a separate running program; JOBS processes grow trees at once
"""

import statistics
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import build_pipeline, caught_in_top, load_examples
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.roc import roc_auc_by_ranks
from scratch.tree.forest import ClassificationForest, RegressionForest, bootstrap_rows
from scratch.tree.tree import ClassificationTree, RegressionTree

CALL_SHARE = 0.05  # Leo's team calls one order in twenty
JOBS = 16  # processes that grow trees at once (the server has 80 processors, shared)
SEED = 0  # the seed of every forest
LEAF_SIZES = (1, 10, 50, 200, 800, 1600, 3200)  # min_samples_leaf tried in part 3
TREE_COUNTS = (1, 2, 5, 10, 20, 50, 100, 200)  # forests read at these sizes in part 2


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
    as many as there are places left are called, so they count in proportion. This is the
    average over every random order of the tied orders (the "fair" count of 142's lab).
    """
    k = round(share * len(labels))
    cut = np.sort(scores)[::-1][k - 1]  # the score of the k-th riskiest order
    above, at = scores > cut, scores == cut
    places = k - int(above.sum())
    return float(labels[above].sum() + places * labels[at].mean())


def caught_table_order(labels: np.ndarray, scores: np.ndarray) -> int:
    """Leo's list by the course's rule, caught_in_top(): ties taken in table order."""
    return caught_in_top(pd.Series(labels), scores, CALL_SHARE)[1]


def paired_auc_range(labels, a, b, draws: int = 1_000, seed: int = 0) -> tuple[float, float]:
    """The 95% paired bootstrap range of AUC(a) - AUC(b) ('Is the difference real?').

    Each draw takes len(labels) orders at random with replacement, the SAME orders for both
    models, and computes the difference of their AUCs; the range is the middle 95% of draws
    (percentile_interval() of scratch.metrics.bootstrap).
    """
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(draws):
        rows = rng.integers(0, len(labels), len(labels))
        diffs.append(
            roc_auc_by_ranks(labels[rows], a[rows]) - roc_auc_by_ranks(labels[rows], b[rows])
        )
    return percentile_interval(diffs)


def late(model, X: np.ndarray) -> np.ndarray:
    """The chance of late (class 1) of every row."""
    return model.predict_proba(X)[:, 1]


def forest(**settings) -> ClassificationForest:
    """A classification forest with the lab's seed and processes, and these settings."""
    return ClassificationForest(random_state=SEED, n_jobs=JOBS, **settings)


def first_difference(a: ClassificationTree, b: ClassificationTree) -> int | None:
    """The shallowest depth at which two trees ask a different question (None = identical).

    Walks both trees together level by level (breadth-first, as in 'Drill: trees level by
    level'): two nodes at the same place differ when one is a leaf and the other is not, or
    when they ask about another column or another threshold.
    """
    na, nb = a.nodes_, b.nodes_
    queue = [(0, 0, 0)]  # (node in a, node in b, depth)
    while queue:
        i, j, depth = queue.pop(0)
        leaf_a, leaf_b = na.left[i] == -1, nb.left[j] == -1
        if leaf_a and leaf_b:
            continue
        if leaf_a != leaf_b or na.column[i] != nb.column[j] or na.threshold[i] != nb.threshold[j]:
            return depth
        queue.append((na.left[i], nb.left[j], depth + 1))
        queue.append((na.right[i], nb.right[j], depth + 1))
    return None


def _grow_single(task) -> ClassificationTree:
    """Grow one plain tree (run in a worker process): task = (settings, X, y)."""
    settings, X, y = task
    return ClassificationTree(**settings).fit(X, y)


def grow_many_trees(tasks: list) -> list[ClassificationTree]:
    """Grow several plain trees at once in JOBS processes (Python's default start: fork)."""
    with ProcessPoolExecutor(max_workers=JOBS, mp_context=get_context()) as pool:
        return list(pool.map(_grow_single, tasks))


def running_mean_scores(outputs: np.ndarray, counts) -> dict[int, np.ndarray]:
    """The forest's late chances after its first T trees, for each T in counts.

    outputs: (trees, rows) late chance of each tree. A running total divided by T.
    """
    total = np.cumsum(outputs, axis=0)
    return {t: total[t - 1] / t for t in counts if t <= len(outputs)}


def oob_running_auc(model: ClassificationForest, X: np.ndarray, y: np.ndarray, counts) -> dict:
    """The out-of-bag AUC of the forest made of its first T trees, for each T in counts."""
    n = len(X)
    total, seen = np.zeros(n), np.zeros(n)
    result = {}
    for t, (tree, rows) in enumerate(
        zip(model.estimators_, model.estimators_samples_, strict=True), start=1
    ):
        oob = np.bincount(rows, minlength=n) == 0
        total[oob] += model._tree_output(tree, X[oob])[:, 1]
        seen[oob] += 1
        if t in counts:
            known = seen > 0
            result[t] = (roc_auc_by_ranks(y[known], total[known] / seen[known]), known.mean())
    return result


def mean_tree_correlation(outputs: np.ndarray) -> float:
    """The average correlation between the predictions of two different trees (rho)."""
    c = np.corrcoef(outputs)
    off = ~np.eye(len(outputs), dtype=bool)  # every pair of two different trees
    return float(np.nanmean(c[off]))


# ---------------------------------------------------------------------------------------------
# The parts
# ---------------------------------------------------------------------------------------------


def part0() -> None:
    """A bootstrap sample of eight orders, by hand."""
    print("0. A bootstrap sample of eight orders (seed 0)")
    names = np.array(list("ABCDEFGH"))
    rows, oob = bootstrap_rows(8, np.random.default_rng(0))
    print(f"   drawn (with replacement): {' '.join(names[rows])}")
    print(f"   never drawn (out of bag): {' '.join(names[oob])}  ({oob.mean():.0%} of the rows)")
    for n in (8, 57_317):
        print(f"   share left out on average, (1 - 1/n)^n for n = {n:,}: {(1 - 1 / n) ** n:.4f}")
    print(f"   1/e = {np.exp(-1):.4f}")


def part1(X, y, Xv, yv) -> None:
    """One tree is unstable; a forest is not."""
    print("\n1. Remove 1% of the fit orders at random (20 times) and grow again")
    n = len(X)
    removed = round(0.01 * n)
    keeps = []
    for r in range(20):
        keep = np.ones(n, dtype=bool)
        keep[np.random.default_rng(100 + r).choice(n, removed, replace=False)] = False
        keeps.append(keep)
    print(f"   {removed} of {n:,} orders removed each time")

    for name, settings in (("depth-5 tree", {"max_depth": 5}), ("full tree", {})):
        base = ClassificationTree(**settings).fit(X, y)
        p0 = late(base, Xv)
        trees = grow_many_trees([(settings, X[k], y[k]) for k in keeps])
        firsts = [first_difference(base, t) for t in trees]
        moved = [np.abs(late(t, Xv) - p0).mean() for t in trees]
        aucs = [roc_auc_by_ranks(yv, late(t, Xv)) for t in trees]
        changed_top = sum(d is not None and d <= 2 for d in firsts)
        print(
            f"   {name:<13} first changed question at depth: "
            f"{', '.join('-' if d is None else str(d) for d in firsts)}"
        )
        print(
            f"   {'':<13} changed in the first 3 levels (7 questions): {changed_top} of 20; "
            f"root changed: {sum(d == 0 for d in firsts)} of 20; identical: "
            f"{sum(d is None for d in firsts)} of 20"
        )
        print(
            f"   {'':<13} validation: chance of late moved by {np.mean(moved):.4f} on average "
            f"(largest {max(moved):.4f}); AUC {min(aucs):.4f} to {max(aucs):.4f}"
        )

    # The same 1% removals for a forest of 100 full trees (scikit-learn's default settings).
    for name, settings in (
        ("forest, 100 full trees, max_features=1", {"max_features": 1}),
        ("forest, 100 trees, min_samples_leaf=800", {"max_features": 1, "min_samples_leaf": 800}),
    ):
        base = forest(n_estimators=100, **settings).fit(X, y)
        p0 = late(base, Xv)
        other_seed = ClassificationForest(
            n_estimators=100, random_state=SEED + 1, n_jobs=JOBS, **settings
        ).fit(X, y)
        moved, aucs = [], []
        for keep in keeps[:5]:  # 5 removals: each forest is 100 trees
            p = late(forest(n_estimators=100, **settings).fit(X[keep], y[keep]), Xv)
            moved.append(np.abs(p - p0).mean())
            aucs.append(roc_auc_by_ranks(yv, p))
        print(
            f"   {name}: 1% removed (5 times) moved the chance of late by "
            f"{np.mean(moved):.4f} on average; AUC {min(aucs):.4f} to {max(aucs):.4f} "
            f"(unchanged orders: {roc_auc_by_ranks(yv, p0):.4f}); another seed on the same "
            f"orders moved it by {np.abs(late(other_seed, Xv) - p0).mean():.4f}"
        )

    # A smaller training set: 5,000 orders, where the top of a tree moves more.
    rng = np.random.default_rng(0)
    small = rng.choice(n, 5_000, replace=False)
    Xs, ys = X[small], y[small]
    base = ClassificationTree(max_depth=5).fit(Xs, ys)
    tasks = []
    for r in range(20):
        keep = np.ones(5_000, dtype=bool)
        keep[np.random.default_rng(100 + r).choice(5_000, 50, replace=False)] = False
        tasks.append(({"max_depth": 5}, Xs[keep], ys[keep]))
    firsts = [first_difference(base, t) for t in grow_many_trees(tasks)]
    print(
        f"   5,000 orders, 50 removed, depth-5 tree: first change at depth "
        f"{', '.join('-' if d is None else str(d) for d in firsts)}; root changed "
        f"{sum(d == 0 for d in firsts)} of 20, first 3 levels {sum(d is not None and d <= 2 for d in firsts)} of 20"
    )


def part3(X, y, Xv, yv, chosen: dict) -> None:
    """Adding trees one by one, and the out-of-bag score."""
    print("\n3. From 1 to 200 trees: validation AUC, accuracy, Leo's list, out-of-bag AUC")
    always_on_time = 1 - yv.mean()
    print(f"   (accuracy of always saying 'on time' on validation: {always_on_time:.4f})")
    for name, settings in (
        ("full trees, max_features=1 (scikit-learn's defaults)", {"max_features": 1}),
        (f"chosen settings {chosen}", chosen),
    ):
        start = time.perf_counter()
        model = forest(n_estimators=200, **settings).fit(X, y)
        print(
            f"   {name}: 200 trees grown in {time.perf_counter() - start:.1f} s ({JOBS} processes)"
        )
        outputs = model.tree_outputs(Xv)[:, :, 1]
        scores = running_mean_scores(outputs, TREE_COUNTS)
        oob = oob_running_auc(model, X, y, TREE_COUNTS)
        print(
            "     trees  AUC val  accuracy  Leo's list fair (table order)  distinct scores  OOB AUC (rows with an OOB prediction)"
        )
        for t in TREE_COUNTS:
            s = scores[t]
            accuracy = np.mean((s > 0.5) == yv)
            print(
                f"     {t:>5}  {roc_auc_by_ranks(yv, s):.4f}   {accuracy:.4f}    {caught_fair(yv, s):7.1f} "
                f"({caught_table_order(yv, s):>3})              {len(np.unique(s)):>6,}        "
                f"{oob[t][0]:.4f} ({oob[t][1]:.1%})"
            )
        print(
            f"     OOB share of the rows per tree: "
            f"{np.mean([np.mean(np.bincount(r, minlength=len(X)) == 0) for r in model.estimators_samples_]):.4f}"
        )

    # Is the out-of-bag score honest? Compare with a random hold-out from the SAME months.
    rng = np.random.default_rng(1)
    hold = rng.uniform(size=len(X)) < 0.2
    model = forest(n_estimators=100, oob_score=True, **chosen).fit(X[~hold], y[~hold])
    oob_auc = roc_auc_by_ranks(y[~hold], model.oob_decision_function_[:, 1])
    hold_auc = roc_auc_by_ranks(y[hold], late(model, X[hold]))
    val_auc = roc_auc_by_ranks(yv, late(model, Xv))
    print(
        f"   chosen settings on 80% of the fit orders ({(~hold).sum():,}): OOB AUC {oob_auc:.4f}, "
        f"random 20% hold-out of the same months ({hold.sum():,}) {hold_auc:.4f}, "
        f"validation months {val_auc:.4f}"
    )
    print(
        f"   OOB accuracy {model.oob_score_:.4f}; always 'on time' on those rows "
        f"{1 - y[~hold].mean():.4f}"
    )


def part2(X, y, Xv, yv) -> tuple[dict, list[dict]]:
    """max_features times min_samples_leaf, 100 trees each, on validation."""
    print("\n2. max_features x min_samples_leaf, 100 trees each (validation months)")
    print(
        "   leaf  max_f   AUC val  Leo fair  OOB AUC  one tree (mean AUC)  rho    "
        "roots on distance  seconds"
    )
    rows = []
    for leaf in LEAF_SIZES:
        for k in (1, 2, 3):
            start = time.perf_counter()
            model = forest(n_estimators=100, max_features=k, min_samples_leaf=leaf, oob_score=True)
            model.fit(X, y)
            seconds = time.perf_counter() - start
            outputs = model.tree_outputs(Xv)[:, :, 1]
            p = outputs.mean(axis=0)
            row = {
                "min_samples_leaf": leaf,
                "max_features": k,
                "val_auc": roc_auc_by_ranks(yv, p),
                "fair": caught_fair(yv, p),
                "oob_auc": roc_auc_by_ranks(y, model.oob_decision_function_[:, 1]),
                "tree_auc": float(np.mean([roc_auc_by_ranks(yv, o) for o in outputs])),
                "rho": mean_tree_correlation(outputs),
                "roots_distance": float(
                    np.mean([t.nodes_.column[0] == 0 for t in model.estimators_])
                ),
            }
            rows.append(row)
            print(
                f"   {leaf:>4}  {k:>5}   {row['val_auc']:.4f}   {row['fair']:6.1f}   "
                f"{row['oob_auc']:.4f}   {row['tree_auc']:.4f}               "
                f"{row['rho']:.3f}  {row['roots_distance']:>6.0%}             {seconds:5.1f}"
            )
    best = max(rows, key=lambda r: r["val_auc"])
    best_oob = max(rows, key=lambda r: r["oob_auc"])
    chosen = {"max_features": best["max_features"], "min_samples_leaf": best["min_samples_leaf"]}
    print(f"   chosen (highest validation AUC): {chosen}, AUC {best['val_auc']:.4f}")
    print(
        f"   the out-of-bag AUC would have chosen max_features={best_oob['max_features']}, "
        f"min_samples_leaf={best_oob['min_samples_leaf']} (OOB {best_oob['oob_auc']:.4f}, "
        f"validation {best_oob['val_auc']:.4f})"
    )
    return chosen, rows


def part4(X, y, Xv, yv, chosen: dict) -> None:
    """The chosen forest against the depth-5 tree and the logistic regression."""
    print("\n4. On the validation months: the chosen forest, the depth-5 tree, the course's model")
    f = late(forest(n_estimators=100, **chosen).fit(X, y), Xv)
    t = late(ClassificationTree(max_depth=5).fit(X, y), Xv)
    logistic = build_pipeline().fit(pd.DataFrame(X, columns=FEATURES), y)
    v = logistic.predict_proba(pd.DataFrame(Xv, columns=FEATURES))[:, 1]
    for name, s in (("forest (chosen)", f), ("tree, max_depth=5", t), ("logistic regression", v)):
        print(
            f"   {name:<22} AUC {roc_auc_by_ranks(yv, s):.4f}  Leo's list fair "
            f"{caught_fair(yv, s):6.1f} (table order {caught_table_order(yv, s)})"
        )
    for name, other in (("tree", t), ("logistic", v)):
        low, high = paired_auc_range(yv, f, other)
        diff = roc_auc_by_ranks(yv, f) - roc_auc_by_ranks(yv, other)
        print(
            f"   forest - {name:<8}: AUC {diff:+.4f}, 95% paired bootstrap range "
            f"{low:+.4f} to {high:+.4f} (1,000 draws, seed 0)"
        )


def part5(X, y, Xv, yv, chosen: dict) -> None:
    """Our forest against scikit-learn's: scores and time."""
    print("\n5. Against scikit-learn's RandomForestClassifier (100 trees, seed 0)")
    for name, settings in (("chosen", chosen), ("full trees", {"max_features": 1})):
        ours = forest(n_estimators=100, oob_score=True, **settings).fit(X, y)
        theirs = RandomForestClassifier(
            n_estimators=100, oob_score=True, random_state=SEED, n_jobs=JOBS, **settings
        ).fit(X, y)
        print(
            f"   {name:<10} {settings}: validation AUC ours {roc_auc_by_ranks(yv, late(ours, Xv)):.4f}, "
            f"scikit-learn {roc_auc_by_ranks(yv, late(theirs, Xv)):.4f}; OOB AUC ours "
            f"{roc_auc_by_ranks(y, ours.oob_decision_function_[:, 1]):.4f}, scikit-learn "
            f"{roc_auc_by_ranks(y, theirs.oob_decision_function_[:, 1]):.4f}; OOB accuracy "
            f"{ours.oob_score_:.4f} / {theirs.oob_score_:.4f}; leaves per tree "
            f"{np.mean([t.n_leaves for t in ours.estimators_]):.0f} / "
            f"{np.mean([t.get_n_leaves() for t in theirs.estimators_]):.0f}"
        )
    print("   time to grow 100 trees, medians of 3 runs:")
    cases = [("chosen", chosen, (1, 4, 16)), ("full trees", {"max_features": 1}, (4, 16))]
    for name, settings, jobs in cases:
        for n_jobs in jobs:
            seconds = median_seconds(
                lambda n_jobs=n_jobs, settings=settings: ClassificationForest(
                    n_estimators=100, random_state=SEED, n_jobs=n_jobs, **settings
                ).fit(X, y)
            )
            print(f"     {name:<10} ours, {n_jobs:>2} process(es) (fork)   {seconds:8.2f} s")
        if name == "chosen":  # the same with clean processes that import this script again
            seconds = median_seconds(
                lambda settings=settings: ClassificationForest(
                    n_estimators=100,
                    random_state=SEED,
                    n_jobs=JOBS,
                    start_method="forkserver",
                    **settings,
                ).fit(X, y)
            )
            print(f"     {name:<10} ours, {JOBS} processes (forkserver) {seconds:8.2f} s")
        for n_jobs in (1, 4, 16):
            seconds = median_seconds(
                lambda n_jobs=n_jobs, settings=settings: RandomForestClassifier(
                    n_estimators=100, random_state=SEED, n_jobs=n_jobs, **settings
                ).fit(X, y)
            )
            print(f"     {name:<10} scikit-learn, n_jobs={n_jobs:>2} (threads) {seconds:8.2f} s")
    one = forest(n_estimators=100, **chosen).fit(X, y)
    sk = RandomForestClassifier(n_estimators=100, random_state=SEED, n_jobs=1, **chosen).fit(X, y)
    a = median_seconds(lambda: one.predict_proba(Xv))
    b = median_seconds(lambda: sk.predict_proba(Xv))
    print(
        f"     predict {len(Xv):,} orders with 100 trees: ours {a * 1000:.0f} ms, "
        f"scikit-learn (n_jobs=1) {b * 1000:.0f} ms"
    )


def part6(orders: pd.DataFrame, chosen: dict) -> None:
    """The exam, once; then why the summer is hard for every tree."""
    print("\n6. The exam, once: retrained on every order before 1 June 2018")
    when = orders[TIME_COLUMN]
    train, exam = orders[when < CUT_DATE], orders[when >= CUT_DATE]
    X, y = train[FEATURES].to_numpy(float), train[LABEL].to_numpy().astype(int)
    Xe, ye = exam[FEATURES].to_numpy(float), exam[LABEL].to_numpy().astype(int)
    model = forest(n_estimators=100, **chosen).fit(X, y)
    e = late(model, Xe)
    tree = ClassificationTree(max_depth=5).fit(X, y)
    te = late(tree, Xe)
    logistic = build_pipeline().fit(train[FEATURES], train[LABEL])
    le = logistic.predict_proba(exam[FEATURES])[:, 1]
    print(f"   {len(y):,} training orders, {len(ye):,} exam orders ({ye.mean():.2%} late)")
    for name, s in (
        (f"forest {chosen}", e),
        ("tree, max_depth=5", te),
        ("logistic regression (course)", le),
    ):
        print(
            f"   {name:<52} exam AUC {roc_auc_by_ranks(ye, s):.6f}  Leo's list fair "
            f"{caught_fair(ye, s):6.1f} (table order {caught_table_order(ye, s)})"
        )
    low, high = paired_auc_range(ye, e, le)
    print(
        f"   forest - logistic on the exam: AUC {roc_auc_by_ranks(ye, e) - roc_auc_by_ranks(ye, le):+.4f}, "
        f"95% paired bootstrap range {low:+.4f} to {high:+.4f}"
    )

    print("\n   After the exam, to understand it (none of this is used to choose):")
    outputs = model.tree_outputs(Xe)[:, :, 1]
    scores = running_mean_scores(outputs, (1, 2, 5, 10, 20, 50, 100))
    line = ", ".join(f"{t}: {roc_auc_by_ranks(ye, s):.4f}" for t, s in scores.items())
    print(f"   exam AUC of the chosen forest by number of trees: {line}")
    print(
        f"   the 100 trees alone: exam AUC from {min(roc_auc_by_ranks(ye, o) for o in outputs):.4f} "
        f"to {max(roc_auc_by_ranks(ye, o) for o in outputs):.4f}"
    )
    for k in (1, 2, 3):
        other = forest(
            n_estimators=100, max_features=k, min_samples_leaf=chosen["min_samples_leaf"]
        )
        print(
            f"   max_features={k}, min_samples_leaf={chosen['min_samples_leaf']}: exam AUC "
            f"{roc_auc_by_ranks(ye, late(other.fit(X, y), Xe)):.4f}"
        )
    full = forest(n_estimators=100, max_features=1).fit(X, y)
    print(
        f"   100 full trees (scikit-learn's defaults): exam AUC {roc_auc_by_ranks(ye, late(full, Xe)):.4f}"
    )
    month = exam[TIME_COLUMN].dt.month.to_numpy()
    for m, label in ((6, "June"), (7, "July"), (8, "August")):
        rows = month == m
        print(
            f"   {label:<7} {rows.sum():>5,} orders, {ye[rows].mean():.2%} late: forest AUC "
            f"{roc_auc_by_ranks(ye[rows], e[rows]):.4f}, logistic {roc_auc_by_ranks(ye[rows], le[rows]):.4f}"
        )
    near = Xe[:, 0] <= 263.634  # the first question of 'A decision tree: the best question'
    train_near = X[:, 0] <= 263.634
    print("   near (<= 263.6 km) and far orders: late share, and what the forest predicted")
    for name, rows_t, rows_e in (
        ("near", train_near, near),
        ("far", ~train_near & ~np.isnan(X[:, 0]), ~near & ~np.isnan(Xe[:, 0])),
    ):
        print(
            f"     {name:<5} training {y[rows_t].mean():.2%} late | exam {ye[rows_e].mean():.2%} late, "
            f"forest predicted {e[rows_e].mean():.2%}, logistic {le[rows_e].mean():.2%}"
        )

    print("\n   What changed in the data: orders by month of purchase (near = <= 263.6 km)")
    o = orders[orders[TIME_COLUMN] >= "2017-06-01"].copy()
    o["month"] = o[TIME_COLUMN].dt.strftime("%Y-%m")
    o["near"] = o["distance_km"] <= 263.634
    o["days"] = (o["order_delivered_customer_date"] - o[TIME_COLUMN]).dt.total_seconds() / 86_400
    print(
        "     month    orders  late   near share  late near  late far  promised near/far (median)  took near/far (median days)"
    )
    for m, d in o.groupby("month"):
        nd, fd = d[d["near"]], d[~d["near"] & d["distance_km"].notna()]
        print(
            f"     {m}  {len(d):>6,}  {d[LABEL].mean():5.1%}  {d['near'].mean():6.1%}      "
            f"{nd[LABEL].mean():6.1%}    {fd[LABEL].mean():6.1%}    "
            f"{nd['promised_days'].median():4.0f} / {fd['promised_days'].median():4.0f}                 "
            f"{nd['days'].median():5.1f} / {fd['days'].median():5.1f}"
        )


def part7(orders: pd.DataFrame) -> None:
    """A forest for a number: the days from purchase to arrival."""
    print("\n7. A regression forest: the days from purchase to arrival")
    days = (
        orders["order_delivered_customer_date"] - orders[TIME_COLUMN]
    ).dt.total_seconds() / 86_400
    known = orders[FEATURES].notna().all(axis=1)  # the same orders as 142's lab part 4
    when = orders[TIME_COLUMN]
    fit = (when < VALIDATION_START) & known
    val = (when >= VALIDATION_START) & (when < CUT_DATE) & known
    X, y = orders.loc[fit, FEATURES].to_numpy(float), days[fit].to_numpy()
    Xv, yv = orders.loc[val, FEATURES].to_numpy(float), days[val].to_numpy()

    def rmse(truth, guess):
        return float(np.sqrt(np.mean((truth - guess) ** 2)))

    tree = RegressionTree(min_samples_leaf=800).fit(X, y)
    print(
        f"   {len(y):,} fit orders, {len(yv):,} validation orders; "
        f"tree min_samples_leaf=800 (142's best): validation RMSE {rmse(yv, tree.predict(Xv)):.3f}"
    )
    for k in (1.0, 1):
        for leaf in (50, 200, 800):
            model = RegressionForest(
                n_estimators=100,
                max_features=k,
                min_samples_leaf=leaf,
                oob_score=True,
                random_state=SEED,
                n_jobs=JOBS,
            ).fit(X, y)
            print(
                f"   forest max_features={k!s:<4} min_samples_leaf={leaf:<4} validation RMSE "
                f"{rmse(yv, model.predict(Xv)):.3f}, OOB R^2 {model.oob_score_:.4f}"
            )


def main() -> None:
    part0()
    orders = load_examples()  # one query; only reads
    when = orders[TIME_COLUMN]
    fit = orders[when < VALIDATION_START]
    val = orders[(when >= VALIDATION_START) & (when < CUT_DATE)]
    X, y = fit[FEATURES].to_numpy(float), fit[LABEL].to_numpy().astype(int)
    Xv, yv = val[FEATURES].to_numpy(float), val[LABEL].to_numpy().astype(int)
    print(
        f"\n   fit orders {len(y):,} ({y.mean():.2%} late), validation {len(yv):,} ({yv.mean():.2%} late)"
    )
    part1(X, y, Xv, yv)
    chosen, _ = part2(X, y, Xv, yv)
    part3(X, y, Xv, yv, chosen)
    part4(X, y, Xv, yv, chosen)
    part5(X, y, Xv, yv, chosen)
    part6(orders, chosen)
    part7(orders)


if __name__ == "__main__":
    main()
