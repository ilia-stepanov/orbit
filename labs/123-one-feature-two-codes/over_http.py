"""Send all 18,603 exam orders to a running service, and score its answers against the truth.

The lab of 'One feature, two codes: training-serving skew'. With the service running on
port 8120 (the real one, or skewed_service.py with a SKEW), from a second terminal:

    uv run python labs/123-one-feature-two-codes/over_http.py              # port 8120
    uv run python labs/123-one-feature-two-codes/over_http.py --port 8123

It takes about 30 seconds and only reads the database (the raw facts and the labels).

What the script does:
    1. Reads the raw facts of the exam orders (bought from 1 June 2018) and whether each one
       arrived late, from the database.
    2. Sends them to POST /predict/batch, 1,000 orders per request, the way a nightly job or
       the checkout page would send them, and counts the status codes of the answers.
    3. Scores the probabilities that came back: ROC-AUC, the late orders on Leo's list of
       930, the calibration error, the average probability; and counts the answers whose
       notes say something is unusual.

Words used below:
    status code  the number at the start of every HTTP answer: 200 OK, 422 invalid request,
                 500 the service crashed
    notes        the service's remarks about an order's inputs (unknown values, a distance
                 outside 0 to 4,500 km)
    ROC-AUC, Leo's list, ECE   as in measure_damage.py
"""

import argparse
import collections

import httpx

from orbit.data.shop_db import connect
from orbit.models.delivery.data import LABEL, load_orders
from orbit.models.delivery.evaluate import evaluate
from orbit.models.delivery.split import split_by_time
from orbit.serving.delivery_consistency import load_requests

BATCH = 1_000  # orders per request: the service takes up to 1,000 (MAX_BATCH)


def main() -> None:
    parser = argparse.ArgumentParser(description="Score a running service on the exam orders.")
    parser.add_argument("--port", type=int, default=8120, help="the service's port (8120)")
    args = parser.parse_args()

    # 1. The exam orders: raw facts and labels.
    with connect() as conn:
        orders = load_orders(conn)
        requests = load_requests(conn)
    _, exam = split_by_time(orders)  # the same split as training: from 1 June 2018
    ids = exam["order_id"].tolist()
    bodies = [{**requests[i], "order_id": i} for i in ids]
    for body in bodies:  # dates and times as text, the way JSON carries them
        body["purchase_time"] = body["purchase_time"].isoformat()
        body["promised_date"] = body["promised_date"].isoformat()

    # 2. Send them, 1,000 per request, over one kept connection.
    statuses: collections.Counter[int] = collections.Counter()
    probability, noted = {}, 0
    with httpx.Client(base_url=f"http://127.0.0.1:{args.port}", timeout=60) as client:
        model = client.get("/model").json()
        for start in range(0, len(bodies), BATCH):
            answer = client.post("/predict/batch", json={"orders": bodies[start : start + BATCH]})
            statuses[answer.status_code] += 1
            if answer.status_code != 200:
                continue
            for prediction in answer.json()["predictions"]:
                probability[prediction["order_id"]] = prediction["late_probability"]
                noted += bool(prediction["notes"])

    # 3. Score what came back.
    print(f"model {model['model']} version {model['version']} ({model['source']})")
    print(
        f"{len(bodies):,} exam orders in {sum(statuses.values())} requests: status {dict(statuses)}"
    )
    answered = [i for i in ids if i in probability]
    labels = exam.set_index("order_id").loc[answered, LABEL].to_numpy()
    result = evaluate(labels, [probability[i] for i in answered])
    print(f"answers with a note: {noted:,}")
    print(
        f"AUC {result.auc:.4f}   Leo's list {result.caught_in_top} of {result.flagged}   "
        f"ECE {result.calibration_error:.4f}   mean probability {result.mean_probability:.4f}"
    )


if __name__ == "__main__":
    main()
