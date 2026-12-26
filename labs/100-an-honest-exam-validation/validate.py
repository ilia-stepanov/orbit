"""An honest exam: the same late-delivery model scored with different ways of splitting the
data, to see which scores tell the truth about the future and which ones cheat.

Run (from the project folder, ~/orbit), with the database container running:

    uv run python labs/100-an-honest-exam-validation/validate.py

It takes about 35 seconds. It only reads the shop's database (nothing is written).
No graphics card. Every random step has a fixed seed, written next to it (0 unless said
otherwise), so two runs print the same numbers, except the timings.

It uses the finished code: the late-delivery data and model of 'The first model, end to end'
(src/orbit/models/delivery/), the cut date of 'Look before you model' (split.py, CUT_DATE
2018-06-01), ROC-AUC by ranks from 'ROC-AUC by hand' (src/scratch/metrics/roc.py) and the top
of the list and precision from 'Precision and recall' (src/scratch/metrics/classification.py).
scikit-learn gives the splitters (KFold and its relatives) and the models.

What the script does:
    1. Loads the 96,470 delivered orders with the three inputs of the model of the phase, and
       for each order its seller (the seller of its first item) and its customer (the
       customer_unique_id, the same for every order of one person). Counts how often a
       seller or a customer comes back.
    2. Stratified or not: cuts the training orders, and a small sample of 1,000 exam orders,
       into folds at random and with stratification, and counts the late orders per fold.
    3. Six ways to cross-validate on the 77,867 training orders (random, stratified, groups
       of customers, groups of sellers, by time, by time with a gap), for two models:
       A = the model of the phase (distance, weight, promised days);
       B = A plus the seller's late share in the training part (a "target statistic").
       For each way: ROC-AUC, the precision of the riskiest 5% and its lift, as the mean and
       the spread over the folds, B minus A, and two checks of honesty per split: how many
       validation orders have their seller in the training part, and how much of the
       training part lies in the future of the validation orders.
    4. The time folds one by one: dates, late share and AUC of each fold; the gap; a sliding
       window instead of a growing one.
    5. How many folds? k = 2, 5, 10, 20: the mean, the spread and the time it costs.
    6. A holdout in three parts: train on the orders before March 2018, choose on the
       validation months (March to May 2018) among A, B and three strengths of the L2 price,
       with a paired bootstrap of "B minus A" to see whether the winner really won; only then
    7. look at the exam once: both models trained on all 77,867 training orders and scored on
       the 18,603 exam orders (June to August 2018), also split into orders of sellers seen
       in training and of new sellers, and the paired bootstrap of "B minus A" there.
    8. Why the exam is touched only once: 20 "models" that guess at random, the best one
       picked by its exam score, then scored on other orders.
    9. A speed trap: GroupKFold(shuffle=True) with text ids against whole-number ids.

Words used below:
    fold            one of the k parts the data is cut into for cross-validation
    k-fold cross-validation  cut the data into k folds; train on k - 1 of them and score on
                    the one left out; do it k times, so that every fold is scored once;
                    report the mean of the k scores and their spread
    validation set  data kept out of training and used to choose (a model, a setting, a
                    threshold); the test set (the exam) stays unseen until the very end
    stratified      every fold gets the same share of late orders as the whole data
    group split     all the orders of one group (a seller, a customer) go to the same side
    time split      train on older orders, validate on newer ones; never the other way
    gap             orders left out between the training part and the validation part
    target statistic  an input computed from the answers of other orders, here a seller's
                    late share; scikit-learn's TargetEncoder computes it
    ROC-AUC         the chance that a random late order gets a higher probability than a
                    random on-time one ('ROC-AUC by hand'); 0.5 is a coin
    precision@5%    of the riskiest 5% of the scored orders, the share that was really late
    lift            precision@5% divided by the late share of the scored orders: how many
                    times better than a random pick (lift does not move when late orders
                    become rarer or more common, precision does)
    mean ± spread   the average over the folds and their standard deviation (the typical
                    distance of a fold's score from the average, ddof=1)
    paired bootstrap  redraw the scored orders at random with replacement, the same orders
                    for both models, many times; the middle 95% of "B minus A" is its range
                    ('Is the difference real?')
"""

