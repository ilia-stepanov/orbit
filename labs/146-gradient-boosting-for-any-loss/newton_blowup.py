"""Why boosting with the log loss can blow up: deep trees, leaves of one order, a large step.

Part 5a of boost_any_loss.py grew trees of depth 6 with no leaf brake (min_samples_leaf=1)
and learning rate 0.5; after a few hundred trees the validation log loss exploded. This
script checks that scikit-learn's GradientBoostingClassifier does the same with the same
settings (so it is the recipe, not a bug of ours), and finds the leaf that did it.

Run (from the project folder, ~/orbit), with the database container running (only reads):

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/newton_blowup.py

About two minutes, one thread. Nothing here is random (scikit-learn gets random_state=0).

What the script does:
    1. Loads the fit orders (before March 2018) and the validation orders (March to May)
       that have all three inputs (scikit-learn's GradientBoostingClassifier refuses missing
       values), rounded to float32 as scikit-learn's trees store them.
    2. Fits scikit-learn's model, 500 trees, max_depth=6, min_samples_leaf=1, rate 0.5, and
       prints the validation log loss and the largest raw score (log-odds) by stage.
    3. Finds the first tree with a leaf value above 100 and the largest leaf value.
    4. Fits ours with the same settings and does the same; then prints the leaf with the
       largest value: how many training orders it holds.

Words used below:
    raw score     the model's log-odds, log(p / (1 - p)); p = 0.5 at 0, p = 0.99995 at 10
    Newton step   the leaf value of the log loss: sum(y - p) / sum(p (1 - p)) over the
                  leaf's orders. For ONE late order that the model gives p = 0.0001, it is
                  (1 - p) / (p (1 - p)) = 1 / p = 10,000: a tiny curvature in the denominator
                  makes a huge step
    log loss      -ln p for a late order, -ln(1 - p) for an on-time one, averaged
"""

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier as SkGradientBoostingClassifier

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.sweep import VALIDATION_START
from orbit.models.delivery.train import load_examples
from scratch.tree.boosting import GradientBoostingClassifier, LogLoss

SETTINGS = {"n_estimators": 500, "max_depth": 6, "min_samples_leaf": 1, "learning_rate": 0.5}
STAGES = (1, 10, 50, 100, 200, 300, 400, 500)


def main() -> None:
    # Step 1: the orders with all three inputs, as float32 values (what scikit-learn sees).
    orders = load_examples()
    when = orders[TIME_COLUMN]
    known = orders[FEATURES].notna().all(axis=1)
    fit = orders[(when < VALIDATION_START) & known]
    val = orders[(when >= VALIDATION_START) & (when < CUT_DATE) & known]
    X = fit[FEATURES].to_numpy(np.float32).astype(float)
    y = fit[LABEL].to_numpy().astype(int)
    Xv = val[FEATURES].to_numpy(np.float32).astype(float)
    yv = val[LABEL].to_numpy().astype(int)
    print(f"{len(y):,} fit orders, {len(yv):,} validation orders; settings {SETTINGS}")
    loss = LogLoss()  # its loss() is the mean log loss computed from raw scores, no clipping

    # Step 2: scikit-learn's model, stage by stage.
    sk = SkGradientBoostingClassifier(random_state=0, **SETTINGS).fit(X, y)
    print("scikit-learn: trees, validation log loss, largest |raw score| on validation")
    for m, raw in enumerate(sk.staged_decision_function(Xv), start=1):
        if m in STAGES:
            print(f"  {m:>4}  {loss.loss(yv, raw.ravel()):.4f}  {np.abs(raw).max():,.1f}")

    # Step 3: the leaves that exploded.
    largest = [float(np.abs(e.tree_.value).max()) for e in sk.estimators_[:, 0]]
    first = next((i + 1 for i, v in enumerate(largest) if v > 100), None)
    print(
        f"  first tree with a leaf value above 100: tree {first}; largest leaf {max(largest):.3g}"
    )

    # Step 4: ours with the same settings.
    ours = GradientBoostingClassifier(**SETTINGS).fit(X, y, eval_set=(Xv, yv))
    print("ours: trees, validation log loss")
    print("  " + ", ".join(f"{m}: {ours.validation_loss_[m - 1]:.4f}" for m in STAGES))
    largest = [float(np.abs(t.nodes_.value[:, 0]).max()) for t in ours.trees_]
    first = next((i + 1 for i, v in enumerate(largest) if v > 100), None)
    tree = ours.trees_[int(np.argmax(largest))]
    leaf = int(np.argmax(np.abs(tree.nodes_.value[:, 0])))
    print(
        f"  first tree with a leaf value above 100: tree {first}; largest leaf "
        f"{tree.nodes_.value[leaf, 0]:.3g}, holding {tree.nodes_.n_samples[leaf]} training order(s)"
    )
    print(
        "  (the two models do not grow the same trees here: with leaves of one order, many"
        " questions tie, and scikit-learn visits the columns in a random order; both explode)"
    )
    first_gap = next(
        (
            m
            for m, (a, b) in enumerate(
                zip(ours.staged_raw_predict(Xv), sk.staged_decision_function(Xv), strict=True),
                start=1,
            )
            if np.abs(a - b.ravel()).max() > 1e-9
        ),
        None,
    )
    print(f"  first stage where the validation raw scores differ by more than 1e-9: {first_gap}")


if __name__ == "__main__":
    main()
