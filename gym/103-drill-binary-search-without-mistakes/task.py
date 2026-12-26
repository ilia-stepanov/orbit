"""Drill: binary search without mistakes. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/103-drill-binary-search-without-mistakes

Then run the whole file, to see Olu's cases and how a random test catches the classic bugs:

    uv run python gym/103-drill-binary-search-without-mistakes/task.py

What the file does:
    1. lower_bound(): the first position in a sorted list whose value is at least the target,
       written with a loop invariant on the half-open range [lo, hi) (gap 1). upper_bound(),
       count_between() and contains() are built on the same idea (ready).
    2. Four classic wrong binary searches (ready), a slow and clearly right linear search, and a
       checker that tries thousands of small random lists and returns the smallest list on which
       a wrong version gives a wrong answer (ready).
    3. Search on the answer: first_true(), the smallest number in a range for which a yes/no
       question says yes, when the answers go no, no, ..., no, yes, ..., yes (gap 2). Two uses
       are ready: the smallest van that delivers every parcel in time, and the lowest score
       threshold that flags no more orders than the support team can call.
    4. search_rotated(): find a value in a sorted list that was rotated, such as a ring buffer
       of times whose oldest entry sits in the middle (gap 3).
    5. find_peak(): a position whose value is bigger than both neighbours, in a list that is not
       sorted at all (gap 4).
    6. main() runs everything on Olu's cases.

Words used below:
    sorted list     a list whose values never go down from left to right: [2, 5, 5, 9]
    position        where a value sits in a list, counted from 0 (also called an index)
    [lo, hi)        a half-open range: the positions lo, lo + 1, ..., hi - 1. lo is inside, hi is
                    not. [3, 3) is empty; [0, len(values)) is the whole list
    loop invariant  a sentence about the variables that is true before the loop, stays true after
                    every round, and, when the loop stops, gives the answer
    monotone        going one way only: a yes/no question is monotone when, once it says yes, it
                    says yes for every bigger number too
    brute force     trying every possibility; slow, but clearly right, so it is the reference
"""

import random

# --- 1. lower_bound and its family -----------------------------------------------------------------


def lower_bound(values, target) -> int:
    """The first position i with values[i] >= target, or len(values) if there is none.

    In:  values, a sorted list (or anything with len() and values[i], such as a range);
         target, a value that can be compared with them (a number, a text such as a time).
    Out: a position from 0 to len(values). Examples, with values = [2, 5, 5, 9]:
         target 5 -> 1 (the FIRST 5); target 6 -> 3; target 1 -> 0; target 10 -> 4 (past the end).
    It is what Python's bisect.bisect_left() returns. Time O(log n), extra memory O(1).
    """
    # The loop invariant, true before the loop and after every round:
    #   every value at a position before lo is < target, and every value at hi or later is
    #   >= target. The positions in [lo, hi) are the ones not decided yet.
    # YOUR CODE (gap 1, about 7 lines): start with lo, hi = 0, len(values) (all undecided).
    #   While the undecided range [lo, hi) is not empty, look at the middle position
    #   mid = lo + (hi - lo) // 2. If values[mid] < target, mid and everything before it are
    #   "too small": move lo past mid. Otherwise values[mid] >= target, so mid and
    #   everything after it are "big enough": move hi to mid (not mid - 1: mid may be the answer).
    #   When the range is empty, lo == hi is the answer: return it.
    return 0


def upper_bound(values, target) -> int:
    """The first position i with values[i] > target, or len(values). (Ready.)

    The same loop as lower_bound with one sign changed: "<=" instead of "<". With
    values = [2, 5, 5, 9]: target 5 -> 3 (right after the LAST 5). Python's bisect.bisect_right().
    The 5s sit in positions lower_bound(values, 5) = 1 up to upper_bound(values, 5) = 3, 3 not
    included: two of them.
    """
    lo, hi = 0, len(values)
    while lo < hi:  # invariant: before lo all <= target; from hi on all > target
        mid = lo + (hi - lo) // 2
        if values[mid] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def count_between(values, low, high) -> int:
    """How many values v of a sorted list have low <= v < high. (Ready.) Two searches: O(log n).

    Example: rides sorted by pickup time; how many started from 08:00 up to (not including)
    09:00? count_between(times, "2019-01-15 08:00:00", "2019-01-15 09:00:00").
    """
    return lower_bound(values, high) - lower_bound(values, low)


