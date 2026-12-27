# 114 · Drill: did you mean? Edit distance

`AI` · `Drill` · [Phase 10: Ask the data](README.md) · 30 minutes

**Goal:** when someone types `reveneu` or `oders`, find the names of the shop's tables and columns that they most likely meant, by counting how many one-letter changes turn one word into the other. Write that count, the **edit distance**, three ways: as a function that calls itself, the same function with a memory, and a table filled row by row. Read the whole table for "reveneu" and "revenue" out loud. Then solve two famous relatives with the same method, which is called **dynamic programming**: the longest rising list hidden in a list of numbers (the orders of the shop per month), and paying a sum with the fewest coins, including the case where the obvious "biggest coin first" gives the wrong answer. Every speed on this page is measured on this server.

**You will learn:** the edit distance and its three operations; the rule "look at the last letters" that turns the big question into three smaller ones, with the formula read out loud; why the plain recursion makes 72,958 calls for two words of 7 letters while there are only 64 different questions to answer; memoization, and why it hits Python's limit at 500 letters; the table, filled and then read backwards to find the changes themselves; why swapping two letters costs 2, and the Damerau variant in which it costs 1; the cut-off that PostgreSQL uses for its own hint "Perhaps you meant ...", read from its source code; why "reveneu" must get no suggestion at all; the longest increasing subsequence in O(n²) and in O(n log n) with `bisect`; the fewest coins, the counting of ways and the 0/1 knapsack; and a recipe for any dynamic programming question in an interview.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Function, recursion:** a **function** is a named piece of code that takes inputs and gives back a result. **Recursion** is a function that calls itself on a smaller input, like a set of Russian dolls: to open the big doll, open the next smaller one, until the smallest, which does not open.
- **Dictionary, list of lists:** a Python **dictionary** stores pairs key → value and finds a key in about the same time however many it holds ('Drill: two numbers that add up'). A **list of lists** is a table: `table[2][5]` is row 2, column 5, counting from 0.
- **Big O:** how the work grows with the size n of the input: O(n) twice the input, twice the time; O(n²) twice the input, four times the time; O(2ⁿ) doubles with every extra item ('How fast is your code?'). **O(n × m)** grows with the product of two sizes.
- **Binary search, bisect:** finding a place in a sorted list by halving it; `bisect.bisect_left(a, x)` is Python's ready-made one, the first position whose value is at least x ('Drill: binary search without mistakes').
- **Table, column (database):** the shop's data sit in PostgreSQL (the database program of the course) in nine tables, such as `orders`; each table has named columns, such as `order_purchase_timestamp` ('Meet the data: load the shop into Postgres').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's libraries).

> **From Ines, product manager of the assistant:** Noor typed "reveneu per month" yesterday, and when the model writes SQL it sometimes types `oders` or `custmer_state`. Each time the database answers with an error, and nobody, neither the person nor the model, is told which name was meant. I want the assistant to say "did you mean `orders`?" when a name is close to a real one, and to say nothing rather than guess when it is not. Interviewers ask for exactly this computation, so please learn it properly.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps against the clock, run the suggestions on the shop's names, run the timings | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. One comes from 'How fast is your code?' (how recursion grows), two from 'Python traps that interviewers love' (tables made of lists, and a cache kept between calls), one from 'Generators, decorators and context managers' (what a decorator line does), two from 'Drill: binary search without mistakes', one from 'Drill: two pointers on text' and one from 'Answer scores': the ideas this drill uses. Two come from further back: 'Drill: running totals' and 'Messy data in SQL'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 114` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **big O** says how the work grows with the size n of the input; a **list of lists** is a table whose rows are Python lists; a **decorator** is a line starting with `@` above a function, which wraps the function in another one.

**1.** *(review: 'How fast is your code?')* That page gave a rule for recursion (a function that calls itself): count the calls and the work per call. How does a function grow that calls itself **twice** on an input one item smaller (n − 1), with a fixed amount of other work?

- A. O(2ⁿ): the calls double with every extra item
- B. O(n): one call per item
- C. O(n log n), like merge sort
- D. O(n²): two calls, so n times n

**Your answer:**

**2.** *(review: 'Python traps that interviewers love')* A grid is made with `grid = [[0] * 3] * 3`, then `grid[0][0] = 9` is run. What does `print(grid)` show?

- A. `[[9, 0, 0], [0, 0, 0], [0, 0, 0]]`
- B. An error: a list of lists cannot be changed in place
- C. `[[9, 0, 0], [9, 0, 0], [9, 0, 0]]`, because the outer `* 3` repeats the reference to one and the same inner list
- D. `[[9, 9, 9], [0, 0, 0], [0, 0, 0]]`

**Your answer:**

**3.** *(review: 'Python traps that interviewers love')* A default argument such as `def f(x, seen={})` is made once and shared by every call. That page said this is sometimes wanted on purpose. When, and how should it be written so that a reader sees it?

- A. Never: a shared default is always a bug
- B. As a cache (a store of results already computed) that lives as long as the program; write it with `functools.lru_cache` or a module-level dictionary with a clear name
- C. When the function is called only once
- D. When the default is a list, but not when it is a dictionary

**Your answer:**

**4.** *(review: 'Generators, decorators and context managers')* What does the line `@timed` above `def total_fares(...)` do?

- A. It runs `total_fares` once at once and prints its time
- B. It makes `total_fares` a generator
- C. It marks the function for pytest
- D. It is short for `total_fares = timed(total_fares)`, run once when Python reads the `def`: from then on the name points to the wrapper, which holds the original function inside

**Your answer:**

**5.** *(review: 'Drill: running totals')* To count the stretches of a list whose sum is k in one pass, the hash map (dictionary) of prefix sums (sums of the first i numbers) starts as `Counter({0: 1})`, not empty. Why?

- A. To avoid dividing by zero
- B. The sum before the first number is 0; without it, a stretch that starts at position 0 is never found, such as `[3, 4]` itself for k = 7
- C. Because a Counter cannot start empty
- D. To count negative numbers correctly

**Your answer:**

**6.** *(review: 'Drill: binary search without mistakes')* `bisect.insort(a, x)` puts x into the sorted list `a` at its place. What does one call cost?

- A. O(1): Python lists are fast at both ends
- B. O(log n) in all
- C. O(log n) to find the place, but O(n) to insert, because every value after it moves one position
- D. O(n log n), because the list is sorted again

**Your answer:**

**7.** *(review: 'Drill: binary search without mistakes')* "Search on the answer" finds the first number for which a yes/no question says yes. What happens if the question is **not** monotone (its answers go no, yes, no, yes along the numbers)?

- A. Python raises an error
- B. The loop never ends
- C. It still finds the first yes, only more slowly
- D. It returns some place where no turns into yes, not necessarily the first one, and nothing warns you

**Your answer:**

**8.** *(review: 'Drill: two pointers on text')* The variant "is the text a palindrome after **at most k** deletions?" was answered there not by branching at every mismatch, but another way. Which?

- A. Branching costs up to 2^k paths; instead, the fewest deletions are n minus the length of the longest palindromic subsequence, found with a table over all pairs of positions in O(n²): a method called dynamic programming
- B. Delete the first k letters and check the rest with two pointers
- C. Sort the letters and count the pairs
- D. It cannot be done faster than trying all 2^k ways

**Your answer:**

**9.** *(review: 'Answer scores')* ROUGE-L, a score of summaries, is built on the **longest common subsequence** (LCS) of two lists of words. What is a common subsequence?

- A. The words both texts have, in any order
- B. The longest run of words that appears side by side, with no gap, in both texts
- C. The words of the shorter text
- D. Words found in both texts in the same order, with gaps allowed: "30 days" against "days 30" has an LCS of only 1 word

**Your answer:**

**10.** *(review: 'Messy data in SQL')* The contact list had e-mail providers typed `gmial.com`, `gamil.com` and `gmail.con`. How did that page repair them?

- A. With a small table of certain typos, written inside the query with `VALUES ('gmial.com', 'gmail.com'), ...` and joined on the provider: 17 providers became 10
- B. By deleting every address that was not exactly `gmail.com`
- C. By asking the model to guess the right provider for each address
- D. By replacing every provider that starts with "g" with `gmail.com`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the edit distance is, three ways to compute it and why two of them are fast, the table read out loud, "did you mean?" on the shop's real names, then the two relatives and a recipe for this whole family of questions. The routine of a coding round (restate, clarify, examples and edge cases, plan out loud, code, test) is the one from 'Drill: two numbers that add up'. Every new word is explained the first time it appears. All the times come from [`time_edit_distance.py`](../../labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py), collected in [`results.md`](../../labs/114-drill-did-you-mean-edit-distance/results.md).

### 1. How far apart are two words?

Three kinds of one-letter change are allowed: **insert** a letter, **delete** a letter, **replace** a letter by another. The **edit distance** between two words is the smallest number of such changes that turn the first into the second. It is also called the **Levenshtein distance**, after Vladimir Levenshtein, who described it in 1965 (in English in 1966).

- `oders` → `orders`: insert `r`. Distance **1**.
- `kitten` → `sitting`: replace k by s, replace e by i, insert g. Distance **3**, and no way with 2 exists.
- `reveneu` → `revenue`: the last two letters are swapped. Replace e by u, then u by e. Distance **2**.
- From the empty word `""` to `abc`: three inserts, distance 3. From a word to itself: 0.

Two facts help to check an answer. The distance is the same both ways (an insert one way is a delete the other way). And it lies between two bounds:

> |m − n| ≤ distance ≤ max(m, n)

Read it as: "the distance is at least the difference of the two lengths, and at most the length of the longer word", where m and n are the lengths. Worked, for `kitten` (6 letters) and `sitting` (7): at least |6 − 7| = 1 (one letter must be added), at most 7 (replace all six and add one). The answer, 3, is in between.

