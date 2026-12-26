# 058 · Review: numbers and gradients

`ML` · `Review` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all nine pages; sit a mock **ML coding round** of twenty minutes, out loud and from a blank file: rewrite a loop as NumPy code, find the rows most similar to many queries at once, and write gradient descent for a function you have not seen, explaining each line; and leave with one table of the phase's measured numbers and a one-page sheet of NumPy idioms for the next round.

**You will learn:** what an ML coding round is and what the interviewer watches besides code that runs (clarifying questions, shapes said out loud, a sanity check, the cost, tests); how to recognize which tool of the phase a task needs from its words; a recipe for turning any loop into NumPy code, and the two traps it walks past (a total on the wrong axis that raises no error, and `np.where` that still divides by zero); the order for writing a numerical function from a blank file: the function, its gradient by hand, a check by nudging, the bottom worked out by hand, then the loop; a rule for choosing a learning rate before the first run; and how to spend twenty minutes on three tasks.

**Words you need first:**

- **NumPy array and shape:** NumPy is the Python library for fast math on tables of numbers; an array is its table, and its shape says how many numbers in each direction: (n, d) is n rows of d numbers ('Vectors: lists of numbers with a direction', 'Matrices: tables that transform').
- **Vectorize:** do one operation on a whole array in compiled code instead of a Python loop over its numbers ('Broadcasting: math without loops').
- **Cosine similarity:** how alike two directions are: the dot product of two vectors (multiply number by number, add up) divided by both lengths; 1 is the same direction, 0 a right angle ('Vectors: lists of numbers with a direction').
- **Gradient descent and learning rate:** the walk downhill, new point = old point − learning rate × gradient, where the gradient is the list of slopes and points uphill ('Slopes: the derivative', 'Gradient descent by hand').
- **Mock round:** a practice interview, timed like a real one; your two SQL rounds were in 'Review: SQL basics' and 'Review: the SQL round'.
- **The routine of a coding round:** restate, clarify, examples and edge cases, plan out loud, code, test ('Drill: two numbers that add up').

