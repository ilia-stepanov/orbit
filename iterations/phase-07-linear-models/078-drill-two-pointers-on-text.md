# 078 · Drill: two pointers on text

`ML` · `Drill` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** solve the three text puzzles that open many coding rounds, the way 'Drill: two numbers that add up' taught you to work: is a text a palindrome if you ignore capital letters and signs; can it become one if you delete at most one character; and does an abbreviation such as `i18n` fit a word such as `internationalization`. Write your test cases first, so that they catch the five wrong answers candidates give most often, then fill the three functions, and say the time and the memory of each, with numbers measured on this server.

**You will learn:** how two pointers walk through a text from both ends, skipping what does not count; why deleting one character needs only one branch, and the proof in three sentences; the three traps of that puzzle (trying one side only, choosing the side by looking one step ahead, and changing a letter instead of deleting it); how to walk through two texts side by side when one of them contains numbers of several digits, and why a number may not start with 0; what an early exit is and what it saves; why the short Python one-liner can be faster than the two pointers and still be the weaker answer for memory; the variants interviewers swap in.

**Words you need first:**

- **String, character, position:** a **string** is a piece of text (Python's type `str`); a **character** is one letter, digit, space or sign in it. Each character has a **position** (also called an **index**), counted from 0: in `"level"`, `text[0]` is `l` and `text[4]` is `l`; `text[-1]` is the last character.
- **Two pointers:** two variables that hold positions and move through the data step by step; in 'Drill: two numbers that add up' one started at each end of a sorted list and they moved towards each other.
- **Big O, extra space:** big O says how the work grows with the size n of the input: O(n) twice the input, twice the time; O(n²) four times. **Extra space** is the memory a solution needs besides its input; "O(1) extra space" means a fixed amount, whatever n is ('How fast is your code?').
- **Brute force, edge case, mutant:** **brute force** tries every possibility, slow but clearly right; an **edge case** is an unusual input at the border of what the code expects (an empty text); a **mutant** is a copy of the code broken on purpose, to check that the tests notice ('Drill: two numbers that add up').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Kenji, head of the machine learning platform:** We are hiring two machine learning engineers, and our coding round opens with a text puzzle: can a word become a palindrome if you delete one letter, or does `i18n` fit `internationalization`? Every interviewer grades by hand, and last month two of them passed a candidate whose answer was wrong on a word of five letters. Please write reference solutions with test cases that catch the classic wrong answers, so that every candidate is graded the same way.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write your test cases first, fill three gaps against the clock, run Kenji's cases and the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Drill: two numbers that add up', which this drill continues: the tests that catch broken code, 3Sum, the closest sum. One comes from 'Drill: tables in place' (changing data where it lies), two from 'How fast is your code?' (timing very short calls, and hidden loops), one from 'Drill: count things with Python', and two from further back: why a language model is bad at spelling, and why text must be made alike before it is compared. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 078` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pointer** is a variable that holds a position in a list; a **test** is a small program that checks another program on inputs whose right answer is known; **big O** says how the work grows with the size n of the input.

**1.** *(review: 'Drill: tables in place')* `row` is a Python list. After the line `row = row.reverse()`, what is in `row`?

- A. The reversed list
- B. `None`: `reverse()` reverses the list where it lies (**in place**) and returns `None`, so `row` now names nothing useful and the mistake shows at once
- C. A reversed copy, while the old list stays as it was
- D. Python stops with an error at that line

**Your answer:**

**2.** *(review: 'Drill: two numbers that add up')* In your two-pointer code for two sum on a sorted list, you change `while left < right:` to `while left < right - 1:` by mistake, and all your tests still pass. What does that tell you?

- A. The change is harmless, so the code is still right
- B. pytest did not run the tests
- C. Your tests miss a case: a broken copy of the code (a **mutant**) that passes every test shows that some input is not tested yet
- D. The tests are too strict

**Your answer:**

**3.** *(review: 'Drill: two numbers that add up')* The tests compared `two_sum_sorted()` with brute force (every pair tried) on 2,000 random lists of up to 11 numbers between −20 and 20. Why small lists and small numbers?

- A. Large lists cannot be sorted
- B. pytest allows only small inputs
- C. Small numbers are faster to add up
- D. Brute force is fast enough on them, and small random inputs hit the odd cases (an empty list, repeated values, a pair at the very end) again and again, including ones nobody thought of

**Your answer:**

**4.** *(review: 'Drill: two numbers that add up')* In 3Sum (all different triples that add up to zero) on the sorted list `[-2, 0, 0, 2, 2]`, after finding (−2, 0, 2) both pointers move one step in. Why does the left pointer then keep moving while it shows the same value as before?

- A. Otherwise the second 0 and the first 2 would report the same triple (−2, 0, 2) again
- B. To make the walk O(n log n)
- C. Because equal numbers may never be in the same triple
- D. Because the list is sorted from big to small

**Your answer:**

**5.** *(review: 'Drill: two numbers that add up')* No pair adds up exactly, so `closest_pair_sum([1, 4, 9, 12], 15)` returns the sum closest to 15. What does it return?

- A. 13
- B. 16
- C. 21
- D. 25

**Your answer:**

**6.** *(review: 'How fast is your code?')* A call takes a few hundred nanoseconds (billionths of a second). Why put many calls into one timing and divide, instead of timing one call at a time?

- A. Because `perf_counter` (Python's precise stopwatch) cannot measure less than a millisecond
- B. Because the first call is always the slowest
- C. Because the garbage collector runs only during long timings
- D. Because reading the clock costs time too (45 ns on this server), a large share of so short a call: timed alone, one call looked 330 ns; a million calls in one timing gave 214 ns each

**Your answer:**

**7.** *(review: 'How fast is your code?')* Which of these lines **hides a loop** over the input, so that it costs O(n) and not O(1)?

- A. `x = text[5]`
- B. `rest = text[i:]`, which makes a new string with a copy of every character from position i to the end
- C. `n = len(text)`
- D. `i += 1`

**Your answer:**

**8.** *(review: 'Drill: count things with Python')* A loop goes through n characters and adds each one to a list with `kept.append(ch)`. What does building the list cost in time?

- A. O(1) in all, because append is fast
- B. O(n²), because the list grows
- C. O(n): each `append` costs O(1) on average ("amortized": now and then the list moves to a bigger block, rarely enough that the average stays O(1)), and there are n of them
- D. O(n log n), as for sorting

**Your answer:**

**9.** *(review: 'Tokens and generation')* You ask a language model whether "strawberry" has three r's, and it answers wrong. Why is such a letter-by-letter question hard for it?

- A. The model reads **tokens** (pieces of text, each turned into one number): "strawberry" arrives as `str | aw | berry`, so it never sees the separate letters and must remember how each piece is spelled
- B. The model cannot count beyond two
- C. The temperature was too high
- D. The word is not in its training data

**Your answer:**

**10.** *(review: 'Messy data in SQL')* Removing accents from the city names with `translate()` (it replaces characters one by one, `ã` by `a`) made 8,011 different names into 5,969. Why did the count fall?

- A. The same city was written in several ways (with and without accents), and only after making the texts alike did the copies count as one name
- B. `translate()` deleted the cities with accents
- C. The query counted only the first letter of each name
- D. Accents take more space, so the database dropped some rows

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three puzzles, each solved by two pointers on text, with the time and the memory of each and the traps interviewers wait for. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'; it is not repeated here, but every part below starts with its clarifying questions. Every new word is explained the first time it appears.

### 1. A text is a row of characters

A Python string is a row of characters, each at a position: in `"No 'x' in Nixon"`, `text[0]` is `N`, `text[2]` is a space, `text[3]` is `'`, and `text[-1]` is `n`. Reading one character, `text[i]`, costs O(1): Python finds it at once, as with an item of a list.

A **palindrome** is a text that reads the same from left to right and from right to left: `level`, `racecar`, and, if you ignore capital letters, spaces and signs, `A man, a plan, a canal: Panama` (its letters are `amanaplanacanalpanama`). Two Python methods (functions that belong to a value) do the ignoring:

- `ch.isalnum()` is True when the character `ch` is a letter or a digit ("alphanumeric"): `"a".isalnum()` is True, `" ".isalnum()` and `",".isalnum()` are False.
- `ch.lower()` gives the character in small letters: `"N".lower()` is `"n"`.

**Two pointers on one text.** Put `left` on the first character and `right` on the last. Compare them; if they match, move both one step in; stop when they meet. A text of n characters needs at most n ÷ 2 comparisons, and the memory is two positions, whatever n is: **O(n) time, O(1) extra space**. This is the same walk as two sum on a sorted list, with a different rule for moving.

**The clarifying questions** (questions about the task whose answer changes the code), for any palindrome task:

- **What counts?** Letters only, or letters and digits? The version interviewers use (LeetCode's problem 125, *Valid Palindrome*; LeetCode is the best-known site of interview puzzles) keeps letters and digits, so `"0P"` is not a palindrome. This page does the same.
- **Capital letters?** Ignored or not? `"Aa"` is a palindrome only if they are ignored.
- **The empty text?** It reads the same both ways, so it counts as a palindrome; so does a text with no letters at all, such as `" "` or `".,!"`.
- **Only English letters?** With other alphabets, two details matter: `"ß".lower()` stays `ß`, while `"ß".casefold()` gives `ss` (`casefold()` is the stronger form of `lower()`, made for comparing texts), and `"İ".lower()` (a Turkish capital I with a dot) gives two characters. If the interviewer says "any language", say that you would compare `casefold()` forms; for English letters, `lower()` is enough.

**Why not ask a language model?** A model reads **tokens** (pieces of text, each turned into one number), not letters, so it is weak at letter-by-letter questions such as this one. Three lines of code are always right.

### 2. Is it a palindrome, ignoring case and signs?

The walk of part 1, with one change: before comparing, each pointer skips whatever is not a letter or a digit. One step of the loop does exactly one of four things:

1. `text[left]` is not a letter or digit: move `left` one step right.
2. `text[right]` is not a letter or digit: move `right` one step left.
3. The two characters differ in small letters: **return False at once**.
4. They match: move both pointers in.

When the pointers meet, every pair matched: return True.

**Worked example, `"No 'x' in Nixon"`** (15 characters, positions 0 to 14). N and n match (in small letters); o and o match; then `left` is on the space at 2 and skips it, then on `'` at 3 and skips it; x at 4 and x at 12 match; `'` at 5 is skipped, the space at 6 is skipped; i at 7 and i at 11 match; n at 8 and N at 10 match; the space at 9 is where the pointers meet. True: the letters are `noxinnixon`.

**Early exit** means returning as soon as the answer is known, without reading the rest. In step 3, one pair that differs decides the answer: nothing further in the text can change it. On `"race a car"`, the walk compares r–r, a–a, c–c, e–a, and stops: False, after 4 comparisons.

**The short version** that many people write first:

```python
def is_palindrome_copy(text):
    cleaned = "".join(ch.lower() for ch in text if ch.isalnum())  # the letters, in small letters
    return cleaned == cleaned[::-1]  # [::-1] is the string backwards
```

It is right, and it is also O(n) time. But it builds the cleaned copy and its reverse, **O(n) extra space**, and it has **no early exit**: it builds the whole copy even when the first and the last letters differ. Measured on a text of 1,000,000 characters (practice, step 3):

| | time | peak extra memory |
|---|---|---|
| two pointers, a palindrome (they read everything) | 154.9 ms | 148 bytes |
| cleaned copy, a palindrome | 64.8 ms | 25.7 MB |
| two pointers, the last letter wrong | 0.001 ms | 116 bytes |
| cleaned copy, the last letter wrong | 63.0 ms | 25.7 MB |

Two things to see. **Early exit:** with the last letter wrong, the two pointers answered after one comparison, in about a microsecond (a millionth of a second), and the copy still took 63 ms. **The copy is faster when everything must be read,** because `join`, `[::-1]` and `==` are written in C (the fast language that Python itself is written in) and run without Python's step-by-step loop, while the two pointers run their loop in Python. Big O counts steps; the cost of one step differs. The 25.7 MB comes from the 500,000 letters of the text: on this server's Python (3.12), each `ch.lower()` made a new small string object of 42 bytes, plus 8 bytes for its place in the list that `join` builds first. The joined copy itself is only 0.5 MB.

So in an interview: write the two pointers, because that is what the question tests (O(1) extra space and an early exit), and mention the one-liner with its trade-off. Interviewers like hearing both.

### 3. A palindrome after deleting at most one character

The puzzle (LeetCode's problem 680, *Valid Palindrome II*): *"Given a text, return True if it can become a palindrome after deleting at most one character."* Characters are compared as they are (no skipping, no `lower()`). Examples: `"aba"` → True (it already is one); `"abca"` → True (delete `c`: `aba`); `"abc"` → False.

**Brute force:** if the text is a palindrome, True; otherwise try deleting each position k, build the shorter text, and compare it with its reverse. n tries, each O(n): **O(n²) time**, and O(n) memory for each shorter text. It is clearly right, so it is the reference that the tests compare with.

**The greedy check.** **Greedy** means deciding at each step with what you see now, without trying every possibility. Walk two pointers in from both ends while the characters match. At the **first** pair that differs, one of those two characters must be deleted, so try both:

- delete the left one: is `text[left + 1 .. right]` a palindrome?
- delete the right one: is `text[left .. right - 1]` a palindrome?

Each of these is a plain palindrome check with **no deletion left**: if the inside has another mismatch, that side fails. Return True if either side works. If the pointers meet without a mismatch, the text was a palindrome already: True.

Worked example, `"abca"` (positions 0 to 3): a and a match; then b (position 1) and c (position 2) differ. Delete the left one, b: what is left between the pointers runs from position 2 to 2, the single character `c`, a palindrome: True (the whole text becomes `aca`). Deleting c would have worked too (`aba`). Worked example, `"abc"`: a and c differ at once; deleting a leaves `bc`, deleting c leaves `ab`: neither is a palindrome, so False.

**Why one branch is enough: the proof in three sentences.**

1. **While the two ends match, peel them off.** If the ends are equal, the text can be fixed exactly when its inside (the text without its first and last character) can be fixed. One way round is clear: fix the inside, and put the equal ends back around it. The other way: if a fix of the whole text deletes a character inside, the ends stay where they are and the inside is fixed; and if it deletes an end, say the first character, the rest is a palindrome, and then deleting the first character of the inside works too. Example: `"aaba"`, ends a and a; deleting its first a gives `aba`; its inside `ab` is fixed by deleting its first character too (`b`).
2. **At the first mismatch, the two different characters are the ends of what is left.** A deletion that keeps both of them leaves them as the two ends, still different: never a palindrome. So the deleted character must be one of the two.
3. **After that deletion, the budget is spent.** What is left must be a palindrome as it is: one plain check per side.

So the walk branches once, into two plain walks, and never again. Each character is compared at most about three times (once on the way in, and at most once in each of the two checks): **O(n) time, O(1) extra space**, with an early exit in each check. The same walk with a budget of k deletions would branch again at every mismatch: up to 2^k paths (see part 6).

**The three traps**, each a wrong answer that candidates give and that the practice makes your tests catch:

| Wrong answer | What it does | The smallest text where it fails |
|---|---|---|
| **One side only** | At the mismatch, tries only deleting the left character (or only the right one) | `"aab"`: the mismatch is a and b; deleting the left a leaves `ab`, not a palindrome, so it says False; deleting the right b leaves `aa`: True. (`"abb"` is the trap for "right side only".) |
| **Peeking one step ahead** | At the mismatch, picks a side by looking at the next character: if `text[left + 1] == text[right]`, deletes the left one, and never tries the other side | `"abbab"`: a and b differ; the next character on the left, b, equals the right b, so it deletes the left a and walks on `bbab`, which fails at b and a: False. But deleting the right b gives `abba`: True. Both sides looked fine for one step; only one works. |
| **Changing instead of deleting** | Counts the pairs that differ and allows one | `"abc"`: one pair differs (a and c), so it says True. Changing c to a would give `aba`, but deleting a character leaves two characters, `bc`, `ac` or `ab`, none a palindrome: False. This code answers another question, "may I *change* one character?" (part 6). |

A fourth mistake does not give wrong answers but wastes memory: checking each side with a **slice**, `side = text[left + 1 : right + 1]` and `side == side[::-1]`. A slice is a new string with a copy of the characters, so this is O(n) extra space. On 1,000,000 characters it took 3.0 MB against 128 bytes for moving positions, but it was faster (1.5 ms against 45.6 ms), for the same reason as the cleaned copy: the copying and comparing run in C. Moving positions is what "O(1) extra space" asks for; the practice's tests measure the memory and accept only that.

On texts where no deletion helps (the first mismatch is in the middle), brute force against the greedy check (practice, step 3):

| n characters | brute force | greedy |
|---|---|---|
| 1,000 | 1.06 ms | 0.04 ms |
| 2,000 | 3.62 ms | 0.09 ms |
| 4,000 | 12.53 ms | 0.18 ms |
| 8,000 | 47.50 ms | 0.36 ms |
| 16,000 | 186.38 ms | 0.71 ms |

Brute force grew about four times per doubling (47.50 to 186.38 ms: 3.9 times): O(n²). The greedy check grew twice (0.36 to 0.71 ms): O(n). At 16,000 characters it was 260 times faster, and the gap doubles with every doubling of n.

### 4. Does the abbreviation fit the word? Two texts side by side

Programmers shorten long words by keeping the first and the last letter and writing how many letters were left out between them: `i18n` is `internationalization` (an i, 18 letters, an n), `k8s` is `kubernetes`, `a11y` is `accessibility`, `l10n` is `localization`. Such a short form is called a **numeronym**. Orbit's category `computers_accessories` (21 characters) would be `c19s`.

The puzzle (LeetCode's problem 408, *Valid Word Abbreviation*) allows more than one number: any runs of letters may be replaced by their lengths, so `i12iz4n` also fits `internationalization` (an i, 12 letters `nternational`, i, z, 4 letters `atio`, n). *"Given a word and an abbreviation, return True if the abbreviation fits."* An **abbreviation** here is a text of letters and numbers in which each number stands for that many letters of the word.

**The clarifying questions:**

- **Can a number have several digits?** Yes: `18` is eighteen, not one and then eight.
- **Can a number start with 0?** No. `01` is not a way to write a length, and `0` alone would stand for a run of no letters, which is no run at all. So `s010n` and `w0rd` do not fit. (Without this rule, one abbreviation would have endless spellings: `s10n`, `s010n`, `s0010n`.)
- **Can two numbers stand side by side?** They would read as one number (`55` is fifty-five), so the checker reads all the digits in a row as one number.
- **What if the numbers run past the end of the word?** Then it does not fit: `3` does not fit `hi`.

**The walk side by side.** One pointer, `i`, walks through the word; another, `j`, walks through the abbreviation. While both are inside their texts:

- if `abbr[j]` is a digit: if it is `0`, return False (early exit); otherwise read all the digits that follow into one number, and **jump** `i` forward by that number;
- else, if `word[i]` and `abbr[j]` differ, return False (early exit);
- else move both one step.

At the end, the abbreviation fits only if **both texts ended together**: `i == len(word)` and `j == len(abbr)`. A jump past the end of the word leaves `i` too big; an abbreviation that stops early leaves `i` too small.

**Reading a number digit by digit** uses one formula:

> number = number × 10 + digit

Read it as: "the new number is the old number times ten, plus the next digit". Times ten moves every digit one place to the left, and the new digit fills the ones place. Worked example, `18`: start with 0; the digit 1 gives 0 × 10 + 1 = 1; the digit 8 gives 1 × 10 + 8 = 18. For `123`: 1, then 12, then 123. `int(abbr[j])` turns the character `"8"` into the whole number 8.

**Worked example, `i12iz4n` against `internationalization`** (20 letters, positions 0 to 19): `i` matches `word[0]`; `12` makes `i` jump from 1 to 13; `i` matches `word[13]` and `z` matches `word[14]`; `4` jumps from 15 to 19; `n` matches `word[19]`; now `i` = 20 = the length of the word and `j` = 7 = the length of the abbreviation: True.

**The trap: one digit at a time.** Code that jumps by each digit separately reads `i18n` as "1, then 8": it jumps 9 letters instead of 18. Here it even finds a matching letter, because `word[10]` happens to be `n`, and only the end check saves it: the abbreviation is used up while the word still has 9 letters left, so False. With a slightly different word, the wrong jump would land on a wrong letter or past the end. The tests of the practice include `a123c` against a word of 125 letters, which a one-digit reader gets wrong.

**Cost.** Each character of the abbreviation is read once, and each jump is one addition however long the run of letters is. So the time is **O(m)** for m characters of the abbreviation, not O(n) for n letters of the word, and the extra space is **O(1)**. Measured on a word of 1,000,000 letters (practice, step 3): the abbreviation `a999998z` (8 characters) took 0.0024 ms; the whole word written out as its own abbreviation (1,000,000 characters) took 221.8 ms. A solution that first expands the abbreviation into a pattern of n characters, or uses a regular expression built from it, is O(n) instead.

A small Unicode detail for the curious: `"²".isdigit()` is True, but `int("²")` fails; `ch.isdecimal()` or `"0" <= ch <= "9"` is stricter, if the abbreviation may contain such characters.

### 5. Early exit, and what the measurements say

All three puzzles return early: at the first differing pair, at the first wrong letter, at a leading zero. Early exit does not change the big O of the worst case (a real palindrome must be read to the middle), but it changes the usual case completely: most random texts are not palindromes, and the walk stops after a pair or two. The measurement of part 2 showed the extreme: 0.001 ms with an early exit against 63 ms for the copy that reads everything.

What the numbers of this page say together (all medians from [`time_text_pointers.py`](../../labs/078-drill-two-pointers-on-text/time_text_pointers.py)):

- **Big O decides the growth.** O(n²) brute force grew four times per doubling, the greedy check twice.
- **The constant decides the seconds.** Among O(n) solutions, the ones that run in C (the cleaned copy, slices) beat the Python loop by 2 to 30 times, and pay with O(n) memory.
- **Memory is where two pointers win for sure:** 96 to 148 bytes at every size, against 3.0 MB for slices and 25.7 MB for the cleaned copy at a million characters.

### 6. The variants interviewers swap in

When you solve the base puzzle quickly, the interviewer changes one detail. Each change has a known answer:

**Which character to delete?** Return the position instead of True. The same walk: at the first mismatch, return `left` if the left side works, `right` if the right one does, −1 if neither; if there is no mismatch, no deletion is needed (agree what to return then).

**At most k deletions** (LeetCode 1216, *Valid Palindrome III*). Branching at every mismatch gives up to 2^k paths. The standard answer: the fewest deletions that make a text a palindrome are n minus the length of its **longest palindromic subsequence** (the longest palindrome you can get by deleting characters anywhere, keeping the order), found with a table of all pairs of positions in O(n²) time. This method, filling a table of answers to smaller questions, is called **dynamic programming**; 'Drill: did you mean? Edit distance' teaches it. Here, name it.

**Change one character instead of deleting** (the third trap above, as a real question): count the pairs `text[i]`, `text[n − 1 − i]` that differ; at most one may differ. (Strictly: with exactly one differing pair, changing one character always works; with none, the text is a palindrome already.)

**The longest palindrome inside a text** (LeetCode 5, *Longest Palindromic Substring*): from each of the 2n − 1 centres (each character, and each gap between two characters), walk two pointers outward while they match. O(n²) time, O(1) extra space.

**Is one text hidden in another, in order?** (*Is Subsequence*: is `abc` in `ahbgdc`?) Two pointers side by side: move the pointer in the long text every step, and the one in the short text only on a match. O(n) time, O(1) space.

**Two texts typed with a backspace** (*Backspace String Compare*: `ab#c` and `ad#c` are both `ac`, where `#` deletes the character before it). Walk both texts **from the end**, skipping the characters that a later `#` deletes, and compare as you go: O(n) time and O(1) extra space, without building the typed texts.

**All abbreviations of a word** (*Generalized Abbreviation*): each letter is either kept or part of a number, so a word of n letters has 2^n abbreviations; generate them by trying both choices at each letter. The practice's tests do exactly this, to check your checker against every valid abbreviation of short words.

### Key terms

| Term | Meaning |
|---|---|
| **String / character** | A piece of text (Python's `str`) / one letter, digit, space or sign in it, read with `text[i]` |
| **Palindrome** | A text that reads the same in both directions, such as `level`; often after ignoring capital letters and signs |
| **Alphanumeric** | A letter or a digit; `ch.isalnum()` is True for those |
| **casefold()** | The strong form of `lower()`, made for comparing texts in any language: `"ß".casefold()` is `ss` |
| **Two pointers (on text)** | Two positions that walk through a text from both ends towards each other, or through two texts side by side |
| **Early exit** | Returning as soon as the answer is known, without reading the rest of the input |
| **Greedy check** | Deciding at each step with what you see now; here, peeling matching ends and branching only at the first mismatch |
| **Valid palindrome II** | The puzzle "palindrome after deleting at most one character"; greedy, O(n) time, O(1) extra space |
| **Numeronym** | A short form that writes how many letters were left out: `i18n`, `k8s`, `a11y` |
| **Abbreviation (of a word)** | A text in which runs of letters are replaced by their lengths; numbers have no leading zero and are read whole |
| **Leading zero** | A 0 at the start of a number, such as `01`; not allowed in an abbreviation |
| **Slice** | `text[a:b]`, a new string with a copy of the characters from position a up to b: O(b − a) time and memory |
| **Longest palindromic subsequence** | The longest palindrome left after deleting characters anywhere in a text; n minus its length is the fewest deletions to a palindrome |

### Common mistakes

- Trying only one side at the first mismatch: `"aab"` or `"abb"` then gets the wrong answer.
- Choosing the side by peeking one character ahead instead of trying both: `"abbab"` says False.
- Counting the differing pairs and allowing one: that answers "change one letter", and `"abc"` says True.
- Checking each side with slices and calling the solution O(1) space: every slice is a copy.
- Reading the number of an abbreviation one digit at a time: `i18n` jumps 9 letters instead of 18.
- Forgetting leading zeros: `s010n` and `w0rd` must not fit.
- Forgetting the end check: an abbreviation that stops early (`1` for `hi`) or jumps past the end (`3` for `hi`) must not fit.
- Writing `text[0]` before checking that the text is not empty: an `IndexError` on `""`.
- Cleaning the whole text first when the task says O(1) extra space, or forgetting to say that it costs O(n).
- Saying "O(n)" for the abbreviation check without saying of what: it is O(m), the length of the abbreviation.

### Read more

- Tech Interview Handbook, [*String cheatsheet*](https://www.techinterviewhandbook.org/algorithms/string/): the usual string puzzles, the techniques (two pointers, counting characters) and the edge cases to ask about.
- Python documentation, [*Built-in types: string methods*](https://docs.python.org/3/library/stdtypes.html): `isalnum`, `isdigit`, `isdecimal`, `lower` and `casefold`, with what each one counts.
- Python documentation, [*Unicode HOWTO*](https://docs.python.org/3/howto/unicode.html): why comparing texts in other languages needs `casefold()` and normalization.
- Wikipedia, [*Numeronym*](https://en.wikipedia.org/wiki/Numeronym): where `i18n`, `l10n` and `k8s` come from.
- Wikipedia, [*Palindrome*](https://en.wikipedia.org/wiki/Palindrome): palindromes of letters, words and numbers in many languages.
- On LeetCode (the site of interview puzzles; search by name): *Valid Palindrome* (125), *Valid Palindrome II* (680), *Valid Word Abbreviation* (408), *Valid Palindrome III* (1216), *Backspace String Compare* (844).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/078-drill-two-pointers-on-text/task.py`](../../gym/078-drill-two-pointers-on-text/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/078-drill-two-pointers-on-text/test_task.py) next to it. The ready parts of the file: the brute force for one deletion (the reference), a helper `is_palindrome_between()` that checks a range of positions without slicing, the five wrong answers of theory part 3 (as functions you can run), and `main()` with Kenji's cases. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. Your test cases first (3 min)

Kenji's interviewers need cases that catch the classic wrong answers. In `task.py`, gap 1 is the list `MY_CASES`: each case is `(text, expected)`, where `expected` is True if the text is a palindrome already or after deleting one character. One example is given, `("abca", True)`. Add six or more, one for each kind listed in the file: an empty text; a palindrome already; a text where only deleting the right character works; one where only deleting the left one works; the five-letter trap of theory part 3; a text with one differing pair that no deletion fixes. Then run (pytest is the tool that runs the tests; `-k my_cases` runs only the tests whose name contains `my_cases`):

```bash
uv run pytest gym/078-drill-two-pointers-on-text -k my_cases
```

Two tests check your list: every `expected` must agree with the brute force, and your cases must catch all five wrong answers (`WRONG_ANSWERS` in `task.py`). A wrong answer is caught when one of your cases gets a wrong result from it, or makes it crash. If one survives, the message names the kind of text you have not covered yet, for example `your cases do not catch the answers that break on: an empty text`. When `2 passed`, your cases are good enough to grade candidates.

### 2. Fill three gaps, against the clock (5 min)

Set a timer for five minutes. The gaps, each with its hint in the file:

2. `is_palindrome`: two pointers that skip what is not a letter or a digit and compare in small letters (about 11 lines). A test measures the memory with **tracemalloc** (Python's own tool that counts the memory its objects take) on 400,000 characters and fails above 100,000 bytes, so no cleaned copy; another test checks the early exit: on a text of 100,002 characters whose first and last letters differ, your function may read at most 10 characters.
3. `palindrome_after_one_delete`: the greedy check with its one branch (about 8 lines), using the ready `is_palindrome_between()`. No slices: a test measures the memory here too.
4. `abbreviation_fits`: the walk side by side, with numbers of several digits and no leading zeros (about 12 lines).

```bash
uv run pytest gym/078-drill-two-pointers-on-text
```

Before you write anything: `10 failed, 3 passed` (the three that pass test memory, the early exit and speed on functions that return False at once, which is right by chance there). When all your lines are right: `13 passed`. The tests compare `is_palindrome` with a slow version on 3,000 random short texts, `palindrome_after_one_delete` with the brute force on 5,000 random texts of the letters a, b and c, and `abbreviation_fits` with the list of **every** valid abbreviation of 400 random short words, made by brute force (a word of n letters has 2^n of them). One more test gives `palindrome_after_one_delete` a text of 200,003 characters where no deletion helps, and fails after 2 seconds: the brute force would build and reverse 200,003 strings of 200,002 characters.

### 3. Kenji's cases, and the timings (2 min)

Run the whole file on the cases of Kenji's coding round:

```bash
uv run python gym/078-drill-two-pointers-on-text/task.py
```

With your lines and the cases of the [practice answers](#answers-practice):

```
is_palindrome
  'A man, a plan, a canal: Panama'     True
  'race a car'                         False
  "No 'x' in Nixon"                    True
  '0P'                                 False
palindrome after deleting at most one character
  'abca'       True
  'abc'        False
  'aab'        True
  'abb'        True
  'abbab'      True
  'deeee'      True
  'racecar'    True
the five wrong answers, against your cases:
  reads_the_ends_first         caught by '' (crash)
  deletes_only_the_left_one    caught by 'aab', 'abbab'
  deletes_only_the_right_one   caught by 'abb'
  peeks_one_step_ahead         caught by 'abbab'
  changes_instead_of_deleting  caught by 'abbab', 'abc'
abbreviation_fits
  'internationalization'   'i18n'     True
  'internationalization'   'i12iz4n'  True
  'computers_accessories'  'c19s'     True
  'kubernetes'             'k8s'      True
  'apple'                  'a2e'      False
  'word'                   'w0rd'     False
  'substitution'           's010n'    False
  'hi'                     '3'        False
```

Read the middle block as Kenji would. `peeks_one_step_ahead` is caught **only** by `"abbab"`: a grader who tries `aab`, `abb`, `abc` and a few palindromes passes it. That is the candidate of last month. Notice also that `"abbab"` catches three of the five, and that `changes_instead_of_deleting` fails on it too, for its own reason: two pairs of `abbab` differ (a–b and b–a), so it says False.

Now the timings. [`time_text_pointers.py`](../../labs/078-drill-two-pointers-on-text/time_text_pointers.py) has its own finished versions of every solution, so it works before you fill the gaps. Every time is a **median** (the middle value after sorting) of several runs, because other programs share this server. It takes about 15 seconds:

```bash
uv run python labs/078-drill-two-pointers-on-text/time_text_pointers.py
```

Ours:

```
1. Is it a palindrome? 1,000,000 characters (median of 5 runs)
                                            time   peak memory
   two pointers, a palindrome         154.898 ms     148 bytes
   cleaned copy, a palindrome          64.822 ms       25.7 MB
   two pointers, last letter wrong      0.001 ms     116 bytes
   cleaned copy, last letter wrong     63.048 ms       25.7 MB

2. A palindrome after deleting at most one character, no deletion helps
   (the first mismatch is in the middle; median of 5 runs, brute force of 3)
           n   brute force      greedy
       1,000       1.06 ms     0.04 ms
       2,000       3.62 ms     0.09 ms
       4,000      12.53 ms     0.18 ms
       8,000      47.50 ms     0.36 ms
      16,000     186.38 ms     0.71 ms
   greedy on 1,000,002 characters (median of 5 runs):
     with positions       45.6 ms     128 bytes
     with slices           1.5 ms        3.0 MB

3. Does the abbreviation fit? A word of 1,000,000 letters (median of 7 runs)
   'a999998z' (8 characters)       0.0024 ms      96 bytes
   the whole word                221.8231 ms      96 bytes
```

We ran it five times while other programs kept the server busy. Single times moved by up to 2.8 times between runs (the cleaned copy with the last letter wrong took 63 ms in one run and 174 ms in another; the greedy check with positions 42 to 141 ms), but every comparison kept its direction in every run, brute force grew 3.3 to 3.9 times per doubling (except one step of 2.4 times in the busiest run), and the memory numbers were exactly the same. Yours will differ. What to look at:

- **Part 1:** the early exit (0.001 ms against 63 ms), and the price of the copy: 25.7 MB.
- **Part 2:** O(n²) against O(n); and slices faster than positions but with 3.0 MB of copies, because the copies run in C.
- **Part 3:** the time follows the length of the abbreviation (8 characters: 2.4 microseconds), not the length of the word.

### What you built

- Test cases that catch the five classic wrong answers of "palindrome after one deletion": `MY_CASES` in [`gym/078-drill-two-pointers-on-text/task.py`](../../gym/078-drill-two-pointers-on-text/task.py)
- A palindrome check with two pointers, O(1) extra space and an early exit; the greedy check for one deletion; the abbreviation checker, all checked by [`test_task.py`](../../gym/078-drill-two-pointers-on-text/test_task.py) against brute force
- The timing of every solution, with memory: [`labs/078-drill-two-pointers-on-text/time_text_pointers.py`](../../labs/078-drill-two-pointers-on-text/time_text_pointers.py)
- An answer for Kenji: reference solutions, and the case `"abbab"` that every grader must try, because only it catches the "peek one step ahead" answer.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **palindrome** reads the same both ways; **two pointers** here are two positions that walk through a text from both ends, or through two texts side by side; an **early exit** returns as soon as the answer is known; a **slice** `text[a:b]` is a new string with a copy of those characters.

**1.** Why does `is_palindrome("No 'x' in Nixon")` return True?

- A. Because the text starts and ends with the letter n
- B. Because it has an odd number of characters
- C. The pointers skip the spaces and the apostrophes, and compare in small letters: the letters `noxinnixon` read the same both ways
- D. Because `isalnum()` turns the text into small letters

**Your answer:**

**2.** For `"abbab"`, the first pair is a and b. Which deletion makes a palindrome, and why does "peeking one step ahead" get it wrong?

- A. Only deleting the last b (`abba`); the peek sees that the next left character, b, equals the right b, deletes the left a instead, and `bbab` is not a palindrome
- B. Only deleting the first a (`bbab`); the peek deletes the right b
- C. Both deletions work; the peek is right
- D. Neither works; the text is not fixable

**Your answer:**

**3.** At the first pair that differs, why is it enough to try deleting one of those two characters, and nothing else?

- A. Because deleting any character always works
- B. The characters outside the pointers are matched pairs that can be peeled off; in what is left, the two different characters are the ends, and a deletion that keeps both leaves them facing each other, still different
- C. Because the interviewer said so
- D. Because the middle character of a text never matters

**Your answer:**

**4.** On texts where no deletion helps, brute force took 47.50 ms at 8,000 characters and 186.38 ms at 16,000; the greedy check took 0.36 ms and 0.71 ms. What explains the factors?

- A. The server was busier during the larger runs
- B. Both are O(n); brute force has a bigger constant
- C. Brute force tries n deletions, each building and comparing a text of n characters, O(n²): twice the text, four times the work; the greedy check walks the text a few times, O(n): twice
- D. The greedy check uses slices

**Your answer:**

**5.** The wrong answer `changes_instead_of_deleting` counts the pairs that differ and allows one. Why is it wrong on `"abc"`?

- A. It crashes on texts of odd length
- B. It counts the middle character twice
- C. It is right on `"abc"`; it fails only on empty texts
- D. One pair differs (a and c), so it says True; changing c to a would give `aba`, but deleting one character leaves `bc`, `ac` or `ab`, none of them a palindrome

**Your answer:**

**6.** A candidate's abbreviation checker jumps by each digit separately. What does it return for `("internationalization", "i18n")`, and why?

- A. False: it jumps 1 and then 8 letters, 9 instead of 18; the `n` happens to match `word[10]`, but the abbreviation ends while 9 letters of the word are left, so the end check fails
- B. True: the order of the jumps does not matter
- C. It crashes with an IndexError
- D. True, because `i` and `n` match

**Your answer:**

**7.** Why does `abbreviation_fits("substitution", "s010n")` return False?

- A. Because `s010n` has two numbers
- B. Because 10 is too many letters for `substitution`
- C. A number may not start with 0: `010` is not a way to write a length (and `0` alone would be a run of no letters); without the rule, one abbreviation would have endless spellings
- D. Because the last letter does not match

**Your answer:**

**8.** On a word of 1,000,000 letters, the abbreviation `a999998z` took 0.0024 ms and the whole word as its own abbreviation took 221.8 ms. What does that show?

- A. Short abbreviations are cached
- B. The first run was warmed up
- C. The word is copied in the second case
- D. The time follows the length m of the abbreviation, not the length of the word: a number of any size is one jump, so the check is O(m)

**Your answer:**

**9.** With the last letter of a 1,000,000-character text made wrong, the two pointers took 0.001 ms and the cleaned copy 63.0 ms. Why?

- A. The cleaned copy was not warmed up
- B. The two pointers skip the signs faster
- C. The two pointers use C
- D. The two pointers compare the first and the last letter first and return False at once (an early exit); the copy builds the whole cleaned text and its reverse before it compares anything

**Your answer:**

**10.** On a palindrome of 1,000,000 characters, the cleaned copy took 64.8 ms and 25.7 MB, the two pointers 154.9 ms and 148 bytes. What do you say in an interview?

- A. Always use the copy: it is faster
- B. Both are O(n) time; the copy is faster here because `join`, `[::-1]` and `==` run in C, but it needs O(n) extra space and has no early exit; the two pointers give O(1) extra space, which is what the question tests, so write them and mention the trade-off
- C. The two pointers are O(n²)
- D. Memory never matters for text

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Palindrome:** a text that reads the same in both directions, such as `level`.
- **Two pointers:** two positions that walk through a text from both ends towards each other, or through two texts side by side.
- **Early exit:** returning as soon as the answer is known.
- **Big O:** how the time or the memory grows with the size n of the input; **O(1) extra space** means a fixed amount of memory besides the input.
- **Edge case:** an unusual input at the border of what the code expects, such as an empty text.

### Coding round (machine learning, AI and data engineering)

**1. Is this string a palindrome, if you ignore capital letters and everything that is not a letter or a digit?**

*Clarify what counts, then two pointers that skip. Say the time, the extra space, and the early exit; mention the one-liner and its cost.*

**2. Can this string become a palindrome if you delete at most one character?**

*Greedy: branch once, at the first mismatch, and try both sides. Prove why both sides, and why only once. Name the traps.*

**3. Does this abbreviation fit this word? Numbers stand for runs of letters.**

*Two pointers side by side. Numbers of several digits, no leading zeros, and the end check. What is n in your big O?*

**4. How would you test your solution? Which edge cases do you check?**

*Name the cases one by one, the wrong answers they catch, and how you check the answers against a slow version.*

**5. Now: at most k deletions. Return which character to delete. Change one character instead of deleting.**

*One answer per variant, each with its complexity.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 1 | Can a string become a palindrome after deleting at most one character? (Valid Palindrome II) | [Interview questions 2, 4 and 5](#answers-interview-questions), [Theory, part 3](#3-a-palindrome-after-deleting-at-most-one-character), [Practice, steps 1 and 2](#1-your-test-cases-first-3-min) |
| ML 3 | Does an abbreviation such as `i12iz4n` fit a word such as `internationalization`? (Valid Word Abbreviation) | [Interview question 3](#answers-interview-questions), [Theory, part 4](#4-does-the-abbreviation-fit-the-word-two-texts-side-by-side), [Practice, step 2](#2-fill-three-gaps-against-the-clock-5-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 078 | [Drill: two pointers on text](phase-07-linear-models/078-drill-two-pointers-on-text.md) | Drill | 7/10 | 9/10 | 2027-03-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 078 · Drill: two pointers on text | Palindrome after deleting at most one character, 16,000 characters, no deletion helps: greedy two pointers | 0.71 ms, O(1) extra space | brute force (try every deletion): 186 ms | `uv run python labs/078-drill-two-pointers-on-text/time_text_pointers.py` |
| N+1 | 078 · Drill: two pointers on text | Is it a palindrome, 1,000,000 characters with the last letter wrong: two pointers (early exit) | 0.001 ms, 116 bytes | cleaned copy: 63 ms, 25.7 MB | `uv run python labs/078-drill-two-pointers-on-text/time_text_pointers.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 078: drill, two pointers on text"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Drill: tables in place', theory part 2: Python's in-place methods (`nums.sort()`, `row.reverse()`) change the list and return `None` on purpose, so `row = row.reverse()` leaves `row` set to `None`. `row[::-1]` is the other kind: a new list. Strings have no in-place methods at all, because a Python string can never be changed: that is why this drill's two pointers only read the text and never swap its characters.
*Why not the others:* A: the list was reversed, but `row` now holds the `None` that `reverse()` returned. C: that is what `row[::-1]` gives. D: the line runs; the trouble shows later, when `row` is used.

**2. C.** Taught in 'Drill: two numbers that add up', theory part 3: a test proves something only if it fails on wrong code. The changed line is a **mutant**: the loop now stops one step early, so it never compares two neighbours, and `[1, 2]` with target 3 gives None. If every test still passes, no test has a pair that is found only at the last step: a case is missing. This drill makes your cases catch five wrong answers of the palindrome puzzle.
*Why not the others:* A: the changed loop misses pairs, so the code is broken; the tests do not show it. B: pytest ran them; they passed. D: they are too weak, not too strict.

**3. D.** Taught in 'Drill: two numbers that add up', theory part 3 (the reference comparison): brute force on small inputs costs nothing, and thousands of small random inputs hit the odd cases again and again, including ones nobody thought of. This drill does the same with 5,000 random texts of the letters a, b and c, which hit `aab`, `abb` and `abbab` many times.
*Why not the others:* A: any list can be sorted. B: pytest has no such limit. C: adding numbers costs the same for small and large values.

**4. A.** Taught in 'Drill: two numbers that add up', theory part 5: after (−2, 0, 2) with the first 0 and the last 2, the pointers move to the second 0 and the first 2, which make the same triple of values again unless the left pointer skips the repeated 0.
*Why not the others:* B: 3Sum stays O(n²); the skip only removes repeats. C: (−1, −1, 2) uses two equal numbers at two positions, which is allowed. D: the list is sorted from small to big.

**5. B.** Taught in 'Drill: two numbers that add up', theory part 6: 1 + 12 = 13 (2 away), too small, the left pointer moves; 4 + 12 = 16 (1 away, the new best), too big, the right pointer moves; 4 + 9 = 13 (2 away); the pointers meet. 16.
*Why not the others:* A: 13 is 2 away, and 16 is closer. C: 21 (9 + 12) is 6 away. D: 25 is not the sum of two numbers of the list.

**6. D.** Taught in 'How fast is your code?', theory part 3 (rule 5): reading `perf_counter` costs about 45 ns on this server, so a call of a few hundred nanoseconds timed alone looks much slower than it is (330 ns against 214 ns). Put many calls into one timing (`timeit`'s autorange picks how many) and divide. In this drill, the two pointers with the last letter wrong were timed one call at a time at 0.001 ms: read it as "about a microsecond or less", since part of it is the clock itself.
*Why not the others:* A: `perf_counter` counts in nanoseconds on this server. B: a warm-up handles the first call; it is a different rule. C: the garbage collector can run at any time; timers switch it off.

**7. B.** Taught in 'How fast is your code?', theory part 7: slicing `a[i:]` copies every character from i to the end, so it hides a loop, O(n) time and memory. This drill's tests reject slices in the one-deletion check for that reason: 3.0 MB at a million characters.
*Why not the others:* A: reading one character is O(1). C: Python stores the length, so `len` is O(1). D: one addition is O(1).

**8. C.** Taught in 'Drill: count things with Python', theory part 4 (the table of everyday operations): `append` is O(1) amortized, so n of them are O(n). That is how the cleaned copy of this drill is built: O(n) time, and O(n) memory, which the two pointers avoid.
*Why not the others:* A: n appends are n steps, not one. B: the list grows by jumps rarely enough that the average stays O(1). D: nothing is sorted.

**9. A.** Taught in 'Tokens and generation', theory part 1: the model sees `str | aw | berry` as three numbers and has to remember how each piece is spelled. That is why a palindrome or a spelling question is a job for three lines of code, not for a model.
*Why not the others:* B: models count fine in many other tasks; the problem is that they do not see letters. C: a low temperature does not make the letters visible. D: "strawberry" is a common word.

**10. A.** Taught in 'Messy data in SQL', theory part 2: a name such as `São Paulo`, written once with its accent and once without, counts as two names until the accents are removed. Texts must be made alike before they are compared. This drill does the same on a small scale: `lower()` makes `N` and `n` alike, and skipping signs makes `No 'x' in Nixon` comparable letter by letter.
*Why not the others:* B: `translate()` replaces characters, it deletes no rows. C: whole names were counted. D: the database dropped nothing.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** The pointers skip the spaces (positions 2 and 6) and the apostrophes (3 and 5), and compare `lower()` forms: N–n, o–o, x–x, i–i, n–N all match. The letters are `noxinnixon`, which reads the same both ways.
*Why not the others:* A: equal ends are only the first of five pairs; `"Nylon"` also starts and ends with n and is not a palindrome. B: the number of characters does not matter; signs are skipped anyway. D: `isalnum()` only says whether a character is a letter or digit; `lower()` makes small letters.

**2. A.** Deleting the last b gives `abba`, a palindrome; deleting the first a gives `bbab`, which fails at b and a. The peek looks at the next character on the left (b), sees that it equals the right b, and commits to deleting the left a without trying the other side. Both sides look fine for one step; only one works. That is why the greedy check tries both.
*Why not the others:* B: `bbab` is not a palindrome. C: only one deletion works. D: `abba` works.

**3. B.** Theory part 3: matched ends can be peeled off without changing the answer; at the first mismatch, the two different characters are the ends of what is left, so keeping both of them leaves them facing each other. The deletion must remove one of them, and then no deletion is left: two plain checks.
*Why not the others:* A: `"abc"` cannot be fixed by any deletion. C: the reason is a proof, not a rule. D: in `"abca"` the characters to delete are b or c, the two in the middle.

**4. C.** Brute force builds n shorter texts and compares each with its reverse: about n × n character steps, so twice the text means four times the work (47.50 to 186.38 ms: 3.9 times). The greedy check walks to the middle and then checks two short ranges: twice the text, twice the work (0.36 to 0.71 ms).
*Why not the others:* A: the factor of about four came back in the other runs too (for example 3.7 times in the fifth run). B: a bigger constant would not change the factor per doubling. D: the greedy check in the timing moves positions; slices would still be O(n).

**5. D.** `abc` has one differing pair (a and c), so the counting code says True. But deleting one character leaves a text of two different letters. The counting code answers the variant "may I change one character?", where `abc` → `aba` works.
*Why not the others:* A: it handles any length. B: `range(n // 2)` never looks at the middle character of an odd text. C: it is wrong on `abc`; on an empty text it says True, which is right.

**6. A.** It jumps 1 (to position 2) and 8 (to 10): `word[10]` is the n of `internationalization`, so the letter matches; then the abbreviation is used up at `i` = 11, while the word has 20 letters. The end check (`i == len(word)`) returns False. Reading `18` as one number jumps to 19, where the n matches and both texts end together.
*Why not the others:* B: 1 + 8 is 9, not 18. C: the loop stops when either text ends, so nothing is read past the end. D: matching letters is not enough; both texts must end together.

**7. C.** The rule of the puzzle: a number has no leading zero, so the walk returns False as soon as it meets a digit 0 at the start of a number. `01` is not how a length is written, and without the rule `s10n`, `s010n` and `s0010n` would all be the same abbreviation.
*Why not the others:* A: several numbers are allowed (`i12iz4n`). B: `s10n` fits `substitution` (s, 10 letters, n). D: the last letter is n in both.

**8. D.** Each character of the abbreviation is read once, and a number of any size is one addition. 8 characters took 2.4 microseconds; 1,000,000 characters took 221.8 ms. The length of the word never enters, except at the end check, which is O(1).
*Why not the others:* A: nothing is cached between calls. B: both were timed the same way, as medians of 7 runs. C: no copy is made (96 bytes in both cases).

**9. D.** The first comparison is the first letter against the last letter, which is wrong: False, after one step. The copy has no early exit: it builds the cleaned text (25.7 MB) and its reverse, and only then compares. Early exit does not change the worst case, but most texts are not palindromes.
*Why not the others:* A: every time is a median of 5 runs. B: there is nothing to skip at the ends of that text. C: the two pointers run in Python; the copy is the one that runs in C.

**10. B.** Both are O(n) time. The copy wins on time here because its work runs in C, but it costs O(n) extra space (25.7 MB) and reads everything even when the first pair differs. The interview question tests the two pointers; the best answer writes them and names the trade-off with the numbers.
*Why not the others:* A: it loses on memory and on every text that is not a palindrome. C: the two pointers make at most n ÷ 2 comparisons, plus the skipped signs. D: 25.7 MB per million characters matters on a small machine, and for a billion characters it does not fit.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Is this string a palindrome, if you ignore capital letters and everything that is not a letter or a digit?

- **Clarify:** letters and digits, or letters only? Ignore case? The empty string, or a string of signs only, counts as a palindrome? Only English letters (else compare `casefold()`)? How long can it be?
- **Plan:** **two pointers**, one at each end. Skip whatever is not **alphanumeric** (`isalnum()`), compare `lower()` forms, move both in on a match, return False at the first mismatch (**early exit**).

```python
def is_palindrome(s):
    left, right = 0, len(s) - 1
    while left < right:
        if not s[left].isalnum():
            left += 1
        elif not s[right].isalnum():
            right -= 1
        elif s[left].lower() != s[right].lower():
            return False
        else:
            left += 1
            right -= 1
    return True
```

- **Complexity:** O(n) time (each step moves a pointer, so at most n steps), O(1) extra space.
- **The one-liner:** `t = [c.lower() for c in s if c.isalnum()]; return t == t[::-1]`: also O(n) time, but O(n) extra space and no early exit. On our server, a million characters: the copy 65 ms and 25.7 MB, the two pointers 155 ms and 148 bytes on a palindrome, and 0.001 ms against 63 ms when the last letter is wrong. The copy is faster on full reads because it runs in C; say that, and say why you still write the pointers.
- **Test out loud:** `""` → True; `"0P"` → False; `"No 'x' in Nixon"` → True.

#### 2. Can this string become a palindrome if you delete at most one character?

- **Brute force first:** try deleting each position and check: O(n²) time. Then the better plan.
- **Greedy:** walk two pointers in while the characters match. At the first mismatch, one of the two characters must go: check `s[left+1..right]` and `s[left..right-1]` as plain palindromes, with no deletion left. True if either works; True if no mismatch at all.

```python
def valid_palindrome(s):
    def is_pal(i, j):  # s[i..j] reads the same both ways, moving positions (no slices)
        while i < j:
            if s[i] != s[j]:
                return False
            i += 1
            j -= 1
        return True

    left, right = 0, len(s) - 1
    while left < right:
        if s[left] != s[right]:
            return is_pal(left + 1, right) or is_pal(left, right - 1)
        left += 1
        right -= 1
    return True
```

- **Why it is correct:** matching ends can be peeled off without changing the answer (if a fix deletes an end, deleting the first character of the inside works too); at the first mismatch the two different characters are the ends of what is left, so a deletion that keeps both cannot work; after deleting one, the budget is spent. So one branch, two plain checks.
- **Complexity:** O(n) time (each character compared at most about three times), O(1) extra space with indices. With slices it would be O(n) space.
- **Traps to name:** trying one side only (`aab`, `abb`); choosing the side by peeking one character ahead (`abbab`: the peek deletes the left a, but only deleting the right b works); counting differing pairs (that is "change one character": `abc` would say True).
- **Our numbers:** at 16,000 characters with no fix, brute force 186 ms, greedy 0.71 ms; brute force grew four times per doubling.

#### 3. Does this abbreviation fit this word? Numbers stand for runs of letters.

- **Clarify:** numbers of several digits (yes, `18` is eighteen); leading zeros (not allowed, and `0` alone neither); numbers side by side (read as one); running past the end (does not fit).
- **Plan:** pointer `i` in the word, `j` in the abbreviation. Digit: reject a `0`, read the whole number with `number = number * 10 + digit`, jump `i`. Letter: must equal `word[i]`, else False. At the end, both must be used up exactly.

```python
def valid_word_abbreviation(word, abbr):
    i = j = 0
    while i < len(word) and j < len(abbr):
        if abbr[j].isdigit():
            if abbr[j] == "0":
                return False
            num = 0
            while j < len(abbr) and abbr[j].isdigit():
                num = num * 10 + int(abbr[j])
                j += 1
            i += num
        elif word[i] != abbr[j]:
            return False
        else:
            i += 1
            j += 1
    return i == len(word) and j == len(abbr)
```

- **Complexity:** O(m) time for m characters of the abbreviation (a jump is one step whatever its length), O(1) extra space. On our server, a word of a million letters: `a999998z` in 2.4 microseconds; the whole word as abbreviation in 222 ms.
- **Test out loud:** `("internationalization", "i12iz4n")` → True; `("apple", "a2e")` → False; `("substitution", "s010n")` → False; `("hi", "3")` → False; `("hi", "1")` → False. (In C++ or Java, mention overflow for a huge number; Python's whole numbers have no limit, and the jump past the end returns False.)

#### 4. How would you test your solution? Which edge cases do you check?

- **Palindrome after one deletion:** the empty string; one character; a palindrome already (odd and even length); a text where only deleting the right character works (`aab`) and one where only the left works (`abb`); the peek trap (`abbab`); a text with one differing pair that no deletion fixes (`abc`); a text needing two deletions; a mismatch at the very start and at the very middle.
- **Abbreviation:** numbers of several digits (`a123c` against a long word); leading zeros (`s010n`, `w0rd`, `0`); a jump past the end (`3` for `hi`); stopping early (`1` for `hi`); an abbreviation longer than the word; both empty; the whole word as its own abbreviation; a number alone (`20` for a 20-letter word).
- **Reference comparison:** compare with brute force on thousands of small random inputs: random texts of the letters a, b, c for the palindrome; for the abbreviation, generate **every** valid abbreviation of short words (2^n for n letters) and check that each fits, plus random texts that must not.
- **Are the tests good?** Run them against the classic wrong answers (one side only, peek, change instead of delete, a crash on the empty string); each must fail at least one case (**mutation testing**). Our practice showed that only `abbab` catches the peek answer.
- **Also test memory and early exit** when the question says O(1) space: tracemalloc on a long text, and a text whose first and last letters differ must stop at once.

#### 5. Now: at most k deletions. Return which character to delete. Change one character instead of deleting.

- **Which character to delete:** the same walk; at the first mismatch, return `left` if `s[left+1..right]` is a palindrome, `right` if `s[left..right-1]` is, else −1. O(n), O(1).
- **At most k deletions:** branching at each mismatch costs up to 2^k paths. Better: the fewest deletions to a palindrome is n minus the length of the **longest palindromic subsequence**, computed with a table over all pairs of positions (**dynamic programming**): O(n²) time, O(n) space with two rows. Answer True if that number is at most k.
- **Change one character:** count the pairs `s[i]`, `s[n−1−i]` that differ; at most one may differ. O(n), O(1). This is the code that the third trap wrote by mistake.
- **Related ones to name:** the longest palindromic substring (expand around each of 2n − 1 centres, O(n²)); is subsequence (two pointers side by side, O(n)); backspace string compare (walk both texts from the end, O(1) space).

### Answers: practice

Gap 1, your cases (yours may differ; the tests only need right expected answers and every wrong answer caught):

```python
MY_CASES: list[tuple[str, bool]] = [
    ("abca", True),  # an example given: delete "b" or "c" and get "aca" or "aba"
    ("", True),  # an empty text: nothing to compare, it is a palindrome
    ("racecar", True),  # a palindrome already: no deletion needed
    ("aab", True),  # only deleting the right "b" works: "aa"
    ("abb", True),  # only deleting the left "a" works: "bb"
    ("abbab", True),  # both sides look fine one step ahead; only deleting the last "b" works
    ("abc", False),  # one differing pair, but no single deletion helps
]
```

Which case catches which wrong answer: `""` makes `reads_the_ends_first` crash; `"aab"` catches `deletes_only_the_left_one`; `"abb"` catches `deletes_only_the_right_one`; `"abbab"` catches `peeks_one_step_ahead` (and two others); `"abc"` catches `changes_instead_of_deleting`.

Gaps 2 to 4:

```python
# 2. is_palindrome
    left, right = 0, len(text) - 1
    while left < right:
        if not text[left].isalnum():  # isalnum(): True for a letter or a digit
            left += 1  # skip a space or a sign on the left
        elif not text[right].isalnum():
            right -= 1  # skip a space or a sign on the right
        elif text[left].lower() != text[right].lower():
            return False  # early exit: one pair differs, the answer cannot change
        else:
            left += 1  # this pair matches: move both pointers in
            right -= 1
    return True

# 3. palindrome_after_one_delete
    left, right = 0, len(text) - 1
    while left < right:
        if text[left] != text[right]:
            # One of these two characters must go: try both, each with no deletion left.
            return is_palindrome_between(text, left + 1, right) or is_palindrome_between(
                text, left, right - 1
            )
        left += 1
        right -= 1
    return True

# 4. abbreviation_fits (inside the while loop, in place of "return False")
        if abbr[j].isdigit():
            if abbr[j] == "0":
                return False  # early exit: a number may not start with 0
            number = 0
            while j < len(abbr) and abbr[j].isdigit():
                number = number * 10 + int(abbr[j])  # "18": 1, then 1 × 10 + 8 = 18
                j += 1
            i += number  # jump over that many letters of the word
        elif word[i] != abbr[j]:
            return False  # early exit: a letter that does not match
        else:
            i += 1
            j += 1
```

With these lines (and the `return False` placeholders removed), `uv run pytest gym/078-drill-two-pointers-on-text` says `13 passed`.

Notes:

- In 2, the order of the four branches matters little, but each step must do only one of them: skipping and comparing in the same step can step over the end when `left` and `right` meet.
- In 3, `is_palindrome_between()` moves positions; writing `text[left + 1 : right + 1] == text[left + 1 : right + 1][::-1]` gives the same answers but fails the memory test (a copy of up to n characters).
- In 4, the inner `while` must check `j < len(abbr)` before reading `abbr[j]`, or an abbreviation that ends with a number (`"i19"`) reads past its end. The end check after the loop is already in the file: it catches the jump past the end of the word and the abbreviation that stops early.

---

<!-- nav:start -->
**Previous:** [077 · Many classes: softmax](077-many-classes-softmax.md) · **Next:** [079 · Drill: logistic regression from a blank file](079-drill-logistic-regression-from-a-blank-file.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 14 iterations)
<!-- nav:end -->
