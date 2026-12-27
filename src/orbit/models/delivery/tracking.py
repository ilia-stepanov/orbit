"""Record every training run of the late-delivery model: settings, scores, code, data, files.

From 'Track every experiment'. Before this file, the only record of a training run was what
the terminal printed, and the terminal forgets. After twenty runs nobody could say which
alpha gave which score, which version of the code trained the model in models/delivery/, or
whether the data had changed in between. Now one call writes all of it to an MLflow tracking
server, where it can be searched, compared and shared.

How to use it, from the project folder (~/orbit). First start the tracking server in a second
terminal (full MLflow in its own throw-away environment made by uv, never installed into the
project; see the page for why):

    MLFLOW_DISABLE_AGENT_HINT=1 uvx --from 'mlflow==3.19.0' mlflow server \\
        --backend-store-uri sqlite:///data/mlflow/mlflow.db \\
        --artifacts-destination data/mlflow/artifacts --host 127.0.0.1 --port 5050

Then, in the first terminal, tell the client where the server is and train with --track:

    export MLFLOW_TRACKING_URI=http://127.0.0.1:5050
    uv run python -m orbit.models.delivery.train --track          # one recorded run
    uv run python -m orbit.models.delivery.sweep                  # twenty recorded runs

Or from your own code (the tests pass a fake in place of MLflow, so they need no server):

    from orbit.models.delivery.tracking import run_record, log_record
    record = run_record(result)            # result = end_to_end(settings): what WOULD be logged
    run_id = log_record(record, result.trained.settings.model_file)

What this file does:
    1. git_state(): which commit of the code is checked out, whether files under src/ were
       changed since that commit (a "dirty" tree: the commit alone would not rebuild the
       model), and a fingerprint of the code itself.
    2. data_fingerprint(): a short code computed from every row and column the run used;
       the same data always gives the same code, and any changed value gives another.
    3. text_chart(): a small table drawn with characters, the exam cut into ten groups from the
       riskiest orders down, with the late orders of each group as a bar.
    4. run_record(): from the result of a run (end_to_end of train.py) to a RunRecord, the four
       things MLflow stores: params (every field of Settings), metrics (every number of
       evaluate()), tags (git, data, period) and text files. Pure: it logs nothing.
    5. log_record(): opens a run on the server and writes the RunRecord and the model file.
    6. append_csv(): the hand-made alternative, one row per run in a CSV file, to compare.
    7. settings_from_params(): the way back, from a run's params to the Settings that made it.

Words used below:
    experiment tracking  writing down every training run (settings, scores, files) in one
                    place, automatically, so that runs can be compared later
    MLflow          an open-source tool for experiment tracking (and more); its client
                    library sends records to a tracking server
    tracking server a program that stores the runs of many people in a database and serves a
                    web page (the UI) and an API to read them back
    run             one execution of the training code, with everything recorded about it
    experiment      a named group of runs that answer one question ("late-delivery")
    param           a setting of a run, stored as text (MLflow's word: parameter)
    metric          a number measured by a run, stored as a number, so it can be sorted
    tag             a free label of a run (text): the git commit, the data fingerprint
    artifact        a file stored with a run: the model file, a report, a chart
    lineage         where a result came from: which code, which data, which settings
    fingerprint     a short code computed from data (a hash); equal data, equal code
    hash            a function that turns any amount of data into a fixed-length code;
                    SHA-256 is a well-known one
    dirty           a git working tree with changes that are not committed yet
"""

import csv
import hashlib
import os
import subprocess
from contextlib import AbstractContextManager
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Protocol

import numpy as np
import pandas as pd
import sklearn

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.settings import PROJECT, Settings
from orbit.models.delivery.split import TIME_COLUMN

# The experiment every run of the late-delivery model goes into.
EXPERIMENT = "late-delivery"

# The columns that identify an order and its time; the fingerprint covers them and the inputs.
ID_COLUMNS = ("order_id", TIME_COLUMN)


# --- 1. The code: which commit, and was it changed? ---------------------------------------


@dataclass(frozen=True)
class GitState:
    """Which version of the code ran. commit "unknown" when git is missing or not a repository."""

    commit: str  # the full id of the checked-out commit, 40 hexadecimal characters
    dirty: bool  # True if some file under src/ differs from that commit (changed, new, deleted)
    changed_files: int  # how many files under src/ differ (0 for a clean tree)
    src_fingerprint: str  # a hash of every .py file under src/orbit/: same code, same hash


