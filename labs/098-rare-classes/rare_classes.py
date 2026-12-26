"""Rare classes: Orbit Pay's fraud model trained three ways, as it is, weighted, resampled.

Run (from the project folder, ~/orbit), after downloading the fraud data once (the command is
in 'ROC or precision-recall?' and in src/orbit/models/fraud/data.py):

    uv run python labs/098-rare-classes/rare_classes.py

It takes about five minutes, most of it the bootstraps of parts 3 and 8. No graphics card, no
database. Every random step has a fixed seed (written next to it), so two runs print the same
numbers, except the training times.

It uses the finished code: src/orbit/models/fraud/ (the loader, the split by time and the plain
model of 'ROC or precision-recall?', and imbalance.py of this page: the "balanced" weights,
undersampling and the prior-shift correction), src/scratch/metrics/ (average precision and
point_at_recall from pr.py, ROC-AUC from roc.py, the percentile interval from bootstrap.py)
and the cost matrix of 'The threshold is a business decision'
(src/orbit/models/delivery/threshold.py). scikit-learn checks the log loss and the Brier score.

What the script does:
    1. The training payments: how rare the frauds are, and the class weights that "balanced"
       computes, by hand and by scikit-learn.
    2. Trains the same model (StandardScaler + LogisticRegression, scikit-learn's default
       alpha=1.0) seven ways: as it is; weighted ("balanced", and a weight of 10 chosen by
       hand); undersampled (1 in 50 legitimate payments kept, and as many as there are
       frauds); oversampled (frauds repeated at random until there are as many as legitimate
       payments); SMOTE, written here in a few lines (new made-up frauds between a fraud and
       one of its 5 nearest frauds). For each: rows, share of frauds, solver rounds, and the
       training time (median of 5 fits).
    3. The ranking on the exam: ROC-AUC and average precision of each way, with 95% bootstrap
       intervals (1,000 draws, seed 0), and the paired difference from the plain model on the
       same draws: is any gain real?
    4. The probabilities on the exam: mean predicted probability next to the share of frauds,
       log loss, Brier score, and how many payments pass 0.5.
    5. Moving the threshold: the threshold each way needs for recall 0.8; the plain model with
       the threshold that flags as many payments as the "balanced" model at 0.5.
    6. The prior-shift correction (Dal Pozzolo and others, 2015) worked on one number, checked
       against the intercept shift of a logistic regression, and applied to every way.
    7. A threshold chosen by cost, as in 'The threshold is a business decision', with prices
       for Orbit Pay: what happens when the break-even rule meets pushed-up probabilities.
    8. Another period: all seven ways trained on hours 0 to 32 and scored on hours 32 to 40
       (inside the training payments: the exam stays untouched), with the same bootstrap, to
       see whether a gain or a loss of part 3 comes back.
    9. Undersampling depends on luck: ten seeds of each undersampling.

Words used below:
    positive        a fraud (1); negative: a legitimate payment (0)
    base rate       the share of frauds among the payments
    class weight    how much one example of a class counts in the loss
    undersampling   dropping some examples of the common class before training
    oversampling    repeating (or making up) examples of the rare class before training
    SMOTE           Synthetic Minority Over-sampling Technique: makes up new rare examples on
                    the straight line between a rare example and one of its nearest rare
                    neighbours
    beta            the share of legitimate payments kept, or for weights w_0 / w_1: how much
                    the training data's odds of fraud were multiplied by (1 / beta)
    ROC-AUC         the chance that a random fraud gets a higher score than a random
                    legitimate payment ('ROC-AUC by hand')
    average precision (AP)  the mean precision at the places of the frauds in the sorted list
                    ('ROC or precision-recall?')
    log loss        the mean of -ln(probability given to what really happened)
    Brier score     the mean of (probability - truth) squared, truth being 1 or 0
    recall          of the frauds, the share flagged; precision: of the flagged, the share that
                    are frauds
    bootstrap       drawing n examples from our n at random with replacement, many times
    median          the middle value of a sorted list
"""

