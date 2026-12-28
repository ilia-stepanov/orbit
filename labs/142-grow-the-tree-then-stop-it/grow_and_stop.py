"""Grow the tree, then stop it. A whole decision tree on the late-delivery orders: how a tree
with no brakes learns its training orders by heart, what each brake does, what pruning keeps,
a tree that predicts a number, the course's logistic regression next to it, and the speed of
our tree against scikit-learn's.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/142-grow-the-tree-then-stop-it/grow_and_stop.py

It takes about five minutes on our server. Part 0 needs no database; the other parts read
the shop's database (only read: nothing is written). No graphics card. OPENBLAS_NUM_THREADS=1
and OMP_NUM_THREADS=1 keep NumPy and scikit-learn on one thread each, so the timings do not
depend on how busy the other processors of the server are. Nothing here is random: two runs
print the same numbers, except the timings (and, in theory, a last digit if the database
returns a distance rounded differently, as 'Which model is the real one? A registry' found).

It uses the finished code, src/scratch/tree/tree.py, not your gym task.

The three periods (the honest setup of 'Track every experiment'):
    fit         orders bought before 1 March 2018 (57,317): every tree learns from these
    validation  orders of March to May 2018 (20,550): every choice is made here
    exam        orders of June to August 2018 (18,603): looked at ONCE, in part 6, for the
                one tree chosen on validation, retrained on all orders before 1 June 2018

What the script does:
    0. The page's eight made-up orders: the full tree drawn as text, and its pruning path
       (the weakest link, worked by hand on the page).
    1. A tree with no brakes on the fit orders: its size, its AUC on the orders it learned
       from and on validation; then max_depth from 1 to the full depth: the overfitting curve
       (AUC and Leo's list on validation), drawn as text.
    2. The other brakes, one at a time: min_samples_leaf, min_samples_split,
       min_impurity_decrease. Leaves, depth, validation AUC and Leo's list for each.
    3. Pruning: the cost-complexity path of the full tree, 40 alphas scored on validation,
       the best one, and the tree it keeps (its top drawn as text).
    4. A regression tree for a number: the days a delivery takes (purchase to arrival),
       against the average and the straight line of 'Linear regression in one formula', by
       depth and by min_samples_leaf, on the orders with all three inputs known.
    5. The course's logistic regression on the same validation months, next to the best tree
       of each brake, and the choice for the exam.
    6. The exam, once: the chosen tree, retrained on the 77,867 orders before 1 June 2018,
       against the course's model on the 18,603 summer orders; and the first question of the
       tree on the summer (the near/far turn of 'A decision tree: the best question').
    7. The speed: our tree against scikit-learn's DecisionTreeClassifier, fit, predict and
       pruning path, medians of 3 runs, one thread.

Words used below:
    AUC            ROC-AUC ('ROC-AUC by hand'): the chance that a random late order gets a
                   higher score than a random on-time order; 0.5 = a coin, 1 = perfect
    Leo's list     the riskiest 5% of the orders, whom Leo's team calls; "caught" = how many
                   of them were late. On validation 5% is 1,028 orders, on the exam 930
    ties           a tree gives every order of a leaf the same score; when the 5% cut falls
                   inside a leaf, caught_in_top() (the course's rule) takes the tied orders
                   in table order; "fair" is the average over a random order of the ties
    leaf, depth    a node without a question; the number of questions from the root
    brake          a stopping rule: max_depth, min_samples_split, min_samples_leaf,
                   min_impurity_decrease (see src/scratch/tree/tree.py)
    alpha          the price of one leaf in cost-complexity pruning
    RMSE           root mean squared error, a typical size of an error, in days
"""

import statistics
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import build_pipeline, caught_in_top, load_examples
from scratch.metrics.roc import roc_auc_by_ranks
from scratch.tree.tree import ClassificationTree, RegressionTree

CALL_SHARE = 0.05  # Leo's team calls one order in twenty
DEPTHS = (1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 30, None)  # None = no limit
LEAF_SIZES = (1, 5, 20, 50, 100, 200, 400, 800, 1600, 3200)
SPLIT_SIZES = (2, 20, 100, 500, 2_000, 8_000)
DECREASES = (0.0, 1e-6, 3e-6, 1e-5, 3e-5, 1e-4)


