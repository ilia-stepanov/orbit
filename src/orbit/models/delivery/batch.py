"""Judge every open order at once, on a schedule: the batch way to serve the late-delivery model.

From 'Online or batch?'. 'A prediction service' answers one order when a program asks
(online). This file gives the same predictions the other way: once a night, for every order
that is still on its way, written to a table that the shop and Leo's team read the next
morning (batch). Both ways use the same model (the champion of the registry) and the same
feature code as training, so the same order gets the same probability either way.

Run it from the project folder (~/orbit). It reads the shop's database and writes one table,
ml.late_delivery_predictions, in the same database. The day is the "logical date" of 'Idempotency:
safe to run twice': the day of data the run is for, not the day it runs. A cron line (see
'Run it every night: cron') would run it at night for yesterday, which is what it does without
--day:

    uv run python -m orbit.models.delivery.batch --day 2018-06-01            # judge, write
    uv run python -m orbit.models.delivery.batch --day 2018-06-01 --dry-run  # judge, write nothing
    uv run python -m orbit.models.delivery.batch --day 2018-06-01 --show 5   # and the 5 likeliest

To remove everything it wrote: DROP SCHEMA ml CASCADE; (in psql).

What the program does:
    1. Loads the model in use once: load_in_use() of the registry (the champion, or its local
       copy when the registry does not answer), with its stamp (name, version, run).
    2. Sends ONE query to the database: the training query ITEM_ROWS_SQL of features.py, with
       only its WHERE part changed from "delivered orders" to "orders open at the end of the
       day" (placed by midnight, not canceled, not yet delivered, placed in the last 60 days).
       One row per item, in exactly the shape training reads.
    3. features_from_items(), the training code, turns the items into the three inputs of
       every order (distance_km, weight_kg, promised_days), for all orders at once.
    4. late_probability(), the trained pipeline, judges all orders in one call.
    5. Writes the answers into ml.late_delivery_predictions, one row per order with the day,
       the probability, the inputs, the stamp and the time of scoring. In ONE transaction it
       deletes the day's old rows and inserts the new ones: running the same day twice gives
       the same rows, and a crash in the middle leaves the table as it was (the partition
       overwrite of 'Idempotency: safe to run twice', inside a table).
    6. Prints how many orders, how long each step took, and the stamp.

Words used below:
    online inference   a prediction made when a program asks for it, for one order (or a few)
    batch inference    predictions made for many orders at once, ahead of time, and stored
    precomputed        made before anyone asks; the reader looks the answer up in a table
    open order         an order that was placed and is not delivered yet
    logical date       the day of data a run is for ('Idempotency: safe to run twice')
    partition          the part of a table (or a lake) that one run is responsible for: here
                       all rows of one day; a run replaces its partition as a whole
    transaction        a group of database changes that happen all together or not at all
                       ('Transactions and isolation')
    COPY               PostgreSQL's fast way to load many rows in one go ('Meet the data')
    stamp              name, version and run of the model that made a prediction
                       ('Which model is the real one? A registry')
"""

import argparse
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from orbit.data.shop_db import connect
from orbit.models.delivery.features import FEATURES, ITEM_ROWS_SQL, features_from_items
from orbit.models.delivery.registry import InUse, load_in_use
from orbit.models.delivery.train import late_probability

# The shop's clock: purchase times in the database are local times in Brazil.
SHOP_TIME = ZoneInfo("America/Sao_Paulo")
# An order placed this many days ago and still not delivered is a case for customer support,
# not for a forecast (1,107 orders of the shop still say "shipped", some since 2016): it is
# left out, so the night's list does not fill up with parcels that were lost long ago.
OPEN_WINDOW_DAYS = 60
# "Open at the end of the day": the WHERE part that replaces the training query's. as_of is
# midnight after the logical date. The final status in our copy of the shop says what happened
# later; an order delivered after as_of was still on its way at as_of, so it counts as open.
# Canceled and unavailable orders are left out: the shop does not say when they were canceled.
OPEN_ORDERS_WHERE = f"""
WHERE o.order_status NOT IN ('canceled', 'unavailable')
  AND o.order_purchase_timestamp < %(as_of)s
  AND o.order_purchase_timestamp >= %(as_of)s - interval '{OPEN_WINDOW_DAYS} days'
  AND (o.order_delivered_customer_date IS NULL
       OR o.order_delivered_customer_date >= %(as_of)s)
"""

# The table the shop reads. One row per order and day; the key (day, order_id) makes a second
# run of the same day replace, never add. scored_at is the clock time of the run: the reader
# needs it to know how old a prediction is (it is the one column that differs between two runs
# of the same day, on purpose).
TABLE = "ml.late_delivery_predictions"
TABLE_SQL = f"""
CREATE SCHEMA IF NOT EXISTS ml;
CREATE TABLE IF NOT EXISTS {TABLE} (
    day              date        NOT NULL,
    order_id         text        NOT NULL,
    late_probability float8      NOT NULL,
    distance_km      float8,
    weight_kg        float8,
    promised_days    float8      NOT NULL,
    model            text        NOT NULL,
    model_version    text        NOT NULL,
    run_id           text        NOT NULL,
    scored_at        timestamptz NOT NULL,
    PRIMARY KEY (day, order_id)
);
CREATE INDEX IF NOT EXISTS late_delivery_predictions_order ON {TABLE} (order_id, day);
"""
# The columns we write, in this order.
COLUMNS = [
    "day",
    "order_id",
    "late_probability",
    *FEATURES,
    "model",
    "model_version",
    "run_id",
    "scored_at",
]


