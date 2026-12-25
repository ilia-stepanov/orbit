"""Drill: two numbers that add up. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/025-drill-two-numbers-that-add-up

Then run the whole file on Sam's made-up bank statement:

    uv run python gym/025-drill-two-numbers-that-add-up/task.py

What the file does:
    1. Two sum, the two ways you know from 'Drill: count things with Python': brute force (two
       loops) and one pass with a dictionary. Ready, no gap: they are the reference.
    2. MY_CASES: the test cases YOU write before any new code (gap 1). The tests check that your
       expected answers are right and that your cases catch six broken versions of two sum.
    3. Two sum on a sorted list with two pointers, without any extra memory (gap 2).
    4. 3Sum: all the different triples of numbers that add up to a target (gap 3).
    5. Variants that interviewers swap in: count the pairs (gap 4), the closest sum (ready), and
       a stream of numbers that arrive one at a time (ready).
    6. main() runs everything on a made-up list of 2,000 payments and two bank transfers.

Words used below:
    target        the sum we look for
    position      the place of a number in the list, counted from 0 (also called an index)
    brute force   trying every possibility, here every pair; slow, but clearly right, so it is
                  the reference that the fast versions are compared with
    dictionary    Python's table of key -> value pairs (a hash map): it finds a key in about the
                  same time, however many keys it holds
    Counter       a dictionary made for counting: a key that is not there counts as 0
    two pointers  two positions in a sorted list, one starting at each end, that move towards
                  each other; each step moves one of them, so a walk takes at most n steps
    edge case     an unusual input where code often breaks: an empty list, one number, the same
                  value twice, negative numbers, zero
    cent          the amounts are whole numbers of cents (31240 means R$ 312.40), because
                  numbers with a decimal point are not exact: in Python 0.1 + 0.2 == 0.3 is False
"""

import random
from collections import Counter

# --- 1. Two sum, the two ways you already know (ready: the reference) ---------------------------


def two_sum_brute(numbers: list[int], target: int) -> tuple[int, int] | None:
    """Brute force: try every pair of positions i < j. Time O(n²), extra memory O(1).

    In:  a list of whole numbers and the target.
    Out: (i, j) with i < j and numbers[i] + numbers[j] == target, or None if no pair exists.
    """
    for i in range(len(numbers)):
        for j in range(i + 1, len(numbers)):  # j starts after i: no pair twice, never i == j
            if numbers[i] + numbers[j] == target:
                return (i, j)
    return None


def two_sum(numbers: list[int], target: int) -> tuple[int, int] | None:
    """One pass with a dictionary of the numbers already seen. Time O(n), extra memory O(n).

    In and out: the same as two_sum_brute().
    """
    seen = {}  # number already passed -> its position
    for j, number in enumerate(numbers):  # enumerate gives the position j with each number
        partner = target - number
        if partner in seen:  # checked BEFORE storing: a number never pairs with itself
            return (seen[partner], j)
        seen[number] = j
    return None


# --- 2. Your test cases, written before any new code --------------------------------------------
# Each case is (numbers, target, has_pair): has_pair is True if some two DIFFERENT positions add
# up to target, False if none do. The tests check that has_pair is right for every case, and
# then run your cases against six broken versions of two sum (in test_task.py). Each broken
# version is wrong on one kind of edge case only; your cases must make every one of them fail.

MY_CASES: list[tuple[list[int], int, bool]] = [
    ([2, 7, 11, 15], 9, True),  # an example given: an ordinary pair, 2 + 7
    # YOUR CODE (6 or more lines): one case for each of these, written like the line above:
    #   an empty list; one number that would need itself (one 5, target 10); the same value
    #   twice ([5, 5], target 10); a pair with a negative number; a pair that uses the number
    #   at position 0 only together with the last number; a list with no pair at all.
]


# --- 3. Two sum on a sorted list: two pointers --------------------------------------------------


def two_sum_sorted(numbers: list[int], target: int) -> tuple[int, int] | None:
    """Two sum on a list that is already sorted from small to big. Extra memory O(1).

    In:  a sorted list of whole numbers and the target.
    Out: (i, j) with i < j and numbers[i] + numbers[j] == target, or None.
         Example: two_sum_sorted([1, 3, 4, 6, 9], 10) gives (0, 4): 1 + 9, found at once.
    """
    # YOUR CODE (9 lines): start with left, right = 0, len(numbers) - 1 (the positions of the
    #   smallest and the biggest number not yet ruled out). While left < right: add
    #   numbers[left] + numbers[right];
    #   equal to target -> return (left, right);
    #   smaller -> left += 1 (the smallest number is too small even with the biggest one);
    #   bigger -> right -= 1 (the biggest number is too big even with the smallest one).
    # No dictionary, no set and no sorting: the test measures the memory your code takes.
    return None


# --- 4. 3Sum -------------------------------------------------------------------------------------


