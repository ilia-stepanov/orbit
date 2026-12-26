"""Tests for the drill "running totals". They say when your lines in task.py are right.

Run:  uv run pytest gym/052-drill-running-totals

What the tests check:
    1. prefix_sums(): hand-made lists, and 500 random lists against itertools.accumulate (Python's
       own running total); range_sum() on top of it.
    2. count_subarrays_k(): hand-made lists with negative numbers and zeros, the same answers as
       brute force on 2,000 random small lists, and fast enough on 200,000 numbers (brute force
       would check 20 billion stretches there). Also: the ready sliding window is right on
       positive numbers and wrong on a list with a negative number.
    3. product_except_self(): hand-made lists with zeros, the same answers as brute force on 500
       random lists, no division anywhere in your code, and fast enough on 200,000 numbers.
    4. scan_sums(): the same sums as np.cumsum at many lengths, in log2(n) rounds rounded up;
       matrix_prefix_products(): the same products as multiplying one by one.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference here
    ast          Python's own module that reads code as a tree of its parts; the test uses it to
                 find any division sign in your function
"""

import ast
import inspect
import itertools
import math
import random
import textwrap
import time

import numpy as np
import task

# --- 1. Prefix sums ------------------------------------------------------------------------------


def test_prefix_sums_by_hand():
    assert task.prefix_sums([3, 4, 7]) == [0, 3, 7, 14]
    assert task.prefix_sums([]) == [0], "the sum of no numbers is 0: the answer for [] is [0]"
    assert task.prefix_sums([5]) == [0, 5]
    assert task.prefix_sums([2, -2, 0, -1]) == [0, 2, 0, 0, -1]


def test_prefix_sums_random_against_accumulate():
    rng = random.Random(1)
    for _ in range(500):
        numbers = [rng.randint(-9, 9) for _ in range(rng.randint(0, 30))]
        expected = [0, *itertools.accumulate(numbers)]  # Python's own running total
        assert task.prefix_sums(numbers) == expected, f"numbers={numbers}"


def test_range_sum_on_your_prefix_sums():
    numbers = [3, 4, 7, 2, -3, 1]
    sums = task.prefix_sums(numbers)
    for i in range(len(numbers) + 1):
        for j in range(i, len(numbers) + 1):
            assert task.range_sum(sums, i, j) == sum(numbers[i:j]), f"stretch {i}..{j}"


# --- 2. Count the stretches whose sum is k --------------------------------------------------------


def test_count_by_hand():
    cases = [
        ([1, 1, 1], 2, 2),  # [1, 1] twice
        ([1, 2, 3], 3, 2),  # [1, 2] and [3]
        ([3, 4, 7, 2, -3, 1, 4, 2], 7, 4),  # [3, 4], [7], [7, 2, -3, 1], [1, 4, 2]
        ([1, -1, 1], 1, 3),  # [1], [1], [1, -1, 1]: the sliding window finds only 2
        ([0, 0, 0], 0, 6),  # every one of the 6 stretches adds up to 0
        ([], 5, 0),  # no numbers, no stretches
        ([5], 5, 1),  # the whole list
        ([-2, -3, 5], 0, 1),  # the whole list again, with negative numbers
    ]
    for numbers, k, expected in cases:
        got = task.count_subarrays_k(numbers, k)
        assert got == expected, f"numbers={numbers}, k={k}: expected {expected}, got {got}"


def test_count_random_against_brute_force():
    rng = random.Random(2)
    for _ in range(2000):
        numbers = [rng.randint(-3, 3) for _ in range(rng.randint(0, 25))]
        k = rng.randint(-4, 4)
        expected = task.count_subarrays_brute(numbers, k)
        got = task.count_subarrays_k(numbers, k)
        assert got == expected, f"numbers={numbers}, k={k}: expected {expected}, got {got}"


def test_count_is_fast_on_200_000_numbers():
    numbers = task.make_zone_changes(200_000, seed=7)
    start = time.perf_counter()
    task.count_subarrays_k(numbers, 10)
    seconds = time.perf_counter() - start
    assert seconds < 1.0, f"took {seconds:.2f} s: one pass with a hash map takes about 0.05 s"


