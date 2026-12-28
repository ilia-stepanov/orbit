"""The tuned LightGBM on the same exam, once, and the two decisions it feeds.

Run (from the project folder, ~/orbit), with the database container running, AFTER
four_ways.py (which fixes the candidate) and nested.py (which measures the procedure):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/149-tuning-without-fooling-yourself/exam.py

It takes about 20 seconds. It reads the shop's database (only reads) and opens the exam
(June to August 2018) once.

THE RULES, written before the exam was opened (RULES below prints them):
    A. The champion (the phase's replacement rule, as 'A stronger model takes over'): the
       tuned model becomes @champion only if, on the same exam, against the course's
       logistic regression:
         a. the 95% paired bootstrap range of the difference in AUC is not entirely below 0;
         b. the same for Leo's list (fair count);
         c. the floors of checks.py hold (exam AUC >= 0.70, Leo's list >= 50);
         d. the behavior checks hold for every exam order (5 more promised days lower the
            chance, 5 fewer raise it, 1,000 km more raise it, one gram moves it < 0.0001).
    B. The challenger, if A says no: the tuned model replaces the challenger (boosted.py's
       recipe, version 2 in the registry) only if BOTH hold, on the months before the exam:
         1. its mean AUC on the four folds of the backtest is higher than the challenger's;
         2. nested validation says the gain is not only selection: the procedure that made
            it (Bayesian optimization, 60 trials, seed 0), run inside each outer fold, has a
            higher mean outer AUC than the challenger's recipe on the same outer folds.
       The exam plays no part in B: it was opened for A, and choosing a challenger by the
       exam would turn the exam into a validation set.

What the script does:
    1. Loads the orders, prints the rules and the candidate fixed by four_ways.py.
    2. The backtest of the candidate and of the challenger (four folds, mean AUC, Leo's list).
    3. The exam, once: champion (logistic), challenger and candidate, all trained on the
       orders before 1 June 2018 with 147's procedure (early stopping on March to May for
       the boosted ones), scored on June to August 2018.
    4. Rule A: the paired bootstrap against the champion (1,000 draws, seed 0), the floors,
       the behavior checks; the verdict.
    5. Rule B: the backtest and nested.py's numbers; the verdict. For information only (not
       part of any rule): the candidate against the challenger on the exam.

Words used below: see tuning.py and 'A stronger model takes over'.
"""

import json
import sys
from pathlib import Path

import numpy as np

LAB_147 = Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"
sys.path.insert(0, str(LAB_147))  # so that `import common` finds 147's shared pieces

from common import EXAM_START, Recipe, blocks, paired_ranges, scores, train_model
from tuning import CHALLENGER, OUT, Backtest

from orbit.models.delivery.checks import FLOORS, effect_of_change
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.train import load_examples

RULES = """   A. the candidate becomes @champion only if, on the same exam, against the logistic model:
      a. the paired range of the AUC difference is not entirely below 0
      b. the paired range of the Leo's list difference (fair) is not entirely below 0
      c. exam AUC >= {auc:.2f} and Leo's list >= {leo} (the floors of checks.py)
      d. the behavior checks hold for every exam order
   B. if A says no, it replaces the challenger only if, before the exam:
      1. its mean backtest AUC is higher than the challenger's
      2. the nested mean outer AUC of its procedure beats the challenger's recipe there
      (the exam plays no part in B)"""


def behavior(model, exam) -> dict:
    """The behavior checks of 'Tests for machine learning code', on every exam order with a
    known distance: True when the rule holds for every order, with the share that moved."""
    known = exam[exam["distance_km"].notna()]
    found = {}
    for name, column, change in (
        ("5 more promised days lower it", "promised_days", 5),
        ("5 fewer promised days raise it", "promised_days", -5),
        ("1,000 km farther raises it", "distance_km", 1_000),
    ):
        moved = effect_of_change(model, known, column, change)
        holds = (moved < 0).all() if change == 5 else (moved > 0).all()
        right = np.mean(moved < 0) if change == 5 else np.mean(moved > 0)
        found[name] = (bool(holds), f"right way for {right:.1%} of orders")
    moved = np.abs(effect_of_change(model, known, "weight_kg", 0.001))
    found["1 gram heavier moves it < 0.0001"] = (
        bool(moved.max() < 1e-4),
        f"largest {moved.max():.5f}",
    )
    return found


