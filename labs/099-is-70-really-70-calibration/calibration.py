"""Is 70% really 70%? Measure how far the late-delivery model's probabilities are from the
truth, make a model that is too sure of itself, and repair both in two ways.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/099-is-70-really-70-calibration/calibration.py

It takes about 20 seconds. Part 0 needs no database; the other parts read the shop's
database (only read: nothing is written). No graphics card. Every random step has a fixed
seed (written next to it), so two runs print the same numbers.

It uses the finished code: src/scratch/metrics/calibration.py (the bins, ECE, Brier, Platt
scaling, isotonic regression), src/scratch/metrics/roc.py (the ROC-AUC of 'ROC-AUC by
hand'), the log loss of 'Logistic regression by hand', the prices and the sweep of 'The
threshold is a business decision' (src/orbit/models/delivery/threshold.py) and the
late-delivery model of 'The first model, end to end' (src/orbit/models/delivery/train.py).
scikit-learn checks every hand-written result.

What the script does:
    0. Ten made-up forecasts: the reliability table, the ECE and the Brier score worked by
       hand; the pool-adjacent-violators algorithm (PAV) on eight labels, merge by merge.
    1. The 70% question on the model of the phase: how many orders get about 70%, and the
       question asked in general form, on its training orders, the validation months
       (March to May 2018, scored by a copy trained before March, as in 'The threshold is a
       business decision') and the exam (June to August 2018). The share of late orders and
       the mean probability month by month.
    2. The reliability diagram of the exam as tables (10 bins of equal width, 10 bins with the
       same number of orders) and as a text picture; ECE, MCE, Brier and its three parts, log
       loss and ROC-AUC on the three sets; how the ECE moves with the number and kind of bins.
    3. A model that is too sure of itself, made on purpose: the same three inputs plus 60
       columns of random noise, learned from only 1,000 orders without any penalty.
    4. Repair: Platt scaling and isotonic regression, learned on half of the validation
       months (the calibration set), checked on the other half and on the exam; ours next to
       scikit-learn's CalibratedClassifierCV.
    5. The threshold of 'The threshold is a business decision' again: does the break-even
       formula land closer to the cheapest line on calibrated probabilities?
    6. Why advertising cares: a bid of price x click probability with a model 20% too sure
       (made-up numbers).

Words used below:
    calibrated        of the orders given about p, about a share p is really late
    bin               a slice of the probability line, such as 0.06 to 0.07
    reliability table per bin: how many orders, their mean probability, the share late
    ECE               expected calibration error: the gaps between mean probability and share
                      late, weighted by the share of orders in each bin
    MCE               maximum calibration error: the largest gap of one bin
    Brier score       the mean of (probability - answer) squared
    log loss          the mean of -ln(probability given to what really happened)
    ROC-AUC           the chance that a random late order gets a higher probability than a
                      random on-time order ('ROC-AUC by hand')
    calibration set   orders with known answers, not used to train the model, on which the
                      repair is learned
    Platt scaling     new p = sigmoid(a x logit(p) + b), a and b learned on the calibration set
    isotonic          a staircase from old p to new p that never goes down, learned with PAV
    logit             the log-odds ln(p / (1 - p)), the score behind a probability
    prior shift       the share of positives changes between periods (10% late in the spring,
                      4% in the summer); probabilities learned in one period are off in the
                      other ('Rare classes' teaches how to adjust for it)
"""

import warnings

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.calibration import calibration_curve as sk_calibration_curve
from sklearn.frozen import FrozenEstimator
from sklearn.impute import SimpleImputer
from sklearn.isotonic import IsotonicRegression as SkIsotonic
from sklearn.linear_model import LogisticRegression as SkLogisticRegression
from sklearn.metrics import brier_score_loss
from sklearn.metrics import log_loss as sk_log_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.threshold import PRICES, best_threshold, break_even, total_cost
from orbit.models.delivery.train import build_pipeline, late_probability
from scratch.linear.logistic_regression import log_loss
from scratch.metrics.calibration import (
    IsotonicRegression,
    PlattScaling,
    brier_decomposition,
    brier_score,
    calibration_curve,
    expected_calibration_error,
    logit,
    maximum_calibration_error,
    pool_adjacent_violators,
    reliability_table,
)
from scratch.metrics.roc import roc_auc_by_ranks

