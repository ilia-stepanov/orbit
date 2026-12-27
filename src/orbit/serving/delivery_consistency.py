"""The consistency check: does the service compute the same inputs as training, order by order?

From 'One feature, two codes: training-serving skew'. The late-delivery model learned from
inputs that one code computed (the SQL query and features_from_items() of features.py). The
service computes the inputs of a new order with its own steps (delivery_service.py: the zip
map, item_rows(), then features_from_items()). If the two ever compute an input differently,
nothing crashes: the model gets numbers it was not trained on, and its answers get quietly
worse. That is training-serving skew. This command catches it.

How to run it, from the project folder (~/orbit), with the database container running (it
only reads):

    uv run python -m orbit.serving.delivery_consistency                 # all 96,470 orders
    uv run python -m orbit.serving.delivery_consistency --sample 5000   # a random 5,000

It prints one line per input (how many orders differ, the largest difference, one example),
then "no skew" (exit status 0) or one line per problem (exit status 1), so that a script or a
git hook can use it, as `python -m orbit.models.delivery.checks` does for the data.

What the command does:
    1. It reads the RAW facts of every delivered order from the database, the way a checkout
       page knows them: the customer's zip code area, the purchase time, the promised date,
       and for each item the seller's zip code area and the weight (RAW_ITEMS_SQL).
    2. It turns each order into a request and checks it against the service's schema (the
       class Order). A real order that the service refuses is a problem too.
    3. It sends the valid orders through the service's own path (order_features() of
       delivery_service.py, with the zip map the service loads at start): the SERVED inputs.
    4. It loads the TRAINING inputs of the same orders with load_features(), the code the
       model was trained with.
    5. It compares the two tables row by row with check_same_features() of checks.py.

Words used below:
    training inputs  distance_km, weight_kg and promised_days as training computed them
    served inputs    the same three, as the service computes them from the raw facts
    skew             an input that the two sides compute differently
    path             the function that turns valid orders into inputs; the lab of the page
                     passes a deliberately broken one to see the check fail
    exit status      the number a program gives back when it ends; 0 means success
"""

import argparse
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from pydantic import ValidationError

from orbit.models.delivery.checks import check_same_features, feature_differences
from orbit.serving.delivery_service import Order, ZipMap, order_features, zip_map

if TYPE_CHECKING:  # True only for a type checker such as mypy, never when the code runs
    from psycopg import Connection

# The raw facts of every delivered order, one row per item, as a checkout page knows them at
# the moment of the purchase. The same orders as load_orders() and ITEM_ROWS_SQL (delivered,
# with a delivery date). tests/test_delivery_service.py sends the same facts through the
# service in a test; this command does it on demand and reports what differs.
RAW_ITEMS_SQL = """
SELECT o.order_id, c.customer_zip_code_prefix AS customer_zip,
       o.order_purchase_timestamp AS purchase_time,
       o.order_estimated_delivery_date AS promised,
       s.seller_zip_code_prefix AS seller_zip, p.product_weight_g::float8 AS weight_g
FROM orders o
JOIN customers c   USING (customer_id)
JOIN order_items i USING (order_id)
JOIN products p    USING (product_id)
JOIN sellers s     USING (seller_id)
WHERE o.order_status = 'delivered' AND o.order_delivered_customer_date IS NOT NULL
ORDER BY o.order_id, i.order_item_id
"""

# The type of a path: valid orders and the zip map in, one row of inputs per order out.
FeaturePath = Callable[[Sequence[Order], ZipMap], pd.DataFrame]


def requests_from_rows(raw: pd.DataFrame) -> dict[str, dict[str, Any]]:
    """Group the item rows of RAW_ITEMS_SQL into one request per order.

    In:  a DataFrame with the columns of RAW_ITEMS_SQL, sorted by order.
    Out: {order_id: request}, each request a dict in the form the service accepts:
         {"customer_zip": "50030", "purchase_time": ..., "promised_date": ..., "items": [...]}.
         A weight the database does not know (NULL) becomes None, which the service allows.
    """
    requests: dict[str, dict[str, Any]] = {}
    for row in raw.itertuples(index=False):
        if row.order_id not in requests:  # a new order starts
            requests[row.order_id] = {
                "customer_zip": row.customer_zip,
                "purchase_time": row.purchase_time,
                "promised_date": pd.Timestamp(row.promised).date(),
                "items": [],
            }
        weight = None if pd.isna(row.weight_g) else float(row.weight_g)
        requests[row.order_id]["items"].append({"seller_zip": row.seller_zip, "weight_g": weight})
    return requests


def load_requests(conn: "Connection[Any] | None" = None) -> dict[str, dict[str, Any]]:
    """Step 1: the raw facts of every delivered order, as requests (see requests_from_rows).

    In:  optionally an open database connection; without it, one is opened and closed.
    Out: {order_id: request}; on the full shop, 96,470 orders.
    """
    if conn is None:
        from orbit.data.shop_db import connect  # here, not at the top: only this needs it

        with connect() as own_conn:
            return load_requests(own_conn)
    cursor = conn.execute(RAW_ITEMS_SQL)
    if cursor.description is None:
        raise ValueError("the query returned no columns")
    raw = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
    return requests_from_rows(raw)


