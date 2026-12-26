"""Trap 2: two names for one object. Predict what each part prints, then run it.

Run (from the project folder, ~/orbit):

    uv run python labs/090-python-traps-that-interviewers-love/trap2_two_names.py

It needs no database, no graphics card and no network, writes nothing, and takes well under a
second.

What the script does:
    1. The trap: `clean = raw` does not copy the prices. "Fixing" a price in `clean` changes
       `raw` too, the list the pipeline meant to keep untouched for its log of rejected rows.
    2. The same trap through a function: a function that removes bad rows from the list it gets
       empties the caller's list too, because Python hands over the object, not a copy.
    3. `+=` and `= ... +` are not the same for a list: one changes the object that both names
       share, the other makes a new object and moves one label. For a number (immutable),
       both make a new object.
    4. A tuple that holds a list: the tuple cannot change, the list inside it can. And
       `t[0] += [2]` raises an error AND changes the list.
    5. Identity (`is`) against equality (`==`): small whole numbers and None are shared
       objects, so `is` happens to work on them; other numbers and texts built while the
       program runs are separate objects with equal values. And NaN, the "not a number" value,
       is not equal to itself.

Words used below:
    object            a value living in memory: a number, a text, a list ...
    name (variable)   a label stuck on an object. `a = b` sticks a second label on the object
                      that b labels; it copies nothing
    reference         what a name or a list slot holds: the address of an object, not the object
    mutable           can be changed after it is made: list, dict, set
    immutable         cannot be changed: int, float, str, tuple, None, True and False.
                      "Changing" one makes a new object and moves the label
    identity          which object a name points to; `a is b` asks "the same object?"
    equality          whether two values are equal; `a == b` asks "the same value?"
    id(x)             the number that names an object while it lives (in CPython, the usual
                      Python, its address in memory)
    tuple             a sequence that cannot be changed after it is made: (1, 2) or ([1],)
    NaN               "not a number", the float value for a missing or impossible result
    noqa              a comment that tells ruff, the project's code checker, that a line breaks
                      one of its rules on purpose (here: comparing a NaN, which ruff warns about)
"""

import math

# --- 1. The trap: two names, one list ----------------------------------------------------------

print("=== Part 1: clean = raw ===")
raw = [10.0, -5.0, 7.0]  # prices as they arrived; to be kept as they are, for the log
clean = raw  # meant as "a cleaned version"; in fact a second label on the SAME list
clean[1] = 0.0  # "fix" the negative price in the cleaned version
print("clean:", clean)
print("raw:  ", raw)
print("raw is clean:", raw is clean)

# --- 2. The same trap through a function --------------------------------------------------------


def drop_negative(prices):
    """Remove the negative prices from the list it gets, and return how many it removed.

    In:  a list of prices. Out: a whole number.
    THE TRAP: `prices` is a new label on the caller's list, so the caller's list is emptied too.
    """
    bad = [p for p in prices if p < 0]  # a new list of the negative prices
    for p in bad:
        prices.remove(p)  # removes from the ONE list that the caller and this function share
    return len(bad)


print()
print("=== Part 2: a function changes the list it gets ===")
arrived = [10.0, -5.0, 7.0, -1.0]
removed = drop_negative(arrived)
print("removed:", removed, "| the caller's list now:", arrived)

# --- 3. += against = ... + ----------------------------------------------------------------------

print()
print("=== Part 3: += and = ... + ===")
a = [1]
b = a  # two labels, one list
a += [2]  # for a list, += changes the object in place (it calls list.extend)
print("after a += [2]:    a =", a, " b =", b)
a = a + [3]  # + builds a NEW list; then the label a moves to it. b keeps the old list
print("after a = a + [3]: a =", a, " b =", b)
x = 5
y = x  # two labels on the number 5
x += 1  # a number cannot change: += makes the new number 6 and moves the label x
print("numbers: x =", x, " y =", y)

# --- 4. A tuple that holds a list ---------------------------------------------------------------

print()
print("=== Part 4: a list inside a tuple ===")
t = ([1],)  # a tuple with one item, a list
t[0].append(2)  # allowed: the tuple still holds the same list; the list itself changed
print("after t[0].append(2):", t)
try:
    t[0] += [3]  # step 1 extends the list in place; step 2 tries t[0] = ..., which a tuple refuses
except TypeError as error:
    print("t[0] += [3] raised TypeError:", error)
print("and yet t is now:", t)

# --- 5. Identity against equality ---------------------------------------------------------------

print()
print("=== Part 5: is against == ===")
# int("...") builds the number while the program runs, as reading a file does. (A number
# typed twice in the same piece of code may be stored once, which would hide the effect.)
for text in ["256", "257", "-5", "-6"]:
    first, second = int(text), int(text)
    print(f"{text:>4}: first == second {first == second!s:5}  first is second {first is second}")
city = "Recife"
start = "Rec"
built = start + "ife"  # the same letters, glued together while the program runs
print("texts: city == built", city == built, " city is built", city is built)
missing = None
print("missing is None:", missing is None, "(there is only one None in a program)")
nan = float("nan")
print("NaN: nan == nan", nan == nan, " math.isnan(nan)", math.isnan(nan))  # noqa: PLR0124
# `in` checks "the same object?" before "an equal value?", so it finds the very same NaN object
print("NaN: nan in [nan]", nan in [nan], " a new NaN in [nan]", float("nan") in [nan])  # noqa: PLW0177