def median_seconds(function, repeats: int = 3) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def caught_fair(labels: np.ndarray, scores: np.ndarray, share: float) -> float:
    """Leo's list with ties shared fairly: the late orders expected among the top `share`.

    The orders above the cut score count fully; of the orders exactly at the cut score, only
    as many as there are places left are called, so they count in proportion.
    """
    k = round(share * len(labels))
    cut = np.sort(scores)[::-1][k - 1]  # the score of the k-th riskiest order
    above, at = scores > cut, scores == cut
    places = k - int(above.sum())
    return float(labels[above].sum() + places * labels[at].mean())


def paired_auc_range(labels, a, b, draws: int = 1_000, seed: int = 0) -> tuple[float, float]:
    """The 95% paired bootstrap range of AUC(a) - AUC(b) ('Is the difference real?').

    Each draw takes len(labels) orders at random with replacement, the SAME orders for both
    models, and computes the difference of their AUCs; the range is the middle 95% of draws.
    """
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(draws):
        rows = rng.integers(0, len(labels), len(labels))
        diffs.append(
            roc_auc_by_ranks(labels[rows], a[rows]) - roc_auc_by_ranks(labels[rows], b[rows])
        )
    low, high = np.percentile(diffs, [2.5, 97.5])
    return float(low), float(high)


def scores_of(model, X: np.ndarray) -> np.ndarray:
    """The probability of late (class 1) for every row."""
    return model.predict_proba(X)[:, 1]


def report(name: str, tree, X_fit, y_fit, X_val, y_val) -> dict:
    """One line about one classification tree: size, AUCs, Leo's list on validation."""
    val = scores_of(tree, X_val)
    row = {
        "name": name,
        "leaves": tree.n_leaves,
        "depth": tree.depth,
        "fit_auc": roc_auc_by_ranks(y_fit, scores_of(tree, X_fit)),
        "val_auc": roc_auc_by_ranks(y_val, val),
        "caught": caught_in_top(pd.Series(y_val), val, CALL_SHARE)[1],
        "fair": caught_fair(y_val, val, CALL_SHARE),
    }
    fit_auc = f"{row['fit_auc']:.4f}"
    print(
        f"   {name:<28} leaves {row['leaves']:>6,}  depth {row['depth']:>2}  "
        f"AUC fit {fit_auc}  validation {row['val_auc']:.4f}  "
        f"Leo's list {row['caught']:>3} (fair {row['fair']:5.1f})"
    )
    return row


def text_chart(labels, series: dict[str, list[float]], low: float, high: float, rows: int = 12):
    """A small chart in characters: one column per label, one letter per series."""
    letters = {name: name[0] for name in series}
    width = 5
    for r in range(rows, -1, -1):
        level = low + (high - low) * r / rows
        line = f"   {level:5.2f} |"
        for i in range(len(labels)):
            here = [
                letters[n]
                for n, v in series.items()
                if round((v[i] - low) / (high - low) * rows) == r
            ]
            cell = "*" if len(here) > 1 else (here[0] if here else " ")
            line += cell.center(width)
        print(line.rstrip())
    print("         +" + "-" * (width * len(labels)))
    print("          " + "".join(str(lab).center(width) for lab in labels))


# ---------------------------------------------------------------------------------------------


def part0() -> None:
    """The page's eight made-up orders."""
    print("0. Eight made-up orders, sorted by distance (1 = late): the full tree")
    X = np.array([[80.0], [150.0], [230.0], [400.0], [520.0], [700.0], [1100.0], [1900.0]])
    y = np.array([0, 0, 0, 1, 0, 1, 1, 0])
    tree = ClassificationTree().fit(X, y)
    print(
        f"   {tree.n_leaves} leaves, depth {tree.depth}, every training order right: "
        f"{bool((tree.predict(X) == y).all())}"
    )
    for line in tree.to_text(["distance"]).splitlines():
        print("   " + line)
    path = tree.pruning_path()
    print("   pruning path: alpha | sum of R(leaf) | leaves")
    for a, r, n in zip(path.alphas, path.impurities, path.n_leaves, strict=True):
        print(f"     {a:.5f} | {r:.5f} | {n}")
    sk = DecisionTreeClassifier(random_state=0).cost_complexity_pruning_path(X, y)
    print(f"   scikit-learn's ccp_alphas: {np.round(sk.ccp_alphas, 5).tolist()}")


