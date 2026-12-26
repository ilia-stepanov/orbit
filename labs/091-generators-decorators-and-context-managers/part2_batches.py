"""Part 2: generators that feed data in batches. Read each part, predict, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/091-generators-decorators-and-context-managers/part2_batches.py

It needs no database, no graphics card and no network, and writes nothing. Part 3 reads the
first 200,000 rides of data/raw/taxi/yellow_tripdata_2019-01.csv, the CSV file that
'Files bigger than memory' makes (`uv run python -m orbit.pipelines.rides_stream make-csv`);
without that file, part 3 is skipped. About half a minute in all.

What the script does:
    1. batched(): our own generator that cuts any iterable into lists of `size` items, the
       last one shorter. Compared with itertools.batched (Python 3.12), which gives tuples.
    2. It is lazy: on an endless stream it still hands out the first batches, and it takes
       from its input only the items of the batch it is building. A trap: an error in the
       arguments comes only at the first next(), while itertools.batched raises at once.
    3. Batches of real rides: the rides of 'Files bigger than memory' cut into batches of
       1,000, 10,000 and 100,000 rows. The peak memory grows with the batch, not the file.
    4. The batch feeder of a training loop: shuffle the positions with a seeded random
       generator, then hand out batches of NumPy arrays; a new order every epoch, every point
       once per epoch, the same batches for the same seed.
    5. The feeder in a tiny training loop: a straight line fitted by mini-batch gradient
       descent ('Batches, noise and bumpy ground'), compared with the exact best line.

Words used below:
    batch           a small group of items handled together: 100,000 rides written at once,
                    or 50 points that one training step looks at
    generator       a function with `yield`: it hands out one value (here one batch) each
                    time the next one is asked for, and pauses in between
    itertools       Python's module of ready-made iterator tools; itertools.batched(it, n)
                    is new in Python 3.12 and hands out tuples of n items
    NumPy array     NumPy's table of numbers, kept in one block of memory
    seed            the starting number of a random number generator: the same seed gives
                    the same "random" numbers ('Randomness you can repeat')
    permutation     the numbers 0 .. n-1 in a random order: rng.permutation(5) -> [3 0 4 1 2]
    epoch           one pass of training through all the points
    tracemalloc     Python's own tool that counts the memory Python's objects take
"""

import itertools
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

import numpy as np

# Make `import orbit...` work when this file is run directly: the package lives in src/.
PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))
from orbit.pipelines.rides_stream import CSV_FILE, read_rows

# --- 1. Our batched() against itertools.batched ---------------------------------------------------


def batched(items, size):
    """Hand out the items in lists of `size`, the last list shorter if the items run out.

    In:  any iterable (a list, a file, a generator, even an endless stream) and a size >= 1.
    Out: a generator of lists: batched(range(10), 4) -> [0, 1, 2, 3], [4, 5, 6, 7], [8, 9].
    Memory: one batch at a time. A new list is made for every batch, so a batch that was
    handed out never changes afterwards.
    """
    if size < 1:
        raise ValueError("size must be at least 1")
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:  # the batch is full: hand it out, start a new one
            yield batch
            batch = []  # a NEW list (batch.clear() would empty the one already handed out)
    if batch:  # the items ran out with a part-full batch: hand it out too
        yield batch


print("=== Part 1: batched() against itertools.batched ===")
print("ours:     ", list(batched(range(10), 4)))
print("itertools:", list(itertools.batched(range(10), 4)))
# 1,000 random cases: random lengths 0..30, random sizes 1..7, compared batch by batch.
rng = random.Random(91)
same = all(
    [list(b) for b in itertools.batched(items, size)] == list(batched(items, size))
    for items, size in ((list(range(rng.randint(0, 30))), rng.randint(1, 7)) for _ in range(1000))
)
print("the same batches in 1,000 random cases:", same)
print("an empty input gives no batch at all:", list(batched([], 3)))
print()


# --- 2. Lazy --------------------------------------------------------------------------------------


class Counting:
    """An endless iterator of 0, 1, 2, ... that counts how many items were taken from it."""

    def __init__(self):
        self.taken = 0

    def __iter__(self):
        return self

    def __next__(self):
        self.taken += 1
        return self.taken - 1


print("=== Part 2: lazy ===")
stream = Counting()
batches = batched(stream, 3)
print("after batched(stream, 3): items taken =", stream.taken)
print("first batch:", next(batches), "| items taken =", stream.taken)
print("second batch:", next(batches), "| items taken =", stream.taken)
print(
    "three batches of an endless stream:", list(itertools.islice(batched(itertools.count(), 2), 3))
)
wrong = batched([1, 2, 3], 0)  # no error yet: a generator runs nothing when called
print("batched([1, 2, 3], 0) returned a", type(wrong).__name__)
try:
    next(wrong)
except ValueError as error:
    print("ours raises at the first next():", error)
try:
    itertools.batched([1, 2, 3], 0)
except ValueError as error:
    print("itertools.batched raises at the call:", error)
print()


