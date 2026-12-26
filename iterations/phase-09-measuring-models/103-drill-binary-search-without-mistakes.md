# 103 · Drill: binary search without mistakes

`ML` · `Drill` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** write binary search so that it is correct by construction: one sentence (the loop invariant) that every line keeps true, so that the empty list, the list of one value, a target smaller or bigger than every value and repeated values all come out right without special cases. Catch the four classic bugs with a random test against a slow search. Then use the same idea where nothing looks sorted: a peak in a list, a sorted list that was rotated (the interview question of this page), and the smallest answer that meets a target, such as the smallest van that delivers every parcel in time or the lowest score threshold that flags no more orders than the support team can call. Every speed on this page is measured on this server, among them the rides of one hour found among the 7.7 million rides of January 2019.

**You will learn:** why binary search needs only 23 rounds for 7,688,947 rides, with the formula read out loud; the half-open range [lo, hi) and the loop invariant that makes `lower_bound` right on every edge; why the loop always ends, in two sentences; the closed range [lo, hi] and the rule that the three lines (start, loop, update) must agree; why `mid = lo + (hi - lo) // 2` is written that way (a famous bug in Java, and why Python cannot have it); the first and the last position of a repeated value, which are Python's `bisect_left` and `bisect_right`; the four classic bugs and the smallest lists that expose them; "search on the answer": a binary search over numbers when a yes/no question turns from no to yes only once; search in a rotated sorted list, and why repeated values break it; finding a peak in a list that is not sorted; when sorting first pays for itself, measured.

**Words you need first:**

- **List, position:** a Python **list** holds values in order; each value has a **position** (also called an **index**), counted from 0: in `[2, 5, 5, 9]`, `values[0]` is 2 and `values[3]` is 9. `len(values)` is the number of values, 4.
- **Sorted:** the values never go down from left to right, like the words of a dictionary. `[2, 5, 5, 9]` is sorted; repeats are allowed.
- **Big O:** how the work grows with the size n of the input: O(n) twice the input, twice the time; O(log n) grows by one step each time n doubles ('How fast is your code?'). **Extra space** is the memory a solution needs besides its input.
- **Brute force, edge case, mutant:** **brute force** tries every possibility, slow but clearly right; an **edge case** is an unusual input at the border of what the code expects (an empty list); a **mutant** is a copy of the code broken on purpose, to check that the tests notice ('Drill: two numbers that add up').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Olu, engineer on call:** Two of my night tools search sorted data, and both broke this week. The one that counts the rides of one hour in the month of rides (sorted by pickup time) once skipped the first ride of the hour and once ran until I killed it; the one that finds a time in our alert log, which wraps around like a clock face, says "not found" for times it holds. Please give me binary searches I can trust, with tests that would have caught both bugs. And when the lake goes wrong again, I want to find the first bad night without checking all 31.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps against the clock, watch a random test catch four bugs, run the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from the drills this one continues ('How fast is your code?', 'Drill: two numbers that add up', 'Drill: two pointers on text'), three from phase 08 (sorting a file bigger than memory, the stable sort, the sort-merge join), one from 'Randomness you can repeat' (the seed that the random tests of this page use), and three from further back: the riskiest 5% of the late-delivery model, the B-tree index and prefix sums. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 103` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **sorted** list has values that never go down from left to right; **big O** says how the work grows with the size n of the input; a **pointer** is a variable that holds a position in a list.

**1.** *(review: 'How fast is your code?')* That page's table of growth shapes has a row for O(log n), "logarithmic", the shape of a loop that halves what is left each time. What does ten times the input mean for such a loop?

- A. Ten times the time
- B. Exactly the same time, to the nanosecond
- C. A step or two more
- D. A hundred times the time

**Your answer:**

**2.** *(review: 'Drill: two numbers that add up')* Two sum on a **sorted** list of n numbers (find two that add up to a target). A candidate says: "for each number, I binary search (halve the sorted list at each step) for its partner". What did that page say about this plan?

- A. It is the fastest plan: O(log n) in all
- B. It works, in O(n log n) time and O(1) memory, but two pointers (one at each end, moving in) are O(n) and faster
- C. It is O(n²), no better than trying every pair
- D. It gives wrong answers, because binary search needs all values to be different

**Your answer:**

**3.** *(review: 'Drill: two pointers on text')* An abbreviation checker reads the number `123` digit by digit with the formula number = number × 10 + digit, starting from 0. Which values does `number` take, one after another?

- A. 1, then 12, then 123
- B. 1, then 3, then 6
- C. 100, then 120, then 123
- D. 1, then 2, then 3

**Your answer:**

**4.** *(review: 'Files bigger than memory')* The external sort (sorting data bigger than memory with the disk as helper) cut the month of rides into sorted runs on disk, then merged them with `heapq.merge`. What did its memory grow with?

- A. With the number of rides in the month, n
- B. With n log n
- C. With the size of the finished output file
- D. With the rows of one run (100,000 rows per run took about 95 MB), plus one front row per run during the merge

**Your answer:**

**5.** *(review: 'Python traps that interviewers love')* The rides were sorted by city only, and inside each city they came out in the same order as in the input list. Why?

- A. Python's sort is **stable**: items with equal keys keep the order they had before, and the documentation guarantees it
- B. By chance: another run may give another order inside a city
- C. Python sorts by the ride id as a second key when the cities are equal
- D. Because dictionaries keep the order in which keys were added

**Your answer:**

**6.** *(review: 'pandas, Polars and DuckDB')* When is a **sort-merge join** (sort both tables by the key, then walk through both with two pointers) the right choice instead of a hash join (a dictionary of one table's keys)?

- A. Always: with the sort, it costs O(n + m)
- B. When both sides are already sorted or too big for a dictionary, and for conditions such as `<` that a dictionary cannot look up
- C. Only when every key appears once on each side
- D. Never: databases stopped using it

**Your answer:**

**7.** *(review: 'Randomness you can repeat')* A test compares your function with a slow, clearly right version on 5,000 random lists made by `random.Random(103)`. Why give the random number generator a fixed **seed** (its starting number)?

- A. The same seed gives the same "random" lists on every run, so a list that made the test fail comes back next time, and you can study and fix it
- B. Lists made with a seed are faster to compare
- C. A fixed seed makes the numbers more random
- D. pytest refuses to run tests without a seed

**Your answer:**

**8.** *(review: 'The first model, end to end')* Leo, head of customer support, can call one customer in twenty. How did that page choose the 930 orders to call, out of the 18,603 orders of the exam?

- A. The orders for which `predict()` said "late" at the threshold 0.5
- B. 930 orders picked at random
- C. The 930 orders that travel the longest distance
- D. It sorted the exam orders by the model's probability of "late", riskiest first, and took the top 5%: they held 76 of the 672 late orders, against 33.6 for a random pick

**Your answer:**

**9.** *(review: 'Indexes and query plans')* A B-tree index (PostgreSQL's usual index, a short and wide tree of pages) serves `=`, `<`, `>`, `BETWEEN` and `ORDER BY`, but not `LIKE '%sneaker'` (text that ends with "sneaker"). Why?

- A. A B-tree can store only numbers
- B. The B-tree keeps its values sorted, so a search can go straight to a value or to the start of a range; for text that may begin with anything, there is no place in that order to go to
- C. `LIKE` is not part of SQL
- D. The index is too small for text

**Your answer:**

**10.** *(review: 'Drill: running totals')* The prefix sums P of a list are built once: P[0] = 0, and each next P is the one before plus the next number. After that, what does the sum of the numbers from position i up to position j (j not included) cost?

- A. O(n): a new pass over the list
- B. O(log n): a binary search in P
- C. O(1): one subtraction, P[j] − P[i]
- D. O(j − i): one addition per number in the stretch

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How binary search works and how many rounds it needs; how to write it so that it is right on every edge; the four classic bugs; then three puzzles where nothing looks sorted. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'. Every new word is explained the first time it appears. All the times come from [`time_binary_search.py`](../../labs/103-drill-binary-search-without-mistakes/time_binary_search.py), collected in [`results.md`](../../labs/103-drill-binary-search-without-mistakes/results.md).

### 1. Halving: 23 rounds for 7.7 million rides

Think of the game "I am thinking of a number from 1 to 100; you guess, I say higher or lower". The best first guess is 50: whatever the answer, half the numbers are gone. Then 25 or 75, and so on. Seven guesses always find the number. **Binary search** is that game played on a **sorted** list: look at the middle value, compare it with the **target** (the value you look for), and throw away the half that cannot hold it. "Binary" means "in two": every round cuts what is left in two.

It only works because the list is sorted: if the middle value is smaller than the target, everything to its left is smaller too, so the whole left half can go without being read. On a list that is not sorted, one comparison says nothing about the other values.

**How many rounds?** Each round halves what is left, so the question is how many halvings bring n values down to nothing:

> rounds = ⌈log₂(n + 1)⌉

Read it as: "the number of rounds is the logarithm to base 2 of n plus 1, rounded up". **log₂ x** (the **logarithm** to base 2) answers "2 to what power gives x?": log₂ 8 = 3, because 2 × 2 × 2 = 8; log₂ 1,024 = 10. **⌈ ⌉** means "round up to a whole number" (called **ceiling**): ⌈22.87⌉ = 23. The formula says the same as "the smallest k with 2ᵏ greater than n": k rounds can tell apart 2ᵏ places where the target could go, and a list of n values has n + 1 such places (before the first value, between two values, after the last).

**Worked example, the month of rides.** 'Files bigger than memory' sorted the 7,688,947 good rides of January 2019 by pickup time into the lake (the folder where the pipeline keeps its finished files). log₂(7,688,948) = 22.87, rounded up: **23 rounds**. Check: 2²² = 4,194,304 is too few places, 2²³ = 8,388,608 is enough. A million values need 20 rounds (2²⁰ = 1,048,576). Ten times more values add only three or four rounds, which is the "step or two more" of the growth table in 'How fast is your code?'. We counted the rounds of our loop for 20,005 targets (practice, step 3): on 7,688,947 values, never more than 23 and never fewer than 22; on a million, 19 or 20. A scan from the left (a **linear search**) may read all 7,688,947.

**What it costs:** O(log n) time and O(1) extra space (two or three positions). The price is paid earlier: the data must be sorted, and sorting costs O(n log n) (part 9 measures when that pays).

### 2. Correct by construction: the half-open range and the loop invariant

Most wrong binary searches come from guessing: `mid` or `mid - 1`? `<` or `<=`? Instead, decide one sentence first, then derive every line from it.

**The question.** Not "where is the target?" (it may be missing, or appear three times) but the question that always has exactly one answer:

**lower_bound(values, target)** = the first position whose value is **at least** the target, or `len(values)` if there is none.

With `values = [2, 5, 5, 9]`: target 5 → 1 (the first 5); target 6 → 3 (where 6 would be inserted); target 1 → 0; target 10 → 4, one step past the end. It is what Python's `bisect.bisect_left()` returns.

**The half-open range.** Two positions, `lo` and `hi`, mark the part of the list that is not decided yet: the positions lo, lo + 1, ..., hi − 1. It is written **[lo, hi)**: the square bracket means lo is inside, the round one that hi is not. Python's `range(lo, hi)` and slices `values[lo:hi]` use the same rule. Two nice facts: [lo, hi) holds hi − lo positions, and it is empty exactly when lo == hi. At the start, lo = 0 and hi = len(values): everything is undecided, and hi may be the answer (the place past the end).

**The loop invariant.** A **loop invariant** is a sentence about the variables that is true before the loop starts, stays true after every round, and gives the answer when the loop stops. Ours:

*Every value before position lo is smaller than the target; every value at position hi or later is at least the target.*

At the start it is true because there is nothing before 0 and nothing from len(values) on. Now each line of the code exists only to keep it true:

```python
def lower_bound(values, target):
    lo, hi = 0, len(values)  # everything is undecided: [0, n)
    while lo < hi:  # stop when the undecided range [lo, hi) is empty
        mid = lo + (hi - lo) // 2  # a position inside the range: lo <= mid < hi
        if values[mid] < target:
            lo = mid + 1  # mid is too small, and so is all before it (sorted): skip past mid
        else:
            hi = mid  # values[mid] >= target: mid and all after it are big enough
    return lo  # lo == hi: before it all are smaller, from it on all are at least the target
