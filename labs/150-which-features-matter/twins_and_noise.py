"""What each view does with a column of pure noise and with columns that carry the same
information (twins), and what is really lost when a column is taken away.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/twins_and_noise.py

It takes about two minutes on our server. It reads the shop's database (only reads), uses
no graphics card and never opens the exam.

What the script does:
    1. The noise column in two models: the page's model (43 trees, leaves of at least
       1,000 orders) and a deliberately oversized one (500 trees of 63 leaves, leaves of 20
       orders, no early stopping). For each: the gain of the noise column, its permutation
       importance on the training orders and on validation, and its mean SHAP size.
    2. Twins made on purpose: a copy of slack with a little noise added (slack_twin), so the
       two columns carry almost the same information. The model is trained with and without
       the twin; for both columns: gain, permutation one at a time, permutation of the two
       TOGETHER, mean SHAP size, and the AUC when one or both are left out and the model is
       trained again.
    3. Natural twins of the shop: pairs of correlated columns (price and freight, distance_km
       and same_state, slack and promised_days, the four columns of geography), each column
       shuffled alone and the group shuffled together.
    4. Drop-column importance for every column: train the model again without it and
       measure the validation AUC. It is the slow, direct answer to "do we need it?".

Words used below:
    twins               two columns that carry nearly the same information, so the model can
                        get it from either one (here: a correlation of about 1)
    Spearman            a correlation computed on ranks (1 = same order of the rows)
    grouped permutation shuffling several columns with the same new order of rows, so that
                        none of them can stand in for another
    drop-column         train the model again without one column and compare the AUC: it
                        asks "how good can a model be without it?", not "how much does this
                        model use it?"
    See shared.py and three_views.py for permutation, SHAP value and gain.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shap

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import shared` works
# and `import common` (the lab of 'XGBoost, LightGBM and CatBoost', for paired_ranges)
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))

from common import paired_ranges
from shared import (
    CATEGORIES,
    FEATURES,
    NOISE,
    SEED,
    THREADS,
    Recipe,
    auc,
    grouped_permutation,
    labels,
    load,
    permutation,
    show_table,
    train_main,
    train_model,
)

# The deliberately oversized model: the same library and columns, much more freedom:
# 63 leaves per tree (the page's model has 15), leaves of only 20 orders (instead of 1,000),
# and a fixed 500 trees with no early stopping, so it can learn the training orders by heart.
BIG = {"learning_rate": 0.05, "num_leaves": 63, "min_child_samples": 20, "n_estimators": 500}


def mean_abs_shap(model, frame: pd.DataFrame, features) -> pd.Series:
    """The mean size of the SHAP values of every column over the orders of `frame`."""
    values = shap.TreeExplainer(model)(frame[list(features)]).values
    return pd.Series(np.abs(values).mean(axis=0), index=list(features))


def gain_share(model, features) -> pd.Series:
    """Each column's share of the total gain of the model, in percent."""
    gain = model.booster_.feature_importance("gain")
    return pd.Series(100 * gain / gain.sum(), index=list(features))


