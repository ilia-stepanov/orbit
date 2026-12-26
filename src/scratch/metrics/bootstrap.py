"""How sure is a score? Ranges around a pass rate, the bootstrap, the paired comparison of two
versions, and pass@k ('Is the difference real?').

The name of the file is the method at its heart, the bootstrap; the formulas around it (the
standard error, the normal interval, pass@k) are the other ways to answer the same question:
how much of a score is luck?

Use it from Python:

    import numpy as np
    from scratch.metrics.bootstrap import (
        bootstrap_interval, normal_interval, paired_bootstrap_interval, pass_at_k, standard_error,
    )

    print(standard_error(29, 50))              # 0.0698: 29 of 50 passed, give or take 7 points
    print(normal_interval(29, 50))             # (0.443, 0.717), the 95% range by formula
    passed = np.array([1] * 29 + [0] * 21)     # one 1 or 0 per case
    print(bootstrap_interval(passed, seed=1))  # about (0.44, 0.72), the 95% range by drawing
    print(pass_at_k(n=10, c=3, k=5))           # 0.917: 3 of 10 tries passed; is one of 5 good?

What this file does:
    1. standard_error() and normal_interval(): the formula for how far a pass rate measured
       on n cases typically lies from the true one, and the 95% range built from it.
    2. bootstrap_means() and bootstrap_interval(): the same range found by drawing the cases
       again and again at random, with replacement, and looking at how the score moves.
    3. paired_bootstrap_interval() and unpaired_bootstrap_interval(): the range of the
       difference between two versions. Paired draws the SAME cases for both versions, which
       removes the luck of which cases happen to be easy; unpaired draws them apart.
    4. flips() and sign_test_p(): count the cases that changed outcome each way, and the
       chance of a split at least that uneven if the change did nothing (the sign test, the
       same as McNemar's exact test).
    5. cases_for_margin(), cases_needed_unpaired(), cases_needed_paired(): how many cases a
       range of a given width, or a gap of a given size, needs.
    6. pass_at_k() and pass_hat_k(): from n tries of one case with c passes, the chance that
       at least one of k tries passes, and the chance that all k pass.

Words used below:
    case             one test question with its right answer
    pass rate (p)    the share of cases that passed: k passes of n cases, p = k / n
    true pass rate   the pass rate on endless cases like ours, which we can never measure
    standard error   the typical distance between the measured and the true pass rate
    interval         a range of plausible values for the true pass rate; "95%" means that the
                     recipe catches the true value in about 95 of 100 experiments
    z                how many standard errors wide each side of the interval is: 1.96 for 95%
    bootstrap        drawing n cases from our n cases, at random WITH replacement (a case can
                     be drawn twice or not at all), many times, and scoring each draw
    percentile       the value below which a given share of the numbers lies: the 2.5th
                     percentile of 10,000 numbers has 250 of them below it
    paired           both versions measured on the same cases, compared case by case
    flip             a case whose outcome changed between two versions (pass -> fail or back)
    C(n, k)          "n choose k": the number of ways to pick k things out of n,
                     C(5, 2) = 10; Python's math.comb
    pass@k           the chance that at least one of k tries passes
    pass^k           the chance that all k tries pass

The rule of scratch: NumPy and the standard library only. tests/test_scratch_metrics_bootstrap.py
compares every result with SciPy (scipy.stats.bootstrap, binomtest and norm), with brute force
and with the worked examples of the page.
"""

import math
from statistics import NormalDist  # the bell curve of the standard library

import numpy as np

# ------------------------------------------------------------------ 1. by formula


def z_value(confidence: float = 0.95) -> float:
    """How many standard errors each side of an interval reaches, for a confidence level.

    In:  the confidence, such as 0.95.
    Out: the z of the standard bell curve that leaves (1 - confidence) / 2 in each tail:
         1.96 for 0.95, 2.58 for 0.99, 1.64 for 0.90.
    """
    # inv_cdf(q) is the point below which a share q of the bell curve lies; for 95% we want
    # 2.5% beyond each side, so the point with 97.5% below it
    return NormalDist().inv_cdf(1 - (1 - confidence) / 2)


def standard_error(k: int, n: int) -> float:
    """The standard error of a pass rate: SE = sqrt(p * (1 - p) / n), with p = k / n.

    Read it as: "the spread of one case (p times 1 minus p) shrinks with the square root of
    the number of cases". In: k passes of n cases. Out: one number.
    Example: 29 of 50 -> p = 0.58, 0.58 * 0.42 = 0.2436, / 50 = 0.004872, root = 0.0698.
    """
    p = k / n
    return math.sqrt(p * (1 - p) / n)


