# 070 · Linear regression by gradient descent

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** find the same delivery-time line as 'Linear regression in one formula', days = 9.0849 + 0.006664 × km + 0.13914 × kg, by improving a guess step by step instead of jumping to it with a formula. Write the gradient of the loss yourself, walk downhill with the loop of 'Gradient descent by hand', and watch the walk fail on the raw columns: after 10,000 steps its line is worse than always guessing the average. See from the shape of the bowl why, predict the largest learning rate before taking a single step, then put the columns on the same scale and reach the formula's weights in 4 steps, equal to four decimal places and far beyond.

**You will learn:** the gradient of the mean squared error as a formula, read out loud, worked by hand for three orders, written as one line of NumPy (about 730 times faster than a loop over the orders, measured) and checked by nudging; why kilometres next to kilograms make a stretched bowl, 1.68 million times steeper one way than another, and how to read the largest learning rate (1.38 millionths) and the crawl of the flat direction (17 minutes per correct digit) off that bowl; standardization, learned on the training orders only and applied unchanged to the test orders; how to turn weights learned on scaled columns back into days per km and days per kg; a stopping rule that says when the walk has converged, what each extra digit costs, and what to do when it does not converge; and the answer to "why does gradient descent need the features to be scaled?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Linear regression, weight, bias, MSE:** a prediction made of each input times its weight, added up, plus a starting number, the bias; the mean squared error (MSE) is the average of (prediction − truth)², and the RMSE its square root, in days ('Linear regression in one formula').
- **X, normal equation, condition number:** X is the table of inputs with a column of ones in front; the normal equation (Xᵀ X) w = Xᵀ y gives the best weights in one go (the **closed form**); the condition number is the largest stretch of a table divided by its smallest ('Linear regression in one formula').
- **Gradient, chain rule, gradient check:** the gradient is the list of slopes of a function, one per input, and points uphill; the chain rule multiplies the slopes of the links of a chain; a gradient check compares a gradient formula with the gradient measured by nudging ('Slopes: the derivative').
- **Gradient descent, learning rate, shrink factor:** walking downhill by steps of −η × gradient, where η (eta) is the learning rate; on a bowl a × t², one step multiplies the distance to the bottom by 1 − 2aη, and the walk diverges above η = 1 ÷ a ('Gradient descent by hand').
- **Average and spread:** the spread (standard deviation) is the typical distance of numbers from their average, the square root of their variance ('Randomness you can repeat'). `StandardScaler` is scikit-learn's step that turns each value into (value − average) ÷ spread ('The first model, end to end').
- **Broadcasting:** NumPy applying a row of d numbers to every row of a table without a loop ('Broadcasting: math without loops').
- **NumPy, pytest:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers.

