# 057 · Drill: tables in place

`ML` · `Drill` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** solve the two classic coding-round puzzles on a grid of numbers: turn a square grid by ninety degrees without building a second grid, and read a grid of any shape in a spiral. Work through them the way 'Drill: two numbers that add up' taught (restate, clarify, edge cases, brute force first, then the better plan), trace every index by hand on a 4 × 4 example, prove that "in place" really holds with `id()` and a memory count, and compare your turn with NumPy's `np.rot90`, which turns nothing at all.

**You will learn:** what "in place" means (O(1) extra memory: a few variables, whatever the size of the grid) and why interviewers ask for it; how to check it with `id()`, with a memory count and with `np.shares_memory`; the one rule that says where every number goes in a turn, read out loud and worked on real cells; two ways to turn in place, two flips (transpose, then reverse every row) and layer by layer (four numbers moved in a cycle), clockwise and counter-clockwise; how to read a grid in a spiral with four boundaries, and the three edge cases that break most first tries (one row left, one column left, an empty grid); why `np.rot90` returns a view and not a turned grid, and what `a[:] = np.rot90(a)` really costs; what the measurements on a photo of 1,000 × 1,000 pixels say about each way.

**Words you need first:**

- **Python, list, loop, function:** Python is the programming language of this course. A **list** holds values in order, `[3, 1, 4]`, and each value has a **position** (an **index**), counted from 0; a **for loop** repeats the same steps for each value; a **function** is a named piece of code that takes values in and gives a value back.
- **Matrix, row, column, shape, transpose:** a **matrix** is a table of numbers; its **rows** go across, its **columns** go down, and its **shape** is "rows × columns", such as 3 × 4. The **transpose** swaps rows and columns: row 0 becomes column 0. The **identity matrix** has 1s on the line from the top-left corner to the bottom-right one and 0s elsewhere. All of this is in 'Matrices: tables that transform'. On this page a matrix is stored in Python as a **grid**: a list of rows, each row a list, so `grid[r][c]` is the number in row r, column c.
- **Big O and extra memory:** big O says how the work or the memory grows with the size of the input: O(1) stays the same, O(n) grows like n, O(n²) like n × n ('Drill: count things with Python'). **Extra memory** (also called auxiliary space) is what a solution needs *besides* its input ('How fast is your code?').
- **The routine of a coding round:** restate the task, ask the clarifying questions, write examples with the edge cases, say the brute force and the better plan with their costs, code, test ('Drill: two numbers that add up').
- **NumPy array, view:** **NumPy** is the Python library for fast math on tables of numbers; its **array** keeps the numbers side by side in one block of memory. A **view** is a second name for the same block, read with another shape or order; a **copy** is a new block ('Search by meaning in NumPy').
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers. `uv run pytest FOLDER` runs the tests of one folder (`uv` is the tool that runs Python with the project's packages).

> **From Priya, head of the shop:** Sellers take product photos with the phone held sideways, so in the shop many products lie on their side. The small machine that prepares our square thumbnails has room for one copy of a big photo, not two, so it has to turn each photo where it lies. Please write the turn both ways, with a check that it really makes no second copy, and a quick way to read a photo's outer frame, so we can catch the photos that came with a black border.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Plan on paper, fill four gaps against the clock, run Priya's photo and the measurements | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Drill: two numbers that add up', whose routine this drill uses again: the loop invariant, brute force first, mutants, and the memory of two pointers. Three come from 'How fast is your code?' (extra memory, sorting in place, hidden loops), one from 'Drill: count things with Python', and two from further back: views and copies in NumPy, and the first normal form. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 057` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **pointer** is a variable that holds a position in a list; **big O** says how the work or memory grows with the size n of the input; a **test** is a small program that checks another program on inputs whose right answer is known.

**1.** *(review: 'Drill: two numbers that add up')* Two pointers walk a sorted list from both ends towards each other, looking for two numbers that add up to a target. Which rule stays true at every step of the walk (its **loop invariant**)?

- A. The left number is always smaller than half the target
- B. The sum of the two numbers grows at every step
- C. Every pair that adds up to the target lies between the two pointers, so nothing outside them can still be part of an answer
- D. The two pointers always stay the same distance apart

**Your answer:**

**2.** *(review: 'Drill: two numbers that add up')* In the routine for a coding round, you say the **brute force** (trying every possibility) and its cost before the better idea, even though you will not code it. Why?

- A. Interviewers want the slowest solution in the final code
- B. Brute force is always fast enough for an interview
- C. It shows that you understood the task, it is the baseline the better idea must beat, and it becomes the reference that tests compare the fast version with
- D. To use up time while you think of the real answer

**Your answer:**

**3.** *(review: 'Drill: two numbers that add up')* All your tests pass. How can you check that the tests themselves are good?

- A. Run them a second time: if they pass twice, they are good
- B. Break the code on purpose in small ways (each broken copy is a **mutant**) and check that some test fails on each one; a mutant that passes shows a missing test
- C. Count them: ten tests are always enough
- D. Delete the tests that pass, and keep the ones that fail

**Your answer:**

**4.** *(review: 'Drill: two numbers that add up')* On a sorted list of a million numbers, two pointers took 96 bytes of new memory; the dictionary version took 82.5 MB. Why do two pointers need so little?

- A. They keep only two positions, whatever the size of the list: O(1) extra memory; the dictionary keeps every number it has passed: O(n)
- B. They copy the list into a smaller type of number first
- C. Python frees the list while the pointers walk it
- D. The measurement was wrong: every solution needs memory that grows with n

**Your answer:**

**5.** *(review: 'How fast is your code?')* An interviewer asks for a solution with "O(1) extra space". Which memory counts?

- A. All the memory of the program, the input included
- B. Only what the solution needs besides its input; the input is there anyway
- C. Only the memory of the answer it returns
- D. Only the memory on the graphics card

**Your answer:**

**6.** *(review: 'How fast is your code?')* What does `ids.sort()` give that `sorted(ids)` does not, when memory is the limit?

- A. It sorts the list itself instead of building a sorted copy, so it needs almost no extra memory (Python's sort may still need room for up to half the list while it merges sorted pieces)
- B. It is O(n) instead of O(n log n)
- C. It sorts a copy, so the original list is safe
- D. Nothing: the two are the same function under two names

**Your answer:**

**7.** *(review: 'How fast is your code?')* A function walks a list of n items once, and for each item checks `if item in seen:`, where `seen` is a Python **list** that grows to n items. What is its time complexity?

- A. O(n): it is one loop
- B. O(log n): the list is searched by halving
- C. O(1): checking is instant
- D. O(n²): `in` on a list compares item by item, a hidden loop of up to n steps inside a loop of n steps

**Your answer:**

**8.** *(review: 'Drill: count things with Python')* A log has n lines and u different addresses. Counting the addresses costs O(n); sorting the counts costs O(u log u). How do you write the cost of the whole solution?

- A. O(n), because counting comes first
- B. O(u), because u is the smaller number
- C. O(n × u log u), because the two steps multiply
- D. O(n + u log u): steps one after the other add up, and each size gets its own letter

**Your answer:**

**9.** *(review: 'Search by meaning in NumPy')* `m` is a NumPy array. Which of these gives a **copy** (a new block of memory) and not a **view** (a second name for the same block)?

- A. `m[[0, 1]]`, the rows picked by a list of positions (fancy indexing)
- B. `m[:2]`, the first two rows
- C. `m[:, :256]`, the first 256 numbers of every row
- D. `m.T`, the transpose

**Your answer:**

**10.** *(review: 'Keys and normal forms')* A table of orders has a cell `products: 5d7c2306, 5e21d5ca, a62e25e0`, a list of product ids in one cell. Which rule does it break?

- A. The third normal form: a column depends on another column that is not the key
- B. The second normal form: a column depends on only part of the key
- C. The first normal form: every cell must hold one value, not a list
- D. No rule: a list in a cell is the tidiest way to store it

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two puzzles on a grid, the index arithmetic behind them, and what "in place" means and costs. Every new word is explained the first time it appears.

### 1. Two classic grid tasks, and the questions to ask first

A **grid** here is a table of numbers stored as a list of rows: `grid = [[1, 2], [3, 4]]` has two rows, and `grid[1][0]` is 3 (row 1, column 0). In math the same table is a **matrix**, with its **shape** rows × columns ('Matrices: tables that transform'). Interviewers like grids because one wrong index (a `+ 1` missing, a row and a column swapped) breaks the answer in a way that small examples catch, so they show how carefully you work.

**Task 1, the turn.** *"Given an n × n matrix, rotate it by ninety degrees clockwise, in place."* (LeetCode, the best-known site of interview puzzles, calls it *Rotate Image*, problem 48.) **Clockwise** means the way the hands of a clock move: the top row becomes the right column. A 4 × 4 example, the grid `make_grid(4, 4)` of the practice:

```
before            after a clockwise turn
 1  2  3  4        13  9  5  1
 5  6  7  8        14 10  6  2
 9 10 11 12        15 11  7  3
13 14 15 16        16 12  8  4
```

Read the top row of "before", 1 2 3 4: it is now the right column of "after", from top to bottom.

**Task 2, the spiral.** *"Given an m × n matrix, return all its elements in spiral order."* (LeetCode's *Spiral Matrix*, problem 54.) Start at the top-left corner, walk right along the top row, down the right column, left along the bottom row, up the left column, then do the same on the ring inside, until every number is read once. For the same 4 × 4 grid: 1, 2, 3, 4, 8, 12, 16, 15, 14, 13, 9, 5, 6, 7, 11, 10.

**The routine first.** 'Drill: two numbers that add up' taught six steps for any coding question: restate, clarify, examples and edge cases, plan out loud (brute force first), code, test. The **clarifying questions** (questions whose answer changes the code) for these two tasks:

| Question | Why it changes the code |
|---|---|
| Is the matrix always square? | The turn in place works only for n × n: a 3 × 5 grid turned is 5 × 3, a different shape, so it cannot stay in the same rows. The spiral must work for any shape. |
| Must it be in place, or may I return a new matrix? | A new matrix is a four-line loop; in place needs one of the two ways of parts 4 and 5. |
| Clockwise or counter-clockwise? Or 180 degrees? | Each direction has its own rule (part 3). |
| Can it be empty? One row? One column? | These are the **edge cases** (unusual inputs at the border of what code expects) of the spiral (part 6). |
| A list of lists, or a NumPy array? | NumPy has a ready turn, `np.rot90`, but it is not in place (part 7). |
| What do I return? | An in-place function changes its input and returns nothing, by Python's convention (part 2). |

**Brute force for the turn**, the plan you say first: build a new n × n grid and copy each number to its new place, `turned[c][n - 1 - r] = grid[r][c]` (part 3 explains the rule). O(n²) time, which no solution can beat, because every number must move. But O(n²) **extra memory**: a whole second grid. That is exactly what "in place" forbids, and the reason the question exists. The practice keeps this version, `rotate_copy_clockwise()`, as the reference the tests compare with.

### 2. What "in place" means, and how to check it

An algorithm works **in place** when it changes its input where it lies, with only a few extra variables, whatever the size of the input: **O(1) extra memory**. (Some books allow a little more, such as O(log n); the interview meaning is O(1).) Everyday picture: rearranging the books on one shelf by swapping two at a time needs one free hand; the copy way needs a second, empty shelf as long as the first.

**Why interviewers ask for it.**

- **Memory is the limit.** A photo of 1,000 × 1,000 pixels stored as a Python list of lists takes about 8 MB of references (one per cell); a second copy doubles that (we measured 8,060,684 bytes for the copy, part 8). On a phone, on a small machine like Priya's, or on a graphics card full of a model, there is no room for the second copy.
- **It tests care with indexes.** Writing to a new grid forgives a lot. Writing into the same grid means every number you overwrite must already be saved or already moved.
- **It is the honest cost.** "O(n²) time and O(1) extra memory" is the full answer; "O(n²)" alone hides that the copy way uses as much memory again as the input.

**Python's in-place habits.** Python names the difference in its own functions:

| In place: changes the list, returns `None` | A new object: the input stays as it was |
|---|---|
| `nums.sort()` | `sorted(nums)` |
| `row.reverse()` | `row[::-1]` (a slice that walks backwards: a new list) |
| `grid.reverse()` (the order of the rows) | `grid[::-1]` |
| `nums += [7]` | `nums = nums + [7]` |

Returning `None` is a warning sign by design: `row = row.reverse()` sets `row` to `None`, so the mistake shows at once. Our in-place functions follow the same convention.

**How to check that it really is in place.** Three tools, from the simplest:

1. **`id()`**: Python's built-in function that gives the number that names an object while it lives (in CPython, the usual Python, its address in memory). The same id before and after means the same object, changed; a different id means a new object was put in its place. `before = id(grid)`, then turn, then `id(grid) == before`. For a grid, check the rows too: `grid[r] = grid[r][::-1]` keeps the outer list but swaps in a new list for every row. The tests of the practice compare the ids of the grid and of all its rows.
2. **A memory count:** `peak_memory()` from 'How fast is your code?' measures the most memory new Python objects took at one moment during a call, with **tracemalloc** (Python's own tool that counts the memory its objects take). An in-place turn of a 1,000 × 1,000 grid peaked at 284 bytes, the copy at 8,060,684 (part 8). 284 bytes is a few loop counters: whole numbers above 256 are separate objects of about 28 bytes, so the counters cost a little, the same at every size.
3. **`np.shares_memory(a, b)`** for NumPy arrays: `True` if the two arrays use some of the same memory. It tells a view from a copy (part 7).

### 3. Where each number goes: index arithmetic

**Index arithmetic** means computing positions with small formulas, such as `n - 1 - r`, instead of walking with a counter. One rule says where every number of a clockwise turn goes:

> clockwise: (r, c) → (c, n − 1 − r)

Read it as: "the number in row r, column c moves to row c, column n minus one minus r". Here n is the size of the grid (4 for a 4 × 4 grid), and n − 1 is the last index, because positions are counted from 0. Worked example on the 4 × 4 grid of part 1, n − 1 = 3:

- The 2 sits at (0, 1): row 0, column 1. It moves to (1, 3 − 0) = (1, 3): row 1, last column. In "after", row 1 is `14 10 6 2`: the 2 is last. Right.
- The 13 sits at (3, 0). It moves to (0, 3 − 3) = (0, 0): the top-left corner. Right.
- The 7 sits at (1, 2). It moves to (2, 3 − 1) = (2, 2). Row 2 of "after" is `15 11 7 3`: the 7 is at column 2. Right.

Why the rule has this form: after a clockwise turn, the old column number becomes the new row number (the old left column is now the top row, and so on), and the old row number, counted from the bottom instead of from the top, becomes the new column. "Counted from the other end" is always `n - 1 - index`: index 0 becomes 3, index 3 becomes 0.

The other turns, each with the same kind of example (the 2 at (0, 1), n − 1 = 3):

> counter-clockwise: (r, c) → (n − 1 − c, r)

Read it as: "the number in row r, column c moves to row n minus one minus c, column r". The 2 moves to (3 − 1, 0) = (2, 0): row 2, first column.

> half turn (180 degrees): (r, c) → (n − 1 − r, n − 1 − c)

Read it as: "both indexes are counted from the other end". The 2 moves to (3, 2): the bottom row, third column. A half turn is two clockwise turns: apply the first rule twice, (0, 1) → (1, 3) → (3, 2). The same.

**Why you cannot just write each number to its new place.** The obvious in-place loop, `grid[c][n - 1 - r] = grid[r][c]` for every cell, overwrites (1, 3), which still holds the 8, before the 8 has moved anywhere: the 8 is lost. Every in-place turn must either swap numbers in pairs (part 4) or save one number and move a whole cycle (part 5).

### 4. Way one: two flips

A turn is two mirror images one after the other, and each mirror image is easy to do in place because it only swaps numbers in pairs.

**Flip 1, the transpose**, the mirror image over the **main diagonal** (the line of cells (0, 0), (1, 1), (2, 2), ... from the top-left corner to the bottom-right one):

> transpose: (r, c) → (c, r)

Read it as: "the number in row r, column c moves to row c, column r": rows become columns. The 2 at (0, 1) moves to (1, 0) and the 5 at (1, 0) moves to (0, 1): they **swap**. Every cell above the diagonal swaps with its mirror cell below it; the cells on the diagonal stay. So the loop visits only the cells with c > r:

```python
for r in range(n):
    for c in range(r + 1, n):  # only right of the diagonal: each pair swaps once
        grid[r][c], grid[c][r] = grid[c][r], grid[r][c]
```

The line `a, b = b, a` swaps two values in Python without a third variable that you can see (Python keeps the two values for a moment while it assigns them). Why only c > r: if c went over all columns, the pair (0, 1)–(1, 0) would swap once at r = 0, c = 1 and again at r = 1, c = 0, and two swaps put everything back. A 4 × 4 grid has 4 × 3 ÷ 2 = 6 pairs above the diagonal: 2↔5, 3↔9, 4↔13, 7↔10, 8↔14, 12↔15.

**Flip 2, reverse every row**, the mirror image left to right:

> reverse a row: (r, c) → (r, n − 1 − c)

Read it as: "the row stays, and the column is counted from the other end". `row.reverse()` does it in place, swapping the first and the last item, then the second and the second to last, and so on.

**Together:** (r, c) → (c, r) by the transpose, then → (c, n − 1 − r) by the reverse. That is exactly the clockwise rule of part 3. Traced on the 4 × 4 grid:

```
start              after the transpose     after reversing every row
 1  2  3  4         1  5  9 13             13  9  5  1
 5  6  7  8         2  6 10 14             14 10  6  2
 9 10 11 12         3  7 11 15             15 11  7  3
13 14 15 16         4  8 12 16             16 12  8  4
```

**Counter-clockwise** uses the other mirror second: transpose, then reverse the **order of the rows** (the last row comes first), `grid.reverse()`. The rule: (r, c) → (c, r) → (n − 1 − c, r), the counter-clockwise rule. `grid.reverse()` moves the row lists themselves, it does not copy them: still in place. (Two more combinations work too: reverse the order of the rows first and then transpose gives clockwise; reverse every row first and then transpose gives counter-clockwise. A half turn is "reverse every row and reverse the order of the rows", no transpose.)

**Cost:** the transpose does n(n − 1)/2 swaps and the reverses n × n/2 more: O(n²) time, O(1) extra memory. Measured on 1,000 × 1,000: 34.7 ms and 284 bytes.

### 5. Way two: layer by layer

The second way moves each number once, straight to its final place, a ring at a time.

A **layer** (or ring) is the set of cells at the same distance from the edge: layer 0 is the outer frame, layer 1 the frame just inside it, and so on. An n × n grid has n // 2 layers (`//` is division that drops the remainder): a 4 × 4 grid has 2, a 5 × 5 grid has 2 plus the middle cell, which a turn leaves where it is.

**The cycle of four.** Take a cell on the top side of layer i, at (i, j). The clockwise rule sends it to (j, n − 1 − i), on the right side; that cell goes to the bottom side, that one to the left side, and the left one back to the top. Four cells, each number moving one corner on:

| Side | Cell | Its number goes to |
|---|---|---|
| top | (i, j) | the right side, (j, n − 1 − i) |
| right | (j, n − 1 − i) | the bottom side, (n − 1 − i, n − 1 − j) |
| bottom | (n − 1 − i, n − 1 − j) | the left side, (n − 1 − j, i) |
| left | (n − 1 − j, i) | the top side, (i, j) |

Each row of the table is the clockwise rule applied to the cell before it. Check the first one: (r, c) = (i, j) goes to (c, n − 1 − r) = (j, n − 1 − i).

**Moving a cycle with one saved number.** Save the top number in a variable `keep`. Then fill the cells *backwards* around the cycle, so that each cell is read before it is overwritten: top ← left, left ← bottom, bottom ← right, and last, right ← `keep`. Everyday picture: four people on four chairs each move one chair on; one stands up first, the others shift into the free chair one by one, and the one standing sits down in the last free chair.

**Which j for layer i:** j runs from i to n − 2 − i, which is `range(i, n - 1 - i)` in Python. The top side of layer i has the cells from column i to column n − 1 − i, but its last cell is the top-right corner, which is also the first cell of the right side: its cycle was already moved by j = i, so including it would turn those four corners twice.

**The trace on 4 × 4** (n − 1 = 3). Layer 0 has j = 0, 1, 2; layer 1 has j = 1.

| Layer i, j | Top cell | Right cell | Bottom cell | Left cell | Numbers before (top, right, bottom, left) | After |
|---|---|---|---|---|---|---|
| 0, 0 | (0, 0) | (0, 3) | (3, 3) | (3, 0) | 1, 4, 16, 13 | 13, 1, 4, 16 |
| 0, 1 | (0, 1) | (1, 3) | (3, 2) | (2, 0) | 2, 8, 15, 9 | 9, 2, 8, 15 |
| 0, 2 | (0, 2) | (2, 3) | (3, 1) | (1, 0) | 3, 12, 14, 5 | 5, 3, 12, 14 |
| 1, 1 | (1, 1) | (1, 2) | (2, 2) | (2, 1) | 6, 7, 11, 10 | 10, 6, 7, 11 |

Read the first row: the 1 (top) went to the right corner, the 4 (right) to the bottom corner, the 16 (bottom) to the left corner, the 13 (left) to the top corner. After the four cycles every one of the 16 cells has moved once, and the grid is the "after" of part 1. A 4 × 4 grid needs 4 cycles: n² / 4 for an even n, (n² − 1) / 4 for an odd n (the middle cell stays).

**Counter-clockwise** uses the same four cells and moves each number one corner the other way: top ← right, right ← bottom, bottom ← left, left ← `keep`. It is written out in the practice file, `rotate_layers_counter_clockwise()`, as an example to read.

**Cost:** O(n²) time, O(1) extra memory (one saved number). Measured on 1,000 × 1,000: 98.0 ms and 284 bytes. It moves each number once, the two flips about twice, but the two flips are faster in Python: `row.reverse()` runs in C (the compiled language Python itself is written in), while every cycle here computes `n - 1 - j` and friends in Python, step by step. Both are O(n²); the constant differs. In an interview, either way is a full answer; the two flips are easier to get right under pressure, and layer by layer shows that you can do the index arithmetic.

### 6. Reading a grid in a spiral

The spiral does not change the grid; it only reads it in a clever order. The tool is four **boundaries**: `top` and `bottom`, the first and last row not yet read, and `left` and `right`, the first and last column not yet read. Each walk along a side reads one row or column and moves one boundary inwards:

1. along the top row, columns `left` to `right`; then `top += 1` (that row is done);
2. down the right column, rows `top` to `bottom`; then `right -= 1`;
3. **only if `top <= bottom`**: along the bottom row, columns `right` back to `left`; then `bottom -= 1`;
4. **only if `left <= right`**: up the left column, rows `bottom` back to `top`; then `left += 1`;

and repeat while `top <= bottom` and `left <= right`. Python's `range(right, left - 1, -1)` counts backwards from `right` to `left` (the stop value `left - 1` is not included, and `-1` is the step).

**The trace on 4 × 4.** At the start top = 0, bottom = 3, left = 0, right = 3.

| Walk | Reads | Boundaries after |
|---|---|---|
| top row 0, columns 0..3 | 1, 2, 3, 4 | top = 1 |
| right column 3, rows 1..3 | 8, 12, 16 | right = 2 |
| bottom row 3, columns 2..0 (1 ≤ 3: yes) | 15, 14, 13 | bottom = 2 |
| left column 0, rows 2..1 (0 ≤ 2: yes) | 9, 5 | left = 1 |
| top row 1, columns 1..2 | 6, 7 | top = 2 |
| right column 2, rows 2..2 | 11 | right = 1 |
| bottom row 2, columns 1..1 (2 ≤ 2: yes) | 10 | bottom = 1 |
| left column 1, from row bottom = 1 up to row top = 2 (1 ≤ 1: yes) | nothing: bottom is already above top, so `range(1, 1, -1)` is empty | left = 2 |

Now top = 2 > bottom = 1: the loop ends with 16 numbers, each read once.

**The edge cases, and why the two "only if" checks exist.**

- **One row left in the middle.** In `make_grid(3, 4)` (3 rows, 4 columns: 1 to 4, 5 to 8, 9 to 12), after the outer ring top = 1, bottom = 1, left = 1, right = 2. The top walk reads 6, 7 and sets top = 2. Without check 3, the bottom walk would read row 1 again, backwards, and add 7 and 6 a second time. With it, 2 ≤ 1 is false and the walk is skipped. The right answer: 1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7.
- **One column left.** In `make_grid(4, 1)` (one column: 1, 2, 3, 4), the top walk reads 1, the right walk reads 2, 3, 4 and sets right = −1. Without check 4, the left walk would read 3 and 2 again, upwards. With it, 0 ≤ −1 is false. The answer: 1, 2, 3, 4.
- **One row** (`make_grid(1, 4)`): the top walk reads everything; check 3 stops the bottom walk from reading it backwards.
- **Empty grid**: `[]` has no rows, and `[[]]` has one row with nothing in it, so `len(grid[0])` is 0 and `right` would start at −1. Return `[]` at once for both, before reading `grid[0]` (which would crash on `[]`).
- **Not square** (3 × 4, 4 × 3): the four boundaries handle it; nothing assumes n × n.
- **A single number** `[[7]]`: the top walk reads 7, and every other walk is empty or skipped.

**Cost:** each number is read once: O(rows × cols) time, O(1) extra memory besides the answer list (which must hold rows × cols numbers anyway). Measured on 1,000 × 1,000: 39.7 ms.

**Two other ways you may meet.** (1) **Direction steps with a visited mark:** walk one step at a time and turn right when the next cell is outside the grid or already visited. Also O(rows × cols) time, but it needs a grid of visited marks (O(rows × cols) extra memory) or changes the input to mark cells. (2) **Peeling:** take the top row, turn the rest counter-clockwise, repeat. Short to write with NumPy (`np.rot90`), but each turn copies the rest of the grid: about rows × cols × min(rows, cols) / 2 steps and a copy each time. The tests use it as the second, differently written way that checks your spiral, because two ways written differently rarely share a mistake.

**Priya's frame check** needs only the first ring of the spiral: the outer frame. `outer_ring()` in the practice reads the four sides directly, about 2 × (rows + cols) numbers instead of all of them: 0.126 ms for the 1,000 × 1,000 photo, against 39.7 ms for the whole spiral. `has_black_frame()` then asks whether every frame pixel is darker than 30 (pixels here are whole numbers from 0, black, to 255, white).

### 7. NumPy's turn is a view, not a change

NumPy has a ready turn: `np.rot90(a, k=1)` turns **counter-clockwise** k times (the documentation: "rotation direction is from the first towards the second axis", which for a table means counter-clockwise); `np.rot90(a, k=-1)` turns clockwise. The documentation of the installed version also says what it returns: "a rotated view of m".

A **view** is the same block of memory read in another order: NumPy keeps, for each array, how many bytes to jump to reach the next row and the next column, and `np.rot90` only changes those jumps. No number moves. So:

- **It is fast and the same at every size:** 0.007 ms (7 microseconds) for the 1,000 × 1,000 photo, and 864 bytes of new memory, the small object that describes the view.
- **It is not in place:** the original array `a` is not changed at all. `np.shares_memory(np.rot90(a), a)` is `True`: two names, one block.
- **It is linked:** writing into the original changes what the view shows, and the other way round. Change `a[0, 0]` and the turned view shows the change at its own corner.
- **A real turned copy** is `np.rot90(a, k=-1).copy()`: 0.769 ms and 1,000,296 bytes (the whole 1 MB photo again, one byte per pixel).

**What about `a[:] = np.rot90(a, k=-1)`?** It writes the turned picture into `a` itself, so afterwards `a` holds the turned photo: the result is right. But the right side reads the same memory that the left side writes, and a careless loop would read numbers it has already overwritten (the trap of part 3). NumPy notices that the two **overlap** and copies the right side to a temporary array first. Measured: 1,000,392 bytes of extra memory, a whole second photo, and 0.990 ms. So it looks like a change in place, and it is one for whoever reads `a` afterwards, but it does not keep the memory promise: O(n²) extra memory, hidden. NumPy offers no turn that keeps the O(1) memory promise; if memory is the limit, the loops of parts 4 and 5 (or the same loops in a compiled language) are the way.

**In practice**, a turned photo often does not need any number moved. Phone cameras usually save the picture as the sensor saw it and write an **orientation tag** into the file (EXIF, the block of facts a camera stores in a photo), which tells viewers to turn it when they show it. And in NumPy and in PyTorch (the deep learning library of later phases) a turn, a transpose or a flip is a view, until some code needs the numbers side by side in the new order and copies them. Turning and flipping pictures on purpose is also a common way to get more training images out of the same photos (**data augmentation**), in the deep learning phases of the course.

### 8. What the measurements say

All numbers come from `main()` in the practice file, on a made-up photo of 1,000 × 1,000 pixels with a fixed seed (the start value of the random number generator, so every run gets the same photo). Times are medians (the middle value after sorting) of 7 runs, with `time_call()` from 'How fast is your code?'; memory is the peak of new Python objects, with `peak_memory()`:

| Way | Time | Extra memory | In place? |
|---|---|---|---|
| a new grid, `rotate_copy_clockwise` | 73.5 ms | 8,060,684 bytes | no |
| two flips, `rotate_clockwise` | 34.7 ms | 284 bytes | yes |
| layer by layer, `rotate_layers_clockwise` | 98.0 ms | 284 bytes | yes |
| NumPy: `np.rot90(a, k=-1)` | 0.007 ms | 864 bytes | no: a view, `a` unchanged |
| NumPy: `np.rot90(a, k=-1).copy()` | 0.769 ms | 1,000,296 bytes | no: a new array |
| NumPy: `a[:] = np.rot90(a, k=-1)` | 0.990 ms | 1,000,392 bytes | `a` is changed, but through a hidden copy |
| reading: `spiral_order` | 39.7 ms | (the answer list) | reads only |
| reading: `outer_ring` | 0.126 ms | (the answer list) | reads only |

How to read it:

- **Memory:** the copy needs about 8 MB for the 1,000 × 1,000 grid, about 8 bytes per pixel (one reference per cell, plus a little per row); the two in-place ways need 284 bytes, and the same 284 bytes for a 2,000 × 2,000 grid, while the copy grew four times, to 32,128,492 bytes (the line `memory at 2,000 x 2,000` of the output). That is O(n²) against O(1).
- **Time:** all three Python ways are O(n²), and their times differ by a constant: the two flips are fastest because half their work, `row.reverse()`, runs in C.
- **NumPy:** the array stores each pixel in one byte, side by side, so even its full copy (1 MB) is 8 times smaller than the list of lists' copy, and at 0.769 ms it took about 45 times less time than our fastest Python turn. Its view costs nothing because it moves nothing.

We ran it three times, while other programs were busy on the server. The three Python ways ranged from 73.5 to 100.1 ms (a new grid), 34.7 to 43.1 ms (two flips) and 98.0 to 123.2 ms (layer by layer), the spiral from 39.7 to 51.3 ms, and NumPy's copy from 0.766 to 0.770 ms; the order of the ways never changed, and every memory number was exactly the same in all three runs. The table shows the third run. Yours will differ a little.

### Key terms

| Term | Meaning |
|---|---|
| **In-place change** | Changing the input where it lies, with only a few extra variables whatever its size: O(1) extra memory |
| **Grid** | A table of numbers stored as a list of rows; `grid[r][c]` is row r, column c |
| **Clockwise / counter-clockwise** | The way the hands of a clock turn / the other way |
| **Index arithmetic** | Computing positions with small formulas such as `n - 1 - r`; the clockwise rule is (r, c) → (c, n − 1 − r) |
| **Main diagonal** | The cells (0, 0), (1, 1), (2, 2), ... from the top-left corner to the bottom-right one |
| **Transpose in place** | Swapping each cell above the main diagonal with its mirror cell below it: (r, c) ↔ (c, r), only for c > r |
| **Two flips** | A turn made of two mirror images: transpose, then reverse every row (clockwise) or the order of the rows (counter-clockwise) |
| **Layer by layer** | Turning one ring at a time, moving four numbers around a cycle with one saved number |
| **Layer (ring)** | The cells at the same distance from the edge of the grid; an n × n grid has n // 2 of them |
| **Boundary** | In the spiral, the first or last row or column not yet read: top, bottom, left, right |
| **Spiral order** | Reading a grid along the top, down the right, back along the bottom, up the left, then the next ring inside |
| **`id()`** | Python's function that gives the number naming an object while it lives; the same id means the same object |
| **View (in NumPy)** | The same memory read with another shape or order; `np.rot90` returns one, so nothing moves and the input is not changed |
| **Memory overlap** | When the place being written is also being read; NumPy then copies the source to a temporary array first |

### Common mistakes

- Writing each number straight to its new place in the same grid: the number that was there is lost before it moves.
- Transposing with both loops over all columns: every pair swaps twice, and the grid comes back unchanged.
- Reversing rows with `grid[r] = grid[r][::-1]`: correct numbers, but a new list for every row and O(n) extra memory at a time; `row.reverse()` changes the row itself.
- Writing `row = row.reverse()` or `return grid.sort()`: in-place methods return `None`.
- In the layer-by-layer turn, letting j reach the last cell of the top side: the corner cycle is then turned twice.
- Saving no number before the four-way move, or moving forwards around the cycle: one number is overwritten before it is read.
- In the spiral, forgetting the checks `top <= bottom` and `left <= right`: a single row or column left in the middle is read twice.
- Reading `grid[0]` before checking that the grid has rows: `[]` crashes.
- Assuming `np.rot90` turns clockwise: its default turns counter-clockwise; clockwise is `k=-1`.
- Calling `np.rot90` "in place": it returns a view and leaves the array unchanged; `a[:] = np.rot90(a)` changes `a`, but through a hidden full copy.
- Saying "O(n²)" without the memory: the copy way is O(n²) extra memory, the two in-place ways O(1).

### Read more

- NumPy documentation, [*numpy.rot90*](https://numpy.org/doc/stable/reference/generated/numpy.rot90.html): the direction of `k` and "a rotated view".
- NumPy documentation, [*numpy.shares_memory*](https://numpy.org/doc/stable/reference/generated/numpy.shares_memory.html): how to tell a view from a copy.
- Tech Interview Handbook, [*Matrix cheatsheet*](https://www.techinterviewhandbook.org/algorithms/matrix/): the grid puzzles of coding rounds, with the transpose and the edge cases.
- Wikipedia, [*In-place algorithm*](https://en.wikipedia.org/wiki/In-place_algorithm): the definitions, strict (O(1)) and looser (O(log n)).
- Python documentation, [*More on lists*](https://docs.python.org/3/tutorial/datastructures.html): `list.reverse()` and `list.sort()` change the list in place.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a drill: you write the key lines yourself, against the clock. The task is the file [`gym/057-drill-tables-in-place/task.py`](../../gym/057-drill-tables-in-place/task.py), with four gaps marked `# YOUR CODE`, and its tests are in [`test_task.py`](../../gym/057-drill-tables-in-place/test_task.py) next to it. A **grid** in the file is a list of rows, `grid[r][c]` is row r, column c, and **in place** means the function changes the grid it gets and builds no second one. The ready parts: `make_grid()` (a grid of 1, 2, 3, ... row by row), the turn into a new grid (the reference), the counter-clockwise layer-by-layer turn (an example to read), the frame check, and `main()`. The solution is in [Answers: practice](#answers-practice); try for the full time before you look.

### 1. The routine on paper (2 min)

Take the turn as an interview question: *"Rotate an n × n matrix by ninety degrees clockwise, in place."* Out loud, or on paper:

1. **Restate** it in one sentence.
2. Write three **clarifying questions** (questions whose answer changes the code). Compare with the table in [theory part 1](#1-two-classic-grid-tasks-and-the-questions-to-ask-first).
3. Write where the 2, the 13 and the 7 of `make_grid(4, 4)` go, with the rule (r, c) → (c, n − 1 − r). Check with the "after" grid of part 1.
4. Say the brute force and its cost: a new grid, O(n²) time and O(n²) extra memory. Then the plan: two flips, O(n²) time, O(1) extra memory.

Then run the tests once before writing anything (pytest prints a dot for each test that passes and an `F` for each that fails):

```bash
uv run pytest gym/057-drill-tables-in-place
```

`9 failed, 6 passed`. The six that pass check the ready parts, the empty spiral (an empty answer happens to be right there), the memory (a gap that does nothing takes no memory), and that four turns give the grid back (a gap that does nothing gives it back too).

### 2. Gaps 1 and 2: the two flips (3 min)

Set a timer. Gap 1 is `transpose_in_place` (4 lines): swap `grid[r][c]` with `grid[c][r]` for the cells right of the diagonal only. Gap 2 is two small functions: `rotate_clockwise` (3 lines: transpose, then `row.reverse()` for every row) and `rotate_counter_clockwise` (2 lines: transpose, then `grid.reverse()`). Run only their tests (`-k` picks the tests whose name contains one of the words):

```bash
uv run pytest gym/057-drill-tables-in-place -k "transpose or flips or rotate_clockwise or counter or four"
```

The tests compare your turns with `np.rot90` (NumPy's ready turn) on square grids of every size from 0 × 0 to 7 × 7, check that the grid and every row are still the same lists (with `id()`, which gives the number that names an object), and measure the memory on a 300 × 300 grid: more than 20,000 bytes means a copy. When your lines are right: `8 passed, 7 deselected` (deselected: the other tests, not run this time). If a test says a row was replaced by a new list, look for `[::-1]`.

### 3. Gap 3: layer by layer (2 min)

`rotate_layers_clockwise` (8 lines). The table of the four cells is in the function's description, and `rotate_layers_counter_clockwise()` right below it does the same in the other direction. The two loops: `for i in range(n // 2)` (the layers) and `for j in range(i, n - 1 - i)` (the top side of the layer, without its last corner). Inside: save `keep = grid[i][j]`, then fill backwards: top ← left, left ← bottom, bottom ← right, right ← `keep`.

```bash
uv run pytest gym/057-drill-tables-in-place -k layers
```

When it is right: `4 passed, 11 deselected`. Sizes 0 to 9 are tested, so both even grids (which have no middle cell) and odd ones (whose middle cell must stay) are checked.

### 4. Gap 4: the spiral (2 min)

`spiral_order` (17 lines): the four **boundaries** (`top`, `bottom`, `left`, `right`: the first and last row and column not yet read), then the loop of the four walks, with the two checks `if top <= bottom:` before the bottom walk and `if left <= right:` before the left walk.

```bash
uv run pytest gym/057-drill-tables-in-place
```

When all your lines are right: `15 passed`. The spiral tests use hand-made cases (one row, one column, 3 × 4, 4 × 3, 1 × 1, 2 × 2, `[]`, `[[]]`) and 300 random grids of 1 to 7 rows and columns, compared with a second way of reading a spiral written differently (peeling: take the top row, turn the rest with `np.rot90`, repeat). If a test shows numbers that appear twice, look at the two checks.

### 5. Priya's photo, and the measurements (1 min)

Run the whole file. It turns `make_grid(4, 4)` and checks that the grid is the same list afterwards, checks the frame of a made-up 6 × 6 photo (black frame: yes; after one bright pixel on the frame: no), then measures every way on a 1,000 × 1,000 photo, made with a fixed **seed** (the start value of the random number generator, so everyone gets the same photo). It takes about 15 seconds:

```bash
uv run python gym/057-drill-tables-in-place/task.py
```

Ours:

```
make_grid(4, 4) turned clockwise in place:
  13   9   5   1
  14  10   6   2
  15  11   7   3
  16  12   8   4
same list as before: True

6 x 6 photo: black frame? True
after one bright pixel on the frame: False
spiral of make_grid(3, 4): [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]

1,000 x 1,000 photo as a list of lists (median of 7 runs; memory: peak of new objects)
   new grid (rotate_copy_clockwise)       73.5 ms      8,060,684 bytes
   transpose + reverse rows               34.7 ms            284 bytes
   layer by layer                         98.0 ms            284 bytes
   after all the in-place turns: still the same 1,000 row lists? True
   memory at 2,000 x 2,000: new grid 32,128,492 bytes, in place 284 bytes
   spiral_order (reads every pixel)       39.7 ms
   outer_ring (reads the frame only)     0.126 ms

the same photo as a NumPy array of 1,000,000 bytes
   np.rot90 shares memory with the photo: True
   it agrees with our clockwise turn: True
   np.rot90 (a view)                     0.007 ms            864 bytes
   np.rot90(...).copy() (a new array)    0.769 ms      1,000,296 bytes
   a[:] = np.rot90(a, k=-1)              0.990 ms      1,000,392 bytes
```

Read it as Priya would. The turn in place needs 284 bytes of extra memory instead of 8 MB, so her small machine can turn any photo it can hold once; the two flips are also the fastest of the Python ways. After eighteen turns of the same photo (the timing runs turn it again and again), every row is still the same list: nothing was copied. The frame check reads only the frame, 0.126 ms per photo. And if the photos are kept as NumPy arrays, `np.rot90` gives a turned view for free, but the moment the turned numbers must be stored side by side, NumPy copies the whole photo, even with `a[:] =`.

### What you built

- The transpose and the turn in place, both directions, by two flips; the turn layer by layer: `transpose_in_place`, `rotate_clockwise`, `rotate_counter_clockwise`, `rotate_layers_clockwise` in [`gym/057-drill-tables-in-place/task.py`](../../gym/057-drill-tables-in-place/task.py)
- The spiral for any shape, with its edge cases: `spiral_order`
- Tests that compare every turn with `np.rot90` and check "in place" with `id()` and a memory count: [`test_task.py`](../../gym/057-drill-tables-in-place/test_task.py)
- An answer for Priya: the turn needs 284 bytes instead of a second 8 MB photo, and the frame check takes 0.126 ms.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **grid** is a list of rows, and `grid[r][c]` is row r, column c, counted from 0; **in place** means changing the grid where it lies with O(1) extra memory (a few variables, whatever the size); **clockwise** is the way the hands of a clock turn; the **transpose** is the mirror image over the line from the top-left corner to the bottom-right one (row r becomes column r); a **view** in NumPy is the same memory read in another order, and `np.shares_memory(a, b)` is True when two arrays use the same memory; **tracemalloc** is Python's own tool that counts the memory its objects take.

**1.** In a 4 × 4 grid, the number at row 0, column 1 is turned clockwise. Where does it go?

- A. Row 1, column 3: the rule is (r, c) → (c, n − 1 − r), and n − 1 = 3
- B. Row 3, column 2
- C. Row 2, column 0
- D. Row 1, column 0

**Your answer:**

**2.** The transpose in place swaps `grid[r][c]` with `grid[c][r]` only for c > r. What happens if c runs over all the columns instead?

- A. Every pair is swapped twice (once from each side), and two swaps put everything back: the grid comes out unchanged
- B. It crashes with an index error
- C. Nothing changes in the result; it is only slower
- D. The grid is turned by 180 degrees

**Your answer:**

**3.** Which two steps turn a square grid counter-clockwise in place?

- A. Transpose, then reverse every row
- B. Reverse every row, then reverse the order of the rows
- C. Transpose twice
- D. Transpose, then reverse the order of the rows (the last row comes first)

**Your answer:**

**4.** In the layer-by-layer turn, why is one number saved in `keep` before the four cells of a cycle are filled?

- A. To make the loop faster
- B. The first cell written would otherwise lose its number before that number moves; filling backwards around the cycle and saving one number lets every number be read before its cell is overwritten
- C. Because Python cannot swap more than two values
- D. To count how many cycles were moved

**Your answer:**

**5.** What does `np.rot90(a)` return?

- A. A view: the same memory read in another order, turned counter-clockwise; `a` itself is not changed, and `np.shares_memory(np.rot90(a), a)` is True
- B. A copy of `a` turned clockwise, in new memory
- C. Nothing: it turns `a` in place, like `list.sort()`
- D. A list of lists

**Your answer:**

**6.** On a 1,000 × 1,000 grid, the turn into a new grid peaked at 8,060,684 bytes of new memory; the two in-place ways at 284 bytes, and also 284 bytes on a 2,000 × 2,000 grid. What do these numbers show?

- A. The in-place ways are broken: they must need some memory per pixel
- B. tracemalloc cannot see lists
- C. The copy needs extra memory that grows with the grid, about 8 bytes per pixel (O(n²)); the in-place ways need a few loop counters, the same at every size (O(1))
- D. All three need the same memory, measured at different moments

**Your answer:**

**7.** In `spiral_order`, the bottom walk runs only `if top <= bottom`. What goes wrong without that check?

- A. Nothing: the check only saves time
- B. The function crashes on a square grid
- C. The left column is skipped
- D. When one row is left in the middle (as in a 3 × 4 grid), the top walk reads it, and the bottom walk reads the same row again, backwards: numbers appear twice

**Your answer:**

**8.** What does `spiral_order` return for `make_grid(3, 3)`, the grid with rows 1 2 3, 4 5 6, 7 8 9?

- A. [1, 2, 3, 4, 5, 6, 7, 8, 9]
- B. [1, 2, 3, 6, 9, 8, 7, 4, 5, 5]
- C. [1, 2, 3, 6, 9, 8, 7, 4, 5]
- D. [1, 4, 7, 8, 9, 6, 3, 2, 5]

**Your answer:**

**9.** A solution reverses each row with `grid[r] = grid[r][::-1]`. Its numbers are right, but a test fails. Why?

- A. Slices are not allowed in Python 3
- B. `grid[r][::-1]` builds a new list, so every row is replaced by a new object (its `id()` changes) and each step needs a new row's worth of memory; `row.reverse()` changes the row itself
- C. It reverses the order of the rows instead of each row
- D. It turns the grid counter-clockwise

**Your answer:**

**10.** `a[:] = np.rot90(a, k=-1)` leaves the turned photo in `a`, but needed 1,000,392 bytes of extra memory for a 1,000,000-byte photo. Why?

- A. NumPy stores every pixel twice
- B. `np.rot90` always makes a copy
- C. The right side reads the same memory the left side writes; NumPy sees the overlap and copies the turned picture to a temporary array first, so the result is right but the memory is a whole second photo
- D. tracemalloc counts every pixel twice

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answers have it.

A few words appear in almost every question:

- **Matrix:** a table of numbers with rows (across) and columns (down); here an n × n one is a list of n rows.
- **In place:** changing the input where it lies, with O(1) extra memory (a few variables, whatever the size).
- **Transpose:** the mirror image over the main diagonal, the line from the top-left corner to the bottom-right one: row r becomes column r.
- **Big O:** how the time or the memory grows with the size of the input.

### Coding round (machine learning, AI and data engineering)

**1. Rotate an n × n matrix by ninety degrees clockwise, in place.**

*Do the routine: restate, ask (square? in place? direction?), the rule for where a cell goes, brute force with its memory, then two flips. Say why the transpose loops only over c > r.*

**2. Now do it without the transpose, moving each number only once. And counter-clockwise? And 180 degrees?**

*Layer by layer: the four cells of a cycle and the one saved number. Then the rule for each direction.*

**3. Return all the elements of an m × n matrix in spiral order.**

*Four boundaries; name the edge cases before you code: one row, one column, empty, not square.*

**4. What does "in place" mean, how do you check it, and why do interviewers ask for it?**

*O(1) extra memory; `id()`, a memory count, `np.shares_memory`; the memory of a second copy, measured.*

**5. How would you rotate an image in NumPy, and is that in place?**

*`np.rot90` and its direction; view against copy; what `a[:] =` really does.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 417 | Rotate a matrix by ninety degrees (in place) | [Interview questions 1 and 2](#answers-interview-questions), [Theory, parts 3, 4 and 5](#3-where-each-number-goes-index-arithmetic), [Practice, steps 2 and 3](#2-gaps-1-and-2-the-two-flips-3-min) |
| ML 62 | Rotate a matrix, or read it in spiral order | [Interview questions 1, 2 and 3](#answers-interview-questions), [Theory, parts 4, 5 and 6](#6-reading-a-grid-in-a-spiral), [Practice, steps 2 to 4](#4-gap-4-the-spiral-2-min) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 057 | [Drill: tables in place](phase-05-numbers-and-gradients/057-drill-tables-in-place.md) | Drill | 7/10 | 9/10 | 2027-03-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 5 of the practice (put the next free number in the first column):

```
| N | 057 · Drill: tables in place | Turn a 1,000 × 1,000 grid (list of lists) clockwise in place: two flips | 34.7 ms, 284 bytes extra | a new grid: 73.5 ms, 8,060,684 bytes; layer by layer: 98.0 ms, 284 bytes | `uv run python gym/057-drill-tables-in-place/task.py` |
| N+1 | 057 · Drill: tables in place | Turn a 1,000 × 1,000 photo with NumPy: np.rot90 (a view) | 0.007 ms, 864 bytes | a real turned copy: 0.769 ms, 1,000,296 bytes; a[:] = np.rot90(a): 0.990 ms, 1,000,392 bytes (a hidden copy) | `uv run python gym/057-drill-tables-in-place/task.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 057: drill, tables in place"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Drill: two numbers that add up', theory part 4: a **loop invariant** is a rule that stays true at every step of a loop, and for two pointers it is "every pair that adds up to the target lies between the two pointers". When the sum is too small, the left number is too small even with the biggest number left, so dropping it keeps the rule. This drill has its own invariant: in the spiral, everything outside the four boundaries is already read, and everything inside is not.
*Why not the others:* A: the left number can be any value; nothing limits it to half the target. B: the sum goes up when the left pointer moves and down when the right one does. D: only one pointer moves at each step, so the distance shrinks.

**2. C.** Taught in 'Drill: two numbers that add up', theory part 1: say the brute force first because it shows you understood the task, it is the baseline your better idea must beat, and it becomes the reference your tests compare with. Here the brute force is the turn into a new grid, and the tests of this drill compare your in-place turns with it and with `np.rot90`.
*Why not the others:* A: the final code is the better idea; brute force is said, not shipped. B: brute force is often far too slow; for the turn it is fast enough but breaks the memory rule. D: it is part of the plan, not a delay.

**3. B.** Taught in 'Drill: two numbers that add up', theory part 3: a test proves something only if it fails on wrong code, so you break the code on purpose (a **mutant**) and check that some test fails. When this drill's tests were written, four mutants were tried on the solution: the transpose over all columns, the layer loop one step too long, the spiral without its two checks, and rows reversed with `[::-1]`; each one made at least two tests fail.
*Why not the others:* A: passing twice only shows the tests are repeatable. C: the number of tests says nothing about which mistakes they catch. D: a failing test shows a bug in the code or the test, not a good test.

**4. A.** Taught in 'Drill: two numbers that add up', theory part 4: two pointers keep two positions whatever the size of the list, O(1) extra memory (96 bytes measured on a million numbers); the dictionary stores every number it passes, O(n) (82.5 MB). This drill asks for the same promise on a grid: a few variables, 284 bytes measured, whatever the size.
*Why not the others:* B: nothing is converted; the list is only read. C: the list stays in memory the whole time. D: the memory was measured with tracemalloc, and O(1) solutions really exist.

**5. B.** Taught in 'How fast is your code?', theory part 5: **extra space** (auxiliary space) is what the solution needs besides its input, and it is what interviewers mean. The grid of this drill takes about 8 MB as a list of lists; an in-place turn adds a few hundred bytes to that.
*Why not the others:* A: that is the total space, input included. C: the answer is part of it but not the definition; an in-place turn returns nothing. D: graphics cards have nothing to do with it.

**6. A.** Taught in 'How fast is your code?', theory part 5: `ids.sort()` sorts the list itself, so its extra memory is small (Python's sort may still need room for up to half the list of references while merging, so strictly O(n) in the worst case), while `sorted(ids)` builds a whole sorted copy. It is the same distinction as `row.reverse()` against `row[::-1]` in this drill.
*Why not the others:* B: both sort in O(n log n). C: that is `sorted()`; `.sort()` changes the list. D: they differ exactly in whether a new list is made.

**7. D.** Taught in 'How fast is your code?', theory part 7: look inside each line for a hidden loop; `x in list` compares item by item, O(n), so inside a loop of n steps the whole is O(n²). A set would make each check O(1) on average.
*Why not the others:* A: the visible loop is one, but the `in` hides a second. B: halving needs a sorted list and a binary search; `in` does not do that. C: only a set or a dictionary answers `in` in O(1) on average.

**8. D.** Taught in 'Drill: count things with Python', theory part 4: name every size, and add the costs of steps that run one after the other. This drill names its sizes too: a turn costs O(n²) for an n × n grid, the spiral O(rows × cols) for any shape.
*Why not the others:* A: dropping the sort loses its cost when u is large. B: the counting reads all n lines. C: the steps run one after the other; they do not multiply.

**9. A.** Taught in 'Search by meaning in NumPy', theory part 4: slicing with `:` and `.T` give views; **fancy indexing** with a list of positions gives a copy; `np.shares_memory` tells which. This drill meets one more view: `np.rot90`, which turns nothing and shares the memory of its input.
*Why not the others:* B, C and D: slices and the transpose are views, the same memory read with another shape or order.

**10. C.** Taught in 'Keys and normal forms', theory part 4: the **first normal form** says every cell holds one value, not a list, and every row can be named by a key. A list in a cell makes "which orders contain product 5e21d5ca?" a text search inside the cell. (A grid in this drill is a different thing: a list of rows in a program's memory, not a table in a database.)
*Why not the others:* A and B: those are about which columns depend on the key; the list in one cell breaks the first form before them. D: a list in a cell is exactly what the first form forbids.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The clockwise rule of theory part 3: (r, c) → (c, n − 1 − r). For (0, 1) and n − 1 = 3: (1, 3 − 0) = (1, 3). In the turned `make_grid(4, 4)`, row 1 is `14 10 6 2`, and the 2 is in the last column.
*Why not the others:* B: (3, 2) is where a half turn sends it. C: (2, 0) is where a counter-clockwise turn sends it. D: (1, 0) is where the transpose alone sends it.

**2. A.** Theory part 4: with c over all columns, the pair (0, 1)–(1, 0) swaps at r = 0, c = 1 and again at r = 1, c = 0; two swaps undo each other, and the diagonal cells "swap" with themselves. The grid comes out as it went in. This was one of the mutants tried on the tests: six of them failed.
*Why not the others:* B: all the indexes stay inside the grid. C: the result is wrong, not only slower. D: a half turn needs both rows and columns counted from the other end.

**3. D.** Theory part 4: transpose sends (r, c) to (c, r), and reversing the order of the rows sends row c to row n − 1 − c, so the number ends at (n − 1 − c, r), the counter-clockwise rule. `grid.reverse()` moves the row lists, it does not copy them.
*Why not the others:* A: that is the clockwise turn. B: that is a half turn. C: transposing twice gives the grid back.

**4. B.** Theory part 5: the four cells form a cycle, and writing any of them destroys a number that has not moved yet. Saving the top number, then filling top ← left, left ← bottom, bottom ← right, and right ← `keep`, reads each cell before it is overwritten. One saved number is all the extra memory.
*Why not the others:* A: it is about being correct, not fast. C: Python can swap more than two values in one line, but the cycle still needs a right order; the saved number makes it clear. D: nothing is counted.

**5. A.** Theory part 7: `np.rot90` turns counter-clockwise by default (`k=-1` for clockwise) and returns "a rotated view": it changes only how the memory is read. `a` is unchanged, and the two share memory: True in the practice output. It took 0.007 ms because nothing moved.
*Why not the others:* B: no copy is made, and the default is counter-clockwise. C: it returns a new array object and leaves `a` as it was. D: it returns a NumPy array.

**6. C.** Theory parts 2 and 8: the new grid holds a reference for each of the 1,000,000 cells, about 8 bytes each, plus a little per row, and grows four times, to 32,128,492 bytes, for 2,000 × 2,000: O(n²). The in-place ways allocate only a few loop counters, 284 bytes at both sizes: O(1).
*Why not the others:* A: moving numbers within the same lists needs no new memory per pixel. B: tracemalloc counted the copy's lists, 8 MB of them. D: each number is the peak of its own call, measured the same way.

**7. D.** Theory part 6: in `make_grid(3, 4)`, after the outer ring top = bottom = 1. The top walk reads 6, 7 and sets top = 2; without the check, the bottom walk reads row 1 again, from right to left, adding 7 and 6 again. The check `2 <= 1` is false, so the walk is skipped.
*Why not the others:* A: without it, numbers are read twice: a wrong answer. B: nothing crashes on any grid; the danger is a wrong answer, numbers read twice. C: the left walk has its own check.

**8. C.** The top row 1, 2, 3; down the right column 6, 9; back along the bottom 8, 7; up the left column 4; then the middle 5. Nine numbers, each once.
*Why not the others:* A: that is reading row by row. B: the middle 5 read twice, the mistake of a missing check. D: that is the spiral counter-clockwise (down first).

**9. B.** Theory part 2: a slice that walks backwards builds a new list. The grid then holds new row objects, so the test that compares the ids of the rows fails, and the memory per step is a new row (O(n) at a time, not O(1)). `row.reverse()` turns the same list around.
*Why not the others:* A: slices work everywhere in Python 3. C: `grid[r][::-1]` reverses one row; reversing the order of rows would be `grid[::-1]`. D: the numbers are right, the clockwise turn; only the "in place" check fails.

**10. C.** Theory part 7: the right side is a view of the same memory the left side writes into. Writing cell by cell would read numbers already overwritten, so NumPy detects the overlap and copies the source to a temporary array first: 1,000,392 bytes, one whole photo plus a little. Correct, but not O(1) extra memory.
*Why not the others:* A: the photo's array (of type uint8, one byte per number) stores each pixel once. B: `np.rot90` alone took 864 bytes; the copy comes from the assignment. D: tracemalloc counted one temporary photo.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Rotate an n × n matrix by ninety degrees clockwise, in place.

- **Restate:** "I get a square matrix as a list of rows, and I change it so that it shows the picture turned clockwise; I return nothing."
- **Clarify:** always square? In place required, or may I return a new matrix? Clockwise? Can n be 0 or 1? A list of lists or a NumPy array?
- **The rule:** (r, c) → (c, n − 1 − r). Check on a cell out loud: in a 4 × 4 grid, the 2 at (0, 1) goes to (1, 3).
- **Brute force:** a new matrix, `new[c][n - 1 - r] = m[r][c]`: O(n²) time, **O(n²) extra memory**. Writing straight into the same matrix loses numbers.
- **Better: two flips.** Transpose in place (swap (r, c) with (c, r) for c > r only, or every pair swaps twice), then reverse every row: (r, c) → (c, r) → (c, n − 1 − r). **O(n²) time, O(1) extra memory**; O(n²) is optimal, because every number (except a middle one) must move.

```python
def rotate(m):
    n = len(m)
    for r in range(n):
        for c in range(r + 1, n):
            m[r][c], m[c][r] = m[c][r], m[r][c]
    for row in m:
        row.reverse()
```

- **Test out loud:** n = 0 and n = 1 do nothing; `[[1, 2], [3, 4]]` → transpose `[[1, 3], [2, 4]]` → reverse `[[3, 1], [4, 2]]`. Four turns give the original back.
- **Our numbers:** 1,000 × 1,000 in Python: 34.7 ms and 284 bytes of extra memory; the new-grid version 73.5 ms and 8,060,684 bytes.

#### 2. Now do it without the transpose, moving each number only once. And counter-clockwise? And 180 degrees?

- **Layer by layer:** for each layer i in `range(n // 2)` and each j in `range(i, n - 1 - i)`, four cells form a cycle: top (i, j), right (j, n − 1 − i), bottom (n − 1 − i, n − 1 − j), left (n − 1 − j, i). Save the top, then fill backwards so each cell is read before it is overwritten.

```python
def rotate_layers(m):
    n = len(m)
    for i in range(n // 2):
        for j in range(i, n - 1 - i):
            keep = m[i][j]
            m[i][j] = m[n - 1 - j][i]  # left -> top
            m[n - 1 - j][i] = m[n - 1 - i][n - 1 - j]  # bottom -> left
            m[n - 1 - i][n - 1 - j] = m[j][n - 1 - i]  # right -> bottom
            m[j][n - 1 - i] = keep  # top -> right
```

- **Why j stops before n − 1 − i:** the last cell of the top side is the corner that starts the right side; including it turns that cycle twice. The middle cell of an odd n stays.
- **Cost:** n²/4 cycles, O(n²) time, O(1) memory. In Python it was slower than two flips (98.0 ms against 34.7 ms), because `row.reverse()` runs in C; in a compiled language the two are close.
- **Counter-clockwise:** rule (r, c) → (n − 1 − c, r); transpose then reverse the order of the rows, or the same cycle the other way (top ← right, right ← bottom, bottom ← left, left ← keep).
- **180 degrees:** rule (r, c) → (n − 1 − r, n − 1 − c); reverse every row and reverse the order of the rows (or two clockwise turns).
- **Not square:** a rotated m × n matrix is n × m, so it cannot stay in the same rows; return a new matrix (in-place transposition of a non-square block of memory exists, by following cycles of positions, but it is rarely asked).

#### 3. Return all the elements of an m × n matrix in spiral order.

- **Clarify:** any shape? Empty allowed? Clockwise from the top-left?
- **Edge cases first:** `[]` and `[[]]` → `[]`; one row; one column; one element; not square.
- **Plan:** four **boundaries** top, bottom, left, right; walk the top row, the right column, then the bottom row only if `top <= bottom`, the left column only if `left <= right`; shrink a boundary after each walk. O(m × n) time, O(1) extra besides the output.

```python
def spiral(m):
    if not m or not m[0]:
        return []
    out = []
    top, bottom, left, right = 0, len(m) - 1, 0, len(m[0]) - 1
    while top <= bottom and left <= right:
        out += m[top][left : right + 1]
        top += 1
        out += [m[r][right] for r in range(top, bottom + 1)]
        right -= 1
        if top <= bottom:
            out += m[bottom][left : right + 1][::-1]
            bottom -= 1
        if left <= right:
            out += [m[r][left] for r in range(bottom, top - 1, -1)]
            left += 1
    return out
```

- **Why the two checks:** with one row or one column left, the top (or right) walk already read it; without the check the bottom (or left) walk reads it again backwards. `make_grid(3, 4)` → 1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7, with 6 and 7 once.
- **Alternatives:** direction steps with a visited grid (O(m × n) extra memory); peeling with a rotation (short but copies the rest each time). Both are worse on memory.
- **Our numbers:** 1,000 × 1,000: 39.7 ms; the outer ring alone (Priya's frame check) 0.126 ms.

#### 4. What does "in place" mean, how do you check it, and why do interviewers ask for it?

- **Definition:** the algorithm changes its input where it lies and needs only **O(1) extra memory**, a few variables, whatever the input size (some definitions allow O(log n)).
- **Python's convention:** in-place methods return `None` (`list.sort()`, `list.reverse()`), the copying ones return a new object (`sorted()`, slices like `row[::-1]`).
- **How to check:** `id()` of the object (and of its parts, such as each row) is the same before and after; a memory count with tracemalloc stays flat as the input grows (284 bytes at 1,000 × 1,000 and at 2,000 × 2,000, against 8 MB and 32 MB for a copy, measured); for NumPy, `np.shares_memory`.
- **Why it is asked:** memory is often the real limit (big images, phones, graphics cards full of a model, data near the size of memory); it tests careful index work, because every overwritten value must be saved or already moved; and it makes you state space complexity, not only time.
- **The trade-off:** in place destroys the input; if the caller still needs the original, a copy is the honest choice.

#### 5. How would you rotate an image in NumPy, and is that in place?

- **`np.rot90(a, k)`**: k = 1 (the default) is counter-clockwise, k = −1 clockwise, k = 2 a half turn; for a colour image of shape (height, width, 3) it turns in the plane of the first two axes by default.
- **It returns a view**, not an in-place change: the same memory read in another order. `a` is unchanged; `np.shares_memory(np.rot90(a), a)` is True; it cost 0.007 ms on a 1,000 × 1,000 photo because nothing moved.
- **A real copy:** `np.rot90(a, -1).copy()` (or `np.ascontiguousarray`), 0.769 ms and 1 MB, needed when later code wants the turned pixels side by side (saving the file, some libraries, a GPU).
- **`a[:] = np.rot90(a, -1)`** changes `a` (only for a square image), but NumPy detects that source and destination overlap and copies through a temporary array: 1,000,392 bytes extra. So: right result, not O(1) memory.
- **In practice:** often no pixel needs to move: keep the view, or set the image's orientation tag (EXIF) and let the viewer turn it. Rotations and flips are also used on purpose to make more training images (**data augmentation**).

### Answers: practice

```python
# Gap 1. transpose_in_place
    n = len(grid)
    for r in range(n):
        for c in range(r + 1, n):  # only the cells right of the diagonal: each pair swaps once
            grid[r][c], grid[c][r] = grid[c][r], grid[r][c]

# Gap 2. rotate_clockwise
    transpose_in_place(grid)
    for row in grid:
        row.reverse()  # list.reverse() turns the same list around: no new row is made

# Gap 2. rotate_counter_clockwise
    transpose_in_place(grid)
    grid.reverse()  # the last row comes first; the rows themselves are moved, not copied

# Gap 3. rotate_layers_clockwise
    n = len(grid)
    for i in range(n // 2):  # n // 2 layers; the middle cell of an odd grid stays where it is
        for j in range(i, n - 1 - i):  # the top side of layer i, without its last corner
            keep = grid[i][j]  # save the top number before it is overwritten
            grid[i][j] = grid[n - 1 - j][i]  # left -> top
            grid[n - 1 - j][i] = grid[n - 1 - i][n - 1 - j]  # bottom -> left
            grid[n - 1 - i][n - 1 - j] = grid[j][n - 1 - i]  # right -> bottom
            grid[j][n - 1 - i] = keep  # the saved top -> right

# Gap 4. spiral_order (after the check for an empty grid and out = [])
    top, bottom = 0, len(grid) - 1  # the first and last row not yet read
    left, right = 0, len(grid[0]) - 1  # the first and last column not yet read
    while top <= bottom and left <= right:
        for c in range(left, right + 1):  # along the top row, left to right
            out.append(grid[top][c])
        top += 1
        for r in range(top, bottom + 1):  # down the right column
            out.append(grid[r][right])
        right -= 1
        if top <= bottom:  # a bottom row is still left (not true when one row remained)
            for c in range(right, left - 1, -1):  # along the bottom row, right to left
                out.append(grid[bottom][c])
            bottom -= 1
        if left <= right:  # a left column is still left (not true when one column remained)
            for r in range(bottom, top - 1, -1):  # up the left column
                out.append(grid[r][left])
            left += 1
```

With these lines, `uv run pytest gym/057-drill-tables-in-place` says `15 passed`.

Notes:

- In gap 2, the other orders work too, if the tests agree: for clockwise, `grid.reverse()` first and then the transpose; for counter-clockwise, `row.reverse()` for every row first and then the transpose (theory part 4).
- In gap 3, any order of the four lines that reads each cell before writing it is right; the one above goes backwards around the cycle, the easiest to check.
- In gap 4, the walks can use slices (`out += grid[top][left : right + 1]`, as in the model answer of interview question 3): the same result, and the slices are faster in Python because they copy in C.
- The tests check "in place" with the ids of the grid and of every row, in any order, because `grid.reverse()` moves the row lists without replacing them.

---

<!-- nav:start -->
**Previous:** [056 · Randomness you can repeat](056-randomness-you-can-repeat.md) · **Next:** [058 · Review: numbers and gradients](058-review-numbers-and-gradients.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 35 iterations)
<!-- nav:end -->
