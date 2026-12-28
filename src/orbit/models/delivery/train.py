"""The late-delivery model, end to end: train, score, save, load, predict.

How to run it, from the project folder (~/orbit), with the database container running and
the shop loaded ('Meet the data: load the shop into Postgres'):

    uv run python -m orbit.models.delivery.train              # the model of the course
    uv run python -m orbit.models.delivery.train --metrics    # ... and every exam number
    uv run python -m orbit.models.delivery.train --alpha 10 --model-file /tmp/strong.joblib
    uv run python -m orbit.models.delivery.train --help       # every option, explained
    uv run python -m orbit.models.delivery.train --track      # ... and record the run in
                                                  # MLflow ('Track every experiment')
    uv run python -m orbit.models.delivery.train --model lightgbm --metrics
                                    # boosted trees instead ('A stronger model takes over');
                                    # written to models/delivery/lightgbm_model.joblib

It takes about 3 seconds, only reads the database, and writes one file:
models/delivery/first_model.joblib (the folder models/ at the top of the project is
git-ignored: model files are rebuilt from code and data, not stored in git).

Or from your own code (no printing; the tests do this with made-up orders):

    from orbit.models.delivery.settings import Settings
    from orbit.models.delivery.train import train
    trained = train(Settings(alpha=10.0))      # loads the orders, splits, fits
    trained.model, trained.test                # the fitted pipeline and the exam orders

What this file does (the life of a model; 'The first model, end to end' introduced it, and
'Python that other people can read' cut it into the functions below):
    1. Data      load_examples(): the delivered orders with their label `late` (load_orders)
                 and the three inputs next to them (load_features): the distance from the
                 seller to the customer, the weight of the parcel, the promised days.
    2. Split     train(): the newest orders are set aside as the exam (split_by_time, cut
                 1 June 2018, or the cut date of the settings).
    3. Pipeline  build_pipeline(): fill the missing values, put the columns on one scale, a
                 logistic regression. With Settings(model_kind="lightgbm"), the boosted trees
                 of boosted.py instead ('A stronger model takes over').
    4. Train     train(): fits the pipeline on the training orders (scikit-learn: `fit`).
    5. Score     evaluate() of evaluate.py: every number of the exam as one Evaluation.
    6. Save      save_model(): writes the trained pipeline to a model file with joblib.
    7. Load      load_model(): reads the file back, as another program would; end_to_end()
                 checks that it gives the same answers.
    8. Predict   made_up_orders(): the probability of being late for two brand-new orders
                 (scikit-learn: `predict`; the general word is inference).
    end_to_end() runs the eight steps and returns their results; report_lines() turns them
    into the printed lines; main() reads the options of the command and prints. It also
    measures how long training took, how big the file is, and how long a prediction takes.

Words used below:
    model             a rule that takes an example (an order) and gives a prediction
    feature           a column the model uses as an input, known at the moment of prediction
    training (fit)    letting the model find its rule in the training orders and their labels
    inference         using a trained model on new examples; scikit-learn's word is `predict`
    probability       a number from 0 to 1 that says how likely something is: 0.08 = 8 in 100
    logistic regression  a small ready-made model that gives a probability for a yes/no
                      question ('Logistic regression by hand' opens it)
    pipeline          a chain of steps that is trained and used as one object
    model file        the trained pipeline written to disk, so that another program can use
                      it without training again
    joblib            a library that writes Python objects to a file and reads them back
    threshold         the probability above which an order is called late; predict() uses 0.5
    Settings          every choice of a run in one frozen dataclass (settings.py)
    CLI               command-line interface: the options a program takes when it is started
                      from the terminal, such as --alpha 10; argparse is Python's module for it
"""

import argparse
import time
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.evaluate import Evaluation, count_text, evaluate, fair_caught
from orbit.models.delivery.features import FEATURES, add_features, distance_km, load_features
from orbit.models.delivery.settings import DEFAULTS, MODEL_FILE, MODEL_KINDS, PROJECT, Settings
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.threshold import CALL_SHARE