> **From Kenji, head of the machine learning platform:** Priya's delivery line came out of one formula, but almost every other model on our platform will learn the other way, by walking downhill step by step. Last month a new model trained all night and learned nothing, and the cause was one forgotten line: nobody had put the inputs on the same scale. Before we build one training loop for every team, find Priya's line again by gradient descent, show me exactly what goes wrong without scaling, and prove that the walk lands on the formula's numbers to four decimal places.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run them on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Linear regression in one formula', whose line this page finds again; two from 'Gradient descent by hand', whose loop does the walking; one from 'Slopes: the derivative' (the chain rule behind the gradient), one from 'Batches, noise and bumpy ground' and one from 'The first model, end to end', where the inputs were first put on one scale. Two come from further back: dividing rows by their lengths in 'Search by meaning in NumPy', and the z-score of 'Messy data in SQL'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 070` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **matrix** is a table of numbers, and its **shape** n × m means n rows and m columns; X is the table of inputs with a column of ones in front, and Xᵀ is X with rows and columns swapped; a **gradient** is the list of slopes of a function, one per input.

**1.** *(review: 'Linear regression in one formula')* The normal equation (Xᵀ X) w = Xᵀ y is built from 77,453 training orders and the columns ones, km and kg. What is the shape of Xᵀ X?

- A. 3 × 3: every column dotted with every column, whatever the number of orders
- B. 77,453 × 77,453
- C. 77,453 × 3
- D. 3 × 77,453

**Your answer:**

**2.** *(review: 'Linear regression in one formula')* Even with only the plain inputs (ones, km, kg) and no near-copy of a column, the condition number of X (largest stretch ÷ smallest stretch) was 1,300. Why so large?

- A. The columns have very different sizes: ones, a few kilograms, and hundreds or thousands of kilometres
- B. 77,453 rows are too many for float64
- C. The weight column has missing values
- D. km and kg are near-copies of each other

**Your answer:**

**3.** *(review: 'Linear regression in one formula')* The line for the shop is days = 9.08 + 0.00666 × km + 0.139 × kg. What does it predict for a parcel that travels 1,000 km and weighs 10 kg?

- A. 15.74 days
- B. 17.13 days
- C. 18.52 days
- D. 75.68 days

**Your answer:**

**4.** *(review: 'Slopes: the derivative')* The squared error of one order is (w × x − y)². By the chain rule (the slope of a chain is the product of the slopes of its links, each taken at the value that reaches it), what is its slope with respect to w at w = 2, for an order with x = 3 and y = 4?

- A. 2
- B. 4
- C. 6
- D. 12

**Your answer:**

**5.** *(review: 'Gradient descent by hand')* Sam's loss is L(c) = the average of (fee − c)², and its slope is −2 × the average of (fee − c). The ten fees average 15.658 reais. What is the slope at c = 0, and which way does a step of gradient descent move c?

- A. +31.316: c gets smaller
- B. −15.658: c gets smaller
- C. −31.316: the ground falls towards larger c, so the step makes c larger (to 3.13 with a learning rate of 0.1)
- D. 0: c = 0 is already the bottom

**Your answer:**

**6.** *(review: 'Gradient descent by hand')* The learning rate that is safe depends on how steep the loss is, and for a real model nobody tells you that number. What does that page say practitioners do?

- A. Try a few rates ten times apart, such as 0.001, 0.01 and 0.1, and watch the loss
- B. Always use 1.0, the rate that works on (x − 3)²
- C. Use the smallest rate the computer can hold, to be safe
- D. Pick the rate at which the walk zig-zags the most

**Your answer:**

**7.** *(review: 'Batches, noise and bumpy ground')* With 1,000 made-up points, **mini-batches** of 100 (every step averages the gradient over 100 random points) reached a good line in 17 steps. With 1,000,000 points made the same way, what happened?

- A. They needed about 17,000 steps: the steps grow with the data
- B. They needed about 1,700 steps
- C. They needed 1 step
- D. The same 17 steps: the number of steps did not grow with the data, but one full-batch step (all the points at once) became far more expensive, 3.34 ms against 0.011 ms for a batch of 100

**Your answer:**

**8.** *(review: 'The first model, end to end')* In the first model's pipeline (a chain of steps trained and used as one), `StandardScaler` learned the average and the spread of each column on the training orders, and the exam orders were scaled with those same numbers. Why not let the exam orders use their own average and spread?

- A. Because computing a second average would be too slow
- B. Because the exam orders have no spread
- C. Everything the pipeline learns comes from the training orders only, so the exam cannot leak into the model, and every new order gets exactly the treatment the model was trained with
- D. Because scikit-learn cannot fit a scaler twice

**Your answer:**

**9.** *(review: 'Search by meaning in NumPy')* `normalize()` divides every row of a table of shape (n, 1024) by its own length: `vectors / lengths`, with the lengths computed with `keepdims=True` so that they have shape (n, 1). Why that shape?

- A. To save memory
- B. Because NumPy cannot divide a table by a vector
- C. So that the result is a vector of n numbers
- D. NumPy matches shapes from the right: (n, 1) stretches each row's length over its 1,024 columns; with shape (n,), NumPy would match n with the 1,024 columns and fail, or divide by the wrong numbers when n happens to be 1,024

**Your answer:**

**10.** *(review: 'Messy data in SQL')* The dearest item of the shop cost 6,735.00 reais; items cost 120.65 on average, with a standard deviation of 183.63. What is its **z-score** ((value − average) ÷ standard deviation)?

- A. 3.6
- B. 36.0
- C. 55.8
- D. 6,614.35

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why find a line by walking when a formula exists, the gradient of the loss, what raw columns do to the walk, how to predict the largest learning rate, standardization, the way back to days per km, and when to stop. Every new word is explained the first time it appears. Every number comes from [`gd_line.py`](../../labs/070-linear-regression-by-gradient-descent/gd_line.py) (practice step 3), run on this server; the times are medians of three runs, listed in [`results.md`](../../labs/070-linear-regression-by-gradient-descent/results.md).

### 1. The same line, found by walking

'Linear regression in one formula' found the best line for Orbit's parcels by solving the normal equation: one jump to the bottom of the bowl of the mean squared error (MSE). Picture that bowl again: for every choice of the three numbers w = (bias, weight per km, weight per kg), its height is the MSE of that line on the 77,453 training orders. The bottom is at w = (9.084855, 0.00666398, 0.13914007), with an MSE of 84.20 days².

**Gradient descent** reaches the same bottom the other way: start anywhere, here at w = (0, 0, 0), feel which way is uphill (the gradient), step the other way, repeat. It is the loop of 'Gradient descent by hand', now in three numbers:

> w ← w − η × gradient of the MSE at w

Read it as "replace w by w minus the learning rate η (eta) times the gradient of the MSE there". Why walk when a formula exists? 'Linear regression in one formula' listed the cases: many columns (the formula's table Xᵀ X needs 80 GB for 100,000 columns), losses with no formula, data that keeps arriving. Most models of the rest of the course learn by walking, from logistic regression to the language models of later phases. Linear regression is the best place to learn the walk, because here we **know the bottom**: the closed formula is a **reference implementation**, a trusted way to compute the same answer that we can compare against. So is scikit-learn's `LinearRegression` (scikit-learn is the well-known library of ready-made models). If the walk does not land on their numbers, the walk is wrong.

### 2. The gradient of the loss, read out loud

The walk needs the gradient of the MSE: for each of the three numbers, how much the MSE changes per unit of change of that number. 'Linear regression in one formula' wrote it down; here we work it out and check it. Take one order i with inputs xᵢ = (1, kmᵢ, kgᵢ) (the 1 is the bias column) and true days yᵢ. Its error is eᵢ = ŷᵢ − yᵢ, the prediction minus the truth. Its squared error eᵢ² is a chain: w gives the prediction, the prediction gives the error, the error is squared. By the chain rule of 'Slopes: the derivative', the slope of eᵢ² along the weight w_j is 2eᵢ (the slope of a square) times x_ij (the slope of the prediction along w_j, because w_j is multiplied by x_ij). The MSE is the average of the squares, so its slope is the average of these:

> ∂MSE/∂w_j = (2 ÷ n) × Σᵢ (ŷᵢ − yᵢ) × x_ij

Read it as "the slope of the MSE along weight j is two over n, times the sum over all orders of each order's error times that order's value in column j". ∂ (a curly d) means "partial": the slope along one number with the others held still. For the bias column every x_ij is 1, so its slope is two over n times the sum of the errors. A positive slope means "raising this weight makes the MSE bigger": the step lowers it.

**Worked example: three orders.** The three made-up orders of 'Linear regression in one formula': distances 1, 2 and 3 thousand km, delivery days 8, 12 and 13. Their best line is ŷ = 6 + 2.5x. Take a guess slightly off, w = (6, 2):

| Order | x (thousand km) | y (days) | ŷ = 6 + 2x | Error e = ŷ − y | e × 1 (bias column) | e × x (distance column) |
|---|---|---|---|---|---|---|
| 1 | 1 | 8 | 8 | 0 | 0 | 0 |
| 2 | 2 | 12 | 10 | −2 | −2 | −4 |
| 3 | 3 | 13 | 12 | −1 | −1 | −3 |
| **Sum** | | | | | **−3** | **−7** |

Times 2 ÷ 3: the gradient is **(−2, −4.667)**. Both slopes are negative: raising the bias or the weight lowers the MSE, so the step raises both, towards (6, 2.5). The MSE there is (0 + 4 + 1) ÷ 3 = 1.667. At the best line, w = (6, 2.5), the errors are 0.5, −1, 0.5: their sum is 0 and 0.5 × 1 − 1 × 2 + 0.5 × 3 = 0, so the gradient is (0, 0). The bottom of the bowl is where every slope is zero, as 'Linear regression in one formula' showed.

**All columns at once.** The column "e × 1" summed is the dot product of the errors with the column of ones; "e × x" summed is their dot product with the distance column. One dot product of the errors with every column of X is exactly what Xᵀ times the errors computes (Xᵀ has the columns of X as its rows). So the whole gradient is one line:

> ∇MSE = (2 ÷ n) × Xᵀ (X w − y)

Read it as "the gradient of the MSE is two over n, times X transposed, times the errors X w minus y". ∇ ("nabla") means "the gradient of". Shapes for the shop: X w is (77,453 × 3) · (3) = 77,453 predictions; minus y gives 77,453 errors; Xᵀ times them is (3 × 77,453) · (77,453) = **3 slopes**, one per number of w. In NumPy: `2 / n * X.T @ (X @ w - y)`. Writing a calculation as whole-array operations like this, instead of a Python loop over the rows, is called **vectorizing** it. Our module has both versions: `mse_gradient()` (one line) and `mse_gradient_loop()` (two loops, the formula read out loud). On the 77,453 orders they agree to within 7e-12, and the line takes **0.264 ms** against **192 ms** for the loop, about 730 times faster: the same multiplications, run in NumPy's compiled loops instead of Python's, as 'Search by meaning in NumPy' measured for dot products.

**Check it by nudging.** A gradient formula can be wrong without any error message, so we compare it with the gradient measured by nudging, `gradient_check()` of 'Slopes: the derivative'. By hand for the bias at w = (6, 2): nudge the bias up by 0.001 and the MSE becomes (0.001² + 1.999² + 0.999²) ÷ 3 = 1.664668; down by 0.001, (0.001² + 2.001² + 1.001²) ÷ 3 = 1.668668. The slope is (1.664668 − 1.668668) ÷ 0.002 = **−2.0**, the formula's number. On the shop, at w = (0, 0, 0), the formula gives (−26.977, −21,123.324, −72.765) and the nudged gradient agrees with a relative error of 8.2e-14. A gradient without its factor 2, a classic slip, fails the check (a test of this page makes sure).

Look at the three slopes at the start: **21,123 along the km weight, 27 along the bias**. The bowl rises 783 times faster along one weight than along another. That is the whole problem of the next part.

### 3. Raw columns: the stretched bowl

**How steep along one weight?** Move only the km weight by a small amount t. Every prediction changes by t × kmᵢ, so the MSE grows by about the average of (t × kmᵢ)², which is t² × the average of km². Along one weight, the bowl is a × t² with

> a_j = average of x_j²

Read it as "the steepness of the bowl along weight j is the average of the squares of column j". **Worked example**, the three orders: along the bias, the average of 1², 1², 1² is **1**; along the weight per thousand km, (1² + 2² + 3²) ÷ 3 = **4.667**. Write the same distances in km, 1,000, 2,000 and 3,000, and the steepness along their weight becomes 4,666,667: the unit alone made that direction a million times steeper. On the shop, the averages are 1 for the bias, 30.1 for kg and **723,288** for km (distances average 609 km with a spread of 593 km, so their squares average about 723,000).

The steepest and the flattest direction of the bowl are usually mixtures of the weights; they are the largest and the smallest stretch of the small table Xᵀ X ÷ n, the stretches of 'Matrices: tables that transform' (in math, its **eigenvalues**). Our function `steepness()` computes them with NumPy's `np.linalg.eigvalsh`. On the shop:

| Columns | Steepest | Flattest | Steepest ÷ flattest |
|---|---|---|---|
| ones, km, kg | 723,292 | 0.4308 | **1.68 million** |

The ratio is the condition number of Xᵀ X, 1.68 million, that 'Linear regression in one formula' measured. The steepest direction is almost pure "km weight". The flattest is mostly the bias, moved together with small opposite moves of the km and kg weights that cancel more than half of its effect on a typical parcel: there, the predictions hardly change, so the loss hardly cares. This is the stretched bowl x² + 10y² of 'Gradient descent by hand', stretched not 10 times but 1.68 million times.

**What it does to the walk.** We walked on the raw columns from w = (0, 0, 0), with the largest learning rate that does not fly away (part 4 explains how to find it), for 10,000 steps:

| | Bias | Per km | Per kg | Training MSE |
|---|---|---|---|---|
| after 10,000 steps | 0.1195 | 0.013920 | 0.2853 | **120.69** |
| closed formula (the bottom) | 9.0849 | 0.006664 | 0.1391 | 84.20 |
| always the training average | | | | 100.25 |

After 10,000 steps the walk's line is **worse than always predicting the average**. The bias has covered 0.12 of its 9.08 days; the other two weights are twice too large, making up for the missing bias. The walk did not crash, did not warn, and its loss went down at every step: it is crawling along the floor of a valley 1.68 million times longer than it is wide. This is what happened to the model that "trained all night and learned nothing".

### 4. The largest learning rate, and the speed of the crawl

**The limit.** On a bowl a × t², 'Gradient descent by hand' showed that one step multiplies the distance to the bottom by 1 − 2aη (the **shrink factor**). The walk flies away when that factor falls below −1, that is when η > 1 ÷ a. A bowl with several directions has one such factor per direction, and **one learning rate must serve them all**: the steepest direction sets the limit.

> largest learning rate = 1 ÷ steepness of the steepest direction

Read it as "the largest learning rate that does not diverge is one divided by how steep the bowl is in its steepest direction". **Worked example**, the three orders in thousands of km: the steepest stretch is 5.546, so the limit is 1 ÷ 5.546 = **0.180**. In km: 1 ÷ 4,666,667 = 0.000000214. On the shop: 1 ÷ 723,292 = **0.0000013826** (1.38 millionths). We checked the prediction by walking with rates around it:

| Learning rate | 0.5 × limit | 0.9 × limit | 0.99 × limit | 1.01 × limit | 1.1 × limit |
|---|---|---|---|---|---|
| Raw columns | stable | stable | stable | **diverged** after 365 steps | diverged after 40 steps |

The limit was right to within 1%, before a single step was taken. No guessing "0.001, 0.01, 0.1" is needed for a linear regression: its bowl can be measured.

**The crawl.** The flattest direction, steepness 0.4308, gets the shrink factor 1 − 2 × 0.4308 × 0.00000137 = **0.9999988** per step: each step removes 1.2 millionths of the distance that is left. How many steps make the distance 10 times smaller, one more correct digit? The number k with 0.9999988 multiplied by itself k times equal to 0.1: **1.95 million steps**. At 0.53 ms per step on our server, that is **17 minutes per digit**. We checked the crawl with 100,000 steps (practice step 3, `long`): after step 30,000, the MSE above the best line was 33.11, and the factor predicted 30.85 at step 60,000 and 28.07 at step 100,000; the walk measured 30.76 and 27.99. After 100,000 steps the bias was still 8.05 days off. Bringing it within 0.0001 would take about 9.6 million more steps, about 1.4 hours: an estimate from the factor, not a run.

**A better unit helps, but is not the cure.** With the distance in thousands of km (and kg unchanged), the steepest direction is 30.4, the flattest 0.230, a ratio of 132 instead of 1.68 million. The limit becomes 0.0329, and the walk reached the bottom in **905 steps**. Better, but it depends on someone choosing good units by hand, column by column.

### 5. Standardization: a round bowl

**Feature scaling** means changing the units of the inputs (the features) so that they have similar sizes. The most common way is **standardization**: from every value, subtract the column's average, and divide by the column's spread.

> z = (x − average) ÷ spread

Read it as "the standardized value is the value minus the column's average, divided by the column's spread". The **spread** is the standard deviation, the square root of the average squared distance from the average (NumPy's `x.std()`; scikit-learn's `StandardScaler` uses the same, dividing by n, not by n − 1: its documentation says so, and our test agrees with it to 12 digits). After standardizing, every column has average 0 and spread 1, and z reads as "how many spreads above the average".

**Worked example**, the three orders: distances 1, 2, 3 have average 2 and spread √((1 + 0 + 1) ÷ 3) = 0.8165, so they become −1.2247, 0 and 1.2247. On the shop (training orders): km average 609.42 and spread 593.21, kg average 2.46 and spread 4.91. An order of 2,130 km becomes (2,130 − 609.42) ÷ 593.21 = 2.56. A parcel of 0.5 kg becomes (0.5 − 2.46) ÷ 4.91 = −0.40.

**Why the bowl becomes round.** Along one weight, the steepness is the average of the column squared (part 3). For a standardized column that is spread² + average² = 1 + 0 = 1, the same as the column of ones. And because a standardized column averages 0, moving its weight does not shift the predictions up or down on average, so it no longer trades off against the bias. On the shop:

| Columns | Steepest | Flattest | Ratio | Largest learning rate |
|---|---|---|---|---|
| raw (ones, km, kg) | 723,292 | 0.4308 | 1.68 million | 0.00000138 |
| thousands of km, kg | 30.4 | 0.230 | 132 | 0.0329 |
| **standardized** | **1.0087** | **0.9913** | **1.0175** | **0.991** |

The bowl is almost round. What is left of the stretch, 1.0087 against 0.9913, comes from km and kg moving together a little (their correlation, a number from −1 to 1 that says how much two columns move together, is −0.0087). We walked with many learning rates (at most 10,000 steps each):

| Learning rate | 0.01 | 0.1 | 0.3 | **0.5** | 0.7 | 0.9 | 0.981 (0.99 × limit) | 1.001 (1.01 × limit) |
|---|---|---|---|---|---|---|---|---|
| Steps to the bottom | 850 | 77 | 19 | **4** | 19 | 78 | 761 | diverged |

Every row of 'Gradient descent by hand' comes back. On a bowl of steepness 1, η = 0.5 gives the factor 1 − 2 × 1 × 0.5 = 0: one step lands on the bottom, and our nearly round bowl needed 4. η and 1 − η take about the same number of steps (0.3 and 0.7: 19; 0.1 and 0.9: 77 and 78). The limit, 0.991, was again right to within 1%.

**Worked example: one step to the bottom.** Standardized, the three orders' bowl is perfectly round: steepness 1 in every direction. From w = (0, 0), the errors are −8, −12, −13; their sum is −33 and their dot product with z = (−1.2247, 0, 1.2247) is 9.798 − 15.922 = −6.124. The gradient is 2 ÷ 3 × (−33, −6.124) = (−22, −4.0825). One step with η = 0.5 gives w = (11, **2.0412**). The gradient there is (0, 0): the bottom, in one step. (The bias, 11, is the average of the delivery days: with every column averaging 0, the best line passes through the averages.)

**Learn on the training orders, apply everywhere.** The average and the spread are learned from the training orders only (`Standardizer.fit()`), then applied unchanged to every other row (`transform()`): the test orders, and every new order at checkout. Scaled with the training numbers, the test orders' columns have averages −0.064 and −0.081 and spreads 1.005 and 0.843, not 0 and 1, because the newer orders are a little shorter and lighter. That is correct: the model must see a new order through the same glasses it was trained with. Fitting a second scaler on the test orders would give the same parcel a different number depending on what else was in the batch, and fitting on all orders would leak the exam into training (the rule of 'Look before you model'). An honest detail: for this plain line the scaler's numbers do not change the final line at all (part 6), only the walk; they will change it as soon as a price on large weights appears ('Regularization: L1 and L2'), and the rule is the same for every model.

Other scalings exist. **Min-max scaling** maps each column to the range 0 to 1 (value − smallest) ÷ (largest − smallest); one extreme value, such as the 184.4 kg parcel, then squeezes all the others near 0. Standardization is the usual default for linear models and gradient descent.

### 6. Back to days per km and days per kg

The walk on standardized columns learns a line in "days per spread": ŷ = b′ + w′₁ z₁ + w′₂ z₂. To read it in days per km, put z = (x − average) ÷ spread back in and multiply out:

> w_j = w′_j ÷ spread_j        b = b′ − Σ_j w_j × average_j

Read them as "each original weight is the scaled weight divided by its column's spread; the original bias is the scaled bias minus, for every column, the original weight times the column's average". **Worked example**, the three orders: the scaled line is 11 + 2.0412 z. The weight is 2.0412 ÷ 0.8165 = **2.5** days per thousand km, and the bias is 11 − 2.5 × 2 = **6**: the line 6 + 2.5x of the closed formula.

**On the shop**, `LinearRegressionGD(learning_rate=0.5)` stopped after 4 steps at the scaled line

> days = 13.488511 + 3.953142 × z_km + 0.682485 × z_kg

Read it as "the average parcel takes 13.49 days; one spread more distance (593 km) adds 3.95 days; one spread more weight (4.9 kg) adds 0.68 days". Back in the original units: 3.953142 ÷ 593.2102 = **0.00666398** days per km, 0.682485 ÷ 4.9050 = **0.13914007** days per kg, and 13.488511 − 0.00666398 × 609.4178 − 0.13914007 × 2.4616 = **9.084855** days. The largest difference from the closed formula, and from scikit-learn's `LinearRegression`, is **2.5e-8**: equal to four decimal places, as Kenji asked, and to seven. The test RMSE is 6.9787 days for both lines. Scaling changed the walk, not the answer: the same bottom, measured in other units.

Time: the walk took **3.64 ms** to fit, the closed formula **1.03 ms**. For two inputs, the formula wins; the walk earns its place where the formula cannot go.

### 7. When to stop, and what to do when it does not stop

**The convergence check.** A walk never lands exactly on the bottom, so it needs a stopping rule. Ours is the first rule of 'Gradient descent by hand': stop when the length of the gradient (√ of the sum of its squared slopes) is at most a **tolerance**, here 1e-6 (0.000001), measured on the standardized columns. The ground is then flat enough to call it the bottom. A walk that stops this way has **converged**. What each tolerance costs and buys, at η = 0.1:

| Stop when the gradient length is at most | 1e-1 | 1e-2 | 1e-4 | 1e-6 | 1e-8 | 1e-10 |
|---|---|---|---|---|---|---|
| Steps | 26 | 36 | 57 | 77 | 98 | 119 |
| Bias off by | 0.027 | 0.0029 | 2.6e-5 | 3.0e-7 | 2.7e-9 | 2.4e-11 |

About **10 steps per extra digit**: at η = 0.1 every step keeps about 1 − 2 × 1 × 0.1 = 0.8 of the distance, and 0.8 multiplied by itself 10 times is 0.107. Four decimal places need a tolerance of about 1e-4; our default, 1e-6, leaves room. The tolerance means something only on scaled columns: on raw columns the gradient's length is almost all km slope (21,123 at the start), so a tolerance there says little about the bias.

The other rule, "stop when the loss changed by at most 1e-6 in one step", stopped too early here too: with η = 0.001 it stopped after 3,394 steps with the bias 0.015 days short, because tiny steps change the loss very little even far from the bottom ('Gradient descent by hand' saw the same).

**When it does not converge**, read why it stopped. `LinearRegressionGD` keeps `stopped_because` and warns with a `NotConvergedWarning` that says what to try (scikit-learn's models warn the same way, with a `ConvergenceWarning`):

1. **"diverged"**: the learning rate is too big. Lower it below 1 ÷ the steepest steepness (`largest_stable_learning_rate()` computes it), or divide it by 10 and try again. A loss that grows from step to step means the same.
2. **"max_steps"**: the walk is crawling. First standardize (it turned millions of steps into 4), then raise the learning rate towards the limit, and only then allow more steps.
3. **In both cases, watch the loss**: below the limit it must fall at every step; and compare the result with a reference on a sample, here the closed formula.

**Mini-batches.** Our walk looks at all 77,453 orders in every step. Looking at a small random batch per step, the way large models train, is the subject of 'Batches, noise and bumpy ground'. scikit-learn's `SGDRegressor` does that for linear regression, and by default adds a small price for large weights (`penalty='l2'`, `alpha=0.0001` in version 1.10, checked with `help()`), so its answer is not exactly the plain line.

### Key terms

| Term | Meaning |
|---|---|
| **Gradient of the loss** | The list of slopes of the loss, one per weight; for the MSE of a line, (2 ÷ n) × Xᵀ (X w − y): two over n times each column dotted with the errors |
| **Vectorizing** | Writing a calculation as whole-array operations instead of a Python loop over the rows; the gradient line was about 730 times faster than the loop |
| **Steepness of a direction** | How fast the loss rises when the weights move away from the bottom in that direction: the a of a bowl a × t²; along one weight of a line, the average of that column squared |
| **Stretched bowl** | A loss far steeper in one direction than another; raw km and kg gave a ratio of 1.68 million, the condition number of Xᵀ X |
| **Largest stable learning rate** | 1 ÷ the steepness of the steepest direction; above it gradient descent diverges (1.38 millionths on raw columns, 0.991 standardized) |
| **Feature scaling** | Changing the units of the inputs so they have similar sizes, which makes the bowl round and the walk fast |
| **Standardization** | z = (x − average) ÷ spread for every column, with the average and spread learned on the training rows only |
| **Min-max scaling** | (x − smallest) ÷ (largest − smallest): every column from 0 to 1; sensitive to one extreme value |
| **Original units** | The weights turned back from "per spread" to "per km": w = w′ ÷ spread, b = b′ − Σ w × average |
| **Convergence check** | The stopping rule that says the walk reached the bottom; here, the length of the gradient is at most a tolerance such as 1e-6 |
| **Reference implementation** | A trusted way to compute the same answer, to compare against: here the closed formula and scikit-learn's `LinearRegression` |

### Common mistakes

- Running gradient descent on raw columns. On km and kg the walk was stable, its loss fell at every step, and after 10,000 steps its line was worse than the average (MSE 120.69 against 100.25). No error, no crash: standardize first.
- Fitting the scaler on all the data, or a second scaler on the test rows. Learn the average and the spread on the training rows; apply them unchanged to every other row.
- Reading the scaled weights as days per km. 3.95 is days per spread of distance (593 km); divide by the spread to get 0.00666 days per km, and fix the bias too.
- Forgetting the 2 ÷ n, or the transpose, in the gradient. A wrong gradient trains badly without any error message: check it against nudging.
- Treating "it ran all its steps" as "it converged". Read why the loop stopped.
- Picking the learning rate by luck. For a linear regression the limit is 1 ÷ the steepest stretch of Xᵀ X ÷ n: measure it.
- Stopping on "the loss stopped changing" with a small learning rate. It stopped 0.015 days short; use the length of the gradient.
- Comparing four decimal places on a weight of 0.0067. "Equal to four decimals" says little about a small weight: compare relative differences too, as the tests of this page do.

### Read more

- scikit-learn user guide, [*Stochastic Gradient Descent*](https://scikit-learn.org/stable/modules/sgd.html), section "Tips on Practical Use": "Stochastic Gradient Descent is sensitive to feature scaling", and "the same scaling must be applied to the test vector".
- scikit-learn documentation, [*StandardScaler*](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html) (the biased spread, `numpy.std(x, ddof=0)`) and the user guide [*Preprocessing data*](https://scikit-learn.org/stable/modules/preprocessing.html), section "Standardization, or mean removal and variance scaling".
- Google's Machine Learning Crash Course, [*Numerical data: Normalization*](https://developers.google.com/machine-learning/crash-course/numerical-data/normalization): z-score scaling and linear (min-max) scaling, and why scaled features help models converge more quickly.
- Wikipedia, [*Feature scaling*](https://en.wikipedia.org/wiki/Feature_scaling).
- Stanford CS231n notes, [*Neural Networks Part 2: Setting up the Data and the Loss*](https://cs231n.github.io/neural-networks-2/), section "Data Preprocessing": subtracting the mean and dividing by the standard deviation, computed on the training data only.
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). It standardizes the inputs before anything else, for the reason of part 5's last paragraph: once weights pay a price, their units matter.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/070-linear-regression-by-gradient-descent/`](../../gym/070-linear-regression-by-gradient-descent/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/linear_regression_gd.py`](../../src/scratch/linear/linear_regression_gd.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/070-linear-regression-by-gradient-descent/task.py`](../../gym/070-linear-regression-by-gradient-descent/task.py). Its top explains every word. The **gradient** is the list of slopes of the mean squared error (MSE), one per weight; **standardizing** turns every value into (value − column average) ÷ column spread. The walk itself is given: `fit_line()` calls `gradient_descent()` of 'Gradient descent by hand', so you do not write the loop again. Four places are marked `# YOUR CODE`:

1. **`mse_gradient(xb, y, w)`**: theory part 2, (2 ÷ n) × Xᵀ (X w − y). One line.
2. **`Standardizer.fit(x)`**: one average and one spread per column, with `x.mean(axis=0)` and `x.std(axis=0)` (`axis=0` means "down the rows": one number per column). Two lines.
3. **`Standardizer.transform(x)`**: (x − average) ÷ spread; broadcasting applies the numbers to every row. One line.
4. **`Standardizer.to_original_units(bias, weights)`**: theory part 6, w = w′ ÷ spread, b = b′ − Σ w × average. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/070-linear-regression-by-gradient-descent
```

Before you write anything: `9 failed`. The tests check the gradient of the three orders, (−2, −4.667), and that it is zero at the bottom; compare your gradient with the one measured by nudging (`gradient_check()` of 'Slopes: the derivative'); compare your averages, spreads and scaled rows with **scikit-learn's** `StandardScaler` (the well-known library's scaler); check that the scaled line 11 + 2.0412 z turns back into 6 + 2.5 x; check that the three orders need one step at η = 0.5; compare your final bias and weights with scikit-learn's `LinearRegression` to four decimal places; and check that without scaling the same walk does not get there. When you see `9 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/070-linear-regression-by-gradient-descent/task.py
```

It prints the gradient of the three orders, walks them standardized, then walks the shop's 77,453 training orders twice: on the raw km and kg with the largest learning rate that works, and standardized with η = 0.5. What it printed on our server with the solution, in about 9 seconds:

```
three orders: gradient at (6, 2) [-2.0, -4.667]  (page: [-2.0, -4.667])
              standardized, η = 0.5: bias 6.000, weight 2.500 after 1 step(s)  (page: 6.000, 2.500 after 1)