def part1(X, y, Xv, yv) -> tuple[ClassificationTree, list[dict]]:
    """No brakes, then the depth curve."""
    print(
        f"\n1. No brakes: {len(y):,} fit orders ({y.mean():.2%} late), "
        f"{len(yv):,} validation orders ({yv.mean():.2%} late)"
    )
    start = time.perf_counter()
    full = ClassificationTree().fit(X, y)
    seconds = time.perf_counter() - start
    print(
        f"   grown in {seconds:.1f} s: {full.nodes_.n_nodes:,} nodes, {full.n_leaves:,} leaves, "
        f"depth {full.depth}"
    )
    leaf_rows = full.nodes_.n_samples[full.nodes_.is_leaf]
    pure = (full.nodes_.impurity[full.nodes_.is_leaf] == 0).mean()
    print(
        f"   rows per leaf: median {np.median(leaf_rows):.0f}, {np.mean(leaf_rows == 1):.1%} of "
        f"the leaves hold 1 order; {pure:.1%} of the leaves are pure"
    )
    right = (full.predict(X) == y).mean()
    print(
        f"   training orders predicted right: {right:.2%} (always 'on time' would get "
        f"{1 - y.mean():.2%})"
    )
    report("no brakes", full, X, y, Xv, yv)
    sk = DecisionTreeClassifier(random_state=0).fit(X, y)
    print(
        f"   scikit-learn, same settings: {sk.get_n_leaves():,} leaves, depth "
        f"{sk.get_depth()}, validation AUC {roc_auc_by_ranks(yv, scores_of(sk, Xv)):.4f}"
    )
    # scikit-learn rounds the inputs to float32 (about 7 digits): two distances that differ
    # only in the 8th digit become equal for it and cannot be separated. On rounded inputs
    # the trees agree up to exact ties (two questions with the same gain).
    X32, Xv32 = X.astype(np.float32).astype(float), Xv.astype(np.float32).astype(float)
    ours5 = ClassificationTree(max_depth=5).fit(X32, y)
    sk5 = DecisionTreeClassifier(max_depth=5, random_state=0).fit(X32, y)
    same = np.array_equal(ours5.predict_proba(Xv32), sk5.predict_proba(Xv32))
    full32 = ClassificationTree().fit(X32, y).n_leaves
    sk32 = DecisionTreeClassifier(random_state=0).fit(X32, y).get_n_leaves()
    print(
        f"   on float32-rounded inputs: max_depth=5 gives the same probabilities on all "
        f"validation orders: {same}; no brakes: {full32:,} leaves against {sk32:,} (ties)"
    )

    print("\n   max_depth (the deepest a leaf may be):")
    rows = [
        report(f"max_depth={d}", ClassificationTree(max_depth=d).fit(X, y), X, y, Xv, yv)
        for d in DEPTHS
    ]
    labels = [str(d) if d else "full" for d in DEPTHS]
    print("\n   the overfitting curve: t = AUC on the fit orders, v = on validation, * = both")
    text_chart(
        labels, {"t": [r["fit_auc"] for r in rows], "v": [r["val_auc"] for r in rows]}, 0.40, 1.00
    )
    print("                                   max_depth")
    best = max(rows, key=lambda r: r["val_auc"])
    print(f"   best on validation: {best['name']}, AUC {best['val_auc']:.4f}")
    return full, rows


def part2(X, y, Xv, yv) -> list[dict]:
    """The other brakes, one at a time."""
    print("\n2. The other brakes, one at a time")
    rows = []
    print("   min_samples_leaf (the fewest orders a leaf may keep):")
    rows += [
        report(
            f"min_samples_leaf={m}", ClassificationTree(min_samples_leaf=m).fit(X, y), X, y, Xv, yv
        )
        for m in LEAF_SIZES
    ]
    print("   min_samples_split (the fewest orders a node needs to ask a question):")
    rows += [
        report(
            f"min_samples_split={m}",
            ClassificationTree(min_samples_split=m).fit(X, y),
            X,
            y,
            Xv,
            yv,
        )
        for m in SPLIT_SIZES
    ]
    print("   min_impurity_decrease (the least weighted gain a question must bring):")
    rows += [
        report(
            f"min_impurity_decrease={m:g}",
            ClassificationTree(min_impurity_decrease=m).fit(X, y),
            X,
            y,
            Xv,
            yv,
        )
        for m in DECREASES
    ]
    return rows


