"""Average, blend and stack the five base models on the rolling backtest, and see what a
stack built the wrong way reports about itself.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/152-stacking-and-blending/combine.py

It takes about three minutes on our server (most of it the leaky version of part 4, which
trains 100 extra models, and the bootstrap of part 5). It reads the shop's database (only
reads), uses no graphics card and never opens the exam: exam.py does that, once.

What the script does:
    1. Loads the orders and makes the forward predictions of the five base models on five
       blocks: March to May 2017 (an inner block only) and the four test blocks of the
       backtest. Each block is predicted by models trained on every order before it.
    2. For each of the four folds (test block = one block of the backtest), combines the
       base models in these ways, using only what was known before the test block:
         a. the mean of the chances of all five, and the mean of their ranks;
         b. the mean of the ranks of two models: the course model with LightGBM, and the
            course model with XGBoost rich (the pair with the least alike ranks, from
            diversity.py);
         c. blending: weights for a mean of ranks, chosen on the holdout = the block right
            before the test block (predicted by models trained before the holdout), from a
            grid of steps of 0.1, by the best AUC there;
         d. stacking: a logistic regression (the meta-model) trained on the forward
            predictions of up to three blocks before the test block (time-ordered
            out-of-fold predictions), then applied to the base models' forward predictions
            on the test block; once with the five base models, once with promised_days as a
            sixth column.
    3. The table of the backtest: AUC of each fold, mean AUC, Leo's list (fair) and, for the
       outputs that are chances, the ECE; the blend weights and the meta-model's weights.
    4. Leakage on purpose: the same stack (weights >= 0), with the meta-model's training rows predicted
         - in-sample: by the base models trained on ALL the fold's orders, rows included;
         - by a random 5-fold split of the fold's orders (scikit-learn's KFold, shuffled):
           every row is predicted by models that learned from the orders AFTER it too.
       For each way: the AUC the base models and the meta-model show on the meta-model's
       own training rows (what the stack "reports"), and the AUC on the test block.
    5. The spring (fold 4, March to May 2018) with paired bootstrap ranges against the
       course model: which combinations really gain there.
    6. The cost: how long the base models, the meta-model and the whole stack take to train
       on the 57,317 orders before March 2018 and to score 20,550; medians of 3 runs, the
       threads said for each.

Words used below: see stack.py (forward prediction, out-of-fold, meta-model, blending, rank,
logit) and common.py of 147 (AUC, Leo's list, fair count, ECE).
"""

import statistics
import sys
import time
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so that `import stack` works
sys.path.insert(0, str(HERE.parent / "147-xgboost-lightgbm-and-catboost"))  # and `import common`

from common import paired_ranges, scores
from stack import (
    BACKTEST_BLOCKS,
    BASE_NAMES,
    FOLDS,
    SEED,
    THREADS,
    MetaModel,
    before,
    choose_blend_weights,
    fit_predict_many,
    forward_predictions,
    in_block,
    inner_blocks_of,
    labels_of,
    load_orders,
    mean_of_chances,
    mean_of_ranks,
)

from scratch.metrics.roc import roc_auc_by_ranks

LR, LGBM, XGB = "logistic (course)", "LightGBM", "XGBoost rich"


def block_auc(frames: list, p: np.ndarray) -> float:
    """The mean of the AUCs inside each block (the rows of `frames`, in order, then `p`).

    Scoring each block on its own and averaging keeps blocks with different shares of late
    orders (and models trained on different amounts of data) from being mixed in one AUC.
    """
    aucs, start = [], 0
    for frame in frames:
        part = p[start : start + len(frame)]
        aucs.append(roc_auc_by_ranks(labels_of(frame), part))
        start += len(frame)
    return float(np.mean(aucs))


