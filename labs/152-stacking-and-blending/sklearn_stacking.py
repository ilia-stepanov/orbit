"""scikit-learn's StackingClassifier: what its defaults do with orders that arrive in time,
and two ways to use it without letting a base model see the future.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/sklearn_stacking.py

It takes about a minute on our server. It reads the shop's database (only reads), uses no
graphics card and never opens the exam.

What the script does:
    1. Prints the defaults of StackingClassifier in the installed scikit-learn (1.10): cv,
       final_estimator, stack_method, passthrough, and the splitter that cv=None becomes.
    2. Shows what that splitter does to the 57,317 orders before March 2018, sorted by time:
       for each of its five parts, the dates of the orders it predicts and the share of the
       models' training orders that were bought AFTER the last of them (the future).
    3. Tries cv=TimeSeriesSplit(5), the splitter made for time, and prints why it fails.
    4. The backtest of four folds with three scikit-learn style base models (the course's
       logistic regression, LightGBM with 100 fixed trees, scikit-learn's random forest),
       combined in four ways:
         a. StackingClassifier with its default cv (5 parts, not shuffled);
         b. StackingClassifier with cv=KFold(5, shuffle=True): random parts;
         c. StackingClassifier with cv="prefit": the base models trained on the orders
            before the last three months, the meta-model fit on those three months, and
            the base models NOT trained again (blending, done with scikit-learn);
         d. our time-ordered stack: forward predictions on up to three blocks before the
            test block, the same final estimator (a LogisticRegression on the chances).
       For a, b and d also the AUC the base models show on the meta-model's training rows,
       and the meta-model's weights.

Words used below:
    StackingClassifier  scikit-learn's ready-made stack: base models ("estimators") and a
                        meta-model ("final_estimator")
    cv                  how StackingClassifier splits the training rows to make the
                        out-of-fold predictions its meta-model learns from
    StratifiedKFold     a split into k parts that keeps the share of each class (here late
                        and on time) the same in every part; shuffle=False keeps the rows in
                        their order, so each part is a stretch of consecutive rows
    TimeSeriesSplit     a split for time: part j is predicted by models trained only on the
                        rows before it, so the first rows are never predicted
    prefit              "the base models are already trained": StackingClassifier only fits
                        its meta-model, on the rows given to fit()
"""