def three_sum(numbers: list[int], target: int = 0) -> list[tuple[int, int, int]]:
    """All the different triples of numbers from the list that add up to target.

    In:  a list of whole numbers (any order, values may repeat) and the target (0 by default,
         as in the interview puzzle).
    Out: a list of triples (a, b, c) with a <= b <= c and a + b + c == target, each triple of
         VALUES only once, in sorted order. Each number of the list is used at most once in a
         triple. Example: three_sum([-1, 0, 1, 2, -1, -4]) gives [(-1, -1, 2), (-1, 0, 1)].
    """
    nums = sorted(numbers)  # a sorted copy: two pointers need order; the input stays as it was
    found = []
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue  # this first value was already tried: its triples are already in found
        # YOUR CODE (14 lines): the other two numbers must add up to need = target - nums[i]:
        #   a two sum on the rest of the list. Start with left, right = i + 1, len(nums) - 1 and
        #   walk the two pointers as in two_sum_sorted(). When nums[left] + nums[right] == need:
        #   found.append((nums[i], nums[left], nums[right])), move both pointers one step in,
        #   then keep moving left while nums[left] == nums[left - 1] (and left < right), so that
        #   the same pair of values is not found again.
    return found


# --- 5. Variants --------------------------------------------------------------------------------


def count_pairs(numbers: list[int], target: int) -> int:
    """How many pairs of positions i < j have numbers[i] + numbers[j] == target. Time O(n).

    In:  a list of whole numbers and the target.
    Out: the number of pairs. Example: count_pairs([5, 5, 5], 10) gives 3: (0, 1), (0, 2),
         (1, 2). Two loops would give the same answer in O(n²).
    """
    pairs = 0
    # YOUR CODE (4 lines): seen = Counter() (value -> how many times it appeared so far). For
    #   each number: every earlier copy of target - number makes one new pair, so add
    #   seen[target - number] to pairs; then count this number in seen.
    return pairs


def closest_pair_sum(numbers: list[int], target: int) -> int | None:
    """The sum of two numbers (different positions) that is closest to target. (Ready.)

    In:  a list of whole numbers and the target.
    Out: that sum; if two sums are equally close, the smaller one; None for fewer than two
         numbers. Example: closest_pair_sum([1, 4, 9, 12], 15) gives 16 (4 + 12), because no
         pair makes 15, 16 is 1 away, and 13 (1 + 12) and 13 (4 + 9) are 2 away.
    """
    if len(numbers) < 2:
        return None
    nums = sorted(numbers)
    left, right = 0, len(nums) - 1
    best = nums[left] + nums[right]
    while left < right:
        total = nums[left] + nums[right]
        # Compare (distance, sum): a smaller distance wins; for equal distances, the smaller sum.
        if (abs(total - target), total) < (abs(best - target), best):
            best = total
        if total == target:
            return total  # cannot get closer than 0
        if total < target:
            left += 1  # too small: only a bigger left number can bring it closer
        else:
            right -= 1  # too big: only a smaller right number can bring it closer
    return best


class PairStream:
    """Two sum on a stream: numbers arrive one at a time, and questions come in between. (Ready.)

    add(number) is O(1); has_pair(target) is O(u), where u is the number of DIFFERENT values
    seen so far. The other design keeps every pairwise sum in a set: has_pair becomes O(1), but
    add becomes O(u) and the memory O(u²). Ask which call happens more often before choosing.
    """

    def __init__(self) -> None:
        self.counts = Counter()  # value -> how many times it arrived

    def add(self, number: int) -> None:
        """Remember one more number."""
        self.counts[number] += 1

    def has_pair(self, target: int) -> bool:
        """True if two of the numbers that arrived (two different arrivals) add up to target."""
        for value, times in self.counts.items():
            partner = target - value
            # The partner must be there; if it is the same value, it must have arrived twice.
            if partner in self.counts and (partner != value or times >= 2):
                return True
        return False


# --- 6. Sam's bank statement ---------------------------------------------------------------------


def make_payments(n: int = 2000, seed: int = 25) -> list[int]:
    """n made-up payments in cents, between R$ 10.00 and R$ 600.00, the same on every run.

    seed is the start value of the random number generator: the same seed, the same list.
    """
    rng = random.Random(seed)
    return [rng.randrange(1_000, 60_001) for _ in range(n)]


def main() -> None:
    """Find which payments one bank transfer could cover, and how many candidates there are."""
    payments = make_payments()
    two = payments[17] + payments[1_204]  # a transfer that covers two payments of the list
    three = payments[3] + payments[640] + payments[1_999]  # and one that covers three
    print(f"{len(payments):,} payments, transfers of {two / 100:.2f} and {three / 100:.2f}")

    pair = two_sum(payments, two)
    print(f"two_sum (dictionary):      positions {pair}")
    order = sorted(range(len(payments)), key=lambda p: payments[p])  # positions, by amount
    by_amount = [payments[p] for p in order]
    found = two_sum_sorted(by_amount, two)
    if found is not None:  # translate positions in the sorted list back to the original list
        found = tuple(sorted((order[found[0]], order[found[1]])))
    print(f"two_sum_sorted (pointers): positions {found}")
    print(f"pairs that add up to {two / 100:.2f}: {count_pairs(payments, two)}")
    triples = three_sum(payments, three)
    print(f"different triples of amounts that add up to {three / 100:.2f}: {len(triples):,}")


if __name__ == "__main__":
    main()