class SimulatedCrash(RuntimeError):
    """Raised on purpose by write_predictions(crash_after=n), to show a crash mid-write."""


def open_items_sql(items_sql: str = ITEM_ROWS_SQL) -> str:
    """The training query, with its WHERE part swapped for OPEN_ORDERS_WHERE.

    In:  the training query (one row per item of a delivered order).
    Out: the same query for the orders open at %(as_of)s. Everything before WHERE (the zip
         positions, the columns, the joins, the promised days in SQL) and the ORDER BY after it
         stay exactly as training has them: one code for the inputs, not two.
    If the training query no longer has one WHERE and one ORDER BY, this raises instead of
    guessing (tests/test_delivery_batch.py checks it on every run).
    """
    if items_sql.count("\nWHERE ") != 1 or items_sql.count("\nORDER BY ") != 1:
        raise ValueError("the training query must have exactly one WHERE and one ORDER BY line")
    head, _, rest = items_sql.partition("\nWHERE ")
    _, _, order_by = rest.partition("\nORDER BY ")
    return f"{head}{OPEN_ORDERS_WHERE}ORDER BY {order_by}"


def as_of(day: date) -> datetime:
    """Midnight after the logical date: the moment the night's list describes."""
    return datetime.combine(day + timedelta(days=1), datetime.min.time())


def load_open_items(day: date, conn: Any = None) -> pd.DataFrame:
    """Step 2: one row per item of every order open at the end of `day`.

    In:  the logical date, and optionally an open connection (else one is opened and closed).
    Out: a DataFrame with the columns of the training query (order_id, promised_days,
         weight_g, customer_lat, customer_lng, seller_lat, seller_lng).
    """
    if conn is None:
        with connect() as own_conn:
            return load_open_items(day, own_conn)
    cursor = conn.execute(open_items_sql(), {"as_of": as_of(day)})
    columns = [column.name for column in cursor.description]
    items = pd.DataFrame(cursor.fetchall(), columns=columns)
    # NULL numbers arrive as None; to_numeric makes them NaN, as load_features() does.
    numbers = [c for c in columns if c != "order_id"]
    items[numbers] = items[numbers].apply(pd.to_numeric)
    return items


def score(items: pd.DataFrame, model: Any) -> pd.DataFrame:
    """Steps 3 and 4: the three inputs and the probability of every order, all at once.

    In:  item rows (the shape of the training query) and a trained pipeline.
    Out: one row per order (index order_id) with the columns of FEATURES and
         late_probability. An empty input gives an empty table with the same columns.
    """
    if items.empty:
        return pd.DataFrame(columns=[*FEATURES, "late_probability"], dtype=float)
    features = features_from_items(items)  # the training code: one row per order
    # The inputs this version was trained on (a version without weight_kg gets two).
    used = list(model.feature_names_in_)
    features["late_probability"] = late_probability(model, features, used)
    return features


def rows_for_table(
    scored: pd.DataFrame, day: date, stamp: dict[str, str], scored_at: datetime
) -> list[tuple[Any, ...]]:
    """The answers as rows of the table, in the order of COLUMNS. NaN becomes NULL."""
    rows = []
    for order_id, values in scored.iterrows():
        inputs = [None if pd.isna(values[name]) else float(values[name]) for name in FEATURES]
        rows.append(
            (
                day,
                order_id,
                float(values["late_probability"]),
                *inputs,
                stamp["model"],
                stamp["version"],
                stamp["run_id"],
                scored_at,
            )
        )
    return rows


def write_predictions(
    conn: Any, rows: Sequence[tuple[Any, ...]], day: date, crash_after: int | None = None
) -> tuple[int, int]:
    """Step 5: replace the day's rows of the table with `rows`, in one transaction.

    In:  an open connection, the rows (rows_for_table), the logical date, and crash_after
         (None normally; a number n raises SimulatedCrash after n rows were sent, to show
         that a crash leaves the table as it was).
    Out: (rows deleted, rows inserted).
    With a connection in autocommit mode (as run() opens it), the block below is one real
    transaction, committed when it ends; on a connection that is already inside a
    transaction, psycopg makes it a savepoint, and the caller commits.
    """
    with conn.transaction():  # all or nothing: a crash rolls the whole block back
        conn.execute(TABLE_SQL)
        deleted = conn.execute(f"DELETE FROM {TABLE} WHERE day = %s", (day,)).rowcount
        with (
            conn.cursor() as cursor,
            cursor.copy(f"COPY {TABLE} ({', '.join(COLUMNS)}) FROM STDIN") as copy,
        ):
            for number, row in enumerate(rows):
                if crash_after is not None and number == crash_after:
                    raise SimulatedCrash(f"stopped on purpose after {number:,} rows")
                copy.write_row(row)
    return deleted, len(rows)


