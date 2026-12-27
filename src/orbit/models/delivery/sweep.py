"""A small sweep of the late-delivery model: twenty recorded runs, compared from the server.

From 'Track every experiment'. A sweep is a set of training runs that differ in one or two
settings, run one after another to see which setting is best. Here: five strengths of the
penalty (alpha) times four sets of inputs (all three, and each one left out) = 20 runs.
Every run is recorded in MLflow (tracking.py), and the comparison is a table that the
server's search API returns, not a table copied from the terminal by hand.

How to run it, from the project folder (~/orbit), with the shop's database running, the
MLflow tracking server running and MLFLOW_TRACKING_URI set (see tracking.py):

    uv run python -m orbit.models.delivery.sweep               # 20 runs, then the table
    uv run python -m orbit.models.delivery.sweep --compare     # only the table, from the server
    uv run python -m orbit.models.delivery.sweep --exam        # the winner, once, on the exam
    uv run python -m orbit.models.delivery.sweep --csv /tmp/runs.csv   # also a CSV, by hand

It only reads the database and writes nothing in the project: the model files of the runs go
to a temporary folder and are deleted once the server has its copy.

What this file does:
    1. validation_orders(): the orders bought before 1 June 2018 only. The exam months (June
       to August) are removed BEFORE anything else, so no run of the sweep can see them.
    2. grid(): the 20 Settings. Each trains on the orders before 1 March 2018 and is scored
       on March to May 2018, the validation months ('An honest exam: validation').
    3. run_sweep(): for each Settings, end_to_end() of train.py, then run_record() and
       log_record() of tracking.py; it times the training and the tracking separately.
    4. compare(): asks the server for the runs of the last sweep, best first, with
       mlflow.search_runs(), and prints them as a table.
    5. exam(): takes the best validation run from the server, rebuilds its Settings from its
       params, trains it on all orders before June and scores it ONCE on the exam, next to
       the model of the course. Both runs are recorded, the winner with a tag that names the
       validation run it came from.

Words used below:
    sweep           training the same model many times with different settings
    validation      a period of the past that is used to choose settings, so that the exam
                    stays unseen until the choice is made
    exam            the orders of June to August 2018, used once, at the end
    alpha           the strength of the penalty on large weights of the logistic regression
    Leo's list      the riskiest 5% of the orders, the ones Leo's team calls: 1,028 of the
                    20,550 validation orders, 930 of the 18,603 exam orders
    saving          what calling Leo's list saves against calling nobody, in reais, with the
                    prices of 'The threshold is a business decision'
    search API      the server's way of answering "which runs match this filter, sorted by
                    this column?"; mlflow.search_runs() returns the answer as a pandas table
    median          the middle value after sorting; one slow run does not move it
"""

import argparse
import statistics
import tempfile
import time
from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.settings import Settings
from orbit.models.delivery.split import CUT_DATE, TIME_COLUMN
from orbit.models.delivery.tracking import (
    EXPERIMENT,
    Tracker,
    append_csv,
    check_server,
    git_state,
    import_mlflow,
    log_record,
    run_record,
    settings_from_params,
)
from orbit.models.delivery.train import end_to_end, load_examples

# The validation months begin here: train on the orders before, score on March to May 2018.
VALIDATION_START = pd.Timestamp("2018-03-01")
# Five penalties, from none to very strong (scikit-learn's default is 1.0).
ALPHAS = (0.0, 1.0, 100.0, 1_000.0, 10_000.0)
# All three inputs, then each one left out: does the model need it?
FEATURE_SETS = (tuple(FEATURES), *(tuple(f for f in FEATURES if f != left) for left in FEATURES))
# How the runs are sorted: first the saving of Leo's list (the business goal), then ROC-AUC.
ORDER_BY = ["metrics.saving DESC", "metrics.auc DESC"]
# The columns of the comparison table: search_runs names them "params.x", "metrics.x", ...
TABLE_COLUMNS = {
    "tags.mlflow.runName": "run",
    "metrics.auc": "AUC",
    "metrics.caught_in_top": "caught",
    "metrics.saving": "saving R$",
    "metrics.calibration_error": "ECE",
    "tags.period": "period",
}


