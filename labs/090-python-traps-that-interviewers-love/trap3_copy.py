"""Trap 3: a copy that is not a copy. Predict what each part prints, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/090-python-traps-that-interviewers-love/trap3_copy.py

It needs no database, no graphics card and no network, writes nothing, and takes about a
second (part 6 times the copies, 7 runs each).

What the script does:
    1. A list of lists: a shallow copy (list.copy(), list(x), x[:] or copy.copy(x)) makes a new
       outer list that holds the SAME inner lists. Changing an inner list shows in both; adding
       a row to the copy does not. copy.deepcopy copies the inner lists too.
    2. A dict of lists: the same with a dictionary of rejected orders per rule. dict.copy()
       shares the lists; copy.deepcopy does not.
    3. Two ways to build many lists that are really one: [[0] * 3] * 3, and
       dict.fromkeys(rules, []). And the ways that build separate lists.
    4. What deepcopy shares anyway: immutable objects (texts, numbers) are not copied, because
       nobody can change them, so sharing them is safe.
    5. pandas 3 (the Python library for tables), which uses copy-on-write: what is shared and
       what is not when you take a column, filter rows, or copy a table whose cells hold Python
       lists (even copy.deepcopy shares those lists; building new lists per cell does not).
    6. What deep copying costs: copy.copy against copy.deepcopy on 10,000 made-up orders, each
       with a list of three items; the median time of 7 runs, and the peak memory.

Words used below:
    object, name      an object is a value in memory; a name is a label stuck on an object
    reference         what a name or a slot of a list holds: the address of an object
    shallow copy      a new outer container whose slots hold the SAME objects as the original
                      (the references are copied, the objects are not)
    deep copy         a new outer container AND new copies of every changeable object inside
                      it, all the way down (copy.deepcopy)
    mutable           can be changed after it is made: list, dict, set
    immutable         cannot be changed: int, float, str, tuple of immutables, None
    dict              a dictionary: keys with a value each, {"negative price": ["o2"]}
    pandas            the Python library for tables; a DataFrame is its table, a Series one column
    copy-on-write     the rule of pandas 3: a table or column taken from another one shares the
                      data until one of them is changed; the change then copies the data first,
                      so the other one never sees it
    chained assignment  setting a value through two steps of indexing, df["price"][1] = 0.0:
                      the first step gives a new object, and the second step changes only that
    median            the middle value of several measurements after sorting them
    tracemalloc       Python's own tool that counts the memory Python's objects take
    noqa              a comment that tells ruff, the project's code checker, that a line breaks
                      one of its rules on purpose; ruff's RUF024 flags dict.fromkeys(keys, [])
"""

import copy
import statistics
import time
import tracemalloc
import warnings

import pandas as pd

# --- 1. A list of lists -------------------------------------------------------------------------

print("=== Part 1: a list of lists ===")
batch = [["o1", 10.0], ["o2", -5.0]]  # rows of (order id, price), as read from a file
shallow = batch.copy()  # the same as list(batch), batch[:] and copy.copy(batch)
deep = copy.deepcopy(batch)
shallow[1][1] = 0.0  # change a price inside a row of the copy
shallow.append(["o3", 7.0])  # add a row to the copy
deep[0][1] = 999.0  # change a price inside a row of the deep copy
print("batch:  ", batch)
print("shallow:", shallow)
print("deep:   ", deep)
print("shallow is batch:", shallow is batch, " shallow[0] is batch[0]:", shallow[0] is batch[0])
print("deep[0] is batch[0]:", deep[0] is batch[0])

# --- 2. A dict of lists -------------------------------------------------------------------------

print()
print("=== Part 2: a dict of lists ===")
rejects = {"negative price": ["o2"], "missing date": []}
snapshot = rejects.copy()  # meant as "the rejects as they were before day 2": a shallow copy
frozen = copy.deepcopy(rejects)  # a real snapshot
rejects["missing date"].append("o5")  # day 2 adds a reject to an existing list
rejects["late"] = ["o9"]  # and a new rule, a new key
print("rejects: ", rejects)
print("snapshot:", snapshot)
print("frozen:  ", frozen)

# --- 3. Many lists that are really one ----------------------------------------------------------

print()
print("=== Part 3: [[0] * 3] * 3 and dict.fromkeys ===")
grid = [[0] * 3] * 3  # * repeats the REFERENCE to one inner list three times
grid[0][0] = 9
print("[[0] * 3] * 3 after grid[0][0] = 9:", grid)
grid = [[0] * 3 for _ in range(3)]  # the list comprehension runs [0] * 3 anew for each row
grid[0][0] = 9
print("comprehension after grid[0][0] = 9: ", grid)
rules = ["negative price", "missing date"]
by_rule = dict.fromkeys(rules, [])  # noqa: RUF024 (the trap: every key gets the SAME list)
by_rule["negative price"].append("o2")
print("dict.fromkeys(rules, []):", by_rule)
by_rule = {rule: [] for rule in rules}  # a dict comprehension: a new [] for each key
by_rule["negative price"].append("o2")
print("{rule: [] for rule in rules}:", by_rule)