def noise_part(train, valid) -> None:
    """Part 1: what the views say about a column that is pure noise."""
    # the page's model (early stopping) and the oversized one, trained on the same orders
    small, n_small = train_main(train)
    big_recipe = Recipe("lightgbm", BIG, features=tuple(FEATURES), cats=tuple(CATEGORIES))
    big, _ = train_model(big_recipe, train, THREADS)
    rows = {}
    # for each model: the noise column's share of the gain and its number of questions (both
    # counted on the training orders while the trees grew), its permutation importance on
    # the training orders and on validation, and its mean SHAP size on both
    for name, model in ((f"page's model, {n_small} trees", small), ("oversized, 500 trees", big)):
        share = gain_share(model, FEATURES)
        splits = model.booster_.feature_importance("split")[FEATURES.index(NOISE)]
        p_train = permutation(model, train).loc[NOISE]
        p_valid = permutation(model, valid).loc[NOISE]
        s_train = mean_abs_shap(model, train, FEATURES)
        s_valid = mean_abs_shap(model, valid, FEATURES)
        rows[name] = {
            "AUC_train": auc(model, train),
            "AUC_valid": auc(model, valid),
            "noise_splits": splits,
            "noise_gain_%": share[NOISE],
            "noise_gain_rank": int(share.rank(ascending=False)[NOISE]),
            "perm_train": p_train["mean"],
            "perm_valid": p_valid["mean"],
            "perm_valid_spread": p_valid["std"],
            "shap_train": s_train[NOISE],
            "shap_valid": s_valid[NOISE],
            "shap_rank": int(s_valid.rank(ascending=False)[NOISE]),
        }
    # print the measurements of each model, a few lines per model
    for name, row in rows.items():
        print(f"   {name}: AUC training {row['AUC_train']:.4f}, validation {row['AUC_valid']:.4f}")
        print(
            f"      noise: {row['noise_splits']} questions, {row['noise_gain_%']:.2f}% of the "
            f"total gain (rank {row['noise_gain_rank']} of {len(FEATURES)})"
        )
        print(
            f"      noise: permutation on training {row['perm_train']:+.4f}, on validation "
            f"{row['perm_valid']:+.4f} (spread {row['perm_valid_spread']:.4f})"
        )
        print(
            f"      noise: mean |SHAP| on training {row['shap_train']:.4f}, on validation "
            f"{row['shap_valid']:.4f} (rank {row['shap_rank']} of {len(FEATURES)})"
        )


def twin_part(train, valid) -> None:
    """Part 2: a twin of slack made on purpose, and what each view does with the pair."""
    rng = np.random.default_rng(SEED + 1)
    spread = train["slack"].std()
    frames = []
    for frame in (train, valid):
        frame = frame.copy()
        # the twin: slack plus a small random wobble (5% of slack's spread)
        frame["slack_twin"] = frame["slack"] + rng.normal(0, 0.05 * spread, len(frame))
        frames.append(frame)
    train2, valid2 = frames
    # how alike the twins are: Spearman correlation of their ranks on the training orders
    rho = train2[["slack", "slack_twin"]].corr(method="spearman").iloc[0, 1]
    print(f"   slack_twin = slack + a random wobble of 5% of its spread; Spearman {rho:.4f}")
    with_twin = FEATURES + ["slack_twin"]
    without_slack = [c for c in FEATURES if c != "slack"]
    # the page's model without the twin and the same recipe with it (early stopping in both)
    one, n_one = train_main(train2, FEATURES)
    two, n_two = train_main(train2, with_twin)
    print(f"   without the twin: {n_one} trees, validation AUC {auc(one, valid2):.4f}")
    print(f"   with the twin:    {n_two} trees, validation AUC {auc(two, valid2, with_twin):.4f}")

    # for each model: the twins' share of the gain, permutation of each one alone, mean SHAP
    # size; then the two together (gain and SHAP summed, permutation shuffled together)
    rows = {}
    for name, model, feats in (("without twin", one, FEATURES), ("with twin", two, with_twin)):
        share = gain_share(model, feats)
        perm = permutation(model, valid2, feats)
        shap_size = mean_abs_shap(model, valid2, feats)
        for column in ("slack", "slack_twin"):
            if column in feats:
                rows[f"{name}: {column}"] = {
                    "gain_%": share[column],
                    "perm_alone": perm.loc[column, "mean"],
                    "mean_abs_shap": shap_size[column],
                }
        pair = [c for c in ("slack", "slack_twin") if c in feats]
        together, _ = grouped_permutation(model, valid2, pair, feats)
        rows[f"{name}: both, summed or together"] = {
            "gain_%": share[pair].sum(),
            "perm_alone": together,
            "mean_abs_shap": shap_size[pair].sum(),
        }
    table = pd.DataFrame(rows).T
    show_table(
        table,
        {"gain_%": "{:.1f}", "perm_alone": "{:+.4f}", "mean_abs_shap": "{:.4f}"},
        index_name="model: column (perm of 'both' = shuffled together)",
    )
    print("   train again without a column (validation AUC):")
    for name, feats in (
        ("all columns and the twin", with_twin),
        ("without slack (the twin stays)", [c for c in with_twin if c != "slack"]),
        ("without the twin (slack stays)", FEATURES),
        ("without both", without_slack),
    ):
        model, n = train_main(train2, feats)
        print(f"      {name:<32} {n:>3} trees  AUC {auc(model, valid2, feats):.4f}")


