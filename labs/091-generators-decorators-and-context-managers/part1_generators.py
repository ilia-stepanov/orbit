"""Part 1: what a generator does inside, step by step. Read each part, predict, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/091-generators-decorators-and-context-managers/part1_generators.py

It needs no database, no graphics card and no network, writes nothing, and takes a few
seconds (part 8 times a list and a generator expression, 5 runs each).

What the script does:
    1. A generator, step by step: calling it runs nothing; each next() runs it up to the next
       `yield` and pauses it there, with its local variables kept; at the end it raises
       StopIteration. It prints the generator's state and the line it is paused at.
    2. The protocol behind every `for` loop: iter() gives an iterator, next() gives the next
       value, StopIteration says "no more". The same loop written out by hand.
    3. The same iterator written as a class with __iter__ and __next__, for comparison.
    4. A generator can be used only once; a class whose __iter__ makes a new generator can be
       walked again and again.
    5. `yield from`: hand out every value of another iterator, as itertools.chain does.
    6. Errors come late, and cleaning up: a generator that opens a file raises
       FileNotFoundError only at the first next(); closing a generator early runs its
       `finally` block, so a file opened inside it is closed.
    7. send(): giving a value back into a paused generator (named here, rarely needed).
    8. Measured: the memory and the time of a list comprehension against a generator
       expression over one million made-up fares.

Words used below:
    iterable        anything a `for` loop can walk: a list, a text, a file, a dict
    iterator        an object that hands out values one at a time: next(it) gives the next
                    one, and raises StopIteration when there is none left. iter(it) is it.
    generator       what you get when you call a function that has `yield` in it: an
                    iterator whose values are computed by running the function bit by bit
    yield           "hand this value out and pause here"; the next next() resumes on the
                    line after it
    frame           the box in which a running function keeps its local variables and the
                    line it is at. A normal function's frame is thrown away when it returns;
                    a generator keeps its frame while it is paused (gen.gi_frame)
    StopIteration   the exception that next() raises when an iterator has no more values; a
                    `for` loop catches it and stops quietly
    lazy            computed only when asked for (a generator); the opposite, eager, computes
                    everything first (a list)
    tracemalloc     Python's own tool that counts the memory Python's objects take; its peak
                    is the most they took at one moment
    median          the middle value of several measurements after sorting them; one slow
                    run (another program on the server) does not move it
"""

import inspect  # Python's module for looking inside functions, frames and generators
import itertools
import statistics
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

# A few made-up rides: (ride id, fare in dollars). Made up for this lab.
RIDES = [("r1", 12.5), ("r2", 7.0), ("r3", 30.25)]


# --- 1. A generator, step by step ---------------------------------------------------------------


def fares(rides):
    """Hand out the fare of each ride, one at a time, printing what happens inside.

    In:  an iterable of (ride id, fare) pairs. Out: a generator of fares.
    """
    print("    [inside] the function starts")
    for ride_id, fare in rides:
        print(f"    [inside] about to hand out the fare of {ride_id}")
        yield fare  # hand the fare out and PAUSE here, keeping ride_id and fare
        print(f"    [inside] resumed after {ride_id}")
    print("    [inside] no rides left: the function ends")


def where(gen):
    """The generator's state and, while it lives, the line its frame is at and its locals."""
    state = inspect.getgeneratorstate(gen)  # GEN_CREATED, GEN_SUSPENDED or GEN_CLOSED
    if gen.gi_frame is None:  # a finished generator has thrown its frame away
        return f"{state}, no frame any more"
    # f_lineno: the line number in this file; f_locals: the local variables kept in the frame
    names = {k: v for k, v in gen.gi_frame.f_locals.items() if k in ("ride_id", "fare")}
    return f"{state}, frame at line {gen.gi_frame.f_lineno}, locals {names}"


