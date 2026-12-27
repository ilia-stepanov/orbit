"""What happens when something breaks, online and in batch, and the hybrid that survives both.

From 'Online or batch?'. Run it from the project folder (~/orbit). It WRITES the night's
predictions into ml.late_delivery_predictions of the database it connects to (as
`python -m orbit.models.delivery.batch` does; to remove it: DROP SCHEMA ml CASCADE; in psql),
starts its own copy of the prediction service on port 8122, and stops it at the end:

    uv run python labs/122-online-or-batch/failures.py          # about 30 s
    uv run python labs/122-online-or-batch/failures.py --day 2018-07-15

Settings (all optional): --day 2018-06-01 (the night), --port 8122, --timeout 0.3 (how long a
caller waits for the service, in seconds).

What the script does:
    1. ONLINE, NOBODY LISTENS: asks a port where no service runs. How long until the caller
       knows? (20 tries.)
    2. ONLINE, THE SERVICE HANGS: a stand-in that accepts the connection and never answers.
       The caller waits until its timeout (5 tries), and once with httpx's default timeout.
    3. BATCH, A CRASH IN THE MIDDLE OF THE WRITE: writes the night, takes a fingerprint of the
       table, writes again but stops on purpose after 1,000 rows, and checks that the table
       did not change; then writes once more for real (safe to run twice).
    4. THE HYBRID: the shop's way to read a prediction. It looks in the table first and uses
       the row if last night's run wrote it; otherwise it asks the service, with a timeout;
       if the service does not answer either, it shows no warning. Three mornings:
           a. a normal morning: the night's open orders come from the table, the orders placed
              since then from the service
           b. the night's run did not happen: every order goes to the service
           c. the service is down: the table still answers for the night's orders; the new
              orders get no prediction, quickly
       For each, how many answers came from where, and how long each path took.

Words used below:
    timeout         how long a caller waits for an answer before giving up
    fingerprint     a short summary of the table's rows that changes if any row changes; here
                    the number of rows and an MD5 hash (a fingerprint function) of every
                    (order, probability) pair, in order
    transaction     database changes that happen all together or not at all
    hybrid          precomputed answers first, an online answer when there is none (fallback)
    fallback        what a program does when its first way fails
"""

import argparse
import socket
import threading
import time
from datetime import date, datetime, timedelta

import common
import httpx

from orbit.data.shop_db import connect
from orbit.models.delivery import batch
from orbit.models.delivery.registry import load_in_use

# The table's fingerprint: the number of rows of the day and an MD5 hash of all its
# (order, probability) pairs in order. scored_at is left out on purpose: it is the clock time
# of the run, so it differs between two runs of the same day.
FINGERPRINT_SQL = f"""
SELECT count(*), md5(string_agg(order_id || ':' || late_probability::text, ',' ORDER BY order_id))
FROM {batch.TABLE} WHERE day = %s
"""


def free_port() -> int:
    """A port number on which nothing listens right now (the system picks one)."""
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def ask(url: str, body: dict, timeout: float | None) -> tuple[str, float]:
    """POST one order; return what happened ("200" or the error's name) and the time in ms."""
    start = time.perf_counter()
    try:
        kwargs = {} if timeout is None else {"timeout": timeout}  # None: httpx's default
        outcome = str(httpx.post(f"{url}/predict", json=body, **kwargs).status_code)
    except httpx.HTTPError as error:
        outcome = type(error).__name__
    return outcome, (time.perf_counter() - start) * 1000


def silent_service() -> tuple[socket.socket, int]:
    """A stand-in for a hung service: it accepts connections and never answers."""
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen()
    held = []  # the accepted connections, kept open (never read, never answered)

    def accept_forever() -> None:
        while True:
            try:
                held.append(listener.accept()[0])
            except OSError:  # the listener was closed: stop
                return

    threading.Thread(target=accept_forever, daemon=True).start()
    return listener, listener.getsockname()[1]


def hybrid(conn, client, order_id: str, body: dict, today: date, timeout: float):
    """The shop's read: the table if last night's run wrote the row, else the service.

    Returns (where the answer came from, the probability or None, the time in ms).
    """
    start = time.perf_counter()
    row = batch.latest_prediction(conn, order_id)
    if row is not None and today - row["day"] <= timedelta(days=1):  # written last night
        return "table", row["late_probability"], (time.perf_counter() - start) * 1000
    try:
        answer = client.post("/predict", json=body, timeout=timeout).raise_for_status().json()
        return "service", answer["late_probability"], (time.perf_counter() - start) * 1000
    except httpx.HTTPError:  # no answer in time: show no warning rather than make anyone wait
        return "none", None, (time.perf_counter() - start) * 1000


