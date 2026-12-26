# Results: generators, decorators and context managers

Runs of the four scripts on this server (Python 3.12.16, the usual CPython; NumPy 2.5.5), on 2026-12-26. No database, no graphics card, no network. All rides, orders and fares in the scripts are made up, except part 3 of `part2_batches.py`, which reads the first 200,000 real rides of January 2019 (NYC TLC yellow taxi trips, the CSV file that 'Files bigger than memory' makes with `uv run python -m orbit.pipelines.rides_stream make-csv`).

```bash
uv run python labs/091-generators-decorators-and-context-managers/part1_generators.py
uv run python labs/091-generators-decorators-and-context-managers/part2_batches.py
uv run python labs/091-generators-decorators-and-context-managers/part3_decorators.py
uv run python labs/091-generators-decorators-and-context-managers/part4_context_managers.py
```

Every line below is the same on every run, except: the times (milliseconds and nanoseconds), the clock times at the start of the log lines, and the random part of the temporary file's name in part 6 of `part4_context_managers.py`. The memory numbers of tracemalloc (Python's own counter of the memory its objects take) were the same in every run.

## The numbers, over 7 runs of each script

Other programs share the server, so each timing below is the median (the middle value after sorting) of 7 runs of the script, each run itself printing a median.

**List comprehension against generator expression** (`part1_generators.py`, part 8; the sum of 1,000,000 made-up fares with 10% added; each run prints the median of 5 timings, taken with tracemalloc switched off, and the peak of one more run with tracemalloc on):