```

- `lo = mid + 1`: we have seen that values[mid] < target, and the list is sorted, so mid and everything before it are smaller. The sentence "everything before lo is smaller" stays true with lo = mid + 1. Writing `lo = mid` would also keep it true, but would not move lo when mid == lo (part 5).
- `hi = mid`, **not** `mid - 1`: values[mid] is at least the target, so "everything from hi on is at least the target" stays true with hi = mid. But mid may itself be the answer (the first such value), so it must stay at hi, not be thrown away.
- `return lo`: when the loop stops, lo == hi. Before that position all values are smaller, from it on all are at least the target: by definition it is the first position whose value is at least the target.

**Worked example, `lower_bound([2, 5, 5, 9], 5)`:** lo = 0, hi = 4. Round 1: mid = 2, values[2] = 5 is not smaller than 5, so hi = 2. Round 2: mid = 1, values[1] = 5, hi = 1. Round 3: mid = 0, values[0] = 2 is smaller, so lo = 1. Now lo == hi == 1: the first 5 is at position 1. Three rounds, and ⌈log₂ 5⌉ = 3.

**Why the loop always ends: the proof in two sentences.** Inside the loop lo < hi, so lo ≤ mid < hi (part 4 shows why the formula guarantees it). Then `lo = mid + 1` raises lo and `hi = mid` lowers hi, so the size hi − lo shrinks by at least one in every round (in fact to at most half), and a size that is a whole number at least 0 cannot shrink forever.

### 3. The edges: empty, one value, too small, too big, repeated

The invariant handles every edge without a special case. Check them one by one, as an interviewer would:

| Case | Call | What happens | Answer |
|---|---|---|---|
| empty list | `lower_bound([], 5)` | lo = hi = 0: the loop never runs | 0 |
| one value, equal | `lower_bound([7], 7)` | mid = 0, 7 is not smaller: hi = 0 | 0 |
| one value, target bigger | `lower_bound([7], 8)` | mid = 0, 7 < 8: lo = 1 | 1 (past the end) |
| target smaller than all | `lower_bound([2, 5, 5, 9], 1)` | hi moves down to 0 | 0 |
| target bigger than all | `lower_bound([2, 5, 5, 9], 10)` | lo moves up to 4 | 4 = len, not 3 |
| repeated values | `lower_bound([2, 5, 5, 9], 5)` | stops at the first 5 | 1 |

Notice that values[mid] is never read with mid == len(values), because mid < hi ≤ len(values): no `IndexError` (Python's error for a position outside the list) is possible.

**The last position of a repeated value: upper_bound.** Change one sign: `if values[mid] <= target: lo = mid + 1`. Now the invariant reads "everything before lo is at most the target; everything from hi on is bigger", and the answer is the first position whose value is **bigger** than the target: `upper_bound([2, 5, 5, 9], 5)` = 3, right after the last 5. That is Python's `bisect.bisect_right()`. The two together answer the usual follow-up questions:

> count = upper_bound(values, x) − lower_bound(values, x)

Read it as: "how many times x appears is the position right after its last copy minus the position of its first copy". Worked: the 5s of `[2, 5, 5, 9]`: 3 − 1 = **2**. For a value that is missing, both bounds are equal and the count is 0: for 6, 3 − 3 = 0.

- **Is x there?** `i = lower_bound(values, x)`, then `i < len(values) and values[i] == x`. Check `i < len(values)` first: i may be the place past the end.
- **First and last position** (LeetCode's problem 34, *Find First and Last Position of Element in Sorted Array*; LeetCode is the best-known site of interview puzzles): lower_bound, and upper_bound − 1, or −1 for both if x is missing.
- **How many values from low up to high** (high not included): `lower_bound(values, high) − lower_bound(values, low)`. This is Olu's hour of rides: `count_between(times, "2019-01-15 08:00:00", "2019-01-15 09:00:00")`. Times written as `YYYY-MM-DD HH:MM:SS` sort as text in time order, so binary search works on the texts themselves.

**Python already has them.** `bisect.bisect_left(a, x)` is lower_bound and `bisect.bisect_right(a, x)` is upper_bound, written in C (the fast language Python itself is written in). Their documentation states the invariant: for bisect_left, "all e in a[:i] have e < x, and all e in a[i:] have e >= x". Since Python 3.10 they take a `key` function, as `sorted()` does. `bisect.insort(a, x)` inserts x at its place, keeping the list sorted (the search is O(log n), but the insert moves the values after it: O(n)). NumPy's `np.searchsorted(array, x)` is the same search on an array, `side="left"` by default.

### 4. The closed range, and `mid` without overflow

Many textbooks write the other style, the **closed range [lo, hi]**: both ends are candidates, so hi starts at `len(values) - 1`. It is the natural style for "return the position of the target, or −1":

```python
def find(values, target):
    lo, hi = 0, len(values) - 1  # closed range: positions lo..hi, both still candidates
    while lo <= hi:  # [lo, hi] is empty only when lo > hi
        mid = lo + (hi - lo) // 2
        if values[mid] == target:
            return mid  # some position of the target (not necessarily the first)
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1  # mid was checked and is too big: it can go
    return -1
```

Both styles are right. Mixing them is the bug. **The three lines must agree:**

| Style | hi at the start | Loop runs while | When mid is too big |
|---|---|---|---|
| half-open [lo, hi) | `len(values)` | `lo < hi` | `hi = mid` |
| closed [lo, hi] | `len(values) - 1` | `lo <= hi` | `hi = mid - 1` |

In both, `lo = mid + 1` when mid is too small. Pick one style and use it everywhere; this page uses half-open for the bounds (the answer may be len(values), which a closed range cannot hold) and closed for the rotated search of part 7 (which looks at both ends).

**The middle.** `//` is **floor division**: divide and round down to a whole number (7 // 2 = 3).

> mid = lo + (hi − lo) // 2

Read it as: "mid is lo plus half the distance from lo to hi, rounded down". Worked: lo = 4, hi = 9: 4 + 5 // 2 = 4 + 2 = **6**. Rounding down guarantees mid < hi whenever lo < hi, which is what makes `hi = mid` shrink the range. On two positions (lo = 4, hi = 5) mid = 4 = lo: remember this for part 5.

