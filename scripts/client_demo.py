"""Break the line to the model on purpose, and watch the client survive it.

Run it with no model at all (a fake model answers, no graphics card needed, about 1 minute):

    uv run python scripts/client_demo.py

or with the real model server running in another terminal (about 3 minutes):

    uv run python scripts/client_demo.py --server http://127.0.0.1:8000

What the script does:
    1. Starts an unreliable line (scripts/flaky_proxy.py) in front of the model: 3 requests out
       of 10 fail on purpose (503, 500, a dropped connection, or a server that hangs).
    2. Sends the same questions through it twice: once with a plain call that never retries,
       once with ModelClient (src/orbit/llm/client.py). Counts the answers and the time.
    3. Sends a wrong request (no messages) and shows that the client does NOT retry it.
    4. Prints the waits that exponential backoff with jitter would choose.
    5. Sends many requests one after another, then side by side with async and a semaphore.
    6. Runs a calculation (no waiting on the network) one after another, in threads and in
       processes, to show what the GIL does.
    7. Only with --server: shows that when a client gives up on a request (a timeout), our
       server does NOT stop writing that answer, unless the request was streamed.

Words used below:
    proxy         a program between the client and the server that passes requests on
    timeout       the longest time to wait for an answer before giving up
    retry         sending the same request again after it failed
    backoff       waiting before a retry; exponential backoff doubles the wait every time
    jitter        a random part of the wait
    async         code that waits for many things at once in one thread (see client.py)
    semaphore     a counter of free places that limits how many requests run at once
    thread        a second line of work inside the same program
    process       a separate running program, with its own memory and its own Python
    GIL           global interpreter lock: inside one Python process, only one thread can
                  run Python code at any moment
"""

import argparse
import logging
import multiprocessing
import random
import time
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import httpx

# Import the proxy from the file next to this one (Python looks in the script's folder first).
from flaky_proxy import FlakyProxy, start_in_background

from orbit.llm.chat import http_post
from orbit.llm.client import ModelClient, ModelUnavailable, RequestRefused, RetryPolicy

# The seed of the proxies' dice. With seed 20, the first 20 requests meet 6 faults (3 in 10, as
# promised) of all four kinds: 503, 500, a dropped connection and a hang.
SEED = 20


def body(question: str, max_tokens: int) -> dict:
    """The body of one chat request. temperature 0: always the most likely token."""
    return {
        "messages": [{"role": "user", "content": question}],
        "max_tokens": max_tokens,
        "temperature": 0,
    }


def run_questions(post, n: int, max_tokens: int) -> tuple[int, Counter, float]:
    """Send n questions one after another with the function `post`, and count what happened.

    In:  the function that sends one request, the number of questions, the answer length.
    Out: how many got an answer, a count of the errors by kind, and the seconds it all took.
    """
    answered, errors = 0, Counter()
    start = time.perf_counter()
    for i in range(n):
        try:
            post("/v1/chat/completions", body(f"Say the number {i} in words.", max_tokens))
            answered += 1
        except Exception as error:  # noqa: BLE001  (we want to count every kind of error)
            errors[type(error).__name__] += 1
    return answered, errors, time.perf_counter() - start


def count_primes(limit: int) -> int:
    """Count the prime numbers below `limit`, slowly, on purpose: pure calculation in Python.

    (A prime is a whole number above 1 that only 1 and itself divide, such as 2, 3, 5, 7.)
    """
    return sum(all(n % d for d in range(2, int(n**0.5) + 1)) for n in range(2, limit))


