"""Plant one realistic bug at a time in the late-delivery model's code, and see which tests fail.

From 'Tests for machine learning code'. A test that never fails proves nothing ('Test the
pipeline' called checking tests by breaking the code "mutation testing"). Each bug below
(a "mutant") is a mistake that really happens in model code; none of them crashes, and most
still give probabilities between 0 and 1. For each one, this script runs the tests of the
model with the bug in place and lists the tests that went red.

How to run it, from the project folder (~/orbit), with the database container running (the
tests only read it):

    uv run python labs/117-tests-for-machine-learning-code/mutants.py           # all bugs
    uv run python labs/117-tests-for-machine-learning-code/mutants.py grams     # one bug

It takes about 2.5 minutes for all of them (most of it starting pytest and loading the
real orders 13 times) and writes results.txt next to this file.

What this script does:
    1. MUTANTS names each bug and the function that plants it. A bug is planted by replacing
       one function of the product with a broken copy, in this Python process only: no file
       of the project is changed, and the next run starts clean.
    2. For each bug it starts a new Python process (so that bugs never mix), plants the bug,
       and runs pytest on the model's test files, collecting the names of the failed tests.
    3. It prints one line per bug: how many tests failed and in which files, and the first
       failed tests by name.

Words used below:
    mutant          a copy of the code with one bug planted on purpose
    caught / killed the tests notice the mutant: at least one goes red
    survived        no test goes red: either the bug does no harm, or a test is missing
    monkeypatching  replacing a function inside a loaded module while the program runs
    subprocess      a second Python program started by this one
"""

import os
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
# The model's test files: the seven older ones and the three of this page. (Listed by name:
# test files that later pages add do not change this experiment.)
TEST_FILES = [
    f"tests/test_delivery_{name}.py"
    for name in (
        "baseline",
        "duration",
        "evaluate",
        "model",
        "split",
        "threshold",
        "train_cli",
        "checks",
        "training",
        "data_and_behavior",
    )
]


# --- 1. The bugs -----------------------------------------------------------------------------
# Each function plants one bug by replacing a function inside a module of the product.


def flipped_label():
    """The label means "on time" instead of "late" (1 - late)."""
    from orbit.models.delivery import data

    original = data.add_late_label
    data.add_late_label = lambda frame: original(frame).assign(late=lambda f: 1 - f["late"])


def _broken_features(change):
    """Replace features_from_items() with a copy whose result goes through `change`."""
    from orbit.models.delivery import features

    original = features.features_from_items
    features.features_from_items = lambda items: change(original(items))


def grams():
    """weight_g / 1000 forgotten: weights in grams under the name weight_kg."""
    _broken_features(lambda f: f.assign(weight_kg=f["weight_kg"] * 1000))


def promised_backwards():
    """purchase - promised instead of promised - purchase: negative promised days."""
    _broken_features(lambda f: f.assign(promised_days=-f["promised_days"]))


def lost_feature():
    """A join that loses promised_days: all missing, so the fill step puts one value in."""
    _broken_features(lambda f: f.assign(promised_days=np.nan))


def degrees():
    """The haversine formula on degrees instead of radians: impossible distances."""
    from orbit.models.delivery import features

    def distance_km(lat1, lng1, lat2, lng2):
        a = (
            np.sin((lat2 - lat1) / 2) ** 2
            + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2
        )
        return 2 * features.EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))

    features.distance_km = distance_km


def random_split():
    """train() splits at random instead of by time (same sizes)."""
    from orbit.models.delivery import train as module

    def split(orders, cut=None, time_column="order_purchase_timestamp"):
        cut = pd.Timestamp(cut) if cut is not None else pd.Timestamp("2018-06-01")
        n_test = int((orders[time_column] >= cut).sum())
        shuffled = orders.sample(frac=1, random_state=0)
        return shuffled.iloc[n_test:], shuffled.iloc[:n_test]

    module.split_by_time = split


def _broken_train(fit):
    """Replace train() with a copy in which `fit(model, train_part, orders, columns)` fits."""
    import time

    from orbit.models.delivery import train as module

    def train(settings=module.DEFAULTS, orders=None):
        if orders is None:
            orders = module.load_examples()
        train_part, test_part = module.split_by_time(orders, settings.cut_date)
        model = module.build_pipeline(settings.alpha)
        columns = list(settings.features)
        start = time.perf_counter()
        fit(model, train_part, orders, columns)
        return module.Trained(settings, model, train_part, test_part, time.perf_counter() - start)

    module.train = train


def fit_on_everything():
    """The model is fitted on all orders, the exam included: a leak."""
    _broken_train(lambda m, part, orders, cols: m.fit(orders[cols], orders["late"]))