def git_state(folder: Path = PROJECT) -> GitState:
    """Ask git which commit is checked out in `folder` and whether src/ is dirty.

    In:  the project folder.
    Out: a GitState. `git status --porcelain -- src` prints one short line per changed or
         new file under src/ (files that .gitignore lists do not count); no line at all means
         the code is exactly the commit. Only src/ counts, as in the scorecard of 'The eval
         harness and the gate': an unfinished page or lab does not change how a model trains.
         For a dirty tree the commit alone cannot rebuild the model, so the fingerprint of
         src/orbit/ (tree_hash of that page) tells two dirty runs apart.
    """
    from orbit.evals.harness import tree_hash  # the same code fingerprint as the eval scorecard

    src = folder / "src" / "orbit"
    code = tree_hash(src) if src.is_dir() else "unknown"
    try:
        commit = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=folder, capture_output=True, text=True, check=True
        ).stdout.strip()
        status = subprocess.run(
            ["git", "status", "--porcelain", "--", "src"],
            cwd=folder,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):  # no git program, or not a repository
        return GitState("unknown", dirty=True, changed_files=0, src_fingerprint=code)
    changed = [line for line in status.splitlines() if line.strip()]
    return GitState(commit, dirty=bool(changed), changed_files=len(changed), src_fingerprint=code)


# --- 2. The data: a fingerprint of every row the run used ---------------------------------


def data_fingerprint(orders: pd.DataFrame, features: tuple[str, ...]) -> str:
    """A 16-character code that changes whenever any value the run used changes.

    In:  the orders of the run (training and exam together) and the input columns.
    Out: the first 16 hexadecimal characters of a SHA-256 hash of the order ids, purchase
         times, labels and inputs, row by row in the order given.
    Example: the same 96,470 orders give the same code on every run; fix one weight in the
         database and the code is different, so two runs with different data cannot be
         mistaken for each other.

    pandas' hash_pandas_object gives one 64-bit number per row (a hash of the row's values);
    SHA-256 then turns the whole column of those numbers into one code.
    """
    columns = [c for c in ID_COLUMNS if c in orders.columns] + [LABEL, *features]
    row_hashes = pd.util.hash_pandas_object(orders[columns], index=False).to_numpy()
    return hashlib.sha256(row_hashes.tobytes()).hexdigest()[:16]


# --- 3. A chart made of characters --------------------------------------------------------


def text_chart(labels: Any, probabilities: Any, groups: int = 10, width: int = 40) -> str:
    """The orders cut into `groups` groups of equal size, riskiest first, as a text table.

    In:  the labels (1 = late) and the model's probabilities, one per order.
    Out: a title and one line per group; on the exam the first one reads
         "  1   1,861 orders  mean p 0.186  late   143 ( 7.7%) ####...". A good ranking puts
         most late orders, and the longest bars, at the top; the first group is Leo's list
         twice over. The "mean p" next to the share of late orders shows calibration: a
         promise of 0.186 should come true about 19% of the time (here: 7.7%). No plotting
         library is installed, so the chart is text.
    """
    y = np.asarray(labels, dtype=int)
    p = np.asarray(probabilities, dtype=float)
    order = np.argsort(-p, kind="stable")  # riskiest first; "stable": ties keep their order
    parts = np.array_split(order, groups)  # groups of equal size (the last ones 1 smaller)
    late_counts = [int(y[part].sum()) for part in parts]
    longest = max(max(late_counts), 1)
    lines = [f"orders sorted by the model's probability, riskiest first, in {groups} groups"]
    for number, (part, late) in enumerate(zip(parts, late_counts, strict=True), start=1):
        bar = "#" * round(width * late / longest)
        lines.append(
            f"{number:3d}  {len(part):6,} orders  mean p {p[part].mean():.3f}"
            f"  late {late:5,} ({late / len(part):5.1%}) {bar}"
        )
    return "\n".join(lines)


# --- 4. What a run would record -------------------------------------------------------------


@dataclass(frozen=True)
class RunRecord:
    """Everything one run sends to MLflow, before anything is sent (so tests can check it)."""

    name: str  # the run's name in the UI, e.g. "alpha=100, without weight_kg"
    params: dict[str, str]  # every field of Settings, as text
    metrics: dict[str, float]  # every number of the Evaluation, plus time and size
    tags: dict[str, str]  # code (git), data (fingerprint, rows), period, library versions
    texts: dict[str, str] = field(default_factory=dict)  # file name -> text: report, chart