# --- 3. Batches of real rides ---------------------------------------------------------------------

ROWS = 200_000  # the first 200,000 rides of January 2019 (the end of the file is not read)


def batch_peak(size, release):
    """Cut the first ROWS rides into batches of `size`; return (batches, last size, peak MB).

    release=False: the loop keeps its name `batch` on the batch it has finished with, so
    while the generator builds the next batch, the old one is still alive: TWO batches at
    the peak. release=True deletes the name at the end of each turn (`del batch`), and only
    one batch is alive at a time.
    """
    tracemalloc.start()
    count, last = 0, 0
    rows = itertools.islice(read_rows(CSV_FILE), ROWS)  # stop after ROWS rows
    for batch in batched(rows, size):
        count, last = count + 1, len(batch)  # a real job would write the batch out here
        if release:
            del batch  # drop the last name on this batch: Python frees it at once
    _, peak = tracemalloc.get_traced_memory()  # the most Python objects held at one moment
    tracemalloc.stop()
    return count, last, peak / 1_048_576


print("=== Part 3: batches of real rides ===")
if CSV_FILE.exists():
    for size in (1_000, 10_000, 100_000):
        count, last, peak = batch_peak(size, release=False)
        _, _, peak_released = batch_peak(size, release=True)
        print(
            f"batches of {size:>7,}: {count:>3} batches, the last of {last:>7,} rows, "
            f"peak {peak:6.1f} MB; with `del batch` {peak_released:5.1f} MB, "
            f"{peak_released * 1_048_576 / size:4.0f} bytes per row"
        )
else:
    print(f"skipped: {CSV_FILE} is missing (make it with rides_stream make-csv)")
print()


# --- 4. The batch feeder of a training loop -------------------------------------------------------


def minibatches(x, y, batch_size, rng):
    """Hand out (x batch, y batch) pairs of NumPy arrays, in a new random order each call.

    In:  x and y, NumPy arrays with one row per point (the same length); the batch size; rng,
         a NumPy random generator made from a seed (np.random.default_rng(seed)).
    Out: a generator of pairs; together they hold every point exactly once, the last batch
         shorter when batch_size does not divide the number of points.
    Call it once per epoch: each call draws a new order from rng.
    """
    order = rng.permutation(len(x))  # the positions 0 .. n-1 in a random order
    for start in range(0, len(x), batch_size):
        chosen = order[start : start + batch_size]  # the positions of this batch
        yield x[chosen], y[chosen]  # picking rows by a list of positions makes a copy


print("=== Part 4: the batch feeder ===")
x = np.arange(10.0)  # 10 made-up points: x = 0 .. 9
y = 3 * x + 2  # and their answers
rng = np.random.default_rng(91)  # the seed: the same batches on every run
for epoch in range(2):
    batches = list(minibatches(x, y, 4, rng))
    print(f"epoch {epoch}: x batches", [b[0].tolist() for b in batches])
    print(
        "         sizes",
        [len(b[0]) for b in batches],
        "| every point once:",
        sorted(np.concatenate([b[0] for b in batches]).tolist()) == x.tolist(),
    )
first = [b[0].tolist() for b in minibatches(x, y, 4, np.random.default_rng(91))]
again = [b[0].tolist() for b in minibatches(x, y, 4, np.random.default_rng(91))]
print("the same seed gives the same first epoch:", first == again)
print()


# --- 5. The feeder in a training loop -------------------------------------------------------------

print("=== Part 5: the feeder in a training loop ===")
data_rng = np.random.default_rng(55)
x = data_rng.uniform(0, 2, 1000)  # 1,000 made-up points between 0 and 2
y = 3 * x + 2 + data_rng.normal(0, 1, 1000)  # a line with slope 3, intercept 2, plus noise
w, b, learning_rate = 0.0, 0.0, 0.1  # start with a flat line at 0
rng = np.random.default_rng(91)
started = time.perf_counter()
steps = 0
for epoch in range(20):  # 20 passes through the points
    for xb, yb in minibatches(x, y, 50, rng):  # 20 batches of 50 per epoch
        miss = w * xb + b - yb  # how far the line is from each point of the batch
        w -= learning_rate * 2 * float(np.mean(miss * xb))  # the gradient step of the slope
        b -= learning_rate * 2 * float(np.mean(miss))  # and of the intercept
        steps += 1
seconds = time.perf_counter() - started
best_w, best_b = np.polyfit(x, y, 1)  # the exact best line, for comparison
print(f"{steps} steps: slope {w:.4f}, intercept {b:.4f}")
print(f"exact best line: slope {best_w:.4f}, intercept {best_b:.4f}")
times = []
for _ in range(5):  # how long the 400 steps take: the median of 5 runs
    started = time.perf_counter()
    for epoch in range(20):
        for xb, yb in minibatches(x, y, 50, rng):
            pass
    times.append(time.perf_counter() - started)
print(
    f"the feeder alone, 400 batches: median {statistics.median(times) * 1000:.2f} ms of 5 runs (training {seconds * 1000:.1f} ms)"
)
