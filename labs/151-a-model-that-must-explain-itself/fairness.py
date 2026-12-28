"""A fairness check of the credit models: approval and error rates by sex, age and marital
status, and why leaving those columns out is not enough. Part of the lab 'A model that must
explain itself'.

Run (from the project folder, ~/orbit), after downloading the loans once (see credit_data.py):

    OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/fairness.py

It takes about a minute. No database, no graphics card; LightGBM uses 8 threads.

What the script does:
    1. Rebuilds the three models of scorecard_lab.py and their cut-offs (chosen on validation).
       None of them was given sex, age, marital status or education.
    2. For every group of the exam clients: how many, how many really bad, and for each model
       the approval rate, the ratio to the best-treated group, the bad rate among the
       approved, the share of good clients refused and the share of bad clients approved, and
       the mean chance of bad against the true share (is the model calibrated in the group?).
    3. Proxies: how well the inputs the models DO see can guess each protected column (a
       LightGBM trained to predict it; AUC on the exam), and the median credit limit per group.
    4. What happens if the black box is GIVEN the protected columns: AUC, approval rates at the
       same number of approvals, and the mean chance of bad by sex.

Words used below:
    group              the clients who share one value of a protected column, such as "female"
    approval rate      the share of a group's clients approved
    ratio to the best  a group's approval rate divided by the highest approval rate among the
                       groups of the same column; the "four-fifths rule" of US employment
                       rules treats a ratio below 0.8 as a sign of adverse impact
    good refused       of the group's good clients (who paid), the share refused: a false refusal
    bad approved       of the group's bad clients, the share approved: a missed bad
    proxy              an input that carries information about a protected column, so a model
                       can treat groups differently without ever seeing the column
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that the lab's files import

from credit_data import INPUTS, LABEL, PROTECTED, RAW_INPUTS, group_columns

from models import (
    best_cutoff,
    black_box,
    fit_scorecard,
    monotone_lightgbm,
    new_lightgbm,
    prepare,
    scores,
    tune_lightgbm,
)
from scratch.metrics.roc import roc_auc_by_ranks


def group_table(
    groups: pd.Series, bad: np.ndarray, p_bad: np.ndarray, cutoff: float
) -> pd.DataFrame:
    """Approval and error rates of one model for every value of one protected column.

    In:  the group of every client; the true labels; the model's chances of bad; its cut-off.
    Out: one row per group: clients, true share of bad, approval rate, ratio to the best
         group, bad rate among the approved, good refused, bad approved, mean chance of bad.
    """
    approved = p_bad < cutoff
    rows = []
    for g in sorted(groups.unique()):
        inside = (groups == g).to_numpy()
        y, a, p = bad[inside], approved[inside], p_bad[inside]
        rows.append(
            {
                "group": g,
                "clients": int(inside.sum()),
                "really bad": y.mean(),
                "approved": a.mean(),
                "bad rate of approved": y[a].mean(),
                "good refused": (~a[y == 0]).mean(),
                "bad approved": a[y == 1].mean(),
                "mean chance": p.mean(),
            }
        )
    table = pd.DataFrame(rows)
    table.insert(4, "ratio to best", table["approved"] / table["approved"].max())
    return table


def main() -> None:
    train, validation, exam = prepare()
    y_va, y_ex = validation[LABEL], exam[LABEL].to_numpy()
    groups = group_columns(exam)

    # --- 1. The models -----------------------------------------------------------------------
    print("1. The three models (none was given sex, age, marital status or education)")
    card, _ = fit_scorecard(train)
    box = black_box(train, validation)
    mono = monotone_lightgbm(train, validation)
    models = {
        "scorecard": card.probability_bad,
        "monotone LightGBM": mono.probability_bad,
        "black box": box.probability_bad,
    }
    cutoffs = {name: best_cutoff(f(validation), y_va) for name, f in models.items()}
    print(
        "   cut-offs (chance of bad, chosen on validation):",
        ", ".join(f"{k} {v:.4f}" for k, v in cutoffs.items()),
    )

    # --- 2. Rates by group -----------------------------------------------------------------
    print("\n2. Approval and error rates by group (exam, 6,000 clients)")
    fmt = {
        c: "{:.3f}".format
        for c in [
            "really bad",
            "approved",
            "ratio to best",
            "bad rate of approved",
            "good refused",
            "bad approved",
            "mean chance",
        ]
    }
    for column in ["sex", "age", "marriage"]:
        for name, f in models.items():
            table = group_table(groups[column], y_ex, f(exam), cutoffs[name])
            print(f"   {column}, {name}:")
            print("    ", table.to_string(index=False, formatters=fmt).replace("\n", "\n     "))

    # --- 3. Proxies --------------------------------------------------------------------------
    print(
        "\n3. Proxies: can the inputs the models see guess the protected columns? (AUC on the exam)"
    )
    seen = RAW_INPUTS + [c for c in INPUTS if c not in RAW_INPUTS]
    targets = {
        "female": (train["sex"] == 2, exam["sex"] == 2),
        "45 and over": (train["age"] >= 45, exam["age"] >= 45),
        "under 30": (train["age"] < 30, exam["age"] < 30),
        "married": (train["marriage"] == 1, exam["marriage"] == 1),
    }
    for name, (y_train_g, y_exam_g) in targets.items():
        guesser = new_lightgbm(15, 100, n_trees=300)  # a fixed, modest setting; no tuning
        guesser.fit(train[seen], y_train_g.astype(int))
        auc = roc_auc_by_ranks(y_exam_g.astype(int), guesser.predict_proba(exam[seen])[:, 1])
        importance = pd.Series(guesser.booster_.feature_importance("gain"), index=seen).nlargest(3)
        print(
            f"   {name:<12} AUC {auc:.4f}; the inputs it leans on most (gain): {', '.join(importance.index)}"
        )
    print("   median credit limit (NT$) by group, all 30,000 clients:")
    everyone = pd.concat([train, validation, exam])
    all_groups = group_columns(everyone)
    for column in ["sex", "age", "marriage"]:
        medians = everyone.groupby(all_groups[column])["limit"].median()
        print(f"     {column:<8}", ", ".join(f"{g} {v:,.0f}" for g, v in medians.items()))

    # --- 4. Given the protected columns -----------------------------------------------------
    print(
        "\n4. The black box GIVEN sex, age, marital status and education (same setting, early stopping on validation)"
    )
    given = tune_lightgbm(train, validation, RAW_INPUTS + PROTECTED, grid=[(box.leaves, box.brake)])
    p_given = given.probability_bad(exam)
    p_box = box.probability_bad(exam)
    print(
        f"   exam AUC without them {scores(y_ex, p_box)['AUC']:.4f}, with them {scores(y_ex, p_given)['AUC']:.4f}"
    )
    # compare at the same number of approvals: the black box's own count at its cut-off
    k = int((p_box < cutoffs["black box"]).sum())
    print(
        f"   at the same number of approvals ({k:,} of {len(p_box):,}, the least risky clients of each):"
    )
    for column in ["sex", "age"]:
        line = []
        for g in sorted(groups[column].unique()):
            inside = (groups[column] == g).to_numpy()
            rate = [
                np.isin(np.flatnonzero(inside), np.argsort(p, kind="stable")[:k]).mean()
                for p in (p_box, p_given)
            ]
            line.append(f"{g} {rate[0]:.3f} -> {rate[1]:.3f}")
        print(f"   approval by {column}:", "; ".join(line))
    print("   mean chance of bad by sex, without -> with them (true share):")
    for g in ["female", "male"]:
        inside = (groups["sex"] == g).to_numpy()
        print(
            f"     {g:<6} {p_box[inside].mean():.4f} -> {p_given[inside].mean():.4f} ({y_ex[inside].mean():.4f})"
        )


if __name__ == "__main__":
    main()