def validation_orders(orders: pd.DataFrame) -> pd.DataFrame:
    """Step 1: drop the exam months. Only orders bought before 1 June 2018 stay."""
    return orders[orders[TIME_COLUMN] < CUT_DATE]


def run_name(settings: Settings) -> str:
    """A short readable name for the UI, e.g. "alpha=100, without weight_kg"."""
    left_out = [f for f in FEATURES if f not in settings.features]
    inputs = "all three inputs" if not left_out else "without " + ", ".join(left_out)
    return f"alpha={settings.alpha:g}, {inputs}"


def grid(model_folder: Path) -> list[Settings]:
    """Step 2: the 20 Settings of the sweep, all with the validation cut (1 March 2018).

    In:  the folder where the runs' model files may go (a temporary one).
    Out: 4 sets of inputs x 5 alphas = 20 Settings, each with its own model file.
    """
    settings = []
    for features in FEATURE_SETS:
        for alpha in ALPHAS:
            number = len(settings) + 1
            settings.append(
                Settings(
                    features=features,
                    alpha=alpha,
                    cut_date=VALIDATION_START,
                    model_file=model_folder / f"model_{number:02d}.joblib",
                )
            )
    return settings


@dataclass(frozen=True)
class SweepRun:
    """One line of the sweep's printout: the run, its main numbers and its two timings."""

    name: str
    run_id: str
    auc: float
    caught: int
    flagged: int
    saving: float
    run_seconds: float  # train, score, save and load the model (end_to_end)
    record_seconds: float  # build the record: fingerprint, chart, report (run_record)
    send_seconds: float  # send it and the model file to the server (log_record)


def run_sweep(
    orders: pd.DataFrame,
    tracker: Tracker | None = None,
    sweep_id: str | None = None,
    csv_path: Path | None = None,
    print_lines: bool = True,
) -> list[SweepRun]:
    """Step 3: train, score and record the 20 runs on the validation months.

    In:  all orders (the exam months are dropped here), the tracker (None = MLflow), a name
         for this sweep (None = the date and time now), an optional CSV file to fill as well.
    Out: one SweepRun per run, in the order they ran.
    """
    tracker = tracker or import_mlflow()
    sweep_id = sweep_id or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    known = validation_orders(orders)
    git = git_state()  # the code does not change during the sweep: ask git once
    runs = []
    with tempfile.TemporaryDirectory(prefix="orbit-sweep-") as folder:  # deleted at the end
        all_settings = grid(Path(folder))
        for number, settings in enumerate(all_settings, start=1):
            name = run_name(settings)
            start = time.perf_counter()
            result = end_to_end(settings, known)
            middle = time.perf_counter()
            record = run_record(result, name, "validation", git, {"sweep": sweep_id})
            built = time.perf_counter()
            run_id = log_record(record, settings.model_file, tracker)
            end = time.perf_counter()
            if csv_path is not None:
                append_csv(record, csv_path)
            e = result.evaluation
            run = SweepRun(
                name=name,
                run_id=run_id,
                auc=e.auc,
                caught=e.caught_in_top,
                flagged=e.flagged,
                saving=e.saving,
                run_seconds=middle - start,
                record_seconds=built - middle,
                send_seconds=end - built,
            )
            runs.append(run)
            if print_lines:
                print(
                    f"{number:2d}/{len(all_settings)}  {name:<36} AUC {run.auc:.4f}"
                    f"  caught {run.caught} of {run.flagged:,}  saving R$ {run.saving:>7,.0f}"
                    f"  run {run.run_seconds:.2f} s  tracking"
                    f" {run.record_seconds + run.send_seconds:.2f} s"
                )
    return runs


def overhead_lines(runs: Sequence[SweepRun]) -> list[str]:
    """The cost of tracking: medians over the runs, in seconds and as a share of a run."""
    run = statistics.median(r.run_seconds for r in runs)
    record = statistics.median(r.record_seconds for r in runs)
    send = statistics.median(r.send_seconds for r in runs)
    both = statistics.median(r.record_seconds + r.send_seconds for r in runs)
    line = (
        f"median of {len(runs)} runs: training, scoring, saving {run:.2f} s;"
        f" tracking {both:.2f} s (record {record:.2f} s + sending {send:.2f} s),"
        f" {both / run:.0%} of a run"
    )
    return [line]


