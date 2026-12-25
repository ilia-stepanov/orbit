"""Time code properly, and read from the times how they grow ('How fast is your code?').

What this module does:
    1. time_call() runs a function once untimed (the warm-up), then times it several times
       (the repeats) and keeps every time, so you can take the median, the best and the worst.
       This is what Python's timeit module does; the test compares the two.
    2. auto_number() finds how many calls to put in one timing so that it lasts at least
       0.2 seconds, the same rule as timeit's autorange().
    3. exponent_from_two() reads the exponent k of "time grows like n to the power k" from
       two sizes and their times. fit_power_law() does the same from many sizes, with the
       best straight line through the points on a log-log scale (the same line that
       numpy.polyfit draws; the test compares the two). read_exponent() says it in words.
    4. peak_memory() measures the most memory a function's Python objects took at one moment
       while it ran, with tracemalloc.

Words used below:
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms. One slow run,
                  caused by another program on the server, does not move it.
    warm-up       an untimed first run that pays one-time costs (memory to reserve, data to
                  load into the processor's caches), so that the timed runs are all alike
    repeat        one timing; we take several and keep them all
    number        how many calls go into one repeat; a very fast function is called many
                  times per repeat, because a clock cannot time a few nanoseconds well
    garbage collector (gc)  the part of Python that now and then stops to free memory that
                  objects pointing at each other hold; timeit switches it off while timing,
                  so that its pauses do not land in a random repeat. We do the same.
    exponent k    in "time = c times n to the power k", the number that says how the time
                  grows: k = 1 linear (10 times the items, 10 times the time), k = 2
                  quadratic (10 times the items, 100 times the time)
    log-log scale a chart whose two axes are both logarithms: there, n to the power k is a
                  straight line with slope k
    tracemalloc   Python's own tool that counts the memory Python's objects take
"""

import gc
import math
import statistics
import time
import tracemalloc
from collections.abc import Callable, Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Timing:
    """The result of time_call(): the time of one call, from every repeat, in seconds."""

    seconds: tuple[float, ...]  # one value per repeat: the time of ONE call in that repeat
    number: int  # how many calls each repeat made (its total divided by this gives a value)

    @property
    def median(self) -> float:
        """The middle value: the usual time, on a server that others share too."""
        return statistics.median(self.seconds)

    @property
    def best(self) -> float:
        """The smallest value: how fast the machine can do it when nothing disturbs it."""
        return min(self.seconds)

    @property
    def worst(self) -> float:
        """The largest value: usually a repeat that another program disturbed."""
        return max(self.seconds)


def time_call(
    func: Callable,
    *args,
    repeats: int = 7,
    number: int = 1,
    warmup: int = 1,
    clock: Callable[[], float] = time.perf_counter,
    disable_gc: bool = True,
) -> Timing:
    """Time func(*args): warm up, then `repeats` timings of `number` calls each.

    In:  the function and its arguments; repeats (how many timings), number (calls per
         timing), warmup (untimed calls first), clock (a function that returns the time now
         in seconds: time.perf_counter, the most precise stopwatch Python has, or a fake one
         in tests), disable_gc (switch the garbage collector off while timing, as timeit does).
    Out: a Timing with the time of one call from each repeat.
    Example: time_call(sorted, data, repeats=7) -> Timing(seconds=(0.0121, 0.0119, ...), number=1)
    """
    for _ in range(warmup):  # untimed: pays the one-time costs
        func(*args)
    gc_was_on = gc.isenabled()
    if disable_gc:
        gc.disable()  # no surprise pause of the garbage collector inside a timing
    try:
        seconds = []
        for _ in range(repeats):
            start = clock()
            for _ in range(number):
                func(*args)
            seconds.append((clock() - start) / number)  # the time of one call
    finally:
        if gc_was_on:
            gc.enable()  # leave Python as we found it
    return Timing(tuple(seconds), number)


def auto_number(
    func: Callable,
    *args,
    at_least: float = 0.2,
    clock: Callable[[], float] = time.perf_counter,
) -> int:
    """How many calls one timing needs to last at least `at_least` seconds.

    In:  the function and its arguments, the shortest total time wanted, the clock.
    Out: the number of calls: the first of 1, 2, 5, 10, 20, 50, 100, ... whose total time
         reaches `at_least` (timeit's autorange uses the same steps and the same 0.2 s).
    Why: a timing of 60 microseconds is mostly the noise of the clock and of the processor;
    a timing of 0.2 s made of 3,000 calls divides that noise by 3,000.
    """
    power = 1
    while True:
        for step in (1, 2, 5):
            number = power * step
            start = clock()
            for _ in range(number):
                func(*args)
            if clock() - start >= at_least:
                return number
        power *= 10