print("=== Part 1: a generator, step by step ===")
gen = fares(RIDES)  # calling it runs NO line of the function: nothing is printed
print("after gen = fares(RIDES):", type(gen).__name__, "|", where(gen))
print("next(gen) ->", next(gen))  # runs up to the first yield
print("   ", where(gen))
print("next(gen) ->", next(gen))  # resumes after the yield, runs up to the next one
print("   ", where(gen))
print("next(gen) ->", next(gen))
try:
    next(gen)  # resumes, the loop ends, the function returns: next() raises StopIteration
except StopIteration:
    print("the fourth next(gen) raised StopIteration")
print("   ", where(gen))
print("next(gen, 'empty') ->", next(gen, "empty"))  # a default instead of the exception
print()


# --- 2. The protocol behind a for loop ----------------------------------------------------------

print("=== Part 2: what a for loop does ===")
prices = [12.5, 7.0, 30.25]  # a list is iterable, but it is not an iterator itself
it = iter(prices)  # iter() asks the list for an iterator over it
print("iter(prices):", type(it).__name__, "| iter(it) is it:", iter(it) is it)
print(
    "a list has __next__:",
    hasattr(prices, "__next__"),
    "| its iterator has:",
    hasattr(it, "__next__"),
)
gen = fares(RIDES)
print("a generator is its own iterator: iter(gen) is gen:", iter(gen) is gen)

# `for price in prices: print(price)` is exactly this:
by_hand = []
iterator = iter(prices)
while True:
    try:
        price = next(iterator)
    except StopIteration:  # the for loop catches it and stops
        break
    by_hand.append(price)
print("the loop by hand:", by_hand)
print()


# --- 3. The same iterator as a class --------------------------------------------------------------


class Fares:
    """An iterator over the fares of rides, written as a class: what a generator does for you.

    In:  a list of (ride id, fare) pairs. Each next() gives the next fare.
    """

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


print("=== Part 3: the class against the generator ===")
print("class:    ", list(Fares(RIDES)))
print("generator: (its prints are switched off here)")


def fares_quiet(rides):
    """The generator of part 1 without the prints: three lines do what the class does."""
    for _ride_id, fare in rides:
        yield fare


print("          ", list(fares_quiet(RIDES)))
print()


# --- 4. Used once ---------------------------------------------------------------------------------

print("=== Part 4: a generator can be used once ===")
gen = fares_quiet(RIDES)
print("sum(gen) the first time: ", sum(gen))
print("sum(gen) the second time:", sum(gen), "(used up: the function has ended)")
print("bool(gen) is", bool(fares_quiet([])), "even for no rides: `if gen:` cannot test emptiness")
try:
    len(fares_quiet(RIDES))
except TypeError as error:
    print("len(gen) ->", type(error).__name__ + ":", error)


class RideFile:
    """An iterable (not an iterator): each `for` loop over it starts a new generator."""

    def __init__(self, rides):
        self.rides = rides

    def __iter__(self):
        return fares_quiet(self.rides)  # a new generator for every loop


again = RideFile(RIDES)
print("a RideFile, summed twice:", sum(again), sum(again))
print()


# --- 5. yield from --------------------------------------------------------------------------------

print("=== Part 5: yield from ===")
DAY_1 = [("r1", 12.5), ("r2", 7.0)]
DAY_2 = [("r3", 30.25)]


def all_days(*days):
    """Hand out the fares of several days, one after the other."""
    for day in days:
        yield from fares_quiet(day)  # the same as: for fare in fares_quiet(day): yield fare


print("all_days(DAY_1, DAY_2):", list(all_days(DAY_1, DAY_2)))
print("itertools.chain:       ", list(itertools.chain(fares_quiet(DAY_1), fares_quiet(DAY_2))))
print()


# --- 6. Errors come late, and closing early runs `finally` ---------------------------------------