import time

import numpy as np
import pandas as pd
from sklearn.metrics import brier_score_loss, log_loss
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight

from orbit.models.delivery.threshold import CostMatrix, best_threshold, break_even
from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
from orbit.models.fraud.imbalance import (
    balanced_weights,
    correct_prior,
    undersample,
    weight_beta,
)
from orbit.models.fraud.model import build_pipeline, fraud_probability
from scratch.metrics.bootstrap import percentile_interval
from scratch.metrics.pr import average_precision, point_at_recall
from scratch.metrics.roc import roc_auc_by_ranks

DRAWS = 1_000  # bootstrap draws of part 3
FITS = 5  # fits per way for the median training time
HAND_WEIGHT = 10  # "a fraud counts like ten payments"
KEEP_1_IN_50 = 0.02  # the share of legitimate payments the first undersampling keeps
SMOTE_NEIGHBOURS = 5  # k of SMOTE, the default of imbalanced-learn's SMOTE as well

# Made-up prices for Orbit Pay, in euros per payment (part 7), set with Ada for this page.
# A missed fraud costs the stolen amount: the mean fraud in the training payments is
# 124.65 euros, rounded to 125. A blocked legitimate payment costs 5 euros (a call to support
# and an annoyed customer). A blocked fraud and a payment let through cost nothing.
FRAUD_PRICES = CostMatrix(tp=0.0, fp=5.0, fn=125.0, tn=0.0)


def smote(points: np.ndarray, n_new: int, k: int = SMOTE_NEIGHBOURS, seed: int = 0):
    """SMOTE by hand: n_new made-up rare examples, each between a rare example and a neighbour.

    In:  points, the rare examples (here the training frauds) as rows of SCALED inputs, so
         that every column counts the same in the distances; n_new, how many to make; k, how
         many nearest neighbours each rare example may pick from; seed.
    Out: (new, (i, j, u)): the new rows, and for each the start example i, the neighbour j and
         the step u from 0 to 1, so that new = points[i] + u x (points[j] - points[i]).
    How: (1) the squared distance between every pair of rare examples (415 x 415 numbers);
         (2) the k closest of each, leaving out itself; (3) for each new example, a random
         rare example i, one of its k neighbours j, and a random point on the segment i-j.
    """
    rng = np.random.default_rng(seed)
    # (1) squared distances: (a - b)^2 summed over the columns, for every pair at once.
    distances = ((points[:, None, :] - points[None, :, :]) ** 2).sum(axis=2)
    np.fill_diagonal(distances, np.inf)  # an example is not its own neighbour
    # (2) the k nearest of each example: argsort puts the smallest distances first.
    neighbours = np.argsort(distances, axis=1)[:, :k]
    # (3) start, neighbour and step of each new example.
    i = rng.integers(0, len(points), size=n_new)
    j = neighbours[i, rng.integers(0, k, size=n_new)]
    u = rng.random((n_new, 1))  # one step per new example, the same for all its columns
    return points[i] + u * (points[j] - points[i]), (i, j, u[:, 0])


