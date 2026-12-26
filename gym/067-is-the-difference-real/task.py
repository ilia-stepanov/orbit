"""Your task for 'Is the difference real?': honest ranges around a score, and pass@k.

Fill in the four places marked "# YOUR CODE". Each needs one to three lines; in two of
them you change lines that are there and draw the cases the wrong way. Then run, from the
project folder (~/orbit):

    uv run pytest gym/067-is-the-difference-real

The tests say which function is still wrong. When all of them pass, run the file to see your
functions on the real scorecards of 'The eval harness and the gate':

    uv run python gym/067-is-the-difference-real/task.py

The solution is at the end of the iteration page, under "Answers: practice". The finished
version is in src/scratch/metrics/bootstrap.py.

What this file does:
    1. standard_error() says how far a pass rate measured on n cases typically
       lies from the true one: sqrt(p * (1 - p) / n).                          (gap 1)
    2. normal_interval() builds the 95% range p - 1.96 SE to p + 1.96 SE (given).
    3. bootstrap_means() draws the cases again, at random WITH replacement,
       many times, and keeps the score of every draw.                          (gap 2)
    4. percentile_interval() keeps the middle 95% of those scores (given).
    5. paired_differences() does the same for the difference between two
       versions, drawing the SAME cases for both.                              (gap 3)
    6. pass_at_k() gives the chance that at least one of k tries passes, from
       n tries with c passes: 1 - C(n - c, k) / C(n, k).                       (gap 4)
    7. main() prints your functions on the saved scorecards (given).

Words used below:
    case           one test question of the golden set, with its right answer
    pass rate p    passes divided by cases: 29 of 50 -> p = 0.58
    standard error the typical distance between the measured and the true pass rate
    bootstrap      drawing n cases out of our n cases, at random WITH replacement (a case can
                   be drawn twice, another not at all), many times, and scoring every draw
    paired         both versions scored on the same cases, compared case by case
    NumPy array    NumPy's fast list of numbers. x[[0, 0, 3]] picks the values at positions
                   0, 0 and 3; x.mean() is their average; b - a subtracts position by position
    rng            a NumPy random generator: rng.integers(0, n, size=n) gives n random whole
                   numbers from 0 to n - 1, and the same seed gives the same numbers
    C(n, k)        "n choose k": the ways to pick k things out of n; math.comb(n, k)
    pass@k         the chance that at least one of k tries passes
"""

import json
import math
from pathlib import Path

import numpy as np


def standard_error(k: int, n: int) -> float:
    """The standard error of a pass rate: sqrt(p * (1 - p) / n), with p = k / n.

    In:  k passes of n cases.  Out: one number.
    Example: 29 of 50 -> p = 0.58, 0.58 * 0.42 / 50 = 0.004872, square root = 0.0698.
    """
    # YOUR CODE (gap 1, 2 lines): compute p = k / n, then return the square root
    # (math.sqrt) of p * (1 - p) / n.
    return 0.0


def normal_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The normal-approximation interval: p - z * SE to p + z * SE (1.96 for 95%).
    Example: 29 of 50 -> 0.58 - 0.137 = 0.443 to 0.58 + 0.137 = 0.717."""
    p = k / n
    half = z * standard_error(k, n)
    return p - half, p + half


def bootstrap_means(values, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    """The mean of `draws` bootstrap samples of the values.

    In:  one value per case (1 = passed, 0 = failed), how many draws, the seed.
    Out: a NumPy array of `draws` numbers, one score per draw.
    """
    values = np.asarray(values, dtype=float)
    n = len(values)
    rng = np.random.default_rng(seed)
    means = np.empty(draws)
    for i in range(draws):
        # YOUR CODE (gap 2, 1 line): the line below draws every case exactly once (WITHOUT
        # replacement), so every draw is the same exam and gets the same score. Change it to
        # draw n positions from 0 to n - 1 WITH replacement: rng.integers(0, n, size=n).
        picks = rng.permutation(n)
        means[i] = values[picks].mean()  # the score of this drawn exam
    return means


def percentile_interval(scores, confidence: float = 0.95) -> tuple[float, float]:
    """The middle `confidence` share of the scores: the 2.5th and 97.5th percentile for 95%."""
    tail = (1 - confidence) / 2 * 100
    low, high = np.percentile(scores, [tail, 100 - tail])
    return float(low), float(high)


def paired_differences(a, b, draws: int = 10_000, seed: int = 0) -> np.ndarray:
    """Bootstrap differences "mean of b minus mean of a" for two versions scored on the SAME
    cases, in the same order.

    In:  two arrays of the same length (one 1 or 0 per case), draws, seed.
    Out: a NumPy array of `draws` differences.
    """
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    n = len(a)
    rng = np.random.default_rng(seed)
    diffs = np.empty(draws)
    for i in range(draws):
        # YOUR CODE (gap 3, 2 lines in place of the 3 below): they draw the cases of a and
        # of b APART, as if the two versions had taken two different exams (the unpaired
        # comparison). Draw the n positions ONCE, and use the same positions for both.
        picks_a = rng.integers(0, n, size=n)
        picks_b = rng.integers(0, n, size=n)
        diffs[i] = b[picks_b].mean() - a[picks_a].mean()
    return diffs


def pass_at_k(n: int, c: int, k: int) -> float:
    """The unbiased pass@k: 1 - C(n - c, k) / C(n, k).

    In:  n tries of one case, c of them passed, k tries allowed.  Out: a number from 0 to 1.
    Example: n = 10, c = 3, k = 5: C(7, 5) = 21, C(10, 5) = 252, 1 - 21/252 = 0.917.
    (math.comb(a, k) is 0 when k > a, so no special case is needed.)
    """
    # YOUR CODE (gap 4, 1 line): return 1 minus math.comb(n - c, k) divided by math.comb(n, k).
    return 0.0


def correctness(name: str) -> dict[str, int]:
    """{case: 1 or 0} for the correctness marks of one saved scorecard (given)."""
    path = Path(__file__).resolve().parents[2] / "evals" / "reports" / f"scorecard-{name}.json"
    rows = json.loads(path.read_text(encoding="utf-8"))["rows"]
    return {r["case"]: int(r["correctness"] == "pass") for r in rows if r["correctness"]}


def main() -> None:
    """Your functions on the scorecards of 'The eval harness and the gate' (given)."""
    base = correctness("baseline")
    a = np.array(list(base.values()))
    print(f"baseline correctness: {a.sum()}/{len(a)}")
    print(f"  standard error:    {standard_error(int(a.sum()), len(a)):.4f}")
    low, high = normal_interval(int(a.sum()), len(a))
    print(f"  normal interval:   {low:.3f} to {high:.3f}")
    low, high = percentile_interval(bootstrap_means(a, seed=67))
    print(f"  bootstrap:         {low:.3f} to {high:.3f}")
    for name in ("example-label", "neither"):
        cand = correctness(name)
        b = np.array([cand[i] for i in base])
        low, high = percentile_interval(paired_differences(a, b, seed=67))
        print(f"{name}: {b.sum()}/{len(b)}, paired difference {low:+.2f} to {high:+.2f}")
    ways = math.comb(10, 5)  # C(10, 5): the ways to pick 5 tries out of 10
    print(f"pass@5 with 3 passes in 10 tries ({ways} ways to pick 5): {pass_at_k(10, 3, 5):.3f}")


if __name__ == "__main__":
    main()
