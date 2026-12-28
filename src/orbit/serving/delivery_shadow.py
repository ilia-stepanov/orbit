"""Shadow scoring: the challenger judges every order too, in silence, and both answers are logged.

From 'A stronger model takes over'. The registry holds two versions of the late-delivery
model: the champion (the logistic regression), whose answers the shop uses, and a challenger
(LightGBM, boosted trees), which lost the exam and so may not answer anybody. A shadow
deployment lets the challenger see the same live orders as the champion: the service scores
each order with both, sends back ONLY the champion's answer, and writes both probabilities
to a log. When the orders' outcomes are known (weeks later, when the parcels arrived), the
log says how the challenger would have done on real traffic, without any customer being
exposed to it.

It is off unless you switch it on. Start the service with the alias of the shadow model:

    ORBIT_SHADOW_ALIAS=challenger uv run uvicorn orbit.serving.delivery_service:app --port 8120

Every answered order then adds one line to data/shadow/late-delivery.jsonl (or the file named
by ORBIT_SHADOW_LOG). Later, compare the two models on the orders whose outcome is known:

    uv run python -m orbit.serving.delivery_shadow                    # the default log
    uv run python -m orbit.serving.delivery_shadow --log other.jsonl

What this file does:
    1. load_shadow(): at the start of the service, load the version that the alias in
       ORBIT_SHADOW_ALIAS points at (load_in_use() of the registry). If that fails, the
       service starts WITHOUT a shadow and says so: the champion must never wait for it.
    2. Shadow.score(): for orders whose inputs the service already computed, the shadow
       model's probabilities, and one log line per order: the time, the caller's order id,
       both versions and both probabilities, the inputs. Any error is caught and counted: a
       broken challenger can never change or block the champion's answer.
    3. read_log() and compare(): the log against the outcomes from the shop's database (the
       label `late` of load_orders()): for each model the AUC, Leo's list (fair count),
       the calibration error, and how often the two lists agree.

Words used below:
    champion            the version the alias @champion points at: the one whose answers
                        are used
    challenger          a version that wants the champion's place; here @challenger
    shadow deployment   running a second model on the same live requests as the first,
                        logging its answers and using none of them
    JSON lines          a text file with one JSON object (a {"key": value} record) per line;
                        a new answer is one more line at the end, and a reader can start
                        from any line
    outcome             what really happened to the order: late (1) or on time (0), known
                        only after the delivery
    AUC                 the chance that a random late order gets a higher probability than a
                        random on-time order; 0.5 is a coin
    Leo's list          the riskiest 5% of the orders, whom Leo's support team calls; the
                        fair count shares orders tied at the cut ('Grow the tree, then stop it')
    ECE                 expected calibration error: the gap between the promised and the real
                        share of late orders, averaged over ten bins of equal size
"""

import argparse
import json
import logging
import math
import os
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from orbit.models.delivery.evaluate import calibration_error, count_text, fair_caught
from orbit.models.delivery.registry import InUse, load_in_use
from orbit.models.delivery.settings import PROJECT
from orbit.models.delivery.threshold import CALL_SHARE
from orbit.models.delivery.train import late_probability

log = logging.getLogger("uvicorn.error")  # the service's own logger, so lines appear there

# The environment variables that switch the shadow on and say where its log goes.
SHADOW_ALIAS_ENV = "ORBIT_SHADOW_ALIAS"  # e.g. "challenger"; unset or empty = no shadow
SHADOW_LOG_ENV = "ORBIT_SHADOW_LOG"  # a file path; unset = SHADOW_LOG
# data/ is git-ignored: the log holds real orders, and it grows with every request.
SHADOW_LOG = PROJECT / "data" / "shadow" / "late-delivery.jsonl"


def now() -> str:
    """The time now in UTC (world time), to the millisecond: 2026-12-27T10:15:00.123+00:00."""
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def number_or_none(value: Any) -> float | None:
    """A number for JSON: NaN (unknown) becomes None (null), because JSON has no NaN."""
    return None if value is None or (isinstance(value, float) and math.isnan(value)) else value