def contains(values, target) -> bool:
    """True if target is in the sorted list. (Ready.) lower_bound finds where it would be."""
    i = lower_bound(values, target)
    return i < len(values) and values[i] == target  # check i first: i may be len(values)


# --- 2. The classic bugs, and the random test that catches them ------------------------------------


class LoopNeverEnds(Exception):
    """Raised by the wrong versions below when their loop runs far longer than a binary search can.

    A real program with these bugs hangs forever. These copies stop after 200 rounds instead, so
    that the checker can report the bug and go on. (A list of a billion items needs 30 rounds.)
    """


def linear_lower_bound(values, target) -> int:
    """The slow and clearly right version: walk from the left to the first value >= target. O(n)."""
    for i, value in enumerate(values):
        if value >= target:
            return i
    return len(values)


def bug_lo_becomes_mid(values, target) -> int:
    """Writes lo = mid instead of lo = mid + 1. When two positions are left and the left one is
    too small, mid == lo, so lo never moves: the loop never ends."""
    lo, hi, rounds = 0, len(values), 0
    while lo < hi:
        rounds += 1
        if rounds > 200:
            raise LoopNeverEnds
        mid = lo + (hi - lo) // 2
        if values[mid] < target:
            lo = mid  # the bug: mid is known to be too small, so it must be left behind
        else:
            hi = mid
    return lo


def bug_hi_is_last_position(values, target) -> int:
    """Starts with hi = len(values) - 1 (the habit of the closed range) but keeps the half-open
    loop: the last position is never looked at, so a target bigger than every value gets
    len(values) - 1 instead of len(values) (an off-by-one: wrong by exactly one)."""
    lo, hi = 0, len(values) - 1
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def bug_stops_at_any_match(values, target) -> int:
    """The textbook "find the target" search, used where the FIRST position is needed: it stops
    at whichever equal value it hits first, which is not the leftmost one when values repeat."""
    lo, hi = 0, len(values)
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if values[mid] == target:
            return mid  # the bug: an earlier position may hold the same value
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


def bug_lo_le_hi_with_half_open(values, target) -> int:
    """Mixes the two styles: "while lo <= hi" (closed range) with hi = mid (half-open range).
    When lo == hi the range is empty, but the loop goes on: it reads values[len(values)] (an
    IndexError) or sets hi = mid = hi again and never ends."""
    lo, hi, rounds = 0, len(values), 0
    while lo <= hi:
        rounds += 1
        if rounds > 200:
            raise LoopNeverEnds
        mid = lo + (hi - lo) // 2
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo


WRONG_VERSIONS = [
    bug_lo_becomes_mid,
    bug_hi_is_last_position,
    bug_stops_at_any_match,
    bug_lo_le_hi_with_half_open,
]


def smallest_failing_case(search, tries_per_length: int = 300, seed: int = 103):
    """Try `search` on random small sorted lists, shortest first; return the first case it gets
    wrong, as (values, target, right_answer, what_it_gave), or None if every case was right.

    The lists have 0 to 8 values from 0 to 4, so they are full of repeats, and the targets go
    from -1 to 5, so some are smaller and some bigger than every value. Because the lists are
    tried from the shortest up, the case returned is (one of) the smallest that shows the bug.
    The seed makes the "random" lists the same on every run.
    """
    rng = random.Random(seed)  # a private random number generator with a fixed seed
    for length in range(9):
        for _ in range(tries_per_length):
            values = sorted(rng.randint(0, 4) for _ in range(length))
            target = rng.randint(-1, 5)
            right = linear_lower_bound(values, target)
            try:
                got = search(values, target)
            except (LoopNeverEnds, IndexError) as error:
                got = type(error).__name__  # the name of the error stands for the answer
            if got != right:
                return values, target, right, got
    return None


# --- 3. Search on the answer ------------------------------------------------------------------------