def latest_prediction(conn: Any, order_id: str) -> dict[str, Any] | None:
    """The shop's side: the newest stored prediction for one order, or None if there is none.

    Out: {"day": ..., "late_probability": ..., "model_version": ..., "scored_at": ...}.
    The reader decides whether it is fresh enough (see 'Online or batch?': the hybrid).
    """
    found = conn.execute(
        f"SELECT day, late_probability, model_version, scored_at FROM {TABLE} "
        "WHERE order_id = %s ORDER BY day DESC LIMIT 1",
        (order_id,),
    ).fetchone()
    if found is None:
        return None
    return dict(zip(["day", "late_probability", "model_version", "scored_at"], found, strict=True))


@dataclass
class NightRun:
    """What one run did: how many orders, how long each step took, which model."""

    day: date
    orders: int
    items: int
    stamp: dict[str, str]
    source: str  # where the model came from: "registry" or "local copy (...)"
    seconds: dict[str, float] = field(default_factory=dict)  # step name -> seconds
    written: tuple[int, int] | None = None  # (deleted, inserted), None for --dry-run
    scored: pd.DataFrame | None = None


def run(day: date, write: bool = True, in_use: InUse | None = None, conn: Any = None) -> NightRun:
    """Steps 1 to 5 for one logical date. See the top of the file.

    In:  the day; write=False judges without writing (--dry-run); in_use (None = load the
         champion); conn (None = open one).
    Out: a NightRun.
    """
    if conn is None:
        # autocommit=True: every statement stands alone, except inside conn.transaction(),
        # which then is a real BEGIN ... COMMIT (step 5 commits when its block ends).
        with connect(autocommit=True) as own_conn:
            return run(day, write, in_use, own_conn)
    seconds = {}
    clock = time.perf_counter()  # a clock for durations, in seconds
    if in_use is None:
        in_use = load_in_use()  # step 1
    seconds["model"] = time.perf_counter() - clock
    clock = time.perf_counter()
    items = load_open_items(day, conn)  # step 2
    seconds["query"] = time.perf_counter() - clock
    clock = time.perf_counter()
    scored = score(items, in_use.model)  # steps 3 and 4
    seconds["score"] = time.perf_counter() - clock
    result = NightRun(day, len(scored), len(items), in_use.stamp(), in_use.source, seconds)
    result.scored = scored
    if write:
        clock = time.perf_counter()
        scored_at = datetime.now(tz=SHOP_TIME)
        rows = rows_for_table(scored, day, in_use.stamp(), scored_at)
        result.written = write_predictions(conn, rows, day)  # step 5
        seconds["write"] = time.perf_counter() - clock
    return result


def report_lines(result: NightRun, show: int = 0) -> list[str]:
    """The run in words, for the terminal (step 6)."""
    stamp = result.stamp
    lines = [
        (
            f"day {result.day} (orders open at {as_of(result.day):%Y-%m-%d %H:%M} shop time): "
            f"{result.orders:,} orders, {result.items:,} items"
        ),
        (
            f"model {stamp['model']} version {stamp['version']} (run {stamp['run_id'][:8]}), "
            f"from the {result.source}"
        ),
        "seconds: " + ", ".join(f"{name} {value:.3f}" for name, value in result.seconds.items()),
    ]
    if result.written is None:
        lines.append("dry run: nothing written")
    else:
        deleted, inserted = result.written
        lines.append(
            f"{TABLE}: day {result.day} replaced ({deleted:,} deleted, {inserted:,} inserted)"
        )
    if show and result.scored is not None and not result.scored.empty:
        top = result.scored.sort_values("late_probability", ascending=False).head(show)
        lines.append(f"the {len(top)} likeliest to be late:")
        for order_id, values in top.iterrows():
            lines.append(
                f"  {order_id}  {values['late_probability']:.3f}  "
                f"distance {values['distance_km']:,.0f} km, promised {values['promised_days']:.0f} days"
            )
    return lines


def yesterday() -> date:
    """Yesterday on the shop's clock: the day a nightly run is for."""
    return datetime.now(tz=SHOP_TIME).date() - timedelta(days=1)


def main(argv: Sequence[str] | None = None) -> None:
    """The command line: --day, --dry-run, --show."""
    parser = argparse.ArgumentParser(description="Judge every open order of one day, in batch.")
    parser.add_argument(
        "--day",
        type=date.fromisoformat,
        default=None,
        help="the logical date, YYYY-MM-DD (default: yesterday on the shop's clock)",
    )
    parser.add_argument("--dry-run", action="store_true", help="judge, but write nothing")
    parser.add_argument("--show", type=int, default=0, help="print the N likeliest to be late")
    args = parser.parse_args(argv)
    result = run(args.day or yesterday(), write=not args.dry_run)
    print("\n".join(report_lines(result, args.show)))


if __name__ == "__main__":
    main()