Where you meet it: a spell checker, the "did you mean?" of a search box, PostgreSQL's hint for a misspelled column (part 7), the SQL library sqlglot (the SQL parser of this phase), which answered our `read="postgress"` with `Unknown dialect 'postgress'. Did you mean postgres?`, comparing two strands of DNA, and `diff`, the tool that shows the changed lines between two files.

### 2. Look at the last letters: the rule that makes it small

How would you find the distance between `reveneu` and `revenue` without trying every chain of changes? Look only at the **last letters** of the two words, `u` and `e`. In the best chain of changes, one of three things happens to them:

1. The last letter of the first word is **deleted**. Then the rest of the job is: the first word without its last letter, against the whole second word. Plus 1 for the delete.
2. The last letter of the second word is **inserted** at the end. Then the rest is: the whole first word against the second without its last letter. Plus 1.
3. The two last letters are **lined up**: kept if they are equal (cost 0), replaced if not (cost 1). Then the rest is both words without their last letters.

The best chain is the cheapest of the three. Each of the three is the same question again on **shorter words**: a **subproblem**. Write d(i, j) for "the distance between the first i letters of a and the first j letters of b" (these first letters are a **prefix**: the prefixes of `rev` are "", "r", "re", "rev"). Then:

> d(i, j) = min( d(i − 1, j) + 1,  d(i, j − 1) + 1,  d(i − 1, j − 1) + cost )

with cost = 0 if a's i-th letter equals b's j-th letter, else 1. Read it out loud: "the distance between the first i letters and the first j letters is the smallest of three: the distance with one letter fewer in a, plus one delete; the distance with one letter fewer in b, plus one insert; the distance with one letter fewer in both, plus nothing if the last letters match or one replacement if they do not." The smallest cases need no rule: d(0, j) = j (from the empty word, j inserts) and d(i, 0) = i (i deletes). These are the **base cases**, where the recursion stops.

**Worked example**, the last step for `reveneu` and `revenue` (i = j = 7). The last letters are `u` and `e`, different, so cost = 1. The three choices need d(6, 7), d(7, 6) and d(6, 6), which the table of part 5 gives as 1, 1 and 1. So d(7, 7) = min(1 + 1, 1 + 1, 1 + 1) = **2**.

