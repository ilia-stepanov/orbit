"""Reason codes: why was this loan refused? From the scorecard, from SHAP for LightGBM, and
whether the reasons are stable and make sense. Part of the lab 'A model that must explain
itself'.

Run (from the project folder, ~/orbit), after downloading the loans once (see credit_data.py):

    OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/reasons.py

It takes about two minutes. No database, no graphics card; LightGBM uses 8 threads.

What the script does:
    1. Rebuilds the three models of scorecard_lab.py (the same seeds, the same numbers) and the
       cut-offs chosen on validation; counts the refused clients of the exam.
    2. Checks SHAP: LightGBM's own TreeSHAP (predict with pred_contrib=True) against the shap
       library, and that the parts of every client add up to its raw score.
    3. Three refused clients, with the top 3 reasons of each model: the scorecard (points lost
       against the best band, and against the average points of all applicants), the monotone
       LightGBM (SHAP) and the black box (SHAP on raw columns, and summed per family of
       columns).
    4. Which input is the first reason, how often, for each model.
    5. Stability: each model trained again on 5 bootstrap samples of the training clients;
       how often the same first reason and the same three reasons come back for the same
       refused clients.
    6. Monotone or not: move one input of 1,000 exam clients in its "better" direction (more
       limit, more paid, less delay) and count the clients whose risk goes UP somewhere.
       And how often the black box names as a reason a value that is better than most.

Words used below:
    reason code    one of the top reasons given to a refused applicant, said in words
    points lost    best points of an input minus the points the client got for it
    SHAP value     the part of one client's raw score (log-odds of bad) that one input is
                   responsible for, compared with the average client: the parts of all inputs
                   add up to (raw score − average raw score). 'Which features matter' explains
                   how they are computed; here they are only read.
    TreeSHAP       the exact and fast way to compute SHAP values for trees (Lundberg and
                   others, 2020); LightGBM has it built in (pred_contrib=True)
    family         the raw columns of one kind: status_* (6 months), bill_* (6), paid_* (6), limit
    bootstrap sample   18,000 training clients drawn from the 18,000 with replacement
    raw score      a LightGBM model's sum of trees before the sigmoid: the log-odds of bad
"""

import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that the lab's files import

from credit_data import DIRECTION, INPUTS, LABEL, MEANING, MONTHS, SEED

from models import (
    best_cutoff,
    black_box,
    fit_scorecard,
    monotone_lightgbm,
    prepare,
    refit_fixed,
    tune_lightgbm,
)

FAMILIES = {
    "limit": ["limit"],
    "status": [f"status_{m}" for m in MONTHS],
    "bill": [f"bill_{m}" for m in MONTHS],
    "paid": [f"paid_{m}" for m in MONTHS],
}


def shap_parts(model, X: pd.DataFrame) -> pd.DataFrame:
    """LightGBM's TreeSHAP values: one column per input, plus 'expected' (the average raw score).

    pred_contrib=True makes predict() return, for every client, the contribution of each input
    to the raw score and, in the last column, the expected value; they add up to the raw score.
    """
    contrib = model.predict(X, pred_contrib=True)
    return pd.DataFrame(contrib, columns=list(X.columns) + ["expected"], index=X.index)


def top_reasons(parts: pd.DataFrame, k: int = 3) -> list[list[str]]:
    """The k inputs that pushed each client's risk up the most (largest positive SHAP values).

    In:  SHAP parts (one column per input, without 'expected'); k.
    Out: one list per client, largest first; an input with a part of 0 or below is never a reason.
    """
    values = parts.to_numpy()
    names = list(parts.columns)
    out = []
    for row in values:
        order = np.argsort(-row, kind="stable")
        out.append([names[i] for i in order[:k] if row[i] > 0])
    return out


def by_family(parts: pd.DataFrame) -> pd.DataFrame:
    """Add the SHAP parts of the raw columns of each family: one column per family."""
    return pd.DataFrame(
        {f: parts[cols].sum(axis=1) for f, cols in FAMILIES.items()}, index=parts.index
    )


def agreement(main: list[list[str]], other: list[list[str]]) -> tuple[float, float]:
    """How much two lists of reasons for the same clients agree.

    Out: (share of clients with the same first reason, mean share of the main model's reasons
         that also appear among the other model's reasons). Clients without any reason in
         the main list are skipped.
    """
    first, overlap, n = 0, 0.0, 0
    for a, b in zip(main, other):
        if not a:
            continue
        n += 1
        first += bool(b) and a[0] == b[0]
        overlap += len(set(a) & set(b)) / len(a)
    return first / n, overlap / n


