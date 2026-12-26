# 054 · Gradient descent by hand

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** find the lowest point of a bowl-shaped function by taking small steps downhill, and write that loop yourself. Walk a bowl of one number with eleven step sizes and see each of the four things that can happen: the walk creeps, lands in one step, zig-zags or flies out of the bowl. Then walk a bowl of two numbers that is much steeper one way than the other, where no single step size suits both directions. Finally, use the loop on a real question from the shop: the one delivery fee that fits ten real orders best.

**You will learn:** what a loss function is, with the mean squared error worked out by hand; the one rule of gradient descent, new point = old point − learning rate × gradient, read out loud and run by hand for three steps; when to stop (the gradient is small enough, the loss stopped changing, the steps ran out, or the walk is flying away) and how the second rule can stop too early; what the learning rate does, with the steps we measured for eleven rates and the school algebra that predicts every one of them; why a stretched bowl forces a small learning rate and makes the flat direction crawl, which is the reason models want their inputs on similar scales; and why the best single fee for Sam's ten orders is their average.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **NumPy array:** NumPy's fast list (or table) of numbers. `np.array([1.0, 2.0])` is a list of two numbers; `w - 0.5 * g` works position by position ('Vectors: lists of numbers with a direction').
- **Function, slope, derivative:** a function turns an input into an output, such as f(x) = x²; its slope at a point says how much the output changes per unit of change of the input; that slope, measured with a tiny nudge, is the derivative ('Slopes: the derivative').
- **Gradient:** the list of slopes of a function of several inputs, one per input. It points in the direction where the output grows fastest: uphill ('Slopes: the derivative').
- **Loss:** one number that says how wrong a model is; training makes it smaller ('How a language model works').

> **From Sam, finance:** Our best-selling product, a piece of home decor, has been sold 527 times, and the buyers paid many different delivery fees. I want to show one flat fee on its page, the one that is closest to what buyers really paid. The data team says they will "let the computer learn it by gradient descent", the same way every model at Orbit learns. Before I trust that phrase, show me the walk step by step on ten real orders, and show me what goes wrong when someone picks the step size badly.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps in the loop, then walk bowls with many step sizes and find Sam's fee | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: five to slopes and gradients ('Slopes: the derivative'), which this page walks down; one to arrays ('Vectors: lists of numbers with a direction') and one to matrices that stretch ('Matrices: tables that transform'); two to the first model ('The first model, end to end'), whose training is a walk downhill too; and one to number formats ('Setup and first LLM call'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 054` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **function** turns an input into an output; a **slope** is how much the output changes per unit of change of the input; a **gradient** is the list of slopes of a function of several inputs, one per input; a **NumPy array** is NumPy's fast list of numbers.

**1.** *(review: 'Slopes: the derivative')* The **central difference** measures a slope by nudging the input up and down by a step h: (f(x + h) − f(x − h)) ÷ (2 × h). For f(x) = x² at x = 3 with h = 0.1, f(3.1) = 9.61 and f(2.9) = 8.41. What does it give?

- A. 6.0
- B. 6.1
- C. 9.0
- D. 12.0

**Your answer:**

**2.** *(review: 'Slopes: the derivative')* What is the gradient of f(x, y) = 3x + y² at the point (2, 5)? (A **partial derivative** is the slope along one input with the other held still; the gradient lists them, x first.)

- A. (2, 5)
- B. (3, 10)
- C. (6, 25)
- D. (10, 3)

**Your answer:**

**3.** *(review: 'Slopes: the derivative')* At the point (1, 2), the gradient of f(x, y) = x² + 3xy is (8, 3). You want to take a tiny step that makes f **smaller** as fast as possible. Which way do you step?

- A. Along the gradient, towards (8, 3)
- B. Along the x axis, because 8 is the larger slope
- C. Opposite to the gradient, towards (−8, −3)
- D. Any direction works equally well, as long as the step has length 1

**Your answer:**

**4.** *(review: 'Slopes: the derivative')* A chain: first u = 2x + 1, then y = u². What is the slope of y with respect to x at x = 1? (The **chain rule** multiplies the slopes of the links, each taken at the value that reaches its link.)

- A. 12
- B. 9
- C. 6
- D. 2

**Your answer:**

**5.** *(review: 'Slopes: the derivative')* `numerical_gradient()` measures a gradient by nudging every input up and down in turn. How many times does it call the function, for a function of 1,000 inputs?

- A. 2
- B. 1,000
- C. 2,000
- D. 1,000,000

**Your answer:**

**6.** *(review: 'Vectors: lists of numbers with a direction')* `w = np.array([1.0, 2.0])` and `g = np.array([4.0, -2.0])`. What is `w - 0.5 * g`?

- A. `[3., 1.]`
- B. `[-3., 4.]`
- C. `0.0`
- D. `[-1., 3.]`

**Your answer:**

**7.** *(review: 'Matrices: tables that transform')* The matrix S = [[3, 0], [0, 1]] (a table of numbers with rows (3, 0) and (0, 1)) multiplies the vector (1, 2). What comes out?

- A. (1, 6)
- B. (3, 6)
- C. (3, 2)
- D. (4, 3)

**Your answer:**

**8.** *(review: 'The first model, end to end')* The first model's pipeline (a chain of steps trained and used as one) puts every input column on one scale with `StandardScaler` before the logistic regression (the model that multiplies each input by a learned weight and adds up). Distances run into the thousands of kilometres, weights are a few kilograms. Why scale?

- A. A model that adds up "weight times input" works best, and learns fastest, when the columns are numbers of similar size
- B. To make the model file smaller on disk
- C. To turn kilometres into miles, which the library expects
- D. Because a logistic regression cannot read numbers bigger than 100

**Your answer:**

**9.** *(review: 'The first model, end to end')* The logistic regression ran with scikit-learn's default `max_iter=100`, and "ours needed 9". What does `max_iter` set?

- A. How many examples the model learns from
- B. The largest number of input columns
- C. How many models are trained, of which the best is kept
- D. The most rounds of improving the weights that the solver (the method that finds the weights) may take

**Your answer:**

**10.** *(review: 'Setup and first LLM call')* The biggest number fp16 (a 2-byte number format) can hold is 65,504. What happens to a result that is bigger?

- A. It is rounded down to 65,504, and the calculation goes on correctly
- B. It **overflows**: it turns into "infinity", and the calculation breaks
- C. The graphics card switches to fp32 for that number on its own
- D. Python stops with an error message that names the number

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a loss function is, the one rule of gradient descent, when to stop, what the learning rate does in one direction and in two, and the answer to Sam. Every new word is explained the first time it appears. Every number comes from the script of the practice, run on this server: `uv run python labs/054-gradient-descent-by-hand/descent.py`.

### 1. A loss function: one number for "how bad is this choice?"

