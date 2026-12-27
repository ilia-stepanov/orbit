"""A job that WAITS: 100 calls to a slow service, done four ways. Part 1 of the lab.

Run (from the project folder, ~/orbit):

    uv run python labs/124-threads-processes-and-async/waits.py

It takes about two and a half minutes. It starts the stand-in service of slow_service.py on port 8124
(another port: --port 8200), calls it, and stops it at the end. It needs no database, no
graphics card and no internet: every request goes to your own computer.

Settings (all optional): --calls 100 (how many calls make the job), --ms 50 (how long the
service waits on each call), --repeats 5 (how many times each way is timed; the median is
printed), --port 8124.

What the script does:
    1. Starts the service in a separate program (uvicorn, one process) and waits until it
       answers.
    2. The job: 100 calls of GET /wait?ms=50. Each call waits 50 ms on the service, so one
       after another they need at least 100 x 50 ms = 5 s. The same job four ways:
       a. one after another (sequential), with one httpx.Client;
       b. with threads: concurrent.futures.ThreadPoolExecutor with 10 and with 100 threads;
       c. with processes: concurrent.futures.ProcessPoolExecutor with 8 processes (the time
          includes starting them);
       d. with async code: httpx.AsyncClient and asyncio.gather, all 100 at once, and with a
          semaphore of 10 places (at most 10 calls on their way at once).
    3. The trap on the client side: async code that calls the ordinary, blocking httpx.get()
       inside `async def`. The 100 calls run one after another again. The fix,
       asyncio.to_thread(), moves each blocking call into a thread.
    4. The trap on the server side: 100 requests sent at once to the three endpoints of the
       service: /wait (async def + await asyncio.sleep), /wait-def (plain def + time.sleep,
       which FastAPI runs in its pool of 40 threads) and /wait-blocking (async def +
       time.sleep, which freezes the event loop).
    5. The size of FastAPI's thread pool: 40 and then 41 requests of 500 ms at once to the
       plain `def` endpoint. 40 fit into the 40 threads; the 41st waits for a free one.

Words used below:
    I/O-bound     limited by waiting for input and output (the network, the disk, a
                  database), not by calculation. This whole script is I/O-bound.
    thread        a line of work inside a program; the threads of one program share its
                  memory. A thread that waits for the network lets the others run.
    process       a separate running program, with its own memory and its own Python
    pool          a fixed group of threads or processes that take jobs from a queue
    async code    code written with `async def` and `await`: one thread that switches between
                  many tasks, always to one that has something to do
    event loop    the part of asyncio that does that switching
    semaphore     a counter of free places: a task takes a place before its call and gives it
                  back after, so at most that many calls are on their way at once
    blocking      waiting without giving control back to the event loop
    median        the middle value of several timings after sorting; the server is shared
                  with other programs, so one slow run must not move the result
    ms, s         millisecond (a thousandth of a second), second
"""

import argparse
import asyncio
import math
import statistics
import subprocess
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent  # the folder of this lab, where slow_service.py is

# Connection limits of the httpx clients. httpx's default allows 100 connections per client;
# we allow 200, so that the client never becomes the bottleneck of our measurements.
LIMITS = httpx.Limits(max_connections=200, max_keepalive_connections=200)
# httpx gives up on an answer after 5 seconds by default. The trap of part 4 makes the last
# request wait about 5 seconds, so we allow 60.
TIMEOUT = 60.0


# ---------------------------------------------------------------------------------------------
# Helpers: start the service, time a function several times.
# ---------------------------------------------------------------------------------------------


def start_service(port: int) -> subprocess.Popen:
    """Start slow_service.py under uvicorn in a separate program, and wait until it answers.

    In:  the port to listen on.
    Out: the running program (call .terminate() on it to stop it).
    A separate program, not a thread of this one: the service then has its own Python and
    its own GIL, and its work does not mix with the client's work that we time.
    """
    command = [
        sys.executable,  # the same Python that runs this script (the project's, from uv)
        "-m",
        "uvicorn",
        "--app-dir",
        str(HERE),  # where to find slow_service.py
        "slow_service:app",  # the module and the FastAPI object inside it
        "--port",
        str(port),
        "--log-level",
        "warning",  # do not print a line for every request
    ]
    service = subprocess.Popen(command)
    for _ in range(100):  # try for up to 10 seconds
        try:
            httpx.get(f"http://127.0.0.1:{port}/wait?ms=0", timeout=1)
            return service
        except httpx.TransportError:  # not listening yet
            time.sleep(0.1)
    service.terminate()
    raise RuntimeError(f"the service did not start on port {port}")