# The validation months, as in 'The threshold is a business decision'.
VALIDATION_CUT = "2018-03-01"
# The model that is too sure of itself: how many training orders, how many noise columns.
SMALL_TRAIN, NOISE_COLUMNS = 1_000, 60
# The seeds: which 1,000 orders, the noise columns, the halves of the validation months and
# of the exam.
SEED_SAMPLE, SEED_NOISE, SEED_HALVES = 0, 1, 2


def summary(y: np.ndarray, p: np.ndarray) -> dict:
    """The scores of one set of probabilities against the answers, by hand.

    ECE and MCE on 10 bins with the same number of orders ("quantile"): the probabilities of
    the delivery model crowd between 0.03 and 0.2, so bins of equal width would put almost
    every order into the first two (part 2 shows it).
    """
    return {
        "mean p": p.mean(),
        "late": y.mean(),
        "ECE": expected_calibration_error(y, p, 10, "quantile"),
        "MCE": maximum_calibration_error(y, p, 10, "quantile"),
        "Brier": brier_score(y, p),
        "log loss": log_loss(y, p),
        "AUC": roc_auc_by_ranks(y, p),
    }


def print_summary(name: str, y: np.ndarray, p: np.ndarray) -> None:
    """One printed line with the scores of summary()."""
    s = summary(y, p)
    print(
        f"   {name:34} mean p {s['mean p']:.4f}  late {s['late']:.4f} | ECE {s['ECE']:.4f}"
        f"  MCE {s['MCE']:.4f}  Brier {s['Brier']:.5f}  log loss {s['log loss']:.4f}"
        f"  AUC {s['AUC']:.4f}"
    )


def print_table(y: np.ndarray, p: np.ndarray, n_bins: int, strategy: str) -> None:
    """The reliability table: one line per bin, with its count."""
    t = reliability_table(y, p, n_bins, strategy)
    print("     bin               orders   late  mean p  share late   gap")
    for lo, hi, n, mp, fy in zip(t.lower, t.upper, t.count, t.mean_predicted, t.fraction_positive):
        if n == 0:
            print(f"     {lo:.4f} - {hi:.4f}  {0:7,}      -       -           -     -")
            continue
        late = round(fy * n)
        print(
            f"     {lo:.4f} - {hi:.4f}  {n:7,}  {late:5,}  {mp:.4f}      {fy:.4f}  {abs(fy - mp):.4f}"
        )


def text_plot(y: np.ndarray, p: np.ndarray, n_bins: int, strategy: str, top: float) -> None:
    """The reliability diagram as text: one line per bin, 'o' at the mean probability (what the
    model promised), '#' at the share late (what happened); a calibrated model puts both in
    the same place. The axis runs from 0 to `top`."""
    t = reliability_table(y, p, n_bins, strategy)
    width = 50
    print(f"     promised o, happened #; axis 0 to {top}, one character = {top / width:.4f}")
    for mp, fy, n in zip(t.mean_predicted, t.fraction_positive, t.count):
        if n == 0:
            continue
        line = [" "] * (width + 1)
        i_o = min(width, round(mp / top * width))
        i_h = min(width, round(fy / top * width))
        line[i_o] = "o"
        line[i_h] = "#" if i_h != i_o else "@"  # @ = both in the same place
        print(f"     p ~ {mp:.3f} |{''.join(line)}|")