def training_sets(train: pd.DataFrame, seed: int = 0) -> dict:
    """The seven ways to train, each as (inputs, labels, class_weight, beta, extra seconds).

    In:  train, the training payments; seed, for undersampling, oversampling and SMOTE.
    Out: a dict name -> (X, y, class_weight, beta, prep_seconds). X is a DataFrame with the
         columns of FEATURES, y the 0/1 labels; class_weight goes into build_pipeline(); beta
         is the number correct_prior() needs (1 = nothing to correct); prep_seconds is the time
         spent making the training set (only SMOTE takes noticeable time).
    """
    X = train[FEATURES].reset_index(drop=True)
    y = train[LABEL].to_numpy()
    pos, neg = np.flatnonzero(y == 1), np.flatnonzero(y == 0)
    ratio = len(pos) / len(neg)  # 415 / 224,450 on the full training payments
    weights = balanced_weights(y)
    sets = {
        "as it is": (X, y, None, 1.0, 0.0),
        "weights balanced": (X, y, "balanced", weight_beta(weights), 0.0),
        f"weight {HAND_WEIGHT} on frauds": (
            X,
            y,
            {0: 1, 1: HAND_WEIGHT},
            weight_beta({0: 1, 1: HAND_WEIGHT}),
            0.0,
        ),
    }
    # Undersampling: every fraud and a random 1 in 50 legitimate payments ...
    rows, beta = undersample(y, keep=KEEP_1_IN_50, seed=seed)
    sets["under 1 in 50"] = (X.iloc[rows], y[rows], None, beta, 0.0)
    # ... and as many legitimate payments as there are frauds (half and half).
    rows, beta = undersample(y, keep=ratio, seed=seed)
    sets["under to 1:1"] = (X.iloc[rows], y[rows], None, beta, 0.0)
    # Random oversampling: repeat randomly chosen frauds until there are as many frauds as
    # legitimate payments (replace=True: the same fraud can be picked many times).
    rng = np.random.default_rng(seed)
    extra = rng.choice(pos, size=len(neg) - len(pos), replace=True)
    rows = np.concatenate([np.arange(len(y)), extra])
    sets["over (repeat frauds)"] = (X.iloc[rows], y[rows], None, ratio, 0.0)
    # SMOTE: as many made-up frauds as random oversampling adds copies. The distances are
    # measured on scaled inputs (StandardScaler fitted on all training payments), then the
    # new rows are turned back into the original units, because the model scales them itself.
    start = time.perf_counter()
    scaler = StandardScaler().fit(X)
    new, _ = smote(scaler.transform(X.iloc[pos]), len(neg) - len(pos), seed=seed)
    X_smote = pd.concat(
        [X, pd.DataFrame(scaler.inverse_transform(new), columns=FEATURES)], ignore_index=True
    )
    y_smote = np.concatenate([y, np.ones(len(new), dtype=y.dtype)])
    sets["SMOTE"] = (X_smote, y_smote, None, ratio, time.perf_counter() - start)
    return sets


def fit_and_score(sets: dict, exam: pd.DataFrame, fits: int = 1) -> dict:
    """Train every way and score the exam.

    In:  the training sets of training_sets(); the exam payments; fits, how many times to
         train each way (the median time is kept; the models of all fits are the same).
    Out: a dict name -> {"p": exam probabilities, "beta", "seconds", "rounds", "model", ...}.
    """
    out = {}
    for name, (X, y, class_weight, beta, prep) in sets.items():
        times = []
        for _ in range(fits):
            start = time.perf_counter()
            model = build_pipeline(class_weight=class_weight).fit(X, y)
            times.append(time.perf_counter() - start)
        out[name] = {
            "p": fraud_probability(model, exam),
            "beta": beta,
            "seconds": float(np.median(times)),
            "prep": prep,
            "rounds": int(model.named_steps["model"].n_iter_[0]),  # solver rounds used
            "rows": len(y),
            "frauds": int(y.sum()),
            "model": model,
        }
    return out


def part1_weights(y: np.ndarray) -> None:
    print("1. The training payments and the weights that class_weight='balanced' computes")
    n, n1 = len(y), int(y.sum())
    n0 = n - n1
    print(f"   {n:,} payments: {n0:,} legitimate, {n1} frauds (base rate {n1 / n:.5f})")
    w = balanced_weights(y)
    ref = compute_class_weight(class_weight="balanced", classes=np.array([0, 1]), y=y)
    print(f"   weight of a fraud      n / (2 x n_1) = {n:,} / (2 x {n1}) = {w[1]:.2f}")
    print(f"   weight of a legitimate n / (2 x n_0) = {n:,} / (2 x {n0:,}) = {w[0]:.5f}")
    print(f"   scikit-learn compute_class_weight: {ref[0]:.5f} and {ref[1]:.2f}")
    print(f"   total weight: frauds {n1 * w[1]:,.1f}, legitimate {n0 * w[0]:,.1f} (each n / 2)")
    print(
        f"   one fraud counts like {w[1] / w[0]:.1f} legitimate payments (= n_0 / n_1);"
        f" beta = w_0 / w_1 = {weight_beta(w):.6f}"
    )
    print()


