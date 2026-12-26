# 055 · Batches, noise and bumpy ground

`ML` · `Lab` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** fit a line to a thousand points in three ways: with all the points at every step, with one point per step, and with a handful per step. Count how much data each way looks at and how long it takes on our server, see why the noisy ways never quite stop moving, and what shuffling the points does. Then leave the smooth bowl for bumpy ground with several dips and a saddle, walk down from many starting points, and measure when the noise of small batches helps a walk climb out of a shallow dip.

**You will learn:** what full-batch, stochastic and mini-batch gradient descent are, and what an epoch is; why looking at a handful of examples per step reaches a good line with far fewer examples, and what that buys on the clock (in NumPy on a processor, a step costs almost the same whatever its size); why the noisy ways wobble near the bottom, and how the learning rate and the batch size set the size of the wobble (the spread of an average shrinks with the square root of the batch size); when shuffling matters, measured on sorted data; what convex and non-convex functions are, with a string test you can do by hand; local minima, the global minimum and saddle points, and how a stopping rule can mistake a saddle for the bottom; and what the research says about saddle points and local minima in neural networks.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **NumPy array:** NumPy's fast list (or table) of numbers; math on it works position by position ('Vectors: lists of numbers with a direction').
- **Gradient:** the list of slopes of a function, one per input. It points uphill ('Slopes: the derivative').
- **Gradient descent, learning rate:** finding a low point of a function by repeating one step, new point = old point − learning rate × gradient. The learning rate η (the Greek letter "eta") is the number the gradient is multiplied by ('Gradient descent by hand').
- **Loss, mean squared error:** the loss is one number that says how bad a choice is, lower is better; the mean squared error is the average of the squared misses ('Gradient descent by hand').
- **Seed:** the starting number of a random number generator; the same seed gives the same "random" numbers on every run ('The first prediction'; 'Randomness you can repeat' opens it up).

