"""Ask one model which columns it relies on, in three ways (and a fourth for contrast), and
put the answers side by side.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/150-which-features-matter/three_views.py

It takes about a minute on our server. It reads the shop's database (only reads: nothing is
written), uses no graphics card and never opens the exam (drift.py does, for a diagnosis
only). OPENBLAS_NUM_THREADS=1 keeps NumPy on one thread; OMP_NUM_THREADS=8 lets LightGBM and
XGBoost use the 8 threads they are given (THREADS in shared.py).

What the script does:
    1. Loads the orders and trains the page's model: LightGBM with the 14 richer inputs of
       the lab copy of 'XGBoost, LightGBM and CatBoost' plus a column of pure noise, on the
       57,317 orders before March 2018, scored on March to May 2018 (20,550 orders).
    2. View 1, the importance the library keeps while it builds its trees: how many
       questions ask about each column (LightGBM "split") and how much those questions
       lowered the training loss in total (LightGBM "gain"); the same for XGBoost, which
       has four kinds ("weight", "gain" = AVERAGE gain per question, "total_gain", "cover").
    3. View 2, permutation importance: how much the AUC falls when one column is shuffled,
       on the validation months and on the training orders, 10 shuffles each, with the
       spread of the 10.
    4. View 3, SHAP values: for every validation order, how much each column pushed its
       raw score up or down from the average; the check that they add up to the model's
       raw score; their mean size per column; three single orders explained; and a text
       "dependence view": the SHAP of slack and of distance_km against their values.
    5. View 4, for contrast: the weights of a logistic regression on the same numbers
       (inputs scaled to one spread, so the weights can be compared).
    6. One table with the rank of every column in every view.
    7. A closer look at seller_late_rate, the column the views disagree on most: how well
       it ranks the orders alone (its AUC as a score) on training and on validation, and
       its average month by month next to the share of late orders.

Words used below:
    raw score       the model's output before the sigmoid: the log-odds ln(p / (1 - p)); a
                    boosted model's raw score is a start value plus the sum of its trees
    gain            how much one question of a tree lowered the training loss when it was
                    chosen (the formula of the XGBoost paper; 'XGBoost, LightGBM and CatBoost')
    SHAP value      the share of one column in moving one order's raw score away from the
                    average raw score; for every order, the start value plus all its SHAP
                    values equals its raw score (Lundberg and Lee, 2017)
    TreeExplainer   SHAP's exact, fast method for tree models (Lundberg and others, 2020);
                    for LightGBM it hands the work to LightGBM's own code
                    (predict(..., pred_contrib=True))
    spread          the standard deviation: the typical distance of values from their mean
    log-odds        ln(p / (1 - p)); 0 means 50%, -2.64 means 6.6%
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import shap
from scipy.special import expit
from sklearn.metrics import roc_auc_score

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import shared` works

from shared import (
    FEATURES,
    NUMBERS,
    THREADS,
    auc,
    labels,
    load,
    permutation,
    rank,
    show_table,
    train_main,
    train_model,
    xgb_recipe,
)

from orbit.models.delivery.train import build_pipeline


def library_importance(model, xgb_model) -> pd.DataFrame:
    """View 1: what LightGBM and XGBoost counted while they grew their trees.

    LightGBM: booster_.feature_importance("split") counts the questions about each column;
    ("gain") adds up the gain of those questions. XGBoost: get_score(importance_type=...)
    with "weight" (the count of questions), "gain" (the AVERAGE gain of one question),
    "total_gain" (their sum) and "cover" (the average sum of hessians of the orders that
    reached such a question). A column never asked about is missing from XGBoost's answer: 0.
    """
    booster = model.booster_
    xgb = xgb_model.get_booster()
    table = pd.DataFrame(index=FEATURES)
    table["lgb_split"] = booster.feature_importance("split")
    gain = booster.feature_importance("gain")
    table["lgb_gain"] = gain
    table["lgb_gain_%"] = 100 * gain / gain.sum()  # the share of the total gain
    for kind in ("weight", "gain", "total_gain", "cover"):
        score = xgb.get_score(importance_type=kind)
        table[f"xgb_{kind}"] = [score.get(c, 0.0) for c in FEATURES]
    return table


def shap_view(model, valid: pd.DataFrame):
    """View 3: SHAP values of every validation order, checked against the raw score.

    shap.TreeExplainer(model) builds the explainer; with no background data it uses the
    "tree_path_dependent" way: the training orders that went down each branch stand in for
    "the average order". explainer(X) returns an Explanation: .values (one row per order,
    one SHAP value per column) and .base_values (the start value, the same for every order).
    Out: (values as a DataFrame, base value, raw scores of the model).
    """
    explainer = shap.TreeExplainer(model)
    explanation = explainer(valid[FEATURES])
    values = pd.DataFrame(explanation.values, columns=FEATURES, index=valid.index)
    base = float(np.ravel(explanation.base_values)[0])
    raw = model.predict(valid[FEATURES], raw_score=True)  # log-odds before the sigmoid
    return values, base, raw


def explain_one(name: str, row: pd.Series, values: pd.Series, base: float, top: int = 6) -> None:
    """Print one order's explanation: the start value, the largest pushes, and the sum."""
    raw = base + values.sum()
    print(
        f"   {name}: chance of late {expit(raw):.1%} (raw score {raw:+.3f}), late = {row['late']}"
    )
    print(f"      start value (average raw score)  {base:+.3f}  = {expit(base):.1%}")
    order = values.abs().sort_values(ascending=False).index
    for column in order[:top]:
        value = row[column]
        shown = f"{value:.3f}" if isinstance(value, float) else str(value)
        print(f"      {column:<17} = {shown:<16} SHAP {values[column]:+.3f}")
    rest = values[order[top:]].sum()
    print(f"      the other {len(order) - top} columns together           SHAP {rest:+.3f}")
    print(f"      sum: {base:+.3f} + {values.sum():+.3f} = {raw:+.3f}")