def part2_ways(runs: dict, smote_example: tuple) -> None:
    print("2. Seven ways to train the same model (alpha=1.0, max_iter=1000), seed 0")
    print(
        "   way                      rows      frauds  fraud share  beta      rounds"
        "  train s (median of 5)"
    )
    for name, r in runs.items():
        prep = f" + {r['prep']:.2f} s to make the rows" if r["prep"] > 0.01 else ""
        print(
            f"   {name:22} {r['rows']:>9,} {r['frauds']:>9,}  {r['frauds'] / r['rows']:>9.4f}"
            f"  {r['beta']:.6f}  {r['rounds']:>5}  {r['seconds']:.3f}{prep}"
        )
    x_i, x_j, u, new = smote_example
    print("   one SMOTE fraud, worked on two of the 29 scaled columns (V14 and V17):")
    print(
        f"   start ({x_i[0]:.3f}, {x_i[1]:.3f}), neighbour ({x_j[0]:.3f}, {x_j[1]:.3f}),"
        f" step u = {u:.3f}: new = start + u x (neighbour - start) = ({new[0]:.3f}, {new[1]:.3f})"
    )
    print()


def ranking_table(runs: dict, y: np.ndarray, draws: int = DRAWS, seed: int = 0) -> None:
    """Print ROC-AUC and average precision of every way, with bootstrap intervals.

    In:  runs, from fit_and_score() (each with its probabilities "p"); y, the true labels of
         the scored payments; draws and seed of the bootstrap.
    Out: nothing; prints one row per way. Every way is scored on the SAME draws, so the
         difference from the plain model ("as it is") can be measured draw by draw: the
         paired bootstrap of 'Is the difference real?'. If the 95% interval of the
         difference holds 0, the gain or loss may be luck.
    """
    start = time.perf_counter()
    rng = np.random.default_rng(seed)
    samples = []
    while len(samples) < draws:
        rows = rng.integers(0, len(y), size=len(y))  # n positions; a position can repeat
        if y[rows].sum() > 0:  # a draw without a fraud has no AP: draw again
            samples.append(rows)
    boot = {}  # name -> array of (ROC-AUC, AP), one row per draw
    for name, r in runs.items():
        p = r["p"]
        boot[name] = np.array(
            [(roc_auc_by_ranks(y[d], p[d]), average_precision(y[d], p[d])) for d in samples]
        )
    plain_p = runs["as it is"]["p"]
    plain_auc, plain_ap = roc_auc_by_ranks(y, plain_p), average_precision(y, plain_p)
    print("   way                     ROC-AUC  95% interval   minus plain (paired 95%)")
    for name, r in runs.items():
        auc = roc_auc_by_ranks(y, r["p"])
        lo, hi = percentile_interval(boot[name][:, 0])
        d_lo, d_hi = percentile_interval(boot[name][:, 0] - boot["as it is"][:, 0])
        tail = (
            "" if name == "as it is" else f"  {auc - plain_auc:+.4f} ({d_lo:+.4f} to {d_hi:+.4f})"
        )
        print(f"   {name:22}  {auc:.4f}  {lo:.4f}-{hi:.4f}{tail}")
    print(
        "   way                     AP      95% interval   minus plain (paired 95%)"
        "   share of draws better"
    )
    for name, r in runs.items():
        ap = average_precision(y, r["p"])
        lo, hi = percentile_interval(boot[name][:, 1])
        diff = boot[name][:, 1] - boot["as it is"][:, 1]
        d_lo, d_hi = percentile_interval(diff)
        tail = (
            ""
            if name == "as it is"
            else f"  {ap - plain_ap:+.4f} ({d_lo:+.4f} to {d_hi:+.4f})   {(diff > 0).mean():.2f}"
        )
        print(f"   {name:22}  {ap:.4f}  {lo:.4f}-{hi:.4f}{tail}")
    print(f"   ({draws:,} draws, seed {seed}, {time.perf_counter() - start:.0f} s)")


