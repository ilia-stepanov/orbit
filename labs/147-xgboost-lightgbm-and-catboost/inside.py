"""Open the three libraries up: the second-order leaf and gain of the XGBoost paper checked
against XGBoost's own dump, how each library grows its trees, the bins of the histograms,
GOSS and EFB, categories (and the leak that CatBoost's ordered statistics prevent), and
missing values.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/inside.py

It takes about three minutes on our server. Part 1 and part 6 need no database; the other
parts read the shop's database (only read) and use the orders bought before 1 March 2018
(57,317, "fit") and March to May 2018 (20,550, "validation"). No graphics card. Timings are
medians of 3 runs; the threads are said with each. CatBoost gets allow_writing_files=False,
so it writes no folder catboost_info/.

What the script does:
    1. Second-order gradients on the six orders of 'Gradient boosting for any loss': the
       gradient g = p - y and the hessian h = p (1 - p) of every order, the sums G and H on
       each side of every possible question, the leaf weights -G / (H + lambda), the gain of
       the paper, and XGBoost's own tree for the same orders (its dump: question, gain,
       cover, leaves), with lambda = 1 and lambda = 0, and gamma (the price of a question).
    2. How each library grows its trees, on the fit orders: XGBoost level by level (depth 6),
       XGBoost loss-guided, LightGBM leaf by leaf (31 leaves), CatBoost symmetric (depth 6):
       the depth and the number of leaves of the trees, and CatBoost's first tree.
    3. Bins: how many different values each input has and how many bins each library makes;
       XGBoost's tree_method "exact", "approx" and "hist"; LightGBM's max_bin; the time to fit
       and the validation AUC.
    4. LightGBM's two tricks of its paper: GOSS (keep the rows with large gradients, sample
       the rest) and EFB (bundle columns that are never non-zero together), on one-hot
       columns.
    5. Categories: the seller as a category (about 2,000 sellers in the fit orders). A naive "share late of the
       seller", computed on the same rows the model learns from, against CatBoost's ordered
       target statistics, against the time-respecting history of richer_inputs.py.
    6. Missing values: made-up orders whose missing distance means "late"; where each
       library sends a missing value.

Words used below:
    gradient g, hessian h   for the log loss of one order: g = p - y (the slope of the loss
                            along the raw score), h = p (1 - p) (the curvature: how fast the
                            slope changes); XGBoost's paper uses both
    G, H                    the sums of g and h over the orders on one side of a question
    lambda, gamma           XGBoost's reg_lambda (added to H in every leaf: shrinks leaves
                            with little curvature) and gamma, also called min_split_loss
                            (the least gain a question must bring to be kept)
    cover                   XGBoost's name for H, the sum of hessians in a node
    bin                     a range of values that the library treats as one value
    one-hot                 one column per category, 1 in the column of the order's category
    target statistic        a number made from the labels for a category, such as the share
                            of late orders of a seller
"""

import json
import sys
from pathlib import Path

import catboost
import lightgbm
import numpy as np
import pandas as pd
import xgboost

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import blocks, median_seconds
from richer_inputs import add_richer_inputs

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import load_examples
from scratch.metrics.roc import roc_auc_by_ranks

THREADS = 8


# --- 1. Second-order gradients by hand, against XGBoost's dump ---------------------------------


def side_sums(x, g, h, threshold):
    """G and H on the left (x < threshold) and on the right side of a question."""
    left = x < threshold
    return g[left].sum(), h[left].sum(), g[~left].sum(), h[~left].sum()


def leaf_weight(G, H, lam):
    """The best leaf weight of the paper: w = -G / (H + lambda)."""
    return -G / (H + lam)


def paper_gain(GL, HL, GR, HR, lam, gamma=0.0):
    """The gain of a question in the paper (its equation 7):
    1/2 [GL^2/(HL+lambda) + GR^2/(HR+lambda) - (GL+GR)^2/(HL+HR+lambda)] - gamma."""
    bracket = GL**2 / (HL + lam) + GR**2 / (HR + lam) - (GL + GR) ** 2 / (HL + HR + lam)
    return 0.5 * bracket - gamma, bracket


