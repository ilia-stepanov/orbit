# 075 · Regularization: L1 and L2

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** stop the delivery line from trusting any single column too much, by adding a price for large weights to its loss. Write both kinds yourself: L2 (ridge), which has a one-line formula, and L1 (lasso), found one weight at a time with the soft threshold. Give the line nine columns, among them a near-copy of the distance and five columns of pure random noise, and watch L1 switch the useless ones off exactly, while L2 shrinks every weight and shares the distance fairly between its two copies. Print how the weights change as the price goes up, choose the price on a month inside the training period, open the test once, and check every number against scikit-learn.

**You will learn:** what regularization is, read as one formula, and why the bias pays no price; why the columns must be standardized first (the price of a weight depends on its unit); ridge as the normal equation with n λ added to the diagonal, solved by hand for three orders, and what it does to two copies of a column; the lasso's soft threshold, with numbers, and coordinate descent, one weight at a time; why L1 gives exact zeros, in two pictures (the diamond and the circle, and the price's slope near zero), and why plain gradient descent never lands on zero (measured); the elastic net; the regularization path printed as a table; choosing the price by time, and what it gained on 77,453 orders (little) and on 30 orders (a lot); AIC and BIC, read out loud, and when they replace a validation set; a price on the yes/no model; how scikit-learn's three classes scale their prices differently; the Bayesian view in one paragraph; and the paper of the phase, Tibshirani's lasso.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Linear regression, weight, bias, X:** a prediction made of each input times its weight, added up, plus a starting number, the bias; X is the table of inputs with a column of ones in front, so the predictions are X w; the best weights solve the normal equation (Xᵀ X) w = Xᵀ y ('Linear regression in one formula').
- **MSE, RMSE:** the mean squared error, the average of (prediction − truth)², and its square root, a typical error in days ('Linear regression in one formula').
- **Near-copies and the condition number:** two columns that say almost the same thing (the distance in km and in miles) make the weights huge, opposite and unstable while the predictions stay the same; the condition number warns about it ('Linear regression in one formula').
- **Standardize, weight per spread:** standardizing turns each value into (value − training average) ÷ training spread; a weight learned on standardized inputs is "days per spread" and turns back into days per km with w = w′ ÷ spread ('Linear regression by gradient descent').
- **Gradient descent, learning rate η:** walking downhill by steps of −η × gradient ('Gradient descent by hand').
- **Subgradient, the corner of |e|:** the absolute value has a sharp corner at 0, where its slope jumps from −1 to +1, and a walk with a fixed step hops across such a corner instead of settling ('Losses: how a model is punished').
- **Logistic regression, separable data:** the yes/no model, a score squeezed into a probability by the sigmoid; when a line separates the two classes perfectly, its weights grow without end ('Logistic regression by hand').
- **Validation:** a part of the training data used to choose a setting, so that the test is opened only once, at the end ('Look before you model', 'What a straight line assumes').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests; scikit-learn is the well-known library of ready-made models.

> **From Kenji, head of the machine learning platform:** Every team that touches the delivery model wants to add "only one more column", and some of those columns are useless or repeat another one. Last time two near-identical columns made the weights swing from +100 to −100 while nobody noticed. I want the model itself to charge for every weight, switch useless columns off on its own, and tell me which ones it kept and how much it paid for them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps, run them on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Logistic regression by hand' and two from 'Losses: how a model is punished', whose ideas this page uses at every step; one each from 'Linear regression in one formula', 'Linear regression by gradient descent' and 'What a straight line assumes'. Three come from further back: a matrix times a vector from 'Matrices: tables that transform', overfitting in 'How to read a paper', and the exam in 'Look before you model'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 075` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **weight** is the number an input is multiplied by; X is the table of inputs with a column of ones in front, and Xᵀ is X with rows and columns swapped; **standardizing** a column turns each value into (value − average) ÷ spread.

**1.** *(review: 'Matrices: tables that transform')* D is the 3 × 3 identity matrix (1 on the diagonal, 0 elsewhere) with its first 1 replaced by 0: the rows of D are (0, 0, 0), (0, 1, 0) and (0, 0, 1). What is D times the vector v = (5, 2, 3)?

- A. (5, 2, 3)
- B. (5, 0, 0)
- C. (0, 2, 3)
- D. (0, 0, 0)

**Your answer:**

**2.** *(review: 'Linear regression by gradient descent')* On standardized km and kg, the bowl of the mean squared error had a steepness of 1.0087 in its steepest direction and 0.9913 in its flattest, not 1 and 1. Why?

- A. Rounding errors of float64
- B. The learning rate was too high
- C. km and kg move together a little (their correlation is −0.0087), so one direction of the bowl is slightly steeper than the other
- D. The test orders were scaled with their own averages

**Your answer:**

**3.** *(review: 'Logistic regression by hand')* The first model's `LogisticRegression()` uses scikit-learn's default `alpha=1.0`, a penalty on large weights, while ours has none. Yet their weights differed only in the fourth decimal place. Why?

- A. The penalty works only on the test orders
- B. scikit-learn ignores alpha when the inputs are standardized
- C. Both models happened to start from the same weights
- D. In version 1.10 the penalty is 0.5 × alpha ÷ n × the sum of the squared weights, and n = 77,867 orders makes it tiny next to the average log loss

**Your answer:**

**4.** *(review: 'Losses: how a model is punished')* A row's **push** is the slope of its loss with respect to its prediction. For a parcel with a residual (truth − prediction) of e = 30 days, what are the pushes of the squared loss and of the absolute loss?

- A. −30 and −30
- B. −60 and −1
- C. −1 and −60
- D. −900 and −30

**Your answer:**

**5.** *(review: 'Losses: how a model is punished')* The absolute loss |e| has a sharp corner at e = 0, where its slope jumps from −1 to +1. What slope does the lab use exactly at 0, and why is that allowed?

- A. Infinity, because the corner is vertical
- B. −1, the slope on the left side
- C. The slope measured by nudging, which is always exact at a corner
- D. 0: at a corner any number between −1 and 1 is a valid slope (a **subgradient**)

**Your answer:**

**6.** *(review: 'Linear regression in one formula')* For the three orders (distances 1, 2, 3 thousand km, days 8, 12, 13), the normal equation is the two equations 3 b + 6 w₁ = 33 and 6 b + 14 w₁ = 71, where b is the bias and w₁ the weight. What solves them?

- A. b = 6, w₁ = 2.5
- B. b = 11, w₁ = 0
- C. b = 2.5, w₁ = 6
- D. b = 33, w₁ = 71

**Your answer:**

**7.** *(review: 'How to read a paper')* Domingos's lesson "Overfitting has many faces" describes a classifier that is 100% right on its training data and 50% right on the test, when one that is 75% right on both was possible. What two causes of such errors does it name?

- A. Too little memory and too slow a computer
- B. Missing values and duplicates
- C. Too few features and too many rows
- D. Bias (learning the same wrong thing again and again) and variance (learning random quirks of the sample)

**Your answer:**

**8.** *(review: 'Look before you model')* You try ten values of a setting, score each one on the test set, and keep the best. What is wrong?

- A. Nothing: the test set is there to compare models
- B. Ten values are too few; try a hundred
- C. The test set helped choose the setting, so its score is too optimistic; choosing needs a third part, a validation set
- D. The setting must be chosen on the training set alone, by its training score

**Your answer:**

**9.** *(review: 'Logistic regression by hand')* On standardized inputs, logistic regression could take a learning rate about 8 times larger than the squared error of a straight line. Why?

- A. The log loss has no bottom
- B. The sigmoid's slope p (1 − p) is at most 0.25, so the gradient of the log loss changes at most an eighth as fast as the 2 × x² of the squared error
- C. Logistic regression has fewer weights
- D. The labels are only 0 or 1, so every gradient is 0

**Your answer:**

**10.** *(review: 'What a straight line assumes')* Two columns of numbers have a **correlation** of 1. What does that mean?

- A. They rise and fall in perfect step along a straight line: one is a fixed multiple of the other plus a fixed number
- B. They are equal in every row
- C. They have nothing to do with each other
- D. One rises exactly when the other falls

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why a line needs a price on its weights, the two kinds of price and how each is found, why one of them gives exact zeros, what both do on Orbit's delivery data, how to choose the price, and the same price on the yes/no model. Every new word is explained the first time it appears. Every number about the shop comes from [`price_on_weights.py`](../../labs/075-regularization-l1-and-l2/price_on_weights.py) (practice step 3), run on this server; times are medians of three runs, listed in [`results.md`](../../labs/075-regularization-l1-and-l2/results.md).

### 1. A price for large weights

Three earlier pages ended with the same trouble:

- **Near-copies.** In 'Linear regression in one formula', a column of the distance in miles (with 0.05 miles of noise) next to the distance in km made the weights explode and flip sign. On this page's nine columns the plain line gives the km column **+107.8** days per spread and the miles column **−105.0**: two huge numbers that almost cancel.
- **No bottom.** In 'Logistic regression by hand', four orders that a line separates perfectly made the weight grow for ever (33.17 after 10,000 steps, still growing).
- **Too many columns for too few rows.** A line learned from 30 orders with 8 columns predicted May's deliveries worse than always saying the average (part 8).

In each case the line puts too much trust in some weights. **Regularization** is the cure: add to the loss a price that grows with the size of the weights, so that a weight must earn its size by lowering the error by more than it costs.

> loss = MSE + λ × price(w)

Read it as "the loss is the mean squared error plus lambda times the price of the weights". **λ** (lambda) is the **strength**: how many units of MSE one unit of price costs. λ = 0 gives back the plain line; a huge λ makes any weight too expensive, and the line becomes flat, always predicting the average. An everyday picture: a shop where every item has a price. With no prices you take everything on the shelf; with high prices you take only what you really need. The two common prices:

> L2 (ridge):  price = w₁² + w₂² + … + w_d²        L1 (lasso):  price = |w₁| + |w₂| + … + |w_d|

Read them as "the L2 price is the sum of the squared weights; the L1 price is the sum of the sizes of the weights, their values without the minus sign". The names come from two ways to measure the length of a list of numbers (the L2 length is the ordinary one, the square root of the sum of squares). L2 regularization is called **ridge** regression, L1 regularization the **lasso** (an acronym of Tibshirani's: "least absolute shrinkage and selection operator").

**Worked example**, the weights (3, −0.5): the L2 price is 9 + 0.25 = **9.25**, the L1 price 3 + 0.5 = **3.5**. With L2, the big weight pays almost all of the price (9 of 9.25) and the small one almost nothing; with L1, every unit of weight pays the same, whatever the size. That difference is the whole story of this page.

**The bias pays nothing.** The bias is where the line starts, not a sign of trust in a column. If it paid, a large λ would pull every prediction towards 0 days. With the bias free, a huge λ gives the training average, 13.49 days, the baseline of 'Linear regression in one formula'. The tests check this: with λ = 1,000,000, every weight is below 0.0001 and the bias equals the average.

### 2. Standardize first: the price depends on the unit

A price per unit of weight is only fair if the units are comparable. The distance weight of the delivery line is 0.006664 days **per km**, which is the same fact as 6.664 days **per 1,000 km**. The L2 price of the first is 0.0000444, of the second 44.4: a million times more, for the same information. With raw columns the price would punish a column for its unit, not for its usefulness: a column measured in thousands of km would pay a thousand times less L1 price than the same column in km.

The cure is the one of 'Linear regression by gradient descent': **standardize** every input, (value − training average) ÷ training spread, with the numbers of the training rows only. Then every weight is in **days per spread** (one spread is the standard deviation, the typical distance from the average: 593.21 km for the distance, 4.91 kg for the weight, 8.17 days for the promise), and the price treats all of them alike. Our `Ridge`, `Lasso` and `ElasticNet` standardize by default (`standardize=True`) and report both the weights per spread (`.scaled_weights`, the ones that paid) and the same line in days per km (`.weights`). scikit-learn's `Ridge` and `Lasso` do **not** standardize: put a `StandardScaler` (its standardizing step) in front of them.

### 3. L2: ridge, in one formula

> loss = MSE + λ × (w₁² + … + w_d²)

Its slopes are those of the MSE plus the slope of the price: λ w² has the slope **2 λ w** along w. Setting all slopes to zero, as for the normal equation, gives:

> (Xᵀ X + n λ I₀) w = Xᵀ y

Read it as "X transposed X, plus n times lambda times I-zero, times w, equals X transposed y". n is the number of rows; **I₀** is the identity matrix (1 on the diagonal, 0 elsewhere) with a **0 in its top-left corner**, the place of the bias, which pays no price. So ridge is the normal equation of 'Linear regression in one formula' with n λ added to every diagonal number except the bias's. Why n λ: our loss averages the squared errors (the MSE), and multiplying the slope equations by n ÷ 2 to clear the average leaves n λ. If the loss is written with the **sum** of squared errors instead of the mean, the n disappears and you get the textbook form, (Xᵀ X + λ I) w = Xᵀ y, which is what scikit-learn's `Ridge` uses: its `alpha` equals our n × λ.

**Worked example: the three orders.** Distances 1, 2, 3 thousand km, days 8, 12, 13 (one input, not standardized, to keep the numbers small), λ = 1/3, so n λ = 3 × 1/3 = 1:

```
Xᵀ X + I₀ = [[3, 6],  +  [[0, 0],  =  [[3,  6],        Xᵀ y = [33, 71]
             [6, 14]]     [0, 1]]      [6, 15]]

3 b +  6 w₁ = 33   ->  b = 11 − 2 w₁
6 b + 15 w₁ = 71   ->  66 − 12 w₁ + 15 w₁ = 71  ->  w₁ = 5/3 = 1.667,  b = 7.667
```

The plain line was 6 + 2.5 x; the ridge line is **7.667 + 1.667 x**. The weight shrank by a third, and the bias moved up so that the line still passes through the middle of the points (x = 2, y = 11): 7.667 + 1.667 × 2 = 11. In general, with one centred input (its average subtracted), ridge divides the plain weight's top by a larger bottom: w = Σ x y ÷ (Σ x² + n λ) = 5 ÷ (2 + 1), against 5 ÷ 2 without the price.

**What ridge does to near-copies.** Adding n λ to the diagonal lifts the flattest direction of the bowl: the long, almost flat valley of 'Linear regression in one formula', along "more km weight, less miles weight", gets a floor that rises in both directions. Two copies of a column with weights a and b pay a² + b², which for a fixed total a + b is smallest when a = b. So ridge **shares** the weight equally. On the shop, already at λ = 0.001 the km and miles weights are 1.401 and 1.399 instead of +107.8 and −105.0, and the predictions are the same. Even an exact copy, which the plain formula cannot solve, is solved: the tests check it.

**Step by step.** The same line can be found by gradient descent: the gradient is the one of the MSE plus 2 λ w for every weight (0 for the bias). Each step pulls every weight towards 0 by a share of its own size, w ← w − η × 2 λ w = (1 − 2 η λ) w before the data's part; in neural networks this is called **weight decay**. On the shop it took 2,013 steps and 1.40 s, against **21 ms** for the formula; the tests check that the formula, gradient descent and coordinate descent (part 4) give the same line, and that it equals scikit-learn's `Ridge(alpha=n × λ)` to 1e-8.

### 4. L1: the lasso, one weight at a time

> loss = MSE + λ × (|w₁| + … + |w_d|)

The absolute value has a corner at 0 (the corner of 'Losses: how a model is punished'), so setting slopes to zero gives no formula. The standard method is **coordinate descent**: improve one weight at a time, with every other weight held still, and sweep over all the weights again and again until none of them moves. Along one weight alone the problem is a single bowl plus a V, and its bottom has a formula.

**One weight.** Take weight j. Let r be what the other weights leave unexplained (the answer minus their part of the prediction), and define:

> ρⱼ = (1 ÷ n) × Σ xᵢⱼ × rᵢ        zⱼ = (1 ÷ n) × Σ xᵢⱼ²

Read them as "rho j is the average of column j times what is left over; z j is the average of column j squared". ρ (rho) says how hard the data pulls on weight j: on a standardized column, z = 1 and ρ is the plain weight this column would get on its own. Along wⱼ the MSE is the bowl z w² − 2 ρ w (plus a number that does not depend on w), and the L1 price adds λ |w|. The bottom is:

> new wⱼ = S(ρⱼ, λ ÷ 2) ÷ zⱼ        S(a, t) = sign(a) × max(|a| − t, 0)

Read it as "the new weight is the soft threshold of rho at lambda over two, divided by z", and "the **soft threshold** S of a at t is a moved t towards zero, and zero if it was closer to zero than t". sign(a) is +1 for a positive a and −1 for a negative one; max(·, 0) keeps a number if it is positive and gives 0 otherwise.

**Worked numbers**, t = 0.1: S(0.30, 0.1) = **0.20**; S(−0.30, 0.1) = **−0.20**; S(0.06, 0.1) = max(0.06 − 0.1, 0) = **0**, exactly. Every pull smaller than t gives a weight of exactly zero: that band from −t to t is where the lasso switches a column off.

**Why λ ÷ 2, and why exactly zero.** At wⱼ = 0 the bowl's slope is −2 ρ: the data pulls with a force 2 |ρ|. The price's slope is ±λ whatever the size of w: it pushes back with a force λ. If the pull is weaker, 2 |ρ| ≤ λ (that is, |ρ| ≤ λ ÷ 2), moving away from 0 in either direction makes the loss go up, so 0 is the bottom. The pull has to beat a fixed toll to buy any weight at all.

**The three orders**, centred: x = −1, 0, 1, so z = 2/3, and ρ = (1/3) × ((−1)(8 − 11) + 0 + 1 × (13 − 11)) = 5/3. With λ = 1: S(5/3, 0.5) = 7/6, divided by 2/3: **w = 1.75** (plain: 2.5). With λ = 4: the toll λ ÷ 2 = 2 is more than the pull 5/3, so **w = 0** exactly, and the line is flat at 11 days. The smallest λ with every weight zero is called **λ_max** = 2 × the largest |ρ| at w = 0: 10/3 here, **7.89** on the shop.

**A sweep** updates every weight once. Our `coordinate_descent()` keeps the leftover r up to date after each weight, so a sweep costs about two passes over the data, the price of one gradient. On the shop the lasso settled in **21 sweeps, 54 ms**; scikit-learn's `Lasso`, the same method in compiled code, took 8.5 ms. With the bias free, the columns and the answers are centred first, and the bias is found at the end. The same function with an L2 part (part 6) and with no L1 part at all gives ridge (113 sweeps on the shop, the same line as the formula).

### 5. Why L1 gives exact zeros, and L2 does not

**The slope picture.** Near zero, L2's push on a weight is 2 λ w: it fades as the weight shrinks, so a small weight is pushed by almost nothing and is never quite pushed to zero. L1's push is λ whatever the size: a weak column whose pull is below the toll goes all the way to zero and stays there. For two standardized columns that do not move together (correlation 0), both rules become one line each:

> ridge:  w = plain ÷ (1 + λ)        lasso:  w = S(plain, λ ÷ 2)

Read them as "ridge divides every plain weight by one plus lambda; the lasso moves every plain weight lambda over two towards zero, and stops at zero". **Worked example**, plain weights (0.9, 0.3), λ = 0.8: ridge gives (0.5, 0.167), both divided by 1.8, none zero; the lasso gives (0.9 − 0.4, max(0.3 − 0.4, 0)) = **(0.5, 0)**. Same size for the strong weight; the weak one survives ridge and dies in the lasso.

**The picture of Tibshirani's paper.** Every price λ gives the same answer as a **budget**: "make the MSE as small as possible, with a total price of at most t". Tibshirani's 1996 paper wrote the lasso exactly this way. For two weights, the lasso's budget |w₁| + |w₂| ≤ t is a **diamond**, the ridge budget w₁² + w₂² ≤ t² a **circle**:

```
          w₂                                   w₂
          |                                    |
          ◆            · ·  ·                  |   ·  ·  ·
        / | \       ·  ( P )  ·             .--|--.    ( P )
  -----◆--+--◆----- w₁  · ·  ·          ---(---+---)----- w₁
        \ | /          the MSE             '--|--'
          ◆            ellipses              |
   L1: a diamond, corners on the axes   L2: a circle, no corners
```

P is the plain line's weights, the bottom of the MSE. Around it, the points of equal MSE form rings (ellipses). Grow the ring from P until it first touches the budget: that touching point is the answer. A diamond sticks out at its **corners**, which lie on the axes, where one weight is exactly 0, so the growing ring usually meets a corner first. A circle has no corners, so the ring touches it at a point where both weights are usually non-zero. With more weights, the diamond becomes a shape with corners and edges on which several weights are zero at once. Figure 2 of the paper draws these two pictures.

**Why plain gradient descent gives no exact zeros.** Try the lasso by gradient descent with sign(w) as the slope of |w| (our `lasso_by_subgradient()`). A weight that should be 0 is pushed by η × λ towards zero at every step, overshoots to the other side, is pushed back, and rattles around zero for ever, the hop across the corner of 'Losses: how a model is punished'. On the shop, at λ = 0.3, with the eight columns without miles (2,000 steps):

| Method | km per spread | Largest of the five noise weights | Weights exactly 0 |
|---|---|---|---|
| coordinate descent, soft threshold | 2.6936 | 0.0 | **5 of 8** |
| gradient descent, η = 0.1 (η × λ = 0.03) | 2.6934 | 0.0360 | 0 of 8 |
| gradient descent, η = 0.01 (η × λ = 0.003) | 2.6935 | 0.0038 | 0 of 8 |

The real weights agree to the fourth decimal, but the noise weights are only **near** zero, about η × λ in size, and shrinking η shrinks them without ever reaching 0. A weight of 0.0038 still needs its column at prediction time; a weight of 0.0 lets you delete the column. The soft threshold is the step that lands on zero; it can also follow a gradient step (part 10).

### 6. Near-copies: ridge shares, the lasso picks one, the elastic net does both

The lasso price of two copies with weights a and b of the same sign is |a| + |b| = |a + b|: **the same for every split** of the total. The lasso has no reason to share, and the tiniest difference between the copies tips it to one side. On the shop it kept km (2.694 at λ = 0.3) and set miles to exactly 0 at every λ of the path. Ridge, whose price a² + b² is smallest at a = b, gave 1.377 and 1.377. Neither is wrong: the lasso gives a short list of columns, ridge a fair share of the credit. Which copy it keeps depends on the noise, so never read "km won" as a fact about the world.

The **elastic net** pays both prices:

> loss = MSE + l1 × (|w₁| + … + |w_d|) + l2 × (w₁² + … + w_d²)

Read it as "the loss is the MSE, plus l-one times the sum of the sizes of the weights, plus l-two times the sum of the squared weights". Coordinate descent handles it with one change: new wⱼ = S(ρⱼ, l1 ÷ 2) ÷ (zⱼ + l2). On the shop with l1 = l2 = 0.15 it gave km **1.337**, miles **1.337** and all five noise columns **0.0**: the sharing of ridge and the zeros of the lasso at once (78 sweeps). Hui Zou and Trevor Hastie proposed it in 2005 for exactly this case: groups of columns that move together.

**scikit-learn scales each class differently.** Checked with `help()` in version 1.10:

| scikit-learn class | What it minimizes | Its settings for our price |
|---|---|---|
| `Ridge` | ‖y − Xw‖² + alpha ‖w‖² (a sum, not a mean) | alpha = n × λ |
| `Lasso` | ‖y − Xw‖² ÷ (2n) + alpha ‖w‖₁ (half the MSE) | alpha = λ ÷ 2 |
| `ElasticNet` | ‖y − Xw‖² ÷ (2n) + alpha × r × ‖w‖₁ + 0.5 × alpha × (1 − r) × ‖w‖² | alpha = l1 ÷ 2 + l2, l1_ratio r = (l1 ÷ 2) ÷ alpha |
| `LogisticRegression` | mean log loss + alpha × r ÷ n × ‖w‖₁ + 0.5 × alpha × (1 − r) ÷ n × ‖w‖² | alpha = n × l1 + 2 × n × l2, l1_ratio r = n × l1 ÷ alpha |

‖v‖² is the sum of the squares of v, ‖v‖₁ the sum of its sizes. So our lasso with λ = 0.3 is scikit-learn's `Lasso(alpha=0.15)`, and our ridge with λ = 0.1 on 77,453 rows is `Ridge(alpha=7745.3)`. The tests compare all four, to 1e-8 for the lines and 1e-5 for the yes/no model. A λ copied from one class into another without this table means something else.

### 7. On the shop: nine columns and the path

The data are the delivery times of 'Linear regression in one formula' (95,978 orders: 77,453 for training, bought before 1 June 2018, and 18,525 for the test), with nine inputs: the distance (km), the same distance in miles with 0.05 miles of noise (the near-copy of that page; correlation with km 0.99999999), the weight (kg), the promised days, and **five columns of pure random noise** (spread 1, seed 75): columns that have nothing to do with delivery. Without a price, the line gives them weights of 0.022, −0.041, 0.041, 0.018 and 0.046 days per spread: small, but not zero, because 77,453 random numbers always line up a little with anything. (The textbook "plus or minus" of 'What a straight line assumes', σ ÷ (√n × spread) = 8.99 ÷ (√77,453 × 1) = 0.032, with σ = 8.99 days, the training RMSE of the line on km, kg and the promise, is exactly the size of these chance weights.)

The **regularization path** is the list of weights for many values of λ, from large to small (each fit starts from the weights of the previous λ, a "warm start", so the whole path of nine prices took 411 ms). Weights per spread, all 77,453 training orders:

| λ | km | miles | kg | promised | largest noise weight | weights exactly 0 |
|---|---|---|---|---|---|---|
| **lasso** 10 | 0 | 0 | 0 | 0 | 0 | 9 |
| 3 | 1.788 | 0 | 0 | 1.236 | 0 | 7 |
| 1 | 2.443 | 0 | 0.031 | 1.885 | 0 | 6 |
| 0.3 | 2.694 | 0 | 0.370 | 2.076 | 0 | 6 |
| 0.1 | 2.765 | 0 | 0.466 | 2.131 | 0 | 6 |
| 0.03 | 2.790 | 0 | 0.500 | 2.150 | 0.031 | 1 |
| 0.001 | 2.800 | 0 | 0.514 | 2.158 | 0.045 | 1 |
| **ridge** 10 | 0.315 | 0.315 | 0.057 | 0.304 | 0.006 | 0 |
| 1 | 1.094 | 1.094 | 0.288 | 1.251 | 0.026 | 0 |
| 0.1 | 1.377 | 1.377 | 0.479 | 1.987 | 0.043 | 0 |
| 0.001 | 1.401 | 1.399 | 0.514 | 2.157 | 0.046 | 0 |
| **plain** (λ = 0) | 107.782 | −104.981 | 0.515 | 2.159 | 0.046 | 0 |

Read it from the top. Above λ_max = 7.89 the lasso line is flat. As λ falls, the columns come in **one by one, in order of usefulness**: km and the promise first (λ = 3), the weight next (λ = 1), and the noise only below λ = 0.1. Ridge never sets anything to zero: it shrinks everything together and smoothly. Notice the noise switching on: noise5's plain weight is 0.046, so its pull is about 0.046, and the toll λ ÷ 2 beats it for λ above 0.092: it is 0 at λ = 0.1 and 0.046 − 0.015 = **0.031** at λ = 0.03. The soft threshold, seen in a real column.

### 8. Choosing λ by time, and the test once

λ is a setting, so it must not be chosen on the test ('Look before you model'). As in 'What a straight line assumes', we choose inside the training period, by time: learn on the 70,737 orders bought before 1 May 2018, score on the 6,716 bought in May, keep the best λ, refit on all 77,453 training orders, and open the test once.

| May RMSE (days) for λ = | 10 | 3 | 1 | 0.3 | 0.1 | 0.03 | 0.01 | 0 |
|---|---|---|---|---|---|---|---|---|
| lasso | 8.334 | 7.230 | 7.053 | **7.034** | 7.036 | 7.038 | 7.039 | 7.039 |
| ridge | 7.904 | 7.455 | 7.141 | 7.037 | **7.031** | 7.035 | 7.038 | 7.039 |

| Refit on all training orders, test once | Test RMSE | Weights exactly 0 |
|---|---|---|
| plain line, nine columns | 6.4264 days | none |
| lasso, λ = 0.3 | **6.4094** days | 6: miles and the five noise columns |
| ridge, λ = 0.1 | 6.4120 days | none |

Read it honestly. With 77,453 orders and nine columns, the price changes the error by **0.017 days**, about 25 minutes. The plain line was not badly hurt by the noise columns: 77,453 rows outvote five random columns. What the lasso bought is a cleaner model: the same accuracy from three columns instead of nine, with no weight that swings with the noise. That is Kenji's list: keep distance, weight and promise; drop miles and the noise.

**When the price matters: few rows.** We drew 30, 100 or 1,000 random orders from the training part (50 draws each, seed 7), learned a lasso line with eight columns (no miles) for each λ, and scored it on May. Median May RMSE:

| Orders learned from | λ = 10 | 3 | 1 | 0.3 | 0.1 | 0 (plain) |
|---|---|---|---|---|---|---|
| 30 | 8.133 | **7.680** | 8.001 | 8.348 | 8.577 | 8.718 |
| 100 | 8.304 | 7.374 | **7.301** | 7.496 | 7.588 | 7.629 |
| 1,000 | 8.319 | 7.198 | 7.041 | **7.038** | 7.053 | 7.065 |

Always predicting the training part's average scores 8.334. From 30 orders, the plain line (8.718) is **worse than the average**: with 9 numbers to learn from 30 orders, it fits the luck of those 30 parcels, noise columns included (the **variance** of Domingos's lesson in 'How to read a paper'). The price brings it to 7.680. The fewer the rows per column, the more the price helps and the larger the best λ. With 1,000 orders the gain is 0.03 days; with 77,453, 0.017. A price that is too large hurts too (λ = 10 keeps nearly nothing: the **bias** side of the same lesson). Choosing λ is choosing between these two errors.