def combine_fold(orders, preds, test_block, block_list=BACKTEST_BLOCKS) -> dict:
    """Every combination of part 2 for one fold: {name: (chances or scores, extra info)}.

    block_list is the list of blocks in time order that holds test_block and the blocks
    before it (exam.py passes the backtest blocks plus the exam).
    """
    y_test = labels_of(in_block(orders, test_block))
    test = [preds[(n, test_block)] for n in BASE_NAMES]
    out = {n: (p, None) for n, p in zip(BASE_NAMES, test)}

    # a. and b. plain averages: nothing is learned, nothing can leak
    out["mean of chances, all five"] = (mean_of_chances(test), None)
    out["mean of ranks, all five"] = (mean_of_ranks(test), None)
    pick = {n: preds[(n, test_block)] for n in (LR, LGBM, XGB)}
    out["mean of ranks, LR + LightGBM"] = (mean_of_ranks([pick[LR], pick[LGBM]]), None)
    out["mean of ranks, LR + XGBoost rich"] = (mean_of_ranks([pick[LR], pick[XGB]]), None)

    # c. blending: weights chosen on the holdout, the block right before the test block
    inner = inner_blocks_of(test_block, block_list)
    holdout = inner[-1]
    y_hold = labels_of(in_block(orders, holdout))
    hold = [preds[(n, holdout)] for n in BASE_NAMES]
    weights, hold_auc = choose_blend_weights(hold, y_hold, roc_auc_by_ranks)
    out["blend (weights on the holdout)"] = (
        mean_of_ranks(test, weights),
        {"weights": weights, "holdout auc": hold_auc},
    )

    # d. stacking on time-ordered out-of-fold predictions (up to three blocks before)
    meta_rows = [in_block(orders, b) for b in inner]
    y_meta = np.concatenate([labels_of(r) for r in meta_rows])
    oof = [np.concatenate([preds[(n, b)] for b in inner]) for n in BASE_NAMES]
    raw_meta = np.concatenate([r["promised_days"].to_numpy(float) for r in meta_rows])
    raw_test = in_block(orders, test_block)["promised_days"].to_numpy(float)
    free = MetaModel(positive=False).fit(oof, y_meta)
    out["stack, free weights"] = (free.predict(test), {"weights": free.weights})
    meta = MetaModel().fit(oof, y_meta)
    out["stack, weights >= 0"] = (
        meta.predict(test),
        {"weights": meta.weights, "self auc": block_auc(meta_rows, meta.predict(oof))},
    )
    meta_raw = MetaModel(with_raw=True).fit(oof, y_meta, raw_meta)
    out["stack >= 0 + promised_days"] = (
        meta_raw.predict(test, raw_test),
        {"weights": meta_raw.weights},
    )
    out["_y"] = (y_test, None)
    return out


def leaky_oof(orders, test_block) -> dict:
    """The meta-model's training rows predicted in two leaky ways (part 4).

    Out: {"in-sample": [chances per base model], "random 5-fold": [...]}, for the rows of the
    same inner blocks the honest stack learns from, in the same order.
    """
    train = before(orders, test_block[0])
    inner = inner_blocks_of(test_block, BACKTEST_BLOCKS)
    rows = np.concatenate([in_block(orders, b).index.to_numpy() for b in inner])
    meta_rows = orders.loc[rows]
    result = {"in-sample": [], "random 5-fold": []}
    for name in BASE_NAMES:
        # in-sample: the model trained on every order of the fold predicts rows it learned from
        result["in-sample"].append(fit_predict_many(name, train, [meta_rows])[0])
        # random 5-fold: shuffle the fold's orders, train on 4/5, predict the other 1/5
        oof = np.empty(len(train))
        splitter = KFold(n_splits=5, shuffle=True, random_state=SEED)
        for fit_idx, out_idx in splitter.split(train):
            fit_part, out_part = train.iloc[fit_idx], train.iloc[out_idx]
            oof[out_idx] = fit_predict_many(name, fit_part, [out_part])[0]
        position = train.index.get_indexer(rows)  # where the meta rows sit in `train`
        result["random 5-fold"].append(oof[position])
    return result