def part0_made_up() -> None:
    print("0. Ten made-up forecasts of rain (1 = it rained), five bins of width 0.2")
    y = np.array([0, 0, 1, 0, 1, 1, 0, 1, 1, 1])
    p = np.array([0.1, 0.1, 0.3, 0.3, 0.6, 0.6, 0.8, 0.8, 0.9, 0.9])
    print_table(y, p, 5, "uniform")
    print(f"   ECE {expected_calibration_error(y, p, 5):.4f}", end="")
    print(f"  MCE {maximum_calibration_error(y, p, 5):.4f}", end="")
    print(f"  Brier {brier_score(y, p):.4f} (scikit-learn {brier_score_loss(y, p):.4f})")
    parts = brier_decomposition(y, p, 5)
    print(
        f"   Brier = reliability {parts.reliability:.4f} - resolution {parts.resolution:.4f}"
        f" + uncertainty {parts.uncertainty:.4f} (+ within bins {parts.within_bin:.4f})"
    )
    # PAV on eight labels already sorted by the model's probability, from the lowest up.
    labels = [0, 1, 0, 0, 1, 0, 1, 1]
    print(f"   PAV on the labels {labels} (sorted by probability, lowest first):")
    blocks: list[list[float]] = []  # each block: [value, size]
    for v in labels:
        blocks.append([float(v), 1])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            (v1, n1), (v2, n2) = blocks[-2], blocks[-1]
            merged = (v1 * n1 + v2 * n2) / (n1 + n2)
            print(f"     merge {v1:.3f} (x{n1}) with {v2:.3f} (x{n2}) -> {merged:.3f} (x{n1 + n2})")
            blocks[-2:] = [[merged, n1 + n2]]
    print(f"     result {np.round(pool_adjacent_violators(labels), 3).tolist()}")
    print()


def noisy_inputs(frame, rng: np.random.Generator) -> np.ndarray:
    """The three real inputs plus NOISE_COLUMNS columns of random numbers (mean 0, spread 1)."""
    real = frame[FEATURES].to_numpy(dtype=float)
    return np.hstack([real, rng.normal(size=(len(frame), NOISE_COLUMNS))])


