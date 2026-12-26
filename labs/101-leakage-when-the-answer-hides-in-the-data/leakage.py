"""Leakage: three leaks planted on purpose in the late-delivery data, how wonderful they make
the scores look, and the fixed set of checks that finds each of them.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py

It takes about 15 seconds. main() lets the number libraries use 4 threads: with all 80
threads of the server, a first version spent more than three minutes, most of it in the fits
with 93,000 one-hot customer columns. It only reads the shop's database (nothing is written).
No graphics card. The only random steps are the random split (seed 0) and the shuffle of the
audit (seed 0), so two runs print the same numbers.

It uses the finished code: the late-delivery data and its three inputs ('The first model, end
to end', src/orbit/models/delivery/), the split by time of 'Look before you model' (CUT_DATE,
1 June 2018), ROC-AUC by ranks ('ROC-AUC by hand', src/scratch/metrics/roc.py), the top of the
list and precision ('Precision and recall', src/scratch/metrics/classification.py), and the
data checks of this page (src/orbit/models/leakage.py).

What the script does:
    1. Loads the 96,470 delivered orders with the three honest inputs, the seller and the
       customer of each order, and the first review of each order. Scores the honest model
       (the model of the phase) on the exam: the orders of June to August 2018.
    2. Plants three leaks, one at a time and all together, and scores each:
       leak 1 (target leakage): the column review_days, the number of days from the purchase
              to the day the shop sent the review form; the shop sends it after the parcel
              arrives, so the value exists only after the answer is known;
       leak 2 (train-test contamination): statistics computed on all 96,470 orders BEFORE
              the split: the seller's late share over all orders (the exam's answers and each
              order's own answer included), and the medians and the scaling of the inputs;
       leak 3 (groups on both sides): a random split instead of the split by time, so that
              the same sellers and customers sit in training and in the exam, and their ids
              as inputs (one yes/no column per seller and per customer).
    3. The leaky model on the day of use: trained with leaks 1 and 2, then given the exam
       orders as they look at the purchase (no review yet, seller shares from the past only).
    4. The checklist, check by check, each catching its leak:
       4a too good to be true: each column alone, the jump after adding one column, the gap
          between the training and the exam score;
       4b known at prediction time: a timeline per column;
       4c fit on the training rows only: the audit that shuffles the exam's labels and drops
          the exam's rows, and the fix (everything inside a scikit-learn Pipeline);
       4d groups on both sides; 4e duplicates across the split; 4f id-like columns and how
          much the model leans on them; 4g the split by time as the default, and labels that
          were not known yet at the cut.
    5. After the fixes: the honest numbers.

Words used below:
    leakage         information that reaches the model while it is built or scored, but will
                    not exist at the moment of real use; it makes the score lie
    moment of prediction  when the model is asked: for this model, the purchase
    exam            the test set: 18,603 orders bought from 1 June 2018, 672 of them late
    ROC-AUC         the chance that a random late order gets a higher probability than a
                    random on-time one ('ROC-AUC by hand'); 0.5 is a coin, 1 is perfect
    top 930         the 930 orders with the highest probability: one in twenty of the exam,
                    the number Leo's team can call over its 90 days
    precision       the share of the 930 that really were late
    lift            precision divided by the late share of that exam: how many times better
                    than a random pick
    one-hot         one yes/no column per value of a text column: a seller id becomes 2,437
                    columns, each 1 for that seller's orders and 0 elsewhere
    target statistic  an input computed from the answers (labels) of other orders
    pipeline        scikit-learn's Pipeline: the steps (filling holes, scaling, the model)
                    fitted together on the training rows only
    thread          one line of work that a processor runs side by side with others; many
                    threads fighting over small sums can be slower than a few
"""

import time

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, TimeSeriesSplit, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, TargetEncoder
from threadpoolctl import threadpool_limits

from orbit.data.shop_db import connect
from orbit.models import leakage
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from scratch.metrics.classification import confusion_counts, precision, top_k
from scratch.metrics.roc import roc_auc_by_ranks