def exponent_from_two(n1: float, t1: float, n2: float, t2: float) -> float:
    """The exponent k of "time grows like n to the power k", from two sizes and their times.

    In:  size n1 took t1 seconds, size n2 took t2 seconds.
    Out: k = log(t2 / t1) / log(n2 / n1).
    Read it: "how many times longer, as a power of how many times bigger". Example: the two
    loops took 19.1 ms for 1,000 orders and 2,778 ms for 10,000: the time grew 145 times when
    the size grew 10 times; log(145) / log(10) = 2.16, so the time grows like n squared.
    """
    return math.log(t2 / t1) / math.log(n2 / n1)


@dataclass(frozen=True)
class PowerLaw:
    """time = c * n ** k: the line fitted by fit_power_law()."""

    k: float  # the exponent: the slope of the line on the log-log scale
    c: float  # the constant factor: the time the line gives for n = 1

    def predict(self, n: float) -> float:
        """The time the fitted line gives for size n, in the units of the times fitted."""
        return self.c * n**self.k


def fit_power_law(sizes: Sequence[float], times: Sequence[float]) -> PowerLaw:
    """Fit time = c * n ** k to measured sizes and times.

    In:  at least two sizes and the time measured for each (e.g. medians, in seconds).
    Out: PowerLaw(k, c).
    How: take x = log(size) and y = log(time). On these logs, time = c * n ** k becomes the
    straight line y = k * x + log(c). The best straight line through the points (the one
    with the smallest sum of squared vertical distances, "least squares") has the slope
        k = sum((x - mean_x) * (y - mean_y)) / sum((x - mean_x) ** 2)
    and passes through the point (mean_x, mean_y), so log(c) = mean_y - k * mean_x.
    With two points the line goes through both, and k equals exponent_from_two().
    """
    if len(sizes) != len(times) or len(sizes) < 2:
        raise ValueError("need at least two sizes, each with one time")
    xs = [math.log(n) for n in sizes]
    ys = [math.log(t) for t in times]
    mean_x = sum(xs) / len(xs)
    mean_y = sum(ys) / len(ys)
    top = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    bottom = sum((x - mean_x) ** 2 for x in xs)
    k = top / bottom
    return PowerLaw(k=k, c=math.exp(mean_y - k * mean_x))


def read_exponent(k: float) -> str:
    """Say a measured exponent in words, rounded to the shape it is closest to.

    In:  a measured k, such as 1.17 or 2.01.
    Out: a short text, such as "about n^1: linear (10x the items, about 10x the time)".
    Measured exponents are never exact (caches, fixed costs, noise), so we round: below 0.3
    constant, then the nearest of 1/2, 1, 1.5, 2, 3 by the closest value.
    """
    shapes = [
        (0.0, "about n^0: constant (the time does not grow with the items)"),
        (0.5, "about n^0.5: square root (100x the items, about 10x the time)"),
        (1.0, "about n^1: linear (10x the items, about 10x the time)"),
        (1.5, "about n^1.5 (10x the items, about 32x the time)"),
        (2.0, "about n^2: quadratic (10x the items, about 100x the time)"),
        (3.0, "about n^3: cubic (10x the items, about 1,000x the time)"),
    ]
    if k < 0.3:
        return shapes[0][1]
    return min(shapes[1:], key=lambda shape: abs(shape[0] - k))[1]


def peak_memory(func: Callable, *args) -> int:
    """The most memory, in bytes, that new Python objects took at one moment during func(*args).

    In:  the function and its arguments.
    Out: the peak of tracemalloc minus what was traced before the call: the extra memory the
         call needed at its fullest moment, including the answer it returns.
    tracemalloc counts only memory that Python's objects take, not the whole program; it also
    makes code several times slower while it runs, so never time and trace at once.
    """
    already = tracemalloc.is_tracing()
    if not already:
        tracemalloc.start()
    tracemalloc.reset_peak()  # forget the peak of anything before this call
    before, _ = tracemalloc.get_traced_memory()
    result = func(*args)  # keep the answer alive until the peak is read
    _, peak = tracemalloc.get_traced_memory()
    del result
    if not already:
        tracemalloc.stop()
    return peak - before