import time

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    GroupKFold,
    KFold,
    StratifiedGroupKFold,
    StratifiedKFold,
    TimeSeriesSplit,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, TargetEncoder

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.features import FEATURES, add_features, load_features
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN, split_by_time
from orbit.models.delivery.train import build_pipeline
from scratch.metrics.classification import confusion_counts, precision, top_k
from scratch.metrics.roc import roc_auc_by_ranks

# For each delivered order (the same orders as load_orders): its customer as a person
# (customer_unique_id: customer_id is new for every order, customer_unique_id is the same
# for every order of one person) and the seller of its first item (order_item_id = 1).
# 1,275 orders have items from more than one seller; they are counted under the seller of
# their first item, so that each order belongs to exactly one seller group.
GROUPS_SQL = """
SELECT o.order_id,
       c.customer_unique_id,
       first_item.seller_id
FROM orders o
JOIN customers c USING (customer_id)
JOIN order_items first_item
  ON first_item.order_id = o.order_id AND first_item.order_item_id = 1
WHERE o.order_status = 'delivered'
  AND o.order_delivered_customer_date IS NOT NULL
"""

SEED = 0  # the seed of every random split, unless a step says otherwise
K = 5  # the number of folds, unless a step says otherwise
TOP_SHARE = 0.05  # the riskiest 5%: Leo's share of calls ('The first model, end to end')
GAP = 3_000  # orders left out between training and validation in the time split with a gap
VALIDATION_START = pd.Timestamp("2018-03-01")  # the validation months of 'The threshold is a
# business decision': March to May 2018, the last three months before CUT_DATE


def load_data() -> pd.DataFrame:
    """The 96,470 delivered orders with the label, the three inputs and the two group ids.

    Out: one row per order, oldest purchase first (as load_orders() sorts them), with the
         columns of load_orders(), the FEATURES, `seller_id` and `customer_unique_id`.
    """
    orders = add_features(load_orders(), load_features())
    with connect() as conn:
        cursor = conn.execute(GROUPS_SQL)
        groups = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    # validate="one_to_one": stop with an error if an order appeared twice on either side.
    data = orders.merge(groups, on="order_id", how="left", validate="one_to_one")
    return data.reset_index(drop=True)  # rows numbered 0, 1, 2, ... in time order


def model_a() -> Pipeline:
    """Model A: the model of the phase, exactly train.py's build_pipeline() (holes filled with
    the training medians, the three columns put on one scale, LogisticRegression() with its
    default settings), reading only the three inputs."""
    return Pipeline(
        [
            ("pick", ColumnTransformer([("inputs", "passthrough", FEATURES)])),
            ("model", build_pipeline()),
        ]
    )