def dependence(column: str, valid: pd.DataFrame, values: pd.DataFrame, bins: int = 8) -> None:
    """A dependence view as text: the SHAP of one column against its own value.

    The orders are cut into `bins` groups of equal size by the column's value; for each
    group: the range of values, the mean SHAP of the column, the lowest and highest SHAP
    (a wide range means the push depends on other columns too: an interaction), and the real
    share of late orders in the group.
    """
    groups = pd.qcut(valid[column], bins, duplicates="drop")
    frame = pd.DataFrame({"shap": values[column], "late": valid["late"], "group": groups})
    rows = frame.groupby("group", observed=True).agg(
        orders=("late", "size"),
        shap_mean=("shap", "mean"),
        shap_low=("shap", "min"),
        shap_high=("shap", "max"),
        late_share=("late", "mean"),
    )
    rows.index = [f"{g.left:9.1f} to {g.right:9.1f}" for g in rows.index]
    rows["late_share"] = 100 * rows["late_share"]
    formats = {
        "orders": "{:,}",
        "shap_mean": "{:+.3f}",
        "shap_low": "{:+.3f}",
        "shap_high": "{:+.3f}",
        "late_share": "{:.2f}%",
    }
    show_table(rows, formats, index_name=f"{column} from .. to")


def logistic_view(train: pd.DataFrame, valid: pd.DataFrame) -> pd.DataFrame:
    """View 4: the weights of the course's logistic pipeline on the same numbers.

    build_pipeline() fills holes with medians, scales every column to "spreads from its
    average" and fits a logistic regression, so each weight is the change of the log-odds
    for one spread more of that column, holding the others fixed ('What the weights mean').
    """
    pipe = build_pipeline().fit(train[NUMBERS], labels(train))
    weights = pipe.named_steps["model"].coef_[0]
    p = pipe.predict_proba(valid[NUMBERS])[:, 1]
    print(
        f"   logistic regression on the {len(NUMBERS)} numbers: validation AUC "
        f"{roc_auc_score(labels(valid), p):.4f}"
    )
    table = pd.DataFrame({"weight_per_spread": weights, "odds_ratio": np.exp(weights)}, NUMBERS)
    show_table(table, {"weight_per_spread": "{:+.3f}", "odds_ratio": "{:.3f}"})
    return table


