"""What does MLflow's autolog record for the late-delivery model? One fit, recorded by itself.

From 'Track every experiment'. Our own tracking (src/orbit/models/delivery/tracking.py)
writes down exactly what we chose. MLflow can also record a scikit-learn fit with no logging
code at all: autolog. This script runs one fit with it, so you can see what it records and
what it misses.

How to run it, from the project folder (~/orbit), with the database container running, the
MLflow tracking server running and MLFLOW_TRACKING_URI set (see the page):

    uv run python scripts/try_autolog.py

It only reads the database. On the server it adds one run to a separate experiment,
"autolog-try", so the experiment "late-delivery" stays clean.

What the script does:
    1. Loads the orders and splits them as every page does (before / from 1 June 2018).
    2. Turns autolog on for scikit-learn, opens a run and fits the model of the course.
    3. Prints how long the fit took with autolog, how many params it recorded, and its
       metrics.

Words used below:
    autolog         a switch in MLflow that records every fit() of a library (here
                    scikit-learn) by itself: the settings, a few scores and the model
    run             one recorded execution, with its params, metrics, tags and files
    param           a recorded setting (stored as text); metric: a recorded number
    experiment      a named group of runs on the tracking server
"""

import time

from orbit.models.delivery.data import LABEL
from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.split import split_by_time
from orbit.models.delivery.tracking import import_mlflow
from orbit.models.delivery.train import build_pipeline, load_examples


def main() -> None:
    """Fit the model of the course once with autolog on, and print what was recorded."""
    # import_mlflow() of tracking.py checks that MLFLOW_TRACKING_URI is set and keeps MLflow
    # quiet (no note for AI assistants, no "View run" line), then imports it.
    mlflow = import_mlflow()
    # 1. The usual data and split: 77,867 training orders before 1 June 2018.
    train, _exam = split_by_time(load_examples())
    # 2. A separate experiment, then the switch: from here on every fit() is recorded.
    mlflow.set_experiment("autolog-try")
    mlflow.sklearn.autolog()
    start = time.perf_counter()
    with mlflow.start_run(run_name="autolog") as run:
        build_pipeline().fit(train[FEATURES], train[LABEL])
    seconds = time.perf_counter() - start
    # 3. Read back what autolog stored, from the server, as anyone else would.
    data = mlflow.get_run(run.info.run_id).data
    print(f"fit with autolog: {seconds:.2f} s")
    examples = {name: data.params[name] for name in ("model__alpha", "fill__strategy")}
    print(f"{len(data.params)} params, for example {examples}")
    print({name: round(value, 4) for name, value in sorted(data.metrics.items())})


if __name__ == "__main__":
    main()
