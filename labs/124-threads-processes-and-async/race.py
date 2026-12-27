"""Thread safety: a race on a shared counter, shown and fixed. Part 3 of the lab.

Run (from the project folder, ~/orbit):

    uv run python labs/124-threads-processes-and-async/race.py

It takes about a minute (the slow fix in step 3 is slow on purpose). No database, no
graphics card, no network.

The story: a service counts the requests it has served in a dictionary, stats["requests"].
FastAPI runs plain `def` endpoints in several threads at once, so several threads add to
the same counter at the same time. 8 threads each count 200,000 requests: the counter must
end at 8 x 200,000 = 1,600,000.

What the script does (each way 5 times; it prints every result):
    1. `counter += 1` on a shared number, without a lock.
    2. `stats["requests"] = stats.get("requests", 0) + 1`, without a lock. Updates get lost:
       two threads read the same old value, both add one, and both write the same new value.
    3. The same line inside `with lock:`. Always right, and slow: 8 threads queue for one lock
       1,600,000 times.
    4. Each thread counts in its own local variable and adds its total to the shared counter
       once, under the lock. Always right, and fast.

Words used below:
    thread        a line of work inside a program; the threads of one program share its
                  memory, so they can all change the same dictionary
    GIL           the global interpreter lock: only the thread that holds it runs Python
                  code. Python passes it from thread to thread now and then, and the
                  moment it does so is not under your control.
    race          a bug whose result depends on the order in which threads happen to run:
                  here, two threads read, add and write the same counter at the same time
    lock          threading.Lock(): a key that only one thread can hold at a time. `with
                  lock:` waits for the key, runs the block, and gives the key back, even if
                  the block raises an error.
    atomic        done in one step that no other thread can cut into
"""

import statistics
import threading
import time

THREADS = 8
PER_THREAD = 200_000
RIGHT = THREADS * PER_THREAD  # 1,600,000: what the counter must say at the end
RUNS = 5

counter = 0  # the shared number of step 1
stats: dict[str, int] = {}  # the shared dictionary of steps 2 to 4
lock = threading.Lock()


def plain_plus_one() -> None:
    """Step 1: `+=` on a shared number. Read, add one, write: three steps, no lock."""
    global counter
    for _ in range(PER_THREAD):
        counter += 1


def get_plus_one() -> None:
    """Step 2: read with .get(), add one, write back. A thread can be paused right after
    .get() has returned, while another thread reads the same old value."""
    for _ in range(PER_THREAD):
        stats["requests"] = stats.get("requests", 0) + 1


def get_plus_one_locked() -> None:
    """Step 3: the same line, but only the thread that holds the lock may run it."""
    for _ in range(PER_THREAD):
        with lock:
            stats["requests"] = stats.get("requests", 0) + 1


def count_locally_then_add() -> None:
    """Step 4: count in a local variable (no other thread sees it), then add the total to the
    shared counter once, under the lock: one locked update per thread instead of 200,000."""
    mine = 0
    for _ in range(PER_THREAD):
        mine += 1
    with lock:
        stats["requests"] = stats.get("requests", 0) + mine


def run(work, read) -> tuple[int, float]:
    """Start THREADS threads that all run work(), wait for them, and read the counter.

    In:  the function each thread runs, and a function that reads the counter at the end.
    Out: (the counter's final value, seconds on the clock).
    """
    global counter
    counter = 0
    stats.clear()
    threads = [threading.Thread(target=work) for _ in range(THREADS)]
    start = time.perf_counter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()  # wait until this thread has finished
    return read(), time.perf_counter() - start


def main() -> None:
    print(f"{THREADS} threads x {PER_THREAD:,} = {RIGHT:,} counts expected; {RUNS} runs each\n")
    for label, work, read in (
        ("1. counter += 1, no lock", plain_plus_one, lambda: counter),
        ("2. stats.get() + 1, no lock", get_plus_one, lambda: stats["requests"]),
        ("3. the same inside `with lock:`", get_plus_one_locked, lambda: stats["requests"]),
        ("4. count locally, add once", count_locally_then_add, lambda: stats["requests"]),
    ):
        results = [run(work, read) for _ in range(RUNS)]
        values = [value for value, _ in results]
        lost = [RIGHT - value for value in values]
        seconds = statistics.median(s for _, s in results)
        print(f"{label}")
        print(f"   final counts: {', '.join(f'{v:,}' for v in values)}")
        print(f"   lost counts:  {', '.join(f'{x:,}' for x in lost)}   median time {seconds:.2f} s\n")  # fmt: skip


if __name__ == "__main__":
    main()
