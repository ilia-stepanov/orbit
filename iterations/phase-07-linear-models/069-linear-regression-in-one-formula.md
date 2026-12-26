# 069 · Linear regression in one formula

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** predict how many days an Orbit parcel takes, from the distance it travels and its weight, by drawing the best straight line through 77,453 real orders. Find that line with one formula instead of a search, write the formula yourself in NumPy, check it against scikit-learn, and score it on the newest orders next to a baseline. Then break it on purpose: give it two columns that say almost the same thing, and watch its weights explode while its predictions do not move.

**You will learn:** what linear regression is, and what its weights and its bias (intercept) mean, read in days; the mean squared error and its square root, with a worked example, and the baseline that always predicts the average; how the bias becomes one more weight with a column of ones; where the formula comes from (the bottom of a bowl, where every slope is zero) and what its equations say (the errors add up to zero and stand at a right angle to every column); the normal equation (Xᵀ X) w = Xᵀ y, solved by hand for three orders; why a computer solves it instead of inverting a matrix (2 times faster and up to 100 million times more exact, measured); what the line says about the shop (6.66 days per 1,000 km, test error 6.98 days against 7.58 for the average); what two near-copies of one column do to the weights, and the condition number that warns about it; and what the formula costs as the columns grow, so you can say when not to use it.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Vector and dot product:** a vector is an ordered list of numbers, such as (4, 300, 10); the dot product of two vectors multiplies them number by number and adds up: (1, 2) · (3, 4) = 3 + 8 = 11. A dot product of 0 means the two vectors stand at a right angle ('Vectors: lists of numbers with a direction').
- **Matrix, shape, matrix product:** a matrix is a table of numbers; its shape n × m means n rows and m columns; `A @ B` is the matrix product, and (n × m) · (m × p) gives (n × p) ('Matrices: tables that transform').
- **Transpose, identity, inverse:** Aᵀ is A with rows and columns swapped; the identity I has 1 on its diagonal and 0 elsewhere and changes nothing; the inverse of A is the matrix whose product with A is I ('Matrices: tables that transform').
- **Derivative, gradient:** the derivative is the slope of a function at a point, how much the output moves per unit of input; the gradient is the list of slopes, one per input, and points uphill ('Slopes: the derivative').
- **Loss, gradient descent, learning rate:** a loss is one number that says how bad a choice is; gradient descent finds its lowest point by small steps against the gradient; the learning rate η is the size of those steps ('Gradient descent by hand').
- **Mean and variance:** the mean is the average; the variance is the average squared distance of the values from their mean ('Randomness you can repeat').
- **Training set, test set, baseline:** the model learns from the training set (orders bought before 1 June 2018) and is scored once on the test set (the newer orders); a baseline is the simplest possible prediction, which a model must beat ('The first prediction', 'Look before you model').
- **NumPy, float64:** NumPy is the Python library for fast math on arrays of numbers; float64 is its usual number type, 8 bytes with about 16 correct digits.
- **pytest:** the tool that runs tests, small functions that check that code gives the right answers.

> **From Priya, head of the shop:** At checkout we show every shopper a delivery date, and it is far too careful: the shop promises 24 days in the middle case, and the parcel arrives in about 10. Shoppers who read "24 days" leave. Before anyone builds something clever, I want the simplest honest answer: a formula that turns the distance and the weight of a parcel into a number of days, how far off it is, and whether it beats guessing the average.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your line on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Matrices: tables that transform', whose shapes, inverse and costs this page uses at every step; one from 'Vectors: lists of numbers with a direction', because a line is a dot product; two from 'Gradient descent by hand', the other way to find a line; one from 'The first model, end to end'. Two come from further back: the best straight line of 'How fast is your code?' and a day of 23 hours from 'Time, dates and missing days'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 069` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **matrix** is a table of numbers, and its **shape** n × m means n rows and m columns; `@` is NumPy's matrix product; a **vector** is a list of numbers; ms is a millisecond, a thousandth of a second.

**1.** *(review: 'Matrices: tables that transform')* A table holds 18,525 orders, one per row, and 3 numbers about each order in its columns. It is multiplied by a vector of 3 numbers: `table @ w`. What comes out?

- A. A vector of 3 numbers
- B. A table of 18,525 × 3 numbers
- C. A vector of 18,525 numbers: one per order, each the dot product of that order's row with w
- D. An error, because 18,525 is not 3

**Your answer:**

**2.** *(review: 'Matrices: tables that transform')* R(90°) is the matrix that turns the points of a plane by 90° around (0, 0). Which matrix is its inverse, and what is their product?

- A. R(−90°), the turn back: R(−90°) R(90°) = I, the identity, which changes nothing
- B. R(180°): two turns cancel out
- C. R(90°) itself: R(90°) R(90°) = I
- D. The matrix with every number of R(90°) turned into 1 divided by that number

**Your answer:**

**3.** *(review: 'Matrices: tables that transform')* The product of two 2,000 × 2,000 matrices took 10.5 ms in float32 and 22.2 ms in float64. What did float32 give up for that speed?

- A. Nothing: both give exactly the same numbers
- B. The ability to hold negative numbers
- C. Correct digits: about 7 instead of about 16; the largest difference between the two results was 0.0001
- D. Half of the multiplications, which it skips

**Your answer:**

**4.** *(review: 'Matrices: tables that transform')* NumPy multiplied two 2,000 × 2,000 matrices in 21.7 ms. About how long should two 4,000 × 4,000 matrices take?

- A. About 43 ms
- B. About 87 ms
- C. About 174 ms
- D. About 347 ms

**Your answer:**

**5.** *(review: 'Vectors: lists of numbers with a direction')* A model scores a customer as 0.5 × orders + 0.02 × money spent − 0.1 × days away. What is the score of a customer with 4 orders, R$ 300 spent and 10 days away?

- A. 5
- B. 7
- C. 9
- D. 314

**Your answer:**

**6.** *(review: 'Gradient descent by hand')* Gradient descent (small steps against the slope, each step the learning rate η times the slope) on a bowl a × (x − m)², a times as steep as (x − m)², flies away (diverges) when η is above 1 ÷ a. For a bowl ten times as steep, a = 10, above which learning rate does it diverge?

- A. 0.01
- B. 0.1
- C. 1
- D. 10

**Your answer:**

**7.** *(review: 'Gradient descent by hand')* Walking downhill on the mean squared error of Sam's ten delivery fees, L(c) = the average of (fee − c)², stopped at c = 15.658 reais, the average fee, with the loss L = 17.1476. What are 17.1476 and its square root, 4.14 reais?

- A. The variance of the fees (their average squared distance from their average) and the size of a typical miss of the best single fee, in reais
- B. The number of steps and the learning rate
- C. The largest fee and the smallest fee
- D. The slope at the bottom and its square root

**Your answer:**

