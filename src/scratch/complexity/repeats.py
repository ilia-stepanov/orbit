"""Find the values that appear more than once in a list, three ways ('How fast is your code?').

The question behind it: in a list of customer ids, one per order, which customers ordered
more than once? All three functions give the same answer, a set of the repeated values. They
differ in how their time and memory grow with n, the length of the list:

    function              time          extra memory   idea
    repeats_two_loops     O(n^2)        O(1)*          compare every pair of positions
    repeats_by_sorting    O(n log n)    O(n)           sort a copy; equal values become neighbours
    repeats_with_set      O(n) average  O(n)           remember what you have seen in a set

    * besides the answer itself, which can hold up to n / 2 values in any of the three.

Words used below:
    O(...)   "big O": how the work grows with n. O(n): ten times the items, about ten times
             the time. O(n^2): ten times the items, about a hundred times the time.
    set      Python's hash table of keys without values; "x in seen" takes about the same
             time for 10 keys or 10 million (on average: see repeats_with_set)
    hashable a value that can be a key of a set or a dictionary: text, numbers, tuples
"""

import itertools
from collections.abc import Hashable, Sequence


def repeats_two_loops(items: Sequence) -> set:
    """The values that appear more than once, by comparing every pair of positions.

    In:  a list (any values that can be compared with ==).
    Out: the set of values that appear at least twice.
    Cost: n * (n - 1) / 2 comparisons, always, even when nothing repeats: 499,500 for 1,000
    items, 4,999,950,000 for 100,000. Time O(n^2), no extra memory besides the answer.
    """
    repeated = set()
    n = len(items)
    for i in range(n):  # every position i ...
        for j in range(i + 1, n):  # ... against every later position j
            if items[i] == items[j]:
                repeated.add(items[i])
    return repeated


def repeats_by_sorting(items: Sequence) -> set:
    """The values that appear more than once, by sorting a copy and looking at neighbours.

    In:  a list of values that can be sorted (all text, or all numbers).
    Out: the set of values that appear at least twice.
    Cost: sorting is O(n log n); the walk over the neighbours is O(n). The sorted copy takes
    O(n) memory (sorting the list in place with list.sort() would avoid it, but changes the
    caller's list).
    """
    ordered = sorted(items)  # equal values now sit next to each other
    repeated = set()
    for left, right in itertools.pairwise(ordered):  # every pair of neighbours
        if left == right:
            repeated.add(left)
    return repeated


def repeats_with_set(items: Sequence[Hashable]) -> set:
    """The values that appear more than once, in one pass with a set of the values seen.

    In:  a list of hashable values.
    Out: the set of values that appear at least twice.
    Cost: one set lookup and at most one insert per item, O(1) each on average, so O(n) in
    total, and O(n) memory for the set `seen`. In the worst case, when all keys have the same
    hash, every lookup walks through all keys seen so far and the whole pass is O(n^2).
    """
    seen = set()  # every value met so far
    repeated = set()
    for item in items:
        if item in seen:  # met before: it repeats
            repeated.add(item)
        else:
            seen.add(item)  # first time: remember it
    return repeated
