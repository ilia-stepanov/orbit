"""A credit scorecard, written in a few pages: bands, weight of evidence, information value,
a logistic regression on the weights of evidence, and points.

This file is not run on its own: scorecard_lab.py, reasons.py and fairness.py import it.

What it holds:
    1. Bands for one input (make_bands): cut the input into about ten groups of equal size,
       then merge neighbors until the share of bad clients only rises (or only falls) from
       band to band, the direction the lender expects, and until every band holds at least 5%
       of the clients. The merging is the pool-adjacent-violators idea of 'Is 70% really 70%?
       Calibration'. A missing value gets a band of its own.
    2. Weight of evidence (WoE) and information value (IV) of each band and input.
    3. Scorecard: a logistic regression on the WoE of every input, turned into points with
       600 points at odds of 50 good clients to 1 bad, and 20 more points for every doubling
       of the odds. score(), probability_bad(), table() and reasons().

Words used below:
    good, bad     a client who paid (0) or defaulted (1)
    band          a range of one input, such as "utilization from 0.62 to 0.89"
    share of goods in a band   the goods of the band divided by ALL the goods of the training
                  clients (the same for bads)
    WoE           weight of evidence of a band: ln(share of goods ÷ share of bads). Above 0:
                  the band holds more of the goods than of the bads, a safer band
    IV            information value of an input: Σ over its bands of
                  (share of goods − share of bads) × WoE; how well the input alone separates
                  goods from bads
    odds          good clients per bad client, (1 − p) ÷ p for a chance of bad p
    PDO           points to double the odds: 20 here
    reason code   one of the inputs that cost an applicant the most points, said in words
"""

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

MIN_SHARE = 0.05  # every band must hold at least 5% of the training clients
FINE_BINS = 10  # the first cut: about ten groups of equal size
SMOOTH = 0.5  # added to every count, so a band without bads does not give ln(x / 0)

# The scaling of the points (a common convention of credit scorecards): 600 points at odds of
# 50 to 1, and 20 points more for odds twice as good.
BASE_POINTS = 600
BASE_ODDS = 50
PDO = 20
FACTOR = PDO / np.log(2)  # 28.854 points per unit of ln(odds)
OFFSET = BASE_POINTS - FACTOR * np.log(BASE_ODDS)  # 487.123 points at odds 1 to 1


@dataclass
class Bands:
    """The bands of one input, learned on the training clients.

    edges      the upper edges of the bands except the last: band k holds the values
               <= edges[k] and > edges[k - 1]; values above the last edge fall in the last band
    labels     a readable range per band, such as "0.62 to 0.89", plus "missing" if present
    goods, bads   the training counts per band (the missing band last, if any)
    has_missing   True if the input had missing values in training (a band of its own)
    """

    name: str
    edges: list[float]
    labels: list[str]
    goods: np.ndarray
    bads: np.ndarray
    has_missing: bool

    def assign(self, values) -> np.ndarray:
        """The band number of every value: 0 for the first band, ...; the missing band, if any,
        is the last number. A missing value for an input that had none in training goes to
        the riskiest band (the lowest WoE), the cautious choice."""
        v = np.asarray(values, dtype=float)
        band = np.searchsorted(np.asarray(self.edges), v, side="left")
        missing = np.isnan(v)
        n_present = len(self.edges) + 1
        if self.has_missing:
            band[missing] = n_present
        else:
            band[missing] = int(np.argmin(self.woe))
        return band

    @property
    def woe(self) -> np.ndarray:
        """WoE = ln(share of goods ÷ share of bads), per band, with SMOOTH added to the counts."""
        g = (self.goods + SMOOTH) / (self.goods.sum() + SMOOTH * len(self.goods))
        b = (self.bads + SMOOTH) / (self.bads.sum() + SMOOTH * len(self.bads))
        return np.log(g / b)

    @property
    def iv(self) -> float:
        """IV = Σ (share of goods − share of bads) × WoE over the bands."""
        g = (self.goods + SMOOTH) / (self.goods.sum() + SMOOTH * len(self.goods))
        b = (self.bads + SMOOTH) / (self.bads.sum() + SMOOTH * len(self.bads))
        return float(np.sum((g - b) * np.log(g / b)))

    def bad_rate(self) -> np.ndarray:
        """The share of bad clients in each band (training)."""
        return self.bads / (self.goods + self.bads)