def pairs_part(model, valid) -> None:
    """Part 3: natural twins of the shop, shuffled alone and together."""
    groups = [
        ["price", "freight"],
        ["distance_km", "same_state"],
        ["slack", "promised_days"],
        ["distance_km", "freight"],
        ["customer_state", "seller_state", "same_state", "distance_km"],
    ]
    numeric = valid[["price", "freight", "distance_km", "same_state", "slack", "promised_days"]]
    rho = numeric.corr(method="spearman")
    for a, b in (
        ("price", "freight"),
        ("distance_km", "same_state"),
        ("slack", "promised_days"),
        ("distance_km", "freight"),
    ):
        print(f"   Spearman {a} / {b}: {rho.loc[a, b]:+.2f}")
    single = permutation(model, valid)
    rows = {}
    for group in groups:
        together, spread = grouped_permutation(model, valid, group)
        rows[" + ".join(group)] = {
            "alone_each": " ".join(f"{single.loc[c, 'mean']:+.4f}" for c in group),
            "sum_alone": single.loc[group, "mean"].sum(),
            "together": together,
            "together_spread": spread,
        }
    table = pd.DataFrame(rows).T
    show_table(
        table,
        {"sum_alone": "{:+.4f}", "together": "{:+.4f}", "together_spread": "{:.4f}"},
        index_name="group",
    )


def drop_column_part(train, valid, model, perm: pd.DataFrame) -> None:
    """Part 4: drop-column importance of every column, next to its permutation importance.

    drop_column = AUC of the page's model - AUC of a model trained again without the column.
    Is a difference of a few thousandths real? The paired bootstrap of 'Is the difference
    real?' (paired_ranges() of labs/147-.../common.py, 500 draws of the validation orders,
    both models scored on the same draws) gives a 95% range for it.
    """
    y = labels(valid)
    p_all = model.predict_proba(valid[FEATURES])[:, 1]
    base_auc = auc(model, valid)
    rows = {}
    for column in FEATURES:
        feats = [c for c in FEATURES if c != column]
        smaller, n = train_main(train, feats)
        p_without = smaller.predict_proba(valid[feats])[:, 1]
        low, high = paired_ranges(y, p_without, p_all, draws=500)["auc"]  # all minus without
        rows[column] = {
            "trees": n,
            "AUC_without": auc(smaller, valid, feats),
            "drop_column": base_auc - auc(smaller, valid, feats),
            "range_95": f"{low:+.4f} to {high:+.4f}",
            "perm_valid": perm.loc[column, "mean"],
        }
    table = pd.DataFrame(rows).T
    show_table(
        table,
        {
            "trees": "{:.0f}",
            "AUC_without": "{:.4f}",
            "drop_column": "{:+.4f}",
            "perm_valid": "{:+.4f}",
        },
    )


def main() -> None:
    print("1. The noise column")
    data = load()
    train, valid = data["train"], data["valid"]
    noise_part(train, valid)

    print("\n2. Twins made on purpose: slack and slack_twin")
    twin_part(train, valid)

    print("\n3. Natural twins: shuffled alone, and shuffled together (validation, 10 shuffles)")
    model, _ = train_main(train)
    pairs_part(model, valid)

    print("\n4. Drop-column importance: train again without each column (validation AUC)")
    print(f"   the page's model with every column: validation AUC {auc(model, valid):.4f}")
    drop_column_part(train, valid, model, permutation(model, valid))
    print(f"   (validation late share {labels(valid).mean():.2%})")


if __name__ == "__main__":
    main()