# The share of the riskiest orders that Leo's team can call: 5%, one order in twenty. The
# number itself lives in threshold.py (CALL_SHARE); this old name is kept for the earlier
# pages and labs that import it from here. MODEL_FILE and PROJECT, imported above from
# settings.py, are kept importable from here for the same reason.
TOP_SHARE = CALL_SHARE

__all__ = [
    "MODEL_FILE",
    "PROJECT",
    "TOP_SHARE",
    "EndToEnd",
    "Trained",
    "build_pipeline",
    "caught_in_top",
    "end_to_end",
    "late_probability",
    "load_examples",
    "load_model",
    "made_up_orders",
    "main",
    "report_lines",
    "save_model",
    "settings_from_args",
    "time_one_order",
    "train",
]


# --- The model and its small helpers --------------------------------------------------------


def build_pipeline(alpha: float = 1.0) -> Pipeline:
    """The untrained model: three steps that are trained together and used together.

    In:  alpha, the strength of the penalty on large weights (1.0, scikit-learn's default,
         gives the model of the earlier pages; 0 = no penalty).
    Out: a scikit-learn Pipeline. Its steps, in order:
        fill   SimpleImputer(strategy="median") replaces a missing value with the median (the
               middle value) of its column; fit() learns the medians from the training
               orders, and every later prediction reuses them
        scale  StandardScaler() turns each column into "how many typical spreads above or
               below its average", so that kilometers (hundreds) and kilograms (ones) become
               numbers of the same size; fit() learns each column's average and spread
        model  LogisticRegression(alpha=alpha); fit() learns one weight per column and one
               starting number, and predict_proba() turns them into a probability of "late"
    """
    return Pipeline(
        [
            ("fill", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(alpha=alpha)),
        ]
    )


def late_probability(
    model: Pipeline, orders: pd.DataFrame, features: Sequence[str] = FEATURES
) -> np.ndarray:
    """The model's probability that each order will be late.

    In:  a trained pipeline, orders with the input columns, and the names of those columns
         (by default the three FEATURES; pass settings.features for a model trained on others).
    Out: one number from 0 to 1 per order. predict_proba() gives two columns, the probability
         of class 0 (on time) and of class 1 (late), which add up to 1; [:, 1] keeps the second.
    """
    return np.asarray(model.predict_proba(orders[list(features)])[:, 1], dtype=float)


def caught_in_top(
    labels: pd.Series, probabilities: np.ndarray, share: float, ties: str = "table"
) -> tuple[int, int | float]:
    """How many late orders are among the `share` of orders with the highest probability.

    In:  the labels (1 = late), the model's probabilities (same order), a share such as
         0.05 for "the riskiest 5%", and what to do with orders tied at the cut:
             "table"  take them in table order, the earlier order first (the rule of the
                      earlier pages, kept as the default: the labs of 'Grow the tree, then
                      stop it', 'A forest of random trees' and 'Boosting on stumps' print it
                      on purpose, to show how unfair it is for trees)
             "fair"   share them fairly: the expected count if they were called in a random
                      order (fair_caught() of evaluate.py; what evaluate() uses since 'A
                      stronger model takes over')
    Out: (flagged, caught): how many orders are in that top group, and how many of them were
         really late. Example: probabilities 0.9, 0.1, 0.5, 0.2 with labels 1, 0, 0, 1 and
         share 0.5: the top two are the 0.9 (late) and the 0.5 (on time), so (2, 1). Without
         ties both rules give the same whole number.
    """
    flagged = round(share * len(labels))
    if ties == "fair":
        return flagged, fair_caught(labels, probabilities, flagged)
    if ties != "table":
        raise ValueError(f'ties must be "table" or "fair", got {ties!r}')
    # argsort sorts positions from the smallest probability to the largest; on -probabilities
    # it gives the largest first. "stable" keeps ties in their original order, so the result
    # is the same on every run.
    riskiest = np.argsort(-probabilities, kind="stable")[:flagged]
    return flagged, int(labels.to_numpy()[riskiest].sum())