def test_window_is_right_only_for_positive_numbers():
    rng = random.Random(3)
    for _ in range(500):
        numbers = [rng.randint(1, 5) for _ in range(rng.randint(0, 25))]
        k = rng.randint(1, 12)
        assert task.count_subarrays_window(numbers, k) == task.count_subarrays_brute(numbers, k)
    # One negative number, and the window misses a stretch:
    assert task.count_subarrays_window([1, -1, 1], 1) == 2
    assert task.count_subarrays_brute([1, -1, 1], 1) == 3


# --- 3. The product of all numbers except the current one ---------------------------------------


def test_product_by_hand():
    assert task.product_except_self([1, 2, 3, 4]) == [24, 12, 8, 6]
    assert task.product_except_self([0, 1, 2]) == [2, 0, 0], "one zero: only its place is not 0"
    assert task.product_except_self([0, 3, 0]) == [0, 0, 0], "two zeros: every product is 0"
    assert task.product_except_self([-1, 2, -3]) == [-6, 3, -2]
    assert task.product_except_self([5, 7]) == [7, 5]
    assert task.product_except_self([5]) == [1], "the product of no numbers is 1"
    assert task.product_except_self([]) == []


def test_product_random_against_brute_force():
    rng = random.Random(4)
    for _ in range(500):
        numbers = [rng.randint(-3, 3) for _ in range(rng.randint(0, 12))]
        expected = task.product_except_self_brute(numbers)
        assert task.product_except_self(numbers) == expected, f"numbers={numbers}"


def test_product_uses_no_division():
    source = textwrap.dedent(inspect.getsource(task.product_except_self))
    divisions = [
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, (ast.BinOp, ast.AugAssign))
        and isinstance(node.op, (ast.Div, ast.FloorDiv))
    ]
    assert not divisions, "the task forbids division: use a product from the left and the right"


def test_product_is_fast_on_200_000_numbers():
    rng = random.Random(5)
    numbers = [rng.choice([-1, 1]) for _ in range(200_000)]  # products stay -1 or 1
    start = time.perf_counter()
    task.product_except_self(numbers)
    seconds = time.perf_counter() - start
    assert seconds < 1.0, f"took {seconds:.2f} s: two passes take about 0.03 s"


# --- 4. A parallel scan --------------------------------------------------------------------------


def test_scan_sums_by_hand():
    sums, rounds = task.scan_sums(np.arange(1, 9))
    assert sums.tolist() == [1, 3, 6, 10, 15, 21, 28, 36]
    assert rounds == 3, "8 numbers need 3 rounds: steps 1, 2 and 4"


def test_scan_sums_against_cumsum():
    rng = np.random.default_rng(6)
    for n in [0, 1, 2, 3, 5, 8, 13, 100, 1000, 1025]:
        values = rng.integers(-50, 50, size=n)
        before = values.copy()
        sums, rounds = task.scan_sums(values)
        np.testing.assert_array_equal(sums, np.cumsum(values), err_msg=f"n={n}")
        expected_rounds = math.ceil(math.log2(n)) if n > 1 else 0
        assert rounds == expected_rounds, f"n={n}: {rounds} rounds, expected {expected_rounds}"
        np.testing.assert_array_equal(values, before, err_msg="the input must stay as it was")


def test_matrix_prefix_products():
    rng = np.random.default_rng(7)
    matrices = rng.integers(-2, 3, size=(13, 3, 3))
    products, rounds = task.matrix_prefix_products(matrices)
    running = np.eye(3, dtype=matrices.dtype)
    for i, m in enumerate(matrices):
        running = running @ m  # one by one, from the left
        np.testing.assert_array_equal(products[i], running, err_msg=f"product {i}")
    assert rounds == 4  # 13 matrices: steps 1, 2, 4, 8


def test_matrix_prefix_products_of_fibonacci():
    # [[1, 1], [1, 0]] to the power n holds the Fibonacci numbers F(n+1), F(n), F(n-1).
    fib = np.array([[1, 1], [1, 0]])
    products, _ = task.matrix_prefix_products(np.stack([fib] * 10))
    assert [int(p[0, 1]) for p in products] == [1, 1, 2, 3, 5, 8, 13, 21, 34, 55]
