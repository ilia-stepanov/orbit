"""Checks that catch leakage in a training table, before any model is trusted.

From 'Leakage: when the answer hides in the data'. Leakage is information that reaches a model
while it is built or scored but will not exist at the moment the model is really used (the
definition of Kaufman, Rosset, Perlich and Stitelman: information about the target that should
not be legitimately available). It makes a score look wonderful and the model fail on its
first real day. This file holds the checks of the course's leakage checklist that look at the
DATA only, so that every model of Orbit (delivery, fraud, and the ones that come later) can run
them on its training table. The checks that need a trained model (the gap between the
training and the exam score, the jump after adding one column, a random split against a split
by time) stay in the lab of that page, because they depend on the model.

How to use it, from Python (no database needed):

    import pandas as pd
    from orbit.models import leakage

    for name, question in leakage.CHECKLIST:          # the written checklist
        print(name, "-", question)
    leakage.feature_auc(table[columns], table["late"])    # one AUC per column, strongest first
    leakage.known_after(table["order_purchase_timestamp"], {"review_days": review_time})
    leakage.group_overlap(train["seller_id"], test["seller_id"])
    leakage.duplicates_across(train, test, ["distance_km", "weight_kg"])
    leakage.id_like_columns(table)
    leakage.exam_sensitivity(build_features, table, "late", is_exam)
    leakage.train_rows_changed(build_features, table, is_exam)

What this file does:
    1. CHECKLIST: the seven checks, each as one question to ask, in the order of the page.
    2. feature_auc(): the "too good to be true" check. For each number column alone, the
       ROC-AUC it gets as a score (and the AUC of the column turned upside down, whichever is
       higher). One honest column of a hard problem rarely comes near 1.
    3. known_after(): the timeline check. For each feature, given the time at which each of
       its values became known, the share of rows in which the value was known only AFTER the
       moment of prediction.
    4. group_overlap(): how many test rows have their group (a customer, a seller, a patient)
       also in the training rows.
    5. duplicates_across(): how many test rows are exact copies of a training row on the
       given columns.
    6. id_like_columns(): columns that look like identifiers (names ending in "id", text
       columns with very many values, whole-number columns where almost every row has its
       own value).
    7. exam_sensitivity(): the fit-on-train-only audit. Build the features twice, once with
       the real labels and once with the exam's labels shuffled; any feature that changes was
       computed with the exam's answers. train_rows_changed() builds them once with and once
       without the exam rows; a training row that changes was computed with exam data (a
       median or a scaling fitted on all rows before the split).

Words used below:
    feature         a column the model uses as an input
    label (target)  the answer the model must predict, here 1 = late, 0 = on time
    ROC-AUC         the chance that a random positive row gets a higher score than a random
                    negative one, ties counting one half ('ROC-AUC by hand'); 0.5 is a coin
    moment of prediction  the time at which the model is asked; for the late-delivery
                    model, the purchase
    group           rows that belong to the same thing: the orders of one customer or seller
    exam            the test set: the rows kept aside for one honest score at the end
"""

from collections.abc import Callable, Mapping
from typing import NamedTuple

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

# The checklist of the course, in the order the page teaches it. Each line: a short name and
# the question to answer before a score is believed.
CHECKLIST = (
    (
        "too good to be true",
        (
            "Does one column alone score near AUC 1, does the training score far exceed the exam "
            "score, or does the score jump when one column is added?"
        ),
    ),
    (
        "known at prediction time",
        (
            "For every column: when does its value become known, and is that before the moment "
            "of prediction (a timeline per column)?"
        ),
    ),
    (
        "fit on the training rows only",
        (
            "Is every statistic (medians, scaling, encodings, selections) fitted inside a "
            "pipeline on the training rows only, and does nothing change when the exam's labels "
            "change?"
        ),
    ),
    (
        "groups on both sides",
        (
            "How many exam rows have their customer, seller or patient also in training, and "
            "will real use meet those groups?"
        ),
    ),
    (
        "duplicates across the split",
        "Are some exam rows exact copies of training rows?",
    ),
    (
        "id-like columns",
        (
            "Is an identifier (or a column that works like one) among the inputs, and does the "
            "model lean on it?"
        ),
    ),
    (
        "split by time by default",
        (
            "Is the exam later than the training data, with labels known before the cut, as in "
            "real use?"
        ),
    ),
)