shop, raw km and kg, η = 1.37e-06: 10,000 steps (max_steps), bias 0.119, per km 0.01392, per kg 0.2853
shop, standardized, η = 0.5: 4 steps (gradient), bias 9.0849, per km 0.006664, per kg 0.13914
               (page: closed formula 9.0849, 0.006664, 0.13914)
```

Read the two shop lines next to each other: the same data, the same loop, the same loss. One ran out of 10,000 steps with a bias of 0.12 days; the other stopped after 4 steps on the closed formula's numbers. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`gd_line.py`](../../labs/070-linear-regression-by-gradient-descent/gd_line.py) uses the finished code of `src/scratch/linear/` and `src/scratch/numbers/`, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About 20 seconds:

```bash
uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py
```

What it printed on our server in one run (some long lines are cut at the end):

```
0. The three orders of the page: the line is days = 6 + 2.5 x thousand km
   thousands of km: steepest 5.546, flattest 0.1202, limit 0.1803; η = 0.1713: 331 steps (gradient), bias 6.0000, weight per thousand km 2.5000
                km: steepest 4.667e+06, flattest 0.1429, limit 2.143e-07; η = 2.036e-07: 10,000 steps (max_steps), bias 0.0035, weight per thousand km 5.0699
      standardized: steepest 1, flattest 1, limit 1; η = 0.5: 1 steps (gradient), bias 6.0000, weight per thousand km 2.5000