def part3(full: ClassificationTree, X, y, Xv, yv) -> dict:
    """Cost-complexity pruning of the full tree, alpha chosen on validation."""
    print("\n3. Pruning the full tree (cost-complexity, the weakest link)")
    start = time.perf_counter()
    path = full.pruning_path()
    print(
        f"   the path: {len(path.alphas):,} cuts from {path.n_leaves[0]:,} leaves down to 1, "
        f"computed in {time.perf_counter() - start:.2f} s"
    )
    for i in (1, 2, 3):
        print(f"     cut {i}: alpha {path.alphas[i]:.3g}, leaves {path.n_leaves[i]:,}")
    # 40 points of the path, spread evenly over the logarithm of the number of leaves.
    wanted = np.unique(np.geomspace(1, path.n_leaves[0], 40).round().astype(int))
    picks = sorted({int(np.argmin(np.abs(path.n_leaves - w))) for w in wanted})
    rows = []
    print("   alpha        leaves  AUC fit  validation  Leo's list (fair)")
    for i in picks:
        alpha = float(path.alphas[i])
        tree = full.pruned(alpha)
        v = scores_of(tree, Xv)
        row = {
            "alpha": alpha,
            "leaves": tree.n_leaves,
            "depth": tree.depth,
            "fit_auc": roc_auc_by_ranks(y, scores_of(tree, X)),
            "val_auc": roc_auc_by_ranks(yv, v),
            "caught": caught_in_top(pd.Series(yv), v, CALL_SHARE)[1],
            "fair": caught_fair(yv, v, CALL_SHARE),
        }
        rows.append(row)
        print(
            f"   {alpha:10.3g}  {row['leaves']:>6,}  {row['fit_auc']:.4f}   {row['val_auc']:.4f}"
            f"      {row['caught']:>3} ({row['fair']:5.1f})"
        )
    best = max(rows, key=lambda r: r["val_auc"])
    best["name"] = f"ccp_alpha={best['alpha']:.3g}"
    print(
        f"   best on validation: alpha {best['alpha']:.4g}, {best['leaves']} leaves, depth "
        f"{best['depth']}, AUC {best['val_auc']:.4f}, Leo's list {best['caught']}"
    )
    print("   the pruned tree, top three levels:")
    text = full.pruned(best["alpha"]).to_text(FEATURES, max_depth=2)
    for line in text.splitlines():
        print("     " + line)
    sk = DecisionTreeClassifier(random_state=0).fit(X, y).cost_complexity_pruning_path(X, y)
    print(f"   scikit-learn's path on its own full tree: {len(sk.ccp_alphas):,} cuts")
    return best


def part4(orders: pd.DataFrame) -> None:
    """A regression tree for the days a delivery takes."""
    print("\n4. A regression tree: the days from purchase to arrival")
    days = (
        orders["order_delivered_customer_date"] - orders[TIME_COLUMN]
    ).dt.total_seconds() / 86_400
    known = orders[FEATURES].notna().all(axis=1)  # the line needs all three inputs
    when = orders[TIME_COLUMN]
    fit = (when < VALIDATION_START) & known
    val = (when >= VALIDATION_START) & (when < CUT_DATE) & known
    X, y = orders.loc[fit, FEATURES].to_numpy(float), days[fit].to_numpy()
    Xv, yv = orders.loc[val, FEATURES].to_numpy(float), days[val].to_numpy()
    print(
        f"   {len(y):,} fit orders (mean {y.mean():.2f} days), {len(yv):,} validation orders "
        f"(mean {yv.mean():.2f} days); orders with a missing input left out for the line"
    )

    def rmse(truth, guess):
        return float(np.sqrt(np.mean((truth - guess) ** 2)))

    def mae(truth, guess):
        return float(np.mean(np.abs(truth - guess)))

    print(
        f"   always the fit average ({y.mean():.2f}): validation RMSE {rmse(yv, y.mean()):.3f}, "
        f"MAE {mae(yv, y.mean()):.3f}"
    )
    line = LinearRegression().fit(X, y)
    print(
        f"   straight line (3 inputs):   fit RMSE {rmse(y, line.predict(X)):.3f}, validation "
        f"RMSE {rmse(yv, line.predict(Xv)):.3f}, MAE {mae(yv, line.predict(Xv)):.3f}"
    )
    print("   max_depth   leaves  fit RMSE  validation RMSE  MAE   mean prediction")
    for d in DEPTHS:
        tree = RegressionTree(max_depth=d).fit(X, y)
        g = tree.predict(Xv)
        print(
            f"   {str(d) if d else 'full':>9}  {tree.n_leaves:>7,}  {rmse(y, tree.predict(X)):8.3f}"
            f"  {rmse(yv, g):15.3f}  {mae(yv, g):5.3f}  {g.mean():6.2f}"
        )
    print("   min_samples_leaf  leaves  fit RMSE  validation RMSE  MAE")
    for m in LEAF_SIZES:
        tree = RegressionTree(min_samples_leaf=m).fit(X, y)
        g = tree.predict(Xv)
        print(
            f"   {m:>16,}  {tree.n_leaves:>6,}  {rmse(y, tree.predict(X)):8.3f}"
            f"  {rmse(yv, g):15.3f}  {mae(yv, g):5.3f}"
        )
    small = RegressionTree(max_depth=2).fit(X, y)
    print("   the tree of depth 2:")
    for text_line in small.to_text(FEATURES, unit="days").splitlines():
        print("     " + text_line)
    sk = DecisionTreeRegressor(max_depth=6, random_state=0).fit(X, y)
    ours = RegressionTree(max_depth=6).fit(X, y)
    on_fit = np.abs(sk.predict(X) - ours.predict(X)).max()
    on_val = np.abs(sk.predict(Xv) - ours.predict(Xv)).max()
    moved = int((np.abs(sk.predict(Xv) - ours.predict(Xv)) > 1e-9).sum())
    print(
        f"   max_depth=6 against scikit-learn: {ours.n_leaves} and {sk.get_n_leaves()} leaves; "
        f"largest difference on the fit orders {on_fit:.2g} days, on validation {on_val:.3g} "
        f"days for {moved} orders (a tie in a small leaf: another column, the same fit rows)"
    )
    fit_s = median_seconds(lambda: RegressionTree().fit(X, y))
    sk_s = median_seconds(lambda: DecisionTreeRegressor(random_state=0).fit(X, y))
    print(f"   full regression tree: ours {fit_s:.2f} s, scikit-learn {sk_s:.3f} s (medians of 3)")


