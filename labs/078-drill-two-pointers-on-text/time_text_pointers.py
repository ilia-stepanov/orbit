"""Time the text puzzles of the drill "two pointers on text", and measure their memory.

Run (from the project folder, ~/orbit):

    uv run python labs/078-drill-two-pointers-on-text/time_text_pointers.py

It takes about half a minute, prints three parts, needs no database and no graphics card, and
changes nothing. It does not use your task.py from gym/: it has its own finished versions, so it
works before you fill your gaps.

What the script does:
    1. "Is this text a palindrome, ignoring capital letters and signs?" on a text of 1,000,000
       characters, two ways: two pointers that skip the signs, and a cleaned copy (keep the
       letters in small letters, then compare with its reverse). Time and peak memory, once on a
       text that IS a palindrome (both must read everything) and once on a text whose last letter
       is wrong (two pointers can stop at once; the copy is built anyway).
    2. "Is it a palindrome after deleting at most one character?" on texts where no deletion
       helps, from 1,000 to 16,000 characters: brute force (try deleting each position) against
       the greedy check with two pointers; then the greedy check on 1,000,000 characters, with
       positions and with slices, time and memory.
    3. "Does the abbreviation fit the word?" on a word of 1,000,000 letters, with a short
       abbreviation ("a999998z", 8 characters) and with the whole word as its own abbreviation
       (1,000,000 characters): the time depends on the length of the abbreviation.
    Every time is the median of several runs (other programs share this server).

Words used below:
    median        the middle value after sorting: of 3, 9 and 4 ms it is 4 ms, so one slow run,
                  caused by another program, does not move it
    ms, µs        millisecond (a thousandth of a second), microsecond (a millionth)
    palindrome    a text that reads the same both ways: "level"
    two pointers  two positions in the text, one starting at each end, moving towards each other
    slice         text[a:b], a new string with a copy of the characters from position a up to b
    brute force   trying every possibility, here every position to delete
    tracemalloc   Python's own tool that counts the memory Python's objects take
"""

import statistics
import time
import tracemalloc


def median_ms(work, runs: int) -> float:
    """Run work() `runs` times and return the median time in milliseconds."""
    times = []
    for _ in range(runs):
        start = time.perf_counter()  # perf_counter: the most precise stopwatch Python has
        work()
        times.append((time.perf_counter() - start) * 1000)
    return statistics.median(times)


def peak_bytes(work) -> int:
    """Run work() once and return the peak memory of the new Python objects it made, in bytes."""
    tracemalloc.start()
    work()
    _, peak = tracemalloc.get_traced_memory()  # (now, the highest point during the call)
    tracemalloc.stop()
    return peak


def size(n_bytes: int) -> str:
    """Write a number of bytes in a readable way: 96 bytes, 12.3 kB, 4.5 MB (1 kB = 1,000 bytes)."""
    if n_bytes < 1_000:
        return f"{n_bytes} bytes"
    if n_bytes < 1_000_000:
        return f"{n_bytes / 1_000:.1f} kB"
    return f"{n_bytes / 1_000_000:.1f} MB"


# --- The finished versions ---------------------------------------------------------------------


def palindrome_pointers(text):
    """Two pointers that skip what is not a letter or digit. O(n) time, O(1) extra memory."""
    left, right = 0, len(text) - 1
    while left < right:
        if not text[left].isalnum():
            left += 1
        elif not text[right].isalnum():
            right -= 1
        elif text[left].lower() != text[right].lower():
            return False  # early exit
        else:
            left += 1
            right -= 1
    return True


def palindrome_copy(text):
    """A cleaned copy compared with its reverse. O(n) time, O(n) extra memory, no early exit."""
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum())
    return cleaned == cleaned[::-1]  # [::-1] is the string backwards


def between(text, left, right):
    """True if text[left..right] (both included) reads the same both ways, moving positions."""
    while left < right:
        if text[left] != text[right]:
            return False
        left += 1
        right -= 1
    return True


def one_delete_greedy(text):
    """Greedy: walk in; at the first mismatch, try deleting the left or the right one. O(n), O(1)."""
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            return between(text, left + 1, right) or between(text, left, right - 1)
        left += 1
        right -= 1
    return True


def one_delete_greedy_slices(text):
    """The same greedy check, written with slices: O(n) time, but O(n) extra memory for the copies."""
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            skip_left = text[left + 1 : right + 1]  # a copy of up to n characters
            skip_right = text[left:right]
            return skip_left == skip_left[::-1] or skip_right == skip_right[::-1]
        left += 1
        right -= 1
    return True