def main() -> None:
    warnings.filterwarnings("ignore", category=FutureWarning)  # a default that changes in 1.12
    part0_made_up()

    # 1. Data and models (the same as 'The threshold is a business decision').
    orders = add_features(load_orders(), load_features())
    train, test = split_by_time(orders)  # before / from 1 June 2018
    fit, val = split_by_time(train, VALIDATION_CUT)  # before March / March to May 2018
    model = build_pipeline().fit(train[FEATURES], train[LABEL])  # the model of the phase
    early = build_pipeline().fit(fit[FEATURES], fit[LABEL])  # the copy trained before March
    yt, pt = train[LABEL].to_numpy(), late_probability(model, train)
    yv, pv = val[LABEL].to_numpy(), late_probability(early, val)
    ye, pe = test[LABEL].to_numpy(), late_probability(model, test)
    pe_early = late_probability(early, test)  # the copy's probabilities on the exam
    sets = [
        ("training (the model's own 77,867)", yt, pt),
        ("validation, Mar-May (the copy)", yv, pv),
        ("exam, Jun-Aug", ye, pe),
    ]

    print("1. The 70% question on the model of the phase")
    for name, y, p in sets:
        band = (p >= 0.6) & (p < 0.8)
        print(
            f"   {name:34} {len(y):6,} orders; p >= 0.5: {int((p >= 0.5).sum()):2};"
            f" 0.6 <= p < 0.8: {int(band.sum())} (late {int(y[band].sum())});"
            f" 90% of the orders below {np.quantile(p, 0.9):.4f}, 99% below {np.quantile(p, 0.99):.4f}"
        )
    print("   The question in general form: of the orders given about p, was a share p late?")
    print("   10 bins with the same number of orders (deciles); mean p -> share late:")
    for name, y, p in sets:
        frac, mean = calibration_curve(y, p, 10, "quantile")
        pairs = "  ".join(f"{m:.3f}->{f:.3f}" for m, f in zip(mean, frac))
        short = name.split(" (")[0].split(",")[0]  # training, validation, exam
        print(f"   {short:10} {pairs}")
    print("   month by month (the model of the phase; the validation copy for March to May):")
    for frame, probs, label in ((val, pv, "copy"), (test, pe, "model")):
        months = frame["order_purchase_timestamp"].dt.strftime("%Y-%m").to_numpy()
        y = frame[LABEL].to_numpy()
        for m in np.unique(months):
            mask = months == m
            print(
                f"     {m}  {int(mask.sum()):5,} orders  late {y[mask].mean():.4f}"
                f"  mean p {probs[mask].mean():.4f}  ({label})"
            )
    print()

    print("2. The reliability diagram of the exam (18,603 orders, 672 late)")
    print("   a) 10 bins of equal width (scikit-learn's 'uniform'):")
    print_table(ye, pe, 10, "uniform")
    print("   b) 10 bins with the same number of orders ('quantile'):")
    print_table(ye, pe, 10, "quantile")
    text_plot(ye, pe, 10, "quantile", 0.2)
    print("   the same picture on the model's own training orders:")
    text_plot(yt, pt, 10, "quantile", 0.2)
    frac_sk, mean_sk = sk_calibration_curve(ye, pe, n_bins=10, strategy="quantile")
    frac, mean = calibration_curve(ye, pe, 10, "quantile")
    same = np.allclose(frac, frac_sk) and np.allclose(mean, mean_sk)
    print(f"   our table = scikit-learn's calibration_curve: {same}")
    print("   c) the scores on the three sets (ECE and MCE on 10 quantile bins):")
    for name, y, p in sets:
        print_summary(name, y, p)
    print("   d) Brier = reliability - resolution + uncertainty (10 quantile bins):")
    for name, y, p in sets:
        b = brier_decomposition(y, p, 10, "quantile")
        print(
            f"   {name:34} Brier {brier_score(y, p):.5f} = {b.reliability:.5f} - {b.resolution:.5f}"
            f" + {b.uncertainty:.5f} (+ {b.within_bin:.5f} within bins);"
            f" scikit-learn {brier_score_loss(y, p):.5f}"
        )
    print("   e) a constant forecast for every order, on the exam:")
    for name, c in (
        ("always the exam's own share, 0.0361 (hindsight)", ye.mean()),
        ("always the training share, 0.0753", yt.mean()),
    ):
        print(f"     {name:50} Brier {brier_score(ye, np.full(len(ye), c)):.5f}")
    print("   f) the ECE depends on the bins (equal width / equal count):")
    for name, y, p in sets:
        cells = []
        for n_bins in (5, 10, 20, 50, 100):
            u = expected_calibration_error(y, p, n_bins, "uniform")
            q = expected_calibration_error(y, p, n_bins, "quantile")
            cells.append(f"{n_bins:3} bins {u:.4f} / {q:.4f}")
        short = name.split(" (")[0].split(",")[0]
        print(f"     {short:10} " + "  ".join(cells))
    print()

    print("3. A model that is too sure of itself (made on purpose)")
    rng = np.random.default_rng(SEED_SAMPLE)
    small = fit.iloc[rng.choice(len(fit), SMALL_TRAIN, replace=False)]  # 1,000 orders
    noise = np.random.default_rng(SEED_NOISE)
    x_small, x_val, x_test = (
        noisy_inputs(small, noise),
        noisy_inputs(val, noise),
        noisy_inputs(test, noise),
    )
    sure = make_pipeline(
        SimpleImputer(strategy="median"),  # fill missing weights and distances
        StandardScaler(),  # every column on the same scale
        SkLogisticRegression(alpha=0, max_iter=20_000),  # alpha=0: no penalty at all
    ).fit(x_small, small[LABEL])
    qs = sure.predict_proba(x_small)[:, 1]
    qv = sure.predict_proba(x_val)[:, 1]
    qe = sure.predict_proba(x_test)[:, 1]
    print(
        f"   {SMALL_TRAIN:,} orders bought before {VALIDATION_CUT} (seed {SEED_SAMPLE}),"
        f" 3 inputs + {NOISE_COLUMNS} noise columns (seed {SEED_NOISE}), no penalty"
    )
    ys = small[LABEL].to_numpy()
    for name, y, q in (
        ("its own 1,000 training orders", ys, qs),
        ("validation, Mar-May", yv, qv),
        ("exam, Jun-Aug", ye, qe),
    ):
        band, high = (q >= 0.6) & (q < 0.8), q >= 0.5
        print(
            f"   {name:30} 0.6 <= p < 0.8: {int(band.sum()):3} orders, late {int(y[band].sum()):2};"
            f" p >= 0.5: {int(high.sum()):3} orders, mean p {q[high].mean():.3f},"
            f" late {int(y[high].sum()):3} ({y[high].mean():.3f}); highest p {q.max():.4f}"
        )
    print("   its reliability table on the validation months (10 bins of equal width):")
    print_table(yv, qv, 10, "uniform")
    text_plot(yv, qv, 10, "uniform", 1.0)
    for name, y, q in (("own training orders", ys, qs), ("validation", yv, qv), ("exam", ye, qe)):
        print_summary(name, y, q)
    print(
        f"   ECE on 10 bins of equal width: validation"
        f" {expected_calibration_error(yv, qv, 10):.4f}, exam {expected_calibration_error(ye, qe, 10):.4f}"
    )
    print()

    print("4. Repair on a calibration set: half of the validation months")
    half = np.random.default_rng(SEED_HALVES).permutation(len(val)) < len(val) // 2
    a_idx, b_idx = np.flatnonzero(half), np.flatnonzero(~half)  # calibration / check
    print(
        f"   calibration set: {len(a_idx):,} validation orders ({yv[a_idx].mean():.4f} late);"
        f" check set: the other {len(b_idx):,} ({yv[b_idx].mean():.4f} late); seed {SEED_HALVES}"
    )
    cases = [
        (
            "the model of the phase (copy before March)",
            early,
            val[FEATURES],
            pv,
            pe_early,
            test[FEATURES],
        ),
        ("the model that is too sure", sure, x_val, qv, qe, x_test),
    ]
    repaired = {}
    for title, clf, x_v, p_v, p_e, x_e in cases:
        print(f"   {title}")
        platt = PlattScaling().fit(p_v[a_idx], yv[a_idx])
        iso = IsotonicRegression().fit(p_v[a_idx], yv[a_idx])
        print(
            f"     Platt: a = {platt.a:.4f}, b = {platt.b:.4f} ({platt.descent.steps:,} steps);"
            f" isotonic: {len(iso.x_knots)} corners"
        )
        for p0 in (0.0769, 0.2, 0.65):  # Platt worked on three probabilities
            z = float(logit(p0))
            print(
                f"     p = {p0}: logit {z:.4f}; a x logit + b = {platt.a * z + platt.b:.4f};"
                f" Platt {float(platt.predict([p0])[0]):.4f}; isotonic {float(iso.predict([p0])[0]):.4f}"
            )
        # scikit-learn on the same calibration set; FrozenEstimator keeps the model as it is.
        x_cal = x_v.iloc[a_idx] if hasattr(x_v, "iloc") else x_v[a_idx]
        for method, ours in (("sigmoid", platt), ("isotonic", iso)):
            sk = CalibratedClassifierCV(FrozenEstimator(clf), method=method).fit(x_cal, yv[a_idx])
            diff = np.abs(sk.predict_proba(x_e)[:, 1] - ours.predict(p_e)).max()
            print(
                f"     scikit-learn CalibratedClassifierCV(method='{method}'): largest difference on the exam {diff:.1e}"
            )
        sk_iso = SkIsotonic(out_of_bounds="clip").fit(p_v[a_idx], yv[a_idx])
        print(
            f"     scikit-learn IsotonicRegression: largest difference {np.abs(sk_iso.predict(p_e) - iso.predict(p_e)).max():.1e}"
        )
        for where, y_, p_ in (("check half", yv[b_idx], p_v[b_idx]), ("exam", ye, p_e)):
            print(f"     on the {where}:")
            print_summary("before", y_, p_)
            print_summary("Platt scaling", y_, platt.predict(p_))
            print_summary("isotonic regression", y_, iso.predict(p_))
            # A step at exactly 0 (or 1) is dangerous for the log loss: a late order given 0
            # would cost -ln(2.2e-16) = 36.04 after the clip.
            zero = iso.predict(p_) == 0
            print(
                f"     ({int(zero.sum())} orders got exactly 0 from isotonic, {int(y_[zero].sum())} of"
                f" them late; scikit-learn's log loss of isotonic {sk_log_loss(y_, iso.predict(p_)):.4f})"
            )
        repaired[title] = (platt, iso)
    print()

    print("5. The threshold again: the break-even formula on calibrated probabilities")
    p_star = break_even(PRICES)
    platt, iso = repaired["the model of the phase (copy before March)"]

    def formula_and_best(name: str, y: np.ndarray, p: np.ndarray) -> None:
        """The cost on the exam of the formula's line and of the cheapest line (hindsight)."""
        called = p >= p_star
        tp, fp = int((called & (y == 1)).sum()), int((called & (y == 0)).sum())
        fn, tn = int(y.sum()) - tp, int((y == 0).sum()) - fp
        cost = total_cost(tp, fp, fn, tn, PRICES)
        best = best_threshold(y, p, PRICES)
        nothing = PRICES.fn * int(y.sum())
        print(
            f"   {name:44} formula p >= {p_star:.4f}: calls {tp + fp:6,}, saving R$ {nothing - cost:8,.0f}"
            f" | cheapest p >= {best.threshold:.4f}: calls {best.called:5,}, saving R$ {nothing - best.cost:6,.0f}"
        )
        # Right below the break-even: do the orders given 0.05 to 0.0769 deserve no call?
        band = (p >= 0.05) & (p < p_star)
        print(
            f"   {'':44} ECE {expected_calibration_error(y, p, 10, 'quantile'):.4f};"
            f" orders with 0.05 <= p < {p_star:.4f}: {int(band.sum()):5,}, mean p {p[band].mean():.4f},"
            f" really late {y[band].mean():.4f}"
        )

    formula_and_best("model of the phase, as it is", ye, pe)
    formula_and_best("copy before March, as it is", ye, pe_early)
    formula_and_best("copy + Platt from the spring half", ye, platt.predict(pe_early))
    formula_and_best("copy + isotonic from the spring half", ye, iso.predict(pe_early))
    # Hindsight: calibrate on one random half of the exam, use it on the other half, and swap.
    halves = np.random.default_rng(SEED_HALVES).permutation(len(ye)) < len(ye) // 2
    for kind in ("Platt", "isotonic"):
        q = np.empty(len(ye))
        for cal, use in ((halves, ~halves), (~halves, halves)):
            c = PlattScaling() if kind == "Platt" else IsotonicRegression()
            c.fit(pe_early[cal], ye[cal])
            q[use] = c.predict(pe_early[use])
        formula_and_best(f"copy + {kind} from the other exam half (*)", ye, q)
    print("   (*) hindsight: learned on summer orders whose answers are known only afterwards")
    print()

    print("6. Why advertising cares (made-up numbers)")
    value, true_ctr, shows = 2.00, 0.020, 1_000_000
    for name, ctr in (("calibrated", true_ctr), ("20% too sure", true_ctr * 1.2)):
        bid = value * ctr
        print(
            f"   {name:13} predicted click chance {ctr:.3f}: bid R$ {bid:.3f} per showing,"
            f" {shows:,} showings cost R$ {bid * shows:,.0f}, the clicks are worth"
            f" R$ {value * true_ctr * shows:,.0f}"
        )


if __name__ == "__main__":
    main()
