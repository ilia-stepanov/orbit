"""Tests for the drill "count things with Python". They say when your lines in task.py are right.

Run:  uv run pytest gym/018-drill-count-things-with-python

What the tests check:
    1. parse_line() (ready) cuts a line into the right fields.
    2. The three counts give the right numbers, on a few hand-made lines and on 5,000 random ones,
       compared with a count done here in the plainest way.
    3. Both top-k functions follow the rule (biggest first, equal counts by address), also when k
       is bigger than the number of addresses or 0; and the heap version does not call sorted().
    4. find_pair_with_sum() finds a right pair, returns None when there is none, never uses one
       position twice, and is fast on 20,000 numbers (two loops inside each other would take
       about 200 million steps there).

Words used below:
    pytest        the tool that finds the functions whose names start with test_ and runs them;
                  a test fails when one of its assert lines is false
    assert        "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    monkeypatch   a pytest helper that replaces a name for the length of one test only
"""

import random
import time
from collections import Counter

import task

# A line from the made-up log, and a helper that writes more lines like it.
LINE = (
    '10.37.201.18 - - [07/Dec/2026:00:01:06 +0000] "POST /v1/chat/completions HTTP/1.1" '
    "200 1762 318 353 19.799\n"
)


def make_line(ip: str, prompt: int = 300, answer: int = 100) -> str:
    """One log line from ip with the given numbers of tokens."""
    return (
        f'{ip} - - [07/Dec/2026:00:00:05 +0000] "POST /v1/chat/completions HTTP/1.1" '
        f"200 750 {prompt} {answer} 5.680\n"
    )


SMALL = [
    make_line("10.0.0.2", 0, 0),
    make_line("10.0.0.12", 250, 50),
    make_line("10.0.0.2", 0, 0),
    make_line("10.37.201.18", 300, 400),
    make_line("10.0.0.2", 0, 0),
    make_line("10.0.0.12", 260, 40),
]


def random_lines(n: int = 5000, seed: int = 1) -> list[str]:
    """n lines from a few hundred random addresses, some much busier than others."""
    rng = random.Random(seed)
    addresses = [
        f"10.{rng.randrange(256)}.{rng.randrange(256)}.{rng.randrange(256)}" for _ in range(300)
    ]
    weights = [1 / (rank + 1) for rank in range(len(addresses))]  # the first is the busiest
    picked = rng.choices(addresses, weights=weights, k=n)
    return [make_line(ip, rng.randrange(1000), rng.randrange(500)) for ip in picked]


def plain_top_k(counts: dict, k: int) -> list:
    """The top k by the rule, done the slow and obvious way, to compare with."""
    pairs = list(counts.items())
    pairs.sort(key=lambda pair: pair[0])  # first by address...
    pairs.sort(key=lambda pair: pair[1], reverse=True)  # ...then by count; sort keeps ties' order
    return pairs[:k]


# --- 1. parse_line ------------------------------------------------------------------------------


def test_parse_line():
    r = task.parse_line(LINE)
    assert r == ("10.37.201.18", "POST", "/v1/chat/completions", 200, 318, 353, 19.799)


# --- 2. Counting --------------------------------------------------------------------------------


def test_count_requests_per_ip_small():
    assert task.count_requests_per_ip(SMALL) == {"10.0.0.2": 3, "10.0.0.12": 2, "10.37.201.18": 1}


def test_count_requests_per_ip_empty():
    assert task.count_requests_per_ip([]) == {}


def test_count_requests_per_ip_random():
    lines = random_lines()
    expected = {}
    for line in lines:
        ip = line.split()[0]
        expected[ip] = expected.get(ip, 0) + 1
    assert task.count_requests_per_ip(lines) == expected
    assert sum(task.count_requests_per_ip(lines).values()) == 5000


def test_count_with_counter():
    lines = random_lines()
    result = task.count_with_counter(lines)
    assert isinstance(result, Counter), "count_with_counter() must return a Counter"
    assert result == task.count_requests_per_ip(lines)
    assert sum(result.values()) == 5000


def test_count_works_on_an_open_file(tmp_path):
    # An open file gives its lines one by one, like a list: the counts must be the same.
    path = tmp_path / "access.log"
    path.write_text("".join(SMALL))
    with open(path) as log_file:
        assert task.count_requests_per_ip(log_file) == {
            "10.0.0.2": 3,
            "10.0.0.12": 2,
            "10.37.201.18": 1,
        }