def rises_when_better(
    predict, X: pd.DataFrame, column: str, grid, direction: int
) -> tuple[float, float]:
    """How often the chance of bad goes UP when `column` gets better.

    In:  predict(X) -> chances of bad; the clients; the input; the grid of values to try
         (sorted, smallest first); the input's direction (+1: more = riskier, so "better" is
         smaller; -1: more = safer, so "better" is larger).
    Out: two shares of the clients (every other input held fixed):
         - some step to a better value raises the chance of bad at all (by more than 1e-9);
         - somewhere on the walk from worse to better, the chance of bad climbs by more than
           1 point (0.01) above a value it had earlier: a rise a person would notice.
    Example: chances 0.30, 0.25, 0.27, 0.20 along the walk: a rise (0.25 -> 0.27), but only
             0.02 above the low of 0.25: counted in both shares.
    """
    grid = list(grid) if direction < 0 else list(grid)[::-1]  # walk from worse to better
    risks = []
    for value in grid:
        moved = X.copy()
        moved[column] = value
        risks.append(predict(moved))
    risks = np.column_stack(risks)
    any_rise = np.any(np.diff(risks, axis=1) > 1e-9, axis=1)
    lowest_so_far = np.minimum.accumulate(risks, axis=1)
    clear_rise = np.any(risks - lowest_so_far > 0.01, axis=1)
    return float(np.mean(any_rise)), float(np.mean(clear_rise))