def settings_params(settings: Settings) -> dict[str, str]:
    """Every field of Settings as text, the form in which MLflow stores params.

    The inputs become "distance_km,weight_kg,promised_days", the cut date "2018-06-01", the
    model file a path from the project folder when it is inside it.
    """
    params: dict[str, str] = {}
    for name, value in asdict(settings).items():
        if name == "features":
            params[name] = ",".join(value)
        elif name == "cut_date":
            params[name] = str(pd.Timestamp(value).date())
        elif isinstance(value, Path):
            params[name] = str(
                value.relative_to(PROJECT) if value.is_relative_to(PROJECT) else value
            )
        else:
            params[name] = str(value)
    return params


def settings_from_params(params: dict[str, str]) -> Settings:
    """The way back: rebuild the Settings of a run from its params (all stored as text).

    In:  the params of a run, as search_runs or get_run returns them. A field that is missing
         keeps its default (runs recorded before the field existed).
    Out: Settings equal to the ones that trained that run.
    """
    defaults = Settings()
    values: dict[str, Any] = {}
    for f in fields(Settings):
        if f.name not in params:
            continue
        text = params[f.name]
        default = getattr(defaults, f.name)
        if f.name == "features":
            values[f.name] = tuple(text.split(","))
        elif f.name == "cut_date":
            values[f.name] = pd.Timestamp(text)
        elif isinstance(default, Path):
            values[f.name] = Path(text) if Path(text).is_absolute() else PROJECT / text
        else:
            values[f.name] = type(default)(text)  # "10.0" -> 10.0, "10" -> 10
    return Settings(**values)


def run_record(
    result: Any,
    name: str = "train",
    period: str = "exam",
    git: GitState | None = None,
    extra_tags: dict[str, str] | None = None,
) -> RunRecord:
    """From the result of one run (an EndToEnd of train.py) to everything MLflow will store.

    In:  result      what end_to_end(settings, orders) returned
         name        the run's name in the UI
         period      "exam" when the run was scored on the exam (June to August 2018),
                     "validation" when on the validation months (March to May 2018)
         git         the state of the code; None = ask git now
         extra_tags  more labels, e.g. {"sweep": "..."} for the runs of one sweep
    Out: a RunRecord. Nothing is sent anywhere.
    """
    trained, e = result.trained, result.evaluation
    settings: Settings = trained.settings
    git = git or git_state()
    orders = pd.concat([trained.train, trained.test])
    # The metrics: every number field of the Evaluation, its three properties, time and size.
    metrics = {f.name: float(getattr(e, f.name)) for f in fields(e) if f.name != "threshold"}
    metrics |= {
        "accuracy": e.accuracy,
        "baseline_accuracy": e.baseline_accuracy,
        "saving": e.saving,
        "fit_seconds": trained.fit_seconds,
        "model_bytes": float(result.model_bytes),
    }
    tags = {
        "period": period,
        "git.commit": git.commit,
        "git.dirty": str(git.dirty).lower(),
        "git.changed_files": str(git.changed_files),
        "git.src_fingerprint": git.src_fingerprint,
        "data.fingerprint": data_fingerprint(orders, settings.features),
        "data.train_rows": str(len(trained.train)),
        "data.test_rows": str(len(trained.test)),
        "data.test_first_day": str(trained.test[TIME_COLUMN].min().date()),
        "data.test_last_day": str(trained.test[TIME_COLUMN].max().date()),
        "sklearn.version": sklearn.__version__,
    } | (extra_tags or {})
    # The text files: the report the command prints, and the chart of the ten groups.
    from orbit.models.delivery.train import late_probability, report_lines  # no import cycle

    probabilities = late_probability(trained.model, trained.test, settings.features)
    texts = {
        "report.txt": "\n".join(report_lines(result, metrics=True)) + "\n",
        "chart.txt": text_chart(trained.test[LABEL], probabilities) + "\n",
    }
    return RunRecord(name, settings_params(settings), metrics, tags, texts)


# --- 5. Send it to MLflow -------------------------------------------------------------------


class Tracker(Protocol):
    """The part of MLflow that log_record() uses. The module `mlflow` itself fits it; the
    tests pass a small fake class with the same methods, so they need no server."""

    def set_experiment(self, experiment_name: str) -> Any: ...
    def start_run(self, run_name: str) -> AbstractContextManager[Any]: ...
    def log_params(self, params: dict[str, Any]) -> Any: ...
    def log_metrics(self, metrics: dict[str, float]) -> Any: ...
    def set_tags(self, tags: dict[str, Any]) -> Any: ...
    def log_text(self, text: str, artifact_file: str) -> Any: ...
    def log_artifact(self, local_path: str) -> Any: ...