| | Peak memory of new Python objects | Time (median of the 7 runs' medians) | The 7 runs |
|---|---|---|---|
| `sum([... for i in range(N)])` (a list) | 31,685.9 kB (30.9 MB) | 96.5 ms | 94.4 to 111.3 ms |
| `sum(... for i in range(N))` (a generator expression) | 0.5 kB | 89.6 ms | 88.9 to 91.7 ms |

`sys.getsizeof` (the size of the object itself, without the objects it points to): the list of a million fares 8,448,728 bytes (its slots only: 8 bytes per reference, plus room to grow), the generator 200 bytes.

**What a decorator adds to each call** (`part3_decorators.py`, part 7; `add(1, 2)` called 200,000 times per timing, 20,000 times for the written log line, 7 timings per run; the log lines go into memory, not onto the screen):

| | Per call (median of the 7 runs) | The 7 runs | Times plain |
|---|---|---|---|
| plain `add()` | 82 ns | 50 to 82 ns | 1 |
| `@passthrough` (a wrapper with `functools.wraps` that only calls the function) | 231 ns | 155 to 254 ns | 2.8 to 3.1 (median 3.1) |
| `@timed`, its INFO line skipped (logger at WARNING) | 473 ns | 470 to 514 ns | 5.7 to 9.5 |
| `@timed`, its INFO line written | 12,168 ns (12.2 µs) | 11,700 to 12,922 ns | 143 to 253 |

The plain call took either about 50 ns or about 82 ns depending on the run (5 runs gave 82, 2 gave 50 and 51); the ratio of the wrapper to the plain call stayed between 2.8 and 3.1.

**Batches of real rides** (`part2_batches.py`, part 3, the same in every run): the peak of Python objects while the first 200,000 rides are cut into batches. With the loop's name `batch` kept on the finished batch while the next one is built, two batches are alive at the peak; with `del batch` at the end of each turn, one.

| Batch size | Batches | Peak | Peak with `del batch` | Bytes per row (with `del batch`) |
|---|---|---|---|---|
| 1,000 | 200 | 1.6 MB | 0.8 MB | 820 |
| 10,000 | 20 | 15.8 MB | 7.9 MB | 828 |
| 100,000 | 2 | 152.4 MB | 76.7 MB | 805 |

## part1_generators.py

```
=== Part 1: a generator, step by step ===
after gen = fares(RIDES): generator | GEN_CREATED, frame at line 64, locals {}
    [inside] the function starts
    [inside] about to hand out the fare of r1
next(gen) -> 12.5
    GEN_SUSPENDED, frame at line 72, locals {'ride_id': 'r1', 'fare': 12.5}
    [inside] resumed after r1
    [inside] about to hand out the fare of r2
next(gen) -> 7.0
    GEN_SUSPENDED, frame at line 72, locals {'ride_id': 'r2', 'fare': 7.0}
    [inside] resumed after r2
    [inside] about to hand out the fare of r3
next(gen) -> 30.25
    [inside] resumed after r3
    [inside] no rides left: the function ends
the fourth next(gen) raised StopIteration
    GEN_CLOSED, no frame any more
next(gen, 'empty') -> empty

=== Part 2: what a for loop does ===
iter(prices): list_iterator | iter(it) is it: True
a list has __next__: False | its iterator has: True
a generator is its own iterator: iter(gen) is gen: True
the loop by hand: [12.5, 7.0, 30.25]

=== Part 3: the class against the generator ===
class:     [12.5, 7.0, 30.25]
generator: (its prints are switched off here)
           [12.5, 7.0, 30.25]

=== Part 4: a generator can be used once ===
sum(gen) the first time:  49.75
sum(gen) the second time: 0 (used up: the function has ended)
bool(gen) is True even for no rides: `if gen:` cannot test emptiness
len(gen) -> TypeError: object of type 'generator' has no len()
a RideFile, summed twice: 49.75 49.75

=== Part 5: yield from ===
all_days(DAY_1, DAY_2): [12.5, 7.0, 30.25]
itertools.chain:        [12.5, 7.0, 30.25]

=== Part 6: errors come late, and closing early runs finally ===
read_lines(missing file) returned: generator
the FileNotFoundError came at the first next(), not at the call
first line: ride,fare
we stop early and close the generator:
    [inside] finally: leaving the with block, which closes the file
state after close(): GEN_CLOSED
found r1,12.5 -> break
    [inside] finally: leaving the with block, which closes the file

=== Part 7: send() ===
send(10.0) -> 10.0
send(20.0) -> 15.0
send(60.0) -> 30.0

=== Part 8: list comprehension against generator expression, 1,000,000 fares ===
same sum: True
sys.getsizeof: the list 8,448,728 bytes (its slots only), the generator 200 bytes
list       peak   31,685.9 kB, median  102.5 ms of 5 runs
generator  peak        0.5 kB, median  101.4 ms of 5 runs
```

## part2_batches.py

```
=== Part 1: batched() against itertools.batched ===
ours:      [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]
itertools: [(0, 1, 2, 3), (4, 5, 6, 7), (8, 9)]
the same batches in 1,000 random cases: True
an empty input gives no batch at all: []

=== Part 2: lazy ===
after batched(stream, 3): items taken = 0
first batch: [0, 1, 2] | items taken = 3
second batch: [3, 4, 5] | items taken = 6
three batches of an endless stream: [[0, 1], [2, 3], [4, 5]]
batched([1, 2, 3], 0) returned a generator
ours raises at the first next(): size must be at least 1
itertools.batched raises at the call: n must be at least one

=== Part 3: batches of real rides ===
batches of   1,000: 200 batches, the last of   1,000 rows, peak    1.6 MB; with `del batch`   0.8 MB,  820 bytes per row
batches of  10,000:  20 batches, the last of  10,000 rows, peak   15.8 MB; with `del batch`   7.9 MB,  828 bytes per row
batches of 100,000:   2 batches, the last of 100,000 rows, peak  152.4 MB; with `del batch`  76.7 MB,  805 bytes per row

=== Part 4: the batch feeder ===
epoch 0: x batches [[4.0, 8.0, 3.0, 9.0], [0.0, 2.0, 5.0, 6.0], [1.0, 7.0]]
         sizes [4, 4, 2] | every point once: True
epoch 1: x batches [[7.0, 1.0, 3.0, 0.0], [9.0, 5.0, 8.0, 4.0], [6.0, 2.0]]
         sizes [4, 4, 2] | every point once: True
the same seed gives the same first epoch: True

=== Part 5: the feeder in a training loop ===
400 steps: slope 3.0194, intercept 1.9987
exact best line: slope 3.0034, intercept 1.9867
the feeder alone, 400 batches: median 0.64 ms of 5 runs (training 5.8 ms)
```

## part3_decorators.py

```
=== Part 1: functions are objects ===
check is negative_price: True | check.__name__: negative_price
broken rules of o2: ['negative price', 'missing date']
apply_to_all(negative_price, ...): [True, False]

=== Part 2: closures ===
above_1000({'price': 6735.0}): True
the remembered value: above_1000.__closure__[0].cell_contents = 1000
made in a loop, asked about a price of 50: [False, False, False]
made by make_limit_check:                  [True, False, False]

=== Part 3: a decorator that times any function ===
2026-12-26 14:36:59,714 INFO orbit.labs.decorators total_fares took 2.1 ms
total_fares(...) -> 4975000.0
2026-12-26 14:36:59,735 INFO orbit.labs.decorators failing_step took 20.1 ms
failing_step raised: the file has a header but no rows (and its time was logged first)

=== Part 4: with and without functools.wraps ===
with wraps   : __name__='total_fares' __doc__='Add up a list of fares.' signature=(fares)
without wraps: __name__='wrapper' __doc__=None signature=(*args, **kwargs)
with wraps, the original is kept: total_fares.__wrapped__ -> total_fares
a registry of two steps without wraps: ['wrapper'] (one step lost)

=== Part 5: retry(times=3) ===
2026-12-26 14:36:59,745 WARNING orbit.labs.decorators fetch failed (partner not reachable), attempt 1 of 3
2026-12-26 14:36:59,755 WARNING orbit.labs.decorators fetch failed (partner not reachable), attempt 2 of 3
fails twice, then answers -> 302 orders after 3 calls
2026-12-26 14:36:59,776 WARNING orbit.labs.decorators fetch failed (partner not reachable), attempt 1 of 3
2026-12-26 14:36:59,786 WARNING orbit.labs.decorators fetch failed (partner not reachable), attempt 2 of 3
always fails -> ConnectionError: partner not reachable after 3 calls

=== Part 6: stacking order ===
@timed above @retry: one log line for all three attempts
2026-12-26 14:36:59,806 WARNING orbit.labs.decorators fetch_timed_outside failed (partner not reachable), attempt 1 of 3
2026-12-26 14:36:59,816 WARNING orbit.labs.decorators fetch_timed_outside failed (partner not reachable), attempt 2 of 3
2026-12-26 14:36:59,826 INFO orbit.labs.decorators fetch_timed_outside took 30.5 ms
@retry above @timed: one log line per attempt
2026-12-26 14:36:59,837 INFO orbit.labs.decorators fetch_timed_inside took 10.1 ms
2026-12-26 14:36:59,837 WARNING orbit.labs.decorators fetch_timed_inside failed (partner not reachable), attempt 1 of 3
2026-12-26 14:36:59,847 INFO orbit.labs.decorators fetch_timed_inside took 10.1 ms
2026-12-26 14:36:59,847 WARNING orbit.labs.decorators fetch_timed_inside failed (partner not reachable), attempt 2 of 3
2026-12-26 14:36:59,857 INFO orbit.labs.decorators fetch_timed_inside took 10.1 ms

=== Part 7: the cost of a decorator, per call ===
plain add()                                82 ns per call (  1.0 x plain), median of 7 runs
@passthrough (wraps, nothing else)        243 ns per call (  3.0 x plain), median of 7 runs
@timed, the INFO line skipped             510 ns per call (  6.2 x plain), median of 7 runs
@timed, the INFO line written           11963 ns per call (146.6 x plain), median of 7 runs
```

## part4_context_managers.py

```
=== Part 1: open() in a with block ===
inside the block: file.closed = False
after the block:  file.closed = True
after a block that raised: file.closed = True

=== Part 2: what with does ===
a block that ends well:
    __enter__ runs; what it returns is put on the name after `as`
    the block runs; value = 'the value after as'
    __exit__(exc_type=None, exc=None, tb at line None)
a block that raises:
    __enter__ runs; what it returns is put on the name after `as`
    the block runs and raises KeyError
    __exit__(exc_type=<class 'KeyError'>, exc=KeyError('order_id'), tb at line 111)
    the KeyError came through, after __exit__: KeyError('order_id')

=== Part 3: a timer block that logs in every case ===
2026-12-26 14:37:02,972 INFO orbit.labs.context_managers sum the fares took 16.2 ms
timer.seconds was kept: True
2026-12-26 14:37:02,992 WARNING orbit.labs.context_managers load the day failed after 20.1 ms: FileNotFoundError
the caller still gets the error: FileNotFoundError('orders_2018-08-01.csv')

=== Part 4: suppressing ===
after the block: the program goes on, the error is gone
contextlib.suppress(FileNotFoundError): the same
a PermissionError is not swallowed: only the named kind is

=== Part 5: contextlib.contextmanager ===
inside: the folder exists: True | files: ['part-0.csv']
after a block that ended well: exists = False
after a block that raised:      exists = False
the broken version, after a block that raised: exists = True (left behind)

=== Part 6: atomic_path() of 'Idempotency: safe to run twice' ===
we write into: .orders.csv.tmp-5c7f582a
after the block: the real file holds 2 rows
a write that failed halfway: the real file still holds 2 rows
temporary files left next to it: []
```

