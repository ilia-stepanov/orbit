"""Drill: two pointers on text. Fill the four gaps marked "# YOUR CODE".

Check your lines (from the project folder, ~/orbit):

    uv run pytest gym/078-drill-two-pointers-on-text

Then run the whole file, to see Kenji's interview cases and the classic wrong answers:

    uv run python gym/078-drill-two-pointers-on-text/task.py

What the file does:
    1. A palindrome check that ignores capital letters and everything that is not a letter or a
       digit, walking two pointers from both ends of the text (gap 2).
    2. "Can the text become a palindrome if you delete at most one character?": the slow and
       clearly right way (ready: the reference), five classic wrong answers that candidates give
       (ready), YOUR test cases that must catch all five (gap 1), and the right greedy check (gap 3).
    3. "Does an abbreviation such as i18n fit a word such as internationalization?", walking
       through the two texts side by side (gap 4).
    4. main() runs everything on the cases of Kenji's coding round.

Words used below:
    string        a piece of text; Python's type for it is str. text[i] is the character at
                  position i, counted from 0; text[-1] is the last one
    character     one letter, digit, space or sign of a text
    palindrome    a text that reads the same from left to right and from right to left: "level"
    pointer       a variable that holds a position in a text (or a list)
    two pointers  two positions that move through the text: here one starts at each end and they
                  move towards each other, or one walks through each of two texts
    greedy        deciding at each step with what you see now, without trying every possibility
    early exit    returning as soon as the answer is known, without reading the rest
    abbreviation  a short form of a word in which runs of letters are replaced by how many letters
                  they were: "i18n" is "i", then 18 letters, then "n"
    brute force   trying every possibility; slow, but clearly right, so it is the reference
"""

# --- 1. Is it a palindrome? -----------------------------------------------------------------------


def is_palindrome(text: str) -> bool:
    """True if the letters and digits of text read the same both ways, ignoring capital letters.

    Spaces, commas and other signs are skipped. Time O(n), extra memory O(1): no cleaned copy.
    In:  any text, for example "A man, a plan, a canal: Panama".
    Out: True or False. Examples: "A man, a plan, a canal: Panama" -> True ("amanaplanacanalpanama"
         reads the same both ways); "race a car" -> False; "" -> True (nothing to compare).
    """
    # YOUR CODE (gap 2, about 11 lines): start with left, right = 0, len(text) - 1. While
    #   left < right, do ONE of these per step:
    #   text[left] is not a letter or digit (ch.isalnum() is False) -> left += 1 (skip it);
    #   text[right] is not a letter or digit -> right -= 1;
    #   the two in small letters (ch.lower()) differ -> return False at once (early exit);
    #   otherwise -> move both pointers in.
    #   After the loop, return True. No cleaned copy, no text.lower(), no text[::-1]: the tests
    #   measure the memory your function takes.
    return False


# --- 2. A palindrome after deleting at most one character -----------------------------------------


def is_palindrome_between(text: str, left: int, right: int) -> bool:
    """True if text[left], ..., text[right] (both ends included) read the same both ways. (Ready.)

    Compares the characters as they are, with no skipping and no lower(). It moves two positions
    instead of cutting out text[left:right + 1]: a slice would copy the characters, O(n) memory.
    """
    while left < right:
        if text[left] != text[right]:
            return False
        left += 1
        right -= 1
    return True


def palindrome_after_one_delete_brute(text: str) -> bool:
    """Brute force: is text a palindrome already, or after deleting any one character? (Ready.)

    Tries every position. Each try builds a new string and compares it with its reverse, O(n),
    so the whole function is O(n²) time and O(n) extra memory. It is the reference for the tests.
    """
    if text == text[::-1]:  # text[::-1] is the text backwards
        return True
    return any(
        (shorter := text[:k] + text[k + 1 :]) == shorter[::-1]  # text without position k
        for k in range(len(text))
    )


# Five wrong answers that candidates give. Each one is right on many texts and wrong on one kind.


def reads_the_ends_first(text: str) -> bool:
    """Looks at text[0] and text[-1] before anything else: crashes on an empty text."""
    if text[0] == text[-1] and len(text) <= 3:  # IndexError when text is ""
        return True
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            return is_palindrome_between(text, left + 1, right) or is_palindrome_between(
                text, left, right - 1
            )
        left += 1
        right -= 1
    return True


def deletes_only_the_left_one(text: str) -> bool:
    """At the first mismatch, tries only deleting the LEFT character: wrong on "aab"."""
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            return is_palindrome_between(text, left + 1, right)
        left += 1
        right -= 1
    return True


def deletes_only_the_right_one(text: str) -> bool:
    """At the first mismatch, tries only deleting the RIGHT character: wrong on "abb"."""
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            return is_palindrome_between(text, left, right - 1)
        left += 1
        right -= 1
    return True


def peeks_one_step_ahead(text: str) -> bool:
    """At the first mismatch, picks a side by looking one character ahead, and never tries the
    other side: if the next character on the left matches the right one, it deletes the left one.
    Looks clever, and is wrong when both sides look fine for one step ("abbab")."""
    left, right = 0, len(text) - 1
    deleted = False
    while left < right:
        if text[left] == text[right]:
            left += 1
            right -= 1
        elif deleted:
            return False  # a second mismatch: one deletion is all we have
        elif text[left + 1] == text[right]:
            deleted, left = True, left + 1  # "deletes" the left character
        elif text[left] == text[right - 1]:
            deleted, right = True, right - 1  # "deletes" the right character
        else:
            return False
    return True