def part1() -> None:
    print("1. Second-order gradients on six made-up orders (learning rate 1, one tree of depth 1)")
    x = np.array([100.0, 200, 300, 400, 500, 600])
    y = np.array([0, 0, 1, 0, 1, 1])
    p = np.full(6, 0.5)  # start: base_score 0.5, a raw score of 0 for every order
    g, h = p - y, p * (1 - p)
    print(f"   distance {x.astype(int).tolist()}, late {y.tolist()}, p = 0.5 for all")
    print(f"   g = p - y: {g.tolist()}   h = p (1 - p): {h.tolist()}")
    for lam in (1.0, 0.0):
        print(f"   lambda = {lam:g}: every question 'distance < t', by hand")
        best = None
        for t in (150, 250, 350, 450, 550):
            GL, HL, GR, HR = side_sums(x, g, h, t)
            gain, bracket = paper_gain(GL, HL, GR, HR, lam)
            wl, wr = leaf_weight(GL, HL, lam), leaf_weight(GR, HR, lam)
            print(
                f"     t {t}: GL {GL:+.1f} HL {HL:.2f}  GR {GR:+.1f} HR {HR:.2f}  "
                f"gain {gain:.4f} (bracket {bracket:.4f})  leaves {wl:+.4f} {wr:+.4f}"
            )
            if best is None or gain > best[1] + 1e-12:
                best = (t, gain)
        print(f"     best by hand: t {best[0]} (gain {best[1]:.4f}; t 450 ties with it)")
        model = xgboost.XGBClassifier(
            n_estimators=1,
            max_depth=1,
            learning_rate=1.0,
            reg_lambda=lam,
            min_child_weight=0,  # allow leaves with a tiny sum of hessians (six orders)
            base_score=0.5,  # start every order at p = 0.5, as by hand
            n_jobs=1,
        ).fit(x.reshape(-1, 1), y)
        dump = model.get_booster().get_dump(with_stats=True)[0].strip().split("\n")
        print("     XGBoost's dump:", " | ".join(line.strip() for line in dump))
    print("   gamma (min_split_loss) with lambda = 1: is the question kept?")
    for gamma in (1.1, 1.2):
        model = xgboost.XGBClassifier(
            n_estimators=1,
            max_depth=1,
            learning_rate=1.0,
            reg_lambda=1.0,
            gamma=gamma,
            min_child_weight=0,
            base_score=0.5,
            n_jobs=1,
        ).fit(x.reshape(-1, 1), y)
        dump = model.get_booster().get_dump(with_stats=True)[0].strip().split("\n")
        print(f"     gamma {gamma}: {' | '.join(line.strip() for line in dump)}")


# --- 2. How each library grows its trees -------------------------------------------------------


def depth_of(node, depth=0):
    """Depth of a LightGBM tree from dump_model(): the longest path from the root to a leaf."""
    if "leaf_index" in node:
        return depth
    return max(depth_of(node["left_child"], depth + 1), depth_of(node["right_child"], depth + 1))


def xgb_shapes(model) -> tuple[list[int], list[int]]:
    """Depth and number of leaves of every tree of an XGBoost model, from its JSON dump."""
    depths, leaves = [], []

    def walk(node, depth):
        if "leaf" in node:
            return depth, 1
        parts = [walk(child, depth + 1) for child in node["children"]]
        return max(d for d, _ in parts), sum(n for _, n in parts)

    for text in model.get_booster().get_dump(dump_format="json"):
        d, n = walk(json.loads(text), 0)
        depths.append(d)
        leaves.append(n)
    return depths, leaves


def summary(name, depths, leaves) -> None:
    """Print the spread of depths and leaves of the trees of one model."""
    print(
        f"   {name:<40} depth min {min(depths)} median {int(np.median(depths))} max "
        f"{max(depths)}   leaves min {min(leaves)} median {int(np.median(leaves))} "
        f"max {max(leaves)}"
    )


