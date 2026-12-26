# Mock round 3: the ML coding round

From iteration 058, *Review: numbers and gradients*. Three small tasks in NumPy, twenty minutes, each from a blank file, said out loud as if an interviewer were listening. The layout is the one of [template.md](template.md). Your SQL rounds are in [019-sql-basics.md](019-sql-basics.md) and [048-sql-round.md](048-sql-round.md): look at their weakest moments before you start. Talking, clarifying and checking are the same skills in every round.

**The rules of the round:**

- Start a timer for 20 minutes. A plan for the time: task 1, 5 minutes; task 2, 6 minutes; task 3, 9 minutes. When a task's time is up, say what you would do next, and move on.
- Write your code in `gym/058-review-numbers-and-gradients/task.py`, the blank file with only the names of the functions and their rules. Only NumPy: no scikit-learn, SciPy or PyTorch inside your code.
- For every task, out loud and in this order: restate it, ask your clarifying questions, **say the shapes** of the inputs, of every step and of the output, write the code, run a **sanity check** (a tiny case whose answer you know), say the **cost** (time and memory, in big O and in numbers), name the **tests** you would write.
- Write your clarifying questions below first. Then look up the interviewer's answers at the start of *Answers: practice* on the iteration page, and read only the answers to the questions you asked. For anything else, say your own assumption out loud and write it down.
- You may run your own code during the round (`uv run python -i gym/058-review-numbers-and-gradients/task.py` opens Python with your functions loaded). Run the tests, `uv run pytest gym/058-review-numbers-and-gradients`, only when the timer rings.
- Do not open the model answers (*Answers: practice* on the page, and `labs/058-review-numbers-and-gradients/mock_round.py`) until the 20 minutes are over.

## The round

- **Date:**
- **Kind of round:** ML coding (NumPy), three tasks, 20 minutes, blank file
- **Recorded?** _yes / no. A voice recording on your phone shows every long silence._

## Task 1: vectorize a loop (5 min)

> `row_shares_loop()` divides each count of a table (hours × zones) by the total of its row, and gives an empty hour a row of zeros. Write `row_shares()`: the same answer, no Python loop.

- **Time used:** ___ of 5 minutes
- **Clarifying questions I asked:** _the questions that change the code: the type of the numbers, empty rows, a new array or in place, the sizes ..._
- **Assumptions I said out loud:**
- **The shapes I said:** _the input, the totals, the output_
- **Edge cases I named:** _an empty hour, a square table, an empty table, whole numbers ..._
- **My answer:** _the code as I wrote it in the time, not the fixed version_

```python
# paste what you wrote
```

- **Sanity check and tests:** _the tiny case I ran by hand, and the tests I named_
- **What I said about the cost:**
- **Score** (0 to 2 each): clarified ___ · shapes ___ · correct ___ · checked ___ · cost ___ · total ___ / 10

## Task 2: the top k rows by cosine similarity (6 min)

> For every query of a table `queries` (m, d), the k rows of `table` (n, d) with the highest cosine similarity, best first.

- **Time used:** ___ of 6 minutes
- **Clarifying questions I asked:** _one query or many, normalized or not, zero vectors, ties, k bigger than n, the sizes ..._
- **Assumptions I said out loud:**
- **The shapes I said:** _the unit rows, the scores, the answer_
- **Edge cases I named:**
- **My answer:**

```python
# paste what you wrote
```

- **Sanity check and tests:**
- **What I said about the cost:** _the product, the sort or the partition, the memory of the scores_
- **Score** (0 to 2 each): clarified ___ · shapes ___ · correct ___ · checked ___ · cost ___ · total ___ / 10

## Task 3: gradient descent for a new function, from a blank file (9 min)

> Find the lowest point of f(x, y) = x² + x·y + y² − 3x with gradient descent: write f, its gradient worked out by hand, and the loop. Explain each line.

- **Time used:** ___ of 9 minutes
- **Clarifying questions I asked:** _the start, the stopping rule, what to return, the learning rate, may I use a library for the gradient ..._
- **Assumptions I said out loud:**
- **The gradient I worked out, and how I checked it:**
- **The learning rate I chose, and why:**
- **Edge cases I named:** _a start at the bottom, a walk that flies away, one that never settles ..._
- **My answer:**

```python
# paste what you wrote
```

- **Sanity check and tests:** _the bottom I worked out by hand, and what the walk gave_
- **How I explained the lines:** _which line was hard to explain_
- **Score** (0 to 2 each): clarified ___ · shapes ___ · correct ___ · checked ___ · cost ___ · total ___ / 10

## After the round

**The tests** (`uv run pytest gym/058-review-numbers-and-gradients`): ___ of 20 passed. _Which failed, and what did their message say?_

**Compared with the model answers:** _did I fall into a trap of the page: the axis without keepdims, np.where warning on 0 / 0, a forgotten zero vector, argpartition without the tie rule, the x·y term missing from the gradient, writing into the caller's start?_

**What went well:**

_One or two things to keep doing._

**The three weakest moments:**

1. _Where I went silent, got lost, or wrote something wrong, and why._
2. _..._
3. _..._

**Did a weak moment of the SQL rounds come back?** _yes / no, which one_

**What I will practice before the next round:**

_One concrete thing per weak moment, for example "say the shape of every line before I write it". A blank-file redo of one gym task of the phase that trains it: write its folder here._