**Why not (lo + hi) // 2?** It gives the same number. But in languages whose whole numbers have a fixed size, such as Java, C and C++ (a Java `int` holds at most 2³¹ − 1 = 2,147,483,647), lo + hi can **overflow**: go past the biggest number and wrap around to a negative one. In 2006 Joshua Bloch wrote that the binary search he had written for Java's standard library (`java.util.Arrays.binarySearch`) had this bug, and that it had waited "for nine years or so" before breaking someone's program: it shows on arrays of 2³⁰ values (about a billion) or more. lo + (hi − lo) // 2 never goes above hi. **Python's whole numbers do not overflow** (they grow as large as memory allows), so in Python both forms are right, and the pure-Python copy of the `bisect` module writes `(lo + hi) // 2`. Say both facts in an interview: it shows that you know where the bug lives. NumPy's fixed-size numbers (`int32`, `int64`) can overflow, so in NumPy code the habit is useful again.

A historical note from the same post: Jon Bentley's book *Programming Pearls* says "While the first binary search was published in 1946, the first binary search that works correctly for all values of n did not appear until 1962."

### 5. The classic bugs, and the random test that catches them

Here are four wrong versions that candidates write. Each is right on most inputs, so a few hand-made examples often miss it:

| Bug | What it does | The smallest list that exposes it (found by the random test) |
|---|---|---|
| **lo = mid** | moves lo to mid instead of mid + 1 | `[0]`, target 2: lo = 0, hi = 1, mid = 0, 0 < 2, lo = 0 again: **the loop never ends** |
| **hi = len − 1 with the half-open loop** | starts hi at the last position but keeps `lo < hi` and `hi = mid` | `[0]`, target 2: the loop never runs and returns 0; the right answer is 1 (past the end). Wrong by exactly one: an **off-by-one** error |
| **stop at any match** | returns mid as soon as values[mid] == target | `[4, 4]`, target 4: mid = 1, returns 1; the first 4 is at 0 |
| **lo <= hi with hi = mid** | mixes the closed loop with the half-open update | `[]`, target 4: lo = hi = 0, the loop runs and reads values[0]: `IndexError`; on other lists, hi = mid = hi forever |

Olu's tool had the first and the third: once it hung (lo = mid), and once it returned a ride from the middle of a group of rides with the same pickup second instead of the first one (stop at any match).

**How the random test catches them.** Compare the function with a slow version that is clearly right, the linear scan "walk from the left to the first value at least the target", on thousands of small random lists. The lists in `smallest_failing_case()` of the practice have 0 to 8 values from 0 to 4, so they are full of repeats, and the targets go from −1 to 5, so some are below and some above every value. Tried from the shortest list up, the first failure is also one of the smallest, which makes it easy to understand (the table above is what it printed). Two details make this work:

- **Small values on purpose.** With values from 0 to 4, repeats are everywhere, and the edges (empty list, one value, a target outside the range) come up in every few hundred tries. Random numbers up to a billion would almost never repeat, and the "stop at any match" bug would pass.
- **A guard against hanging.** A loop that never ends would stop the test run forever. The wrong versions in the practice stop after 200 rounds and raise an error (a binary search on a billion values needs 30 rounds), so the test reports the bug and goes on. In real tests, pytest's plug-in `pytest-timeout` does this from outside; here the guard keeps the file free of extra tools.

The same check against `bisect.bisect_left` is the test of your own lower_bound (5,000 random lists). One more test counts how many values your function reads: a list that counts its reads lets the test fail any solution that reads more than 20 of a million values, so a linear scan that gives the right answers still fails.

### 6. Search on the answer: when a yes/no question turns only once

Binary search needs no list at all. It needs a question with a yes or no answer for each number, that says no, no, ..., no, and then yes for every number from some point on. Such a question is **monotone** (it changes in one direction only). Then the same loop finds the **first yes**: replace "values[mid] ≥ target" with "the question says yes for mid".

```python
def first_true(lo, hi, ok):  # the smallest x in [lo, hi) with ok(x) True, or hi if none
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if not ok(mid):
            lo = mid + 1  # mid says no, and so does every number below it
        else:
            hi = mid  # mid says yes: it may be the first yes
    return lo
```

Interviewers call this **search on the answer** (also "binary search on the answer"): instead of searching a list for a value, you search the range of possible answers for the smallest one that works. It asks the question about log₂ of the range times. Three examples.

**The smallest van.** Parcels must go out in a fixed order (they are sorted by street), and each day one van takes the next parcels while they fit. What is the smallest van capacity, in whole kilograms, that delivers everything within D days? (LeetCode 1011, *Capacity To Ship Packages Within D Days*.) The question "does capacity c finish within D days?" is monotone: a bigger van never needs more days. The answer is at least the heaviest parcel (or that parcel can never go) and at most the sum of all parcels (everything on day one). Worked example, parcels `[3, 2, 2, 4, 1, 4]` (16 kg in all), D = 3, range [4, 17):

| Round | lo, hi | mid | Days needed with a van of mid kg | Yes? |
|---|---|---|---|---|
| 1 | 4, 17 | 10 | 2 (3 + 2 + 2, then 4 + 1 + 4) | yes: hi = 10 |
| 2 | 4, 10 | 7 | 3 | yes: hi = 7 |
| 3 | 4, 7 | 5 | 4 (3 + 2, 2, 4 + 1, 4) | no: lo = 6 |
| 4 | 6, 7 | 6 | 3 (3 + 2, 2 + 4, 1 + 4) | yes: hi = 6 |

lo == hi == 6: **a van of 6 kg**. Four questions instead of up to 13 for trying 4, 5, 6, ... in turn. Each question costs O(n) (one pass over the parcels), so the whole search is O(n log S), where S is the sum of the weights; trying every capacity would be O(n × S).

**The lowest threshold that fits the team.** A model gives each order a **score** between 0 and 1 (higher means more likely late), and the orders with a score at least a **threshold** t are flagged for a phone call. Leo's team can make at most a fixed number of calls ('The first model, end to end' gave him 930 of 18,603). A higher threshold never flags more orders, so "does t flag at most that many?" is monotone. Sort the scores once; the number flagged at t is `len(scores) − lower_bound(scores, t)`, everything from the first score at least t to the end. Then `first_true` over the positions of the sorted scores finds the lowest threshold that fits. On the 20 made-up scores of the practice, with at most 5 calls, it found **0.58**, which flags exactly 5. (The threshold is a real number, but only the scores themselves change the count, so searching the sorted scores is exact. How to choose a threshold by what the two kinds of mistake cost is the subject of 'The threshold is a business decision'.)