def timed(job, repeats: int) -> tuple[float, float, float]:
    """Run job() `repeats` times and time each run.

    In:  a function without arguments, and how many times to run it.
    Out: (median, fastest, slowest) in seconds.
    """
    times = []
    for _ in range(repeats):
        start = time.perf_counter()  # Python's most precise stopwatch
        job()
        times.append(time.perf_counter() - start)
    return statistics.median(times), min(times), max(times)


def show(label: str, result: tuple[float, float, float], expected: float | None = None) -> None:
    """Print one line: the median time, the range, and what the arithmetic expects."""
    median, low, high = result
    line = f"  {label:<44} {median:6.2f} s   (runs {low:.2f} to {high:.2f} s)"
    if expected is not None:
        line += f"   expected about {expected:.2f} s"
    print(line)


# ---------------------------------------------------------------------------------------------
# 2a. One after another.
# ---------------------------------------------------------------------------------------------


def sequential(url: str, calls: int) -> None:
    """Make the calls one after another, with one client (one reused connection)."""
    with httpx.Client(limits=LIMITS, timeout=TIMEOUT) as client:
        for _ in range(calls):
            client.get(url).raise_for_status()  # raise an error if the answer is not 2xx


# ---------------------------------------------------------------------------------------------
# 2b. Threads.
# ---------------------------------------------------------------------------------------------

# Each thread gets its own httpx.Client, kept in a threading.local: an object whose
# attributes are different in every thread. So no two threads ever share one client.
_local = threading.local()


def call_in_thread(url: str) -> int:
    """One call, made with the client of the current thread. Out: the status code."""
    if not hasattr(_local, "client"):
        _local.client = httpx.Client(limits=LIMITS, timeout=TIMEOUT)
    return _local.client.get(url).status_code


def with_threads(url: str, calls: int, workers: int) -> None:
    """Make the calls in a pool of `workers` threads.

    pool.map(f, items) hands the items to the threads as they become free and gives back the
    results in the order of the items. Leaving the `with` block waits for all of them.
    """
    with ThreadPoolExecutor(max_workers=workers) as pool:
        statuses = list(pool.map(call_in_thread, [url] * calls))
    assert statuses == [200] * calls


# ---------------------------------------------------------------------------------------------
# 2c. Processes.
# ---------------------------------------------------------------------------------------------

_process_client: httpx.Client | None = None  # one client per worker process


def start_worker() -> None:
    """Runs once in every new worker process (the pool's `initializer`): make its client."""
    global _process_client
    _process_client = httpx.Client(limits=LIMITS, timeout=TIMEOUT)


def call_in_process(url: str) -> int:
    """One call, made with the client of the current worker process. Out: the status code.

    It lives at the top level of the module because a process pool sends the function to the
    worker by its name: the worker must be able to find it again (see calculates.py, part 6).
    """
    return _process_client.get(url).status_code


def with_processes(url: str, calls: int, workers: int) -> None:
    """Make the calls in a pool of `workers` processes; the time includes starting them."""
    with ProcessPoolExecutor(max_workers=workers, initializer=start_worker) as pool:
        statuses = list(pool.map(call_in_process, [url] * calls))
    assert statuses == [200] * calls


# ---------------------------------------------------------------------------------------------
# 2d. Async code.
# ---------------------------------------------------------------------------------------------


async def all_at_once(url: str, calls: int, places: int | None = None) -> None:
    """Make the calls as async tasks in one thread; with `places`, at most that many at once.

    asyncio.gather() starts all the tasks and waits until every one is done. Each task pauses
    at `await client.get(...)`, and the event loop runs another task in the meantime.
    """
    semaphore = asyncio.Semaphore(places) if places else None
    async with httpx.AsyncClient(limits=LIMITS, timeout=TIMEOUT) as client:

        async def one_call() -> int:
            if semaphore is None:
                return (await client.get(url)).status_code
            async with semaphore:  # take a place; give it back when the block ends
                return (await client.get(url)).status_code

        statuses = await asyncio.gather(*(one_call() for _ in range(calls)))
    assert statuses == [200] * calls


# ---------------------------------------------------------------------------------------------
# 3. The trap on the client side, and its fix.
# ---------------------------------------------------------------------------------------------


async def blocking_inside_async(url: str, calls: int) -> None:
    """THE TRAP: async tasks that call the ordinary, blocking httpx.get().

    Nothing in one_call() says `await` while it waits for the answer, so the event loop never
    gets control back: the 100 calls run one after another, as in 2a.
    """

    async def one_call() -> int:
        # Blocking: no await. ruff's rule ASYNC210 ("blocking HTTP call in async function")
        # catches this mistake; the noqa comment says that here it is on purpose.
        return httpx.get(url).status_code  # noqa: ASYNC210

    statuses = await asyncio.gather(*(one_call() for _ in range(calls)))
    assert statuses == [200] * calls


