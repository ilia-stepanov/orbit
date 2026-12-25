# 025 · Drill: two numbers that add up

`ML` · `Drill` · [Phase 02: One model, end to end](README.md) · 30 minutes

**Goal:** solve the most famous coding-round puzzle the way interviewers want to see it solved: restate the task, ask the clarifying questions, name the odd cases, write the tests first, say the plan out loud, and only then write the code. You already wrote two sum with a dictionary in 'Drill: count things with Python'; here you add what that drill left out: two pointers on a sorted list, three numbers that add up to zero without repeated answers, the variants interviewers swap in, and tests that catch broken code. Every solution is timed on this server at growing sizes.

**You will learn:** a six-step routine for any coding question against the clock, and what to say at each step ("thinking out loud"); what brute force is and why you say it first; what an edge case and a unit test are, how to write the tests before the code, and how to check that your tests are good, by running them against broken versions; two pointers on a sorted list, why they never miss a pair, and why they need no extra memory; 3Sum in O(n²) without repeated triples; four variants: indices or values, counting the pairs, a stream of numbers, the closest sum; what the measurements say about each.

**Words you need first:**

- **Python, list, loop, function:** Python is the programming language of this course. A **list** holds values in order, `[300, 120, 500]`, and each value has a **position** (also called an **index**), counted from 0; a **for loop** repeats the same steps for each value; a **function** is a named piece of code that takes values in and gives a value back.
- **Dictionary:** Python's table of key -> value pairs, built as a **hash map** (the key itself says where it is stored), so finding a key takes about the same short time with 10 keys or a million ('Drill: count things with Python').
- **Two sum:** the puzzle "find two positions in a list whose numbers add up to a target", which you solved in 'Drill: count things with Python' in one pass with a dictionary.
- **Big O:** how the work grows with the size n of the input. O(n): twice the input, twice the time; O(n log n): a little more than twice (sorting); O(n²): four times (every pair).
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).
- **Baseline:** the simplest solution that works, which every better one must beat ('The first prediction').

> **From Sam, finance:** Our payment provider does not pay us order by order. Once a day it sends one bank transfer that covers two or three payments, and the bank statement shows only the total. I have yesterday's 2,000 payments and two transfers, and I need to know which payments each transfer covers. Please write it with tests: if we match the wrong payments, money is booked to the wrong orders, and I have to explain that to the auditors.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Write your test cases first, fill three gaps against the clock, run Sam's statement and the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Six come from 'Drill: count things with Python', which this drill continues: two sum with a dictionary, hashable keys, Counter, big O. Two come from 'The first prediction' (how its label was tested), and two from further back: what a clear instruction to a model must say, and how the client's tests produced errors on demand. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 025` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **dictionary** is Python's table of key -> value pairs; **target** is the sum we look for; a **test** is a small program that checks another program on inputs whose right answer is known.

**1.** *(review: 'Drill: count things with Python')* In the one-pass two sum, the loop first checks whether `target - number` is in the dictionary `seen`, and only then stores the number: `seen[number] = j`. What goes wrong if you swap the two steps (store first, then check)?

- A. Nothing: the order of the two lines does not matter
- B. The function becomes O(n²)
- C. It can no longer find pairs with negative numbers
- D. A number can pair with itself: for the list `[5]` and the target 10, it finds 5 in `seen` and returns the position 0 twice, (0, 0)

**Your answer:**

**2.** *(review: 'Drill: count things with Python')* Two sum with two loops inside each other (every pair is tried) took 22.5 ms for 1,000 numbers, 94.5 ms for 2,000 and 390 ms for 4,000, on lists with no answer. About how long would 8,000 numbers take?

- A. About 1.6 seconds
- B. About 0.8 seconds
- C. About 0.6 seconds
- D. About 0.4 seconds

**Your answer:**

**3.** *(review: 'Drill: count things with Python')* To collect the triples it finds, a program does `found = set()` and then `found.add([-1, 0, 1])`. Python stops with `TypeError: unhashable type: 'list'`. Why, and what is the fix?

- A. A set can hold only numbers; keep the triples in a list instead
- B. A key of a set or a dictionary must never change, so that its **hash** (the number computed from it, which says where it is stored) stays the same; a list can change, a tuple cannot: write `found.add((-1, 0, 1))`
- C. The list must be sorted before it can be added
- D. A set needs `found.append(...)`, not `add`

**Your answer:**

**4.** *(review: 'Drill: count things with Python')* `seen = Counter()` makes an empty **Counter** (a dictionary made for counting). What does `seen[7]` give, if 7 was never added?

- A. 0, without an error: a Counter treats a missing key as a count of 0
- B. `KeyError`, as a plain dictionary does
- C. `None`
- D. 7

**Your answer:**

**5.** *(review: 'Drill: count things with Python')* A solution first sorts the list of n numbers, then walks through it once. What is its time complexity, in **big O** (how the work grows with n)?

- A. O(n), because the walk is the main part
- B. O(n²), because there are two steps
- C. O(n + n), which cannot be simplified
- D. O(n log n): the sort costs n log n and the walk n; only the part that grows fastest is kept

**Your answer:**

**6.** *(review: 'Drill: count things with Python')* A dictionary finds a key in about the same time with 10 keys or 10 million: O(1) "on average". When is a lookup NOT that fast?

- A. When the keys are numbers instead of text
- B. When the dictionary has more than a million keys
- C. When many keys land on the same slot (a **collision**), for example keys made to collide on purpose: the lookup then walks through all of them, O(n) in the worst case
- D. Never: a dictionary is always O(1)

**Your answer:**

**7.** *(review: 'The first prediction')* The function `add_late_label()` (it marks an order late or on time by comparing the days) is tested on four made-up orders. Two of them arrive at 15:00 on the promised day and at 00:05 the day after. Why exactly these two?

- A. They are the most common delivery times in the data
- B. They sit right on the boundary of the rule: comparing minute by minute instead of day by day would call the first one late, and a mistake in the other direction would call the second one on time
- C. Tests must always use times near midnight
- D. They were picked at random with a fixed seed

**Your answer:**

**8.** *(review: 'The first prediction')* The label "late" was computed in Python, and then counted again with a separate SQL query (a question to the database). Both gave 6,534. Why do the work twice?

- A. The SQL query is faster, so it replaces the Python code
- B. Two ways written separately rarely make the same mistake, so when they agree, a mistake in either one is unlikely; when they disagree, one of them is wrong
- C. The database cannot store a label made in Python
- D. To measure which of the two is faster

**Your answer:**

**9.** *(review: 'Prompting techniques')* Orbit's refund rule says "no more than 30 days after delivery". What does that page say a clear instruction to the model must include?

- A. The rule in as few words as possible, so that the model is not confused
- B. Only the usual case: the model guesses the rest correctly
- C. Exactly what to do in the **edge cases** (the unusual cases at the border of the rule): "no more than 30 days" includes day 30, while "more than 15 minutes" does not include exactly 15
- D. A list of all the customers who asked for refunds

**Your answer:**

**10.** *(review: 'A client that survives errors')* The tests of `ModelClient` (the client that retries failed requests) need no real server: `httpx.MockTransport` is a fake network, where a small function of the test plays the server. What does that give the tests?

- A. Every failure the test needs (a 503, a broken connection, a good answer) happens on demand, fast and the same way on every run, so each rule of the client can be checked
- B. The tests run on the graphics card
- C. The real server gets fewer requests, so it stays fast for the users
- D. The tests can skip checking the answers

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

How to work through a coding question against the clock, how to test it, and four ways to solve two sum and its family. Every new word is explained the first time it appears.

### 1. The routine: six steps before and around the code

In a **coding round** (an interview of 45 to 60 minutes in which you solve one or two puzzles while an engineer watches), the interviewer grades how you work, not only whether the code runs at the end. A candidate who types in silence and gets it right shows less than one who explains, catches their own mistake and tests. The routine that interview guides describe, with a typical share of a 45-minute round:

