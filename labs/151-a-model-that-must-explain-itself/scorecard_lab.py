"""A credit model built twice: a black box and a scorecard a person can read, and what the
clarity costs. The main script of the lab 'A model that must explain itself'.

Run (from the project folder, ~/orbit), after downloading the loans once (the command is at the
top of credit_data.py):

    OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/scorecard_lab.py

It takes about two minutes. No database, no graphics card. LightGBM uses 8 threads (THREADS in
models.py); OPENBLAS_NUM_THREADS=1 keeps NumPy's matrix library on one thread. Every random step
has a fixed seed, so two runs print the same numbers, except the timings of part 7.

What the script does:
    1. The data: how many clients, how many bad, the three parts (train, validation, exam).
    2. Bands, weight of evidence (WoE) and information value (IV) of the six readable inputs,
       learned on the training clients, with a worked example of one band.
    3. The scorecard: the logistic regression on the WoE, the input it drops, the scaling of the
       points (600 at odds 50:1, 20 points to double the odds), the points table, and one client
       scored by hand.
    4. A ladder of clarity on the validation clients, from the black box to the scorecard, each
       step giving up one thing: raw columns, interactions, shapes that go up and down, fine
       steps. And the cost of each monotone promise, one at a time.
    5. The cut-off, a business choice: the profit of every cut-off on validation with the
       prices of models.py, the best cut-off of each model, and the scorecard's strategy table.
    6. The exam, once: AUC and Gini with 95% bootstrap ranges, the paired difference from the
       black box, calibration, and approval rate, bad rate and profit at the cut-offs chosen
       on validation.
    7. Timings: training and scoring, medians of 3 runs, threads said.
    8. Watching the model later: the population stability index (PSI) of the score.

Words used below:
    good, bad      a client who paid (0) or defaulted (1) in October 2005
    band           a range of one input; WoE = ln(share of goods ÷ share of bads) of a band
    IV             information value: Σ (share of goods − share of bads) × WoE over the bands
    scorecard      a table of points per band; the score is the sum of the points
    black box      LightGBM on the 19 raw columns, hundreds of trees nobody can read
    monotone       a model whose risk only moves one way as an input grows
    stump          a tree with one question: a sum of stumps adds one step function per input
    AUC, Gini      ranking quality; Gini = 2 × AUC − 1
    ECE, Brier     calibration: the gaps between promised and real shares of bad; mean (p − y)²
    cut-off        approve when the chance of bad is below it (for the card: score at or above)
    PSI            population stability index: how far today's spread of scores moved from
                   the spread the model was built on
"""

import statistics
import sys
import time
from pathlib import Path

import lightgbm
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that the lab's files import

from credit_data import DATA_FILE, DIRECTION, INPUTS, LABEL, MEANING, RAW_INPUTS, group_columns
from scorecard import FACTOR, OFFSET, PDO

from models import (
    BREAK_EVEN,
    GAIN,
    GRID,
    LOSS,
    THREADS,
    best_cutoff,
    black_box,
    bootstrap_aucs,
    fit_scorecard,
    interval,
    monotone_lightgbm,
    new_lightgbm,
    prepare,
    profit,
    scores,
    tune_lightgbm,
)

pd.set_option("display.width", 200)


def iv_strength(iv: float) -> str:
    """A common rule of thumb for IV (Siddiqi, Credit Risk Scorecards)."""
    if iv < 0.02:
        return "not useful"
    if iv < 0.1:
        return "weak"
    if iv < 0.3:
        return "medium"
    return "strong"


def median_seconds(run, repeats: int = 3) -> float:
    """Run `run()` `repeats` times and give the median of the wall-clock seconds."""
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        run()
        times.append(time.perf_counter() - start)
    return statistics.median(times)