def main() -> None:
    parser = argparse.ArgumentParser(description="Watch the client survive a flaky line.")
    parser.add_argument("--server", default=None, help="the real model server; none = fake")
    args = parser.parse_args()
    real = args.server is not None
    # The real model needs more time per answer than the fake one, so all limits grow.
    n_questions = 20
    max_tokens = 20
    timeout = 10.0 if real else 2.0  # seconds that one attempt may take
    hang = 12.0 if real else 5.0  # a "hang" is longer than the timeout, so it times out

    # Show the client's own messages ("attempt 1 failed ...") on the screen.
    logging.basicConfig(level=logging.INFO, format="    client: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # hide httpx's line per request

    if real:
        # The first request after a start is slower (the cold start from 'Serve the model as
        # an API'). Send one tiny request first, so that it does not count as a timeout below.
        httpx.post(args.server + "/v1/chat/completions", json=body("Hi", 1), timeout=300)

    # --- 1 and 2. The same questions, without and with retries --------------------------------
    print(f"=== 2. {n_questions} questions through a line where 3 in 10 requests fail ===")
    # Two proxies with the same seed: both runs meet the same faults in the same order.
    plain_proxy = FlakyProxy(upstream=args.server, hang_seconds=hang, seed=SEED)
    plain_url = f"http://127.0.0.1:{start_in_background(plain_proxy)}"
    # http_post is the plain function from 'Messages, roles and the context window': one try.
    answered, errors, seconds = run_questions(
        http_post(plain_url, timeout=timeout), n_questions, max_tokens
    )
    print(
        f"Plain call:  {answered}/{n_questions} answered in {seconds:.1f} s, errors {dict(errors)}"
    )
    print(f"  the plain call sent {n_questions} requests: {dict(plain_proxy.seen)}")

    client_proxy = FlakyProxy(upstream=args.server, hang_seconds=hang, seed=SEED)
    client_url = f"http://127.0.0.1:{start_in_background(client_proxy)}"
    # rng: a fixed seed, so that the random waits are the same on every run.
    client = ModelClient(server=client_url, timeout=timeout, rng=random.Random(0))
    answered, errors, seconds = run_questions(client.post, n_questions, max_tokens)
    sent = sum(client_proxy.seen.values())
    print(
        f"ModelClient: {answered}/{n_questions} answered in {seconds:.1f} s, errors {dict(errors)}"
    )
    print(
        f"  the client sent {sent} requests for {n_questions} questions: {dict(client_proxy.seen)}"
    )

    # --- 3. A wrong request is not retried ------------------------------------------------------
    print("\n=== 3. A request that is wrong: no messages at all ===")
    clean_proxy = FlakyProxy(upstream=args.server, fault_rate=0.0)
    clean = ModelClient(server=f"http://127.0.0.1:{start_in_background(clean_proxy)}")
    try:
        clean.post("/v1/chat/completions", {"messages": []})
    except RequestRefused as error:
        print(f"Refused with {error.status}, after {sum(clean_proxy.seen.values())} attempt(s)")

    # --- 4. The waits of exponential backoff with full jitter -----------------------------------
    print("\n=== 4. Waits before retries 1 to 6 (base 0.5 s, cap 8 s), three clients ===")
    policy = RetryPolicy()
    print("upper limit:", "  ".join(f"{min(8.0, 0.5 * 2 ** (r - 1)):4.1f}" for r in range(1, 7)))
    for seed in (1, 2, 3):
        rng = random.Random(seed)
        waits = "  ".join(f"{policy.backoff(r, rng):4.1f}" for r in range(1, 7))
        print(f"client {seed}:   ", waits)

    # --- 5. Many requests: one after another, then side by side ---------------------------------
    n_many = 8 if real else 20
    print(f"\n=== 5. {n_many} requests: one after another, then at the same time ===")
    bodies = [body(f"Name a colour, number {i}.", max_tokens) for i in range(n_many)]
    start = time.perf_counter()
    for b in bodies:
        clean.post("/v1/chat/completions", b)
    print(f"one after another:          {time.perf_counter() - start:5.1f} s")
    # The real server writes one answer at a time, so a request may wait in its queue for all
    # the others: the timeout of one attempt must cover that wait too.
    for limit in (4, n_many):
        many = ModelClient(server=clean.server, max_concurrent=limit, timeout=300.0)
        start = time.perf_counter()
        results = many.post_many("/v1/chat/completions", bodies)
        ok = sum(isinstance(r, dict) for r in results)
        print(
            f"async, at most {limit:2} at once: {time.perf_counter() - start:5.1f} s ({ok} answered)"
        )

    # --- 6. Threads, processes and the GIL on pure calculation ----------------------------------
    print("\n=== 6. Four calculations: one after another, in 4 threads, in 4 processes ===")
    jobs = [200_000] * 4
    start = time.perf_counter()
    for limit in jobs:
        count_primes(limit)
    print(f"one after another: {time.perf_counter() - start:4.1f} s")
    # "spawn" starts each process as a fresh Python. (The other way, "fork", copies this
    # program, and copying a program that runs threads, like our proxies, is not safe.)
    pools = {
        "4 threads": lambda: ThreadPoolExecutor(max_workers=4),
        "4 processes": lambda: ProcessPoolExecutor(
            max_workers=4, mp_context=multiprocessing.get_context("spawn")
        ),
    }
    for name, make_pool in pools.items():
        start = time.perf_counter()
        with make_pool() as pool:
            list(pool.map(count_primes, jobs))
        print(f"{name + ':':18} {time.perf_counter() - start:4.1f} s")

    if not real:
        return

    # --- 7. A timeout does not stop the server's work ------------------------------------------
    print("\n=== 7. The client gives up after 2 s on a 300-token answer. Is the card free? ===")
    long_body = body("Write a long story about a delivery robot.", 300)
    for stream in (False, True):
        try:
            if stream:
                # Streamed: read pieces for 2 seconds, then close the connection.
                with httpx.stream(
                    "POST",
                    args.server + "/v1/chat/completions",
                    json=long_body | {"stream": True},
                    timeout=60,
                ) as response:
                    started = time.perf_counter()
                    for _ in response.iter_lines():
                        if time.perf_counter() - started > 2:
                            break
            else:
                httpx.post(args.server + "/v1/chat/completions", json=long_body, timeout=2)
        except httpx.TimeoutException:
            pass  # the client gave up, as planned
        # Right away, a one-token request: how long until the model is free for it?
        start = time.perf_counter()
        httpx.post(args.server + "/v1/chat/completions", json=body("Hi", 1), timeout=300)
        kind = "streamed" if stream else "not streamed"
        print(
            f"after giving up on a {kind} request, the next one took "
            f"{time.perf_counter() - start:.2f} s"
        )


# Run main() when this file is started as a program, but not when another file imports it.
# (The processes of step 6 import this file again; this line keeps them from running main.)
if __name__ == "__main__":
    try:
        main()
    except ModelUnavailable as error:
        print("The model could not be reached:", error)
