"""Tests for the drill "intervals and stacks in Python". They say when your lines in task.py are right.

Run:  uv run pytest gym/139-drill-intervals-and-stacks-in-python
      (add -k merge, -k rooms, -k intersect, -k balanced or -k bigger to run one group)

What the tests check:
    1. merge_intervals(): hand-made cases (touching, swallowed, unsorted, empty), thousands of
       random lists against a slow version that marks every covered point, and the same answers
       as the product's merge_intervals() from 'Sessions, streaks and overlaps'.
    2. insert_interval() (ready: passes before you start) and uncovered() (ready, but built on
       your merge_intervals, so it passes once gap 1 is right).
    3. min_rooms(): hand-made cases (back-to-back meetings need one room) and random meetings
       against a slow count at every moment.
    4. intersect(): hand-made cases and random sorted lists against a slow version. The random
       lists are made by the product's merge_intervals, so this test does not wait for gap 1.
    5. The ready cousins: sessionize, missing_ranges, rotate, is_rotation, merge_sorted
       (these pass before you write anything).
    6. is_balanced(): hand-made cases and random bracket texts against the slow "delete every
       () [] {} until nothing changes" check. missing_closers() (ready) on every cut of a JSON.
    7. days_until_bigger(): hand-made cases and random lists against two loops.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference
    seed         the starting number of a random number generator: the same seed gives the same
                 "random" lists on every run, so a failure can be repeated
"""

import json
import random

import task

from orbit.data.sessions import merge_intervals as product_merge

# --- Slow references ------------------------------------------------------------------------------


def covered_points(intervals):
    """Every point covered by CLOSED intervals with whole-number ends, on a grid of half steps.

    Doubling the ends (1 -> 2, 3 -> 6) puts a grid point between every two whole numbers, so
    (1, 2) and (3, 4) leave the point 2.5 (5 on the doubled grid) uncovered, while (1, 3) and
    (3, 5) share the point 3 (6). That is exactly the closed-interval rule.
    """
    return {p for start, end in intervals for p in range(2 * start, 2 * end + 1)}