1. The data and the line every walk must reach
   training 77,453 orders, test 18,525
   distance_km: training average    609.42, spread   593.21, largest   5338.6
     weight_kg: training average      2.46, spread     4.91, largest    184.4
   correlation of km and kg on the training orders: -0.0087
   closed formula: bias 9.084855, weights per km 0.00666398, per kg 0.13914007
   training MSE: line 84.20, baseline (training average) 100.25

2. The gradient of the MSE: (2 / n) Xᵀ (X w − y)
   at w = [0.0, 0.0, 0.0]: formula [-26.977, -21123.324, -72.765], loop agrees to 3.6e-12, nudging: relative error 8.2e-14 (ok: True)
   at w = [9.0, 0.006, 0.1]: formula [-1.172, -1179.375, -4.734], loop agrees to 6.8e-12, nudging: relative error 5.5e-13 (ok: True)
   time of one gradient on 77,453 orders: formula 0.324 ms, loop 195 ms (601 times slower) (medians)

3. Raw columns (km, kg): the stretched bowl
   bowl: steepest 723,292, flattest 0.430835, ratio (condition number of Xᵀ X) 1.67881e+06; predicted largest learning rate ...
   learning rates around the limit (at most 2,000 steps each):
     η = 6.91284e-07   2,000 steps, stopped: max_steps
     η = 1.24431e-06   2,000 steps, stopped: max_steps
     η = 1.36874e-06   2,000 steps, stopped: max_steps
     η = 1.39639e-06     365 steps, stopped: diverged
     η = 1.52082e-06      40 steps, stopped: diverged
   η = 1.369e-06 for 10,000 steps: stopped: max_steps
     bias 0.1195 (closed formula 9.0849), per km 0.013920 (0.006664), per kg 0.2853 (0.1391)
     training MSE 120.69: the best line has 84.20, always the average 100.25; gradient length at the end 16.3
     flattest direction: each step keeps 0.999998821 of its distance; one more correct digit takes 1,952,329 steps, 19 minutes ...

4. The distance in thousands of km, weight in kg
   bowl: steepest 30.4033, flattest 0.230451, ratio (condition number of Xᵀ X) 131.929; predicted largest learning rate ...
     η = 0.01645    1,697 steps, stopped: gradient, bias off by 1.4e-06
     η = 0.0296       940 steps, stopped: gradient, bias off by 1.4e-06
     η = 0.03256      905 steps, stopped: gradient, bias off by 6.5e-07

5. Standardized columns: (value - training average) ÷ training spread
   averages [609.4178, 2.4616], spreads [593.2102, 4.905]
   scaled training columns: averages [0.0, -0.0], spreads [1.0, 1.0]
   scaled test columns (with the TRAINING numbers): averages [-0.064, -0.081], spreads [1.005, 0.843]
   bowl: steepest 1.0087, flattest 0.991302, ratio (condition number of Xᵀ X) 1.01755; predicted largest learning rate ...
   learning rates (at most 10,000 steps each):
     η = 0.01            850 steps, stopped: gradient
     η = 0.1              77 steps, stopped: gradient
     η = 0.3              19 steps, stopped: gradient
     η = 0.5               4 steps, stopped: gradient
     η = 0.7              19 steps, stopped: gradient
     η = 0.9              78 steps, stopped: gradient
     η = 0.981463        761 steps, stopped: gradient
     η = 1.00129         449 steps, stopped: diverged
   LinearRegressionGD(learning_rate=0.5): 4 steps, gradient
     scaled line: bias 13.488511, weights [3.953142, 0.682485]
     back in km and kg: bias 9.084855, per km 0.00666398, per kg 0.13914007
     largest difference from the closed-formula line: 2.5e-08
     largest difference from the scikit-learn line: 2.5e-08
     test RMSE 6.9787 days (closed formula 6.9787)
     time to fit (median): gradient descent 3.79 ms, closed formula 1.02 ms

6. The stopping rule (standardized columns, η = 0.1)
   gradient length ≤ 1e-01 :   26 steps, bias off by 2.7e-02, weights off by 5.6e-04
   gradient length ≤ 1e-02 :   36 steps, bias off by 2.9e-03, weights off by 6.6e-05
   gradient length ≤ 1e-04 :   57 steps, bias off by 2.6e-05, weights off by 7.2e-07
   gradient length ≤ 1e-06 :   77 steps, bias off by 3.0e-07, weights off by 9.5e-09
   gradient length ≤ 1e-08 :   98 steps, bias off by 2.7e-09, weights off by 1.0e-10
   gradient length ≤ 1e-10 :  119 steps, bias off by 2.4e-11, weights off by 1.0e-12
   loss changed by ≤ 1e-6, η = 0.1: 42 steps, scaled bias 13.4874 (bottom 13.4885), MSE 84.2040
   loss changed by ≤ 1e-6, η = 0.001: 3,394 steps, scaled bias 13.4734 (bottom 13.4885), MSE 84.2042
```

What to look at:

- **Part 0:** the same three orders, three units. In thousands of km, 331 steps; in km, 10,000 steps end with a bias of 0.0035 instead of 6; standardized, 1 step.
- **Part 2:** the slope along the km weight, 21,123, against 27 along the bias: the stretch, visible in the first gradient.
- **Part 3:** the predicted limit separates the stable rates from the diverging ones; the line after 10,000 steps is worse than the average.
- **Parts 4 and 5:** the ratio falls from 1.68 million to 132 to 1.0175, and the steps from millions to 905 to 4. The weights back in km and kg equal the closed formula's to 2.5e-8.
- **Part 6:** ten steps per digit, and the early stop of the "loss stopped changing" rule.

We ran parts 1 to 6 three times; every number except the times was the same in each run, and the theory gives the medians of the times. They move between runs by up to a third, on a server that other programs share (this run's gradient took 0.324 ms, the median of three runs was 0.264 ms). To check the prediction of the crawl, run part 7 (about a minute; it walks 100,000 steps on the raw columns):

```bash
uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py long
```

```
7. Raw columns, 100,000 steps
   after  30,000 steps: bias 0.3375, MSE above the best 33.110 (predicted from step 30,000: 33.110)
   after  60,000 steps: bias 0.6439, MSE above the best 30.760 (predicted from step 30,000: 30.848)
   after 100,000 steps: bias 1.0331, MSE above the best 27.989 (predicted from step 30,000: 28.071)
   the bias is still 8.05 days off; to bring it within 0.0001 at 1,952,329 steps per digit: about 9.6 million more steps, 1.4 hours at 0.51 ms a step (an estimate, not run)
```

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_linear_linear_regression_gd.py
```

[`tests/test_scratch_linear_linear_regression_gd.py`](../../tests/test_scratch_linear_linear_regression_gd.py) compares `LinearRegressionGD` with **scikit-learn's** `LinearRegression` and with the closed formula of 'Linear regression in one formula' on made-up data with 1 to 4 inputs of very different sizes, to four decimal places and to a relative difference of 1e-5; `Standardizer` with scikit-learn's `StandardScaler` to at least 10 digits, also on test rows and on a column whose spread is 0; the gradient with the loop, with nudging, and with a deliberately wrong formula that the check must reject; and that the predicted largest learning rate separates stable walks from diverging ones. On ours: `17 passed` in about 1.5 seconds.

The module, [`src/scratch/linear/linear_regression_gd.py`](../../src/scratch/linear/linear_regression_gd.py), is a new file next to the closed formula's, not a third `method` of its `LinearRegression`: the walk has settings the formula does not need (learning rate, steps, tolerance, scaling) and a result of its own (steps, the reason it stopped, the path). Both classes have the same `fit()`, `predict()`, `.bias` and `.weights`, so a page can swap one for the other. Use it like this:

```python
from scratch.linear.linear_regression_gd import LinearRegressionGD

line = LinearRegressionGD(learning_rate=0.5).fit(x_train, y_train)  # standardizes inside
print(line.bias, line.weights, line.steps, line.converged)  # in days, per km, per kg
```

### What you built

