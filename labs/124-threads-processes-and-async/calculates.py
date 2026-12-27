"""A job that CALCULATES: the nearest seller of 1,000 customers, done four ways. Part 2 of the lab.

Run (from the project folder, ~/orbit):

    uv run python labs/124-threads-processes-and-async/calculates.py

It takes about three minutes. It reads the shop's database `orbit` once, at the start, and
changes nothing (every query is a SELECT). No graphics card, no network. Settings (optional):
--customers 1000 (how many customer areas), --repeats 3 (how many times each way is timed;
the median is printed).

What the script does:
    1. The places: the map position of every seller (3,088 sellers whose zip code has a
       position) and of 1,000 customer zip code areas, picked at random with a fixed seed
       (124), so every run uses the same ones. A position is the average of the area's rows
       in the table geolocation.
    2. The job: for every customer area, the nearest seller, in kilometers along the Earth's
       surface (the haversine formula, in plain Python with the math module): 1,000 x 3,088
       = 3,088,000 distances. Cut into 16 equal pieces of customers. The same job:
       a. one after another; b. in 8 threads; c. in 8 processes; d. as async tasks; and
       e. as async tasks that hand each piece to a process pool. For each way: the time, and
       "cores busy": the processor time used, divided by the time on the clock. 1.0 means one
       core worked all the time; 8.0 means eight cores did.
    3. More threads and more processes: 1, 2, 4, 8 threads and 1, 2, 4, 8, 16 processes.
    4. Calculations that let go of the GIL: hashlib's SHA-256 of 8 blocks of 32 MB, and the
       same haversine with NumPy on ALL 14,9xx customer areas against every seller (about 46
       million distances), each with 1 and with 8 threads.
    5. What a process costs to start: a pool of 8 processes with each start method of
       Python's multiprocessing (fork, forkserver, spawn), against a pool of 8 threads.
    6. What it costs to send data to a process and back (pickling): the cost per tiny task;
       the size and the time of pickling three results; the job of part 2 once more, but
       giving back every distance instead of only the nearest.

Words used below:
    CPU-bound     limited by calculation, not by waiting. This whole script is CPU-bound.
    core          one calculating unit of the processor; this server has 40 (80 with
                  hyper-threading, where one core runs two threads of instructions)
    thread        a line of work inside a program; the threads of one program share its
                  memory and, in the usual Python, its one GIL
    GIL           the global interpreter lock: in the usual Python (CPython), only the thread
                  that holds it may run Python code. Code written in C, such as NumPy's loops
                  and hashlib, can let go of it while it works.
    process       a separate running program, with its own memory and its own GIL
    pool          a fixed group of threads or processes that take jobs from a queue
    pickling      turning a Python object into bytes (module pickle), so it can be sent to
                  another process, and back into an object on the other side
    start method  how Python makes a new worker process: fork (copy this process),
                  spawn (start a fresh Python), forkserver (copy a small clean helper process)
    haversine     the distance between two places along the surface of a ball, from their
                  latitudes and longitudes ('Broadcasting: math without loops' explains it)
    median        the middle value of several timings after sorting; the server is shared,
                  so one slow run must not move the result
"""

import argparse
import asyncio
import hashlib
import math
import multiprocessing
import os
import pickle
import random
import resource
import statistics
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np

from orbit.data.shop_db import connect
from scratch.numbers.broadcasting import EARTH_RADIUS_KM, haversine_matrix

SEED = 124
PIECES = 16  # the job is cut into 16 equal pieces: enough for 1 to 16 workers

# Brazil lies between about 34 degrees south and 6 degrees north, 74 and 34 degrees west. A
# few rows of geolocation are elsewhere (typing mistakes); they are left out, as in
# 'Broadcasting: math without loops'.
BRAZIL_BOX = "geolocation_lat BETWEEN -34 AND 6 AND geolocation_lng BETWEEN -74 AND -34"
AREAS = f"""
    SELECT geolocation_zip_code_prefix AS zip, avg(geolocation_lat) AS lat,
           avg(geolocation_lng) AS lng
    FROM geolocation WHERE {BRAZIL_BOX} GROUP BY geolocation_zip_code_prefix
"""
SELLERS_SQL = f"""
    SELECT a.lat, a.lng FROM sellers s JOIN ({AREAS}) a ON a.zip = s.seller_zip_code_prefix
    ORDER BY s.seller_id                -- a fixed order, the same in every run
"""
CUSTOMER_AREAS_SQL = f"""
    SELECT a.lat, a.lng FROM ({AREAS}) a
    WHERE a.zip IN (SELECT customer_zip_code_prefix FROM customers)
    ORDER BY a.zip
"""


# ---------------------------------------------------------------------------------------------
# Helpers: time a job, count the processor time it used.
# ---------------------------------------------------------------------------------------------