@dataclass
class Shadow:
    """The shadow model and its log. Not frozen: it counts what it wrote and what failed."""

    in_use: InUse  # the shadow version, as load_in_use() gave it (model, version, run, ...)
    path: Path  # the JSON-lines log it appends to
    written: int = 0  # log lines written since the service started
    failed: int = 0  # requests whose shadow scoring failed (the champion answered anyway)

    def score(
        self,
        order_ids: Sequence[str | None],
        features: pd.DataFrame,
        served: np.ndarray,
        served_by: InUse,
    ) -> None:
        """Judge the same orders with the shadow model and append one log line per order.

        In:  the callers' order ids (None if not given), the inputs the service computed for
             the champion (one row per order, the same order), the champion's probabilities,
             and the champion itself (for its version).
        Out: nothing. The answer to the caller does not depend on anything here; an error
             is logged and counted, never raised.
        """
        try:
            used = list(self.in_use.model.feature_names_in_)  # the inputs this version reads
            shadow_p = late_probability(self.in_use.model, features, used)
            stamp = now()
            lines = []
            for order_id, (_, row), p_served, p_shadow in zip(
                order_ids, features.iterrows(), served, shadow_p, strict=True
            ):
                record = {
                    "time": stamp,
                    "order_id": order_id,
                    "served": {
                        "alias": served_by.alias,
                        "version": served_by.version,
                        "run_id": served_by.run_id,
                        "p": float(p_served),
                    },
                    "shadow": {
                        "alias": self.in_use.alias,
                        "version": self.in_use.version,
                        "run_id": self.in_use.run_id,
                        "p": float(p_shadow),
                    },
                    "inputs": {name: number_or_none(float(row[name])) for name in features},
                }
                lines.append(json.dumps(record))
            # One write per request, in append mode ("a"): the new lines go at the end. On
            # Linux a single write of a few kilobytes to a file opened for appending is not
            # mixed with another process's write, so several workers may share one log.
            with self.path.open("a") as handle:
                handle.write("\n".join(lines) + "\n")
            self.written += len(lines)
        except Exception as error:  # anything at all: the champion's answer must go out
            self.failed += 1
            # exc_info=True adds the traceback (where it failed) to the warning
            log.warning(
                "shadow scoring failed (%s); the champion answered alone", error, exc_info=True
            )


def load_shadow(
    alias: str | None = None, path: Path | None = None, loader: Any = load_in_use
) -> Shadow | None:
    """Step 1: the shadow model named by ORBIT_SHADOW_ALIAS, or None if it is off or fails.

    In:  alias   the alias to load (None = read ORBIT_SHADOW_ALIAS; empty = off)
         path    the log file (None = ORBIT_SHADOW_LOG, else SHADOW_LOG)
         loader  the function that loads a version by alias (the tests pass a fake)
    Out: a Shadow, or None. A shadow that cannot be loaded (no registry, a wrong alias) is a
         warning, not a reason to keep the champion from starting.
    """
    alias = os.environ.get(SHADOW_ALIAS_ENV, "") if alias is None else alias
    if not alias:
        return None
    path = path or Path(os.environ.get(SHADOW_LOG_ENV) or SHADOW_LOG)
    try:
        in_use = loader(alias)
        path.parent.mkdir(parents=True, exist_ok=True)
    except Exception as error:
        log.warning("no shadow: @%s could not be loaded (%s)", alias, error, exc_info=True)
        return None
    log.info("shadow: @%s version %s, logging to %s", alias, in_use.version, path)
    return Shadow(in_use, path)


# --- Reading the log, and comparing the two models -------------------------------------------


def read_log(path: Path) -> pd.DataFrame:
    """The shadow log as a table: one row per logged order.

    Out: columns time, order_id, served_version, served_p, shadow_version, shadow_p. A line
         that is not valid JSON (for example the last line of a log that is being written)
         is skipped.
    """
    rows = []
    with path.open() as handle:
        for line in handle:
            try:
                r = json.loads(line)
            except json.JSONDecodeError:
                continue
            rows.append(
                {
                    "time": r["time"],
                    "order_id": r["order_id"],
                    "served_version": r["served"]["version"],
                    "served_p": r["served"]["p"],
                    "shadow_version": r["shadow"]["version"],
                    "shadow_p": r["shadow"]["p"],
                }
            )
    columns = ["time", "order_id", "served_version", "served_p", "shadow_version", "shadow_p"]
    return pd.DataFrame(rows, columns=columns)  # the columns are there even with no rows