def part5(X, y, Xv, yv, depth_rows, brake_rows, pruned_best) -> dict:
    """The course's logistic regression on validation, next to the best trees."""
    print("\n5. On the same validation months: the course's logistic regression and the trees")
    frame = pd.DataFrame(X, columns=FEATURES)
    model = build_pipeline().fit(frame, y)
    v = model.predict_proba(pd.DataFrame(Xv, columns=FEATURES))[:, 1]
    print(
        f"   logistic regression (course model): AUC {roc_auc_by_ranks(yv, v):.4f}, Leo's list "
        f"{caught_in_top(pd.Series(yv), v, CALL_SHARE)[1]} of {round(CALL_SHARE * len(yv)):,}"
    )
    best_depth = max(depth_rows, key=lambda r: r["val_auc"])
    best_brakes = max(brake_rows, key=lambda r: r["val_auc"])
    for row in (best_depth, best_brakes, pruned_best):
        print(
            f"   best tree, {row['name']:<26} AUC {row['val_auc']:.4f}, Leo's list "
            f"{row['caught']} (fair {row['fair']:.1f}), {row['leaves']} leaves"
        )
    chosen = max((best_depth, best_brakes, pruned_best), key=lambda r: r["val_auc"])
    print(f"   chosen for the exam (highest validation AUC): {chosen['name']}")
    # Is the lead over the logistic regression bigger than its noise? Paired bootstrap.
    tree = (
        ClassificationTree(max_depth=int(chosen["name"].split("=")[1]))
        if chosen["name"].startswith("max_depth")
        else None
    )
    if tree is not None:
        t = scores_of(tree.fit(X, y), Xv)
        low, high = paired_auc_range(yv, t, v)
        diff = roc_auc_by_ranks(yv, t) - roc_auc_by_ranks(yv, v)
        print(
            f"   tree - logistic on validation: AUC {diff:+.4f}, 95% paired bootstrap range "
            f"{low:+.4f} to {high:+.4f} (1,000 draws, seed 0)"
        )
    return chosen