> **From Tomás, head of rides:** Next month I interview candidates for the first machine learning engineer of the rides team, and the first round is twenty minutes of NumPy from a blank file: no library that does the work for you. The three tasks come from our own work: the share of each zone in each hour, the trips most like a given trip, and a walk downhill on a function nobody has seen before. Sit the round yourself first, out loud, so that I know twenty minutes is fair, and write down where you stumbled: the candidates will stumble there too.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 40 minutes instead of 30: a mock round teaches something only at the pace of a real interview, so the practice takes twenty minutes plus two to compare.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, what the ML coding round grades, a recipe for loops, gradient descent from a blank file, a plan for twenty minutes | 5 min |
| [Practice](#practice) | The mock round: three tasks in twenty minutes, out loud, then the tests and the model answers | 22 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase and the round, then check them | 5 min |
| [Interview questions](#interview-questions) | Explain your gradient descent line by line, out loud, then compare | 5 min |
| [Finish](#finish) | Score your round, write down your quiz scores, save your work | 3 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to every page of the phase, one per page and one more on axes, and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 058` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **vector** is a list of numbers, drawn as an arrow; a **matrix** is a table of numbers; NumPy's **arrays** hold both; a **gradient** is the list of slopes of a function, one per input, and it points uphill; **float64** is NumPy's usual decimal number, 8 bytes each.

**1.** *(review: 'Vectors: lists of numbers with a direction')* The **shadow** of a vector b on the direction of a vector a (its scalar projection) is a · b ÷ |a|, the dot product divided by the length of a. What is the shadow of b = (6, 8) on a = (0, 2)?

- A. 16
- B. 10
- C. 8
- D. 0.8

**Your answer:**

**2.** *(review: 'Matrices: tables that transform')* NumPy's matrix times matrix reached hundreds of GFLOP/s (billions of multiplications and additions per second) on this server, but a matrix times a vector cannot come close. Why?

- A. A matrix times a vector needs more multiplications than a matrix times a matrix of the same size
- B. In a matrix times a vector each number of the matrix is used once, so the speed is set by how fast memory delivers the numbers; in a matrix times a matrix each number takes part in about n operations, done from the processor's small fast memory (the cache)
- C. BLAS (the library of tuned matrix functions that NumPy calls) has no function for a matrix times a vector
- D. A vector cannot be stored in float64

**Your answer:**

**3.** *(review: 'Broadcasting: math without loops')* `D` is a table of 5,000 × 5,000 distances in float64, 200 MB. You keep `first = D[:10]` (the first ten rows) and then delete the name `D` with `del D`. How much memory stays in use?

- A. 400 KB: only the ten rows
- B. All 200 MB: `first` is a view (a second array that uses the same memory), and a view keeps the whole array it looks into alive; `D[:10].copy()` would keep 400 KB
- C. Nothing: deleting `D` empties `first` too
- D. 400 MB: a view doubles the memory

**Your answer:**

**4.** *(review: 'Drill: running totals')* A variant of the drill: count the stretches of a list (runs of neighbouring numbers) whose sum can be divided by 5. What does the one-pass solution keep in its hash map (a dictionary that finds a key in one step)?

- A. The prefix sums themselves (P[i], the sum of the first i numbers), and it looks up the current sum minus 5
- B. The first position at which each prefix sum appeared
- C. A sliding window of five numbers
- D. How many prefix sums so far had each remainder after division by 5: two prefix sums with the same remainder enclose a stretch whose sum divides by 5

**Your answer:**

**5.** *(review: 'Slopes: the derivative')* At the point (1, 2), the gradient of f(x, y) = x² + 3xy is (8, 3). You walk a tiny distance in the direction u = (0, −1), straight down the y axis. How fast does f change per unit walked?

- A. 8.544
- B. 3
- C. −3
- D. −8

**Your answer:**

**6.** *(review: 'Gradient descent by hand')* On the bowl (x − 3)², walked from 0, the learning rates 0.3 and 0.7 both reached the bottom in 18 steps. Why the same number?

- A. Every learning rate below 1 takes 18 steps on this bowl
- B. The walk with 0.7 used a larger tolerance
- C. Both learning rates make the same moves, only in a different order
- D. Each step multiplies the distance to the bottom by 1 − 2η: +0.4 for 0.3 and −0.4 for 0.7. The same size, so the distance shrinks equally fast; with 0.7 it also flips side on every step, a zig-zag

**Your answer:**

**7.** *(review: 'Batches, noise and bumpy ground')* With a million points, mini-batches of 100 reached a good line in 17 steps, the same 17 as with a thousand points, yet the run took 27.4 ms. Where did most of that time go?

- A. Into the 17 steps, at 0.011 ms each
- B. Into computing the loss on all the points after every step
- C. Into starting Python and importing NumPy
- D. Into shuffling the million positions (14.1 ms) and copying the points into that order (7.2 ms) at the start of the epoch (one pass through all the points)

**Your answer:**

**8.** *(review: 'Randomness you can repeat')* Orbit needs login tokens (secret codes in a link) that nobody can guess. Which tool makes them?

- A. Python's module `secrets`, which asks the operating system for unpredictable numbers
- B. `np.random.default_rng` with a very large seed (the start value of the generator)
- C. Python's module `random`, seeded with the current time
- D. The linear congruential generator (next = (a × current + c) mod m) with the classic constants of *Numerical Recipes*

**Your answer:**

**9.** *(review: 'Drill: tables in place')* A 5 × 5 grid is turned by 180 degrees (half a turn). Rows and columns are counted from 0. Where does the number at row 1, column 4 go?

- A. Row 4, column 1
- B. Row 3, column 0
- C. Row 4, column 3
- D. Row 1, column 0

**Your answer:**

**10.** *(review: 'Broadcasting: math without loops')* `X` has shape (4, 3): 4 rows, 3 columns. Which line subtracts from every row its own mean, so that each row then adds up to 0?

- A. `X - X.mean(axis=1, keepdims=True)`
- B. `X - X.mean(axis=1)`
- C. `X - X.mean(axis=0)`
- D. `X - X.mean()`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Parts 2 to 7 are new: what the ML coding round grades, how to recognize the tool from the words, a checklist for any NumPy code, a recipe for loops, gradient descent from a blank file, and a plan for twenty minutes. Part 8 is how to keep drilling. Every word is explained the first time it appears.

### 1. The phase in one table

Nine pages, one toolbox. What each one taught, and the numbers that prove it, all measured on this server and quoted from the pages. Words in the table, each taught on its page: **argsort** gives the positions that would sort a list, **argpartition** only puts the k best first, in no order; a **prefix sum** P[i] is the sum of the first i numbers; the **central difference** measures a slope by nudging the input both ways, (f(x + h) − f(x − h)) ÷ 2h; **autograd** is the part of PyTorch that works out gradients by itself; **SGD** (stochastic gradient descent) takes one step per example, a **mini-batch** per handful; a **seed** is the start value of a random number generator; **float64** is NumPy's usual decimal number, 8 bytes with about 16 correct digits (**float32** has 4 bytes and about 7).

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Vectors: lists of numbers with a direction' | A vector is an arrow: its direction is the shape, its length the size; cosine compares directions, Euclidean distance compares positions; top k = rows of length 1, one product, a partition | the 10 most similar of 32,949 products: a Python loop 44.9 ms, `np.argsort` 3.29 ms, `np.argpartition` 1.21 ms; 27 products tied at √3 cm |
| 'Matrices: tables that transform' | (n × m) · (m × p) = (n × p), with n × m × p multiplications; a chain that ends in a vector is multiplied from the vector's side | n = 200: three loops 401 ms, NumPy 0.122 ms (3,318 times faster); (A B) v 24.4 ms, A (B v) 0.127 ms |
| 'Broadcasting: math without loops' | Shapes line up from the right and a size of 1 is reused; the axis you name disappears; a slice is a view | 5,000 places, every pair: two loops 17.2 s, NumPy 1.14 s; summing columns one at a time 92.7 ms, rows 21.6 ms |
| 'Drill: running totals' | Prefix sums turn any stretch sum into one subtraction; a hash map of sums counts stretches in one pass | Tomás's month (43,200 minutes): two loops 50 s, the hash map 11.5 ms; `np.cumsum` of a million numbers 1.7 ms |
| 'Slopes: the derivative' | A derivative is the slope at one point; the central difference with h ≈ 1e-5 in float64; the gradient points uphill; slopes along a chain multiply | best central error 2.1e-10 at h = 1e-5; a gradient of 10,000 numbers: about 5 s by nudging, about 0.25 ms by autograd; relative error 7.6e-12 for a right formula, 0.70 for a wrong one |
| 'Gradient descent by hand' | new x = x − η × gradient; on (x − 3)² each step multiplies the distance to the bottom by 1 − 2η; a stretched bowl needs inputs on one scale | (x − 3)²: 7,796 steps at η = 0.001, 70 at 0.1, 1 at 0.5, flies away above 1; Sam's best fee 15.658 reais, the average |
| 'Batches, noise and bumpy ground' | A handful of examples per step gets near the bottom with far fewer examples, then wobbles; on bumpy ground the start decides the end | a good line after 30 examples with SGD, 16,000 with the full batch; 22 of 101 starts found the lowest dip |
| 'Randomness you can repeat' | Seed every generator; measure the spread over seeds; compare two versions over the same seeds | 30 seeds: 72.97 late orders caught on average, standard deviation 4.01, with a random training sample; SGD from 63 to 168 |
| 'Drill: tables in place' | The clockwise turn sends (r, c) to (c, n − 1 − r): transpose, then reverse each row; a spiral walks four boundaries | a 1,000 × 1,000 grid: a new grid needs 8,060,684 bytes, the turn in place 284 bytes |

### 2. The ML coding round, and what the interviewer watches

A **coding round** is an interview of 45 to 60 minutes in which you solve one or two tasks while an engineer watches ('Drill: two numbers that add up'). An **ML coding round** is its version for machine learning jobs: the tasks are math on arrays, written in NumPy, often with the rule "no library that does the work": no scikit-learn (the library of ready-made models), no SciPy, no PyTorch. Typical tasks are the three of this page, or a small model written by hand, as later phases of this course do. Often it is a **blank-file exercise**: you get an empty file, or only the names of the functions with what goes in and what comes out, and you write everything else.

The interviewer grades how you work, not only whether the code runs at the end. On this page you score yourself, 0 to 2 points each (0 = not done, 1 = partly, 2 = well), on five things, each counted only if you **said** it:

| What | What it looks like | Why it counts |
|---|---|---|
| **Clarified** | "One query or many? Can a row be all zeros? What happens to ties? A new array, or may I change the input?" | The answers change the code; asking shows you see the edge cases (unusual inputs at the border of what the code expects) |
| **Shapes** | "The table is (n, d), the queries (m, d), so the scores are (m, d) times (d, n): (m, n)" | Most bugs in ML code are shapes that do not fit ('Matrices: tables that transform') |
| **Correct** | The code gives the right answer, including the edge cases | The baseline |
| **Checked** | A **sanity check** (a tiny case whose answer you know by heart, run before trusting the code) and the tests you would write | "It runs" is not "it is right"; a check is how you find out before the interviewer does |
| **Cost** | "The product is O(m × n × d), the sort O(m × n log n), and the scores take m × n × 8 bytes" (**big O**, from 'How fast is your code?', says how the work grows with the size of the input) | Shows you know what happens at a hundred times the data |

Out of 10 per task. A candidate who types in silence and gets it right scores lower than one who says the shapes, catches a wrong axis with a two-row example, and says what it costs.

### 3. Recognize the tool from the words

A task rarely names its tool. It names a need, and the words give the tool away, like a recipe that says "fold in" and tells you to use a spatula. This map covers the phase:

| The task says | The tool | The trap to say out loud |
|---|---|---|
| "for each row / per column / share of the total / normalize" | a sum or mean along `axis=`, with `keepdims=True`, then broadcasting | the wrong axis on a square table raises no error; rows that are all zero |
| "every pair", "distance matrix", "all against all" | `A[:, None, :] - B[None, :, :]`, or \|a − b\|² = \|a\|² + \|b\|² − 2 a · b with one matrix product | memory n × m × d; rounding below 0; float32 |
| "most similar", "nearest", "top k" | rows of length 1, one matrix product, `argpartition` then a sort of the k | zero vectors; ties; k bigger than n; the query inside the table |
| "rewrite this loop", "make it faster" | the recipe of part 5 | a loop that uses its own previous result does not broadcast |
| "train", "fit", "minimize", "find the lowest" | gradient descent | the sign of the step; the learning rate; why it stopped |
| "check the gradient", "is this derivative right?" | central differences in float64, relative error | a step too small loses digits |
| "running", "cumulative", "any stretch" | prefix sums, `np.cumsum` | the empty start, `Counter({0: 1})` |
| "rotate", "transpose", "spiral", "in place" | index arithmetic (positions from small formulas such as n − 1 − r), two flips (transpose, then reverse each row) | O(1) extra memory; a NumPy turn is a view |
| "reproducible", "random split", "shuffle" | `np.random.default_rng(seed)` | report the spread over seeds, not the best seed |

A harder task **combines** tools. "The trips most like each of these 200 trips" says: rows of length 1 (normalize), "each of these 200" (many queries, so one matrix product), "most like" (top k), and the trap of ties. Say the tools before you write: the interviewer hears a plan.

### 4. Shapes out loud, and a checklist for any NumPy code

Run this checklist over every function you write in the round. Each point is one sentence out loud.

1. **Say the shapes.** The inputs, every step, and the output, as a comment next to each line: `scores = q @ t.T  # (m, d) @ (d, n) -> (m, n)`. Then `assert scores.shape == (m, n)`.
2. **Test with sizes that are all different.** 2, 3 and 4, never 3, 3 and 3: a square table hides a wrong axis and a missing transpose, because the shapes still fit ('Matrices: tables that transform' called it the silent bug).
3. **A sanity check you can do by heart.** A two-row table, `[[1, 3], [0, 0]]`; two vectors pointing the same way (cosine 1); a function whose bottom you worked out by hand.
4. **Compare with the slow way.** Keep the loop, or the brute force, and compare on small random inputs with `np.allclose(a, b)` (equal up to a tiny rounding), never with `==` on decimal numbers: adding the same numbers in another order can change the last digit.
5. **Compare with a reference** when one exists: scikit-learn, SciPy or PyTorch in the tests, never inside the answer.
6. **The edge cases of arrays.** Empty input; a row or vector of zeros; ties; k bigger than n; NaN ("not a number", the result of 0 ÷ 0); whole numbers where decimals are needed.
7. **Do not write into the caller's array.** `x -= ...` and `x /= ...` write into x, and a slice is a view of the caller's data ('Broadcasting: math without loops'): return a new array.
8. **Say the cost**, in big O and in bytes: n × m numbers of 8 bytes for a table of scores in float64.

### 5. A recipe for turning a loop into NumPy code

'Broadcasting: math without loops' rewrote one double loop, the pairwise distances. Here is the general recipe, for a loop you have never seen. Take this loop, which compares every price of a list `a` (shape (n,)) with every price of a list `b` (shape (m,)):

```python
out = np.zeros((n, m))
for i in range(n):
    for j in range(m):
        out[i, j] = abs(a[i] - b[j])  # how far apart price i of a and price j of b are
```

1. **Write the shapes** of everything the loop touches: `a` (n,), `b` (m,), `out` (n, m).
2. **Read the innermost line.** It says what happens to one cell: `abs(a[i] - b[j])`.
3. **Give each loop index its own axis.** i runs down the rows, so `a[:, None]` (shape (n, 1)); j runs across the columns, so `b[None, :]` (shape (1, m)). Broadcasting pairs every i with every j: `out = np.abs(a[:, None] - b[None, :])`, shape (n, m). **Worked example:** a = (10, 20), b = (12, 15, 30) gives [[2, 5, 20], [8, 5, 10]]: row 0 is |10 − 12|, |10 − 15|, |10 − 30|.
4. **A sum over an index becomes `.sum(axis=...)`**, and a sum of products becomes a matrix product. `for j: total[i] += X[i, j] * w[j]` is `X @ w`: shape (n, d) times (d,) gives (n,).
5. **An `if` becomes a mask or `np.where`.** `np.where(condition, x, y)` takes x where the condition is True and y elsewhere. A trap: Python works out both x and y **before** `np.where` chooses, so a division inside it is done everywhere, also where you wanted to avoid it. `np.where(b != 0, a / b, 0.0)` gives the right numbers and still computes 0 ÷ 0 for the zeros of b, which makes NumPy warn ("invalid value encountered in divide") and makes NaN that is then thrown away. Change the divisor first, `a / np.where(b == 0, 1, b)`, or use `np.divide(a, b, out=np.zeros(a.shape), where=b != 0)`; NumPy's documentation warns that without `out=`, the places where the condition is False "will remain uninitialized" (they hold whatever was in memory).
6. **A loop that uses its own previous result does not broadcast.** `total[i] = total[i - 1] + x[i]` needs step i − 1 before step i. Look for a ready compiled function (`np.cumsum` for this one, 'Drill: running totals') or keep the loop.
7. **Check against the loop** on small random inputs with sizes that differ, with `np.allclose`.
8. **Say the memory.** Broadcasting builds the whole (n, m) array, and the pairwise version builds (n, m, d) in between. When that does not fit, work in blocks of rows, as 'Broadcasting: math without loops' did.

### 6. A blank file and a function you have never seen: gradient descent from nothing

The plan's interview question for this page is "implement gradient descent for a simple function and explain each line". 'Gradient descent by hand' wrote the loop for a function it had studied for a whole page. In the round the function is new, and the order of work is what the interviewer watches:

1. **Write the function, and its gradient by hand.** A **partial derivative** is the slope along one input with the others held still ('Slopes: the derivative'). Reminder with that page's example: for x² + 3xy, holding y still, x² has slope 2x and 3xy has slope 3y, so ∂f/∂x = 2x + 3y; holding x still, ∂f/∂y = 3x. The classic slip is the mixed term: 3xy has a slope along **both** inputs.
2. **Check the gradient by nudging, before any walk.** A **gradient check** compares the formula with the central difference at a random point by their **relative error**, |a − b| ÷ the larger of |a| and |b|; in float64 a right formula lands far below 1e-6 (7.6e-12 on the page), a wrong one far above. This matters because a wrong gradient does not crash: the walk converges quietly, to the bottom of a different function.
3. **Work out the bottom by hand when you can.** At the bottom of a smooth bowl every slope is 0. Set each partial derivative to 0 and solve. **Worked example:** f(x, y) = x² − xy + y² − 6y has ∂f/∂x = 2x − y and ∂f/∂y = −x + 2y − 6. From 2x − y = 0, y = 2x; then −x + 4x − 6 = 0, so x = 2 and y = 4, where f = 4 − 8 + 16 − 24 = −12. Now the walk has an answer to be tested against: your sanity check.
4. **Write the loop**: copy the start (`np.array(start, dtype=float)`, so the caller's array never changes), then at every step measure the gradient, stop if it is flat enough, stop if it flies away, step, and give up after a maximum number of steps. **Return why it stopped**: "converged", "diverged" or "max_steps". A loop that returns only a point hides the difference between "found the bottom" and "ran out of steps".
5. **Choose the learning rate with a reason.** 'Gradient descent by hand' showed that on (x − 3)² each step multiplies the distance to the bottom by 1 − 2η. In general, if along some line through the bottom each step multiplies the distance by (1 − c × η), read "one minus c times eta", where c says how steep the bowl is along that line:

   > zig-zag above η = 1 ÷ c        fly away above η = 2 ÷ c

   Read it as: "the factor turns negative (the walk jumps over the bottom) when η passes one over c, and its size passes 1 (every jump lands farther away) when η passes two over c". For (x − 3)², c = 2: zig-zag above 0.5, fly away above 1, exactly what that page measured. When two lines through the bottom have different steepness, c₁ and c₂, one rate must serve both, so the steep line sets the limit, and the best single rate makes both factors equally small: 1 − c₁η = −(1 − c₂η), which gives

   > best η = 2 ÷ (c₁ + c₂)

   Read it as "two divided by the sum of the two steepnesses". **Worked example**, the stretched bowl x² + 10y² of 'Gradient descent by hand': its gradient is (2x, 20y), so c is 2 along x and 20 along y. The walk flies away above 2 ÷ 20 = 0.1 (measured: 0.1 bounced for ever, 0.105 flew away), and the best rate is 2 ÷ 22 ≈ 0.0909 (measured: 0.09 took 85 steps, the fewest of the rates tried). To find c for a new function, step a small distance s from the bottom along a line and see how big the gradient gets: if each coordinate of the gradient is c × s, a step multiplies s by 1 − c × η. With a mixed term such as xy, the steepest lines are tilted: try the line where x and y move together and the line where they move in opposite directions. Without a formula, try rates ten times apart (0.001, 0.01, 0.1) and watch the loss.
6. **Explain each line**: what it does and why, in one sentence each. The model answer in *Answers: interview questions* shows the sentences.

### 7. Twenty minutes, three tasks

The mock round gives each task a **time box**, a fixed amount of time at the end of which you move on, whatever state the task is in:

| Task | Time box | Inside it |
|---|---|---|
| 1. Vectorize a loop | 5 min | 1 to restate, clarify and say the shapes; 2 to write; 1 for a two-row sanity check against the loop; 1 for the cost |
| 2. Top k by cosine | 6 min | 1 to clarify; 1 for the plan with the shapes; 2½ to write; 1 to check a tiny case; ½ for the cost |
| 3. Gradient descent from a blank file | 9 min | 1 to clarify; 2 for the gradient by hand and the bottom by hand; 3 for the loop; 2 to run it against the bottom and with a rate that is too big; 1 to explain the learning rate |

**When you are stuck**, say where and how you would find out: "I am not sure whether `argpartition` keeps the order; I would check on a list of five numbers." **When a box ends**, say what you would do next ("the zero rows are left; I would replace their length by 1") and move on: three tasks two-thirds done score more than one perfect task and two empty ones.

### 8. Keep drilling

The phase left eight gym folders (`gym/049-...` to `gym/057-...`, one per Scratch or Drill iteration) and this page's blank file. A good drill: pick a gym task you solved a week ago, open an empty file, and write it again from the docstring alone, out loud, with a timer; then run its tests. Redo the ones you get wrong after one day, three days and a week: spacing the repeats out is what makes a pattern stay. Before every coding round, read [`interview/numpy-cheat-sheet.md`](../../interview/numpy-cheat-sheet.md), this page's one-page sheet of idioms, shape rules and costs, and add a line to its last part each time a trap catches you.

### Key terms

| Term | Meaning |
|---|---|
| **ML coding round** | An interview in which you write the math of machine learning, usually in NumPy and often without libraries that do the work, while an engineer watches how you work |
| **Blank-file exercise** | A task that starts from an empty file, or from only the names of the functions and their rules, so that every line is yours |
| **Sanity check** | A tiny case whose answer you know by heart, run before you trust the code: two rows by hand, two vectors that point the same way, a bowl whose bottom you worked out |
| **Shape comment** | A comment beside a line of array code that says the shapes going in and coming out, `# (m, d) @ (d, n) -> (m, n)` |
| **Vectorization recipe** | Turning a loop into array code: shapes first, one axis per loop index, sums to `axis=` or a matrix product, `if` to a mask, then a check against the loop |
| **Best single learning rate** | For a bowl whose lines through the bottom have steepness c₁ and c₂, the rate 2 ÷ (c₁ + c₂) that shrinks both equally fast; the walk flies away above 2 ÷ (the larger c) |

### Common mistakes

- Typing before saying the shapes, and finding the wrong axis only when the numbers look odd.
- Testing only on a square table, where `counts / counts.sum(axis=1)` runs and is wrong.
- Guarding a division with `np.where(total > 0, counts / total, 0)`: the right numbers, a warning, and NaN made and thrown away.
- `np.divide(..., where=...)` without `out=`: the skipped places hold garbage.
- Forgetting the zero vector: dividing by a length of 0 makes NumPy warn and gives NaN ("not a number") as cosines, which a sort puts last whatever they should mean.
- Using `argpartition` and forgetting that it returns the k best in no order, and ties at the edge in any order.
- A gradient written by hand and never checked: the walk converges, to the wrong place.
- A gradient descent loop that returns only the point, so nobody knows whether it converged or ran out of steps.
- `x -= lr * g` on the caller's array: the caller's start changes.
- Picking a learning rate with no reason, and not trying a second one.
- Spending all twenty minutes on task 1.

### Read more

- NumPy docs, [*Broadcasting*](https://numpy.org/doc/stable/user/basics.broadcasting.html): the rule with pictures, and when it is not worth it.
- NumPy docs, [*numpy.divide*](https://numpy.org/doc/stable/reference/generated/numpy.divide.html): the `where=` and `out=` settings, and the warning about uninitialized places.
- Stanford CS231n, [*Python Numpy Tutorial*](https://cs231n.github.io/python-numpy-tutorial/): arrays, indexing and broadcasting as a course on neural networks uses them.
- Tech Interview Handbook, [*Coding interview cheatsheet*](https://www.techinterviewhandbook.org/coding-interview-cheatsheet/): what to do before, during and after coding, as a checklist.
- The paper of this phase: Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020). It reviews the few array ideas this phase used, shapes, strides, views, broadcasting and reductions along an axis, and how NumPy is built on them.

## Practice

The **mock round** (a practice interview, timed like a real one): three tasks, twenty minutes, out loud, each from a blank file. Read this introduction first, then start the timer.

**Set up** (before the timer):

1. Open the notes file [`interview/mocks/058-ml-coding-round.md`](../../interview/mocks/058-ml-coding-round.md) in your editor. `interview/mocks/` holds one file of notes per mock round, made from [`template.md`](../../interview/mocks/template.md). Read the weakest moments of your SQL rounds, in [`019-sql-basics.md`](../../interview/mocks/019-sql-basics.md) and [`048-sql-round.md`](../../interview/mocks/048-sql-round.md): talking, clarifying and checking are the same skills here.
2. Open the blank file [`gym/058-review-numbers-and-gradients/task.py`](../../gym/058-review-numbers-and-gradients/task.py) (`gym/` holds the tasks you solve yourself). It holds only the names of the functions, what goes in and comes out, and the rules; every body is `raise NotImplementedError` ("not written yet"). Only NumPy inside your code.
3. Open a **terminal** (the text window where you type commands) in the project folder `~/orbit`. To try your functions while you write, `uv run python -i gym/058-review-numbers-and-gradients/task.py` starts Python with the file loaded (`-i` keeps Python open afterwards, so that you can type `row_shares([[1, 3], [0, 0]])`). Nothing touches the database or a graphics card.
4. If you can, start the voice recorder of your phone.
5. **The interviewer.** Nobody is there to answer your clarifying questions, so: say them out loud, write them in the notes file, then open [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice* and read only the answers to the questions you asked. For anything you did not ask, say your own assumption and go on.

Then start a timer for 20 minutes. Do not open the rest of *Answers: practice*, or the file `labs/058-review-numbers-and-gradients/mock_round.py`, until it rings.

### 1. Task 1: vectorize a loop (5 min)

> `row_shares_loop()` takes a table of rides, one row per hour and one column per zone, and divides each count by the total of its row, so that every row adds up to 1; an hour with no rides gets a row of zeros. Write `row_shares()`: the same answer, with no Python loop.

The loop is given in the file. Use the recipe of theory part 5: shapes first, then the line, then a two-row check by hand (`[[1, 3], [0, 0]]` must give `[[0.25, 0.75], [0, 0]]`), then the cost. When the five minutes are over, paste what you have into the notes file, whatever state it is in.

### 2. Task 2: the top k rows by cosine similarity, for many queries (6 min)

> For every query of `queries` (shape (m, d)), the k rows of `table` (shape (n, d)) with the highest cosine similarity, best first. Return the row numbers, shape (m, min(k, n)).

The file says the rules (zero vectors, ties, k bigger than n). Say the shapes of every step before you write, and check the example of the docstring by hand. Paste what you have.

### 3. Task 3: gradient descent for a new function, from a blank file (9 min)

> Find the lowest point of f(x, y) = x² + x·y + y² − 3x with gradient descent. Write `f()`, `gradient_f()` with the gradient worked out by hand, and `gradient_descent()`, which returns the last point, the number of steps and why it stopped. Explain each line as you write it.

Use the order of theory part 6: the gradient by hand, how you would check it, the bottom by hand, the loop, a run against that bottom and one with a learning rate that is too big, and a reason for the learning rate you chose. Paste what you have.

### 4. When the timer rings: the tests and the model answers (2 min)

Stop, even mid-line. Run the tests of the blank file (pytest is the tool that runs tests; each test compares your answer with the slow loop, with scikit-learn, or with an answer worked out by hand):

```bash
uv run pytest gym/058-review-numbers-and-gradients
```

Every test that fails says why in its message (for example "on a square table your shares differ from the loop's"). Write the count, and which failed, into the notes file. Then read [Answers: practice](#answers-practice), and score yourself in the first step of [Finish](#finish).

The model answers are also a script, which checks them against the loop and scikit-learn and times them on bigger made-up tables (about half a minute; it reads no database):

```bash
uv run python labs/058-review-numbers-and-gradients/mock_round.py
```

[`mock_round.py`](../../labs/058-review-numbers-and-gradients/mock_round.py) prints every number of *Answers: practice*; the medians of our three runs are in [`results.md`](../../labs/058-review-numbers-and-gradients/results.md). The model answers are never in `gym/`, so that the blank file stays blank for your next attempt.

### What you built

- Your third mock round, the first in NumPy, with your clarifying questions, shapes, code, checks and score: [`interview/mocks/058-ml-coding-round.md`](../../interview/mocks/058-ml-coding-round.md)
- A blank file with 20 tests that you can come back to, from nothing, as often as you like: [`gym/058-review-numbers-and-gradients/`](../../gym/058-review-numbers-and-gradients/task.py)
- The model answers, checked against the loop and scikit-learn and timed: [`labs/058-review-numbers-and-gradients/mock_round.py`](../../labs/058-review-numbers-and-gradients/mock_round.py)
- A one-page sheet of NumPy idioms, shape rules and costs, with a space for your own traps: [`interview/numpy-cheat-sheet.md`](../../interview/numpy-cheat-sheet.md)
- An answer for Tomás: twenty minutes is tight but fair for someone who knows the phase. The places candidates will stumble, with the numbers of the model answers, are in *Answers: practice*: a total on the wrong axis, a division by zero hidden in `np.where`, ties after a partition, and a gradient with a missing term.

**For the product:** nothing new in the code. What you have now is the toolbox the next phases are built from: vectors, matrices, broadcasting, slopes, gradient descent and controlled randomness, each written by hand in `src/scratch/numbers/` and checked against a reference library.

## Quiz after

These questions cover the whole phase and this page's round. Most join two pages, and some use the numbers of the model answers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: an array's **shape** says how many numbers in each direction; **broadcasting** lines shapes up from the right and reuses a size of 1; `axis=1` works across each row, and `keepdims=True` keeps the summed direction as a size of 1; **cosine similarity** is the dot product divided by both lengths; a **gradient** points uphill, and a step of gradient descent is new point = old point − η × gradient, with η the **learning rate**. **O(...)**, big O, says how the work grows with the size of the input.

**1.** In task 1, a candidate writes `counts / counts.sum(axis=1)`. On the test table of 24 hours × 24 zones it runs without an error. What happens?

- A. The 24 row totals, shape (24,), line up from the right with the columns, so the cell of hour i and zone j is divided by the total of hour j: in our run 517 of 576 cells were wrong, and the rows added up to anything from 0.725 to 1.305. `keepdims=True` (or `[:, None]`) makes the totals a column
- B. It is right: a square table has the same totals both ways
- C. NumPy stops with "operands could not be broadcast together"
- D. Every cell is divided by the total of the whole table

**Your answer:**

**2.** In task 2, `t_unit` holds the table's rows with length 1, shape (n, d), and `q_unit` the queries with length 1, shape (m, d). Which line gives every cosine at once, and in which shape?

- A. `t_unit @ q_unit`, shape (n, m)
- B. `q_unit * t_unit`, shape (m, d)
- C. `t_unit.T @ q_unit`, shape (d, d)
- D. `q_unit @ t_unit.T`: (m, d) times (d, n) gives (m, n), one row of n cosines per query

**Your answer:**

**3.** The fast version of task 2 uses `np.argpartition(-scores, k - 1, axis=1)[:, :k]`. On 200 queries against 50,000 rows it took 152 ms, against 860 ms for a full sort of every row. Why does it still need a sort afterwards, and what does the test with 40 tied rows add?

- A. It needs no sort: argpartition sorts the k best
- B. The sort is only there to remove repeated rows
- C. argpartition is slower than a full sort, so it is only used for small k
- D. argpartition puts the k best first in no order, so those k are sorted (k log k steps per query); and among tied rows at the edge it may keep any of them in any order: a bare argpartition gave [3, 6, 5, 4, 7] where the rule "lower row first" wants [3, 4, 5, 6, 7]

**Your answer:**

**4.** In task 3 a candidate writes the gradient of f(x, y) = x² + x·y + y² − 3x as (2x − 3, 2y), forgetting the x·y term. What happens, and how does the page's order of work catch it?

- A. The walk flies away at once, so the mistake is obvious
- B. The walk converges quietly, at (1.5, 0) after 67 steps, the bottom of a different function; a gradient check against central differences before any walk catches it (relative error 0.43, far above 1e-6), and so does the bottom worked out by hand, (2, −1)
- C. Python raises an error, because the gradient has the wrong shape
- D. Nothing: the x·y term has no slope

**Your answer:**

**5.** For f of task 3, along the line through the bottom where x and y move together, each coordinate of the gradient is 3 × s (s is the distance from the bottom in each coordinate), so a step multiplies s by 1 − 3η. Above which learning rate does the walk fly away?

- A. 1 ÷ 3 ≈ 0.33
- B. 0.5
- C. 2 ÷ 3 ≈ 0.67
- D. 1

**Your answer:**

**6.** A candidate writes task 1 as `np.where(totals > 0, counts / totals, 0.0)`, with `totals` of shape (hours, 1). The numbers are right, but NumPy warns "invalid value encountered in divide". Why, and what is the fix?

- A. Python works out both answers before `np.where` chooses, so `counts / totals` is computed for the empty hours too, 0 ÷ 0 = NaN, which is then thrown away; divide by `np.where(totals == 0, 1, totals)` instead, or use `np.divide` with `out=` and `where=`
- B. `np.where` is broken in NumPy 2 and must not be used
- C. The counts are whole numbers, and any division of whole numbers warns
- D. The warning means some shares are wrong and must be recomputed with the loop

**Your answer:**

**7.** The interviewer asks for the cost of your task 2 for m queries, n rows of d numbers, and k. What do you say?

- A. O(n log n), the sort; the rest is free
- B. O(m + n): one pass over each
- C. O(m × n × d) for the product, O(m × n log n) for a full sort per query or about m × n steps for a partition plus m × k log k to sort the kept ones, and m × n × 8 bytes for the scores (80 MB for 200 × 50,000), so very many queries go in blocks
- D. O(m² × n²), because every query is compared with every row twice

**Your answer:**

**8.** Vectorize: `for i in range(n): for j in range(m): out[i, j] = 1 if a[i] > b[j] else 0`, with `a` of shape (n,) and `b` of shape (m,). Which line gives the same `out`?

- A. `(a > b).astype(int)`
- B. `(a[:, None] > b[None, :]).astype(int)`: (n, 1) against (1, m) gives (n, m), True and False turned into 1 and 0
- C. `np.where(a > b.T, 1, 0)`
- D. `(a[None, :] > b[:, None]).astype(int)`

**Your answer:**

**9.** Which of these loops can **not** be rewritten as one broadcast expression, and what does NumPy offer instead?

- A. `out[i, j] = a[i] * b[j]`: two indexes cannot be broadcast
- B. `total[i] = total[i - 1] + x[i]`: each step needs the result of the step before, so the steps cannot run side by side as one expression; `np.cumsum(x)` does it in compiled code (1.7 ms for a million numbers in 'Drill: running totals')
- C. `out[i] = x[i] ** 2`: powers cannot be vectorized
- D. `out[i] = x[i] if x[i] > 0 else 0`: an `if` always needs a loop

**Your answer:**

**10.** The interviewer asks: "How do you know your gradient descent works?" Which answer fits this page?

- A. "It printed a point without an error."
- B. "The loss went down on the first step."
- C. "I trust the formula; gradient descent always works."
- D. "I check the gradient by nudging first; I test the walk on a function whose bottom I worked out by hand, (2, −1) here, and on (x − 3)², whose step count I know (70 at η = 0.1); and I check that a rate that is too big is reported as 'diverged' and a rate that bounces as 'max_steps', not as converged."

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the one of this iteration: take the gradient descent you wrote in task 3 (or the model answer, if yours did not run) and explain it out loud, line by line, with a timer, under three minutes. Say for each line what it does and why. Then answer one more question out loud if time is left, and compare with the [model answers](#answers-interview-questions). Add the trap that cost you most to the last part of [`interview/numpy-cheat-sheet.md`](../../interview/numpy-cheat-sheet.md).

A few words that appear below:

- **Gradient descent:** the walk downhill, new point = old point − learning rate × gradient; the gradient is the list of slopes and points uphill.
- **Learning rate (η):** the number the gradient is multiplied by in one step.
- **Vectorize:** do one operation on a whole array instead of a Python loop.
- **Sanity check:** a tiny case whose answer you know, run before you trust the code.

### Machine learning coding

**1. Implement gradient descent for a simple function and explain each line.**

*The function and its gradient by hand; a check by nudging; the bottom by hand; the loop that says why it stopped; a learning rate with a reason; each line in one sentence.*

**2. What does an interviewer look for in an ML coding round, besides code that runs?**

*Clarifying questions, shapes out loud, a sanity check, tests, the cost; talking while working; what you do when stuck.*

**3. How do you turn a loop you have never seen into NumPy code?**

*Shapes first; the innermost line; one axis per index; sums to axis or a matrix product; if to a mask; check against the loop; the memory.*

**4. How do you test numerical code when nobody gives you the expected output?**

*The slow loop on small random inputs, a reference library, invariants, a tiny case by hand, sizes that all differ, the edge cases.*

**5. How do you choose a learning rate for a function you have never seen?**

*How steep the bowl is along lines through the bottom; zig-zag above 1 ÷ c, fly away above 2 ÷ c; try rates ten times apart and watch the loss.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the bank questions of the phase were answered on their own pages, and the mock round makes you answer three of them again against the clock: rewriting a loop with broadcasting ('Broadcasting: math without loops'), the cosine top k over embeddings ('Vectors: lists of numbers with a direction'), and gradient descent with its learning rate ('Gradient descent by hand').

## Finish

1. Score your mock round in [`interview/mocks/058-ml-coding-round.md`](../../interview/mocks/058-ml-coding-round.md): 0 to 2 points each for clarifying, shapes, correctness, checking and cost (theory part 2), for each task; then the test count, **what went well**, your **three weakest moments**, and whether a weak moment of your SQL rounds came back. Compare your code with [Answers: practice](#answers-practice) first.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 058 | [Review: numbers and gradients](phase-05-numbers-and-gradients/058-review-numbers-and-gradients.md) | Review | 6/10 | 9/10 | 2027-02-17 |
```

3. Nothing about the product was measured in this iteration (the times of the model answers describe made-up tables, not a part of Orbit), so there is no row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your code in the blank file and your notes in `interview/`. If you want the blank file to stay blank for your next attempt, keep your code in the notes file and undo the change to `task.py` first, with `git checkout gym/058-review-numbers-and-gradients/task.py`:

```bash
git status
git add -A
git commit -m "Iteration 058: review of phase 05, a mock ML coding round"
git push
```

**Phase 05 is over.** You can now write a product, a customer or a text as a vector and measure its length, its angle to another and its nearest neighbours; read and check the shapes of a matrix product and say what it costs; rewrite loops as NumPy code with broadcasting, along the right axis, without writing into someone else's array; count stretches with prefix sums and turn a grid in place; measure a slope by nudging and check a gradient with it; walk downhill with gradient descent, choose the learning rate and say why the walk stopped; feed it a handful of examples at a time; and repeat a random result exactly, or measure how much it moves. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 06, [*Prove it works*](../phase-06-evals/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Vectors: lists of numbers with a direction', theory part 5. a · b = 0 × 6 + 2 × 8 = 16, and |a| = 2, so the shadow is 16 ÷ 2 = 8. a points straight up the second axis, and the shadow of (6, 8) on that line is its second number, 8: only a's direction matters, not its length.
*Why not the others:* A: 16 is the dot product before dividing by |a|. B: 10 is the length of b, √(36 + 64), its full length, not its shadow. D: 0.8 is the cosine of the angle between them, 16 ÷ (2 × 10).

**2. B.** Taught in 'Matrices: tables that transform', theory part 8, reason 3. A matrix product of two n × n matrices reads 2 × n² numbers and does about 2 × n³ operations, so BLAS can cut the matrices into blocks that fit in the cache and use each number about n times. A matrix times a vector uses each number of the matrix once, so the processor waits for memory (about 54 GB per second in 'Search by meaning in NumPy'), not for multiplications.
*Why not the others:* A: a matrix times a vector does n × m multiplications, far fewer than the n³ of a matrix product. C: BLAS has both; the matrix-vector function is one of its oldest. D: any NumPy array can be float64.

**3. B.** Taught in 'Broadcasting: math without loops', theory part 7. A slice is a view: it has no numbers of its own and points into the memory of D. `del D` only removes the name; the 200 MB stay as long as `first` looks into them. `first = D[:10].copy()` makes ten rows of its own, 400 KB, and lets the big table go.
*Why not the others:* A: that is the size of the copy, not of the view. C: deleting a name never changes another array. D: a view takes no memory for numbers at all.

**4. D.** Taught in 'Drill: running totals', theory part 7. The sum of a stretch is the difference of two prefix sums, P[j] − P[i], and that difference divides by 5 exactly when P[i] and P[j] leave the same remainder after division by 5. So count, for each remainder 0 to 4, how many prefix sums had it, and each new prefix sum pairs with every earlier one of the same remainder. In Python `-7 % 5` is 3, never negative.
*Why not the others:* A: that finds stretches whose sum is exactly 5, not a multiple of 5. B: first positions answer the variant "the longest stretch with sum k". C: a window of five numbers is a fixed length; the stretches here can have any length.

**5. C.** Taught in 'Slopes: the derivative', theory part 5. The slope in a direction u (of length 1) is the gradient dot u: (8, 3) · (0, −1) = 0 − 3 = −3. Walking down the y axis, f falls by 3 per unit; the page's table of eight directions shows −3.000 at 270 degrees.
*Why not the others:* A: 8.544 is the length of the gradient, the rise along the gradient's own direction, the steepest. B: +3 is the slope walking up the y axis, u = (0, 1). D: −8 is the slope walking backwards along x, u = (−1, 0).

**6. D.** Taught in 'Gradient descent by hand', theory part 4. The distance to the bottom d becomes d × (1 − 2η) at every step. For η = 0.3 the factor is +0.4: the walk creeps from one side. For η = 0.7 it is −0.4: the walk jumps to the other wall each time, but lands at 0.4 of the distance before. The size 0.4 decides how fast it shrinks, so both need 18 steps; in general η and 1 − η need the same number of steps.
*Why not the others:* A: 0.001 took 7,796 steps and 0.5 took 1. B: both used the same tolerance, 1e-6. C: the moves differ: one walk never crosses the bottom, the other crosses it every step.

**7. D.** Taught in 'Batches, noise and bumpy ground', theory part 3. The 17 steps of 100 points cost about 17 × 0.011 ms ≈ 0.2 ms. The rest was the start of the epoch: shuffling a million positions took 14.1 ms and copying the points into that order 7.2 ms. Over a whole epoch of 10,000 steps that cost is small; for a run this short it is most of the time.
*Why not the others:* A: the steps were about 0.2 ms of the 27.4. B: the loop did not compute the loss on all points after each step. C: the timing started after Python and NumPy were loaded.

**8. A.** Taught in 'Randomness you can repeat', theory part 2. Pseudo-random generators compute their numbers from a formula and a seed, so whoever knows or guesses the seed can make the same numbers. NumPy's documentation says its generators "are not suitable for security or cryptographic purposes"; passwords and tokens come from Python's module `secrets`, which asks the operating system for unpredictable numbers.
*Why not the others:* B: a big seed is still a seed: the generator is built for good statistics and repeatability, not secrecy. C: the time is easy to guess, and `random` (the Mersenne Twister) is not made for secrets either. D: the LCG has known patterns: with those constants its lowest bit alternates 0, 1, 0, 1.

**9. B.** Taught in 'Drill: tables in place', theory part 3. The half turn sends (r, c) to (n − 1 − r, n − 1 − c). With n = 5: (1, 4) goes to (5 − 1 − 1, 5 − 1 − 4) = (3, 0). In words: the second row from the top becomes the second row from the bottom, and the last column the first.
*Why not the others:* A: (4, 1) is the transpose, (c, r). C: (4, 3) is a clockwise quarter turn, (c, n − 1 − r). D: (1, 0) only reverses the row, (r, n − 1 − c): a mirror, not a turn.

**10. A.** Taught in 'Broadcasting: math without loops', theory part 5. `X.mean(axis=1)` averages across each row, one number per row; `keepdims=True` keeps it as a column of shape (4, 1), which broadcasts onto (4, 3): each row minus its own mean.
*Why not the others:* B: without keepdims the means have shape (4,), which lines up with the 3 columns from the right: 4 against 3, an error (and on a square table, silently the wrong numbers). C: axis 0 gives the column means, so this centers the columns. D: `X.mean()` is one number for the whole table.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 4, point 2, and the model answer of task 1. `counts.sum(axis=1)` has shape (24,). By the rule of 'Broadcasting: math without loops' it is lined up from the right, as a row: the cell [i, j] is divided by the total of hour j. A table of 30 × 7 would fail loudly (7 against 30); a square table runs, which is why the tests use one. In our run 517 of the 576 cells were wrong, and the rows no longer added up to 1.
*Why not the others:* B: the hours have different totals; only a cell whose count is 0, or whose hour happens to have the same total as hour j, comes out right (59 cells here). C: that happens on a table that is not square, such as 3 × 5. D: that would be `counts / counts.sum()`.

**2. D.** 'Matrices: tables that transform' (the shape rule) and 'Vectors: lists of numbers with a direction' (rows of length 1). For vectors of length 1 the dot product is the cosine. (m, d) times (d, n): the inner sizes match, and the outer ones, (m, n), are the answer, one row per query, so each query's top k is found along axis 1.
*Why not the others:* A: (n, d) times (m, d) only fits if d = m, and even then it means nothing. B: `*` multiplies number by number, and (m, d) against (n, d) does not even broadcast unless m = n or one is 1. C: (d, n) times (m, d) fits only if n = m, and then gives a d × d table, not cosines.

**3. D.** 'Vectors: lists of numbers with a direction', theory parts 8 and 9, and the model answer of task 2. argpartition moves the k best to the front in about n steps, in no order, so each query's k are then sorted: k log k steps, nothing next to n. And among rows with exactly the k-th best score it may keep any of them, in any order; the page's rule needs every row better than the k-th, then the tied rows in row order, which is what `top_k()` of that page does and the faster version in `mock_round.py` does per query. The partition won, 152 ms against 860 ms, because the sorts, not the product, were the work.
*Why not the others:* A: "in no order" is the whole point of argpartition. B: argpartition never repeats a row. C: it was 5.7 times faster here, and the gap grows with n.

**4. B.** Theory part 6, points 1 to 3. A wrong gradient is still a vector field with a flat point, so the walk settles there: (2x − 3, 2y) is zero at (1.5, 0), the bottom of x² + y² − 3x, not of f. Nothing crashes. The gradient check against central differences gave a relative error of 0.43 at (0.7, −1.3), against 6.3e-12 for the right formula; and the bottom worked out by hand, from 2x + y − 3 = 0 and x + 2y = 0, is (2, −1), where f = −3, not −2.25.
*Why not the others:* A: the wrong gradient is a gentle bowl, so the walk converges. C: the shape is right, two numbers; only the values are wrong. D: x·y has slope y along x and x along y ('Slopes: the derivative').

**5. C.** Theory part 6, point 5. With the factor 1 − cη and c = 3, the walk zig-zags above 1 ÷ 3 and flies away above 2 ÷ 3 ≈ 0.667. Measured from (0, 0): η = 0.66 still converged, in 722 zig-zagging steps (factor −0.98); η = 0.7 diverged (factor −1.1). Along the other line, where x and y move in opposite directions, c = 1, so the best single rate is 2 ÷ (1 + 3) = 0.5, which took 22 steps, the fewest of the seven rates tried.
*Why not the others:* A: above 1 ÷ 3 the walk starts to zig-zag along that line, but it still converges. B: 0.5 is the best single rate, not the limit. D: 1 would be the limit for c = 2, the bowl (x − 3)².

**6. A.** Theory part 5, point 5. A function's arguments are worked out before the function runs, so `counts / totals` exists in full, with NaN (0 ÷ 0) in the empty hours, before `np.where` picks 0.0 there. The numbers come out right; the warning is the sign of the wasted, risky division. `np.where(totals == 0, 1, totals)` changes the divisor first, so every division is legal; `np.divide(counts, totals, out=np.zeros(counts.shape), where=totals > 0)` works too, but only with `out=`.
*Why not the others:* B: `np.where` works; the trap is in Python's order of work. C: NumPy divides whole numbers into decimals without a warning; only 0 ÷ 0 warns. D: the shares are right; only the thrown-away NaN caused the warning.

**7. C.** Theory part 2 ("Cost") and 'Matrices: tables that transform' (n × m × p for a product). The scores are a (m, d) × (d, n) product: m × n × d multiplications. A full sort per query is n log n, m times; a partition is about n steps per query, plus k log k to sort the kept rows. The scores take m × n × 8 bytes, 80 MB for 200 × 50,000. With a million queries that would be 400 GB, so queries go in blocks, and at real scale an index that looks at only part of the rows ('How vector indexes work').
*Why not the others:* A: it leaves out the product and the m queries. B: every query must be compared with every row: m × n at least. D: each pair is compared once.

**8. B.** Theory part 5, points 3 and 5. Give i its own axis, `a[:, None]` (n, 1), and j its own, `b[None, :]` (1, m); the comparison broadcasts to (n, m), one True or False per pair, and `.astype(int)` turns them into 1 and 0. The `if` became the comparison itself.
*Why not the others:* A: (n,) against (m,) fails unless n = m, and then it compares only a[i] with b[i]. C: `.T` of a 1-D array is the same array, so this is option A again. D: it gives shape (m, n), the transpose: row j compares b[j] with every a[i].

**9. B.** Theory part 5, point 6, and 'Drill: running totals'. Step i needs total[i − 1], so the steps form a chain, not a table of independent cells. NumPy has a compiled function for exactly this chain, `np.cumsum`, which took 1.7 ms for a million numbers on this server.
*Why not the others:* A: `a[:, None] * b[None, :]` broadcasts it. C: `x ** 2` works on the whole array. D: `np.maximum(x, 0)`, or `np.where(x > 0, x, 0)`, needs no loop.

**10. D.** Theory parts 4 and 6. Four checks, each catching a different bug: the gradient check catches a wrong formula (which still converges, to the wrong place); the bottom worked out by hand catches a wrong walk; a known step count catches an off-by-one in the loop; and the two bad rates check that the loop reports why it stopped. The page's tests do exactly these.
*Why not the others:* A: a wrong gradient also prints a point without an error. B: one good step says nothing about the end; a walk that bounces also goes down first. C: gradient descent flies away with a rate that is too big, and finds the wrong bottom with a wrong gradient.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Implement gradient descent for a simple function and explain each line.

Say first which function, its gradient by hand, how you will check it, and where its bottom is. With f(x, y) = x² + x·y + y² − 3x, the code of task 3 (in [Answers: practice](#answers-practice)) explained line by line:

| Line | What to say |
|---|---|
| `def f(p): x, y = p; return x**2 + x * y + y**2 - 3 * x` | "The function we minimize; at (1, 1) it is 0, my first sanity check." |
| `return np.array([2 * x + y - 3, x + 2 * y])` | "The partial derivatives by hand: along x with y held still, 2x + y − 3; along y with x held still, x + 2y. The x·y term gives y along x and x along y." |
| `x = np.array(start, dtype=np.float64)` | "My own copy, in decimals, so the caller's start never changes." |
| `for step in range(max_steps):` | "Never loop for ever: a bad rate must still end." |
| `g = gradient(x)` | "The slopes here; they point uphill." |
| `size = np.linalg.norm(g)` | "How steep it is: the length of the gradient." |
| `if not np.isfinite(size) or size > 1e6 * first: return x, step, "diverged"` | "The walk flies away: stop and say so." |
| `if size <= tol: return x, step, "converged"` | "Flat enough: we are at the bottom. Checked before the step, so a start at the bottom takes 0 steps." |
| `x = x - lr * g` | "One step against the gradient, scaled by the learning rate; a new array, not written into the old one." |
| `return x, max_steps, "max_steps"` | "Out of steps: this is not convergence, and the caller must know." |

Then say the checks and the numbers: the gradient check (relative error 6.3e-12 for the right formula; 0.43 with the x·y term forgotten, whose walk converges quietly at (1.5, 0)); the bottom by hand, (2, −1) with f = −3, reached in 139 steps at η = 0.1; and the learning rate: along the line where x and y move together, c = 3, so the walk flies away above 2 ÷ 3 (η = 0.7 diverged), and the best single rate is 2 ÷ (1 + 3) = 0.5 (22 steps). The follow-ups to expect: "What if the function had a million inputs?" (the same loop with arrays; the gradient from autograd, not by nudging); "And with data?" (mini-batches, 'Batches, noise and bumpy ground'); "How would you make it faster?" (momentum and Adam, which later pages build).

#### 2. What does an interviewer look for in an ML coding round, besides code that runs?

- **Clarifying questions** that change the code: one query or many, zero vectors, ties, empty rows, a new array or in place, the sizes.
- **Shapes said out loud** at every step, and checked with an assert; tests with sizes that all differ.
- **A sanity check**: a tiny case by hand before trusting the code.
- **Tests**: against the slow loop on random inputs, against a reference library, and the edge cases.
- **The cost**: big O for time and memory, and the bytes of the biggest array.
- **Talking while working**, and what you do when stuck: say where and how you would find out; when time runs out, say what is left.

#### 3. How do you turn a loop you have never seen into NumPy code?

- Write the shape of every array the loop touches, and of the output.
- Read the innermost line: what happens to one cell.
- Give each loop index its own axis with `[:, None]` and `[None, :]`, and let broadcasting pair them.
- A sum over an index becomes `.sum(axis=..., keepdims=True)`; a sum of products becomes a matrix product.
- An `if` becomes a comparison, a mask or `np.where`, with divisions guarded by changing the divisor first.
- A loop that uses its own previous result does not broadcast: `np.cumsum` or a similar compiled function, or keep the loop.
- Check against the loop on small random inputs of unequal sizes with `np.allclose`; say the memory of the arrays in between. Example: the row shares, 1,514 ms with the loop and 22.6 ms vectorized on 8,760 × 400 cells.

#### 4. How do you test numerical code when nobody gives you the expected output?

- **The slow, obvious version** on many small random inputs, compared with `np.allclose`.
- **A reference library** in the tests (scikit-learn's `cosine_similarity`, SciPy's `cdist`, PyTorch's autograd), never in the answer.
- **Invariants**: shares add up to 1, cosines lie between −1 and 1, a distance to itself is 0, the loss never rises at a small enough rate.
- **A tiny case by hand**, and a problem whose answer you know: a bowl whose bottom you worked out, a line made with a known slope ('Batches, noise and bumpy ground').
- **Sizes that all differ** (2, 3, 4), so a wrong axis fails.
- **Edge cases**: empty input, zero rows, ties, k bigger than n, a start at the bottom, a rate that is too big.
- **A gradient check** for every gradient written by hand.

#### 5. How do you choose a learning rate for a function you have never seen?

- If along a line through the bottom a step multiplies the distance by 1 − c × η, the walk zig-zags above 1 ÷ c and flies away above 2 ÷ c. Find c by stepping a little from the bottom and seeing how big the gradient gets.
- The steepest line sets the limit; the best single rate for two lines is 2 ÷ (c₁ + c₂): 0.0909 for x² + 10y², 0.5 for task 3.
- Without a formula: try rates ten times apart (0.001, 0.01, 0.1, 1), watch the loss, keep the largest that falls steadily.
- A bowl much steeper one way than the other zig-zags whatever the rate: put the inputs on one scale ('Gradient descent by hand'); later pages add momentum, Adam and rates that change during training.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked during the round.

**Task 1:**

- *What is in the table?* Whole numbers, 0 or more: counts of rides.
- *Can a whole row be zero?* Yes: hours when the app was down. Give them a row of zeros, and no warning.
- *A new array, or may I change the input?* A new array of decimals; the caller's table must not change.
- *How big?* A year of hours and a few hundred zones, about 3.5 million cells; any shape, square too.
- *May I use NumPy?* Yes, but no Python loop over the rows or the cells.

**Task 2:**

- *One query or many?* Many: a table of m queries, and one row of answers per query.
- *Are the vectors already of length 1?* No.
- *Zero vectors?* They can appear in both; their cosine with anything is 0, as in scikit-learn.
- *Ties?* The lower row number first.
- *k bigger than the table?* Return all the rows.
- *Is the query one of the rows, to be left out?* No.
- *How big?* 50,000 rows of 64 numbers, 200 queries: the scores fit in memory.

**Task 3:**

- *Where do I start?* At (0, 0).
- *When do I stop?* When the gradient's length is at most 1e-6, and say why the loop stopped.
- *Which learning rate?* Your choice: say why.
- *May I use a library for the gradient?* No: by hand, and check it.
- *What do I return?* The last point, the number of steps and the reason.

Every number below comes from `uv run python labs/058-review-numbers-and-gradients/mock_round.py`, run three times on this server; times are the median of the three runs' medians (all three runs are in [`results.md`](../../labs/058-review-numbers-and-gradients/results.md)). The tables are made up, from the seed 58: Poisson counts of about 3 rides per cell (whole numbers scattered around 3), and random normal vectors (numbers scattered around 0).

#### Task 1: the model answer

**What to say first:** "The table is (hours, zones). The totals are one number per hour, so a sum along axis 1, kept as a column, (hours, 1), which broadcasts back onto (hours, zones). An empty hour has a total of 0: I divide by 1 there, so 0 ÷ 1 gives 0 with no warning."

```python
def row_shares(counts):
    counts = np.asarray(counts, dtype=np.float64)  # (h, z): a new array of decimals, not a view
    totals = counts.sum(axis=1, keepdims=True)  # (h, 1): one total per hour, kept as a column
    safe = np.where(totals == 0, 1.0, totals)  # an empty hour divides by 1, and 0 / 1 = 0
    return counts / safe  # (h, z) / (h, 1) -> (h, z): each row by its own total
```

**Sanity check:** `[[1, 3], [0, 0]]` gives totals `[[4], [0]]`, safe `[[4], [1]]`, and `[[0.25, 0.75], [0, 0]]`.

**Measured** on 8,760 hours × 400 zones (3,504,000 cells, 5 empty hours): the same numbers as the loop to the last digit; 8,755 rows add up to 1 and the 5 empty rows are all 0. The loop took **1,514 ms**, the vectorized version **22.6 ms**: 66 to 71 times faster in the three runs.

**The traps, measured:**

- `counts / counts.sum(axis=1)` on a square table, 24 × 24: no error, **517 of 576 cells wrong**, rows adding up to 0.725 to 1.305. On a 3 × 5 table the same line stops with `operands could not be broadcast together with shapes (3,5) (3,)`.
- `np.where(totals > 0, counts / totals, 0.0)`: right numbers, and the warning `invalid value encountered in divide`.
- `counts /= totals` (in place): fails on whole numbers (a decimal result cannot be written into an array of whole numbers), and on decimals changes the caller's table.

**Cost:** O(hours × zones) time; one new array of the same size, 3,504,000 × 8 bytes = 28 MB, plus the small column of totals.

#### Task 2: the model answer

**What to say first:** "I divide every row of the table and every query by its length, leaving zero vectors as zeros, so their cosine is 0. Then one matrix product, (m, d) times (d, n), gives all the cosines, (m, n). For each query I sort its row from the biggest cosine down, with a stable sort so that ties keep the lower row first, and keep k. k may be bigger than n."

```python
def unit_rows(a):
    lengths = np.linalg.norm(a, axis=1, keepdims=True)  # (rows, 1)
    return a / np.where(lengths == 0, 1.0, lengths)  # zero rows stay zero: cosine 0


def top_k_cosine(table, queries, k):
    table = np.asarray(table, dtype=np.float64)  # (n, d)
    queries = np.asarray(queries, dtype=np.float64)  # (m, d)
    scores = unit_rows(queries) @ unit_rows(table).T  # (m, d) @ (d, n) -> (m, n): every cosine
    k = min(k, table.shape[0])  # k may be bigger than the table
    return np.argsort(-scores, axis=1, kind="stable")[:, :k]  # biggest first, ties in row order
```

**Sanity check:** the docstring's example. Table (1, 0), (0, 1), (1, 1) and the query (1, 0.1): cosines 0.995, 0.100 and 0.774, so the top 2 are rows 0 and 2.

**Measured** on 50,000 rows of 64 numbers and 200 queries, k = 10 (the same rows as scikit-learn's `NearestNeighbors(metric="cosine", algorithm="brute")` in all three ways):

| Way | Time |
|---|---|
| A loop over the 200 queries, a full sort for each | 1,394 ms |
| One matrix product, a full sort per row (the model answer above) | 860 ms |
| One matrix product, a partition with the tie rule (`top_k_cosine_partition()` in `mock_round.py`) | 152 ms |

The lesson in numbers: removing the loop over 200 queries saved only 1.6 times, because the work was in the 200 sorts of 50,000 numbers, not in the loop; replacing the sort by a partition saved 5.7 times more. Vectorizing helps when the loop is the cost; a better algorithm helps when the work is. The follow-up "make it faster" wants the partition: `np.argpartition(-scores, k - 1, axis=1)` gives each query's k best in no order, then those k are sorted. But a bare argpartition breaks the tie rule at the edge: with 40 rows pointing the same way as the query, it gave `[3, 6, 5, 4, 7]` where the rule wants `[3, 4, 5, 6, 7]`. The partition version in `mock_round.py` keeps every row strictly better than the k-th score and fills up with the tied rows in row order, the rule of `top_k()` in 'Vectors: lists of numbers with a direction'.

**Cost:** O(m × n × d) for the product, O(m × n log n) for the sorts (about m × n for a partition), and m × n × 8 bytes for the scores: 80 MB here. **Edge cases to say:** zero vectors, ties, k bigger than n, NaN in the data (its cosines become NaN, which a sort puts last whatever they should mean: remove or report such rows first), and many more queries than fit in memory (blocks of queries).

#### Task 3: the model answer

**What to say first:** "∂f/∂x = 2x + y − 3, with y held still; ∂f/∂y = x + 2y, with x held still. I check them by nudging before I walk. At the bottom both are 0: from x + 2y = 0, x = −2y; then −4y + y − 3 = 0, so y = −1 and x = 2, where f = 4 − 2 + 1 − 6 = −3. That is my test. For the learning rate: along the line where x and y move together, each coordinate of the gradient grows by 3 per unit, so η must stay below 2 ÷ 3; along the other diagonal by 1. The best single rate is 2 ÷ (1 + 3) = 0.5."

```python
def f(p):
    x, y = p
    return x**2 + x * y + y**2 - 3 * x  # the function to minimize


def gradient_f(p):
    x, y = p
    return np.array([2 * x + y - 3, x + 2 * y], dtype=np.float64)  # (∂f/∂x, ∂f/∂y) by hand


def gradient_descent(gradient, start, lr=0.1, tol=1e-6, max_steps=10_000):
    x = np.array(start, dtype=np.float64)  # our own copy: the caller's start never changes
    first = None  # the gradient's length at the start, to recognise a walk that flies away
    for step in range(max_steps):  # never loop for ever
        g = np.asarray(gradient(x), dtype=np.float64)  # the slopes here: they point uphill
        size = np.linalg.norm(g)  # how steep: the length of the gradient
        if first is None:
            first = size
        if not np.isfinite(size) or size > 1e6 * first:  # no longer a number, or exploding
            return x, step, "diverged"
        if size <= tol:  # flat enough: we are at the bottom
            return x, step, "converged"
        x = x - lr * g  # one step against the gradient; a new array, not written in place
    return x, max_steps, "max_steps"  # out of steps: say so, it is not convergence
```

**The gradient check** at (0.7, −1.3): relative error **6.3e-12** for this formula; **0.43** for (2x − 3, 2y), the x·y term forgotten, whose walk converges quietly after 67 steps at (1.5, 0), where f = −2.25.

**The walk from (0, 0)** with seven learning rates:

| Learning rate | Steps | Why it stopped | Last point |
|---|---|---|---|
| 0.01 | 1,450 | converged | (1.9999993, −0.9999993) |
| 0.1 | 139 | converged | (1.9999993, −0.9999993) |
| 0.3 | 41 | converged | (1.9999993, −0.9999993) |
| 0.5 | **22** | converged | (1.9999995, −0.9999998) |
| 0.6 | 66 | converged | (1.9999998, −1.0000002) |
| 0.66 | 722 | converged | (1.9999998, −1.0000002) |
| 0.7 | 149 | **diverged** | (735,000, 735,000) |

Why, with the rule of theory part 6: along the line where x and y move together, a step multiplies the distance by 1 − 3η; along the line where x goes up and y down, by 1 − η (the script measures both: at s = 0.5 the gradients are (1.5, 1.5) and (0.5, −0.5)). At η = 0.1 the factors are 0.7 and 0.9, and the flat line's 0.9 makes the walk slow: 139 steps. At η = 0.5 they are −0.5 and 0.5, equally small: 22 steps. At η = 0.66 the steep line's factor is −0.98, a zig-zag that barely shrinks: 722 steps. At η = 0.7 it is −1.1: every jump lands farther away, and the walk stopped as "diverged" after 149 steps. The two lines are the stretched bowl of 'Gradient descent by hand', turned by 45 degrees by the x·y term.

**Edge cases to say:** a start at the bottom (0 steps), a rate that is too big (diverged), a rate that bounces for ever (max_steps: η = 1.0 on (x − 3)² in the tests), the caller's start left unchanged, and a function with no bottom at all (x − y² keeps falling: the walk would run out of steps or fly away, and the reason says so).

---

<!-- nav:start -->
**Previous:** [057 · Drill: tables in place](057-drill-tables-in-place.md) · **Next:** [059 · Look at the answers first](../phase-06-evals/059-look-at-the-answers-first.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 34 iterations)
<!-- nav:end -->