def show_row(name: str, per_fold: list[dict], width: int = 34) -> None:
    """One row of the backtest table: AUC of the folds, mean AUC, Leo (fair), ECE."""
    aucs = "  ".join(f"{s['auc']:.4f}" for s in per_fold)
    leo = np.mean([s["leo"] for s in per_fold])
    is_chance = "ranks" not in name and "blend" not in name
    ece = f"ECE {np.mean([s['ece'] for s in per_fold]):.4f}" if is_chance else "(ranks: no ECE)"
    print(
        f"   {name:<{width}} {aucs}   mean {np.mean([s['auc'] for s in per_fold]):.4f}"
        f"  Leo {leo:6.1f}  {ece}",
        flush=True,
    )


def median_seconds(function, repeats: int = 3) -> float:
    """Run function() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        function()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def main() -> None:
    print("1. The orders and the forward predictions (5 base models x 5 blocks)")
    orders = load_orders()
    preds = forward_predictions(orders, BACKTEST_BLOCKS)

    print("\n2-3. The backtest of the combinations (folds 1-4, test = the block)")
    results = [combine_fold(orders, preds, block) for block in FOLDS]
    names = [n for n in results[0] if not n.startswith("_")]
    per_name = {n: [] for n in names}
    for fold in results:
        y = fold["_y"][0]
        for n in names:
            per_name[n].append(scores(y, fold[n][0]))
    print(f"   {'model or combination':<34} {'AUC of folds 1-4':<34}   means over the folds")
    for n in names:
        show_row(n, per_name[n])
    short = ["LR", "LR+slack", "LGBM", "forest", "XGB rich"]
    print("\n   blend weights chosen on each holdout (" + ", ".join(short) + ")")
    for k, fold in enumerate(results):
        info = fold["blend (weights on the holdout)"][1]
        w = " ".join(f"{v:.1f}" for v in info["weights"])
        print(f"   fold {k + 1}: {w}   (AUC on the holdout {info['holdout auc']:.4f})")
    print("\n   meta-model weights on the scaled logits (LR, LR+slack, LGBM, forest, XGB rich)")
    for k, fold in enumerate(results):
        for n in ("stack, free weights", "stack, weights >= 0", "stack >= 0 + promised_days"):
            w = " ".join(f"{v:+.3f}" for v in fold[n][1]["weights"])
            print(f"   fold {k + 1} {n:<28} {w}")

    # our meta-model without limits must give scikit-learn's weights (same objective)
    inner = inner_blocks_of(FOLDS[3], BACKTEST_BLOCKS)
    y_meta = np.concatenate([labels_of(in_block(orders, b)) for b in inner])
    oof = [np.concatenate([preds[(n, b)] for b in inner]) for n in BASE_NAMES]
    ours = MetaModel(positive=False).fit(oof, y_meta)
    theirs = LogisticRegression(max_iter=1000).fit(
        ours.scale.transform(ours._table(oof, None)), y_meta
    )
    gap = np.max(np.abs(ours.weights - theirs.coef_[0]))
    print("\n   check, fold 4: our free meta-model vs scikit-learn's LogisticRegression():")
    print(f"   largest difference between their weights {gap:.1e}")

    print("\n4. Leakage on purpose: how the meta-model's training rows were predicted")
    print("   (AUCs are means over the inner blocks and over the four folds)")
    print(
        f"   {'way':<22} {'AUC of each base model on the meta rows':<44}"
        f" {'meta, own rows':>14} {'meta, test':>11}"
    )
    print(f"   {'':<22} {'LR  LR+slack  LGBM  forest  XGB rich':<44}")
    honest = ([], [], [])
    leaks = {"in-sample": ([], [], []), "random 5-fold": ([], [], [])}
    for k, block in enumerate(FOLDS):
        inner = inner_blocks_of(block, BACKTEST_BLOCKS)
        meta_rows = [in_block(orders, b) for b in inner]
        y_meta = np.concatenate([labels_of(r) for r in meta_rows])
        oof = [np.concatenate([preds[(n, b)] for b in inner]) for n in BASE_NAMES]
        test = [preds[(n, block)] for n in BASE_NAMES]
        y_test = results[k]["_y"][0]
        honest[0].append([block_auc(meta_rows, p) for p in oof])
        honest[1].append(results[k]["stack, weights >= 0"][1]["self auc"])
        honest[2].append(per_name["stack, weights >= 0"][k]["auc"])
        for way, base_preds in leaky_oof(orders, block).items():
            meta = MetaModel().fit(base_preds, y_meta)  # the same meta-model, weights >= 0
            leaks[way][0].append([block_auc(meta_rows, p) for p in base_preds])
            leaks[way][1].append(block_auc(meta_rows, meta.predict(base_preds)))
            leaks[way][2].append(roc_auc_by_ranks(y_test, meta.predict(test)))
            print(
                f"   fold {k + 1} {way:<15} meta weights "
                + " ".join(f"{v:+.3f}" for v in meta.weights),
                flush=True,
            )

    def line(way, base, own, test):
        b = "  ".join(f"{v:.4f}" for v in np.mean(base, axis=0))
        print(f"   {way:<22} {b:<44} {np.mean(own):>14.4f} {np.mean(test):>11.4f}")

    line("time-ordered (honest)", *honest)
    for way, (base, own, test) in leaks.items():
        line(way, base, own, test)
    print("   per fold, meta on the test block:")
    print("   time-ordered  " + "  ".join(f"{v:.4f}" for v in honest[2]))
    for way, (_, _, test) in leaks.items():
        print(f"   {way:<13} " + "  ".join(f"{v:.4f}" for v in test))

    print("\n5. The spring (fold 4, March to May 2018): paired bootstrap against the course model")
    print("   (1,000 paired draws of the 20,550 orders, seed 0; 95% ranges)")
    spring = results[3]
    y = spring["_y"][0]
    base = spring[LR][0]
    for n in names[1:]:
        r = paired_ranges(y, base, spring[n][0])
        d_auc = per_name[n][3]["auc"] - per_name[LR][3]["auc"]
        d_leo = per_name[n][3]["leo"] - per_name[LR][3]["leo"]
        print(
            f"   {n:<34} AUC {d_auc:+.4f} ({r['auc'][0]:+.4f} to {r['auc'][1]:+.4f})"
            f"   Leo {d_leo:+6.1f} ({r['leo'][0]:+6.1f} to {r['leo'][1]:+6.1f})",
            flush=True,
        )

    print("\n6. The cost: train on the 57,317 orders before March 2018, score 20,550 (Mar-May)")
    print(f"   medians of 3 runs; LightGBM and XGBoost n_jobs={THREADS}, our forest {THREADS}")
    print("   processes, the logistic regressions one thread (OPENBLAS_NUM_THREADS=1)")
    block = FOLDS[3]
    train, test = before(orders, block[0]), in_block(orders, block)
    total = 0.0
    for name in BASE_NAMES:
        seconds = median_seconds(lambda name=name: fit_predict_many(name, train, [test]))
        total += seconds
        print(f"   {name:<20} train once and score: {seconds:7.3f} s")
    print(f"   all five base models once: {total:.3f} s")
    inner = inner_blocks_of(block, BACKTEST_BLOCKS)
    y_meta = np.concatenate([labels_of(in_block(orders, b)) for b in inner])
    oof = [np.concatenate([preds[(n, b)] for b in inner]) for n in BASE_NAMES]
    test_preds = [preds[(n, block)] for n in BASE_NAMES]
    fit_s = median_seconds(lambda: MetaModel().fit(oof, y_meta))  # weights >= 0
    meta = MetaModel().fit(oof, y_meta)
    pred_s = median_seconds(lambda: meta.predict(test_preds))
    print(
        f"   meta-model: train {fit_s * 1000:.1f} ms on {len(y_meta):,} rows, score {pred_s * 1000:.1f} ms"
    )
    print(
        f"   a stack with {len(inner)} inner blocks trains every base model {len(inner) + 1} times"
        f" (once per inner block and once on all orders): about {total * (len(inner) + 1):.0f} s"
    )


if __name__ == "__main__":
    main()