def part2(fit) -> None:
    print("\n2. How the trees grow (100 trees each, fit orders, the three inputs)")
    X, y = fit[FEATURES], fit["late"].to_numpy()
    xgb_depth = xgboost.XGBClassifier(n_estimators=100, n_jobs=THREADS).fit(X, y)
    summary("XGBoost depthwise, max_depth 6", *xgb_shapes(xgb_depth))
    xgb_loss = xgboost.XGBClassifier(
        n_estimators=100, grow_policy="lossguide", max_leaves=31, max_depth=0, n_jobs=THREADS
    ).fit(X, y)
    summary("XGBoost lossguide, max_leaves 31", *xgb_shapes(xgb_loss))
    lgbm = lightgbm.LGBMClassifier(n_estimators=100, n_jobs=THREADS, verbose=-1).fit(X, y)
    trees = lgbm.booster_.dump_model()["tree_info"]
    summary(
        "LightGBM leaf-wise, num_leaves 31",
        [depth_of(t["tree_structure"]) for t in trees],
        [t["num_leaves"] for t in trees],
    )
    cat = catboost.CatBoostClassifier(
        iterations=100, thread_count=THREADS, allow_writing_files=False, verbose=0
    ).fit(X, y)
    model_json = json.loads(cat_json(cat))
    trees = model_json["oblivious_trees"]
    depths = [len(t["splits"]) for t in trees]
    summary("CatBoost symmetric, depth 6", depths, [len(t["leaf_values"]) for t in trees])
    first = trees[0]["splits"]
    borders = model_json["features_info"]["float_features"]
    print("   CatBoost's first tree: one question per LEVEL, the same for every node of it:")
    for level, split in enumerate(first):
        feature = FEATURES[borders[split["float_feature_index"]]["feature_index"]]
        print(f"     level {level + 1}: {feature} > {split['border']:.4g}")
    print(f"     -> {len(trees[0]['leaf_values'])} leaves, found by {len(first)} questions")


def cat_json(model) -> str:
    """CatBoost's model as JSON text, written to a temporary file in the scratch area of the
    operating system and read back (CatBoost can only save to a file)."""
    import tempfile

    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "model.json"
        model.save_model(str(path), format="json")
        return path.read_text()


# --- 3. Bins ------------------------------------------------------------------------------------


def part3(fit, val) -> None:
    print("\n3. Bins: different values per input, and the bins each library makes")
    X, y = fit[FEATURES], fit["late"].to_numpy()
    Xv, yv = val[FEATURES], val["late"].to_numpy()
    lgb_data = lightgbm.Dataset(X, y, params={"verbose": -1}).construct()
    cuts_ptr, _ = xgboost.QuantileDMatrix(X, y, max_bin=256).get_quantile_cut()
    for i, name in enumerate(FEATURES):
        print(
            f"   {name:<14} {X[name].nunique():>6,} different values   LightGBM bins "
            f"{lgb_data.feature_num_bin(i):>4}   XGBoost cut points {cuts_ptr[i + 1] - cuts_ptr[i]:>4}"
        )
    print("   XGBoost tree_method, 300 trees of depth 4, rate 0.05 (fit time, 1 and 8 threads)")
    for method in ("exact", "approx", "hist"):
        for threads in (1, 8):

            def make(m=method, t=threads):
                return xgboost.XGBClassifier(
                    n_estimators=300, max_depth=4, learning_rate=0.05, tree_method=m, n_jobs=t
                ).fit(X, y)

            seconds = median_seconds(make)
            auc = roc_auc_by_ranks(yv, make().predict_proba(Xv)[:, 1])
            print(
                f"     {method:<6} {threads} thread{'s' if threads > 1 else ' '}  fit "
                f"{seconds:6.3f} s   validation AUC {auc:.4f}",
                flush=True,
            )
    print("   LightGBM max_bin, 300 trees of 15 leaves, rate 0.05, 1 thread")
    for max_bin in (7, 15, 63, 255, 1023, 16383):

        def make(b=max_bin):
            return lightgbm.LGBMClassifier(
                n_estimators=300,
                num_leaves=15,
                learning_rate=0.05,
                max_bin=b,
                n_jobs=1,
                verbose=-1,
            ).fit(X, y)

        seconds = median_seconds(make)
        auc = roc_auc_by_ranks(yv, make().predict_proba(Xv)[:, 1])
        print(
            f"     max_bin {max_bin:>5}  fit {seconds:6.3f} s   validation AUC {auc:.4f}",
            flush=True,
        )


# --- 4. GOSS and EFB ----------------------------------------------------------------------------


