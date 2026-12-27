"""How long each tab of the Orbit console takes, measured as the page would ask.

From 'The Orbit console'. The console must be running (see the page), with the model server,
the database and the champion. This script plays the browser: it sends the same requests
that console.js sends and measures how long each one takes, from sending to the whole answer.

How to run it, from the project folder (~/orbit), while the console runs:

    uv run python labs/121-the-orbit-console/time_tabs.py                  # console on 8080
    uv run python labs/121-the-orbit-console/time_tabs.py --console http://127.0.0.1:8121

Start the console with --fresh for honest times of the data tab: without it, a question that
was asked before gets its model replies from the reply cache, in milliseconds.

What the script does:
    1. THE PAGE: fetches the page, its script, its style sheet and the status, five times, and
       prints the median time of each (what a browser waits for before the page works).
    2. THE HANDBOOK: asks five questions of the handbook's golden set, three rounds, and prints
       the median time per answer, with the median time the model took to write it.
    3. THE DATA: asks five questions, two rounds, and prints the median time per answer, with
       the model's three steps (clarify, write the SQL, explain the result).
    4. LATE DELIVERIES: judges the made-up order to Recife 50 times through the console's
       /api/delivery/predict (the prediction service mounted inside the console), and prints
       the median and the slowest, with the time the service measured inside itself.
    5. ONE TAB WAITS, ANOTHER ANSWERS: starts one data question in a second thread and, while
       it waits for the model, judges 20 orders one after another: do they wait for it?

Words used below:
    median        the middle value when the values are sorted; with a shared server it is
                  fairer than the mean, which one slow run can pull up
    Server-Timing the header in which the prediction service reports its own milliseconds
                  ('A prediction service'); "app" is everything inside the service
    thread        a second line of work in this script, so that two requests are on their way
                  at the same time
"""

import argparse
import statistics
import threading
import time

import httpx

# Questions of evals/handbook_questions.json (ids 2, 8, 11, 19, 23): answerable, five pages.
HANDBOOK = [
    "How much does it cost to send back an item I no longer want?",
    "My order arrived 5 days after the estimated delivery date. What does Orbit give me?",
    "From what order value is delivery free to the North region of Brazil?",
    "When is Orbit's support chat open?",
    "How long is an Orbit gift card valid?",
]
# Questions for the data tab: clear ones, of the kinds the page's examples suggest.
DATA = [
    "How many orders were placed each month in 2017?",
    "Which 5 product categories had the most revenue in 2018?",
    "What was the average review score of each order status?",
    "How many sellers are there in each state?",
    "What share of delivered orders arrived after the estimated delivery date in 2017?",
]
# The made-up order of 'A prediction service': 2.5 kg from São Paulo to Recife.
TO_RECIFE = {
    "customer_zip": "50030",
    "purchase_time": "2018-06-02T10:15:00",
    "promised_date": "2018-06-17",
    "items": [{"seller_zip": "01310", "weight_g": 2500}],
}


def timed(client: httpx.Client, method: str, path: str, body: dict | None = None):
    """Send one request; out: (seconds it took, the response). Fails loudly on an error."""
    started = time.perf_counter()
    response = client.request(method, path, json=body)
    seconds = time.perf_counter() - started
    response.raise_for_status()  # a 4xx or 5xx answer stops the script with its reason
    return seconds, response


def app_ms(response: httpx.Response) -> float:
    """The "app" part of the Server-Timing header, in milliseconds."""
    for part in response.headers.get("server-timing", "").split(","):
        name, _, value = part.strip().partition(";dur=")
        if name == "app":
            return float(value)
    return float("nan")