Written as code, the rule is the function itself (in Python, a word's i-th letter is `a[i - 1]`, because positions count from 0):

```python
def edit_distance_recursive(a, b):
    def d(i, j):  # distance between the first i letters of a and the first j of b
        if i == 0:
            return j  # empty prefix of a: j inserts
        if j == 0:
            return i  # empty prefix of b: i deletes
        cost = 0 if a[i - 1] == b[j - 1] else 1
        return min(d(i - 1, j) + 1, d(i, j - 1) + 1, d(i - 1, j - 1) + cost)

    return d(len(a), len(b))
```

It is correct. It is also hopelessly slow, as the next part measures.

### 3. Why the plain recursion explodes

Each call makes three more calls, which make three more each, and so on. The lab counted the calls for two words of n letters (the count does not depend on the letters, because every call always tries all three choices):

| n letters | calls of the plain recursion | time (median of 3) | different questions (i, j) |
|---|---|---|---|
| 5 | 2,524 | 0.43 ms | 36 |
| 7 | **72,958** | 12.3 ms | **64** |
| 9 | 2,193,844 | 367.6 ms | 100 |
| 10 | 12,146,179 | 2,057 ms | 121 |

For `reveneu` and `revenue` (7 letters each), 72,958 calls answer only **64** different questions: i can be 0 to 7 and j can be 0 to 7, so there are 8 × 8 = 64 pairs (i, j). The same question is asked again and again: d(5, 5) is reached through d(6, 6), through d(6, 5) and through d(5, 6), and each of those is reached in several ways too. These are **overlapping subproblems**: the small questions are shared by many bigger ones.

Each extra letter multiplied the calls by about 5.5 (from 5.25 at 5 letters to 5.54 at 10, and still rising slowly). At about 170 ns per call (2,057 ms ÷ 12,146,179 calls), two words of 20 letters would need roughly 5.54¹⁰ ≈ 27 million times the calls of 10 letters: about 3 × 10¹⁴ calls, a year or two of computing. That last figure is an estimate from the measured growth, not a run. The shop's own names are up to 29 letters long (`order_delivered_customer_date`): the plain recursion cannot be used on them.

### 4. Memoization: never answer the same question twice

The fix: remember every answer. Keep a **memo** (a dictionary from the question (i, j) to its answer); before computing d(i, j), look it up; after computing, store it. Remembering the results of a function this way is called **memoization** (from "memo", a note to yourself; there is no "r").

```python
def edit_distance_memo(a, b):
    memo = {}  # (i, j) -> the distance between the prefixes

    def d(i, j):
        if (i, j) in memo:
            return memo[(i, j)]  # answered before: no new work
        if i == 0:
            result = j
        elif j == 0:
            result = i
        else:
            cost = 0 if a[i - 1] == b[j - 1] else 1
            result = min(d(i - 1, j) + 1, d(i, j - 1) + 1, d(i - 1, j - 1) + cost)
        memo[(i, j)] = result
        return result

    return d(len(a), len(b))
```

Python has it ready: `functools.cache` (since Python 3.9; its documentation calls it a "simple lightweight unbounded cache. Sometimes called 'memoize'") and `functools.lru_cache` wrap a function in such a dictionary. Written as a decorator, `@functools.cache` above `def d`, it means `d = functools.cache(d)`. The drill uses exactly this line. It works for the recursion because the calls inside `d` look up the name `d` when they run, and by then the name points to the cached version.

**What it costs now.** Each of the (m + 1) × (n + 1) questions is computed once, with a fixed amount of work: **O(m × n)** time and O(m × n) memory for the memo. For two words of 10 letters, 121 answers instead of 12,146,179 calls. Measured (median of 5 runs):

| letters in each word | cells computed | memo | table (part 5) |
|---|---|---|---|
| 100 | 10,201 | 9.94 ms | 2.39 ms |
| 400 | 160,801 | 191.5 ms | 44.7 ms |

**Two weaknesses of the memo.** First, it is about four times slower than the table on the same work: every answer passes through a function call and a dictionary lookup. Second, every call waits for the calls it made, and the waiting calls pile up on the **call stack** (Python's list of calls that have not returned yet). Python stops at 1,000 waiting calls by default (`sys.getrecursionlimit()`) with a `RecursionError`. The lab found the memo version working for two words of 450 letters and failing at 500: the deepest chain of waiting calls is about as long as the two words together. The table of the next part has no such limit (it computed two words of 2,000 letters).

This top-down way, the plain recursion plus a memo, is often the fastest to write in an interview: write the recursion, see that it repeats work, add the memo.

### 5. The table: the same answers, filled in order

Instead of starting from the big question and recursing down, start from the smallest questions and go up. Make a **table** with one row for each prefix of a (from the empty one to the whole word) and one column for each prefix of b. Cell table[i][j] holds d(i, j). Row 0 and column 0 are the base cases. Then fill the other cells row by row, left to right: each cell needs only the cell **above** it, the cell on its **left** and the cell **above-left** (the diagonal), and all three are already filled. This is the **Wagner–Fischer algorithm** (Robert Wagner and Michael Fischer, 1974; several people found it independently around that time).

The whole table for `reveneu` (rows) and `revenue` (columns), as the drill prints it:

```
           r  e  v  e  n  u  e
        0  1  2  3  4  5  6  7
     r  1  0  1  2  3  4  5  6
     e  2  1  0  1  2  3  4  5
     v  3  2  1  0  1  2  3  4
     e  4  3  2  1  0  1  2  3
     n  5  4  3  2  1  0  1  2
     e  6  5  4  3  2  1  1  1
     u  7  6  5  4  3  2  1  2
```

**Read it out loud.**

- **Row 0** (the empty prefix of `reveneu`): 0, 1, 2, ..., 7. From nothing to `r` takes 1 insert, to `re` 2, to the whole `revenue` 7.
- **Column 0** (the empty prefix of `revenue`): 0 to 7 going down. Turning `rev` into nothing takes 3 deletes.
- **The zeros on the diagonal** down to row `n`: the first five letters, `reven`, are the same in both words, so table[5][5] = 0. Each zero comes from the zero above-left with cost 0: equal letters cost nothing.
- **The numbers grow away from the diagonal.** table[2][5] = 3: `re` against `reven` needs three inserts (v, e, n).
- **Cell table[6][6] = 1** (row `e`, the sixth letter of reveneu; column `u`, the sixth letter of revenue): the letters differ, cost 1. Above: table[5][6] = 1, plus 1 = 2. Left: table[6][5] = 1, plus 1 = 2. Diagonal: table[5][5] = 0, plus 1 = **1**. Smallest: 1. In words: `revene` → `revenu` takes one replacement.
- **Cell table[6][7] = 1** (row `e`, column `e`): equal letters, cost 0, from the diagonal table[5][6] = 1. `revene` → `revenue` takes one insert, the `u`.
- **The answer** is the bottom-right cell, table[7][7] = **2**: the whole words, two changes.

**Reading the changes back.** The table gives the number; the changes themselves come from walking back from the bottom-right corner and asking, at each cell, which of its three neighbors produced its number. From table[7][7] = 2, the diagonal table[6][6] = 1 plus 1 fits: "replace u by e". From table[6][6] = 1, the diagonal table[5][5] = 0 plus 1 fits: "replace e by u". Then zeros along the diagonal: keep n, e, v, e, r. Turned around: keep r, e, v, e, n, replace e by u, replace u by e. Other walks are equally short: from table[7][7] the cell above (table[6][7] = 1) plus a delete also fits, giving "delete the e, keep the u, insert an e". Several best chains often exist; the table says how long they are.

**What it costs.** (m + 1) × (n + 1) cells, each a fixed amount of work: **O(m × n) time**. Measured: 44.7 ms for two words of 400 letters (160,801 cells) and 204.6 ms for 800 letters, 4.6 times more for four times the cells. The memory is O(m × n) for the whole table, but a row needs only the row above it, so keeping **two rows** brings the memory down to O(min(m, n)) when only the number is wanted (the lab's version does this). To read the changes back you need the whole table.

**The name of the method.** Answering a big question from the stored answers of smaller questions of the same kind, each computed once, is **dynamic programming**. Richard Bellman developed it in the 1950s; by his own account he chose a name that sounded impressive and that "not even a Congressman could object to" ("programming" meant planning, as in a TV programme). A problem fits it when it has two properties:

- **Optimal substructure:** the best answer is built from the best answers of subproblems (the best chain for the whole words ends with the best chain for shorter prefixes).
- **Overlapping subproblems:** the same subproblems come up again and again (the 64 questions behind 72,958 calls).

**Top-down** (recursion with a memo, part 4) and **bottom-up** (the table, this part) are the two ways to write it. Same answers, same O(m × n) work; bottom-up has no recursion limit, is faster in Python and can save memory; top-down is closer to the rule you first thought of and computes only the cells it needs.

### 6. A swap costs 2, and the Damerau variant

In `reveneu`, a person pressed two keys in the wrong order. For the edit distance that is two changes (two replacements), the same price as two unrelated typos. Yet swapped neighbors are among the most common typing mistakes. In 1964 Fred Damerau reported, in *A technique for computer detection and correction of spelling errors* (Communications of the ACM), that more than 80% of the misspellings he studied were a single error of one of four kinds: an insert, a delete, a replacement, or a **transposition** (two neighboring letters swapped).

To make a swap cost 1, add a fourth choice to each cell: if the last two letters of one prefix are the last two letters of the other in swapped order, the cell may also be table[i − 2][j − 2] + 1. This is the **optimal string alignment** (OSA) distance, the usual "Damerau–Levenshtein" of code you meet. The drill's `osa_distance()` gives `reveneu` → `revenue` = **1** and `lenght` → `length` = **1** (the plain edit distance: 2 each). It has one oddity: it may not edit letters it has swapped, so `ca` → `abc` costs 3, while the full **Damerau–Levenshtein distance**, which allows it, gives 2 (`ca` → `ac` → `abc`). Say this if an interviewer asks for "edit distance with transpositions".

The shop has its own example: the `products` table spells two columns `product_name_lenght` and `product_description_lenght`, because the original data do ('Meet the data: load the shop into Postgres' kept the spelling so that published queries work). Whoever types the correct English `product_name_length` is 2 changes away (1 with swaps).

**The cousin: the longest common subsequence.** If only inserts and deletes are allowed (no replacement), the distance is:

> distance = m + n − 2 × L

Read it as: "the length of the first word plus the length of the second, minus twice the length of their longest common subsequence", where L is the length of the longest list of letters found in both words in the same order, with gaps allowed. Every letter outside that common part must be deleted from one word or inserted from the other. Worked: `kitten` and `sitting` share `ittn` (L = 4), so 6 + 7 − 2 × 4 = **5**; with replacements allowed the edit distance is 3, because one replacement does the work of a delete plus an insert. The ROUGE-L score of 'Answer scores' uses exactly this LCS, over words instead of letters, and its `lcs_length()` in `src/orbit/evals/answer_scores.py` fills the same kind of table with two rows.

### 7. Did you mean? The shop's real names

**The names.** The assistant needs the names that exist: the 9 tables and their columns. They are in `SHOP_TABLES` of `src/orbit/data/shop_db.py`, the list from which the loader creates the tables, so the drill reads them from there without a database. The lab checked them against the database itself (PostgreSQL keeps a description of every table in `information_schema.columns`, a built-in view you can query like a table): 52 columns in 9 tables, the same names. Some columns appear in several tables (`order_id` in four), so there are 45 different column names and **54 names** in all.

**The cut-off.** Every name has some distance from a typed word; the question is which are close enough to suggest. We copied the rule of PostgreSQL itself. Its source code (`src/backend/parser/parse_relation.c`, function `updateFuzzyAttrMatchState`) computes the Levenshtein distance from the typed word to each column, refuses any distance above 3 (`MAX_FUZZY_DISTANCE`), and also refuses it when "more than half the characters are different", which in the code is a distance above half the length of the typed word:

> largest distance allowed = min(3, ⌊length of the typed word ÷ 2⌋)

Read it as: "at most 3 changes, and at most half the typed word's length, rounded down" (⌊ ⌋ means round down). Worked: `oders` has 5 letters, ⌊5 ÷ 2⌋ = 2, so min(3, 2) = **2**: `orders` (1 change) passes, `order_id` (4) does not. For `order_purchse_timestamp` (23 letters) the limit is 3. A word of 2 letters may be only 1 change away: without the half-length rule, any 2-letter word would be within 3 changes of every short name. PostgreSQL adds one more rule: when three or more columns tie at the best distance, it gives no hint at all. Our `did_you_mean()` instead returns up to three names, closest first, alphabetical among equals, and the name itself when it exists.

**What it suggests**, from the drill (distances in brackets):

| typed | our suggestion | nearest names, no cut-off |
|---|---|---|
| `oders` | `orders` | orders (1), order_id (4), sellers (4) |
| `order_item` | `order_items`, `order_id`, `order_item_id` | order_items (1), order_id (3), order_item_id (3) |
| `custmer_state` | `customer_state` | customer_state (1), customer_city (5), seller_state (5) |
| `product_name_length` | `product_name_lenght` | product_name_lenght (2), product_length_cm (8) |
| `payment_vaule` | `payment_value` | payment_value (2), payment_type (4) |
| `selers` | `sellers`, `orders` | sellers (1), orders (3), seller_id (4) |
| `reveneu` | nothing close | review_id (5), orders (6), price (6) |

**Why "reveneu" must get nothing.** The shop has no column called revenue: revenue is computed, as the sum of `price` in `order_items` (or of `payment_value` in `order_payments`, which includes the delivery cost). The nearest name by spelling is `review_id`, 5 changes away and meaning something else entirely. Edit distance measures **spelling**, not **meaning**. "refund" and "money back" share no letters but mean the same ('Embeddings: meaning as numbers' gave them a cosine of 0.801); "reveneu" and "review_id" share letters and mean nothing alike. So the cut-off is not a detail: without it, the assistant would say "did you mean review_id?". The right answer for Noor's word is to fix the spelling to "revenue" (an ordinary English word) and let the description of the database map the business word to its columns, which is the job of 'The schema as context'.

**What PostgreSQL says by itself.** The lab sent the same typos to the database `orbit` in read-only transactions. For **columns** it gave a hint every time, for example `Perhaps you meant to reference the column "products.product_name_lenght".`; for `reveneu` it gave none (nothing within the cut-off). For **tables** (`SELECT * FROM oders`, `order_item`, `selers`) it gave **no hint at all**: the error is only `relation "oders" does not exist`. That is where our function helps most: in the repair loop of 'Text-to-SQL, version one', where the error goes back to the model, a line "did you mean `orders`?" turns a vague error into a precise one.

**Suggest, do not correct silently.** 'Messy data in SQL' repaired `gmial.com` with a table of typos someone had checked, not with a guess. The same rule holds here: a suggestion goes back to the person or into the model's next attempt, and the query is rewritten only when the change is certain. One search over the 54 names took **5.26 ms** in Python (median of 21 runs), fast enough to run on every error.

**The standard library's "did you mean".** Python's `difflib.get_close_matches(word, possibilities, n=3, cutoff=0.6)` scores with `SequenceMatcher`, which looks for the longest blocks of letters the two words share, not for the fewest changes: its ratio is 2 × M ÷ T, where M is the number of matched letters and T the letters of both words together. Worked: `oders` and `orders` match 5 letters out of 11, 2 × 5 ÷ 11 = **0.909**. It found the same first name as ours for all nine typos in the lab, and nothing for `reveneu` too (0.5 against `review_id`), but it fills its three places more freely: for `oders` it also offers `order_items` (0.625) and `order_id` (0.615), names 4 or more changes away. sqlglot uses it for its own "Did you mean postgres?". For a large vocabulary (a million words), comparing with every word is too slow; PostgreSQL's extensions `fuzzystrmatch` (with `levenshtein()`, words up to 255 characters) and `pg_trgm` (similarity of three-letter pieces, which an index can speed up) do it inside the database. We did not install them: our 54 names do not need them.

### 8. Relative one: the longest increasing subsequence

**The question.** In a list of numbers, find the longest **subsequence** (some of the numbers, kept in their order, gaps allowed) in which each number is bigger than the one before. It is called the **longest increasing subsequence** (LIS). It is not the longest run of neighbors: in `[10, 9, 2, 5, 3, 7, 101, 18]` the longest increasing subsequence is `2, 3, 7, 18` (or `2, 5, 7, 101`), length **4**, with gaps.

On the shop: the orders per month from January 2017 to August 2018 (the 20 months with full data, counted with one `GROUP BY`, SQL's way of counting per group, on `orders`; the query is in the drill's file) never rise for long, yet a chain of **11** months each beat the one before it in that chain: 2017-01 (800), 2017-02 (1,780), 2017-03 (2,682), 2017-05 (3,700), 2017-07 (4,026), 2017-08 (4,331), 2017-10 (4,631), 2017-12 (5,673), 2018-06 (6,167), 2018-07 (6,292), 2018-08 (6,512).

**The O(n²) table.** The subproblem: best[i] = the length of the longest increasing subsequence that **ends** at position i. It is either the number alone (1), or the number added after a longer one that ends at a smaller number before it:

> best[i] = 1 + max( best[j] for every j before i with values[j] < values[i] ), or 1 if there is none

Read it as: "the best chain ending at i is one longer than the best chain ending at any earlier, smaller number". The answer is the largest best[i]. Worked, `[10, 9, 2, 5, 3, 7, 101, 18]`: best = 1, 1, 1, 2 (5 after 2), 2 (3 after 2), 3 (7 after 5 or 3), 4 (101 after 7), 4 (18 after 7). The largest is 4. Two loops: **O(n²)** time, O(n) memory. Keeping, for each i, the j it came from lets you walk back and print the chain itself, as the drill's `lis_one_example()` does for the months.

**The O(n log n) way, with binary search.** Keep a list `tails`, where tails[k] is the **smallest number that can end** an increasing subsequence of length k + 1 among the numbers seen so far. A small end is better: more numbers can follow it. `tails` is always sorted, so binary search works on it. For each new number v:

1. find i = the first position whose tail is at least v: `bisect.bisect_left(tails, v)`, the lower_bound of 'Drill: binary search without mistakes';
2. if i is past the end, v is bigger than every tail: append it, a subsequence one longer than any so far;
3. otherwise replace tails[i] by v: v is a smaller end for the subsequences of length i + 1.

The answer is `len(tails)`. Worked, the same list:

| v | tails after it | why |
|---|---|---|
| 10 | [10] | first number |
| 9 | [9] | 9 is a smaller end for length 1 |
| 2 | [2] | smaller again |
| 5 | [2, 5] | bigger than every tail: append |
| 3 | [2, 3] | 3 is a smaller end for length 2 than 5 |
| 7 | [2, 3, 7] | append |
| 101 | [2, 3, 7, 101] | append |
| 18 | [2, 3, 7, 18] | a smaller end for length 4 |

Length 4. Be careful: `tails` is **not** a subsequence of the list in general (here it happens to be one; try `[3, 4, 1]`, which ends with tails `[1, 4]`, while 1 comes after 4). Only its length is the answer. For "never going down" (equal numbers allowed), use `bisect_right` instead. This algorithm is old (Michael Fredman discussed it in 1975 and credited a variant to Donald Knuth), and its idea is also known as **patience sorting**, after a card game in which cards are dealt onto piles.

**Measured** (median of 3 runs): on 4,000 random numbers the O(n²) table took 403.1 ms and the bisect version **0.55 ms**; doubling the list made the table about 4 times slower (95.8 ms at 2,000) and the bisect version about 2 times. On a million random numbers the bisect version took 223 ms and found a length of 1,998; for random numbers the expected length is about 2 × √n, and 2 × √1,000,000 = 2,000.

### 9. Relative two: the fewest coins, the number of ways, the knapsack

**The question.** Coins of given values, as many of each as you like. Pay an amount with the fewest coins, or say it cannot be done.

**Greedy is not always right.** The obvious method, **greedy** (always take the biggest coin that still fits), works for the Brazilian coins (5, 10, 25, 50 centavos and 1 real): the lab checked every sum up to R$ 100 (2,000 sums) and greedy was never worse. But with coins 1, 3 and 4 and the sum 6, greedy takes 4, then 1, then 1: **3 coins**. The best is 3 + 3: **2 coins**. With coins 1, 10 and 25 and the sum 30, greedy pays 25 + 1 + 1 + 1 + 1 + 1, six coins, against 10 + 10 + 10. The lab counted the sums up to 100 where greedy is wrong: 24 for coins 1, 3, 4 and 30 for coins 1, 10, 25. Coin sets for which greedy always works are called **canonical**; an interviewer who asks this question has chosen a set that is not.

**The table.** best[s] = the fewest coins that pay the sum s. The last coin paid is some coin c; before it, the sum s − c was paid the best way:

> best[s] = min over the coins c ≤ s of ( best[s − c] + 1 ),  best[0] = 0

Read it as: "the fewest coins for s is one more than the fewest for what is left after the last coin, choosing the best last coin". A sum that no mix of coins makes keeps the value "impossible" (`math.inf`, Python's infinity, a number bigger than any other), and the function returns −1 for it. Worked, coins 1, 3, 4:

| s | 0 | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|---|
| best[s] | 0 | 1 | 2 | 1 | 1 | 2 | **2** |
| from | | 0 + coin 1 | 1 + coin 1 | 0 + coin 3 | 0 + coin 4 | 4 + coin 1 | 3 + coin 3 |

For s = 6: last coin 1 gives best[5] + 1 = 3, last coin 3 gives best[3] + 1 = 2, last coin 4 gives best[2] + 1 = 3. Smallest: 2. Time **O(amount × number of coins)**, memory O(amount): every sum up to 10,000 with 5 coins took 4.3 ms. Remember the coin chosen for each sum to print the coins themselves.

**The number of ways** (the follow-up, "coin change II"): how many different mixes pay the amount? ways[0] = 1, and for each coin in turn, for every sum s from that coin up, ways[s] += ways[s − coin]. The order of the two loops matters. With the **coins outside**, each mix is counted once: coins 1, 2, 5 pay 5 in **4** ways (5; 2 + 2 + 1; 2 + 1 + 1 + 1; 1 × 5). With the **sums outside**, every order is counted separately (1 + 2 + 2 and 2 + 1 + 2 count twice): **9**.

**The 0/1 knapsack** (bank ML 43 names it next to coin change): items with a weight and a value, a bag that holds a total weight W, and each item **at most once**. best[c] = the most value that fits in capacity c. For each item (weight w, value v), go through the capacities **from W down to w**: best[c] = max(best[c], best[c − w] + v). Going down matters: best[c − w] still holds the value **without** this item, so the item is used once. Going up would let best[c − w] already contain the item, and it could be taken again, which is the "as many as you like" of the coins. Worked, items (1 kg, 1), (3 kg, 4), (4 kg, 5), (5 kg, 7) and a bag of 7 kg: the best is the 3 kg and the 4 kg items, value **9**. Time O(number of items × W).

### 10. A recipe for any dynamic programming question

The three problems above follow the same five steps. Say them out loud in an interview:

1. **The state:** what does one cell mean, in one sentence? "d(i, j) is the distance between the first i letters and the first j letters"; "best[i] is the longest increasing subsequence ending at i"; "best[s] is the fewest coins for the sum s".
2. **The rule** (the **recurrence**): how a cell follows from smaller cells. Usually "look at the last step": the last letters, the last number, the last coin.
3. **The base cases:** the cells that need no rule (the empty word, the sum 0).
4. **The order:** fill cells only after the cells they need (row by row; sums from small to large; capacities downwards for the 0/1 knapsack). Or write the recursion and add a memo.
5. **The answer and the cost:** which cell holds the answer (the bottom-right corner; the largest best[i]; best[amount]), and the time = number of cells × work per cell.

A sign that a question wants dynamic programming: "the fewest", "the most", "the number of ways", "the longest", on choices made one after another, where a greedy choice can be shown wrong by a small example.

### Key terms

| Term | Meaning |
|---|---|
| **Edit distance (Levenshtein distance)** | The smallest number of one-letter inserts, deletes and replacements that turn one word into another: `reveneu` → `revenue` is 2 |
| **Prefix** | The first letters of a word: "", "r", "re", "rev" for `rev` |
| **Subproblem** | A smaller question of the same kind whose answer helps answer the big one, such as the distance between two prefixes |
| **Recurrence** | The rule that gives an answer from the answers of smaller subproblems |
| **Base case** | A smallest case that needs no rule and where recursion stops: the distance from the empty word is the other word's length |
| **Recursion** | A function that calls itself on a smaller input |
| **Overlapping subproblems** | The same subproblems coming up many times: 64 questions behind 72,958 calls |
| **Optimal substructure** | The best answer is built from the best answers of subproblems |
| **Memoization** | Remembering the answer of every call in a dictionary, so that no call is computed twice (top-down) |
| **Table of results (tabulation)** | Filling the answers of all subproblems in an order in which each needs only cells already filled (bottom-up) |
| **Dynamic programming** | Solving a problem from the stored answers of its overlapping subproblems, each computed once |
| **Call stack, RecursionError** | The calls waiting for the calls they made; Python stops at 1,000 by default with a RecursionError |
| **Wagner–Fischer algorithm** | The table that computes the edit distance in O(m × n), row by row |
| **Transposition** | Two neighboring letters swapped, as in `reveneu` |
| **Damerau–Levenshtein distance, OSA** | Edit distance in which a transposition costs 1; OSA (optimal string alignment) is the common version that may not edit swapped letters again |
| **Longest common subsequence (LCS)** | The longest list of items found in both sequences in the same order, gaps allowed |
| **Cut-off (did you mean)** | The largest distance a suggestion may have: min(3, half the typed length) in PostgreSQL's hint |
| **Longest increasing subsequence (LIS)** | The longest subsequence of a list in which each number is bigger than the one before |
| **Patience sorting** | The O(n log n) method for the LIS that keeps the smallest end of each length and binary searches it |
| **Greedy algorithm** | Taking the best-looking choice at each step without looking ahead; right for some coin sets, wrong for 1, 3, 4 |
| **Canonical coin system** | A set of coins for which greedy always gives the fewest coins |
| **0/1 knapsack** | Choosing items, each at most once, of the most total value within a weight limit |

### Common mistakes

- Writing the plain recursion and stopping there: correct, but 12 million calls for two words of 10 letters.
- Forgetting the base cases, or writing d(0, j) = 0: the distance from the empty word is j, not 0.
- Building the table with `[[0] * cols] * rows`: every row is the same list, and writing one cell writes a whole column.
- Making the table len(a) × len(b) instead of (len(a) + 1) × (len(b) + 1): the empty prefix needs its own row and column.
- Mixing up `a[i]` and `a[i - 1]`: table row i stands for the first i letters, whose last letter is `a[i - 1]`.
- Calling a swap one edit in the plain edit distance: it is 2; it is 1 only in the Damerau (OSA) variant.
- Suggesting the nearest name with no cut-off: "reveneu" would get "review_id".
- Thinking that edit distance finds names with the same meaning: it compares spelling only.
- Confusing a subsequence (gaps allowed) with a run of neighbors (a substring or subarray).
- Returning the list `tails` as the increasing subsequence: only its length is right.
- Paying coins greedily without checking that the coin set allows it; using `best = [0] * (amount + 1)` so that impossible sums look free.
- Going through capacities upwards in the 0/1 knapsack: items get used twice.

### Read more

- Wikipedia, [*Levenshtein distance*](https://en.wikipedia.org/wiki/Levenshtein_distance): the definition, the bounds, the recursion and the table, and the relation to the LCS.
- Wikipedia, [*Damerau–Levenshtein distance*](https://en.wikipedia.org/wiki/Damerau%E2%80%93Levenshtein_distance): transpositions, the OSA variant and its `ca` → `abc` oddity, and Damerau's 80%.
- Wikipedia, [*Dynamic programming*](https://en.wikipedia.org/wiki/Dynamic_programming): Bellman, the story of the name, optimal substructure and overlapping subproblems, top-down and bottom-up.
- PostgreSQL source code, [`parse_relation.c`](https://github.com/postgres/postgres/blob/master/src/backend/parser/parse_relation.c): `updateFuzzyAttrMatchState`, the hint "Perhaps you meant to reference the column", with its cut-off of 3 and of half the length.
- PostgreSQL documentation, [*fuzzystrmatch*](https://www.postgresql.org/docs/current/fuzzystrmatch.html) (`levenshtein()`, `levenshtein_less_equal()`) and [*pg_trgm*](https://www.postgresql.org/docs/current/pgtrgm.html) (similarity by three-letter pieces, with indexes).
- Python documentation, [*difflib*](https://docs.python.org/3/library/difflib.html) (`get_close_matches`, `SequenceMatcher.ratio`) and [*functools*](https://docs.python.org/3/library/functools.html) (`cache`, `lru_cache`).
- Wikipedia, [*Longest increasing subsequence*](https://en.wikipedia.org/wiki/Longest_increasing_subsequence) and [*Change-making problem*](https://en.wikipedia.org/wiki/Change-making_problem) (greedy, canonical coin systems, the table).
- On LeetCode (the best-known site of interview puzzles; search by name): *Edit Distance* (72), *Longest Increasing Subsequence* (300), *Coin Change* (322), *Coin Change II* (518), *Longest Common Subsequence* (1143).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The drill needs no database; the last part of the timings reads the database `orbit` without changing it.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/114-drill-did-you-mean-edit-distance/task.py`](../../gym/114-drill-did-you-mean-edit-distance/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/114-drill-did-you-mean-edit-distance/test_task.py) next to it. The ready parts of the file: the switch to memoization (`memo=True`), the printing of the table and the walk back through it (`format_table`, `edit_steps`), the swap variant (`osa_distance`), the shop's names and `did_you_mean` (built on your table), the O(n²) LIS with the chain itself, greedy coins, and `main()`. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The rule, as a recursion (3 min)

Gap 1 is the body of `d(i, j)` inside `edit_distance_recursive` (about 5 lines). Before you type, say the rule out loud: *two base cases, then the smallest of delete, insert, and keep-or-replace.* Run only its tests (`-k recursive` runs only the tests whose name contains `recursive`):

```bash
uv run pytest gym/114-drill-did-you-mean-edit-distance -k recursive
```

Four tests: nine known pairs, without and with the memo (`kitten` → `sitting` is 3); 300 random short words compared with a **brute force** (a slow search that tries every chain of one-letter changes, first all chains of one change, then of two, and so on, so it is clearly right); and two words of 40 letters with the memo, which the plain recursion could never finish. When `4 passed`, go on.

### 2. The table (3 min)

Gap 2 fills `distance_table` (about 8 lines): row 0 and column 0, then the double loop with the three neighbors. The line that makes a new list for each row is ready, with a comment about the trap.

```bash
uv run pytest gym/114-drill-did-you-mean-edit-distance -k "table or did_you_mean or osa"
```

Eight tests: the whole table for `reveneu` and `revenue` cell by cell (row 0, column 0, the zeros of `reven`, the corner 2); that the rows are separate lists; 500 random pairs against your recursion; the symmetry, the two bounds and "a detour through a third word is never shorter", on 300 random triples; two words of 300 letters; and the ready `did_you_mean` and `osa_distance`, which now work because they call your table.

### 3. The two relatives, against the clock (3 min)

Set a timer for three minutes. The gaps, each with its hint in the file:

3. `lis_length_fast(values)`: for each value, `i = lower_bound(tails, v)`, then append or replace (about 6 lines; theory part 8). `lower_bound` is ready: it is `bisect.bisect_left`.
4. `fewest_coins(coins, amount)`: the double loop over sums and coins (about 4 lines; theory part 9). The start, `best = [0] + [math.inf] * amount`, and the return line are ready.

```bash
uv run pytest gym/114-drill-did-you-mean-edit-distance
```

Before you write anything: `18 failed, 1 skipped`. When all your lines are right: `18 passed, 1 skipped`. The tests compare your LIS with the O(n²) table and with trying every subsequence on 1,000 random lists, run it on 200,000 numbers (where the O(n²) table would need about 20 billion steps), and compare your coins with trying every combination on 300 random cases. The skipped test compares the edit distance with the library rapidfuzz, which is not one of the project's libraries; it runs only where rapidfuzz is installed. We ran it once on a filled-in copy without installing anything into the project (`uv run --with rapidfuzz ...` lends a library to one command): 1,000 random pairs, all equal.

### 4. The table, the names and the timings (1 min)

Run the whole file:

```bash
uv run python gym/114-drill-did-you-mean-edit-distance/task.py
```

With your lines filled in, it starts with the table of theory part 5, then:

```
  steps: keep r, keep e, keep v, keep e, keep n, replace e by u, replace u by e
   'reveneu' -> 'revenue'  recursion 2, memo 2, table 2, with swaps (OSA) 1
    'kitten' -> 'sitting'  recursion 3, memo 3, table 3, with swaps (OSA) 3
        'ca' -> 'abc'      recursion 3, memo 3, table 3, with swaps (OSA) 3
    'lenght' -> 'length'   recursion 2, memo 2, table 2, with swaps (OSA) 1

Did you mean? Over the 54 names of the shop's tables and columns
  'oders'                    cut-off 2: ['orders']
                             nearest: orders (1), order_id (4), sellers (4)
  ...
  'reveneu'                  cut-off 3: nothing close
                             nearest: review_id (5), orders (6), price (6)

The longest increasing subsequence of the orders per month, 2017-01 to 2018-08
  O(n²) table: 11, with bisect: 11
  one of them: 2017-01 (800), 2017-02 (1,780), 2017-03 (2,682), 2017-05 (3,700), ...

The fewest coins
  coins [1, 3, 4], sum 6: greedy [4, 1, 1], fewest 2
  coins [1, 10, 25], sum 30: greedy [25, 1, 1, 1, 1, 1], fewest 3
  coins [5, 10, 25, 50, 100], sum 185: greedy [100, 50, 25, 10], fewest 4
  coins [2, 4], sum 3: greedy None, fewest -1
```

(The `...` stand for lines left out here; the full list is the table of theory part 7.) Before your gaps are filled, this command stops with an error in `edit_steps`, because the empty table has no path back: run the tests first.

Now the timings. [`time_edit_distance.py`](../../labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py) has its own finished functions, so it works before you fill your gaps. Every time is a **median** (the middle value after sorting) of several runs, because other programs share this server. Part 6 connects to the database `orbit` with `connect()` of `shop_db.py` in a **read-only transaction** (a group of statements that is not allowed to change anything), checks the names and sends the typos to see PostgreSQL's own hints; if the database is not running, it says so and skips that part. It takes about 20 seconds:

```bash
uv run python labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py
```

Ours (parts 1 and 2 shortened):

```
1. Plain recursion: two random words of n letters (median of 3 runs)
   n =  7:       72,958 calls  x5.41        12.32 ms   (table:  64 cells)
   n = 10:   12,146,179 calls  x5.54      2057.25 ms   (table: 121 cells)
2. Recursion with memo against the table (median of 5 runs)
   n = 400: memo 160,801 cells   191.47 ms   table 160,801 cells    44.69 ms   distance 361
   n = 800: table 204.6 ms (four times the cells of n = 400)
   memo with Python's limit of 1000 nested calls: works for 450 letters, RecursionError at 500
3. Did you mean? Over 54 names: one search took 5.26 ms (median of 21 runs)
4. Longest increasing subsequence of n random numbers (median of 3 runs)
   n = 4,000: length 116   O(n²) table    403.1 ms   bisect   0.55 ms
   n = 1,000,000: length 1,998, bisect 223 ms; 2 x sqrt(n) = 2,000
5. Greedy against the table, for every sum from 1 to the limit
   coins [1, 3, 4]              sums up to    100: greedy wrong on  24 of 100  first at 6: greedy 3 coins, table 2
   coins [1, 10, 25]            sums up to    100: greedy wrong on  30 of 100  first at 30: greedy 6 coins, table 3
   coins [5, 10, 25, 50, 100]   sums up to 10,000: greedy wrong on   0 of 2,000
6. The database `orbit` (read-only transaction)
   52 columns in 9 tables; same names as SHOP_TABLES: True
   SELECT * FROM oders                              (no hint)
   SELECT product_name_length FROM products         Perhaps you meant to reference the column "products.product_name_lenght".
   SELECT reveneu FROM order_items                  (no hint)
```

We ran it three times: most times moved by less than 10%, the shortest ones more (the bisect LIS on 4,000 numbers from 0.55 to 0.81 ms), and every comparison kept its order; the counts (calls, cells, suggestions, lengths, the sums where greedy is wrong, the limit of 450 letters) were the same every time ([`results.md`](../../labs/114-drill-did-you-mean-edit-distance/results.md) has all three runs). Yours will differ. What to look at:

- **Part 1:** each extra letter multiplies the calls by about 5.5; the table has (n + 1)² cells.
- **Part 2:** the same O(m × n) work, four times faster as a table; the memo dies at 500 letters, the table does not.
- **Part 4:** O(n²) against O(n log n): 733 times faster at 4,000 numbers.
- **Part 6:** PostgreSQL hints for columns but never for tables: that gap is what `did_you_mean` fills.

### What you built

- The edit distance three ways, plain recursion, memo and table, all checked against a brute force: [`gym/114-drill-did-you-mean-edit-distance/task.py`](../../gym/114-drill-did-you-mean-edit-distance/task.py)
- The table for `reveneu` and `revenue`, read out loud and walked back to the two changes
- `did_you_mean` over the 54 real names of the shop, with PostgreSQL's cut-off, refusing to guess for `reveneu`
- The longest increasing subsequence in O(n²) and in O(n log n) (11 rising months of orders), and the fewest coins with the case where greedy fails, all checked by [`test_task.py`](../../gym/114-drill-did-you-mean-edit-distance/test_task.py)
- The timings and PostgreSQL's own hints: [`labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py`](../../labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py)
- An answer for Ines: a suggestion within min(3, half the length) changes, nothing otherwise, and the place where it helps most (table names, where PostgreSQL gives no hint)

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **edit distance** is the smallest number of one-letter inserts, deletes and replacements between two words; a **prefix** is the first letters of a word; **memoization** remembers the answer of every call; **dynamic programming** answers a big question from the stored answers of smaller ones.

**1.** In the table for `reveneu` (rows) and `revenue` (columns), table[5][5] = 0. What does that cell say?

- A. The fifth letters of the two words are different
- B. The whole words are 0 changes apart
- C. The first five letters of each word, `reven` and `reven`, are 0 changes apart
- D. Five changes are needed

**Your answer:**

**2.** Why is row 0 of the table 0, 1, 2, 3, 4, 5, 6, 7?

- A. It counts the letters of `reveneu`
- B. Row 0 is the empty prefix of the first word: turning nothing into the first j letters of `revenue` takes j inserts
- C. It is a starting guess that the loop corrects later
- D. Python fills new lists with 0, 1, 2, ...

**Your answer:**

**3.** For two words of 7 letters, the plain recursion made 72,958 calls, and the table has 64 cells. Why so many calls?

- A. Python's function calls are slow
- B. The words had many different letters
- C. Each call does 72,958 ÷ 64 steps of work
- D. The same subproblems are computed again and again (they overlap): d(5, 5) alone is reached through d(6, 6), d(6, 5) and d(5, 6), each of them reached in several ways

**Your answer:**

**4.** The recursion with memo and the table both compute 160,801 cells for two words of 400 letters. What did the lab show about them?

- A. They took the same time
- B. The memo was faster, because it computes only the cells it needs
- C. Both failed at 500 letters
- D. The table was about four times faster (44.7 against 191.5 ms), and the memo stopped with a RecursionError at 500 letters, because its waiting calls pile up past Python's limit of 1,000, while the table has no recursion

**Your answer:**

**5.** `reveneu` → `revenue` is 2 for the edit distance and 1 for `osa_distance`. Why?

- A. OSA ignores the last letter
- B. Two neighboring letters are swapped: the edit distance needs two replacements, while the Damerau (OSA) variant allows a swap of neighbors as one change
- C. The edit distance counts letters, OSA counts words
- D. OSA is the edit distance divided by two

**Your answer:**

**6.** `did_you_mean("reveneu", names)` returned nothing, although `review_id` is the nearest name. Why is that the right behavior?

- A. `review_id` is 5 changes away, above the cut-off of 3, and it means something else; revenue is not a column but a sum of `price` (or `payment_value`), so guessing would mislead
- B. The function failed because the word is too long
- C. Names with an underscore are never suggested
- D. The cut-off for 7 letters is 0

**Your answer:**

**7.** The cut-off is min(3, ⌊length ÷ 2⌋). Why does `selers` get both `sellers` and `orders`?

- A. `selers` has 6 letters, so the limit is min(3, 3) = 3; `sellers` is 1 change away and `orders` 3, so both pass, closest first
- B. Both names end in "ers"
- C. The function always returns two names
- D. `orders` is 1 change away too

**Your answer:**

**8.** In `lis_length_fast`, after the numbers `10, 9, 2, 5, 3`, the list `tails` is `[2, 3]`. What does it hold?

- A. The longest increasing subsequence found so far, in order
- B. The two smallest numbers seen
- C. The positions of the subsequence
- D. tails[k] is the smallest number that can end an increasing subsequence of length k + 1: 2 for length 1, 3 for length 2 (better than 5, because more numbers can follow a smaller end)

**Your answer:**

**9.** With coins 1, 3 and 4, greedy pays 6 as 4 + 1 + 1. What does the table do differently?

- A. It sorts the coins the other way
- B. It tries only the smallest coin
- C. For each sum s it tries every coin as the last one and keeps the smallest best[s − c] + 1; for 6, the coin 3 gives best[3] + 1 = 2 coins (3 + 3)
- D. It is greedy too, but starts from the smallest sum

**Your answer:**

**10.** What do the edit distance table of two words of lengths m and n cost, and what can you save?

- A. O(m × n) time, one fixed piece of work per cell; the memory can go down to two rows, O(min(m, n)), when only the number is needed, but reading the changes back needs the whole table
- B. O(m + n) time and memory
- C. O(2ᵐ) time, like the plain recursion
- D. O(m × n) time, and the memory cannot be reduced

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Edit distance:** the smallest number of one-letter inserts, deletes and replacements between two words.
- **Dynamic programming:** answering a big question from the stored answers of smaller questions of the same kind, each computed once.
- **Memoization:** remembering the answer of every call of a recursive function (top-down); the **table** fills all answers in order (bottom-up).
- **Subsequence:** some items of a list, in their order, with gaps allowed.
- **Greedy:** taking the best-looking choice at each step without looking ahead.

### Coding round (AI and machine learning engineering)

**1. Compute the edit distance between two strings. Explain the table you fill in.**

*State what a cell means, the rule with its three choices, the base cases, the order of filling. Walk through a small pair. Then the cost, the two-row saving, and how to get the changes themselves.*

**2. Find the length of the longest increasing subsequence of an array. Can you do better than O(n²)?**

*First the table "best ending at i", then the sorted list of smallest ends with binary search. Say what that list does and does not hold.*

**3. Find the fewest coins that make up an amount. Then: how many ways? And the 0/1 knapsack?**

*Show greedy failing on a small example first. Then the rule over the last coin. For the follow-ups, the order of the loops is the whole trick.*

**4. How do you recognize a dynamic programming problem, and how do you choose between memoization and a table?**

*The two properties, a five-step recipe, and the trade-offs in Python.*

**5. Our text-to-SQL assistant gets names wrong. Design "did you mean?" for table and column names.**

*Where the names come from, the distance, the cut-off and ties, where the suggestion goes, what to do when nothing is close, and what changes for a million names.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 440 | Solve a dynamic programming problem in a coding round: say the state, the rule and the order, and write it top-down or bottom-up | [Interview questions 1 and 4](#answers-interview-questions), [Theory, parts 2 to 5 and 10](#2-look-at-the-last-letters-the-rule-that-makes-it-small) |
| ML 41 | Compute the edit distance between two strings | [Interview question 1](#answers-interview-questions), [Theory, parts 2 to 6](#5-the-table-the-same-answers-filled-in-order), [Practice, steps 1 and 2](#1-the-rule-as-a-recursion-3-min) |
| ML 42 | Find the longest increasing subsequence, in O(n²) and in O(n log n) | [Interview question 2](#answers-interview-questions), [Theory, part 8](#8-relative-one-the-longest-increasing-subsequence), [Practice, step 3](#3-the-two-relatives-against-the-clock-3-min) |
| ML 43 | Coin change (the fewest coins, the number of ways) and the knapsack | [Interview question 3](#answers-interview-questions), [Theory, part 9](#9-relative-two-the-fewest-coins-the-number-of-ways-the-knapsack), [Practice, step 3](#3-the-two-relatives-against-the-clock-3-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 114 | [Drill: did you mean? Edit distance](phase-10-text-to-sql/114-drill-did-you-mean-edit-distance.md) | Drill | 7/10 | 9/10 | 2027-04-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 114 · Drill: did you mean? Edit distance | Edit distance of two words of 400 letters: the table in Python | 44.7 ms, 160,801 cells (memo: 191.5 ms; RecursionError at 500 letters) | plain recursion: 72,958 calls for 7 letters, 12.1 million for 10 (2.06 s) | `uv run python labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py` |
| N+1 | 114 · Drill: did you mean? Edit distance | Longest increasing subsequence of 4,000 random numbers: bisect, O(n log n) | 0.55 ms | O(n²) table: 403.1 ms | `uv run python labs/114-drill-did-you-mean-edit-distance/time_edit_distance.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 114: drill, did you mean? Edit distance"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'How fast is your code?', the rules for counting work: a function that calls itself twice on n − 1 doubles its calls with every extra item, O(2ⁿ), "like the waits of exponential backoff without a cap". This page's plain recursion calls itself three times, so it grows even faster: about 5.5 times per extra letter.
*Why not the others:* B: one call per item would be a function calling itself once. C: merge sort calls itself twice on **half** the input, not on n − 1. D: n² is two nested loops, not two calls per level.

**2. C.** Taught in 'Python traps that interviewers love', theory on references: the outer `* 3` repeats a reference to one inner list, so all three rows are the same list, and that page printed `[[9, 0, 0], [9, 0, 0], [9, 0, 0]]`. The fix, `[[0] * 3 for _ in range(3)]`, makes a new row each time; this drill's table uses it, and a test checks that the rows are separate lists.
*Why not the others:* A: that is what the fixed version prints. B: lists of lists can be changed. D: `grid[0][0]` changes one position of a row, not a whole row.

**3. B.** Taught in 'Python traps that interviewers love', theory part 3: a shared default is wanted as a cache that lives as long as the program, and it should be written so that a reader sees it: `functools.lru_cache` (Python's ready-made cache for a function) or a module-level dictionary with a clear name. Memoization in this drill is exactly such a cache, made visible with `functools.cache`.
*Why not the others:* A: that page named the deliberate case. C: a function called once never notices the sharing. D: lists and dictionaries are both mutable; the same rule holds.

**4. D.** Taught in 'Generators, decorators and context managers': `@timed` above a `def` is short for `total_fares = timed(total_fares)`, run once when Python reads the `def`; the name then points to the wrapper. This drill uses the same fact: `d = functools.cache(d)` is what `@functools.cache` would do, and the recursive calls inside `d` find the cached version under the name `d`.
*Why not the others:* A: the decorator runs once at definition, but it does not call the function. B: a generator needs `yield`. C: pytest marks are other decorators (`@pytest.mark...`).

**5. B.** Taught in 'Drill: running totals': P[0] = 0 is the sum before the first number, and a stretch that starts at position 0 has the sum P[j] − P[0]. Without the 0 counted once, `[3, 4]` with k = 7 is never found. It is the same idea as row 0 and column 0 of this page's table: the empty start must be in the table, or every answer that begins there is lost.
*Why not the others:* A: nothing is divided. C: `Counter()` starts empty without trouble. D: negative numbers are handled by the hash map itself, with or without the 0.

**6. C.** Taught in 'Drill: binary search without mistakes', theory part 3: "the search is O(log n), but the insert moves the values after it: O(n)". The LIS of this page avoids that cost: it never inserts into `tails`, it only appends at the end or replaces one value, both O(1) after the O(log n) search.
*Why not the others:* A: inserting in the middle of a Python list moves everything after it. B: the search alone is O(log n). D: nothing is sorted again.

**7. D.** Taught in 'Drill: binary search without mistakes', theory part 6: on a question that is not monotone, binary search "returns some position where no turns into yes, not the first one, and no error tells you". That is why the page asked for one sentence explaining why a bigger number can never turn a yes back into a no. The LIS of this page relies on the same kind of guarantee: `tails` is always sorted.
*Why not the others:* A: Python has no way to know. B: the loop still ends, because the range shrinks every round. C: it may return a wrong place, not the right one slowly.

**8. A.** Taught in 'Drill: two pointers on text', theory part 6: branching at every mismatch gives up to 2^k paths; the standard answer is n minus the longest palindromic subsequence, found with a table of all pairs of positions in O(n²): "this method, filling a table of answers to smaller questions, is called dynamic programming", and that page named this drill as the place it is taught.
*Why not the others:* B: the letters to delete can be anywhere. C: sorting destroys the order a palindrome depends on. D: the table is polynomial, not 2^k.

**9. D.** Taught in 'Answer scores', theory part 6: ROUGE-L uses "the longest list of words found in both texts in the same order, with gaps allowed"; "days 30" against "30 days" has an LCS of 1 word, so ROUGE-L 0.5 while word-overlap F1 is 1. Its `lcs_length()` fills a table with one cell per pair of words, the same kind of table as this page's edit distance; theory part 6 here gives the formula m + n − 2L that links them.
*Why not the others:* A: that is word-overlap F1, which ignores order. B: that would be the longest common substring, with no gaps. C: the shorter text may share nothing with the longer one.

**10. A.** Taught in 'Messy data in SQL', theory part 2: repair what is certain, with a small table of typos written inside the query (`VALUES ('gmial.com', 'gmail.com'), ...`) joined on the provider; the providers went from 17 (seven of them typos) to 10. This page keeps that rule: edit distance **suggests** `orders` for `oders`, but a change is made silently only when it is certain.
*Why not the others:* B: deleting would lose real customers. C: a guess is not a certain repair, and that page did it in SQL. D: `gamil.com` and `google.com` both start with "g"; such a rule would break good addresses.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** table[i][j] is the distance between the first i letters of `reveneu` and the first j letters of `revenue`. For i = j = 5 both prefixes are `reven`, identical, so 0 changes (theory part 5). The zeros run down the diagonal because each comes from the zero above-left with cost 0.
*Why not the others:* A: the fifth letters are both `n`; and a cell describes whole prefixes, not one letter. B: the whole words are the bottom-right cell, 2. D: 0 means no change.

**2. B.** Row 0 stands for the empty prefix of the first word. Turning "" into `r` needs 1 insert, into `re` 2, into all of `revenue` 7. These are base cases: they are true by definition, and every other cell is built on them (theory parts 2 and 5).
*Why not the others:* A: row 0 runs along the columns, the letters of `revenue`. C: the base cases are final, never corrected. D: Python fills `[0] * cols` with zeros; the code writes 0 to 7.

**3. D.** Each call makes three calls, and the small questions are shared by many bigger ones: overlapping subproblems. There are only 8 × 8 = 64 different questions (i, j) for 7 letters, yet the plain recursion asks them 72,958 times in all; at 10 letters, 121 questions and 12,146,179 calls (theory part 3).
*Why not the others:* A: a faster call would not change the count. B: the count does not depend on the letters at all: every call always tries all three choices. C: each call does a fixed small amount of work; the problem is the number of calls.

**4. D.** Measured (theory part 4): 191.5 ms for the memo against 44.7 ms for the table on the same 160,801 cells, because every answer of the memo passes through a function call and a dictionary lookup. And the memo's waiting calls pile up to about the length of both words: it worked for 450 letters and raised RecursionError at 500; the table computed 2,000 letters.
*Why not the others:* A: the table was about four times faster. B: here every cell is needed, so the memo computes the same 160,801 cells. C: only the memo has a recursion limit.

**5. B.** The last two letters of `reveneu` are `eu`, of `revenue` `ue`: two neighboring letters swapped, a **transposition**. With only insert, delete and replace, it takes two replacements; the Damerau variant (OSA) adds a fourth choice, table[i − 2][j − 2] + 1, so the swap costs 1 (theory part 6). `lenght` → `length` is the same case.
*Why not the others:* A: OSA uses every letter. C: both work on letters. D: there is no such rule; `kitten` → `sitting` is 3 for both.

**6. A.** The cut-off for 7 letters is min(3, ⌊7 ÷ 2⌋) = 3, and `review_id` is 5 changes away. More importantly, edit distance compares spelling, not meaning: the shop has no revenue column; revenue is a sum of `price` in `order_items` (or of `payment_value`). Suggesting `review_id` would send Noor, or the model, the wrong way (theory part 7). PostgreSQL gave no hint for `reveneu` either.
*Why not the others:* B: the function handles any length. C: most of the suggestions have underscores (`customer_state`). D: the cut-off is 3, not 0.

**7. A.** `selers` has 6 letters, ⌊6 ÷ 2⌋ = 3, and min(3, 3) = 3. `sellers` needs 1 insert; `orders` needs 3 changes; both are within 3, and they come back closest first (theory part 7). PostgreSQL's own rule would allow the same distances.
*Why not the others:* B: a shared ending lowers the distance, but the rule is the number. C: `oders` got only one name. D: `selers` → `orders` is 3 changes, not 1.

**8. D.** tails[k] is the smallest end of an increasing subsequence of length k + 1 seen so far. After 10, 9, 2, 5, 3: the best end for length 1 is 2, and for length 2 it is 3 (2, 3), better than 5 (2, 5) because a smaller end lets more numbers follow (theory part 8). Each new number either appends (a longer subsequence) or replaces the first tail that is at least itself.
*Why not the others:* A: `tails` is not in general a subsequence of the list (for `[3, 4, 1]` it ends as `[1, 4]`). B: it holds ends of subsequences, not only small numbers. C: it holds values, not positions.

**9. C.** best[s] tries every coin as the last one: best[6] = min(best[5] + 1, best[3] + 1, best[2] + 1) = min(3, 2, 3) = 2, through the coin 3 after best[3] = 1 (theory part 9). Greedy takes the 4 because it looks best now, and is stuck paying 2 with 1 + 1.
*Why not the others:* A: the order of the coins does not change the table's answer. B: it tries every coin. D: it is not greedy: it compares all choices for each sum.

**10. A.** (m + 1) × (n + 1) cells with a fixed piece of work each: O(m × n) time; measured 44.7 ms at 400 letters and 204.6 ms at 800. Each row needs only the row above, so two rows give O(min(m, n)) memory for the number alone; reading the changes back needs the whole table (theory part 5).
*Why not the others:* B: every pair of prefixes is a cell, so it is a product, not a sum. C: that is the plain recursion. D: the two-row trick reduces it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compute the edit distance between two strings. Explain the table you fill in.

- **Clarify:** which operations and costs (insert, delete, replace, each 1; transpositions too?), case sensitivity, the length of the strings, the number only or the operations as well.
- **State:** dp[i][j] = the distance between the first i characters of a and the first j characters of b (a **prefix** of each). Table (m + 1) × (n + 1): the extra row and column are the empty prefixes.
- **Base cases:** dp[0][j] = j (j inserts), dp[i][0] = i (i deletes).
- **Recurrence:** dp[i][j] = min(dp[i−1][j] + 1 (delete), dp[i][j−1] + 1 (insert), dp[i−1][j−1] + (a[i−1] ≠ b[j−1])) (keep or replace). Fill row by row: each cell needs above, left and above-left.

```python
def edit_distance(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a  # keep the shorter word in the row: O(min(m, n)) memory
    prev = list(range(len(b) + 1))  # row 0: j inserts
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)  # column 0: i deletes
        for j in range(1, len(b) + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost)
        prev = cur
    return prev[-1]
```

- **Walk through:** `reveneu` → `revenue`: zeros along the diagonal for `reven`, dp[6][6] = 1 (one replacement), dp[7][7] = 2. The answer is the bottom-right cell.
- **Complexity:** O(m × n) time; O(min(m, n)) memory with two rows. Measured in Python: 44.7 ms for two strings of 400 characters.
- **Follow-ups:** the operations themselves: keep the full table and walk back from the corner, choosing the neighbor that produced each value. **Transpositions:** add dp[i−2][j−2] + 1 when the last two characters are swapped (OSA; the full Damerau–Levenshtein differs on `ca` → `abc`: 3 against 2). **Only "is it within k?":** fill only a band of width 2k + 1 around the diagonal, O(k × n), and stop early once every cell of a row is above k; PostgreSQL offers such an accelerated version for small distances, `levenshtein_less_equal`. **Different costs:** put the costs in place of the 1s. **Why the recursion is not enough:** it is exponential (72,958 calls for 7 letters); add a memo or use the table.

#### 2. Find the length of the longest increasing subsequence of an array. Can you do better than O(n²)?

- **Clarify:** strictly increasing or non-decreasing? The length or the subsequence itself? A subsequence keeps order and allows gaps (not a subarray).
- **O(n²):** best[i] = 1 + max(best[j] for j < i with a[j] < a[i]), else 1; the answer is max(best). Keep `came_from[i]` to rebuild the subsequence.
- **O(n log n):** `tails[k]` = the smallest end of an increasing subsequence of length k + 1. For each x: i = bisect_left(tails, x); append if i == len(tails), else tails[i] = x. Answer len(tails).

```python
import bisect


def lis_length(nums: list[int]) -> int:
    tails: list[int] = []  # tails[k]: smallest end of an increasing run of length k + 1
    for x in nums:
        i = bisect.bisect_left(tails, x)  # bisect_right for non-decreasing
        if i == len(tails):
            tails.append(x)  # extends the longest so far
        else:
            tails[i] = x  # a smaller end for length i + 1
    return len(tails)
```

- **Walk through:** `[10, 9, 2, 5, 3, 7, 101, 18]`: tails [10], [9], [2], [2, 5], [2, 3], [2, 3, 7], [2, 3, 7, 101], [2, 3, 7, 18]: 4.
- **Why it works:** tails stays sorted (a smaller end for length k + 1 is always above the end for length k), so binary search is valid; replacing keeps every length's best end.
- **Pitfall:** tails is not the subsequence (`[3, 4, 1]` ends with [1, 4]); to rebuild, store the index of each tail and a predecessor array.
- **Measured:** 4,000 random numbers, O(n²) 403 ms against 0.55 ms; a million numbers in 223 ms, length 1,998 (about 2√n for random data).
- **Related:** Russian doll envelopes (sort by width up and height down, then LIS on heights); the longest chain of pairs; the LCS, whose table is the edit distance's cousin.

#### 3. Find the fewest coins that make up an amount. Then: how many ways? And the 0/1 knapsack?

- **Greedy fails:** coins [1, 3, 4], amount 6: greedy 4 + 1 + 1 (3 coins), best 3 + 3 (2). Greedy is optimal only for **canonical** systems (real coins usually are).
- **Fewest coins:** dp[s] = min over coins c ≤ s of dp[s − c] + 1, dp[0] = 0, unreachable = infinity → −1.

```python
import math


def fewest_coins(coins: list[int], amount: int) -> int:
    best = [0] + [math.inf] * amount
    for s in range(1, amount + 1):
        for c in coins:
            if c <= s:
                best[s] = min(best[s], best[s - c] + 1)
    return -1 if best[amount] == math.inf else int(best[amount])


def count_ways(coins: list[int], amount: int) -> int:
    ways = [1] + [0] * amount  # one way to pay 0: no coins
    for c in coins:  # coins outside: each combination counted once
        for s in range(c, amount + 1):
            ways[s] += ways[s - c]
    return ways[amount]


def knapsack_01(items: list[tuple[int, int]], capacity: int) -> int:
    best = [0] * (capacity + 1)  # best value for each capacity
    for weight, value in items:
        for c in range(capacity, weight - 1, -1):  # downwards: each item at most once
            best[c] = max(best[c], best[c - weight] + value)
    return best[capacity]
```

- **Complexity:** coins O(amount × k) time, O(amount) memory; the knapsack O(items × capacity). This is **pseudo-polynomial**: it grows with the amount's value, not with the number of digits needed to write it.
- **Worked:** fewest_coins([1, 3, 4], 6) = 2; count_ways([1, 2, 5], 5) = 4 (with the loops swapped, 9 ordered sequences); knapsack_01([(1, 1), (3, 4), (4, 5), (5, 7)], 7) = 9 (the 3 kg and 4 kg items).
- **The loop order is the trick:** coins outside = combinations, sums outside = permutations; capacities downwards = each item once (0/1), upwards = unlimited copies.

#### 4. How do you recognize a dynamic programming problem, and how do you choose between memoization and a table?

- **Signals:** "fewest / most / number of ways / longest / can it be done", over a sequence of choices; a small counterexample defeats greedy; the brute force would try exponentially many combinations.
- **The two properties:** **optimal substructure** (the best answer is made of best answers to subproblems) and **overlapping subproblems** (the same subproblems recur; without overlap it is divide and conquer, such as merge sort).
- **Recipe:** (1) state in one sentence, (2) recurrence from the last step, (3) base cases, (4) order of evaluation, (5) answer cell and cost = cells × work per cell.
- **Top-down (memoization):** write the recursion, add `@functools.cache` or a dict. Fast to write, computes only reachable states, close to the recurrence. In Python: call overhead (4 times slower than the table in our run) and the recursion limit (RecursionError at 500 letters each).
- **Bottom-up (tabulation):** no recursion, faster, and you can drop old rows (two rows for edit distance, one array for coins). Needs an explicit order.
- **Example to cite:** edit distance, 7 letters each: 72,958 plain calls against 64 cells.

#### 5. Our text-to-SQL assistant gets names wrong. Design "did you mean?" for table and column names.

- **Vocabulary:** the names that exist, read from the catalog (`information_schema.columns`) or from the code that creates the tables; refresh when the schema changes. Our shop: 9 tables, 45 distinct columns, 54 names.
- **Matching:** normalize (strip, lower case), exact match first; else edit distance to every name (O(names × length²); 5.3 ms in Python for 54 names). OSA if swaps are common.
- **Cut-off and ties:** PostgreSQL's rule, at most min(3, ⌊length / 2⌋) changes; it gives no hint when three or more names tie. Return a few candidates, closest first; scope by the table in the query when known (the column must exist in the tables of the FROM clause).
- **Nothing close is an answer:** "reveneu" must not become `review_id`. Spelling is not meaning: business words (revenue = sum of `price`) belong in a data dictionary given to the model, and synonyms can be matched by embeddings.
- **Where it goes:** into the repair loop: append "did you mean `orders`?" to the database error that goes back to the model. PostgreSQL already hints for columns, never for tables (measured), so the table names matter most. To a person, show the suggestion; change the query silently only when the change is certain.
- **At scale:** a million names or words: do not compare with each. Use a trigram index (`pg_trgm`) to fetch candidates, then rank them by edit distance; or precompute deletions (the SymSpell idea) or a BK-tree (a tree of words arranged by their distances), which relies on the **triangle inequality**: a detour through a third word is never shorter, so whole branches can be skipped.
- **Measure it:** count, on the exam, how many failed queries had a misspelled name, and whether the suggestion fixed them after the repair step.

### Answers: practice

Gap 1, the body of `d(i, j)` (in place of `return 0`):

```python
        if i == 0:
            return j  # empty prefix of a: j inserts
        if j == 0:
            return i  # empty prefix of b: i deletes
        cost = 0 if a[i - 1] == b[j - 1] else 1  # keep (0) or replace (1) the last letter
        return min(d(i - 1, j) + 1, d(i, j - 1) + 1, d(i - 1, j - 1) + cost)
```

Gap 2, in `distance_table` (before `return table`):

```python
    for j in range(cols):
        table[0][j] = j  # row 0: the empty prefix of a needs j inserts
    for i in range(rows):
        table[i][0] = i  # column 0: i deletes
    for i in range(1, rows):
        for j in range(1, cols):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            table[i][j] = min(
                table[i - 1][j] + 1,  # delete a[i - 1]
                table[i][j - 1] + 1,  # insert b[j - 1]
                table[i - 1][j - 1] + cost,  # keep (cost 0) or replace (cost 1)
            )
```

Gap 3, in `lis_length_fast` (before `return len(tails)`):

```python
    for v in values:
        i = lower_bound(tails, v)  # the first tail >= v
        if i == len(tails):
            tails.append(v)  # longer than every subsequence so far
        else:
            tails[i] = v  # a smaller end for the subsequences of length i + 1
```

Gap 4, in `fewest_coins` (before the return line):

```python
    for s in range(1, amount + 1):
        for c in coins:
            if c <= s:
                best[s] = min(best[s], best[s - c] + 1)
```

With these lines, `uv run pytest gym/114-drill-did-you-mean-edit-distance` says `18 passed, 1 skipped`.

Notes:

- In gap 1, writing the base cases after the `cost` line reads `a[-1]` when i == 0 (Python's last letter, not an error) and gives wrong answers; the base cases must come first.
- In gap 1, a shortcut is allowed: when the last letters are equal, `return d(i - 1, j - 1)` alone is always right (keeping a matching letter is never worse). It makes the plain recursion faster on similar words but does not change its worst case.
- In gap 2, `range(rows)` for column 0 and `range(cols)` for row 0 both write cell [0][0] = 0: harmless.
- In gap 3, `bisect_right` instead of `lower_bound` (which is `bisect_left`) counts equal numbers as rising: `[7, 7, 7]` would give 3, and the test with `[7, 7, 7, 7]` fails.
- In gap 4, the loops may also be swapped (coins outside, sums inside): for the fewest coins both orders give the same answer, unlike the number of ways.

---

<!-- nav:start -->
**Previous:** [113 · Numbers you can trust: tables and charts](113-numbers-you-can-trust-tables-and-charts.md) · **Next:** [115 · Review: text-to-SQL](115-review-text-to-sql.md) · [Phase 10: Ask the data](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Orbit has a console, with three tabs to click.* (The Orbit console, in 7 iterations)
<!-- nav:end -->