def feature_auc(features: pd.DataFrame, y, limit: float = 0.8) -> pd.DataFrame:
    """The "too good to be true" check: each number column alone used as a score.

    In:  a DataFrame of features (columns that are not numbers are skipped), the labels y
         (0 and 1, one per row), and the limit above which a column is flagged (0.8 by
         default: on the late-delivery orders, no honest column reaches 0.61).
    Out: a DataFrame with one row per number column, strongest first, with the columns
             auc        the ROC-AUC of the column as it is (rows where it is missing skipped)
             strength   max(auc, 1 - auc): a column that is low for the positives is as
                        informative as one that is high
             missing    the share of rows where the column is missing
             flagged    True when strength >= limit
    A column that is missing everywhere, or whose non-missing rows hold one class only, gets
    NaN and is not flagged.
    """
    y = np.asarray(y)
    rows = []
    for column in features.columns:
        values = features[column]
        if not pd.api.types.is_numeric_dtype(values):
            continue  # text and dates are not scores; id_like_columns() looks at text
        known = values.notna().to_numpy()
        auc = np.nan
        if known.any() and len(np.unique(y[known])) == 2:
            auc = float(roc_auc_score(y[known], values.to_numpy(dtype=float)[known]))
        strength = max(auc, 1 - auc) if not np.isnan(auc) else np.nan
        rows.append(
            {
                "column": column,
                "auc": auc,
                "strength": strength,
                "missing": float(1 - known.mean()),
                "flagged": bool(strength >= limit) if not np.isnan(strength) else False,
            }
        )
    table = pd.DataFrame(rows, columns=["column", "auc", "strength", "missing", "flagged"])
    return table.sort_values("strength", ascending=False, na_position="last").set_index("column")


def known_after(prediction_time: pd.Series, known_at: Mapping[str, pd.Series]) -> pd.DataFrame:
    """The timeline check: for each feature, how often its value was known only after the
    moment of prediction.

    In:  prediction_time, one timestamp per row (the moment the model is asked: for the
         late-delivery model, the purchase); known_at, a dict from a feature's name to one
         timestamp per row: the moment that row's value became known (the same index as
         prediction_time). Writing this dict IS the timeline: a feature for which nobody can
         say when it is known is a feature to distrust.
    Out: a DataFrame with one row per feature, in the order given, with the columns
             after          the share of rows whose value became known strictly after the
                            moment of prediction (missing timestamps not counted)
             median_days    the median of (known at - moment of prediction) in days, over
                            the rows where both are known; negative means "known before"
             unknown_time   the share of rows without a timestamp
    """
    rows = []
    for name, times in known_at.items():
        times = pd.to_datetime(times)
        both = times.notna() & prediction_time.notna()
        delay = (times[both] - prediction_time[both]) / pd.Timedelta(days=1)
        rows.append(
            {
                "feature": name,
                "after": float((delay > 0).mean()) if both.any() else np.nan,
                "median_days": float(delay.median()) if both.any() else np.nan,
                "unknown_time": float(1 - times.notna().mean()),
            }
        )
    return pd.DataFrame(
        rows, columns=["feature", "after", "median_days", "unknown_time"]
    ).set_index("feature")


class Overlap(NamedTuple):
    """The result of group_overlap()."""

    test_rows_seen: float  # share of test rows whose group also has training rows
    groups_on_both_sides: int  # number of groups that appear in training AND in test
    test_groups: int  # number of distinct groups in the test rows


def group_overlap(train_groups, test_groups) -> Overlap:
    """How much the test rows share their groups with the training rows.

    In:  the group id of every training row and of every test row (customer ids, seller ids,
         patient ids; any values that can be compared, missing ids are ignored).
    Out: an Overlap: the share of test rows whose group is also in training, the number of
         groups on both sides, and the number of groups among the test rows.
    """
    train_set = set(pd.Series(train_groups).dropna())
    test = pd.Series(test_groups).dropna()
    seen = test.isin(train_set)
    return Overlap(
        test_rows_seen=float(seen.mean()) if len(test) else 0.0,
        groups_on_both_sides=int(test[seen].nunique()),
        test_groups=int(test.nunique()),
    )


def duplicates_across(train: pd.DataFrame, test: pd.DataFrame, columns: list[str]) -> int:
    """The number of test rows that are exact copies of at least one training row.

    In:  the training rows, the test rows, and the columns to compare (for example all the
         features, or the features and the label). Missing values count as equal to each
         other, as pandas' merge treats them.
    Out: how many test rows have the same values in every one of `columns` as some training
         row.
    """
    seen = train[columns].drop_duplicates()
    # indicator=True adds a column "_merge" that says whether each test row found a partner.
    matched = test[columns].merge(seen, on=columns, how="left", indicator=True)
    return int((matched["_merge"] == "both").sum())