def save_model(model: Pipeline, path: Path = MODEL_FILE) -> int:
    """Write the trained pipeline to a model file and return the file's size in bytes.

    joblib.dump() turns the Python object (the three steps with everything they learned)
    into bytes and writes them to `path`. The folder is created if it does not exist.
    """
    path.parent.mkdir(parents=True, exist_ok=True)  # parents=True: create missing folders too
    joblib.dump(model, path)
    return path.stat().st_size


def load_model(path: Path = MODEL_FILE) -> Pipeline:
    """Read a model file written by save_model() and return the trained pipeline.

    Load only files you made or trust: reading such a file can run code hidden in it. Load
    it with the same scikit-learn version that saved it (uv.lock pins it for this project).
    """
    model: Pipeline = joblib.load(path)
    return model


def made_up_orders() -> pd.DataFrame:
    """Two brand-new orders that are in no table: the same parcel, sent far and sent near.

    Both come from a seller in São Paulo, weigh 2.5 kg and were promised in 15 days. One goes
    to a customer in Recife, in the north-east; the other to a customer in Campinas, about
    84 km away. The distances come from the same helper that made the training inputs.
    """
    sao_paulo, recife, campinas = (-23.55, -46.63), (-8.05, -34.88), (-22.91, -47.06)
    return pd.DataFrame(
        {
            "distance_km": [distance_km(*sao_paulo, *recife), distance_km(*sao_paulo, *campinas)],
            "weight_kg": [2.5, 2.5],
            "promised_days": [15.0, 15.0],
        },
        index=["to Recife", "to Campinas"],
    )


def time_one_order(model: Pipeline, order: pd.DataFrame, repeats: int = 100) -> float:
    """How long one prediction for one order takes, in seconds: the median of `repeats` runs.

    One order alone is how a live service would ask (one customer at a time), and most of its
    time is checking the input, not arithmetic. The median (the middle value after sorting)
    ignores the few runs that the computer slowed down for other work.

    The inputs are the ones the model was trained on (scikit-learn keeps their names in
    feature_names_in_), so a model trained without one of the three inputs can be timed too
    ('Track every experiment' found that it could not).
    """
    features = list(getattr(model, "feature_names_in_", FEATURES))
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        late_probability(model, order, features)
        times.append(time.perf_counter() - start)
    return float(np.median(times))


# --- Steps 1 to 4: train ------------------------------------------------------------------


@dataclass(frozen=True)
class Trained:
    """What train() gives back: the fitted model and the two parts of the split.

    frozen=True stops anyone from replacing a field (trained.model = ...); the tables inside
    can still be changed, so treat them as read-only.
    """

    settings: Settings  # the settings the model was trained with
    model: Pipeline  # the fitted pipeline
    train: pd.DataFrame  # the orders it learned from
    test: pd.DataFrame  # the exam orders, never seen in training
    fit_seconds: float  # how long fit() took, in seconds
    n_trees: int | None = None  # boosted trees only: the number early stopping chose


def load_examples() -> pd.DataFrame:
    """Step 1: the delivered orders with their label `late` and the three inputs next to them.

    Reads the shop's database (only reads). Out: one row per order (96,470 on the full shop).
    """
    return add_features(load_orders(), load_features())