def morning(conn, url: str, orders: dict, today: date, timeout: float) -> None:
    """Read every order of `orders` the hybrid way and print where the answers came from."""
    paths: dict[str, list[float]] = {"table": [], "service": [], "none": []}
    with httpx.Client(base_url=url) as client:
        for order_id, body in orders.items():
            where, _, ms = hybrid(conn, client, order_id, body, today, timeout)
            paths[where].append(ms)
    print(
        "    "
        + "; ".join(
            f"{where}: {len(times):,} (median {common.median(times):.2f} ms)"
            for where, times in paths.items()
            if times
        )
    )


def main() -> None:
    """Parts 1 to 4, printed."""
    parser = argparse.ArgumentParser(description="Failures online and in batch, and the hybrid.")
    parser.add_argument("--day", type=date.fromisoformat, default=date(2018, 6, 1))
    parser.add_argument("--port", type=int, default=8122)
    parser.add_argument("--timeout", type=float, default=0.3)
    args = parser.parse_args()
    order = {
        "customer_zip": "50030",
        "purchase_time": "2018-06-02T10:15:00",
        "promised_date": "2018-06-17",
        "items": [{"seller_zip": "01310", "weight_g": 2500}],
    }

    # Part 1: nobody listens.
    url = f"http://127.0.0.1:{free_port()}"
    tries = [ask(url, order, args.timeout) for _ in range(20)]
    print(
        f"1. online, no service on the port: {tries[0][0]} after a median of "
        f"{common.median([ms for _, ms in tries]):.2f} ms (20 tries)"
    )

    # Part 2: the service hangs.
    listener, port = silent_service()
    url = f"http://127.0.0.1:{port}"
    tries = [ask(url, order, args.timeout) for _ in range(5)]
    default = ask(url, order, None)
    listener.close()
    print(
        f"2. online, the service hangs: {tries[0][0]} after a median of "
        f"{common.median([ms for _, ms in tries]):.0f} ms with a timeout of {args.timeout} s "
        f"(5 tries); with httpx's default timeout: {default[0]} after {default[1]:,.0f} ms"
    )

    # Part 3: a crash in the middle of the nightly write.
    in_use = load_in_use()
    with connect(autocommit=True) as conn:
        night = batch.run(args.day, in_use=in_use, conn=conn)  # the real night run
        before = conn.execute(FINGERPRINT_SQL, (args.day,)).fetchone()
        now = datetime.now(tz=batch.SHOP_TIME)  # the run's clock time, for scored_at
        rows = batch.rows_for_table(night.scored, args.day, in_use.stamp(), now)
        try:
            batch.write_predictions(conn, rows, args.day, crash_after=1_000)
        except batch.SimulatedCrash as crash:
            print(f"3. batch, a crash in the middle of the write: {crash}")
        after_crash = conn.execute(FINGERPRINT_SQL, (args.day,)).fetchone()
        deleted, inserted = batch.write_predictions(conn, rows, args.day)  # run it again
        again = conn.execute(FINGERPRINT_SQL, (args.day,)).fetchone()
    print(f"   before the crash: {before[0]:,} rows, fingerprint {before[1][:12]}")
    print(f"   after the crash:  {after_crash[0]:,} rows, fingerprint {after_crash[1][:12]}")
    print(
        f"   run again: {deleted:,} deleted, {inserted:,} inserted, {again[0]:,} rows, "
        f"fingerprint {again[1][:12]}"
    )

    # Part 4: the hybrid, three mornings.
    with connect(autocommit=True) as conn:
        open_orders = common.raw_requests(conn, args.day, "open")
        new_orders = common.raw_requests(conn, args.day + timedelta(days=1), "placed")
        # The orders of the morning: last night's list, then the day's new orders.
        orders = {**open_orders, **new_orders}
        url = f"http://127.0.0.1:{args.port}"
        print(
            f"4. the hybrid: {len(open_orders):,} orders open at midnight and {len(new_orders):,} "
            f"placed during {args.day + timedelta(days=1)}"
        )
        service = common.start_service(args.port)
        try:
            print(f"  a. a normal morning ({args.day + timedelta(days=1)}):")
            morning(conn, url, orders, args.day + timedelta(days=1), args.timeout)
            print(f"  b. the night's run did not happen ({args.day + timedelta(days=2)}):")
            morning(conn, url, orders, args.day + timedelta(days=2), args.timeout)
        finally:
            common.stop_service(service)
        print("  c. the service is down:")
        morning(conn, url, orders, args.day + timedelta(days=1), args.timeout)


if __name__ == "__main__":
    main()