def part3_ranking(runs: dict, y: np.ndarray) -> None:
    print("3. The ranking on the exam: bootstrap draws (seed 0), the same draws for every way")
    ranking_table(runs, y)
    print()


def part4_probabilities(runs: dict, y: np.ndarray, base_train: float) -> None:
    print("4. The probabilities on the exam")
    print(
        f"   share of frauds: exam {y.mean():.5f}, training {base_train:.5f};"
        " a model that always says the exam's share scores:"
    )
    const = np.full(len(y), y.mean())
    print(
        f"   log loss {log_loss(y, const):.5f}, Brier {brier_score_loss(y, const):.6f}"
        " (the floor any useful model must beat)"
    )
    print(
        "   way                     mean p     log loss  (ours)    Brier      (ours)"
        "      > 0.5  frauds among them  precision  recall"
    )
    for name, r in runs.items():
        p = r["p"]
        # ln(0) is minus infinity: keep p inside (eps, 1 - eps), as scikit-learn does, with
        # eps = 2.2e-16, the smallest step a float can take next to 1.
        eps = np.finfo(float).eps
        q = np.clip(p, eps, 1 - eps)
        ours_ll = float(-np.mean(y * np.log(q) + (1 - y) * np.log(1 - q)))
        ours_brier = float(np.mean((p - y) ** 2))
        flagged = p > 0.5  # predict(): strictly above 0.5
        tp = int((flagged & (y == 1)).sum())
        print(
            f"   {name:22}  {p.mean():.5f}  {log_loss(y, p):.5f}  ({ours_ll:.5f})"
            f"  {brier_score_loss(y, p):.6f} ({ours_brier:.6f})  {flagged.sum():>6,}"
            f"  {tp:>6}             {tp / max(flagged.sum(), 1):.4f}     {tp / y.sum():.4f}"
        )
    print()


def part5_threshold(runs: dict, y: np.ndarray) -> None:
    print("5. Moving the threshold: the same operating point from every way")
    print("   recall 0.8 (62 of the 77 frauds): the highest threshold that reaches it")
    print("   way                     threshold   TP   FP  false alarms per fraud caught")
    for name, r in runs.items():
        pt = point_at_recall(y, r["p"], 0.8)
        print(
            f"   {name:22}  {pt.threshold:.6f}  {pt.tp:>3}  {pt.fp:>3}"
            f"  {pt.false_alarms_per_catch:.2f}"
        )
    p_bal, p_plain = runs["weights balanced"]["p"], runs["as it is"]["p"]
    k = int((p_bal > 0.5).sum())
    top = np.argsort(-p_plain, kind="stable")[:k]  # the plain model's k highest
    tp_plain = int(y[top].sum())
    tp_bal = int(((p_bal > 0.5) & (y == 1)).sum())
    print(
        f"   the 'balanced' model at 0.5 flags {k:,} payments: {tp_bal} frauds, {k - tp_bal:,}"
        " legitimate"
    )
    print(
        f"   the plain model's {k:,} highest (threshold {p_plain[top].min():.6f}):"
        f" {tp_plain} frauds, {k - tp_plain:,} legitimate"
    )
    print()


