"""Part 3: decorators, from functions as objects to a retry with settings. Predict, then run.

Run (from the project folder, ~/orbit):

    uv run python labs/091-generators-decorators-and-context-managers/part3_decorators.py

It needs no database, no graphics card and no network, writes nothing, and takes about 5
seconds (part 7 times 200,000 calls of each kind, 20,000 of the slowest, 7 runs each).

What the script does:
    1. Functions are objects: give one a second name, keep functions in a dict, pass one to
       another function.
    2. Closures: a function made inside another one keeps the variables it uses from there.
       And the trap of functions made in a loop.
    3. A decorator that times any function: it wraps the function, measures it with
       time.perf_counter, and writes the time into the log with the module's logger, as
       'A small pipeline: read, check, write' taught. `@timed` is short for f = timed(f).
    4. What breaks without functools.wraps: the wrapped function's name, its docstring and
       its signature become those of the wrapper.
    5. A decorator with settings: retry(times=3) needs one more layer of functions.
    6. Stacking: @timed above @retry times all the attempts together; @retry above @timed
       times each attempt.
    7. Measured: what a decorator adds to every call, for a function that does almost nothing.

Words used below:
    object          a value living in memory; in Python a function is one too
    closure         a function together with the variables it uses from the function it was
                    made in; they live on after that function has returned
    decorator       a function that takes a function and returns a new function (usually a
                    wrapper around it); `@timed` above a `def` applies it
    wrapper         the new function that a decorator returns: it does something before and
                    after calling the original function
    *args, **kwargs every positional argument and every named argument, whatever they are:
                    the wrapper takes them all and hands them on unchanged
    functools.wraps copies the name, the docstring and other details of the original
                    function onto the wrapper, and keeps the original in __wrapped__
    perf_counter    Python's most precise stopwatch; it only moves forward
    logger          the object a module writes its log lines to ('A small pipeline: read,
                    check, write'): log.info("...") writes a line of level INFO
    retry           trying again after a failure that may pass on its own ('A client that
                    survives errors' and 'Get data from an API' do it with backoff)
"""

import functools
import inspect
import io
import logging
import statistics
import sys
import time

# The logger of this lab, with its name written out (see 'A small pipeline: read, check,
# write': with `python -m`, __name__ would be "__main__").
log = logging.getLogger("orbit.labs.decorators")

# Where the log lines go: the terminal, in the format of the pipelines' log (time, level,
# logger, message). Only a program sets this up; a module only writes to its logger.
logging.basicConfig(
    stream=sys.stdout, level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s"
)

# --- 1. Functions are objects ----------------------------------------------------------------------


def negative_price(row):
    """True when the row's price is below zero."""
    return row["price"] < 0


def missing_date(row):
    """True when the row has no date."""
    return not row["date"]


print("=== Part 1: functions are objects ===")
check = negative_price  # a second name on the same function object: nothing is called
print("check is negative_price:", check is negative_price, "| check.__name__:", check.__name__)
RULES = {"negative price": negative_price, "missing date": missing_date}  # functions in a dict
ROW = {"order_id": "o2", "price": -5.0, "date": ""}  # a made-up broken row
print("broken rules of o2:", [name for name, rule in RULES.items() if rule(ROW)])


def apply_to_all(func, rows):
    """A function that takes a function: call func on every row."""
    return [func(row) for row in rows]


print("apply_to_all(negative_price, ...):", apply_to_all(negative_price, [ROW, {"price": 3.0}]))
print()


# --- 2. Closures ----------------------------------------------------------------------------------


def make_limit_check(limit):
    """Make a rule "price above `limit`". The inner function remembers `limit`."""

    def too_expensive(row):
        return row["price"] > limit  # `limit` comes from the outer function

    return too_expensive  # the function itself, not a call of it


print("=== Part 2: closures ===")
above_1000 = make_limit_check(1000)  # make_limit_check has returned: is limit gone?
print("above_1000({'price': 6735.0}):", above_1000({"price": 6735.0}))
print(
    "the remembered value: above_1000.__closure__[0].cell_contents =",
    above_1000.__closure__[0].cell_contents,
)
# The trap: functions made in a loop all look up `limit` when they are CALLED, not when they
# were made, so all of them see its last value.
late = [lambda row: row["price"] > limit for limit in (10, 100, 1000)]  # noqa: B023 (the trap, on purpose)
print("made in a loop, asked about a price of 50:", [rule({"price": 50}) for rule in late])
fixed = [make_limit_check(limit) for limit in (10, 100, 1000)]  # each call keeps its own limit
print("made by make_limit_check:                 ", [rule({"price": 50}) for rule in fixed])
print()


# --- 3. A decorator that times any function --------------------------------------------------------


def timed(func):
    """Wrap func so that every call writes its time into the log.

    In:  any function. Out: a wrapper that calls it with the same arguments, returns what it
         returns (or lets its exception through), and logs "NAME took X.X ms" at level INFO,
         also when func raised: the `finally` block runs in every case.
    """

    @functools.wraps(func)  # the wrapper takes func's name, docstring and signature
    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)  # call the original, hand back its result
        finally:
            ms = (time.perf_counter() - started) * 1000
            log.info("%s took %.1f ms", func.__name__, ms)  # values passed separately

    return wrapper


@timed  # the same as writing `total_fares = timed(total_fares)` after the def
def total_fares(fares):
    """Add up a list of fares."""
    return round(sum(fares), 2)


@timed
def failing_step():
    """A step that always fails, to show that the time is logged anyway."""
    time.sleep(0.02)  # 20 ms of work before the failure
    raise ValueError("the file has a header but no rows")