def train(settings: Settings = DEFAULTS, orders: pd.DataFrame | None = None) -> Trained:
    """Steps 1 to 4: load the orders, split them by time, build the pipeline and fit it.

    In:  settings  every choice of the run (inputs, cut date, alpha); the defaults give the
                   model of the course
         orders    the examples, if the caller already has them (the tests pass a few
                   made-up orders); None = load them from the database with load_examples()
    Out: a Trained with the fitted model, the training and exam orders and the time of fit().
    """
    if orders is None:
        orders = load_examples()
    train_part, test_part = split_by_time(orders, settings.cut_date)
    columns = list(settings.features)
    start = time.perf_counter()  # a clock for short durations, in seconds
    if settings.model_kind == "lightgbm":  # boosted trees ('A stronger model takes over')
        from orbit.models.delivery.boosted import fit_lightgbm  # LightGBM only when asked

        # the time includes choosing the number of trees (early stopping) and the refit
        model, n_trees = fit_lightgbm(train_part, columns)
        return Trained(settings, model, train_part, test_part, time.perf_counter() - start, n_trees)
    model = build_pipeline(settings.alpha)
    model.fit(train_part[columns], train_part[LABEL])
    fit_seconds = time.perf_counter() - start
    return Trained(settings, model, train_part, test_part, fit_seconds)


# --- Steps 5 to 8: the whole life, as data ------------------------------------------------


@dataclass(frozen=True)
class EndToEnd:
    """Every result of one run of the life of the model, ready to print, test or record."""

    trained: Trained  # steps 1 to 4
    evaluation: Evaluation  # step 5: every number of the exam
    seconds_per_order: float  # step 5: scoring the whole exam, divided by its orders
    model_bytes: int  # step 6: the size of the model file
    same_after_loading: bool  # step 7: the loaded model gives the same probabilities
    new_orders: pd.DataFrame  # step 8: two made-up orders with their probability
    seconds_one_order: float  # step 8: the median time of one prediction for one order


def end_to_end(settings: Settings = DEFAULTS, orders: pd.DataFrame | None = None) -> EndToEnd:
    """The eight steps of the life of the model, one after the other, without printing.

    In:  the settings, and optionally the orders (as train()).
    Out: an EndToEnd. Writes the model file settings.model_file (and its folder).
    """
    trained = train(settings, orders)
    test, features = trained.test, settings.features
    # 5. Score on the exam, timing the whole batch.
    start = time.perf_counter()
    probabilities = late_probability(trained.model, test, features)
    seconds_per_order = (time.perf_counter() - start) / len(test)
    evaluation = evaluate(test[LABEL], probabilities, settings)
    # 6. Save, and 7. load again, as a different program would, and compare the answers.
    size = save_model(trained.model, settings.model_file)
    loaded = load_model(settings.model_file)
    same = bool(np.allclose(late_probability(loaded, test, features), probabilities))
    # 8. Predict for brand-new orders that no table holds.
    new = made_up_orders()
    new["late probability"] = late_probability(loaded, new, features)
    one_order = time_one_order(loaded, new.iloc[[0]])
    return EndToEnd(trained, evaluation, seconds_per_order, size, same, new, one_order)


# --- Printing and the command line ----------------------------------------------------------


def shown_path(path: Path) -> Path:
    """A path as the report shows it: from the project folder if it is inside it, else whole."""
    return path.relative_to(PROJECT) if path.is_relative_to(PROJECT) else path


