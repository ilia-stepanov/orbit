"""Threads and graphics cards: one trap with threads, and how fast the libraries train on a
graphics card (GPU) against the processor (CPU) on our orders.

Run (from the project folder, ~/orbit), with the database container running. Put the number
of a FREE graphics card after CUDA_VISIBLE_DEVICES (never 0: GPU 0 is the owner's; check with
`nvidia-smi` that it is empty):

    CUDA_VISIBLE_DEVICES=1 OPENBLAS_NUM_THREADS=1 uv run python labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py

It takes about three minutes. It reads the shop's database (only reads). Without
CUDA_VISIBLE_DEVICES it runs part 1 only and refuses the GPU part, because the libraries
would otherwise take GPU 0. CatBoost gets allow_writing_files=False (no catboost_info/).

What the script does:
    1. The thread trap: XGBoost asked for 8 threads (n_jobs=8), run in a fresh Python process
       twice, once with the environment variable OMP_NUM_THREADS=1 and once without it.
       Medians of 3 fits of 300 trees of depth 4 on the 57,317 fit orders.
    2. GPU against CPU: 300 trees (depth 4, or 15 leaves for LightGBM), rate 0.05, on the
       57,317 fit orders and on the same orders copied 20 times (1,146,340 rows, made only to
       see how the times grow), for
         XGBoost   CPU (8 threads) and device="cuda"
         LightGBM  CPU (8 threads) and device_type="gpu" (its OpenCL version)
         CatBoost  CPU (thread_count=8) and task_type="GPU"
       The first run on a GPU includes starting it up and is shown alone; then the median of
       3 runs. The validation AUC (March to May) of the models trained on the fit orders.

Words used below:
    GPU, graphics card   a chip with thousands of small cores, made for many identical sums
                         at once; ours are Tesla V100 cards ("compute capability" 7.0, the
                         version of its instruction set, also called SM 70)
    CUDA                 NVIDIA's way to run programs on its graphics cards; a library must be
                         built for the card's compute capability to run on it
    OpenCL               another, vendor-neutral way to run programs on graphics cards; the
                         LightGBM wheel on PyPI includes its OpenCL version (device_type="gpu")
    OMP_NUM_THREADS      an environment variable read by OpenMP, the thread pool that
                         XGBoost and scikit-learn use
"""

import os
import subprocess
import sys
from pathlib import Path

import catboost
import lightgbm
import pandas as pd
import xgboost

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so that `import common` works

from common import blocks, median_seconds

from orbit.models.delivery.features import FEATURES
from orbit.models.delivery.train import load_examples
from scratch.metrics.roc import roc_auc_by_ranks

COPIES = 20  # the bigger table: the fit orders copied 20 times
# the errors a library raises when it was built without support for the graphics card
FAILURES = (xgboost.core.XGBoostError, lightgbm.basic.LightGBMError, catboost.CatBoostError)


def fit_and_val():
    """The fit orders (before March 2018) and the validation months (March to May 2018)."""
    return blocks(load_examples(), "2018-03-01", "2018-06-01")


def child() -> None:
    """Part 1, inside a fresh process: time XGBoost with n_jobs=8 and print the median."""
    fit, _ = fit_and_val()
    seconds = median_seconds(
        lambda: xgboost.XGBClassifier(
            n_estimators=300, max_depth=4, learning_rate=0.05, n_jobs=8
        ).fit(fit[FEATURES], fit["late"])
    )
    print(f"{seconds:.3f}")


def part1() -> None:
    print("1. The thread trap: XGBoost with n_jobs=8, in a fresh process each time")
    for label, value in (("OMP_NUM_THREADS=1", "1"), ("OMP_NUM_THREADS not set", None)):
        env = {k: v for k, v in os.environ.items() if k != "OMP_NUM_THREADS"}
        if value is not None:
            env["OMP_NUM_THREADS"] = value
        out = subprocess.run(
            [sys.executable, __file__, "--child"],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        print(
            f"   {label:<26} fit {float(out.stdout.strip().splitlines()[-1]):.3f} s (median of 3)",
            flush=True,
        )


def models(device: str):
    """The three libraries, 300 trees, rate 0.05, on the CPU (8 threads) or on the GPU."""
    gpu = device == "gpu"
    return {
        "XGBoost": xgboost.XGBClassifier(
            n_estimators=300,
            max_depth=4,
            learning_rate=0.05,
            n_jobs=8,
            device="cuda" if gpu else "cpu",
        ),
        "LightGBM": lightgbm.LGBMClassifier(
            n_estimators=300,
            num_leaves=15,
            learning_rate=0.05,
            n_jobs=8,
            verbose=-1,
            device_type="gpu" if gpu else "cpu",
        ),
        "CatBoost": catboost.CatBoostClassifier(
            iterations=300,
            depth=4,
            learning_rate=0.05,
            thread_count=8,
            verbose=0,
            allow_writing_files=False,
            task_type="GPU" if gpu else "CPU",
            boost_from_average=True,
        ),
    }


def part2() -> None:
    print("\n2. GPU against CPU: 300 trees, rate 0.05 (fit times; medians of 3 after a first run)")
    fit, val = fit_and_val()
    tables = {
        f"{len(fit):,} rows": (fit[FEATURES], fit["late"]),
        f"{len(fit) * COPIES:,} rows": (
            pd.concat([fit[FEATURES]] * COPIES),
            pd.concat([fit["late"]] * COPIES),
        ),
    }
    for library in ("XGBoost", "LightGBM", "CatBoost"):
        for size, (X, y) in tables.items():
            for device in ("cpu", "gpu"):
                model = models(device)[library]
                try:
                    first = median_seconds(lambda m=model, a=X, b=y: m.fit(a, b), repeats=1)
                except FAILURES as error:  # a library built without support for this card
                    reason = str(error).strip().splitlines()[0][:90]
                    print(f"   {library:<9} {device} {size:>16}: failed: {reason}", flush=True)
                    continue
                seconds = median_seconds(lambda m=model, a=X, b=y: m.fit(a, b))
                auc = ""
                if size.startswith(f"{len(fit):,}"):
                    auc = f"  validation AUC {roc_auc_by_ranks(val['late'], model.predict_proba(val[FEATURES])[:, 1]):.4f}"
                print(
                    f"   {library:<9} {device} {size:>16}: first run {first:7.2f} s, "
                    f"then {seconds:7.3f} s{auc}",
                    flush=True,
                )


def main() -> None:
    if "--child" in sys.argv:
        child()
        return
    part1()
    if not os.environ.get("CUDA_VISIBLE_DEVICES"):
        print("\n2. skipped: start the script with CUDA_VISIBLE_DEVICES=<a free GPU> (never 0)")
        return
    print(f"\n   CUDA_VISIBLE_DEVICES={os.environ['CUDA_VISIBLE_DEVICES']}")
    part2()


if __name__ == "__main__":
    main()