def read_lines(path):
    """Hand out the lines of a text file one at a time; say when the file gets closed.

    The `with` block closes the file however the generator ends: at the end of the file, on
    an error, or when the generator is closed early (rides_stream.read_rows does the same).
    """
    with open(path, encoding="utf-8") as file:  # runs only at the first next()
        try:
            for line in file:
                yield line.rstrip("\n")
        finally:  # runs at the end, on an error, AND when the generator is closed early
            print("    [inside] finally: leaving the with block, which closes the file")


print("=== Part 6: errors come late, and closing early runs finally ===")
lines = read_lines(Path("no_such_file_2019-01.csv"))  # no error yet: nothing has run
print("read_lines(missing file) returned:", type(lines).__name__)
try:
    next(lines)
except FileNotFoundError:
    print("the FileNotFoundError came at the first next(), not at the call")

# A temporary folder that Python deletes at the end of the with block (a context manager:
# part 4 of the lab is about them).
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "rides.csv"
    path.write_text("ride,fare\nr1,12.5\nr2,7.0\nr3,30.25\n", encoding="utf-8")
    lines = read_lines(path)
    print("first line:", next(lines))
    print("we stop early and close the generator:")
    lines.close()  # throws GeneratorExit in at the paused yield, so `finally` runs
    print("state after close():", inspect.getgeneratorstate(lines))
    # The same happens when a for loop over the generator ends with `break` and the generator
    # is no longer used: CPython closes it as soon as the last name on it is gone.
    for line in read_lines(path):
        if line.startswith("r1"):
            print("found", line, "-> break")
            break
print()


# --- 7. send(): a value back into the generator --------------------------------------------------


def running_average():
    """A generator that receives fares with send() and hands back the average so far."""
    total, count, average = 0.0, 0, None
    while True:
        fare = yield average  # hand out the average; the value sent in comes back here
        total += fare
        count += 1
        average = total / count


print("=== Part 7: send() ===")
averages = running_average()
next(averages)  # run to the first yield (it hands out None); now it can receive
print("send(10.0) ->", averages.send(10.0))
print("send(20.0) ->", averages.send(20.0))
print("send(60.0) ->", averages.send(60.0))
print()


# --- 8. Measured: a list comprehension against a generator expression ---------------------------

N = 1_000_000  # one million made-up fares
RUNS = 5


def with_list():
    """The sum of a million fares with 10% added, built as a list first (eager)."""
    return sum([(i % 5000) / 100 * 1.1 for i in range(N)])


def with_generator():
    """The same sum from a generator expression (lazy): one fare at a time."""
    return sum((i % 5000) / 100 * 1.1 for i in range(N))


def peak_kb(func):
    """Run func once with tracemalloc on; return the peak memory of new Python objects in kB.

    (1 kB = 1,024 bytes; 1 MB = 1,024 kB.)
    """
    tracemalloc.start()
    func()
    _, peak = tracemalloc.get_traced_memory()  # (now, the most at one moment), in bytes
    tracemalloc.stop()
    return peak / 1024


def median_ms(func):
    """Run func RUNS times with tracemalloc OFF (it slows code down); median in milliseconds."""
    times = []
    for _ in range(RUNS):
        started = time.perf_counter()  # Python's precise stopwatch
        func()
        times.append((time.perf_counter() - started) * 1000)
    return statistics.median(times)


print("=== Part 8: list comprehension against generator expression, 1,000,000 fares ===")
print("same sum:", round(with_list(), 2) == round(with_generator(), 2))
the_list = [(i % 5000) / 100 for i in range(N)]
the_gen = ((i % 5000) / 100 for i in range(N))
print(
    f"sys.getsizeof: the list {sys.getsizeof(the_list):,} bytes (its slots only), the generator {sys.getsizeof(the_gen)} bytes"
)
del the_list, the_gen
for name, func in (("list", with_list), ("generator", with_generator)):
    print(
        f"{name:10} peak {peak_kb(func):10,.1f} kB, median {median_ms(func):6.1f} ms of {RUNS} runs"
    )