def main() -> None:
    print("1. The orders and the page's model")
    data = load()
    train, valid = data["train"], data["valid"]
    print(
        f"   training orders (before March 2018): {len(train):,}; validation (March-May "
        f"2018): {len(valid):,}, {valid['late'].mean():.2%} late"
    )
    model, n_trees = train_main(train)
    print(
        f"   LightGBM, {len(FEATURES)} columns (14 inputs + noise), {n_trees} trees chosen by "
        f"early stopping, {THREADS} threads"
    )
    print(
        f"   AUC on the training orders {auc(model, train):.4f}, on validation "
        f"{auc(model, valid):.4f}"
    )
    xgb_model, xgb_trees = train_model(xgb_recipe(), train, THREADS)
    print(
        f"   XGBoost, the same columns, {xgb_trees} trees: validation AUC "
        f"{auc(xgb_model, valid):.4f}"
    )

    print("\n2. View 1: the libraries' own importance (counted while growing the trees)")
    lib = library_importance(model, xgb_model)
    show_table(
        lib,
        {
            "lgb_split": "{:d}",
            "lgb_gain": "{:.1f}",
            "lgb_gain_%": "{:.1f}",
            "xgb_weight": "{:.0f}",
            "xgb_gain": "{:.2f}",
            "xgb_total_gain": "{:.1f}",
            "xgb_cover": "{:.1f}",
        },
    )

    print(
        "\n3. View 2: permutation importance, the fall of the AUC when one column is "
        "shuffled (10 shuffles)"
    )
    perm_valid = permutation(model, valid)
    perm_train = permutation(model, train)
    perm = pd.DataFrame(
        {
            "valid_mean": perm_valid["mean"],
            "valid_spread": perm_valid["std"],
            "train_mean": perm_train["mean"],
            "train_spread": perm_train["std"],
        }
    )
    show_table(perm, {c: "{:+.4f}" for c in perm.columns})
    for column in ("seller_late_rate", "noise"):
        drops = ", ".join(f"{d:+.4f}" for d in perm_valid.loc[column, "drops"])
        print(f"   the 10 shuffles of {column} on validation: {drops}")

    print("\n4. View 3: SHAP values (TreeExplainer, tree_path_dependent) on validation")
    values, base, raw = shap_view(model, valid)
    gap = np.abs(base + values.sum(axis=1).to_numpy() - raw).max()
    print(
        f"   start value {base:+.4f} (= {expit(base):.2%}); largest gap between start + sum "
        f"of SHAP values and the raw score, over {len(valid):,} orders: {gap:.1e}"
    )
    mean_abs = values.abs().mean()
    shap_table = pd.DataFrame({"mean_abs_shap": mean_abs, "mean_shap": values.mean()})
    show_table(shap_table, {"mean_abs_shap": "{:.4f}", "mean_shap": "{:+.4f}"})

    print("\n   Three single orders, explained")
    p = expit(raw)
    picks = {
        "the riskiest validation order": int(np.argmax(p)),
        "an order at the median chance": int(np.argsort(p)[len(p) // 2]),
        "the safest validation order": int(np.argmin(p)),
    }
    for name, i in picks.items():
        explain_one(name, valid.iloc[i], values.iloc[i], base)

    print("\n   Dependence view: the SHAP of slack against its value (8 equal groups)")
    dependence("slack", valid, values)
    print("\n   Dependence view: the SHAP of distance_km against its value")
    dependence("distance_km", valid, values)

    print("\n5. View 4, for contrast: logistic regression weights (inputs scaled to one spread)")
    logistic = logistic_view(train, valid)

    print("\n6. The rank of every column in every view (1 = relied on most)")
    ranks = pd.DataFrame(
        {
            "lgb_split": rank(lib["lgb_split"]),
            "lgb_gain": rank(lib["lgb_gain"]),
            "xgb_gain_avg": rank(lib["xgb_gain"]),
            "perm_valid": rank(perm["valid_mean"]),
            "perm_train": rank(perm["train_mean"]),
            "mean_abs_shap": rank(mean_abs),
            "logistic_abs": rank(logistic["weight_per_spread"].abs()).reindex(FEATURES),
        }
    )
    show_table(ranks.fillna(0).astype(int), {}, index_name="column (0 = not in the model)")

    print("\n7. A closer look at seller_late_rate")
    for name, frame in (("training", train), ("validation", valid)):
        alone = roc_auc_score(labels(frame), frame["seller_late_rate"])
        print(
            f"   {name}: AUC of seller_late_rate alone as a score {alone:.4f}, its median "
            f"{frame['seller_late_rate'].median():.4f}"
        )
    both = pd.concat([train, valid])
    month = both["order_purchase_timestamp"].dt.to_period("M")
    by_month = both.groupby(month).agg(
        orders=("late", "size"), mean_rate=("seller_late_rate", "mean"), late=("late", "mean")
    )
    by_month["late"] = 100 * by_month["late"]
    show_table(
        by_month.tail(11),
        {"orders": "{:,}", "mean_rate": "{:.4f}", "late": "{:.2f}%"},
        index_name="month",
    )


if __name__ == "__main__":
    main()
