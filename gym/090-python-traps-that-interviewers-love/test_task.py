"""Tests for "Python traps that interviewers love". They say when your lines in task.py are right.

Run:  uv run pytest gym/090-python-traps-that-interviewers-love

What the tests check:
    1. reject(): two calls without a list do not share one (the second result holds only its
       own pair); a list the caller gives is filled and returned, even an empty one.
    2. empty_buckets(): one empty list per rule, in order, and every list a separate object.
    3. flag_bad_prices(): the right flags, also when it runs twice on the same batch, and the
       batch that came in unchanged, down to its flags lists; no dict or list of the result is
       an object of the batch.
    4. sort_rides() and sort_sellers(): the same order as a slow, clearly right reference
       (a comparison written out rule by rule, sorted with Python's stable sort), on hand-made
       rows with ties and on 300 random lists; and the input list is left as it was.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    is           True when two names are labels on the same object
    cmp_to_key   from functools: turns a function that compares two items (returns a negative
                 number, 0 or a positive number) into a sort key; used for the reference here
"""

import copy
import functools
import random

import task

# --- 1. reject() --------------------------------------------------------------------------------


def test_reject_twice_without_a_list_does_not_share_one():
    first = task.reject("o2", "negative price")
    second = task.reject("o5", "missing date")
    assert first == [("o2", "negative price")]
    assert second == [("o5", "missing date")], "the second call still sees the first one's pair"
    assert first is not second
    assert task.reject.__defaults__ == (None,), "the default must stay None"


def test_reject_fills_the_list_the_caller_gives_even_an_empty_one():
    mine = []
    returned = task.reject("o7", "late", mine)
    assert mine == [("o7", "late")], "an empty list given by the caller was replaced, not filled"
    assert returned is mine
    task.reject("o8", "late", mine)
    assert mine == [("o7", "late"), ("o8", "late")]


# --- 2. empty_buckets() -------------------------------------------------------------------------


def test_empty_buckets_gives_one_separate_list_per_rule():
    rules = ["negative price", "missing date", "late"]
    buckets = task.empty_buckets(rules)
    assert list(buckets) == rules
    assert all(value == [] for value in buckets.values()), "every value must be an empty list"
    buckets["negative price"].append("o2")
    assert buckets["missing date"] == [] and buckets["late"] == [], "the lists are one object"
    assert len({id(value) for value in buckets.values()}) == len(rules)


def test_empty_buckets_twice_gives_new_lists():
    one = task.empty_buckets(["a"])
    two = task.empty_buckets(["a"])
    one["a"].append(1)
    assert two["a"] == []


# --- 3. flag_bad_prices() -----------------------------------------------------------------------


def make_batch():
    """A small batch: one good order, two with a negative price, one already flagged."""
    return [
        {"order_id": "o1", "price": 120.0, "flags": []},
        {"order_id": "o2", "price": -5.0, "flags": []},
        {"order_id": "o3", "price": 7.0, "flags": ["late"]},
        {"order_id": "o4", "price": -0.5, "flags": ["late"]},
    ]


EXPECTED_FLAGS = [[], ["negative price"], ["late"], ["late", "negative price"]]


def test_flag_bad_prices_twice_on_one_batch_gives_the_right_flags_both_times():
    batch = make_batch()
    first = [o["flags"] for o in task.flag_bad_prices(batch)]
    assert first == EXPECTED_FLAGS
    second = [o["flags"] for o in task.flag_bad_prices(batch)]
    assert second == EXPECTED_FLAGS, "the second run found the flags of the first run"


def test_flag_bad_prices_leaves_the_raw_batch_as_it_was():
    batch = make_batch()
    before = copy.deepcopy(batch)  # a true snapshot to compare with
    flagged = task.flag_bad_prices(batch)
    assert batch == before, "the raw batch changed: the copy shares objects with it"
    assert flagged is not batch
    for new, old in zip(flagged, batch):
        assert new is not old, "an order dict of the result is the same object as in the batch"
        assert new["flags"] is not old["flags"], "a flags list is shared (a shallow copy)"


