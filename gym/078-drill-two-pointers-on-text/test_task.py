"""Tests for the drill "two pointers on text". They say when your lines in task.py are right.

Run:  uv run pytest gym/078-drill-two-pointers-on-text

What the tests check:
    1. Your test cases (MY_CASES): every expected answer is right, there are at least seven
       cases, and they catch each of the five wrong answers in task.py.
    2. is_palindrome(): hand-made texts, 3,000 random short texts compared with a slow and clearly
       right version, almost no extra memory on a long text, and an early exit (it stops reading
       at the first pair that differs).
    3. palindrome_after_one_delete(): the same answers as the brute force on hand-made texts and
       on 5,000 random short texts, almost no extra memory, and fast on 200,000 characters.
    4. abbreviation_fits(): hand-made pairs, and every abbreviation of 400 random short words
       compared with the list of ALL valid abbreviations of the word, made by brute force.

Words used below:
    pytest       the tool that finds the functions whose names start with test_ and runs them;
                 a test fails when one of its assert lines is false
    assert       "this must be true": assert 2 + 2 == 4 passes, assert 2 + 2 == 5 fails
    brute force  trying every possibility; slow but clearly right, so it is the reference here
    tracemalloc  Python's own tool that counts the memory Python's objects take
"""

import random
import time
import tracemalloc

import task

# --- Helpers ---------------------------------------------------------------------------------------


def slow_is_palindrome(text):
    """The clearly right version: keep the letters and digits in small letters, compare reversed."""
    kept = [ch.lower() for ch in text if ch.isalnum()]
    return kept == kept[::-1]