def first_true(lo: int, hi: int, ok) -> int:
    """The smallest whole number x in [lo, hi) with ok(x) True, or hi if there is none.

    ok must be monotone on the range: False, False, ..., False, True, ..., True (it may be all
    False or all True). Then one binary search over the NUMBERS finds where it turns True,
    calling ok only about log2(hi - lo) times, although nothing is stored in a sorted list.
    Example: first_true(0, 100, lambda x: x * x >= 50) -> 8, because 7 * 7 = 49 and 8 * 8 = 64.
    """
    # The loop invariant: ok(x) is False for every x of the range before lo, and True for every
    #   x of the range from hi on (think of hi itself, right outside, as "True": the answer when
    #   nothing says yes). The numbers in [lo, hi) are not decided yet.
    # YOUR CODE (gap 2, about 6 lines): the same loop as lower_bound, with ok(mid) in place of
    #   "values[mid] >= target": if ok(mid) is False, move lo past mid; else move hi to mid.
    #   Return lo when the range is empty. Call ok once per round, and not at all when lo == hi.
    return hi


def days_needed(parcels: list[int], capacity: int) -> int:
    """How many days one van that carries `capacity` kg needs for the parcels, kept in order.
    (Ready.)

    Each day the van takes the next parcels in the list while they fit, and leaves. Parcels may
    not be skipped or reordered (they are sorted by street). A parcel heavier than the van can
    never go: the caller makes sure that capacity >= max(parcels).
    Example: parcels [3, 2, 2, 4, 1, 4], capacity 6: day 1 takes 3 + 2 = 5 (the next 2 would make
    7), day 2 takes 2 + 4 = 6, day 3 takes 1 + 4 = 5: 3 days.
    """
    days, load = 1, 0
    for weight in parcels:
        if load + weight > capacity:  # this parcel does not fit today: it starts the next day
            days += 1
            load = 0
        load += weight
    return days


def smallest_capacity(parcels: list[int], days: int) -> int:
    """The smallest van capacity (whole kg) that delivers all parcels, in order, within `days`.
    (Ready.)

    The yes/no question "does capacity c deliver in time?" is monotone: a bigger van never needs
    more days. The answer is at least the heaviest parcel (else it can never go) and at most the
    sum of all parcels (one day for everything). So: first_true over [max, sum + 1).
    """
    return first_true(max(parcels), sum(parcels) + 1, lambda c: days_needed(parcels, c) <= days)


def lowest_threshold(sorted_scores: list[float], max_flagged: int):
    """The lowest threshold t, among the scores, such that at most max_flagged scores are >= t.
    (Ready.) Returns None if even the highest score flags too many (ties at the top).

    A model gives each order a score; the orders with a score >= t are flagged for a phone call.
    A higher threshold never flags more orders, so the question "does t flag at most
    max_flagged?" is monotone along the sorted scores. The number flagged at t is
    len - lower_bound(sorted_scores, t): everything from the first score >= t to the end.
    """
    n = len(sorted_scores)
    i = first_true(0, n, lambda k: n - lower_bound(sorted_scores, sorted_scores[k]) <= max_flagged)
    return sorted_scores[i] if i < n else None


# --- 4. A sorted list that was rotated --------------------------------------------------------------


def search_rotated(values, target) -> int:
    """The position of target in a rotated sorted list of DIFFERENT values, or -1 if absent.

    A rotated list is a sorted list cut in two and the parts swapped: [10, 20, 30, 40, 50]
    rotated becomes [40, 50, 10, 20, 30]. A ring buffer (a fixed block of memory that keeps the
    last N events, writing each new one over the oldest) looks like that when read from slot 0.
    Example: search_rotated([40, 50, 10, 20, 30], 20) -> 3; ... 35 -> -1. Time O(log n).
    """
    # YOUR CODE (gap 3, about 15 lines): start with lo, hi = 0, len(values) - 1, a CLOSED range
    #   [lo, hi] (both ends are still candidates). While lo <= hi, take
    #   mid = lo + (hi - lo) // 2 and return mid if values[mid] == target. Otherwise one of the two halves, [lo, mid] or
    #   [mid, hi], is sorted with no cut inside: the left one if values[lo] <= values[mid].
    #   If the left half is sorted: when values[lo] <= target < values[mid], the target can only
    #   be there (hi = mid - 1); else it can only be on the right (lo = mid + 1).
    #   If the right half is sorted: when values[mid] < target <= values[hi], go right
    #   (lo = mid + 1); else go left (hi = mid - 1).
    #   When the range is empty, return -1.
    return -1


# --- 5. A peak in a list that is not sorted ---------------------------------------------------------


