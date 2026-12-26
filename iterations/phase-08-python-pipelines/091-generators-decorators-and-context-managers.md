# 091 · Generators, decorators and context managers

`DE` · `Scratch` · [Phase 08: The first pipeline](README.md) · 30 minutes

**Goal:** open up three Python tools that data and machine learning code uses all the time. Watch a generator pause and resume line by line, and write one that feeds data in batches, from ten made-up rides to 200,000 real ones and to the batches of NumPy arrays that a training loop eats. Write a decorator that times any function and writes the time into the log, and a context manager that always cleans up after itself, even when the code inside it fails. Measure what each one costs.

**You will learn:** what `yield` does inside: a function whose frame (its box of local variables) pauses instead of disappearing; the iterator protocol behind every `for` loop (`iter()`, `next()`, `StopIteration`), and the same iterator written as a class; why a generator can be used only once, and how to make something you can loop over twice; `yield from`, generator expressions, and `send()` in one sentence; how much memory a list of a million fares takes against a generator expression (30.9 MB against 0.5 kB in our run); a batch generator checked against Python's own `itertools.batched`, the trap that keeps two batches alive at once, and a seeded batch feeder for training; functions as objects and closures; a timer decorator, what breaks without `functools.wraps`, a decorator with settings (`retry(times=3)`) and the order of stacked decorators; what a decorator adds to every call (about 0.15 µs, and 12 µs when it writes a log line); the `with` statement, `__enter__` and `__exit__` and its three arguments, suppressing an exception or letting it through, `contextlib.contextmanager` with `try`/`finally`, and the pipeline's own context manager from 'Idempotency: safe to run twice'.

**Words you need first:**

- **Terminal, uv:** the terminal is the text window where you type commands; **uv** is the tool that installs Python and the libraries the project needs, and `uv run python file.py` runs a file with them ('Setup and first LLM call'). All commands on this page run in the project folder, `~/orbit`.
- **Generator (first meeting):** a function with `yield` in it. Calling it runs nothing; it hands out one value each time the next one is asked for, and pauses in between. 'Files bigger than memory' used a chain of them to read 7.7 million taxi rides with the memory of one row. This page opens them up.
- **Exception, `try`/`finally`:** an **exception** is Python's way of saying "this cannot go on"; raised, it travels up through the calls until a `try ... except` catches it. A `finally:` block runs in every case, whether the `try` block ended well or raised ('A small pipeline: read, check, write').
- **Logger:** the object a module writes its log lines to, such as `log.info("in=%d", count)`; the program decides where the lines go (a file, the terminal), and a line below the chosen **level** (DEBUG, INFO, WARNING, ERROR) is skipped ('A small pipeline: read, check, write').
- **Object, name:** an **object** is a value living in memory; a **name** (a variable) is a label stuck on an object, and an object lives as long as some name or list points to it ('Python traps that interviewers love').
- **NumPy array, seed, epoch:** a **NumPy array** is NumPy's table of numbers in one block of memory; a **seed** is the starting number of a random number generator, so the same seed gives the same "random" numbers ('Randomness you can repeat'); an **epoch** is one pass of training through all the examples, which are shuffled and cut into **batches** ('Batches, noise and bumpy ground').