# --- 4. The two sorts ---------------------------------------------------------------------------


def compare_rides(a, b):
    """The rule written out: city A to Z first; for the same city, the higher fare first."""
    if a["city"] != b["city"]:
        return -1 if a["city"] < b["city"] else 1
    if a["fare"] != b["fare"]:
        return -1 if a["fare"] > b["fare"] else 1
    return 0  # a full tie: the stable sort keeps the order they came in


def compare_sellers(a, b):
    """The rule written out: state Z to A first; for the same state, the smaller revenue first."""
    if a["state"] != b["state"]:
        return -1 if a["state"] > b["state"] else 1
    if a["revenue"] != b["revenue"]:
        return -1 if a["revenue"] < b["revenue"] else 1
    return 0


def reference(rows, compare):
    """The slow, clearly right order: Python's stable sort with the comparison above."""
    return sorted(rows, key=functools.cmp_to_key(compare))


def ids(rows, field):
    """The ids of the rows, in order: what the tests compare."""
    return [r[field] for r in rows]


RIDES = [
    {"ride": "r1", "city": "Santos", "fare": 18.0},
    {"ride": "r2", "city": "Campinas", "fare": 30.0},
    {"ride": "r3", "city": "Santos", "fare": 42.5},
    {"ride": "r4", "city": "Campinas", "fare": 12.0},
    {"ride": "r5", "city": "Osasco", "fare": 30.0},
    {"ride": "r6", "city": "Santos", "fare": 18.0},  # the same city and fare as r1: a full tie
    {"ride": "r7", "city": "Campinas", "fare": 55.0},
    {"ride": "r8", "city": "Osasco", "fare": 21.0},
]

SELLERS = [
    {"seller": "s1", "state": "MG", "revenue": 900.0},
    {"seller": "s2", "state": "SP", "revenue": 300.0},
    {"seller": "s3", "state": "MG", "revenue": 100.0},
    {"seller": "s4", "state": "SP", "revenue": 50.0},
    {"seller": "s5", "state": "RJ", "revenue": 300.0},
    {"seller": "s6", "state": "SP", "revenue": 300.0},  # a full tie with s2
    {"seller": "s7", "state": "BA", "revenue": 10.0},
]


def test_sort_rides_hand_made_and_input_unchanged():
    rides = list(RIDES)  # a new list, so that RIDES itself can show any change
    result = task.sort_rides(rides)
    assert ids(result, "ride") == ["r7", "r2", "r4", "r5", "r8", "r3", "r1", "r6"]
    assert ids(rides, "ride") == ids(RIDES, "ride"), "the input list was sorted in place"


def test_sort_sellers_hand_made_and_input_unchanged():
    sellers = list(SELLERS)
    result = task.sort_sellers(sellers)
    assert ids(result, "seller") == ["s4", "s2", "s6", "s5", "s3", "s1", "s7"]
    assert ids(sellers, "seller") == ids(SELLERS, "seller"), "the input list was sorted in place"


def test_sorts_match_the_reference_on_random_lists():
    rng = random.Random(90)  # a seeded generator: the same random lists on every run
    for _ in range(300):
        n = rng.randint(0, 12)
        rides = [
            {"ride": f"r{i}", "city": rng.choice("ABC"), "fare": float(rng.randint(1, 4))}
            for i in range(n)
        ]
        sellers = [
            {
                "seller": f"s{i}",
                "state": rng.choice(["SP", "MG", "RJ"]),
                "revenue": rng.randint(1, 3),
            }
            for i in range(n)
        ]
        assert ids(task.sort_rides(rides), "ride") == ids(reference(rides, compare_rides), "ride")
        got = ids(task.sort_sellers(sellers), "seller")
        assert got == ids(reference(sellers, compare_sellers), "seller")
