"""Two checks without the language model: are the tool's numbers the model's, and what happened?

Run it from the project folder, with the prediction service running ('A prediction service';
the lab used port 8263, with its own copy of the registry):

    uv run python labs/163-the-agent-asks-a-model/outcomes.py --service http://127.0.0.1:8263
    ... --cache data/mlflow-163/cache    # where load_in_use() keeps the champion (the lab's copy)

What the script does:
    1. The tool's way: every order bought on ORDERS_TODAY (2018-08-21) that still had to be
       delivered, looked up and sent to the service exactly as predict_late_delivery does it
       (FACTS_SQL, order_requests(), DeliveryService.predict()).
    2. An independent way, without the service and without the tool's query: the training
       query of the model (ITEM_ROWS_SQL of features.py, with its WHERE part swapped for "bought
       on that day"), the training code for the three inputs (features_from_items) and the
       champion loaded with load_in_use() (late_probability). It prints the largest difference
       between the two ways, order by order.
    3. What really happened to those orders, read from the database AFTER the predictions: how
       many arrived after their promised date, how many the model expected (the sum of the
       chances), how many of the riskiest 5, 10 and 12 were late, and the late share by band of
       chance. This is the "a chance, not a promise" of the page, in numbers.

Words used below:
    expected number  the sum of the chances: 0.36 + 0.26 + ... For calibrated chances, about
                     that many orders would be late
    band             a range of chances, such as 10% to 20%
"""

import argparse
from pathlib import Path

import pandas as pd

from orbit.agent.model_tool import (
    FACTS_SQL,
    LEFT_OUT,
    ORDERS_TODAY,
    DeliveryService,
    order_requests,
)
from orbit.models.delivery.features import ITEM_ROWS_SQL, features_from_items
from orbit.models.delivery.registry import REGISTRY_CACHE, load_in_use
from orbit.models.delivery.train import late_probability
from orbit.text_to_sql.safe_sql import reader_connect, run_sql


def tool_way(service: str, day: str) -> dict[str, float]:
    """Step 1: the chances as the tool gets them, by order id."""
    where = (
        f"o.order_purchase_timestamp >= '{day}' AND o.order_purchase_timestamp < '{day}'::date + 1"
    )
    facts = run_sql(FACTS_SQL.format(where=where), limit=5000)
    status = {row[0]: row[1] for row in facts.rows}
    requests = [r for i, r in order_requests(facts.rows).items() if status[i] not in LEFT_OUT]
    predictions, refused = DeliveryService(service).predict(requests)
    assert not refused, refused
    return {p["order_id"]: p["late_probability"] for p in predictions}


def independent_way(day: str, cache: Path) -> tuple[dict[str, float], dict]:
    """Step 2: the training query and code, and the champion, without the service."""
    head, _, rest = ITEM_ROWS_SQL.partition("\nWHERE ")
    _, _, order_by = rest.partition("\nORDER BY ")
    where = (f"WHERE o.order_status NOT IN {LEFT_OUT} AND o.order_purchase_timestamp >= '{day}' "
             f"AND o.order_purchase_timestamp < '{day}'::date + 1\n")  # fmt: skip
    with reader_connect(connect_timeout=5) as conn:  # read only, as orbit_reader
        cursor = conn.execute(f"{head}\n{where}ORDER BY {order_by}")
        items = pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])
        conn.rollback()
    numbers = [c for c in items.columns if c != "order_id"]
    items[numbers] = items[numbers].apply(pd.to_numeric)
    features = features_from_items(items)
    in_use = load_in_use(cache=cache)
    used = list(in_use.model.feature_names_in_)
    chances = late_probability(in_use.model, features, used)
    return dict(zip(features.index, chances, strict=True)), in_use.stamp()


def what_happened(ids: list[str]) -> dict[str, bool]:
    """Step 3: late (delivered on a later date than promised) or not, by order id."""
    listed = ", ".join(f"'{one}'" for one in ids)
    result = run_sql(
        "SELECT order_id, COALESCE(order_delivered_customer_date::date > "
        "order_estimated_delivery_date::date, false) FROM orders "
        f"WHERE order_id IN ({listed})",
        limit=5000,
    )
    return dict(result.rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--service", default="http://127.0.0.1:8120")
    parser.add_argument("--cache", type=Path, default=REGISTRY_CACHE)
    args = parser.parse_args()
    day = ORDERS_TODAY.isoformat()

    tool = tool_way(args.service, day)
    alone, stamp = independent_way(day, args.cache)
    print(f"orders bought on {day} that still had to be delivered: {len(tool)}")
    print(f"independent way: {len(alone)} orders, model {stamp['model']} v{stamp['version']}")
    common = sorted(set(tool) & set(alone))
    gap = max(abs(tool[i] - alone[i]) for i in common)
    print(f"same orders both ways: {len(common)}; largest difference of a chance: {gap:.2e}")

    late = what_happened(list(tool))
    ranked = sorted(tool, key=tool.get, reverse=True)
    print(f"\nwhat happened later: {sum(late.values())} of {len(tool)} arrived late "
          f"({sum(late.values()) / len(tool):.1%})")  # fmt: skip
    expected = sum(tool.values())
    print(f"the model expected {expected:.1f} late (average chance {expected / len(tool):.1%}): "
          f"{expected / max(1, sum(late.values())):.1f} times too many")  # fmt: skip
    above_half = sum(p > 0.5 for p in tool.values())
    print(f"orders with a chance above 50%: {above_half}")
    for top in (5, 10, 12):
        caught = sum(late[i] for i in ranked[:top])
        chances = sum(tool[i] for i in ranked[:top])
        print(f"riskiest {top:2}: {caught} late (the model expected {chances:.1f})")
    print("\nband of chance   orders  late  late share  average chance")
    for low, high in ((0, 0.10), (0.10, 0.20), (0.20, 1.01)):
        band = [i for i in tool if low <= tool[i] < high]
        hits = sum(late[i] for i in band)
        share = hits / len(band) if band else 0
        mean = sum(tool[i] for i in band) / len(band) if band else 0
        print(
            f"{low:>4.0%} to {min(high, 1):>4.0%}    {len(band):6}  {hits:4}  {share:10.1%}  {mean:14.1%}"
        )


if __name__ == "__main__":
    main()
