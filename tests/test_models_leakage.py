"""Tests for the data checks of the leakage checklist (src/orbit/models/leakage.py).

No database and no model: small made-up tables. Each check is shown catching the leak it is
made for, and staying quiet on an honest table. feature_auc is compared with scikit-learn's
roc_auc_score.
"""

import numpy as np
import pandas as pd
import pytest
from sklearn.metrics import roc_auc_score

from orbit.models import leakage


def made_up_orders(n=400, seed=0):
    """Orders with a label, an honest weak column, a column that is the label plus a little
    noise (a leak), a purchase time and a review time two days later."""
    rng = np.random.default_rng(seed)
    late = (rng.random(n) < 0.2).astype(int)
    purchase = pd.Timestamp("2018-01-01") + pd.to_timedelta(np.arange(n), unit="h")
    return pd.DataFrame(
        {
            "late": late,
            "honest": late * 0.3 + rng.normal(size=n),
            "leak": late + rng.normal(scale=0.01, size=n),
            "seller_id": rng.integers(0, 20, size=n),
            "purchase": purchase,
            "review_time": purchase + pd.Timedelta(days=2),
        }
    )


def test_checklist_has_seven_named_questions():
    assert len(leakage.CHECKLIST) == 7
    assert all(name and question.endswith("?") for name, question in leakage.CHECKLIST)


def test_feature_auc_matches_sklearn_and_flags_the_leak():
    orders = made_up_orders()
    table = leakage.feature_auc(orders[["honest", "leak", "seller_id"]], orders["late"])
    for column in ("honest", "leak"):
        expected = roc_auc_score(orders["late"], orders[column])
        assert table.loc[column, "auc"] == pytest.approx(expected)
    assert table.index[0] == "leak"  # strongest first
    assert table.loc["leak", "flagged"]
    assert not table.loc["honest", "flagged"]


def test_feature_auc_folds_upside_down_columns_and_skips_text_and_holes():
    orders = made_up_orders()
    features = pd.DataFrame(
        {
            "down": -orders["leak"],
            "name": "x",
            "holes": orders["honest"].where(orders.index % 2 == 0),
        }
    )
    table = leakage.feature_auc(features, orders["late"])
    assert "name" not in table.index
    assert table.loc["down", "auc"] < 0.1 and table.loc["down", "strength"] > 0.9
    assert table.loc["down", "flagged"]
    assert table.loc["holes", "missing"] == pytest.approx(0.5)
    known = orders.index % 2 == 0
    expected = roc_auc_score(orders["late"][known], orders["honest"][known])
    assert table.loc["holes", "auc"] == pytest.approx(expected)


def test_feature_auc_of_a_column_without_values_is_nan_and_not_flagged():
    table = leakage.feature_auc(pd.DataFrame({"empty": [np.nan] * 4}), [0, 1, 0, 1])
    assert np.isnan(table.loc["empty", "auc"]) and not table.loc["empty", "flagged"]


def test_known_after_finds_the_column_filled_in_later():
    orders = made_up_orders()
    review = orders["review_time"].copy()
    review.iloc[:40] = pd.NaT  # 10% without a review
    table = leakage.known_after(
        orders["purchase"], {"at purchase": orders["purchase"], "review": review}
    )
    assert table.loc["at purchase", "after"] == 0
    assert table.loc["at purchase", "median_days"] == 0
    assert table.loc["review", "after"] == 1
    assert table.loc["review", "median_days"] == pytest.approx(2)
    assert table.loc["review", "unknown_time"] == pytest.approx(0.1)
    assert list(table.index) == ["at purchase", "review"]


def test_group_overlap_counts_rows_and_groups():
    result = leakage.group_overlap(["a", "b", "b", "c"], ["b", "b", "d", "a", None])
    assert result.test_rows_seen == pytest.approx(3 / 4)
    assert result.groups_on_both_sides == 2
    assert result.test_groups == 3
    assert leakage.group_overlap(["a"], []).test_rows_seen == 0.0


def test_duplicates_across_counts_test_rows_with_a_training_twin():
    train = pd.DataFrame({"x": [1.0, 2.0, np.nan, 2.0], "y": [0, 1, 1, 1]})
    test = pd.DataFrame({"x": [2.0, 2.0, 3.0, np.nan], "y": [1, 0, 1, 1]})
    # (2, 1) appears twice in training but counts once per test row; NaN equals NaN.
    assert leakage.duplicates_across(train, test, ["x", "y"]) == 2
    assert leakage.duplicates_across(train, test, ["x"]) == 3


def test_id_like_columns_gives_a_reason_for_each():
    n = 200
    table = pd.DataFrame(
        {
            "seller_id": np.arange(n) % 5,
            "customer": [f"c{i}" for i in range(n)],
            "row_number": np.arange(n),
            "weight": np.round(np.linspace(0, 1, n), 1),
            "distance": np.linspace(0, 1, n),
            "city": ["a", "b"] * (n // 2),
        }
    )
    reasons = leakage.id_like_columns(table)
    assert reasons["seller_id"] == "name ends in id"
    assert reasons["customer"] == "text with 200 values"
    assert reasons["row_number"] == "100% of rows have their own value"
    assert not {"weight", "distance", "city"} & set(reasons)  # decimals are measurements


def seller_share(table):
    """A leaky builder: the seller's late share over every row it is given, labels included,
    plus a column that reads no label at all."""
    return pd.DataFrame(
        {
            "share": table.groupby("seller_id")["late"].transform("mean"),
            "honest": table["honest"],
        },
        index=table.index,
    )


def test_exam_sensitivity_catches_a_statistic_made_with_the_exam_labels():
    orders = made_up_orders()
    is_exam = orders.index >= 300
    result = leakage.exam_sensitivity(seller_share, orders, "late", is_exam, seed=0)
    assert result.loc["share", "train_changed"] > 0.5
    assert result.loc["share", "exam_changed"] > 0.5
    assert result.loc["honest", "train_changed"] == 0
    assert result.loc["honest", "exam_changed"] == 0
    assert (orders["late"] == made_up_orders()["late"]).all()  # the input was not changed


def test_exam_sensitivity_is_quiet_for_a_builder_fitted_on_training_rows():
    orders = made_up_orders()
    is_exam = orders.index >= 300

    def honest_share(table):
        share = table[~is_exam].groupby("seller_id")["late"].mean()
        return pd.DataFrame({"share": table["seller_id"].map(share)}, index=table.index)

    result = leakage.exam_sensitivity(honest_share, orders, "late", is_exam)
    assert result.loc["share"].tolist() == [0, 0]


def test_train_rows_changed_catches_scaling_on_all_rows():
    orders = made_up_orders()
    is_exam = orders.index >= 300

    def scaled(table):
        x = table["honest"]
        return pd.DataFrame({"scaled": (x - x.mean()) / x.std(), "raw": x}, index=table.index)

    result = leakage.train_rows_changed(scaled, orders, is_exam)
    assert result["scaled"] == 1.0
    assert result["raw"] == 0.0