def main() -> None:
    train, validation, exam = prepare()
    y_tr, y_va, y_ex = train[LABEL], validation[LABEL], exam[LABEL]

    # --- 1. The data ------------------------------------------------------------------------
    print("1. The data")
    n = len(train) + len(validation) + len(exam)
    bad = int(y_tr.sum() + y_va.sum() + y_ex.sum())
    print(f"   file {DATA_FILE.name}: {DATA_FILE.stat().st_size:,} bytes")
    print(
        f"   {n:,} clients, {bad:,} bad ({bad / n:.2%}), {len(RAW_INPUTS)} raw columns about credit use"
    )
    for name, part in [("train", train), ("validation", validation), ("exam", exam)]:
        print(f"   {name:<10} {len(part):>6,} clients, {part[LABEL].mean():.2%} bad")
    groups = group_columns(pd.concat([train, validation, exam]))
    for column in groups:
        shares = groups[column].value_counts(normalize=True)
        print(f"   {column:<8}", ", ".join(f"{k} {v:.1%}" for k, v in shares.items()))

    # --- 2. Bands, WoE and IV ---------------------------------------------------------------
    print("\n2. Bands, weight of evidence and information value (training clients)")
    card, dropped = fit_scorecard(train)
    from scorecard import make_bands  # the bands of every input, also the dropped one

    all_bands = {c: make_bands(c, train[c], y_tr, DIRECTION[c]) for c in INPUTS}
    for c in sorted(all_bands, key=lambda c: -all_bands[c].iv):
        b = all_bands[c]
        print(
            f"   {c:<12} IV {b.iv:.3f} ({iv_strength(b.iv)}), {len(b.labels)} bands: {MEANING[c]}"
        )
    b = all_bands["delay_now"]
    g_share = b.goods / b.goods.sum()
    b_share = b.bads / b.bads.sum()
    print("   worked example, delay_now = 0 (not late on the latest bill):")
    print(
        f"     goods {b.goods[0]:,.0f} of {b.goods.sum():,.0f} = {g_share[0]:.4f};"
        f" bads {b.bads[0]:,.0f} of {b.bads.sum():,.0f} = {b_share[0]:.4f};"
        f" WoE ln({g_share[0]:.4f} / {b_share[0]:.4f}) = {np.log(g_share[0] / b_share[0]):.4f}"
        f" (with 0.5 added to every count: {b.woe[0]:.4f})"
    )
    terms = (g_share - b_share) * np.log(g_share / b_share)
    print(
        "     IV terms per band:",
        " + ".join(f"{t:.4f}" for t in terms),
        f"= {terms.sum():.4f}",
    )

    # --- 3. The scorecard -------------------------------------------------------------------
    print("\n3. The scorecard")
    print(f"   dropped (weight with the wrong sign): {dropped}")
    for c in dropped:
        if c in all_bands:
            print(
                f"     {c}: bands {', '.join(all_bands[c].labels)}; bad rates",
                " ".join(f"{r:.3f}" for r in all_bands[c].bad_rate()),
            )
    print(
        f"   intercept {card.intercept:+.4f}; weights",
        ", ".join(f"{c} {w:+.4f}" for c, w in card.coef.items()),
    )
    print(
        f"   factor = PDO / ln 2 = {PDO} / {np.log(2):.4f} = {FACTOR:.4f}; offset = 600 - factor x ln 50 = {OFFSET:.3f}"
    )
    table = card.table()
    print(
        table.to_string(
            index=False, formatters={"bad rate": "{:.3f}".format, "WoE": "{:+.3f}".format}
        )
    )
    s_tr = card.score(train)
    print(f"   training scores: min {s_tr.min()}, median {np.median(s_tr):.0f}, max {s_tr.max()}")
    # one client scored by hand: the first validation client who was late on the latest bill
    who = validation.index[validation["delay_now"] >= 2][0]
    client = validation.loc[[who]]
    pts = card.points_of(client).iloc[0]
    print("   one validation client by hand:")
    for c in card.bands:
        band = card.bands[c].labels[card.bands[c].assign(client[c])[0]]
        print(f"     {c:<12} = {client[c].iloc[0]:>10.4g}  band {band:<24} {pts[c]:>4} points")
    score = int(pts.sum())
    odds = np.exp((score - OFFSET) / FACTOR)
    print(
        f"     score {score}; odds of good e^(({score} - {OFFSET:.3f}) / {FACTOR:.4f}) = {odds:.3f}; chance of bad 1 / (1 + {odds:.3f}) = {1 / (1 + odds):.4f}; really bad: {int(client[LABEL].iloc[0])}"
    )

    # --- 4. The ladder of clarity on validation ---------------------------------------------
    print("\n4. A ladder of clarity (validation clients; every LightGBM tuned on validation)")
    box = black_box(train, validation)
    print("   black box, the 12 settings tried:")
    print(
        "  ",
        box.tries.to_string(index=False, formatters={"AUC": "{:.4f}".format}).replace(
            "\n", "\n   "
        ),
    )
    free6 = tune_lightgbm(train, validation, INPUTS)
    stumps_grid = [(2, 20), (2, 100), (2, 400)]
    stumps = tune_lightgbm(train, validation, INPUTS, grid=stumps_grid, n_trees=10_000)
    stumps_mono = tune_lightgbm(
        train, validation, INPUTS, [DIRECTION[c] for c in INPUTS], grid=stumps_grid, n_trees=10_000
    )
    mono = monotone_lightgbm(train, validation)
    ladder = [
        ("black box: 19 raw columns", box),
        ("the six readable inputs", free6),
        ("six inputs, additive (stumps)", stumps),
        ("six inputs, additive, monotone", stumps_mono),
        ("monotone LightGBM (six inputs)", mono),
    ]
    p_card_va = card.probability_bad(validation)
    for name, m in ladder:
        auc = scores(y_va, m.probability_bad(validation))["AUC"]
        print(f"   {name:<34} AUC {auc:.4f}  ({m.leaves} leaves, brake {m.brake}, {m.trees} trees)")
    print(
        f"   {'scorecard (bands, points)':<34} AUC {scores(y_va, p_card_va)['AUC']:.4f}  ({len(card.bands)} inputs, {len(table)} bands)"
    )
    print(
        "   the cost of each monotone promise (monotone LightGBM's setting, one constraint freed / alone):"
    )
    base = [DIRECTION[c] for c in INPUTS]
    for i, c in enumerate(INPUTS):
        freed = list(base)
        freed[i] = 0
        only = [0] * len(INPUTS)
        only[i] = base[i]
        a = tune_lightgbm(train, validation, INPUTS, freed, grid=[(mono.leaves, mono.brake)])
        o = tune_lightgbm(train, validation, INPUTS, only, grid=[(mono.leaves, mono.brake)])
        print(
            f"     {c:<12} freed: AUC {scores(y_va, a.probability_bad(validation))['AUC']:.4f}"
            f"   the only constraint: {scores(y_va, o.probability_bad(validation))['AUC']:.4f}"
        )
    # LightGBM's monotone_constraints_method: "basic" (the default) over-constrains the trees,
    # "intermediate" and "advanced" constrain less and train a little slower (its documentation)
    print(
        "   monotone LightGBM with LightGBM's three ways of keeping the promise (best of the 12 settings):"
    )
    for method in ["basic", "intermediate", "advanced"]:
        best_auc = 0.0
        for leaves, brake in GRID:
            m = new_lightgbm(leaves, brake, base)
            m.set_params(monotone_constraints_method=method)
            m.fit(
                train[INPUTS],
                y_tr,
                eval_X=validation[INPUTS],
                eval_y=y_va,
                eval_metric="auc",
                callbacks=[lightgbm.early_stopping(200, verbose=False)],
            )
            best_auc = max(best_auc, scores(y_va, m.predict_proba(validation[INPUTS])[:, 1])["AUC"])
        print(f"     monotone_constraints_method={method:<13} AUC {best_auc:.4f}")
    print("   share of bad by utilization (training, ten groups of equal size):")
    groups_u = pd.qcut(train["utilization"], 10)
    shares = train.groupby(groups_u, observed=True)[LABEL].mean()
    print("    ", " ".join(f"{r:.3f}" for r in shares))

    # --- 5. The cut-off ---------------------------------------------------------------------
    print(
        f"\n5. The cut-off (prices: a repaid loan earns {GAIN:g}, a bad loan loses {LOSS:g}; break-even chance {BREAK_EVEN:.2f})"
    )
    main_models = {
        "black box": box.probability_bad,
        "monotone LightGBM": mono.probability_bad,
        "scorecard": card.probability_bad,
    }
    cutoffs = {}
    for name, predict in main_models.items():
        p_va = predict(validation)
        cutoffs[name] = best_cutoff(p_va, y_va)
        r = profit(p_va, y_va, cutoffs[name])
        at_break_even = profit(p_va, y_va, BREAK_EVEN)
        print(
            f"   {name:<18} best cut-off p < {cutoffs[name]:.4f}: approve {r['approval']:.1%}, bad rate {r['bad_rate']:.2%},"
            f" profit {r['profit']:.4f} per applicant | at p < 0.20: approve {at_break_even['approval']:.1%}, profit {at_break_even['profit']:.4f}"
        )
    s_va = card.score(validation)
    # approve "chance below the cut-off" = the scores above it: the lowest approved score
    card_cut = int(s_va[p_card_va < cutoffs["scorecard"]].min())
    print(f"   the scorecard's cut-off in points: approve at {card_cut} points or more")
    print("   strategy table of the scorecard (validation): approve at this score or more")
    for cut in range(card_cut - 30, card_cut + 31, 10):
        approved = s_va >= cut
        bad_rate = y_va[approved].mean() if approved.any() else float("nan")
        money = (
            GAIN * ((approved) & (y_va == 0)).sum() - LOSS * ((approved) & (y_va == 1)).sum()
        ) / len(y_va)
        print(
            f"     {cut} points: approve {approved.mean():6.1%}, bad rate {bad_rate:6.2%}, profit {money:.4f}"
        )

    # --- 6. The exam, once ------------------------------------------------------------------
    print("\n6. The exam, once (6,000 clients; bootstrap 1,000 draws, seed 0)")
    p_ex = {name: predict(exam) for name, predict in main_models.items()}
    p_ex_ladder = {
        "six readable inputs": free6.probability_bad(exam),
        "six, additive": stumps.probability_bad(exam),
        "six, additive, monotone": stumps_mono.probability_bad(exam),
    }
    draws = bootstrap_aucs(y_ex, {**p_ex, **p_ex_ladder})
    for name, p in {**p_ex, **p_ex_ladder}.items():
        s = scores(y_ex, p)
        low, high = interval(draws[name])
        line = f"   {name:<24} AUC {s['AUC']:.4f} ({low:.4f} to {high:.4f})  Gini {s['Gini']:.4f}"
        if name != "black box":
            d_low, d_high = interval(draws[name] - draws["black box"])
            line += f"  minus black box {s['AUC'] - scores(y_ex, p_ex['black box'])['AUC']:+.4f} ({d_low:+.4f} to {d_high:+.4f})"
        print(line)
    gap = scores(y_ex, p_ex["monotone LightGBM"])["AUC"] - scores(y_ex, p_ex["scorecard"])["AUC"]
    low, high = interval(draws["monotone LightGBM"] - draws["scorecard"])
    print(f"   monotone LightGBM minus scorecard: {gap:+.4f} ({low:+.4f} to {high:+.4f})")
    print(f"   calibration (true share of bad {y_ex.mean():.4f}):")
    for name, p in p_ex.items():
        s = scores(y_ex, p)
        print(
            f"     {name:<18} mean chance {s['mean p']:.4f}  ECE {s['ECE']:.4f}  Brier {s['Brier']:.4f}"
        )
    print("   at the cut-offs chosen on validation:")
    for name, p in p_ex.items():
        r = profit(p, y_ex, cutoffs[name])
        print(
            f"     {name:<18} approve {r['approval']:.1%}, bad rate {r['bad_rate']:.2%}, profit {r['profit']:.4f} per applicant"
        )
    share = profit(p_ex["scorecard"], y_ex, cutoffs["scorecard"])["approval"]
    print(
        f"   at the same approval rate as the scorecard ({share:.1%}): the least risky clients of each model"
    )
    for name, p in p_ex.items():
        k = round(share * len(p))
        chosen = np.argsort(p, kind="stable")[:k]
        bad_rate = y_ex.to_numpy()[chosen].mean()
        money = (
            GAIN * (k - y_ex.to_numpy()[chosen].sum()) - LOSS * y_ex.to_numpy()[chosen].sum()
        ) / len(p)
        print(f"     {name:<18} bad rate {bad_rate:.2%}, profit {money:.4f}")

    # --- 7. Timings -------------------------------------------------------------------------
    print(
        f"\n7. Timings (train on 18,000 clients, score 6,000; medians of 3; LightGBM {THREADS} threads)"
    )
    fit_card = median_seconds(lambda: fit_scorecard(train))
    fixed_box = new_lightgbm(box.leaves, box.brake, n_trees=box.trees)
    fit_box = median_seconds(lambda: fixed_box.fit(train[box.inputs], y_tr))
    fixed_mono = new_lightgbm(
        mono.leaves, mono.brake, [DIRECTION[c] for c in INPUTS], n_trees=mono.trees
    )
    fit_mono = median_seconds(lambda: fixed_mono.fit(train[INPUTS], y_tr))
    print(
        f"   scorecard          fit {fit_card * 1000:7.1f} ms   score {median_seconds(lambda: card.score(exam)) * 1000:6.1f} ms"
    )
    print(
        f"   black box          fit {fit_box * 1000:7.1f} ms   score {median_seconds(lambda: fixed_box.predict_proba(exam[box.inputs])) * 1000:6.1f} ms  ({box.trees} trees of {box.leaves} leaves)"
    )
    print(
        f"   monotone LightGBM  fit {fit_mono * 1000:7.1f} ms   score {median_seconds(lambda: fixed_mono.predict_proba(exam[INPUTS])) * 1000:6.1f} ms  ({mono.trees} trees of {mono.leaves} leaves)"
    )

    # --- 8. PSI -----------------------------------------------------------------------------
    print("\n8. Population stability index of the score (ten bands of training scores)")
    edges = np.unique(np.quantile(s_tr, np.linspace(0.1, 0.9, 9)))

    def psi(expected_scores, actual_scores) -> tuple[float, np.ndarray, np.ndarray]:
        """PSI = Σ (actual share − expected share) × ln(actual share ÷ expected share), per band."""
        e = np.bincount(
            np.searchsorted(edges, expected_scores, side="right"), minlength=len(edges) + 1
        )
        a = np.bincount(
            np.searchsorted(edges, actual_scores, side="right"), minlength=len(edges) + 1
        )
        e = (e + 0.5) / (e.sum() + 0.5 * len(e))
        a = (a + 0.5) / (a.sum() + 0.5 * len(a))
        return float(np.sum((a - e) * np.log(a / e))), e, a

    value, _, _ = psi(s_tr, card.score(exam))
    print(f"   training -> exam (the same population, drawn at random): PSI {value:.4f}")
    small = exam[exam["limit"] <= 50_000]
    value, e, a = psi(s_tr, card.score(small))
    print(
        f"   training -> exam clients with a limit of NT$ 50,000 or less ({len(small):,}): PSI {value:.4f}"
    )
    print("     expected shares", " ".join(f"{x:.3f}" for x in e))
    print("     actual shares  ", " ".join(f"{x:.3f}" for x in a))


if __name__ == "__main__":
    main()