def part6(orders: pd.DataFrame, chosen: dict) -> None:
    """The exam, once."""
    print("\n6. The exam, once: retrained on every order before 1 June 2018")
    when = orders[TIME_COLUMN]
    train, exam = orders[when < CUT_DATE], orders[when >= CUT_DATE]
    X, y = train[FEATURES].to_numpy(float), train[LABEL].to_numpy().astype(int)
    Xe, ye = exam[FEATURES].to_numpy(float), exam[LABEL].to_numpy().astype(int)
    name = chosen["name"]
    if name.startswith("ccp_alpha"):
        tree = ClassificationTree().fit(X, y).pruned(chosen["alpha"])
    else:
        key, value = name.split("=")
        tree = ClassificationTree(**{key: float(value) if "decrease" in key else int(value)}).fit(
            X, y
        )
    e = scores_of(tree, Xe)
    model = build_pipeline().fit(train[FEATURES], train[LABEL])
    le = model.predict_proba(exam[FEATURES])[:, 1]
    k = round(CALL_SHARE * len(ye))
    print(
        f"   {len(y):,} training orders, {len(ye):,} exam orders ({ye.mean():.2%} late), "
        f"Leo's list = {k}"
    )
    print(
        f"   tree ({name}): {tree.n_leaves} leaves, exam AUC {roc_auc_by_ranks(ye, e):.4f}, "
        f"Leo's list {caught_in_top(pd.Series(ye), e, CALL_SHARE)[1]} "
        f"(fair {caught_fair(ye, e, CALL_SHARE):.1f})"
    )
    print(
        f"   logistic regression (course model): exam AUC {roc_auc_by_ranks(ye, le):.6f}, "
        f"Leo's list {caught_in_top(pd.Series(ye), le, CALL_SHARE)[1]}"
    )
    n = tree.nodes_
    print(f"   the tree's first question: {FEATURES[n.column[0]]} <= {n.threshold[0]:.6g}")
    left = n.left[0]
    goes = tree.apply(Xe)
    in_left = (goes >= left) & (goes < n.right[0])  # preorder: the left branch is one stretch
    print(
        f"     training: yes side {n.value[left, 1]:.2%} late, no side {n.value[n.right[0], 1]:.2%}"
    )
    print(
        f"     exam:     yes side {ye[in_left].mean():.2%} late, no side {ye[~in_left].mean():.2%}"
    )


def part7(X, y, Xv) -> None:
    """Our tree against scikit-learn's: fit, predict, pruning path."""
    print(f"\n7. Speed, one thread, medians of 3 runs (fit orders: {len(y):,} rows, 3 columns)")
    cases = [
        (
            "fit, no brakes",
            lambda: ClassificationTree().fit(X, y),
            lambda: DecisionTreeClassifier(random_state=0).fit(X, y),
        ),
        (
            "fit, max_depth=6",
            lambda: ClassificationTree(max_depth=6).fit(X, y),
            lambda: DecisionTreeClassifier(max_depth=6, random_state=0).fit(X, y),
        ),
        (
            "fit, min_samples_leaf=400",
            lambda: ClassificationTree(min_samples_leaf=400).fit(X, y),
            lambda: DecisionTreeClassifier(min_samples_leaf=400, random_state=0).fit(X, y),
        ),
    ]
    for name, ours, theirs in cases:
        a, b = median_seconds(ours), median_seconds(theirs)
        print(
            f"   {name:<28} ours {a * 1000:9.1f} ms   scikit-learn {b * 1000:7.1f} ms   "
            f"{a / b:5.1f} times"
        )
    full = ClassificationTree().fit(X, y)
    sk = DecisionTreeClassifier(random_state=0).fit(X, y)
    a = median_seconds(lambda: full.predict_proba(Xv))
    b = median_seconds(lambda: sk.predict_proba(Xv))
    print(
        f"   {'predict 20,550 orders':<28} ours {a * 1000:9.1f} ms   scikit-learn {b * 1000:7.1f} ms"
    )
    a = median_seconds(full.pruning_path)
    b = median_seconds(lambda: sk.cost_complexity_pruning_path(X, y))
    print(
        f"   {'pruning path (+ fit for sk)':<28} ours {a * 1000:9.1f} ms   scikit-learn {b * 1000:7.1f} ms"
    )


def main() -> None:
    part0()
    orders = load_examples()  # one query; only reads
    when = orders[TIME_COLUMN]
    fit = orders[when < VALIDATION_START]
    val = orders[(when >= VALIDATION_START) & (when < CUT_DATE)]
    X, y = fit[FEATURES].to_numpy(float), fit[LABEL].to_numpy().astype(int)
    Xv, yv = val[FEATURES].to_numpy(float), val[LABEL].to_numpy().astype(int)
    full, rows_depth = part1(X, y, Xv, yv)
    brake_rows = part2(X, y, Xv, yv)
    pruned_best = part3(full, X, y, Xv, yv)
    part4(orders)
    chosen = part5(X, y, Xv, yv, rows_depth, brake_rows, pruned_best)
    part6(orders, chosen)
    part7(X, y, Xv)


if __name__ == "__main__":
    main()