### 9. AIC and BIC: a score without a validation month

Sometimes there is no data to spare for validation, or there are only a handful of models to compare. Then a model can be scored on its training data with a charge for every number it learned:

> AIC = n × ln(RSS ÷ n) + 2 × k        BIC = n × ln(RSS ÷ n) + ln(n) × k

Read them as "AIC is n times the natural logarithm of the RSS over n, plus two times k; BIC is the same first part, plus the natural logarithm of n times k". **RSS** is the residual sum of squares, the sum of the squared errors on the training rows (n × MSE); **k** is the number of numbers the model learned (for the lasso, the bias plus the weights that are not 0, a fair count shown by Zou, Hastie and Tibshirani in 2007); **ln** is the natural logarithm. Lower is better. The first part rewards fitting the training rows; the second charges for each number learned: 2 each in the **Akaike information criterion** (AIC, Hirotugu Akaike, 1974), ln(n) each in the **Bayesian information criterion** (BIC, Gideon Schwarz, 1978). Both drop a constant that is the same for every model of the same data, so only their differences mean anything.

**Worked example**, four rows with errors 0.5, 0, 0.5, 0 (RSS = 0.5) and k = 2: n × ln(RSS ÷ n) = 4 × ln(0.125) = 4 × (−2.079) = −8.318; AIC = −8.318 + 4 = **−4.318**; BIC = −8.318 + ln(4) × 2 = −8.318 + 2.773 = **−5.545**.