def id_like_columns(
    table: pd.DataFrame, max_levels: int = 100, unique_share: float = 0.9
) -> dict[str, str]:
    """Columns that look like identifiers, with the reason for each.

    In:  a DataFrame of candidate inputs; max_levels, the number of distinct values above
         which a text column is called id-like; unique_share, the share of rows with their own
         value above which a whole-number or text column is called id-like.
    Out: a dict from column name to the reason: "name ends in id", "text with N values" or
         "N% of rows have their own value". Columns that match nothing are left out.
    An identifier carries no general rule; when a model leans on it, it either memorizes
    groups that are also in the exam, or the id carries the label by the way it was assigned
    (the patient ids of KDD Cup 2008).
    """
    reasons = {}
    for column in table.columns:
        values = table[column]
        distinct = values.nunique(dropna=True)
        name = str(column).lower()
        if name.endswith("_id") or name == "id":
            reasons[column] = "name ends in id"
        elif not pd.api.types.is_numeric_dtype(values) and distinct > max_levels:
            reasons[column] = f"text with {distinct:,} values"
        elif (
            not pd.api.types.is_float_dtype(values)
            and len(values)
            and distinct / len(values) >= unique_share
        ):
            # Whole numbers or text where almost every row has its own value: a row number,
            # an order number. Decimal numbers (a distance in km) are skipped: measurements
            # are naturally almost all different.
            reasons[column] = f"{distinct / len(values):.0%} of rows have their own value"
    return reasons


def exam_sensitivity(
    build: Callable[[pd.DataFrame], pd.DataFrame],
    table: pd.DataFrame,
    label: str,
    is_exam,
    seed: int = 0,
) -> pd.DataFrame:
    """The fit-on-train-only audit: do the features change when the exam's answers change?

    In:  build, the function that turns the table into features (one row per row of the
         table, the same index); the table, with the label column; the name of the label
         column; is_exam, True for the exam rows; seed, for the shuffle.
    Out: a DataFrame with one row per number feature and the columns
             train_changed  the share of training rows whose value changed
             exam_changed   the share of exam rows whose value changed
         after the exam rows' labels were shuffled among themselves (seed `seed`). An honest
         feature builder never reads the exam's labels, so both shares are 0. A feature
         computed with all the labels (a target statistic fitted before the split) changes.
    It does not catch a feature filled in after the event (that is the timeline's job): such
    a column does not read the label column, it only carries the same information.
    """
    is_exam = np.asarray(is_exam, dtype=bool)
    before = build(table)
    shuffled = table.copy()
    rng = np.random.default_rng(seed)
    shuffled.loc[is_exam, label] = rng.permutation(table.loc[is_exam, label].to_numpy())
    after = build(shuffled)
    rows = []
    for column in before.columns:
        if not pd.api.types.is_numeric_dtype(before[column]):
            continue
        a = before[column].to_numpy(dtype=float)
        b = after[column].to_numpy(dtype=float)
        # A value "changed" when it differs by more than rounding noise; two NaN are equal.
        changed = ~(np.isclose(a, b, rtol=0, atol=1e-12) | (np.isnan(a) & np.isnan(b)))
        rows.append(
            {
                "feature": column,
                "train_changed": float(changed[~is_exam].mean()) if (~is_exam).any() else 0.0,
                "exam_changed": float(changed[is_exam].mean()) if is_exam.any() else 0.0,
            }
        )
    return pd.DataFrame(rows, columns=["feature", "train_changed", "exam_changed"]).set_index(
        "feature"
    )


def train_rows_changed(
    build: Callable[[pd.DataFrame], pd.DataFrame], table: pd.DataFrame, is_exam
) -> pd.Series:
    """The second half of the fit-on-train-only audit: do the training rows' features change
    when the exam rows are removed?

    In:  build, the function that turns a table into features (same index as its input); the
         whole table; is_exam, True for the exam rows.
    Out: a pandas Series with one value per number feature: the share of training rows whose
         value differs between build(whole table) and build(training rows only). An honest
         builder computes each training row from training data only, so every share is 0. A
         median, a scaling or an encoding computed on all rows before the split changes them.
    """
    is_exam = np.asarray(is_exam, dtype=bool)
    with_exam = build(table).loc[~is_exam]
    without_exam = build(table.loc[~is_exam])
    shares = {}
    for column in with_exam.columns:
        if not pd.api.types.is_numeric_dtype(with_exam[column]):
            continue
        a = with_exam[column].to_numpy(dtype=float)
        b = without_exam.loc[with_exam.index, column].to_numpy(dtype=float)
        changed = ~(np.isclose(a, b, rtol=0, atol=1e-12) | (np.isnan(a) & np.isnan(b)))
        shares[column] = float(changed.mean()) if len(changed) else 0.0
    return pd.Series(shares, name="train_changed", dtype=float)