**The first bad night.** The lake has 31 nights of January. A check that reads all the data up to night d fails from the first bad night on, and passes before it: monotone. `first_true(1, 32, check_up_to)` finds the first bad night in ⌈log₂ 32⌉ = **5** checks instead of up to 31. The same idea finds the change that broke a program: `git bisect` (a command of git, the tool that keeps the project's history) "uses binary search to find the commit that introduced a bug" (a **commit** is one saved version of the project), asking you "good or bad?" about one commit at a time.

**The trap: a question that is not monotone.** If the answers go no, yes, no, yes, binary search returns some position where no turns into yes, not the first one, and no error tells you. Before using it, say in one sentence why a bigger number can never turn a yes back into a no.

**Real numbers.** When the answer is a real number (a square root, a speed), either search over a finite list of candidates (as with the scores above), or halve a fixed number of times: 60 halvings of a range of length 1 leave a range of 2⁻⁶⁰, below the precision of a Python float.

### 7. A sorted list that was rotated

A **rotated sorted list** is a sorted list cut in two, with the two parts swapped: `[10, 20, 30, 40, 50]` rotated becomes `[40, 50, 10, 20, 30]`. It looks like that for a real reason. Olu's alert log is a **ring buffer**: a fixed block of slots that keeps the last N alerts, writing each new one over the oldest, like the hand of a clock going round. Read from slot 0, the times rise, drop once at the slot written last, and rise again.

The puzzle (LeetCode 33, *Search in Rotated Sorted Array*): find the position of a target in O(log n), the values all different. Finding the cut first and then searching one part works, in two binary searches. One search is enough with this fact:

**Cut any rotated range at mid, and at least one of the two halves, [lo, mid] or [mid, hi], has no cut inside: it is sorted.** The left half is sorted exactly when values[lo] ≤ values[mid]. In a sorted half you can tell with two comparisons whether the target is inside it; if not, it can only be in the other half.

1. If values[mid] == target: found.
2. If the left half [lo, mid] is sorted (values[lo] ≤ values[mid]): if values[lo] ≤ target < values[mid], go left (hi = mid − 1); otherwise go right (lo = mid + 1).
3. Otherwise the right half [mid, hi] is sorted: if values[mid] < target ≤ values[hi], go right; otherwise go left.

This page uses the closed range [lo, hi] here, because steps 2 and 3 read values[lo] and values[hi] as real candidates.

**Worked example, `[40, 50, 10, 20, 30]`, target 20.** lo = 0, hi = 4, mid = 2: values[2] = 10, not 20. Is the left half sorted? values[0] = 40 > 10: no, the cut is there, so the right half [10, 20, 30] is sorted, and 10 < 20 ≤ 30: go right, lo = 3. mid = 3: values[3] = 20: **found at 3**. Target 35, which is missing: at mid = 2 the right half [10, 20, 30] is sorted, but 35 ≤ 30 is false, so it cannot be there: go left, hi = 1. mid = 0: 40, the half [40] is sorted and 35 is not in it: lo = 1. mid = 1: 50, the half [50] is sorted and 35 is not in it: lo = 2. Now lo > hi: **−1**.

**Edges:** the empty list (hi = −1, the loop never runs: −1); one value; a list not rotated at all (every half is sorted: it becomes the ordinary search); a rotation by one. The tests of the practice try every rotation of 400 random lists, with every target from −1 to 61, against `list.index`.

**With repeated values** (LeetCode 81) the fact breaks: in `[1, 1, 1, 2, 1]`, values[lo], values[mid] and values[hi] are all 1, and nothing tells which half holds the 2. The usual fix shrinks the range by one at each end in that case (lo += 1, hi −= 1), which makes the worst case O(n): a list of all 1s with one 2 hidden anywhere must be read value by value. Say that out loud; it is the follow-up.

**The minimum of a rotated list** (LeetCode 153) is the related question: half-open search comparing values[mid] with values[hi]: if values[mid] > values[hi], the cut (and the minimum) is right of mid (lo = mid + 1); otherwise hi = mid. Its position is also the number of steps the list was rotated by.

### 8. A peak in a list that is not sorted

A **peak** is a value bigger than both its neighbours; outside the list counts as "minus infinity", so the first or the last value can be a peak. Neighbours are never equal. The puzzle (LeetCode 162, *Find Peak Element*): return the position of any peak in O(log n). In `[1, 3, 2, 5, 4]` both 3 (position 1) and 5 (position 3) are peaks.

The list is not sorted, yet one comparison still throws away half of it. The invariant: *the range [lo, hi] contains a peak of the whole list.* At the start it is the whole list, which always has a peak (its largest value). At mid, compare values[mid] with its right neighbour values[mid + 1]:

- **values[mid] < values[mid + 1]: the ground rises to the right.** Walk right from mid + 1 while the next value is bigger. The walk must stop somewhere: at a value whose right neighbour is smaller, or at the end of the list (where "minus infinity" is smaller). Where it stops is a peak. It cannot stop beyond hi: either hi is the last position, or the earlier rounds set hi only where the ground falls to the right of it (the other branch). So [mid + 1, hi] holds a peak, and the invariant stays true with lo = mid + 1.
- **Otherwise values[mid] > values[mid + 1]: the ground falls to the right.** By the same walk to the left, mid itself or something on its left is a peak: hi = mid (not mid − 1: mid may be the peak).

When lo == hi, the one position left is a peak. Think of walking in fog on a mountain path: you see only the next step, but if the path rises to the right, a top lies somewhere to the right.

**Worked example, `[1, 3, 2, 5, 4]`:** lo = 0, hi = 4, mid = 2: 2 < 5, the ground rises: lo = 3. mid = 3: 5 > 4, falls: hi = 3. lo == hi == 3: **5 at position 3** is a peak. A walk from the left would have stopped at 3 (position 1), also a peak; any peak is accepted. mid < hi inside the loop, so values[mid + 1] always exists.

This is the trick to say out loud: binary search needs a **reason to throw away half**, not a sorted list. Sorted order is one such reason; "the ground rises this way" is another; a monotone yes/no question is a third.

### 9. What the measurements say

All numbers come from `time_binary_search.py` (practice, step 3), medians of several runs.

**One search in a sorted list of 1,000,000 random numbers:**

| | one search |
|---|---|
| `bisect.bisect_left` (C) | 0.74 µs |
| our `lower_bound` (Python) | 2.62 µs |
| linear scan (Python) | 29.1 ms |

(µs, a microsecond, is a millionth of a second; ms, a millisecond, a thousandth.) The scan was 11,140 times slower than our Python binary search: it reads on average half the list, 500,000 values, against 20. bisect is 3.5 times faster than our loop because the same 20 rounds run in C. Both are O(log n); the constant differs.

**When does sorting first pay?** `sorted()` of the million numbers took **242.6 ms**, the time of about eight scans. Sorting once and then k binary searches costs sort + k × search; k scans cost k × scan. Sorting wins when:

> k > sort ÷ (scan − search)

Read it as: "sorting pays once the number of searches is bigger than the time of the sort divided by what each search saves". Worked: 242.6 ms ÷ (29.14 ms − 0.0007 ms) = 8.3, so from **9 searches** on, sort first. For one search, scan; for a thousand, sorting costs less than the time of nine scans. This is why databases keep indexes sorted all the time (a B-tree) and why the lake was sorted once, at night.

**Olu's hour of rides.** The lake's 7,688,947 pickup times, read into a NumPy array (NumPy is Python's library for big arrays of numbers) as whole seconds: sorted, never going down. Rides from 08:00 up to 09:00 on 15 January: **16,309**, the same by two binary searches and by a scan of every time.

| One count of the rides of one hour | time |
|---|---|
| two `bisect_left` on the NumPy array | 3.9 µs |
| `np.searchsorted` (both bounds in one call, in C) | 1.8 µs |
| NumPy scan of all 7.7 million times (in C) | 16.1 ms |

Even a scan written in C, reading the 7.7 million times as fast as the memory delivers them, was 4,100 times slower than two binary searches (46 reads) run from Python.

### Key terms

| Term | Meaning |
|---|---|
| **Binary search** | Finding a place in sorted data by looking at the middle and throwing away the half that cannot hold it; O(log n) |
| **Target** | The value a search looks for |
| **Logarithm to base 2 (log₂)** | The power of 2 that gives a number: log₂ 8 = 3; how many halvings bring n down to 1 |
| **Ceiling (⌈ ⌉)** | Rounding up to a whole number: ⌈22.87⌉ = 23 |
| **Half-open range [lo, hi)** | The positions lo up to hi − 1: lo inside, hi not; empty when lo == hi |
| **Closed range [lo, hi]** | The positions lo up to hi, both inside; empty when lo > hi |
| **Loop invariant** | A sentence about the variables that is true before the loop, stays true after every round, and gives the answer at the end |
| **Boundary condition** | An input at the edge of what a search must handle: an empty list, one value, a target below or above every value, repeated values |
| **lower_bound** | The first position whose value is at least the target (len if none); Python's `bisect_left` |
| **upper_bound** | The first position whose value is bigger than the target; Python's `bisect_right` |
| **Off-by-one error** | An answer or a loop wrong by exactly one position, such as stopping at len − 1 instead of len |
| **Integer overflow** | A whole number of fixed size going past its largest value and wrapping around; why other languages write lo + (hi − lo) / 2 |
| **Monotone (yes/no question)** | A question whose answer changes only once along the numbers: no, ..., no, yes, ..., yes |
| **Search on the answer** | Binary search over the possible answers for the smallest one that a monotone yes/no question accepts |
| **Rotated array** | A sorted list cut in two with the parts swapped, such as `[40, 50, 10, 20, 30]`; what a ring buffer looks like read from slot 0 |
| **Ring buffer** | A fixed block of slots that keeps the last N items, writing each new one over the oldest |
| **Peak (element)** | A value bigger than both neighbours, outside the list counting as minus infinity |
| **git bisect** | Git's command that finds the change that broke a program by binary search over the saved versions |

### Common mistakes

- Writing `lo = mid` in a loop where mid can equal lo: two positions left, and the loop never ends.
- Mixing the two styles: `hi = len(values) - 1` with `while lo < hi`, or `while lo <= hi` with `hi = mid`.
- Writing `hi = mid - 1` in lower_bound: mid may be the first position, and it is thrown away.
- Returning at the first equal value when the first or the last position is asked for.
- Forgetting that the answer may be len(values), and reading `values[i]` without checking `i < len(values)`.
- Saying "(lo + hi) // 2 overflows in Python": it does not; it overflows in Java, C and C++, and in NumPy's fixed-size numbers.
- Using binary search on a yes/no question that is not monotone: it returns some turning point, not the first one, without an error.
- Testing only with distinct values from a wide range: the bugs with repeats and with edges pass.
- In a rotated list, comparing the target with only one end of a half, or forgetting `=` in `values[lo] <= values[mid]` (with two values left, lo == mid).
- Claiming O(log n) for the rotated search with repeated values: its worst case is O(n).
- Sorting the data for a single search: the sort costs more than the scan it saves (8 scans' worth for a million numbers).

### Read more

- Python documentation, [*bisect: array bisection algorithm*](https://docs.python.org/3/library/bisect.html): `bisect_left`, `bisect_right`, `insort`, the `key` argument, and recipes for searching sorted lists.
- Joshua Bloch, [*Extra, Extra - Read All About It: Nearly All Binary Searches and Mergesorts are Broken*](https://research.google/blog/extra-extra-read-all-about-it-nearly-all-binary-searches-and-mergesorts-are-broken/) (Google Research blog, 2006): the overflow bug in Java's own binary search, and the quote from *Programming Pearls*.
- Wikipedia, [*Binary search*](https://en.wikipedia.org/wiki/Binary_search): the variants (leftmost, rightmost), the count of rounds, and the history since 1946.
- Git documentation, [*git-bisect*](https://git-scm.com/docs/git-bisect): binary search over the history of a project to find the change that broke it.
- NumPy documentation, [*numpy.searchsorted*](https://numpy.org/doc/stable/reference/generated/numpy.searchsorted.html): the same search on arrays, many targets in one call.
- On LeetCode (search by name): *Binary Search* (704), *Find First and Last Position of Element in Sorted Array* (34), *Search in Rotated Sorted Array* (33) and its version with repeats (81), *Find Minimum in Rotated Sorted Array* (153), *Find Peak Element* (162), *Capacity To Ship Packages Within D Days* (1011).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/103-drill-binary-search-without-mistakes/task.py`](../../gym/103-drill-binary-search-without-mistakes/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/103-drill-binary-search-without-mistakes/test_task.py) next to it. The ready parts of the file: `upper_bound`, `count_between` and `contains` (built on your lower_bound), the four wrong versions of theory part 5 with the slow linear search and the random checker, the van problem and the threshold problem (built on your `first_true`), and `main()` with Olu's cases. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. lower_bound, from the invariant (3 min)

Gap 1 is `lower_bound`. Before you type, say the invariant out loud: *everything before lo is smaller than the target; everything from hi on is at least the target.* Then write the start and the loop of theory part 2 (about 7 lines): each line must keep that sentence true. Run only its tests (pytest is the tool that runs the tests; `-k lower_bound` runs only the tests whose name contains `lower_bound`):

```bash
uv run pytest gym/103-drill-binary-search-without-mistakes -k lower_bound
```

Four tests: the edge cases of theory part 3, one by one with a message that names the edge you missed; 5,000 random small lists against Python's `bisect.bisect_left`; texts (times) instead of numbers; and a list of a million values that counts how many of them your function reads: more than 20 fails, so a scan from the left cannot pass even when its answers are right. When `4 passed`, go on.

### 2. Three gaps where nothing looks sorted, against the clock (5 min)

Set a timer for five minutes. The gaps, each with its hint in the file:

2. `first_true(lo, hi, ok)`: the smallest number in [lo, hi) for which the monotone question `ok` says yes, or hi (about 6 lines). It is your lower_bound with `ok(mid)` in place of the comparison (theory part 6).
3. `search_rotated(values, target)`: the closed range [lo, hi] and the rule "one half is always sorted" (about 15 lines, theory part 7).
4. `find_peak(values)`: compare values[mid] with values[mid + 1] and go uphill (about 7 lines, theory part 8).

```bash
uv run pytest gym/103-drill-binary-search-without-mistakes
```

Before you write anything: `14 failed, 2 passed` (the two that pass test the random checker of part 2 of the file, which is ready). When all your lines are right: `16 passed`. Besides the hand-made cases, the tests compare `first_true` with a scan on 3,000 random monotone questions and count how often it asks (at most ⌈log₂(hi − lo + 1)⌉ times), check the van problem against trying every capacity on 500 random cases, try every rotation of 400 random lists against `list.index`, check that `find_peak` returns a real peak on 5,000 random lists, and count the values read on lists of a million.

### 3. Olu's cases, the bugs, and the timings (2 min)

Run the whole file:

```bash
uv run python gym/103-drill-binary-search-without-mistakes/task.py
```

With your lines filled in:

```
lower_bound and upper_bound on [2, 5, 5, 9]
  target  1: lower 0   upper 0
  target  2: lower 0   upper 1
  target  5: lower 1   upper 3
  target  6: lower 3   upper 3
  target  9: lower 3   upper 4
  target 10: lower 4   upper 4
  on an empty list: 0; on [7] with 7: 0
rides from 08:00 up to 09:00 in a tiny sorted lake: 3
in range(7_688_947), 5,000,000 is at position 5,000,000
the classic bugs, and the smallest random case that catches each one:
  bug_lo_becomes_mid           values [0], target 2: right 1, gave LoopNeverEnds
  bug_hi_is_last_position      values [0], target 2: right 1, gave 0
  bug_stops_at_any_match       values [4, 4], target 4: right 0, gave 1
  bug_lo_le_hi_with_half_open  values [], target 4: right 0, gave IndexError
  your lower_bound             no failing case
search on the answer
  smallest x in [0, 100) with x * x >= 50: 8
  parcels [3, 2, 2, 4, 1, 4] in 1 day(s): a van of 16 kg
  parcels [3, 2, 2, 4, 1, 4] in 2 day(s): a van of 9 kg
  parcels [3, 2, 2, 4, 1, 4] in 3 day(s): a van of 6 kg
  parcels [3, 2, 2, 4, 1, 4] in 6 day(s): a van of 4 kg
  scores [0.04, 0.06, 0.07, 0.07, 0.09, 0.12, 0.15, 0.22, 0.32, 0.37, 0.4, 0.42, 0.43, 0.51, 0.54, 0.58, 0.63, 0.65, 0.83, 0.95]
  at most 5 calls: the lowest threshold is 0.58, flagging 5 orders
rotated [40, 50, 10, 20, 30]: 20 at 3, 40 at 0, 35 at -1
a peak of [1, 3, 2, 5, 4]: position 3; of [5]: 0; of [1, 2, 3]: 2
```

Read the bug block as Olu would: each wrong version is caught by a list of at most two values, found by a random test in a fraction of a second. A grader who tries only `[1, 3, 5, 7, 9]` with targets that are in it catches none of the four. In the tiny lake, two of the three rides between 08:00 and 09:00 share the pickup second 08:00:00: "stop at any match" could start the count at the second of them and lose a ride, which is what Olu saw. `range(7_688_947)` stands in for a sorted list of 7,688,947 values without taking their memory: lower_bound needs only `len()` and `values[i]`.

Now the timings. [`time_binary_search.py`](../../labs/103-drill-binary-search-without-mistakes/time_binary_search.py) has its own finished lower_bound, so it works before you fill your gaps. Every time is a **median** (the middle value after sorting) of several runs, because other programs share this server. Part 4 reads the lake file of 'Files bigger than memory' (`data/lake/rides/rides_2019-01.csv`); if you have not made it yet, the script says so and skips that part. It takes about 10 seconds:

```bash
uv run python labs/103-drill-binary-search-without-mistakes/time_binary_search.py
```

Ours:

```
1. One search in a sorted list of 1,000,000 numbers (median of 15 runs; the scan of 5)
   bisect.bisect_left (C)                0.74 µs
   our lower_bound (Python)              2.62 µs
   linear scan (Python)              29140.81 µs
   the scan is 11,140 times slower than our lower_bound, 39,330 times slower than bisect
2. Sorting first: is it worth it? (median of 5 runs)
   sorted() of 1,000,000 random numbers     242.6 ms
   sorting pays for itself after 9 searches (sort / (scan - bisect))
3. Rounds of the loop of lower_bound (a range stands in for the sorted values)
   n = 1,000,000: fewest 19, most 20 rounds; formula ceil(log2(n + 1)) = 20; a scan reads up to 1,000,000 values
   n = 7,688,947: fewest 22, most 23 rounds; formula ceil(log2(n + 1)) = 23; a scan reads up to 7,688,947 values
4. The month's rides, sorted by pickup time (the lake of 'Files bigger than memory')
   read 7,688,947 pickup times in 0.4 s
   sorted, never going down: True
   rides from 08:00 up to 09:00 on 15 January: 16,309 by two searches, 16,309 by a scan
   time of one count (median of 51 runs; the scan of 11):
     two bisect_left on the NumPy array         3.9 µs
     np.searchsorted (binary search in C)       1.8 µs
     NumPy scan of all the times (C)        16141.7 µs
```

We ran it four times: the shortest times moved by up to 40% (bisect from 0.70 to 0.98 µs), the scans by about 7%, and every comparison kept its order; the counts (rounds, rides, the 9 searches) were the same every time ([`results.md`](../../labs/103-drill-binary-search-without-mistakes/results.md)). Yours will differ. What to look at:

- **Part 1:** the same O(log n) loop in C and in Python differs by about 3.5 times; the scan is four orders of magnitude slower (a factor of about 10,000).
- **Part 2:** one sort costs about eight scans, so it pays from the ninth search.
- **Part 3:** the formula of theory part 1 is exact: never more than 23 rounds for 7,688,947 values.
- **Part 4:** a real question on real data: 46 reads against 7.7 million.

### What you built

- `lower_bound`, derived from a loop invariant and right on every edge, with `upper_bound`, `count_between` and `contains` on top: [`gym/103-drill-binary-search-without-mistakes/task.py`](../../gym/103-drill-binary-search-without-mistakes/task.py)
- A random test against a slow search that finds the smallest list exposing each of four classic bugs
- `first_true` for search on the answer (the smallest van, the lowest threshold), the search in a rotated list, and a peak finder, all checked by [`test_task.py`](../../gym/103-drill-binary-search-without-mistakes/test_task.py) against brute force and `bisect`
- The timings: [`labs/103-drill-binary-search-without-mistakes/time_binary_search.py`](../../labs/103-drill-binary-search-without-mistakes/time_binary_search.py)
- An answer for Olu: the two bugs of his tools by name (lo = mid hangs; stopping at any match loses the first ride), tests that catch them on lists of one or two values, and five checks for the first bad night out of 31.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **binary search** looks at the middle of a sorted range and throws away the half that cannot hold the answer; **lower_bound** is the first position whose value is at least the target; **[lo, hi)** is the half-open range of the positions lo up to hi − 1; a **loop invariant** is a sentence that every round of the loop keeps true.

**1.** What do `lower_bound([2, 5, 5, 9], 5)` and `upper_bound([2, 5, 5, 9], 5)` return, and what does their difference mean?

- A. 1 and 3: the first 5 is at position 1, the first value bigger than 5 at position 3, and 3 − 1 = 2 is how many 5s there are
- B. 1 and 2: the positions of the two 5s
- C. 2 and 2: the middle position, twice
- D. 0 and 4: the whole list

**Your answer:**

**2.** In `lower_bound`, when values[mid] is at least the target, the code sets `hi = mid` and not `hi = mid - 1`. Why?

- A. mid may be the answer, the first position at least the target; the invariant "everything from hi on is at least the target" stays true with hi = mid, and mid - 1 would throw the answer away
- B. To make the loop faster
- C. Because Python counts from 0
- D. `hi = mid - 1` would also be right, it is only a matter of style

**Your answer:**

**3.** The wrong version `bug_lo_becomes_mid` writes `lo = mid` instead of `lo = mid + 1`. The random test caught it on `[0]` with target 2. What happens there?

- A. It returns −1
- B. lo = 0, hi = 1, so mid = 0; 0 < 2, so lo = mid = 0 again: nothing changes, and the loop never ends
- C. It reads values[1] and raises an IndexError
- D. It returns 0 instead of 1 and stops

**Your answer:**

**4.** How many rounds does `lower_bound` need at most on the 7,688,947 rides of January 2019?

- A. 13
- B. 20
- C. 22
- D. 23

**Your answer:**

**5.** Why do interview answers write `mid = lo + (hi - lo) // 2` instead of `(lo + hi) // 2`, and does it matter in Python?

- A. In Java, C or C++, lo + hi can overflow (go past the largest whole number of fixed size and become negative), a bug that sat in Java's own binary search for about nine years; Python's whole numbers do not overflow, so there both give the same right answer
- B. `(lo + hi) // 2` rounds the wrong way in Python
- C. `lo + (hi - lo) // 2` is twice as fast
- D. `(lo + hi) // 2` can point outside the list in Python when the list has more than a billion values

**Your answer:**

**6.** `search_rotated([40, 50, 10, 20, 30], 20)`: at the first round, mid = 2 and values[2] = 10. Which half is sorted, and where does the search go?

- A. The left half, because 40 is the first value; it goes left
- B. values[0] = 40 is bigger than 10, so the cut is in the left half and the right half [10, 20, 30] is sorted; 10 < 20 ≤ 30, so the target can only be there: it goes right
- C. Neither half is sorted, so it scans
- D. Both halves are sorted; it goes left first

**Your answer:**

**7.** In `find_peak`, when values[mid] < values[mid + 1], the search sets lo = mid + 1. Why is a peak sure to be on the right?

- A. Because the list is sorted
- B. Because the largest value of a list is always on the right
- C. Because mid is never a peak
- D. The ground rises to the right: walking right while the next value is bigger must stop at a value whose next neighbour is smaller, or at the end of the list, where outside counts as minus infinity; either way that is a peak

**Your answer:**

**8.** `smallest_capacity([3, 2, 2, 4, 1, 4], 3)` returned a van of 6 kg. Why may binary search be used here, and why does the range of capacities start at 4?

- A. Because the parcels are sorted by weight
- B. Because 6 is the average weight
- C. "Does capacity c finish within 3 days?" is monotone (a bigger van never needs more days), and a van smaller than the heaviest parcel, 4 kg, can never carry it
- D. Because the van problem has exactly one answer for each number of parcels

**Your answer:**

**9.** Sorting the million numbers took 242.6 ms, one linear scan 29.1 ms, one binary search under a microsecond. When does "sort first, then binary search" pay?

- A. Always: binary search is faster
- B. Never: the sort costs more than any search
- C. From the second search on
- D. From about the ninth search: 242.6 ÷ (29.14 − 0.0007) = 8.3, so after 9 searches the sort has paid for itself

**Your answer:**

**10.** In the sorted lake, the rides from 08:00 up to 09:00 on 15 January (16,309) were counted in 3.9 µs by two binary searches and in 16.1 ms by a NumPy scan written in C. Why is the scan so much slower although it runs in C?

- A. NumPy converts every time to text first
- B. The scan was not warmed up
- C. The scan reads all 7,688,947 times, while the two searches read about 46 values (23 each): fewer reads beat faster reads
- D. The two searches use several processor cores

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Binary search:** looking at the middle of a sorted range and throwing away the half that cannot hold the answer; O(log n).
- **Loop invariant:** a sentence about the variables that every round of the loop keeps true, and that gives the answer at the end.
- **lower_bound:** the first position whose value is at least the target.
- **Monotone:** a yes/no question whose answer changes only once along the numbers.
- **Edge case:** an unusual input at the border of what the code expects, such as an empty list.

### Coding round (machine learning, AI and data engineering)

**1. Write a binary search that returns the first position of a target in a sorted list, or where it would be inserted. Handle every edge case.**

*Say the invariant first, then write the loop that keeps it. Walk through the empty list, one value, a target below and above every value, and repeats. Say why it ends, and why `lo + (hi - lo) // 2`.*

**2. Search for a value in a sorted array that has been rotated.**

*One half is always sorted. Say how you know which, and the two comparisons. Then the follow-ups: repeated values, and the minimum.*

**3. Find a peak element in an array in O(log n).**

*The array is not sorted. What lets you throw away half? Say the invariant.*

**4. What is the smallest capacity of a van that delivers all parcels, in order, within D days?**

*Search on the answer: name the monotone question, the range, and the cost.*

**5. How do you test a binary search? Which bugs do you look for?**

*Name the classic bugs and the smallest input that exposes each; then the random comparison with a slow version, and a count of the reads.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| DE 171 · AI 441 | Write a binary search on a sorted list | [Interview question 1](#answers-interview-questions), [Theory, parts 1 and 2](#1-halving-23-rounds-for-77-million-rides), [Practice, step 1](#1-lower_bound-from-the-invariant-3-min) |
| ML 64 | Write a correct binary search and handle the edge cases (empty list, one value, target outside the values, repeats) | [Interview questions 1 and 5](#answers-interview-questions), [Theory, parts 3 to 5](#3-the-edges-empty-one-value-too-small-too-big-repeated) |
| ML 30 | Find a peak element; binary search on the answer | [Interview questions 3 and 4](#answers-interview-questions), [Theory, parts 6 and 8](#6-search-on-the-answer-when-a-yesno-question-turns-only-once), [Practice, step 2](#2-three-gaps-where-nothing-looks-sorted-against-the-clock-5-min) |
| ML 31 | Search for a value in a rotated sorted array | [Interview question 2](#answers-interview-questions), [Theory, part 7](#7-a-sorted-list-that-was-rotated), [Practice, step 2](#2-three-gaps-where-nothing-looks-sorted-against-the-clock-5-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 103 | [Drill: binary search without mistakes](phase-09-measuring-models/103-drill-binary-search-without-mistakes.md) | Drill | 7/10 | 9/10 | 2027-04-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 103 · Drill: binary search without mistakes | One search in a sorted list of 1,000,000 numbers: our lower_bound in Python | 2.62 µs (bisect in C: 0.74 µs) | linear scan in Python: 29.1 ms | `uv run python labs/103-drill-binary-search-without-mistakes/time_binary_search.py` |
| N+1 | 103 · Drill: binary search without mistakes | Rides of one hour among 7,688,947 sorted rides: two bisect_left | 3.9 µs, 16,309 rides | NumPy scan of all times: 16.1 ms | `uv run python labs/103-drill-binary-search-without-mistakes/time_binary_search.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 103: drill, binary search without mistakes"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'How fast is your code?', theory part 7 (the table of growth shapes): O(log n) means ten times the input costs "a step or two more", because ten times is a bit more than three doublings, and each doubling adds one halving. This drill measured it: a million values needed 20 rounds, 7.7 million needed 23.
*Why not the others:* A: that is O(n). B: the time does grow, a little. D: that is O(n²).

**2. B.** Taught in 'Drill: two numbers that add up' (the model answer of its two-sum question): one binary search per number is n searches of O(log n), so O(n log n) time with O(1) memory. It is right, but two pointers walk the sorted list once, O(n), and are faster. This page's searches are the building block of that plan.
*Why not the others:* A: it makes n searches, not one. C: each search reads about log₂ n values, not n. D: binary search works with repeated values; lower_bound even finds the first of them.

**3. A.** Taught in 'Drill: two pointers on text', theory part 4: start at 0; the digit 1 gives 0 × 10 + 1 = 1; the digit 2 gives 1 × 10 + 2 = 12; the digit 3 gives 12 × 10 + 3 = 123. Times ten moves the digits one place left, and the new digit fills the ones place.
*Why not the others:* B: that adds the digits (1, 1 + 2, 1 + 2 + 3). C: that would need to know the length of the number first. D: those are the digits, not the number being built.

**4. D.** Taught in 'Files bigger than memory', theory part 6: memory is about one run (the rows per run times the bytes per row: runs of 100,000 rows took about 95 MB in all), and the merge holds only the 77 front rows, one per run. The run size is the knob; the month itself never sits in memory. The merge finds the smallest front row in a **heap** (a structure that keeps the smallest item on top) with about log₂ 77 ≈ 6 comparisons: another halving.
*Why not the others:* A: that is what loading the whole month would cost, ten times the budget. B: n log n is about the comparisons (time), not the memory. C: the output is written to disk row by row.

**5. A.** Taught in 'Python traps that interviewers love', theory part 8: a stable sort keeps items with equal keys in the order they had before, and Python's documentation says "Sorts are guaranteed to be stable". This drill uses the same idea of order among equals: in the sorted lake, rides with the same pickup second sit side by side, and lower_bound finds the first of them.
*Why not the others:* B: stability is guaranteed, not luck. C: Python compares only the key you give it. D: the rides were in a list; dictionaries do not decide the order of a sort.

**6. B.** Taught in 'pandas, Polars and DuckDB', theory part 8: a sort-merge join sorts both sides, O(n log n + m log m), then walks through both with two pointers, O(n + m), with little extra memory; it is the choice when the sides are already sorted or too big for a dictionary, and for conditions like `<`, which a dictionary cannot look up but sorted data can, as this page's lower_bound does.
*Why not the others:* A: the sorts cost O(n log n + m log m); only the walk is O(n + m). C: it handles repeated keys. D: DuckDB and PostgreSQL still choose it when it is cheaper.

**7. A.** Taught in 'Randomness you can repeat', theory part 2: a seed is where the generator's list of numbers starts, so the same seed gives the same "random" lists on every run and every computer. When a random test fails, the failing list comes back next time. This page's checker and tests all use fixed seeds (103, 7, 11, 31, 162...) for that reason.
*Why not the others:* B: a seed does not change the speed. C: it makes the numbers repeatable, not more random. D: pytest needs no seed.

**8. D.** Taught in 'The first model, end to end', theory on scoring: the threshold 0.5 called almost no order late, so the page ranked the orders by probability and took the riskiest 5%, 930 orders, which held 76 of the 672 late ones (2.3 times a random pick's 33.6). This page's `lowest_threshold` asks the same question from the other side: the lowest score threshold that flags no more orders than the team can call.
*Why not the others:* A: at 0.5 the model called only 3 orders late, far fewer than 930. B: a random pick was the comparison, not the choice. C: distance is one input of the model, not its ranking.

**9. B.** Taught in 'Indexes and query plans', theory part 5: a B-tree keeps the values in sorted order, so a search goes from the root down to the right leaf (3 pages among a million rows), and a range is the run of leaves from its start; that is binary search's idea on disk pages. `LIKE '%sneaker'` asks for text whose beginning can be anything, so there is no place in the sorted order to start from.
*Why not the others:* A: B-trees index text too, such as zip codes. C: LIKE is standard SQL. D: size has nothing to do with it; a search for the beginning, `LIKE 'sneak%'`, can use a suitable B-tree.

**10. C.** Taught in 'Drill: running totals', theory part 1: the sum of positions i up to j (j not included) is P[j] − P[i]: everything up to j minus everything before i, one subtraction. Prefix sums answer "how much in this stretch?" in O(1) after O(n) once; binary search on sorted keys answers "where does this stretch start and end?" in O(log n). Olu's count of rides in an hour uses both ideas: two lower_bounds, then a subtraction of positions.
*Why not the others:* A: the pass was done once, when P was built. B: no search is needed: i and j are given. D: that is the cost without prefix sums.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** lower_bound is the first position whose value is at least 5: position 1. upper_bound is the first position whose value is bigger than 5: position 3, the 9. Everything in between, positions 1 and 2, equals 5, so count = 3 − 1 = 2 (theory part 3). For a value that is missing, both are equal: for 6, 3 and 3, count 0.
*Why not the others:* B: upper_bound points right after the last 5, not at it. C: the middle position has nothing to do with the answer. D: those would be the answers for a target below and above every value.

**2. A.** The invariant says everything from hi on is at least the target. values[mid] is at least the target, so hi = mid keeps that true; and mid may be the very first such position, so it must stay at hi, where the loop can end on it (theory part 2). With mid − 1, `lower_bound([5], 5)` would set hi = −1 and return 0 by luck on that list, but on `[2, 5]` it would return 0 instead of 1.
*Why not the others:* B: speed is not the point; correctness is. C: counting from 0 does not decide which update is right. D: in the closed style mid − 1 is right because mid was checked for equality; in lower_bound it loses the answer.

**3. B.** With two positions left (here lo = 0, hi = 1), mid = lo + (hi − lo) // 2 = 0 = lo. values[0] = 0 is smaller than 2, so the code sets lo = mid = 0: nothing changes, and the next round is the same. The copy in the practice stops after 200 rounds with `LoopNeverEnds`; Olu's tool hung (theory part 5). lo = mid + 1 always moves lo.
*Why not the others:* A: it never returns. C: mid = 0 is read every round; position 1 is never read. D: that is the other bug, hi = len − 1, which on `[0]` returns 0.

**4. D.** ⌈log₂(7,688,948)⌉ = ⌈22.87⌉ = 23: 2²² = 4,194,304 places are too few, 2²³ = 8,388,608 are enough. The lab counted the rounds for 20,005 targets: never more than 23, never fewer than 22.
*Why not the others:* A: 13 rounds tell apart only 8,192 places. B: 20 rounds is for a million values. C: 22 is the fewest the lab saw, not the most.

**5. A.** In a language whose whole numbers have a fixed size, lo + hi can pass 2³¹ − 1 and wrap around to a negative number; Joshua Bloch's 2006 post tells how that bug sat in Java's `Arrays.binarySearch` for about nine years and showed on arrays of about a billion values. lo + (hi − lo) // 2 never exceeds hi. Python's whole numbers grow as needed, so in Python both forms give the same right mid; Python's own pure-Python bisect writes `(lo + hi) // 2` (theory part 4).
*Why not the others:* B: both round down the same way for positions, which are never negative. C: the speed is the same. D: Python's numbers do not overflow at a billion or at any size.

**6. B.** The left half is sorted only if values[lo] ≤ values[mid]; here 40 > 10, so the cut is in the left half, and the right half [10, 20, 30] has no cut: it is sorted. 20 lies between its ends (10 < 20 ≤ 30), so the target can only be there: lo = 3, and the next round finds 20 at position 3 (theory part 7).
*Why not the others:* A: being first says nothing; 40 > 10 shows the left half holds the cut. C: one half is always sorted when the values are all different. D: only the right half is sorted here.

**7. D.** The uphill argument of theory part 8: from mid + 1, keep walking right while the next value is bigger. The walk stops at a value whose right neighbour is smaller, or at the last value, whose outside neighbour counts as minus infinity. Either way it stops on a peak, inside [mid + 1, hi]. The list does not need to be sorted.
*Why not the others:* A: the list is not sorted (`[1, 3, 2, 5, 4]`). B: the largest value can be anywhere; in `[9, 1, 2]` it is on the left. C: mid can be a peak; that is why the other branch sets hi = mid, not mid − 1.

**8. C.** Search on the answer needs a monotone yes/no question: if a van of c kg finishes within 3 days, a bigger van does too. The smallest possible answer is the heaviest parcel, 4 kg (a smaller van can never take it), and the largest needed is the sum, 16 kg (everything on day one). Four questions on [4, 17) found 6 (theory part 6).
*Why not the others:* A: the parcels stay in their street order; they are not sorted by weight, and they need not be. B: 6 is not the average weight (16 ÷ 6 ≈ 2.7). D: uniqueness of the answer is not what makes binary search work; monotonicity is.

**9. D.** Sort first, then k searches: 242.6 ms + k × 0.0007 ms; k scans: k × 29.14 ms. The sort wins when k > 242.6 ÷ (29.14 − 0.0007) = 8.3, so from 9 searches on (theory part 9). For one search, scanning is cheaper.
*Why not the others:* A: for one or a few searches, the sort costs more than the scans it saves. B: after 9 searches it has paid for itself, and every further search saves 29 ms. C: two scans cost 58 ms, still far less than the 243 ms sort.

**10. C.** Two lower_bounds read about 2 × 23 = 46 values; the scan compares all 7,688,947 times with both bounds, even in C. Big O beats the constant here: O(log n) against O(n), at 4,100 times. np.searchsorted, the same binary search in C, took 1.8 µs (theory part 9).
*Why not the others:* A: the times were whole seconds in an int64 array, no text. B: every time is a median of 11 or 51 runs. D: both ran on one core; bisect from Python is a single thread.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write a binary search that returns the first position of a target in a sorted list, or where it would be inserted. Handle every edge case.

- **Clarify:** sorted from small to big? Repeats allowed (then which position: first, last, any)? What to return when the target is missing (the insertion point, or −1)? How large can the list be (in Java or C, overflow)?
- **The invariant first:** a **half-open range** [lo, hi); "everything before lo is smaller than the target, everything from hi on is at least the target". That is **lower_bound**, Python's `bisect_left`.

```python
def lower_bound(values, target):
    lo, hi = 0, len(values)  # half-open [lo, hi): all undecided
    while lo < hi:
        mid = lo + (hi - lo) // 2  # lo <= mid < hi
        if values[mid] < target:
            lo = mid + 1  # mid and all before it are too small
        else:
            hi = mid  # mid may be the answer: keep it
    return lo  # first position with values[i] >= target, or len(values)


def index_of(values, target):  # position of the first copy, or -1
    i = lower_bound(values, target)
    return i if i < len(values) and values[i] == target else -1
```

- **Edges out loud:** `[]` → 0 (the loop never runs); `[7]` with 7 → 0, with 8 → 1; a target below all → 0, above all → len (not len − 1); `[2, 5, 5, 9]` with 5 → 1, the first copy. The last copy: change `<` to `<=` (upper_bound, `bisect_right`) and subtract one; the count is upper − lower.
- **Why it ends:** lo ≤ mid < hi, so each round raises lo or lowers hi and hi − lo shrinks; it cannot shrink forever.
- **Why `lo + (hi - lo) // 2`:** in Java, C or C++, lo + hi can **overflow** (Java's own binary search had this bug for about nine years, Bloch 2006); in Python whole numbers do not overflow, so both forms are right, but the habit costs nothing.
- **Complexity:** O(log n) time, ⌈log₂(n + 1)⌉ rounds (23 for 7,688,947 rides, measured), O(1) extra space. Measured on a million numbers: 2.6 µs in Python, 0.74 µs with `bisect`, 29 ms for a linear scan.

#### 2. Search for a value in a sorted array that has been rotated.

- **Clarify:** all values different? (With repeats the worst case changes.) Return the position or −1.
- **Plan:** one binary search on a **closed range** [lo, hi]. At mid, one half has no cut and is sorted: the left one if values[lo] ≤ values[mid]. If the target lies between the ends of the sorted half, go there; else go to the other half.

```python
def search_rotated(values, target):
    lo, hi = 0, len(values) - 1
    while lo <= hi:
        mid = lo + (hi - lo) // 2
        if values[mid] == target:
            return mid
        if values[lo] <= values[mid]:  # left half sorted ("=": lo == mid with two values left)
            if values[lo] <= target < values[mid]:
                hi = mid - 1
            else:
                lo = mid + 1
        else:  # right half sorted
            if values[mid] < target <= values[hi]:
                lo = mid + 1
            else:
                hi = mid - 1
    return -1
```

- **Walk through:** `[40, 50, 10, 20, 30]`, target 20: mid = 2 (10), 40 > 10 so the right half is sorted, 10 < 20 ≤ 30, go right; mid = 3: found.
- **Complexity:** O(log n) time, O(1) space.
- **Follow-ups:** **with repeats** (`[1, 1, 1, 2, 1]`), values[lo] == values[mid] == values[hi] cannot tell the halves apart: shrink both ends by one, worst case O(n). **The minimum** (and how far the list was rotated): half-open search comparing values[mid] with values[hi]; mid > hi means the cut is on the right. **Where it comes from:** a ring buffer read from slot 0, such as a log that keeps the last N events.

#### 3. Find a peak element in an array in O(log n).

- **Clarify:** neighbours never equal; outside the array counts as minus infinity; any peak is fine.
- **Idea:** binary search needs a reason to throw away half, not a sorted array. Invariant: [lo, hi] holds a peak (true at the start: the maximum is one). If values[mid] < values[mid + 1], the ground rises to the right, and walking uphill must end on a peak there: lo = mid + 1. Otherwise mid or something on its left is a peak: hi = mid.

```python
def find_peak(values):
    lo, hi = 0, len(values) - 1
    while lo < hi:
        mid = lo + (hi - lo) // 2  # mid < hi, so values[mid + 1] exists
        if values[mid] < values[mid + 1]:
            lo = mid + 1  # uphill to the right
        else:
            hi = mid  # downhill to the right: mid may be the peak
    return lo
```

- **Walk through:** `[1, 3, 2, 5, 4]`: mid = 2, 2 < 5, lo = 3; mid = 3, 5 > 4, hi = 3; answer 3 (the 5). Position 1 (the 3) would also be correct.
- **Complexity:** O(log n) time, O(1) space. A linear scan for the first value bigger than its right neighbour is O(n).
- **Testing:** check the property (the returned value is bigger than both neighbours), not a fixed position, on thousands of random arrays with distinct neighbours.

#### 4. What is the smallest capacity of a van that delivers all parcels, in order, within D days?

- **Recognize search on the answer:** "the smallest x such that ..." plus a **monotone** check: if capacity c finishes within D days, any bigger capacity does too.
- **Range:** at least max(parcels) (else the heaviest parcel never goes), at most sum(parcels) (one day).
- **The check:** one greedy pass: fill the van in order; when the next parcel does not fit, start a new day. O(n).

```python
def days_needed(parcels, capacity):
    days, load = 1, 0
    for weight in parcels:
        if load + weight > capacity:  # does not fit today: start the next day
            days, load = days + 1, 0
        load += weight
    return days


def smallest_capacity(parcels, d):
    lo, hi = max(parcels), sum(parcels)  # the answer is in [lo, hi]; hi always works
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if days_needed(parcels, mid) <= d:
            hi = mid  # mid works: maybe a smaller one does too
        else:
            lo = mid + 1  # mid is too small, and so is everything below it
    return lo
```

- **Worked:** `[3, 2, 2, 4, 1, 4]`, 3 days: capacities 10 (yes), 7 (yes), 5 (no), 6 (yes): 6. The classic `[1, ..., 10]` in 5 days gives 15.
- **Complexity:** O(n log S), S the sum of weights, against O(n × S) for trying every capacity.
- **The same pattern:** the lowest score threshold that flags at most K orders (the count flagged falls as the threshold rises); the first bad night of a pipeline (a check over the data up to night d fails from the first bad night on: 5 checks for 31 nights); `git bisect` for the change that broke a program; Koko eating bananas, split an array into k parts with the smallest largest sum.

#### 5. How do you test a binary search? Which bugs do you look for?

- **Edge cases by hand:** the empty list; one value (equal, below, above); a target below every value and above every value (the answer len, not len − 1); repeated values (first and last copy); a list of two values (where mid == lo).
- **The classic bugs and the smallest input that exposes each:** `lo = mid` → `[0]`, target 2: never ends; `hi = len − 1` with the half-open loop → `[0]`, target 2: returns 0 instead of 1 (**off-by-one**); stopping at any match → `[4, 4]`, target 4: returns 1, not 0; `while lo <= hi` with `hi = mid` → `[]`: `IndexError`, or hangs. In Java or C, also the **overflow** of lo + hi.
- **Reference comparison:** thousands of small random sorted lists with values from a small range (so that repeats are common) and targets right outside the range, against a linear scan or `bisect.bisect_left`; fixed **seed**, so a failure comes back; try the shortest lists first, so the first failure is small and readable. Our checker found each of the four bugs on a list of at most two values.
- **Guard against hanging:** a timeout (`pytest-timeout`) or a round counter, so a bug that loops forever fails instead of freezing the test run.
- **Test the complexity, not only the answers:** a list that counts reads; on a million values, more than 20 reads means it is not a binary search.

### Answers: practice

Gap 1, `lower_bound` (in place of the `# YOUR CODE` comment and `return 0`):

```python
    lo, hi = 0, len(values)  # everything is undecided: [0, n)
    while lo < hi:  # the undecided range [lo, hi) is not empty
        mid = lo + (hi - lo) // 2  # the middle; lo <= mid < hi, so values[mid] exists
        if values[mid] < target:
            lo = mid + 1  # mid and everything before it are too small
        else:
            hi = mid  # values[mid] >= target: mid may be the answer, so keep it at hi
    return lo  # lo == hi: before it all < target, from it on all >= target
```

Gap 2, `first_true` (in place of `return hi`; lo and hi are its arguments):

```python
    while lo < hi:
        mid = lo + (hi - lo) // 2
        if not ok(mid):
            lo = mid + 1  # mid says no, and so does every number below it
        else:
            hi = mid  # mid says yes: it may be the first yes
    return lo
```

Gap 3, `search_rotated` (in place of `return -1`):

```python
    lo, hi = 0, len(values) - 1  # a closed range: both ends are still candidates
    while lo <= hi:  # the closed range [lo, hi] still has candidates
        mid = lo + (hi - lo) // 2
        if values[mid] == target:
            return mid
        if values[lo] <= values[mid]:  # the left half [lo, mid] is sorted, no cut inside
            if values[lo] <= target < values[mid]:
                hi = mid - 1  # the target can only be in the sorted left half
            else:
                lo = mid + 1
        else:  # the cut is in the left half, so the right half [mid, hi] is sorted
            if values[mid] < target <= values[hi]:
                lo = mid + 1  # the target can only be in the sorted right half
            else:
                hi = mid - 1
    return -1
```

Gap 4, `find_peak` (in place of `return 0`):

```python
    lo, hi = 0, len(values) - 1  # the whole list: it always holds a peak
    while lo < hi:
        mid = lo + (hi - lo) // 2  # mid < hi, so values[mid + 1] exists
        if values[mid] < values[mid + 1]:
            lo = mid + 1  # uphill to the right: a peak lies in [mid + 1, hi]
        else:
            hi = mid  # downhill to the right: mid or something on its left is a peak
    return lo
```

With these lines, `uv run pytest gym/103-drill-binary-search-without-mistakes` says `16 passed`.

Notes:

- In gap 1, `lo = mid` instead of `mid + 1` makes the test of 5,000 random lists hang on `[0]`-like lists; if your run seems stuck, that is the first thing to look at (press Ctrl+C to stop it).
- In gap 2, `first_true(5, 5, ok)` must return 5 without calling `ok`: the loop does not run on an empty range, so this comes for free. The test checks it with a question that would divide by zero.
- In gap 3, `values[lo] <= values[mid]` needs the `=`: with two values left, lo == mid, and the "left half" is the single value at lo, which is sorted. Without it, `search_rotated([3, 1], 1)` goes the wrong way and returns −1.
- In gap 4, comparing with the left neighbour (`values[mid - 1]`) also works if mid is rounded up instead, `lo + (hi - lo + 1) // 2`, with `hi = mid - 1` and `lo = mid`; mixing the two roundings brings back the endless loop of part 5.

---

<!-- nav:start -->
**Previous:** [102 · Overfitting, bias and variance](102-overfitting-bias-and-variance.md) · **Next:** [104 · Drill: metrics from a blank file](104-drill-metrics-from-a-blank-file.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 5 iterations)
<!-- nav:end -->
