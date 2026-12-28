"""The replacement decision: can LightGBM take the logistic regression's place in the product?

From 'A stronger model takes over'. Everything here goes through the PRODUCT's code
(train() of src/orbit/models/delivery/train.py with Settings(model_kind=...), the checks of
checks.py), not through a lab copy, so the numbers are the numbers the registry and the
service will see. The scores and the bootstrap come from the lab of 'XGBoost, LightGBM and
CatBoost' (labs/147-.../common.py), so the two pages measure the same way.

Run (from the project folder, ~/orbit), with the database container running:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/148-a-stronger-model-takes-over/decide.py

It takes about 15 seconds. It reads the shop's database (only reads) and uses no graphics
card. OPENBLAS_NUM_THREADS=1 keeps NumPy on one thread; the product's LightGBM uses one thread
itself; OMP_NUM_THREADS=8 lets the 147 recipe of step 6 use its 8.

THE RULE, written before the exam was opened (the phase's protocol, fixed before 'XGBoost,
LightGBM and CatBoost' ran; RULE below prints it):
    1. The candidate is the LightGBM recipe with the highest mean AUC on the rolling backtest
       (four blocks of three months before the exam) with the course's three inputs: the
       same inputs as the champion, so that only the kind of model changes.
    2. On the same exam (June to August 2018, 18,603 orders), LightGBM becomes @champion
       only if ALL of these hold:
         a. AUC: the 95% paired bootstrap range of (candidate - champion) does not lie
            entirely below 0;
         b. Leo's list (fair count): the 95% range of (candidate - champion) does not lie
            entirely below 0, that is, it does not fall below the champion's 76 by more than
            the range;
         c. the floors of checks.py: exam AUC >= 0.70 and Leo's list >= 50;
         d. the behavior tests of 'Tests for machine learning code'
            (tests/test_delivery_data_and_behavior.py) pass for it.
       Otherwise it is registered as @challenger and scored in the shadow of the champion.

What the script does:
    1. Loads the orders and prints the rule.
    2. The backtest of the champion and of the candidate, with the product's train(): for
       each block, Settings(cut_date=<first day of the block>) on the orders before the end
       of the block, so train() learns before the block and is scored on it.
    3. The exam, once: both models trained on the 77,867 orders before 1 June 2018, scored on
       the 18,603 after; AUC, Leo's list (fair), ECE, Brier score, and the two made-up orders.
    4. The paired bootstrap of the differences (1,000 draws, seed 0).
    5. The floors and the behavior checks, measured on the candidate as the tests measure
       them (the tests themselves: ORBIT_MODEL_KIND=lightgbm uv run pytest ...).
    6. A look at the monotone variant of 'XGBoost, LightGBM and CatBoost' (later probability
       never falls with distance, never rises with promised days): what a constraint does to
       the behavior checks. Not a candidate: its backtest AUC was lower, and its exam (0.6032)
       was seen on that page.
    7. The verdict of the rule.

Words used below:
    champion      the version the shop uses (@champion in the registry): the logistic model
    candidate     the model that wants its place; if it loses, it becomes the challenger
    backtest      testing a way of building a model on several past periods, each time
                  training only on what came before
    paired bootstrap range  draw the exam's orders again with replacement 1,000 times, score
                  BOTH models on each draw, keep the middle 95% of the differences
    floor         the lowest exam score a model may have (checks.FLOORS)
    behavior check a rule the model's answers must follow whatever the exact numbers: five
                  more promised days must lower the chance of late for every order, and so on
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

LAB_147 = Path(__file__).resolve().parents[1] / "147-xgboost-lightgbm-and-catboost"
sys.path.insert(0, str(LAB_147))  # so that `import common` finds 147's shared pieces

from common import FOLD_NAMES, FOLDS, Recipe, paired_ranges, scores, train_model
from settings_study import BASE as LGBM_BASE

from orbit.models.delivery.checks import FLOORS, effect_of_change
from orbit.models.delivery.data import LABEL
from orbit.models.delivery.evaluate import count_text
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.train import late_probability, load_examples, made_up_orders, train

RULE = """   1. candidate = the LightGBM recipe with the best mean backtest AUC, same three inputs
   2. it replaces the champion only if, on the same exam:
      a. the paired range of AUC(candidate) - AUC(champion) is not entirely below 0
      b. the paired range of Leo(candidate) - Leo(champion) is not entirely below 0
      c. exam AUC >= {auc:.2f} and Leo's list >= {leo} (the floors of checks.py)
      d. the behavior tests pass
   otherwise: registered as @challenger, scored in the shadow, the champion stays"""

# The LightGBM recipes of the backtest of 'XGBoost, LightGBM and CatBoost' with the three
# inputs, and their mean AUC over the four blocks as that page measured it (settings_study.py).
# The product's recipe (boosted.py) is the best of them; step 2 measures it again here.
RECIPES_147 = {
    "min_child_samples 1000 (best single change)": 0.6222,
    "monotone (+, 0, -)": 0.6194,
    "shared recipe (15 leaves, rate 0.05)": 0.6122,
    "last 6 months only": 0.6099,
}
KINDS = {"champion (logistic)": "logistic", "candidate (LightGBM)": "lightgbm"}


def backtest(orders: pd.DataFrame, kind: str) -> list[dict]:
    """Step 2: the product's train() on the four blocks; the scores of each block."""
    found = []
    for start, end in FOLDS:
        before_end = orders[orders[TIME_COLUMN] < pd.Timestamp(end)]
        run = train(Settings(model_kind=kind, cut_date=pd.Timestamp(start)), before_end)
        p = late_probability(run.model, run.test)
        s = scores(run.test[LABEL].to_numpy().astype(int), p)
        s["trees"] = run.n_trees
        found.append(s)
    return found


