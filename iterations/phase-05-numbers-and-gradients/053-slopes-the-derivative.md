# 053 · Slopes: the derivative

`ML` · `Scratch` · [Phase 05: Numbers, vectors and gradients](README.md) · 30 minutes

**Goal:** measure a slope the way a computer does, by nudging. Nudge the input of a function a tiny step and watch how much the output moves: first for one input, then for every input of a function of many numbers (the gradient), and finally through a chain of functions (the chain rule). Find out how small the nudge should be (too big bends with the curve, too small loses digits to rounding), check every number against PyTorch, and read one real slope off the shop: how much the delivery fee grows per extra 100 km.

**You will learn:** what a function, a slope and a derivative are; the forward and the central difference, and why the central one is about a hundred times more accurate for the same step; why a step that is too small makes the answer worse, with the errors we measured for fifteen step sizes; what a partial derivative and a gradient are, and why the gradient points uphill; the chain rule, checked with numbers, which all of deep learning rests on; how a gradient check compares a formula with the nudged result; and why nudging is far too slow to train a real model, so that libraries use autograd instead.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Python function:** a named piece of code that takes inputs and gives back a result. `def cube(x): return x**3` takes 2 and gives back 8 (`**` is Python for "to the power").
- **NumPy array:** NumPy's fast list (or table) of numbers. `np.array([1.0, 2.0])` is a list of two numbers; `v[0]` is its first number.
- **Vector, length, dot product:** a vector is an ordered list of numbers, such as (8, 3); its length is √(8² + 3²); the dot product of two vectors multiplies them position by position and adds up ('Embeddings: meaning as numbers', and 'Vectors: lists of numbers with a direction' in this phase).
- **Loss:** one number that says how wrong a model is; training makes it smaller ('How a language model works').

> **From Kenji, head of the machine learning platform:** Every model on our platform learns the same way: it finds out how much its error changes when each of its numbers is nudged a little, and moves the numbers. PyTorch works that out for us, and when the result is wrong nothing crashes: the model only learns badly, and nobody notices for weeks. Before we trust it, I want everyone on the team to be able to measure a slope by hand and check any gradient against it. Start with a question from the shop that is a slope too: how much does each extra kilometre add to a delivery fee?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps in the code, then measure slopes, step sizes and a real fee | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught: three to vectors ('Embeddings: meaning as numbers'), two to how a model learns ('How a language model works'), two to the first model ('The first model, end to end'), one to growth of running time ('How fast is your code?'), one to NumPy's speed ('Search by meaning in NumPy') and one to number formats ('Setup and first LLM call'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 053` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **vector** is an ordered list of numbers, such as (3, 4); a **parameter** (or **weight**) is one number inside a model that training learns; the **loss** is one number that says how wrong a model is.

**1.** *(review: 'Embeddings: meaning as numbers')* The **length** of a vector (also called its norm) is the square root of the sum of its numbers squared. What is the length of the vector (6, 8)?

- A. 7
- B. 10
- C. 14
- D. 48

**Your answer:**