print("=== Part 3: a decorator that times any function ===")
print("total_fares(...) ->", total_fares([12.5, 7.0, 30.25] * 100_000))
try:
    failing_step()
except ValueError as error:
    print("failing_step raised:", error, "(and its time was logged first)")
print()


# --- 4. Without functools.wraps --------------------------------------------------------------------


def timed_no_wraps(func):
    """The same decorator WITHOUT functools.wraps, to see what breaks."""

    def wrapper(*args, **kwargs):
        started = time.perf_counter()
        try:
            return func(*args, **kwargs)
        finally:
            log.info("%s took %.1f ms", func.__name__, (time.perf_counter() - started) * 1000)

    return wrapper


@timed_no_wraps
def total_fares_bare(fares):
    """Add up a list of fares."""
    return round(sum(fares), 2)


print("=== Part 4: with and without functools.wraps ===")
for name, func in (("with wraps   ", total_fares), ("without wraps", total_fares_bare)):
    print(
        f"{name}: __name__={func.__name__!r} __doc__={func.__doc__!r} signature={inspect.signature(func)}"
    )
print(
    "with wraps, the original is kept: total_fares.__wrapped__ ->", total_fares.__wrapped__.__name__
)
# A registry of steps by name, as a pipeline or a test tool keeps one: the names collide.
registry = {f.__name__: f for f in (timed_no_wraps(negative_price), timed_no_wraps(missing_date))}
print("a registry of two steps without wraps:", list(registry), "(one step lost)")
print()


# --- 5. A decorator with settings: retry(times=3) --------------------------------------------------


def retry(times=3, exceptions=(ConnectionError,)):
    """Make a decorator that calls a function up to `times` times while it raises `exceptions`.

    Three layers of functions:
        retry(times=3)      runs first, with the settings, and returns `decorator`;
        decorator(func)     runs at the @ line, with the function, and returns `wrapper`;
        wrapper(...)        runs at every call, with the call's arguments.
    Other exceptions are not retried: a bug or a broken row stays broken on a second try.
    (No waiting between attempts here; real code waits longer each time, with backoff.)
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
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


class FlakyPartner:
    """A made-up partner service that fails a given number of times, then answers."""

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def fetch(self):
        self.calls += 1
        time.sleep(0.01)  # 10 ms per attempt
        if self.calls <= self.failures:
            raise ConnectionError("partner not reachable")
        return "302 orders"


print("=== Part 5: retry(times=3) ===")
partner = FlakyPartner(failures=2)
fetch = retry(times=3)(partner.fetch)  # what @retry(times=3) does, written out
print("fails twice, then answers ->", fetch(), "after", partner.calls, "calls")
down = FlakyPartner(failures=5)
try:
    retry(times=3)(down.fetch)()
except ConnectionError as error:
    print("always fails -> ConnectionError:", error, "after", down.calls, "calls")
print()


# --- 6. Stacking ----------------------------------------------------------------------------------

print("=== Part 6: stacking order ===")
partner = FlakyPartner(failures=2)


@timed  # the outer one: applied LAST, runs FIRST at a call
@retry(times=3)  # the inner one: applied first, sits right around the function
def fetch_timed_outside():
    """Fetch through the partner: one time for all the attempts."""
    return partner.fetch()


print("@timed above @retry: one log line for all three attempts")
fetch_timed_outside()
partner = FlakyPartner(failures=2)


@retry(times=3)
@timed
def fetch_timed_inside():
    """Fetch through the partner: one time per attempt."""
    return partner.fetch()


print("@retry above @timed: one log line per attempt")
fetch_timed_inside()
print()


# --- 7. Measured: what a decorator adds to each call ------------------------------------------------

CALLS = 200_000  # calls per timing; a timing of many calls hides the clock's own cost
RUNS = 7


def add(a, b):
    """A function that does almost nothing, so that only the cost of calling it shows."""
    return a + b


def passthrough(func):
    """A decorator whose wrapper only calls the function: the cost of one more call."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        return func(*args, **kwargs)

    return wrapper


def per_call_ns(func, calls=CALLS):
    """Call func(1, 2) `calls` times, RUNS times over; the median time per call in nanoseconds."""
    times = []
    for _ in range(RUNS):
        started = time.perf_counter()
        for _ in range(calls):
            func(1, 2)
        times.append((time.perf_counter() - started) / calls * 1e9)
    return statistics.median(times)


print("=== Part 7: the cost of a decorator, per call ===")
# For the timing, the log lines go into memory (a StringIO, a text file kept in memory), not
# onto the screen: a million lines on the screen would measure the terminal, not the code.
logging.getLogger().handlers[0].setStream(io.StringIO())
per_call_ns(add)  # a warm-up round, not kept: the first round of a timing is often slower
results = {
    "plain add()": per_call_ns(add),
    "@passthrough (wraps, nothing else)": per_call_ns(passthrough(add)),
}
log.setLevel(logging.WARNING)  # INFO lines are now skipped: the logger checks the level only
results["@timed, the INFO line skipped"] = per_call_ns(timed(add))
log.setLevel(logging.INFO)  # INFO lines are written again (into memory)
results["@timed, the INFO line written"] = per_call_ns(timed(add), calls=20_000)  # slow: fewer
logging.getLogger().handlers[0].setStream(sys.stdout)
base = results["plain add()"]
for name, ns in results.items():
    print(f"{name:36} {ns:8.0f} ns per call ({ns / base:5.1f} x plain), median of {RUNS} runs")