def main() -> None:
    print("1. The orders, the rules (fixed before the exam), the candidate")
    orders = load_examples()  # one query; only reads
    print(f"   {len(orders):,} delivered orders")
    print(RULES.format(auc=FLOORS.min_auc, leo=FLOORS.min_caught_in_top))
    ways = json.loads((OUT / "four_ways.json").read_text())
    nested = json.loads((OUT / "nested.json").read_text())
    candidate = ways["candidate"]
    print(f"   candidate (four_ways.py, Bayesian optimization, seed 0): {candidate}")

    print("\n2. The backtest (four folds before the exam)")
    backtest = Backtest.cut(orders)
    recipes = {
        "challenger (boosted.py)": CHALLENGER,
        "candidate (tuned)": candidate,
    }
    back = {}
    for name, values in recipes.items():
        back[name] = backtest.run(values)
        aucs = "  ".join(f"{f['auc']:.4f}" for f in back[name]["folds"])
        print(
            f"   {name:<24} AUC {aucs}   mean {back[name]['auc']:.4f}"
            f"   Leo (fair, mean) {back[name]['leo']:.1f}"
        )

    print("\n3. The exam, once (trained before 2018-06-01, scored on June to August 2018)")
    train, exam = blocks(orders, EXAM_START, None)
    y = exam[LABEL].to_numpy().astype(int)
    models = {
        "champion (logistic)": Recipe("logistic"),
        "challenger (boosted.py)": Recipe("lightgbm", CHALLENGER, early=True),
        "candidate (tuned)": Recipe("lightgbm", candidate, early=True),
    }
    fitted, p, s = {}, {}, {}
    for name, recipe in models.items():
        fitted[name], trees = train_model(recipe, train)
        X = exam[list(recipe.features)]
        p[name] = fitted[name].predict_proba(X)[:, 1]
        s[name] = scores(y, p[name])
        r = s[name]
        print(
            f"   {name:<24} AUC {r['auc']:.4f}  Leo (fair) {r['leo']:5.1f}  ECE {r['ece']:.4f}"
            f"  Brier {r['brier']:.5f}" + (f"  ({trees} trees)" if trees else "")
        )

    print("\n4. Rule A: the candidate against the champion")
    champ, cand = "champion (logistic)", "candidate (tuned)"
    rng = paired_ranges(y, p[champ], p[cand])
    a_ok, b_ok = rng["auc"][1] >= 0, rng["leo"][1] >= 0
    d_auc = s[cand]["auc"] - s[champ]["auc"]
    d_leo = s[cand]["leo"] - s[champ]["leo"]
    print(
        f"   a. AUC {d_auc:+.4f} (95% range {rng['auc'][0]:+.4f} to {rng['auc'][1]:+.4f})"
        f" -> {'passes' if a_ok else 'FAILS'}"
    )
    print(
        f"   b. Leo {d_leo:+.1f} (95% range {rng['leo'][0]:+.1f} to {rng['leo'][1]:+.1f})"
        f" -> {'passes' if b_ok else 'FAILS'}"
    )
    c_ok = s[cand]["auc"] >= FLOORS.min_auc and s[cand]["leo"] >= FLOORS.min_caught_in_top
    print(
        f"   c. floors: AUC {s[cand]['auc']:.4f} >= {FLOORS.min_auc}, Leo {s[cand]['leo']:.1f}"
        f" >= {FLOORS.min_caught_in_top} -> {'passes' if c_ok else 'FAILS'}"
    )
    d_ok = True
    for check, (holds, detail) in behavior(fitted[cand], exam).items():
        d_ok = d_ok and holds
        print(f"   d. {check:<34} {'holds' if holds else 'BROKEN'} ({detail})")
    a_verdict = a_ok and b_ok and c_ok and d_ok
    print(
        f"   -> rule A: {'the candidate becomes @champion' if a_verdict else 'NO, the champion stays'}"
    )

    print("\n5. Rule B: the candidate against the challenger, before the exam")
    one = back["candidate (tuned)"]["auc"] > back["challenger (boosted.py)"]["auc"]
    print(
        f"   1. backtest mean AUC {back['candidate (tuned)']['auc']:.4f} vs "
        f"{back['challenger (boosted.py)']['auc']:.4f} -> {'passes' if one else 'FAILS'}"
    )
    outer_tpe = float(np.mean(nested["nested"]["bayesian (TPE)"]["outer"]))
    outer_old = float(np.mean(nested["fixed"]["challenger's recipe (boosted.py)"]))
    low, high = nested["tpe_minus_challenger"]["range"]
    two = outer_tpe > outer_old
    print(
        f"   2. nested outer AUC {outer_tpe:.4f} vs the challenger's recipe {outer_old:.4f}"
        f" (paired range {low:+.4f} to {high:+.4f}) -> {'passes' if two else 'FAILS'}"
    )
    if a_verdict:
        print("   -> rule B is not needed")
    elif one and two:
        print("   -> rule B: the candidate REPLACES the challenger (a new version, @challenger)")
    else:
        print("   -> rule B: NO, the challenger stays (version 2)")
    info = paired_ranges(y, p["challenger (boosted.py)"], p[cand])
    print(
        "   for information only: candidate - challenger on the exam, AUC "
        f"{s[cand]['auc'] - s['challenger (boosted.py)']['auc']:+.4f} "
        f"({info['auc'][0]:+.4f} to {info['auc'][1]:+.4f})"
    )


if __name__ == "__main__":
    main()