def median(values: list[float]) -> float:
    return statistics.median(values)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--console", default="http://127.0.0.1:8080", help="the console")
    args = parser.parse_args()
    # One client, one kept connection, as a browser keeps it; the answers of the language
    # model take seconds, so the read timeout is generous.
    client = httpx.Client(base_url=args.console, timeout=httpx.Timeout(120.0, connect=5.0))
    status = client.get("/api/status").json()
    print("parts:", {name: record["state"] for name, record in status["parts"].items()})
    print(
        "model server:", status["llm_server"]["detail"], "| database:", status["database"]["detail"]
    )

    # 1. The page.
    print("\n1. The page (5 times each, median):")
    for path in ("/", "/static/console.js", "/static/console.css", "/api/status"):
        runs = [timed(client, "GET", path) for _ in range(5)]
        size = len(runs[0][1].content)
        print(f"   GET {path:22} {median([s for s, _ in runs]) * 1000:7.1f} ms  {size:,} bytes")

    # 2. The handbook.
    print("\n2. The handbook (5 questions x 3 rounds):")
    total, model = [], []
    for round_number in range(3):
        for question in HANDBOOK:
            seconds, response = timed(client, "POST", "/api/handbook", {"question": question})
            reply = response.json()
            total.append(seconds)
            model.append(reply["seconds"]["generate"])
            if round_number == 0:
                cited = sum(s["cited"] for s in reply["sources"])
                print(f"   {seconds:5.2f} s  cites {cited}  {question[:60]}")
    print(
        f"   median per answer {median(total):.2f} s (model {median(model):.2f} s), "
        f"slowest {max(total):.2f} s, n = {len(total)}"
    )

    # 3. The data.
    print("\n3. The data (5 questions x 2 rounds):")
    total, steps = [], {"clarify": [], "sql": [], "explain": []}
    for round_number in range(2):
        for question in DATA:
            seconds, response = timed(client, "POST", "/api/data", {"question": question})
            reply = response.json()
            total.append(seconds)
            for step, values in steps.items():
                values.append(reply["seconds"].get(step, 0.0))
            if round_number == 0:
                print(
                    f"   {seconds:5.2f} s  {reply['status']:<12} {reply['row_count']:>4} rows  "
                    f"cached {reply['cached']}  {question[:52]}"
                )
    parts = ", ".join(f"{step} {median(values):.2f} s" for step, values in steps.items())
    print(
        f"   median per answer {median(total):.2f} s ({parts}), slowest {max(total):.2f} s, "
        f"n = {len(total)}"
    )

    # 4. Late deliveries.
    print("\n4. Late deliveries (50 orders, one after another):")
    timed(client, "POST", "/api/delivery/predict", TO_RECIFE)  # the first one, not counted
    runs = [timed(client, "POST", "/api/delivery/predict", TO_RECIFE) for _ in range(50)]
    times = [s * 1000 for s, _ in runs]
    inside = [app_ms(r) for _, r in runs]
    probability = runs[0][1].json()["late_probability"]
    print(
        f"   median {median(times):.2f} ms, slowest {max(times):.2f} ms; inside the service "
        f"(app) median {median(inside):.2f} ms; probability {probability:.3f}"
    )

    # 5. One tab waits for the model, another answers meanwhile.
    print("\n5. 20 orders while a data question waits for the model:")
    waited = {}

    def ask_data() -> None:
        with httpx.Client(base_url=args.console, timeout=120.0) as other:
            waited["seconds"], _ = timed(other, "POST", "/api/data", {"question": DATA[3]})

    thread = threading.Thread(target=ask_data)
    thread.start()
    time.sleep(0.5)  # let the data question reach the model first
    during = []
    for _ in range(20):
        seconds, _ = timed(client, "POST", "/api/delivery/predict", TO_RECIFE)
        during.append(seconds * 1000)
    still_waiting = thread.is_alive()
    thread.join()
    print(
        f"   orders: median {median(during):.2f} ms, slowest {max(during):.2f} ms; "
        f"the data question was still waiting after them: {still_waiting}; "
        f"it took {waited['seconds']:.2f} s"
    )


if __name__ == "__main__":
    main()