def find_peak(values) -> int:
    """A position i whose value is bigger than both neighbours. The list is not empty, two
    neighbours are never equal, and outside the list there is "minus infinity" (so the first or
    the last item can be a peak). Any peak may be returned.

    Example: [1, 3, 2, 5, 4] has peaks at 1 (3 > 1 and 3 > 2) and at 3 (5 > 2 and 5 > 4).
    Time O(log n): the list is not sorted, but one comparison still tells which half has a peak.
    """
    # The loop invariant: [lo, hi] contains a peak of the WHOLE list. (True at the start, with
    #   lo, hi = 0, len(values) - 1: the whole list always has one, its largest value.)
    # YOUR CODE (gap 4, about 7 lines): start with lo, hi = 0, len(values) - 1. While lo < hi, take mid = lo + (hi - lo) // 2 and compare
    #   values[mid] with its right neighbour values[mid + 1] (it exists, because mid < hi).
    #   If values[mid] < values[mid + 1], the ground rises to the right: walking uphill from
    #   mid + 1 must reach a peak, so lo = mid + 1. Otherwise mid itself or something on its left
    #   is a peak, so hi = mid (not mid - 1: mid may be the peak). Return lo when lo == hi.
    return 0


# --- 6. Olu's cases ---------------------------------------------------------------------------------


def main() -> None:
    """Print every function's answer on the cases of Olu's ticket."""
    values = [2, 5, 5, 9]
    print("lower_bound and upper_bound on [2, 5, 5, 9]")
    for target in [1, 2, 5, 6, 9, 10]:
        print(
            f"  target {target:>2}: lower {lower_bound(values, target)}   upper {upper_bound(values, target)}"
        )
    print(f"  on an empty list: {lower_bound([], 5)}; on [7] with 7: {lower_bound([7], 7)}")

    times = [
        "2019-01-15 07:59:59",
        "2019-01-15 08:00:00",
        "2019-01-15 08:00:00",
        "2019-01-15 08:41:10",
        "2019-01-15 09:00:00",
    ]
    hour = count_between(times, "2019-01-15 08:00:00", "2019-01-15 09:00:00")
    print(f"rides from 08:00 up to 09:00 in a tiny sorted lake: {hour}")
    # range(7_688_947) behaves like a sorted list of 7,688,947 numbers (as many as the good rides
    # of January 2019) without taking their memory: lower_bound finds a value in at most 23 rounds.
    print(
        f"in range(7_688_947), 5,000,000 is at position {lower_bound(range(7_688_947), 5_000_000):,}"
    )

    print("the classic bugs, and the smallest random case that catches each one:")
    for wrong in WRONG_VERSIONS:
        case = smallest_failing_case(wrong)
        if case is None:
            print(f"  {wrong.__name__:<28} not caught")
        else:
            vals, target, right, got = case
            print(
                f"  {wrong.__name__:<28} values {vals}, target {target}: right {right}, gave {got}"
            )
    print(f"  {'your lower_bound':<28} {smallest_failing_case(lower_bound) or 'no failing case'}")

    print("search on the answer")
    print(f"  smallest x in [0, 100) with x * x >= 50: {first_true(0, 100, lambda x: x * x >= 50)}")
    parcels = [3, 2, 2, 4, 1, 4]
    for days in [1, 2, 3, 6]:
        print(
            f"  parcels {parcels} in {days} day(s): a van of {smallest_capacity(parcels, days)} kg"
        )
    rng = random.Random(7)  # 20 made-up model scores from 0 to 1, the same on every run
    scores = sorted(round(rng.random(), 2) for _ in range(20))
    threshold = lowest_threshold(scores, 5)
    flagged = sum(s >= threshold for s in scores)
    print(f"  scores {scores}")
    print(f"  at most 5 calls: the lowest threshold is {threshold}, flagging {flagged} orders")

    ring = [40, 50, 10, 20, 30]
    print(
        f"rotated {ring}: 20 at {search_rotated(ring, 20)}, 40 at {search_rotated(ring, 40)}, "
        f"35 at {search_rotated(ring, 35)}"
    )
    hills = [1, 3, 2, 5, 4]
    print(
        f"a peak of {hills}: position {find_peak(hills)}; of [5]: {find_peak([5])}; "
        f"of [1, 2, 3]: {find_peak([1, 2, 3])}"
    )


if __name__ == "__main__":
    main()