# --- 4. What deepcopy shares anyway -------------------------------------------------------------

print()
print("=== Part 4: deepcopy shares the immutable objects ===")
order = {"order_id": "o1", "items": ["kettle", "mug"], "total": 59.9}
twin = copy.deepcopy(order)
print("twin['items'] is order['items']:", twin["items"] is order["items"], "(a list: copied)")
print("twin['order_id'] is order['order_id']:", twin["order_id"] is order["order_id"], "(a text)")
print("twin['total'] is order['total']:", twin["total"] is order["total"], "(a number)")

# --- 5. pandas 3 and copy-on-write --------------------------------------------------------------

print()
print("=== Part 5: pandas", pd.__version__, "===")


def orders_table():
    """Return a new small table of three made-up orders (order id, price)."""
    return pd.DataFrame({"order_id": ["o1", "o2", "o3"], "price": [10.0, -5.0, 7.0]})


df = orders_table()
alias = df  # a second label on the same table: no copy at all, pandas or not
alias.loc[1, "price"] = 0.0
print("a) alias = df, alias changed -> df prices:", df["price"].tolist())

df = orders_table()
prices = df["price"]  # a column taken out: shares the data until one side is changed
prices.iloc[1] = 0.0  # copy-on-write: this change first copies the data into `prices`
print("b) column taken out and changed -> df prices:", df["price"].tolist(), end="")
print(" | the column:", prices.tolist())

df = orders_table()
with warnings.catch_warnings(record=True) as caught:  # collect the warning instead of printing
    warnings.simplefilter("always")
    df["price"][1] = 0.0  # chained assignment: changes only the temporary column
print("c) df['price'][1] = 0.0 -> df prices:", df["price"].tolist(), end="")
print(" | warning:", caught[0].category.__name__ if caught else "none")

df = orders_table()
good = df[df["price"] > 0]  # the rows that pass a rule: a new table
good["price"] = good["price"] * 2  # pandas 3 changes `good` only, with no warning
print("d) filtered rows changed -> df prices:", df["price"].tolist(), end="")
print(" | good prices:", good["price"].tolist())


def tagged_table():
    """Return a new small table whose cells hold Python lists (the tags of each order)."""
    return pd.DataFrame({"order_id": ["o1", "o2"], "tags": [["gift"], ["fragile"]]})


tagged = tagged_table()
copied = tagged.copy()  # deep=True is the default: the table's data is copied ...
copied.loc[0, "tags"].append("late")  # ... but a cell holds a reference to a Python list
print("e) .copy(), then a list in the copy changed -> original tags:", tagged["tags"].tolist())
tagged = tagged_table()
copied = copy.deepcopy(tagged)  # pandas answers deepcopy with its own .copy(deep=True)
copied.loc[0, "tags"].append("late")
print("f) copy.deepcopy(df), the same change -> original tags:  ", tagged["tags"].tolist())
tagged = tagged_table()
copied = tagged.assign(tags=tagged["tags"].map(list))  # list(x) builds a new list per cell
copied.loc[0, "tags"].append("late")
print("g) new lists built with .map(list), the same change -> original:", tagged["tags"].tolist())

# --- 6. What deep copying costs -----------------------------------------------------------------

print()
print("=== Part 6: copy.copy against copy.deepcopy, 10,000 made-up orders ===")
# Made-up orders, each a dict with an id, a price and a list of three items.
orders = [
    {"order_id": f"o{i}", "price": float(i % 500), "items": ["kettle", "mug", "tea"]}
    for i in range(10_000)
]


def shallow_batch():
    """A shallow copy of every order dict: new dicts, the same item lists inside."""
    return [copy.copy(o) for o in orders]


def deep_batch():
    """A deep copy of the whole batch: new dicts AND new item lists."""
    return copy.deepcopy(orders)


def median_ms(work, runs=7):
    """Run work() `runs` times and return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()  # a clock for measuring short times, in seconds
        work()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def peak_mb(work):
    """Run work() once and return the peak memory of the new Python objects, in megabytes."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()  # (now, the highest point during the call)
    tracemalloc.stop()
    return peak / 1e6


fast, slow = median_ms(shallow_batch), median_ms(deep_batch)
print(f"copy.copy of each order: {fast:7.1f} ms   peak {peak_mb(shallow_batch):5.2f} MB")
print(f"copy.deepcopy of all:    {slow:7.1f} ms   peak {peak_mb(deep_batch):5.2f} MB")
print(f"deepcopy took {slow / fast:.1f} times as long (medians of 7 runs)")