def misaligned_labels():
    """The labels are shuffled against the rows (an index lost on the way)."""
    rng = np.random.default_rng(0)  # seeded: the same wrong labels on every run
    _broken_train(lambda m, part, o, cols: m.fit(part[cols], rng.permutation(part["late"])))


def unseeded_sample():
    """Training on a random 90% of the training orders, without a seed."""
    _broken_train(lambda m, part, o, cols: (s := part.sample(frac=0.9), m.fit(s[cols], s["late"])))


def _broken_pipeline(steps):
    """Replace build_pipeline() with one made of `steps(alpha)`."""
    from sklearn.pipeline import Pipeline

    from orbit.models.delivery import train as module

    module.build_pipeline = lambda alpha=1.0: Pipeline(steps(alpha))


def no_scaler():
    """The scaling step forgotten."""
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression

    _broken_pipeline(
        lambda a: [
            ("fill", SimpleImputer(strategy="median")),
            ("model", LogisticRegression(alpha=a)),
        ]
    )


def zero_fill():
    """Missing values filled with 0 instead of the median."""
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    _broken_pipeline(
        lambda a: [
            ("fill", SimpleImputer(strategy="constant", fill_value=0)),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(alpha=a)),
        ]
    )


def alpha_typo():
    """alpha=10000 instead of 1.0 (a typo in a settings file): weights crushed toward 0."""
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler

    _broken_pipeline(
        lambda a: [
            ("fill", SimpleImputer(strategy="median")),
            ("scale", StandardScaler()),
            ("model", LogisticRegression(alpha=a * 10_000)),
        ]
    )


def wrong_column():
    """late_probability() returns the probability of "on time" ([:, 0] instead of [:, 1])."""
    from orbit.models.delivery import train as module

    module.late_probability = lambda model, orders, features=module.FEATURES: np.asarray(
        model.predict_proba(orders[list(features)])[:, 0], dtype=float
    )


MUTANTS = {
    "flipped_label": flipped_label,
    "grams": grams,
    "promised_backwards": promised_backwards,
    "lost_feature": lost_feature,
    "degrees": degrees,
    "random_split": random_split,
    "fit_on_everything": fit_on_everything,
    "misaligned_labels": misaligned_labels,
    "unseeded_sample": unseeded_sample,
    "no_scaler": no_scaler,
    "zero_fill": zero_fill,
    "alpha_typo": alpha_typo,
    "wrong_column": wrong_column,
}


# --- 2. One bug in one process ------------------------------------------------------------------


class Collector:
    """A small pytest plugin: it writes down the node id of every test that failed."""

    def __init__(self):
        self.failed = []

    def pytest_runtest_logreport(self, report):
        if report.failed:  # failed in its setup, its call or its teardown
            self.failed.append(report.nodeid)


def run_one(name: str) -> None:
    """Plant the bug `name`, run the model's tests, print one failed node id per line."""
    MUTANTS[name]()  # plant it BEFORE pytest imports the test files, so they see it
    collector = Collector()
    # -q -p no:cacheprovider: quiet, and leave no .pytest_cache behind; --tb=no: no tracebacks
    pytest.main(
        ["-q", "-p", "no:cacheprovider", "--tb=no", "--no-header", *TEST_FILES], plugins=[collector]
    )
    print("FAILED-TESTS")
    print("\n".join(collector.failed))


# --- 3. All bugs, each in a new process ---------------------------------------------------------


def main(names: list[str]) -> None:
    lines = []
    for name in names:
        # A new Python process per bug: a bug planted in one never leaks into the next.
        done = subprocess.run(
            [sys.executable, __file__, "--one", name],
            check=False,  # a non-zero exit only means "some tests failed": expected here
            capture_output=True,
            text=True,
            cwd=PROJECT,
            env={**os.environ, "ORBIT_REQUIRE_DB": "1"},  # no silent skips
        )
        failed = done.stdout.split("FAILED-TESTS\n", 1)[-1].split()
        by_file = defaultdict(int)
        for node in failed:
            by_file[node.split("::")[0].removeprefix("tests/")] += 1
        files = ", ".join(f"{f} {n}" for f, n in sorted(by_file.items())) or "none: SURVIVED"
        tests = "; ".join(node.split("::")[1] for node in failed[:3])
        lines.append(f"{name:<19} {len(failed):>3} failed  {files}\n{'':<25}{tests}")
        print(lines[-1], flush=True)
    if len(names) == len(MUTANTS):
        (HERE / "results.txt").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        run_one(sys.argv[2])
    else:
        main(sys.argv[1:] or list(MUTANTS))