async def blocking_moved_to_threads(url: str, calls: int) -> None:
    """THE FIX: the same blocking call, handed to a thread with asyncio.to_thread().

    `await asyncio.to_thread(f, x)` runs f(x) in a worker thread and pauses only this task.
    asyncio's default thread pool has min(32, CPUs + 4) threads, so at most 32 at once here.
    """

    async def one_call() -> int:
        response = await asyncio.to_thread(httpx.get, url)
        return response.status_code

    statuses = await asyncio.gather(*(one_call() for _ in range(calls)))
    assert statuses == [200] * calls


# ---------------------------------------------------------------------------------------------
# The experiments.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", type=int, default=8124)
    parser.add_argument("--calls", type=int, default=100)
    parser.add_argument("--ms", type=int, default=50)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    n, ms, r = args.calls, args.ms, args.repeats
    base = f"http://127.0.0.1:{args.port}"
    url = f"{base}/wait?ms={ms}"
    wait = ms / 1000  # one call's wait, in seconds

    print(f"=== 1. Start the stand-in service on port {args.port} ===")
    service = start_service(args.port)
    try:
        print(f"  ready; each call waits {ms} ms on the service; medians of {r} runs")

        print(f"\n=== 2. The job: {n} calls of GET /wait?ms={ms} ===")
        show("a. one after another", timed(lambda: sequential(url, n), r), n * wait)
        for workers in (10, 100):
            rounds = math.ceil(n / workers)  # how many waves of calls the pool needs
            show(
                f"b. threads, {workers} in the pool",
                timed(lambda w=workers: with_threads(url, n, w), r),
                rounds * wait,
            )
        show(
            "c. processes, 8 in the pool (with start-up)",
            timed(lambda: with_processes(url, n, 8), r),
            math.ceil(n / 8) * wait,
        )
        show("d. async, all at once", timed(lambda: asyncio.run(all_at_once(url, n)), r), wait)
        # The same 100 calls with no wait at all: what the calls themselves cost (opening 100
        # connections, and the service reading and answering 100 requests in its one thread).
        no_wait = f"{base}/wait?ms=0"
        show("d. async, all at once, service waits 0 ms", timed(lambda: asyncio.run(all_at_once(no_wait, n)), r))  # fmt: skip
        show(
            "d. async, semaphore of 10 places",
            timed(lambda: asyncio.run(all_at_once(url, n, places=10)), r),
            math.ceil(n / 10) * wait,
        )

        print("\n=== 3. The trap on the client side: a blocking call inside async code ===")
        show(
            "blocking httpx.get() inside async def",
            timed(lambda: asyncio.run(blocking_inside_async(url, n)), r),
            n * wait,
        )
        show(
            "the fix: await asyncio.to_thread(httpx.get)",
            timed(lambda: asyncio.run(blocking_moved_to_threads(url, n)), r),
            math.ceil(n / 32) * wait,
        )

        print(f"\n=== 4. The server side: {n} requests sent at once to each endpoint ===")
        for path, expected, note in (
            ("/wait", wait, "async def + await asyncio.sleep"),
            ("/wait-def", math.ceil(n / 40) * wait, "plain def: FastAPI's 40 threads"),
            ("/wait-blocking", n * wait, "async def + time.sleep: THE TRAP"),
        ):
            target = f"{base}{path}?ms={ms}"
            show(
                f"{path:<15} {note}",
                timed(lambda t=target: asyncio.run(all_at_once(t, n)), r),
                expected,
            )

        # FastAPI's thread pool has 40 threads. 40 slow requests to the plain `def` endpoint
        # all fit in at once; the 41st must wait for a free thread, so the job takes two
        # rounds instead of one. A long wait (500 ms) makes the rounds easy to see.
        print("\n=== 5. The size of FastAPI's thread pool: 40 and 41 requests of 500 ms ===")
        slow = f"{base}/wait-def?ms=500"
        for count in (40, 41):
            show(
                f"/wait-def, {count} requests at once",
                timed(lambda c=count: asyncio.run(all_at_once(slow, c)), r),
                math.ceil(count / 40) * 0.5,
            )
    finally:
        service.terminate()  # stop the service even if something above failed
        service.wait()
        print("\nThe service is stopped.")


if __name__ == "__main__":
    main()