> **From Kenji, head of the machine learning platform:** Tomás's arrival-time model will learn from millions of rides, and our training scripts are full of copied lines. Every team times its steps in its own way, last week a job that crashed left its temporary folder full of files behind, and one feeder loaded the whole month into memory before handing out the first batch. I want three small tools that everyone shares: one that hands out rides in batches, one way to time any step, and one way to make sure temporary things are always cleaned up. Please make sure the team understands how they work inside, because interviewers ask about all three.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read how the three tools work inside, with the outputs of our runs | 5 min |
| [Practice](#practice) | Run the four lab scripts, then write a batch generator, a timer decorator and a cleaning context manager | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught and this page uses: the chain of generators and the moving average of 'Files bigger than memory', the atomic writes of 'Idempotency: safe to run twice', objects and defaults from 'Python traps that interviewers love', loggers and exceptions from 'A small pipeline: read, check, write', and two older ideas from training: random generators and shuffling. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 091` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **generator** is a function with `yield` that hands out one value at a time; a **logger** is the object a module writes its log lines to; an **exception** is Python's signal that something cannot go on.

**1.** *(review: 'Files bigger than memory')* The rides job is a chain of generators: `read_rows()` hands rows to `good_rides()`, which hands the good ones to the step that counts them. What makes the rows move along the chain?

- A. `read_rows()` reads the whole file first, then hands the rows on
- B. Each generator runs in its own thread (a second line of work inside the program) and pushes rows forward
- C. `good_rides()` pushes every row onward as soon as it is read, whether anyone wants it or not
- D. Nothing moves until the last step asks for its next value; that request pulls one row through the whole chain

**Your answer:**

**2.** *(review: 'Files bigger than memory')* You need the 7.7 million fares of the month twice: once for their sum, once for their median (the middle value after sorting). The fares come from a generator. What is the problem?

- A. A generator hands out its values only once: either keep them in a list (the list of the month's fares peaked at 315 MB, over the 256 MB budget) or read the file a second time
- B. None: call `sum(fares)` and then `statistics.median(fares)` on the same generator
- C. A generator expression keeps all its values anyway, so the memory is the same as a list's
- D. Call `len()` on the generator first, so that it remembers its values

**Your answer:**

**3.** *(review: 'Files bigger than memory')* `MovingAverage(24)` keeps the last 24 hourly counts in a `deque(maxlen=24)` (a list that forgets its oldest item when a new one comes in and it is full) and their running sum. What does its `add()` return for the first 23 hours of the month?

- A. The average of the hours seen so far
- B. Zero
- C. An error, because the window is not full
- D. `None`, until 24 values have arrived (like pandas' `rolling(24).mean()`); from the 24th hour on, the average of the last 24

**Your answer:**

**4.** *(review: 'Idempotency: safe to run twice')* A run of the orders job writes two files for its day, the good rows and the rejected rows, each through `atomic_path()` (a temporary file in the same folder, then one rename onto the real name). The process is killed after the first rename and before the second. What does the day hold afterwards?

- A. Half of the new good rows, because the rename was cut in the middle
- B. Nothing: the folder is emptied by the crash
- C. The whole new file of good rows next to the whole old file of rejected rows: each file is all or nothing, but the two together are not one step; a re-run replaces both
- D. The old versions of both files, because a crash undoes the first rename

**Your answer:**

**5.** *(review: 'Python traps that interviewers love')* `t = ([1, 2],)` is a tuple (a sequence that cannot change) holding one list. What happens at `t[0] += [3]`?

- A. Nothing changes, and no error is raised
- B. A `TypeError` is raised, and the list inside has still become `[1, 2, 3]`: `+=` first extends the list in place, then fails to store it back into the tuple's slot
- C. The tuple is replaced by a new tuple `([1, 2, 3],)`, without an error
- D. A `TypeError` is raised, and the list stays `[1, 2]`

**Your answer:**

**6.** *(review: 'Python traps that interviewers love')* A dataclass (a class that writes its own setup code from a list of fields) declares the field `rejected: list = []`. What happens?

- A. Every object shares one list, silently
- B. Python refuses at once with `ValueError: mutable default <class 'list'> for field rejected is not allowed: use default_factory`; `field(default_factory=list)` makes a new list per object
- C. The field becomes `None`
- D. The list is copied for every object, so it is safe

**Your answer:**

**7.** *(review: 'A small pipeline: read, check, write')* The rides job writes `log.info(...)` to the logger `orbit.pipelines.rides_stream`. `setup_logging()` connected only the logger `orbit.pipelines` to the log file. Does the line reach the file?

- A. Yes: logger names with dots form a family, and a message travels up from `orbit.pipelines.rides_stream` to `orbit.pipelines` and its handlers
- B. No: every logger needs its own file handler
- C. Only if the line is an ERROR
- D. Only if the module calls `setup_logging()` itself when it is imported

**Your answer:**

**8.** *(review: 'A small pipeline: read, check, write')* A function catches a `ValueError` and writes `raise PipelineError("the header is wrong") from error`. What does `from error` do?

- A. It hides the original error, so the log stays short
- B. It turns the `PipelineError` into a `ValueError`
- C. It makes Python try the code again
- D. It keeps the original error attached to the new one, so the traceback (the printed list of calls that led to an error) shows both

**Your answer:**

**9.** *(review: 'Randomness you can repeat')* `spawn_generators(seed, count)` gives one random generator per job (one for the split, one for the sample of rows, one for the model), all built from one seed. Why not share one generator?

- A. One generator cannot make more than a million numbers
- B. Separate generators are faster on a graphics card
- C. Then drawing one more number for the split does not shift the numbers of the model, and one seed in the log still rebuilds all of them
- D. NumPy forbids passing one generator to two functions

**Your answer:**

**10.** *(review: 'Batches, noise and bumpy ground')* Training with batches, the points were shuffled once (one random order, kept for every epoch) or shuffled at the start of each epoch. What does a new order each epoch add?

- A. Nothing: one shuffle is always enough
- B. The batches differ from epoch to epoch, so the noise of different epochs is independent and their wobbles do not repeat; it gave the lowest end value in that lab
- C. It makes each step look at more points
- D. It sorts the points by their answer, which trains faster

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three tools that look like magic until you see their insides, each with the output of our runs. Every new word is explained the first time it appears. The outputs come from the four scripts in [`labs/091-generators-decorators-and-context-managers/`](../../labs/091-generators-decorators-and-context-managers/), run on our server with Python 3.12.16 and NumPy 2.5.5; all of them, and the medians of seven runs for every timing, are in [`results.md`](../../labs/091-generators-decorators-and-context-managers/results.md). The rides, orders and fares in them are made up, except 200,000 real taxi rides in theory part 5.

### 1. Three tools, one idea: code that runs around other code

All three tools answer the same need: **do something before and after a piece of code, without copying those lines everywhere.**

- A **generator** runs a function a little at a time: up to a value, pause, hand the value out, and go on only when the next value is wanted. Kenji's feeder needs this: hand out one batch, wait until training wants the next.
- A **decorator** wraps a function in another function, so that every call of it does something extra (start a stopwatch, call, stop, write the time). Kenji's "one way to time any step".
- A **context manager** sets something up when a block of code starts and cleans up when it ends, however it ends. Kenji's "temporary things are always cleaned up".

An everyday picture: a generator is a cook who makes one plate at a time, as the waiter asks for it, instead of cooking for the whole evening at once. A decorator is a gift wrapper: the present inside does not change, but whoever receives it unwraps the paper first. A context manager is a hotel room: you get the key when you arrive, and the room is cleaned when you leave, whether you leave happy or in a hurry.

### 2. Inside a generator: a frame that pauses

When an ordinary function is called, Python makes a **frame** for it: a box that holds its local variables and the line it is at. When the function returns, the frame is thrown away. A **generator function** is a function with `yield` in it, and it behaves differently: calling it returns a **generator** object that holds a frame which **pauses** instead of disappearing. Python's reference manual: "When a generator function is called, it returns an iterator known as a generator. ... By suspended, we mean that all local state is retained, including the current bindings of local variables".

Our generator, `fares()` in `part1_generators.py`, hands out the fare of each ride and prints what happens inside:

```python
def fares(rides):
    print("    [inside] the function starts")
    for ride_id, fare in rides:
        print(f"    [inside] about to hand out the fare of {ride_id}")
        yield fare  # hand the fare out and PAUSE here, keeping ride_id and fare
        print(f"    [inside] resumed after {ride_id}")
    print("    [inside] no rides left: the function ends")
```

What we got, with three made-up rides (r1 costs 12.5, r2 7.0, r3 30.25); `inspect.getgeneratorstate()` tells the state of a generator, and `gen.gi_frame` is its frame (line 64 of the script is the `def` line, line 72 the `yield`):

```
after gen = fares(RIDES): generator | GEN_CREATED, frame at line 64, locals {}
    [inside] the function starts
    [inside] about to hand out the fare of r1
next(gen) -> 12.5
    GEN_SUSPENDED, frame at line 72, locals {'ride_id': 'r1', 'fare': 12.5}
    [inside] resumed after r1
    [inside] about to hand out the fare of r2
next(gen) -> 7.0
    GEN_SUSPENDED, frame at line 72, locals {'ride_id': 'r2', 'fare': 7.0}
    ...
next(gen) -> 30.25
    [inside] resumed after r3
    [inside] no rides left: the function ends
the fourth next(gen) raised StopIteration
    GEN_CLOSED, no frame any more
```

Step by step:

1. **`gen = fares(RIDES)` printed nothing.** Not one line of the function ran. The generator is `GEN_CREATED`: its frame waits before the first line.
2. **`next(gen)`** runs the function from where it stands up to the next `yield`, hands out the value after `yield` (12.5) and pauses there: `GEN_SUSPENDED`, at line 72, with `ride_id` and `fare` kept in the frame.
3. **The next `next(gen)`** resumes on the line after the `yield` ("resumed after r1"), goes round the loop, and pauses at the `yield` again.
4. **When the function ends** (it falls off its last line or reaches `return`), `next()` raises **`StopIteration`**, the exception that means "no more values". The generator is `GEN_CLOSED` and its frame is gone; every later `next()` raises `StopIteration` again. `next(gen, "empty")` gives the default `"empty"` instead.

So `yield` is a `return` that keeps its place. That is the whole trick: the frame lives on, so the generator remembers where it was and what it held, and it can hand out a million values while only one exists at a time.

### 3. The protocol behind every `for` loop

Python has one rule for "things that hand out values one at a time", called the **iterator protocol**:

- An **iterable** is anything a `for` loop can walk: a list, a text, a dict, a file. Calling `iter(x)` on it gives an iterator.
- An **iterator** is an object with a method `__next__()`: `next(it)` gives the next value, or raises `StopIteration` when there is none. An iterator is also iterable: `iter(it)` gives back the iterator itself.

A list is iterable but not an iterator (our run: a list has no `__next__`; `iter(prices)` gave a `list_iterator`, which has one). A **generator is an iterator**: `iter(gen) is gen` printed `True`. The line `for price in prices: ...` is exactly this:

```python
iterator = iter(prices)
while True:
    try:
        price = next(iterator)
    except StopIteration:  # the for loop catches it and stops quietly
        break
    ...  # the body of the loop
```

**The same iterator as a class.** Without `yield`, you write the two methods yourself and keep your place in an attribute:

```python
class Fares:
    def __init__(self, rides):
        self.rides = rides
        self.position = 0  # where we are: the class must keep its place itself

    def __iter__(self):
        return self  # an iterator is its own iterator

    def __next__(self):
        if self.position >= len(self.rides):
            raise StopIteration  # no more values: say so with the exception
        fare = self.rides[self.position][1]
        self.position += 1
        return fare
```

`list(Fares(RIDES))` and the three-line generator `for _ride_id, fare in rides: yield fare` both gave `[12.5, 7.0, 30.25]`. The generator does the bookkeeping for you: its paused frame **is** the position. A class is worth it when the iterator needs extra methods or state that others read (a `reset()`, a count of rows seen).

**Used once.** A generator's function runs once; when it has ended, it stays ended. Our run: `sum(gen)` gave 49.75 the first time and **0** the second time, with no error. Two more surprises: `bool(gen)` is `True` even for a generator with no values, so `if gen:` cannot test whether anything is coming; and `len(gen)` raised `TypeError: object of type 'generator' has no len()`. To loop over something twice, make an iterable whose `__iter__` starts a **new** generator each time: our `RideFile` class did that, and `sum(again), sum(again)` gave 49.75 twice. A list, a file name you open again, or such a class can be walked many times; one generator object cannot.

**`yield from`.** `yield from other` hands out every value of another iterator, one at a time, as `for x in other: yield x` would. `all_days(DAY_1, DAY_2)`, with `yield from fares_quiet(day)` inside a loop over the days, gave `[12.5, 7.0, 30.25]`, the same as `itertools.chain` (Python's ready-made "one iterator after another"). `read_rows()` of 'Files bigger than memory' ends with `yield from enumerate(reader, start=2)`.

**Errors come late, and closing early runs `finally`.** Because calling a generator runs nothing, `read_lines(Path("no_such_file_2019-01.csv"))` returned a generator without any error; the `FileNotFoundError` came at the first `next()`. And a generator can be stopped before its end: `gen.close()` raises the exception `GeneratorExit` inside it, at the paused `yield`, so its `finally` blocks and `with` blocks run. Our `read_lines()` opens the file in a `with` block (theory part 8) inside the generator; after one line we closed it, and it printed `finally: leaving the with block, which closes the file`. The same happened after a `for` loop over it ended with `break`: when the last name on a generator is gone, CPython (the usual Python) closes it, and the file is closed.

**`send()`, in one sentence.** `gen.send(value)` resumes a paused generator like `next()` does, and makes the `yield` expression inside it give back `value`: our `running_average()` did `fare = yield average`, and `send(10.0)`, `send(20.0)`, `send(60.0)` gave 10.0, 15.0 and 30.0. You will rarely need it; Python's `async` code (code that waits for many things at once, such as many web requests) grew out of it.

### 4. Memory: a list comprehension against a generator expression

A **list comprehension** `[f(x) for x in xs]` builds the whole list at once (eager). The same with round brackets, `(f(x) for x in xs)`, is a **generator expression**: a generator in one line, which computes each value only when it is asked for (lazy). We added up one million made-up fares with 10% added, both ways, and measured the peak memory of new Python objects with **tracemalloc** (Python's own counter of the memory its objects take) and the time with tracemalloc switched off (it slows code down); seven runs of the script, each giving the median of 5 timings:

```python
total = sum([(i % 5000) / 100 * 1.1 for i in range(N)])  # a list of a million floats first
total = sum((i % 5000) / 100 * 1.1 for i in range(N))  # one float at a time
```

| | Peak memory | Time (median of 7 runs) |
|---|---|---|
| list comprehension | **30.9 MB** (31,685.9 kB) | 96.5 ms |
| generator expression | **0.5 kB** | 89.6 ms |

The same sum. The list held a million floats of 24 bytes each plus a slot of 8 bytes per float: about 32 bytes × 1,000,000 = 32 million bytes, which is 30.5 MB (1 MB = 1,048,576 bytes); a list also keeps a few spare slots to grow into, hence the 30.9 MB we saw. `sys.getsizeof()` (the size of an object itself, without the objects it points to) gave 8,448,728 bytes for the list's slots alone and **200 bytes** for the generator, whatever the number of fares. The generator was even a little faster here (about 7%): it never had to build and then free the big list. 'Files bigger than memory' found the same on the real month: 315 MB for the list of 7.7 million fares, 19 MB for the generator.

**When each.** A list when you need the values more than once, in any order, by position, or their count before the end, and they fit in memory. A generator when you pass through once, when the data is big or never ends (a stream of events), or when you may stop early (the first match).

### 5. A generator that feeds data in batches

A **batch** is a small group of items handled together: 100,000 rides written to a file at once, or 50 points that one training step looks at. Here is our batch generator (`part2_batches.py`; the practice has you write it):

```python
def batched(items, size):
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
```

**Checked against the reference.** Python 3.12 added **`itertools.batched(iterable, n)`**. Its documentation: "Batch data from the iterable into tuples of length n. The last batch may be shorter than n." Our run: ours gave `[[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]`, itertools gave `[(0, 1, 2, 3), (4, 5, 6, 7), (8, 9)]`: the same batches, as lists instead of tuples, and the same in 1,000 random cases. An empty input gives no batch at all. (Python 3.13 added a setting `strict=True` that raises an error when the last batch is short; our 3.12 refused it: `batched() takes at most 2 arguments (3 given)`.)

**Lazy, also with an endless stream.** We fed it a counting iterator that never ends. After `batches = batched(stream, 3)`, zero items had been taken; after the first batch, 3; after the second, 6. `itertools.islice` (which takes the first n values of any iterator) gave three batches of the endless `itertools.count()`: `[[0, 1], [2, 3], [4, 5]]`. A list-based version would never finish.

**A trap with errors.** `batched([1, 2, 3], 0)` returned a generator without complaint; the `ValueError` came only at the first `next()`. `itertools.batched([1, 2, 3], 0)` raised at once (`n must be at least one`), because it is written in C as a class that checks its arguments when it is made. If you want the check at the call, split the function: an ordinary function checks the arguments and then returns an inner generator.

**Batches of real rides, and the trap of two live batches.** We cut the first 200,000 rides of January 2019 (read with `read_rows()` from 'Files bigger than memory') into batches, and measured the peak with tracemalloc:

| Batch size | Batches | Peak | Peak with `del batch` |
|---|---|---|---|
| 1,000 | 200 | 1.6 MB | 0.8 MB |
| 10,000 | 20 | 15.8 MB | 7.9 MB |
| 100,000 | 2 | 152.4 MB | 76.7 MB |

The memory grows with the **batch**, not with the file: 200,000 rides or 7.7 million, a batch of 1,000 costs about 0.8 MB (805 to 828 bytes per row: a list of 19 short texts plus its line number). But why does the plain loop take **twice** that? In `for batch in batched(rows, size):`, the name `batch` still points to the finished batch while the generator builds the next one, so at the peak **two** batches are alive. `del batch` at the end of each turn (it removes the name, so Python frees the batch at once) halved the peak. Remember it when a batch is big: the memory of a batch loop is about two batches, unless the old one is let go.

**The batch feeder of a training loop.** Training in the machine learning phases does not want lists of rides: it wants batches of NumPy arrays, in a new random order every epoch ('Batches, noise and bumpy ground'). The same idea, with a seeded random generator:

```python
def minibatches(x, y, batch_size, rng):
    order = rng.permutation(len(x))  # the positions 0 .. n-1 in a random order
    for start in range(0, len(x), batch_size):
        chosen = order[start : start + batch_size]  # the positions of this batch
        yield x[chosen], y[chosen]  # picking rows by a list of positions makes a copy
```

A **permutation** is the numbers 0 to n−1 in a random order. With 10 points (x = 0 to 9), batches of 4 and `rng = np.random.default_rng(91)`, our run gave:

```
epoch 0: x batches [[4.0, 8.0, 3.0, 9.0], [0.0, 2.0, 5.0, 6.0], [1.0, 7.0]]
         sizes [4, 4, 2] | every point once: True
epoch 1: x batches [[7.0, 1.0, 3.0, 0.0], [9.0, 5.0, 8.0, 4.0], [6.0, 2.0]]
         sizes [4, 4, 2] | every point once: True
the same seed gives the same first epoch: True
```

Each call is one epoch: every point once, a new order each time (because the same `rng` moves on), the last batch shorter, and the same batches again for the same seed. In a tiny training loop (1,000 made-up points on the line y = 3x + 2 plus noise, batches of 50, 20 epochs, learning rate 0.1), the feeder gave 400 steps that reached slope 3.0194 and intercept 1.9987, close to the exact best line (3.0034 and 1.9867). Handing out the 400 batches took a median of 0.62 ms of 5 runs. PyTorch's `DataLoader` (the feeder of the deep learning phases) is the same idea with more settings: `batch_size`, `shuffle=True` for a new order each epoch, `generator=` for a seeded random generator, and `drop_last` (default `False`, as in ours; `True` throws the short last batch away).

### 6. Decorators: functions that wrap functions

**Functions are objects.** In Python a function is an object like a number or a list. `check = negative_price` puts a second name on the function (nothing is called); a dict can hold functions (`RULES = {"negative price": negative_price, "missing date": missing_date}`), and our run used it to list the broken rules of a made-up row: `['negative price', 'missing date']`. A function can be passed to another function, which calls it: `apply_to_all(negative_price, rows)`. And a function can **make and return** a function.

**Closures.** A function made inside another function keeps the variables it uses from there, even after the outer function has returned. Together they are a **closure**:

```python
def make_limit_check(limit):
    def too_expensive(row):
        return row["price"] > limit  # `limit` comes from the outer function

    return too_expensive  # the function itself, not a call of it


above_1000 = make_limit_check(1000)
```

`above_1000({"price": 6735.0})` gave `True`; `make_limit_check` had long returned, yet `limit` lives on in `above_1000.__closure__[0].cell_contents`, which printed `1000`. **A trap:** functions made in a loop, `[lambda row: row["price"] > limit for limit in (10, 100, 1000)]` (a **lambda** is a function written in one line), look up `limit` when they are **called**, not when they were made, so all three saw the last value, 1000: asked about a price of 50, they gave `[False, False, False]`. Made by `make_limit_check`, each call kept its own limit: `[True, False, False]`. ruff, the project's code checker, flags the trap with its rule B023.

**A decorator** is a function that takes a function and returns a new function, usually a **wrapper** that does something before and after calling the original. Our timer:

```python
log = logging.getLogger("orbit.labs.decorators")


def timed(func):
    @functools.wraps(func)  # the wrapper takes func's name, docstring and signature
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)  # call the original, hand back its result
        finally:
            ms = (time.perf_counter() - started) * 1000
            log.info("%s took %.1f ms", func.__name__, ms)  # values passed separately

    return wrapper


@timed
def total_fares(fares): ...
```

- **`@timed` above a `def` is short for `total_fares = timed(total_fares)`**, run once, when Python reads the `def`. From then on the name `total_fares` points to the wrapper, and the wrapper's closure holds the original as `func`.
- **`*args, **kwargs`** take every positional argument and every named argument, whatever they are, and hand them on unchanged, so one decorator fits any function.
- **`time.perf_counter()`** is Python's most precise stopwatch, which only moves forward ('How fast is your code?').
- **`try`/`finally`** writes the time in every case. Our `failing_step()` slept 20 ms and raised a `ValueError`: the log got `failing_step took 20.1 ms`, and then the caller still got the `ValueError`.
- **The logger** is the module's own, with its name written out, and the values are passed separately to `log.info`, as 'A small pipeline: read, check, write' taught. A line from our run: `2026-12-26 14:31:34,370 INFO orbit.labs.decorators total_fares took 2.0 ms`.

**What breaks without `functools.wraps`.** The wrapper is a new function named `wrapper`. Without `wraps`, that is what everybody sees:

```
with wraps   : __name__='total_fares' __doc__='Add up a list of fares.' signature=(fares)
without wraps: __name__='wrapper' __doc__=None signature=(*args, **kwargs)
```

The name, the **docstring** (the text under a `def` that says what it does, which `help()` shows) and the **signature** (the list of arguments) are lost. A log line written with the name would say "wrapper took 2.0 ms" for every step, and a registry of steps keyed by name lost one of two steps in our run: `['wrapper']`. `functools.wraps` copies these details onto the wrapper and keeps the original in `__wrapped__`. Python's documentation says it plainly: "Without the use of this decorator factory, the name of the example function would have been 'wrapper', and the docstring of the original example() would have been lost."

### 7. A decorator with settings, stacking, and what a decorator costs

**`retry(times=3)`: one more layer.** A decorator receives a function. To give it settings, you write a function that receives the settings and **returns a decorator**. That is a **decorator factory**, and it makes three layers:

```python
def retry(times=3, exceptions=(ConnectionError,)):  # layer 1: runs with the settings
    def decorator(func):  # layer 2: runs at the @ line, with the function
        @functools.wraps(func)
        def wrapper(*args, **kwargs):  # layer 3: runs at every call
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as error:  # only the kinds worth another try
                    if attempt == times:
                        raise  # out of attempts: let the last error through
                    log.warning(
                        "%s failed (%s), attempt %d of %d", func.__name__, error, attempt, times
                    )

        return wrapper

    return decorator
```

`@retry(times=3)` first **calls** `retry(times=3)`, which returns `decorator`; then Python applies `decorator` to the function, as for any `@`. That is why `@retry` without brackets would go wrong: Python would hand the function itself to `retry` as `times`. A made-up partner service that failed twice answered on the third call (`302 orders after 3 calls`, with two WARNING lines); one that always failed raised its `ConnectionError` after 3 calls. Only the named kinds are retried: a broken row is as broken on the second try. Real clients also wait between attempts, longer each time (**backoff**), as 'A client that survives errors' and 'Get data from an API' built.

**Stacking.** Several decorators above one `def` are applied from the bottom up: the one nearest the `def` first, the top one last. So the top one is the outermost wrapper, and it runs first at every call.

```python
@timed  # outer: applied last, runs first
@retry(times=3)  # inner: sits right around the function
def fetch_timed_outside(): ...  # the same as timed(retry(times=3)(fetch_timed_outside))
```

With a partner that failed twice, 10 ms per attempt: `@timed` above `@retry` wrote **one** line, `fetch_timed_outside took 30.4 ms`, the time of all three attempts together. Swapped, `@retry` above `@timed` wrote **three** lines of `took 10.1 ms`, one per attempt. Neither is wrong: decide whether you want to know how long the step took for the caller, or how long each try took.

**What a decorator costs, measured.** `add(a, b)` returns `a + b`, so almost all its time is the cost of calling it. We called it 200,000 times per timing (20,000 for the slowest kind), 7 timings per run, seven runs of the script:

| | Per call (median) | Compared with plain |
|---|---|---|
| plain `add()` | 82 ns | 1 |
| `@passthrough` (a wrapper with `wraps` that only calls the function) | 231 ns | about 3 times |
| `@timed`, its INFO line skipped (the logger set to WARNING) | 473 ns | about 6 times |
| `@timed`, its INFO line written (into memory) | 12,168 ns | about 150 times |

(A **nanosecond**, ns, is a billionth of a second; 1,000 ns is a microsecond, µs.) The plain call itself moved between about 50 and 82 ns from run to run on our shared server; the wrapper stayed 2.8 to 3.1 times the plain call. So: one more function call costs about 0.15 µs, two readings of the stopwatch and a skipped log line about 0.4 µs, and **writing** a log line about 12 µs. For a pipeline step that takes milliseconds, all of it is nothing. On a function called once per ride, it is not: 7,696,617 rides × 12.2 µs is about **94 seconds** of logging alone. Put the timer on the steps (read the month, sort, write), not on the function called for every row.

### 8. Context managers and the `with` statement

**`with` and `open()`.** You have written `with open(path) as file:` since the first pipeline. Our run: inside the block `file.closed` was `False`; after it, `True`; and after a block that raised a `ValueError` halfway, also `True`. The file is closed however the block ends.

**What `with` does.** A **context manager** is an object with two methods. `with manager as name:` does this:

1. calls `manager.__enter__()` and puts what it returns on `name` (for `open()`, the file itself);
2. runs the block;
3. calls `manager.__exit__(exc_type, exc, tb)` when the block ends, whether it ended well or raised.

The three arguments of **`__exit__`** describe the exception, if there was one: **`exc_type`** is its kind (a class, such as `KeyError`), **`exc`** the exception itself with its message, and **`tb`** its **traceback** (the record of where it happened; `tb.tb_lineno` is the line). For a block that ended well, all three are `None`. Our class `Show` printed them:

```
a block that ends well:
    __enter__ runs; what it returns is put on the name after `as`
    the block runs; value = 'the value after as'
    __exit__(exc_type=None, exc=None, tb at line None)
a block that raises:
    __enter__ runs; what it returns is put on the name after `as`
    the block runs and raises KeyError
    __exit__(exc_type=<class 'KeyError'>, exc=KeyError('order_id'), tb at line 111)
    the KeyError came through, after __exit__: KeyError('order_id')
```

**A timer block that logs in every case.** The decorator times a whole function; a context manager can time any few lines:

```python
class TimerBlock:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        self.started = time.perf_counter()
        return self  # so that `with TimerBlock(...) as timer:` can read timer.seconds

    def __exit__(self, exc_type, exc, tb):
        self.seconds = time.perf_counter() - self.started
        if exc_type is None:
            log.info("%s took %.1f ms", self.label, self.seconds * 1000)
        else:
            log.warning(
                "%s failed after %.1f ms: %s", self.label, self.seconds * 1000, exc_type.__name__
            )
        return False  # let the exception through
```

Our run: `sum the fares took 16.8 ms`; and for a block that slept 20 ms and raised `FileNotFoundError`, the WARNING line `load the day failed after 20.1 ms: FileNotFoundError`, after which the caller still got the error.

**Suppressing, or not.** What `__exit__` returns decides what happens to an exception. Python's reference manual: "If an exception is supplied, and the method wishes to suppress the exception (i.e., prevent it from being propagated), it should return a true value. Otherwise, the exception will be processed normally upon exit from this method." Our `IgnoreMissingFile` returns `True` only for `FileNotFoundError`. Deleting a file that does not exist inside it: the block stopped at that line (the line after it never ran), the error vanished, and the program went on after the `with` block. A `PermissionError` came through. Python has this ready-made: `with contextlib.suppress(FileNotFoundError):`. Swallow only the kinds you name, for a reason you can say ("a file that is already gone needs no deleting"); a context manager that returns `True` for everything is the `except Exception: pass` that 'A small pipeline: read, check, write' warned about.

**`contextlib.contextmanager`: a context manager written as a generator.** Writing a class with two methods is long. The decorator `@contextlib.contextmanager` turns a generator with **one** `yield` into a context manager: the code before the `yield` is the `__enter__`, the yielded value goes after `as`, and the code after it is the `__exit__`.

```python
@contextlib.contextmanager
def scratch_folder(parent):
    folder = Path(tempfile.mkdtemp(dir=parent, prefix="scratch-"))  # a new folder, unique name
    try:
        yield folder  # the with block runs here
    finally:
        shutil.rmtree(folder)  # delete the folder and everything in it
```

(`tempfile.mkdtemp` makes a new empty folder with a unique name; `shutil.rmtree` deletes a folder with everything inside it.) Our run: inside the block the folder existed and held `part-0.csv`; after a block that ended well, `exists = False`; after a block that raised a `ValueError` halfway, `exists = False` too.

**Why the `try`/`finally` is essential.** If the block raises, `contextmanager` raises the same exception **inside the generator, at the `yield` line**. Its documentation: "If an unhandled exception occurs in the block, it is reraised inside the generator at the point where the yield occurred. Thus, you can use a try…except…finally statement to trap the error (if any), or ensure that some cleanup takes place." Without `try`/`finally`, the cleanup line after the `yield` is skipped like any line after an exception. Our `scratch_folder_broken()`, the same function without them, left its folder behind after a failed block: `exists = True (left behind)`. This is exactly the bug behind Kenji's crashed job and its folder full of files. And the `finally` here does not swallow anything: the exception travels on to the caller. (To swallow it, the generator would have to catch it with `except` and not raise it again.)

**The pipeline's own context managers.** You have used several already:

- **`atomic_path()`** of 'Idempotency: safe to run twice' ([`src/orbit/pipelines/idempotent.py`](../../src/orbit/pipelines/idempotent.py)) is a `@contextmanager` with `try`/`except BaseException`/`raise` around its `yield`: it hands out a temporary path in the same folder, renames it onto the real name when the block ends well, and deletes it when the block raises. Our run on a temporary lake: a day of 2 rows written; then a write that raised after half a day: `the real file still holds 2 rows`, and `temporary files left next to it: []`.
- **`with` inside a generator.** `read_rows()` of 'Files bigger than memory' opens the month in a `with` block inside the generator, so the file is closed when the generator ends, fails, or is closed early (theory part 3).
- **pytest fixtures with `yield`** ('Test the pipeline'): the code before `yield` sets up, the code after it cleans up, the same shape as `@contextmanager`.
- **`with connect() as conn:`** in the shop's code: psycopg (the library that talks to PostgreSQL) saves the transaction when the block ends well, undoes it when the block raises, and closes the connection.
- Several managers in one `with`: `with atomic_path(path) as temp, temp.open("w") as file:` in `write_csv_atomic()`; they are left in the reverse order (the file is closed first, then renamed). For a number of managers known only while the program runs, `contextlib.ExitStack` collects them.

### 9. Where you meet the three tools

| Tool | In this course and in common libraries |
|---|---|
| Generator | `read_rows()` and the chain of 'Files bigger than memory'; `batched()` and `minibatches()` here; `itertools`; PyTorch's `DataLoader` (the feeder of the deep learning library) is an iterable of batches; reading a big dataset in streaming mode |
| Decorator | `@timed`, `@retry(...)` here; `@app.get("/v1/orders")` in FastAPI (the library that builds web services; the partner service of 'Get data from an API' and the model server register their addresses this way); `@pytest.fixture` and `@pytest.mark.parametrize` ('Test the pipeline'); `@dataclass`; `@functools.lru_cache` ('Python traps that interviewers love') |
| Context manager | `with open(...)`; `atomic_path()`; `with connect() as conn:`; `tempfile.TemporaryDirectory()`; `with torch.no_grad():` (no gradients while a model only predicts; its documentation says it also works as a decorator) |

### Key terms

| Term | Meaning |
|---|---|
| **yield** | "Hand this value out and pause here": the next `next()` resumes on the line after it |
| **Generator function** | A function with `yield` in it; calling it runs nothing and returns a generator |
| **Generator** | The object a generator function returns: an iterator whose paused frame keeps its local variables and its place |
| **Frame** | The box in which a running function keeps its local variables and the line it is at; a generator's frame pauses instead of disappearing |
| **Iterable** | Anything a `for` loop can walk; `iter(x)` gives an iterator over it |
| **Iterator** | An object that hands out values one at a time with `next()` and raises `StopIteration` at the end; `iter(it)` is `it` |
| **Iterator protocol** | The rule behind every `for` loop: `iter()` gives an iterator, `next()` the next value, `StopIteration` means "no more" |
| **StopIteration** | The exception `next()` raises when an iterator has no more values; a `for` loop catches it and stops |
| **Generator expression** | A generator in one line, `(f(x) for x in xs)`: lazy, unlike the list comprehension `[f(x) for x in xs]` |
| **yield from** | Hands out every value of another iterator, one at a time |
| **send()** | Resumes a paused generator and makes its `yield` expression give back the value sent |
| **Batch generator** | A generator that hands out items in groups of n, the last group shorter; `itertools.batched` in Python 3.12 |
| **Closure** | A function together with the variables it uses from the function it was made in, which live on after that function returned |
| **Decorator** | A function that takes a function and returns a new one, usually a wrapper; `@d` above a `def` means `f = d(f)` |
| **Wrapper** | The function a decorator returns: it does something before and after calling the original |
| **functools.wraps** | Copies the name, docstring and signature of the original function onto the wrapper and keeps the original in `__wrapped__` |
| **Decorator factory** | A function that takes settings and returns a decorator, as `retry(times=3)`: three layers of functions |
| **Context manager** | An object with `__enter__` (set up) and `__exit__` (clean up) that a `with` statement calls around a block |
| **with statement** | `with manager as name:` calls `__enter__`, runs the block, and calls `__exit__` however the block ends |
| **`__exit__` arguments** | The kind of exception, the exception and its traceback, or three `None` when the block ended well; a true return value suppresses the exception |
| **contextlib.contextmanager** | Turns a generator with one `yield` into a context manager; the exception of the block is raised again at the `yield` |

### Common mistakes

- Expecting `gen = make_gen()` to run something, or to raise an error. Nothing runs until the first `next()`; errors come then.
- Looping twice over one generator: the second loop gets nothing, with no error (`sum` gave 0). Keep a list, or make an iterable whose `__iter__` starts a new generator.
- `if gen:` to test for values (always `True`), `len(gen)` (a `TypeError`).
- A list comprehension where a generator expression would do: 30.9 MB against 0.5 kB for a million fares.
- In a batch generator, `batch.clear()` instead of `batch = []`: the batch already handed out is emptied too.
- Forgetting that a batch loop holds two batches at its peak while the next one is built; `del batch` lets the old one go.
- Functions made in a loop that use the loop variable: they all see its last value (ruff B023). Make them with a function, as `make_limit_check()` does.
- A decorator without `functools.wraps`: every wrapped function is called `wrapper` and has no docstring.
- `@retry` without brackets when the decorator takes settings: the function is handed to `retry` as its first setting.
- Stacking decorators without thinking about the order: the top one runs first and wraps everything below it.
- A timer that writes a log line on a function called once per row: 12 µs × 7.7 million rides is about 94 s.
- A timer without `try`/`finally`: the slow call that failed, the one you most want to see, is never logged.
- `@contextmanager` without `try`/`finally` around the `yield`: the cleanup is skipped when the block raises, and the folder stays behind.
- An `__exit__` that returns `True` for every exception, or `contextlib.suppress(Exception)`: bugs disappear silently.

### Read more

- Python documentation, [*Functional Programming HOWTO: Generators*](https://docs.python.org/3/howto/functional.html#generators): iterators, generator expressions, `yield`, `send()` and `close()`.
- Python documentation, [*Yield expressions*](https://docs.python.org/3/reference/expressions.html#yield-expressions): what "suspended" means, quoted in part 2.
- Python documentation, [*itertools.batched*](https://docs.python.org/3/library/itertools.html#itertools.batched): the reference our `batched()` is tested against.
- Python documentation, [*functools.wraps*](https://docs.python.org/3/library/functools.html#functools.wraps): what the wrapper takes from the original.
- Python documentation, [*With statement context managers*](https://docs.python.org/3/reference/datamodel.html#context-managers): `__enter__`, `__exit__` and its three arguments.
- Python documentation, [*contextlib*](https://docs.python.org/3/library/contextlib.html): `contextmanager`, `suppress`, `ExitStack`.
- PEP 343, [*The "with" Statement*](https://peps.python.org/pep-0343/), and PEP 380, [*Syntax for Delegating to a Subgenerator*](https://peps.python.org/pep-0380/): why `with` and `yield from` were added, with their exact meaning.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database, no graphics card and no network are needed. The scripts write only into temporary folders that they delete again.

This is a **Scratch** iteration that opens something up instead of building it, so it adds nothing to `src/scratch/` (the project's library of ideas built by hand). The four lab scripts are in [`labs/091-generators-decorators-and-context-managers/`](../../labs/091-generators-decorators-and-context-managers/), each with comments that explain every line; your task, a batch generator, a timer decorator and a cleaning context manager, is in [`gym/091-generators-decorators-and-context-managers/`](../../gym/091-generators-decorators-and-context-managers/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)). The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Watch a generator pause, and feed batches (2 min)

```bash
uv run python labs/091-generators-decorators-and-context-managers/part1_generators.py
uv run python labs/091-generators-decorators-and-context-managers/part2_batches.py
```

The first script (a **generator** is a function with `yield` that hands out one value at a time) prints each `[inside]` line at the moment the generator runs it: check that `gen = fares(RIDES)` prints nothing, and that each `next(gen)` runs up to the `yield` and stops. Its last part times a list against a generator expression (5 runs each, a few seconds). The second cuts lists, an endless stream, 200,000 real rides and NumPy arrays into batches; its part 3 needs the rides CSV of 'Files bigger than memory' (`uv run python -m orbit.pipelines.rides_stream make-csv` makes it) and skips itself without it. Compare with theory parts 2 to 5: everything but the times must be the same.

### 2. Decorators and context managers at work (2 min)

```bash
uv run python labs/091-generators-decorators-and-context-managers/part3_decorators.py
uv run python labs/091-generators-decorators-and-context-managers/part4_context_managers.py
```

A **decorator** wraps a function in another one; a **context manager** sets up and cleans up around a `with` block. In the first output, find the log line that `failing_step` wrote **before** its error reached the caller, the two lines for `wrapper` and `total_fares` (with and without `functools.wraps`), and the one line against three lines of part 6 (stacking). In the second, find the `__exit__` line with three `None` and the one with `KeyError`, and `exists = True (left behind)` of the version without `try`/`finally`. Part 7 of the decorator script makes several million calls to time them, in a few seconds.

### 3. Fill the three gaps (5 min)

Open [`gym/091-generators-decorators-and-context-managers/task.py`](../../gym/091-generators-decorators-and-context-managers/task.py). Its top explains every word, and each gap marked `# YOUR CODE` says what to do:

1. **`batched(items, size)`**: start an empty list, append each item, `yield` the list when it holds `size` items and start a **new** list; after the loop, `yield` the last part-full list if it is not empty (theory part 5).
2. **`timed(func)`**: a `wrapper(*args, **kwargs)` with `@functools.wraps(func)`; inside, `started = time.perf_counter()`, then `try: return func(*args, **kwargs)` and `finally:` the line `log.info("%s took %.1f ms", func.__name__, ms)` (part 6).
3. **`scratch_folder(parent)`**: the folder is made for you; put `yield folder` inside `try:` and `shutil.rmtree(folder)` inside `finally:` (part 8).

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/091-generators-decorators-and-context-managers
```

Before you write anything, 13 of the 17 tests fail. They compare your batches with Python's own `itertools.batched` on hand-made cases and 500 random ones, check that your generator takes from an endless stream only what the current batch needs and that a batch handed out never changes later; check that the wrapped function keeps its result, its name and its docstring, and writes exactly one line `NAME took X.X ms`, also when the function raises; and check that the folder exists inside the block and is gone after it, also after a block that raised, while the exception still reaches the caller. When you see `17 passed`, compare your lines with [Answers: practice](#answers-practice).

### 4. Your three tools on ten made-up rides (1 min)

```bash
uv run python gym/091-generators-decorators-and-context-managers/task.py
```

What we got with the solution (the times can differ):

```
batched() returned a generator
INFO orbit.gym.timed total_fare took 0.0 ms
batch of 4 rides: ['r1', 'r2', 'r3', 'r4'] total 30.0
INFO orbit.gym.timed total_fare took 0.0 ms
batch of 4 rides: ['r5', 'r6', 'r7', 'r8'] total 46.0
INFO orbit.gym.timed total_fare took 0.0 ms
batch of 2 rides: ['r9', 'r10'] total 29.0
total_fare keeps its name and docstring: total_fare | The sum of the fares of a batch of (ride id, fare) pairs, in dollars.
inside the block, the folder exists: True
the block raised: the job failed halfway | the folder still exists: False
main() took 0.7 ms
```

Before you fill the gaps, the same command prints no batches and no log lines, and the folder still exists after the failed block (`main()` then deletes it by hand).

### What you built

- Three tools written by you, with tests that compare your batches with `itertools.batched` and check the cleanup after an exception: [`gym/091-generators-decorators-and-context-managers/`](../../gym/091-generators-decorators-and-context-managers/)
- Four commented lab scripts that open up generators, decorators and context managers, with their outputs and the medians of seven runs: [`labs/091-generators-decorators-and-context-managers/`](../../labs/091-generators-decorators-and-context-managers/), results in [`results.md`](../../labs/091-generators-decorators-and-context-managers/results.md)
- An answer for Kenji: a batch generator hands out one batch at a time, so a feeder never holds more than about two batches (152.4 MB for batches of 100,000 rides, 76.7 MB if the old batch is let go), whatever the size of the month; the training feeder shuffles with a seed and hands out NumPy batches, every point once per epoch. A timer decorator with `functools.wraps` and `try`/`finally` times any step in one line of code, costs about 0.15 µs per call plus 12 µs when it writes its log line, and so belongs on steps, not on per-ride functions. A context manager with `try`/`finally` around its `yield` deletes its temporary folder even when the job fails; without them, the folder stays behind, which is what happened last week.

## Quiz after

Ten questions about what you did and saw. A few words used in them: a **generator** is what a function with `yield` returns, an object that hands out one value per `next()` and pauses in between; a **decorator** is a function that wraps another function; a **context manager** is an object whose `__enter__` and `__exit__` a `with` block calls around its code. Answer all 10, then check them in [Answers: quiz after](#answers-quiz-after).

**1.** `fares(rides)` has a `print` on its first line and a `yield` in its loop. Why did `gen = fares(RIDES)` print nothing?

- A. The `print` is switched off inside generators
- B. The generator ran the whole function at once and kept the prints for later
- C. Calling a generator function runs none of its lines: it returns a generator whose frame waits before the first line, until the first `next()`
- D. The rides list was empty

**Your answer:**

**2.** After the first `next(gen)` returned 12.5, what state was the generator in?

- A. Closed: a generator hands out one value and ends
- B. Paused at the `yield` line (`GEN_SUSPENDED`), with `ride_id = 'r1'` and `fare = 12.5` kept in its frame, ready to resume on the next line
- C. Running in the background, computing the next fare
- D. Back at the first line of the function, ready to start again

**Your answer:**

**3.** How does a `for` loop over an iterator know that there are no more values?

- A. It asks `len()` before it starts
- B. The iterator returns `None`
- C. `next()` raises `StopIteration`, and the loop catches it and stops quietly
- D. The loop counts to the number of items in the file

**Your answer:**

**4.** `gen = fares_quiet(RIDES)` hands out the fares 12.5, 7.0 and 30.25. What do `sum(gen)` and then a second `sum(gen)` give?

- A. 49.75, then 0: the generator is used up after one pass, and the second sum gets no values (and no error)
- B. 49.75 both times
- C. 49.75, then a `StopIteration` error
- D. 99.5, because the second sum adds to the first

**Your answer:**

**5.** Cutting 200,000 real rides into batches of 100,000 peaked at 152.4 MB, and at 76.7 MB with `del batch` at the end of each turn of the loop. Why?

- A. While the generator builds the next batch, the loop's name `batch` still points to the finished one, so two batches are alive; `del batch` lets the old one go
- B. tracemalloc counts every batch twice
- C. The generator keeps every batch it has handed out
- D. `del` compresses the batch

**Your answer:**

**6.** `@timed` cost about 0.47 µs per call with its log line skipped and about 12 µs with the line written. Where should it go in the rides job of 7.7 million rides?

- A. On `check_ride()`, the function called for every ride, so that every ride is timed
- B. Nowhere: a decorator always makes code ten times slower
- C. On every function of the module, the more the better
- D. On the steps (read the month, sort, write), each called once: on the per-ride function, the written lines alone would add about 94 seconds

**Your answer:**

**7.** Without `functools.wraps`, what did the wrapped `total_fares_bare` report as its `__name__`, and what else went wrong?

- A. `total_fares_bare`, and nothing went wrong
- B. `timed_no_wraps`, the decorator's name
- C. An error: a wrapper has no name
- D. `wrapper`, with no docstring and the signature `(*args, **kwargs)`; a registry of two steps keyed by name kept only one

**Your answer:**

**8.** A function is decorated with `@timed` above `@retry(times=3)`. The partner fails twice and answers on the third try, 10 ms per attempt. What does the log show?

- A. Three lines of about 10 ms, one per attempt
- B. Two WARNING lines from `retry`, and one `took 30.4 ms` line for all three attempts: the top decorator is the outer wrapper, around the retries
- C. Nothing: `timed` cannot wrap `retry`
- D. One `took 10.1 ms` line for the last attempt only

**Your answer:**

**9.** `IgnoreMissingFile.__exit__` returns `True` for a `FileNotFoundError`. A file that does not exist is deleted inside its `with` block, and the block has another line after that. What happens?

- A. The block stops at the error, the next line of the block does not run, the error disappears, and the program goes on after the `with` block
- B. The error reaches the caller as usual
- C. The block goes on with its next line as if nothing happened
- D. The program stops with exit code 1

**Your answer:**

**10.** `scratch_folder_broken()` is a `@contextmanager` with `yield folder` followed by `shutil.rmtree(folder)`, without `try`/`finally`. The block raises a `ValueError`. What is left?

- A. Nothing: `contextmanager` always runs the line after `yield`
- B. The folder: the `ValueError` is raised again inside the generator at the `yield` line, so the line after it never runs
- C. Nothing, but the `ValueError` is swallowed
- D. Only the files inside the folder, not the folder

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Generator:** what a function with `yield` returns; it hands out one value per `next()` and pauses in between, keeping its local variables.
- **Iterator:** an object that hands out values one at a time with `next()` and raises `StopIteration` at the end.
- **Decorator:** a function that takes a function and returns a new one, a **wrapper** around it; `@d` above a `def`.
- **Context manager:** an object that a `with` block calls when it starts (`__enter__`) and when it ends (`__exit__`), however it ends.

### Python

**1. What is a generator, and when would you use one?**

*Think of `yield`, of a frame that pauses, of laziness and memory (a million fares: 30.9 MB against 0.5 kB), of a stream that never ends, and of the two traps: used once, and errors that come late.*

**2. What is the difference between an iterable, an iterator and a generator? Write an iterator as a class.**

*Think of `iter()`, `next()`, `StopIteration`, `__iter__` and `__next__`, and of what a generator does for you.*

**3. Write a generator that hands out batches of n items from any iterable. How would you feed a model in batches?**

*Think of the last short batch, of a new list per batch, of `itertools.batched`, of a seeded permutation per epoch, and of the memory of two batches.*

**4. Write a decorator that times any function. Why use `functools.wraps`?**

*Think of `*args, **kwargs`, `perf_counter`, `try`/`finally`, the logger, and what `__name__` and the docstring become without `wraps`.*

**5. How do you write a decorator that takes arguments, and in which order do stacked decorators run?**

*Think of three layers, of `@retry(times=3)` being a call first, and of `@timed` above or below `@retry`.*

**6. What is a context manager? Write one as a class and one with `contextlib`. How does it suppress an exception?**

*Think of `__enter__`, `__exit__` and its three arguments, the return value of `__exit__`, `try`/`finally` around the `yield`, and the atomic write of the pipeline.*

**7. Where do generators, decorators and context managers appear in data and machine learning code?**

*Think of a feeder of batches and `DataLoader`, of FastAPI's `@app.get` and pytest's fixtures, of `with open`, a database transaction and `torch.no_grad()`.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). These are the ones this page answers:

| Bank | Question (in our words) | Where the answer is |
|---|---|---|
| DE 161 | Write a decorator and a context manager, and say what each one is for | Theory parts 6 to 8; interview questions 4 to 6; practice gaps 2 and 3 |
| AI 427 | What are generators, decorators and context managers, and where does code use them? | Theory parts 1 to 9; interview questions 1, 4, 6 and 7 |
| ML 459 | How do generators and iterators work, and how do they feed a model? | Theory parts 2 to 5; interview questions 1 to 3; practice gap 1 (the memory side of it is in 'Files bigger than memory') |
| ML 462 | Explain decorators and context managers in Python | Theory parts 6 to 8; interview questions 4 to 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 091 | [Generators, decorators and context managers](phase-08-python-pipelines/091-generators-decorators-and-context-managers.md) | Scratch | 7/10 | 9/10 | 2027-03-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 2 of the practice (put the next free number in the first column):

```
| N | 091 · Generators, decorators and context managers | Sum of 1,000,000 made-up fares: generator expression against list comprehension, peak of new Python objects (tracemalloc), median of 7 runs | 0.5 kB, 89.6 ms | list: 30.9 MB, 96.5 ms | `uv run python labs/091-generators-decorators-and-context-managers/part1_generators.py` |
| N+1 | 091 · Generators, decorators and context managers | Cost per call of a timer decorator on a tiny function, median of 7 runs | 473 ns with the log line skipped, 12,168 ns with it written | plain call 82 ns; a wrapper that only calls 231 ns | `uv run python labs/091-generators-decorators-and-context-managers/part3_decorators.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 091: Generators, decorators and context managers"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Files bigger than memory', theory part 3. A chain of generators is pulled by its last step: when the counting step asks `good_rides()` for a ride, `good_rides()` asks `read_rows()` for rows until it finds a good one. Each station holds one row at a time, so the chain holds a few rows whatever the size of the file. This page shows why: each generator pauses at its `yield` until somebody calls `next()` on it.
*Why not the others:* A: that would be a list, and the month would not fit in 256 MB. B: no threads are involved; everything runs one step at a time in one line of work. C: a generator never runs ahead on its own.

**2. A.** Taught in 'Files bigger than memory', theory part 3 and interview question 2. A generator is used up after one pass: the second consumer gets nothing. The month's fares as a list peaked at 315 MB, over the budget, so the choices are to read the file twice, or to compute the second answer another way. This page shows the "used once" rule from the inside: `sum(gen)` gave 49.75 and then 0.
*Why not the others:* B: the second call would get no values (and `statistics.median` of nothing raises an error). C: a generator expression keeps one value at a time. D: `len()` does not work on a generator at all.

**3. D.** Taught in 'Files bigger than memory', theory part 4. `MovingAverage.add()` returns `None` until the window holds 24 values, like pandas' `rolling(24).mean()`, because an "average of the last 24 hours" over 5 hours would be a different number with the same name. From then on, each new count is added to the running sum and the oldest one, which the `deque(maxlen=24)` drops, is subtracted: O(1) per step.
*Why not the others:* A: that would mix averages over different windows. B: zero would look like a real, empty day. C: it raises nothing; it returns `None`.

**4. C.** Taught in 'Idempotency: safe to run twice', theory part 4 ("Two files are not one step"). A rename is atomic, so each file is either the whole old version or the whole new one; but nothing ties the two renames together, so a crash between them mixes the new good rows with the old rejected rows. Running the job again repairs it, because both files are replaced again. Tools such as Delta Lake and Apache Iceberg switch a list of files in one step for this reason. This page opens up `atomic_path()` as a context manager: our run left the old file whole and no temporary file after a failed write.
*Why not the others:* A: a rename never leaves half a file under the real name. B: a crash deletes nothing. D: nothing undoes a rename that has happened.

**5. B.** Taught in 'Python traps that interviewers love', theory part 2. `+=` on a list extends it in place first, then tries to store the result back into the tuple's slot, which the tuple refuses: the error comes, and the list has changed anyway. Our run of that page: `t` was `([1, 2, 3],)` after the `TypeError`. The objects-and-labels picture is behind this page's closures and the two live batches.
*Why not the others:* A: there is an error. C: a tuple is never replaced by `+=` on one of its items. D: the list did change before the error.

**6. B.** Taught in 'Python traps that interviewers love', theory part 3. Dataclasses refuse the trap of a shared mutable default outright; `field(default_factory=list)` calls `list()` anew for each object. The pipeline's `RunResult` uses `field(default_factory=Counter)`.
*Why not the others:* A: that would happen with a plain function default, not a dataclass field. C: the field does not become None. D: Python never copies a default.

**7. A.** Taught in 'A small pipeline: read, check, write', theory part 6. Loggers with dotted names form a family, and a message travels up from `orbit.pipelines.rides_stream` to `orbit.pipelines`, where `setup_logging()` attached the file and terminal handlers. A module only writes to its logger; the program decides where lines go. This page's `timed` decorator follows the same rule: it writes to its module's logger and never sets up handlers itself.
*Why not the others:* B: one handler on the parent serves the whole family. C: the level only decides what is skipped, not where lines go. D: a module that configures logging when imported is the habit to avoid.

**8. D.** Taught in 'A small pipeline: read, check, write', theory part 5. `raise ... from error` keeps the original error attached (as `__cause__`), so the traceback shows both: what went wrong underneath and what it means for the pipeline. This page's `retry` uses a bare `raise` to let the last error through unchanged.
*Why not the others:* A: it adds information; it hides nothing. B: the new exception keeps its own kind. C: nothing is retried.

**9. C.** Taught in 'Randomness you can repeat', theory part 5. With one shared generator, one more draw in one place shifts every later number elsewhere. `SeedSequence(seed).spawn(count)` gives independent generators from one seed. This page's `minibatches()` takes its own `rng`, so the batches do not move when another part of the program draws a number.
*Why not the others:* A: a generator can make as many numbers as you want. B: speed has nothing to do with it. D: nothing forbids sharing; it is only harder to reason about.

**10. B.** Taught in 'Batches, noise and bumpy ground', theory part 5. Shuffling once already fixes data that arrived sorted; a new order every epoch also makes the batches, and so the noise, differ from epoch to epoch, and it gave the lowest end value in that lab's table. This page's `minibatches()` draws a new permutation at every call, one call per epoch.
*Why not the others:* A: the lab measured a difference. C: the batch size decides how many points a step looks at. D: sorting by the answer was the disaster of that lab (intercept 4.05 instead of 1.93).

### Answers: quiz after

**1. C.** A generator function returns a generator at once; its frame waits before the first line (`GEN_CREATED`, at the `def` line). Only `next()` runs it, up to the first `yield`. That is also why a missing file raises its `FileNotFoundError` at the first `next()`, not at the call.
*Why not the others:* A: prints work as usual inside a generator; they appeared at the first `next()`. B: nothing ran at all. D: the list held three rides.

**2. B.** `next()` ran the function up to the `yield`, handed out 12.5, and paused there: `GEN_SUSPENDED`, frame at line 72, locals `{'ride_id': 'r1', 'fare': 12.5}`. The next `next()` resumed on the line after the `yield` and printed "resumed after r1".
*Why not the others:* A: it ends only when the function ends (after the third fare). C: a paused generator does nothing until asked. D: it resumes where it paused, never from the start.

**3. C.** The iterator protocol: `next()` raises `StopIteration` when there are no more values, and a `for` loop catches it and ends. Written out by hand, the loop is `while True: try: x = next(it) except StopIteration: break`.
*Why not the others:* A: many iterators (a generator, a file) have no length. B: `None` is an ordinary value an iterator may hand out. D: the loop does not know the number of items.

**4. A.** A generator runs its function once. The first `sum` took all three fares (49.75); the function then ended, and the second `sum` got no values, so it returned its start value 0, with no error. To sum twice, keep a list or use an iterable whose `__iter__` starts a new generator (our `RideFile` gave 49.75 twice).
*Why not the others:* B: that is a list's behaviour. C: `sum` catches the `StopIteration` like a `for` loop. D: the two sums are separate.

**5. A.** In `for batch in batched(rows, size):`, the name `batch` keeps the last batch alive until the next one is assigned to it, and the generator fills the next one before that. So at the peak two batches of 100,000 rows (about 805 bytes each) exist. `del batch` removes the name, Python frees the old batch at once, and the peak halves.
*Why not the others:* B: tracemalloc counts every object once. C: the generator keeps only the batch it is building. D: `del` removes a name; it compresses nothing.

**6. D.** Each step of the job runs once a night, so microseconds do not matter there, and the time of each step is what you want to see. On a function called once per ride, the written log lines alone would cost about 7,696,617 × 12.2 µs ≈ 94 s, and the log would hold 7.7 million lines.
*Why not the others:* A: that is the 94-second mistake. B: the measured cost is fixed per call (about 0.15 to 0.5 µs without the log line), not a factor of ten on real work. C: more timers mean more cost and more noise in the log.

**7. D.** A decorator returns the wrapper, and without `functools.wraps` the wrapper keeps its own name, `wrapper`, no docstring, and the signature `(*args, **kwargs)`. Our registry keyed by `__name__` had only `['wrapper']` for two steps. With `wraps`, the wrapper shows `total_fares`, its docstring and `(fares)`, and keeps the original in `__wrapped__`.
*Why not the others:* A: that is what `wraps` gives. B: the name comes from the inner function, not the decorator. C: every function has a name.

**8. B.** Decorators are applied from the bottom up, so `@timed` is the outermost wrapper: it starts its stopwatch, calls the `retry` wrapper, which makes three attempts (two WARNING lines), and stops when the third succeeds: one line of about 30 ms. Swapped (`@retry` above `@timed`), the timer is inside the retries and writes three lines of about 10 ms.
*Why not the others:* A: that is the swapped order. C: any decorator can wrap any function, including another wrapper. D: the timer is around all attempts, not only the last.

**9. A.** An exception ends the block at the line that raised it, always. Then `__exit__` gets the exception; returning `True` suppresses it, so the program goes on after the `with` block as if the block had ended. `contextlib.suppress(FileNotFoundError)` does the same.
*Why not the others:* B: that is what happens when `__exit__` returns a false value. C: no context manager can make the rest of the block run after an exception. D: nothing reaches the top of the program.

**10. B.** `contextmanager` raises the block's exception inside the generator at the `yield` line ("reraised inside the generator at the point where the yield occurred"). Without `try`/`finally`, the cleanup line after the `yield` is skipped like any line after an exception, and our run printed `exists = True (left behind)`. With `try: yield folder` and `finally: shutil.rmtree(folder)`, the folder was gone after a failed block, and the error still reached the caller.
*Why not the others:* A: only a `finally` runs in every case. C: the exception came through. D: `rmtree` never ran, so the folder and its files stayed.

### Answers: interview questions

#### 1. What is a generator, and when would you use one?

- **What:** a function containing `yield` is a generator function; calling it returns a generator, an iterator whose execution is suspended between values. Each `next()` resumes the frame (locals, instruction pointer, exception state are retained) until the next `yield`, which hands out a value; when the function returns, `next()` raises `StopIteration`. A generator expression `(f(x) for x in xs)` is the inline form.
- **Why:** laziness and constant memory. Our sum of a million fares peaked at 30.9 MB with a list comprehension and 0.5 kB with a generator expression (the generator object itself is 200 bytes), and was slightly faster; on the real month of rides, 315 MB against 19 MB. Generators compose into pipelines (read, filter, transform, batch) where each stage holds one item, and the consumer pulls data through; they can be infinite (`itertools.count`, a stream of events) and stop early cheaply.
- **When:** single-pass processing of data that is large, unbounded or produced incrementally: reading files or API pages, ETL stages, feeding batches to training, streaming results. Use a list when you need random access, `len()`, multiple passes, or the data is small.
- **Traps:** one pass only (a second loop silently gets nothing); `bool(gen)` is always true and `len()` fails; exceptions (and argument checks) surface at the first `next()`, not at the call; resources opened inside need `with`/`finally`, which runs on exhaustion, on error, or on `close()` (also when an abandoned generator is garbage-collected).

#### 2. What is the difference between an iterable, an iterator and a generator? Write an iterator as a class.

- **Iterable:** has `__iter__` (or `__getitem__`); `iter(x)` returns a fresh iterator. Lists, dicts, strings, files, ranges. **Iterator:** has `__next__` (returns the next value or raises `StopIteration`) and `__iter__` returning itself; single pass. **Generator:** an iterator produced by a generator function or expression; Python implements `__next__`, `send`, `throw` and `close` for you, keeping state in the suspended frame.
- A `for` loop calls `iter()` once and `next()` until `StopIteration`.

```python
class Countdown:
    def __init__(self, start):
        self.current = start

    def __iter__(self):
        return self

    def __next__(self):
        if self.current <= 0:
            raise StopIteration
        self.current -= 1
        return self.current + 1


def countdown(start):  # the same as a generator
    while start > 0:
        yield start
        start -= 1
```

- To be re-iterable, make the container's `__iter__` return a new iterator (or generator) each time, as our `RideFile` did.

#### 3. Write a generator that hands out batches of n items from any iterable. How would you feed a model in batches?

```python
def batched(items, size):
    if size < 1:
        raise ValueError("size must be at least 1")
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:
            yield batch
            batch = []  # a new list, so earlier batches never change
    if batch:
        yield batch  # the last, shorter batch
```

- Python 3.12+: `itertools.batched(iterable, n)` yields tuples (3.13 adds `strict=True`); before 3.12, `iter` plus `islice` in a loop. Ours matched it on 1,000 random cases. It works on endless streams and takes only what each batch needs; note a generator validates its arguments lazily (itertools raises at the call).
- Memory: about two batches at the peak, because the loop variable keeps the previous batch alive while the next is built (152.4 MB against 76.7 MB with `del batch` for 100,000 real rides).
- Training: per epoch, draw a permutation with a seeded generator, slice it into batches of positions, yield `x[idx], y[idx]`; every example once per epoch, a new order each epoch, reproducible from the seed. For data that does not fit in memory, combine with a streaming reader (shuffle within a buffer or across file shards). PyTorch's `DataLoader(dataset, batch_size=..., shuffle=True, generator=torch.Generator().manual_seed(s), drop_last=False)` does the same with worker processes and collation.

#### 4. Write a decorator that times any function. Why use `functools.wraps`?

```python
import functools
import logging
import time

log = logging.getLogger("orbit.pipelines.timing")


def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            log.info("%s took %.1f ms", func.__qualname__, (time.perf_counter() - started) * 1000)

    return wrapper
```

- `@timed` is sugar for `f = timed(f)`, executed at definition time; the wrapper closes over `func`. `*args, **kwargs` forward any call. `perf_counter` is monotonic and high-resolution. `finally` logs failed calls too, and the exception still propagates. Log through the module's logger with lazy `%` arguments; do not configure handlers in the decorator.
- `functools.wraps` copies `__name__`, `__qualname__`, `__doc__`, `__module__`, `__dict__` and sets `__wrapped__`, so logs, `help()`, `inspect.signature`, debuggers, test tools and registries keyed by name see the original. Without it, every decorated function is `wrapper` with signature `(*args, **kwargs)`; in our run a registry of two steps collapsed to one.
- Cost: on our server a pass-through wrapper added about 0.15 µs per call, the timer with a skipped log line about 0.4 µs, a written log line about 12 µs; put it on coarse steps, not on per-row functions. For async functions, write an `async def wrapper` that awaits.

#### 5. How do you write a decorator that takes arguments, and in which order do stacked decorators run?

- A decorator with arguments is a **factory**: `retry(times=3)` is called first and returns the real decorator, which receives the function and returns the wrapper. Three nested functions (or a class whose `__init__` takes the settings and `__call__` takes the function).

```python
def retry(times=3, exceptions=(ConnectionError,)):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions:
                    if attempt == times:
                        raise
                    # real code: sleep with exponential backoff and jitter here

        return wrapper

    return decorator
```

- Retry only transient errors, re-raise the last one, and make the retried operation idempotent. A decorator that works both with and without brackets checks whether its first argument is callable; simpler to always require brackets.
- **Stacking:** `@a` over `@b` over `def f` means `f = a(b(f))`: applied bottom-up, executed top-down at call time; the top decorator is the outermost layer. `@timed` above `@retry` measures all attempts together (one line, 30.4 ms in our run); `@retry` above `@timed` measures each attempt (three lines of 10.1 ms). Similar choices: caching outside or inside a retry, authentication before or after logging in a web framework.

#### 6. What is a context manager? Write one as a class and one with `contextlib`. How does it suppress an exception?

- An object implementing `__enter__` and `__exit__(exc_type, exc_value, traceback)`. `with m as x:` calls `__enter__` (its return value binds to `x`), runs the block, then always calls `__exit__`, with three `None` on normal exit or the exception's type, value and traceback. A true return value from `__exit__` suppresses the exception; anything else lets it propagate (`__exit__` should not re-raise it itself). It guarantees cleanup like `try`/`finally`, packaged for reuse.

```python
class TimerBlock:
    def __init__(self, label):
        self.label = label

    def __enter__(self):
        self.started = time.perf_counter()
        return self

    def __exit__(self, exc_type, exc, tb):
        log.info(
            "%s took %.1f ms (failed: %s)",
            self.label,
            (time.perf_counter() - self.started) * 1000,
            exc_type,
        )
        return False  # do not suppress


@contextlib.contextmanager
def scratch_folder(parent):
    folder = Path(tempfile.mkdtemp(dir=parent))
    try:
        yield folder
    finally:
        shutil.rmtree(folder)
```

- With `@contextmanager`, the block's exception is re-raised at the `yield`; without `try`/`finally` the cleanup is skipped (our broken version left its folder behind). To suppress, catch it in the generator and do not re-raise; prefer `contextlib.suppress(SpecificError)` and never suppress broadly.
- Uses: files, locks, database transactions (psycopg's `with connect() as conn:` commits or rolls back, then closes), temporary directories, timers, `torch.no_grad()`, and atomic writes: the pipeline's `atomic_path()` writes to a temporary file in the same folder and `os.replace`s it on success, deleting it on failure. `contextlib.ExitStack` manages a dynamic number of them; `async with` uses `__aenter__`/`__aexit__`.

#### 7. Where do generators, decorators and context managers appear in data and machine learning code?

- **Generators:** streaming readers and ETL stages (our `read_rows` chain over 7.7 million rides), paginated API clients that yield pages or records, batchers (`itertools.batched`), training feeders (a PyTorch `IterableDataset` or `DataLoader` is iterated batch by batch), streaming model output token by token, Hugging Face datasets in streaming mode.
- **Decorators:** web routes (FastAPI's `@app.get`, used by our model server and partner service), test tools (`@pytest.fixture`, `@pytest.mark.parametrize`), `@dataclass`, caching (`@functools.lru_cache`, `@cache`), retries (tenacity's `@retry`), timing and metrics, compilation (`@torch.compile`, `@numba.jit`), orchestration (Airflow's `@task` and `@dag`, Prefect's `@flow`), registration of plugins.
- **Context managers:** files and atomic writes, database connections and transactions, locks, temporary directories, timers and profilers, `torch.no_grad()` / `torch.autocast(...)`, distributed or tracing spans (OpenTelemetry), MLflow's `with mlflow.start_run():`.
- The common thread: put the setup, teardown or cross-cutting concern (timing, retries, cleanup, laziness) in one reusable place instead of repeating it around every call.

### Answers: practice

The three gaps of `gym/091-generators-decorators-and-context-managers/task.py`:

```python
def batched(items, size):
    """Hand out the items in lists of `size`, the last list shorter if the items run out."""
    if size < 1:
        raise ValueError("size must be at least 1")
    batch = []
    for item in items:
        batch.append(item)
        if len(batch) == size:  # full: hand it out and start a NEW list
            yield batch
            batch = []
    if batch:  # the items ran out with a part-full batch
        yield batch


def timed(func):
    """Wrap func so that every call logs how long it took."""

    @functools.wraps(func)  # keep func's name, docstring and signature
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:  # runs also when func raises
            ms = (time.perf_counter() - started) * 1000
            log.info("%s took %.1f ms", func.__name__, ms)

    return wrapper


@contextlib.contextmanager
def scratch_folder(parent):
    """Make a new empty folder under `parent`, hand it to the with block, always delete it."""
    folder = Path(tempfile.mkdtemp(dir=parent, prefix="scratch-"))  # (ready)
    try:
        yield folder  # the with block runs here
    finally:  # however the block ended
        shutil.rmtree(folder)
```

Things to notice:

- **Gap 1:** `batch.clear()` instead of `batch = []` fails `test_a_batch_handed_out_does_not_change_later`: the first batch handed out is the same list object, and clearing it empties what the caller holds. And `yield batch` after the loop needs the `if batch:`, or an input of exactly 8 items in batches of 4 would end with an empty batch, which `itertools.batched` never gives.
- **Gap 2:** `return func(*args, **kwargs)` inside `try` still runs the `finally` before the value is handed back, so the time includes the whole call. Without `@functools.wraps(func)`, `test_timed_keeps_the_name_and_the_docstring` fails: the name would be `wrapper`.
- **Gap 3:** the `finally` does not swallow the exception: after `rmtree`, the `RuntimeError` of the test travels on, which `pytest.raises` checks. `shutil.rmtree(folder, ignore_errors=True)` would also pass, but it would hide a cleanup that failed (a file still open, missing permissions); a loud error is better here.
- **The ready parts:** the size check of `batched` runs at the first `next()`, not at the call, because the whole function is a generator; the test asks for it with `next(task.batched([1, 2, 3], 0))`.

<!-- nav:start -->
**Previous:** [090 · Python traps that interviewers love](090-python-traps-that-interviewers-love.md) · **Next:** [092 · Run it every night: cron](092-run-it-every-night-cron.md) · [Phase 08: The first pipeline](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, the next iteration)
<!-- nav:end -->