def part4(fit, val) -> None:
    print("\n4. LightGBM's GOSS and EFB (300 trees of 15 leaves, rate 0.05, 1 thread)")
    X, y = fit[FEATURES], fit["late"].to_numpy()
    Xv, yv = val[FEATURES], val["late"].to_numpy()
    for name, extra in (
        ("all rows (gbdt)", {}),
        ("GOSS, top 20% + 10% of the rest", {"data_sample_strategy": "goss"}),
        ("random 30% of the rows (bagging)", {"subsample": 0.3, "subsample_freq": 1}),
    ):

        def make(e=extra):
            return lightgbm.LGBMClassifier(
                n_estimators=300,
                num_leaves=15,
                learning_rate=0.05,
                n_jobs=1,
                verbose=-1,
                random_state=0,
                **e,
            ).fit(X, y)

        seconds = median_seconds(make)
        auc = roc_auc_by_ranks(yv, make().predict_proba(Xv)[:, 1])
        print(f"   {name:<36} fit {seconds:6.3f} s   validation AUC {auc:.4f}", flush=True)
    # EFB: one-hot columns of the customer state, the seller state and the product category
    rich_fit, rich_val = fit, val
    hot = pd.get_dummies(
        pd.concat([rich_fit, rich_val])[["customer_state", "seller_state", "category"]],
        dtype=float,
    )
    H, Hv = hot.iloc[: len(rich_fit)], hot.iloc[len(rich_fit) :]
    Xh = pd.concat([X.reset_index(drop=True), H.reset_index(drop=True)], axis=1)
    Xhv = pd.concat([Xv.reset_index(drop=True), Hv.reset_index(drop=True)], axis=1)
    print(
        f"   EFB on {Xh.shape[1]} columns (3 inputs + {H.shape[1]} one-hot columns, "
        f"{(H.to_numpy() != 0).mean():.1%} of their cells non-zero)"
    )
    for bundle in (True, False):

        def make(b=bundle):
            return lightgbm.LGBMClassifier(
                n_estimators=300,
                num_leaves=15,
                learning_rate=0.05,
                n_jobs=1,
                verbose=-1,
                enable_bundle=b,
            ).fit(Xh, y)

        seconds = median_seconds(make)
        auc = roc_auc_by_ranks(yv, make().predict_proba(Xhv)[:, 1])
        print(
            f"   enable_bundle={bundle!s:<5}  fit {seconds:6.3f} s   validation AUC {auc:.4f}",
            flush=True,
        )


# --- 5. Categories and the leak of a naive target statistic -------------------------------------


def part5(fit, val) -> None:
    print("\n5. The seller as a category (fit orders before March 2018, validation March-May)")
    y, yv = fit["late"].to_numpy(), val["late"].to_numpy()
    print(
        f"   {fit['seller_id'].nunique():,} sellers in the fit orders; "
        f"{(~val['seller_id'].isin(fit['seller_id'])).mean():.1%} of validation orders have a "
        f"seller never seen in the fit orders"
    )
    base = FEATURES
    lgb = {
        "n_estimators": 300,
        "num_leaves": 15,
        "learning_rate": 0.05,
        "n_jobs": THREADS,
        "verbose": -1,
        "min_child_samples": 200,
    }

    def report(name, train_p, val_p):
        print(
            f"   {name:<58} fit AUC {roc_auc_by_ranks(y, train_p):.4f}   "
            f"validation AUC {roc_auc_by_ranks(yv, val_p):.4f}",
            flush=True,
        )

    # (a) the three inputs only
    m = lightgbm.LGBMClassifier(**lgb).fit(fit[base], y)
    report("LightGBM, 3 inputs", m.predict_proba(fit[base])[:, 1], m.predict_proba(val[base])[:, 1])
    # (b) naive target statistic: share late of the seller over ALL fit orders, own row included
    share = fit.groupby("seller_id")["late"].mean()
    count = fit.groupby("seller_id")["late"].size()
    prior = y.mean()
    smooth = (share * count + 20 * prior) / (count + 20)
    f_naive = fit[base].assign(seller_share=fit["seller_id"].map(smooth).to_numpy())
    v_naive = val[base].assign(seller_share=val["seller_id"].map(smooth).fillna(prior).to_numpy())
    m = lightgbm.LGBMClassifier(**lgb).fit(f_naive, y)
    report(
        "LightGBM + naive share late of the seller (same rows)",
        m.predict_proba(f_naive)[:, 1],
        m.predict_proba(v_naive)[:, 1],
    )
    # (c) CatBoost with seller_id as a category: ordered target statistics
    cat_cols = base + ["seller_id"]
    for boosting_type in ("Plain", "Ordered"):
        m = catboost.CatBoostClassifier(
            iterations=300,
            depth=4,
            learning_rate=0.05,
            thread_count=THREADS,
            random_seed=0,
            allow_writing_files=False,
            verbose=0,
            boost_from_average=True,
            cat_features=["seller_id"],
            boosting_type=boosting_type,
        ).fit(fit[cat_cols].astype({"seller_id": str}), y)
        report(
            f"CatBoost + seller_id as a category ({boosting_type} boosting)",
            m.predict_proba(fit[cat_cols].astype({"seller_id": str}))[:, 1],
            m.predict_proba(val[cat_cols].astype({"seller_id": str}))[:, 1],
        )
    # (d) LightGBM with seller_id as its own categorical column
    f_cat = fit[base].assign(seller=fit["seller_id"].astype("category"))
    known = f_cat["seller"].cat.categories
    v_cat = val[base].assign(  # a seller never seen in the fit orders becomes missing (NaN)
        seller=pd.Categorical(val["seller_id"].where(val["seller_id"].isin(known)), known)
    )
    m = lightgbm.LGBMClassifier(**lgb).fit(f_cat, y)
    report(
        "LightGBM + seller_id as categorical_feature",
        m.predict_proba(f_cat)[:, 1],
        m.predict_proba(v_cat)[:, 1],
    )
    # (e) the time-respecting history of richer_inputs.py
    cols = base + ["seller_late_rate", "seller_orders"]
    m = lightgbm.LGBMClassifier(**lgb).fit(fit[cols], y)
    report(
        "LightGBM + seller's history before each purchase",
        m.predict_proba(fit[cols])[:, 1],
        m.predict_proba(val[cols])[:, 1],
    )


