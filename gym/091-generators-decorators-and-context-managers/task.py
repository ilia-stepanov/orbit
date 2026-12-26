"""Generators, decorators and context managers. Fill the three gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/091-generators-decorators-and-context-managers

Then run the whole file, to see your three tools on a few made-up rides:

    uv run python gym/091-generators-decorators-and-context-managers/task.py

What the file does:
    1. batched(): a generator that cuts any iterable into lists of `size` items, the last
       list shorter. The tests compare it with itertools.batched (gap 1).
    2. timed(): a decorator that logs how long every call of a function took, keeps the
       function's name and docstring with functools.wraps, and logs also when the function
       raises (gap 2).
    3. scratch_folder(): a context manager that makes a new empty folder, hands it to the
       with block, and always deletes it afterwards, also when the block raises (gap 3).
    4. main() uses all three on a few made-up rides.

Words used below:
    generator         a function with `yield` in it. Calling it runs nothing; each next()
                      runs it up to the next `yield`, which hands out one value and pauses
    yield             "hand this value out and pause here"
    decorator         a function that takes a function and returns a new one (a wrapper);
                      `@timed` above a `def` means f = timed(f)
    *args, **kwargs   all the positional and all the named arguments of a call, handed on
    functools.wraps   copies the name and docstring of the original function onto the wrapper
    perf_counter      time.perf_counter(): Python's most precise stopwatch, in seconds
    logger            the object a module writes its log lines to: log.info("...") writes a
                      line of level INFO ('A small pipeline: read, check, write')
    context manager   an object that sets something up when a `with` block starts and cleans
                      up when it ends, however it ends
    try/finally       the `finally` block runs whether the `try` block ended well or raised
    shutil.rmtree     deletes a folder and everything inside it
"""

import contextlib
import functools
import logging
import shutil
import sys
import tempfile
import time
from pathlib import Path

# The logger of this task, with its name written out ('A small pipeline: read, check, write').
log = logging.getLogger("orbit.gym.timed")


# --- 1. A generator of batches -------------------------------------------------------------------


def batched(items, size):
    """Hand out the items in lists of `size`, the last list shorter if the items run out.

    In:  any iterable (a list, a file, a generator, even an endless stream) and a size >= 1.
    Out: a generator of lists: batched(range(10), 4) -> [0, 1, 2, 3], [4, 5, 6, 7], [8, 9].
         No items, no batch: batched([], 4) hands out nothing.
    Memory: one batch at a time; it takes from `items` only what the current batch needs.
    Every batch is a NEW list: a batch handed out earlier must never change later.
    """
    if size < 1:
        raise ValueError("size must be at least 1")
    # YOUR CODE (gap 1, about 7 lines): start an empty list `batch`. For each item, append it;
    #   when the batch holds `size` items, yield it and start a NEW empty list (not
    #   batch.clear(), which would empty the list already handed out). After the loop, yield
    #   the last batch if it is not empty.
    yield from ()  # (remove this line: it hands out nothing)


# --- 2. A decorator that times any function --------------------------------------------------------


def timed(func):
    """Wrap func so that every call logs how long it took.

    In:  any function. Out: a wrapper that
         - calls func with the same arguments and returns what func returns;
         - logs one INFO line, exactly log.info("%s took %.1f ms", func.__name__, ms), where ms
           is the time of the call in milliseconds measured with time.perf_counter();
         - logs that line also when func raises, and then lets the exception through
           (try: return func(...)  finally: log ...);
         - keeps func's name and docstring (functools.wraps).
    """

    # YOUR CODE (gap 2, about 8 lines): define `wrapper(*args, **kwargs)` decorated with
    #   @functools.wraps(func). Inside: note started = time.perf_counter(); then
    #   try: return func(*args, **kwargs)
    #   finally: compute ms and write the log line above.
    #   Return wrapper (the function itself, not a call of it).
    return func  # (replace: this returns the function unchanged, with no timing)


# --- 3. A context manager that always cleans up ------------------------------------------------------


@contextlib.contextmanager
def scratch_folder(parent):
    """Make a new empty folder under `parent`, hand it to the with block, always delete it.

    In:  the folder to make it in. Use:
             with scratch_folder(Path("data/tmp")) as folder:
                 ...write files into folder...
    The folder and everything in it are deleted when the block ends, also when the block
    raises; the exception is NOT swallowed: the caller still gets it.
    """
    # A new folder with a unique name, such as data/tmp/scratch-k3j9x2a1 (ready).
    folder = Path(tempfile.mkdtemp(dir=parent, prefix="scratch-"))
    # YOUR CODE (gap 3, 4 lines): hand the folder to the with block with `yield folder`, and
    #   make sure shutil.rmtree(folder) runs however the block ends: put the yield inside
    #   try: ... and the rmtree inside finally: ... (if the block raises, Python raises the
    #   exception again at the yield line, inside this function).
    yield folder  # (replace: without try/finally nothing is ever deleted)


# --- 4. The three on a few made-up rides ---------------------------------------------------------------


@timed
def total_fare(batch):
    """The sum of the fares of a batch of (ride id, fare) pairs, in dollars."""
    return round(sum(fare for _ride, fare in batch), 2)


def main():
    """Use the three tools on ten made-up rides and print what happens."""
    # The log lines go to the terminal, next to the prints, without the time of day.
    logging.basicConfig(
        stream=sys.stdout, level=logging.INFO, format="%(levelname)s %(name)s %(message)s"
    )
    started = time.perf_counter()
    rides = [(f"r{i}", 5.0 + i) for i in range(1, 11)]  # r1 costs 6.0 ... r10 costs 15.0
    # functools.partial makes a new function with some arguments filled in: batches_of_4(x)
    # is batched(x, size=4). Functions are objects that can be made and passed around.
    batches_of_4 = functools.partial(batched, size=4)
    batches = batches_of_4(rides)
    print("batched() returned a", type(batches).__name__)
    for batch in batches:
        rides_in_batch = [ride for ride, _fare in batch]
        print("batch of", len(batch), "rides:", rides_in_batch, "total", total_fare(batch))
    print("total_fare keeps its name and docstring:", total_fare.__name__, "|", total_fare.__doc__)
    parent = Path(tempfile.gettempdir())  # the system's folder for temporary files (/tmp)
    try:
        with scratch_folder(parent) as folder:
            (folder / "part-0.csv").write_text("ride,fare\nr1,6.0\n", encoding="utf-8")
            print("inside the block, the folder exists:", folder.exists())
            raise RuntimeError("the job failed halfway")
    except RuntimeError as error:
        print("the block raised:", error, "| the folder still exists:", folder.exists())
    if folder.exists():  # tidy up by hand while gap 3 is still open
        shutil.rmtree(folder)
    print(f"main() took {(time.perf_counter() - started) * 1000:.1f} ms")


if __name__ == "__main__":
    main()