| Step | What you do | What you say, for two sum | Minutes |
|---|---|---|---|
| 1. **Restate** | Say the task in your own words | "So I get a list of whole numbers and a target, and I return the positions of two numbers that add up to it." | 1 |
| 2. **Clarify** | Ask the questions whose answers change the code | "Positions or values? Can the list be empty? Can there be no answer, and what do I return then? Several answers? Negative numbers? Is the list sorted? How long can it be?" | 2 to 3 |
| 3. **Examples and edge cases** | Write two or three small examples with their answers, including the odd ones | "`[2, 7, 11, 15]`, target 9: (0, 1). `[5]`, target 10: no answer, one 5 cannot be used twice. `[5, 5]`, target 10: (0, 1)." | 2 |
| 4. **Plan out loud** | Say the brute force with its complexity, then the better idea and its complexity, and agree before coding | "Trying every pair is O(n²). With a dictionary of the numbers I have seen, I need one pass: O(n) time, O(n) memory. Shall I code that?" | 3 to 5 |
| 5. **Code** | Write it, still talking: why each line | "I check for the partner before I store the number, so a number never pairs with itself." | 10 to 15 |
| 6. **Test** | Run your examples through the code by hand or for real, and fix what fails | "`[5]`: seen is empty, partner 5 is not there, store 5, end of list: None. Right." | 5 |

The rest of the time goes to the introduction, a harder follow-up ("and with three numbers?") and your questions to the interviewer.

**A clarifying question** is a question about the task that you ask before solving it, because its answer changes the solution. A good one is concrete: "If two pairs add up to the target, may I return either?" A vague one ("any constraints?") wastes the minute.

**Thinking out loud** means saying what you do and why, while you do it: "I am moving the left pointer, because the sum is too small and only a bigger number can help." It lets the interviewer follow you, give a hint before you lose ten minutes, and give you credit for a good idea even if the code is not finished. Long silence is a common way to fail a round that you could have passed.

**Brute force** means trying every possibility: for two sum, every pair of positions. It is slow, O(n²), but it is clearly right. Say it first, with its complexity, for three reasons: it shows that you understood the task; it is the **baseline** that your better idea must beat (the same idea as in 'The first prediction'); and it becomes the reference that your tests compare the fast version with (part 3).

### 2. Two sum, the reminder, and what it does not tell you

In 'Drill: count things with Python' you wrote the one-pass version:

```python
def two_sum(numbers, target):
    seen = {}  # number already passed -> its position
    for j, number in enumerate(numbers):  # enumerate gives the position j too
        partner = target - number
        if partner in seen:  # checked BEFORE storing: no number pairs with itself
            return (seen[partner], j)
        seen[number] = j
    return None
```

O(n) time, O(n) memory: it trades memory for time. This page does not ask you to write it again: it is ready in the practice file as the reference. Three questions the code alone does not answer, and that interviewers ask:

- **Positions or values?** The classic version (LeetCode's *Two Sum*, the best-known site of interview puzzles) asks for positions and promises exactly one answer. If the task asks for the two *values*, you may sort the list, and part 4 opens up. If it asks for positions, sorting moves the numbers away from their positions, so you must remember them (part 6).
- **Which answer, if there are several?** Our function returns the first pair it completes. Sam's statement shows why this question matters (practice, step 3): 36 different pairs of payments add up to the same transfer.
- **What if there is none?** Return `None`, raise an error, or return `(-1, -1)`? Agree on it; a test needs to know.

The same pairs can be found in SQL: join the table with itself, `JOIN payments b ON a.amount + b.amount = 64463 AND a.id < b.id`. The `<` keeps each pair once and never pairs a row with itself, exactly like `i < j` in the loops ('Joins and their traps').

### 3. Edge cases, and tests written first

An **edge case** is an input at the border of what the code expects, where code breaks most often. A **unit test** is a small test that checks one unit (usually one function) on one input whose right answer is known, with an `assert` line ("this must be true": `assert two_sum([5], 10) is None`). pytest finds every function whose name starts with `test_` and runs it; a test fails when one of its `assert` lines is false.

**The edge cases of two sum**, the list to say in an interview:

| Edge case | Example | What can go wrong |
|---|---|---|
| empty list | `[]`, target 10 | code that reads `numbers[0]` crashes |
| one number | `[5]`, target 10 | the 5 pairs with itself |
| the same value twice | `[5, 5]`, target 10 | code that forbids equal *values* instead of equal *positions* misses it |
| negative numbers and zero | `[-3, 8]`, target 5; `[0, 0]`, target 0 | code that skips numbers bigger than the target, or treats 0 as "nothing" |
| the pair at the very start or end | `[4, 1, 2, 6]`, target 10 | a loop that stops one step early; `if seen.get(partner):` is false when the partner sits at position 0 |
| no pair at all | `[1, 2, 3]`, target 100 | what to return must be agreed |
| several pairs | `[1, 9, 2, 8]`, target 10 | which one to return must be agreed |
| huge numbers | sums above about 2.1 billion | Python's whole numbers have no limit, but in Java or C++ a normal `int` overflows (in Java it wraps around to a negative number; in C++ the result is undefined) |
| amounts with a decimal point | 0.10 + 0.20 | in Python `0.1 + 0.2 == 0.3` is `False` (the sum is 0.30000000000000004): store money as whole cents, as the database stores prices as exact `numeric` ('Meet the data: load the shop into Postgres') |
| a very long list | 10 million numbers | the dictionary needs memory; two pointers need none (part 4) |

**Tests first.** Writing the tests before the code is called **test-driven development** (TDD): write a test that fails, because the code does not exist yet ("red"); write the code until it passes ("green"); then tidy the code while the tests keep you safe ("refactor"). In an interview, step 3 of the routine is this: your examples with their answers *are* the tests, written before the code. The practice makes you do it for real: you write the cases first, as a list of `(numbers, target, has_pair)`.

**Are your tests good?** A test that passes proves something only if it would fail on wrong code. One way to check is to break the code on purpose and see whether a test notices: change one detail, run the tests, and if they still pass, a test is missing. A broken copy is called a **mutant**, and the method **mutation testing**; tools such as mutmut do it automatically for Python. The practice gives you six mutants of two sum, each wrong on one edge case of the table above, and your cases must make every one of them fail.

**The reference comparison.** Brute force is slow but clearly right, so it can judge the fast version: run both on thousands of small random lists and compare the answers. The tests of the practice do this, for example on 2,000 random sorted lists for the two-pointer version and 300 random lists for 3Sum. Small random inputs find mistakes that nobody thought of, because they hit the odd cases (an empty list, repeated values) again and again. Generating such inputs automatically is called **property-based testing**; the Python library Hypothesis does it. 'Test the pipeline' goes further, with tests for whole programs.

### 4. Two pointers on a sorted list

If the list is **sorted** (from small to big), two sum needs no dictionary. Put one pointer on the smallest number (the left end) and one on the biggest (the right end). A **pointer** here is a variable that holds a position. Then repeat:

- if the two numbers add up to the target: found;
- if the sum is too small: move the left pointer one step right (to a bigger number);
- if the sum is too big: move the right pointer one step left (to a smaller number);
- stop when the pointers meet: there is no pair.

Worked example, `[1, 3, 4, 6, 9]` (positions 0 to 4), target 12: 1 + 9 = 10, too small, left moves to 3; 3 + 9 = 12: found, positions (1, 4). With target 8: 1 + 9 = 10, too big, right moves to 6; 1 + 6 = 7, too small, left moves to 3; 3 + 6 = 9, too big, right moves to 4; 3 + 4 = 7, too small, left moves; the pointers meet: no pair (check: 8 would need 1 + 7, 3 + 5, 4 + 4 with two 4s, or 6 + 2, and none of these is there).

**Why it never misses a pair.** When 1 + 9 = 10 is too small for 12, 9 is the biggest number still in play, so 1 plus *any* number left is at most 10: the 1 is in no pair, and throwing it away loses nothing. When the sum is too big, the same holds for the right number: it is too big even with the smallest number left. Each step rules out one number for good, so after at most n − 1 steps every number has been ruled out or the pair is found. A rule that stays true at every step ("every pair that adds up to the target lies between the two pointers") is called a **loop invariant**.

Cost: **O(n) time and O(1) memory** (two positions, whatever the size of the list). We measured it: on a sorted list of a million numbers with no answer, **86.6 ms** and **96 bytes** of new memory, against **356 ms** and **82.5 MB** for the dictionary (practice, step 3). The dictionary's 82.5 MB is its table (about 42 MB for a million keys) plus one number object for each position it stores (28 bytes each), plus the old table while the table grows.

**If the list is not sorted,** you can sort it first, but the sort costs O(n log n) and, if positions are asked for, you must sort the positions instead of the numbers: `order = sorted(range(len(numbers)), key=numbers.__getitem__)` gives the positions in the order of their numbers (`key=numbers.__getitem__` means "compare position p by `numbers[p]`"). Measured on a million numbers: **756 ms** and **56 MB**, slower than the dictionary. So on an unsorted list the dictionary wins on time; two pointers win when the list is already sorted, or when memory is tight.

### 5. 3Sum: three numbers that add up to zero

The follow-up: *"Find all the different triples of numbers in the list that add up to zero."* Different means different as values: in `[-1, 0, 1, 2, -1, -4]`, the triple −1, 0, 1 can be made with either of the two −1s, but it is reported once.

**Brute force:** three loops, every triple of positions, O(n³), and a set of sorted tuples to remove repeats. On 400 numbers: **1,389 ms**.

**The idea:** fix the first number, then the other two must add up to *0 minus the first*: a two sum on the rest of the list. Sort the list once (O(n log n)), and for each first number walk two pointers over the numbers after it (O(n) each): **O(n²) time**, no extra memory besides the sorted copy. On 400 numbers: **7.7 ms**, 180 times faster.

**Repeats, the part people get wrong.** Because the list is sorted, equal values sit next to each other, so repeats can be skipped as you go:

- **the first number:** if it equals the one before it, skip it: its triples were all found already;
- **after a find:** move both pointers in, then keep moving the left one while it shows the same value as before, so the same pair of values is not found again.

Worked example: `[-1, 0, 1, 2, -1, -4]` sorted is `[-4, -1, -1, 0, 1, 2]`.

- First number −4: the other two must make 4. The pointers start at −1 and 2: sum 1, too small; left moves to −1 (1), then 0 (2), then 1 (3): all too small; the pointers meet. Nothing.
- First number −1 (position 1): the other two must make 1. −1 + 2 = 1: found **(−1, −1, 2)**. Both pointers move in, to 0 and 1: 0 + 1 = 1: found **(−1, 0, 1)**. The pointers meet.
- First number −1 again (position 2): equal to the one before, **skipped**. Without the skip, it would find (−1, 0, 1) a second time.
- First number 0: the other two must make 0. 1 + 2 = 3, too big; the pointers meet.

The answer: `[(-1, -1, 2), (-1, 0, 1)]`. Why the second skip is needed: in `[-2, 0, 0, 2, 2]`, after finding (−2, 0, 2) with the first 0 and the last 2, the pointers move to the second 0 and the first 2, which make the same triple again unless the left pointer skips the repeated 0.

**Another O(n²) way:** for each first number, a two sum with a set of seen numbers, and a set of results to drop repeats. Measured: about as fast at small sizes and 1.6 times slower at 4,000 numbers (1,036 ms against 647 ms), with extra memory. Can it be done faster than n²? For decades, researchers believed no algorithm could be much faster; algorithms a little faster than n² have been found since (Wikipedia's page *3SUM* follows the record), but in an interview O(n²) is the expected answer.

### 6. The variants interviewers swap in

When you solve the base version quickly, the interviewer changes one detail. Each change has a known answer:

**Return values instead of positions.** Sort, then two pointers: O(n log n) time, no dictionary. Or the dictionary version, returning `(partner, number)`.

**Return positions from an unsorted list, with little memory.** Sort the positions by their numbers (part 4), then two pointers, then put the two positions back in order. That is what Sam's script does with `two_sum_sorted()`.

**Count the pairs.** *"How many pairs of positions add up to the target?"* For each number, every earlier copy of its partner makes one new pair, so keep a **Counter** (a dictionary made for counting; a missing key counts as 0) of the numbers seen so far:

```python
seen = Counter()
pairs = 0
for number in numbers:
    pairs += seen[target - number]  # each earlier partner makes one pair with this number
    seen[number] += 1
```

Worked example, `[5, 5, 5]`, target 10: the first 5 finds no earlier 5 (pairs 0); the second finds one (pairs 1); the third finds two (pairs 3). The pairs are (0, 1), (0, 2) and (1, 2): three, which is 3 × 2 ÷ 2, "3 numbers, each paired with the 2 others, each pair counted from both sides, so halved". O(n) time. Measured on 4,000 numbers: two loops **688 ms**, the Counter **1.2 ms**.

**A stream of numbers.** *"Numbers arrive one at a time, and between them someone asks: do two of the numbers so far add up to t?"* A **stream** is data that keeps arriving, so you never hold "the whole list". Two designs:

| Design | `add(number)` | `has_pair(t)` | Memory |
|---|---|---|---|
| Keep a Counter of the values | O(1): count it | O(u): walk the u different values, look up each partner | O(u) |
| Keep a set of every pairwise sum | O(u): add the new number to each value seen | O(1): look up t | O(u²) |

The partner of a value must be there, and if it is the *same* value, it must have arrived twice. The clarifying question decides: are there more additions or more questions? Measured with the first design: adding a million numbers **303 ms** (631,523 different values), one question that finds no pair **110 ms**. With the second design, each new number would be added to every value seen before it: about 200 billion additions for this stream (631,523 × 631,522 ÷ 2), hours of work.

**The closest sum.** *"No pair may add up exactly; return the sum closest to the target."* Sort, then two pointers, and remember the best sum seen; move the pointers by the same rule as before (too small: left moves; too big: right moves). Worked example, `[1, 4, 9, 12]`, target 15: 1 + 12 = 13 (2 away, best so far), too small; 4 + 12 = 16 (1 away, new best), too big; 4 + 9 = 13 (2 away), too small; the pointers meet. Answer 16. O(n log n) for the sort, then O(n). On a million numbers: **329 ms**. *3Sum closest* is the same walk inside the loop over the first number.

Other relatives you may meet: four numbers (*4Sum*: one more loop, O(n³)), pairs with a given *difference* (a set of seen numbers, or two pointers moving in the same direction), and two sum on data that does not fit into memory (sort it on disk, then walk two pointers through the file; 'Drill: count things with Python' showed the other way, splitting by hash).

### 7. What the measurements say

All times are medians (the middle value after sorting several runs) from [`time_two_sum.py`](../../labs/025-drill-two-numbers-that-add-up/time_two_sum.py), on lists with no answer, so that each solution does all its work:

| n numbers | brute force | dictionary | sort + pointers | pointers on a sorted list |
|---|---|---|---|---|
| 1,000 | 31.7 ms | 0.11 ms | 0.23 ms | 0.09 ms |
| 2,000 | 112.6 ms | 0.23 ms | 0.50 ms | 0.15 ms |
| 4,000 | 463.2 ms | 0.56 ms | 1.17 ms | 0.33 ms |
| 8,000 | 1,915.8 ms | 1.23 ms | 2.58 ms | 0.67 ms |
| 100,000 | | 20.2 ms | 44.4 ms | 8.3 ms |
| 1,000,000 | | 356 ms | 756 ms | 87 ms |

- **Brute force** grows four times per doubling (463 to 1,916 ms: 4.1 times), as O(n²) says. At a million numbers it would try 500 billion pairs: about eight hours at this speed (8,000 numbers make 32 million pairs in 1.9 s).
- **The dictionary** grows about twice per doubling at small sizes. From 100,000 to a million it took 18 times longer for 10 times the numbers: the table no longer fits into the processor's small fast memory (its **caches**), the effect that 'Drill: count things with Python' measured too. Big O counts steps, not nanoseconds.
- **Two pointers on a sorted list** are the fastest and use no memory, but only because someone else paid for the sorting. Sorting first (the "sort + pointers" column) doubles the dictionary's time.

3Sum on random numbers between −10,000 and 10,000:

| n numbers | different triples | brute force | sort + pointers | sets |
|---|---|---|---|---|
| 100 | 7 | 20.3 ms | 0.4 ms | 0.5 ms |
| 200 | 51 | 161.8 ms | 1.4 ms | 1.9 ms |
| 400 | 394 | 1,388.5 ms | 7.7 ms | 9.1 ms |
| 1,000 | 6,076 | | 42.9 ms | 46.8 ms |
| 2,000 | 43,749 | | 161.2 ms | 212.3 ms |
| 4,000 | 299,296 | | 647.1 ms | 1,035.5 ms |

Brute force grows about eight times per doubling (162 to 1,389 ms: 8.6 times): O(n³), since twice the numbers make 2 × 2 × 2 = 8 times the triples. Sort + pointers grows four times (161 to 647 ms: 4.0 times): O(n²). The script checks that all three ways return exactly the same triples.

### Key terms

| Term | Meaning |
|---|---|
| **Coding round** | An interview in which you solve a programming puzzle while an engineer watches and asks questions |
| **Restate / clarifying question** | Saying the task in your own words / a question about the task whose answer changes the solution |
| **Thinking out loud** | Saying what you do and why while you do it, so the interviewer can follow and help |
| **Brute force** | Trying every possibility, such as every pair; slow but clearly right, the baseline and the reference for tests |
| **Edge case** | An unusual input at the border of what the code expects: an empty list, one number, a repeated value, a negative number, zero |
| **Unit test** | A small test that checks one function on one input with a known answer, using assert |
| **Test-driven development (TDD)** | Writing a failing test first (red), then the code that passes it (green), then tidying the code (refactor) |
| **Mutant / mutation testing** | A copy of the code broken on purpose / checking that the tests fail on each such copy |
| **Reference comparison** | Running the fast solution and the brute force on many small random inputs and comparing the answers |
| **Property-based testing** | Generating many inputs automatically and checking a rule on each, as the library Hypothesis does |
| **Pointer** | A variable that holds a position in a list |
| **Two pointers** | Two positions in a sorted list, one at each end, moving towards each other; O(n) time, O(1) memory |
| **Loop invariant** | A rule that stays true at every step of a loop, such as "every pair that adds up lies between the pointers" |
| **3Sum** | The puzzle of finding all the different triples that add up to zero; sort plus two pointers, O(n²) |
| **Stream** | Data that keeps arriving one item at a time, so the whole list is never available at once |
| **Overflow** | A sum too big for a fixed-size number (Java's int wraps around, in C++ the result is undefined); Python's whole numbers have no limit |

### Common mistakes

- Starting to type before asking anything. Two minutes of questions ("positions or values? sorted? no answer?") decide which solution is right.
- Storing the number before looking for its partner: one 5 then "pairs" with itself for the target 10.
- Forbidding a partner with the same *value* instead of the same *position*: `[5, 5]` with target 10 then has no answer.
- Writing `if seen.get(partner):` to ask "is it there?": position 0 counts as false. Write `if partner in seen:`.
- Sorting the list and returning positions from the sorted copy, when the task asks for the original positions.
- Two pointers on a list that is not sorted: the rule "too small, move left" is then wrong.
- 3Sum with a set of results but without skipping repeated values: correct, but slower and more memory; or skipping too eagerly, for example skipping equal values *before* using the first one, which loses (−1, −1, 2).
- Comparing amounts with decimal points for equality: `0.1 + 0.2 == 0.3` is `False`. Use whole cents.
- Tests that only check the usual case. A test set is good when broken versions fail it.
- Saying "O(n)" without the memory: the dictionary is O(n) time *and* O(n) memory; two pointers on a sorted list are O(1) memory.

### Read more

- Tech Interview Handbook, [*Coding interview techniques*](https://www.techinterviewhandbook.org/coding-interview-techniques/): the steps of a coding round, with what to say at each one.
- Tech Interview Handbook, [*Coding interview cheatsheet*](https://www.techinterviewhandbook.org/coding-interview-cheatsheet/): what to do before, during and after coding, as a checklist.
- pytest documentation, [*Get started*](https://docs.pytest.org/en/stable/getting-started.html): how tests are found and how assert works.
- Wikipedia, [*3SUM*](https://en.wikipedia.org/wiki/3SUM): the problem, the O(n²) algorithm, and the research on going faster.
- Python wiki, [*TimeComplexity*](https://wiki.python.org/moin/TimeComplexity): the cost of every operation on lists, dictionaries and sets.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/025-drill-two-numbers-that-add-up/task.py`](../../gym/025-drill-two-numbers-that-add-up/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/025-drill-two-numbers-that-add-up/test_task.py) next to it. The ready parts of the file: two sum by brute force and with a dictionary (the reference), the closest sum, the stream, and Sam's statement. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The routine on paper, then your test cases (3 min)

Take Sam's task as an interview question: *"Given the payments in cents and the amount of one transfer, find two payments that add up to it."* Out loud, or on paper, in two minutes:

1. **Restate** it in one sentence.
2. Write three **clarifying questions** (questions whose answer changes the code). Compare with the list in [theory part 2](#2-two-sum-the-reminder-and-what-it-does-not-tell-you).
3. Write the **edge cases** (unusual inputs where code breaks): at least an empty list, one number that would need itself, the same value twice, a negative number, a pair that uses the first and the last number, no pair at all.

Now turn the edge cases into tests, before writing any new code. Gap 1 of `task.py` is the list `MY_CASES`: each case is `(numbers, target, has_pair)`, where `has_pair` is `True` if two different positions add up to the target. One example is given, `([2, 7, 11, 15], 9, True)`. Add six or more. Then run the tests (pytest is the tool that runs them, and prints a dot for each test that passes and an `F` for each that fails):

```bash
uv run pytest gym/025-drill-two-numbers-that-add-up -k my_cases
```

`-k my_cases` runs only the tests whose name contains `my_cases`. Three tests check your list: every `has_pair` must be right (compared with brute force); the ready, correct two sum must pass every case; and your cases must catch six **mutants**, broken copies of two sum in `test_task.py`, each wrong on one kind of edge case. If a mutant survives, the message names the edge case you have not covered yet, for example `your cases do not catch the versions that break on: the same value twice, such as [5, 5] with target 10`. When `3 passed`, your tests are good enough to judge real code.

### 2. Fill three gaps, against the clock (5 min)

Set a timer for five minutes. The gaps, each with its hint in the file:

2. `two_sum_sorted`: two pointers on a sorted list (9 lines). No dictionary, no set, no sorting: a test measures the memory your function takes on 200,000 numbers with **tracemalloc** (Python's own tool that counts the memory its objects take) and fails above 100,000 bytes.
3. `three_sum`: the two-pointer walk for each first number, with the skip of repeated values after a find (14 lines). The skip of a repeated *first* value is already written above the gap.
4. `count_pairs`: count the pairs with a Counter (4 lines).

```bash
uv run pytest gym/025-drill-two-numbers-that-add-up
```

Before you write anything: `9 failed, 5 passed` (the five that pass test the ready parts, and the cases where an empty answer happens to be right). When all your lines are right: `14 passed`. The tests compare your functions with brute force on thousands of small random lists, and check speed: `three_sum` gets 1,500 numbers and fails after 3 seconds (our solution took 0.12 s; three loops would try about 560 million triples), `count_pairs` gets 20,000 equal numbers and fails after 1 second.

### 3. Sam's statement, and the timings (2 min)

Run the whole file on Sam's made-up statement: 2,000 payments in cents, made by a random number generator with a fixed **seed** (start value), so everyone gets the same list, and two transfers made from payments of the list: one from the payments at positions 17 and 1,204, one from those at positions 3, 640 and 1,999:

```bash
uv run python gym/025-drill-two-numbers-that-add-up/task.py
```

```
2,000 payments, transfers of 644.63 and 1325.09
two_sum (dictionary):      positions (74, 275)
two_sum_sorted (pointers): positions (125, 1269)
pairs that add up to 644.63: 36
different triples of amounts that add up to 1325.09: 6,986
```

Read it as Sam would. Both functions found a pair, both pairs are right, and neither is the pair the transfer was made from (17 and 1,204). **36 pairs** of payments add up to 644.63, and **6,986** different triples of amounts to 1,325.09. 2,000 payments make 1,999,000 pairs, but a sum of two payments between R$ 10.00 and R$ 600.00 can take only 118,001 values (from 20.00 to 1,200.00), so many pairs share a sum. The code is right; the question was not. The answer for Sam: the amount alone cannot say which payments a transfer covers. Ask the provider for the order numbers in the transfer's reference, or narrow the candidates by date. This is the clarifying question "what if several pairs match?", answered with data.

Now the timings. [`time_two_sum.py`](../../labs/025-drill-two-numbers-that-add-up/time_two_sum.py) has its own finished versions of every solution, so it works before you fill the gaps, and times them at growing sizes on lists with no answer. Every time is a **median** (the middle value after sorting) of several runs, because other programs share this server. It takes about a minute:

```bash
uv run python labs/025-drill-two-numbers-that-add-up/time_two_sum.py
```

Ours:

```
1. Two sum with no answer (median of 7 runs; brute force: median of 3)
          n  brute force  dictionary  sort+pointers  pointers
      1,000      31.7 ms     0.11 ms        0.23 ms   0.09 ms
      2,000     112.6 ms     0.23 ms        0.50 ms   0.15 ms
      4,000     463.2 ms     0.56 ms        1.17 ms   0.33 ms
      8,000    1915.8 ms     1.23 ms        2.58 ms   0.67 ms
     10,000                  1.59 ms        3.39 ms   0.85 ms
    100,000                 20.20 ms       44.40 ms   8.33 ms
  1,000,000                356.35 ms      755.87 ms  86.64 ms

2. Memory for 1,000,000 numbers (peak of new Python objects)
   dictionary of seen numbers         82.5 MB
   sorted positions + pointers        56.0 MB
   two pointers on a sorted list        96 bytes

3. 3Sum on random numbers from -10,000 to 10,000, target 0 (median of 3 runs)
      n   triples  brute force  sort+pointers       sets
    100         7      20.3 ms         0.4 ms     0.5 ms
    200        51     161.8 ms         1.4 ms     1.9 ms
    400       394    1388.5 ms         7.7 ms     9.1 ms
  1,000     6,076                     42.9 ms    46.8 ms
  2,000    43,749                    161.2 ms   212.3 ms
  4,000   299,296                    647.1 ms  1035.5 ms

4. Variants (median of 5 runs)
   count pairs, 4,000 numbers:     two loops    687.9 ms   Counter   1.24 ms
   count pairs, 1,000,000 numbers: Counter    545.6 ms
   closest sum, 1,000,000 numbers: sort + pointers    328.8 ms
   stream: add 1,000,000 numbers      302.7 ms (631,523 different values)
   stream: one has_pair() question    109.6 ms
```

We ran it twice. Most times of the second run stayed within about 15% of the first (for example the dictionary at a million numbers 401 ms, brute force at 8,000 numbers 2,044 ms, 3Sum with pointers at 4,000 numbers 679 ms); the memory numbers and the counts of triples were exactly the same. Yours will differ a little. What to look at:

- **Part 1:** brute force four times slower per doubling, the dictionary twice: O(n²) against O(n). At 8,000 numbers, the dictionary is 1,500 times faster.
- **Part 2:** the price of the dictionary's speed is memory, 82.5 MB for a million numbers; two pointers need 96 bytes.
- **Part 3:** brute force eight times slower per doubling (O(n³)), sort + pointers four times (O(n²)).
- **Part 4:** each variant has an O(n) or O(n log n) answer; counting pairs with two loops is 550 times slower already at 4,000 numbers.

### What you built

- Your test cases for two sum, checked against brute force and against six broken versions: `MY_CASES` in [`gym/025-drill-two-numbers-that-add-up/task.py`](../../gym/025-drill-two-numbers-that-add-up/task.py)
- Two sum with two pointers, 3Sum without repeated triples, and counting pairs, checked by [`test_task.py`](../../gym/025-drill-two-numbers-that-add-up/test_task.py)
- The timing of every solution at growing sizes, with memory: [`labs/025-drill-two-numbers-that-add-up/time_two_sum.py`](../../labs/025-drill-two-numbers-that-add-up/time_two_sum.py)
- An answer for Sam: matching is fast and correct, but 36 pairs fit one transfer, so the amount alone cannot identify the payments.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **two pointers** are two positions in a sorted list, one starting at each end, moving towards each other; an **edge case** is an unusual input at the border of what the code expects; a **mutant** is a copy of the code broken on purpose; **brute force** tries every possibility.

**1.** On the sorted list `[1, 3, 4, 6, 9]` with target 12, the first sum is 1 + 9 = 10, too small. Why may the left pointer move past the 1 without losing a pair?

- A. Because 1 is the smallest number, and small numbers are never in a pair
- B. 9 is the biggest number still in play, so 1 plus any number left is at most 10: the 1 cannot be in any pair that makes 12
- C. Because the right pointer will come back to the 1 later
- D. It may lose a pair; the method is a fast guess

**Your answer:**

**2.** You are given two sum in a coding round. What should happen before you write the first line of code?

- A. Restate the task, ask the clarifying questions (positions or values? sorted? no answer?), write small examples with the edge cases, say the brute force and the better plan with their complexity, and agree
- B. Nothing: start typing at once, because time is short
- C. Write the fastest solution you know, then explain it at the end
- D. Ask the interviewer for the solution

**Your answer:**

**3.** In `three_sum`, the sorted list is `[-4, -1, -1, 0, 1, 2]`. Why is the second −1 skipped as a first number?

- A. Every triple that starts with −1 was already found with the first −1, so trying the second one would only report (−1, 0, 1) again
- B. Because −1 is negative
- C. Because two equal numbers cannot be in the same triple
- D. To make the function O(n)

**Your answer:**

**4.** The mutant `uses_itself` stores each number before looking for its partner. Which of your cases catches it?

- A. `([1, 2, 3], 100, False)`, because it has no pair
- B. `([5], 10, False)`: the mutant finds the 5 it has stored and returns (0, 0), a "pair" of one position
- C. `([2, 7, 11, 15], 9, True)`, because 2 + 7 = 9
- D. None: storing first is correct

**Your answer:**

**5.** Why does the practice run your test cases against six broken versions of two sum?

- A. A test proves something only if it fails on wrong code; if a broken version passes all your cases, some edge case is not tested yet
- B. To measure the speed of the broken versions
- C. Because the right version is too slow to test
- D. To check that pytest is installed

**Your answer:**

**6.** Your clarifying question "positions or values?" gets the answer "positions". Why does that change the two-pointer plan on an unsorted list?

- A. It does not change anything
- B. Two pointers cannot return positions at all
- C. Positions make the list sorted
- D. Sorting moves the numbers away from their original positions, so you must sort the positions by their numbers (or use the dictionary); for values, sorting the numbers is enough

**Your answer:**

**7.** What does `count_pairs([5, 5, 5], 10)` return?

- A. 1
- B. 2
- C. 3
- D. 6

**Your answer:**

**8.** On a million numbers with no answer, the dictionary took 356 ms and 82.5 MB; two pointers on the same numbers, already sorted, took 87 ms and 96 bytes; sorting the positions first and then two pointers took 756 ms. Which conclusion fits?

- A. Two pointers are always the best choice
- B. Two pointers win when the list is already sorted or memory is tight; on an unsorted list the dictionary is faster, because sorting first costs O(n log n)
- C. The dictionary is always the best choice
- D. Memory does not matter for a million numbers

**Your answer:**

**9.** 3Sum by brute force took 161.8 ms on 200 numbers and 1,388.5 ms on 400; sort + pointers took 161.2 ms on 2,000 and 647.1 ms on 4,000. What explains the factors?

- A. Python gets slower with bigger numbers
- B. Both are O(n²); brute force has a bigger constant
- C. Brute force tries every triple, O(n³): twice the numbers, 8 times the work; sort + pointers walks n pointers for each of n first numbers, O(n²): 4 times
- D. The lists of 400 numbers did not fit into memory

**Your answer:**

**10.** For Sam's transfer of 644.63, `two_sum` returned positions (74, 275), not the payments 17 and 1,204 the transfer was made from, and `count_pairs` found 36 matching pairs. What does that show?

- A. `two_sum` has a bug
- B. The dictionary lost the positions 17 and 1,204
- C. Two pointers would have found the right pair
- D. The code is right; the question "what if several pairs match?" was the missing one: about two million pairs share only 118,001 possible sums, so the amount alone cannot identify the payments, and Sam needs more information, such as order numbers

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Brute force:** trying every possibility, such as every pair; slow but clearly right.
- **Hash map (dictionary):** a table of key -> value pairs in which the key itself says where it is stored; a lookup is O(1) on average.
- **Two pointers:** two positions in a sorted list, one at each end, moving towards each other.
- **Edge case:** an unusual input at the border of what the code expects, such as an empty list.
- **Big O:** how the time or the memory grows with the size n of the input.

### Coding round (machine learning, AI and data engineering)

**1. Find two numbers in a list that add up to a given target.**

*Do the whole routine: restate, ask, examples and edge cases, brute force, the better plan with its complexity, code, test. Say why you check before you store.*

**2. The list is sorted. Can you do it in O(1) extra memory?**

*Two pointers. Explain why moving a pointer never loses a pair.*

**3. Find all the different triples that add up to zero.**

*Reduce it to two sum for each first number. Sort first. Where do repeated triples come from, and where do you skip them?*

**4. How would you test your solution? Which edge cases do you check?**

*Name the cases one by one, and say how you would know that your tests are good enough.*

**5. Now return the values instead of the positions. Count the pairs. The numbers arrive as a stream. No pair adds up exactly: return the closest sum.**

*One answer per variant, each with its complexity. For the stream, ask which happens more often.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| ML 9 | Two sum, 3Sum and their variants | [Interview questions 1, 2, 3 and 5](#answers-interview-questions), [Theory, parts 2, 4, 5 and 6](#4-two-pointers-on-a-sorted-list), [Practice, steps 2 and 3](#2-fill-three-gaps-against-the-clock-5-min) |
| ML 66 | Write the tests and the edge cases for your code | [Interview question 4](#answers-interview-questions), [Theory, parts 1 and 3](#3-edge-cases-and-tests-written-first), [Practice, step 1](#1-the-routine-on-paper-then-your-test-cases-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 025 | [Drill: two numbers that add up](phase-02-first-model/025-drill-two-numbers-that-add-up.md) | Drill | 7/10 | 9/10 | 2027-01-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 025 · Drill: two numbers that add up | Two sum on 1,000,000 numbers with no answer: two pointers on a sorted list | 87 ms, 96 bytes | dictionary: 356 ms, 82.5 MB; brute force already 1.9 s at 8,000 numbers | `uv run python labs/025-drill-two-numbers-that-add-up/time_two_sum.py` |
| N+1 | 025 · Drill: two numbers that add up | 3Sum on 400 random numbers: sort + two pointers | 7.7 ms | brute force (three loops): 1,389 ms | `uv run python labs/025-drill-two-numbers-that-add-up/time_two_sum.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 025: drill, two numbers that add up"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Drill: count things with Python', theory part 6 and the notes of its practice answers: checking for the partner *before* storing the current number is what keeps one 5 from pairing with itself for the target 10. Swapped, the loop stores 5 at position 0, then looks for 10 − 5 = 5, finds it, and returns (0, 0). In this drill, that broken version is one of the six mutants your tests must catch.
*Why not the others:* A: the order decides whether a number can meet itself. B: both orders do one pass, O(n). C: negative numbers work either way; the partner is computed by subtraction.

**2. A.** Taught in 'Drill: count things with Python', theory part 6: two loops try about n × n ÷ 2 pairs, so twice the numbers make four times the pairs: 390 ms × 4 ≈ 1.6 s. This page's timing script measured 8,000 numbers: 1,916 ms, 4.1 times its own 463 ms at 4,000 numbers (a little slower than the 390 ms of that page: timings differ from day to day on a shared server).
*Why not the others:* B: that would be doubling, the growth of O(n). C and D: smaller than twice; O(n²) grows faster.

**3. B.** Taught in 'Drill: count things with Python', theory part 2: a key of a set or a dictionary must be **hashable**, a value that never changes, so its hash and thus its slot stay the same. Text, numbers and tuples are hashable; a list is not, because it can change. `found.add((-1, 0, 1))` works. This drill's brute-force 3Sum keeps its triples exactly so: a set of sorted tuples.
*Why not the others:* A: a set holds any hashable value: text, tuples, numbers. C: sorting does not make a list hashable. D: `append` belongs to lists; a set uses `add`.

**4. A.** Taught in 'Drill: count things with Python', theory part 3: a **Counter** treats a missing key as 0, so `seen[7]` gives 0 and `seen[7] += 1` works at the first 7. The count of pairs in this drill relies on it: `pairs += seen[target - number]` adds 0 when the partner has not appeared.
*Why not the others:* B: that is a plain dictionary. C: a Counter answers 0, not None. D: the value is a count, not the key.

**5. D.** Taught in 'Drill: count things with Python', theory part 4: keep only the part that grows fastest, and drop constant factors. n log n + n is O(n log n). It is the cost of every "sort, then walk" solution on this page: two pointers on an unsorted list, the closest sum.
*Why not the others:* A: the walk is the smaller part. B: two steps one after the other add up; they do not multiply. C: n + n is 2n, which is O(n), but the sort is n log n, not n.

**6. C.** Taught in 'Drill: count things with Python', theory part 2: if many keys land on the same slot (a **collision**), a lookup compares them one by one, O(n) in the worst case. Attackers have sent web servers keys made to collide; this is why Python mixes a random number into the hash of text at each start.
*Why not the others:* A: numbers and text are both hashed. B: the table grows with the keys, and lookups stay fast. D: "on average" matters: the worst case is O(n).

**7. B.** Taught in 'The first prediction', theory part 7: the rule is "late if it arrived on a later *day* than the promised day". An order at 15:00 on the promised day must be on time, one at 00:05 the day after must be late. These two sit right at the border, where the minute-by-minute mistake (1,292 orders of difference in the real data) would show. That is choosing tests by edge cases, the subject of this drill.
*Why not the others:* A: they were made up to test the rule, not taken from the data. C: what matters is the border of the rule, which here happens to be midnight. D: the four orders are written by hand.

**8. B.** Taught in 'The first prediction', practice step 3: "a label that matters deserves a second, independent count". Two ways written separately agreeing on 6,534 makes a mistake in either unlikely. This drill uses the same idea in its tests: the fast solution is compared with brute force, written separately, on thousands of random lists.
*Why not the others:* A: both stay; the SQL count was a check. C: the label lives in a Python DataFrame; nothing needed storing. D: timing was not the point of that step.

**9. C.** Taught in 'Prompting techniques', theory part 2: a clear instruction says exactly what to do, including the edge cases: "no more than 30 days" includes day 30; "more than 15 minutes" does not include exactly 15. A model, like a new employee, fills the gaps with a guess. Code is the same: an edge case nobody decided is a bug waiting.
*Why not the others:* A: shorter is not clearer when the border is unclear. B: a model fills a case nobody described with a guess, and the guess can be wrong. D: that is data, not an instruction.

**10. A.** Taught in 'A client that survives errors', practice step 4: `httpx.MockTransport` lets a small function of the test answer whatever the test needs, so every failure (503, a broken connection) and every rule (which failures are retried, the deadline) can be checked fast and the same way on every run. This drill does the same with its mutants: broken code on demand, to see whether the tests notice.
*Why not the others:* B: nothing there uses the graphics card. C: the tests reach no real server at all. D: the tests check every answer.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The 9 is the biggest number between the pointers. 1 + 9 = 10 is too small for 12, and 1 plus any other number left is even smaller, so no pair with the 1 can reach 12: dropping it loses nothing. The same reasoning drops the right number when the sum is too big. Each step rules out one number, so the walk ends after at most n − 1 steps.
*Why not the others:* A: small numbers are in pairs all the time (1 + 9 = 10 is a pair for the target 10). C: pointers only move inwards; nothing comes back. D: the argument proves that no pair is lost; the tests also compare it with brute force on 2,000 random lists.

**2. A.** Theory part 1: restate (1 minute), clarify (2 to 3), examples and edge cases (2), plan out loud with brute force and the better idea and their complexity (3 to 5), agree, and only then code (10 to 15) and test (5). The questions decide which solution is right, and the examples become the tests.
*Why not the others:* B: typing first is the most common way to solve the wrong problem. C: the interviewer grades the process; explaining only at the end loses the chance of a hint. D: asking for the solution is not a clarifying question.

**3. A.** The list is sorted, so equal first values sit next to each other. With the first −1, the walk over the rest found every triple that starts with −1: (−1, −1, 2) and (−1, 0, 1). The second −1 sees a subset of the same numbers and would find (−1, 0, 1) again. Skipping it keeps each triple of values once without a set.
*Why not the others:* B: −4 and the first −1 are negative too and are used. C: (−1, −1, 2) uses two equal numbers; that is allowed, at two positions. D: 3Sum stays O(n²); the skip only removes repeats.

**4. B.** With `[5]` and target 10, the mutant stores `seen[5] = 0`, then looks for 10 − 5 = 5, finds it at position 0, and returns (0, 0): one position used twice. Your case says `False` (no pair), so the mutant fails. `([5, 5], 10, True)` catches it too: the mutant returns (0, 0) there instead of (0, 1).
*Why not the others:* A: no number there is half of 100, so the mutant answers None, as it should. C: the mutant gets that one right, (0, 1). D: storing first lets a number meet itself.

**5. A.** A test is worth something only if wrong code fails it. Each mutant is wrong on exactly one kind of edge case: empty list, a number that needs itself, the same value twice, position 0, a negative number, the last number. If one survives your cases, the message names the edge case you missed. This is **mutation testing**.
*Why not the others:* B: nothing there is timed. C: the right version is fast; it also runs on your cases. D: pytest runs the test; it is not what the test checks.

**6. D.** Two pointers need a sorted list, and sorting moves each number away from its position. If positions are asked for, sort the *positions* by their numbers (`sorted(range(n), key=numbers.__getitem__)`) and translate back, as Sam's script does, or use the dictionary, which keeps positions. If values are asked for, sort the numbers and walk.
*Why not the others:* A: it decides between two solutions. B: they return positions in the list they walk; the work is translating them back. C: the answer to a question changes nothing in the list.

**7. C.** The first 5 has no earlier partner (0 pairs), the second has one (1 pair), the third has two (2 pairs): 0 + 1 + 2 = 3. The pairs are (0, 1), (0, 2) and (1, 2): 3 × 2 ÷ 2. The Counter adds `seen[10 − 5]`, the number of earlier 5s, at each step.
*Why not the others:* A: that counts different *values* (5 + 5), not pairs of positions. B: misses one of the three pairs. D: counts each pair from both sides, (0, 1) and (1, 0), and is twice too many.

**8. B.** On a sorted list, two pointers were four times faster than the dictionary and used 96 bytes instead of 82.5 MB. But sorting first (756 ms for a million numbers) costs more than the whole dictionary pass. So: sorted list or tight memory, two pointers; unsorted list and memory to spare, dictionary.
*Why not the others:* A: on an unsorted list, sorting makes them slower than the dictionary. C: on a sorted list the dictionary wastes time and 82.5 MB. D: 82.5 MB per million numbers matters on a small machine, or with a billion numbers.

**9. C.** Three loops try about n³ ÷ 6 triples: 1.3 million for 200 numbers and 10.6 million for 400, eight times as many, and the time grew 8.6 times. Sort + pointers does one walk of up to n steps for each of n first numbers: twice the numbers, four times the steps; the time grew 4.0 times.
*Why not the others:* A: the numbers are between −10,000 and 10,000 at every size. B: brute force is O(n³); a constant would not change the factor per doubling. D: 400 numbers take a few kilobytes.

**10. D.** Both answers are correct pairs: 36 pairs of payments add up to 644.63, and the one the transfer was made from is only one of them. Among 2,000 payments there are 1,999,000 pairs, and their sums can take only 118,001 values (from R$ 20.00 to R$ 1,200.00), so many pairs share a sum. The fix is not in the code but in the question: more information (order numbers in the transfer's reference, the date) must narrow the candidates.
*Why not the others:* A: the tests compare `two_sum` with brute force, and (74, 275) adds up to the target. B: the dictionary keeps the latest position of each amount; it returns the first pair it completes. C: two pointers also found a right pair, (125, 1269), and also not the planted one.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Find two numbers in a list that add up to a given target.

- **Restate:** "I get a list of whole numbers and a target, and I return the positions of two different elements whose sum is the target."
- **Clarify:** positions or values? Exactly one answer, several, or possibly none, and what to return then? Can the list be empty? Negative numbers, zero, repeated values? Is it sorted? How big is n, and does memory matter? (Whole numbers or decimal amounts? Use whole cents for money.)
- **Examples and edge cases:** `[2, 7, 11, 15]`, 9 → (0, 1); `[5]`, 10 → None (one 5 cannot be used twice); `[5, 5]`, 10 → (0, 1); `[-3, 8]`, 5 → (0, 1); `[]` → None.
- **Plan:** **brute force** tries every pair: O(n²) time, O(1) memory. Better: one pass with a **hash map** from each number seen to its position; for each number, look up `target - number`: O(n) time, O(n) memory. If the list were sorted, two pointers would need O(1) memory.
- **Code:**

```python
def two_sum(numbers, target):
    seen = {}  # value -> position
    for j, x in enumerate(numbers):
        if target - x in seen:  # look BEFORE storing: x never pairs with itself
            return seen[target - x], j
        seen[x] = j
    return None
```

- **Test out loud:** `[5]`: seen is empty, 5 is not in it, store it, end: None. `[5, 5]`: at j = 1, 5 is in seen at 0: (0, 1). Then say the complexity again.
- **Our numbers:** with no answer in the list, brute force took 1.9 s on 8,000 numbers; the dictionary 1.2 ms, and 356 ms on a million.

#### 2. The list is sorted. Can you do it in O(1) extra memory?

- **Two pointers:** `left` at the start, `right` at the end. If the sum is the target, return; if it is too small, `left += 1`; if too big, `right -= 1`; stop when they meet.

```python
def two_sum_sorted(nums, target):
    left, right = 0, len(nums) - 1
    while left < right:
        s = nums[left] + nums[right]
        if s == target:
            return left, right
        if s < target:
            left += 1
        else:
            right -= 1
    return None
```

- **Why it is correct:** if `nums[left] + nums[right]` is too small, `nums[right]` is the biggest number still in play, so `nums[left]` is too small with every remaining partner: it can be dropped. Symmetric for too big. The **invariant**: every solution lies between the pointers. Each step drops one element: O(n) time, O(1) memory.
- **If it were not sorted:** sorting costs O(n log n), and positions must be kept by sorting the positions, not the values. On our server, a million numbers: pointers on a sorted list 87 ms and 96 bytes; the dictionary 356 ms and 82.5 MB; sort + pointers 756 ms.
- **Alternative:** for each element, **binary search** (halving the sorted list each step) for its partner: O(n log n), also O(1) memory, but slower than two pointers.

#### 3. Find all the different triples that add up to zero.

- **Brute force:** three loops, O(n³), a set of sorted tuples to remove repeats.
- **Better:** sort; for each `i`, two pointers on `i + 1 ... n − 1` looking for `-nums[i]`. **O(n²) time**, O(1) extra memory besides the sort (O(n) if you count the sorted copy).
- **Repeats:** skip `i` when `nums[i] == nums[i - 1]`; after a find, move both pointers and skip equal values on the left. Then no set is needed, and the output comes out sorted.

```python
def three_sum(numbers):
    nums = sorted(numbers)
    out = []
    for i in range(len(nums) - 2):
        if i > 0 and nums[i] == nums[i - 1]:
            continue
        left, right = i + 1, len(nums) - 1
        while left < right:
            s = nums[i] + nums[left] + nums[right]
            if s < 0:
                left += 1
            elif s > 0:
                right -= 1
            else:
                out.append((nums[i], nums[left], nums[right]))
                left += 1
                right -= 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1
    return out
```

- **Optional speed-ups to mention:** stop the outer loop when `nums[i] > 0` (three positive numbers cannot make 0, for the target 0).
- **Our numbers:** 400 random numbers: brute force 1,389 ms, sort + pointers 7.7 ms; doubling from 2,000 to 4,000 took 4.0 times longer (O(n²)).
- **Lower bound:** nobody knows how to do much better than n²; slightly faster algorithms exist in research, but O(n²) is the expected answer.

#### 4. How would you test your solution? Which edge cases do you check?

- **Edge cases, by name:** empty list; one element (must not pair with itself); the same value twice (`[5, 5]`, 10); negative numbers and zero (`[-3, 8]`, 5; `[0, 0]`, 0); the answer at the very start or end of the list; no answer; several answers (agree which one is returned, or test that any valid one is accepted); very large values (overflow in fixed-size integers, not in Python); decimal amounts (compare whole cents, not floats); a very long list (time and memory).
- **Unit tests first** (test-driven development): write the cases with their expected results before the code; run them, see them fail, then make them pass.
- **Check the answer by its properties, not by one exact pair,** when several pairs are valid: `i < j`, both in range, `nums[i] + nums[j] == target`; and None only when brute force finds nothing.
- **Reference comparison:** run the fast version and brute force on thousands of small random inputs and compare; small inputs hit the edge cases again and again. Libraries such as Hypothesis generate such inputs (**property-based testing**).
- **Are the tests good?** Break the code on purpose (**mutation testing**: a mutant such as "store before check" or `if seen.get(partner):`) and confirm a test fails. In this drill, six mutants each needed a specific edge case to be caught.
- **Also test speed** when it matters: a large input with a time limit, as the practice does for 3Sum and counting pairs.

#### 5. Now return the values instead of the positions. Count the pairs. The numbers arrive as a stream. No pair adds up exactly: return the closest sum.

- **Values:** sort and walk two pointers: O(n log n) time, O(1) extra memory. (Or the hash map, returning `(target - x, x)`.)
- **Count the pairs:** a Counter of the numbers seen so far; for each `x`, add `seen[target - x]`, then `seen[x] += 1`. O(n) time, O(u) memory for u different values. `[5, 5, 5]`, 10 → 3. Measured on 4,000 numbers: 1.2 ms, against 688 ms with two loops. Counting *different value pairs* instead is a different question: ask.
- **Stream:** a Counter of values: `add` O(1), `has_pair(t)` O(u) (walk the different values; a value that is its own partner must have arrived twice). If questions are far more frequent than additions, keep a set of all pairwise sums: `has_pair` O(1), but `add` O(u) and memory O(u²). Measured: a million additions 303 ms; one question 110 ms over 631,523 different values.
- **Closest sum:** sort, two pointers, remember the sum with the smallest `abs(sum - target)`, move by the usual rule; stop early on an exact hit. O(n log n). One million numbers: 329 ms. *3Sum closest* puts this walk inside a loop over the first number: O(n²).
- **Name the next ones:** 4Sum (O(n³) with two outer loops), pairs with a given difference, two sum on data too big for memory (sort on disk, then two pointers over the file).

### Answers: practice

Gap 1, your cases (yours may differ; the tests only need right expected answers and every mutant caught):

```python
MY_CASES: list[tuple[list[int], int, bool]] = [
    ([2, 7, 11, 15], 9, True),  # an example given: an ordinary pair, 2 + 7
    ([], 10, False),  # an empty list
    ([5], 10, False),  # one 5 cannot pair with itself
    ([5, 5], 10, True),  # the same value twice, at two positions
    ([-3, 8], 5, True),  # a negative number (and 8 is bigger than the target)
    ([4, 1, 2, 6], 10, True),  # only position 0 with the last number: 4 + 6
    ([1, 2, 3], 100, False),  # no pair at all
]
```

Which case catches which mutant: the empty list catches `reads_first_item` (it crashes on `numbers[0]`); `[5]` catches `uses_itself`; `[5, 5]` catches `skips_equal_values`; `[-3, 8]` catches `assumes_positive`; `[4, 1, 2, 6]` catches `forgets_position_zero` and `misses_last` (the given example catches `forgets_position_zero` too, because its pair starts at position 0).

Gaps 2 to 4:

```python
# 2. two_sum_sorted
    left, right = 0, len(numbers) - 1
    while left < right:
        total = numbers[left] + numbers[right]
        if total == target:
            return (left, right)
        if total < target:
            left += 1
        else:
            right -= 1
    return None

# 3. three_sum (inside the for loop, after the skip of a repeated first value)
        need = target - nums[i]
        left, right = i + 1, len(nums) - 1
        while left < right:
            total = nums[left] + nums[right]
            if total < need:
                left += 1
            elif total > need:
                right -= 1
            else:
                found.append((nums[i], nums[left], nums[right]))
                left += 1
                right -= 1
                while left < right and nums[left] == nums[left - 1]:
                    left += 1

# 4. count_pairs
    seen = Counter()
    for number in numbers:
        pairs += seen[target - number]
        seen[number] += 1
```

With these lines, `uv run pytest gym/025-drill-two-numbers-that-add-up` says `14 passed`.

Notes:

- In 2, `return None` after the loop is already in the file: keep it.
- In 3, only the left pointer needs the skip: once `left` shows a new value, the matching `right` must change too, so the same pair of values cannot come back. Skipping the right side as well is also correct.
- In 3, collecting the triples in a set instead (`found = set()`, `found.add(...)`, and `return sorted(found)` as the last line) also passes the tests, without the skips, but it uses more memory and hides the idea the interviewer wants to see.
- In 4, the order matters for the same reason as in two sum: add `seen[target - number]` *before* counting the number, or a 5 counts itself as a partner for 10.

---

<!-- nav:start -->
**Previous:** [024 · How fast is your code?](024-how-fast-is-your-code.md) · **Next:** [026 · How to read a paper](026-how-to-read-a-paper.md) · [Phase 02: One model, end to end](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant answers from the handbook and shows where it found the answer.* (The whole RAG pipeline, in 7 iterations)
<!-- nav:end -->