On the shop's lasso path (n = 77,453, so ln(n) = 11.26):

| λ | Weights not 0 | AIC | BIC |
|---|---|---|---|
| 1 | 3 | 340,805.1 | 340,842.1 |
| 0.1 | 3 | 340,278.4 | **340,315.5** |
| 0.03 | 8 | 340,278.6 | 340,362.0 |
| 0.001 | 8 | **340,277.1** | 340,360.4 |
| 0 (plain) | 9 | 340,278.9 | 340,371.5 |

From λ = 0.1 to 0.001, the five noise columns come in: the first part falls by about 11, k grows by 5. AIC charges 5 × 2 = 10, less than 11, so it barely prefers the noisy model (by 1.3, a difference usually read as a tie); BIC charges 5 × 11.26 = 56.3 and clearly prefers λ = 0.1, the three real columns. **BIC prefers smaller models**, and more so the more rows there are; AIC aims at the best predictions and tolerates extra columns.

**When to use them instead of a validation set:** when the data is too small to set a part aside; when you compare a few models fitted by the same loss on the same rows (which columns to keep, the order of a time-series model in 'Forecasting: next week's rides'); and when one fit per model is all you can afford. They assume the errors are roughly bell-shaped and the count k is right, and they say nothing about a future that differs from the past. For Orbit's drifting delivery times, a validation month is the honest choice; scikit-learn's `LassoLarsIC` chooses the lasso's alpha by AIC or BIC when you need the shortcut.

### 10. The price on the yes/no model

The log loss of 'Logistic regression by hand' takes the same prices: loss = mean log loss + l1 × Σ|w| + l2 × Σw². Our `PenalizedLogisticRegression` takes a gradient step on the log loss and the L2 price, then applies S(w, η × l1) to every weight, the L1 price's own step (this pair is called **proximal gradient descent**). On the four orders that a line separates perfectly (late = 0, 0, 1, 1):

| L2 price l2 | 0 | 0.1 | 0.01 | 0.001 |
|---|---|---|---|---|
| Weight per thousand km | 33.17 after 10,000 steps, still growing | **0.907** | **3.326** | **7.971** |
| scikit-learn `LogisticRegression(alpha=8 × l2)` | | 0.907 | 3.326 | 7.971 |

With a price, the loss has a bottom again, and the smaller the price, the steeper (and surer) the model. This is also what scikit-learn does by default: `LogisticRegression()` in version 1.10 adds an L2 price with alpha = 1.0, which on the late-delivery model of 'Logistic regression by hand' moved the weights only in the fourth decimal, because the price is divided by its 77,867 orders. Set it on purpose, and say which one you used.

### 11. The Bayesian view, in one paragraph

A price on large weights can also be read as a belief held before seeing any data: "weights are probably small". A belief that the weights follow a bell curve around 0 (a **Gaussian prior**) turns into exactly the L2 price; a belief with a sharp peak at 0 and heavier tails (a **Laplace prior**) turns into the L1 price, and its sharp peak is the same corner that makes exact zeros. The best weights under such a belief are called the **maximum a posteriori** (MAP) estimate. The next page, 'Likelihood and priors', shows step by step that ridge is exactly MAP with a Gaussian prior; here it is enough to know the names and which price goes with which belief.

### Key terms

| Term | Meaning |
|---|---|
| **Regularization** | Adding a price for large weights to the loss, so that a weight must lower the error by more than it costs: loss = MSE + λ × price |
| **Strength (λ, lambda)** | The number that multiplies the price: 0 gives the plain line, a huge λ a flat line at the average |
| **L2 regularization (ridge)** | The price is the sum of the squared weights; it shrinks every weight and shares between near-copies, but rarely sets a weight to exactly 0 |
| **L1 regularization (lasso)** | The price is the sum of the sizes of the weights; it sets weak weights to exactly 0 |
| **Sparsity** | A model with many weights exactly 0: its columns can be dropped |
| **Soft threshold** | S(a, t) = sign(a) × max(\|a\| − t, 0): a moved t towards zero, and 0 if it was closer than t; 0.30 → 0.20 and 0.06 → 0 for t = 0.1 |
| **Coordinate descent** | Improving one weight at a time with the others held still, sweep after sweep; with the soft threshold it finds the lasso |
| **Elastic net** | Both prices at once: shares between near-copies like ridge and switches useless columns off like the lasso |
| **Regularization path** | The weights for many values of λ, from large to small; shows the order in which columns come in |
| **λ_max** | The smallest lasso strength at which every weight is 0: 2 × the largest pull \|ρ\| at w = 0 (7.89 on the shop) |
| **Weight decay** | The L2 price's part of a gradient step, which multiplies every weight by (1 − 2ηλ) |
| **AIC (Akaike information criterion)** | n ln(RSS ÷ n) + 2k: training error plus a charge of 2 per learned number; lower is better |
| **BIC (Bayesian information criterion)** | n ln(RSS ÷ n) + ln(n) × k: a charge of ln(n) per learned number, so it prefers smaller models than AIC |
| **Prior (Gaussian, Laplace)** | A belief about the weights before the data; a bell-curve belief gives the L2 price, a sharp-peaked one the L1 price ('Likelihood and priors') |

### Common mistakes

- Regularizing raw columns. The price of a weight depends on its unit (0.006664 per km or 6.664 per 1,000 km); standardize first, with the training rows' numbers, or the price punishes units instead of useless columns.
- Penalizing the bias. A huge price would then pull every prediction towards 0 days instead of the average.
- Copying an alpha between scikit-learn's classes. `Ridge` sums the squared errors, `Lasso` and `ElasticNet` take half their mean, `LogisticRegression` divides its price by n: our λ = 0.3 is `Lasso(alpha=0.15)` but `Ridge(alpha=23,236)` on 77,453 rows.
- Choosing λ on the test set. Choose it on a validation part inside the training data (by time, for data that happen in time), then open the test once.
- Expecting exact zeros from gradient descent on the L1 price. The weights rattle around zero by about η × λ (0.036 and 0.0038 on the shop); use the soft threshold.
- Reading the lasso's choice between two near-copies as a fact. It kept km and dropped miles, but only because of 0.05 miles of noise; ridge or the elastic net share the credit.
- Expecting the price to rescue a model with plenty of rows. On 77,453 orders it gained 0.017 days; on 30 orders, a full day. Its value with many rows is a shorter, steadier list of columns.
- Leaving scikit-learn's `LogisticRegression` at its default when you meant no price. Its default adds an L2 price (alpha = 1.0); set alpha yourself.

### Read more

- The paper of this phase: Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso*, Journal of the Royal Statistical Society, Series B, volume 58, issue 1, pages 267 to 288 (1996). Read section 1 (why least squares is not enough: prediction and interpretation), section 2 (the lasso written with a budget t) and its Figure 2, the diamond and the circle of part 5.
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (free from the authors' site), section 3.4, "Shrinkage Methods": ridge, the lasso and their paths.
- Trevor Hastie, Robert Tibshirani and Martin Wainwright, [*Statistical Learning with Sparsity: the Lasso and Generalizations*](https://hastie.su.domains/StatLearnSparsity/) (free from the authors' site), chapters 2 and 5: the soft threshold and coordinate descent.
- Jerome Friedman, Trevor Hastie and Rob Tibshirani, [*Regularization Paths for Generalized Linear Models via Coordinate Descent*](https://www.jstatsoft.org/article/view/v033i01) (Journal of Statistical Software, 2010): the method of part 4, warm starts along the path, and the elastic net.
- scikit-learn documentation: the user guide [*Linear Models*](https://scikit-learn.org/stable/modules/linear_model.html) (sections Ridge, Lasso, Elastic-Net, and the lasso chosen by AIC/BIC), and the classes [*Ridge*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html), [*Lasso*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Lasso.html) and [*ElasticNet*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.ElasticNet.html), whose objectives are the table of part 6.
- Google's Machine Learning Crash Course, [*Overfitting: L2 regularization*](https://developers.google.com/machine-learning/crash-course/overfitting/regularization): the strength λ and what too much or too little does.
- Wikipedia, [*Lasso (statistics)*](https://en.wikipedia.org/wiki/Lasso_(statistics)), [*Ridge regression*](https://en.wikipedia.org/wiki/Ridge_regression), [*Akaike information criterion*](https://en.wikipedia.org/wiki/Akaike_information_criterion) and [*Bayesian information criterion*](https://en.wikipedia.org/wiki/Bayesian_information_criterion).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/075-regularization-l1-and-l2/`](../../gym/075-regularization-l1-and-l2/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/regularization.py`](../../src/scratch/linear/regularization.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the three gaps (5 min)

Open [`gym/075-regularization-l1-and-l2/task.py`](../../gym/075-regularization-l1-and-l2/task.py). Its top explains every word. **Ridge** (L2) charges λ × the sum of the squared weights, the **lasso** (L1) λ × the sum of their sizes; the bias never pays. The standardizing, the centring and the loop of the sweeps are given. Three places are marked `# YOUR CODE`:

1. **`ridge_fit()`**: theory part 3. Make I₀ (`np.eye(columns)` with its corner `[0, 0]` set to 0), then solve (Xᵀ X + n λ I₀) w = Xᵀ y with `np.linalg.solve`, where n = `len(y)` is the number of rows. About three lines.
2. **`soft_threshold()`**: theory part 4, S(a, t) = sign(a) × max(|a| − t, 0), with `np.sign`, `np.maximum` and `np.abs`. One line.
3. **One coordinate update** in `lasso_fit()`: ρ = (1 ÷ n) × column j · leftover + z × w (the column's pull, counting its own current share), then the new weight S(ρ, λ ÷ 2) ÷ z. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/075-regularization-l1-and-l2
```

Before you write anything: `9 failed`. The tests check the three orders of the theory (ridge 7.667 and 1.667; lasso 1.75 at λ = 1 and exactly 0 at λ = 4) and the soft threshold's values; compare your ridge with **scikit-learn's** `Ridge(alpha=n × λ)` and your lasso with `Lasso(alpha=λ ÷ 2)` to 1e-7 on made-up data; check that a huge price leaves the bias at the average, that ridge solves an exact copy of a column and shares between the twins, and that the lasso sets three noise columns to exactly 0.0. When you see `9 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/075-regularization-l1-and-l2/task.py
```

It runs your two lines on the three orders, then on the 77,453 training orders with the nine columns of theory part 7 (km, noisy miles, kg, promised days, five noise columns), standardized, for three prices. What it printed on our server with the solution, in about 3 seconds:

```
three orders, ridge λ = 1/3: bias 7.667, weight 1.667  (page: 7.667, 1.667)
three orders, lasso λ = 1.0: weight 1.750  (page: 1.750 for λ = 1, 0.000 for λ = 4)
three orders, lasso λ = 4.0: weight 0.000  (page: 1.750 for λ = 1, 0.000 for λ = 4)

weights per spread, 77,453 training orders (page: theory part 7)
        λ  model         km    miles       kg promised   noise1   noise2   noise3   noise4   noise5
      3.0  lasso      1.788    0.000    0.000    1.236    0.000    0.000    0.000    0.000    0.000
      3.0  ridge      0.712    0.712    0.152    0.730    0.003   -0.012    0.007    0.002    0.015
      0.3  lasso      2.694    0.000    0.370    2.076    0.000    0.000    0.000    0.000    0.000
      0.3  ridge      1.315    1.315    0.419    1.736    0.015   -0.033    0.029    0.012    0.037
     0.03  lasso      2.790    0.000    0.500    2.150    0.007   -0.026    0.026    0.003    0.031
     0.03  ridge      1.394    1.394    0.504    2.103    0.021   -0.040    0.039    0.017    0.045
```

Read each pair of lines: the lasso's zeros, ridge's equal shares of km and miles. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`price_on_weights.py`](../../labs/075-regularization-l1-and-l2/price_on_weights.py) uses the finished code of `src/scratch/linear/`, so it works before you fill your gaps. Open it while it runs: its top lists the ten parts and explains every word. About a minute:

```bash
uv run python labs/075-regularization-l1-and-l2/price_on_weights.py
```

Parts 3, 4, 6, 7 and 9 print the tables of theory parts 7, 5, 9, 8 and 10. The rest of what it printed on our server in one run (the lines marked ... are left out here; the full output is in [`results.md`](../../labs/075-regularization-l1-and-l2/results.md)):

```
0. The three orders of 'Linear regression in one formula': x = 1, 2, 3, y = 8, 12, 13
   plain line: bias 6.000, weight 2.500
   ridge λ = 1/3 (n λ = 1): bias 7.667, weight 1.667
   lasso λ = 1.000: bias 7.500, weight 1.750
   lasso λ = 3.000: bias 10.500, weight 0.250
   lasso λ = 3.333: bias 11.000, weight 0.000
   lasso λ = 4.000: bias 11.000, weight 0.000
   lambda_max 3.3333
   soft_threshold(0.3, 0.1) = 0.20
   soft_threshold(-0.3, 0.1) = -0.20
   soft_threshold(0.06, 0.1) = 0.00

1. The data: nine inputs for each delivered order
   training 77,453 orders (before 1 June 2018), test 18,525
   inside training: training part 70,737 (before 1 May), May 6,716
   spread         km    miles       kg promised   noise1   noise2   noise3   noise4   noise5
              593.21   368.60     4.91     8.17     1.00     1.00     1.00     1.01     1.01
   correlation of km and miles: 0.999999990860

2. The plain line on the nine standardized columns: weights per spread (days)
                 km    miles       kg promised   noise1   noise2   noise3   noise4   noise5
            107.782 -104.981    0.515    2.159    0.022   -0.041    0.041    0.018    0.046

5. Choosing λ by time: learn on the orders before May 2018, score on May
   ...
   then refit on all training orders with the chosen λ, and the test, once:
   plain line           test RMSE 6.4264
   lasso λ = 0.3      test RMSE 6.4094   switched off: ['miles', 'noise1', 'noise2', 'noise3', 'noise4', 'noise5']
      per spread    2.694   0.000   0.370   2.076   0.000   0.000   0.000   0.000   0.000
   ridge λ = 0.1      test RMSE 6.4120   switched off: []
      per spread    1.377   1.377   0.479   1.987   0.019  -0.038   0.036   0.015   0.043

8. The elastic net with the near-copies, and the times (77,453 orders, 9 columns)
   elastic net l1 = l2 = 0.15, at most    100 sweeps, used 78:
      per spread    1.337   1.337   0.399   1.878   0.000   0.000   0.000   0.000   0.000
   ...
   lasso λ = 0.15, for comparison:
      per spread    2.747   0.000   0.442   2.117   0.000   0.000   0.000   0.000   0.000
   scikit-learn ElasticNet: km 1.337, miles 1.337, 28 rounds, warnings: 0
   times, median of 5 (64 threads of OpenBLAS; a shared server)
   ridge λ = 0.1, formula                                21.4 ms
   ridge λ = 0.1, gradient descent η = 0.4             1318.4 ms
   ridge λ = 0.1, coordinate descent                    525.8 ms
   lasso λ = 0.3, ours (coordinate descent)              62.7 ms
   lasso λ = 0.3, scikit-learn Lasso(alpha=0.15)          7.0 ms
   lasso path, 9 prices, ours                           479.8 ms
   ridge by gradient descent took 2013 steps, by coordinate descent 113 sweeps; the lasso 21 sweeps
```

What to look at:

- **Part 0:** the worked examples of theory parts 3 and 4, and the lasso weight falling from 1.75 to 0.25 to exactly 0 at λ_max = 3.333.
- **Part 2:** the near-copies' +107.8 and −105.0, and the noise columns' small chance weights.
- **Part 5:** the test opened once, after λ was chosen on May; the lasso's list of switched-off columns.
- **Part 8:** the elastic net shares km and miles like ridge and zeroes the noise like the lasso; formulas are fast, walks are slow.

We ran the script four times: every number except the times was the same (the noise comes from fixed seeds). The times moved by up to 30% between runs on a shared server; the theory gives the medians of the first three runs.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_linear_regularization.py
```

[`tests/test_scratch_linear_regularization.py`](../../tests/test_scratch_linear_regularization.py) compares our `Ridge` (formula, gradient descent and coordinate descent) with scikit-learn's `Ridge`, our `Lasso` and `ElasticNet` with scikit-learn's `Lasso` and `ElasticNet`, our path with scikit-learn's `lasso_path`, and our `PenalizedLogisticRegression` with scikit-learn's `LogisticRegression` for an L2, an L1 and a mixed price, each with the mapping of theory part 6, to 1e-8 for the lines and 1e-5 for the yes/no model. It also checks the three orders, that the lasso's zeros are exactly 0.0 where plain gradient descent leaves small numbers, that λ_max is where every weight becomes 0, and AIC and BIC against their formulas. On ours: `29 passed` in about 3 seconds.

### What you built

- The ridge formula, the soft threshold and one coordinate update, written by you: [`gym/075-regularization-l1-and-l2/task.py`](../../gym/075-regularization-l1-and-l2/task.py)
- The finished module in the library of ideas built by hand: `ridge_normal_equation()`, `ridge_loss()`, `ridge_gradient()`, `soft_threshold()`, `coordinate_descent()`, `lambda_max()`, `lasso_by_subgradient()`, the classes `Ridge`, `Lasso` and `ElasticNet`, `regularization_path()`, `information_criteria()` and `PenalizedLogisticRegression` in [`src/scratch/linear/regularization.py`](../../src/scratch/linear/regularization.py), with tests against scikit-learn in [`tests/test_scratch_linear_regularization.py`](../../tests/test_scratch_linear_regularization.py)
- A lab that puts a price on the delivery line's nine columns, prints the path, chooses λ by time and opens the test once: [`labs/075-regularization-l1-and-l2/price_on_weights.py`](../../labs/075-regularization-l1-and-l2/price_on_weights.py), with the runs in [`results.md`](../../labs/075-regularization-l1-and-l2/results.md)
- An answer for Kenji: with a lasso price chosen on May (λ = 0.3), the line switches off the miles copy and all five noise columns by itself and keeps distance, weight and promised days, at the same accuracy (test RMSE 6.409 days against 6.426 for the plain line on all nine). With many orders the price is about a clean list of columns, not accuracy; with a few hundred orders it is also worth up to a day of error.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **regularization** adds a price for large weights to the loss, loss = MSE + λ × price, where λ (lambda) is the strength; **L2** (ridge) charges the sum of the squared weights, **L1** (lasso) the sum of their sizes; the bias pays nothing; **standardized** inputs give weights in days per spread.

**1.** The three orders (distances 1, 2, 3 thousand km, days 8, 12, 13) get ridge with λ = 1/3, so n λ = 1 and the equations become 3 b + 6 w₁ = 33 and 6 b + 15 w₁ = 71. What is the weight w₁?

- A. 2.5
- B. 1.667
- C. 1.25
- D. 0

**Your answer:**

**2.** Why must the columns be standardized before a price is put on the weights?

- A. The price is paid per unit of weight, and a weight's size depends on its unit (0.006664 days per km is 6.664 per 1,000 km, a million times the L2 price); on standardized columns every weight is per spread, so the price judges usefulness, not units
- B. Coordinate descent cannot run on raw columns
- C. Standardizing removes the noise columns
- D. scikit-learn's `Lasso` standardizes by itself, and ours must match it

**Your answer:**

**3.** On standardized columns, noise5 pulls with ρ = 0.046. What does the lasso give it at λ = 0.1 and at λ = 0.03? (The update is S(ρ, λ ÷ 2), with S(a, t) = sign(a) × max(|a| − t, 0).)

- A. 0.046 at both: the lasso does not change small weights
- B. 0.023 and 0.041
- C. 0.042 and 0.045: divided by 1 + λ
- D. Exactly 0 at λ = 0.1, because the toll 0.05 is larger than the pull; 0.031 at λ = 0.03

**Your answer:**

**4.** The lasso by plain gradient descent, with sign(w) as the slope of |w|, left the five noise weights at up to 0.036 (η = 0.1) and 0.0038 (η = 0.01), never exactly 0, while coordinate descent gave exactly 0.0. Why?

- A. Gradient descent had too few steps; with more it reaches 0.0
- B. The noise columns were not standardized
- C. The slope of λ|w| is ±λ however small w is, so each step jumps across zero and back: the weight rattles around 0 by about η × λ; the soft threshold is the step that lands on 0
- D. Gradient descent uses the L2 price by mistake

**Your answer:**

**5.** In the picture of two weights, why does the lasso's budget |w₁| + |w₂| ≤ t give zeros and ridge's w₁² + w₂² ≤ t² does not?

- A. The diamond is larger than the circle
- B. The diamond has corners on the axes, where one weight is 0, and the growing ring of equal MSE usually touches it first at a corner; the circle has no corners
- C. The circle forces both weights to be equal
- D. The rings of equal MSE are circles for the lasso and diamonds for ridge

**Your answer:**

**6.** With the km column and its near-copy in miles, ridge (λ = 0.1) gave 1.377 and 1.377, the lasso (λ = 0.3) 2.694 and exactly 0. Why the difference?

- A. The lasso found that miles are a worse unit than km
- B. Ridge failed to converge
- C. The L1 price of a same-sign split, |a| + |b|, is the same for every split, so the lasso has no reason to share and the tiny noise tips it to one copy; the L2 price a² + b² is smallest when the two are equal
- D. The miles column had a larger spread

**Your answer:**

**7.** λ was chosen on May 2018 (lasso 0.3, ridge 0.1), then the lines were refitted on all training orders and the test was opened once: plain 6.4264, lasso 6.4094, ridge 6.4120 days. What is the honest reading?

- A. Regularization made the line much more accurate
- B. The test should have been used to pick λ, to get a better score
- C. Ridge is the better method, because its May score was lower
- D. With 77,453 orders and nine columns the price changes the error by about 0.017 days; what the lasso gains is a shorter list (miles and the five noise columns exactly 0) at the same accuracy

**Your answer:**

**8.** From 30 random orders, the plain line's median May RMSE was 8.718, worse than always predicting the average (8.334); the lasso with λ = 3 gave 7.680. Why?

- A. With 9 numbers to learn from 30 orders, the plain line fits the luck of those orders, noise columns included; the price keeps the weights small, and it helps most when rows are few for the number of columns
- B. 30 orders are too few to compute an average
- C. The lasso uses more columns than the plain line
- D. May was an unusual month for small samples only

**Your answer:**

**9.** On the shop's lasso path, AIC was lowest at λ = 0.001 (eight weights, noise included) and BIC at λ = 0.1 (three weights). Why do they disagree?

- A. AIC is computed on the test orders and BIC on the training orders
- B. They use different losses
- C. BIC does not count the bias
- D. Both add a charge per learned number to n × ln(RSS ÷ n): AIC 2, BIC ln(77,453) = 11.26; the five noise columns lower the first part by about 11, more than AIC's 10, far less than BIC's 56

**Your answer:**

**10.** The elastic net with l1 = l2 = 0.15 gave km 1.337, miles 1.337 and exactly 0 for all five noise columns. What does that show?

- A. Its L2 part shares the weight between the near-copies like ridge, and its L1 part switches the useless columns off like the lasso
- B. It is the same as ridge
- C. It is the same as the lasso
- D. It did not converge

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Regularization:** adding a price for large weights to the loss, loss = data loss + λ × price; λ (lambda) is its strength.
- **L2 (ridge)** charges the sum of the squared weights; **L1 (lasso)** the sum of their sizes (absolute values).
- **Sparse:** with many weights exactly 0.
- **Validation set:** data held out from training to choose settings, so that the test set is used only once.

### Machine learning engineering

**1. What is the difference between L1 and L2 regularization, and why does L1 give sparse weights?**

*The two prices. The slope near zero, the soft threshold with a number, the diamond and the circle. What each does to near-copies.*

**2. Implement ridge regression. Why is the intercept not penalized?**

*The normal equation with something added to the diagonal, and where the n comes from. What a penalized intercept would do.*

**3. How would you fit the lasso? Why not plain gradient descent?**

*Coordinate descent with the soft threshold, one update written out. What subgradient descent leaves behind, with numbers.*

**4. How do you choose the regularization strength?**

*A grid, the path, warm starts. Validation by time for data that happen in time, then the test once. AIC and BIC, and when they are enough.*

**5. Why do you standardize features before regularizing?**

*The price per unit, and one weight in two units.*

**6. Two of your features are nearly copies. What do L1, L2 and the elastic net do?**

*What we saw on km and miles, and why, from the prices of a split.*

**7. What is the Bayesian view of L1 and L2?**

*Two beliefs about the weights before the data, and the name of the estimate.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 118 | L1 against L2: why L1 gives sparse weights, and the Bayesian view of both | Theory parts 1 and 3 to 6 and 11, and the model answers of interview questions 1, 6 and 7 |
| ML 152 | AIC and BIC, and the regularization path | Theory parts 7 to 9, and the model answer of interview question 4 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 075 | [Regularization: L1 and L2](phase-07-linear-models/075-regularization-l1-and-l2.md) | Scratch | 7/10 | 9/10 | 2027-03-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 075 · Regularization: L1 and L2 | Delivery days on nine inputs (km, miles with 0.05 miles of noise, kg, promised days, five random noise columns), standardized; λ chosen on May 2018 inside the training period, refitted on the 77,453 training orders, tested once on the 18,525 from June 2018 | lasso λ = 0.3: test RMSE 6.4094 days with 6 of 9 weights exactly 0 (miles and the five noise columns); ridge λ = 0.1: 6.4120 | plain line on the same nine columns: 6.4264 days | `uv run python labs/075-regularization-l1-and-l2/price_on_weights.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 075: regularization, L1 and L2"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Matrices: tables that transform', theory parts 2 and 6: a matrix times a vector gives one dot product per row. Row 1, (0, 0, 0) · (5, 2, 3) = 0; row 2 gives 2; row 3 gives 3: (0, 2, 3). This page's I₀ is exactly this matrix: added to Xᵀ X with a factor n λ, it adds the price to every weight except the bias, whose row and column are the first.
*Why not the others:* A: that is what the full identity does; the 0 in the corner removes the first number. B: that keeps only the first number, the opposite. D: only the first row is all zeros.

**2. C.** Taught in 'Linear regression by gradient descent', theory part 5: on standardized columns the bowl's steepness in its steepest and flattest directions is 1 plus and minus the correlation of the two columns, here 1.0087 and 0.9913 for a correlation of −0.0087. Two columns that move together almost perfectly (km and miles, correlation 0.99999999) make the flattest direction almost flat, the valley that ridge lifts on this page.
*Why not the others:* A: float64 rounds in the 16th digit, not the 3rd. B: the steepness belongs to the data, not to the walk. D: the bowl is built from the training rows only.

**3. D.** Taught in 'Logistic regression by hand', theory part 7: `help(LogisticRegression)` in version 1.10 prints the objective as the average log loss plus 0.5 × alpha ÷ n × the sum of the squared weights. With alpha = 1.0 and n = 77,867, the price per squared weight is 0.0000064, so the weights moved only in the fourth decimal. This page writes the same price in its own units (l2 = alpha ÷ (2n)) and checks the mapping in the tests.
*Why not the others:* A: a price acts on the weights during training; the test only scores them. B: alpha works on any inputs; standardizing only changes which weights pay. C: both started at 0, but the start does not decide where a walk ends on a bowl with one bottom.

**4. B.** Taught in 'Losses: how a model is punished', theory part 3: the push of the squared loss is −2e = −60, of the absolute loss −sign(e) = −1. The squared loss pushes harder the bigger the error, the absolute loss always the same. This page meets the same two shapes as prices: the L2 price pushes a weight with 2 λ w, fading near zero; the L1 price with λ whatever the size, which is why it reaches zero.
*Why not the others:* A: −30 is −e, neither loss's push. C: the two are swapped. D: −900 is −e², the loss itself with a sign, not its slope.

**5. D.** Taught in 'Losses: how a model is punished', theory part 3: at a corner, any slope between the slopes on the two sides is a valid **subgradient**; the lab takes 0. This page's `lasso_by_subgradient()` does the same with sign(0) = 0, and shows the consequence: the weights hop around the corner and never land on it.
*Why not the others:* A: the corner has two finite slopes, −1 and +1. B: −1 is allowed, but it is not what the lab uses. C: nudging across a corner gives the average of the two sides, (−1 + 1) ÷ 2 = 0 for a central difference, by luck; it is not exact for other corners.

**6. A.** Taught in 'Linear regression in one formula', theory part 4: from the first equation b = 11 − 2 w₁; putting it into the second, 66 − 12 w₁ + 14 w₁ = 71, so 2 w₁ = 5, w₁ = 2.5 and b = 6: the line 6 + 2.5 x. This page adds 1 to the 14 (n λ = 1 for λ = 1/3) and solves the same way.
*Why not the others:* B: b = 11 and w₁ = 0 is the flat line at the average, which the lasso gives at λ = 4. C: the two numbers are swapped. D: 33 and 71 are the right-hand sides, Xᵀ y, not the solution.

**7. D.** Taught in 'How to read a paper', theory part 6 (Domingos's lesson 4): errors come from **bias**, learning the same wrong thing again and again (a model too simple or too constrained), and **variance**, learning random quirks of the sample (a model too free for its data). A price on the weights trades one for the other: on this page, the plain line from 30 orders had too much variance (worse than the average), and λ = 10 too much bias.
*Why not the others:* A: overfitting is about what is learned, not about the machine. B: missing values and duplicates are data problems of earlier pages. C: overfitting comes with too many features for too few rows, the opposite.

**8. C.** Taught in 'Look before you model', theory part 7 ("You do not tune by the exam"): a test set that helped choose is no longer an exam, and its score is too optimistic. Choosing needs a validation set. This page chose λ on May 2018, inside the training period, and opened the test once.
*Why not the others:* A: comparing on the test turns it into part of training. B: more tries on the test make the optimism worse (the best of many tries of Domingos's lesson). D: the training score always prefers λ = 0, the line with the most freedom.

**9. B.** Taught in 'Logistic regression by hand', theory part 5: the gradient of the log loss changes by p (1 − p) × x² per unit of weight, against 2 × x² for the squared error, and p (1 − p) is at most 0.25, an eighth of 2. So the safe learning rate is at least 8 ÷ the steepest steepness. This page's `PenalizedLogisticRegression` uses η = 1 by default for that reason.
*Why not the others:* A: the log loss has a bottom on data that a line cannot separate perfectly, as on the shop. C: both models have one weight per input plus the bias. D: the labels are 0 or 1, but p − y is not 0.

**10. A.** Taught in 'What a straight line assumes', theory part 5: a correlation of 1 means the two lists rise and fall in perfect step along a straight line, so one is a × the other + b with a positive a. km and miles without noise have a correlation of exactly 1 (miles = km ÷ 1.609344); with 0.05 miles of noise, 0.99999999 on this page.
*Why not the others:* B: equal columns have a correlation of 1, but so do km and miles, which are not equal. C: that is a correlation near 0. D: that is −1.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** From the first equation b = 11 − 2 w₁; in the second, 66 − 12 w₁ + 15 w₁ = 71, so 3 w₁ = 5 and w₁ = 5/3 = 1.667, with b = 7.667. The plain weight 2.5 shrank by a third, and the line still passes through (2, 11).
*Why not the others:* A: 2.5 is the plain line, with no price. C: 1.25 would need 4 w₁ = 5, a price twice as large. D: ridge shrinks but does not reach 0 for any finite λ.

**2. A.** The price charges every unit of weight the same, and the size of a weight depends on the unit of its column: 0.006664 days per km and 6.664 per 1,000 km carry the same information, yet their L2 prices are 0.0000444 and 44.4. Standardized, every weight is in days per spread, and the price judges columns by how much they help.
*Why not the others:* B: coordinate descent runs on any columns; our classes take `standardize=False`. C: standardizing changes the scale of the noise columns, not their uselessness. D: scikit-learn's `Lasso` does **not** standardize; you put a `StandardScaler` in front of it.

**3. D.** The toll is λ ÷ 2: 0.05 at λ = 0.1, more than the pull 0.046, so S gives exactly 0; at λ = 0.03 the toll is 0.015, and S(0.046, 0.015) = 0.031. The path table shows both numbers.
*Why not the others:* A: the lasso moves every weight towards zero by the toll. B: halving the pull is not the soft threshold. C: dividing by 1 + λ is what ridge does to uncorrelated standardized columns.

**4. C.** The L1 price pushes with ±λ whatever the size of the weight, so a step of size η × λ jumps across zero, and the next one jumps back: the weight rattles with a size of about η × λ (0.03 and 0.003 here). Smaller steps give smaller rattles, never 0. The soft threshold moves a weight to exactly 0 when its pull is below the toll.
*Why not the others:* A: more steps keep the same rattle; only the step size changes it. B: all eight columns were standardized. D: the walk used sign(w), the slope of the L1 price.

**5. B.** Every λ matches a budget, and the answer is where the growing ring of equal MSE around the plain weights first touches the budget. The diamond's corners lie on the axes, where one weight is 0, and stick out towards the rings, so the first touch is usually a corner. A circle is smooth, so the touch is usually at a point where both weights are non-zero.
*Why not the others:* A: the size depends on t and is not the point; the shape is. C: the circle touches at equal weights only if the rings are placed that way. D: the rings come from the MSE and are the same for both.

**6. C.** For weights a and b of the same sign, |a| + |b| = |a + b|: every split of the same total pays the same L1 price, so the lasso is indifferent and the 0.05 miles of noise decide; it kept km. The L2 price a² + b² is smallest at a = b for a fixed total, so ridge gives each copy half.
*Why not the others:* A: km and miles say the same thing; the choice is noise. B: ridge was solved by its formula, which needs no convergence. D: both columns were standardized to spread 1.

**7. D.** λ was chosen correctly, by time inside the training period, and the test was opened once. The gain is 0.017 days: with many rows, five useless columns barely hurt a line. The lasso's value here is the list: miles and the five noise columns at exactly 0, with no loss of accuracy.
*Why not the others:* A: 6.426 to 6.409 is about 25 minutes on a typical error of 6.4 days. B: choosing on the test spoils it. C: the difference on May (7.031 against 7.034) is far smaller than what another month could change.

**8. A.** With 9 numbers (bias and 8 weights) learned from 30 orders, the plain line gives sizable weights to columns that only happened to line up with those 30 parcels: high variance. The price keeps the weights small and switches weak columns off. With 100 orders the best λ was 1, with 1,000 it was 0.3, and the gain shrank: the fewer the rows per column, the more the price helps.
*Why not the others:* B: the average of 30 orders exists; it is the baseline, 8.334 for the whole training part. C: the lasso uses at most as many columns as the plain line. D: the same May orders scored every line.

**9. D.** The first part, n × ln(RSS ÷ n), is the same for both; the charge per learned number is 2 for AIC and ln(n) = 11.26 for BIC. Adding the five noise columns lowered the first part by about 11 and added 5 numbers: AIC's charge, 10, is smaller (so AIC slightly prefers them, by 1.3), BIC's, 56.3, is much larger.
*Why not the others:* A: both are computed on the training rows. B: both use the residual sum of squares of the same lines. C: both count the bias in k; it is the same in every model and cancels in the differences.

**10. A.** The elastic net pays both prices. The L2 part makes an equal split of the near-copies the cheapest, as in ridge; the L1 part keeps the toll that switches weak columns off, as in the lasso. It is the usual choice when groups of columns move together.
*Why not the others:* B: ridge would give the noise columns small non-zero weights. C: the lasso gave km 2.747 and miles 0 at λ = 0.15. D: it settled in 78 sweeps, and scikit-learn's `ElasticNet` gave the same numbers.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the difference between L1 and L2 regularization, and why does L1 give sparse weights?

- **The prices:** L2 adds λ Σ wⱼ² (**ridge**, also **weight decay** in neural networks); L1 adds λ Σ |wⱼ| (**lasso**). The intercept pays neither.
- **L2** shrinks all weights smoothly; its gradient 2 λ w fades near zero, so weights get small but almost never exactly 0. It has a **closed form**, (Xᵀ X + n λ I₀) w = Xᵀ y, and it keeps the solution stable with **multicollinearity** (columns that move together).
- **L1** gives **sparse** solutions: its subgradient is ±λ down to zero, so a weight whose pull is below λ ÷ 2 is set to exactly 0. In coordinate descent the update is the **soft threshold** S(ρ, λ ÷ 2) ÷ z: with t = 0.1, a pull of 0.30 gives 0.20 and a pull of 0.06 gives 0. Geometrically, the L1 ball is a **diamond** whose corners lie on the axes; the loss contours usually touch it at a corner, where some weights are 0. The L2 ball is a circle, with no corners.
- **Near-copies:** L2 shares the weight between them; L1 picks one arbitrarily; the **elastic net** (both) shares and still zeroes useless columns.
- **On our data:** nine columns including a near-copy of the distance and five noise columns; the lasso at λ = 0.3 set six weights to exactly 0 at the same test RMSE (6.409 against 6.426 days).
- **Bayesian view:** L2 = MAP with a Gaussian prior, L1 = MAP with a Laplace prior (question 7).

#### 2. Implement ridge regression. Why is the intercept not penalized?

```python
import numpy as np


def ridge(x, y, lam):
    """MSE + lam * sum(w**2); x standardized (n x d); returns intercept, weights."""
    xb = np.column_stack([np.ones(len(x)), x])  # ones for the intercept
    n, columns = xb.shape
    penalty = np.eye(columns)
    penalty[0, 0] = 0.0  # the intercept pays nothing
    w = np.linalg.solve(xb.T @ xb + n * lam * penalty, xb.T @ y)  # solve, never invert
    return w[0], w[1:]
```

- **The n:** with the mean squared error in the loss, the diagonal gets n λ; with the sum of squares, λ (the textbook form and scikit-learn's `Ridge`, whose alpha = n λ). Equivalent: centre x and y, solve (XᵀX + n λ I) w = Xᵀy without an intercept, then intercept = ȳ − x̄ · w.
- **Why not penalize the intercept:** it is the level of the predictions, not trust in a feature. Penalizing it pulls every prediction towards 0 (and makes the model depend on where the target's zero is); unpenalized, a huge λ gives the mean, a sensible baseline.
- **Standardize first**, with training statistics, and keep the scaler with the model.
- **Test it:** against `sklearn.linear_model.Ridge(alpha=n * lam)` on standardized data (ours agreed to 1e-8); λ = 0 equals ordinary least squares; a huge λ gives weights near 0 and the mean as intercept; an exact duplicate column becomes solvable and gets half the weight.
- **Cost:** O(n d² + d³), the same as ordinary least squares; gradient descent adds 2 λ w to the gradient.

#### 3. How would you fit the lasso? Why not plain gradient descent?

- **Coordinate descent** (what glmnet and scikit-learn use): centre the data; cycle over the features; for feature j compute the partial residual r, ρ = xⱼᵀ r ÷ n + zⱼ wⱼ, and set wⱼ = S(ρ, λ ÷ 2) ÷ zⱼ (with our loss MSE + λ‖w‖₁; with scikit-learn's ‖·‖² ÷ (2n) + α‖w‖₁ it is S(ρ, α) ÷ zⱼ). Keep the residual up to date, so a sweep costs O(n d). Stop when no weight moves more than a tolerance. Use **warm starts** along a decreasing grid of λ from **λ_max** (where all weights are 0).
- **Why not plain (sub)gradient descent:** the subgradient of |w| is ±λ at any size, so a weight that should be 0 overshoots and rattles around zero by about η λ; on our data, 0.036 with η = 0.1 and 0.0038 with η = 0.01, never 0.0, while coordinate descent gave exact zeros at the same km weight (2.6935).
- **Alternatives:** **proximal gradient** (ISTA: a gradient step on the smooth part, then the soft threshold with threshold η λ; FISTA adds momentum), **LARS** (least angle regression, which follows the whole path exactly), and for logistic regression, proximal or coordinate methods.
- **Our numbers:** 21 sweeps, 54 ms on 77,453 × 9 (scikit-learn: 8.5 ms); weights equal to scikit-learn's `Lasso(alpha=λ ÷ 2)` to 1e-8.

#### 4. How do you choose the regularization strength?

- **A grid on a log scale** (for example λ_max × 10⁰ … 10⁻⁴), fitted as a **regularization path** with warm starts; print or plot the weights against λ to see which features enter first.
- **Validation:** k-fold **cross-validation** (splitting the training data into k parts, each used once for validation) for data without time; for data in time, a validation period inside the training data. We learned on orders before May 2018 and scored on May: lasso λ = 0.3 and ridge λ = 0.1 won; refitted on all training data, the test was opened once (6.409 and 6.412 against 6.426 days). The **one-standard-error rule** (take the largest λ whose score is within one standard error of the best) gives a sparser model at almost the same score.
- **AIC and BIC:** n ln(RSS ÷ n) + 2k and n ln(RSS ÷ n) + ln(n) k, with k the non-zero coefficients for the lasso. No refits and no held-out data; useful for small data and for comparing a few models fitted by likelihood (scikit-learn's `LassoLarsIC`). BIC penalizes more as n grows: on our 77,453 orders BIC chose the three real features, AIC kept the five noise ones (by a margin of 1.3, a tie). They assume a correct likelihood and a stable world; with drift, prefer validation by time.
- **What to expect:** with many rows per feature the best λ is small and the gain tiny (0.017 days for us); with few rows the gain is large (30 orders: 8.72 to 7.68 days).

#### 5. Why do you standardize features before regularizing?

- The penalty charges per unit of coefficient, and a coefficient's size depends on its feature's unit: 0.006664 days per km is 6.664 per 1,000 km, and its L2 penalty differs by a factor of a million. Without scaling, the model penalizes units, not usefulness; a lasso on raw data can drop a useful feature only because its unit makes its coefficient large.
- Standardize with the **training** mean and standard deviation, inside the same pipeline object as the model, so that validation, test and production data get the same transform.
- scikit-learn's `Ridge`, `Lasso`, `ElasticNet` and `LogisticRegression` do not scale for you: use `make_pipeline(StandardScaler(), Lasso(...))`. Do not penalize the intercept, and do not scale the target unless you scale λ with it.

#### 6. Two of your features are nearly copies. What do L1, L2 and the elastic net do?

- **No penalty:** huge opposite coefficients that swing with the noise (+107.8 and −105.0 days per standard deviation for km and noisy miles), same predictions.
- **L2:** shares equally (1.377 and 1.377 at λ = 0.1), because a² + b² is smallest at a = b for a fixed a + b; the predictions are stable and the coefficients readable as "together".
- **L1:** keeps one and zeroes the other (km 2.694, miles 0 at λ = 0.3), because |a| + |b| is the same for every same-sign split; which one survives is decided by noise, so do not read it as importance, and expect it to change between samples (check with the bootstrap).
- **Elastic net:** shares like ridge and zeroes useless features like the lasso (1.337 and 1.337, noise columns 0, at l1 = l2 = 0.15); the standard choice for groups of correlated features (Zou and Hastie, 2005).

#### 7. What is the Bayesian view of L1 and L2?

- Regularization = a **prior** on the weights, a belief before seeing data that they are small. Minimizing loss + penalty gives the **maximum a posteriori** (**MAP**) estimate: the weights that are most probable given the data and the prior.
- A **Gaussian** (bell-curve) prior centred at 0 gives the **L2** penalty; a **Laplace** prior (a sharp peak at 0, heavier tails) gives the **L1** penalty, and its peak is the corner that produces exact zeros. A stronger λ means a narrower prior: a firmer belief that weights are small.
- With λ = 0 (a flat prior), MAP becomes the **maximum likelihood estimate** (MLE): ordinary least squares under Gaussian noise. The derivation is the subject of 'Likelihood and priors'.
- Caveat: MAP is a single point; a fully Bayesian model keeps the whole posterior distribution, and the posterior mean under a Laplace prior is not sparse.

### Answers: practice

The three gaps of `gym/075-regularization-l1-and-l2/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `ridge_fit()`, in place of the placeholder line `w = np.zeros(columns)`:

```python
price = np.eye(columns)
price[0, 0] = 0.0  # no price on the bias
w = np.linalg.solve(xb.T @ xb + len(y) * lam * price, xb.T @ y)
```

`np.eye(columns)` is the identity; the 0 in its corner frees the bias, whose column of ones is the first. For the three orders with λ = 1/3, the left side is [[3, 6], [6, 15]] and w is [7.667, 1.667].

**Gap 2**, in `soft_threshold()`, replace `return value` with:

```python
return np.sign(value) * np.maximum(np.abs(value) - threshold, 0.0)
```

`np.abs(value) - threshold` is the size after moving t towards zero; `np.maximum(..., 0.0)` stops at zero; `np.sign` puts the sign back. It works on a single number and on a whole array.

**Gap 3**, in `lasso_fit()`, in place of the placeholder line `new = w[j] + 0.0 * z[j]`:

```python
rho = xc[:, j] @ residual / n + z[j] * w[j]
new = soft_threshold(rho, lam / 2) / z[j]
```

`xc[:, j] @ residual / n` is how well column j explains what the current weights leave over; adding `z[j] * w[j]` counts back the column's own current share, so `rho` is the pull with every other weight held still. The given lines after it move the leftover by the change of this weight, so the next column sees it. For the three orders with λ = 1, `rho` is 5/3 and the new weight S(5/3, 0.5) ÷ (2/3) = 1.75.

---

<!-- nav:start -->
**Previous:** [074 · What the weights mean](074-what-the-weights-mean.md) · **Next:** [076 · Likelihood and priors](076-likelihood-and-priors.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 17 iterations)
<!-- nav:end -->
