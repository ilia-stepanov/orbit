"""The threshold is a business decision: put prices on the four boxes and find the cheapest line.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py
    uv run python labs/095-the-threshold-is-a-business-decision/threshold_by_cost.py --slow

It takes about 15 seconds. Part 0 needs no database; the other parts read the shop's database
(only read: nothing is written). No graphics card. With --slow, part 5 also lets scikit-learn
try every distinct probability of the validation months, which takes about a minute more.

It uses src/orbit/models/delivery/threshold.py (the prices, the formula, the sweep), the
late-delivery model of 'The first model, end to end' (src/orbit/models/delivery/train.py),
src/scratch/metrics/bootstrap.py ('Is the difference real?') and scikit-learn as a check.

What the script does:
    0. The prices of the four boxes (a cost matrix) and the formula for calibrated
       probabilities, worked by hand for two orders.
    1. Trains two copies of the model of the phase: one on all 77,867 training orders (for
       the exam), one on the orders before 1 March 2018 only (to choose a threshold on the
       validation months, March to May 2018, which neither the exam nor that copy has seen).
    2. The cost on the exam of the rules met so far: call nobody, call everybody, the
       threshold 0.5, the best F1, Leo's 930 calls, the formula; next to the cheapest line,
       found by trying every distinct probability (hindsight: it looks at the exam's answers).
    3. The cost curve of the exam as a small text plot.
    4. The formula against the sweep on three sets of orders, and why they differ: are the
       probabilities right on average (calibration)?
    5. The honest way: choose on the validation months, then look at the exam once. And
       scikit-learn's TunedThresholdClassifierCV, which does the same job.
    6. Sensitivity: how the best threshold and the cost move when the price of a miss changes.
    7. The limit of 930 calls (5%): the operating point, and why a threshold number does not
       carry its share of calls into another month.
    8. How sure: a paired bootstrap of the saving against calling nobody.
    9. A check: prices measured from the right answer of each row choose the same threshold.

Words used below:
    TP, FP, FN, TN  caught (late, called), false alarm (on time, called), missed (late, not
                    called), correctly ignored (on time, not called)
    threshold       the line: an order is called when its probability is at or above it
    cost matrix     the price of each of the four boxes, in reais (R$) per order
    expected cost   the average cost per order of a set of decisions
    sweep           trying every distinct probability as the threshold, in one sorted pass
    break-even      the probability at which calling and not calling cost the same
    calibrated      probabilities that are right on average: of the orders given 0.08, about
                    8 in 100 are late
    validation set  orders set aside from the training period to make choices on (here the
                    threshold), so that the exam stays unseen until the end
    operating point the threshold that is used, with its four counts and its cost
    saving          the cost of calling nobody minus the cost of a rule (positive = it pays)
"""

import argparse
import statistics
import time

import numpy as np
from sklearn.metrics import confusion_matrix, make_scorer
from sklearn.model_selection import TunedThresholdClassifierCV

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.threshold import (
    CALL_SHARE,
    PRICES,
    CostMatrix,
    best_threshold,
    break_even,
    cost_curve,
    total_cost,
)
from orbit.models.delivery.train import build_pipeline, late_probability
from scratch.metrics.bootstrap import paired_bootstrap_interval

# The validation months: the last three months of the training period, as long as the exam.
VALIDATION_CUT = "2018-03-01"
# The prices of a miss tried in part 6 (the call stays R$ 5 and a caught order R$ 20).
MISS_PRICES = [30, 40, 50, 60, 80, 100, 140, 200]
# The bootstrap of part 8: how many draws, and the seed of the random generator.
DRAWS, SEED = 2_000, 0


def counts(y: np.ndarray, called: np.ndarray) -> tuple[int, int, int, int]:
    """The four boxes (TP, FP, FN, TN) of a set of yes/no decisions, counted by scikit-learn.

    In: the labels (1 = late) and the decisions (True = called). Out: four whole numbers.
    confusion_matrix(...).ravel() reads [[TN, FP], [FN, TP]] row by row.
    """
    tn, fp, fn, tp = confusion_matrix(y, called.astype(int), labels=[0, 1]).ravel()
    return int(tp), int(fp), int(fn), int(tn)


def per_order_cost(y: np.ndarray, called: np.ndarray, prices: CostMatrix) -> np.ndarray:
    """The cost of each order under a set of decisions: one of the four prices per order."""
    return np.where(
        called,
        np.where(y == 1, prices.tp, prices.fp),  # called: caught or false alarm
        np.where(y == 1, prices.fn, prices.tn),  # not called: missed or correctly ignored
    )


