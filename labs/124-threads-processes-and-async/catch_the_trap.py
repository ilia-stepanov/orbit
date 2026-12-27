"""How to find a blocking call inside async code. Part 4 of the lab.

Run (from the project folder, ~/orbit):

    uv run python labs/124-threads-processes-and-async/catch_the_trap.py

It takes about five seconds. No database, no graphics card, no network.

The trap: a blocking call (time.sleep, an ordinary HTTP or database call, a long calculation)
inside `async def` freezes the event loop, and with it every other task. Nothing crashes;
everything is only slower. Three ways to catch it:

What the script does:
    1. Measures the "lag" of the event loop: a small task that wants to wake up every 10 ms
       notes how late it really woke up. Then it runs a job that pauses with `await
       asyncio.sleep(0.2)` (no lag), and a job that blocks with time.sleep(0.2) (the lag
       jumps to about 200 ms). A service can watch this number all the time.
    2. Runs the blocking job again in asyncio's debug mode, which logs every step of a task
       that held the loop longer than loop.slow_callback_duration (100 ms by default; we set
       50 ms). The log line names the task that blocked.
    3. Reminds you of the third way: the linter. `uv run ruff check` flags time.sleep inside
       async def (rule ASYNC251) and blocking HTTP calls (rule ASYNC210) before the code runs.

Words used below:
    event loop    the part of asyncio that switches between tasks, always to one that can go on
    task          one coroutine (an `async def` function that has been called) that the event
                  loop runs, pauses at `await` and resumes
    lag           how much later than planned a task gets to run: a sign that something else
                  held the event loop
    debug mode    a setting of asyncio that checks more and logs slow steps; slower, so it is
                  for finding problems, not for normal running
"""

import asyncio
import logging
import sys
import time

TICK = 0.01  # the watcher wants to wake up every 10 ms


async def watch_lag(lags: list[float], stop: asyncio.Event) -> None:
    """Wake up every TICK seconds and note how late each wake-up was, in seconds.

    In:  a list to fill, and an event (a flag) that says when to stop.
    If the event loop is free, each wake-up is late by well under a millisecond. If some
    other task blocks the loop, the wake-up must wait until that task gives control back.
    """
    while not stop.is_set():
        planned = time.perf_counter() + TICK
        await asyncio.sleep(TICK)
        lags.append(time.perf_counter() - planned)


async def polite_job() -> None:
    """Wait 0.2 s the right way: the event loop serves other tasks meanwhile."""
    await asyncio.sleep(0.2)


async def blocking_job() -> None:
    """Wait 0.2 s the wrong way: time.sleep holds the one thread of the event loop."""
    time.sleep(0.2)  # noqa: ASYNC251  (the trap, on purpose)


async def worst_lag(job) -> float:
    """Run the watcher next to job() three times; give back the worst lag seen, in ms."""
    lags: list[float] = []
    stop = asyncio.Event()
    watcher = asyncio.create_task(watch_lag(lags, stop))  # starts running at the next await
    await asyncio.sleep(0.05)  # let the watcher settle in
    for _ in range(3):
        await job()
        await asyncio.sleep(0.05)
    stop.set()
    await watcher
    return 1000 * max(lags)


def main() -> None:
    print("=== 1. The lag of the event loop (the worst wake-up, in ms) ===")
    print(f"  await asyncio.sleep(0.2): worst lag {asyncio.run(worst_lag(polite_job)):6.1f} ms")
    print(f"  time.sleep(0.2):          worst lag {asyncio.run(worst_lag(blocking_job)):6.1f} ms")

    print("\n=== 2. asyncio's debug mode names the task that blocked ===")
    # asyncio writes its warnings through Python's logging; print them with the rest of the output
    # (stdout), so that they appear in order.
    logging.basicConfig(level=logging.WARNING, format="  log: %(message)s", stream=sys.stdout)

    async def run_with_debug() -> None:
        asyncio.get_running_loop().slow_callback_duration = 0.05  # report steps over 50 ms
        await asyncio.create_task(blocking_job(), name="blocking_job")

    asyncio.run(run_with_debug(), debug=True)  # debug=True switches debug mode on

    print("\n=== 3. The linter catches it before the code runs ===")
    print("  uv run ruff check  ->  ASYNC251 Async functions should not call `time.sleep`")


if __name__ == "__main__":
    main()