> **From Tomás, head of rides:** The model that predicts arrival times will learn from millions of finished rides. Kenji's team says that a training step should never look at all the rides at once, only at a small handful, and that this even trains faster. To me, "look at less to learn faster" sounds like cutting corners. Show me on a small example whether it really is faster, what it costs, and whether training can end up in a worse place depending on where it starts.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the two scripts of the lab and read their tables | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: three to the walk downhill ('Gradient descent by hand'), which this page runs on batches and on bumpy ground; two to slopes ('Slopes: the derivative'); one each to vectors, matrices and running totals, the tools of this phase; and two older ones, about how time grows ('How fast is your code?') and about the first model's yes/no answers ('The first model, end to end'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 055` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **loss** is one number that says how bad a choice is; a **gradient** is the list of slopes of a function, one per input; **gradient descent** repeats the step "new point = point − learning rate × gradient".

**1.** *(review: 'Gradient descent by hand')* The **mean squared error** of a guess c is the average of the squared misses (fee − c)². Two buyers paid fees of 10 and 16 reais. What is the mean squared error of the guess c = 12?

- A. 1
- B. 3
- C. 6
- D. 10

**Your answer:**

**2.** *(review: 'Gradient descent by hand')* A walk on the bowl (x − 3)² with learning rate 1.0 ran for all its 10,000 allowed steps, bouncing between 0 and 6, and the loop reported "max_steps". What does that tell you?

- A. The walk converged: it finished all its steps
- B. The bowl has two lowest points, 0 and 6
- C. The tolerance was too small, so any walk would have run out of steps
- D. The walk did not converge: "it finished" is not "it reached the bottom", so always check why the loop stopped

**Your answer:**

**3.** *(review: 'Gradient descent by hand')* The bowl a × (x − m)² is a times as steep as (x − m)². Above which learning rate does gradient descent on it **diverge** (fly away, every step landing farther from the bottom)?

- A. a
- B. 2 × a
- C. 1 ÷ a
- D. 1 ÷ (2 × a)

**Your answer:**

**4.** *(review: 'Slopes: the derivative')* Why are slopes measured by nudging checked in **float64** (8-byte numbers, about 16 digits) and not in **float32** (4-byte numbers, about 7 digits)?

- A. float32 keeps too few digits: with a nudge of h = 1e-8, 2 + h rounds back to exactly 2, the two values of the function are equal, and the slope comes out 0
- B. float32 cannot hold negative numbers, and many slopes are negative
- C. float64 is faster on every processor
- D. float32 numbers cannot be divided by a small step

**Your answer:**

**5.** *(review: 'Slopes: the derivative')* What is a **gradient**, in plain words?

- A. The largest value a function can reach
- B. The average of a function's inputs
- C. A list of slopes, one per input: each says how much the output changes when that input is nudged, and together they point where the output grows fastest
- D. The difference between two values of a function, without dividing by anything

**Your answer:**

**6.** *(review: 'Matrices: tables that transform')* I is the **identity matrix** (1 on the diagonal from top left to bottom right, 0 everywhere else) and v is a vector of the fitting size. What is I v?

- A. A vector of zeros
- B. v with its numbers in reverse order
- C. One number: the sum of the numbers of v
- D. v itself, unchanged, as multiplying a number by 1 changes nothing

**Your answer:**

**7.** *(review: 'Vectors: lists of numbers with a direction')* What is the **cosine similarity** (the dot product divided by both lengths) of the vectors (2, 0) and (5, 0)?

- A. −1
- B. 0
- C. 1
- D. 10

**Your answer:**

**8.** *(review: 'How fast is your code?')* A function's time grows **linearly** with the size of its input (O(n), "big O of n": twice the input, twice the time). It takes 2 ms for 1,000 items. About how long should it take for 100,000 items?

- A. 200 ms
- B. 2 s
- C. 20 s
- D. 2,000 s

**Your answer:**

**9.** *(review: 'The first model, end to end')* The first model gives each exam order a **probability** of being late, and scikit-learn's `predict()` calls an order late when that probability is above 0.5 (the **threshold**). Only 3 of the 18,603 exam orders were called late. Why so few?

- A. The model was trained with too few steps
- B. Late orders are rare (about 7.5% of the training orders), so an order must look extreme before "late" becomes more likely than "on time"
- C. A threshold of 0.5 only works for orders above 0.5 kg
- D. The exam had only 3 late orders

**Your answer:**

**10.** *(review: 'Drill: running totals')* The **prefix sums** of a list (P[i] is the sum of its first i numbers, with P[0] = 0) are P = [0, 2, 7, 8, 14]. What is the sum of the numbers at positions 1, 2 and 3 (counting from 0)?

- A. 6
- B. 12
- C. 14
- D. 22

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three ways to feed the steps of gradient descent, what each one costs in examples and on the clock, the noise near the bottom, shuffling, and then bumpy ground: convex and non-convex functions, many dips, a saddle, and noise that helps. Every new word is explained the first time it appears. Every number comes from the two scripts of the practice, run on this server, and is collected in [`labs/055-batches-noise-and-bumpy-ground/results.md`](../../labs/055-batches-noise-and-bumpy-ground/results.md).

### 1. One step, three ways to feed it

**The data.** To judge a method, we need a problem whose answer we know. So the script makes 1,000 points (x, y) itself, with a seed: x is a random number, mostly between −2 and 2 (here from −3.66 to 3.17), and y = 3x + 2 plus a random miss of typical size 1. The points scatter around the line with **slope** 3 (how much the line rises per unit of x) and **intercept** 2 (where it crosses x = 0). They are made-up data, not the shop's: with real data we would not know the right answer.

We fit a line y = w × x + b to them: w is the slope, b the intercept, two numbers to find. This page does not teach how to fit a line in general: that is 'Linear regression in one formula'. Here it is a walk with two numbers, as in 'Gradient descent by hand', on the mean squared error:

> L(w, b) = average over the points of (w × x + b − y)²

Read it as "the loss of the line w, b is the average of the squared misses, where a miss is what the line says, w times x plus b, minus the true y". **Worked example** with two points, (0, 1) and (1, 4), and the line w = 2, b = 1: the line says 1 and 3, the misses are 0 and −1, the squares 0 and 1, so L = (0 + 1) ÷ 2 = **0.5**.

On our 1,000 points, the flat line w = 0, b = 0 has a loss of 14.2849. The **best line**, found exactly with NumPy's `polyfit` (used here only as the answer key), has slope 3.0516, intercept 1.9331 and loss **0.9737**. No line can do better: 0.9737 is the scatter that no line removes. So the page measures every line by its **extra loss**, its loss minus 0.9737: 13.3112 for the flat line, 0 for the best one. We call a line **good** when its extra loss is at most 0.01.

**The gradient.** By the chain rule of 'Slopes: the derivative', the slope of one squared miss (w × x + b − y)² is 2 × miss × x along w and 2 × miss along b. The loss is an average, so its gradient is the average of these:

> slope along w = 2 × average of (miss × x)        slope along b = 2 × average of (miss)

Read it as "the slope along w is two times the average of miss times x; along b, two times the average miss".

**Three ways to feed a step.** The step itself does not change: w and b move against the gradient, times η. What changes is **which points the gradient is averaged over**. The points one step looks at are its **batch**, and their number is the **batch size**.

- **Full-batch gradient descent** (also called batch gradient descent): every step averages over all 1,000 points. This is what 'Gradient descent by hand' did with Sam's ten fees.
- **Stochastic gradient descent (SGD)**: every step looks at **one** point. "Stochastic" means "random": the point is picked in a random order.
- **Mini-batch gradient descent**: every step looks at a handful of points, such as 10 or 100. In practice, "SGD" in a library usually means this.

To use every point, the points are **shuffled** (put in a random order) and cut into batches; one pass through all of them is an **epoch**. With 1,000 points, an epoch is 1,000 steps of SGD, 100 steps with batches of 10, and 1 step of full batch. Our loop, `minibatch_descent()` in [`labs/055-batches-noise-and-bumpy-ground/minibatch.py`](../../labs/055-batches-noise-and-bumpy-ground/minibatch.py), does all three: the batch size is a setting. With a batch of all the points it walks exactly like `gradient_descent()` of 'Gradient descent by hand' (we checked: the two paths are the same to the last digit).

**One step of SGD by hand.** Start at w = 0, b = 0 with η = 0.1. The first point of the shuffle was x = 0.9911, y = 4.2302. The line says 0, so the miss is 0 − 4.2302 = −4.2302. The slope along w is 2 × (−4.2302) × 0.9911 = −8.385, along b 2 × (−4.2302) = −8.460. The step: w = 0 − 0.1 × (−8.385) = **0.8385** and b = 0 − 0.1 × (−8.460) = **0.8460**, exactly what the script printed. One point said "the line is too low", and both numbers went up. The full gradient at the same start, averaged over all 1,000 points, was (−6.069, −4.192): the same direction roughly, but not the same numbers.

### 2. Counting examples: the noisy ways get there first

We ran each batch size with the same η = 0.1 for 20 epochs (20,000 examples looked at), 10 times with different shuffles, and give the median (the middle value after sorting) of the 10 runs. The numbers are the extra loss after so many **examples looked at** (one point used once in a gradient counts as one example):

| Batch size | Steps per epoch | After 10 | After 100 | After 1,000 | After 10,000 | Wobble at the end | First good line after |
|---|---|---|---|---|---|---|---|
| 1 (SGD) | 1,000 | 0.4601 | 0.1877 | 0.1973 | 0.1423 | **0.2921** | **30** examples |
| 10 | 100 | 9.2702 | 0.1287 | 0.0166 | 0.0135 | 0.0206 | 180 |
| 50 | 20 | 13.3112 | 5.1605 | 0.0044 | 0.0017 | 0.0022 | 800 |
| 100 | 10 | 13.3112 | 8.6268 | 0.1426 | 0.0004 | 0.0008 | 1,700 |
| 1,000 (full) | 1 | 13.3112 | 13.3112 | 8.4279 | 0.1405 | 0.0016 | **16,000** |

("Wobble at the end" is the average extra loss over the last epoch; 13.3112 means no step has been taken yet.)

Read the table by columns. After 100 examples, SGD has taken 100 steps and is already close (0.19); the full batch has not taken a single step, because one step needs all 1,000 points. After 1,000 examples, the full batch has taken one step (8.43 left), batches of 50 have taken 20 steps (0.0044). To reach a good line, SGD needed 30 examples, batches of 10 needed 180, the full batch 16,000.

Why does looking at less work so well? **The points repeat each other.** The gradient of 50 random points points almost the same way as the gradient of all 1,000, so 20 cheap steps beat one expensive step. It is like tasting soup: one spoonful, stirred well, tells you nearly as much as the whole pot. That is the reason real training uses batches: a million rides say much the same thing many times over.

**But look at the last columns.** SGD got close first and then **stayed** at an extra loss of about 0.2 to 0.3; it never settles. The full batch, slow at first, ends at 0.0016 and keeps improving. Part 4 explains the wobble.

### 3. The clock: what a step costs in NumPy

Fewer examples only matter if they save time. We timed the same runs (medians over seven runs of the script; the server is shared, so the times move by up to a few times between runs, see the results file):

| Batch size | 20 epochs (20,000 examples) | Per step | Per example | To the first good line |
|---|---|---|---|---|
| 1 | 221.3 ms | 11.07 µs | 11.07 µs | 0.374 ms |
| 10 | 24.8 ms | 12.39 µs | 1.24 µs | 0.264 ms |
| 50 | 5.42 ms | 13.55 µs | 0.27 µs | **0.232 ms** |
| 100 | 3.17 ms | 15.83 µs | 0.16 µs | 0.300 ms |
| 1,000 | 0.42 ms | 21.15 µs | 0.021 µs | 0.337 ms |

(µs is a microsecond, a millionth of a second; ms a millisecond, a thousandth.)

The surprise is the "per step" column: **a step of 1 point and a step of 1,000 points cost almost the same**, 11 against 21 µs. Most of the time of a small step is the fixed cost of Python and of calling NumPy, not the arithmetic ('How fast is your code?' and 'Broadcasting: math without loops' measured such fixed costs). So per example, SGD is about 500 times more expensive than the full batch. Graphics cards have the same shape of cost, even more so, because they do thousands of multiplications at once. That is why real training uses mini-batches, not single examples.

Put together, on 1,000 points all five ways reached a good line in a third of a millisecond or less, and batches of 50 were fastest. And to be honest about the full batch: this bowl is almost round (x is centred on 0 and spread about 1), so η = 0.5 is the "one step to the bottom" rate of 'Gradient descent by hand'. With η = 0.5 the full batch reached a good line in **2 steps**, and after 20 steps sat exactly on the best line, where every noisy way still wobbles.

**A million points.** With 1,000,000 points made the same way, one full-batch gradient costs **3.34 ms**, while a batch of 100 costs 0.011 ms. Medians of seven runs:

| Batch size | η | First good line after | Time to it |
|---|---|---|---|
| 100 | 0.1 | 1,700 examples (17 steps) | 27.4 ms |
| 1,000 | 0.1 | 16,000 examples (16 steps) | 25.6 ms |
| 1,000,000 (full) | 0.1 | 17,000,000 examples (17 steps) | 58.9 ms |
| 1,000,000 (full) | 0.5 | 1,000,000 examples (1 step) | 3.83 ms |

The mini-batches needed the same 17 steps as with a thousand points: **the number of steps to a good line does not grow with the data**, but the cost of a full-batch step does. Where did the mini-batches' 27 ms go? Not into steps (17 × 0.011 ms ≈ 0.2 ms), but into shuffling a million positions (14.1 ms) and copying the points into that order (7.2 ms) at the start of the epoch. Over a whole epoch of 10,000 steps (158.5 ms) that cost is about an eighth; for a run this short, it is most of the time. And the full batch with the perfect η = 0.5 still won, in one step. Real models do not have a perfect rate: their loss is not one round bowl (part 6), and a step on all the data can take minutes. With millions of examples, mini-batches win.

**The answer for Tomás**, in numbers: looking at a handful per step (or one point) reached a good line with 10 to 500 times fewer examples, and on the clock it won as soon as a full step was expensive. The price is the wobble of part 4.

### 4. The noise near the bottom

**Why SGD never settles.** At the best line, the full gradient is zero: the misses above and below the line cancel out. But the gradient of one point is not zero. Standing exactly on the best line (w = 3.0516, b = 1.9331), the point (0.9911, 4.2302) has the miss 3.0516 × 0.9911 + 1.9331 − 4.2302 = 0.727, so its slope along b is 2 × 0.727 = 1.45, and with η = 0.1 it moves b by 0.145. The next point pushes another way. The walk keeps being kicked around the bottom: that is the **noise** of SGD, and it is why the noisy runs of part 2 wobble.

We ran SGD and batches of 10 with five learning rates (20 epochs, medians of 10 runs; "spread of the slope" is the standard deviation, the typical distance from the average, of w over the last epoch):

| Batch size | η | Wobble (extra loss, last epoch) | Spread of the slope w | First good line after |
|---|---|---|---|---|
| 1 | 0.1 | 0.2673 | 0.398 | 36 examples |
| 1 | 0.03 | 0.0625 | 0.179 | 62 |
| 1 | 0.01 | 0.0188 | 0.095 | 177 |
| 1 | 0.003 | 0.0039 | 0.046 | 587 |
| 1 | 0.001 | **0.0008** | 0.018 | 1,746 |
| 10 | 0.1 | 0.0210 | 0.102 | 215 |
| 10 | 0.03 | 0.0040 | 0.046 | 580 |
| 10 | 0.01 | 0.0008 | 0.017 | 1,750 |
| 10 | 0.003 | 0.0001 | 0.005 | 5,805 |
| 10 | 0.001 | 0.0049 | 0.005 | 17,675 |

Two things to read:

- **A smaller learning rate, a smaller wobble, a slower start.** For SGD, η from 0.1 to 0.001 shrank the wobble from 0.27 to 0.0008, but the first good line came after 1,746 examples instead of 36. (The last row is not wobble: with η = 0.001, batches of 10 had not even reached the bottom after 20 epochs.) The usual fix takes both: start with a larger rate and shrink it during training, which is 'Learning-rate schedules'.
- **The batch size and the learning rate trade.** SGD with η = 0.01 wobbles like batches of 10 with η = 0.1 (0.019 against 0.021), and SGD with η = 0.001 like batches of 10 with η = 0.01 (0.0008 both). Ten times the batch, ten times the learning rate, about the same noise. Big training runs use this: when they make the batch k times bigger, they make the learning rate k times bigger too (the **linear scaling rule** of Goyal and others, 2017, with a gentle start called warm-up).

**How much quieter is a bigger batch?** The gradient of a batch is an average, and the spread of an average shrinks with the square root of how many numbers are averaged:

> spread of the average of B numbers ≈ spread of one number ÷ √B

Read it as "the typical distance of a batch's average from the true average is the spread of a single number divided by the square root of the batch size". √B ("the square root of B") is the number that, multiplied by itself, gives B: √100 = 10. **Worked example** from part 9 below: 1,000 numbers with a spread of 5.967; batches of 10 should have averages with a spread of 5.967 ÷ √10 = 5.967 ÷ 3.162 = **1.887**; on 10,000 random batches we measured **1.885**. So a batch of 100 is only 10 times quieter than one example, not 100 times, while it costs up to 100 times the arithmetic. That is why the best batch is usually in the middle.

### 5. Shuffling: when the order of the data matters

Data often arrives sorted: by time, by price, by customer number. We sorted the points and trained with batches of 10, η = 0.1, 20 epochs, in three orders: **as given** (never shuffled), **shuffled once** (one random order, the same in every epoch), and **shuffled each epoch** (a new random order before every epoch, the usual way). Medians of 10 runs:

| Sorted by | Order | Wobble | Worst extra loss in the last epoch | Extra loss at the end | Slope | Intercept |
|---|---|---|---|---|---|---|
| x | as given | 0.0127 | 0.1186 | 0.0250 | 2.892 | 1.915 |
| x | shuffled once | 0.0204 | 0.0974 | 0.0398 | 3.085 | 1.920 |
| x | shuffled each epoch | 0.0201 | 0.0885 | 0.0141 | 3.070 | 1.910 |
| y | as given | **1.6782** | **4.7234** | **4.7234** | 2.400 | **4.045** |
| y | shuffled once | 0.0186 | 0.1001 | 0.0228 | 3.015 | 1.824 |
| y | shuffled each epoch | 0.0195 | 0.0992 | 0.0105 | 3.032 | 1.881 |

Sorted by x, the order hardly mattered here: every part of the data agrees with the same line, so feeding it from left to right is not misleading. Honest result, not the textbook one. **Sorted by y**, the thing being predicted, the run without shuffling was a disaster: every epoch ended with the 100 points of highest y, the last steps pulled the line up towards them, and it finished with intercept 4.05 instead of 1.93, an extra loss of 4.72. Shuffling once fixed it; shuffling each epoch gave the lowest end value. The lesson: **shuffle**, because you cannot always see in which way your data is sorted (by date, and the world changed over time; by customer, and customers differ). Each new order also makes the noise of different epochs independent, so their wobbles do not repeat.

### 6. Convex and non-convex: is there only one bottom?

Every walk so far went down a **bowl**: one lowest point, and any start leads there. Many functions are not like that. The words:

- A **local minimum** is the bottom of a dip: every small step from there goes up, but somewhere else the ground may be lower.
- The **global minimum** is the lowest point of all.
- A function is **convex** when it is bowl-shaped everywhere. The test: pick any two points on its curve and stretch a straight string between them. If the string never passes **below** the curve, for every pair, the function is convex. If it ever does, the function is **non-convex**.

**Worked example.** x² between x = 0 and x = 2: the curve is at 0 and 4, so the middle of the string is at height (0 + 4) ÷ 2 = **2**, above the point x = 1 where the curve is at 1². The string is above: fine. Now the wavy function of part 7, x²/10 + sin(3x), between its two dips at x = −0.512 and x = 1.537 (heights −0.973 and −0.759): the middle of the string is at −0.866, but the curve at the middle, x = 0.5125, is at **1.026**, a hump. The string passes below the curve: non-convex.

Why it matters: **on a convex function, every local minimum is the global minimum.** There is no dip to get stuck in, so gradient descent with a suitable learning rate reaches the lowest value from any start. (A convex function can still have a flat floor with many equally low points; then they all share the lowest value.) On a non-convex function, where you start decides where you end.

We ran the string test on 100,000 random pairs of points for four functions (`bumpy.py convex`; for smooth functions, testing the middle of the string is enough):

| Function | String below the curve |
|---|---|
| The loss of our line, (w, b) from −10 to 10 | **0.00%** of the pairs |
| Wavy: x²/10 + sin(3x), x from −5 to 5 | 32.38% |
| Saddle: x² − y² + y⁴/2, x and y from −2 to 2 | 10.04% |
| Double dip: t⁴ − 3t² + 2t, t from −2 to 2 | 48.19% |

The mean squared error of a line is convex: always, for any data, because it is a sum of squares of expressions in w and b that are straight lines. The same holds for the losses of the linear models of the next phases (linear regression, and the log loss of logistic regression). The losses of neural networks, of k-means clustering (grouping points around centres) and of most models with layers are non-convex.

### 7. Many starts on wavy ground

The wavy function f(x) = x²/10 + sin(3x) is a wide bowl with a wave on it. Read it as "a tenth of x squared plus the sine of three x"; sin is the school wave that goes up and down between −1 and 1, and sin(3x) repeats every 2.09 units of x. At x = 0: 0 + sin(0) = 0. The script draws it as text, from x = −6 on the left to x = 6 on the right:

```
  |**                                                           |
  |  *                                                          |
  |   *                                                 ***     |
  |    *                                               *   *   *|
  |          ***                                            *** |
  |     *   *   *                             **      *         |
  |      ***     *      ***        **        *  *    *          |
  |               *    *   *      *  *      *    ** *           |
  |                *  *     *    *    *    *       *            |
  |                 **       *  *      *  *                     |
  |                           **        **                      |
```

We walked down from 101 starting points, x = −5, −4.9, ..., 5, with `gradient_descent()` of 'Gradient descent by hand' (η = 0.05, the gradient measured by nudging with `numerical_gradient_of()`, so no formula was needed). Every walk converged, to one of six places:

| Dip at x | Height | Walks that ended there |
|---|---|---|
| −4.608 | 1.172 | 13 |
| −2.561 | −0.330 | 21 |
| **−0.512** | **−0.973** (the global minimum) | **22** |
| 1.537 | −0.759 | 21 |
| 3.585 | 0.314 | 22 |
| 5.631 | 2.244 | 2 |

Only 22 of 101 walks found the lowest point. Each walk rolled into the dip nearest to where it started and stopped there, satisfied: at the bottom of any dip the gradient is zero, and gradient descent only ever looks at the ground under its feet. On non-convex ground, the **starting point** matters, and the honest tool is to start several times and keep the best ('Where to start: initialization' comes back to this for networks).

### 8. Saddle points

A **saddle point** is a flat point that is a bottom in one direction and a top in another, like the middle of a horse's saddle, or a mountain pass: along the road you climb up to it and down after it, across the road the ground rises on both sides. The classic example is

> f(x, y) = x² − y²

Read it as "x squared minus y squared". Along x (with y = 0) it is x², a bowl; along y (with x = 0) it is −y², a hill. At (0, 0) both slopes are zero: the gradient (2x, −2y) is (0, 0). Our version adds y⁴/2, which is tiny near (0, 0) but makes the ground rise again far away, so that walks cannot fall for ever: f = x² − y² + y⁴/2. It has the saddle at (0, 0) and two real valleys, at (0, 1) and (0, −1), height −0.5. Check by hand: f(0.5, 0) = **+0.25** (up along x), f(0, 0.5) = −0.25 + 0.03125 = **−0.2188** (down along y).

From 441 starts on a grid from −2 to 2 (η = 0.1), 210 walks ended in each valley and **21 ended on the saddle**, all reporting "the gradient is small enough": the 21 starts with y exactly 0, where the slope along y is 0 at every step, so nothing ever pushes them off the ridge.

Exactly 0 is rare. What about almost 0? From (1, y) with y closer and closer to 0:

| Start y | Steps | Stopped because | End point | Steps within 0.1 of the saddle |
|---|---|---|---|---|
| 0.1 | 66 | gradient small | (0, 1) | 0 |
| 0.001 | 67 | gradient small | (0, 1) | 15 |
| 0.000001 | 105 | gradient small | (0, 1) | 53 |
| 1e-9 | 143 | gradient small | (0, 1) | 91 |
| 1e-12 | 66 | gradient small | **(0, 0)**: the saddle | 56 |
| 0 | 66 | gradient small | **(0, 0)**: the saddle | 56 |

Near the saddle, y grows by 20% per step (each step multiplies it by 1 + 2η = 1.2), so a walk that starts a thousand times closer needs about 38 more steps to get away: the walk **lingers** on the flat ground. From 1e-12, x reached 0 first, the whole gradient fell below the tolerance of 1e-6, and the loop stopped **on the saddle, calling it the bottom**. The stopping rule of 'Gradient descent by hand' only asks "is the ground flat?", and a saddle is flat.

**What is known for neural networks.** A network has millions of numbers, so its loss is a surface in millions of directions. A flat point is a local minimum only if the ground curves up in **every** one of them; one direction that curves down makes it a saddle. Dauphin and others, *Identifying and attacking the saddle point problem in high-dimensional non-convex optimization* (2014), argue from statistical physics and random matrix theory (two fields of physics and math that study systems with very many random parts) and from experiments that in such high-dimensional problems saddle points, surrounded by flat plateaus, are far more common than local minima with a high loss, and that they, not bad local minima, are what slows training down, giving "the illusory impression" of a local minimum. Choromanska and others, *The Loss Surfaces of Multilayer Networks* (2015), studied a simplified model of a network and found that for large networks the local minima lie in a narrow band of low loss, and that poor local minima become rare as the network grows. These are results for models and experiments, not proofs about every network; but they are why practitioners worry little about bad local minima and more about plateaus.

### 9. Noise that helps: out of a shallow dip

The noise of part 4 cost precision near the bottom. On bumpy ground it can also help. We built a problem where this can be measured. The ground is

> f(t) = t⁴ − 3t² + 2t

Read it as "t to the fourth, minus three t squared, plus two t". It has a **shallow dip** at t = 1 (height 0), a hump at t = 0.366 (height 0.348), and a **deep valley** at t = −1.366 (height −4.848). Its slope is 4t³ − 6t + 2; check at t = 1: 4 − 6 + 2 = 0. A walk that starts at t = 2 rolls into the shallow dip and, with the full gradient, stays there: the hump is only 0.348 high, but gradient descent never walks uphill.

Now give it 1,000 examples. Each example i tilts the ground a little: its own slope is 4t³ − 6t + 2 + cᵢ, where the **tilt** cᵢ is a random number with a spread of 6, and the 1,000 tilts add up to exactly zero. So the full batch sees the plain f, without noise, and a batch sees f plus the average tilt of its examples. It is a made-up problem, built so that the ground of the full batch is known exactly; real examples also each pull the weights their own way, and their pulls also average out over all the data.

From t = 2, η = 0.03, 2,000 steps, 100 runs with different shuffles per batch size (`bumpy.py escape`):

| Batch size | Spread of a batch's average tilt | Runs that crossed the hump | Ended in the deep valley | First crossing (median step) | Where the runs ended (median t) |
|---|---|---|---|---|---|
| 1 | 5.914 | 100 | **100 of 100** | 36 | −1.312 |
| 2 | 4.156 | 100 | **100 of 100** | 98 | −1.339 |
| 5 | 2.646 | 90 | 68 of 100 | 546 | −1.293 |
| 10 | 1.885 | 1 | 0 of 100 | 1,492 | 0.983 |
| 50 | 0.831 | 0 | 0 of 100 | | 0.993 |
| 1,000 (full) | 0 | 0 | **0 of 100** | | 1.000 |

The full batch stayed in the shallow dip in every run. Batches of 1 and 2 climbed out in every run (the median run within 36 and 98 steps) and all of them ended in the deep valley, whose wall on that side is 5.2 high. Batches of 5 crossed the hump in 90 runs, but 22 of those were pushed back before they fell into the valley: 68 ended there. From batches of 10 on, the noise was too weak: one run crossed and came back, the others never left. The price is visible in the last column: the noisy runs ended a little off the bottom, at −1.31 instead of −1.366, still being kicked around.

**What this does and does not show.** Noise can carry a walk over a low hump; how often depends on the size of the noise (here set by the batch size), on the learning rate and on the height of the hump. It does not choose the deeper dip on purpose: it shakes the walk, and here the deep valley was the stable place to be. For neural networks, Keskar and others, *On Large-Batch Training for Deep Learning: Generalization Gap and Sharp Minima* (2017), report that small batches tend to end in wide, flat dips and large batches in narrow, sharp ones, and that the flat ones did better on new data; they connect it to the noise of small batches. It is an observation that is still debated: Goyal and others (2017) trained an image network with batches of 8,192 images and no loss of accuracy, by scaling the learning rate with the batch and warming it up. So the noise is useful, but it is one setting among several, not magic.

### Key terms

| Term | Meaning |
|---|---|
| **Batch of examples** | The examples one step of gradient descent averages its gradient over; their number is the batch size |
| **Full-batch gradient descent** | Every step uses all the examples; smooth but expensive per step; also called batch gradient descent |
| **Stochastic gradient descent (SGD)** | Every step uses one example, in a random order; cheap and noisy. Libraries also call mini-batch training SGD |
| **Mini-batch gradient descent** | Every step uses a handful of examples (10 to a few thousand); the usual choice |
| **Epoch** | One pass through all the examples: 1,000 ÷ batch size steps for 1,000 points |
| **Shuffle** | Putting the examples in a new random order, usually before every epoch |
| **Extra loss** | The loss of a choice minus the lowest loss possible; 0 means the best choice |
| **Gradient noise** | The difference between a batch's gradient and the full gradient; it keeps the walk moving near the bottom |
| **Linear scaling rule** | Make the learning rate k times bigger when the batch is made k times bigger (Goyal and others, 2017) |
| **Convex function** | Bowl-shaped everywhere: a straight string between any two points of its curve never passes below the curve |
| **Non-convex function** | A function where some string passes below the curve; it can have several dips |
| **Local minimum** | The bottom of a dip: every small step goes up, but lower ground may exist elsewhere |
| **Global minimum** | The lowest point of a function |
| **Saddle point** | A flat point that is a bottom in some directions and a top in others, like x² − y² at (0, 0) |
| **Plateau** | A wide, almost flat region where the gradient is tiny and gradient descent crawls |

### Common mistakes

- Comparing methods by steps instead of by examples or by time. A full-batch step looks at 1,000 points, an SGD step at one: 16 full-batch steps cost 16,000 examples.
- Expecting SGD to settle. With a fixed learning rate it keeps wobbling (an extra loss of 0.27 at η = 0.1); judge it by an average over the last steps, or shrink the learning rate at the end.
- Making the batch bigger without making the learning rate bigger. A batch ten times bigger is quieter, and can take a learning rate up to about ten times bigger (part 4).
- Not shuffling data that is sorted by the answer. Sorted by y, the unshuffled run ended with an intercept of 4.05 instead of 1.93.
- Believing that time per example is the same for every batch size. In NumPy a step of 1 point cost 11 µs and a step of 1,000 points 21 µs: the fixed cost per step dominates small batches.
- Trusting one run on non-convex ground. Only 22 of 101 starts found the lowest dip of the wavy function; try several starts.
- Taking "the gradient is small" for "we are at the bottom". A walk from (1, 1e-12) stopped on the saddle of x² − y² + y⁴/2 and reported success.
- Claiming that noise always finds the best minimum. Batches of 10 never left the shallow dip; noise helps only when it is large enough compared with the hump.

### Read more

- Wikipedia, [*Stochastic gradient descent*](https://en.wikipedia.org/wiki/Stochastic_gradient_descent): the algorithm, mini-batches, and the variants that later pages build.
- Wikipedia, [*Convex function*](https://en.wikipedia.org/wiki/Convex_function) and [*Saddle point*](https://en.wikipedia.org/wiki/Saddle_point): the string test, written as a formula, and pictures of x² − y².
- Stanford CS231n notes, [*Optimization: stochastic gradient descent*](https://cs231n.github.io/optimization-1/): mini-batches and why a batch gradient is a good guess of the full one.
- Ian Goodfellow, Yoshua Bengio and Aaron Courville, *Deep Learning*, [chapter 8, *Optimization for training deep models*](https://www.deeplearningbook.org/contents/optimization.html): batch sizes, local minima, plateaus and saddle points.
- Yann Dauphin and others, [*Identifying and attacking the saddle point problem in high-dimensional non-convex optimization*](https://arxiv.org/abs/1406.2572) (2014).
- Anna Choromanska and others, [*The Loss Surfaces of Multilayer Networks*](https://arxiv.org/abs/1412.0233) (2015).
- Nitish Shirish Keskar and others, [*On Large-Batch Training for Deep Learning: Generalization Gap and Sharp Minima*](https://arxiv.org/abs/1609.04836) (2017).
- Priya Goyal and others, [*Accurate, Large Minibatch SGD: Training ImageNet in 1 Hour*](https://arxiv.org/abs/1706.02677) (2017): the linear scaling rule and warm-up.
- The paper of this phase: Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed: the data is made by the scripts, with seeds.

This is a **Lab**: you run an experiment and read what it says; nothing needs to be written. The lab is in [`labs/055-batches-noise-and-bumpy-ground/`](../../labs/055-batches-noise-and-bumpy-ground/): `minibatch.py` (the loop that fits a line with batches of any size, used by both scripts), `batches.py` (the line), `bumpy.py` (bumpy ground) and `results.md` (the numbers of this page). The loop is kept in the lab, not in `src/scratch/numbers/` (the project's library of math built by hand, which has one fixed module per iteration of this phase): it is a tool for these experiments, and the training loops that the product keeps come in 'Linear regression by gradient descent'. It reuses `gradient_descent()` and `numerical_gradient_of()` of 'Gradient descent by hand', the seeds of `spawn_generators()` from `src/scratch/numbers/randomness.py`, and `time_call()` of 'How fast is your code?'.

### 1. The data, the check, and three ways compared (3 min)

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py check
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py compare
```

The first command prints the 1,000 **points** (made with **seed** 55, the starting number of the random number generator), the best line (slope 3.0516, intercept 1.9331, loss 0.9737), the gradient at the start (−6.0688, −4.1915), the first point of the shuffle (0.9911, 4.2302) and the **step** of SGD on it, to w = 0.8385 and b = 0.8460: check it against your hand calculation of theory part 1. Then two checks: the fast way of computing the loss agrees with the plain one (to 5e-15), and our loop with a **full batch** (all 1,000 points per step) walks exactly like `gradient_descent()` (gap 0).

The second prints the two tables of theory parts 2 and 3. What to look at: in the first table, the column "after 100": SGD (one point per step) is at 0.19, the full batch has not moved. In the column "first good", 30 examples against 16,000. In the column "wobble", SGD stays near 0.3. In the clock table, the "per step" column: 1 point or 1,000 points, almost the same microseconds. Your times will differ from the page's (the server is shared), the extra losses will not: they depend only on the seeds.

### 2. A million points (2 min)

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py big
```

It makes 1,000,000 points the same way and runs batches of 100 and 1,000 for one **epoch** (one pass through all the points) and the full batch for 20 steps, with η = 0.1 and 0.5. Then it times each piece alone. Find: the mini-batches still need 17 and 16 steps; one full-batch gradient costs about 3 ms and one batch gradient about 0.01 ms; the shuffle of a million positions costs more than three full-batch gradients.

### 3. Shuffling and noise (2 min)

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py shuffle
uv run python labs/055-batches-noise-and-bumpy-ground/batches.py noise
```

The first sorts the points by x and then by y, and trains on them as given, **shuffled** once (put in one random order) and shuffled before every epoch: the table of theory part 5. Find the row "y, as given": intercept 4.045, extra loss 4.72. The 10 runs "as given" are identical, because nothing random is left in them.

The second runs SGD and batches of 10 with five learning rates: the table of theory part 4. Find the pairs with the same wobble: batch 1 at η = 0.01 and batch 10 at η = 0.1.

### 4. Bumpy ground: convex or not, many starts, the saddle (2 min)

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py convex
uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py starts
uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py saddle
```

The first does the string test (is the straight line between two points of the curve ever below it?) on 100,000 random pairs for four functions: 0% for the loss of the line, which is **convex**, between 10% and 48% for the three **non-convex** ones. The second draws the wavy function as text and walks down from 101 starts; find the lowest dip, x = −0.512, reached by 22 walks. The third walks the **saddle** (a flat point that is a bottom one way and a top the other) from 441 starts, then from points closer and closer to the ridge; find the start 1e-12, where the walk stopped on the saddle with "gradient".

### 5. Noise that helps (1 min)

```bash
uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py escape
```

It takes about 10 seconds: 600 runs of 2,000 steps. It prints the shallow dip, the hump and the deep valley of t⁴ − 3t² + 2t, the 1,000 tilts (their mean is 0 up to rounding, 2.5e-17), and the table of theory part 9. Find where the escapes stop: 100 of 100 with batches of 2, 68 with batches of 5, 0 with batches of 10. Check the square-root rule in the second column: 5.967 ÷ √5 = 2.67, measured 2.646.

### What you built

- A mini-batch training loop for a line, with three orders of the data, that writes down every step and the clock: [`labs/055-batches-noise-and-bumpy-ground/minibatch.py`](../../labs/055-batches-noise-and-bumpy-ground/minibatch.py)
- The experiments of the line (three ways, a million points, shuffling, noise): [`labs/055-batches-noise-and-bumpy-ground/batches.py`](../../labs/055-batches-noise-and-bumpy-ground/batches.py)
- The experiments on bumpy ground (string test, many starts, saddle, escape): [`labs/055-batches-noise-and-bumpy-ground/bumpy.py`](../../labs/055-batches-noise-and-bumpy-ground/bumpy.py)
- Every number of this page, with the medians of the times over seven runs: [`labs/055-batches-noise-and-bumpy-ground/results.md`](../../labs/055-batches-noise-and-bumpy-ground/results.md)
- An answer for Tomás: a handful of examples per step reached a good line with 10 to 500 times fewer examples than the full batch, and won on the clock as soon as a full step was expensive (a million points: 27 ms against 59 ms at the same learning rate); the price is a wobble near the bottom, which a smaller learning rate or a bigger batch shrinks. On bumpy ground the start decides the end (22 of 101 starts found the lowest dip), and the noise of small batches climbed out of a shallow dip in 100 of 100 runs where the full batch stayed stuck.

## Quiz after

These questions are about what you ran and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **batch** is the set of examples one step of gradient descent averages its gradient over; **SGD** (stochastic gradient descent) uses one example per step, the **full batch** all of them, a **mini-batch** a handful; an **epoch** is one pass through all the examples; the **extra loss** is the loss minus the lowest loss possible.

**1.** With 1,000 points and batches of 50, how many steps make one epoch?

- A. 1
- B. 5
- C. 20
- D. 50,000

**Your answer:**

**2.** With η = 0.1, SGD reached a good line (extra loss at most 0.01) after only 30 examples, but over its last epoch its extra loss averaged 0.29. Why does it not stay good?

- A. The learning rate of 0.1 makes every walk diverge
- B. SGD uses fewer examples, so it learns a different best line
- C. A bug: the loop forgets to shuffle
- D. Each step follows the gradient of one point, which is not zero even on the best line, so the walk keeps being kicked around the bottom

**Your answer:**

**3.** In NumPy on our processor, a step with 1 point took about 11 µs and a step with 1,000 points about 21 µs. What follows?

- A. Big batches are always slower, so SGD is the fastest way to train
- B. The arithmetic of 1,000 points takes 21 µs, so the arithmetic is what costs
- C. Most of a small step's time is the fixed cost of Python and of calling NumPy; per example, the batch of 1,000 was about 500 times cheaper
- D. The times are noise: a step's cost cannot be measured

**Your answer:**

**4.** SGD with η = 0.01 wobbled about as much as batches of 10 with η = 0.1 (extra loss 0.019 and 0.021). What does that show?

- A. The batch size has no effect on the noise
- B. The noise depends on the learning rate and the batch size together: ten times the batch, ten times the learning rate, about the same wobble
- C. A learning rate of 0.1 is always best
- D. Batches of 10 and of 1 are the same algorithm

**Your answer:**

**5.** 1,000 tilts with a spread of 5.967; the average tilt of a batch of 10 had a spread of 1.885. Why about 3 times smaller, and not 10 times?

- A. The spread of an average shrinks with the square root of the number of things averaged: 5.967 ÷ √10 = 1.887
- B. Because the tilts add up to zero
- C. Because batches of 10 contain the same examples twice
- D. The measurement was wrong: it should be 0.597

**Your answer:**

**6.** The points sorted by y and fed in that order (never shuffled) gave a line with intercept 4.05 instead of 1.93. What happened?

- A. Every epoch ended with the points of highest y, so the last steps pulled the line up towards them; shuffling mixes them in
- B. The learning rate was too small to reach the bottom
- C. Sorting changed the values of the points
- D. Without shuffling, the loop skips half the points

**Your answer:**

**7.** The string test (is the straight line between two points of a curve ever below the curve?) failed in 0.00% of 100,000 pairs for the loss of the line, and in 32.38% for x²/10 + sin(3x). What does that tell you?

- A. The loss of the line has several dips, but they are hard to find
- B. The wavy function is convex in most places, so it has one bottom
- C. Both functions have the same number of minima
- D. The loss of the line is convex: every local minimum is the global one, so the start does not matter; the wavy function is not, and has several dips

**Your answer:**

**8.** On x²/10 + sin(3x), 101 walks from starts between −5 and 5 ended in six different dips, and only 22 in the lowest. What is the practical lesson?

- A. Use a larger learning rate, and every walk finds the lowest dip
- B. Gradient descent is broken on wavy functions
- C. On non-convex ground the start decides the end: try several starting points and keep the best
- D. The lowest dip is always the one in the middle

**Your answer:**

**9.** On x² − y² + y⁴/2, the walk from (1, 1e-12) stopped after 66 steps at (0, 0), reporting "the gradient is small enough". Why is that a trap?

- A. (0, 0) is the lowest point of the function
- B. (0, 0) is a saddle: flat, but a top along y. The rule "is the ground flat?" cannot tell a saddle from a bottom, and the walk started too close to the ridge to roll off in time
- C. The learning rate was too big, so the walk jumped onto the saddle
- D. The function has no saddle; the loop has a bug

**Your answer:**

**10.** On t⁴ − 3t² + 2t from t = 2, the full batch stayed in the shallow dip in 100 of 100 runs, batches of 1 and 2 reached the deep valley in 100 of 100, batches of 10 in 0 of 100. What is the honest conclusion?

- A. The noise of small batches can carry a walk over a low hump, but only when it is large enough compared with the hump; it shakes the walk, it does not aim for the deepest dip
- B. Small batches always find the global minimum
- C. Batches of 10 are broken
- D. The full batch is wrong for every problem

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Gradient descent:** repeating the step "weights = weights − learning rate × gradient", where the gradient is the list of slopes of the loss.
- **Batch:** the examples one step averages its gradient over; an **epoch** is one pass through all the examples.
- **SGD:** stochastic gradient descent, one example (or, in libraries, one small batch) per step, in a random order.
- **Convex:** bowl-shaped, with no dips to get stuck in.

### Machine learning

**1. Compare batch, stochastic and mini-batch gradient descent.**

*Think of what each step looks at, the cost of a step, the examples to a good answer, the wobble near the bottom, and the hardware.*

**2. What is the difference between convex and non-convex problems, and why does it matter for training?**

*Think of the string test, local and global minima, which models have convex losses, and what to do when the loss is not convex.*

**3. Why shuffle the training data every epoch?**

*Think of data sorted by date or by the answer, the intercept of 4.05, and independent noise between epochs.*

**4. What is a saddle point, and what is known about saddle points and local minima in neural networks?**

*Think of x² − y², a flat point that is not a bottom, the walk that stopped there, and the papers of 2014 and 2015.*

**5. How do the batch size and the learning rate interact?**

*Think of the noise of an average, the square root, the pairs with the same wobble, and the linear scaling rule.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration one question:

| Bank | Question | Where the answer is |
|---|---|---|
| ML 154 | Convex against non-convex problems: what is the difference, and what does it change? | Theory parts 6 to 9, and the model answer to interview question 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 055 | [Batches, noise and bumpy ground](phase-05-numbers-and-gradients/055-batches-noise-and-bumpy-ground.md) | Lab | 7/10 | 9/10 | 2027-02-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 5 of the practice (put the next free number in the first column). Two rows, each with what it was compared with:

```
| N | 055 · Batches, noise and bumpy ground | A line fitted to 1,000 points with η = 0.1: examples and time to the first good line (extra loss ≤ 0.01) | batches of 50: 800 examples, 0.232 ms | full batch: 16,000 examples, 0.337 ms; SGD (batch 1): 30 examples, 0.374 ms, then wobbles at 0.29 extra loss | `uv run python labs/055-batches-noise-and-bumpy-ground/batches.py compare` |
| N | 055 · Batches, noise and bumpy ground | Escaping a shallow dip of t⁴ − 3t² + 2t with the noise of small batches, 100 runs, η = 0.03, 2,000 steps | batches of 1 or 2: 100 of 100 reach the deep valley | full batch: 0 of 100; batches of 10: 0 of 100 | `uv run python labs/055-batches-noise-and-bumpy-ground/bumpy.py escape` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 055: batches, noise and bumpy ground"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Gradient descent by hand', theory part 1. The misses are 10 − 12 = −2 and 16 − 12 = 4, their squares 4 and 16, and the average (4 + 16) ÷ 2 = 10. This page uses the same loss for a line: the miss of a point is w × x + b − y.
*Why not the others:* A: 1 is the average miss, (−2 + 4) ÷ 2, without squares. B: 3 is the average size of the misses, (2 + 4) ÷ 2, without squares. C: 6 is the gap between the two fees.

**2. D.** Taught in 'Gradient descent by hand', theory part 4 and its common mistakes. At η = 1 each step multiplies the distance to the bottom by 1 − 2η = −1: the walk jumps between 0 and 6 for ever. Running out of steps means the loop gave up, not that it arrived. On this page, the saddle shows the opposite trap: a walk that stops with "gradient small" on a point that is not a bottom.
*Why not the others:* A: finishing the allowed steps is not converging; the loss never fell. B: the bowl has one lowest point, 3; 0 and 6 are where the walk bounced. C: a walk with η = 0.5 reached the bottom in 1 step with the same tolerance.

**3. C.** Taught in 'Gradient descent by hand', theory part 4. The slope of a × (x − m)² is 2a × (x − m), so one step multiplies the distance to the bottom by 1 − 2aη. That factor drops below −1, and the walk diverges, when η is above 1 ÷ a. On this page the steepness also decides how big a learning rate the full batch can take: our line's bowl allowed η = 0.5 to land in 2 steps.
*Why not the others:* A: a grows with the steepness, but a steeper bowl needs a smaller rate, not a larger one. B: 2 × a grows with the steepness too, for the same reason. D: 1 ÷ (2a) is where the walk starts to zig-zag, not where it diverges.

**4. A.** Taught in 'Slopes: the derivative', theory part 4. float32 keeps about 7 digits, so 2 + 0.00000001 is stored as exactly 2, f(x + h) − f(x) is 0, and the slope comes out 0; even its best step had an error 400,000 times larger than float64's. This page's scripts work in float64 throughout.
*Why not the others:* B: float32 holds negative numbers. C: float32 is often faster, not slower; speed is not the reason. D: dividing works; the problem is the digits lost before the division.

**5. C.** Taught in 'Slopes: the derivative', theory part 5. A gradient lists one slope per input; together the slopes form an arrow that points where the output grows fastest. This page averages it over batches: the gradient of 50 random points points almost the same way as the gradient of all 1,000.
*Why not the others:* A: the largest value is a maximum, not a slope. B: an average of the inputs says nothing about how the output changes. D: a difference without dividing by the nudge is not a slope.

**6. D.** Taught in 'Matrices: tables that transform', theory part 6. Each row of I has a single 1, so row i picks out the i-th number of v: I v = v, as 1 × 7 = 7.
*Why not the others:* A: zeros come from the zero matrix, not the identity. B: reversing needs the 1s on the other diagonal. C: one number would need a row of 1s, a 1 × n matrix.

**7. C.** Taught in 'Vectors: lists of numbers with a direction', theory parts 5 and 6. The dot product is 2 × 5 + 0 × 0 = 10, the lengths 2 and 5, so 10 ÷ (2 × 5) = 1: the same direction, at an angle of 0 degrees. Cosine ignores length, only direction counts.
*Why not the others:* A: −1 is for opposite directions, such as (2, 0) and (−5, 0). B: 0 is for a right angle, such as (2, 0) and (0, 5). D: 10 is the dot product before dividing by the lengths.

**8. A.** Taught in 'How fast is your code?'. Linear time: 100 times the items, 100 times the time, 2 ms × 100 = 200 ms. On this page, one epoch of SGD is linear in the number of points too: 1,000 steps for 1,000 points.
*Why not the others:* B: 2 s would be 1,000 times the time, more than linear. C: 20 s is 10,000 times, the growth of a quadratic method (100² = 10,000). D: 2,000 s has no such reason.

**9. B.** Taught in 'The first model, end to end', theory part 6. With 7.53% of the training orders late, the model gives most orders a small probability; only 3 exam orders passed 0.5. The probability was still useful for ranking: the riskiest 5% held 76 late orders. This page does not use thresholds, but its "extra loss at most 0.01" is a threshold of the same kind: a line we decide to call good.
*Why not the others:* A: the solver needed only 9 of its 100 allowed rounds. C: the threshold is about the probability, not the weight. D: the exam held 672 late orders.

**10. B.** Taught in 'Drill: running totals', theory part 1. The sum of positions i to j − 1 is P[j] − P[i]; positions 1 to 3 are P[4] − P[1] = 14 − 2 = 12. (The list was [2, 5, 1, 6]: 5 + 1 + 6 = 12.) This page counts examples looked at the same way, as a running total over the steps.
*Why not the others:* A: 6 is only the last number, P[4] − P[3]. C: 14 is the sum of the whole list, P[4]. D: 22 adds two prefix sums instead of subtracting them.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** An epoch is one pass through all the points: 1,000 ÷ 50 = 20 steps. That is why batches of 50 had taken 20 steps, and reached an extra loss of 0.0044, after 1,000 examples, while the full batch had taken 1.
*Why not the others:* A: 1 step per epoch is the full batch. B: 5 has no reason. D: 50,000 multiplies instead of dividing.

**2. D.** At the best line the misses of all points cancel and the full gradient is zero, but one point's gradient is not: the point (0.9911, 4.2302) alone would move b by 0.145 with η = 0.1. Every step is such a kick, so SGD hovers around the bottom; a smaller η (0.001: wobble 0.0008) or a bigger batch shrinks the kicks.
*Why not the others:* A: SGD did not diverge; it got close in 30 examples and stayed near. B: all the batch sizes walk towards the same best line; SGD wobbles around it. C: the loop shuffles every epoch; sorting would make it worse, not cause the wobble.

**3. C.** The per-step time barely depends on the batch: Python and the NumPy call cost about 10 µs whatever the size, and adding 1,000 products takes little more. Per example: 11.07 µs for batch 1, 0.021 µs for batch 1,000, about 500 times less. Graphics cards have the same shape of cost, which is why training uses mini-batches.
*Why not the others:* A: per example, big batches were far cheaper; SGD wins on examples, not on time per example. B: if arithmetic dominated, 1,000 points would cost 1,000 times one point, not twice. D: medians over seven runs gave the same picture; only the exact values move.

**4. B.** The size of the kicks grows with η and shrinks with the batch size, roughly as η ÷ batch size: η 0.01 with batch 1 and η 0.1 with batch 10 both give 0.01, and both wobble about 0.02. The same at the next level: η 0.001 with batch 1 and η 0.01 with batch 10, 0.0008 both. Large training runs use this as the linear scaling rule.
*Why not the others:* A: at the same η = 0.1, batches of 10 wobbled 13 times less than SGD (0.021 against 0.267). C: η = 0.1 gave SGD the biggest wobble. D: they differ in how many examples each step averages.

**5. A.** A batch's tilt is an average of 10 tilts, and the spread of an average shrinks with √B: 5.967 ÷ 3.162 = 1.887, measured 1.885. So ten times the batch gives only about three times less noise, while the arithmetic can grow ten times.
*Why not the others:* B: the tilts adding to zero makes the average of all 1,000 exactly zero; it does not set the spread of a batch of 10. C: within an epoch each example is used once. D: 0.597 would be a ÷ 10 rule, which the measurement contradicts.

**6. A.** Sorted by y, each epoch walks from the lowest y to the highest, and the last steps of each epoch all see the highest points: the line ends pulled up, intercept 4.05, extra loss 4.72. Shuffled, every part of an epoch sees a mix; the intercept came out 1.88. Sorted by x, the order hardly mattered, because every part of the data agrees with the same line.
*Why not the others:* B: the same learning rate worked well once the points were shuffled. C: sorting reorders the points; it does not change them. D: the loop uses every point once per epoch in any order.

**7. D.** A string that never passes below the curve, for every pair, is the test of a convex function, and on a convex function every local minimum is global: any start leads to the lowest loss. The mean squared error of a line is convex for any data. The wavy function failed the test in a third of the pairs and has six dips.
*Why not the others:* A: 0% means no dips at all. B: one failed pair is enough to make a function non-convex. C: the line's loss has one bottom, the wavy function six.

**8. C.** Gradient descent only feels the ground under its feet; it rolls into the nearest dip and stops there, because the gradient is zero at every dip's bottom. Starting from several points and keeping the best is the simple, honest remedy; how to start a network well is 'Where to start: initialization'.
*Why not the others:* A: a larger rate changes the path, but cannot make a local method see the whole function; too large and it diverges. B: every walk converged correctly to a dip; that is what gradient descent does. D: the lowest dip here is at −0.512, and nothing makes the middle special.

**9. B.** At (0, 0) the gradient (2x, −2y + 2y³) is zero, so the rule "stop when the gradient is at most 1e-6" fires, but the ground goes down along y. Starting at y = 1e-12, y grew by 20% per step but was still tiny when x reached 0, so the whole gradient fell below the tolerance. From 1e-9 the walk escaped after 143 steps, 91 of them near the saddle.
*Why not the others:* A: the valleys at (0, ±1) are lower, at −0.5. C: η = 0.1 is gentle here; the walk crept onto the saddle along the ridge. D: (0, 0) is a saddle by construction: up along x, down along y.

**10. A.** The batch's average tilt had a spread of 5.9 for batch 1 and 1.9 for batch 10; the hump was 0.348 high. With enough noise every run crossed within about 100 steps; with too little, none stayed out. The noisy runs also ended off the bottom (t = −1.31 instead of −1.366): noise costs precision.
*Why not the others:* B: batches of 10 never left the shallow dip, and noise does not aim for the deepest point. C: batches of 10 worked exactly as designed; their noise was smaller than the hump needed. D: on the line, the full batch with η = 0.5 reached the best line in 2 steps.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare batch, stochastic and mini-batch gradient descent.

- **Batch (full-batch) gradient descent** averages the gradient over all examples at every step. The steps are smooth and exact, and near the bottom the walk settles. But a step costs a whole pass over the data: on 1,000 points it needed 16,000 examples to reach a good line at η = 0.1, and with a million points one step cost 3.3 ms. It needs the whole dataset at hand for every step.
- **Stochastic gradient descent (SGD)** uses one example per step. Each step is cheap and the walk gets close very fast (30 examples on our line), because examples repeat each other. But the gradient of one example is noisy: the walk never settles (extra loss about 0.27 at η = 0.1) unless the learning rate shrinks. And on real hardware a step of one example wastes the machine: in NumPy a step of 1 point cost 11 µs and a step of 1,000 points 21 µs.
- **Mini-batch gradient descent** uses a handful (32 to a few thousand): most of the speed per example of SGD, less noise (the noise of an average shrinks with √B), and it fills the hardware, especially graphics cards. On our line batches of 50 reached a good line fastest on the clock. It is the default, and frameworks call it SGD.
- Choices that go with it: shuffle every epoch; scale the learning rate with the batch size (**linear scaling rule**, with **warm-up**); shrink the learning rate near the end (**schedules**); the batch is also limited by memory.

#### 2. What is the difference between convex and non-convex problems, and why does it matter for training?

- A function is **convex** if the straight line between any two points of its graph never goes below the graph; a **convex problem** minimizes such a function (over a convex set of allowed values). Then every **local minimum** is a **global minimum**: gradient descent with a suitable learning rate reaches the best value from any start, and the answer does not depend on the initialization. If the function is **strictly convex** (the string always stays strictly above the curve between its ends), the minimum is unique.
- Convex examples: linear regression with the mean squared error (our line: the string test failed in 0.00% of 100,000 pairs), logistic regression with log loss, linear **support vector machines** (a classic model that separates two classes with a straight boundary), and these with **L2 penalties** (a small extra cost on large weights). Non-convex: neural networks, k-means (grouping points around centres), **matrix factorization** (splitting a big table into two smaller ones, as recommenders do), mixture models (data described as a blend of several bell curves).
- Non-convex losses can have many local minima (6 dips on x²/10 + sin(3x); only 22 of 101 starts found the lowest), **saddle points** and **plateaus**. Consequences: results depend on the initialization and the seed; restarts, good initialization, momentum and the noise of mini-batches help; there is no guarantee of the global optimum, and in practice none is needed: for large networks, research suggests that most local minima are about as good as each other, and that saddle points and plateaus are the bigger problem (Dauphin and others, 2014; Choromanska and others, 2015).
- Convexity also makes guarantees and fast exact methods possible (for linear regression even a formula, 'Linear regression in one formula'), and makes the result reproducible.

#### 3. Why shuffle the training data every epoch?

- Data is often stored in an order that is related to the answer or to time: by date, by customer, by label. Without shuffling, the steps at the end of each epoch all see the same kind of examples, and the model drifts towards them. On our line sorted by y, the unshuffled run ended with intercept 4.05 instead of 1.93; shuffled, 1.88.
- Each epoch's new order makes the noise of the steps independent between epochs, so the wobbles do not repeat in a pattern, and the batch gradients are fair samples of the full gradient.
- Sometimes order hardly matters (sorted by x, our line was fine), but you rarely know in advance, so shuffle by default. Exceptions on purpose: time series validation keeps time order in the split ('Look before you model'), but the training batches are still shuffled inside the training period.
- Shuffling costs something with big data (a million positions: 14 ms here), which is why data loaders shuffle in blocks or through a buffer.

#### 4. What is a saddle point, and what is known about saddle points and local minima in neural networks?

- A **saddle point** is a point where the gradient is zero but which is a minimum along some directions and a maximum along others: x² − y² at (0, 0) rises along x and falls along y. Gradient descent slows down near it, because the gradient is tiny, and can even stop on it: our walk from (1, 1e-12) stopped at (0, 0) and reported success.
- In high dimensions, a flat point is a minimum only if the loss curves up in every direction; with millions of directions, some direction usually curves down, so saddle points are much more common than local minima. **Dauphin and others (2014)** argued, from statistical physics, random matrix theory and experiments, that saddle points surrounded by plateaus, not bad local minima, are the main difficulty, and proposed a **saddle-free Newton method** (a method that also uses how the slope bends, to step away from saddles). **Choromanska and others (2015)** found, in a simplified model, that for large networks local minima concentrate in a band of low loss.
- In practice: noise from mini-batches, momentum and adaptive methods help to leave saddles and plateaus; a loss curve that stays flat for a while and then drops is often a plateau, not convergence.

#### 5. How do the batch size and the learning rate interact?

- A batch gradient is an average, so its noise shrinks like 1 ÷ √B: on our tilts, 5.97 for one example, 1.89 for batches of 10 (5.97 ÷ √10 = 1.89). The size of the random kicks per step grows with η; so the wobble near the bottom depends roughly on η ÷ B. On our line, batch 1 at η = 0.01 and batch 10 at η = 0.1 wobbled the same (0.019 and 0.021).
- Hence the **linear scaling rule** (Goyal and others, 2017): multiply the batch by k, multiply the learning rate by k, with a **warm-up** (a few epochs that start from a small learning rate and raise it); they trained an image network with batches of 8,192 without losing accuracy. It breaks down for very large batches, where the steepest direction limits the rate ('Gradient descent by hand').
- Bigger batches use the hardware better per example but give fewer steps per epoch and less noise; Keskar and others (2017) reported that very large batches tend to end in sharp minima that **generalize** worse (do worse on new data than on the training data). Practical recipe: pick the largest batch that fits the hardware and still trains well, scale the learning rate with it, use a schedule, and check the **validation** score (the score on examples kept aside from training).

---

<!-- nav:start -->
**Previous:** [054 · Gradient descent by hand](054-gradient-descent-by-hand.md) · **Next:** [056 · Randomness you can repeat](056-randomness-you-can-repeat.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 37 iterations)
<!-- nav:end -->