import sys
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold, TimeSeriesSplit, check_cv, cross_val_predict

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import stack` works
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))  # and `import common`

from common import scores
from stack import (
    BACKTEST_BLOCKS,
    FOLDS,
    LEAF_SHARE,
    SEED,
    THREADS,
    before,
    in_block,
    inner_blocks_of,
    labels_of,
    load_orders,
)

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import TIME_COLUMN
from orbit.models.delivery.train import build_pipeline
from scratch.metrics.roc import roc_auc_by_ranks


def base_estimators() -> list[tuple[str, object]]:
    """Three untrained scikit-learn style base models, settings fixed before this script.

    logistic  the course's pipeline (fill missing values, scale, logistic regression)
    lightgbm  LightGBM with 147's best settings and a fixed 100 trees (StackingClassifier
              trains each base model with plain fit(), so there is no early stopping)
    forest    scikit-learn's RandomForestClassifier with the choice of 'A forest of random
              trees': all three inputs at every question (max_features=None) and leaves of
              at least 5.58% of the training rows (min_samples_leaf as a share)
    """
    return [
        ("logistic", build_pipeline()),
        (
            "lightgbm",
            lightgbm.LGBMClassifier(
                n_estimators=100,
                learning_rate=0.05,
                num_leaves=15,
                min_child_samples=1000,
                n_jobs=THREADS,
                random_state=SEED,
                verbose=-1,
            ),
        ),
        (
            "forest",
            RandomForestClassifier(
                n_estimators=100,
                max_features=None,
                min_samples_leaf=LEAF_SHARE,
                n_jobs=THREADS,
                random_state=SEED,
            ),
        ),
    ]


def xy(frame: pd.DataFrame) -> tuple[pd.DataFrame, np.ndarray]:
    """The three inputs and the labels of a table."""
    return frame[list(FEATURES)], labels_of(frame)


def inner_auc(train: pd.DataFrame, block: tuple, p: np.ndarray) -> float:
    """The mean AUC of predictions p (one per row of `train`) inside each inner block.

    The inner blocks are the (up to three) blocks before the test block, the rows the
    time-ordered stack learns from; scoring every way on these same rows, block by block,
    compares like with like.
    """
    aucs = []
    for b in inner_blocks_of(block, BACKTEST_BLOCKS):
        inside = (train[TIME_COLUMN] >= pd.Timestamp(b[0])) & (
            train[TIME_COLUMN] < pd.Timestamp(b[1])
        )
        aucs.append(roc_auc_by_ranks(labels_of(train[inside]), p[inside.to_numpy()]))
    return float(np.mean(aucs))


def part1() -> None:
    print("1. StackingClassifier's defaults in scikit-learn", end=" ")
    import sklearn

    print(sklearn.__version__)
    params = StackingClassifier(estimators=base_estimators()).get_params()
    for key in ("cv", "final_estimator", "stack_method", "passthrough"):
        print(f"   {key} = {params[key]!r}")
    y = np.array([0, 1] * 10)
    print(
        f"   cv=None for a classifier with a yes/no label becomes: {check_cv(None, y, classifier=True)}"
    )


def part2(orders: pd.DataFrame) -> None:
    print("\n2. The default split on the 57,317 orders before March 2018, sorted by time")
    train = before(orders, FOLDS[3][0])
    X, y = xy(train)
    when = train[TIME_COLUMN].to_numpy()
    splitter = check_cv(None, y, classifier=True)
    for k, (fit_idx, out_idx) in enumerate(splitter.split(X, y)):
        last = when[out_idx].max()
        future = (when[fit_idx] > last).mean()
        print(
            f"   part {k + 1}: predicts orders of {pd.Timestamp(when[out_idx].min()).date()} to "
            f"{pd.Timestamp(last).date()}; {future:.1%} of its training orders come after them"
        )


def part3(orders: pd.DataFrame) -> None:
    print("\n3. cv=TimeSeriesSplit(5)")
    train = before(orders, FOLDS[0][0])
    X, y = xy(train)
    stack = StackingClassifier(estimators=base_estimators(), cv=TimeSeriesSplit(5))
    try:
        stack.fit(X, y)
        print("   it trained (unexpected)")
    except ValueError as error:
        print(f"   ValueError: {error}")


def part4(orders: pd.DataFrame) -> None:
    print("\n4. The backtest with three scikit-learn base models (AUC of folds 1-4, mean, Leo)")
    rows = {
        name: []
        for name in (
            "logistic alone",
            "lightgbm alone",
            "forest alone",
            "a. default cv (5 parts, in order)",
            "b. KFold(5, shuffle=True)",
            "c. prefit on the last 3 months",
            "d. time-ordered stack (ours)",
        )
    }
    self_check = {"a": [], "b": [], "d": []}
    for k, block in enumerate(FOLDS):
        train, test = before(orders, block[0]), in_block(orders, block)
        X, y = xy(train)
        Xt, yt = xy(test)
        # the base models alone, trained on every order before the block
        forward = {}
        for name, model in base_estimators():
            forward[name] = model.fit(X, y).predict_proba(Xt)[:, 1]
            rows[f"{name} alone"].append(scores(yt, forward[name]))
        # a. and b.: StackingClassifier, default cv and a shuffled KFold
        for key, cv in (("a", None), ("b", KFold(5, shuffle=True, random_state=SEED))):
            stack = StackingClassifier(estimators=base_estimators(), cv=cv, n_jobs=1)
            stack.fit(X, y)
            label = next(n for n in rows if n.startswith(f"{key}."))
            rows[label].append(scores(yt, stack.predict_proba(Xt)[:, 1]))
            # what the meta-model learned from: the same out-of-fold predictions, rebuilt
            used = check_cv(cv, y, classifier=True)
            oof = [
                cross_val_predict(m, X, y, cv=used, method="predict_proba")[:, 1]
                for _, m in base_estimators()
            ]
            self_check[key].append([inner_auc(train, block, p) for p in oof])
            weights = " ".join(f"{w:+.2f}" for w in stack.final_estimator_.coef_[0])
            print(f"   fold {k + 1} {key}. meta weights (logistic, lightgbm, forest): {weights}")
        # c. prefit: base models trained before the last three months, meta on those months
        hold_start = (pd.Timestamp(block[0]) - pd.DateOffset(months=3)).strftime("%Y-%m-%d")
        early, held = before(train, hold_start), in_block(train, (hold_start, block[0]))
        Xe, ye = xy(early)
        Xh, yh = xy(held)
        fitted = [(n, m.fit(Xe, ye)) for n, m in base_estimators()]
        stack = StackingClassifier(estimators=fitted, cv="prefit").fit(Xh, yh)
        rows["c. prefit on the last 3 months"].append(scores(yt, stack.predict_proba(Xt)[:, 1]))
        # d. ours: forward predictions on up to three blocks before, then the same meta-model
        inner = inner_blocks_of(block, BACKTEST_BLOCKS)
        meta_X, meta_y = [], []
        for b in inner:
            Xb, yb = xy(in_block(orders, b))
            Xp, yp = xy(before(orders, b[0]))
            meta_X.append(
                np.column_stack(
                    [m.fit(Xp, yp).predict_proba(Xb)[:, 1] for _, m in base_estimators()]
                )
            )
            meta_y.append(yb)
        meta_X, meta_y = np.vstack(meta_X), np.concatenate(meta_y)
        meta = LogisticRegression().fit(meta_X, meta_y)
        test_X = np.column_stack([forward[n] for n, _ in base_estimators()])
        rows["d. time-ordered stack (ours)"].append(scores(yt, meta.predict_proba(test_X)[:, 1]))
        inner_rows = np.concatenate([in_block(orders, b).index.to_numpy() for b in inner])
        full = pd.DataFrame(meta_X, index=inner_rows).reindex(train.index).to_numpy()
        self_check["d"].append([inner_auc(train, block, full[:, j]) for j in range(3)])
        weights = " ".join(f"{w:+.2f}" for w in meta.coef_[0])
        print(
            f"   fold {k + 1} d. meta weights (logistic, lightgbm, forest): {weights}", flush=True
        )

    print()
    for name, per_fold in rows.items():
        aucs = "  ".join(f"{s['auc']:.4f}" for s in per_fold)
        print(
            f"   {name:<34} {aucs}   mean {np.mean([s['auc'] for s in per_fold]):.4f}"
            f"  Leo {np.mean([s['leo'] for s in per_fold]):6.1f}"
        )
    print("\n   AUC of the out-of-fold predictions the meta-model learned from, scored on the")
    print("   rows of the inner blocks, block by block (means): logistic, lightgbm, forest")
    for key, label in (("a", "default cv"), ("b", "shuffled KFold"), ("d", "time-ordered")):
        values = "  ".join(f"{v:.4f}" for v in np.mean(self_check[key], axis=0))
        print(f"   {label:<16} {values}")


def main() -> None:
    part1()
    orders = load_orders()  # two queries; only reads
    part2(orders)
    part3(orders)
    part4(orders)


if __name__ == "__main__":
    main()