def curve_nothing(y: np.ndarray, prices: CostMatrix = PRICES) -> float:
    """The cost of calling nobody: every late order is missed, every on-time one ignored."""
    return prices.fn * int(y.sum()) + prices.tn * int(len(y) - y.sum())


def row(name: str, y: np.ndarray, called: np.ndarray, prices: CostMatrix = PRICES) -> str:
    """One printed line: the rule's name, its four boxes, total cost, cost per order, saving."""
    tp, fp, fn, tn = counts(y, called)
    cost = total_cost(tp, fp, fn, tn, prices)
    nothing = curve_nothing(y, prices)
    return (
        f"   {name:42} called {tp + fp:6,}  TP {tp:4}  FP {fp:6,}  FN {fn:4}  TN {tn:6,} |"
        f" R$ {cost:8,.0f}  per order {cost / len(y):.3f}  saving R$ {nothing - cost:8,.0f}"
    )


def top_called(p: np.ndarray, k: int) -> np.ndarray:
    """True for the k orders with the highest probabilities (ties kept in input order)."""
    called = np.zeros(len(p), dtype=bool)
    called[np.argsort(-p, kind="stable")[:k]] = True
    return called


def part0_prices() -> None:
    print("0. The prices of the four boxes (R$ per order; assumptions agreed with Leo and Sam)")
    print(f"   caught TP {PRICES.tp:.0f}  false alarm FP {PRICES.fp:.0f}", end="")
    print(f"  missed FN {PRICES.fn:.0f}  correctly ignored TN {PRICES.tn:.0f}")
    r = PRICES.regret()
    print(
        f"   measured from the right answer: a miss costs {r.fn:.0f} more, a false alarm {r.fp:.0f}"
    )
    p_star = break_even(PRICES)
    print(f"   break-even = {r.fp:.0f} / ({r.fp:.0f} + {r.fn:.0f}) = {p_star:.4f}", end="")
    naive = PRICES.fp / (PRICES.fp + PRICES.fn)
    print(f"  (forgetting that a caught order costs 20 too: 5 / (5 + 80) = {naive:.4f})")
    for p in (0.10, 0.05):
        call = p * PRICES.tp + (1 - p) * PRICES.fp
        wait = p * PRICES.fn + (1 - p) * PRICES.tn
        verdict = "call" if call < wait else "do not call"
        print(
            f"   an order with p = {p:.2f}: calling costs {call:.2f}, not calling {wait:.2f} -> {verdict}"
        )
    print()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slow", action="store_true", help="scikit-learn tries every score")
    slow = parser.parse_args().slow

    part0_prices()

    # 1. The data and the two copies of the model.
    print("1. The model of the phase, trained twice")
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)  # before / from 1 June 2018
    fit, val = split_by_time(train, VALIDATION_CUT)  # the training period cut again
    model = build_pipeline().fit(train[FEATURES], train[LABEL])  # for the exam
    early = build_pipeline().fit(fit[FEATURES], fit[LABEL])  # for the validation months
    y, p = test[LABEL].to_numpy(), late_probability(model, test)
    yv, pv = val[LABEL].to_numpy(), late_probability(early, val)
    yt, pt = train[LABEL].to_numpy(), late_probability(model, train)
    for name, yy, pp in (
        ("training (all, the model's own)", yt, pt),
        ("validation (Mar-May 2018)", yv, pv),
        ("exam (Jun-Aug 2018)", y, p),
    ):
        print(
            f"   {name:32} {len(yy):6,} orders, {int(yy.sum()):5,} late ({yy.mean():.2%});"
            f" average probability {pp.mean():.2%}"
        )
    print(f"   the validation copy learned from {len(fit):,} orders bought before {VALIDATION_CUT}")
    print()

    # 2. The rules met so far, priced on the exam.
    print("2. The cost on the exam (18,603 orders) of each rule")
    curve = cost_curve(y, p, PRICES)
    f1 = 2 * curve.tp / (2 * curve.tp + curve.fp + curve.fn)  # F1 of every line
    i_f1 = int(np.argmax(f1))
    best = best_threshold(y, p, PRICES)
    k = round(CALL_SHARE * len(y))  # 930
    rules = [
        ("call nobody", np.zeros(len(y), dtype=bool)),
        ("call everybody", np.ones(len(y), dtype=bool)),
        ("threshold 0.5 (predict())", p >= 0.5),
        (f"best F1, p >= {curve.thresholds[i_f1]:.4f}", p >= curve.thresholds[i_f1]),
        (f"Leo's list, top {k}", top_called(p, k)),
        (f"the formula, p >= {break_even(PRICES):.4f}", p >= break_even(PRICES)),
        (f"cheapest (hindsight), p >= {best.threshold:.4f}", p >= best.threshold),
    ]
    for name, called in rules:
        print(row(name, y, called))
    print(
        f"   (best F1 there: {f1[i_f1]:.4f}; distinct probabilities tried: {len(curve.cost) - 1:,})"
    )
    times = []
    for _ in range(5):  # the median of five runs: the server is shared
        start = time.perf_counter()
        cost_curve(y, p, PRICES)
        times.append(time.perf_counter() - start)
    print(f"   one sweep of every line: {statistics.median(times) * 1000:.1f} ms (median of 5)")
    print()

    # 3. The cost curve as a text plot: the saving against calling nobody, by number of calls.
    print("3. The cost curve of the exam: saving against calling nobody (each # = R$ 200)")
    nothing = curve.cost[0]
    for calls in (3, 100, 200, 500, 930, 1500, 2000, 2475, 3000, 4640, 6000, 8000, 10000, 18603):
        j = int(np.searchsorted(curve.called, calls))  # the first line with that many calls
        saving = nothing - curve.cost[j]
        bar = (
            "#" * int(max(saving, 0) // 200) if saving >= 0 else "-" * min(40, int(-saving // 1000))
        )
        print(
            f"   {curve.called[j]:6,} calls  p >= {curve.thresholds[j]:.4f}"
            f"  saving R$ {saving:8,.0f}  {bar}"
        )
    print("   (- = a loss, each - = R$ 1,000, at most 40 shown)")
    print()

    # 4. The formula against the sweep: it assumes the probabilities are right on average.
    print("4. The formula (0.0769) against the cheapest line, on three sets of orders")
    for name, yy, pp in (("training", yt, pt), ("validation", yv, pv), ("exam", y, p)):
        b = best_threshold(yy, pp, PRICES)
        at_formula = total_cost(*counts(yy, pp >= break_even(PRICES)), PRICES) / len(yy)
        band = (pp >= 0.07) & (pp < 0.085)  # orders whose probability is close to 0.0769
        print(
            f"   {name:10} late {yy.mean():6.2%}, average p {pp.mean():6.2%} | cheapest"
            f" p >= {b.threshold:.4f} ({b.called / len(yy):5.1%} called), {b.cost_per_order:.3f}"
            f" per order; at the formula {at_formula:.3f} | orders with 0.07 <= p < 0.085:"
            f" {band.sum():6,}, really late {yy[band].mean():.1%}"
        )
    print()

    # 5. Choose on the validation months, then look at the exam once.
    print("5. Choose on validation, apply to the exam")
    chosen = best_threshold(yv, pv, PRICES)
    print(
        f"   validation: cheapest p >= {chosen.threshold:.4f}, calls {chosen.called:,} of"
        f" {len(yv):,} ({chosen.called / len(yv):.1%}), saving R$"
        f" {curve_nothing(yv) - chosen.cost:,.0f} there"
    )
    print(row(f"exam, model, p >= {chosen.threshold:.4f}", y, p >= chosen.threshold))
    pe = late_probability(early, test)
    print(row(f"exam, early copy, p >= {chosen.threshold:.4f}", y, pe >= chosen.threshold))
    print(row(f"exam, hindsight, p >= {best.threshold:.4f}", y, p >= best.threshold))
    # scikit-learn's tool: the same choice with a cost scorer and the same time split.
    positions = np.arange(len(train))
    early_rows = (train["order_purchase_timestamp"] < VALIDATION_CUT).to_numpy()

    def cost(y_true, y_pred):
        """The total cost of yes/no answers with the page's prices (for make_scorer)."""
        return total_cost(*counts(np.asarray(y_true), np.asarray(y_pred) == 1), PRICES)

    grids = [100] + ([np.unique(pv)] if slow else [])
    for grid in grids:
        start = time.perf_counter()
        tuned = TunedThresholdClassifierCV(
            build_pipeline(),
            # greater_is_better=False: a cost is better when smaller; the tool maximizes -cost
            scoring=make_scorer(cost, greater_is_better=False),
            # one split by time: learn on the early rows, score the validation rows
            cv=[(positions[early_rows], positions[~early_rows])],
            # 100 = evenly spaced from the lowest to the highest score; an array = these values
            thresholds=grid,
            refit=True,  # after choosing, train again on all 77,867 orders
        ).fit(train[FEATURES], train[LABEL])
        seconds = time.perf_counter() - start
        tried = grid if isinstance(grid, int) else len(grid)
        print(
            f"   TunedThresholdClassifierCV, {tried:,} thresholds: p >= {tuned.best_threshold_:.4f},"
            f" validation cost R$ {-tuned.best_score_:,.0f} ({seconds:.1f} s)"
        )
        if isinstance(grid, int):
            lo, hi = pv.min(), pv.max()
            steps = np.linspace(lo, hi, grid)
            dense = np.mean(pv < 0.2)
            print(
                f"      its grid: {lo:.4f} to {hi:.4f} in steps of {steps[1] - steps[0]:.4f};"
                f" {np.sum(steps < 0.2)} of the 100 lie below 0.2, where {dense:.1%} of the"
                f" validation orders are"
            )
    print(f"   our sweep on validation: p >= {chosen.threshold:.4f}, cost R$ {chosen.cost:,.0f}")
    print()

    # 6. Sensitivity: the price of a miss is the least certain number.
    print("6. Sensitivity: the price of a miss (call R$ 5, caught R$ 20, ignored R$ 0)")
    print(
        "   miss R$ | ratio | formula | validation: cheapest, called | on the exam: saving | exam hindsight: cheapest, calls, saving"
    )
    for miss in MISS_PRICES:
        prices = CostMatrix(tp=20.0, fp=5.0, fn=float(miss), tn=0.0)
        r = prices.regret()
        v = best_threshold(yv, pv, prices)
        e = best_threshold(y, p, prices)
        nothing_e = prices.fn * int(y.sum())
        on_exam = total_cost(*counts(y, p >= v.threshold), prices)
        print(
            f"   {miss:8} | {r.fn / r.fp:5.0f} | {break_even(prices):.4f}  | p >= {v.threshold:.4f},"
            f" {v.called / len(yv):5.1%}       | R$ {nothing_e - on_exam:8,.0f}       |"
            f" p >= {e.threshold:.4f}, {e.called:6,}, R$ {nothing_e - e.cost:7,.0f}"
        )
    print()

    # 7. The limit: Leo's team can call one order in twenty.
    print(f"7. At most {CALL_SHARE:.0%} of the orders called")
    kv = round(CALL_SHARE * len(yv))
    capped = best_threshold(yv, pv, PRICES, max_called=kv)
    print(
        f"   validation, at most {kv:,} calls: cheapest p >= {capped.threshold:.4f},"
        f" calls {capped.called:,} (the limit binds: more calls would still pay there)"
    )
    print(row(f"exam, the number p >= {capped.threshold:.4f}", y, p >= capped.threshold))
    op = top_called(p, k) & (p >= chosen.threshold)  # the operating point
    print(row(f"exam, operating point: top {k}", y, op))
    hind = best_threshold(y, p, PRICES, max_called=k)
    print(row(f"exam, hindsight with <= {k}: p >= {hind.threshold:.4f}", y, p >= hind.threshold))
    print(
        f"   the operating point: the riskiest {CALL_SHARE:.0%} each period, never below"
        f" p = {chosen.threshold:.4f}; on the exam the {k}th probability is"
        f" {np.sort(p)[::-1][k - 1]:.4f}, so the floor does not bite"
    )
    print()

    # 8. How sure is the saving? Paired: the same orders under both rules.
    print(f"8. Paired bootstrap of the saving per order ({DRAWS:,} draws, seed {SEED})")
    none = per_order_cost(y, np.zeros(len(y), dtype=bool), PRICES)
    for name, called in (
        (f"operating point (top {k})", op),
        (f"hindsight, p >= {best.threshold:.4f}", p >= best.threshold),
        (f"validation choice, p >= {chosen.threshold:.4f}", p >= chosen.threshold),
    ):
        mine = per_order_cost(y, called, PRICES)
        # the interval of "cost of calling nobody minus cost of the rule", per order
        lo, hi = paired_bootstrap_interval(mine, none, draws=DRAWS, seed=SEED)
        print(
            f"   {name:36} saving per order {np.mean(none - mine):+.3f},"
            f" 95% interval {lo:+.3f} to {hi:+.3f} (R$ {lo * len(y):+,.0f} to {hi * len(y):+,.0f})"
        )
    print()

    # 9. Prices measured from the right answer: the same choice, a constant less in cost.
    print("9. Regret prices (TP 0, FP 5, FN 60, TN 0) against the full prices")
    a, b = best_threshold(y, p, PRICES), best_threshold(y, p, PRICES.regret())
    print(
        f"   full: p >= {a.threshold:.4f}, R$ {a.cost:,.0f}; regret: p >= {b.threshold:.4f},"
        f" R$ {b.cost:,.0f}; difference R$ {a.cost - b.cost:,.0f} = {int(y.sum())} late × R$ 20"
    )


if __name__ == "__main__":
    main()