def part6_correction(runs: dict, y: np.ndarray) -> None:
    print("6. The prior-shift correction p = beta x p_s / (beta x p_s - p_s + 1)")
    beta = runs["under 1 in 50"]["beta"]
    print(
        f"   worked: under 1 in 50, beta = {beta:.6f}; p_s = 0.5 ->"
        f" {beta:.4f} x 0.5 / ({beta:.4f} x 0.5 - 0.5 + 1) = {correct_prior(0.5, beta):.4f}"
    )
    for p_s in (0.1, 0.9, 0.99):
        print(f"            p_s = {p_s} -> {correct_prior(p_s, beta):.4f}")
    # The check: for a logistic regression, the formula equals adding ln(beta) to the score
    # before the sigmoid (the score z = bias + sum of weight x input).
    r = runs["under 1 in 50"]
    p_s = r["p"]
    q = np.clip(p_s, 1e-15, 1 - 1e-15)  # a probability of exactly 1 would give ln(1 / 0)
    z = np.log(q / (1 - q))
    shifted = 1 / (1 + np.exp(-(z + np.log(beta))))
    print(
        f"   check: the same as adding ln(beta) = {np.log(beta):.4f} to the model's score;"
        f" largest difference on the exam {np.abs(shifted - correct_prior(q, beta)).max():.1e}"
    )
    # What weighting and resampling did inside the model: the bias (the starting number of
    # the score, on scaled inputs) against ln(1 / beta), and the direction of the 29 weights
    # against the plain model's (cosine: 1 = the same direction, 0 = at right angles).
    plain_lr = runs["as it is"]["model"].named_steps["model"]
    w_plain, b_plain = plain_lr.coef_[0], plain_lr.intercept_[0]
    print(
        "   inside the model: bias (scaled inputs), its rise over the plain bias, ln(1 / beta),"
        " cosine of the weights with the plain weights"
    )
    for name, r in runs.items():
        lr = r["model"].named_steps["model"]
        w, b = lr.coef_[0], lr.intercept_[0]
        cosine = float(w @ w_plain / (np.linalg.norm(w) * np.linalg.norm(w_plain)))
        print(
            f"   {name:22}  bias {b:8.4f}  rise {b - b_plain:+.4f}"
            f"  ln(1/beta) {np.log(1 / r['beta']):.4f}  cosine {cosine:.4f}"
        )
    p_plain = runs["as it is"]["p"]
    print(
        "   way                     beta       mean p before -> after   log loss after"
        "  Brier after  median |after - plain|  ranking changed"
    )
    for name, r in runs.items():
        q = correct_prior(r["p"], r["beta"])
        same = np.array_equal(np.argsort(q, kind="stable"), np.argsort(r["p"], kind="stable"))
        print(
            f"   {name:22}  {r['beta']:.6f}  {r['p'].mean():.5f} -> {q.mean():.5f}"
            f"        {log_loss(y, q):.5f}         {brier_score_loss(y, q):.6f}"
            f"     {np.median(np.abs(q - p_plain)):.6f}            {'no' if same else 'yes'}"
        )
        r["corrected"] = q
    print()


def part7_cost(runs: dict, y: np.ndarray) -> None:
    print("7. A threshold chosen by cost (prices with Ada, euros per payment)")
    be = break_even(FRAUD_PRICES)
    print(
        f"   caught 0, false block {FRAUD_PRICES.fp:.0f}, missed {FRAUD_PRICES.fn:.0f},"
        f" let through 0: break-even = 5 / (5 + 125) = {be:.4f}"
    )
    nobody = FRAUD_PRICES.fn * y.sum()
    print(f"   blocking nobody costs {y.sum()} x 125 = {nobody:,.0f} euros on the exam")

    def cost_at(p: np.ndarray, t: float) -> tuple[int, int, float]:
        blocked = p >= t  # the rule of 'The threshold is a business decision': at or above
        tp = int((blocked & (y == 1)).sum())
        fp = int((blocked & (y == 0)).sum())
        cost = FRAUD_PRICES.fp * fp + FRAUD_PRICES.fn * (y.sum() - tp)
        return tp, fp, cost

    rows = [
        ("as it is, at the break-even", runs["as it is"]["p"], be),
        ("balanced, at the break-even", runs["weights balanced"]["p"], be),
        ("balanced, at 0.5", runs["weights balanced"]["p"], 0.5),
        ("balanced, corrected, at break-even", runs["weights balanced"]["corrected"], be),
        ("under 1 in 50, at the break-even", runs["under 1 in 50"]["p"], be),
        ("under 1 in 50, corrected, break-even", runs["under 1 in 50"]["corrected"], be),
        ("SMOTE, corrected, at break-even", runs["SMOTE"]["corrected"], be),
    ]
    print("   decision                              blocked  frauds  legit  cost    saved")
    for label, p, t in rows:
        tp, fp, cost = cost_at(p, t)
        print(
            f"   {label:37}  {tp + fp:>6,}  {tp:>5}  {fp:>5,}  {cost:>6,.0f}  {nobody - cost:>6,.0f}"
        )
    # The same break-even, moved instead onto the balanced model's own scale: the inverse
    # of the correction, p_s = p / (p + beta x (1 - p)).
    b = runs["weights balanced"]["beta"]
    t_bal = be / (be + b * (1 - be))
    print(f"   the break-even on the balanced model's own scale: {t_bal:.4f}")
    print("   cheapest threshold in hindsight (looks at the exam's answers: an upper bound):")
    for name in ("as it is", "weights balanced", "under 1 in 50", "SMOTE"):
        pt = best_threshold(y, runs[name]["p"], FRAUD_PRICES)
        print(
            f"   {name:22}  threshold {pt.threshold:.6f}  blocked {pt.called:>4}"
            f"  frauds {pt.tp}  cost {pt.cost:,.0f}  saved {nobody - pt.cost:,.0f}"
        )
    print()