def peak_bytes(work):
    """Run work() once and return the peak memory of the new Python objects it made, in bytes."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()  # (now, the highest point during the call)
    tracemalloc.stop()
    return peak


class CountingText(str):
    """A str that counts how many times a character is read with text[i]. Used to check early exit."""

    def __new__(cls, value):
        obj = super().__new__(cls, value)
        obj.reads = 0
        return obj

    def __getitem__(self, position):
        self.reads += 1
        return str.__getitem__(self, position)


def all_abbreviations(word):
    """Every valid abbreviation of word, by brute force: each run of letters is kept or replaced
    by its length, and two numbers never stand side by side (they would read as one number)."""
    results = set()

    def build(i, so_far, last_was_number):
        if i == len(word):
            results.add(so_far)
            return
        build(i + 1, so_far + word[i], False)  # keep the letter at position i
        if not last_was_number:
            for run in range(1, len(word) - i + 1):  # replace the next `run` letters by a number
                build(i + run, so_far + str(run), True)

    build(0, "", False)
    return results


# --- 1. Your test cases ----------------------------------------------------------------------------


def catches(wrong, cases):
    """True if at least one case gets a wrong result from `wrong`, or makes it crash."""
    for text, expected in cases:
        try:
            if wrong(text) != expected:
                return True
        except (IndexError, KeyError, TypeError, ValueError):  # a crash is a failed test too
            return True
    return False


def test_my_cases_expected_answers_are_right():
    assert len(task.MY_CASES) >= 7, "write at least six cases of your own below the example"
    for text, expected in task.MY_CASES:
        right = task.palindrome_after_one_delete_brute(text)
        assert expected == right, f"case {text!r}: expected should be {right}"
    flags = {expected for _, expected in task.MY_CASES}
    assert flags == {True, False}, "write cases that are True and cases that are False"


def test_my_cases_catch_every_wrong_answer():
    missed = [kind for wrong, kind in task.WRONG_ANSWERS if not catches(wrong, task.MY_CASES)]
    assert not missed, "your cases do not catch the answers that break on: " + "; ".join(missed)


# --- 2. is_palindrome ------------------------------------------------------------------------------


def test_is_palindrome_examples():
    assert task.is_palindrome("A man, a plan, a canal: Panama")
    assert not task.is_palindrome("race a car")
    assert task.is_palindrome("No 'x' in Nixon")
    assert not task.is_palindrome("0P")  # digits count: "0p" is not a palindrome
    assert task.is_palindrome("")
    assert task.is_palindrome(" ")  # nothing but a space: no letters to compare
    assert task.is_palindrome(".,!")
    assert task.is_palindrome("a")
    assert task.is_palindrome("Ab,BA")


def test_is_palindrome_random():
    rng = random.Random(78)
    for _ in range(3000):
        text = "".join(rng.choice("aAbB1 ,.") for _ in range(rng.randrange(0, 12)))
        assert task.is_palindrome(text) == slow_is_palindrome(text), f"is_palindrome({text!r})"


def test_is_palindrome_uses_almost_no_memory():
    # 400,000 characters. A cleaned copy, text.lower() or text[::-1] would take 400 kB or more;
    # two pointers take a few bytes.
    text = "Ab, " * 50_000 + " ,bA" * 50_000
    peak = peak_bytes(lambda: task.is_palindrome(text))
    assert peak < 100_000, f"used {peak:,} bytes: no copy of the text, only two positions"


def test_is_palindrome_exits_early():
    # The first and the last letter differ, so the answer is known after one comparison.
    text = CountingText("x" + "a" * 100_000 + "y")
    assert task.is_palindrome(text) is False
    assert text.reads <= 10, (
        f"read {text.reads:,} characters: return at the first pair that differs"
    )


# --- 3. palindrome_after_one_delete ----------------------------------------------------------------


def test_one_delete_examples():
    assert task.palindrome_after_one_delete("abca")
    assert not task.palindrome_after_one_delete("abc")
    assert task.palindrome_after_one_delete("")
    assert task.palindrome_after_one_delete("a")
    assert task.palindrome_after_one_delete("ab")
    assert task.palindrome_after_one_delete("aab")
    assert task.palindrome_after_one_delete("abb")
    assert task.palindrome_after_one_delete("abbab")
    assert task.palindrome_after_one_delete("racecar")
    assert not task.palindrome_after_one_delete("abcdba" + "x")


def test_one_delete_random():
    rng = random.Random(1)
    for _ in range(5000):
        text = "".join(rng.choice("abc") for _ in range(rng.randrange(0, 11)))
        expected = task.palindrome_after_one_delete_brute(text)
        assert task.palindrome_after_one_delete(text) == expected, f"text {text!r}"


def test_one_delete_uses_almost_no_memory():
    # A palindrome of 200,001 characters with one extra "z" near the end. A slice such as
    # text[left + 1 : right + 1] would copy about 200 kB; moving two positions takes a few bytes.
    half = "ab" * 50_000
    text = half + "c" + half[::-1][:-3] + "z" + half[::-1][-3:]
    assert task.palindrome_after_one_delete(text)
    peak = peak_bytes(lambda: task.palindrome_after_one_delete(text))
    assert peak < 100_000, f"used {peak:,} bytes: move positions instead of cutting slices"


def test_one_delete_is_fast():
    # The first mismatch is in the middle (b and d), and no deletion helps. Brute force would
    # build and reverse 200,003 strings of 200,002 characters; the greedy check walks to the
    # middle once and then compares two pairs.
    text = "a" * 100_000 + "bcd" + "a" * 100_000
    start = time.perf_counter()
    assert task.palindrome_after_one_delete(text) is False
    seconds = time.perf_counter() - start
    assert seconds < 2.0, f"took {seconds:.1f} s: at the first mismatch, try the two sides once"


# --- 4. abbreviation_fits --------------------------------------------------------------------------


def test_abbreviation_examples():
    assert task.abbreviation_fits("internationalization", "i18n")
    assert task.abbreviation_fits("internationalization", "i12iz4n")
    assert task.abbreviation_fits("computers_accessories", "c19s")
    assert task.abbreviation_fits("internationalization", "20")
    assert task.abbreviation_fits("apple", "apple")
    assert not task.abbreviation_fits("apple", "a2e")  # 'a', 2 letters, then 'l' is not 'e'
    assert not task.abbreviation_fits("word", "w0rd")  # a run of zero letters
    assert not task.abbreviation_fits("substitution", "s010n")  # a number with a leading zero
    assert not task.abbreviation_fits("hi", "3")  # jumps past the end of the word
    assert not task.abbreviation_fits("hi", "1")  # stops before the end of the word
    assert not task.abbreviation_fits("hi", "hi1")  # the abbreviation is longer than the word
    assert not task.abbreviation_fits("a", "")
    assert task.abbreviation_fits("", "")
    assert not task.abbreviation_fits("a", "99999999999999999999")


def test_abbreviation_multi_digit_numbers():
    word = "a" + "b" * 123 + "c"
    assert task.abbreviation_fits(word, "a123c")
    assert not task.abbreviation_fits(word, "a1c")  # reading only the first digit
    assert not task.abbreviation_fits(word, "a6c")  # adding the digits up: 1 + 2 + 3


def test_abbreviation_against_all_abbreviations():
    rng = random.Random(408)
    for _ in range(400):
        word = "".join(rng.choice("ab") for _ in range(rng.randrange(0, 7)))
        valid = all_abbreviations(word)
        for abbr in valid:
            assert task.abbreviation_fits(word, abbr), f"({word!r}, {abbr!r}) should fit"
        # Some that must NOT fit: a wrong letter, a leading zero, a wrong length.
        for abbr in [word + "a", "0" + word, word[:-1] + "2", "1" + word, "01" + word[1:]]:
            expected = abbr in valid
            assert task.abbreviation_fits(word, abbr) == expected, f"({word!r}, {abbr!r})"
        for _ in range(10):  # and random texts of letters and digits
            abbr = "".join(rng.choice("ab0123") for _ in range(rng.randrange(0, 6)))
            expected = abbr in valid
            assert task.abbreviation_fits(word, abbr) == expected, f"({word!r}, {abbr!r})"