def share_text(moved: np.ndarray) -> str:
    """How many orders moved down, did not move, moved up, as shares."""
    return (
        f"down {np.mean(moved < 0):6.1%}  unchanged {np.mean(moved == 0):6.1%}  "
        f"up {np.mean(moved > 0):6.1%}  median {np.median(moved):+.4f}"
    )


def behavior(model, exam: pd.DataFrame) -> dict[str, np.ndarray]:
    """Step 5: how the probability moves when one input changes, as the behavior tests do.

    On the exam orders with a known distance (the tests' fixture), for every order.
    """
    known = exam[exam["distance_km"].notna()]
    return {
        "5 more promised days (must go down)": effect_of_change(model, known, "promised_days", 5),
        "5 fewer promised days (must go up)": effect_of_change(model, known, "promised_days", -5),
        "1,000 km farther (must go up)": effect_of_change(model, known, "distance_km", 1_000),
        "1 gram heavier (must stay within 0.0001)": effect_of_change(
            model, known, "weight_kg", 0.001
        ),
    }


def main() -> None:
    print("1. The orders and the rule (fixed before the exam)")
    orders = load_examples()  # two queries; only reads
    print(f"   {len(orders):,} delivered orders, {orders[LABEL].mean():.2%} late")
    print(RULE.format(auc=FLOORS.min_auc, leo=FLOORS.min_caught_in_top))
    print("   LightGBM recipes of 'XGBoost, LightGBM and CatBoost', mean backtest AUC there:")
    for name, auc in RECIPES_147.items():
        print(f"     {name:<44} {auc:.4f}")
    print("   -> candidate: min_child_samples 1000 (src/orbit/models/delivery/boosted.py)")

    print("\n2. The backtest with the product's code (train before each block, test on it)")
    print(f"   blocks: {', '.join(FOLD_NAMES)}")
    for name, kind in KINDS.items():
        folds = backtest(orders, kind)
        aucs = "  ".join(f"{f['auc']:.4f}" for f in folds)
        leo = np.mean([f["leo"] for f in folds])
        trees = "/".join(str(f["trees"]) for f in folds) if kind == "lightgbm" else ""
        print(
            f"   {name:<22} AUC {aucs}   mean {np.mean([f['auc'] for f in folds]):.4f}"
            f"   Leo (fair, mean) {leo:6.1f}" + (f"   trees {trees}" if trees else "")
        )

    print("\n3. The exam, once (trained before 2018-06-01, scored on June to August 2018)")
    runs = {name: train(Settings(model_kind=kind), orders) for name, kind in KINDS.items()}
    exam = runs["champion (logistic)"].test
    y = exam[LABEL].to_numpy().astype(int)
    p = {name: late_probability(run.model, exam) for name, run in runs.items()}
    s = {name: scores(y, p[name]) for name in runs}
    print(f"   {len(exam):,} orders, {y.sum()} late, Leo's list {round(0.05 * len(exam))} calls")
    for name, run in runs.items():
        r = s[name]
        trees = run.n_trees
        print(
            f"   {name:<22} AUC {r['auc']:.4f}  Leo (fair) {count_text(r['leo']):>5}  "
            f"ECE {r['ece']:.4f}  Brier {r['brier']:.5f}" + (f"  ({trees} trees)" if trees else "")
        )
    new = made_up_orders()
    for name, run in runs.items():
        chances = late_probability(run.model, new)
        print(
            f"   {name:<22} made-up orders: to Recife {chances[0]:.3f}, to Campinas {chances[1]:.3f}"
        )

    print("\n4. Paired bootstrap of candidate - champion (1,000 draws, seed 0)")
    champion, candidate = "champion (logistic)", "candidate (LightGBM)"
    r = paired_ranges(y, p[champion], p[candidate])
    d_auc = s[candidate]["auc"] - s[champion]["auc"]
    d_leo = s[candidate]["leo"] - s[champion]["leo"]
    auc_ok, leo_ok = r["auc"][1] >= 0, r["leo"][1] >= 0
    print(
        f"   AUC {d_auc:+.4f} (95% range {r['auc'][0]:+.4f} to {r['auc'][1]:+.4f})"
        f"   -> a. {'passes' if auc_ok else 'FAILS: the whole range is below 0'}"
    )
    print(
        f"   Leo {d_leo:+.1f} (95% range {r['leo'][0]:+.1f} to {r['leo'][1]:+.1f})"
        f"   -> b. {'passes' if leo_ok else 'FAILS: the whole range is below 0'}"
    )

    print("\n5. The floors of checks.py and the behavior checks, on the candidate")
    c = s[candidate]
    floors_ok = c["auc"] >= FLOORS.min_auc and c["leo"] >= FLOORS.min_caught_in_top
    print(
        f"   exam AUC {c['auc']:.4f} >= {FLOORS.min_auc:.2f}? {c['auc'] >= FLOORS.min_auc};"
        f"  Leo {count_text(c['leo'])} >= {FLOORS.min_caught_in_top}?"
        f" {c['leo'] >= FLOORS.min_caught_in_top}"
        f"   -> c. {'passes' if floors_ok else 'FAILS'}"
    )
    behavior_ok = True
    for name, run in runs.items():
        print(f"   {name}:")
        for check, moved in behavior(run.model, exam).items():
            if "gram" in check:
                holds = bool(np.abs(moved).max() < 1e-4)
                detail = f"largest move {np.abs(moved).max():.5f}"
            else:
                holds = bool((moved < 0).all() if "down" in check else (moved > 0).all())
                detail = share_text(moved)
            if name == candidate and not holds:
                behavior_ok = False
            print(f"     {check:<42} {'holds' if holds else 'BROKEN'}: {detail}")
    print(f"   -> d. {'passes' if behavior_ok else 'FAILS'} (the tests: see the page)")

    print("\n6. The monotone variant of 'XGBoost, LightGBM and CatBoost' (not a candidate)")
    recipe = Recipe("lightgbm", {**LGBM_BASE, "monotone_constraints": [1, 0, -1]}, early=True)
    before = orders[orders[TIME_COLUMN] < CUT_DATE]
    monotone, trees = train_model(recipe, before)
    for check, moved in behavior(monotone, exam).items():
        if "gram" in check:
            print(f"     {check:<42} largest move {np.abs(moved).max():.5f}")
        else:
            print(f"     {check:<42} {share_text(moved)}")
    print(f"     ({trees} trees; the constraint forbids the wrong direction, not standing still)")

    print("\n7. The verdict")
    verdict = auc_ok and leo_ok and floors_ok and behavior_ok
    passed = {"a": auc_ok, "b": leo_ok, "c": floors_ok, "d": behavior_ok}
    print(f"   {', '.join(f'{k} {"pass" if v else "fail"}' for k, v in passed.items())}")
    print(
        "   LightGBM becomes @champion"
        if verdict
        else "   the rule says NO: LightGBM is registered as @challenger and scored in the "
        "shadow;\n   the logistic regression stays @champion"
    )


if __name__ == "__main__":
    main()