def one_delete_brute(text):
    """Brute force: try deleting each position, build the shorter text, compare. O(n²) time."""
    if text == text[::-1]:
        return True
    for k in range(len(text)):
        shorter = text[:k] + text[k + 1 :]  # a new string without position k: O(n)
        if shorter == shorter[::-1]:
            return True
    return False


def abbreviation_fits(word, abbr):
    """Walk the word and the abbreviation side by side. O(m) time for m characters of abbr."""
    i, j = 0, 0
    while i < len(word) and j < len(abbr):
        if abbr[j].isdigit():
            if abbr[j] == "0":
                return False
            number = 0
            while j < len(abbr) and abbr[j].isdigit():
                number = number * 10 + int(abbr[j])
                j += 1
            i += number  # one jump, however long the run of letters is
        elif word[i] != abbr[j]:
            return False
        else:
            i += 1
            j += 1
    return i == len(word) and j == len(abbr)


# --- The three parts ---------------------------------------------------------------------------


def part_1() -> None:
    """is_palindrome on 1,000,000 characters: pointers against a cleaned copy."""
    # "Ab, " backwards is " ,bA": the text below reads the same both ways, ignoring case and signs.
    yes = "Ab, " * 125_000 + " ,bA" * 125_000  # 1,000,000 characters, a palindrome
    no = yes[:-1] + "x"  # the same text with a wrong last character
    assert palindrome_pointers(yes) and palindrome_copy(yes)
    assert not palindrome_pointers(no) and not palindrome_copy(no)
    print("1. Is it a palindrome? 1,000,000 characters (median of 5 runs)")
    print(f"   {'':34}{'time':>11}{'peak memory':>14}")
    for name, work in [
        ("two pointers, a palindrome", lambda: palindrome_pointers(yes)),
        ("cleaned copy, a palindrome", lambda: palindrome_copy(yes)),
        ("two pointers, last letter wrong", lambda: palindrome_pointers(no)),
        ("cleaned copy, last letter wrong", lambda: palindrome_copy(no)),
    ]:
        print(f"   {name:34}{median_ms(work, 5):>8.3f} ms{size(peak_bytes(work)):>14}")


def part_2() -> None:
    """A palindrome after one deletion: brute force against greedy, then greedy at 1,000,000."""
    print("\n2. A palindrome after deleting at most one character, no deletion helps")
    print("   (the first mismatch is in the middle; median of 5 runs, brute force of 3)")
    print(f"   {'n':>9}{'brute force':>14}{'greedy':>12}")
    for half in [500, 1_000, 2_000, 4_000, 8_000]:
        text = "a" * half + "bcd" + "a" * (half - 3)  # 2 × half characters
        assert not one_delete_brute(text) and not one_delete_greedy(text)
        # text=text fixes the current text inside each small function (a lambda), so that it
        # does not change when the loop moves on.
        brute = median_ms(lambda text=text: one_delete_brute(text), 3)
        greedy = median_ms(lambda text=text: one_delete_greedy(text), 5)
        print(f"   {len(text):>9,}{brute:>11.2f} ms{greedy:>9.2f} ms")

    # About 1,000,000 characters, a palindrome after deleting the "z" 4th from the end: the first
    # mismatch comes after 3 steps, deleting the left character fails within a few steps, and
    # deleting the right one (the "z") is then checked over almost all n characters.
    half = "ab" * 250_000
    back = half[::-1]
    text = half + "c" + back[:-3] + "z" + back[-3:]
    assert one_delete_greedy(text) and one_delete_greedy_slices(text)
    print(f"   greedy on {len(text):,} characters (median of 5 runs):")
    for name, work in [
        ("with positions", lambda: one_delete_greedy(text)),
        ("with slices", lambda: one_delete_greedy_slices(text)),
    ]:
        print(f"     {name:16}{median_ms(work, 5):>9.1f} ms{size(peak_bytes(work)):>14}")


def part_3() -> None:
    """The abbreviation check: its time follows the abbreviation, not the word."""
    word = "a" + "b" * 999_998 + "z"  # 1,000,000 letters
    print("\n3. Does the abbreviation fit? A word of 1,000,000 letters (median of 7 runs)")
    for name, abbr in [("'a999998z' (8 characters)", "a999998z"), ("the whole word", word)]:
        assert abbreviation_fits(word, abbr)
        work = lambda abbr=abbr: abbreviation_fits(word, abbr)  # abbr=abbr: see part 2
        print(f"   {name:28}{median_ms(work, 7):>10.4f} ms{size(peak_bytes(work)):>14}")


def main() -> None:
    """Run the three parts one after another."""
    part_1()
    part_2()
    part_3()


if __name__ == "__main__":
    main()