def cpu_seconds() -> float:
    """Processor time used so far by this program AND by its finished child processes.

    resource.getrusage() asks the operating system. RUSAGE_SELF counts every thread of this
    program; RUSAGE_CHILDREN counts the worker processes once they have ended (a pool's
    workers end when its `with` block ends). ru_utime is time spent running our code,
    ru_stime time spent in the operating system on our behalf.
    """
    me = resource.getrusage(resource.RUSAGE_SELF)
    kids = resource.getrusage(resource.RUSAGE_CHILDREN)
    return me.ru_utime + me.ru_stime + kids.ru_utime + kids.ru_stime


def timed(job, repeats: int) -> tuple[float, float, float, float]:
    """Run job() `repeats` times.

    Out: (median seconds on the clock, fastest, slowest, median "cores busy"), where cores
    busy = processor seconds used during the run / seconds on the clock.
    """
    walls, busy = [], []
    for _ in range(repeats):
        cpu0, start = cpu_seconds(), time.perf_counter()
        job()
        wall = time.perf_counter() - start
        walls.append(wall)
        busy.append((cpu_seconds() - cpu0) / wall)
    return statistics.median(walls), min(walls), max(walls), statistics.median(busy)


def show(label: str, result, baseline: float | None = None, busy: bool = True) -> None:
    """Print one line: median time, range, cores busy (unless busy=False), and how many times
    faster than the baseline time, if one is given."""
    median, low, high, cores = result
    line = f"  {label:<42} {median:6.2f} s  (runs {low:.2f} to {high:.2f})"
    if busy:
        line += f"  cores busy {cores:4.1f}"
    if baseline is not None:
        line += f"  x{baseline / median:.1f}"
    print(line)


# ---------------------------------------------------------------------------------------------
# 1. The places.
# ---------------------------------------------------------------------------------------------


def load_places(n_customers: int) -> tuple[list, list, list]:
    """Read the positions from the database (read only).

    Out: (sellers, customers, all_customer_areas), each a list of (lat, lng) in degrees.
    `customers` are n_customers areas picked at random with the fixed seed.
    """
    with connect() as conn:
        sellers = [tuple(map(float, row)) for row in conn.execute(SELLERS_SQL)]
        areas = [tuple(map(float, row)) for row in conn.execute(CUSTOMER_AREAS_SQL)]
    customers = random.Random(SEED).sample(areas, n_customers)
    return sellers, customers, areas


def pieces(items: list, n: int) -> list[list]:
    """Cut a list into n pieces of (almost) equal size, keeping the order."""
    size = math.ceil(len(items) / n)
    return [items[i : i + size] for i in range(0, len(items), size)]


# ---------------------------------------------------------------------------------------------
# 2. The job, in plain Python.
# ---------------------------------------------------------------------------------------------


def nearest_sellers(customers: list, sellers: list, all_distances: bool = False) -> list:
    """For each customer, the distance in km to the nearest seller. Pure Python, no NumPy.

    In:  customers and sellers as lists of (lat, lng) in degrees; all_distances=True gives
         back every distance instead (used in part 6 to show the cost of a big result).
    Out: one number per customer (or, with all_distances, one list of distances each).
    The haversine formula, for one pair (phi is the latitude, lambda the longitude, radians):
        h = sin^2((phi2 - phi1) / 2) + cos(phi1) * cos(phi2) * sin^2((lambda2 - lambda1) / 2)
        distance = 2 * R * arcsin(sqrt(h)), with R = 6,371 km
    Every step is Python code, run by the interpreter one instruction at a time, so the
    thread that runs it needs the GIL the whole time.
    """
    s_phi = [math.radians(lat) for lat, _ in sellers]
    s_lam = [math.radians(lng) for _, lng in sellers]
    s_cos = [math.cos(p) for p in s_phi]  # computed once per seller, not once per pair
    out = []
    for lat, lng in customers:
        phi, lam = math.radians(lat), math.radians(lng)
        cos_phi = math.cos(phi)
        row = []
        for p2, l2, c2 in zip(s_phi, s_lam, s_cos):
            h = math.sin((p2 - phi) / 2) ** 2 + cos_phi * c2 * math.sin((l2 - lam) / 2) ** 2
            row.append(2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(h, 1.0))))
        out.append(row if all_distances else min(row))
    return out


def piece_job(args: tuple) -> list:
    """One piece of the job, with its arguments packed in one tuple (for pool.map)."""
    return nearest_sellers(*args)


def run_sequential(jobs: list) -> list:
    """a. The pieces one after another, in this thread."""
    return [result for job in jobs for result in piece_job(job)]


def run_threads(jobs: list, workers: int) -> list:
    """b. The pieces in a pool of threads. pool.map keeps the order of the pieces."""
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [result for part in pool.map(piece_job, jobs) for result in part]