# For each delivered order: the customer as a person (customer_unique_id is the same for every
# order of one person), the seller of its first item (as in 'An honest exam: validation'), and
# its FIRST review: the earliest review_creation_date (547 orders have more than one review,
# 646 delivered orders have none). DISTINCT ON keeps one row per order: the first one in the
# ORDER BY.
EXTRA_SQL = """
SELECT DISTINCT ON (o.order_id)
       o.order_id,
       c.customer_unique_id,
       i.seller_id,
       r.review_creation_date,
       r.review_score
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i ON i.order_id = o.order_id AND i.order_item_id = 1
LEFT JOIN order_reviews r ON r.order_id = o.order_id
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
ORDER BY o.order_id, r.review_creation_date, r.review_answer_timestamp
"""

SEED = 0  # the seed of the random split and of the audit's shuffle
TOP = 930  # one in twenty of the 18,603 exam orders: Leo's list
LIMIT = 0.8  # a single column with an AUC above this is flagged as too good to be true
VALIDATION_START = pd.Timestamp("2018-03-01")  # validation months: March to May 2018
IDS = ["seller_id", "customer_unique_id"]  # the two id columns of leak 3
DAY = pd.Timedelta(days=1)


def load_data() -> pd.DataFrame:
    """The 96,470 delivered orders, oldest first, with the label, the three honest inputs,
    the two ids, the first review, and the planted columns of leaks 1 and 2.

    Out: one row per order (rows numbered 0, 1, 2, ... in time order) with the columns of
         load_orders(), FEATURES, customer_unique_id, seller_id, review_creation_date,
         review_score, and
             review_days          leak 1: days from the purchase to the review form
             seller_share_all     leak 2: the seller's late share over ALL orders, the exam
                                  and the order itself included
             seller_known_at      when the last answer used in seller_share_all was known
                                  (the latest delivery among that seller's orders)
    """
    orders = add_features(load_orders(), load_features())
    with connect() as conn:
        cursor = conn.execute(EXTRA_SQL)
        extra = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    extra["review_creation_date"] = pd.to_datetime(extra["review_creation_date"])
    extra["review_score"] = pd.to_numeric(extra["review_score"])
    # validate="one_to_one": stop with an error if an order appeared twice on either side.
    data = orders.merge(extra, on="order_id", how="left", validate="one_to_one")
    data = data.reset_index(drop=True)
    # The database averages the map points of a zip code in a different order on each run
    # (it adds them up in parallel), so the last digits of a distance change from run to run.
    # Rounding to a millimetre (6 decimals of a km) makes every run see the same numbers; the
    # fits with thousands of id columns otherwise moved in the fourth decimal.
    data["distance_km"] = data["distance_km"].round(6)
    # Leak 1, planted: a column a busy analyst might add as "how long until the customer was
    # asked for a review". Missing (NaN) for the 646 orders without a review.
    data["review_days"] = (data["review_creation_date"] - data[TIME_COLUMN]) / DAY
    # Leak 2, planted: the seller's late share over all 96,470 orders, computed once, before
    # any split. groupby(...).transform("mean") gives every order the mean of its seller.
    by_seller = data.groupby("seller_id")
    data["seller_share_all"] = by_seller[LABEL].transform("mean")
    data["seller_known_at"] = by_seller["order_delivered_customer_date"].transform("max")
    return data


def split_by_time(data: pd.DataFrame) -> tuple[pd.Index, pd.Index]:
    """The honest split of 'Look before you model': training before CUT_DATE, exam after.
    Out: the row labels of the training orders and of the exam orders."""
    is_exam = data[TIME_COLUMN] >= CUT_DATE
    return data.index[~is_exam], data.index[is_exam]


def split_at_random(data: pd.DataFrame) -> tuple[pd.Index, pd.Index]:
    """Leak 3's split: an exam of the same size (18,603 orders) drawn at random from all the
    months (train_test_split shuffles by default; random_state=SEED fixes the draw)."""
    n_exam = int((data[TIME_COLUMN] >= CUT_DATE).sum())
    train, exam = train_test_split(data.index, test_size=n_exam, random_state=SEED)
    return pd.Index(np.sort(train)), pd.Index(np.sort(exam))