def valid_orders(
    requests: dict[str, dict[str, Any]],
) -> tuple[list[str], list[Order], dict[str, str]]:
    """Step 2: check every request against the service's schema, as FastAPI would.

    Out: (ids, orders, refused): the ids and Order objects of the valid requests, in the same
         order, and {order_id: the first reason} for every request the service would refuse
         with 422.
    """
    ids, orders, refused = [], [], {}
    for order_id, request in requests.items():
        try:
            orders.append(Order.model_validate(request))
            ids.append(order_id)
        except ValidationError as error:
            refused[order_id] = error.errors()[0]["msg"]
    return ids, orders, refused


def served_inputs(
    ids: Sequence[str], orders: Sequence[Order], zips: ZipMap, path: FeaturePath = order_features
) -> pd.DataFrame:
    """Step 3: the inputs the service computes for these orders (index: their order_id).

    In:  the ids and valid orders of valid_orders(), the zip map, and the path (by default
         the service's own one, order_features()).
    """
    served = path(orders, zips)
    served.index = pd.Index(list(ids), name="order_id")
    return served


@dataclass(frozen=True)
class Consistency:
    """What one run of the check found."""

    compared: int  # orders sent through both sides
    refused: dict[str, str]  # real orders the service would refuse: {order_id: reason}
    table: pd.DataFrame  # feature_differences(): one row per input
    problems: list[str]  # check_same_features() plus refused orders; empty = no skew
    seconds: float  # how long the comparison took (steps 2 to 5)


def compare(
    requests: dict[str, dict[str, Any]],
    training: pd.DataFrame,
    zips: ZipMap,
    path: FeaturePath = order_features,
) -> Consistency:
    """Steps 2 to 5 on requests that are already loaded.

    In:  the requests ({order_id: request}), the training inputs (load_features(): index
         order_id; it may hold more orders than the requests), the zip map, and the path.
    Out: a Consistency. Nothing is printed.
    """
    start = time.perf_counter()
    ids, orders, refused = valid_orders(requests)
    served = served_inputs(ids, orders, zips, path)
    expected = training.loc[training.index.intersection(list(requests))]
    problems = []
    if refused:
        first = next(iter(refused.items()))
        problems.append(
            f"the service refuses {len(refused):,} real orders (for example {first[0]}: {first[1]})"
        )
    problems += check_same_features(expected, served)
    table = feature_differences(expected, served)
    return Consistency(len(ids), refused, table, problems, time.perf_counter() - start)


def sample_of(
    requests: dict[str, dict[str, Any]], size: int | None, seed: int
) -> dict[str, dict[str, Any]]:
    """A random sample of `size` requests (all of them when size is None or too large)."""
    if size is None or size >= len(requests):
        return requests
    rng = np.random.default_rng(seed)  # the same seed gives the same sample
    chosen = rng.choice(len(requests), size=size, replace=False)
    ids = list(requests)
    return {ids[i]: requests[ids[i]] for i in sorted(chosen)}


def report_lines(result: Consistency) -> list[str]:
    """The printed report of one check, as a list of lines (main() prints them)."""
    lines = [
        (
            f"compared {result.compared:,} orders in {result.seconds:.1f} s: training inputs "
            "(load_features) against served inputs (the service's path)"
        ),
        f"  refused by the service's checks: {len(result.refused):,}",
        f"  {'input':<15} {'differ':>8} {'largest difference':>20}",
    ]
    for name, row in result.table.iterrows():
        lines.append(f"  {name:<15} {row['differ']:>8,} {row['largest']:>20.3g}")
    lines += result.problems or ["no skew"]
    return lines


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Read the options of the command line (argv None = the words typed in the terminal)."""
    parser = argparse.ArgumentParser(
        prog="python -m orbit.serving.delivery_consistency",
        description="Compare training inputs and served inputs for the same real orders.",
    )
    parser.add_argument("--sample", type=int, default=None, help="check a random N orders")
    parser.add_argument("--seed", type=int, default=0, help="the seed of the sample (0)")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Load the real orders, run the check, print the report; return 0 (no skew) or 1."""
    from orbit.data.shop_db import connect
    from orbit.models.delivery.features import load_features, load_zip_positions

    args = parse_args(argv)
    with connect() as conn:  # one connection for the three reads; nothing is written
        requests = sample_of(load_requests(conn), args.sample, args.seed)
        training = load_features(conn)
        zips = zip_map(load_zip_positions(conn))
    result = compare(requests, training, zips)
    print("\n".join(report_lines(result)))
    return 1 if result.problems else 0


if __name__ == "__main__":
    sys.exit(main())
