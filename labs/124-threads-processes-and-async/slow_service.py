"""A stand-in service that only waits: the "slow partner" of 'Threads, processes and async'.

Run it by hand, from the project folder (~/orbit), if you want to look at it alone:

    uv run uvicorn --app-dir labs/124-threads-processes-and-async slow_service:app --port 8124

(You do not have to: waits.py starts it by itself and stops it at the end.) Then, in another
terminal, ask it to wait 50 milliseconds:

    curl "http://127.0.0.1:8124/wait?ms=50"

It needs no database, no graphics card and no network beyond your own computer.

Why it exists: a real service (a partner's API, a database, the language model) makes the
caller wait. To measure how threads, processes and async code help with waiting, we need a
service whose waits are exactly known. This one does nothing but wait the number of
milliseconds it is asked for, and then answers {"waited_ms": 50}.

What this file does:
    1. /wait: an `async def` endpoint that waits with `await asyncio.sleep()`. While it
       waits, the event loop serves other requests: 100 requests at once all wait together.
    2. /wait-def: a plain `def` endpoint that waits with `time.sleep()`. FastAPI runs plain
       `def` endpoints in a pool of worker threads (40 threads by default, a limit set by
       AnyIO, the library under FastAPI that runs functions in threads), so up to 40 of them
       can wait at the same time.
    3. /wait-blocking: an `async def` endpoint that waits with `time.sleep()`: THE TRAP.
       time.sleep() does not give control back to the event loop, so the one thread that
       runs every async endpoint is frozen, and the requests are served one after another.

Words used below:
    endpoint      one address of a web service, such as /wait
    event loop    the part of asyncio (Python's library for async code) that switches between
                  tasks, always to one that can go on; uvicorn runs every `async def`
                  endpoint in one event loop, in one thread
    uvicorn       the program that runs a FastAPI app: it listens on a port, reads requests
                  and hands them to the app
    thread pool   a fixed group of threads (lines of work inside one program) that take jobs
                  from a queue; a job waits in the queue while all threads are busy
    blocking      waiting without giving control back, so nothing else in the same thread
                  can run in the meantime
"""

import asyncio
import time

from fastapi import FastAPI, Query

app = FastAPI(title="Stand-in service that waits")

# How long a caller may ask the service to wait: from 0 to 5 seconds. Query(...) makes FastAPI
# check the number and answer 422 ("your request is wrong") if it is outside these limits.
WAIT_MS = Query(50, ge=0, le=5_000)


@app.get("/wait")
async def wait(ms: int = WAIT_MS) -> dict:
    """Wait `ms` milliseconds the right way for async code, then answer.

    In:  ms, the milliseconds to wait (from the address, such as /wait?ms=50).
    Out: {"waited_ms": ms}.
    `await asyncio.sleep()` pauses only this request: the event loop serves others meanwhile.
    """
    await asyncio.sleep(ms / 1000)  # asyncio.sleep takes seconds
    return {"waited_ms": ms}


@app.get("/wait-def")
def wait_def(ms: int = WAIT_MS) -> dict:
    """Wait `ms` milliseconds with a blocking sleep, in a plain `def` endpoint.

    FastAPI sees a plain `def` and runs it in its thread pool, so the blocking sleep freezes
    only that worker thread, not the event loop. At most 40 such requests run at once; the
    41st waits for a free thread.
    """
    time.sleep(ms / 1000)
    return {"waited_ms": ms}


@app.get("/wait-blocking")
async def wait_blocking(ms: int = WAIT_MS) -> dict:
    """THE TRAP: a blocking sleep inside `async def`.

    FastAPI runs `async def` endpoints directly in the event loop. time.sleep() never says
    "await", so the loop cannot switch to anything else: every other request waits until
    this one is done. Never do this in real code (use await asyncio.sleep, an async library,
    or a plain `def` endpoint).
    The linter ruff catches this mistake (its rule ASYNC251, "blocking sleep in async
    function"); the `noqa` comment below tells it that here the mistake is on purpose.
    """
    time.sleep(ms / 1000)  # noqa: ASYNC251
    return {"waited_ms": ms}