def main() -> None:
    train, validation, exam = prepare()
    y_va = validation[LABEL]

    # --- 1. The models and the refused clients ----------------------------------------------
    print("1. The three models and their refused clients (exam)")
    card, _ = fit_scorecard(train)
    box_t = black_box(train, validation)
    mono_t = monotone_lightgbm(train, validation)
    free_t = tune_lightgbm(train, validation, INPUTS)
    box = refit_fixed(box_t, train)
    mono = refit_fixed(mono_t, train)
    same = np.allclose(box.predict_proba(exam[box_t.inputs])[:, 1], box_t.probability_bad(exam))
    print(f"   black box refitted with exactly {box_t.trees} trees gives the same chances: {same}")
    predict = {
        "scorecard": card.probability_bad,
        "monotone LightGBM": lambda X: mono.predict_proba(X[INPUTS])[:, 1],
        "black box": lambda X: box.predict_proba(X[box_t.inputs])[:, 1],
    }
    refused = {}
    for name, f in predict.items():
        cut = best_cutoff(f(validation), y_va)
        refused[name] = f(exam) >= cut
        print(
            f"   {name:<18} refuses {refused[name].sum():,} of {len(exam):,} ({refused[name].mean():.1%}) at p >= {cut:.4f}"
        )
    all_three = refused["scorecard"] & refused["monotone LightGBM"] & refused["black box"]
    print(f"   refused by all three: {all_three.sum():,}")

    # --- 2. SHAP checked -------------------------------------------------------------------
    print("\n2. SHAP: LightGBM's own TreeSHAP against the shap library (first 500 exam clients)")
    sample = exam[box_t.inputs].iloc[:500]
    ours = shap_parts(box, sample)
    explainer = shap.TreeExplainer(box)  # the shap library's TreeSHAP on the same trees
    with warnings.catch_warnings():  # shap 0.54 warns that its output format changed: harmless
        warnings.simplefilter("ignore", UserWarning)
        theirs = explainer.shap_values(sample)
    theirs = theirs[1] if isinstance(theirs, list) else theirs
    print(
        f"   largest difference between the two: {np.abs(ours.drop(columns='expected').to_numpy() - theirs).max():.2e}"
    )
    raw = box.predict(sample, raw_score=True)
    added = ours.sum(axis=1).to_numpy()
    print(
        f"   parts + expected value = raw score: largest gap {np.abs(added - raw).max():.2e}; expected value {ours['expected'].iloc[0]:.4f} (log-odds), the chance {1 / (1 + np.exp(-ours['expected'].iloc[0])):.4f}"
    )

    # reasons of every model for every exam client
    average_points = {c: card.points_of(train)[c].mean() for c in card.bands}
    box_parts = shap_parts(box, exam[box_t.inputs]).drop(columns="expected")
    mono_parts = shap_parts(mono, exam[INPUTS]).drop(columns="expected")
    reasons = {
        "scorecard": card.reasons(exam),
        "scorecard, vs average": card.reasons(exam, against=average_points),
        "monotone LightGBM": top_reasons(mono_parts),
        "black box": top_reasons(box_parts),
        "black box, families": top_reasons(by_family(box_parts)),
    }

    # --- 3. Three refused clients -------------------------------------------------------------
    print("\n3. Three clients refused by all three models, and their top 3 reasons")
    pts = card.points_of(exam)
    best = {c: card.points[c].max() for c in card.bands}
    for i in np.flatnonzero(all_three)[:3]:
        row = exam.iloc[i]
        print(
            f"   client id {int(row['id'])} (really {'bad' if row[LABEL] else 'good'}); score {int(pts.iloc[i].sum())}"
        )
        print("     inputs:", ", ".join(f"{c} {row[c]:.4g}" for c in INPUTS))
        lost = ", ".join(f"{c} -{best[c] - pts.iloc[i][c]}" for c in card.bands)
        print(f"     points lost against the best band: {lost}")
        for name, r in reasons.items():
            print(f"     {name:<22} {r[i]}")
        values = box_parts.iloc[i].sort_values(ascending=False).head(5)
        print(
            "     black box, largest SHAP parts:",
            ", ".join(f"{c} {v:+.3f} (value {row[c]:,.0f})" for c, v in values.items()),
        )

    # --- 4. The first reason, how often ------------------------------------------------------
    print("\n4. The first reason among each model's own refused clients (share of them)")
    for name, r in reasons.items():
        model = name.split(",")[0]
        firsts = pd.Series([x[0] if x else "(none)" for x, keep in zip(r, refused[model]) if keep])
        counts = firsts.value_counts(normalize=True)
        print(f"   {name:<22}", ", ".join(f"{k} {v:.0%}" for k, v in counts.head(6).items()))
    print(
        "   in words, the scorecard's inputs:", "; ".join(f"{c} = {MEANING[c]}" for c in card.bands)
    )

    # --- 5. Stability -----------------------------------------------------------------------
    print("\n5. Stability: each model trained again on 5 bootstrap samples of the training clients")
    rng = np.random.default_rng(SEED)
    samples = [rng.integers(0, len(train), size=len(train)) for _ in range(5)]
    results = {
        name: [] for name in ["scorecard", "monotone LightGBM", "black box", "black box, families"]
    }
    for b, rows in enumerate(samples):
        boot = train.iloc[rows].reset_index(drop=True)
        card_b, _ = fit_scorecard(boot)
        mono_b = refit_fixed(mono_t, train, rows, seed=SEED + 1 + b)
        box_b = refit_fixed(box_t, train, rows, seed=SEED + 1 + b)
        parts_b = shap_parts(box_b, exam[box_t.inputs]).drop(columns="expected")
        new = {
            "scorecard": card_b.reasons(exam),
            "monotone LightGBM": top_reasons(
                shap_parts(mono_b, exam[INPUTS]).drop(columns="expected")
            ),
            "black box": top_reasons(parts_b),
            "black box, families": top_reasons(by_family(parts_b)),
        }
        for name, found in results.items():
            model = name.split(",")[0]
            keep = refused[model]
            main_r = [r for r, k in zip(reasons[name], keep) if k]
            new_r = [r for r, k in zip(new[name], keep) if k]
            found.append(agreement(main_r, new_r))
    for name, values in results.items():
        firsts = [v[0] for v in values]
        overlaps = [v[1] for v in values]
        print(
            f"   {name:<22} same first reason {np.mean(firsts):.1%} (lowest {min(firsts):.1%});"
            f" of the three reasons, {np.mean(overlaps):.1%} come back (lowest {min(overlaps):.1%})"
        )

    # --- 6. Monotone or not -----------------------------------------------------------------
    print(
        "\n6. Does a better value ever raise the risk? (1,000 exam clients, one input moved at a time)"
    )
    print("   share of clients with any rise / with a rise of more than 1 point of chance")
    some = exam.iloc[:1000]
    free = refit_fixed(free_t, train)
    grids = {c: np.unique(np.quantile(train[c].dropna(), np.linspace(0, 1, 21))) for c in INPUTS}
    print(
        "   the scorecard's points table, monotone in every input:",
        all(
            np.all(np.diff(card.points[c][: len(card.bands[c].edges) + 1]) * -DIRECTION[c] >= 0)
            for c in card.bands
        ),
    )
    for name, f in [
        ("scorecard", card.probability_bad),
        ("monotone LightGBM", predict["monotone LightGBM"]),
        ("LightGBM, six inputs, free", lambda X: free.predict_proba(X[INPUTS])[:, 1]),
    ]:
        shares = {c: rises_when_better(f, some, c, grids[c], DIRECTION[c]) for c in INPUTS}
        print(
            f"   {name:<26}", ", ".join(f"{c} {v[0]:.1%} / {v[1]:.1%}" for c, v in shares.items())
        )
    box_dirs = {"limit": -1, "paid_sep": -1, "paid_aug": -1, "status_sep": +1}
    box_grids = {
        "limit": grids["limit"],
        "paid_sep": np.unique(np.quantile(train["paid_sep"], np.linspace(0, 0.99, 21))),
        "paid_aug": np.unique(np.quantile(train["paid_aug"], np.linspace(0, 0.99, 21))),
        "status_sep": np.arange(0, 9),
    }
    shares = {
        c: rises_when_better(predict["black box"], some, c, box_grids[c], d)
        for c, d in box_dirs.items()
    }
    print(
        f"   {'black box (raw columns)':<26}",
        ", ".join(f"{c} {v[0]:.1%} / {v[1]:.1%}" for c, v in shares.items()),
    )

    # a reason that names a better-than-most value
    keep = refused["black box"]
    medians = train[["limit"] + FAMILIES["paid"]].median()
    odd, total = 0, 0
    for r, (_, row) in zip(
        [r for r, k in zip(reasons["black box"], keep) if k], exam[keep].iterrows()
    ):
        total += 1
        odd += any(c in medians.index and row[c] > medians[c] for c in r)
    print(
        f"   black box: refused clients whose top 3 reasons name a limit or a payment ABOVE the training median: {odd:,} of {total:,} ({odd / total:.1%})"
    )


if __name__ == "__main__":
    main()