def run_processes(jobs: list, workers: int, context=None) -> list:
    """c. The pieces in a pool of processes (the time includes starting the pool).

    Each piece (its customers, the 3,088 sellers) is pickled, sent to a worker, and its result
    pickled and sent back. `context` chooses the start method; None means Python's default
    (fork on Linux in Python 3.12; forkserver from Python 3.14).
    """
    with ProcessPoolExecutor(max_workers=workers, mp_context=context) as pool:
        return [result for part in pool.map(piece_job, jobs) for result in part]


async def run_async(jobs: list) -> list:
    """d. The pieces as async tasks. There is no `await` inside the calculation, so each task
    runs to its end before the next one starts: async code does not calculate in parallel."""

    async def one_piece(job: tuple) -> list:
        return piece_job(job)

    parts = await asyncio.gather(*(one_piece(job) for job in jobs))
    return [result for part in parts for result in part]


async def run_async_with_processes(jobs: list, workers: int) -> list:
    """e. Async tasks that hand each piece to a process pool and await the answer.

    loop.run_in_executor(pool, f, x) runs f(x) in the pool and gives back something the task
    can await. This is how an async server does a heavy calculation without freezing.
    """
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(max_workers=workers) as pool:
        parts = await asyncio.gather(*(loop.run_in_executor(pool, piece_job, j) for j in jobs))
    return [result for part in parts for result in part]


# ---------------------------------------------------------------------------------------------
# 4. Calculations that let go of the GIL.
# ---------------------------------------------------------------------------------------------


def sha256_of(block: bytes) -> str:
    """The SHA-256 fingerprint of a block of bytes. hashlib lets go of the GIL while it hashes
    data longer than 2,047 bytes, so other threads can run Python meanwhile."""
    return hashlib.sha256(block).hexdigest()


def numpy_nearest(args: tuple) -> np.ndarray:
    """The nearest seller of each customer, with NumPy (no Python loop over the pairs).

    haversine_matrix() builds the table of every customer against every seller with
    broadcasting ('Broadcasting: math without loops'); .min(axis=1) keeps each row's
    smallest. NumPy's loops over large arrays run in C and let go of the GIL while they run.
    """
    lat_c, lng_c, lat_s, lng_s = args
    return haversine_matrix(lat_c, lng_c, lat_s, lng_s).min(axis=1)


# ---------------------------------------------------------------------------------------------
# 5 and 6. What processes cost.
# ---------------------------------------------------------------------------------------------


def nap(_: int) -> int:
    """A task that does nothing but sleep 0.2 s, so that all 8 workers of a pool are needed.
    Out: the id of the process that ran it (os.getpid), to count the workers."""
    time.sleep(0.2)
    return os.getpid()


def add_one(x: int) -> int:
    """The tiniest task: almost all of its cost is sending it and its answer."""
    return x + 1


def pickle_cost(obj, repeats: int = 5) -> tuple[int, float]:
    """Size in bytes of an object once pickled, and the median time to pickle and unpickle it."""
    data = pickle.dumps(obj)
    times = []
    for _ in range(repeats):
        start = time.perf_counter()
        pickle.loads(pickle.dumps(obj))
        times.append(time.perf_counter() - start)
    return len(data), statistics.median(times)