def test_tokens_per_ip():
    assert task.tokens_per_ip(SMALL) == {"10.0.0.2": 0, "10.0.0.12": 600, "10.37.201.18": 700}


def test_tokens_per_ip_random():
    lines = random_lines()
    expected = {}
    for line in lines:
        parts = line.split()
        expected[parts[0]] = expected.get(parts[0], 0) + int(parts[10]) + int(parts[11])
    assert task.tokens_per_ip(lines) == expected


# --- 3. Top k -----------------------------------------------------------------------------------

TIES = {"10.0.0.9": 5, "10.0.0.10": 7, "10.0.0.11": 5, "10.0.0.2": 5, "10.0.0.3": 1}


def test_top_k_by_sorting_with_ties():
    # 7 first; then the three 5s by address as text: "10.0.0.11" < "10.0.0.2" < "10.0.0.9"
    assert task.top_k_by_sorting(TIES, 3) == [("10.0.0.10", 7), ("10.0.0.11", 5), ("10.0.0.2", 5)]


def test_top_k_by_sorting_k_too_big_or_zero():
    assert task.top_k_by_sorting(TIES, 99) == plain_top_k(TIES, 99)
    assert len(task.top_k_by_sorting(TIES, 99)) == 5
    assert task.top_k_by_sorting(TIES, 0) == []


def test_top_k_with_heap_same_as_sorting():
    counts = Counter(line.split()[0] for line in random_lines(20_000, seed=2))
    for k in (1, 3, 10, 50):
        assert task.top_k_with_heap(counts, k) == plain_top_k(counts, k)
    assert task.top_k_with_heap(TIES, 3) == [("10.0.0.10", 7), ("10.0.0.11", 5), ("10.0.0.2", 5)]
    assert task.top_k_with_heap(TIES, 0) == []


def test_top_k_with_heap_does_not_sort_everything(monkeypatch):
    def no_sorting(*args, **kwargs):
        raise AssertionError("top_k_with_heap() must not sort all pairs: use heapq")

    # Inside task.py, the name sorted now means no_sorting (only during this test).
    monkeypatch.setattr(task, "sorted", no_sorting, raising=False)
    counts = Counter(line.split()[0] for line in random_lines())
    assert task.top_k_with_heap(counts, 10) == plain_top_k(counts, 10)


# --- 4. Two sum ---------------------------------------------------------------------------------


def check_pair(numbers, target, pair):
    """assert that pair is a right answer for numbers and target."""
    assert pair is not None, "a pair exists, but the function returned None"
    i, j = pair
    assert 0 <= i < j < len(numbers), f"need two different positions with i < j, got {pair}"
    assert numbers[i] + numbers[j] == target


def test_find_pair_example():
    assert task.find_pair_with_sum([300, 120, 500, 380], 500) == (1, 3)


def test_find_pair_various():
    check_pair([2, 7, 11, 15], 9, task.find_pair_with_sum([2, 7, 11, 15], 9))
    check_pair([5, 5], 10, task.find_pair_with_sum([5, 5], 10))  # the same value twice
    check_pair([-3, 4, 3, 90], 0, task.find_pair_with_sum([-3, 4, 3, 90], 0))  # negatives


def test_find_pair_none():
    assert task.find_pair_with_sum([], 10) is None
    assert task.find_pair_with_sum([5], 10) is None  # one 5 cannot be used twice
    assert task.find_pair_with_sum([1, 2, 3], 100) is None


def test_find_pair_is_fast():
    # 20,000 odd numbers never add up to an odd target such as 99,999: every number is checked.
    # Two loops inside each other would try about 200 million pairs (many seconds in Python);
    # the dictionary version looks at each number once (a few milliseconds).
    numbers = list(range(1, 40_000, 2))
    start = time.perf_counter()
    assert task.find_pair_with_sum(numbers, 6) == (0, 2)  # 1 + 5: found at the third number
    assert task.find_pair_with_sum(numbers, 99_999) is None
    assert time.perf_counter() - start < 1.0, "too slow: use a dictionary, not two loops"