def _fmt(x: float) -> str:
    """A short readable number for the band labels: 0.62, 20,000, 3."""
    if abs(x) >= 1000:
        return f"{x:,.0f}"
    if float(x).is_integer():
        return f"{x:.0f}"
    return f"{x:.2f}"


def make_bands(name: str, values, bad, direction: int, min_share: float = MIN_SHARE) -> Bands:
    """Bands for one input whose share of bads moves in one direction only.

    In:  the input's name; its training values (NaN = missing); the training labels (1 = bad);
         direction +1 if more of the input should mean more risk, -1 if less; the least share
         of the clients a band may hold.
    Out: a Bands object.
    How:
      1. Fine cut: if the input has at most 12 different values, one group per value; else
         groups at the deciles (every tenth of the sorted values), so about ten groups of
         equal size.
      2. Monotone merge (pool adjacent violators): walk from the smallest values to the
         largest; whenever the share of bads of the last group goes the wrong way compared with
         the group before it, merge the two and check again with the one before.
         Example, direction +1, bad shares 0.10, 0.30, 0.20, 0.40: 0.30 then 0.20 goes down,
         so the two merge into about 0.25 -> 0.10, 0.25, 0.40.
      3. Size: while the smallest group holds less than min_share of the clients, merge it with
         the neighbor whose share of bads is closest. Merging neighbors of a monotone list
         keeps it monotone.
    """
    v = np.asarray(values, dtype=float)
    y = np.asarray(bad, dtype=int)
    missing = np.isnan(v)
    vp, yp = v[~missing], y[~missing]
    n_total = len(v)

    # 1. fine cut: the upper edge of every fine group
    distinct = np.unique(vp)
    if len(distinct) <= 12:
        uppers = list(distinct[:-1])
    else:
        uppers = list(np.unique(np.quantile(vp, np.linspace(0.1, 0.9, FINE_BINS - 1))))
    group = np.searchsorted(np.asarray(uppers), vp, side="left")
    k = len(uppers) + 1
    goods = np.bincount(group, weights=1 - yp, minlength=k).astype(float)
    bads = np.bincount(group, weights=yp, minlength=k).astype(float)
    # each block: [upper edge (inf for the last), goods, bads]
    blocks = [[uppers[i] if i < k - 1 else np.inf, goods[i], bads[i]] for i in range(k)]
    blocks = [b for b in blocks if b[1] + b[2] > 0]

    def rate(b):
        return b[2] / (b[1] + b[2])

    # 2. pool adjacent violators on the share of bads, in the expected direction
    merged: list[list[float]] = []
    for b in blocks:
        merged.append(list(b))
        while len(merged) > 1 and direction * (rate(merged[-1]) - rate(merged[-2])) < 0:
            last = merged.pop()
            merged[-1] = [last[0], merged[-1][1] + last[1], merged[-1][2] + last[2]]

    # 3. merge bands that are too small with their closest neighbor
    while len(merged) > 1:
        sizes = [b[1] + b[2] for b in merged]
        i = int(np.argmin(sizes))
        if sizes[i] >= min_share * n_total:
            break
        if i == 0:
            j = 1
        elif i == len(merged) - 1:
            j = i - 1
        else:
            left, right = merged[i - 1], merged[i + 1]
            j = (
                i - 1
                if abs(rate(left) - rate(merged[i])) <= abs(rate(right) - rate(merged[i]))
                else i + 1
            )
        lo, hi = min(i, j), max(i, j)
        merged[lo : hi + 1] = [
            [merged[hi][0], merged[lo][1] + merged[hi][1], merged[lo][2] + merged[hi][2]]
        ]

    edges = [b[0] for b in merged[:-1]]
    labels = []
    for idx in range(len(merged)):
        low = None if idx == 0 else edges[idx - 1]
        high = None if idx == len(merged) - 1 else edges[idx]
        if len(distinct) <= 12:
            # integer-like inputs: list the values the band holds
            inside = [
                d for d in distinct if (low is None or d > low) and (high is None or d <= high)
            ]
            labels.append(
                _fmt(inside[0]) if len(inside) == 1 else f"{_fmt(inside[0])} to {_fmt(inside[-1])}"
            )
        elif low is None:
            labels.append(f"up to {_fmt(high)}")
        elif high is None:
            labels.append(f"above {_fmt(low)}")
        else:
            labels.append(f"{_fmt(low)} to {_fmt(high)}")
    goods = np.array([b[1] for b in merged])
    bads = np.array([b[2] for b in merged])
    has_missing = bool(missing.any())
    if has_missing:
        labels.append("missing (nothing owed)")
        goods = np.append(goods, float((1 - y[missing]).sum()))
        bads = np.append(bads, float(y[missing].sum()))
    return Bands(name, edges, labels, goods, bads, has_missing)