**2.** *(review: 'Embeddings: meaning as numbers')* What does **normalizing** a vector (dividing every number by the vector's length) do?

- A. It sorts the numbers from the smallest to the largest
- B. It sets every negative number to zero
- C. It keeps the direction and makes the length 1: (3, 4) becomes (0.6, 0.8)
- D. It adds up the numbers so that they make 1

**Your answer:**

**3.** *(review: 'Embeddings: meaning as numbers')* Cosine similarity is the dot product of two vectors divided by both of their lengths. Why divide by the lengths?

- A. The dot product grows with the length: "REFUND!!!" (1.8, 0.2) scored twice as high as "refund" (0.9, 0.1) with the same meaning. Dividing by the lengths leaves only the direction
- B. To make the computation faster
- C. To turn negative numbers into positive ones
- D. Because the dot product cannot be computed for vectors longer than 1

**Your answer:**

**4.** *(review: 'How a language model works')* What does training do to a language model's billions of parameters, over and over?

- A. It stores every sentence it reads in a parameter of its own
- B. It counts how often each pair of words appears and writes the counts into the parameters
- C. It nudges each parameter a tiny step in the direction that makes the average loss smaller, on one batch of text after another
- D. It tries random sets of parameters and keeps the best set it found

**Your answer:**

**5.** *(review: 'How a language model works')* The loss of one predicted token is −ln(p), where p is the chance the model gave to the token that really came next. A loss close to 0 means what?

- A. The model gave the real next token a chance close to 100%: it was not surprised
- B. The model gave the real next token a chance close to 0%
- C. The model has stopped learning
- D. The token was the last one of the text

**Your answer:**

**6.** *(review: 'The first model, end to end')* The late-delivery model is a logistic regression. In one sentence, what does it do inside?

- A. It multiplies each input by a number it has learned (a weight), adds the results up, and squeezes the total into a number between 0 and 1
- B. It looks up the most similar past order and copies its label
- C. It asks a language model whether the order will be late
- D. It counts the late orders in each distance band and returns that share

**Your answer:**

**7.** *(review: 'The first model, end to end')* In scikit-learn (a well-known Python library of ready-made models), what is the difference between `fit` and `predict`?

- A. `fit` cleans the data, `predict` trains the model
- B. `fit` trains the model on examples whose labels are known; `predict` uses the trained model on new examples whose labels nobody knows yet
- C. They do the same, but `predict` is faster
- D. `fit` checks that the inputs have the right columns, `predict` computes the score on the exam

**Your answer:**

**8.** *(review: 'How fast is your code?')* The running time of a piece of code grows like n² (quadratic), where n is the size of its input. You make the input 10 times bigger. About how many times longer does it take?

- A. 2 times
- B. 10 times
- C. 20 times
- D. 100 times

**Your answer:**

**9.** *(review: 'Search by meaning in NumPy')* On 10,000 vectors of 1,024 numbers, a pure Python loop took 421 ms to compute all the dot products, and NumPy's `matrix @ query` took 0.076 ms. What is the main reason?

- A. NumPy skips half of the numbers
- B. NumPy uses the graphics card on its own
- C. NumPy computes the dot products in a less exact way
- D. Python does bookkeeping for every single multiplication (look up the type, make a new number object); NumPy runs one loop in compiled code that knows every item is a 4-byte number

**Your answer:**

**10.** *(review: 'Setup and first LLM call')* A number format, such as fp32 (4 bytes) or fp16 (2 bytes), has a **range** and a **precision**. What does the precision say?

- A. How big a number the format can hold
- B. How many digits of a number are kept: about 7 in fp32, about 3 in fp16
- C. How fast the graphics card computes with it
- D. Whether the number can be negative

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a slope is, how to measure one by nudging, how big the nudge should be, slopes of functions of many numbers, the chain rule, and how to check a gradient. Every new word is explained the first time it appears. Every number comes from the script of the practice, run on this server: `uv run python labs/053-slopes-the-derivative/slopes.py`.

### 1. A slope: how much the output moves per unit of input

A **function** is a rule that turns an input into an output. f(x) = x³ (x times x times x) turns 2 into 8 and 3 into 27. Read "f(x)" as "f of x": the output of f for the input x.

A **slope** says how much the output changes for each unit of change of the input. A taxi that charges 2 reais per kilometre has a slope of 2 reais per km: ride one more km, pay 2 more. For a straight line the slope is the same everywhere. For a curve, it depends on where you stand: a hill path is flat at the bottom and steep near the top.

**A real slope from the shop.** We took the 112,096 order items whose seller and customer both have a known map position, measured the distance between them, put the items into distance bands and averaged the delivery fee (Olist's `freight_value`, in Brazilian reais) in each band:

| Distance band | Items | Average distance | Average fee | Slope to the next band |
|---|---|---|---|---|
| 0–100 km | 20,998 | 39.9 km | 11.76 | 3.24 reais per 100 km |
| 100–250 km | 10,936 | 166.9 km | 15.87 | 1.62 |
| 250–500 km | 32,388 | 375.7 km | 19.25 | 0.58 |
| 500–750 km | 17,573 | 607.7 km | 20.60 | 0.53 |
| 750–1,000 km | 12,506 | 856.3 km | 21.92 | 1.13 |
| 1,000–1,500 km | 7,626 | 1,234.2 km | 26.20 | 1.78 |
| 1,500–2,000 km | 3,643 | 1,754.0 km | 35.48 | 0.08 |
| 2,000 km and more | 6,426 | 2,318.0 km | 35.90 | |

The slope between two points is "change of the output divided by change of the input":

> slope = (fee₂ − fee₁) ÷ (km₂ − km₁)

Read it as "the slope is the difference of the fees divided by the difference of the distances". The small numbers ₁ and ₂ name the two points. **Worked example**, the first two bands: (15.87 − 11.76) ÷ (166.9 − 39.9) = 4.11 ÷ 127.0 = **0.0324 reais per km**, which is 3.24 reais per 100 km. Between 607.7 km and 856.3 km: (21.92 − 20.60) ÷ 248.6 = 0.0053 reais per km, only **0.53 reais per 100 km**.

So the answer to Kenji's question depends on where you stand: near the start, each extra 100 km adds about 3 reais; between 600 and 850 km, only about half a real. These are averages over many different parcels (the fee also depends on the weight and on the seller), not a price list Olist published, but they show the main idea of this page: **a curve has a different slope at each point**.

### 2. The derivative: the slope at one point, with a tiny nudge

To get the slope at **one** point instead of between two far-apart points, bring the second point closer and closer: nudge the input by a tiny step and see how much the output moves. The slope that this gives, when the nudge is made tiny, is the **derivative** of the function at that point. A car's speedometer shows a derivative: how many kilometres per hour you are covering at this moment, not on average over the whole trip.

The derivative of f at x is written **f′(x)**, read "f prime of x". Measured on a computer with one nudge forward, it is the **forward difference**:

> f′(x) ≈ (f(x + h) − f(x)) ÷ h

Read it as "the derivative of f at x is about f at x plus h, minus f at x, divided by h". **h** is the size of the nudge, called the **step**; "≈" means "is about". Computing a derivative this way, from nudges instead of from a formula, is called a **numerical derivative**.

**Worked example.** f(x) = x³ at x = 2 with h = 0.1: f(2.1) = 2.1 × 2.1 × 2.1 = 9.261 and f(2) = 8, so (9.261 − 8) ÷ 0.1 = 1.261 ÷ 0.1 = **12.61**.

What is the exact answer? School algebra gives the derivative of x³ as **3x²** (you can check it below), so at x = 2 it is 3 × 4 = **12**. The forward difference was off by 0.61. A smaller step does better: h = 0.01 gave 12.0601, off by 0.06. The error shrinks **in step with h**: a step 10 times smaller, an error 10 times smaller.

Why it is off, and why 3x²: multiply out (x + h)³ = x³ + 3x²h + 3xh² + h³. Then

> (f(x + h) − f(x)) ÷ h = (3x²h + 3xh² + h³) ÷ h = 3x² + 3xh + h²

Read it as "the forward difference is 3x² plus an error of 3xh plus h squared". When h shrinks to nothing, only 3x² is left: that is the derivative. At x = 2 and h = 0.1 the error is 3 × 2 × 0.1 + 0.01 = **0.61**, exactly what we measured. The error comes from the **bend** of the curve: the forward nudge measures the slope a little to the right of x, where x³ is already steeper.

### 3. The central difference: nudge both ways

Nudge once up and once down, and divide by the distance between the two points, 2h. This is the **central difference**:

> f′(x) ≈ (f(x + h) − f(x − h)) ÷ (2 × h)

Read it as "the derivative is about f at x plus h, minus f at x minus h, divided by two h". **Worked example**, x³ at x = 2, h = 0.1: f(2.1) = 9.261, f(1.9) = 6.859, so (9.261 − 6.859) ÷ 0.2 = 2.402 ÷ 0.2 = **12.01**. Off by 0.01, sixty times closer than the forward difference with the same step.

Why: multiply out both sides, and the terms with h² cancel, because the curve bends up on the right as much as it bends down on the left:

> ((x + h)³ − (x − h)³) ÷ (2h) = (6x²h + 2h³) ÷ (2h) = 3x² + h²

Read it as "the central difference is 3x² plus an error of h squared". At h = 0.1 the error is 0.01. This error shrinks **with h squared**: a step 10 times smaller, an error **100 times** smaller. That is true for almost every smooth function (one without jumps or sharp corners), not only for x³. And it costs nothing extra: both differences call f twice (the forward one at x + h and at x). That is why the rest of this page, and the finished code, use the central difference.

### 4. How small should the step be? Too small loses digits

If a smaller h is better, why not take h = 0.000000000000001 (written **1e-15** in Python: 1 divided by 10 fifteen times)? We measured the error of both differences for fifteen steps, in **float64** (NumPy's usual kind of decimal number: 8 bytes, about 16 significant digits):

| Step h | Forward difference | Its error | Central difference | Its error |
|---|---|---|---|---|
| 1e-1 | 12.610000000000 | 6.1e-1 | 12.010000000000 | 1.0e-2 |
| 1e-2 | 12.060100000000 | 6.0e-2 | 12.000100000000 | 1.0e-4 |
| 1e-3 | 12.006000999998 | 6.0e-3 | 12.000000999998 | 1.0e-6 |
| 1e-4 | 12.000600010023 | 6.0e-4 | 12.000000010008 | 1.0e-8 |
| 1e-5 | 12.000060000261 | 6.0e-5 | 12.000000000212 | **2.1e-10** |
| 1e-6 | 12.000006002211 | 6.0e-6 | 12.000000000789 | 7.9e-10 |
| 1e-7 | 12.000000584322 | 5.8e-7 | 11.999999993684 | 6.3e-9 |
| 1e-8 | 11.999999927070 | **7.3e-8** | 11.999999882661 | 1.2e-7 |
| 1e-9 | 12.000000992884 | 9.9e-7 | 12.000000992884 | 9.9e-7 |
| 1e-10 | 12.000000992884 | 9.9e-7 | 12.000000992884 | 9.9e-7 |
| 1e-11 | 12.000000992884 | 9.9e-7 | 12.000000992884 | 9.9e-7 |
| 1e-12 | 12.001066806988 | 1.1e-3 | 12.001066806988 | 1.1e-3 |
| 1e-13 | 11.990408665952 | 9.6e-3 | 11.990408665952 | 9.6e-3 |
| 1e-14 | 12.256862191862 | 2.6e-1 | 12.123635428907 | 1.2e-1 |
| 1e-15 | 10.658141036402 | **1.3** | 11.990408665952 | 9.6e-3 |

(6.1e-1 means 6.1 × 0.1 = 0.61; 2.1e-10 means 0.00000000021.) Read the table from the top: the errors shrink as the theory says, the forward one 10 times per row, the central one 100 times per row. Then they **turn around**. The best central step is about **1e-5** (error 0.0000000002); the best forward step about **1e-8** (error 0.00000007), about 350 times worse than the best central one. At h = 1e-15 the forward difference says the slope is **10.66** instead of 12.

**Why tiny steps go wrong: rounding.** float64 keeps about 16 significant digits; everything after that is rounded away. Next to 8, the numbers float64 can store are **1.78e-15** apart: it cannot store anything between 8 and 8.00000000000000178. With h = 1e-13, f(x + h) and f(x − h) are both about 8, and they agree in their first 13 digits. Subtracting them cancels those 13 digits and leaves only the last three, which are mostly rounding. Dividing by the tiny 2h then magnifies that rounding into a big error. It is like measuring the thickness of one sheet of paper by measuring a stack with and without it, with a ruler marked only in millimetres: the difference is all ruler error. (The three equal rows from 1e-9 to 1e-11 are rounding too: 2 + h cannot be stored exactly, so the step the computer really took is a little different from the h it divides by.)

So there are two errors pulling in opposite directions: the **bend** error, which shrinks with h, and the **rounding** error, which grows as h shrinks. The best step is where they meet. That is why the finished code uses h = 1e-5 for the central difference and h = 1e-8 for the forward one.

**In float32 it is much worse.** **float32** is the 4-byte number with about 7 significant digits, the usual kind in PyTorch (a well-known library for neural networks). With the same function, the best central error was 8.4e-5 at h = 1e-2, about 400,000 times worse than in float64, and at h = 1e-8 both differences gave a slope of **0**: in float32, 2 + 0.00000001 rounds back to exactly 2, so f(x + h) − f(x) = 0. That is why slopes are checked in float64.

### 5. Many inputs: partial derivatives and the gradient

Most functions in machine learning take many numbers. Take a function of two inputs:

> f(x, y) = x² + 3xy

Read it as "f of x and y is x squared plus three times x times y". At (1, 2): f = 1 + 3 × 1 × 2 = **7**.

A **partial derivative** is the slope along **one** input, with the other inputs held still. Written **∂f/∂x**, read "the partial derivative of f with respect to x" (∂ is a curly d, used for "partial"). By hand, treat y as a fixed number: x² + 3xy has slope 2x + 3y along x, and slope 3x along y. At (1, 2): **∂f/∂x = 2 + 6 = 8**, **∂f/∂y = 3**. By nudging: nudge x up and down by h and keep y = 2, then do the same for y. Our code measured 8 and 3.

The **gradient** is the list of all the partial derivatives, one per input, written **∇f** (read "grad f"; ∇ is called "nabla"):

> ∇f(x, y) = (∂f/∂x, ∂f/∂y) = (2x + 3y, 3x)

At (1, 2) the gradient is the vector **(8, 3)**. For a function of a table of numbers, such as the weights of a model, the gradient is a table of the same shape: one slope per weight.

**The gradient points uphill.** Stand at (1, 2) and choose a direction, given by a vector u of length 1 (a **unit vector**). Take a tiny step that way. How fast does f rise per unit walked? The answer is the dot product of the gradient with the direction:

> slope along u = ∇f · u = |∇f| × cos(angle between ∇f and u)

Read it as "the slope in the direction u is the gradient dot u, which is the length of the gradient times the cosine of the angle between them". The cosine is 1 when the angle is 0, so the steepest way up is **straight along the gradient**, and the rise there is the gradient's length: √(8² + 3²) = √73 = **8.544**. We measured it by walking 0.001 in eight directions:

| Direction (degrees from the x axis) | 0 | 45 | 90 | 135 | 180 | 225 | 270 | 315 | **20.6**, the gradient's |
|---|---|---|---|---|---|---|---|---|---|
| Rise of f per unit walked | 8.000 | 7.778 | 3.000 | −3.536 | −8.000 | −7.778 | −3.000 | 3.536 | **8.544** |

Check one by hand: at 45 degrees, u = (0.7071, 0.7071), and 8 × 0.7071 + 3 × 0.7071 = 7.778. The opposite of the gradient (200.6 degrees) is the steepest way **down**. That is what training needs: if f is the loss, the gradient says, for every weight at once, which way and how strongly to move it to make the loss smaller. Walking downhill with it, step after step, is the subject of the next iteration, 'Gradient descent by hand', together with the **loss function** (the formula that turns a model's mistakes into the loss) and the **learning rate** (how big each step is).

**So, in plain words:** a gradient is a list of slopes, one for each input. Each slope says how much the output changes when you nudge that one input. Together they form an arrow that points in the direction where the output grows fastest, and its length says how steep that is.

### 6. The chain rule: slopes multiply along a chain

Most calculations are chains: the output of one step is the input of the next. A model takes inputs, multiplies them by weights, squeezes the sum, compares it with the truth, and gets a loss.

**An everyday chain.** A car is 2 times as fast as a bike, and a bike is 4 times as fast as a walker. Then the car is 2 × 4 = **8** times as fast as the walker. Or with money (made-up rates): if 1 dollar buys 0.9 euros and 1 euro buys 6 reais, then 1 dollar buys 0.9 × 6 = **5.4** reais. Rates along a chain **multiply**.

The **chain rule** says the same for slopes: the slope of a chain of functions is the **product of the slopes of its links**, each slope taken at the value that reaches that link. For a chain x → u → v → y:

> dy/dx = dy/dv × dv/du × du/dx

Read it as "the slope of y with respect to x is the slope of y with respect to v, times the slope of v with respect to u, times the slope of u with respect to x". dy/dx is another way to write a derivative: "the change of y per change of x".

**Worked example with numbers**, the chain we check in the practice: u = x², then v = 3u + 1, then y = √v, starting at x = 2.

| Link | Input | Output | Its slope (rule) | Its slope there |
|---|---|---|---|---|
| u = x² | 2 | 4 | 2x | 4 |
| v = 3u + 1 | 4 | 13 | 3 | 3 |
| y = √v | 13 | 3.6056 | 1 ÷ (2√v) | 0.138675 |

Product of the slopes: 4 × 3 × 0.138675 = **1.6641005887**. Nudging the whole chain with the central difference: **1.6641005887**. The exact answer worked out on paper, 6 ÷ √13: **1.6641005887**. And PyTorch's autograd (below): **1.6641005887**. Notice that the slope of √v was taken at v = 13, the value that reaches that link, not at x = 2: forgetting that is the classic mistake.

**All of deep learning rests on this rule:** a neural network is a chain of millions of simple steps, and the chain rule turns the slope of each small step into the gradient of the loss with respect to every weight. Doing that efficiently, by walking the chain backwards, is called **backpropagation**; you will build it yourself in the phase 'Backpropagation and our own autograd'.

### 7. Checking a gradient, and why nudging cannot train a model

A gradient written by hand can be wrong, and a wrong gradient does not crash: the model learns badly. A **gradient check** compares the formula with the nudged gradient. "Close" is measured with the **relative error**:

> relative error = |a − b| ÷ max(|a|, |b|)

Read it as "the size of the difference divided by the size of the larger of the two". For arrays, |a| is the length of the array seen as one long vector. Why relative: a difference of 0.01 is nothing next to 12 and enormous next to 0.02. **Worked example:** 12.01 against 12 gives 0.01 ÷ 12.01 = **0.00083**.

For f(x, y) = x² + 3xy at (1, 2), the right formula (2x + 3y, 3x) had a relative error of **7.6e-12**. A wrong one, (2x, 3x), gives (2, 3) instead of (8, 3): relative error **0.70**. Our check passes a formula when the error is at most 1e-6; in float64 a right formula usually lands far below, a wrong one far above. The phase 'Backpropagation and our own autograd' builds the full tool for networks in 'Check your gradients'.

**Autograd.** PyTorch does not nudge. Its **autograd** (automatic gradients) records every step of a calculation and then applies the chain rule backwards, step by step, to get every slope at once. For x² + 3xy at (1, 2) it gave [8.0, 3.0], the same as ours.

**Why nudging cannot train a model:** a numerical gradient needs two calls of the function per input, and each call itself touches all n inputs, so the work grows like n². We timed one gradient of f(w) = w₁³ + w₂³ + … + wₙ³ on one processor core (median of 5, three runs of the script):

| Numbers n | By nudging | PyTorch autograd |
|---|---|---|
| 10 | 0.08–0.11 ms | 0.14–0.16 ms |
| 100 | 1.1–1.4 ms | 0.13–0.16 ms |
| 1,000 | 54–59 ms | 0.13–0.17 ms |
| 10,000 | **4.9–6.1 s** | **0.22–0.27 ms** |

From 1,000 to 10,000 numbers, nudging grew like n to the power 1.96 to 2.03: quadratic. For 10 numbers nudging is even a little faster (autograd has a fixed cost of bookkeeping), but at 10,000 numbers autograd is about twenty thousand times faster. Qwen3-8B has 8 billion weights: 16 billion calls of the whole model per step. That is why nudging is for **checking**, and autograd is for **training**.

### Key terms

| Term | Meaning |
|---|---|
| **Function** | A rule that turns inputs into an output, such as f(x) = x³, which turns 2 into 8 |
| **Slope** | How much the output changes per unit of change of the input, such as 3.24 reais of delivery fee per extra 100 km |
| **Derivative** | The slope of a function at one point, with the nudge made tiny; written f′(x); the derivative of x³ at 2 is 12 |
| **Numerical derivative** | A derivative measured by nudging the input and dividing the change of the output by the nudge |
| **Step (h)** | The size of the nudge in a numerical derivative, such as 1e-5 (0.00001) |
| **Forward difference** | (f(x + h) − f(x)) ÷ h; its error shrinks in step with h |
| **Central difference** | (f(x + h) − f(x − h)) ÷ 2h; its error shrinks with h squared, so it is far more accurate for the same step |
| **Rounding error** | The digits a number format cannot keep; dividing a difference of nearly equal numbers by a tiny h magnifies it |
| **float64 / float32** | Decimal numbers of 8 bytes (about 16 digits, NumPy's usual) / 4 bytes (about 7 digits, PyTorch's usual) |
| **Partial derivative** | The slope along one input of a function of several inputs, the others held still; written ∂f/∂x |
| **Gradient** | The list of all partial derivatives, one per input; it points in the direction where the output grows fastest; written ∇f |
| **Chain rule** | The slope of a chain of functions is the product of the slopes of its links, each taken at the value reaching that link |
| **Relative error** | The size of a difference divided by the size of the numbers: \|a − b\| ÷ max(\|a\|, \|b\|) |
| **Gradient check** | Comparing a gradient from a formula (or a library) with the gradient measured by nudging, by their relative error |
| **Autograd** | A library's automatic gradients: it records a calculation and applies the chain rule backwards to get every slope at once |

### Common mistakes

- Using the forward difference by habit. The central difference costs the same two calls and was about 350 times more accurate at its best step (2.1e-10 against 7.3e-8).
- Making the step as small as possible "for accuracy". Below about 1e-5 (central, float64) the error grows again: at 1e-15 the forward difference said 10.66 instead of 12.
- Checking gradients in float32. Its 7 digits leave little room: the best central error was 8.4e-5, and at h = 1e-8 the step rounded away completely and the slope came out 0.
- Changing the caller's array while nudging, or forgetting to put each input back before nudging the next one: every later slope is then measured at the wrong point.
- Taking each link's slope at the starting x in the chain rule. Each slope belongs at the value that reaches its link: the slope of √v at v = 13, not at x = 2.
- Comparing gradients with a plain difference. 0.01 off is fine for a slope of 12 and terrible for a slope of 0.02: use the relative error.
- Reading one "reais per km" as the slope of a curve. The fee grew 3.24 reais per 100 km near the start and 0.53 between 600 and 850 km: a slope belongs to a point.
- Training with numerical gradients. At 10,000 numbers one gradient took about 5 seconds against a quarter of a millisecond with autograd, and the gap grows like n².

### Read more

- Wikipedia, [*Numerical differentiation*](https://en.wikipedia.org/wiki/Numerical_differentiation): forward and central differences, and the choice of the step against rounding.
- Wikipedia, [*Chain rule*](https://en.wikipedia.org/wiki/Chain_rule) and [*Gradient*](https://en.wikipedia.org/wiki/Gradient): the two ideas of this page, with pictures of the gradient pointing uphill.
- 3Blue1Brown, [*Essence of calculus*](https://www.3blue1brown.com/topics/calculus): short videos that show derivatives and the chain rule as pictures.
- Stanford CS231n notes, [*Neural Networks Part 3*](https://cs231n.github.io/neural-networks-3/), section "Gradient checks": why to use the centered formula, the relative error, and float64.
- PyTorch tutorial, [*Automatic differentiation with torch.autograd*](https://docs.pytorch.org/tutorials/beginner/basics/autogradqs_tutorial.html): `requires_grad`, `backward()` and `.grad`, as used in our tests.
- Python docs, [*Floating-point arithmetic: issues and limitations*](https://docs.python.org/3/tutorial/floatingpoint.html): why decimal numbers are stored only approximately.
- The paper of this phase: Charles Harris and others, [*Array programming with NumPy*](https://arxiv.org/abs/2006.10256) (Nature, 2020).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 4 reads the shop's database and changes nothing in it; it needs the database container running (`docker compose -f infra/docker-compose.yml ps` should show `orbit-postgres` as `healthy`).

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/053-slopes-the-derivative/`](../../gym/053-slopes-the-derivative/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/numbers/derivatives.py`](../../src/scratch/numbers/derivatives.py) (`src/scratch/` is the project's library of ideas built by hand). The script that prints every number of this page is [`labs/053-slopes-the-derivative/slopes.py`](../../labs/053-slopes-the-derivative/slopes.py).

### 1. Fill the three gaps (5 min)

Open [`gym/053-slopes-the-derivative/task.py`](../../gym/053-slopes-the-derivative/task.py). Its top explains every word. Three places are marked `# YOUR CODE`:

1. **`central_difference(f, x, h)`**: one line, the central difference (f(x + h) − f(x − h)) ÷ (2 × h), the measured slope of a **function** f (a rule that turns an input into an output) at x. Mind the brackets.
2. **`numerical_gradient(f, x, h)`**: the **gradient** (one slope per input). The loop goes over every position of the array, and gives you `start`, the value of that input before the nudge. Write five lines: set the input to `start + h` and call f, set it to `start - h` and call f, and store the slope. The given line after your lines puts the input back.
3. **`chain_rule(functions, slopes, x)`**: one line inside the loop, before the given line that moves `value` along the chain: multiply `total` by this link's slope, taken at `value`.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/053-slopes-the-derivative
```

Before you write anything, 13 of the 14 tests fail. Read the message of a failing test: it says what your function returned and what was expected. When you see `14 passed`, print your functions on the examples of this page, and compare your lines with [Answers: practice](#answers-practice):

```bash
uv run python gym/053-slopes-the-derivative/task.py
```

It should print 12.61 and 12.01 for the two differences with h = 0.1, the gradient `[8. 3.]`, a passing and a failing gradient check, and 1.664101 twice for the chain.

### 2. The step size, and the gradient pointing uphill (2 min)

```bash
uv run python labs/053-slopes-the-derivative/slopes.py errors
uv run python labs/053-slopes-the-derivative/slopes.py gradient
```

The first command prints the table of theory part 4 (each takes well under a second), then the same for **float32** (4-byte numbers with about 7 digits), and three facts behind it:

```
gap between float64 numbers next to 8: 1.78e-15
gap between float32 numbers next to 8: 9.54e-07
float32: is 2 + 1e-8 equal to 2? True
```

What to look at: the row where each error stops shrinking (1e-8 for the forward difference, 1e-5 for the central one), and the last rows, where the answer is wrong in the first or second digit. In float32, the row h = 1e-8 has an error of 12: the slope came out 0, because 2 + 0.00000001 rounded back to 2.

The second command measures the gradient of x² + 3xy at (1, 2), `[8. 3.]`, and walks 0.001 in eight directions. Find the biggest rise: 8.544, in the direction of the gradient (20.6 degrees), which is the gradient's length. The opposite directions give the same numbers with a minus sign. At the end, the **gradient check** (a formula compared with the nudged gradient, by their **relative error**) passes the right formula (error 7.6e-12) and catches the wrong one (0.70).

### 3. The chain rule, and PyTorch (2 min)

```bash
uv run python labs/053-slopes-the-derivative/slopes.py chain
uv run python labs/053-slopes-the-derivative/slopes.py autograd
```

The first prints the three links of the chain x² → 3u + 1 → √v at x = 2, each with the value that reaches it and its slope there, then the product of the slopes, the nudged slope and the exact 6 ÷ √13: all three are 1.6641005887.

The second asks **PyTorch** (a well-known library for neural networks) for the same gradients with its **autograd** (the part that works out gradients by itself, with the chain rule): `[8.0, 3.0]` and 1.6641005887. Then it times one gradient of n numbers, by nudging and by autograd, for n = 10 to 10,000. It takes about 40 seconds, almost all of it the 10,000 numbers by nudging (five repeats of about 5 seconds, after one warm-up). One of our three runs:

```
        n   by nudging    autograd
       10       0.08 ms    0.136 ms
      100       1.11 ms    0.133 ms
    1,000      53.85 ms    0.131 ms
   10,000    4892.72 ms    0.218 ms
nudging, from 1,000 to 10,000 numbers: time grows like n to the power 1.96
```

Your times will differ a little; the shape will not: autograd stays near a quarter of a millisecond, nudging grows a hundred times for ten times the numbers.

### 4. A real slope: the delivery fee per extra kilometre (1 min)

```bash
uv run python labs/053-slopes-the-derivative/slopes.py fee
```

It reads every order item with its delivery fee and the map positions of its customer and seller (one query, about a second), computes the distances with the helper of 'The first model, end to end', and prints the table of theory part 1. Check the first slope yourself with the theory's formula: (15.87 − 11.76) ÷ (166.9 − 39.9) × 100 = 3.24 reais per 100 km. Without the database, the script says it skipped this part.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_scratch_numbers_derivatives.py
```

[`tests/test_scratch_numbers_derivatives.py`](../../tests/test_scratch_numbers_derivatives.py) checks the finished code against two references: exact slopes worked out by hand (3x² for x³, the derivatives of √x, eˣ, ln x and sin x, and the chain on paper), and PyTorch's autograd on the processor, in float64, for a vector, for a table of weights multiplied by a vector, and for a function built from exp and log. It also checks the shape of the error table: shrinking with h and with h², the best steps at the defaults, and much worse at the tiniest steps. On our server: `16 passed` in about 6 seconds, most of it loading PyTorch.

### What you built

- The core of numerical slopes, written by you: the central difference, the gradient by nudging every input in turn, and the chain rule as a product of slopes: [`gym/053-slopes-the-derivative/task.py`](../../gym/053-slopes-the-derivative/task.py)
- The finished version in the library of ideas built by hand: both differences, the error table for many steps, partial derivatives and gradients of arrays of any shape, `compose()` and `chain_rule()`, the relative error and `gradient_check()`: [`src/scratch/numbers/derivatives.py`](../../src/scratch/numbers/derivatives.py). 'Gradient descent by hand' uses it next.
- A script that prints every number of the page: [`labs/053-slopes-the-derivative/slopes.py`](../../labs/053-slopes-the-derivative/slopes.py)
- Tests against exact formulas and PyTorch's autograd: [`tests/test_scratch_numbers_derivatives.py`](../../tests/test_scratch_numbers_derivatives.py)
- An answer for Kenji: a slope can be measured by nudging, best with the central difference and a step of about 1e-5 in float64; any gradient can be checked against it by its relative error (1e-11 for a right formula, 0.7 for a wrong one). And the delivery fee grows by about 3.24 reais per 100 km near the start, but only about 0.5 between 600 and 850 km.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **function** turns inputs into an output; a **slope** is how much the output changes per unit of change of the input; the **step h** is the size of the nudge; **float64** numbers keep about 16 digits; a **gradient** is the list of slopes of a function of several inputs, one per input.

**1.** What does the derivative of a function at a point say?

- A. How much the output changes per unit of change of the input at that point, measured with a nudge that is made tiny
- B. The largest value the function ever reaches
- C. The average of the function's outputs between two points
- D. Where the function's output equals zero

**Your answer:**

**2.** f(x) = x³ gives f(2.1) = 9.261 and f(1.9) = 6.859. What does the central difference give at x = 2 with h = 0.1?

- A. 6.86
- B. 9.26
- C. 12.00
- D. 12.01

**Your answer:**

**3.** With h = 1e-13 the central difference of x³ at 2 was 11.9904 instead of 12, far worse than with h = 1e-5. Why?

- A. The central difference only works for steps bigger than 0.001
- B. x³ has no slope at such a small scale
- C. The bend of the curve grows when h shrinks
- D. Rounding: float64 keeps about 16 digits, f(x + h) and f(x − h) agree in their first 13, the subtraction leaves mostly rounding, and dividing by the tiny 2h magnifies it

**Your answer:**

**4.** Why is the central difference far more accurate than the forward difference for the same step?

- A. It calls the function four times instead of once
- B. The curve bends as much on the right of x as on the left, so the errors of the two sides cancel: the error shrinks with h squared instead of with h
- C. It uses float32 instead of float64
- D. It divides by h instead of by 2h

**Your answer:**

**5.** What is the gradient of f(x, y) = x² + 3xy at the point (1, 2)?

- A. (2, 3)
- B. (3, 8)
- C. (8, 3)
- D. (7, 7)

**Your answer:**

**6.** At (1, 2) the gradient of x² + 3xy is (8, 3). We walked a tiny distance in eight directions and in the gradient's direction. What did we see?

- A. f rose equally fast in every direction
- B. f rose fastest along the gradient (20.6 degrees), at 8.544 per unit walked, which is the gradient's length; the opposite direction fell fastest
- C. f rose fastest along the x axis, at 8 per unit
- D. f fell in every direction, because (1, 2) is a peak

**Your answer:**

**7.** For the chain x → x² → 3u + 1 → √v at x = 2, the slopes of the links were 4, 3 and 0.1387. What does the chain rule do with them?

- A. It multiplies them: 4 × 3 × 0.1387 = 1.664, the slope of the whole chain, which nudging and PyTorch confirmed
- B. It adds them: 4 + 3 + 0.1387 = 7.14
- C. It keeps only the largest one, 4
- D. It takes their average, 2.38

**Your answer:**

**8.** One gradient of 10,000 numbers took about 5 seconds by nudging and about 0.25 ms with PyTorch's autograd (the part of PyTorch that works out gradients by itself). Why does nudging get so slow?

- A. NumPy is slower than PyTorch at multiplication
- B. Nudging calls the function twice per input, and each call touches all n inputs, so the work grows like n squared; autograd gets every slope from one pass backwards through the calculation
- C. Nudging runs in float32
- D. Autograd skips the inputs whose slope is small

**Your answer:**

**9.** A gradient check (a gradient formula compared with the gradient measured by nudging) gave a relative error (the size of the difference divided by the size of the gradients) of 7.6e-12 for the formula (2x + 3y, 3x) and 0.70 for (2x, 3x). What does that mean?

- A. Both formulas are right, because both errors are below 1
- B. The nudged gradient is wrong
- C. The second formula is right and the first is too exact
- D. The first formula agrees with the nudged gradient to about 11 digits, so it is right; the second is off by 70% of the gradient's size, so it is wrong

**Your answer:**

**10.** In the shop, the average delivery fee grew 3.24 reais per 100 km between the first two distance bands and 0.53 between 607.7 and 856.3 km. What does that show?

- A. The data is wrong, because a slope must be the same everywhere
- B. Far deliveries are cheaper than near ones
- C. The fee curve has a different slope at different distances: steep near the start, flatter in the middle; one "reais per km" can only be an average over a stretch
- D. The slope of the fee is 3.77 reais per 100 km, the sum of the two

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Derivative:** the slope of a function at one point: how much the output changes per tiny nudge of the input.
- **Gradient:** the list of slopes of a function of many inputs, one per input.
- **Chain rule:** the slope of a chain of functions is the product of the slopes of its links.
- **Autograd:** the part of a library such as PyTorch that works out gradients by itself, with the chain rule.

### Machine learning

**1. What is a gradient, in plain words?**

*Think of a list of slopes, one per input; of the arrow it makes, which points uphill; and of what training does with it.*

**2. How do you compute a derivative numerically? Which formula, and which step size?**

*Think of the forward and the central difference, of the bend error and the rounding error, and of the table with fifteen steps.*

**3. Explain the chain rule. Why does deep learning depend on it?**

*Think of rates that multiply (car, bike, walker), of the three links with their slopes, and of a network as a long chain.*

**4. How would you check that a gradient you wrote by hand is right?**

*Think of nudging each input, of the relative error and its thresholds, and of float64.*

**5. Why do libraries use autograd and not numerical gradients to train models?**

*Think of two calls per input, of 5 seconds against a quarter of a millisecond, and of 8 billion weights.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the derivative is the ground under bank questions of later iterations, such as 'Gradient descent by hand' (the learning rate), 'Backpropagation with pen and paper' (backpropagation and the chain rule) and 'Check your gradients' (verifying a backward pass).

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 053 | [Slopes: the derivative](phase-05-numbers-and-gradients/053-slopes-the-derivative.md) | Scratch | 6/10 | 9/10 | 2027-02-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 and 3 of the practice (put the next free number in the first column). Two rows, each with what it was compared with:

```
| N | 053 · Slopes: the derivative | Slope of x³ at x = 2, central difference at its best step (h = 1e-5, float64), scratch.numbers.derivatives | error 2.1e-10 | forward difference at its best step (h = 1e-8): error 7.3e-8 | `uv run python labs/053-slopes-the-derivative/slopes.py errors` |
| N | 053 · Slopes: the derivative | One gradient of 10,000 numbers by nudging (numerical_gradient), one core, median of 5 | 4.9 s | PyTorch 2.14 autograd: 0.22 ms | `uv run python labs/053-slopes-the-derivative/slopes.py autograd` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 053: slopes, the derivative"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Embeddings: meaning as numbers', theory part 4. |v| = √(6² + 8²) = √(36 + 64) = √100 = 10: Pythagoras' rule, the long side of a right triangle with sides 6 and 8. This page uses the same length for the gradient: (8, 3) has length √73 = 8.544, the steepest rise.
*Why not the others:* A: 7 is the average of 6 and 8, not a length. C: 14 adds the numbers without squaring. D: 48 multiplies them.

**2. C.** Taught in 'Embeddings: meaning as numbers', theory part 4. Dividing by the length keeps the direction and makes the length 1: (3, 4) has length 5 and becomes (0.6, 0.8). This page uses directions of length 1 when it walks around a point to find the steepest way up.
*Why not the others:* A: normalizing does not change the order of the numbers. B: negative numbers stay negative; their direction matters. D: that is dividing by the sum, which makes the numbers add up to 1, not the length.

**3. A.** Taught in 'Embeddings: meaning as numbers', theory parts 3 and 5. The dot product mixes two things, how much two vectors point the same way and how long they are; dividing by both lengths leaves only the direction. Cos(angle) comes back on this page: the slope in a direction is the gradient's length times the cosine of the angle to it.
*Why not the others:* B: dividing adds work; it is about meaning, not speed. C: the cosine can still be negative (−1 for opposite directions). D: the dot product works for vectors of any length.

**4. C.** Taught in 'How a language model works', theory part 2. Training nudges every parameter a tiny step in the direction that makes the average loss smaller, batch after batch. That direction is the gradient of the loss, which this page teaches you to measure.
*Why not the others:* A: the model has no store of sentences; its knowledge is spread over the parameters. B: counting word pairs is an old kind of model, not how a transformer learns. D: random tries cannot find good values among billions of numbers.

**5. A.** Taught in 'How a language model works', theory part 2. −ln(1) = 0: a chance near 100% gives a loss near 0, no surprise; " fox" after "quick brown" had p = 0.998 and a loss of 0.002. A tiny chance gives a big loss.
*Why not the others:* B: a chance near 0 gives a huge loss (p = 0.000066 gave 9.63). C: the loss of one token says nothing about whether training goes on. D: the position of the token does not decide its loss.

**6. A.** Taught in 'The first model, end to end', theory part 3. A logistic regression multiplies each input by a learned weight, adds up and squeezes the total into 0 to 1. Learning those weights means following the slope of the error with respect to each weight, which is where this page leads ('Logistic regression by hand' later does it in full).
*Why not the others:* B: that is a nearest-neighbor method. C: no language model is involved. D: that would be a simple rule per band, not a model with weights.

**7. B.** Taught in 'The first model, end to end', theory part 4. `fit(inputs, labels)` is training: finding the rule in examples with known labels, like practising with the solutions. `predict(inputs)` is inference: using the rule on new examples. Inside `fit`, the solver used slopes to find the weights in 9 rounds.
*Why not the others:* A: cleaning is a separate step (the pipeline's fill and scale steps), and `predict` does not train. C: they do different jobs. D: column checks happen in both, and the score is computed separately.

**8. D.** Taught in 'How fast is your code?', theory part 4. Quadratic means time ∝ n²: 10 times bigger, 10² = 100 times longer (the two loops went from 19.1 ms to 2,778 ms, 145 times). This page measured the numerical gradient growing the same way: 54 ms for 1,000 numbers, about 5 s for 10,000.
*Why not the others:* A: that would be a much slower growth than linear. B: 10 times is linear growth, n to the power 1. C: 20 times matches no usual shape.

**9. D.** Taught in 'Search by meaning in NumPy', theory part 4. Python pays tens of nanoseconds of bookkeeping for every single operation; NumPy's compiled loop knows every item's type in advance and uses wide processor instructions. This page's numerical gradient is a Python loop over the inputs, which is one reason it is slow.
*Why not the others:* A: both computed every product, and a check confirmed the same scores. B: NumPy runs on the processor only. C: both give the same numbers.

**10. B.** Taught in 'Setup and first LLM call', theory part 3. Precision is how many digits are kept (fp32 about 7, fp16 about 3); range is how big a number can get. This page sees precision at work: float32's 7 digits made the best numerical slope about 400,000 times worse than float64's 16.
*Why not the others:* A: that is the range. C: speed depends on the hardware (Tensor Cores for fp16), not on the definition of precision. D: all these floating-point formats can be negative.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The derivative is the slope at one point: the change of the output per unit change of the input, when the nudge is made tiny. A speedometer shows one: the speed at this moment, not the average of the trip. For x³ at x = 2 it is 12.
*Why not the others:* B: the largest value is a maximum, another idea. C: an average over two far points is the slope between them (like our fee bands), not the slope at one point. D: that is a root (a zero) of the function.

**2. D.** (9.261 − 6.859) ÷ (2 × 0.1) = 2.402 ÷ 0.2 = 12.01. The exact slope is 12, so the error is 0.01 = h², as the algebra of theory part 3 says.
*Why not the others:* A and B: these are f(1.9) and f(2.1) themselves, not a slope. C: 12 is the exact derivative; the central difference with h = 0.1 is 0.01 above it.

**3. D.** Rounding error. float64 numbers next to 8 are 1.78e-15 apart, so f(2 + h) and f(2 − h) share their first 13 digits; the subtraction cancels them, what is left is mostly rounding, and dividing by 2h = 2e-13 magnifies it to an error of about 0.01. At h = 1e-5 the error was 2.1e-10.
*Why not the others:* A: steps down to about 1e-7 worked very well. B: x³ has a slope everywhere (3x²). C: the bend error shrinks as h shrinks; it is the rounding error that grows.

**4. B.** Multiplied out, the forward difference of x³ is 3x² + 3xh + h² (error about 6h at x = 2), the central one 3x² + h² (error h²): the h term cancels between the two sides. A step 10 times smaller makes the central error 100 times smaller.
*Why not the others:* A: both use two calls of the function. C: both ran in float64; float32 made everything worse. D: the central difference divides by 2h, because its two points are 2h apart.

**5. C.** ∂f/∂x = 2x + 3y = 2 + 6 = 8 and ∂f/∂y = 3x = 3, so the gradient is (8, 3). Our numerical_gradient and PyTorch both gave [8, 3].
*Why not the others:* A: (2, 3) is the wrong formula (2x, 3x), which forgets the 3y in the slope along x. B: the right numbers in the wrong order: the first slope belongs to x. D: 7 is the value f(1, 2), not a slope.

**6. B.** The slope in a direction u is ∇f · u = |∇f| × cos(angle), largest when the angle is 0. Along the gradient f rose 8.544 per unit, which is √(8² + 3²); along the x axis 8; at 45 degrees 7.778. The opposite direction fell at −8.544: the way downhill that 'Gradient descent by hand' uses.
*Why not the others:* A: the rises ran from −8 to 8.544. C: 8 along x is less than 8.544 along the gradient. D: f rose in half of the directions.

**7. A.** The chain rule multiplies the slopes of the links, each taken at the value that reaches it: 4 (x² at 2), 3, and 0.1387 (√v at 13). The product, 1.6641005887, equals the nudged slope, the exact 6 ÷ √13 and PyTorch's autograd.
*Why not the others:* B: slopes along a chain multiply, like rates (a car 2 times a bike, a bike 4 times a walker: 8, not 6). C and D: every link changes the slope, so none can be dropped or averaged.

**8. B.** 2n calls, each of size n: about 2n² steps of work. The measured exponent from 1,000 to 10,000 numbers was 1.96 to 2.03. Autograd records the calculation once and walks it backwards with the chain rule, so its cost stays close to one more pass: 0.13 to 0.27 ms for every n we tried.
*Why not the others:* A: for 10 numbers nudging was even faster than autograd. C: the nudging ran in float64. D: autograd computes every slope, small ones too.

**9. D.** A relative error of 7.6e-12 means the two gradients agree to about 11 digits: the formula is right. 0.70 means the difference is 70% of the gradient's size: (2, 3) against (8, 3). The check passes formulas at or below 1e-6.
*Why not the others:* A: below 1 is far too loose; the threshold is 1e-6. B: the nudged gradient matched the right formula and PyTorch to 11 digits. C: a smaller error is better; 0.70 is far off.

**10. C.** A slope belongs to a point. The fee rises fast over the first 100 km and slowly between 600 and 850 km, so "how much does an extra km cost" depends on where you stand. A slope between two far-apart points is an average over the stretch, the way a trip's average speed hides where you drove fast.
*Why not the others:* A: only straight lines have the same slope everywhere. B: both slopes are positive: farther always costs more on average. D: slopes of different stretches do not add up to a slope.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is a gradient, in plain words?

- A **gradient** is a list of slopes, one for each input of a function. Each one, a **partial derivative**, says how much the output changes when you nudge that one input a tiny bit and keep the others still. For f(x, y) = x² + 3xy at (1, 2) it is (8, 3): nudging x moves f 8 times as much as the nudge, nudging y 3 times.
- Together the slopes form a vector that points in the **direction of steepest ascent**, and its length is how steep that is. Walking around (1, 2), f rose fastest along (8, 3), at √73 = 8.544 per unit, because the slope in a direction u is ∇f · u = |∇f| cos θ.
- In machine learning, the function is the **loss** and the inputs are the model's **weights**. The gradient of the loss tells, for every weight at once, which way to move it and how much it matters. Moving against the gradient makes the loss smaller: that is **gradient descent**.
- It has the same shape as the parameters: a weight matrix of shape (3, 4) has a gradient of shape (3, 4).

#### 2. How do you compute a derivative numerically? Which formula, and which step size?

- **Forward difference:** (f(x + h) − f(x)) ÷ h, **truncation error** (the error from the bend of the curve) of order h. **Central difference:** (f(x + h) − f(x − h)) ÷ 2h, error of order h², because the h² terms of the **Taylor expansion** (writing f near x as a sum of powers of h, as theory parts 2 and 3 did for x³) cancel. Same cost (two calls), so use the central one.
- The step is a trade-off between truncation error, which shrinks with h, and **rounding error** (catastrophic cancellation: subtracting nearly equal numbers), which grows like ε ÷ h, where ε ≈ 1e-16 is the precision of float64.
- Measured on x³ at x = 2: central best near h = 1e-5 (error 2.1e-10), forward best near 1e-8 (7.3e-8); at h = 1e-15 the forward difference gave 10.66 instead of 12. The rules of thumb are h ≈ √ε ≈ 1e-8 for forward and h ≈ ε^(1/3) ≈ 1e-5 for central, scaled by the size of x.
- Use **float64**. In float32 the best central error was 8.4e-5, and at h = 1e-8 the step rounded away entirely (slope 0).

#### 3. Explain the chain rule. Why does deep learning depend on it?

- For a composition y = f(g(x)), dy/dx = f′(g(x)) × g′(x): the slope of the outer function, taken **at the inner function's output**, times the slope of the inner one. For a longer chain, multiply all the local slopes: dy/dx = dy/dv × dv/du × du/dx.
- Example: x² → 3u + 1 → √v at x = 2: local slopes 4, 3 and 1 ÷ (2√13) = 0.1387; product 1.6641, equal to the nudged slope, to 6 ÷ √13 and to PyTorch.
- A neural network is a composition of many simple functions (matrix multiplications, **activations**, which are the bends between layers, and a loss). The chain rule gives the gradient of the loss with respect to every weight from the local derivatives of each step. **Backpropagation** applies it from the loss backwards, reusing each partial product, so all gradients cost about as much as one or two forward passes. That is how autograd in PyTorch works.
- With several paths from a weight to the loss, the contributions of the paths add up (the multivariable chain rule).

#### 4. How would you check that a gradient you wrote by hand is right?

- A **gradient check**: compute the gradient numerically with the central difference, nudging each parameter by h ≈ 1e-5 in float64, and compare with the analytic one by **relative error** |a − b| ÷ max(|a|, |b|).
- Thresholds: around 1e-7 or below is right; 1e-4 or above is very likely a bug. Our right formula gave 7.6e-12, a wrong one 0.70.
- Practical points: use float64; check at a random point, not at zeros or symmetric values that can hide bugs; check on a small model or a few random coordinates, because the full check costs two passes per parameter; switch off randomness during the check (such as **dropout**, which switches off random parts of a network while it trains); watch for points where the function has a kink, where nudges give wrong slopes.

#### 5. Why do libraries use autograd and not numerical gradients to train models?

- **Cost:** a numerical gradient needs 2 evaluations of the whole function per parameter, so O(n) passes of O(n) work. We measured 4.9 to 6.1 s for 10,000 numbers against 0.22 to 0.27 ms for PyTorch's autograd, and the gap grows like n². An 8-billion-parameter model would need 16 billion forward passes per step.
- **Accuracy:** numerical gradients carry truncation and rounding error (about 1e-10 at best in float64, much worse in float32 or fp16); **reverse-mode automatic differentiation** (autograd that walks the calculation backwards) is exact up to normal rounding.
- **Autograd** records the operations of the forward pass in a graph and applies the chain rule backwards: the cost is a small constant times one forward pass, whatever the number of parameters.
- Numerical gradients remain the tool to **test** autograd and hand-written backward passes.

### Answers: practice

The three gaps of `gym/053-slopes-the-derivative/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `central_difference()`, instead of `return 0.0`:

```python
    return (f(x + h) - f(x - h)) / (2 * h)
```

Both brackets matter. Without the first pair, Python divides only f(x − h); without the second, `/ 2 * h` divides by 2 and then **multiplies** by h. The test with x³ at 2 and h = 0.1 expects 12.01.

**Gap 2**, in `numerical_gradient()`, inside the loop, between `start = point[index]` and the given line that puts the input back:

```python
        point[index] = start + h  # one step up
        up = f(point)
        point[index] = start - h  # one step down
        down = f(point)
        gradient[index] = (up - down) / (2 * h)
```

Set the input to `start - h` from `start`, not by subtracting h from the nudged value, or the down step lands at `start` instead of h below it. The given line `point[index] = start` then restores the input, so the next input is nudged from the real point; and because `point` is a copy, the caller's array never changes. `np.ndindex` makes the same loop work for a vector and for a table of weights.

**Gap 3**, in `chain_rule()`, inside the loop, before the given line `value = function(value)`:

```python
        total *= slope(value)  # this link's slope, where the chain is now
```

The order is the point of the rule. Taken before the move, `slope(value)` is the slope of this link at its own input: 2x at x = 2, then 3, then 1 ÷ (2√v) at v = 13. After the move, each slope would be taken at the next value, and the test `test_chain_rule_takes_each_slope_where_the_chain_is` fails. The finished version, with a check that every function has its slope, is `chain_rule()` in [`src/scratch/numbers/derivatives.py`](../../src/scratch/numbers/derivatives.py).

---

<!-- nav:start -->
**Previous:** [052 · Drill: running totals](052-drill-running-totals.md) · **Next:** [054 · Gradient descent by hand](054-gradient-descent-by-hand.md) · [Phase 05: Numbers, vectors and gradients](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *A model learns with ten lines of math that you wrote yourself.* (Gradient descent by hand, the next iteration)
<!-- nav:end -->