def build_model(numbers: list[str], ids: list[str], prepared: bool) -> Pipeline:
    """The late-delivery model with the given inputs.

    In:  the number columns, the id columns (one-hot), and `prepared`: True when the number
         columns were already filled and scaled with statistics of ALL orders (leak 2), so
         the pipeline must pass them through untouched; False for the honest way, where the
         pipeline fills holes with the training medians and scales with the training mean
         and spread, as train.py's build_pipeline() does.
    Out: an unfitted scikit-learn Pipeline ending in LogisticRegression (default strength
         alpha=1.0, as the model of the phase; max_iter=1000 lets the solver finish when
         thousands of one-hot columns are added; with the three inputs alone it changes
         nothing).
    """
    if prepared:
        number_steps = "passthrough"
    else:
        number_steps = Pipeline(
            [("fill", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
        )
    parts = [("numbers", number_steps, numbers)]
    if ids:
        # handle_unknown="ignore": an id never seen in training gets all zeros, no error.
        parts.append(("ids", OneHotEncoder(handle_unknown="ignore"), ids))
    return Pipeline(
        [("prepare", ColumnTransformer(parts)), ("model", LogisticRegression(max_iter=1000))]
    )


def prepare_on_all_rows(data: pd.DataFrame, numbers: list[str]) -> pd.DataFrame:
    """Leak 2's preprocessing: fill holes with the medians of ALL 96,470 orders and scale
    with their mean and spread, before any split. Out: a copy of `data` with those columns
    replaced."""
    prepared = data.copy()
    filled = data[numbers].fillna(data[numbers].median())
    prepared[numbers] = (filled - filled.mean()) / filled.std(ddof=0)
    return prepared


def scores(y: np.ndarray, p: np.ndarray) -> dict:
    """ROC-AUC, late orders among the top 930, precision and lift, for labels and
    probabilities. Ties in p are broken by position (top_k is stable)."""
    counts = confusion_counts(y, top_k(p, TOP))
    prec = precision(counts.tp, counts.fp)
    return {
        "auc": roc_auc_by_ranks(y, p),
        "caught": counts.tp,
        "prec": prec,
        "lift": prec / y.mean(),
    }


def run(data, split, numbers, ids=(), prepared=False, exam_data=None) -> dict:
    """Train on the training rows of `split`, score on its exam rows.

    In:  the orders, a (training rows, exam rows) pair, the number and id columns,
         `prepared` (see build_model), and optionally exam_data: a different version of the
         table to read the exam rows from (part 3: the exam as it looks at the purchase).
    Out: the exam scores, plus "train_auc" (the AUC on the training rows themselves) and
         "base" (the exam's late share).
    """
    train_rows, exam_rows = split
    table = prepare_on_all_rows(data, numbers) if prepared else data
    exam_table = table if exam_data is None else exam_data
    columns = list(numbers) + list(ids)
    y_train = data.loc[train_rows, LABEL].to_numpy()
    y_exam = data.loc[exam_rows, LABEL].to_numpy()
    model = build_model(list(numbers), list(ids), prepared).fit(
        table.loc[train_rows, columns], y_train
    )
    p_exam = model.predict_proba(exam_table.loc[exam_rows, columns])[:, 1]  # column 1: late
    p_train = model.predict_proba(table.loc[train_rows, columns])[:, 1]
    result = scores(y_exam, p_exam)
    result["train_auc"] = roc_auc_by_ranks(y_train, p_train)
    result["base"] = y_exam.mean()
    return result


def line(name: str, r: dict) -> str:
    """One printed row of results."""
    return (
        f"   {name:44s} exam AUC {r['auc']:.4f}  top {TOP}: {r['caught']:3d} late,"
        f" precision {r['prec']:.4f}, lift {r['lift']:5.2f} (exam late {r['base']:.2%})"
        f" | training AUC {r['train_auc']:.4f}"
    )


def part1(data):
    """Part 1: the data, and the honest model on the exam (split by time). Out: its scores."""
    print("1. The data and the honest model")
    train_rows, exam_rows = split_by_time(data)
    print(
        f"   {len(data):,} delivered orders; training {len(train_rows):,} (before"
        f" {CUT_DATE.date()}), exam {len(exam_rows):,},"
        f" {int(data.loc[exam_rows, LABEL].sum())} late"
    )
    print(
        f"   orders without a review: {int(data['review_creation_date'].isna().sum())};"
        f" sellers {data['seller_id'].nunique():,}; customers"
        f" {data['customer_unique_id'].nunique():,}"
    )
    honest = run(data, (train_rows, exam_rows), FEATURES)
    print(line("honest model (split by time)", honest))
    print()
    return honest


def part2(data):
    """Part 2: each planted leak alone and all three together, scored on its exam.
    Out: a dict from the name of each run to its scores (part 4a reads the gaps from it)."""
    print("2. Three planted leaks: alone and all together")
    by_time = split_by_time(data)
    at_random = split_at_random(data)
    results = {
        "honest model, split by time": run(data, by_time, FEATURES),
        "leak 1: + review_days": run(data, by_time, FEATURES + ["review_days"]),
        "leak 2a: medians and scaling on all rows": run(data, by_time, FEATURES, prepared=True),
        "leak 2: + seller_share_all, prep on all rows": run(
            data, by_time, FEATURES + ["seller_share_all"], prepared=True
        ),
        "honest model, random split (leak 3's exam)": run(data, at_random, FEATURES),
        "leak 3: random split + seller and customer ids": run(data, at_random, FEATURES, IDS),
        "leak 3, seller id only": run(data, at_random, FEATURES, ["seller_id"]),
        "leak 3, customer id only": run(data, at_random, FEATURES, ["customer_unique_id"]),
        "all three together": run(
            data, at_random, FEATURES + ["review_days", "seller_share_all"], IDS, prepared=True
        ),
    }
    for name, r in results.items():
        print(line(name, r))
    print()
    return results


def at_purchase(data: pd.DataFrame, train_rows: pd.Index) -> pd.DataFrame:
    """The table as it looks at the moment of each purchase in the exam period: no review
    yet (review_days missing, filled by the model's median), and the seller's late share
    computed from the training period's orders only (the overall share for a new seller)."""
    now = data.copy()
    now["review_days"] = np.nan
    past = data.loc[train_rows]
    share = past.groupby("seller_id")[LABEL].mean()
    now["seller_share_all"] = data["seller_id"].map(share).fillna(past[LABEL].mean())
    return now


def part3(data):
    """Part 3: a model trained with leaks 1 and 2, scored on the exam as stored and as it
    looks at the moment of each purchase; its weights; the same on the spring months."""
    print("3. The leaky model on the day of use (trained with leaks 1 and 2, split by time)")
    split = split_by_time(data)
    numbers = FEATURES + ["review_days", "seller_share_all"]
    print(line("exam as stored (the answers leak in)", run(data, split, numbers)))
    now = at_purchase(data, split[0])
    print(line("exam as known at the purchase", run(data, split, numbers, exam_data=now)))
    for one in ("review_days", "seller_share_all"):
        stored = run(data, split, FEATURES + [one])
        used = run(data, split, FEATURES + [one], exam_data=now)
        print(f"   {one:18s} as stored AUC {stored['auc']:.4f}; at the purchase {used['auc']:.4f}")
    # Why "at the purchase" is not a coin on the summer exam: the weights. Logistic
    # regression's coef_ holds one weight per (scaled) input.
    train_rows = split[0]
    for columns in (FEATURES, FEATURES + ["review_days"]):
        model = build_model(columns, [], prepared=False)
        model.fit(data.loc[train_rows, columns], data.loc[train_rows, LABEL])
        weights = ", ".join(f"{c} {w:+.2f}" for c, w in zip(columns, model[-1].coef_[0]))
        print(f"   weights: {weights}")
    # With review_days the same for every exam order, the leaky model ranks mostly by
    # -5.88 x promised_days. How good is promised_days alone on the summer exam, and on the
    # training orders?
    exam_rows = split[1]
    alone = leakage.feature_auc(data.loc[exam_rows, ["promised_days"]], data.loc[exam_rows, LABEL])
    alone_train = leakage.feature_auc(
        data.loc[train_rows, ["promised_days"]], data.loc[train_rows, LABEL]
    )
    print(
        f"   promised_days alone: exam AUC {alone.loc['promised_days', 'auc']:.4f} (fewer promised"
        f" days, more late), training orders {alone_train.loc['promised_days', 'auc']:.4f}"
    )
    # The same test on another period: trained before March 2018, scored on March to May.
    train = data.loc[train_rows]
    before = train[train[TIME_COLUMN] < VALIDATION_START].index
    valid = train[train[TIME_COLUMN] >= VALIDATION_START].index
    spring_now = at_purchase(data, before)
    print("   the same on the validation months (trained before March, scored March to May):")
    for columns in (FEATURES, numbers):
        stored = run(data, (before, valid), columns)
        used = run(data, (before, valid), columns, exam_data=spring_now)
        name = "honest model" if columns == FEATURES else "leaks 1 and 2"
        print(
            f"     {name:14s} as stored AUC {stored['auc']:.4f}, top {TOP}: {stored['caught']} late;"
            f" at the purchase AUC {used['auc']:.4f}, top {TOP}: {used['caught']} late"
        )
    print()


def part4a(data, results):
    """Part 4a: too good to be true: each column alone, the jump after adding one column,
    and the gap between the training AUC and the exam AUC of every run of part 2."""
    print("4a. Too good to be true")
    train_rows, _ = split_by_time(data)
    train = data.loc[train_rows]
    columns = FEATURES + ["review_days", "seller_share_all"]
    table = leakage.feature_auc(train[columns], train[LABEL], limit=LIMIT)
    print(f"   each column alone, on the {len(train):,} training orders (flag at {LIMIT}):")
    for column, row in table.iterrows():
        flag = "  <-- too good" if row["flagged"] else ""
        print(
            f"     {column:18s} AUC {row['auc']:.4f}  strength {row['strength']:.4f}"
            f"  missing {row['missing']:.2%}{flag}"
        )
    # The jump after adding one column: train before March 2018, score March to May 2018.
    before = train[train[TIME_COLUMN] < VALIDATION_START].index
    valid = train[train[TIME_COLUMN] >= VALIDATION_START].index
    base = run(data, (before, valid), FEATURES)["auc"]
    print("   adding one column to the model (trained before March 2018, scored March to May):")
    print(f"     three honest inputs: validation AUC {base:.4f}")
    for extra in ("review_days", "seller_share_all"):
        auc = run(data, (before, valid), FEATURES + [extra])["auc"]
        print(f"     + {extra:18s} {auc:.4f}  jump {auc - base:+.4f}")
    auc = run(data, (before, valid), FEATURES, ["customer_unique_id"])["auc"]
    print(f"     + customer id         {auc:.4f}  jump {auc - base:+.4f}")
    print("   training AUC against exam AUC (from part 2):")
    for name, r in results.items():
        print(
            f"     {name:46s} {r['train_auc']:.4f} vs {r['auc']:.4f}  gap {r['train_auc'] - r['auc']:+.4f}"
        )
    print()


def part4b(data):
    """Part 4b: the timeline: for each column, how often it is known only after the
    purchase, and how the review date gives the answer away."""
    print("4b. Known at prediction time: a timeline per column (moment = the purchase)")
    purchase = data[TIME_COLUMN]
    timeline = {
        # The three honest inputs come from the customer's and the seller's zip codes, the
        # products in the basket and the promised day shown at checkout: all exist at the
        # purchase, so their time is the purchase itself (a statement, written down).
        "distance_km": purchase,
        "weight_kg": purchase,
        "promised_days": purchase,
        "review_days": data["review_creation_date"],
        "seller_share_all": data["seller_known_at"],
        # Three more columns a colleague might want (from the orders and the reviews):
        "carrier handover": data["order_delivered_carrier_date"],
        "payment approved": data["order_approved_at"],
        "review_score": data[
            "review_creation_date"
        ],  # the stars come with the review, at the earliest
    }
    table = leakage.known_after(purchase, timeline)
    for name, row in table.iterrows():
        print(
            f"   {name:18s} known after the purchase in {row['after']:7.2%} of orders;"
            f" median {row['median_days']:6.2f} days after; time unknown {row['unknown_time']:.2%}"
        )
    approve = (data["order_approved_at"] - purchase) / pd.Timedelta(minutes=1)
    print(f"   payment approved: median {approve.median():.1f} minutes after the purchase")
    # How the review date gives the answer away: the form goes out after delivery.
    has = data["review_creation_date"].notna()
    d = data[has]
    sent_after_promise = d["review_creation_date"] > d["order_estimated_delivery_date"]
    print(
        f"   review form sent after the promised day: {sent_after_promise.mean():.2%} of orders;"
        f" late among them {d.loc[sent_after_promise, LABEL].mean():.2%},"
        f" late among the others {d.loc[~sent_after_promise, LABEL].mean():.2%}"
    )
    print()


def leaky_builder(table: pd.DataFrame) -> pd.DataFrame:
    """The leaky way of building features, as a function of the table it is given: the
    distance filled and scaled with that table's statistics, review_days as stored, and the
    seller's late share over that table's orders (labels included)."""
    distance = table["distance_km"].fillna(table["distance_km"].median())
    return pd.DataFrame(
        {
            "distance_km (prep)": (distance - distance.mean()) / distance.std(ddof=0),
            "review_days": table["review_days"],
            "seller_share_all": table.groupby("seller_id")[LABEL].transform("mean"),
        },
        index=table.index,
    )


def model_b() -> Pipeline:
    """The honest version of the seller's share: model B of 'An honest exam: validation',
    with scikit-learn's TargetEncoder inside the pipeline (fitted on the training rows only,
    with cross fitting: each training order's value comes from the other 4 folds)."""
    numbers = Pipeline([("fill", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    seller = Pipeline(
        [
            (
                "share",
                TargetEncoder(
                    target_type="binary", cv=StratifiedKFold(5, shuffle=True, random_state=SEED)
                ),
            ),
            ("scale", StandardScaler()),
        ]
    )
    columns = ColumnTransformer([("inputs", numbers, FEATURES), ("seller", seller, ["seller_id"])])
    return Pipeline([("prepare", columns), ("model", LogisticRegression())])


def part4c(data):
    """Part 4c: the fit-on-train-only audit on the leaky feature builder, the effect of
    fitting medians and scaling outside the folds, and the seller share done honestly."""
    print("4c. Fit on the training rows only: the audit")
    _, exam_rows = split_by_time(data)
    is_exam = data.index.isin(exam_rows)
    shuffled = leakage.exam_sensitivity(leaky_builder, data, LABEL, is_exam, seed=SEED)
    dropped = leakage.train_rows_changed(leaky_builder, data, is_exam)
    for column, row in shuffled.iterrows():
        print(
            f"   {column:20s} exam labels shuffled: training rows changed {row['train_changed']:7.2%},"
            f" exam rows changed {row['exam_changed']:7.2%} | exam rows removed: training rows"
            f" changed {dropped[column]:7.2%}"
        )
    train = data.loc[~is_exam]
    print(
        f"   median distance: all orders {data['distance_km'].median():.2f} km,"
        f" training orders {train['distance_km'].median():.2f} km"
    )
    # The fix for statistics: the pipeline fits them inside each fold. Time folds on the
    # training orders, the same five folds for both ways.
    folds = list(TimeSeriesSplit(n_splits=5).split(train))
    inside, outside = [], []
    prepared = prepare_on_all_rows(train, FEATURES)
    y = train[LABEL].to_numpy()
    for fit_rows, score_rows in folds:
        honest = build_model(FEATURES, [], prepared=False).fit(
            train.iloc[fit_rows][FEATURES], y[fit_rows]
        )
        inside.append(
            roc_auc_by_ranks(
                y[score_rows], honest.predict_proba(train.iloc[score_rows][FEATURES])[:, 1]
            )
        )
        early = build_model(FEATURES, [], prepared=True).fit(
            prepared.iloc[fit_rows][FEATURES], y[fit_rows]
        )
        outside.append(
            roc_auc_by_ranks(
                y[score_rows], early.predict_proba(prepared.iloc[score_rows][FEATURES])[:, 1]
            )
        )
    print(
        f"   5 time folds: pipeline fitted inside each fold AUC {np.mean(inside):.4f};"
        f" medians and scaling fitted on all training orders first {np.mean(outside):.4f}"
    )
    # The fix for the seller's share: TargetEncoder inside the pipeline (model B).
    train_rows, exam_rows = split_by_time(data)
    b = model_b().fit(data.loc[train_rows], data.loc[train_rows, LABEL])
    r = scores(data.loc[exam_rows, LABEL].to_numpy(), b.predict_proba(data.loc[exam_rows])[:, 1])
    print(
        f"   seller share done honestly (TargetEncoder in the pipeline, model B): exam AUC"
        f" {r['auc']:.4f}, top {TOP}: {r['caught']} late"
    )
    print()


def part4d_to_g(data):
    """Parts 4d to 4g: groups on both sides, duplicates across the split, id-like columns
    and how much the model leans on them, and the split by time with labels known at the cut."""
    by_time = split_by_time(data)
    at_random = split_at_random(data)
    print("4d. Groups on both sides: exam orders whose group is also in training")
    for name, (train_rows, exam_rows) in (("split by time", by_time), ("random split", at_random)):
        for group in IDS:
            o = leakage.group_overlap(data.loc[train_rows, group], data.loc[exam_rows, group])
            print(
                f"   {name:13s} {group:18s} {o.test_rows_seen:7.2%} of exam orders;"
                f" {o.groups_on_both_sides:,} of {o.test_groups:,} exam groups on both sides"
            )
    print()
    print("4e. Duplicates across the split (exam orders that copy a training order)")
    for name, (train_rows, exam_rows) in (("split by time", by_time), ("random split", at_random)):
        train, exam = data.loc[train_rows], data.loc[exam_rows]
        same_inputs = leakage.duplicates_across(train, exam, FEATURES + [LABEL])
        same_customer = leakage.duplicates_across(train, exam, FEATURES + ["customer_unique_id"])
        print(
            f"   {name:13s} same three inputs and label: {same_inputs:,};"
            f" same inputs and same customer: {same_customer:,}"
        )
    # Who are the twins of the random split (same inputs, same customer)? Pair each exam
    # order with its training twin and compare the seller, the answer and the purchase time.
    train, exam = data.loc[at_random[0]], data.loc[at_random[1]]
    key = FEATURES + ["customer_unique_id"]
    twin = train[key + ["seller_id", LABEL, TIME_COLUMN]].drop_duplicates(key)
    pairs = exam[key + ["seller_id", LABEL, TIME_COLUMN]].merge(
        twin, on=key, suffixes=("", "_twin")
    )
    minutes = (pairs[TIME_COLUMN] - pairs[f"{TIME_COLUMN}_twin"]).abs() / pd.Timedelta(minutes=1)
    print(
        f"   random split twins: {len(pairs)}; same seller {int((pairs['seller_id'] == pairs['seller_id_twin']).sum())},"
        f" same answer {int((pairs[LABEL] == pairs[f'{LABEL}_twin']).sum())},"
        f" bought within an hour of each other {int((minutes <= 60).sum())}"
    )
    print()
    print("4f. Id-like columns, and how much the model leans on them")
    candidates = data[["order_id", "customer_unique_id", "seller_id"] + FEATURES + ["review_days"]]
    for column, reason in leakage.id_like_columns(candidates).items():
        print(f"   {column:20s} {reason}")
    full = run(data, at_random, FEATURES, IDS)
    for dropped in IDS:
        kept = [c for c in IDS if c != dropped]
        r = run(data, at_random, FEATURES, kept)
        print(
            f"   random split, without {dropped:18s} exam AUC {r['auc']:.4f}"
            f" (with both ids {full['auc']:.4f}: the id is worth {full['auc'] - r['auc']:+.4f})"
        )
    print()
    print("4g. The split by time as the default")
    r = run(data, by_time, FEATURES, IDS)
    print(line("ids as inputs, split by time", r))
    train_rows, exam_rows = by_time
    known = data.loc[train_rows, "order_delivered_customer_date"] < CUT_DATE
    print(
        f"   training orders delivered on or after the cut (answer unknown on {CUT_DATE.date()}):"
        f" {int((~known).sum()):,}, {data.loc[train_rows][~known.to_numpy()][LABEL].mean():.2%} late"
    )
    r = run(data, (train_rows[known.to_numpy()], exam_rows), FEATURES)
    print(line("honest model, only answers known at the cut", r))
    print()


def part5(data):
    """Part 5: the honest model again, after every fix."""
    print("5. After the fixes")
    by_time = split_by_time(data)
    print("   review_days dropped (4b), the seller share dropped (4c: model B is worse),")
    print("   ids dropped (4f), split by time (4g), statistics inside the pipeline (4c):")
    print(line("the honest model", run(data, by_time, FEATURES)))
    print()


def main() -> None:
    start = time.perf_counter()
    data = load_data()
    with threadpool_limits(4):  # 4 threads for NumPy's and SciPy's number crunching
        report(data)
    print(f"total time {time.perf_counter() - start:.1f} s")


def report(data: pd.DataFrame) -> None:
    """Parts 1 to 5 and the checklist, printed in order."""
    part1(data)
    results = part2(data)
    part3(data)
    part4a(data, results)
    part4b(data)
    part4c(data)
    part4d_to_g(data)
    part5(data)
    print("The checklist (src/orbit/models/leakage.py, CHECKLIST):")
    for number, (name, question) in enumerate(leakage.CHECKLIST, start=1):
        print(f"   {number}. {name}: {question}")


if __name__ == "__main__":
    main()
