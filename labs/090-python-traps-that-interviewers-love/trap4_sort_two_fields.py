"""Trap 4: a sort by two fields that comes out in the wrong order. Predict, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/090-python-traps-that-interviewers-love/trap4_sort_two_fields.py

It needs no database, no graphics card and no network, writes nothing, and takes well under a
second.

The task: the nightly report lists rides by city, A to Z, and inside each city the most
expensive ride first. The eight rides below are made up for this lab.

What the script does:
    1. The trap: sort by city, then sort by fare, believing that the first sort "wins". The
       second sort decides the order; the city order is gone.
    2. Python's sort is stable: rides with an equal key keep the order they had before.
    3. Fix 1: one sort with a tuple key (city, minus the fare).
    4. Fix 2: two sorts in the REVERSE order of importance, the least important field first,
       relying on stability. It also works when the minus sign cannot: a descending text field.
    5. Two more traps of real data: numbers read from a file as text sort letter by letter
       ("10" before "9"), and a missing value (None) cannot be compared with a number.
    6. pandas: sort_values by two columns with a direction for each, and its default sort on
       one column of numbers, which is not stable: rides of the same zone change places.

Words used below:
    sort key       what a sort compares: key=lambda r: r["fare"] means "compare the rides by
                   their fare". A lambda is a small function written in one line
    tuple key      a key made of several values, (city, -fare): tuples are compared item by
                   item, so the second item only decides when the first ones are equal
    ascending      from small to large (A to Z, 1 to 9); descending is the other way
    reverse=True   sorts descending; Python's documentation says it still keeps the sort stable
    stable sort    a sort that keeps items with equal keys in the order they had before.
                   Python's list.sort() and sorted() are always stable
    primary key    in a sort, the field that decides first (here the city); the secondary
                   key decides only between rides of the same city (here the fare)
    pandas         the Python library for tables; sort_values() sorts a table by its columns
"""

import pandas as pd

# Eight made-up rides: ride id, city, fare in reais, and the number of the pickup zone (part 6).
# Note the ties: two rides cost 30.0, every city has several rides, every zone too.
RIDES = [
    {"ride": "r1", "city": "Santos", "fare": 18.0, "zone": 1},
    {"ride": "r2", "city": "Campinas", "fare": 30.0, "zone": 2},
    {"ride": "r3", "city": "Santos", "fare": 42.5, "zone": 3},
    {"ride": "r4", "city": "Campinas", "fare": 12.0, "zone": 1},
    {"ride": "r5", "city": "Osasco", "fare": 30.0, "zone": 2},
    {"ride": "r6", "city": "Santos", "fare": 9.5, "zone": 3},
    {"ride": "r7", "city": "Campinas", "fare": 55.0, "zone": 1},
    {"ride": "r8", "city": "Osasco", "fare": 21.0, "zone": 2},
]


def show(title, rides):
    """Print a title and one short line per ride: id, city, fare."""
    print(title)
    for r in rides:
        print(f"   {r['ride']}  {r['city']:<9} {r['fare']:5.1f}")


# --- 1. The trap ------------------------------------------------------------------------------

print("=== Part 1: sort by city, then by fare (highest first) ===")
rides = list(RIDES)  # a new list (the dicts inside are shared, but sorting moves no dict)
rides.sort(key=lambda r: r["city"])  # first: by city
rides.sort(key=lambda r: r["fare"], reverse=True)  # then: by fare, believing city stays first
show("result:", rides)

# --- 2. Stability -------------------------------------------------------------------------------

print()
print("=== Part 2: a stable sort keeps the order of equal keys ===")
by_city = sorted(RIDES, key=lambda r: r["city"])
show("sorted by city only (look at the order of the ride ids inside each city):", by_city)

# --- 3. Fix 1: a tuple key ----------------------------------------------------------------------

print()
print("=== Part 3: fix 1, one sort with the key (city, -fare) ===")
show("result:", sorted(RIDES, key=lambda r: (r["city"], -r["fare"])))

# --- 4. Fix 2: two stable sorts, least important first -----------------------------------------

print()
print("=== Part 4: fix 2, sort by fare (highest first), THEN by city ===")
rides = sorted(RIDES, key=lambda r: r["fare"], reverse=True)  # the secondary key first
rides.sort(key=lambda r: r["city"])  # the primary key last: stability keeps the fare order
show("result:", rides)

print()
print("City Z to A, and inside each city the cheapest first (a text cannot take a minus sign):")
try:
    sorted(RIDES, key=lambda r: (-r["city"], r["fare"]))
except TypeError as error:
    print("   key (-city, fare) raised TypeError:", error)
rides = sorted(RIDES, key=lambda r: r["fare"])  # secondary: fare, ascending
rides.sort(key=lambda r: r["city"], reverse=True)  # primary: city, descending, still stable
show("two sorts, the second with reverse=True:", rides)

# --- 5. Two more traps of real data -------------------------------------------------------------

print()
print("=== Part 5: numbers as text, and a missing value ===")
fares_as_text = ["9.5", "18.0", "100.0", "42.5"]  # how a CSV reader without types gives them
print("sorted as text:   ", sorted(fares_as_text))
print("sorted by float():", sorted(fares_as_text, key=float))
fares = [18.0, None, 9.5]  # None: a fare that is missing
try:
    sorted(fares)
except TypeError as error:
    print("sorted with a None raised TypeError:", error)
# The key (is it missing?, the fare): False sorts before True, so missing fares go last.
# For a missing fare the second item is 0.0, only to have something comparable there.
print("missing last:", sorted(fares, key=lambda f: (f is None, f if f is not None else 0.0)))

# --- 6. pandas ----------------------------------------------------------------------------------

print()
print("=== Part 6: pandas", pd.__version__, "===")
table = pd.DataFrame(RIDES)
both = table.sort_values(["city", "fare"], ascending=[True, False])  # one direction per column
print("sort_values(['city', 'fare'], ascending=[True, False]) ->", both["ride"].tolist())
print("the rides in table order, with their zone:", list(zip(table["ride"], table["zone"])))
default = table.sort_values("zone")  # one column, default kind="quicksort": not stable
stable = table.sort_values("zone", kind="stable")
print("sort_values('zone')                ->", default["ride"].tolist())
print("sort_values('zone', kind='stable') ->", stable["ride"].tolist())