# ---------------------------------------------------------------------------------------------
# The experiments.
# ---------------------------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--customers", type=int, default=1_000)
    parser.add_argument("--repeats", type=int, default=3)
    args = parser.parse_args()
    r = args.repeats

    print("=== 1. The places ===")
    sellers, customers, areas = load_places(args.customers)
    jobs = [(part, sellers) for part in pieces(customers, PIECES)]
    print(f"  {len(sellers):,} sellers, {len(customers):,} customer areas (seed {SEED}), "
          f"{len(customers) * len(sellers):,} distances; {len(jobs)} pieces")  # fmt: skip
    print(f"  Python's switch interval (how long a thread may keep the GIL when another "
          f"thread wants it): {1000 * __import__('sys').getswitchinterval():.0f} ms")  # fmt: skip

    print(f"\n=== 2. The job four ways (medians of {r} runs) ===")
    expected = run_sequential(jobs)  # the right answer, to check every other way against
    print(f"  check: median distance to the nearest seller {statistics.median(expected):.1f} km")
    assert run_threads(jobs, 8) == expected and run_processes(jobs, 8) == expected
    base = timed(lambda: run_sequential(jobs), r)
    show("a. one after another", base)
    show("b. 8 threads", timed(lambda: run_threads(jobs, 8), r), base[0])
    show("c. 8 processes (with start-up)", timed(lambda: run_processes(jobs, 8), r), base[0])
    show("d. async tasks", timed(lambda: asyncio.run(run_async(jobs)), r), base[0])
    show(
        "e. async tasks + 8 processes",
        timed(lambda: asyncio.run(run_async_with_processes(jobs, 8)), r),
        base[0],
    )

    print("\n=== 3. More threads, more processes ===")
    for workers in (1, 2, 4, 8):
        show(f"{workers:>2} threads", timed(lambda w=workers: run_threads(jobs, w), r), base[0])
    for workers in (1, 2, 4, 8, 16):
        show(f"{workers:>2} processes", timed(lambda w=workers: run_processes(jobs, w), r), base[0])

    print("\n=== 4. Calculations that let go of the GIL, in threads ===")
    blocks = [os.urandom(32_000_000) for _ in range(8)]  # 8 blocks of 32 MB of random bytes
    hashes = [sha256_of(b) for b in blocks]
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(sha256_of, blocks)) == hashes
    h1 = timed(lambda: [sha256_of(b) for b in blocks], r)
    show("SHA-256 of 8 x 32 MB, one after another", h1)

    def hash_in_threads():
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(sha256_of, blocks))

    show("SHA-256 of 8 x 32 MB, 8 threads", timed(hash_in_threads, r), h1[0])

    lat_s = np.array([p[0] for p in sellers])
    lng_s = np.array([p[1] for p in sellers])
    np_jobs = [
        (np.array([p[0] for p in part]), np.array([p[1] for p in part]), lat_s, lng_s)
        for part in pieces(areas, PIECES)
    ]
    print(f"  NumPy job: {len(areas):,} customer areas x {len(sellers):,} sellers = "
          f"{len(areas) * len(sellers):,} distances, in {len(np_jobs)} pieces")  # fmt: skip
    n1 = timed(lambda: [numpy_nearest(j) for j in np_jobs], r)
    show("NumPy haversine, one after another", n1)
    for workers in (2, 4, 8):

        def numpy_in_threads(w=workers):
            with ThreadPoolExecutor(w) as pool:
                list(pool.map(numpy_nearest, np_jobs))

        show(f"NumPy haversine, {workers} threads", timed(numpy_in_threads, r), n1[0])

    print("\n=== 5. Starting a pool of 8 and running 8 tasks of 0.2 s ===")
    print("  (the time minus 0.2 s is what starting and stopping the pool cost)")

    def pool_of_8(make_pool) -> None:
        with make_pool() as pool:
            assert len(set(pool.map(nap, range(8)))) in (1, 8)  # 1 for threads (one process)

    # "cores busy" is left out here: with forkserver the workers are children of the helper
    # process, not of this one, so the operating system does not count them for us.
    show("threads", timed(lambda: pool_of_8(lambda: ThreadPoolExecutor(8)), r), busy=False)
    for method in ("fork", "forkserver", "spawn"):
        ctx = multiprocessing.get_context(method)
        show(f"processes, {method}", timed(lambda c=ctx: pool_of_8(lambda: ProcessPoolExecutor(8, mp_context=c)), r), busy=False)  # fmt: skip

    print("\n=== 6. Sending data to a process and back: pickling ===")
    tiny = list(range(2_000))

    def tiny_tasks(make_pool, chunksize: int = 1) -> None:
        with make_pool() as pool:
            assert list(pool.map(add_one, tiny, chunksize=chunksize)) == [x + 1 for x in tiny]

    t_threads = timed(lambda: tiny_tasks(lambda: ThreadPoolExecutor(8)), r)
    t_procs = timed(lambda: tiny_tasks(lambda: ProcessPoolExecutor(8)), r)
    t_chunks = timed(lambda: tiny_tasks(lambda: ProcessPoolExecutor(8), chunksize=250), r)
    show("2,000 tiny tasks, 8 threads", t_threads)
    show("2,000 tiny tasks, 8 processes", t_procs)
    show("2,000 tiny tasks, 8 processes, 250 a send", t_chunks)
    print(f"  per task: threads {1e6 * t_threads[0] / len(tiny):.0f} us, processes "
          f"{1e6 * t_procs[0] / len(tiny):.0f} us (including the pool's start)")  # fmt: skip

    full_rows = nearest_sellers(customers, sellers, all_distances=True)
    for label, obj in (
        ("the job's answer: 1,000 nearest distances", expected),
        ("every distance, as lists of Python floats", full_rows),
        ("every distance, as one NumPy array", np.array(full_rows)),
        ("one piece's input: 63 customers + sellers", jobs[0]),
    ):
        size, seconds = pickle_cost(obj)
        print(f"  pickle {label:<44} {size / 1e6:8.2f} MB  {1000 * seconds:8.2f} ms")

    full_jobs = [(part, sellers, True) for part in pieces(customers, PIECES)]
    show("c. 8 processes, nearest only (part 2)", timed(lambda: run_processes(jobs, 8), r))
    show("c. 8 processes, every distance back", timed(lambda: run_processes(full_jobs, 8), r))


if __name__ == "__main__":
    main()