**8.** *(review: 'The first model, end to end')* `StandardScaler` (scikit-learn's step that puts columns on the same scale) learned an average distance of 608.58 km and a spread (standard deviation) of 591.79 km on the training orders. What does it turn the distance of an order to Recife, 2,130 km, into?

- A. 0.29
- B. 1.00
- C. 2.13
- D. 2.57

**Your answer:**

**9.** *(review: 'How fast is your code?')* The best straight line through several points (the one with the smallest sum of squared vertical distances, **least squares**) has the slope k = Σ (x − x̄)(y − ȳ) ÷ Σ (x − x̄)², where x̄ and ȳ are the means and Σ means "add up over all points". What is k for the three points (1, 2), (2, 4) and (3, 4)?

- A. 0
- B. 0.67
- C. 0.8
- D. 1

**Your answer:**

**10.** *(review: 'Time, dates and missing days')* The shop's times are clock times in São Paulo, stored without a time zone. On the shop's clock, how long did 15 October 2017 last, and why?

- A. 24 hours, like every day
- B. 23 hours: summer time began, and the clocks jumped from midnight to 01:00; so a length of time computed from two clock times across that night is one hour too long
- C. 25 hours: the clocks went back one hour
- D. 0 hours: the day did not exist

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a straight line that predicts a number is, how to measure its mistakes, the one formula that finds the best line, how a computer should solve it, what it says about Orbit's parcels, what goes wrong when two columns say the same thing, and what the formula costs. Every new word is explained the first time it appears.

### 1. A line that predicts a number

The late-delivery model of 'The first model, end to end' answered a yes/no question: will this order be late? Priya's question asks for a **number**: how many days will this parcel take? Predicting a number is called **regression** (predicting one of a few answers, such as yes or no, is called **classification**). The number we predict is the **target**; here it is `delivery_days`, the time from the purchase to the moment the customer got the parcel.

The oldest way to predict a number is **linear regression**: multiply each input by a number, add them up, and add a starting number. With one input x (the distance), it is a straight line:

> ŷ = b + w × x

Read it as "y-hat equals b plus w times x". **ŷ** ("y-hat", the hat means "predicted") is the prediction; **x** is the input; **w** is the **weight**, how much the prediction grows per unit of x; **b** is the **bias**, also called the **intercept**, the prediction when x is 0 (where the line crosses the vertical axis). An everyday line: a taxi that charges R$ 5 to start and R$ 2 per km has b = 5 and w = 2; a ride of 10 km costs 5 + 2 × 10 = R$ 25.

With two inputs, distance in km and weight in kg, the line becomes a flat sheet over the floor of distances and weights (a **plane**), but the rule is the same: one weight per input.

> ŷ = b + w₁ × x₁ + w₂ × x₂

Read it as "the prediction is the bias, plus the first weight times the first input, plus the second weight times the second input". **This is the line we found for the shop** (part 6):

> days = 9.08 + 0.00666 × km + 0.139 × kg

**Worked example**, a real order of the test set: 2,493 km and 3.35 kg. 9.08 + 0.00666 × 2,493 + 0.139 × 3.35 = 9.08 + 16.60 + 0.47 = **26.2 days**. The parcel took 24.9 days. Each number reads in days: a starting 9.08 days that every parcel gets whatever its distance and weight (in real life: payment, packing, handing over to the carrier, and everything else the line does not see), 0.00666 days per km (6.66 days per 1,000 km), 0.139 days per kg. Linear regression is loved for exactly this: its weights can be read aloud. What they really say about the world, and where that reading misleads, is the subject of 'What the weights mean'.

### 2. How wrong is a line? The mean squared error

Many lines can be drawn through the same points. To choose the best one we need a number that says how wrong a line is. For each order, the **error** (also called the **residual**) is prediction minus truth, ŷᵢ − yᵢ. The **mean squared error** (MSE) squares every error and takes the average:

> MSE = ((ŷ₁ − y₁)² + (ŷ₂ − y₂)² + … + (ŷₙ − yₙ)²) ÷ n

Read it as "the MSE is the sum, over all n orders, of the prediction minus the truth, squared, divided by the number of orders". The small numbers ₁, ₂, … ₙ count the orders; yᵢ is the true number of days of order i, ŷᵢ the predicted one.

**Worked example: three orders.** We keep these three made-up orders for the whole page. The distance is in thousands of km, so that the numbers stay small:

| Order | Distance x (thousand km) | Days y | Line ŷ = 6 + 2.5 x | Error ŷ − y | Squared |
|---|---|---|---|---|---|
| 1 | 1 | 8 | 8.5 | 0.5 | 0.25 |
| 2 | 2 | 12 | 11.0 | −1.0 | 1.00 |
| 3 | 3 | 13 | 13.5 | 0.5 | 0.25 |

MSE = (0.25 + 1.00 + 0.25) ÷ 3 = **0.5**. Part 4 shows that 6 + 2.5 x is the best line for these three orders: no other line has a smaller MSE.

**Why square the errors?** Three reasons. A plain average of the errors would let +5 and −5 cancel out to a perfect 0. Squaring makes a big error count much more than a small one: one parcel 10 days off costs 100, as much as a hundred parcels 1 day off. And the squares give a smooth bowl with one bottom and a formula for it (part 4). Other ways to punish errors (the absolute error, and others) change what the line cares about; they are compared in 'Losses: how a model is punished'.

**Back in days: the RMSE.** The MSE is in days² ("days squared"), which nobody can picture. Its square root, the **root mean squared error** (RMSE), is in days again:

> RMSE = √MSE

Read it as "the RMSE is the square root of the MSE". For the three orders, √0.5 = **0.71 days**: a typical size of an error. For the shop, our line's test RMSE is 6.98 days (part 6).

**The baseline: always predict the average.** The simplest prediction of a number is the same number for every order: the average of the training orders, 13.49 days. As Sam's fee showed in 'Gradient descent by hand', the average is the best single number under the MSE, and its MSE on the training orders is the average squared distance from the mean, the **variance** of 'Randomness you can repeat': 100.25 days², an RMSE of 10.01 days. A line is worth something only if its MSE is clearly below that of the average, on orders it has never seen.

### 3. Many inputs: the bias becomes one more weight

With n orders and d inputs, write the inputs as a matrix with one order per row, and put **a column of ones in front**. That matrix is called **X**; the column of ones is the **bias column**. For the three orders:

```
      ones  distance            days          weights
X = [[ 1,    1 ],          y = [ 8,         w = [ b ]      (b = bias, w₁ = weight of the distance)
     [ 1,    2 ],                12,              [ w₁ ]
     [ 1,    3 ]]                13 ]
```

Now every prediction is a dot product of a row with w = (b, w₁): order 2 gives 1 × b + 2 × w₁. All predictions at once are a matrix times a vector, as in 'Matrices: tables that transform':

> ŷ = X w

Read it as "the predictions are X times w". Shapes: (n × (d + 1)) · (d + 1) = n, one prediction per order. The trick of the ones turns the bias into one more weight, so one formula finds them all. For the shop, X has 77,453 rows and 3 columns (ones, km, kg).

### 4. The one formula: the normal equation

The MSE depends on the weights. Picture it as a landscape: for every possible pair (b, w₁), the height is the MSE of that line. Because the errors are squared, the landscape is a **bowl**: high far away, with one lowest point. The best line is the bottom of the bowl. At the bottom of a smooth bowl the ground is flat: **the slope is zero in every direction**, so every partial derivative (the slope along one weight, from 'Slopes: the derivative') is zero.

**The slopes of the MSE.** Take the slope along w₁. Each term (ŷᵢ − yᵢ)² is a square; by the chain rule of 'Slopes: the derivative', its slope is 2 × (ŷᵢ − yᵢ) times the slope of ŷᵢ = b + w₁ xᵢ along w₁, which is xᵢ. Along b, the slope of ŷᵢ is 1. So:

> slope along w₁ = (2 ÷ n) × Σ (ŷᵢ − yᵢ) × xᵢ        slope along b = (2 ÷ n) × Σ (ŷᵢ − yᵢ) × 1

Read them as "the slope along w₁ is two over n times the sum of each error times its input; the slope along b is two over n times the sum of the errors". Σ (sigma) means "add up over all orders". For all weights at once, in matrices, the gradient of the MSE is

> ∇MSE = (2 ÷ n) × Xᵀ (X w − y)

Read it as "the gradient of the MSE is two over n, times X transposed, times the errors X w minus y". Xᵀ (X w − y) is one dot product per column of X: the column of ones with the errors (their sum), the distance column with the errors, and so on.

**Set the slopes to zero.** At the bottom, Xᵀ (X w − y) = 0. Multiply out and move Xᵀ y to the other side:

> (Xᵀ X) w = Xᵀ y

Read it as "X transposed times X, times w, equals X transposed times y". This is the **normal equation**. Xᵀ X is a small square table, (d + 1) × (d + 1), whatever the number of orders: every column of X dotted with every column. Xᵀ y is d + 1 numbers: every column dotted with the targets. Solving it gives w in one go, with no search: a **closed-form solution**, an answer given by a formula in a fixed number of steps.

**Worked example: the three orders.**

```
Xᵀ X = [[1+1+1,  1+2+3 ],   = [[ 3,  6 ],        Xᵀ y = [ 8 + 12 + 13      ]  = [ 33 ]
        [1+2+3,  1+4+9 ]]      [ 6, 14 ]]               [ 8 + 2×12 + 3×13 ]     [ 71 ]
```

So the normal equation is two ordinary equations, solved as at school:

```
3 b +  6 w₁ = 33     ->  b = 11 − 2 w₁           (divide by 3, move 2 w₁ over)
6 b + 14 w₁ = 71     ->  6 (11 − 2 w₁) + 14 w₁ = 71  ->  66 + 2 w₁ = 71  ->  w₁ = 2.5, b = 6
```

The best line is **ŷ = 6 + 2.5 x**, the line of part 2, MSE 0.5. Check with the slope formula of 'How fast is your code?': x̄ = 2, ȳ = 11, k = ((−1)(−3) + 0 × 1 + 1 × 2) ÷ ((−1)² + 0² + 1²) = 5 ÷ 2 = 2.5, and the bias is ȳ − k × x̄ = 11 − 5 = 6. That old formula is the normal equation for one input.

**What the equations say.** Each row of (Xᵀ X) w = Xᵀ y is "the errors, dotted with one column, give 0". The column of ones says **the errors add up to zero** (the line is not too high or too low on average, on the training orders). Every other column says **the errors stand at a right angle to that column** (dot product 0, as in 'Vectors: lists of numbers with a direction'): nothing in that column is left that could still explain the errors. Our three errors are 0.5, −1, 0.5: they add up to 0, and 0.5 × 1 − 1 × 2 + 0.5 × 3 = 0. The tests of this page check exactly these two facts.

### 5. Solve it, do not invert it

On paper the normal equation is often written with the inverse: w = (Xᵀ X)⁻¹ Xᵀ y. On a computer, never compute the inverse to do this. Use a function that **solves** the equations:

- **`np.linalg.solve(A, b)`** finds w from A w = b the way you solved the two equations above: it eliminates one unknown after another. NumPy's documentation says it uses the LAPACK routine `gesv` (LAPACK is the standard library of linear algebra, built on BLAS, the basic vector and matrix functions of 'Matrices: tables that transform'); it splits A into two triangular tables (an **LU factorization**) and then solves them row by row. About d³ ÷ 3 multiplications for d unknowns.
- **The inverse** does that same splitting and then builds the whole d × d inverse, which is about three times the arithmetic, and the extra steps round more. Then it still has to multiply.

Measured on a made-up system of 2,000 equations whose answer we knew (practice step 3, part 5; medians of three runs):

| How hard the system is (condition number, part 7) | solve | inverse | Error in w: solve / inverse | Residual: solve / inverse |
|---|---|---|---|---|
| 100 (easy) | 98.9 ms | 205 ms (2.2× slower) | 1.1e-14 / 1.5e-14 | 1.1e-15 / 8.7e-15 |
| 10 billion (hard) | 96.9 ms | 164 ms (1.8× slower) | 2.2e-7 / 1.1e-6 | 1.1e-15 / **1.7e-7** |

The **residual** of the equations, |A w − b| ÷ |b|, says how well the answer fits its own equations (|v| is the length of a vector v; the same idea as the errors of part 2, for equations). On the hard system, solve's answer fits to the 15th digit, the inverse's only to the 7th: about **100 million times worse**, and its weights were 5 times further from the truth. (1.1e-14 is a short way to write 1.1 × 10⁻¹⁴, 0.000000000000011.)

**A third way: least squares on X itself.** `np.linalg.lstsq(X, y)` never forms Xᵀ X. It writes X as a turn, a stretch along each axis, and another turn (the **singular value decomposition**, SVD), and reads the answer from the stretches. It is more exact when columns nearly repeat each other (part 7), and when they repeat exactly it still gives one answer. It is slower: 3.4 s for 2,000 columns, against 0.31 s for forming Xᵀ X and solving (part 8). scikit-learn's `LinearRegression` (version 1.10, the one installed) does this: it subtracts each column's mean, then calls the `lstsq` of SciPy (a well-known library of scientific math), with its setting `tol=1e-6` passed as the cut-off below which a stretch counts as zero (we read this in its source and its help text).

Our module offers both: `LinearRegression(method="solve")` (the default, the normal equation) and `method="lstsq"`. The default agrees with scikit-learn on the shop's data to 14 decimal places (part 6), and both agree with it to 8 decimal places in the tests on made-up data.

### 6. Our line on the shop

The data comes from a new helper, [`src/orbit/models/delivery/duration.py`](../../src/orbit/models/delivery/duration.py), built on the loaders of 'The first prediction' and 'The first model, end to end' (it reuses them; it copies nothing). It gives one row per delivered order:

- **The target:** `delivery_days` = (the moment the customer received the parcel − the moment of the purchase), in seconds, ÷ 86,400 (the seconds of a day), with the fraction of a day kept: 6 days and 12 hours is 6.5. Both moments come from the table `orders`. They are clock times of São Paulo without a time zone, so a delivery across a change of summer time is one hour (0.04 days) off, which we leave as it is. Every one of the 96,470 delivered orders has both moments; the times run from 0.53 to 209.6 days, median 10.2.
- **The orders kept:** 492 orders have no distance (476, their zip code area has no map position) or no weight (16). The formula needs a number in every cell, so they are **left out** rather than filled with an invented value: 95,978 orders remain, **77,453** for training (bought before 1 June 2018) and **18,525** for the test, cut by `split_by_time` of 'Look before you model'.

The later pages of this phase use the same helper, so every line of the phase is scored on the same orders.

**The line** (training orders, normal equation, practice step 3):

> days = 9.0849 + 0.006664 × km + 0.13914 × kg

scikit-learn's `LinearRegression` gave the same three numbers; the largest difference in six runs was 5.3e-15. Fitting 77,453 orders took **1.04 ms**.

| | Line MSE | Line RMSE | Baseline MSE (training average, 13.49 days) | Baseline RMSE | Share of the baseline's MSE removed |
|---|---|---|---|---|---|
| training orders | 84.20 | 9.18 days | 100.25 | 10.01 days | 16.0% |
| **test orders** | **48.70** | **6.98 days** | **57.39** | **7.58 days** | **15.1%** |

Read it honestly. The line beats the average on orders it never saw, but only by about 15% of the MSE: distance and weight explain a small part of why parcels are slow. A typical error is still about 7 days. And look at the averages: on the test orders the line predicts **13.18 days** on average, while those parcels took **8.62**. The line learned in a slower period and still expects it: parcels bought from November 2017 to March 2018 took 14 to 17 days on average, those bought from June to August 2018 only 7.7 to 9.2 (we counted by month of purchase with the helper; the command is in [`results.md`](../../labs/069-linear-regression-in-one-formula/results.md)). That shift alone, 4.56 days, squared, is 20.8 of the 48.70 days² of test MSE. A line cannot know that the world got faster; keeping models fresh is the job of 'When to train again'. One more input, `promised_days` (the days the shop promised), brings the test RMSE to 6.43 days: the shop's own promise holds information about the route.

### 7. Two columns that say almost the same thing

Add a column that repeats the distance: the same distance in **miles** (1 mile = 1.609344 km), plus a little random noise, as if two systems had measured it. The inputs are now km, miles and kg. The predictions should not change, and they do not. The weights do (practice step 3, part 3):

| Noise on the miles | w_km | w_miles | Together, per km | Test RMSE |
|---|---|---|---|---|
| (no miles column) | 0.00666 | | 0.00666 | 6.9787 |
| 5 miles | 0.00921 | −0.00409 | 0.00666 | 6.9787 |
| 0.5 miles | 0.03210 | −0.04094 | 0.00666 | 6.9787 |
| 0.05 miles | **0.26105** | **−0.40939** | 0.00666 | 6.9787 |
| 0.05 miles, another random seed | **−0.34903** | **0.57244** | 0.00666 | 6.9786 |
| 0 (an exact copy), solve | −0.015 to −0.025 | 0.035 to 0.051 | 0.00666 | 6.9787 |
| 0 (an exact copy), lstsq | 0.00481 | 0.00299 | 0.00666 | 6.9787 |

With 0.05 miles of noise, the weight of km is **39 times** too large, and the miles weight is large and negative: "each extra mile makes the parcel faster". With another **seed** (the starting number of the random generator, 'Randomness you can repeat'), which gives other noise of the same size, the signs **flip**. Yet the test RMSE does not move in the fourth digit, and the weight of kg stays 0.1391. With an exact copy, `solve` raised no error and gave a different pair in each of seven runs on the same data.

**Why.** Only the combination matters: w_km + w_miles ÷ 1.609344 is 0.00666 days per km in every row (the "together" column). km and miles carry the same information, so any split of 0.00666 between them predicts the same. The bowl of part 4 is no longer a bowl: along the direction "more km weight, less miles weight" it is a long, almost flat valley, and the tiny noise decides where on its floor the formula lands. With an exact copy the floor is perfectly flat: every split is equally best, Xᵀ X has no inverse, and `solve` lands wherever rounding pushes it. `lstsq` picks the split with the smallest weights, 0.00481 and 0.00299, the same every time.

**An everyday picture.** Solving two equations is finding where two lines cross. If the lines are nearly parallel, a tiny wiggle of one moves the crossing point far away. b + w = 2 and b + 1.0001 w = 2.0001 cross at w = 1, b = 1. Change the last number to 2.0002, a change in the fifth digit, and they cross at w = 2, b = 0.

**The condition number** measures exactly this. A matrix stretches vectors by different amounts in different directions (as the stretches of 'Matrices: tables that transform'); its condition number is the largest stretch divided by the smallest:

> cond(A) = largest stretch ÷ smallest stretch

Read it as "the condition number of A is how much it stretches in its strongest direction, divided by how much it stretches in its weakest". It is at least 1. **Worked example:** the stretch [[2, 0], [0, 1]] of 'Matrices: tables that transform' makes x twice as long and leaves y as it is: 2 ÷ 1 = 2, a matrix that is easy to undo. It says how many times a tiny change in the data can be blown up in the answer. The two nearly parallel equations above have a condition number of 40,002: a change of 1 in 20,000 became a change of 100%. A rule of thumb: **you lose about as many correct digits as the condition number has digits** (40,002 has 5: about 5 of float64's 16 digits are lost). `np.linalg.cond()` computes it.

| Inputs | cond(X) | cond(Xᵀ X) |
|---|---|---|
| ones, km, kg | 1,300 | 1.68 million |
| + miles with noise 0.05 | 23,700 | 559 million |
| + an exact copy | about 10¹⁶ | about 10¹⁶ |

Three lessons. **Forming Xᵀ X squares the condition number** (1,300² ≈ 1.7 million): that is why `lstsq`, which works on X, loses half as many digits. **About 10¹⁶ means no digit is left**: the exact copy's weights are pure rounding, and the computed condition numbers themselves are only rough there. And even our plain inputs have 1,300, because the columns have very different sizes (thousands of km, a few kg, and the ones). The stretched bowl x² + 10y² of 'Gradient descent by hand' is the same problem in small: its condition number is 10, and it slowed the walk; putting columns on the same scale fixes that part, in 'Linear regression by gradient descent'.

What to do with near-copies: drop one of them, combine them into one column, or add a price for large weights so the formula prefers small ones ('Regularization: L1 and L2'). Two or more inputs that move together have a name, **multicollinearity**, and 'What a straight line assumes' measures how much each input is explained by the others.

### 8. What the formula costs, and when not to use it

For n orders and d inputs, the formula does two jobs:

> work ≈ n × d² (forming Xᵀ X) + d³ ÷ 3 (solving)        memory of Xᵀ X = 8 bytes × d × d

Read it as "the work is about n times d squared multiplications to build Xᵀ X, plus d cubed over three to solve; Xᵀ X takes 8 bytes for each of its d times d numbers". The rows count once (linear), the columns count squared and cubed. **Worked example**, our shop: n = 77,453 and d = 3 columns (ones, km, kg) give 77,453 × 3² ≈ 700,000 multiplications for Xᵀ X and 3³ ÷ 3 = 9 for the solve, and 72 bytes for Xᵀ X: the 1 ms of part 6. Measured with random numbers (practice step 3, part 4; medians of three runs; NumPy's library splits the work over 64 **threads**, workers that run on the processor's cores at the same time):

| Columns d (20,000 rows) | Xᵀ X | solve | inverse | lstsq | Memory of Xᵀ X |
|---|---|---|---|---|---|
| 10 | 0.33 ms | 0.01 ms | 0.01 ms | 3.1 ms | 0.8 kB |
| 100 | 3.40 ms | 0.28 ms | 0.37 ms | 46 ms | 80 kB |
| 1,000 | 64.0 ms | 21.6 ms | 36.3 ms | 1,165 ms | 8 MB |
| 2,000 | 215 ms | 92.9 ms | 193 ms | 3,372 ms | 32 MB |
| 4,000 | 860 ms | 504 ms | 981 ms | (not run) | 128 MB |

From 2,000 to 4,000 columns, Xᵀ X took 4.0 times longer (d²) and solve 5.4 times longer, on its way to 8 (d³): as with the matrix products of 'Matrices: tables that transform', the full cubic growth shows only once the work is big enough to keep 64 threads busy. Rows are cheap: with 10 columns, 1 million rows took 53 ms and **10 million rows 0.49 s**, ten times the rows for about nine times the time.

**When not to use the closed form** (the second half of the interview question):

1. **Many columns.** The solve grows with d³ and the memory with d². For 100,000 columns (for example one column per word of a product description), Xᵀ X alone needs **80 GB**, and the solve about 3 × 10¹⁴ multiplications. Gradient descent needs only n × d per step and no d × d table.
2. **Columns that nearly repeat each other**, or fewer rows than columns: Xᵀ X is nearly or exactly without an inverse (part 7). Use `lstsq`, drop columns, or regularize.
3. **A loss other than the squared error.** Only the squares give equations that are linear in w. The absolute error, the losses of 'Losses: how a model is punished' and the log loss of 'Logistic regression by hand' have no such formula; they are minimized step by step.
4. **Data that keeps arriving, or does not fit in memory.** Then the model should learn a little from each new batch (as in 'Batches, noise and bumpy ground'). Note that many rows alone are not a reason: Xᵀ X and Xᵀ y are sums over rows, so they can be added up one chunk of rows at a time while only d × d numbers stay in memory.

For our two inputs and 77,453 orders, the closed form is the right tool: 1 ms, exact, no settings to tune.

**The other way: walk downhill.** Instead of jumping to the bottom of the bowl, start with any weights and step against the gradient of part 4, again and again ('Gradient descent by hand'):

> w ← w − η × (2 ÷ n) × Xᵀ (X w − y)

Read it as "replace w by w minus the learning rate η (eta, the size of a step) times the gradient of the MSE". **Worked example**, the three orders, starting from w = (0, 0) with η = 0.01: the errors X w − y are (−8, −12, −13), Xᵀ times them is (−33, −71), the gradient is 2/3 × (−33, −71) = (−22, −47.3), and one step gives w = (0 + 0.01 × 22, 0 + 0.01 × 47.3) = (0.22, 0.47), a little way towards (6, 2.5). Each step costs about 2 × n × d multiplications. It needs a good step size, many steps, and columns on the same scale, which is the subject of the next page, 'Linear regression by gradient descent'.

### Key terms

| Term | Meaning |
|---|---|
| **Regression** | Predicting a number, such as the days a parcel takes; classification predicts one of a few answers |
| **Target** | The number a model predicts; here `delivery_days` |
| **Linear regression** | A prediction made of each input times a weight, added up, plus a bias: ŷ = b + w₁ x₁ + w₂ x₂ + … |
| **Weight** | The number an input is multiplied by: how much the prediction grows per unit of that input (0.00666 days per km) |
| **Bias (intercept)** | The starting number of a line: the prediction when every input is 0 (9.08 days) |
| **Error (residual)** | Prediction minus truth for one example, ŷᵢ − yᵢ |
| **Mean squared error (MSE)** | The average of the squared errors; in squared units (days²) |
| **RMSE** | Root mean squared error, the square root of the MSE: a typical error in the target's units |
| **Bias column** | A column of ones put in front of the inputs, so the bias is learned as one more weight |
| **Closed-form solution** | An answer given by a formula in a fixed number of steps, without a search |
| **Normal equation** | (Xᵀ X) w = Xᵀ y: the equations whose solution has the smallest MSE; they say the errors add up to 0 and are at a right angle to every column |
| **LU factorization** | Splitting a square matrix into two triangular ones, so equations can be solved row by row; what `np.linalg.solve` does |
| **Least squares (lstsq)** | Finding the weights with the smallest sum of squared errors directly from X, through its singular value decomposition |
| **Condition number** | Largest stretch ÷ smallest stretch of a matrix: how much a tiny change in the data can be blown up in the answer; about 10¹⁶ leaves no correct digit in float64 |

### Common mistakes

- Computing `np.linalg.inv(X.T @ X) @ X.T @ y`. It was 2 times slower and, on a hard system, its answer fitted its equations 100 million times worse. Use `np.linalg.solve` or `np.linalg.lstsq`.
- Forgetting the bias column. The line is then forced through 0 days at 0 km and 0 kg, and every weight is bent to make up for it.
- Trusting the weights because the predictions are good. With two near-copies of the distance, the test RMSE was the same to four digits while the weights were 39 times too large and flipped sign with the noise.
- Expecting `np.linalg.solve` to raise an error when columns repeat. With an exact copy it returned different weights on each run, without a word. Check `np.linalg.cond()`.
- Reporting the MSE in days and calling it the typical error. The MSE is in days²; the RMSE (6.98) is in days.
- Scoring only on the training orders. The line's MSE there was 84.20, on the newer test orders 48.70, and the average of its predictions was 4.56 days too high there: the world changed.
- Filling missing inputs with 0 to make the formula run. 0 km means "the seller lives next door"; leave such rows out or fill them on purpose, and say how many.
- Saying "the closed form fails on big data". Many rows are fine (10 million in half a second, or chunk by chunk); many columns, other losses and near-copies are the real limits.

### Read more

- NumPy documentation: [*numpy.linalg.solve*](https://numpy.org/doc/stable/reference/generated/numpy.linalg.solve.html) (it names LAPACK's `gesv`), [*numpy.linalg.lstsq*](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html) (the cut-off `rcond`) and [*numpy.linalg.cond*](https://numpy.org/doc/stable/reference/generated/numpy.linalg.cond.html).
- scikit-learn documentation, [*LinearRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LinearRegression.html) and the user guide [*Linear Models*](https://scikit-learn.org/stable/modules/linear_model.html), section "Ordinary Least Squares", which also warns about columns that nearly repeat each other.
- Wikipedia, [*Ordinary least squares*](https://en.wikipedia.org/wiki/Ordinary_least_squares) and [*Condition number*](https://en.wikipedia.org/wiki/Condition_number).
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (free from the authors' site), chapter 3, "Linear Methods for Regression": the normal equation and its geometry, for when you want the full math.
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). Read its introduction now: it starts from the line of this page and the two complaints about it, too many weights that are hard to read, and weights that move wildly, which is part 7.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 to 4 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/069-linear-regression-in-one-formula/`](../../gym/069-linear-regression-in-one-formula/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/linear_regression.py`](../../src/scratch/linear/linear_regression.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/069-linear-regression-in-one-formula/task.py`](../../gym/069-linear-regression-in-one-formula/task.py). Its top explains every word. A **weight** is the number an input is multiplied by, the **bias** the starting number of the line, and X the inputs with a column of ones in front. Four places are marked `# YOUR CODE`:

1. **`add_bias_column(x)`**: put a column of ones in front of the inputs, theory part 3. One line, with `np.ones` and `np.column_stack`.
2. **`LinearLine.fit(x, y)`**: the normal equation of theory part 4. Compute Xᵀ X and Xᵀ y, solve with `np.linalg.solve` (not with the inverse, theory part 5), and split the answer into the bias (the first number) and the weights (the rest). About 4 lines, in place of the placeholder line.
3. **`LinearLine.predict(x)`**: the bias plus `x @ self.weights`. One line.
4. **`mean_squared_error(y_true, y_pred)`**: theory part 2. One line.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/069-linear-regression-in-one-formula
```

Before you write anything: `9 failed`. The tests check the three orders of the theory (bias 6, weight 2.5, MSE 0.5), compare your bias, weights and predictions with **scikit-learn's** `LinearRegression` (the well-known library of ready-made models) to 8 decimal places on made-up data with one and with three inputs, and check that the errors of your line add up to 0 and stand at a right angle to every input. When you see `9 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your line on the shop (1 min)

```bash
uv run python gym/069-linear-regression-in-one-formula/task.py
```

It fits your line to the three orders, then to the 77,453 training orders of the shop (distance and weight), scores it on the 18,525 test orders, and adds a miles column with 0.05 miles of noise, with two different random seeds. What it printed on our server with the solution:

```
small example: bias 6.00, weights [2.5]
               (page: bias 6.00, weights [2.5])
               MSE 0.50 (page: 0.50)
shop: bias 9.085 days, per km 0.00666, per kg 0.1391  (page: 9.085, 0.00666, 0.1391)
test RMSE 6.98 days, baseline (training average) 7.58 days  (page: 6.98 and 7.58)
with miles (seed 1): per km +0.2610, per mile -0.4094, test RMSE 6.9787
with miles (seed 2): per km -0.3490, per mile +0.5724, test RMSE 6.9786
```

Read the last two lines next to each other: the weights changed sign, the error did not change. Without the database, the script prints that it skipped the shop and stops after the small example.

### 3. The full measurement (2 min)

[`one_formula.py`](../../labs/069-linear-regression-in-one-formula/one_formula.py) uses the finished code of `src/scratch/linear/` and the helper of `src/orbit/models/delivery/duration.py`, so it works before you fill your gaps. Open it while it runs: its top lists the five parts and explains every word. It takes about 50 seconds, most of it in part 4:

```bash
uv run python labs/069-linear-regression-in-one-formula/one_formula.py
```

What it printed on our server in one run:

```
1. The data: one row per delivered order with known distance and weight
   kept 95,978 orders: training 77,453, test 18,525
   training: delivery days mean 13.49, median 11.18
       test: delivery days mean 8.62, median 7.35

2. The line days = bias + w1 x distance_km + w2 x weight_kg
   bias 9.0849 days, weights [0.006664, 0.13914]
   per 1,000 km: 6.66 days; per 10 kg: 1.39 days
   scikit-learn: bias 9.0849, largest difference 1.8e-15
   fitting 77,453 rows x 3 columns: 1.18 ms (median)
   training: line MSE 84.20 (RMSE 9.18 days), baseline MSE 100.25 (RMSE 10.01 days), 16.0% of the baseline's MSE removed
       test: line MSE 48.70 (RMSE 6.98 days), baseline MSE 57.39 (RMSE 7.58 days), 15.1% of the baseline's MSE removed
   test: average prediction 13.18 days, average truth 8.62
   test order 0: 398 km, 0.15 kg -> predicted 11.8 days, took 10.7
   test order 1: 460 km, 1.30 kg -> predicted 12.3 days, took 8.4
   test order 2: 2,493 km, 3.35 kg -> predicted 26.2 days, took 24.9
   with promised_days as a third input: weights [0.0047, 0.1049, 0.2643], test RMSE 6.43 days

3. Two columns that say almost the same thing: km, and miles = km / 1.609344 + noise
   without miles: cond(X) 1.3e+03, cond(Xᵀ X) 1.68e+06
   noise (miles)  seed  method   w_km       w_miles    together/km  w_kg     cond(X)   cond(XᵀX)  test RMSE  1st prediction
             5.0     1  solve    0.00921   -0.00409      0.00666  0.13914  1.53e+03   2.33e+06     6.9787    11.748
             0.5     1  solve    0.03210   -0.04094      0.00666  0.13914  2.37e+03   5.59e+06     6.9787    11.748
            0.05     1  solve    0.26105   -0.40939      0.00666  0.13914  2.37e+04   5.59e+08     6.9787    11.748
            0.05     2  solve   -0.34903    0.57244      0.00666  0.13917  2.36e+04   5.59e+08     6.9786    11.796
            0.05     3  solve   -0.15908    0.26673      0.00666  0.13915  2.36e+04   5.57e+08     6.9787    11.740
             0.0     1  solve   -0.01910    0.04147      0.00666  0.13914  1.08e+16   2.25e+15     6.9787    11.758
             0.0     1  lstsq    0.00481    0.00299      0.00666  0.13914  1.08e+16   2.25e+15     6.9787    11.758
   without miles, the line has w_km 0.00666

4. What the closed form costs (median of 5 timings each; 64 threads of OpenBLAS)
   20,000 rows, d columns: the parts of the work, and the memory of Xᵀ X
       d      Xᵀ X      solve    inverse      lstsq   memory of Xᵀ X
      10     0.50 ms    0.01 ms    0.01 ms       3.2 ms        0.0 MB
     100     3.93 ms    0.28 ms    0.39 ms      46.4 ms        0.1 MB
     500    22.59 ms    6.53 ms    8.62 ms     450.3 ms        2.0 MB
   1,000    61.70 ms   21.47 ms   35.88 ms    1156.2 ms        8.0 MB
   2,000   205.00 ms   87.54 ms  187.99 ms    3128.4 ms       32.0 MB
   4,000   794.35 ms  430.67 ms  866.83 ms    (not run)      128.0 MB
      10,000 columns: Xᵀ X would need 0.8 GB (8 bytes x d x d)
     100,000 columns: Xᵀ X would need 80.0 GB (8 bytes x d x d)
   1,000,000 columns: Xᵀ X would need 8,000.0 GB (8 bytes x d x d)
   10 columns, n rows: the whole fit (Xᵀ X, Xᵀ y and solve)
         10,000 rows:     0.53 ms   (X itself takes 1 MB)
        100,000 rows:     4.17 ms   (X itself takes 9 MB)
      1,000,000 rows:    52.75 ms   (X itself takes 88 MB)
     10,000,000 rows:   450.22 ms   (X itself takes 880 MB)

5. solve against the inverse, on A w = b with a known answer w
   d = 2,000, condition number 1e+02: solve 82.3 ms, inverse 178.8 ms (2.2x)
      error in w: solve 1.1e-14, inverse 1.5e-14; residual |A w - b| / |b|: solve 1.1e-15, inverse 8.7e-15
   d = 2,000, condition number 1e+10: solve 73.3 ms, inverse 147.2 ms (2.0x)
      error in w: solve 2.2e-07, inverse 1.1e-06; residual |A w - b| / |b|: solve 1.1e-15, inverse 1.7e-07
```

What to look at:

- **Part 2:** the three numbers of the line, the same as scikit-learn's to 14 decimal places; the test RMSE against the baseline; and the average prediction, 4.56 days above the truth on the newer orders.
- **Part 3:** the "together/km" column stays 0.00666 and the test RMSE stays 6.979 while w_km and w_miles grow and flip; the condition numbers (how much a tiny change can be blown up) grow as the noise shrinks. Run the script twice: the exact-copy row with `solve` changes from run to run, the `lstsq` row does not.
- **Part 4:** Xᵀ X grows with d² and the solve towards d³; the memory column is what rules out the formula for 100,000 columns; rows cost little.
- **Part 5:** the inverse is about twice as slow, and on the hard system its answer fits its own equations far worse.

We ran parts 1 to 3 seven times and parts 4 and 5 five times; the tables of the theory give the medians of three runs. Parts 1 to 3 gave the same numbers every time, except the exact copy solved with `solve`. The timings moved by up to 40% between runs, on a server that other programs shared. One surprise we left out of the table: NumPy's own `x.T @ x` took 145 ms on 20,000 × 500, against 22 ms for the same product written with a copied transpose (OpenBLAS used few threads for that shape), so the script times the copy. Details in [`results.md`](../../labs/069-linear-regression-in-one-formula/results.md).

### 4. The helper and the tests (1 min)

The helper of the delivery times is part of the product, so the next pages of the phase can use it:

```bash
uv run python -m orbit.models.delivery.duration
```

```
96,470 delivered orders; 492 left out (a missing input)
kept 95,978: training 77,453, test 18,525
training: delivery days mean 13.49, median 11.18, smallest 0.53, largest 209.63
    test: delivery days mean 8.62, median 7.35, smallest 0.86, largest 136.78
```

Then the tests of the finished code:

```bash
uv run pytest tests/test_scratch_linear_linear_regression.py tests/test_delivery_duration.py
```

[`tests/test_scratch_linear_linear_regression.py`](../../tests/test_scratch_linear_linear_regression.py) compares our `LinearRegression` (both methods) with **scikit-learn's** `LinearRegression` to 8 decimal places on made-up data with 1, 2 and 4 inputs, our MSE with scikit-learn's `mean_squared_error`, checks the right angles of theory part 4, that cond(Xᵀ X) is cond(X) squared, and that with an exact copy of a column `lstsq` gives scikit-learn's answer, the smallest weights. [`tests/test_delivery_duration.py`](../../tests/test_delivery_duration.py) checks the helper on four made-up orders (6 days and 12 hours is 6.5; a missing distance drops a row and is counted) and, when the database is reachable, the counts of the shop. On ours: `22 passed` in about 3 seconds.

### What you built

- The bias column, the normal equation solved with `np.linalg.solve`, the prediction and the MSE, written by you: [`gym/069-linear-regression-in-one-formula/task.py`](../../gym/069-linear-regression-in-one-formula/task.py)
- The finished module in the library of ideas built by hand: `add_bias_column()`, `normal_equation()`, `least_squares()`, `mean_squared_error()`, `root_mean_squared_error()`, `condition_number()` and the class `LinearRegression` in [`src/scratch/linear/linear_regression.py`](../../src/scratch/linear/linear_regression.py), with tests against scikit-learn in [`tests/test_scratch_linear_linear_regression.py`](../../tests/test_scratch_linear_linear_regression.py)
- The product's helper for the delivery time in days, used by the rest of the phase: `load_delivery_times()`, `split_delivery_times()` and `to_arrays()` in [`src/orbit/models/delivery/duration.py`](../../src/orbit/models/delivery/duration.py), with [`tests/test_delivery_duration.py`](../../tests/test_delivery_duration.py)
- A lab that fits the shop, breaks the formula with near-copies and times it: [`labs/069-linear-regression-in-one-formula/one_formula.py`](../../labs/069-linear-regression-in-one-formula/one_formula.py), with the medians in [`results.md`](../../labs/069-linear-regression-in-one-formula/results.md)
- An answer for Priya: days = 9.08 + 6.66 per 1,000 km + 1.39 per 10 kg. On the newest orders it is off by 6.98 days in a typical case, against 7.58 for always saying the average: better, but distance and weight explain only about 15% of the variation, and the line, learned in a slower period, predicts 4.6 days too long on average. That is a first honest number to beat. For comparison, the shop promised 24 days in the middle case.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **linear regression** predicts a number as a bias plus each input times its weight; the **weight** is the number an input is multiplied by, the **bias** the prediction when every input is 0; the **MSE** (mean squared error) is the average of the squared errors and the **RMSE** its square root; X is the inputs with a column of ones in front, and Xᵀ its transpose.

**1.** Our line for the shop is days = 9.08 + 0.00666 × km + 0.139 × kg. What does the 9.08 mean?

- A. The average delivery time of all orders
- B. The bias: the predicted days for an order of 0 km and 0 kg, the time before distance and weight count at all
- C. The days added per 1,000 km
- D. The typical error of the line in days

**Your answer:**

**2.** Three orders took 8, 12 and 13 days, and a line predicted 8.5, 11 and 13.5. What is the mean squared error?

- A. 0
- B. 0.25
- C. 0.33
- D. 0.5

**Your answer:**

**3.** What do the equations of the normal equation, (Xᵀ X) w = Xᵀ y, say about the errors of the best line?

- A. That every error is 0
- B. That the errors add up to 0 (the column of ones) and have a dot product of 0 with every input column: where all the slopes of the MSE are zero
- C. That the errors are as large as possible
- D. That the errors equal the inputs

**Your answer:**

**4.** Why does our code call `np.linalg.solve(XᵀX, Xᵀy)` (NumPy's function that solves equations) instead of computing `np.linalg.inv(XᵀX) @ Xᵀy`, the formula on paper?

- A. `np.linalg.inv` does not exist in NumPy
- B. The inverse gives a different line
- C. solve works only for two inputs
- D. The inverse was about twice as slow, and on a hard system its answer fitted its own equations about 100 million times worse (1.7e-7 against 1.1e-15)

**Your answer:**

**5.** On the test orders, the line's RMSE was 6.98 days and the baseline's (always the training average) 7.58 days. What is the honest reading?

- A. The line is useless: 6.98 is almost 7
- B. The line is nearly perfect
- C. The line beats the average on orders it never saw, but only by about 15% of the MSE; a typical error is still about 7 days, and its predictions were 4.56 days too high on average in the newer period
- D. The two cannot be compared, because the baseline has no weights

**Your answer:**

**6.** With a miles column (km ÷ 1.609344 plus 0.05 miles of noise) next to the km, the weights became +0.261 per km and −0.409 per mile, and with another seed −0.349 and +0.572, while the test RMSE stayed 6.979. Why?

- A. The miles column is wrong and should be deleted from the database
- B. The noise made the predictions worse
- C. km and miles carry the same information: only w_km + w_miles ÷ 1.609344 matters (0.00666 per km in every case), so many pairs of weights predict the same, and the tiny noise decides which pair the formula lands on
- D. NumPy has a bug with columns in miles

**Your answer:**

**7.** The condition number of Xᵀ X was 1.68 million for (ones, km, kg), 559 million with the noisy miles, and about 10¹⁶ with an exact copy. What does about 10¹⁶ mean?

- A. A tiny change in the data can be blown up about 10¹⁶ times in the weights: float64 has about 16 correct digits, so none of the weights' digits can be trusted
- B. The formula took 10¹⁶ steps
- C. The weights are 10¹⁶ times more exact
- D. The data has 10¹⁶ rows

**Your answer:**

**8.** What does the closed form cost when the number of columns d grows, and which limit hits first for 100,000 columns?

- A. It costs the same for any d
- B. It grows with the rows only: n multiplications
- C. It grows like d, so 100,000 columns are 10 times 10,000
- D. About n × d² to form Xᵀ X and d³ ÷ 3 to solve; Xᵀ X alone needs 8 × d × d bytes, 80 GB for 100,000 columns

**Your answer:**

**9.** With an exact copy of the km column, `np.linalg.solve` raised no error and returned −0.016 and 0.036 in one run, −0.025 and 0.051 in another; `lstsq` (NumPy's least-squares function, which works on X itself) returned 0.00481 and 0.00299 every time. Which is right?

- A. Only solve: it is the normal equation
- B. All of them predict the same, because every split with the same total is equally good; solve's split is rounding noise that changes with the order of the sums, and lstsq picks the split with the smallest weights
- C. Only the first run of solve
- D. None: an exact copy makes the predictions wrong

**Your answer:**

**10.** In which case does linear regression have no closed formula, so that the weights must be found step by step?

- A. When the loss is the mean absolute error (the average of the errors without their signs), or the log loss of logistic regression (the loss of the yes/no model): only squared errors give linear equations
- B. With 10 million rows and 10 columns
- C. With two inputs
- D. When the test orders come from a later period

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Linear regression:** predicts a number as a bias plus each input times its weight, ŷ = b + w₁ x₁ + …
- **MSE:** mean squared error, the average of (prediction − truth)²; the line with the smallest MSE is the "least squares" line.
- **Closed form / normal equation:** the best weights from one formula, (Xᵀ X) w = Xᵀ y, where X is the inputs with a column of ones and Xᵀ its transpose.
- **Gradient descent:** finding the weights by small steps against the gradient (the list of slopes) of the loss.

### Machine learning engineering

**1. Implement linear regression.**

*A bias column, the normal equation, solve not invert. Then the loop of gradient descent in four lines. Say how you would test it.*

**2. When would you not use the closed-form solution?**

*What grows with the columns, and how fast. What happens with near-copies of a column. Losses with no formula. Data that keeps arriving. And one case people wrongly name.*

**3. Why do you solve the normal equation instead of inverting Xᵀ X?**

*Work, rounding, and what we measured. And what lstsq does differently.*

**4. Two of your features are almost the same. What happens to a linear regression, and what do you do?**

*Weights and predictions behave differently. Say the number that warns you, and three fixes.*

**5. What do the bias and the weights of a linear regression mean, and how is the bias learned?**

*Read them in the units of the target. The column of ones.*

**6. Why is linear regression fitted with the squared error, and how do you report its error?**

*Three reasons for the square. MSE against RMSE, and what to compare with.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 82 | Write linear regression from scratch: the closed-form solution and gradient descent | Theory parts 3 to 5 and 8 (the normal equation, solve, the gradient step), practice step 1, and the model answers of interview questions 1 and 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 069 | [Linear regression in one formula](phase-07-linear-models/069-linear-regression-in-one-formula.md) | Scratch | 7/10 | 9/10 | 2027-03-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 069 · Linear regression in one formula | Delivery days from distance and weight, closed form (scratch.linear.linear_regression), trained on 77,453 orders, tested on the 18,525 orders from June 2018 | test RMSE 6.98 days (MSE 48.70); bias and weights equal scikit-learn's to 5e-15; fit 1.0 ms | baseline "always the training average": RMSE 7.58 days (MSE 57.39) | `uv run python labs/069-linear-regression-in-one-formula/one_formula.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 069: linear regression in one formula"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Matrices: tables that transform', theory parts 2 and 5: an n × m matrix times a vector of m numbers gives n numbers, (18,525 × 3) · (3) = (18,525), and number i is row i dotted with the vector. This page's predictions are exactly that: ŷ = X w, one prediction per order.
*Why not the others:* A: 3 numbers would come from the vector times the table, the other way round, which needs a vector of 18,525 numbers. B: a matrix times a vector gives a vector, not a table. D: the rule needs the columns of the table (3) to equal the length of the vector (3); the 18,525 rows are free.

**2. A.** Taught in 'Matrices: tables that transform', theory part 6: the inverse of a matrix is the one that undoes it, and their product is the identity I, which changes nothing. A turn by 90° is undone by a turn by −90° (for a turn, the inverse is also its transpose). This page meets the inverse in the formula w = (Xᵀ X)⁻¹ Xᵀ y, and explains why a computer solves instead.
*Why not the others:* B: R(180°) after R(90°) turns by 270° in all, not back to the start. C: two quarter turns make a half turn, not the identity. D: the inverse of a matrix is not made number by number; that is a common confusion with 1 ÷ x for a single number.

**3. C.** Taught in 'Matrices: tables that transform', theory part 8: float32 has 4 bytes and about 7 correct digits, float64 8 bytes and about 16; the product was 2.1 times faster in float32, and the largest difference from float64 was 0.0001 on numbers of typical size 35.7. Digits matter on this page: a condition number near 10¹⁶ eats all 16 digits of float64.
*Why not the others:* A: the results differed by up to 0.0001. B: both types hold negative numbers. D: both make all n³ multiplications; float32 is faster because more numbers fit into one instruction and into the caches.

**4. C.** Taught in 'Matrices: tables that transform', theory parts 7 and 8: a product of two n × n matrices makes n³ multiplications, so twice the size is 2³ = 8 times the work: about 8 × 21.7 = 174 ms. NumPy measured 165.6 ms. Solving the normal equation is cubic in the number of columns too.
*Why not the others:* A: twice the time would be linear growth. B: four times would be quadratic, like the memory, not the work. D: sixteen times would need a fourth loop.

**5. B.** Taught in 'Vectors: lists of numbers with a direction', theory part 5: the score is the dot product of the customer's vector (4, 300, 10) with the weights (0.5, 0.02, −0.1): 0.5 × 4 + 0.02 × 300 − 0.1 × 10 = 2 + 6 − 1 = 7. A linear regression is this dot product plus a bias.
*Why not the others:* A: 5 comes from forgetting the 0.5 × 4. C: 9 forgets the minus sign of the last weight (2 + 6 + 1). D: 314 adds the customer's numbers without the weights.

**6. B.** Taught in 'Gradient descent by hand', theory part 4: on a(x − m)² one step multiplies the distance to the bottom by 1 − 2aη; the walk diverges when that factor falls below −1, which happens above η = 1 ÷ a. For a = 10: above 0.1. A steeper bowl needs a smaller learning rate; this page shows why columns of very different sizes make such steep directions, and 'Linear regression by gradient descent' fixes them.
*Why not the others:* A: at 0.01 the factor is 1 − 0.2 = 0.8: a safe, creeping walk. C: 1 is the limit for a = 1, the bowl (x − 3)². D: at 10 the walk would explode on the first steps of any of these bowls.

**7. A.** Taught in 'Gradient descent by hand', theory part 6: the best single number under the mean squared error is the average, and the loss there is the average squared distance from the average: the **variance**, 17.1476 reais². Its square root, 4.14 reais, is the typical miss. This page uses the same facts for the delivery days: the baseline "always the training average" has an MSE equal to the variance of the training days, 100.25, and an RMSE of 10.01 days.
*Why not the others:* B: the walk took 78 steps with η = 0.1. C: the fees ran from 13.08 to 24.98. D: the slope at the bottom is 0; that is why the walk stopped there.

**8. D.** Taught in 'The first model, end to end', theory part 5: the scaled value is (value − average) ÷ spread = (2,130 − 608.58) ÷ 591.79 = 1,521.42 ÷ 591.79 = 2.57: 2.57 spreads above the average distance. This page notes that columns of very different sizes raise the condition number; scaling them is the subject of 'Linear regression by gradient descent'.
*Why not the others:* A: 0.29 is the average divided by the value, 608.58 ÷ 2,130. B: scaling does not turn every value into 1; the average becomes 0 and one spread becomes 1. C: 2.13 is the distance in thousands of km, which ignores the average and the spread.

**9. D.** Taught in 'How fast is your code?', theory part 4: x̄ = 2 and ȳ = (2 + 4 + 4) ÷ 3 = 10/3. Top: (−1)(2 − 10/3) + 0 + (1)(4 − 10/3) = 4/3 + 2/3 = 2. Bottom: 1 + 0 + 1 = 2. k = 2 ÷ 2 = 1. This page shows that this formula is the normal equation for one input.
*Why not the others:* A: 0 is the slope between the last two points only, both at 4; the best line uses all three. B: 0.67 divides the top, 2, by the number of points, 3, instead of by the bottom, 2. C: 0.8 would need a top of 1.6; recheck the three products (x − x̄)(y − ȳ).

**10. B.** Taught in 'Time, dates and missing days', theory part 3, on summer time: on 15 October 2017 Brazil began summer time at midnight, so the clocks jumped from 00:00 to 01:00 and the day had 23 hours. Two clock times stored without a zone, subtracted across that night, give one hour too many. The delivery times of this page are such differences; the helper says so, and leaves the 0.04 days as they are.
*Why not the others:* A: days of a change of the clock are 23 or 25 hours long. C: 25 hours was the day the clocks went back, 17 February 2018. D: only the midnight hour was missing, not the day.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The bias is the prediction when every input is 0: 9.08 days for a parcel that travels 0 km and weighs 0 kg. Read as the time spent before distance and weight count at all: payment, packing, handing over to the carrier. No real parcel has 0 km and 0 kg, so it is a starting point of the line more than a fact about one order.
*Why not the others:* A: the average of the training orders is 13.49 days; the bias is the line's value at 0 km and 0 kg, not its average. C: the days per 1,000 km are 1,000 × 0.00666 = 6.66. D: the typical error is the RMSE, 6.98 days on the test orders.

**2. D.** The errors are 0.5, −1 and 0.5; their squares 0.25, 1 and 0.25; the average 1.5 ÷ 3 = 0.5. The RMSE is √0.5 = 0.71 days.
*Why not the others:* A: 0 is the plain average of the errors, which cancel out; that is why they are squared. B: 0.25 is one of the squares, not their average. C: 0.33 divides 1 (the middle square alone) by 3.

**3. B.** The normal equation is "the gradient of the MSE is zero": Xᵀ (X w − y) = 0, one dot product per column of X. The column of ones gives "the errors add up to 0"; each input column gives "the errors stand at a right angle to this column". For the three orders: 0.5 − 1 + 0.5 = 0 and 0.5 × 1 − 1 × 2 + 0.5 × 3 = 0.
*Why not the others:* A: the line cannot go through every point (8, 12 and 13 days are not on one line); the errors are as small as possible, not zero. C: the formula finds the smallest MSE, the bottom of the bowl. D: the equations say the errors have a dot product of 0 with the inputs, the opposite of being equal to them.

**4. D.** Building the inverse does the same splitting as solve and then much more work, with more rounding. Measured on 2,000 equations: 2.2 and 1.8 times slower; on the hard system (condition number 10¹⁰) the inverse's answer had a residual of 1.7e-7 against 1.1e-15, and its weights were 5 times further from the truth.
*Why not the others:* A: `np.linalg.inv` exists; the page timed it. B: on paper both give the same line; the difference is in time and rounding. C: solve works for any number of unknowns; we timed it up to 4,000.

**5. C.** 6.98 against 7.58 days is a real improvement on unseen orders, 15.1% of the baseline's MSE (48.70 against 57.39), but a small one: most of the variation of delivery times is not explained by distance and weight. And the predictions averaged 13.18 days against 8.62 real on the newer orders: the line learned in a slower period. Both facts belong in the answer to Priya.
*Why not the others:* A: beating the average on the exam is what a first model must do, and it does. B: a typical error of 7 days is far from perfect. D: any prediction can be scored with the MSE; the baseline is the yardstick for every model.

**6. C.** The two columns differ only by a factor 1.609344 and a little noise. Any pair with w_km + w_miles ÷ 1.609344 = 0.00666 gives the same predictions, so the bowl of the MSE becomes a long, almost flat valley, and the noise decides where on its floor the formula lands. That is why a weight's sign can flip from one seed to the next while the error stays 6.979.
*Why not the others:* A: nothing is wrong with the miles; the problem is having both. B: the RMSE did not move in its fourth digit. D: NumPy solved the equations correctly; the equations themselves have nearly no single answer.

**7. A.** The condition number says how much a tiny change in the data can be blown up in the answer, and you lose about as many digits as it has. float64 keeps about 16, so near 10¹⁶ nothing is left: with the exact copy, `solve` gave different weights on each run. With 559 million, about 9 digits are lost and the answer depends wildly on the noise.
*Why not the others:* B: the number of steps does not depend on the condition number. C: a large condition number means less trust, not more. D: our data has 77,453 training rows.

**8. D.** The work is about n × d² for Xᵀ X and d³ ÷ 3 for solving, and Xᵀ X holds d × d numbers of 8 bytes: 32 MB for 2,000 columns, 80 GB for 100,000. Measured: from 2,000 to 4,000 columns Xᵀ X took 4.0 times longer and solve 5.4 times, on its way to 8.
*Why not the others:* A: 4,000 columns took over a second, 10 columns well under a millisecond. B: rows count linearly, but the columns count squared and cubed. C: memory grows with d², time with up to d³.

**9. B.** With an exact copy, every split of 0.00666 per km between the two columns is equally best, so the equations have infinitely many answers and Xᵀ X has no inverse. `solve` does not notice and returns whatever rounding gives; with 64 threads the sums are added in a different order on each run, so the noise changes. `lstsq` sees the zero stretch and returns the answer with the smallest weights. All of them predict the same: test RMSE 6.9787.
*Why not the others:* A: the normal equation is right, but with an exact copy it has no single answer; solve's pair is noise. C: the first run is no better than the others. D: the predictions were the same as without the copy.

**10. A.** The closed form comes from setting the slopes of the MSE to zero: because the errors are squared, those slopes are straight-line functions of w, and the equations can be solved at once. The absolute error, the Huber and quantile losses, and the log loss of logistic regression give slopes that are not linear in w, so the weights are found step by step, by gradient descent or a similar method.
*Why not the others:* B: 10 million rows and 10 columns took 0.49 s with the formula. C: two inputs is the case of this page. D: the period of the test changes the score, not how the weights are found.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement linear regression.

- **The model:** ŷ = X w, where X has a **column of ones** for the **intercept** (bias). The loss is the **MSE**, (1/n) |X w − y|².
- **Closed form:** setting the gradient (2/n) Xᵀ (X w − y) to zero gives the **normal equation** (Xᵀ X) w = Xᵀ y. Solve it; never invert:

```python
import numpy as np


def fit(x, y):
    xb = np.column_stack([np.ones(len(x)), x])  # n x (d + 1): ones for the intercept
    w = np.linalg.solve(xb.T @ xb, xb.T @ y)  # or np.linalg.lstsq(xb, y, rcond=None)[0]
    return w[0], w[1:]  # intercept, weights


def predict(x, bias, weights):
    return bias + x @ weights
```

- **Gradient descent** (the second half of ML 82): start from zeros and step against the gradient. Scale the columns first (subtract the mean, divide by the standard deviation), or the step size that suits one column makes another diverge:

```python
def fit_gd(x, y, lr=0.1, steps=1000):
    xb = np.column_stack([np.ones(len(x)), x])
    w = np.zeros(xb.shape[1])
    for _ in range(steps):
        w -= lr * 2 / len(y) * xb.T @ (xb @ w - y)  # the gradient of the MSE
    return w[0], w[1:]
```

- **Complexity:** closed form O(n d² + d³) time and O(d²) memory; gradient descent O(n d) per step.
- **How to test it:** compare with `sklearn.linear_model.LinearRegression` on random data (ours agreed to 8 decimal places in the tests, to 14 on the shop); a tiny case by hand (three points, line 6 + 2.5 x, MSE 0.5); and the property that the errors sum to 0 and are orthogonal to every column.

#### 2. When would you not use the closed-form solution?

- **Many features:** forming Xᵀ X costs O(n d²) and solving O(d³); memory O(d²). 100,000 features need 80 GB for Xᵀ X alone. Use **gradient descent** or **SGD** (stochastic gradient descent: steps on small random batches of rows), O(n d) per step, or an **iterative solver** such as conjugate gradient or LSQR (methods that improve a guess using only products with X, never forming Xᵀ X), which suit **sparse** data (tables that are mostly zeros).
- **Ill-conditioned or singular Xᵀ X** (a huge condition number, or no inverse at all): **multicollinearity** (features that move together), duplicated features, or more features than rows. The weights become unstable or undefined; use `lstsq` (through the SVD, the singular value decomposition), drop or combine features, or **ridge regularization**, which adds λ I (a chosen positive number λ, lambda, times the identity) to Xᵀ X and makes it solvable ('Regularization: L1 and L2').
- **A loss without a closed form:** MAE, Huber, quantile loss, logistic regression's log loss, L1 (lasso) regularization. Only the squared loss gives linear equations.
- **Streaming or online data:** learn from each new batch instead of refitting.
- **Not a reason by itself: many rows.** Xᵀ X and Xᵀ y are sums over rows and can be accumulated in chunks; on our server 10 million rows and 10 columns took 0.49 s.

#### 3. Why do you solve the normal equation instead of inverting Xᵀ X?

- **Work:** `solve` does one **LU factorization** (about d³/3 multiplications) and two triangular solves; the inverse needs about three times the arithmetic and then a product. Measured on 2,000 equations: 2.2× and 1.8× slower.
- **Accuracy:** the inverse rounds more. On a system with condition number 10¹⁰, solve's residual was 1.1e-15, the inverse's 1.7e-7, and its weights 5 times further from the true ones.
- **Better still when columns nearly repeat:** `lstsq` (SVD on X, or a **QR decomposition**, another way to split X into a turn and a triangle) never forms Xᵀ X, whose condition number is the square of X's (1,300 for our X, 1.68 million for Xᵀ X), so it loses half as many digits and handles an exact copy by returning the **minimum-norm** solution (of all equally good answers, the one with the smallest weights). It is slower: 3.4 s against 0.31 s for 2,000 columns. scikit-learn's `LinearRegression` centers the data and calls SciPy's `lstsq`.

#### 4. Two of your features are almost the same. What happens to a linear regression, and what do you do?

- **Predictions:** almost unchanged. Only the combination of the two weights is determined (on the shop: w_km + w_miles ÷ 1.609344 = 0.00666 days per km in every run, test RMSE 6.9787).
- **Weights:** huge, opposite in sign, and unstable: with 0.05 miles of noise, +0.261 and −0.409, then −0.349 and +0.572 with another seed. With an exact copy, `np.linalg.solve` returned different rounding noise on each run without any error. Any reading of the weights ("each mile makes the parcel faster") is nonsense.
- **The warning sign:** the **condition number** of X or Xᵀ X (Xᵀ X went from 1.68 million to 559 million, and about 10¹⁶ for an exact copy); also large **standard errors** of the weights (how uncertain each weight is), and the **variance inflation factor**, taught in 'What a straight line assumes'.
- **Fixes:** drop one of the features or combine them; regularize (ridge shrinks them together, lasso tends to keep one); or use `lstsq` / the **pseudo-inverse** (the matrix that plays the inverse's role when there is none) for a stable minimum-norm answer when only predictions matter.

#### 5. What do the bias and the weights of a linear regression mean, and how is the bias learned?

- **Weight:** the change in the prediction per unit of one input, with the other inputs held still, in the units of the target: 0.00666 days per km, 6.66 days per 1,000 km; 0.139 days per kg.
- **Bias (intercept):** the prediction when every input is 0: 9.08 days, the time before distance and weight count. It is often outside the data (no parcel weighs 0 kg) and is read as the line's starting point.
- **How it is learned:** a **column of ones** is put in front of X, so the bias is one more weight found by the same formula. Without it, the line is forced through the origin and every other weight is bent.
- **Care:** a weight's size depends on its unit (per km or per 1,000 km), so compare weights only after scaling, and remember that near-copies make single weights meaningless. 'What the weights mean' goes further.

#### 6. Why is linear regression fitted with the squared error, and how do you report its error?

- **Why squared:** errors of both signs cannot cancel; large errors are punished more (one 10-day miss costs as much as a hundred 1-day misses); and the loss is a smooth bowl whose bottom has a closed form, the normal equation. (It is also the maximum-likelihood answer when the noise follows a bell curve, the idea of 'Likelihood and priors'.) Its weakness: a few wild values pull the line hard, compared in 'Losses: how a model is punished'.
- **Report:** the **RMSE**, in the target's units (6.98 days on our test orders), next to a **baseline** that always predicts the training mean (7.58 days), on a test set from a later period than the training set. The baseline's MSE on the training data is the variance of the target, so "share of the baseline's MSE removed" (15.1% on our test) says how much of the variation the model explains.
- **Also check the mean error:** our predictions were 4.56 days too high on average on the newer orders, a shift in the world that no score on the training data would show.

### Answers: practice

The four gaps of `gym/069-linear-regression-in-one-formula/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `add_bias_column()`, replace `return x` with:

```python
return np.column_stack([np.ones(len(x)), x])
```

`np.ones(len(x))` is one 1 per row; `np.column_stack` puts it in front of the input columns, so (n × d) becomes (n × (d + 1)).

**Gap 2**, in `LinearLine.fit()`, in place of the placeholder line `self.bias, self.weights = 0.0, np.zeros(...)`:

```python
gram = xb.T @ xb  # Xᵀ X: (d + 1) x (d + 1)
moments = xb.T @ y  # Xᵀ y: d + 1 numbers
w = np.linalg.solve(gram, moments)  # solve, never invert
self.bias, self.weights = float(w[0]), w[1:]
```

The first number of w belongs to the column of ones, so it is the bias; the rest are the weights, in the order of the input columns. For the three orders, `gram` is [[3, 6], [6, 14]], `moments` is [33, 71], and w is [6, 2.5].

**Gap 3**, in `LinearLine.predict()`, replace `return np.zeros(len(x))` with:

```python
return self.bias + x @ self.weights
```

(n × d) @ (d) gives one number per row; adding the bias to an array adds it to every number.

**Gap 4**, in `mean_squared_error()`, replace `return 0.0` with:

```python
return float(np.mean((y_pred - y_true) ** 2))
```

Square first, then average: `np.mean(y_pred - y_true) ** 2` would average first, and the errors 0.5, −1, 0.5 would cancel to 0.

---

<!-- nav:start -->
**Previous:** [068 · Review: evaluation](../phase-06-evals/068-review-evaluation.md) · **Next:** [070 · Linear regression by gradient descent](070-linear-regression-by-gradient-descent.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 23 iterations)
<!-- nav:end -->