- The gradient of the MSE, the standardizer and the way back to days per km, written by you: [`gym/070-linear-regression-by-gradient-descent/task.py`](../../gym/070-linear-regression-by-gradient-descent/task.py)
- The finished module in the library of ideas built by hand: `mse_loss()`, `mse_gradient()`, `mse_gradient_loop()`, `steepness()`, `largest_stable_learning_rate()`, the class `Standardizer` and the class `LinearRegressionGD`, which walks with `gradient_descent()` of `scratch.numbers` and warns when it does not converge: [`src/scratch/linear/linear_regression_gd.py`](../../src/scratch/linear/linear_regression_gd.py), with tests against scikit-learn in [`tests/test_scratch_linear_linear_regression_gd.py`](../../tests/test_scratch_linear_linear_regression_gd.py)
- A lab that walks the shop in three units, predicts the learning rate and the crawl, and checks them: [`labs/070-linear-regression-by-gradient-descent/gd_line.py`](../../labs/070-linear-regression-by-gradient-descent/gd_line.py), with every number in [`results.md`](../../labs/070-linear-regression-by-gradient-descent/results.md)
- An answer for Kenji: on raw columns the walk is stable and useless (after 10,000 steps, worse than the average; about 1.4 hours to reach the formula's line); standardized, 4 steps and the formula's weights to 2.5e-8. The forgotten line costs a factor of millions, and the largest learning rate can be computed before training.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **MSE** (mean squared error) is the average of (prediction − truth)²; its **gradient** is the list of its slopes, one per weight; **gradient descent** steps against the gradient, each step the **learning rate** η times the gradient; **standardizing** a column turns each value into (value − average) ÷ spread, with the numbers of the training orders.

**1.** Three orders: distances 1, 2, 3 (thousand km), days 8, 12, 13. What is the gradient of the MSE at the line w = (bias 6, weight 2), using (2 ÷ n) × Xᵀ (X w − y)?

- A. (−3, −7)
- B. (−1, −2.333)
- C. (2, 4.667)
- D. (−2, −4.667)

**Your answer:**

**2.** On the raw columns (km and kg), 10,000 steps with the largest learning rate that worked ended with a training MSE of 120.69, worse than always predicting the average (100.25). Why?

- A. The bowl is 1.68 million times steeper along the km weight than in its flattest direction: the learning rate must stay below 1.38 millionths because of km, and at that rate the bias crawls (0.12 of its 9.08 days after 10,000 steps)
- B. The data has too many rows for gradient descent
- C. The gradient formula does not work on raw columns
- D. 10,000 steps are always too few for a linear regression

**Your answer:**

**3.** The steepest direction of the raw bowl has steepness 723,292, and the predicted largest learning rate is 1 ÷ 723,292 = 1.38 millionths. At 1.01 times that rate, the walk diverged after 365 steps. Why?

- A. Every learning rate above one millionth diverges on any data
- B. Along the steepest direction one step multiplies the distance to the bottom by 1 − 2aη; with a = 723,292 and η above 1 ÷ a, that factor is below −1, so every jump lands farther away
- C. The walk ran out of steps
- D. Scaling was switched on

**Your answer:**

**4.** Scaled with the training average and spread, the test orders' columns had averages of −0.064 and −0.081, not 0. What should you do?

- A. Fit a second scaler on the test orders, so that their averages become 0
- B. Fit the scaler on all orders, training and test together
- C. Drop the test orders whose scaled values are far from 0
- D. Nothing: test and new orders are always scaled with the training numbers; their averages differ from 0 because the newer orders really are a little shorter and lighter

**Your answer:**

**5.** The walk on standardized columns learned 3.953142 days per spread of distance, and the training spread of the distance is 593.21 km (average 609.42 km). What is the weight in days per km?

- A. 0.0000112
- B. 0.00649
- C. 0.00666
- D. 2,345

**Your answer:**

**6.** Standardized, the shop's walk with η = 0.5 reached the bottom in 4 steps, and the three orders in 1 step. Why?

- A. 0.5 is the largest learning rate that works
- B. Standardized, the bowl is almost round (steepness between 0.991 and 1.009 in every direction), and on a bowl of steepness 1 one step with η = 0.5 multiplies the distance by 1 − 2 × 1 × 0.5 = 0; the three orders' bowl is exactly round, the shop's nearly, so a small leftover took three more steps
- C. The walk started from the closed formula's answer
- D. A learning rate of 0.5 halves the gradient, and four halvings reach the tolerance

**Your answer:**

**7.** At η = 0.1 on standardized columns, each tenfold smaller tolerance cost about 10 more steps (26, 36, ... 119 steps for 1e-1 to 1e-10). Why about 10?

- A. Because the tolerance is divided by 10 each time
- B. One step keeps about 1 − 2 × 1 × 0.1 = 0.8 of the distance to the bottom, and 0.8 multiplied by itself 10 times is 0.107: about ten steps per factor of ten
- C. NumPy computes about ten digits per step
- D. The loss falls by 10% at every step

**Your answer:**

**8.** A walk stops and `LinearRegressionGD` warns: stopped after 365 steps (diverged). What do you do first?

- A. Allow more steps
- B. Switch the scaling off
- C. Raise the tolerance
- D. Lower the learning rate, below 1 ÷ the steepness of the steepest direction or ten times smaller, and standardize first if the columns have very different sizes

**Your answer:**

**9.** Which statement about scaling a plain linear regression (no price on large weights) is true?

- A. It changes the walk, not the answer: turned back into km and kg, the standardized walk's line matched the closed formula to 2.5e-8, and the test RMSE was 6.9787 days for both
- B. It changes the predictions, which is why the test RMSE improved
- C. The closed formula also needs scaled columns to find the right line
- D. After scaling, the learned weights are in days per km

**Your answer:**

**10.** One gradient on 77,453 orders took 0.264 ms as `2 / n * X.T @ (X @ w - y)` and 192 ms as a Python loop over the orders. What explains the difference?

- A. NumPy skips the orders whose error is 0
- B. The one line computes an approximate gradient
- C. Both make the same multiplications, one dot product of the errors with each column, but the line runs them in NumPy's compiled loops instead of Python's
- D. The loop is slower because it uses float32

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Gradient descent:** finding the weights by small steps against the gradient (the list of slopes) of the loss; the **learning rate** is the size of a step.
- **MSE:** mean squared error, the average of (prediction − truth)², the loss of linear regression.
- **Feature scaling / standardization:** putting the inputs on similar scales; standardization subtracts each column's average and divides by its standard deviation.
- **Closed form:** the best weights of a linear regression from one formula, the normal equation (Xᵀ X) w = Xᵀ y.

### Machine learning engineering

**1. Why does gradient descent need the features to be scaled?**

*Steepness per direction, one learning rate for all, who sets the limit and who crawls. Say the numbers.*

**2. Derive the gradient of the MSE for linear regression, and tell me how you would check it.**

*Chain rule for one order, average, then the matrix form. Two independent checks.*

**3. How do you choose the learning rate, and how do you know gradient descent has converged?**

*A limit you can compute for this model, and the general recipe. The stopping rule, and the one that fools you.*

**4. How do you standardize, which data do you fit the scaler on, and how do you read the weights afterwards?**

*Training only, then apply. The way back to the original units.*

**5. For linear regression, would you use gradient descent or the closed form?**

*What we measured on two inputs, and when the answer flips.*

**6. Does scaling change the solution of a linear regression?**

*Plain least squares, with a price on weights, and models that do not care.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the bank question "write linear regression from scratch, closed form and gradient descent" (ML 82) is answered in 'Linear regression in one formula', and this page is the full version of its second half. The same walk comes back in the bank questions of 'Logistic regression by hand' (implement logistic regression with gradient descent) and 'Regularization: L1 and L2'.

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 070 | [Linear regression by gradient descent](phase-07-linear-models/070-linear-regression-by-gradient-descent.md) | Scratch | 7/10 | 9/10 | 2027-03-04 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 070 · Linear regression by gradient descent | Delivery days from distance and weight by gradient descent on standardized columns (scratch.linear.linear_regression_gd, η = 0.5), 77,453 training orders | 4 steps, 3.6 ms; weights equal to the closed formula's to 2.5e-8; test RMSE 6.9787 days | the same walk on raw km and kg: 10,000 steps, bias 0.12 instead of 9.08, training MSE 120.69 (worse than the average's 100.25); closed formula 1.0 ms | `uv run python labs/070-linear-regression-by-gradient-descent/gd_line.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 070: linear regression by gradient descent"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Linear regression in one formula', theory part 4: Xᵀ X dots every column of X with every column, so it is (d + 1) × (d + 1) whatever the number of rows: here 3 × 3, 72 bytes. This page uses the same small table: its stretches, divided by n, are the steepness of the bowl in its steepest and flattest directions.
*Why not the others:* B: a table of 77,453 × 77,453 would be X Xᵀ, the rows dotted with each other, which nobody builds. C: that is the shape of X itself. D: that is the shape of Xᵀ.

**2. A.** Taught in 'Linear regression in one formula', theory part 7: "even our plain inputs have 1,300, because the columns have very different sizes (thousands of km, a few kg, and the ones)", and the stretched bowl of 'Gradient descent by hand' is the same problem in small. This page turns that remark into numbers: the condition number of Xᵀ X, 1.68 million, is the ratio of the steepest to the flattest direction of the walk's bowl.
*Why not the others:* B: rows do not change how stretched the columns are; 77,453 rows took 1 ms. C: the 16 orders without a weight were left out. D: km and kg are nearly unrelated (correlation −0.0087); the near-copy of that page was the miles column.

**3. B.** Taught in 'Linear regression in one formula', theory part 1: 9.08 + 0.00666 × 1,000 + 0.139 × 10 = 9.08 + 6.66 + 1.39 = 17.13 days. Each weight reads in days per unit: 6.66 days per 1,000 km, 1.39 days per 10 kg. This page finds the same line by walking, and turns the walk's "days per spread" back into these units.
*Why not the others:* A: 15.74 forgets the weight (9.08 + 6.66). C: 18.52 counts the weight twice. D: 75.68 multiplies the distance by 0.0666, ten times the weight.

**4. D.** Taught in 'Slopes: the derivative', theory part 6: the chain is w → u = w × x − y → u². At w = 2: u = 6 − 4 = 2. The slope of u² is 2u = 4, the slope of u along w is x = 3, and the product is 4 × 3 = 12. This is the gradient of one order's squared error, 2 × error × input, which this page averages over all orders.
*Why not the others:* A: 2 is the error itself, u. B: 4 is the slope of the square only; it forgets the inner link. C: 6 is error × input; it forgets the 2 of the square.

**5. C.** Taught in 'Gradient descent by hand', theory part 6: at c = 0 the average miss (fee − c) is the average fee, 15.658, so the slope is −2 × 15.658 = −31.316. A negative slope means the loss falls towards larger c; the step −η × slope = −0.1 × (−31.316) = +3.13 moves c to 3.1316. This page does the same in three numbers: a negative slope along the bias raises the bias.
*Why not the others:* A: the sign is wrong; fees above c make the average miss positive and the slope negative. B: −15.658 forgets the factor 2 of the square. D: the slope is 0 only at the average fee, 15.658.

**6. A.** Taught in 'Gradient descent by hand', theory part 4: "the safe learning rate depends on how steep the function is, and nobody tells you that number for a real model: that is why practitioners try a few rates, ten times apart (0.001, 0.01, 0.1), and watch the loss." For a linear regression this page goes further: its steepness can be computed, and the limit is 1 ÷ the steepest stretch of Xᵀ X ÷ n.
*Why not the others:* B: 1.0 made (x − 3)² bounce for ever, and would diverge on any steeper bowl. C: a tiny rate is safe but crawls: 7,796 steps instead of 70 at η = 0.001. D: a walk that zig-zags is near its limit; the most zig-zag is just before divergence.

**7. D.** Taught in 'Batches, noise and bumpy ground', theory part 3: with a million points, mini-batches of 100 needed the same 17 steps as with a thousand; one full-batch gradient cost 3.34 ms, one batch of 100 about 0.011 ms. That is why large models train on mini-batches. This page's walk uses all 77,453 orders at every step, the full batch, and points to that page for the rest.
*Why not the others:* A and B: the number of steps did not grow with the data; that was the surprise of the measurement. C: one step was enough only for the full batch with the perfect rate 0.5 on that page's nearly round bowl.

**8. C.** Taught in 'The first model, end to end', theory part 5: "Everything is learned from the training orders only", so the exam does not leak into the model, and "a new order gets exactly the same treatment" because the numbers travel inside the pipeline. This page's `Standardizer` follows the same rule: fit on the training orders, transform everything else with those numbers.
*Why not the others:* A: speed has nothing to do with it; a second average takes microseconds. B: the exam orders have a spread like any set of numbers. D: a scaler can be fitted as often as you like; the question is on which rows.

**9. D.** Taught in 'Search by meaning in NumPy', theory part 4: broadcasting lines up shapes from the right. (n, 1024) divided by (n, 1): the n's match and the 1 is stretched over the 1,024 columns, so every row is divided by its own length. With (n,), NumPy would compare n with 1,024. This page's standardizer is the opposite case: it divides by d spreads of shape (d,), one per column, which lines up with the columns on purpose.
*Why not the others:* A: both shapes hold the same n numbers. B: NumPy divides tables by vectors all the time, when the shapes line up. C: the result keeps the shape of the table, (n, 1024), with every row of length 1.

**10. B.** Taught in 'Messy data in SQL', theory part 8: z = (6,735.00 − 120.65) ÷ 183.63 = 6,614.35 ÷ 183.63 = 36.0: the item is 36 standard deviations above the average, an outlier by any rule. Standardizing a column, on this page, computes exactly this number for every value of the column, with the average and the spread of the training orders.
*Why not the others:* A: 3.6 is ten times too small; recheck the division. C: 55.8 is the price divided by the average, 6,735 ÷ 120.65. D: 6,614.35 is the distance from the average before dividing by the standard deviation.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** At w = (6, 2) the predictions are 8, 10, 12, so the errors X w − y are 0, −2, −1. Xᵀ times them: the column of ones gives 0 − 2 − 1 = −3, the distance column 0 × 1 − 2 × 2 − 1 × 3 = −7. Times 2 ÷ 3: (−2, −4.667). Both slopes are negative, so the step raises the bias and the weight, towards the best line (6, 2.5).
*Why not the others:* A: (−3, −7) is Xᵀ (X w − y) without the 2 ÷ n. B: (−1, −2.333) divides by n but forgets the 2 of the square. C: the signs are flipped: that would be y − X w, the truth minus the prediction.

**2. A.** One learning rate serves every direction, and the steepest one (almost pure km weight, steepness 723,292) caps it at 1.38 millionths. At that rate the flattest direction (mostly the bias, steepness 0.4308) keeps 0.9999988 of its distance per step: 1.95 million steps per correct digit. After 10,000 steps the bias was 0.12 instead of 9.08, and the weights were bent to make up for it.
*Why not the others:* B: the standardized walk on the same 77,453 rows took 4 steps. C: the gradient was checked by nudging on raw columns (relative error 8.2e-14). D: 10,000 steps are far more than enough on scaled columns, where 77 steps reach 1e-6 at η = 0.1.

**3. B.** 'Gradient descent by hand' showed that on a bowl a × t² each step multiplies the distance by 1 − 2aη. At η = 1.01 ÷ a the factor is 1 − 2.02 = −1.02: every step jumps across the bottom and lands 2% farther away. 1.02 multiplied by itself a few hundred times passes the loop's limit of a million times the starting loss, here after 365 steps. At 0.99 ÷ a the factor is −0.98 and the walk is stable.
*Why not the others:* A: on standardized columns, rates up to 0.98 worked; the limit depends on the steepness of the data. C: it stopped because the loss exploded, not because of the step limit (2,000). D: the raw walk had no scaling; that is why its limit was so small.

**4. D.** The scaler is part of the model: its average and spread were learned on the training orders, and every other order, now or at checkout, is scaled with those same numbers. The test averages are not 0 because the newer orders are a little shorter and lighter (about 571 km and 2.06 kg on average, against 609 and 2.46): that is real information about them.
*Why not the others:* A: a second scaler would give the same parcel a different number depending on which batch it came in, and the model would see shifted inputs. B: fitting on all orders lets the exam leak into training. C: values far from 0 are real parcels; dropping them would hide the orders the model finds hardest.

**5. C.** The original weight is the scaled weight divided by the spread: 3.953142 ÷ 593.21 = 0.00666 days per km, the closed formula's 0.006664. The average is used only for the bias: 13.488511 − 0.00666398 × 609.4178 − 0.13914007 × 2.4616 = 9.0849.
*Why not the others:* A: 0.0000112 divides by the spread twice. B: 0.00649 divides by the average, 609.42, instead of the spread. D: 2,345 multiplies by the spread instead of dividing.

**6. B.** On a bowl of steepness 1 the shrink factor is 1 − 2η, which is 0 at η = 0.5: the first step lands exactly on the bottom, as on (x − 3)² in 'Gradient descent by hand'. The three standardized orders have steepness exactly 1 in both directions: 1 step. The shop's bowl has 0.991 to 1.009, so the factor is about ±0.009 per direction: each step removes about 99% of what is left, and 4 steps bring the gradient below 1e-6.
*Why not the others:* A: the largest learning rate is 0.991; 0.5 is the fastest one. C: every walk started from w = (0, 0, 0). D: η multiplies the gradient; it does not halve anything.

**7. B.** On the nearly round standardized bowl, η = 0.1 gives the factor 1 − 2 × 1 × 0.1 = 0.8 in every direction. The gradient shrinks with the distance, so to make it 10 times smaller the walk needs k steps with 0.8 multiplied by itself k times equal to 0.1: k ≈ 10.3. The measured steps grew by 10 from 1e-1 to 1e-2, then by about 21 for each hundredfold: about 10 per tenfold.
*Why not the others:* A: the tolerance does shrink tenfold, but that alone says nothing about how many steps it costs; the factor 0.8 does. C: NumPy computes about 16 digits per number at every step; precision is not the limit here. D: the loss shrinks by about 0.8² = 0.64 per step near the bottom, not by 10%.

**8. D.** "Diverged" means the steps overshoot more and more: the learning rate is above 1 ÷ the steepness of the steepest direction. Lower it: `largest_stable_learning_rate()` gives the limit for a linear regression, and ten times smaller is the general recipe. If the columns have very different sizes, standardize first, which raises the limit from 1.38 millionths to 0.991.
*Why not the others:* A: more steps let a diverging walk fly farther. B: switching scaling off makes the limit about 700,000 times smaller. C: the tolerance decides when to stop on flat ground; a diverging walk never reaches flat ground.

**9. A.** Standardizing is a change of units: any line on scaled columns is a line on the original columns, and the best one is the same bottom of the bowl, measured differently. The walk reached it (difference 2.5e-8 from the closed formula and from scikit-learn) and predicted exactly as well (test RMSE 6.9787 for both). Scaling changes how fast the walk gets there, from hours to 4 steps. Once a price on large weights is added, units start to matter ('Regularization: L1 and L2').
*Why not the others:* B: the test RMSE did not change. C: the closed formula solved the raw columns directly in 'Linear regression in one formula'; its only cost was a larger condition number. D: the learned weights are in days per spread (3.95 days per 593 km) until they are divided by the spread.

**10. C.** Xᵀ (X w − y) is three dot products of the 77,453 errors, one with each column: the same multiplications the loop makes. The loop runs them one at a time in Python, with all of Python's bookkeeping for every number; NumPy runs them in compiled code, many at once. That is about 730 times faster, like the 5,540 times of 'Search by meaning in NumPy' for dot products.
*Why not the others:* A: NumPy multiplies every number, zero or not. B: the two agree to within 7e-12, rounding differences only. D: both work in float64.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Why does gradient descent need the features to be scaled?

- **The loss surface is stretched.** For linear regression the MSE is a bowl whose **curvature** along weight j (our steepness a, half the second derivative) is the average of x_j²; the extreme curvatures are the eigenvalues of Xᵀ X ÷ n. A feature in thousands (km) next to one in units (kg) makes one direction hundreds of thousands of times steeper: on our data the ratio was 1.68 million, the **condition number** of Xᵀ X.
- **One learning rate for all directions.** Gradient descent diverges when η > 1 ÷ (largest curvature) for this loss (2 ÷ the largest eigenvalue of the Hessian, the table of second slopes, which here is 2 Xᵀ X ÷ n). So the steep direction caps η, and the flat directions crawl: their error shrinks by 1 − 2 η λ_min per step. Steps needed grow with the condition number.
- **Measured:** raw columns, η capped at 1.38e-6; after 10,000 steps the bias was 0.12 of 9.08 and the line was worse than predicting the mean (MSE 120.69 against 100.25); about 2 million steps per correct digit. Standardized: condition number 1.0175, η up to 0.99, **4 steps** to the closed-form solution.
- **Also:** a gradient-norm tolerance only makes sense when the gradient's components are comparable, and regularization penalties treat weights fairly only on comparable scales. Tree models, which split on thresholds ("distance above 1,200 km?"), do not care about scaling.

#### 2. Derive the gradient of the MSE for linear regression, and tell me how you would check it.

- **One example:** L_i = (x_iᵀ w − y_i)². By the chain rule, ∂L_i/∂w = 2 (x_iᵀ w − y_i) x_i: twice the residual (prediction minus truth) times the input vector.
- **Average:** ∇L = (2/n) Σ (x_iᵀ w − y_i) x_i = **(2/n) Xᵀ (X w − y)**. O(n d) per evaluation: two matrix-vector products. Setting it to zero gives the normal equation.
- **By hand:** three points (1, 8), (2, 12), (3, 13), w = (6, 2): residuals (0, −2, −1), Xᵀ r = (−3, −7), gradient (−2, −4.67); zero at the least-squares line (6, 2.5).
- **Checks:** a **numerical gradient check** with central differences (relative error ~1e-13 on our data; a missing factor 2 fails it), and comparing the loop version with the vectorized one. End to end: the fitted weights must match the closed form or `sklearn.linear_model.LinearRegression` (ours: 2.5e-8).

#### 3. How do you choose the learning rate, and how do you know gradient descent has converged?

- **For linear regression it can be computed:** η < 1 ÷ λ_max(Xᵀ X ÷ n). Predicted 1.38e-6 on raw columns and 0.991 standardized; 0.99× the limit was stable and 1.01× diverged in both cases. The fastest rate on a nearly round bowl is about 1 ÷ (λ_max + λ_min), here 0.5: 4 steps.
- **In general:** standardize, try rates a factor of 10 apart, keep the largest one whose loss falls steadily, and watch the loss curve.
- **Convergence check:** stop when the **gradient norm** is below a tolerance (on scaled features), with a maximum number of steps as a guard, and report why it stopped. Each extra digit costs a fixed number of steps (about 10 at η = 0.1 on our data). A "loss stopped changing" rule can stop early with a small η (0.015 days short on ours).
- **Not converged:** diverged → lower η; ran out of steps → scale, raise η, then more steps; then compare with a reference solution on a sample. Libraries warn (`ConvergenceWarning` in scikit-learn).

#### 4. How do you standardize, which data do you fit the scaler on, and how do you read the weights afterwards?

- **Standardize:** z = (x − μ) ÷ σ per feature, μ and σ (the population standard deviation, dividing by n, ddof = 0, as `StandardScaler`) computed on the **training set only**, then the same transform applied to validation, test and production data. Put it in the same pipeline object as the model, so training and serving cannot drift apart. Constant features get σ = 1.
- **Why training only:** statistics from the test set are information from the future (**leakage**); and a new single request has no "batch statistics" to compute. Our test columns, scaled with training numbers, had means −0.064 and −0.081: correct, the newer orders are shorter and lighter.
- **Back to original units:** w_j = w′_j ÷ σ_j and b = b′ − Σ w_j μ_j. Ours: 3.953 days per standard deviation of distance ÷ 593.2 km = 0.00666 days per km. The scaled weights themselves are useful: they compare features on one scale (one standard deviation of distance adds 3.95 days, of weight 0.68 days).

#### 5. For linear regression, would you use gradient descent or the closed form?

- **Small d (up to a few thousand features), data in memory:** the closed form (with `solve` or `lstsq`): exact, no hyperparameters. On our two features it took 1.03 ms against 3.64 ms for gradient descent, which also needed scaling and a stopping rule.
- **Gradient descent (or SGD, its mini-batch form) when:** d is large (Xᵀ X is d × d: 80 GB at d = 100,000, solve O(d³)), the data is sparse or streaming, or the loss has no closed form (Huber, quantile, logistic, L1). Each step is O(n d), and mini-batches make it O(batch × d).
- **Middle ground:** iterative least-squares solvers (conjugate gradient, LSQR) that use only products with X.

#### 6. Does scaling change the solution of a linear regression?

- **Ordinary least squares with an intercept: no.** Standardizing is an invertible affine change of the features (each one multiplied by a number and shifted, which can be undone); the fitted function is the same, only the weights are expressed in other units. Ours matched the closed form to 2.5e-8, test RMSE 6.9787 both ways. It changes the optimization (speed, stability, conditioning), not the optimum.
- **With regularization: yes.** L1 and L2 penalties charge every weight the same price per unit, so a feature in km and the same feature in thousands of km would be penalized differently; standardize first. That is why the lasso paper standardizes its inputs.
- **Models that do not care:** decision trees and their ensembles split on thresholds, which any monotone rescaling (one that keeps the order of the values) preserves.

### Answers: practice

The four gaps of `gym/070-linear-regression-by-gradient-descent/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `mse_gradient()`, replace `return np.zeros(len(w))` with:

```python
return 2 / len(y) * xb.T @ (xb @ w - y)
```

`xb @ w - y` is one error per order; `xb.T @` that is one dot product per column, the sums of theory part 2; `2 / len(y)` turns the sums into twice the average. For the three orders at (6, 2): errors (0, −2, −1), sums (−3, −7), gradient (−2, −4.667).

**Gap 2**, in `Standardizer.fit()`, in place of the placeholder line:

```python
self.mean = x.mean(axis=0)  # one average per column
self.scale = x.std(axis=0)  # one spread per column, dividing by n like StandardScaler
```

**Gap 3**, in `Standardizer.transform()`, replace `return x` with:

```python
return (x - self.mean) / self.scale
```

`self.mean` and `self.scale` have shape (d,), and broadcasting lines them up with the d columns of every row. The finished version in `src/scratch/` also gives a column whose spread is 0 the scale 1, so that nothing is divided by zero.

**Gap 4**, in `Standardizer.to_original_units()`, replace `return bias, weights` with:

```python
original = weights / self.scale  # days per spread -> days per km, per kg
return bias - float(np.sum(original * self.mean)), original
```

For the three orders: 2.0412 ÷ 0.8165 = 2.5, and 11 − 2.5 × 2 = 6.

---

<!-- nav:start -->
**Previous:** [069 · Linear regression in one formula](069-linear-regression-in-one-formula.md) · **Next:** [071 · What a straight line assumes](071-what-a-straight-line-assumes.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 22 iterations)
<!-- nav:end -->