@dataclass
class Scorecard:
    """A points table: each input's band gives points; the score is the sum.

    fit(X, y, directions): bands and WoE per input, then a logistic regression of "bad" on the
    WoE columns (alpha is scikit-learn 1.10's strength of the L2 price on the weights; a tiny
    value means almost no price), then points:
        ln(odds of good) = −(intercept + Σ coef_i × WoE_i)
        score = OFFSET + FACTOR × ln(odds of good)
        points of band j of input i = −FACTOR × coef_i × WoE_ij + (OFFSET − FACTOR × intercept) ÷ n
    where n is the number of inputs (the constant part is shared out evenly), rounded to whole
    points. The score of a client is the sum of its rounded points.
    """

    alpha: float = 1e-4
    bands: dict = field(default_factory=dict)
    coef: dict = field(default_factory=dict)
    intercept: float = 0.0
    points: dict = field(default_factory=dict)

    def woe_table(self, X: pd.DataFrame) -> np.ndarray:
        """One column per input: the WoE of the band each client falls in."""
        return np.column_stack([self.bands[c].woe[self.bands[c].assign(X[c])] for c in self.bands])

    def fit(self, X: pd.DataFrame, y, directions: dict) -> "Scorecard":
        """Learn the bands, the weights and the points on the training clients."""
        self.bands = {c: make_bands(c, X[c], y, directions[c]) for c in directions}
        model = LogisticRegression(alpha=self.alpha, max_iter=1000)
        model.fit(self.woe_table(X), np.asarray(y))
        self.coef = dict(zip(self.bands, model.coef_[0]))
        self.intercept = float(model.intercept_[0])
        n = len(self.bands)
        shared = (OFFSET - FACTOR * self.intercept) / n
        self.points = {
            c: np.round(-FACTOR * self.coef[c] * self.bands[c].woe + shared).astype(int)
            for c in self.bands
        }
        return self

    def points_of(self, X: pd.DataFrame) -> pd.DataFrame:
        """The points each client gets for each input (one column per input)."""
        return pd.DataFrame(
            {c: self.points[c][self.bands[c].assign(X[c])] for c in self.bands}, index=X.index
        )

    def score(self, X: pd.DataFrame) -> np.ndarray:
        """The score of every client: the sum of its points. Higher = safer."""
        return self.points_of(X).sum(axis=1).to_numpy()

    def probability_bad(self, X: pd.DataFrame) -> np.ndarray:
        """The chance of bad that a score stands for: odds of good = e^((score − OFFSET) ÷ FACTOR),
        p = 1 ÷ (1 + odds). Example: 600 points -> odds 50 -> p = 1/51 = 0.0196."""
        odds_good = np.exp((self.score(X) - OFFSET) / FACTOR)
        return 1.0 / (1.0 + odds_good)

    def table(self) -> pd.DataFrame:
        """The scorecard as a table: input, band, training clients, share bad, WoE, points."""
        rows = []
        for c, b in self.bands.items():
            for j, label in enumerate(b.labels):
                rows.append(
                    {
                        "input": c,
                        "band": label,
                        "clients": int(b.goods[j] + b.bads[j]),
                        "bad rate": b.bads[j] / (b.goods[j] + b.bads[j]),
                        "WoE": b.woe[j],
                        "points": int(self.points[c][j]),
                    }
                )
        return pd.DataFrame(rows)

    def reasons(self, X: pd.DataFrame, k: int = 3, against: dict | None = None) -> list[list[str]]:
        """The top k reason codes of every client: the inputs where it lost the most points.

        In:  clients; how many reasons; `against`: the points to compare with per input. By
             default the best band of each input ("points lost against the best band"); pass
             the average points of all applicants per input for the second method that
             Regulation B's commentary describes.
        Out: one list of input names per client, the biggest loss first; an input where the
             client lost nothing is never a reason, so a list can be shorter than k.
        """
        pts = self.points_of(X)
        best = against or {c: self.points[c].max() for c in self.bands}
        lost = pd.DataFrame({c: best[c] - pts[c] for c in self.bands}, index=X.index)
        out = []
        for row in lost.to_numpy():
            order = np.argsort(-row, kind="stable")
            out.append([list(self.bands)[i] for i in order[:k] if row[i] > 0])
        return out