def runs_table(frame: pd.DataFrame) -> str:
    """Turn the pandas table of search_runs into a readable text table."""
    if frame.empty:
        return "(no runs found)"
    shown = frame[[c for c in TABLE_COLUMNS if c in frame.columns]].rename(columns=TABLE_COLUMNS)
    formats = {"AUC": "{:.4f}", "caught": "{:.0f}", "saving R$": "{:,.0f}", "ECE": "{:.4f}"}
    for column, pattern in formats.items():
        if column in shown:
            shown[column] = shown[column].map(pattern.format)
    return shown.to_string(index=False)


def last_sweep(mlflow: Any) -> str:
    """The name of the newest sweep on the server: the "sweep" tag of the newest sweep run."""
    newest = mlflow.search_runs(
        experiment_names=[EXPERIMENT],
        filter_string="tags.period = 'validation'",
        order_by=["attributes.start_time DESC"],
        max_results=1,
    )
    if newest.empty:
        raise SystemExit("no sweep on the server yet: run the sweep first")
    return str(newest["tags.sweep"].iloc[0])


def compare(mlflow: Any, sweep_id: str | None = None) -> pd.DataFrame:
    """Step 4: the runs of one sweep (default: the newest), best first, from the server."""
    sweep_id = sweep_id or last_sweep(mlflow)
    frame: pd.DataFrame = mlflow.search_runs(
        experiment_names=[EXPERIMENT],
        filter_string=f"tags.sweep = '{sweep_id}' AND tags.period = 'validation'",
        order_by=ORDER_BY,
    )
    return frame


def exam(mlflow: Any, orders: pd.DataFrame, sweep_id: str | None = None) -> pd.DataFrame:
    """Step 5: the best validation run of the sweep, once, on the exam, next to the model of
    the course. Returns the two exam runs as search_runs gives them."""
    best = compare(mlflow, sweep_id).iloc[0]  # the first row: the highest saving
    sweep_id = str(best["tags.sweep"])
    params = {k.removeprefix("params."): v for k, v in best.items() if k.startswith("params.")}
    chosen = settings_from_params(params)  # the way back, from text to Settings
    git = git_state()
    exam_ids = []
    with tempfile.TemporaryDirectory(prefix="orbit-exam-") as folder:
        candidates = [
            ("exam: " + run_name(chosen), chosen, {"chosen_from": str(best["run_id"])}),
            ("exam: the model of the course", Settings(), {}),
        ]
        for number, (name, settings, tags) in enumerate(candidates, start=1):
            # The exam cut (1 June 2018) and a temporary model file; everything else as chosen.
            settings = replace(
                settings, cut_date=CUT_DATE, model_file=Path(folder) / f"exam_{number}.joblib"
            )
            result = end_to_end(settings, orders)
            record = run_record(result, name, "exam", git, {"sweep": sweep_id} | tags)
            exam_ids.append(log_record(record, settings.model_file, mlflow))
    ids = ", ".join(f"'{run_id}'" for run_id in exam_ids)
    frame: pd.DataFrame = mlflow.search_runs(
        experiment_names=[EXPERIMENT],
        filter_string=f"attributes.run_id IN ({ids})",
        order_by=ORDER_BY,
    )
    return frame


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the options of the command (argv=None: the words typed after it)."""
    parser = argparse.ArgumentParser(
        prog="python -m orbit.models.delivery.sweep",
        description="Twenty recorded runs of the late-delivery model on the validation months.",
    )
    parser.add_argument("--compare", action="store_true", help="only print the last sweep")
    parser.add_argument("--exam", action="store_true", help="score the winner on the exam")
    parser.add_argument("--csv", type=Path, help="also append each run to this CSV file")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    """The command: run the sweep and compare, or only compare, or take the winner to the exam."""
    args = parse_args(argv)
    mlflow = import_mlflow()
    check_server()
    if args.exam:
        print(runs_table(exam(mlflow, load_examples())))
        return
    if not args.compare:
        runs = run_sweep(load_examples(), mlflow, csv_path=args.csv)
        print("\n".join(overhead_lines(runs)))
        print()
    print("the last sweep, from mlflow.search_runs, best first:")
    print(runs_table(compare(mlflow)))


if __name__ == "__main__":
    main()
