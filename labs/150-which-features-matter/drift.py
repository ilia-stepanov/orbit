"""One honest drift view: which inputs does the model lean on whose meaning changed in the
summer of 2018?

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/drift.py

It takes about half a minute. It reads the shop's database (only reads) and uses no graphics
card.

About the exam: this script scores the exam months (June to August 2018) to EXPLAIN a result
that is already known, not to choose anything. The decision about these models was made in
'XGBoost, LightGBM and CatBoost', where the exam was opened once for every candidate; no
setting, input or model of this page is picked by what this script prints.

What the script does:
    1. Trains the page's model (LightGBM, 14 richer inputs + noise) on the orders before
       March 2018, as three_views.py does.
    2. Its AUC on the validation months (March to May 2018) and on the exam months.
    3. Permutation importance of every column on validation and on the exam, 10 shuffles
       each: a column whose importance turns negative on the exam is one the model would
       have done better without in the summer.
    4. The mean SHAP size of every column on both periods: SHAP never looks at the labels,
       so it shows how hard the model leans on a column, not whether the lean is right.
    5. For distance_km and promised_days: the real share of late orders in each band, on
       validation and on the exam, next to the model's mean push (SHAP) in that band.

Words used below: see shared.py and three_views.py (permutation, SHAP value, raw score).
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import shared` works

from shared import FEATURES, auc, load, permutation, rank, show_table, train_main

DISTANCE_BANDS = [0, 100, 300, 600, 1000, np.inf]  # kilometers
PROMISE_BANDS = [0, 10, 15, 20, 25, 30, np.inf]  # promised days


def shap_values(model, frame: pd.DataFrame) -> pd.DataFrame:
    """SHAP values (tree_path_dependent) of every order of `frame`, one column per input."""
    values = shap.TreeExplainer(model)(frame[FEATURES]).values
    return pd.DataFrame(values, columns=FEATURES, index=frame.index)


def bands(column: str, edges: list, periods: dict) -> None:
    """Real share of late orders and the model's mean SHAP push, band by band, per period."""
    rows = {}
    for name, (frame, values) in periods.items():
        cut = pd.cut(frame[column], edges, right=False)
        grouped = pd.DataFrame({"late": frame["late"], "push": values[column], "band": cut})
        stats = grouped.groupby("band", observed=True).agg(
            n=("late", "size"), late=("late", "mean"), push=("push", "mean")
        )
        for band, row in stats.iterrows():
            key = f"{band.left:g} to {band.right:g}"
            rows.setdefault(key, {})
            rows[key][f"{name}_orders"] = row["n"]
            rows[key][f"{name}_late_%"] = 100 * row["late"]
            rows[key][f"{name}_push"] = row["push"]
    table = pd.DataFrame(rows).T
    formats = {c: "{:,.0f}" if c.endswith("orders") else "{:.2f}" for c in table.columns}
    formats.update({c: "{:+.3f}" for c in table.columns if c.endswith("push")})
    show_table(table, formats, index_name=f"{column} band")


def main() -> None:
    print("1. The page's model, trained on the orders before March 2018")
    data = load()
    train, valid, exam = data["train"], data["valid"], data["exam"]
    model, n_trees = train_main(train)
    print(
        f"   {n_trees} trees; validation {len(valid):,} orders ({valid['late'].mean():.2%} late), "
        f"exam {len(exam):,} orders ({exam['late'].mean():.2%} late)"
    )

    print("\n2. AUC of the same model on both periods (the exam only to explain, see the top)")
    print(f"   validation {auc(model, valid):.4f}, exam {auc(model, exam):.4f}")

    print("\n3. Permutation importance (AUC fall, 10 shuffles) on validation and on the exam")
    p_valid, p_exam = permutation(model, valid), permutation(model, exam)
    table = pd.DataFrame(
        {
            "valid": p_valid["mean"],
            "valid_spread": p_valid["std"],
            "exam": p_exam["mean"],
            "exam_spread": p_exam["std"],
            "rank_valid": rank(p_valid["mean"]),
            "rank_exam": rank(p_exam["mean"]),
        }
    )
    formats = {c: "{:+.4f}" for c in ("valid", "valid_spread", "exam", "exam_spread")}
    show_table(table, formats)

    print("\n4. Mean SHAP size (no labels used) on validation and on the exam")
    s_valid, s_exam = shap_values(model, valid), shap_values(model, exam)
    sizes = pd.DataFrame(
        {
            "valid_mean_abs": s_valid.abs().mean(),
            "exam_mean_abs": s_exam.abs().mean(),
            "valid_mean": s_valid.mean(),
            "exam_mean": s_exam.mean(),
        }
    )
    show_table(sizes, {c: "{:+.4f}" if "mean_abs" not in c else "{:.4f}" for c in sizes})

    print("\n5. Real share of late orders and the model's push, band by band")
    periods = {"valid": (valid, s_valid), "exam": (exam, s_exam)}
    bands("distance_km", DISTANCE_BANDS, periods)
    print()
    bands("promised_days", PROMISE_BANDS, periods)


if __name__ == "__main__":
    main()