Sam wants one fee, call it **c**, to show for the best-selling product. Here are the delivery fees (Olist's `freight_value`, in Brazilian reais) that the first ten buyers of that product really paid, read once from the shop's database (the query is in practice step 4):

> 13.08, 20.02, 20.02, 13.08, 13.08, 13.08, 13.08, 13.08, 24.98, 13.08

The seven buyers in the state of São Paulo paid 13.08; three buyers in other states (Minas Gerais, Rio Grande do Sul and Pernambuco) paid 20.02, 20.02 and 24.98. Which single c is "closest to what buyers paid"? To let a computer answer, we first need one number that says how bad a choice of c is. A function that gives such a number is a **loss function**, and its output is the **loss**: lower is better, like the strokes in golf.

The loss we use is the **mean squared error**: for each buyer, take the miss (the fee paid minus c), square it, and average the squares:

> L(c) = ((f₁ − c)² + (f₂ − c)² + … + (fₙ − c)²) ÷ n

Read it as "the loss of c is the sum of the squared misses, divided by the number of orders". f₁ is the first fee, fₙ the last, n the number of fees. **Worked example** with two fees, 10 and 14, and the guess c = 11: the misses are −1 and 3, their squares 1 and 9, so L(11) = (1 + 9) ÷ 2 = **5**. Why square? A square is never negative, so a miss below c and a miss above c both count as bad instead of cancelling out, and a big miss counts much more than a small one (a miss of 3 costs 9, a miss of 1 costs 1).

For the ten real fees, some values of the loss:

| c (reais) | 0 | 5 | 10 | 13.08 | 15.658 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|---|---|
| L(c) | 262.32 | 130.74 | 49.16 | 23.79 | **17.15** | 36.00 | 104.42 | 222.84 |

Read the row: the loss falls, reaches its lowest value near c = 15.66, and rises again. Drawn as a curve, it is a **bowl**. Finding the best fee means finding the bottom of the bowl. With one number we could try every c, but a model has thousands or billions of numbers, and trying every combination is impossible. We need a way to find the bottom by walking.

### 2. The one rule: step against the gradient

Imagine standing on a hillside in thick fog, wanting to reach the valley floor. You cannot see the valley. But you can feel which way the ground slopes under your feet. So you take a step downhill, feel again, take another step, and so on. That is **gradient descent**: an algorithm (a fixed list of steps a computer follows) that finds a low point of a function by repeating small steps downhill.

The slope under your feet is the gradient, which 'Slopes: the derivative' taught to measure: it points **uphill**. So the step goes the opposite way:

> new x = x − η × gradient at x

Read it as "the new point is the old point minus eta times the gradient there". **η** (the Greek letter "eta") is the **learning rate**: a number you choose, such as 0.1, that says how far to move for each unit of slope. One such move is a **step**. The minus sign is the whole trick: where the slope is negative (the ground falls to the right), minus a negative number moves right, downhill; where it is positive, the step moves left, downhill again.

**Worked example.** The bowl f(x) = (x − 3)², read "x minus 3, squared". Its lowest point is at x = 3, where f = 0. Its slope is 2 × (x − 3): work out the central difference of 'Slopes: the derivative', ((x + h − 3)² − (x − h − 3)²) ÷ 2h, and everything except 2 × (x − 3) cancels, for any step h. Start at x = 0 with η = 0.1:

| Step | x | Loss (x − 3)² | Slope 2(x − 3) | Move = −0.1 × slope |
|---|---|---|---|---|
| 0 | 0.000 | 9.0000 | −6.000 | +0.600 |
| 1 | 0.600 | 5.7600 | −4.800 | +0.480 |
| 2 | 1.080 | 3.6864 | −3.840 | +0.384 |
| 3 | 1.464 | 2.3593 | −3.072 | +0.307 |

Check the first row by hand: the slope at 0 is 2 × (0 − 3) = −6, the move is −0.1 × (−6) = +0.6, and the new x is 0 + 0.6 = 0.6. Notice that **the moves shrink by themselves**: 0.6, 0.48, 0.384. Near the bottom the ground is flatter, the slope is smaller, and so is the step, even though η stays 0.1. After 70 steps the walk is at 2.9999995.

The same rule works for any number of inputs: x becomes a vector (or a table of weights), the gradient is a vector of the same shape, and `x - lr * gradient` subtracts position by position. That one line is how the linear models and every neural network of this course learn.

### 3. When to stop

The walk never lands exactly on 3; it only gets closer and closer. So the loop needs a **stopping rule**. Ours has four, checked at every step:

1. **The gradient is small enough.** When the length of the gradient (√ of the sum of its squares) is at most a **tolerance**, a small number that counts as "zero for our purposes", here 1e-6 (0.000001, written the Python way), the ground is flat: we are at the bottom.
2. **The loss stopped changing.** When one step changed the loss by at most a tolerance. This rule is off unless you ask for it.
3. **The walk is flying away.** When the loss is no longer a number, or grows above a million times the starting loss, we stop and call it divergence (part 4).
4. **The steps ran out.** A maximum number of steps, here 10,000, so that a bad walk cannot run for ever.

A walk that settles at the bottom, with steps and gradient shrinking towards zero, **converges**. A walk whose loss grows without end **diverges**.

**The "loss stopped changing" rule can stop too early.** We walked the bowl from 0 with each rule alone:

| Learning rate η | Rule | Steps | Last x | Distance to 3 |
|---|---|---|---|---|
| 0.001 | gradient ≤ 1e-6 | 7,796 | 2.9999995 | 0.0000005 |
| 0.001 | loss changed by ≤ 1e-6 | **2,621** | **2.9842141** | **0.0158** |
| 0.01 | gradient ≤ 1e-6 | 773 | 2.9999995 | 0.0000005 |
| 0.01 | loss changed by ≤ 1e-6 | 318 | 2.9951358 | 0.0049 |
| 0.1 | gradient ≤ 1e-6 | 70 | 2.9999995 | 0.0000005 |
| 0.1 | loss changed by ≤ 1e-6 | 35 | 2.9987831 | 0.0012 |

With a tiny learning rate, every step is tiny, so the loss changes very little per step even far from the bottom: the rule mistakes "walking slowly" for "arrived", and stopped 0.016 short. The gradient rule asks about the ground itself, whatever the step size. Libraries use both kinds. In scikit-learn (a well-known Python library of ready-made models), the setting is called `tol` in both cases: for `SGDClassifier` it means "stop when the loss has not improved by `tol` for a few rounds", the second kind. Knowing which rule your library uses tells you what "converged" really means.

### 4. The learning rate: too small, just right, too big

We walked the same bowl, (x − 3)² from x = 0, with eleven learning rates. "Reversals" counts the steps that moved the other way from the step before: a walk that jumps over the bottom on every step reverses every time.

| Learning rate η | Steps | Why it stopped | Last x | Reversals | Shrink factor 1 − 2η |
|---|---|---|---|---|---|
| 0.001 | **7,796** | gradient small | 2.9999995 | 0 | +1.00 (0.998) |
| 0.01 | 773 | gradient small | 2.9999995 | 0 | +0.98 |
| 0.1 | 70 | gradient small | 2.9999995 | 0 | +0.80 |
| 0.3 | 18 | gradient small | 2.9999998 | 0 | +0.40 |
| 0.5 | **1** | gradient small | 3.0000000 | 0 | 0.00 |
| 0.7 | 18 | gradient small | 2.9999998 | 17 | −0.40 |
| 0.9 | 70 | gradient small | 2.9999995 | 69 | −0.80 |
| 0.99 | 773 | gradient small | 3.0000005 | 772 | −0.98 |
| 1.0 | 10,000 | steps ran out | 0.0000000 | 9,999 | −1.00 |
| 1.01 | 352 | **diverged** | −3191.34 | 351 | −1.02 |
| 1.1 | 39 | **diverged** | 3677.43 | 38 | −1.20 |

**Why, in school algebra.** Call d the distance from the bottom, d = x − 3. The slope there is 2d, so one step gives

> new d = d − η × 2d = d × (1 − 2η)

Read it as "every step multiplies the distance to the bottom by one minus two eta". That number, 1 − 2η, is the last column; call it the **shrink factor**. **Worked example:** η = 0.1 gives 1 − 0.2 = 0.8, so the distance goes 3, 2.4, 1.92, ... (x = 0, 0.6, 1.08, as in part 2). Everything in the table follows from it:

- **0 < factor < 1 (η below 0.5): the walk creeps.** Each step keeps 80% of the distance at η = 0.1, 99.8% at η = 0.001. Too small a learning rate is safe but slow: 7,796 steps.
- **Factor 0 (η = 0.5): one step.** 0 − 0.5 × (−6) = 3, exactly the bottom.
- **−1 < factor < 0 (η between 0.5 and 1): the walk zig-zags.** A negative factor flips the sign of d: the walk jumps over the bottom to the other wall of the bowl, but lands closer than it started, so it still converges. η = 0.7 has the factor −0.4, the same size as η = 0.3's +0.4, and took the same 18 steps, zig-zagging. In general η and 1 − η need the same number of steps.
- **Factor −1 (η = 1): it bounces for ever** between 0 and 6, each the same distance from 3.
- **Factor below −1 (η above 1): it diverges.** At η = 1.1 each jump lands 1.2 times as far away as the last, on the other side. After 39 steps x was 3677 and the loss had passed a million times its start.

The text sketch below shows the first steps of three walks (the script prints all of the first seven). Each line is one step; `*` is where the walk stands, `:` marks the bottom, x = 3; the line runs from x = −6 on the left to x = 14 on the right:

```
learning rate 0.1 (creeps):
  step 0  |                  *        :                                 |  x =    0.000
  step 1  |                    *      :                                 |  x =    0.600
  step 2  |                     *     :                                 |  x =    1.080
  step 3  |                      *    :                                 |  x =    1.464
  step 7  |                         * :                                 |  x =    2.371
learning rate 0.7 (zig-zags, but closer every time):
  step 0  |                  *        :                                 |  x =    0.000
  step 1  |                           :   *                             |  x =    4.200
  step 2  |                          *:                                 |  x =    2.520
  step 3  |                           :*                                |  x =    3.192
  step 4  |                           *                                 |  x =    2.923
learning rate 1.1 (diverges: farther on every jump):
  step 0  |                  *        :                                 |  x =    0.000
  step 1  |                           :          *                      |  x =    6.600
  step 2  |              *            :                                 |  x =   -1.320
  step 3  |                           :               *                 |  x =    8.184
  step 4  |        *                  :                                 |  x =   -3.221
  step 5  |                           :                     *           |  x =   10.465
```

**A steeper bowl needs a smaller learning rate.** Take a bowl a times as steep, a × (x − m)². Its slope is 2a × (x − m), and the same algebra gives the factor 1 − 2aη. The walk zig-zags above η = 1 ÷ (2a) and diverges above η = 1 ÷ a. For our bowl a = 1: zig-zag above 0.5, divergence above 1, exactly what we measured. For a bowl ten times as steep, a = 10, the walk already diverges above 0.1. **The safe learning rate depends on how steep the function is**, and nobody tells you that number for a real model: that is why practitioners try a few rates, ten times apart (0.001, 0.01, 0.1), and watch the loss.

### 5. Two numbers: the stretched bowl

Most functions have many inputs. Take one with two, ten times steeper in one direction than in the other:

> f(x, y) = x² + 10y²

Read it as "x squared plus ten times y squared". It is a bowl with its lowest point, 0, at (0, 0), stretched out along x like a long, narrow valley. Its gradient is (2x, 20y). One step with learning rate η changes each coordinate on its own: x is multiplied by (1 − 2η), y by (1 − 20η). **Worked example**, η = 0.09 from (10, 1): x becomes 10 × (1 − 0.18) = 8.2 and y becomes 1 × (1 − 1.8) = −0.8. So y has jumped across 0 while x moved only a little.

That is the problem: by part 4, the steep direction y zig-zags above η = 0.05 and diverges above η = 0.1, while the flat direction x would happily take η = 0.5. One learning rate has to serve both, and the steep direction sets the limit. We walked it from (10, 1), stopping at gradient length ≤ 1e-6:

| Learning rate η | Steps | Why it stopped | Reversals of x | Reversals of y |
|---|---|---|---|---|
| 0.01 | 833 | gradient small | 0 | 0 |
| 0.03 | 272 | gradient small | 0 | 0 |
| 0.05 | 160 | gradient small | 0 | 0 (y lands on 0 in one step) |
| 0.07 | 112 | gradient small | 0 | 111 |
| 0.09 | **85** | gradient small | 0 | 84 |
| 0.0909 | 86 | gradient small | 0 | 85 |
| 0.095 | 160 | gradient small | 0 | 159 |
| 0.1 | 10,000 | steps ran out (y bounces between 1 and −1) | 0 | 9,999 |
| 0.105 | 86 | **diverged** (y reached 3,630) | 0 | 85 |

The first steps at η = 0.09, the best rate we tried:

| Step | x | y | Loss |
|---|---|---|---|
| 0 | 10.0000 | 1.0000 | 110.000 |
| 1 | 8.2000 | −0.8000 | 73.640 |
| 2 | 6.7240 | 0.6400 | 49.308 |
| 3 | 5.5137 | −0.5120 | 33.022 |
| 4 | 4.5212 | 0.4096 | 22.119 |

y flips sign every step while x crawls towards 0, keeping 82% of its distance per step. Below η = 0.05, y behaves, but x crawls even slower (833 steps at η = 0.01). The best we can do is 85 steps, and the walk always zig-zags across the narrow valley.

**Now make the bowl round.** Measure y in a different unit, z = √10 × y (about 3.16 × y). Then 10y² = z², and the same bowl becomes f = x² + z², equally steep both ways. Walked from the same point, (10, 3.1623):

| Learning rate η | 0.09 | 0.3 | 0.5 | 0.9 |
|---|---|---|---|---|
| Steps | 85 | 19 | **1** | 76 |

The round bowl accepts every rate up to 1, and at η = 0.5 lands on the bottom in one step. Same valley, same bottom; only the units changed. Real data has stretched bowls all the time: the first model's inputs were distances in thousands of kilometres next to weights of a few kilograms, so the loss is far steeper along one weight than another. That is the reason 'The first model, end to end' put every column on one scale with `StandardScaler`, and 'Linear regression by gradient descent' measures it on the shop's data. Changing the units of the inputs so that they have similar sizes is called **feature scaling**.

### 6. Sam's fee, found by walking

Back to part 1. The loss is the mean squared error L(c) = average of (fee − c)². Its slope, worked out with the chain rule of 'Slopes: the derivative' (the slope of (fee − c)² with respect to c is 2 × (fee − c) × (−1)):

> slope of L at c = −2 × average of (fee − c)

Read it as "minus two times the average miss". **Worked example** at c = 0: the average miss is the average fee, 15.658, so the slope is −2 × 15.658 = **−31.316**: steeply downhill to the right. Gradient descent from c = 0 with η = 0.1:

| Step | c | Loss | Slope |
|---|---|---|---|
| 0 | 0.0000 | 262.3206 | −31.3160 |
| 1 | 3.1316 | 174.0583 | −25.0528 |
| 2 | 5.6369 | 117.5705 | −20.0422 |
| 3 | 7.6411 | 81.4183 | −16.0338 |
| 78 | **15.6580** | **17.1476** | −0.0000 |

The walk stopped after 78 steps at c = **15.658 reais**. That is exactly the **average** of the ten fees: 156.58 ÷ 10 = 15.658. Not by chance: the slope −2 × average(fee − c) is zero exactly when the average miss is zero, which is when c is the average. So the best single fee in the sense of the mean squared error is the plain average. The loss there, 17.1476, is the average squared distance of the fees from their average, a number called the **variance** of the fees; its square root, **4.14 reais**, is the size of a typical miss. The most common fee, 13.08, would have a loss of 23.79: worse, because it ignores the three expensive orders.

This loss is a bowl of the same steepness as (x − 3)² (the number in front of c² is 1), so the learning rates behave the same: η = 0.5 landed on 15.658 in **1** step, η = 0.9 took 78 zig-zagging steps, and η = 1.1 diverged (c = 19,193 after 39 steps).

The answer for Sam is honest but modest: for one number, the average is faster to compute directly, and the walk only confirms it. The walk matters because it does not need a formula for the answer. The late-delivery model of 'The first model, end to end' also finds its weights by walking downhill on a loss (a different one, the log loss, which 'Logistic regression by hand' builds); scikit-learn's solver there, `lbfgs`, is a smarter cousin of our loop that also watches how the slope changes from step to step, and needed 9 rounds. SciPy's `minimize()` (SciPy is a well-known library of math tools; its default method here is BFGS, the full-memory version of the same idea) found our three lowest points in 2, 6 and 2 rounds, where our plain loop needed 70 to 85 steps.

### 7. Formula or nudging, and what comes next

Our loop takes the gradient as a function. It can be a formula worked out by hand, or `numerical_gradient_of(loss)`, which measures it by nudging with `numerical_gradient()` from 'Slopes: the derivative'. On all three examples the two walks took the same number of steps, and their paths never differed by more than 0.0000000006 (5.7e-10). Nudging needs two calls of the loss per input at every step, so it is for checking and small examples; real training uses autograd (the library works out the gradient with the chain rule).

This page walked **plain gradient descent** (also called **batch** or **full-batch** gradient descent): every step looks at all the data, here all ten fees, and the ground is a smooth bowl. Real training changes both, and each change has its own iteration:

- Looking at a handful of examples per step instead of all of them (**stochastic** and **mini-batch** gradient descent), and ground that is not one bowl but has several dips (**local minima**): 'Batches, noise and bumpy ground', next.
- Steps that remember the previous direction, which calms the zig-zag of part 5 (**momentum**), and a separate step size for every weight (**Adam**): 'Optimizers by hand: momentum and Adam'.
- A learning rate that changes during training, often small at first, then large, then shrinking: 'Learning-rate schedules'.

### Key terms

| Term | Meaning |
|---|---|
| **Loss function** | A function that gives one number saying how bad a choice is, lower is better; its output is the loss |
| **Mean squared error** | The average of the squared misses: ((f₁ − c)² + … + (fₙ − c)²) ÷ n; for fees 10 and 14 and c = 11 it is 5 |
| **Gradient descent** | Finding a low point of a function by repeating one step: new point = point − learning rate × gradient |
| **Learning rate (η)** | The number the gradient is multiplied by to make a step, such as 0.1; too small is slow, too big zig-zags or diverges |
| **Step** | One move of gradient descent; its size shrinks by itself as the slope flattens |
| **Stopping rule** | When the loop ends: gradient small enough, loss stopped changing, walk flying away, or steps ran out |
| **Tolerance** | How small a number must be to count as zero, such as 1e-6 for the length of the gradient |
| **Convergence** | The walk settles at the lowest point: steps and gradient shrink towards zero |
| **Divergence** | The walk flies away: each step overshoots more than the last and the loss grows without end; on (x − 3)² for η above 1 |
| **Zig-zag (oscillation)** | Jumping over the lowest point to the other side on every step; on (x − 3)² for η between 0.5 and 1 |
| **Shrink factor** | What one step multiplies the distance to the bottom by: 1 − 2η for (x − 3)² |
| **Stretched bowl** | A function much steeper in one direction than another, such as x² + 10y²; the steep direction limits the learning rate and the flat one crawls |
| **Feature scaling** | Changing the units of the inputs so that they have similar sizes, which makes the bowl round and the walk fast |
| **Variance** | The average squared distance of numbers from their average; the lowest mean squared error of one fee, 17.15 for Sam's ten |

### Common mistakes

- A plus instead of the minus in the step. The gradient points uphill: `x + lr * gradient` climbs, and the loss grows.
- Shrinking the learning rate "to be safe" until it crawls. At η = 0.001 the bowl took 7,796 steps instead of 70, and a "loss stopped changing" rule then stops far from the bottom (0.016 short).
- Reading a zig-zag as a bug. Between η = 0.5 and 1 on (x − 3)² the walk jumps across the bottom on every step and still converges; it is a sign the rate is near its limit.
- Trusting a run that reached the maximum number of steps. At η = 1 the walk bounced between 0 and 6 for 10,000 steps: "it finished" is not "it converged". Check why the loop stopped.
- Picking the learning rate for the flat direction. On x² + 10y², a rate that suits x (0.5) makes y explode; the steepest direction sets the limit (here 0.1).
- Feeding a model inputs of very different sizes (kilometres next to kilograms). The bowl is stretched, the safe rate tiny, the flat direction crawls: scale the inputs.
- Comparing step counts between learning rates by eye. η and 1 − η took the same 70 steps on the bowl, one creeping and one zig-zagging: look at the path, not only at the count.

### Read more

- Wikipedia, [*Gradient descent*](https://en.wikipedia.org/wiki/Gradient_descent): the algorithm, the choice of step size, and pictures of zig-zags in narrow valleys.
- Google's Machine Learning Crash Course, [*Gradient descent*](https://developers.google.com/machine-learning/crash-course/linear-regression/gradient-descent) and [*Hyperparameters*](https://developers.google.com/machine-learning/crash-course/linear-regression/hyperparameters): the loss curve and learning rates that are too small, right and too big.
- Stanford CS231n notes, [*Optimization: stochastic gradient descent*](https://cs231n.github.io/optimization-1/): following the slope, the step size, and numerical against formula gradients.
- 3Blue1Brown, [*Gradient descent, how neural networks learn*](https://www.3blue1brown.com/lessons/gradient-descent): the same walk on the loss of a small network, as pictures.
- Gabriel Goh, [*Why Momentum Really Works*](https://distill.pub/2017/momentum/) (Distill, 2017): interactive pictures of the stretched bowl of part 5 and what momentum does to it.
- SciPy documentation, [*scipy.optimize.minimize*](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.minimize.html): the library function our test compares with, and its methods.
- The paper of this phase: Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed: the ten fees are written into the scripts.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/054-gradient-descent-by-hand/`](../../gym/054-gradient-descent-by-hand/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/gradient_descent.py`](../../src/scratch/numbers/gradient_descent.py) (`src/scratch/` is the project's library of ideas built by hand). The script that prints every number of this page is [`labs/054-gradient-descent-by-hand/descent.py`](../../labs/054-gradient-descent-by-hand/descent.py).

### 1. Fill the three gaps (5 min)

Open [`gym/054-gradient-descent-by-hand/task.py`](../../gym/054-gradient-descent-by-hand/task.py). Its top explains every word. Three places are marked `# YOUR CODE`, all inside the loop of `gradient_descent()` and in the slope of the fee's loss:

1. **The stopping rule** (2 lines): if the length of the **gradient** `g` (the list of slopes, which points uphill) is at most the **tolerance** (the number that counts as zero, 1e-6), return `point, path, "gradient"`. The given function `length()` measures the length.
2. **The step** (1 line): the new point is the old point minus the **learning rate** (the number the gradient is multiplied by) times `g`.
3. **`mse_gradient(c, fees)`** (1 line): the slope of the **mean squared error** (the average of the squared misses), −2 times the average of `fees - c`. `np.mean()` is NumPy's average.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/054-gradient-descent-by-hand
```

Before you write anything, 10 of the 11 tests fail. Read the message of a failing test: it says what your code returned and what was expected. When you see `11 passed`, print your walks, and compare your lines with [Answers: practice](#answers-practice):

```bash
uv run python gym/054-gradient-descent-by-hand/task.py
```

It should print 773, 70, 1, 70, 10,000 and 39 steps for the learning rates 0.01 to 1.1 (the last two say `max_steps` and `diverged`), and the fee walk from 0 to 15.6580 in 78 steps.

### 2. Eleven learning rates, and the walk as a picture (2 min)

```bash
uv run python labs/054-gradient-descent-by-hand/descent.py bowl
uv run python labs/054-gradient-descent-by-hand/descent.py sketch
```

The first command walks the bowl (x − 3)² from x = 0 with eleven learning rates and prints the table of theory part 4. What to look at: the steps fall from 7,796 to 1 as the rate grows to 0.5, then rise again; the reversals column turns on above 0.5; the shrink factor 1 − 2η in the last column explains every row. Pairs such as 0.1 and 0.9 take the same 70 steps.

The second command draws the first seven steps of three walks as text, the sketch of part 4, then the table of part 2. Find the step where the walk with η = 0.7 first jumps over the `:` (step 1, to 4.2), and the steps where the walk with η = 1.1 reaches the two edges of the picture (step 6 at −5.958 and step 7 at 13.750).

### 3. The stretched bowl (1 min)

```bash
uv run python labs/054-gradient-descent-by-hand/descent.py stretched
```

It walks x² + 10y² from (10, 1) with nine learning rates and prints the tables of theory part 5: the steps, why the walk stopped, and how often x and y reversed. Then the first steps at η = 0.09, where y flips sign every step, and the same bowl made round, where η = 0.5 needs 1 step. Find the rate where y starts to reverse (between 0.05 and 0.07), the rate where the walk never finishes (0.1), and the one where it diverges (0.105).

### 4. The stopping rules, and Sam's fee (1 min)

```bash
uv run python labs/054-gradient-descent-by-hand/descent.py stopping
uv run python labs/054-gradient-descent-by-hand/descent.py fee
```

The first prints the table of theory part 3: with the rule "the loss changed by at most 1e-6", the walk with η = 0.001 stops after 2,621 steps at 2.984, 0.016 short of the bottom. The second walks the fee's loss with four learning rates and prints:

```
rate 0.1:  78 steps, gradient  c = 15.658000, loss = 17.1476
rate 0.5:   1 steps, gradient  c = 15.658000, loss = 17.1476
rate 0.9:  78 steps, gradient  c = 15.658000, loss = 17.1476
rate 1.1:  39 steps, diverged  c = 19193.727343, loss = 367798360.8617
```

then the first steps, the average of the fees (15.658000) and the loss at the average, the **variance** (the average squared distance from the average, 17.1476). The ten fees were read once from the shop's database with this query, which only reads (you can run it in `psql`, the database's command-line tool, if the database is running):

```sql
SELECT i.freight_value
FROM order_items i JOIN orders o USING (order_id)
WHERE i.product_id = 'aca2eb7d00ea1a7b8ebd4e68314663af'  -- the best-selling product, 527 items
ORDER BY o.order_purchase_timestamp, i.order_id, i.order_item_id
LIMIT 10;
```

### 5. Formula against nudging, SciPy, and the tests (1 min)

```bash
uv run python labs/054-gradient-descent-by-hand/descent.py check
uv run pytest tests/test_scratch_numbers_gradient_descent.py
```

The first walks the three examples twice, with the gradient formula and with the gradient measured by nudging, and prints the largest gap between the two paths (7.5e-12, 1.5e-10 and 5.7e-10, with the same step counts). Then it asks SciPy's `minimize()` for the same lowest points: 3, (0, 0) and 15.657997, in 2, 6 and 2 rounds.

[`tests/test_scratch_numbers_gradient_descent.py`](../../tests/test_scratch_numbers_gradient_descent.py) checks the finished code against minima known exactly (3 for the bowl, (0, 0) for the stretched bowl, NumPy's `mean` and `var` for the fees), against the step counts that the shrink factor predicts for seven learning rates, and against SciPy's `minimize()` on four functions, one of them a tilted bowl that is not lined up with the axes. On our server: `25 passed` in under a second.

### What you built

- The core of gradient descent, written by you: the stopping rule, the step against the gradient, and the slope of the mean squared error: [`gym/054-gradient-descent-by-hand/task.py`](../../gym/054-gradient-descent-by-hand/task.py)
- The finished version in the library of ideas built by hand: `gradient_descent()` with four stopping reasons and the whole path, `numerical_gradient_of()` for walks without a formula, and `sign_changes()` to count zig-zags: [`src/scratch/numbers/gradient_descent.py`](../../src/scratch/numbers/gradient_descent.py)
- A script that prints every number of the page: [`labs/054-gradient-descent-by-hand/descent.py`](../../labs/054-gradient-descent-by-hand/descent.py)
- Tests against exact minima and SciPy: [`tests/test_scratch_numbers_gradient_descent.py`](../../tests/test_scratch_numbers_gradient_descent.py)
- An answer for Sam: for the ten orders, the walk lands on 15.66 reais, the average fee, with a typical miss of 4.14 reais; any learning rate up to 1 gets there for this loss, from 1 step (0.5) to 78 steps (0.1 or 0.9), and above 1 the walk flies away.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **gradient descent** repeats one step, new point = point − learning rate × gradient; the **learning rate** η is the number the gradient is multiplied by; the **loss** is one number for how bad a choice is; the bowl **(x − 3)²** has its lowest point at x = 3 and the slope 2(x − 3).

**1.** You stand at x = 1 on the bowl (x − 3)², and the learning rate is 0.25. Where is the walk after one step?

- A. 0
- B. 2
- C. 3
- D. 5

**Your answer:**

**2.** Why does the step subtract the gradient instead of adding it?

- A. The gradient points uphill, the direction where the loss grows fastest; to make the loss smaller, the walk goes the opposite way
- B. Subtracting is faster for the computer than adding
- C. The gradient is always negative, so subtracting makes the step positive
- D. To keep the point between 0 and 1

**Your answer:**

**3.** With η = 0.001 the walk on (x − 3)² took 7,796 steps; with η = 0.1 it took 70. What does a learning rate that is too small do?

- A. It makes the walk fly out of the bowl
- B. It makes the walk zig-zag across the bottom
- C. It makes the walk stop at a different, wrong lowest point
- D. It is safe but slow: each step keeps 99.8% of the distance to the bottom, so the walk needs thousands of steps

**Your answer:**

**4.** With η = 0.7 the walk went 0 → 4.2 → 2.52 → 3.19 → 2.92 and reached the bottom in 18 steps. What is happening?

- A. It diverges: it will fly away soon
- B. It zig-zags: each step jumps over the bottom (the shrink factor 1 − 2η is −0.4), but lands closer, so it converges
- C. The gradient was computed wrongly
- D. It is creeping slowly from one side

**Your answer:**

**5.** With η = 1.1 the walk on (x − 3)² stopped after 39 steps at x = 3677, and the loop said "diverged". Why?

- A. The bowl has a second lowest point far away
- B. The stopping rule was too strict
- C. Every step multiplies the distance to the bottom by 1 − 2η = −1.2: the walk jumps to the other side, each time 1.2 times as far away
- D. The steps ran out before the walk reached the bottom

**Your answer:**

**6.** On the stretched bowl x² + 10y² with η = 0.09, y reversed on every step while x never did. Why?

- A. y is ten times steeper: one step multiplies y by 1 − 20η = −0.8 (jumps across 0) and x by 1 − 2η = 0.82 (creeps); one learning rate serves both, and the steep direction sets its limit
- B. The gradient of y was measured wrongly
- C. x had already reached 0
- D. The starting point (10, 1) was too far away

**Your answer:**

**7.** With η = 0.001 and the rule "stop when one step changed the loss by at most 1e-6", the walk stopped after 2,621 steps at x = 2.984, while the rule "stop when the gradient is at most 1e-6" went on to 2.9999995. Why did the first rule stop early?

- A. With a tiny learning rate every step is tiny, so the loss changes little per step even far from the bottom; the rule mistakes walking slowly for arriving
- B. The loss at 2.984 is exactly 0
- C. The first rule always stops at the 2,621st step
- D. The gradient rule is wrong: it goes past the bottom

**Your answer:**

**8.** The walk on the mean squared error of Sam's ten fees stopped at c = 15.658. What is that number?

- A. The most common fee, which most buyers paid
- B. The middle fee after sorting
- C. The average of the ten fees: the slope −2 × average(fee − c) is zero exactly there
- D. A random point where the walk ran out of steps

**Your answer:**

**9.** The walks with the gradient formula and with the gradient measured by nudging took the same 70 steps on (x − 3)², and their paths differed by at most 7.5e-12. Why do real models still not train with nudged gradients?

- A. Nudged gradients point in the wrong direction
- B. Nudged gradients need a graphics card
- C. Nudging only works for functions of one number
- D. Nudging calls the loss twice per input at every step: fine for one or two numbers, hopeless for millions of weights, where autograd gets every slope at once

**Your answer:**

**10.** The stretched bowl x² + 10y² needed at least 85 steps; the same bowl with y measured in another unit (z = √10 × y, so f = x² + z²) reached the bottom in 1 step at η = 0.5. What is the lesson for a model with inputs such as kilometres and kilograms?

- A. Always use η = 0.5
- B. Use more steps
- C. Use the most common value of each input
- D. Put the inputs on similar scales (feature scaling): the bowl becomes round, larger learning rates become safe, and the walk is much shorter

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Loss:** one number that says how wrong a model is; training makes it smaller.
- **Gradient:** the list of slopes of the loss, one per weight (a number inside the model); it points uphill.
- **Gradient descent:** repeating the step "weights = weights − learning rate × gradient".
- **Learning rate:** the number the gradient is multiplied by in each step.

### Machine learning

**1. What happens when the learning rate is too high, and when it is too low?**

*Think of the eleven rates on one bowl, the shrink factor 1 − 2η, the zig-zag, the divergence, and 7,796 steps.*

**2. Write gradient descent for a simple function and explain each line.**

*Think of the start, the loop, the gradient, the stopping rule, the one line of the step, and what you return.*

**3. How do you decide when gradient descent should stop?**

*Think of the length of the gradient, the change of the loss, a maximum of steps, a check for divergence, and the rule that stopped too early.*

**4. Why does gradient descent zig-zag in a long, narrow valley, and what helps?**

*Think of x² + 10y², the steep direction that limits the rate, the flat one that crawls, the round bowl, and momentum.*

**5. What variants of gradient descent do you know, and how do you choose the learning rate?**

*Think of how much data each step looks at, steps that remember, a rate per weight, a rate that changes over time, and how to try rates.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration one question:

| Bank | Question | Where the answer is |
|---|---|---|
| ML 153 | What variants of gradient descent are there, and how do you choose the learning rate? | Theory parts 4, 5 and 7, and the model answer to interview question 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 054 | [Gradient descent by hand](phase-05-numbers-and-gradients/054-gradient-descent-by-hand.md) | Scratch | 6/10 | 9/10 | 2027-02-11 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 3 to 5 of the practice (put the next free number in the first column). Two rows, each with what it was compared with:

```
| N | 054 · Gradient descent by hand | The one fee for ten real orders, lowest mean squared error, scratch.numbers.gradient_descent from c = 0 with η = 0.1 | 15.658000 in 78 steps | the exact average of the fees: 15.658; SciPy minimize (BFGS): 15.657997 in 2 rounds | `uv run python labs/054-gradient-descent-by-hand/descent.py fee` and `... check` |
| N | 054 · Gradient descent by hand | Steps to the bottom of the stretched bowl x² + 10y² from (10, 1), best learning rate tried | 85 steps at η = 0.09; diverges at η = 0.105 | the same bowl made round (x² + z²): 1 step at η = 0.5 | `uv run python labs/054-gradient-descent-by-hand/descent.py stretched` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 054: gradient descent by hand"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Slopes: the derivative', theory part 3. (9.61 − 8.41) ÷ (2 × 0.1) = 1.20 ÷ 0.2 = 6.0. The exact slope of x² is 2x = 6, and for a function shaped like x² the central difference is exact: the bend on the left and on the right cancels completely. This page walks down exactly such slopes: the slope of (x − 3)² is 2(x − 3).
*Why not the others:* B: 6.1 is what the forward difference gives, (9.61 − 9) ÷ 0.1. C: 9 is the value f(3), not a slope. D: 12 is twice the slope; the difference is divided by 2h, not by h.

**2. B.** Taught in 'Slopes: the derivative', theory part 5. Along x, with y held still, 3x + y² has slope 3; along y it has slope 2y = 10. The gradient lists them, x first: (3, 10). On this page the stretched bowl x² + 10y² has the gradient (2x, 20y) by the same rule.
*Why not the others:* A: that is the point, not the slopes. C: 6 and 25 are the two parts of the function's value (3 × 2 and 5²). D: the right slopes in the wrong order.

**3. C.** Taught in 'Slopes: the derivative', theory part 5. The gradient points in the direction of steepest ascent; its opposite is the steepest way down. Repeating that step is gradient descent, the subject of this page: new point = point − learning rate × gradient.
*Why not the others:* A: along the gradient f rises fastest (8.544 per unit walked). B: the x axis rose by 8 per unit; it is neither the steepest way up nor down. D: the rise depends on the direction, from −8.544 to 8.544.

**4. A.** Taught in 'Slopes: the derivative', theory part 6. At x = 1, u = 3. The slope of u = 2x + 1 is 2; the slope of y = u² is 2u, taken at u = 3: 6. The product is 6 × 2 = 12. This page uses the chain rule to get the slope of the fee's loss: the slope of (fee − c)² is 2 × (fee − c) × (−1).
*Why not the others:* B: 9 is the value y = 3², not a slope. C: 6 is only the outer link's slope; the inner link's 2 is forgotten. D: 2 is only the inner link's slope.

**5. C.** Taught in 'Slopes: the derivative', theory part 7. Two calls per input, one nudged up and one nudged down: 2 × 1,000 = 2,000 calls. Our gradient descent can use nudged gradients, but then every step costs these calls: fine for a bowl of two numbers, too slow for a real model.
*Why not the others:* A: two calls give the slope along one input only. B: one call per input is not enough for the central difference. D: a million would be one call per pair of inputs.

**6. D.** Taught in 'Vectors: lists of numbers with a direction', theory part 2. Arrays work position by position: 0.5 × g = [2, −1], and [1, 2] − [2, −1] = [−1, 3]. That is one step of gradient descent with learning rate 0.5 on a point w with gradient g.
*Why not the others:* A: that adds 0.5 × g instead of subtracting. B: that subtracts g without the 0.5. C: a single number would be a dot product (1 × 2 + 2 × (−1) = 0), not an element-wise operation.

**7. C.** Taught in 'Matrices: tables that transform', theory parts 2 and 3. Each row gives one number by a dot product: (3, 0) · (1, 2) = 3 and (0, 1) · (1, 2) = 2. The matrix stretches the first direction 3 times and leaves the second alone. A stretched bowl on this page is the same idea: x² + 10y² is a round bowl with one direction stretched.
*Why not the others:* A: that stretches the second number instead of the first. B: that multiplies both numbers by 3. D: that adds the rows' sums, not their dot products with the vector.

**8. A.** Taught in 'The first model, end to end', theory part 5. The pipeline puts the columns on similar sizes because a model that adds up "weight times input" learns fastest that way; that page said why comes later. Part 5 of this page shows it: a bowl ten times steeper in one direction needed 85 steps, the same bowl made round needed 1.
*Why not the others:* B: scaling adds two numbers per column to the file; it is not about size on disk. C: no unit is converted; each value becomes "how many spreads from the average". D: logistic regression reads numbers of any size; it learns slower with very different sizes.

**9. D.** Taught in 'The first model, end to end', theory part 5. `max_iter=100` caps the rounds of improving the weights; the solver needed 9 because its own stopping rule said "good enough" first. This page writes such a loop by hand, with a maximum of steps and stopping rules of its own.
*Why not the others:* A: the model learned from all 77,867 training orders. B: the number of columns comes from the data (three inputs). C: one model is trained.

**10. B.** Taught in 'Setup and first LLM call', theory part 3. fp16's exponent cannot go past 65,504; a bigger result becomes "infinity", and any calculation with it gives infinity or "not a number". A diverging gradient descent produces such numbers quickly, which is why our loop stops when the loss grows above a million times its start.
*Why not the others:* A: nothing is clamped; the number overflows. C: the card does not change formats on its own. D: no error is raised; the infinity silently spreads through the calculation.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The slope at 1 is 2 × (1 − 3) = −4. The step is −0.25 × (−4) = +1, so the new x is 1 + 1 = 2. The shrink factor 1 − 2 × 0.25 = 0.5 says the same: the distance to 3 went from 2 to 1.
*Why not the others:* A: 0 is what adding the gradient gives (1 + 0.25 × (−4)), which climbs. C: 3 would need η = 0.5. D: 5 forgets the learning rate: 1 − (−4).

**2. A.** The gradient points in the direction where the loss grows fastest ('Slopes: the derivative'); the minus sign sends the step the other way. On the bowl, the slope at 0 is −6, and 0 − 0.1 × (−6) = +0.6 moves right, towards 3.
*Why not the others:* B: speed has nothing to do with it. C: the gradient is negative on one side of the bowl and positive on the other; the minus sign works on both. D: nothing keeps the point between 0 and 1; the fee walk ended at 15.658.

**3. D.** A small η gives a shrink factor 1 − 2η close to 1: at η = 0.001, each step keeps 99.8% of the distance, so the walk needs 7,796 steps to get within 0.0000005 of 3. It is safe, and slow. It also tricks the "loss stopped changing" rule into stopping early.
*Why not the others:* A: flying away happens above η = 1. B: zig-zag happens between 0.5 and 1. C: a bowl has one lowest point, and every converging rate reached 3.

**4. B.** The shrink factor 1 − 2 × 0.7 = −0.4: the minus sign makes the walk jump to the other side of 3, and 0.4 means it lands at 40% of the old distance. 3, then 1.2 on the other side, then 0.48: zig-zagging, but converging, in the same 18 steps as η = 0.3 (factor +0.4).
*Why not the others:* A: divergence needs a factor below −1, which needs η above 1. C: the gradient was right; the same walk with nudged gradients agreed. D: creeping from one side has a positive factor and no reversals; this walk reversed 17 times.

**5. C.** At η = 1.1 the factor is 1 − 2.2 = −1.2: every step overshoots and lands 1.2 times as far from 3 as before, on the other side. 0, 6.6, −1.32, 8.18, ... After 39 steps the loss passed a million times its start, and the loop stopped with "diverged".
*Why not the others:* A: (x − 3)² has one lowest point. B: the walk did not stop for being too strict; it flew away. D: it stopped long before the 10,000 steps, because the loss blew up.

**6. A.** The gradient is (2x, 20y), so one step multiplies x by 1 − 2η and y by 1 − 20η. At η = 0.09: x × 0.82, a creep; y × (−0.8), a jump across 0 every step. Above η = 0.1 the y factor passes −1 and the walk diverges, while x would accept up to 1.
*Why not the others:* B: the gradient was right, and the nudged walk agreed to 1.5e-10. C: x was still 8.2 after the first step and needed 85 steps. D: the start decides how far there is to go, not which coordinate reverses.

**7. A.** At η = 0.001 every step moves only 0.2% of the remaining distance, so near x = 2.98 one step changes the loss by less than 1e-6 although the bottom is still 0.016 away. The gradient rule asks about the ground itself (slope about 0.03 at 2.984, far above 1e-6), so it goes on.
*Why not the others:* B: the loss at 2.984 is about 0.00025, not 0. C: the step at which it stops depends on the rate (318 steps at 0.01, 35 at 0.1). D: the gradient rule stopped at 2.9999995, closer to 3, not past it.

**8. C.** The slope of the mean squared error is −2 × the average of (fee − c). It is zero when the average miss is zero, which is when c is the average: 156.58 ÷ 10 = 15.658. The loss there is 17.1476, the variance of the fees.
*Why not the others:* A: the most common fee, 13.08, has a loss of 23.79, worse. B: the middle fee after sorting (the median) is 13.08 here; it is the best fee for a different loss, the average size of the misses without squares. D: the walk stopped because the gradient was flat, after 78 steps, far from the maximum of 10,000.

**9. D.** A nudged gradient costs two calls of the loss per input at every step. For 1 or 2 numbers that is nothing; for millions of weights it is millions of calls per step ('Slopes: the derivative' measured 5 seconds for one gradient of 10,000 numbers). Autograd gives every slope from one pass backwards.
*Why not the others:* A: the nudged walk took the same steps as the formula, within 7.5e-12. B: nudging runs on the processor. C: it worked on the two-number stretched bowl too.

**10. D.** Changing the unit of y made the bowl round: both directions equally steep, so one learning rate suits both, and at η = 0.5 the walk landed in 1 step. Inputs in kilometres next to kilograms make a stretched bowl; scaling them (as `StandardScaler` did in 'The first model, end to end') makes it round. 'Linear regression by gradient descent' measures it on the shop's data.
*Why not the others:* A: η = 0.5 makes the stretched bowl diverge (its limit is 0.1). B: more steps help a crawling walk finish, but do not fix the cause. C: replacing inputs by their most common value throws the information away.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What happens when the learning rate is too high, and when it is too low?

- **Too low:** the walk is safe but slow. On (x − 3)², each step multiplies the distance to the bottom by 1 − 2η; at η = 0.001 that is 0.998, and the walk needed 7,796 steps instead of 70 at η = 0.1. In real training, the loss falls very slowly, the budget runs out before the model is good, and a stopping rule based on "the loss stopped changing" can stop far from the bottom.
- **A bit too high:** the walk **oscillates** (zig-zags). Between η = 0.5 and 1 the factor is negative: each step jumps over the bottom, but lands closer, and still converges (η = 0.7: 18 steps, 17 reversals).
- **Much too high:** **divergence**. Above η = 1 the factor is below −1: each jump lands farther away, the loss grows without end (η = 1.1: x = 3677 after 39 steps), and in a network the loss becomes infinity or "not a number" (**NaN**).
- The limits depend on the steepness of the loss: for a × (x − m)², divergence starts at η = 1 ÷ a. With many directions, the steepest one sets the limit (the largest **curvature**, the rate at which the slope itself changes). That is why there is no universal good learning rate, and why it is the first thing to tune.

#### 2. Write gradient descent for a simple function and explain each line.

```python
import numpy as np


def gradient_descent(gradient, start, lr=0.1, max_steps=10_000, tol=1e-6):
    x = np.array(start, dtype=float)  # our own copy, in decimal numbers
    for step in range(max_steps):  # never loop for ever
        g = gradient(x)  # slopes at the current point: they point uphill
        if np.linalg.norm(g) <= tol:  # flat enough: we are at the bottom
            return x, step
        x = x - lr * g  # step against the gradient, scaled by the learning rate
    return x, max_steps  # out of steps: say so, it is not convergence


print(gradient_descent(lambda x: 2 * (x - 3), 0.0))  # (about 3.0, 70)
```

- Explain the choice of the start, the stopping rule (length of the gradient below a tolerance, plus a maximum of steps), and that the caller must be told **why** the loop stopped. Add a divergence check (the loss is not finite or explodes) in real code.
- Check it on a function with a known answer: (x − 3)² must end at 3, and the number of steps must match the shrink factor (70 at η = 0.1). Check the gradient formula against a nudged gradient first.

#### 3. How do you decide when gradient descent should stop?

- **Gradient norm** below a tolerance (the length of the gradient, such as 1e-6): the ground is flat. It does not depend on the step size.
- **Change of the loss** (or of the weights) between steps below a tolerance: cheap, and what many libraries use (scikit-learn's `SGDClassifier` stops when the loss has not improved by `tol`), but with a small learning rate it stops early. Ours stopped at 2.984 instead of 3 at η = 0.001.
- A **maximum number of steps** (`max_iter`), always, and report when it was hit: at η = 1 our walk bounced between 0 and 6 for 10,000 steps.
- A **divergence check**: the loss is NaN, infinite, or far above where it started.
- For real models, the stopping rule is usually about the **validation loss** (the loss on examples kept aside): stop when it no longer improves (**early stopping**), because the lowest training loss is not the best model. That comes in the later phases on training.

#### 4. Why does gradient descent zig-zag in a long, narrow valley, and what helps?

- In a stretched bowl such as x² + 10y², the gradient (2x, 20y) is dominated by the steep direction. One learning rate must be below the steep direction's limit (here 0.1), so the steep direction zig-zags near that limit while the flat direction crawls (factor 0.82 per step at η = 0.09). Best case 85 steps, against 1 step for the same bowl made round. Such a function is called **ill-conditioned**; the ratio of the steepest to the flattest curvature (here 10) is its **condition number**.
- **Feature scaling** (standardizing inputs) makes the bowl rounder before training starts.
- **Momentum** keeps a running average of past steps: the zig-zags cancel, the steady direction adds up ('Optimizers by hand: momentum and Adam').
- **Adaptive methods** such as **Adam** give every weight its own step size; methods that use curvature (Newton's method, **BFGS**, L-BFGS) bend the step towards the bottom: SciPy's BFGS needed 6 rounds on our stretched bowl.

#### 5. What variants of gradient descent do you know, and how do you choose the learning rate?

- **By how much data each step looks at:** **batch** (full-batch) gradient descent uses all examples per step, as on this page (all ten fees): smooth but expensive per step. **Stochastic gradient descent (SGD)** uses one example per step: cheap and noisy. **Mini-batch** uses a handful (32 to a few thousand): the usual choice, and fits graphics cards well ('Batches, noise and bumpy ground').
- **By how the step is computed:** **momentum** and **Nesterov momentum** (remember the previous direction), **AdaGrad**, **RMSProp** and **Adam** (a separate, adaptive step size per weight), **AdamW** (Adam with **weight decay**, a small pull of every weight towards zero, applied separately), and **second-order** or **quasi-Newton** methods, which also estimate how the slope changes, such as L-BFGS (the solver of our first model).
- **By how the learning rate changes over time:** **schedules** such as warm-up (start small), step decay and cosine decay ('Learning-rate schedules').
- **Choosing the learning rate:** try values on a logarithmic grid (0.001, 0.01, 0.1, ...) and watch the loss curve: if it falls very slowly, go up; if it zig-zags or jumps, go down; if it explodes, go down a lot. A **learning-rate range test** raises the rate step by step during one short run and picks a value a little below where the loss starts to blow up. Scale the inputs first, since a stretched loss forces a small rate. For Adam, 0.001 is a common starting point; tune from there.

### Answers: practice

The three gaps of `gym/054-gradient-descent-by-hand/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, the stopping rule, in `gradient_descent()`, right after the given lines that compute `g` and check that it is a number:

```python
        if length(g) <= tolerance:
            return point, path, "gradient"
```

It must come **before** the step: a walk that starts at the bottom (x = 3) then takes no step at all, which `test_no_step_at_the_bottom` checks. `<=` and not `<`: a gradient exactly at the tolerance counts as flat.

**Gap 2**, the step, right after gap 1:

```python
        point = point - learning_rate * g
```

The minus sign sends the walk downhill. Writing `point = point - learning_rate * g` makes a new array; `point -= learning_rate * g` would change the array in place, which also works here because `point` is our own copy and the path stores `point.copy()`. With a plus sign the walk climbs: from 0 it goes to −0.6 and the first test fails.

**Gap 3**, the slope of the mean squared error, in `mse_gradient()`, instead of `return 0.0`:

```python
    return -2 * np.mean(fees - c)
```

`fees - c` subtracts c from every fee at once (an array of ten misses), `np.mean` averages them, and −2 comes from the chain rule: the slope of (fee − c)² with respect to c is 2 × (fee − c) × (−1). Forgetting the minus sign makes the walk run away from the average: from 0 it would step to −3.13. The test compares your slope with the nudged slope at four values of c. The finished version, with four stopping reasons, the full path and a gradient by nudging, is `gradient_descent()` in [`src/scratch/numbers/gradient_descent.py`](../../src/scratch/numbers/gradient_descent.py).

---

<!-- nav:start -->
**Previous:** [053 · Slopes: the derivative](053-slopes-the-derivative.md) · **Next:** [055 · Batches, noise and bumpy ground](055-batches-noise-and-bumpy-ground.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 38 iterations)
<!-- nav:end -->