def auc(labels: np.ndarray, scores: np.ndarray) -> float:
    """ROC-AUC (scikit-learn's roc_auc_score): 0.5 is a coin, 1.0 ranks every late order first."""
    from sklearn.metrics import roc_auc_score

    return float(roc_auc_score(labels, scores))


def compare(logged: pd.DataFrame, outcomes: pd.Series, share: float = CALL_SHARE) -> dict:
    """Step 3: the served model against the shadow model, on the logged orders with an outcome.

    In:  the table of read_log(), the outcomes (index order_id, values 1 = late, 0 = on time)
         and the share of orders Leo's team calls.
    Out: a dict with the counts (logged, known, late), and for "served" and "shadow" the AUC,
         Leo's list (fair count) and ECE, plus "both_on_list" (orders on both lists) and
         "mean_gap" (the mean of |p_served - p_shadow|). An order logged twice counts once:
         its last line wins.
    """
    last = logged.dropna(subset=["order_id"]).drop_duplicates("order_id", keep="last")
    known = last[last["order_id"].isin(outcomes.index)]
    y = outcomes.loc[known["order_id"]].to_numpy().astype(int)
    flagged = round(share * len(known))
    result: dict[str, Any] = {
        "logged": len(logged),
        "known": len(known),
        "late": int(y.sum()),
        "flagged": flagged,
    }
    if len(known) == 0 or y.min() == y.max():  # nothing to compare without both outcomes
        return result
    for side in ("served", "shadow"):
        p = known[f"{side}_p"].to_numpy()
        result[side] = {
            "version": str(known[f"{side}_version"].iloc[-1]),
            "auc": auc(y, p),
            "leo": fair_caught(y, p, flagged),
            "ece": calibration_error(y, p),
            "mean_p": float(p.mean()),
        }
    # How much the two lists of Leo's team overlap (ties broken by position here: an overlap
    # of two lists needs a list, not an expected count).
    served_list = set(np.argsort(-known["served_p"].to_numpy(), kind="stable")[:flagged])
    shadow_list = set(np.argsort(-known["shadow_p"].to_numpy(), kind="stable")[:flagged])
    result["both_on_list"] = len(served_list & shadow_list)
    result["mean_gap"] = float(np.abs(known["served_p"] - known["shadow_p"]).mean())
    return result


def report_lines(result: dict) -> list[str]:
    """The comparison as printed lines."""
    first = (
        f"logged orders {result['logged']:,}; with a known outcome {result['known']:,}"
        f" ({result['late']:,} late); Leo's list {result['flagged']:,} calls"
    )
    lines = [first]
    if "served" not in result:
        return [*lines, "not enough known outcomes to compare yet"]
    for side, words in (("served", "served (answered)"), ("shadow", "shadow (silent)  ")):
        r = result[side]
        lines.append(
            f"  {words} version {r['version']:>3}: AUC {r['auc']:.4f}, Leo's list"
            f" {count_text(r['leo'])}, ECE {r['ece']:.4f}, mean probability {r['mean_p']:.2%}"
        )
    lines.append(
        f"  on both lists: {result['both_on_list']:,} of {result['flagged']:,};"
        f" mean gap between the two probabilities {result['mean_gap']:.4f}"
    )
    return lines


def main(argv: Sequence[str] | None = None) -> None:
    """The command: read the log, fetch the outcomes from the database, print the comparison."""
    parser = argparse.ArgumentParser(
        prog="python -m orbit.serving.delivery_shadow",
        description="Compare the served and the shadow model on orders whose outcome is known.",
    )
    parser.add_argument("--log", type=Path, default=SHADOW_LOG, help="the shadow log to read")
    args = parser.parse_args(argv)
    from orbit.models.delivery.data import LABEL, load_orders  # only the command needs the DB

    orders = load_orders()
    outcomes = orders.set_index("order_id")[LABEL]
    print("\n".join(report_lines(compare(read_log(args.log), outcomes))))


if __name__ == "__main__":
    main()