def normal_interval(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """The normal-approximation interval: p - z * SE to p + z * SE.

    It treats the pass rate as if it followed the bell curve, which is close when n is large
    and p is not near 0 or 1 ('Averages become bell-shaped' says why). It is not clipped: a
    lower end below 0 is a sign that the formula is being used where it does not fit.
    Example: 29 of 50 -> 0.58 - 1.96 * 0.0698 = 0.443 to 0.58 + 0.137 = 0.717.
    """
    p = k / n
    half = z_value(confidence) * standard_error(k, n)
    return p - half, p + half


# ------------------------------------------------------------------ 2. by drawing


def bootstrap_means(values, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    """The mean of `draws` bootstrap samples: each sample is n values drawn at random, with
    replacement, from the n values we have.

    In:  the values (one 1 or 0 per case for a pass rate, or any numbers), how many draws,
         and the seed of the random generator (the same seed gives the same draws).
    Out: a NumPy array of `draws` means.
    """
    values = np.asarray(values, dtype=float)
    n = len(values)
    rng = np.random.default_rng(seed)
    # one row per draw, n columns: random positions 0..n-1; a position can repeat
    rows = rng.integers(0, n, size=(draws, n))
    # values[rows] picks the drawn values; the mean of each row is one bootstrap score
    return values[rows].mean(axis=1)


def percentile_interval(scores, confidence: float = 0.95) -> tuple[float, float]:
    """The middle `confidence` share of a list of scores: for 95%, the 2.5th and the 97.5th
    percentile. In: the bootstrap scores. Out: (low, high)."""
    tail = (1 - confidence) / 2 * 100  # 2.5 for 95%
    low, high = np.percentile(scores, [tail, 100 - tail])
    return float(low), float(high)


def bootstrap_interval(
    values, draws: int = 10_000, confidence: float = 0.95, seed: int = 0
) -> tuple[float, float]:
    """The percentile bootstrap interval of a mean (a pass rate when the values are 1 and 0).

    Draw the cases again `draws` times, score every draw, keep the middle 95% of the scores.
    Example: 29 ones and 21 zeros -> about 0.44 to 0.72, close to the normal interval.
    """
    return percentile_interval(bootstrap_means(values, draws, seed), confidence)


# ------------------------------------------------------------------ 3. two versions


def paired_differences(a, b, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    """Bootstrap differences "mean of b minus mean of a" when a and b are two versions scored
    on the SAME cases, in the same order: each draw picks n case positions and uses them for
    both versions, so a case that is easy for both stays easy for both.

    In:  two arrays of the same length (one value per case), draws, seed.
    Out: an array of `draws` differences.
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if a.shape != b.shape:
        raise ValueError("a paired comparison needs the same cases in both versions")
    rng = np.random.default_rng(seed)
    rows = rng.integers(0, len(a), size=(draws, len(a)))
    # the per-case difference, then the same positions for both versions
    return (b - a)[rows].mean(axis=1)


def paired_bootstrap_interval(
    a, b, draws: int = 10_000, confidence: float = 0.95, seed: int = 0
) -> tuple[float, float]:
    """The percentile interval of the paired difference (b minus a). If it holds 0, the data
    cannot tell the two versions apart."""
    return percentile_interval(paired_differences(a, b, draws, seed), confidence)


def unpaired_bootstrap_interval(
    a, b, draws: int = 10_000, confidence: float = 0.95, seed: int = 0
) -> tuple[float, float]:
    """The same difference, but drawing the cases of a and of b APART, as if the two versions
    had been tested on two different sets of questions. Shown next to the paired interval to
    see how much wider it is: it keeps the luck of which cases were drawn."""
    rng = np.random.default_rng(seed)
    means_a = bootstrap_means(a, draws, int(rng.integers(2**31)))
    means_b = bootstrap_means(b, draws, int(rng.integers(2**31)))
    return percentile_interval(means_b - means_a, confidence)


def paired_standard_error(a, b) -> float:
    """The standard error of the paired difference by formula: the sample standard deviation
    of the per-case differences (b_i - a_i), divided by the square root of n."""
    d = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    return float(np.std(d, ddof=1) / math.sqrt(len(d)))


def flips(a, b) -> tuple[int, int]:
    """Count the cases that changed outcome: (worse, better). Worse = passed in a (1) and
    fails in b (0); better = failed in a and passes in b. Cases with the same outcome in both
    say nothing about which version is better."""
    a, b = np.asarray(a), np.asarray(b)
    return int(np.sum((a == 1) & (b == 0))), int(np.sum((a == 0) & (b == 1)))


def sign_test_p(worse: int, better: int) -> float:
    """The two-sided sign test on the flipped cases (McNemar's exact test).

    If the change did nothing, each flip is as likely to go one way as the other, like a fair
    coin. The result is the chance that m = worse + better coin tosses split at least as
    unevenly as ours did. 2 worse and 2 better -> 1.0 (perfectly even); 0 worse and 6 better
    -> 2 * (1/2)^6 = 0.031. In: the two counts. Out: a number from 0 to 1.
    """
    m = worse + better
    if m == 0:
        return 1.0
    fewer = min(worse, better)
    # the chance of `fewer` or fewer heads in m fair tosses, then both tails
    tail = sum(math.comb(m, i) for i in range(fewer + 1)) / 2**m
    return min(1.0, 2 * tail)


# ------------------------------------------------------------------ 4. how many cases


def cases_for_margin(p: float, margin: float, confidence: float = 0.95) -> int:
    """How many cases make the normal interval of one pass rate +- margin wide.

    From margin = z * sqrt(p (1 - p) / n): n = z^2 * p (1 - p) / margin^2, rounded up.
    Example: p = 0.58, margin 0.02 -> 1.96^2 * 0.2436 / 0.0004 = 2,340 cases.
    """
    z = z_value(confidence)
    return math.ceil(z**2 * p * (1 - p) / margin**2)


def cases_needed_unpaired(
    p1: float, p2: float, confidence: float = 0.95, power: float = 0.8
) -> int:
    """How many cases EACH version needs, on separate cases, to see a gap from p1 to p2.

    n = (z_alpha + z_power)^2 * (p1 (1 - p1) + p2 (1 - p2)) / (p2 - p1)^2, rounded up.
    z_alpha (1.96 for 95%) keeps false alarms rare; z_power (0.84 for 80%) is how often a
    real gap of that size is caught. Example: 0.58 -> 0.60: 7.85 * 0.4836 / 0.0004 = 9,490.
    """
    z_a, z_b = z_value(confidence), NormalDist().inv_cdf(power)
    spread = p1 * (1 - p1) + p2 * (1 - p2)
    return math.ceil((z_a + z_b) ** 2 * spread / (p2 - p1) ** 2)


def cases_needed_paired(
    gap: float, flip_rate: float, confidence: float = 0.95, power: float = 0.8
) -> int:
    """How many cases a PAIRED comparison needs to see a gap, when a share `flip_rate` of the
    cases changes outcome between the versions.

    The per-case difference is +1, -1 or 0; its variance is flip_rate - gap^2. So
    n = (z_alpha + z_power)^2 * (flip_rate - gap^2) / gap^2, rounded up.
    Example: gap 0.02 with 8% of cases flipping: 7.85 * 0.0796 / 0.0004 = 1,562.
    """
    if flip_rate < gap:
        raise ValueError("the gap cannot be larger than the share of cases that flip")
    z_a, z_b = z_value(confidence), NormalDist().inv_cdf(power)
    return math.ceil((z_a + z_b) ** 2 * (flip_rate - gap**2) / gap**2)


# ------------------------------------------------------------------ 5. several tries


def pass_at_k(n: int, c: int, k: int) -> float:
    """The unbiased estimate of pass@k: 1 - C(n - c, k) / C(n, k).

    One case was tried n times and passed c times. Pick k of the n tries at random: C(n, k)
    ways. The ways in which all k failed: C(n - c, k) (pick all k among the n - c failures).
    Their ratio is the chance that k tries all fail; one minus it is the chance that at least
    one passes. When fewer than k tries failed, C(n - c, k) = 0 and pass@k = 1.
    Example: n = 10, c = 3, k = 5: C(7, 5) = 21, C(10, 5) = 252, 1 - 21/252 = 0.917.
    """
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def pass_hat_k(n: int, c: int, k: int) -> float:
    """The unbiased estimate of pass^k ("pass hat k"): C(c, k) / C(n, k), the chance that k
    tries picked from the n all passed. It answers "will it work every time?".
    Example: n = 10, c = 8, k = 3: C(8, 3) = 56, C(10, 3) = 120, 56/120 = 0.467.
    """
    if not 0 <= c <= n or not 1 <= k <= n:
        raise ValueError("need 0 <= c <= n and 1 <= k <= n")
    return math.comb(c, k) / math.comb(n, k)
