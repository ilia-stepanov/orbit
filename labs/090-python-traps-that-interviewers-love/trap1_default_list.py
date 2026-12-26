"""Trap 1: a list used as a default value. Predict what each part prints, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/090-python-traps-that-interviewers-love/trap1_default_list.py

It needs no database, no graphics card and no network, and writes nothing. It takes about one
second, because part 3 waits one second on purpose.

What the script does:
    1. The trap: a function that collects rejected orders in a list given as a default value.
       The script runs a tiny made-up "pipeline" for two days, one after the other, in the same
       Python process (as a backfill does), and prints the rejects of each day.
    2. Why: it shows the one list that Python keeps inside the function (its __defaults__) and
       that both days used, and checks with `is` and id() that it is the same object.
    3. The same trap with time: a default value datetime.now() is computed once, when the
       function is defined, so two runs one second apart get the same "run time".
    4. The fix: the default None, and a new list made inside the function at every call.

Words used below:
    function          a named piece of code that takes inputs (arguments) and returns a result
    argument          a value given to a function when it is called: f(5) gives the argument 5
    default value     the value an argument gets when the caller leaves it out:
                      def f(x=0) means "x is 0 unless the caller gives another value"
    list              Python's changeable sequence of items: [1, 2, 3]
    mutable object    an object that can be changed after it is made (list, dict, set)
    immutable object  an object that cannot be changed (int, float, str, tuple, None):
                      "changing" one always makes a new object
    object, name      an object is a value living in memory; a name (a variable) is a label
                      stuck on an object. Two names can be stuck on one object
    is, id()          `a is b` is True when a and b are labels on the same object; id(a) is
                      the number that names an object while it lives (its address in memory)
    backfill          running a pipeline for several past days, one after the other, usually
                      in one process, to fill in data that was missed
    process           one running program; everything defined in it lives until it ends
    noqa              a comment that tells ruff, the project's code checker, that a line breaks
                      one of its rules on purpose. ruff flags both traps of this script:
                      B006 (a mutable default value) and B008 (a function call in a default)
"""

import time
from datetime import datetime

# A few made-up orders for two days. Three rows per day; one row of each day breaks a rule
# (a negative price, or no date). Made up for this lab: they are not rows of the real shop.
DAY_1 = [
    {"order_id": "o1", "price": 120.0, "date": "2018-08-01"},
    {"order_id": "o2", "price": -5.0, "date": "2018-08-01"},
    {"order_id": "o3", "price": 49.9, "date": "2018-08-01"},
]
DAY_2 = [
    {"order_id": "o4", "price": 15.0, "date": "2018-08-02"},
    {"order_id": "o5", "price": 80.0, "date": None},
    {"order_id": "o6", "price": 33.0, "date": "2018-08-02"},
]


# --- 1. The trap ------------------------------------------------------------------------------


def reject(order_id, reason, rejected=[]):  # noqa: B006 (the trap this script shows)
    """Add (order_id, reason) to the list of rejected rows and return that list.

    In:  an order id, the reason it was rejected, and optionally the list to add it to.
    Out: the list, with the new pair at its end.
    THE TRAP: the list [] after `rejected=` is made ONCE, when Python reads the `def` line,
    and is kept inside the function. Every call that leaves `rejected` out gets that same list.
    """
    rejected.append((order_id, reason))  # changes the list in place: no new list is made
    return rejected


def run_day(rows):
    """A tiny pipeline step: check each row, and return the list of rejected rows of this run.

    In:  a list of order rows (dictionaries).
    Out: the list returned by reject(), or a new empty list if no row was rejected.
    """
    rejects = []  # a fresh list, in case no row is rejected
    for row in rows:
        if row["price"] < 0:  # rule 1: a price cannot be negative
            rejects = reject(row["order_id"], "negative price")
        elif row["date"] is None:  # rule 2: every order needs a date
            rejects = reject(row["order_id"], "missing date")
    return rejects


print("=== Part 1: the default list, two days in one process ===")
day_1_rejects = run_day(DAY_1)
print("day 1 rejects, right after day 1:", day_1_rejects)
day_2_rejects = run_day(DAY_2)
print("day 2 rejects:                   ", day_2_rejects)
print("day 1 rejects, printed again now:", day_1_rejects)

# --- 2. Why -------------------------------------------------------------------------------------

print()
print("=== Part 2: one list, kept inside the function ===")
# __defaults__ is the tuple in which Python keeps the default values of a function. It was
# filled when the `def` line ran, before any call.
print("reject.__defaults__:", reject.__defaults__)
print("day 1 list is day 2 list:", day_1_rejects is day_2_rejects)
print("same id():", id(day_1_rejects) == id(day_2_rejects) == id(reject.__defaults__[0]))

# --- 3. The same trap with time -----------------------------------------------------------------


def run_started(at=datetime.now()):  # noqa: B008 (the trap this script shows)
    """Return the time a pipeline run started. THE TRAP: datetime.now() runs once, at `def`."""
    return at


print()
print("=== Part 3: a default time is computed once ===")
first = run_started()
time.sleep(1)  # wait one second, as if the next run came later
second = run_started()
print("first run started: ", first.strftime("%H:%M:%S.%f"))
print("second run started:", second.strftime("%H:%M:%S.%f"))
print("the same time:", first == second)

# --- 4. The fix ---------------------------------------------------------------------------------


def reject_fixed(order_id, reason, rejected=None):
    """The same as reject(), safely: the default is None, and a new list is made per call.

    None is immutable and there is only one of it, so sharing it does no harm.
    """
    if rejected is None:  # the caller gave no list: make a new one, now, for this call only
        rejected = []
    rejected.append((order_id, reason))
    return rejected


def run_day_fixed(rows):
    """run_day() with the fix: one list per run, made here and passed along on purpose."""
    rejects = []  # this run's own list
    for row in rows:
        if row["price"] < 0:
            reject_fixed(row["order_id"], "negative price", rejects)
        elif row["date"] is None:
            reject_fixed(row["order_id"], "missing date", rejects)
    return rejects


print()
print("=== Part 4: the fix, default None ===")
print("day 1 rejects:", run_day_fixed(DAY_1))
print("day 2 rejects:", run_day_fixed(DAY_2))
print("reject_fixed.__defaults__:", reject_fixed.__defaults__)
print(
    "two calls without a list give two lists:", reject_fixed("a", "x") is not reject_fixed("b", "y")
)