def report_lines(result: EndToEnd, metrics: bool = False) -> list[str]:
    """The printed report of one run, as a list of lines (main() prints them).

    In:  the EndToEnd of a run; metrics=True adds the numbers of the phase 'Is the model any
         good?' (ROC-AUC, the cost of Leo's list, calibration) after the usual lines.
    Out: the lines. Without metrics they are exactly the lines the earlier pages show.
    """
    e, s, t = result.evaluation, result.trained.settings, result.trained
    share, right, on_time = s.call_share, e.right, e.orders - e.late
    lines = [f"trained on {len(t.train):,} orders in {t.fit_seconds * 1000:.0f} ms"]
    if s.model_kind != "logistic":  # the logistic model's lines stay exactly as before
        lines[0] += f" ({s.model_kind}, {t.n_trees} trees chosen by early stopping)"
    lines.append(f"exam: {e.orders:,} orders, {e.late} late ({e.late / e.orders:.2%})")
    lines.append(
        f"accuracy at threshold {e.threshold:g}: {right:,} of {e.orders:,} right"
        f" ({e.accuracy:.2%}); baseline 'always on time': {on_time:,}"
        f" ({e.baseline_accuracy:.2%})"
    )
    lines.append(f"called late: {e.called}, of them really late: {e.caught}")
    lines.append(
        f"riskiest {share:.0%} ({e.flagged} orders): {count_text(e.caught_in_top)} of {e.late}"
        " late orders"
        f"  (random pick of {e.flagged}: about {share * e.late:.1f})"
    )
    lines.append(f"average probability on the exam: {e.mean_probability:.2%}")
    lines.append(
        f"model file: {shown_path(s.model_file)}, {result.model_bytes:,} bytes;"
        f" loaded, same answers: {result.same_after_loading}"
    )
    lines.append(
        f"prediction time: {result.seconds_per_order * 1e6:.2f} µs per order in a batch,"
        f" {result.seconds_one_order * 1000:.2f} ms for one order alone (median of 100)"
    )
    lines.append(result.new_orders.round(3).to_string())
    if metrics:  # the numbers of the phase 'Is the model any good?'
        lines.append(f"ROC-AUC on the exam: {e.auc:.6f}")
        lines.append(
            f"Leo's list costs R$ {e.cost_of_list:,.0f},"
            f" calling nobody R$ {e.cost_of_nobody:,.0f}: saving R$ {e.saving:,.0f}"
        )
        lines.append(
            f"calibration: ECE {e.calibration_error:.4f} ({s.calibration_bins} bins of"
            f" equal size), Brier score {e.brier:.5f}"
        )
    return lines


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the options of the command. argv=None means the words typed after the command."""
    parser = argparse.ArgumentParser(
        prog="python -m orbit.models.delivery.train",
        description="Train the late-delivery model, score it on the exam, save it.",
    )
    parser.add_argument("--alpha", type=float, default=Settings.alpha, help="penalty strength")
    parser.add_argument(
        "--cut-date", default=str(Settings.cut_date.date()), help="first day of the exam"
    )
    parser.add_argument(
        "--model-file", type=Path, default=Settings.model_file, help="where to save the model"
    )
    parser.add_argument(
        "--metrics", action="store_true", help="also print ROC-AUC, cost and calibration"
    )
    parser.add_argument(
        "--model",
        choices=MODEL_KINDS,
        default=Settings.model_kind,
        help="the kind of model: logistic (the course's) or lightgbm (boosted trees)",
    )
    parser.add_argument(
        "--track",
        action="store_true",
        help="also record the run on the MLflow server named by MLFLOW_TRACKING_URI",
    )
    return parser.parse_args(argv)


def settings_from_args(args: argparse.Namespace) -> Settings:
    """Turn the parsed options into Settings; the other choices keep their defaults.

    A LightGBM run without --model-file is written to models/delivery/lightgbm_model.joblib,
    so that it never overwrites the file of the course's model.
    """
    kind = getattr(args, "model", Settings.model_kind)
    model_file = args.model_file
    if kind == "lightgbm" and model_file == MODEL_FILE:
        from orbit.models.delivery.boosted import FILE_NAME

        model_file = MODEL_FILE.with_name(FILE_NAME)
    return Settings(
        alpha=args.alpha,
        cut_date=pd.Timestamp(args.cut_date),
        model_file=model_file,
        model_kind=kind,
    )


def main(argv: Sequence[str] | None = None) -> None:
    """The command: read the options, run the life of the model, print the report."""
    args = parse_args(argv)
    if args.track:  # 'Track every experiment': check the server first, not after training
        from orbit.models.delivery.tracking import check_server, import_mlflow, track

        import_mlflow()
        check_server()
    result = end_to_end(settings_from_args(args))
    print("\n".join(report_lines(result, metrics=args.metrics)))
    if args.track:
        print(f"recorded: {track(result)}")


if __name__ == "__main__":
    main()