def runs_of(points):
    """The runs of consecutive grid points, turned back into (start, end) intervals."""
    runs = []
    for p in sorted(points):
        if runs and p == runs[-1][1] + 1:
            runs[-1][1] = p
        else:
            runs.append([p, p])
    return [(a // 2, b // 2) for a, b in runs]


def random_intervals(rng, count, top=30):
    """`count` random closed intervals with whole-number ends between 0 and top."""
    out = []
    for _ in range(count):
        start = rng.randint(0, top)
        out.append((start, start + rng.randint(0, 6)))
    return out


def slow_balanced(text):
    """Keep only the brackets, then delete every (), [] and {} until nothing changes. O(n^2)."""
    text = "".join(ch for ch in text if ch in "()[]{}")
    while True:
        shorter = text.replace("()", "").replace("[]", "").replace("{}", "")
        if shorter == text:
            return text == ""
        text = shorter


# --- 1. merge_intervals ---------------------------------------------------------------------------


def test_merge_hand_made_cases():
    assert task.merge_intervals([]) == [], "no intervals: nothing to merge"
    assert task.merge_intervals([(1, 3), (2, 6), (8, 10), (15, 18)]) == [(1, 6), (8, 10), (15, 18)]
    assert task.merge_intervals([(1, 3), (3, 5)]) == [(1, 5)], "touching closed intervals merge"
    assert task.merge_intervals([(1, 10), (2, 3), (5, 6)]) == [(1, 10)], (
        "a long interval swallows short ones: keep max(end), not the last end"
    )
    assert task.merge_intervals([(8, 10), (1, 3), (2, 6)]) == [(1, 6), (8, 10)], "sort first"
    assert task.merge_intervals([(4, 4)]) == [(4, 4)], "an interval of one point"
    assert task.merge_intervals([(1, 2), (3, 4)]) == [(1, 2), (3, 4)], "a gap between 2 and 3"
    times = [("13:00", "19:00"), ("08:00", "14:00"), ("19:00", "23:00")]
    assert task.merge_intervals(times) == [("08:00", "23:00")], "texts like 08:00 work too"


def test_merge_does_not_change_its_input():
    shifts = [(5, 7), (1, 3), (2, 4)]
    task.merge_intervals(shifts)
    assert shifts == [(5, 7), (1, 3), (2, 4)], "use sorted(intervals), not intervals.sort()"


def test_merge_matches_brute_force_and_the_product():
    rng = random.Random(139)
    for _ in range(3_000):
        intervals = random_intervals(rng, rng.randint(0, 10))
        expected = runs_of(covered_points(intervals))
        got = task.merge_intervals(intervals)
        assert [tuple(x) for x in got] == expected, f"merge_intervals({intervals}) gave {got}"
        assert [tuple(x) for x in got] == product_merge(intervals)


# --- 2. insert_interval and uncovered (ready) ------------------------------------------------------


def test_insert_matches_merge_of_everything():
    assert task.insert_interval([(1, 3), (6, 9)], (2, 5)) == [(1, 5), (6, 9)]
    assert task.insert_interval([], (4, 8)) == [(4, 8)]
    rng = random.Random(4)
    for _ in range(2_000):
        base = product_merge(random_intervals(rng, rng.randint(0, 8)))
        new = random_intervals(rng, 1)[0]
        expected = runs_of(covered_points(base + [new]))
        assert [tuple(x) for x in task.insert_interval(base, new)] == expected


def test_uncovered_finds_the_holes():
    shifts = [("00:00", "06:00"), ("08:00", "14:00"), ("13:00", "19:00"), ("19:00", "23:00")]
    assert task.uncovered(shifts, "00:00", "24:00") == [("06:00", "08:00"), ("23:00", "24:00")]
    assert task.uncovered([], 0, 10) == [(0, 10)], "nobody at all: the whole day is a hole"


# --- 3. min_rooms ----------------------------------------------------------------------------------


def test_rooms_hand_made_cases():
    assert task.min_rooms([]) == 0, "no meetings, no rooms"
    assert task.min_rooms([(0, 30), (5, 10), (15, 20)]) == 2
    assert task.min_rooms([(7, 10), (2, 4)]) == 1
    assert task.min_rooms([(9, 10), (10, 11), (11, 12)]) == 1, (
        "half-open: a meeting ending at 10 frees the room for one starting at 10"
    )
    assert task.min_rooms([(1, 5), (1, 5), (1, 5)]) == 3, "three at the same time"
    assert task.min_rooms([(1, 10), (2, 3), (4, 5), (6, 7)]) == 2


def test_rooms_match_a_count_at_every_moment():
    rng = random.Random(45)
    for _ in range(3_000):
        meetings = []
        for _ in range(rng.randint(0, 10)):
            start = rng.randint(0, 20)
            meetings.append((start, start + rng.randint(1, 8)))  # start < end
        expected = max(
            (sum(s <= t < e for s, e in meetings) for t in range(30)),
            default=0,
        )
        assert task.min_rooms(meetings) == expected, f"min_rooms({meetings})"


# --- 4. intersect ------------------------------------------------------------------------------------


def test_intersect_hand_made_cases():
    a = [(0, 2), (5, 10), (13, 23), (24, 25)]
    b = [(1, 5), (8, 12), (15, 24), (25, 26)]
    assert task.intersect(a, b) == [(1, 2), (5, 5), (8, 10), (15, 23), (24, 24), (25, 25)]
    assert task.intersect([], [(1, 2)]) == [], "nothing in common with an empty list"
    assert task.intersect([(1, 3)], [(4, 6)]) == [], "no common point"
    assert task.intersect([(1, 10)], [(2, 3), (5, 6)]) == [(2, 3), (5, 6)], (
        "one long interval meets several short ones: move the pointer that ends first"
    )


def test_intersect_matches_brute_force():
    rng = random.Random(59)
    for _ in range(3_000):
        a = product_merge(random_intervals(rng, rng.randint(0, 6)))  # sorted, no overlaps
        b = product_merge(random_intervals(rng, rng.randint(0, 6)))
        expected = runs_of(covered_points(a) & covered_points(b))
        got = task.intersect(a, b)
        assert [tuple(x) for x in got] == expected, f"intersect({a}, {b}) gave {got}"


# --- 5. The ready cousins (pass before you start) ----------------------------------------------------


def test_cousins():
    assert task.sessionize([0, 5, 50, 52, 120], 30) == [(0, 5), (50, 52), (120, 120)]
    assert task.sessionize([10, 40], 30) == [(10, 40)], "exactly 30 quiet minutes: same session"
    assert task.sessionize([], 30) == []
    assert task.missing_ranges([1001, 1002, 1003, 1007, 1008, 1012], 1001, 1012) == [
        (1004, 1006),
        (1009, 1011),
    ]
    assert task.missing_ranges([3, 3, 5], 1, 6) == [(1, 2), (4, 4), (6, 6)], "repeats and edges"
    assert task.missing_ranges([], 1, 3) == [(1, 3)]
    assert task.rotate("abcdef", 2) == "efabcd"
    assert task.rotate("abcdef", 8) == "efabcd", "8 places = 2 places for 6 letters"
    assert task.rotate("abcdef", -1) == "bcdefa", "negative: to the left"
    assert task.is_rotation("waterbottle", "erbottlewat")
    assert not task.is_rotation("abc", "acb")
    assert not task.is_rotation("aa", "aaa"), "different lengths are never rotations"
    assert task.merge_sorted([1, 4, 9], [2, 3, 10]) == [1, 2, 3, 4, 9, 10]
    rng = random.Random(415)
    for _ in range(500):
        a = sorted(rng.randint(0, 9) for _ in range(rng.randint(0, 8)))
        b = sorted(rng.randint(0, 9) for _ in range(rng.randint(0, 8)))
        assert task.merge_sorted(a, b) == sorted(a + b)


# --- 6. is_balanced and missing_closers ----------------------------------------------------------------


def test_balanced_hand_made_cases():
    assert task.is_balanced(""), "an empty text has nothing open"
    assert task.is_balanced("f(a[1], {b})")
    assert task.is_balanced("()[]{}")
    assert not task.is_balanced("(]"), "wrong partner"
    assert not task.is_balanced("([)]"), "right partners, wrong order"
    assert not task.is_balanced("(("), "opened, never closed"
    assert not task.is_balanced("))(("), "a closer before any opener"
    assert not task.is_balanced("}"), "a closer on an empty stack: return False, no IndexError"


def test_balanced_matches_the_slow_check():
    rng = random.Random(158)
    for _ in range(5_000):
        text = "".join(rng.choice("()[]{}x") for _ in range(rng.randint(0, 12)))
        assert task.is_balanced(text) == slow_balanced(text), f"is_balanced({text!r})"


def test_missing_closers_on_every_cut_of_a_json_reply():
    reply = json.dumps(
        {"order_id": "OR-12345", "note": "sorry :) [x]", "items": [[1, 2], {"q": 3}]}
    )
    assert task.missing_closers(reply) == "", "a complete reply owes nothing"
    for cut in range(len(reply)):
        assert task.missing_closers(reply[:cut]) is not None, f"a cut reply is not broken: {cut}"
    assert task.missing_closers('{"items": [1, 2') == "]}"
    assert task.missing_closers('{"note": "half') == '"}', "cut inside quotes: close them first"
    assert task.missing_closers('{"a": [1}') is None, "a wrong closer: broken, not only cut"


# --- 7. days_until_bigger ------------------------------------------------------------------------------


def test_bigger_hand_made_cases():
    assert task.days_until_bigger([]) == []
    assert task.days_until_bigger([120, 90, 95, 130, 80, 85, 140]) == [3, 1, 1, 3, 1, 1, 0]
    assert task.days_until_bigger([73, 74, 75, 71, 69, 72, 76, 73]) == [1, 1, 4, 2, 1, 1, 0, 0]
    assert task.days_until_bigger([5, 5, 5]) == [0, 0, 0], "equal is not bigger"
    assert task.days_until_bigger([1, 2, 3]) == [1, 1, 0]


def test_bigger_matches_two_loops():
    rng = random.Random(7)
    for _ in range(3_000):
        values = [rng.randint(0, 5) for _ in range(rng.randint(0, 12))]
        expected = [
            next((j - i for j in range(i + 1, len(values)) if values[j] > values[i]), 0)
            for i in range(len(values))
        ]
        assert task.days_until_bigger(values) == expected, f"days_until_bigger({values})"