def changes_instead_of_deleting(text: str) -> bool:
    """Counts the pairs that differ and allows one: that answers "may I CHANGE one character?",
    another question. Wrong on "abc": changing c to a gives "aba", deleting one gives no palindrome."""
    n = len(text)
    differing = sum(text[i] != text[n - 1 - i] for i in range(n // 2))
    return differing <= 1


WRONG_ANSWERS = [
    (reads_the_ends_first, "an empty text"),
    (deletes_only_the_left_one, "a text where only deleting the RIGHT character works, like aab"),
    (deletes_only_the_right_one, "a text where only deleting the LEFT character works, like abb"),
    (
        peeks_one_step_ahead,
        (
            "a text where, at the first mismatch, deleting the left character looks right for "
            "one step but only deleting the right one works (five letters are enough)"
        ),
    ),
    (
        changes_instead_of_deleting,
        (
            "a text with one differing pair that changing a letter would fix but no deletion "
            "can, like abc"
        ),
    ),
]

# Your test cases, written before your code. Each case is (text, expected): expected is True if
# the text is a palindrome already or after deleting one character. The tests check that every
# expected answer is right (against the brute force) and that your cases catch all five wrong
# answers above: a wrong answer is caught when one of your cases gets a wrong result from it,
# or makes it crash.

MY_CASES: list[tuple[str, bool]] = [
    ("abca", True),  # an example given: delete "b" or "c" and get "aca" or "aba"
    # YOUR CODE (gap 1, 6 or more lines): one case for each of these, written like the line above:
    #   an empty text; a palindrome already; a text where only deleting the RIGHT character of
    #   the first differing pair works; one where only deleting the LEFT one works; the
    #   five-letter trap of theory part 3; a text with one differing pair that no deletion fixes.
]


def palindrome_after_one_delete(text: str) -> bool:
    """True if text is a palindrome already, or after deleting at most one character.

    Characters are compared as they are (no lower(), no skipping), as in the interview question.
    Time O(n), extra memory O(1).
    In:  a text. Out: True or False.
    Examples: "abca" -> True (delete "c": "aba"); "abc" -> False; "" -> True.
    """
    # YOUR CODE (gap 3, about 8 lines): walk two pointers in from both ends while the characters
    #   match. At the first pair that differs, one of these two characters must be deleted: try
    #   BOTH, each with is_palindrome_between() on what is left (skip the left one: left + 1 to
    #   right; skip the right one: left to right - 1), and return True if either works. If the
    #   pointers meet without a mismatch, return True. No slices such as text[left:right]: the
    #   tests measure the memory.
    return False


# --- 3. Does the abbreviation fit the word? -------------------------------------------------------


def abbreviation_fits(word: str, abbr: str) -> bool:
    """True if abbr is a valid abbreviation of word.

    The rule (LeetCode's "Valid Word Abbreviation"): runs of letters may be replaced by their
    length. A number counts as ONE number however many digits it has ("18" is eighteen), and it
    must not start with 0 ("01" and "0" are not allowed). Time O(m) for m characters of abbr,
    extra memory O(1).
    In:  the word and the abbreviation.
    Out: True or False. Examples: ("internationalization", "i18n") -> True;
         ("internationalization", "i12iz4n") -> True; ("apple", "a2e") -> False;
         ("word", "w0rd") -> False (a run of zero letters); ("ab", "a01") -> False.
    """
    i, j = 0, 0  # i walks through word, j through abbr
    while i < len(word) and j < len(abbr):
        # YOUR CODE (gap 4, about 12 lines): if abbr[j] is a digit (ch.isdigit()): a "0" there
        #   means return False (no number starts with 0); otherwise read ALL the digits that
        #   follow into one number (number = number * 10 + int(abbr[j]), moving j each time) and
        #   jump i forward by that number. Else, if word[i] != abbr[j], return False. Else move
        #   both i and j one step.
        return False
    # Right only if both texts ended together. A jump past the end of the word leaves i too big.
    return i == len(word) and j == len(abbr)


# --- 4. Kenji's interview cases -------------------------------------------------------------------


def main() -> None:
    """Run the three checks on the cases of the coding round, and grade the wrong answers."""
    print("is_palindrome")
    for text in ["A man, a plan, a canal: Panama", "race a car", "No 'x' in Nixon", "0P"]:
        print(f"  {text!r:36} {is_palindrome(text)}")

    print("palindrome after deleting at most one character")
    for text in ["abca", "abc", "aab", "abb", "abbab", "deeee", "racecar"]:
        print(f"  {text!r:12} {palindrome_after_one_delete(text)}")

    print("the five wrong answers, against your cases:")
    for wrong, kind in WRONG_ANSWERS:
        caught_by = []
        for text, expected in MY_CASES:
            try:
                if wrong(text) != expected:
                    caught_by.append(repr(text))
            except IndexError:
                caught_by.append(repr(text) + " (crash)")
        verdict = "caught by " + ", ".join(caught_by) if caught_by else f"NOT CAUGHT: add {kind}"
        print(f"  {wrong.__name__:28} {verdict}")

    print("abbreviation_fits")
    for word, abbr in [
        ("internationalization", "i18n"),
        ("internationalization", "i12iz4n"),
        ("computers_accessories", "c19s"),
        ("kubernetes", "k8s"),
        ("apple", "a2e"),
        ("word", "w0rd"),
        ("substitution", "s010n"),
        ("hi", "3"),
    ]:
        print(f"  {word!r:24} {abbr!r:10} {abbreviation_fits(word, abbr)}")


if __name__ == "__main__":
    main()