def part8_another_period(train: pd.DataFrame) -> None:
    print("8. Another period: train on hours 0 to 32, score hours 32 to 40 (seed 0)")
    early, late = split_by_time(train, cut=32 * 3600)
    y = late[LABEL].to_numpy()
    print(
        f"   training {len(early):,} payments, {int(early[LABEL].sum())} frauds;"
        f" scored {len(late):,} payments, {int(y.sum())} frauds"
    )
    runs = fit_and_score(training_sets(early, seed=0), late)
    ranking_table(runs, y)
    print()


def part9_seeds(train: pd.DataFrame, exam: pd.DataFrame) -> None:
    print("9. Undersampling depends on luck: seeds 0 to 9")
    X, y = train[FEATURES].reset_index(drop=True), train[LABEL].to_numpy()
    ye = exam[LABEL].to_numpy()
    ratio = y.sum() / (len(y) - y.sum())
    for label, keep in (("under 1 in 50", KEEP_1_IN_50), ("under to 1:1", ratio)):
        aucs, aps = [], []
        for seed in range(10):
            rows, _ = undersample(y, keep=keep, seed=seed)
            model = build_pipeline().fit(X.iloc[rows], y[rows])
            p = fraud_probability(model, exam)
            aucs.append(roc_auc_by_ranks(ye, p))
            aps.append(average_precision(ye, p))
        print(
            f"   {label:14}  ROC-AUC {min(aucs):.4f} to {max(aucs):.4f}"
            f"   AP {min(aps):.4f} to {max(aps):.4f} (median {np.median(aps):.4f})"
        )
    print()


def main() -> None:
    train, exam = split_by_time(load_payments())
    y_train, y_exam = train[LABEL].to_numpy(), exam[LABEL].to_numpy()
    part1_weights(y_train)

    sets = training_sets(train, seed=0)
    runs = fit_and_score(sets, exam, fits=FITS)
    # One SMOTE fraud to print, made the same way (seed 0) on its own.
    X = train[FEATURES]
    scaler = StandardScaler().fit(X)
    pts = scaler.transform(X[y_train == 1])
    new, (i, j, u) = smote(pts, 1, seed=0)
    cols = [FEATURES.index("V14"), FEATURES.index("V17")]
    part2_ways(runs, (pts[i[0], cols], pts[j[0], cols], u[0], new[0, cols]))

    part3_ranking(runs, y_exam)
    part4_probabilities(runs, y_exam, y_train.mean())
    part5_threshold(runs, y_exam)
    part6_correction(runs, y_exam)
    part7_cost(runs, y_exam)
    part8_another_period(train)
    part9_seeds(train, exam)


if __name__ == "__main__":
    main()