def import_mlflow() -> Any:
    """Import the MLflow client, quietly, and check that a tracking server is named.

    Two lines that MLflow prints by default are switched off here, unless you set them
    yourself: a note addressed to AI coding assistants on import (MLFLOW_DISABLE_AGENT_HINT)
    and "View run ... at: <link>" after every run (MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT);
    the commands print their own line with the link.
    MLflow is imported here and not at the top of the file, so that train.py without --track
    never loads it (it takes about a second) and the tests never need it.
    """
    os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
    os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")
    if not os.environ.get("MLFLOW_TRACKING_URI"):
        raise SystemExit(
            "MLFLOW_TRACKING_URI is not set. Start the tracking server and run\n"
            "    export MLFLOW_TRACKING_URI=http://127.0.0.1:5050\n"
            "(the project's client, mlflow-skinny, cannot write to a local sqlite file itself)."
        )
    import mlflow

    return mlflow


def check_server(uri: str | None = None, timeout: float = 3.0) -> str:
    """Make sure the tracking server answers, BEFORE training, and return its address.

    Without this check, a stopped server shows up only after training, and MLflow's client
    retries a refused connection several times with growing pauses before giving up.
    """
    import httpx

    uri = uri or os.environ.get("MLFLOW_TRACKING_URI", "")
    try:
        httpx.get(f"{uri.rstrip('/')}/health", timeout=timeout).raise_for_status()
    except httpx.HTTPError as error:
        raise SystemExit(f"no MLflow tracking server answers at {uri!r}: {error}") from error
    return uri


def log_record(
    record: RunRecord,
    model_file: Path | None = None,
    tracker: Tracker | None = None,
    experiment: str = EXPERIMENT,
) -> str:
    """Open a run in `experiment`, write the record and the model file, return the run's id.

    In:  the RunRecord, the model file to store with it (None = no file), the tracker (None =
         the real MLflow client, which needs MLFLOW_TRACKING_URI), the experiment's name.
    Out: the run id, a 32-character code that names the run on the server and in its links.
    """
    tracker = tracker or import_mlflow()
    tracker.set_experiment(experiment)  # creates the experiment the first time
    with tracker.start_run(run_name=record.name) as run:  # the run ends when the block ends
        tracker.log_params(record.params)
        tracker.log_metrics(record.metrics)
        tracker.set_tags(record.tags)
        for file_name, text in record.texts.items():
            tracker.log_text(text, file_name)  # a text becomes a file among the artifacts
        if model_file is not None:
            tracker.log_artifact(str(model_file))  # a copy of the file goes to the server
        run_id: str = run.info.run_id
    return run_id


def run_link(run_id: str, experiment_id: str, uri: str | None = None) -> str:
    """The address of a run's page in the UI, the same link MLflow itself would print."""
    uri = (uri or os.environ.get("MLFLOW_TRACKING_URI", "")).rstrip("/")
    return f"{uri}/#/experiments/{experiment_id}/runs/{run_id}"


def track(result: Any, name: str = "train", period: str = "exam") -> str:
    """Record one run of train.py on the server and return its link (the --track option)."""
    record = run_record(result, name=name, period=period)
    mlflow = import_mlflow()
    run_id = log_record(record, result.trained.settings.model_file, mlflow)
    return run_link(run_id, mlflow.get_run(run_id).info.experiment_id)


# --- 6. The hand-made alternative: a CSV file -----------------------------------------------


def append_csv(record: RunRecord, path: Path) -> None:
    """Add one row for the run to a CSV file (a text table, one line per run), by hand.

    What the row keeps: the name, the params, the metrics and the tags, as text. What it
    cannot keep: the model file, the report and the chart (files do not fit into a cell), and
    a second person on another computer has their own file. The page compares the two.
    """
    row = {"name": record.name}
    row |= {f"params.{k}": v for k, v in record.params.items()}
    row |= {f"metrics.{k}": f"{v:.6g}" for k, v in record.metrics.items()}
    row |= {f"tags.{k}": v for k, v in record.tags.items()}
    new_file = not path.exists()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", newline="") as handle:  # "a": append, keep the rows already there
        writer = csv.DictWriter(handle, fieldnames=list(row))
        if new_file:
            writer.writeheader()  # the first line names the columns
        writer.writerow(row)