def model_b() -> Pipeline:
    """Model B: model A plus one more input, the seller's late share.

    The seller's late share is a target statistic: an input made from the answers (the
    labels) of other orders of the same seller. scikit-learn's TargetEncoder computes it:
      - for each seller in the training part, a mix of the seller's own late share and the
        overall late share, leaning to the overall one when the seller has few orders
        (smooth="auto" picks the mix from the data);
      - while training, each training order gets a value computed WITHOUT its own fold of
        the training part (cross fitting, cv = 5 stratified folds, seed 0), so that an
        order's own answer never enters its own input;
      - a seller never seen in training gets the overall late share of the training part.
    The value is then put on the same scale as the other inputs (StandardScaler).
    """
    numbers = Pipeline([("fill", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    seller = Pipeline(
        [
            (
                "share",
                TargetEncoder(
                    target_type="binary",  # the label is yes/no
                    cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
                ),
            ),
            ("scale", StandardScaler()),
        ]
    )
    columns = ColumnTransformer([("inputs", numbers, FEATURES), ("seller", seller, ["seller_id"])])
    return Pipeline([("prepare", columns), ("model", LogisticRegression())])


MODELS = {"A": model_a, "B": model_b}


def scores(y: np.ndarray, p: np.ndarray) -> tuple[float, float, float]:
    """ROC-AUC, precision of the riskiest 5% and its lift, for labels y and probabilities p.

    The riskiest 5% is round(0.05 x number of orders): 930 of the 18,603 exam orders. Ties
    in p are broken by position (top_k is stable), as on 'Precision and recall'.
    """
    k = round(TOP_SHARE * len(y))
    counts = confusion_counts(y, top_k(p, k))
    top_precision = precision(counts.tp, counts.fp)
    return roc_auc_by_ranks(y, p), top_precision, top_precision / y.mean()


def cross_validate(name: str, data: pd.DataFrame, splits: list) -> np.ndarray:
    """Train model `name` on each training part and score it on the matching validation part.

    In:  "A" or "B", the orders, and a list of (training rows, validation rows) pairs.
    Out: an array with one row per fold: AUC, precision@5%, lift.
    """
    y = data[LABEL].to_numpy()
    rows = []
    for train_rows, valid_rows in splits:
        model = MODELS[name]().fit(data.iloc[train_rows], y[train_rows])
        p = model.predict_proba(data.iloc[valid_rows])[:, 1]  # column 1: probability of late
        rows.append(scores(y[valid_rows], p))
    return np.array(rows)


def mean_spread(values: np.ndarray) -> str:
    """'mean ± spread' of a list of fold scores (spread = standard deviation, ddof=1)."""
    return f"{values.mean():.4f} ± {values.std(ddof=1):.4f}"


def honesty(data: pd.DataFrame, splits: list) -> tuple[float, float]:
    """Two checks of a split, averaged over its folds.

    Out: (seen, future):
      seen    the share of validation orders whose seller also has orders in the training
              part
      future  for a typical validation order, the share of the training orders bought after
              it (0 for an honest time split; about 0.5 when the months are mixed at random)
    """
    times = data[TIME_COLUMN].to_numpy()
    # Whole numbers instead of the 32-letter text ids: np.isin compares numbers in
    # milliseconds, while text ids took more than a minute on our server.
    sellers = pd.factorize(data["seller_id"])[0]
    seen, future = [], []
    for train_rows, valid_rows in splits:
        seen.append(np.isin(sellers[valid_rows], sellers[train_rows]).mean())
        train_times = np.sort(times[train_rows])
        # searchsorted: how many training times are <= each validation time, in one pass.
        before = np.searchsorted(train_times, times[valid_rows], side="right")
        future.append(1 - before.mean() / len(train_rows))
    return float(np.mean(seen)), float(np.mean(future))


def part1_data(data: pd.DataFrame, train: pd.DataFrame, test: pd.DataFrame) -> None:
    print("1. The data and its groups")
    print(
        f"   {len(data):,} delivered orders; training (before {CUT_DATE.date()}) {len(train):,},"
        f" {train[LABEL].mean():.2%} late; exam {len(test):,}, {test[LABEL].mean():.2%} late"
    )
    per_seller = train.groupby("seller_id")[LABEL].agg(["size", "mean"])
    print(
        f"   sellers: {data['seller_id'].nunique():,} in all, {len(per_seller):,} in training;"
        f" orders per training seller: median {per_seller['size'].median():.0f},"
        f" largest {per_seller['size'].max():,}"
    )
    big = per_seller[per_seller["size"] >= 100]
    print(
        f"   late share of the {len(big)} training sellers with at least 100 orders:"
        f" from {big['mean'].min():.2%} to {big['mean'].max():.2%},"
        f" middle half {big['mean'].quantile(0.25):.2%} to {big['mean'].quantile(0.75):.2%}"
    )
    seen = test["seller_id"].isin(set(train["seller_id"]))
    print(
        f"   exam orders whose seller sold in the training period: {seen.sum():,}"
        f" ({seen.mean():.1%}); from new sellers: {(~seen).sum():,}"
    )
    per_customer = data.groupby("customer_unique_id").size()
    repeat = data["customer_unique_id"].map(per_customer) > 1
    print(
        f"   customers: {len(per_customer):,}; orders from customers with more than one order:"
        f" {repeat.sum():,} ({repeat.mean():.2%})"
    )
    print()


def late_per_fold(y: np.ndarray, splitter) -> np.ndarray:
    """How many late orders land in each validation fold of `splitter`."""
    return np.array([int(y[valid].sum()) for _, valid in splitter.split(np.zeros(len(y)), y)])


def part2_stratified(train: pd.DataFrame, test: pd.DataFrame) -> None:
    print("2. Stratified or not: late orders per fold")
    y = train[LABEL].to_numpy()
    for label, splitter in [
        ("KFold", KFold(K, shuffle=True, random_state=SEED)),
        ("StratifiedKFold", StratifiedKFold(K, shuffle=True, random_state=SEED)),
    ]:
        late = late_per_fold(y, splitter)
        share = late / (len(y) / K)
        print(
            f"   training orders, {label:16s} late per fold {late.tolist()}"
            f"  share {share.min():.2%} to {share.max():.2%}"
        )
    # A small data set with a rare class: 1,000 exam orders drawn at random (seed 0), 10 folds.
    small = test.sample(1_000, random_state=SEED)[LABEL].to_numpy()
    print(f"   1,000 exam orders (seed 0), {small.sum()} late ({small.mean():.1%}), 10 folds:")
    for label, make in [("KFold", KFold), ("StratifiedKFold", StratifiedKFold)]:
        late = late_per_fold(small, make(10, shuffle=True, random_state=SEED))
        print(f"     {label:16s} late per fold {late.tolist()}")
    # The same over 200 different seeds (1 to 200): how often does some fold get 0 or 1 late
    # order (an AUC that is undefined or decided by one order)?
    bad = {"KFold": 0, "StratifiedKFold": 0}
    spread = {"KFold": [], "StratifiedKFold": []}
    for seed in range(1, 201):
        for label, make in [("KFold", KFold), ("StratifiedKFold", StratifiedKFold)]:
            late = late_per_fold(small, make(10, shuffle=True, random_state=seed))
            bad[label] += int(late.min() <= 1)
            spread[label].append(late.std(ddof=1))
    for label, count in bad.items():
        print(
            f"     over seeds 1-200, {label:16s} a fold with 0 or 1 late order in"
            f" {count} of 200 splits; typical spread of late per fold"
            f" {np.mean(spread[label]):.2f}"
        )
    print()


def make_splits(train: pd.DataFrame) -> dict:
    """The six ways to cut the training orders into (training rows, validation rows) pairs."""
    y = train[LABEL].to_numpy()
    # Whole-number ids for the groups (part 9 shows why: GroupKFold is slow with text ids).
    sellers = pd.factorize(train["seller_id"])[0]
    customers = pd.factorize(train["customer_unique_id"])[0]
    rows = np.zeros(len(train))  # the splitters only need the number of rows
    return {
        # shuffle=True: mix the rows before cutting; without it KFold cuts the rows in their
        # stored order (here: by time), which is a different split.
        "random (KFold)": list(KFold(K, shuffle=True, random_state=SEED).split(rows)),
        "stratified (StratifiedKFold)": list(
            StratifiedKFold(K, shuffle=True, random_state=SEED).split(rows, y)
        ),
        "groups of customers (GroupKFold)": list(
            GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, customers)
        ),
        "groups of sellers (GroupKFold)": list(
            GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, sellers)
        ),
        # The rows are sorted by purchase time, so TimeSeriesSplit trains on the older rows
        # and validates on the next block of newer ones; each training part grows.
        "time (TimeSeriesSplit)": list(TimeSeriesSplit(K).split(rows)),
        f"time with a gap of {GAP:,} (TimeSeriesSplit)": list(
            TimeSeriesSplit(K, gap=GAP).split(rows)
        ),
    }


def part3_six_ways(train: pd.DataFrame, splits: dict) -> dict:
    print("3. Six ways to cross-validate on the training orders (5 folds each, seed 0)")
    print("   mean ± spread over the folds; B - A = mean of the per-fold differences")
    results = {}
    for way, pairs in splits.items():
        a = cross_validate("A", train, pairs)
        b = cross_validate("B", train, pairs)
        results[way] = (a, b)
        seen, future = honesty(train, pairs)
        print(f"   {way}")
        print(
            f"     A  AUC {mean_spread(a[:, 0])}  precision@5% {mean_spread(a[:, 1])}"
            f"  lift {mean_spread(a[:, 2])}"
        )
        print(
            f"     B  AUC {mean_spread(b[:, 0])}  precision@5% {mean_spread(b[:, 1])}"
            f"  lift {mean_spread(b[:, 2])}"
        )
        print(
            f"     B - A  AUC {mean_spread(b[:, 0] - a[:, 0])}  lift {mean_spread(b[:, 2] - a[:, 2])}"
            f" | seller also in training {seen:.1%}, training orders in the future {future:.1%}"
        )
    print()
    return results


def part4_time_folds(train: pd.DataFrame, splits: dict, results: dict) -> None:
    print("4. The time folds one by one (TimeSeriesSplit, 5 folds)")
    times = train[TIME_COLUMN]
    y = train[LABEL].to_numpy()
    delivered = train["order_delivered_customer_date"]
    a, b = results["time (TimeSeriesSplit)"]
    for i, (train_rows, valid_rows) in enumerate(splits["time (TimeSeriesSplit)"]):
        start = times.iloc[valid_rows[0]]
        # Labels not known yet: training orders delivered after the validation part begins.
        unknown = int((delivered.iloc[train_rows] > start).sum())
        print(
            f"   fold {i + 1}: train {len(train_rows):,} orders to {times.iloc[train_rows[-1]].date()},"
            f" validate {len(valid_rows):,} from {start.date()} to {times.iloc[valid_rows[-1]].date()}"
            f" ({y[valid_rows].mean():.2%} late) | AUC A {a[i, 0]:.4f}  B {b[i, 0]:.4f}"
            f" | training labels not known yet at the start: {unknown:,}"
        )
    print(f"   with gap={GAP:,} orders between the two parts:")
    for i, (train_rows, valid_rows) in enumerate(
        splits[f"time with a gap of {GAP:,} (TimeSeriesSplit)"]
    ):
        start = times.iloc[valid_rows[0]]
        days = (start - times.iloc[train_rows[-1]]).days
        unknown = int((delivered.iloc[train_rows] > start).sum())
        print(
            f"   fold {i + 1}: training ends {times.iloc[train_rows[-1]].date()}, {days} days"
            f" before the validation part; training labels not known yet: {unknown:,}"
        )
    # A sliding window: at most 20,000 training orders, always the newest ones.
    sliding = list(TimeSeriesSplit(K, max_train_size=20_000).split(np.zeros(len(train))))
    s = cross_validate("A", train, sliding)
    print(
        f"   sliding window (max_train_size=20,000): A  AUC {mean_spread(s[:, 0])},"
        f" per fold {np.round(s[:, 0], 4).tolist()}"
    )
    print(
        f"   growing window (the default):           A  AUC per fold {np.round(a[:, 0], 4).tolist()}"
    )
    print()


def part5_how_many_folds(train: pd.DataFrame) -> None:
    print("5. How many folds? StratifiedKFold, model A, seed 0; time = median of 3 runs")
    y = train[LABEL].to_numpy()
    for k in (2, 5, 10, 20):
        pairs = list(StratifiedKFold(k, shuffle=True, random_state=SEED).split(train, y))
        seconds = []
        for _ in range(3):
            start = time.perf_counter()
            result = cross_validate("A", train, pairs)
            seconds.append(time.perf_counter() - start)
        train_size = len(train) * (k - 1) // k
        print(
            f"   k = {k:2d}: trains {k:2d} models on ~{train_size:,} orders each,"
            f" validates on ~{len(train) // k:,}; AUC {mean_spread(result[:, 0])};"
            f" {np.median(seconds):.2f} s"
        )
    print()


def paired_auc_difference(y, p_a, p_b, draws: int = 1_000, seed: int = SEED):
    """How sure is "B has a higher AUC than A" on these orders? A paired bootstrap.

    In:  the labels, the probabilities of model A and of model B for the SAME orders.
    Out: (difference, low, high): AUC of B minus AUC of A, and the 95% percentile range of
         that difference over `draws` redraws. Each redraw picks n orders at random with
         replacement (the same orders for both models: "paired", 'Is the difference real?')
         and computes both AUCs on them.
    """
    rng = np.random.default_rng(seed)
    n = len(y)
    differences = []
    for _ in range(draws):
        rows = rng.integers(0, n, n)  # n positions from 0 to n - 1, repeats allowed
        differences.append(
            roc_auc_by_ranks(y[rows], p_b[rows]) - roc_auc_by_ranks(y[rows], p_a[rows])
        )
    low, high = np.percentile(differences, [2.5, 97.5])
    return roc_auc_by_ranks(y, p_b) - roc_auc_by_ranks(y, p_a), float(low), float(high)


def part6_holdout(train: pd.DataFrame) -> None:
    print("6. A holdout in three parts: choose on validation, not on the exam")
    early = train[train[TIME_COLUMN] < VALIDATION_START]
    valid = train[train[TIME_COLUMN] >= VALIDATION_START]
    y = valid[LABEL].to_numpy()
    print(
        f"   train: {len(early):,} orders before {VALIDATION_START.date()} ({early[LABEL].mean():.2%}"
        f" late); validation: {len(valid):,} orders, March to May 2018 ({y.mean():.2%}"
        f" late); exam: untouched"
    )
    candidates = {"A, alpha=1 (default)": model_a, "B, alpha=1 (default)": model_b}
    # The strength of the L2 price of 'Regularization: L1 and L2' as a setting to choose:
    # alpha=0 is no price, a larger alpha pulls the weights harder towards 0.
    for alpha in (0.0, 100.0, 10_000.0):
        candidates[f"A, alpha={alpha:g}"] = lambda alpha=alpha: model_a().set_params(
            model__model__alpha=alpha  # the step "model" of A, and inside it the step "model"
        )
    probabilities = {}
    for name, make in candidates.items():
        model = make().fit(early, early[LABEL])  # trained on the orders before March only
        probabilities[name] = model.predict_proba(valid)[:, 1]
        auc, top, lift = scores(y, probabilities[name])
        print(f"   {name:22s} validation AUC {auc:.4f}  precision@5% {top:.4f}  lift {lift:.2f}")
    best = max(probabilities, key=lambda name: roc_auc_by_ranks(y, probabilities[name]))
    print(f"   highest validation AUC: {best}")
    difference, low, high = paired_auc_difference(
        y, probabilities["A, alpha=1 (default)"], probabilities["B, alpha=1 (default)"]
    )
    print(
        f"   B - A on validation: AUC {difference:+.4f}, 95% paired bootstrap range"
        f" {low:+.4f} to {high:+.4f} (1,000 draws, seed 0)"
    )
    print()


def part7_exam(train: pd.DataFrame, test: pd.DataFrame) -> None:
    print("7. The exam, once: trained on all 77,867 training orders, scored on 18,603 exam orders")
    seen = test["seller_id"].isin(set(train["seller_id"])).to_numpy()
    y = test[LABEL].to_numpy()
    probabilities = {}
    for name in ("A", "B"):
        model = MODELS[name]().fit(train, train[LABEL])
        p = probabilities[name] = model.predict_proba(test)[:, 1]
        auc, top, lift = scores(y, p)
        k = round(TOP_SHARE * len(y))
        caught = confusion_counts(y, top_k(p, k)).tp
        print(
            f"   {name}  AUC {auc:.4f}  precision@5% {top:.4f} ({caught} of {k} calls late)"
            f"  lift {lift:.2f}"
        )
        for label, mask in (("sellers seen in training", seen), ("new sellers", ~seen)):
            auc_part, _, _ = scores(y[mask], p[mask])
            print(
                f"      {label:25s} {mask.sum():6,} orders, {y[mask].sum():3d} late: AUC {auc_part:.4f}"
            )
    difference, low, high = paired_auc_difference(y, probabilities["A"], probabilities["B"])
    print(
        f"   B - A on the exam: AUC {difference:+.4f}, 95% paired bootstrap range"
        f" {low:+.4f} to {high:+.4f} (1,000 draws, seed 0)"
    )
    print()


def part8_best_of_coins(train: pd.DataFrame, test: pd.DataFrame) -> None:
    print("8. Why the exam is touched only once: the best of 20 coins")
    valid = train[train[TIME_COLUMN] >= VALIDATION_START]
    y_test, y_valid = test[LABEL].to_numpy(), valid[LABEL].to_numpy()
    exam_auc, valid_auc = [], []
    for seed in range(20):  # seeds 0 to 19: twenty "models" that know nothing
        rng = np.random.default_rng(seed)
        # Each coin gives every order of the shop one fixed random score, so the same coin
        # can be scored on the exam and on the validation months.
        coin = pd.Series(rng.random(len(train) + len(test)), index=train.index.append(test.index))
        exam_auc.append(roc_auc_by_ranks(y_test, coin[test.index].to_numpy()))
        valid_auc.append(roc_auc_by_ranks(y_valid, coin[valid.index].to_numpy()))
    best = int(np.argmax(exam_auc))
    print(
        f"   exam AUC of the 20 coins: from {min(exam_auc):.4f} to {max(exam_auc):.4f},"
        f" mean {np.mean(exam_auc):.4f}"
    )
    print(
        f"   the best on the exam is coin {best}: exam AUC {exam_auc[best]:.4f};"
        f" the same coin on the validation months: {valid_auc[best]:.4f}"
    )
    print()


def part9_text_ids(train: pd.DataFrame) -> None:
    print("9. A speed trap: GroupKFold(shuffle=True) with text ids or whole-number ids (sellers)")
    rows, y = np.zeros(len(train)), train[LABEL].to_numpy()
    text_ids = train["seller_id"].to_numpy()
    number_ids = pd.factorize(train["seller_id"])[0]  # 0, 1, 2, ... one number per seller
    for label, groups in (("text ids", text_ids), ("whole numbers", number_ids)):
        seconds = []
        for _ in range(3):
            start = time.perf_counter()
            # list(): the splitter is lazy; list() makes it compute all five folds now.
            list(GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, groups))
            seconds.append(time.perf_counter() - start)
        print(f"   {label:14s} {np.median(seconds):.3f} s (median of 3)")
    # The same folds either way? Compare the validation rows of each fold.
    a = GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, text_ids)
    b = GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, number_ids)
    same = all(np.array_equal(np.sort(fa[1]), np.sort(fb[1])) for fa, fb in zip(a, b, strict=True))
    print(f"   the same folds both ways: {same} (the folds depend on the order of the ids)")
    # StratifiedGroupKFold: groups kept apart AND the late share kept close to equal.
    late = [
        y[valid].mean()
        for _, valid in StratifiedGroupKFold(K, shuffle=True, random_state=SEED).split(
            rows, y, number_ids
        )
    ]
    plain = [
        y[valid].mean()
        for _, valid in GroupKFold(K, shuffle=True, random_state=SEED).split(rows, y, number_ids)
    ]
    print(f"   late share per fold, GroupKFold:           {[f'{v:.2%}' for v in plain]}")
    print(f"   late share per fold, StratifiedGroupKFold: {[f'{v:.2%}' for v in late]}")
    print()


def main() -> None:
    start = time.perf_counter()
    data = load_data()
    train, test = split_by_time(data)  # the cut of 'Look before you model': 1 June 2018
    part1_data(data, train, test)
    part2_stratified(train, test)
    splits = make_splits(train)
    results = part3_six_ways(train, splits)
    part4_time_folds(train, splits, results)
    part5_how_many_folds(train)
    part6_holdout(train)
    part7_exam(train, test)
    part8_best_of_coins(train, test)
    part9_text_ids(train)
    print(f"total time {time.perf_counter() - start:.0f} s")


if __name__ == "__main__":
    main()