# --- 6. Missing values --------------------------------------------------------------------------


def part6() -> None:
    print("\n6. Missing values: 2,000 made-up orders; distance 1-1,000 km, late if over 500 km;")
    print("   200 more orders with NO distance, all late. 50 trees of depth 2, rate 0.3")
    rng = np.random.default_rng(0)
    d = rng.uniform(1, 1000, 2000)
    X = np.concatenate([d, np.full(200, np.nan)]).reshape(-1, 1)
    y = np.concatenate([(d > 500).astype(int), np.ones(200, dtype=int)])
    ask = np.array([[np.nan], [100.0], [900.0]])
    models = {
        "XGBoost": xgboost.XGBClassifier(n_estimators=50, max_depth=2, learning_rate=0.3, n_jobs=1),
        "LightGBM": lightgbm.LGBMClassifier(
            n_estimators=50, num_leaves=4, learning_rate=0.3, n_jobs=1, verbose=-1
        ),
        "CatBoost (nan_mode Min, default)": catboost.CatBoostClassifier(
            iterations=50,
            depth=2,
            learning_rate=0.3,
            thread_count=1,
            verbose=0,
            allow_writing_files=False,
        ),
        "CatBoost (nan_mode Max)": catboost.CatBoostClassifier(
            iterations=50,
            depth=2,
            learning_rate=0.3,
            thread_count=1,
            verbose=0,
            allow_writing_files=False,
            nan_mode="Max",
        ),
    }
    for name, model in models.items():
        p = model.fit(X, y).predict_proba(ask)[:, 1]
        print(
            f"   {name:<34} chance of late: no distance {p[0]:.3f}, 100 km {p[1]:.3f}, "
            f"900 km {p[2]:.3f}"
        )
    first = models["XGBoost"].get_booster().get_dump()[0].strip().split("\n")[0]
    print(f"   XGBoost's first question: {first.strip()}  (missing = the branch it learned)")
    tree = models["LightGBM"].booster_.dump_model()["tree_info"][0]["tree_structure"]
    print(
        f"   LightGBM's first question: threshold {tree['threshold']:.1f}, "
        f"missing_type {tree['missing_type']}, default_left {tree['default_left']}"
    )


def main() -> None:
    part1()
    orders = add_richer_inputs(load_examples())  # two queries; only reads
    fit, val = blocks(orders, str(VALIDATION_START.date()), "2018-06-01")
    print(f"\n   fit orders {len(fit):,}, validation orders {len(val):,}")
    part2(fit)
    part3(fit, val)
    part4(fit, val)
    part5(fit, val)
    part6()


if __name__ == "__main__":
    main()
