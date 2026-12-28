# 145 · Boosting on stumps

`ML` · `Scratch` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** build a model out of hundreds of tiny trees that each ask a single question (stumps), grown one after another, each one trained on the mistakes the others still make. Write every step of three rounds by hand on ten made-up orders, then write the loop yourself in a few lines. On the shop, predict the days a delivery takes and watch the error fall stump by stump, on the orders the model learned from and on the spring months it never saw: from 9.766 days to 8.393, better than the straight line (8.479) and the best single tree (8.422). Try four step sizes, see how each one trades with the number of stumps, draw what the model learned about each input as a staircase, check it against scikit-learn to thirteen digits, and try the late label once on the summer exam, honestly.

**You will learn:** what boosting is and how it differs from a forest of trees that vote; a weak learner, and why a stump is the classic one; the residual, and the rule "start from the mean, fit a stump to the residuals, add it times the learning rate, repeat", worked row by row; the formula of the additive model read out loud; why the residuals are the slope of the squared error turned around, the step of 'Gradient descent by hand' taken in the space of predictions; staged predictions, and the error curve on training and validation rows; the learning rate (shrinkage), its trade with the number of stumps, and what our data said about it, measured; why a model of stumps is a sum of one function per input and cannot see two inputs together, with the staircase of the distance drawn; how one strange order can bend a staircase, and the brake that stops it; deeper trees against stumps; where our code and scikit-learn's can differ (the start value, ties, float32, missing values); why a 0/1 label predicted with the squared error is only a step towards the log loss of 'Gradient boosting for any loss'; what the summer exam said; and the answer to "implement gradient boosting on decision stumps" that an interviewer expects, about thirty lines of NumPy.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Regression tree, leaf, split:** a decision tree that predicts a number: it asks yes/no questions such as "is the distance at most 375 km?" (a **split**; yes goes left), and each **leaf** (a node that asks nothing) predicts the **mean** of the training values that ended there ('Grow the tree, then stop it').
- **max_depth:** the most questions from the root of a tree to a leaf; `max_depth=1` gives a tree with one question and two leaves ('Grow the tree, then stop it').
- **Squared error, MSE, RMSE:** the squared error of one prediction is (truth − prediction)²; the **MSE** (mean squared error) is its average over the rows; the **RMSE** is the square root of the MSE, a typical size of an error in the units of the target, here days ('Losses: how a model is punished').
- **Gradient descent, learning rate:** finding a low point of a function by small steps downhill, new x = x − η × slope; the **learning rate** η (eta) says how far each step goes ('Gradient descent by hand').
- **The delivery orders and the three periods:** 96,470 delivered orders with three inputs, `distance_km`, `weight_kg` and `promised_days`. Here, as in 'Grow the tree, then stop it', the models learn from the **fit orders** (bought before 1 March 2018), every choice is made on the **validation months** (March to May 2018) and the **exam** (June to August 2018, 18,603 orders) is opened once at the end. The number to predict is the **days from purchase to arrival**.
- **AUC, Leo's list:** for the late label, **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin; 'ROC-AUC by hand'); **Leo's list** is the riskiest 5% of the orders, whom Leo's support team calls, and "caught" is how many of them were really late ('The threshold is a business decision').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests (small functions that check that code gives the right answers); scikit-learn is the well-known library of ready-made models, here the reference our code must agree with.

> **From Tomás, head of rides:** Our riders trust an arrival time when it is close, and they forgive a small miss far more than a big one. The shop's delivery estimate misses by more than a week on a typical order, and one big tree was hardly better than a straight line. I hear the strongest models are built from many tiny trees, each one fixing what the others still get wrong. Show me how that works on our deliveries, how much each tree should be allowed to change, and how far the error really falls.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your boosting on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Grow the tree, then stop it', whose regression tree is the building block of this page (its size, what it can predict, a full tree on the days of delivery); one from 'A decision tree: the best question' (the gain of a question on numbers); one from 'Gradient descent by hand' (why a step goes against the slope, the idea behind "gradient" boosting); one from 'Losses: how a model is punished' (what the squared error does to big mistakes); two from 'Overfitting, bias and variance' (reading two errors, and early stopping); one from 'An honest exam: validation' (the special summer); and one from further back, 'Randomness you can repeat' (float32 and the order of additions, behind the comparison with scikit-learn). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 145` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **leaf** is a node of a tree that asks nothing and predicts; the **fit orders** are those bought before March 2018, the **validation months** March to May 2018, the **exam** June to August 2018.

**1.** *(review: 'Grow the tree, then stop it')* A decision tree is grown with `max_depth=3` (at most three questions from the root to any leaf). At most how many leaves can it have?

- A. 3
- B. 4
- C. 6
- D. 8

**Your answer:**

**2.** *(review: 'Grow the tree, then stop it')* A regression tree learns the days of delivery from orders that took between 1 and 60 days. A new order is farther and heavier than any training order. Can the tree predict 80 days for it?

- A. Yes, because a tree follows the trend of the inputs beyond the training range, as a straight line does
- B. Yes, if the tree is deep enough
- C. No: every leaf predicts the mean of training values it has seen, so every prediction lies between the smallest and the largest training value
- D. No, because a tree refuses inputs outside the training range and raises an error

**Your answer:**

**3.** *(review: 'Grow the tree, then stop it')* The regression tree with no brakes, grown on 57,005 fit orders for the days of delivery, had 56,895 leaves, an RMSE (a typical error, in days) of 0.222 on the fit orders and 12.499 on the validation months, where always predicting the fit average gave 9.766. What does that say?

- A. It learned the fit orders by heart, almost one leaf per order, and on new orders it was worse than the plain average: overfitting
- B. It is the best model of that page, because its training error is the lowest
- C. The validation months were measured on the wrong orders
- D. It had too little capacity to learn the pattern

**Your answer:**

**4.** *(review: 'A decision tree: the best question')* For a number, a question's gain is the variance (the average squared distance from the mean) before the question minus the weighted variance of the two sides. Four orders took 2, 4, 10 and 12 days, and a question puts {2, 4} on one side and {10, 12} on the other. What is its gain?

- A. 1
- B. 8
- C. 12
- D. 16

**Your answer:**

**5.** *(review: 'Gradient descent by hand')* The rule of gradient descent is new x = x − η × gradient (η, eta, is the learning rate). Why the minus sign?

- A. Because the learning rate must stay positive
- B. Because the minus sign makes the steps shorter near the bottom
- C. Because the gradient points uphill, the way the function grows fastest; the minus turns the step downhill: where the slope is negative, minus a negative number moves to the right, down the slope
- D. Because the loss is always negative

**Your answer:**

**6.** *(review: 'Losses: how a model is punished')* A parcel lost for a month has a residual (truth − prediction) of 30 days; another one is 3 days late. As many of the 3-day parcels as what cost as much as the lost one, under the squared error and under the absolute error?

- A. 10 under both
- B. 100 under the squared error (900 against 9), 10 under the absolute error (30 against 3)
- C. 900 under both
- D. 30 under the squared error, 10 under the absolute error

**Your answer:**

**7.** *(review: 'Overfitting, bias and variance')* A model's training error is high, far above the best anyone can hope for, and its validation error is about the same. What is wrong, by the table of that page, and what do you try next?

- A. High bias (underfitting): try more capacity, such as a more flexible model, better inputs, a smaller price on the weights or longer training
- B. High variance (overfitting): collect more data and add a price on the weights
- C. Nothing: the two errors agree, so the model is fine
- D. The validation set leaks the answer

**Your answer:**

**8.** *(review: 'An honest exam: validation')* The course's logistic regression scored an AUC near 0.62 on every split of the training months, and 0.7343 on the summer exam. What did that page conclude?

- A. The summer of 2018 happened to be an easy period for this model; no cross-validation on older months can promise one number for a new period, and the time folds showed how far a period can swing (0.536 to 0.729)
- B. The splits of the training months were done wrongly
- C. The model improves by itself after training
- D. The exam leaked the labels into the model

**Your answer:**

**9.** *(review: 'Overfitting, bias and variance')* What is **early stopping**, as that page names it?

- A. Stopping the data collection when the training error is low
- B. Walking down the loss while watching the validation error, stopping when the validation error starts to rise, and keeping the best weights seen
- C. Training for a fixed small number of steps chosen in advance
- D. Stopping a tree when a node has fewer rows than a limit

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* scikit-learn's trees store their inputs as **float32** (numbers of 4 bytes). That page added the same 1,000,000 float32 decimals once in their order and once shuffled. What does float32 keep, and what did the two sums show?

- A. About 2 correct digits; the two sums differed in the thousands
- B. Every digit of every number; the two sums were equal, as addition does not depend on the order
- C. About 16 correct digits; the sums differed only because the shuffle lost numbers
- D. About 7 correct digits; the sums were 499,960.25 and 499,960.22, because every addition rounds, so another order gives another answer

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The opposite of a forest, ten orders by hand, the formula and why it is "gradient" boosting, the error falling on the shop, the step size, a model that is a sum of staircases, the check against scikit-learn, and the late label on the summer exam. Every new word is explained the first time it appears. Every number about the shop comes from [`boost_stumps.py`](../../labs/145-boosting-on-stumps/boost_stumps.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/145-boosting-on-stumps/results.md).

### 1. Many small trees, one after another

'Grow the tree, then stop it' grew one tree and had to stop it before it learned the orders by heart. 'A forest of random trees' grows many big trees side by side, each on its own random sample, and lets them vote: their mistakes are different, so they cancel out. **Boosting** is the opposite idea: grow many **small** trees **one after another**, and train each new tree on what the trees before it still get wrong.

Think of golf. The first shot sends the ball towards the hole, but not into it. The second shot starts from where the ball stopped and aims at the hole from there: it only has to fix what is left. Every shot is a small correction of the last. Boosting works the same way, with one difference: it never plays its full shot. It plays a fraction of it, say a tenth, and lets the next tree fix the rest.

Each tree on its own is a **weak learner**: a model only a little better than guessing the average. The classic weak learner is a **decision stump**: a tree with a single question and two leaves (`max_depth=1`), for example "is the distance at most 375 km? yes: −3 days, no: +2 days". One stump is a poor model. Hundreds of them, each fixing the others, are among the strongest models for tables of data (the libraries of a later page of this phase, LightGBM, XGBoost and CatBoost, are built on this idea).

With the squared error, "what is still wrong" has a simple form: the **residual** of every training row, the true value minus the prediction so far. A residual of +5 days means the model said 5 days too few; −3 means 3 days too many. The recipe:

1. Start every row at the same number: the **mean** of the training targets.
2. Compute every row's residual.
3. Fit a stump to the residuals (a regression tree of 'Grow the tree, then stop it' with `max_depth=1`): each of its two leaves holds the mean residual of its rows.
4. Add the stump's prediction to every row's prediction, multiplied by a small number, the **learning rate**.
5. Go back to step 2, as many times as there are stumps.

### 2. Ten orders, every step written out

Ten made-up orders, one input (the distance) and the days each delivery took (lab part 0). The learning rate is 0.5, larger than usual, so that each step is easy to see.

| Order | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| distance (km) | 50 | 120 | 200 | 300 | 450 | 600 | 800 | 1100 | 1500 | 2200 |
| days | 3 | 6 | 9 | 12 | 15 | 18 | 19 | 24 | 20 | 24 |

**Start.** The mean of the days is (3 + 6 + 9 + 12 + 15 + 18 + 19 + 24 + 20 + 24) ÷ 10 = 150 ÷ 10 = **15**. Every order starts at 15 days. The MSE of this start is (12² + 9² + 6² + 3² + 0² + 3² + 4² + 9² + 5² + 9²) ÷ 10 = 482 ÷ 10 = 48.2.

**Round 1.** The residuals are days − 15:

| distance | 50 | 120 | 200 | 300 | 450 | 600 | 800 | 1100 | 1500 | 2200 |
|---|---|---|---|---|---|---|---|---|---|---|
| residual | −12 | −9 | −6 | −3 | 0 | 3 | 4 | 9 | 5 | 9 |
| stump 1: ≤ 375? | yes | yes | yes | yes | no | no | no | no | no | no |
| stump's leaf | −7.5 | −7.5 | −7.5 | −7.5 | 5 | 5 | 5 | 5 | 5 | 5 |
| new prediction | 11.25 | 11.25 | 11.25 | 11.25 | 17.5 | 17.5 | 17.5 | 17.5 | 17.5 | 17.5 |

The stump's best question (the one with the largest drop in variance, 'A decision tree: the best question') is "distance ≤ 375?", the midpoint between 300 and 450. Its yes leaf holds the mean residual of the four near orders, (−12 − 9 − 6 − 3) ÷ 4 = −7.5, and its no leaf that of the six far orders, 30 ÷ 6 = +5. Each prediction moves by 0.5 × the leaf: near orders 15 + 0.5 × (−7.5) = 11.25, far orders 15 + 0.5 × 5 = 17.5. The MSE falls from 48.2 to **20.075**.

**Round 2.** New residuals, days − the new predictions: −8.25, −5.25, −2.25, 0.75, −2.5, 0.5, 1.5, 6.5, 2.5, 6.5. The best question is now "distance ≤ 525?": the five nearest have a mean residual of −17.5 ÷ 5 = −3.5, the five farthest +3.5. Predictions: 9.5 for the first four, 15.75 for 450 km, 19.25 for the last five. MSE **10.8875**.

**Round 3.** Residuals −6.5, −3.5, −0.5, 2.5, −0.75, −1.25, −0.25, 4.75, 0.75, 4.75. Question "distance ≤ 160?": the two nearest −10 ÷ 2 = −5, the other eight +10 ÷ 8 = +1.25. Predictions 7, 7, 10.125, 10.125, 16.375, then 19.875 five times. MSE **6.2**.

Two things to notice. First, **each round fixes only half** of what its stump found (the learning rate 0.5), so round 2 still sees a gap at 375 km; but the question at 525 km now removes more, and it wins. With a learning rate of 1, the first stump would fix both sides of 375 km completely (their mean residuals become 0), and the next stump would have to look elsewhere at once. Second, **the error only falls on the training orders**: 48.2, 20.075, 10.8875, 6.2. Keep going and it falls to almost 0: after 200 stumps the training RMSE was 0.0323 days, the ten orders copied exactly. That is overfitting again, the reason the number of stumps is chosen on validation rows (part 4).

scikit-learn's `GradientBoostingRegressor` with the same settings gives the same predictions and the same training errors (its `train_score_`: 20.075, 10.8875, 6.2).

### 3. The formula, and why it is called gradient boosting

Write F for the model's prediction, h_m for the m-th stump and η for the learning rate. The recipe in symbols:

> F₀(x) = ȳ        F_m(x) = F_{m−1}(x) + η × h_m(x)

Read it as "the model before any stump predicts y-bar, the mean of the training targets, for every row; the model after m stumps is the model after m − 1 stumps plus eta times the m-th stump". After M stumps:

> F_M(x) = ȳ + η × (h₁(x) + h₂(x) + … + h_M(x))

Read it as "the final prediction is the mean plus eta times the sum of all the stumps". Such a sum of simple parts is an **additive model**. **Worked example**, the order at 50 km after three rounds: 15 + 0.5 × (−7.5 − 3.5 − 5) = 15 − 8 = **7** days, the number in the table.

**Why residuals?** 'Losses: how a model is punished' wrote the squared loss of one row with a half in front, ½ × (y − F)², and found its slope with respect to the prediction F: −(y − F). The slope points uphill, so the way down is its negative, y − F: **the residual is the negative gradient of the squared loss**, one number per training row. Now remember 'Gradient descent by hand': new x = x − η × gradient. Here the "x" is the list of predictions for the training rows, and the step "minus η × gradient" is "plus η × residual". Fitting a stump to the residuals and adding η × stump is a step of gradient descent, with one change: the stump turns the step for the training rows into a rule that also works for new rows (each leaf moves every order that reaches it by the same amount). That is why it is called **gradient boosting** (Jerome Friedman, *Greedy Function Approximation: A Gradient Boosting Machine*, Annals of Statistics, 2001). For the squared error, "fit the residuals" and "fit the negative gradient" are the same sentence; 'Gradient boosting for any loss' uses the second one for losses where they differ, such as the log loss of a yes/no label.

**The step size, seen in one leaf.** Suppose the same stump were fit again and again. Each round moves a leaf's orders by η × their mean residual, so the mean residual left is (1 − η) times what it was: 0.5 of it with η = 0.5, 0.9 with η = 0.1. It is the shrink factor of 'Gradient descent by hand' again: η = 1 fixes a leaf in one step, a small η creeps towards it.

**Staged predictions.** Because the model is a running sum, the prediction after 1, 2, 3, … stumps comes for free: start at ȳ and add one shrunk stump at a time. scikit-learn calls this `staged_predict()`, and so does our module. It is how the curves of the next part are drawn: one model, the error after every stage, on the fit orders and on the validation months.

### 4. On the shop: the error falls, stump by stump

The days from purchase to arrival, on the orders with all three inputs known (scikit-learn's `GradientBoostingRegressor` refuses missing values, and the comparison of part 7 needs the same orders on both sides): **57,005 fit orders** (mean 13.63 days) and **20,448 validation orders** (mean 13.10), the same as the regression tree of 'Grow the tree, then stop it'. Yardsticks on validation: always the fit average **9.766** days of RMSE, the straight line of 'Linear regression in one formula' **8.479**, the best single regression tree of 'Grow the tree, then stop it' **8.422**.

Stumps with learning rate 0.1 (lab part 1, 2,000 stumps fitted in 45 s):

| Stumps | RMSE fit | RMSE validation |
|---|---|---|
| 0 (the mean) | 10.101 | 9.766 |
| 1 | 10.009 | 9.670 |
| 10 | 9.502 | 9.010 |
| 50 | 9.136 | 8.465 |
| 100 | 9.095 | 8.410 |
| **297 (best on validation)** | 9.079 | **8.393** |
| 500 | 9.072 | 8.394 |
| 1,000 | 9.060 | 8.400 |
| 2,000 | 9.047 | 8.410 |

The same as a picture (`f` = fit orders, `v` = validation; the x axis is not even, it doubles):

```
   10.00 |  f     f
    9.80 |              f
    9.60 |  v     v           f
    9.40 |              v
    9.20 |                          f     f
    9.00 |                    v                 f     f     f     f     f
    8.80 |
    8.60 |                          v
    8.40 |                                v     v     v     v     v     v
    8.20 |
    8.00 |
         +------------------------------------------------------------------
            1     2     5     10    20    50   100   200   500   1000  2000
```

Read it from the left. The first stumps remove the big, easy part of the error: after 50 stumps the validation RMSE is already 8.465, better than the line. Then the gains get small, the validation curve flattens at **297 stumps, 8.393 days**, and from there it creeps up (8.410 at 2,000) while the error on the fit orders keeps falling (9.079 to 9.047). That widening gap is the **overfitting** of 'Overfitting, bias and variance', arriving slowly: each later stump fits a little noise of the fit orders. So the number of stumps is a setting chosen on validation, like the depth of a tree. Choosing it by watching the validation error and stopping when it rises is the **early stopping** of that page; 'Gradient boosting for any loss' builds it in. (The fit RMSE is above the validation RMSE all along because the months before March had slower, more scattered deliveries; read the gap, not the order of the two lines.)

The result: **8.393** days against 8.422 for the best single tree and 8.479 for the line. A gain of 0.03 to 0.09 days on a typical error of 8.4: real, and small. Three inputs explain only part of a delivery; 'Overfitting, bias and variance' said the same.

### 5. The learning rate: small steps, many stumps

The learning rate (also called **shrinkage**, because it shrinks each stump before adding it) is the second setting. Lab part 2, four rates, up to 2,000 stumps each, the validation RMSE:

| Stumps | rate 0.01 | rate 0.1 | rate 0.5 | rate 1.0 |
|---|---|---|---|---|
| 1 | 9.756 | 9.670 | 9.388 | 9.281 |
| 10 | 9.655 | 9.010 | 8.485 | 8.448 |
| 50 | 9.319 | 8.465 | **8.391** | 8.404 |
| 100 | 9.030 | 8.410 | 8.397 | 8.398 |
| 500 | 8.474 | 8.394 | 8.411 | 8.431 |
| 2,000 | **8.393** | 8.410 | 8.432 | 8.436 |
| **best (stumps)** | 8.393 (1,998) | 8.393 (297) | 8.390 (54) | 8.393 (75) |

- **Smaller steps need more stumps.** Rate 1.0 reached its best after 75 stumps, rate 0.5 after 54, rate 0.1 after 297, rate 0.01 was still improving at 2,000. Roughly, rate × stumps must cover the same distance: ten times smaller steps, about ten times more stumps (0.01 × 2,000 = 20 is close to 0.1 × 297 ≈ 30).
- **Large steps overshoot sooner.** After its best, rate 1.0 climbs to 8.436, and so does 0.5; rate 0.1 stays within 0.017 of its best from 200 to 2,000 stumps. A small rate makes the curve flat near its bottom, so the exact number of stumps matters less.
- **The best scores were almost equal here** (8.390 to 8.393). scikit-learn's guide says "Empirical evidence suggests that small values of `learning_rate` favor better test error", and recommends "a small constant (e.g. `learning_rate <= 0.1`)" with enough stumps that early stopping applies. On our three inputs and 57,005 orders that advantage was too small to see; what we did see was the safety of a flat curve, and the cost: rate 0.01 needs about ten times the stumps, so ten times the training time (each stump took about 22 ms here).

Why small steps can help: each stump is fit to one set of residuals, noise included. A large step lets one stump's accident move the predictions a lot; with small steps, a pattern must be found again and again by many stumps before it counts, and an accident found once stays small. It is the "price on freedom" idea of 'Regularization: L1 and L2', applied to the steps of a model instead of its weights.

### 6. A sum of staircases: what stumps can and cannot learn

Each stump asks about **one** input. So the stumps can be sorted by input: those about the distance, those about the weight, those about the promise. Summing each group gives one function per input, and the whole model is

> F(x) = ȳ + f_distance(distance) + f_weight(weight) + f_promise(promised days)

Read it as "the prediction is the mean plus what the distance adds, plus what the weight adds, plus what the promise adds". Each f is a sum of steps, a **staircase**: it is flat between cut points and jumps at each one. Our `additive_parts()` returns the three staircases; the lab checked that they add back to the model's predictions to 2.1e-14 days on all fit orders. The best model of part 4 (297 stumps, rate 0.1), lab part 3:

| Distance (km) | 10 | 100 | 200 | 300 | 500 | 800 | 1,200 | 2,000 | 3,000 |
|---|---|---|---|---|---|---|---|---|---|
| f_distance (days) | −4.22 | −2.92 | −1.38 | −0.82 | −0.20 | +1.09 | +2.99 | +5.53 | +7.00 |

| Promised days | 5 | 10 | 15 | 20 | 25 | 30 | 40 | 60 |
|---|---|---|---|---|---|---|---|---|
| f_promise (days) | −4.22 | −4.22 | −3.17 | −1.51 | +0.01 | +1.31 | +2.80 | +5.61 |

Read the first row: a parcel from 10 km away arrives 4.2 days sooner than average, one from 2,000 km 5.5 days later, and the staircase bends: steep in the first few hundred kilometers, flatter in the middle, the bend that 'What a straight line assumes' found in the distance. The promise adds as much again: the shop promises long times for orders it expects to be slow. The weight matters least (from −0.58 to +3.9 days, the heaviest parcels slowest). Of the 297 stumps, 146 asked about the distance, 90 about the promise, 61 about the weight.

**One strange order.** The distance staircase has one more step, not in the table: **+24.46 days** for distances between 3,298.6 and 3,301.7 km. One fit order sits there, and it took **172 days**. With the squared error, a residual of 158 days is a huge push (the squared loss of 'Losses: how a model is punished' punishes it 100 times more than a 15-day residual), and a stump with no brake may cut that one order off in a leaf of its own. A new order at 3,300 km would get 24 extra days because of one lost parcel. The brake of 'Grow the tree, then stop it', `min_samples_leaf`, works for stumps too (lab part 4, rate 0.1, up to 1,000 stumps, the number of stumps chosen on validation):

| min_samples_leaf | Best number of stumps | Best validation RMSE | The highest step of f_distance |
|---|---|---|---|
| 1 (no brake) | 297 | 8.393 | +24.46 days, 3,298.6 to 3,301.7 km: 1 fit order (172 days) |
| 20 | 309 | 8.393 | +27.01 days, the same stretch, the same order |
| 100 | 953 | 8.391 | +8.73 days, above 2,915.7 km: 100 fit orders (mean 25.8 days) |
| 500 | 945 | 8.391 | +7.45 days, above 2,493.2 km: 578 fit orders (mean 24.2 days) |
| 2,000 | 998 | 8.393 | +6.29 days, above 2,149.6 km: 2,388 fit orders (mean 22.3 days) |

Two lessons. A brake on each stump is **not** a brake on the sum: with leaves of at least 20 orders, two stumps cut at 3,298.6 and at 3,301.7 km, each leaf holding 20 orders or more, and the stretch between their two cuts still held the one 172-day order alone (the step even grew, to +27.01). Leaves of 100 orders made the staircase sensible: the highest step now belongs to the 100 farthest orders, which really were slow (25.8 days on average). And the validation RMSE hardly moved (8.391 to 8.393): only a few validation orders live out there, so the spring error cannot see the problem. Look at the staircases, not only at the score. (With bigger leaves each stump learns less, and the best number of stumps rose to about 950; with 2,000 orders per leaf, 998 of the 1,000 allowed, so more stumps might still help it.)

**What stumps cannot learn.** A sum of one function per input has no term that looks at two inputs at once. It can say "far adds 5 days" and "heavy adds 2 days", but never "far **and** heavy adds 10 days, more than 5 + 2": that would be an **interaction**, a pattern that needs two inputs together. A tree of depth 2 can ask about the distance and then, inside one side, about the weight; scikit-learn's guide says "a tree of depth `h` can capture interactions of order `h`". Lab part 4, rate 0.1, up to 500 trees:

| max_depth | Best number of trees | Best validation RMSE | Fit RMSE there |
|---|---|---|---|
| 1 (stumps) | 297 | 8.393 | 9.079 |
| 2 | 121 | 8.380 | 9.036 |
| 3 | 56 | **8.367** | 9.019 |
| 4 | 50 | 8.372 | 8.962 |

Deeper trees did a little better (0.026 days at depth 3) with far fewer trees, so our deliveries have small interactions. The price: the model is no longer a sum of three staircases that anyone can draw and check. Stumps are the most readable boosted model; libraries default to deeper trees (scikit-learn's `max_depth=3`).

### 7. Against scikit-learn: the same predictions, and where they could differ

scikit-learn's `GradientBoostingRegressor(loss="squared_error", learning_rate=0.1, max_depth=1, n_estimators=500, random_state=0)` on the same fit orders, and the same with depth-3 trees (lab part 5):

| | Largest difference, fit orders | Largest difference, validation | Validation orders that differ |
|---|---|---|---|
| stumps, 500 | 1.4e-13 days | 1.4e-13 days | 0 of 20,448 |
| depth 3, 100 trees, raw inputs | 4.3e-14 days | **3.4 days** | 4 |
| depth 3, 100 trees, float32-rounded inputs | 4.3e-14 days | 0.86 days | 3 |

Stumps agree to the thirteenth digit, at every stage, and so do the training errors (`train_score_`, largest gap 2.8e-14). Where can two correct versions differ?

- **The start value.** scikit-learn's `init` is a `DummyRegressor` that predicts the mean; its guide says "for a least-squares loss, this is the empirical mean of the target values": the same 13.626791 as ours. (Its absolute-error loss starts from the median instead.)
- **Ties.** Deeper trees reach nodes of a handful of orders, where two questions on different inputs can separate exactly the same rows with exactly the same gain. scikit-learn visits the inputs of each node in a random order (set by `random_state`) and may take the other one. Both models then predict the same for every fit order (4.3e-14), but a new order can fall between the two thresholds and land on the other side: up to 3.4 days for 4 of the 20,448 validation orders. With `random_state` 1 and 2 instead of 0 the gaps were 0.86 and 1.8 days on float32-rounded inputs, for 3 and 2 orders: which tie goes which way depends on the seed. Our tests found one such node of 3 rows; with `min_samples_leaf=5` the depth-3 models agree.
- **float32.** scikit-learn's trees store the inputs as 32-bit numbers (about 7 digits, 'Randomness you can repeat'). Two distances that differ only in the 8th digit are equal for it: one more source of ties. Rounding our inputs the same way first took the depth-3 gap from 3.4 to 0.86 days; the rest are ties of the first kind.
- **Missing values.** scikit-learn's `GradientBoostingRegressor` refuses them; our module accepts them, because our tree sends a missing value to the side chosen in training ('A decision tree: the best question'). scikit-learn's `HistGradientBoostingRegressor` accepts them too.
- **The tree's criterion.** In scikit-learn 1.10 the boosting trees always use the squared error; the old setting `criterion="friedman_mse"` "has no effect" and is deprecated (its documentation, checked). For stumps the two always picked the same question anyway.

**Speed** (lab part 5, one thread, medians of 3 runs, 57,005 orders): fitting 100 stumps took 2,166 ms with ours against 1,141 ms with scikit-learn (1.9 times), and predicting 20,448 orders 47.0 ms against 8.7 ms. A stump is small, so most of the work is one sort of each column per stump, which NumPy does in compiled code; our extra cost is the Python work around it, 100 times per model. (For comparison, in 'Grow the tree, then stop it' our tree of depth 6 was 3.1 times slower than scikit-learn's and the full tree 25 times: the more nodes, the more Python work.)

### 8. The late label as a number, and the summer exam

Boosting with the squared error can also be pointed at the late label, read as a number: 1 for late, 0 for on time. The prediction is then a kind of "lateness score". This is **only a step** towards the right tool, for three reasons:

- **The scores leave the range of a chance.** The chosen model below gave 154 validation orders a score below 0 (the lowest −0.0398); a probability cannot be negative.
- **The squared error barely punishes a confident mistake.** For a late order scored 0.1, the squared error is (1 − 0.1)² = 0.81, at most 1 per row; the log loss of 'Losses: how a model is punished' gives −ln 0.1 = 2.303 and grows without limit as the score goes to 0.
- **AUC and Leo's list only look at the order of the scores**, so for ranking a score outside 0 to 1 does no harm; for a probability that Leo or Sam can read as "13% chance", it does.

'Gradient boosting for any loss' replaces the squared error with the log loss and gets probabilities. Here we only rank. On the 57,317 fit orders (missing inputs kept: our stumps send them to a side) and the 20,550 validation orders, rate 0.1 (lab part 6):

| Stumps | AUC validation | Leo's list of 1,028, fair |
|---|---|---|
| 1 | 0.5917 | 128.7 |
| 10 | 0.6522 | 253.9 |
| 50 | 0.6699 | 263.0 |
| **200 (best AUC)** | **0.6815** | 227.0 |
| 1,000 | 0.6765 | 197.4 |
| the course's logistic regression | 0.6604 | 265 |

"Fair" is Leo's list with tied scores shared out evenly, as 'Grow the tree, then stop it' asked: one stump gives only two scores, and the course's `caught_in_top()`, which takes tied orders in table order, would have said 339. With 200 stumps there are 976 distinct scores on validation and the two counts agree (227).

The choice is made on validation: 200 stumps, the highest AUC. They beat the logistic regression by **+0.0211** AUC, with a 95% paired bootstrap range of **+0.0142 to +0.0283** (1,000 draws, seed 0, the method of 'Is the difference real?'): real on these months. But Leo's list says the opposite, 227 against 265: the stumps rank the whole spring better and its very top worse. Two scores, two answers; 'A stronger model takes over' must say which one decides.

**The exam, once.** Both models retrained on every order before June 2018:

| Model | Exam AUC | Leo's list of 930 |
|---|---|---|
| the course's logistic regression | **0.734282** | 76 |
| 200 stumps (squared error) | 0.5373 | 78.0 (fair) |

The stumps that won the spring lost the summer badly on AUC, worse than the single tree of 'Grow the tree, then stop it' (0.5701), while catching about as many on Leo's list (78 against 76: the top of the list held). **Why**: the distance staircase of the final model rises with distance, from −0.060 at 50 km to +0.098 at 2,500 km (in units of "lateness"): far orders were late more often before June, 8.80% against 4.25% for near ones (≤ 263.6 km). On the exam, the near orders were late 5.92% of the time and the far ones 2.47%: the relation turned around, the finding of 'A decision tree: the best question'. A sum of staircases has no way to say "far orders were late in spring, near ones in summer"; it adds the distance step to every order, in the wrong direction for the whole summer. The logistic regression uses the distance too, and was hurt less.

**Looking for the cause in the data** (lab part 6, by month of purchase; "near" is ≤ 263.6 km, unknown distances count as far):

| Bought in | Late, near | Late, far | Share of orders that are near | Mean promise, near | Mean promise, far |
|---|---|---|---|---|---|
| January 2018 | 3.10% | 6.77% | 29.21% | 20.3 days | 29.7 days |
| February | 6.05% | 16.89% | 25.48% | 18.8 | 27.3 |
| March | 7.74% | 23.62% | 29.33% | 16.1 | 25.4 |
| April | 1.73% | 5.78% | 31.49% | 17.7 | 27.3 |
| May | 4.72% | 7.46% | 32.64% | 16.7 | 26.8 |
| June (exam) | 0.87% | 1.30% | 31.99% | 20.2 | 32.3 |
| July (exam) | 4.09% | 3.07% | 30.57% | 13.6 | 23.3 |
| August (exam) | **11.66%** | 3.05% | 36.45% | **9.4** | 19.5 |

And around the end of May (a **late** order is one that arrived after the day the shop promised at checkout):

| Bought | Orders | Late | Mean promise |
|---|---|---|---|
| 1 to 20 May 2018 | 5,247 | 7.70% | 21.7 days |
| 21 to 31 May 2018 | 1,502 | 2.60% | 30.0 days |
| 1 to 15 June 2018 | 3,119 | 1.41% | 30.8 days |
| 16 to 30 June 2018 | 2,977 | 0.91% | 25.9 days |

What the data shows, without claiming more than it can. First, the share of near orders moved little (25% to 36% from month to month): the summer did not bring a different mix of near and far customers, it brought different lateness. Second, **the promises moved**. Brazil's truck drivers struck from 21 May to 1 June 2018 over the price of diesel, and roads were blocked across the country (Wikipedia, *2018 Brazil truck drivers' strike*: "It took up to 12 days for the cargo deliveries to normalize"). Orders bought in those days got promises of 30.0 days on average instead of 21.7, and only 2.60% were late; June kept long promises and was the calmest month of the data ('Look before you model' counted 1.16% of its orders late). Then, in July and August, the promises were cut, most of all for near orders: from 20.2 days in June to **9.4 days** in August, and in August 11.66% of near orders were late. Since "late" means "after the promise", a promise cut that hard turns near parcels late even if they travel as fast as before. Whether the promise cut is the whole cause is not proven here; it is the strongest change in our three inputs, and it is a change of the shop's own rule, not of the roads.

Why the stumps suffered more than the logistic regression this page does not settle. Both are sums of one part per input (the logistic regression adds a straight-line term per input, then turns the sum into a chance), so neither can say "near **and** promised 9 days is very risky", an interaction; and near promises as short as August's were far from the training months, where the mean near promise was 16.1 to 20.3 days. One difference is visible: the stumps' staircases follow the spring's pattern closely (the steep rise for far orders, the bends), while the line has one gentle slope per input. When the pattern turns, the model that followed the old one more closely has more to lose. That is a hypothesis, not a measurement; the next pages can test it.

What this page does with the result: nothing is chosen from it. The exam is reported, the course's model stays, and the remedy is not searched on the exam. 'A stronger model takes over' must judge any boosted model on more than one period and test honest remedies (more recent training months, inputs that explain the change through `features.py`) on validation first.

### Key terms

| Term | Meaning |
|---|---|
| **Boosting** | Building a model as a sum of many weak models fit one after another, each to what the others still get wrong |
| **Weak learner** | A model only a little better than guessing the average; in boosting, a small tree such as a stump |
| **Decision stump** | A decision tree with one question and two leaves (`max_depth=1`) |
| **Residual** | True value minus the prediction so far, for one row; for the squared error, the negative gradient of the loss |
| **Additive model** | A prediction made as a sum of simple parts; a model of stumps is a sum of one function per input: F(x) = ȳ + f₁(x₁) + f₂(x₂) + … |
| **Shrinkage (learning rate)** | The factor η that every tree is multiplied by before it is added: F_m = F_{m−1} + η × h_m; smaller steps need more trees |
| **Staged prediction** | The prediction after 1, 2, 3, … trees, read from the running sum (`staged_predict()`); used to draw the error curve |
| **Gradient boosting** | Boosting where each tree is fit to the negative gradient of the loss; for the squared error, to the residuals (Friedman, 2001) |
| **Interaction** | A pattern that needs two inputs together ("far and heavy"); stumps cannot learn one, a tree of depth h can learn interactions of order h |
| **Number of trees (n_estimators)** | How many trees the model adds; too few underfit, too many slowly overfit; chosen on validation |

### Common mistakes

- Thinking each new tree learns the original target. It learns the residuals of the model so far; the first one does, after the mean is taken off.
- Forgetting the start value: the model is ȳ + η × (sum of the trees), not the sum alone.
- Forgetting to multiply by the learning rate when predicting, although fit() used it: training and prediction then disagree.
- Judging the number of trees on the training error. It keeps falling (to 0.0323 days on the ten orders); choose on validation, where it turns back up.
- Changing the learning rate without changing the number of trees. Rate 0.01 with 100 stumps underfits (9.030 days on validation, against 8.410 for rate 0.1 with 100); smaller steps need more stumps.
- Expecting stumps to learn "far and heavy". A model of stumps is a sum of one staircase per input; interactions need deeper trees.
- Leaving `min_samples_leaf=1` and never looking at the staircases: one order of 172 days put a 24-day step into the distance function.
- Calling the score of a 0/1 label boosted with the squared error a probability: it can be negative. Use the log loss ('Gradient boosting for any loss').
- Trusting a win on the spring months for the summer: the stumps won validation by +0.0211 AUC, paired range clear of 0, and lost the exam by 0.197.

### Read more

- scikit-learn documentation, [*Gradient-boosted trees*](https://scikit-learn.org/stable/modules/ensemble.html#gradient-boosted-trees) (the shrinkage formula, the trade between `learning_rate` and `n_estimators`, tree size and interactions) and [*GradientBoostingRegressor*](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingRegressor.html) (every setting, `staged_predict`, `train_score_`).
- Jerome H. Friedman, *Greedy Function Approximation: A Gradient Boosting Machine*, Annals of Statistics 29(5), 2001: the algorithm of this page with any loss, and shrinkage.
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (2nd edition, Springer, 2009), chapter 10: boosting and additive trees, the right size of trees, shrinkage. The book is free on the authors' page.
- Wikipedia, [*Gradient boosting*](https://en.wikipedia.org/wiki/Gradient_boosting): the algorithm in symbols, with its history (Robert Schapire's weak learners, AdaBoost, Friedman).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/145-boosting-on-stumps/`](../../gym/145-boosting-on-stumps/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/tree/boosting.py`](../../src/scratch/tree/boosting.py) (`src/scratch/` is the project's library of ideas built by hand; `tree/` holds this phase's trees, next to the `tree.py` of 'Grow the tree, then stop it', whose regression tree it uses).

### 1. Fill the four gaps (5 min)

Open [`gym/145-boosting-on-stumps/task.py`](../../gym/145-boosting-on-stumps/task.py). Its top explains every word: a **stump** (here `RegressionTree(max_depth=1)` from the finished `tree.py`, so the question is found for you), the **residual**, the **learning rate**, a **stage**. Four places are marked `# YOUR CODE`:

1. **`Boosted.fit()`, the loop**: theory part 1, steps 2 to 4: the residuals, a stump fit to them, the prediction moved by the learning rate times the stump. Three lines.
2. **`Boosted.predict()`**: theory part 3: the mean plus the learning rate times the sum of the stumps. Two lines.
3. **`staged_rmse()`**: theory part 3, staged predictions: add one shrunk stump at a time to a running prediction and keep the RMSE after each. Three lines.
4. **`input_function()`**: theory part 6: add up, for the stumps that ask about one input, the learning rate times their left or right leaf. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/145-boosting-on-stumps
```

Before you write anything: `27 failed`. The tests check the page's ten orders (start 15, the stumps at 375, 525 and 160 km, the predictions 7.0 to 19.875, the RMSE by stage, −8.0 at 50 km); your predictions against **scikit-learn**'s `GradientBoostingRegressor` with `max_depth=1` and the same learning rate and number of stumps, on random data with one and with three inputs; your staged errors against the square roots of its `train_score_`; and that your input functions add up to your predictions. When you see `27 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your boosting on the shop (1 min)

```bash
uv run python gym/145-boosting-on-stumps/task.py
```

It boosts the ten orders, then 300 stumps on the 57,005 fit orders, scored on the 20,448 orders of March to May. What it printed on our server with the solution, in about 10 seconds:

```
ten orders  start 15.0, predictions [ 7.     7.    10.125 10.125 16.375 19.875 19.875 19.875 19.875 19.875]
            RMSE by stage [6.943 4.481 3.3   2.49 ]
            f_distance(50 km) = -8.000
            (page: start 15.0; 7.0 ... 19.875; RMSE 6.943 4.481 3.3 2.49; -8.000)
the shop    57,005 fit orders, 20,448 validation orders (March to May)
    0 stumps  RMSE fit 10.101  validation 9.766
    1 stumps  RMSE fit 10.009  validation 9.670
   10 stumps  RMSE fit 9.502  validation 9.010
  100 stumps  RMSE fit 9.095  validation 8.410
  300 stumps  RMSE fit 9.078  validation 8.393
  the distance staircase: 50 km -3.78, 200 km -1.38, 500 km -0.20, 1000 km +1.92, 2000 km +5.53
```

The same numbers as the theory: your loop grows the same stumps as the finished module. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`boost_stumps.py`](../../labs/145-boosting-on-stumps/boost_stumps.py) uses the finished `src/scratch/tree/boosting.py`, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About eleven minutes (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` keep NumPy and scikit-learn on one thread each, so that the timings do not depend on the other programs of this shared server):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/145-boosting-on-stumps/boost_stumps.py
```

What it printed on our server (parts shortened; the full output is in [`results.md`](../../labs/145-boosting-on-stumps/results.md)):

```
0. Ten made-up orders: distance (km) -> days of delivery; learning rate 0.5
   start value: the mean of the days = 15
   round 1:
     residual    -12     -9     -6     -3      0      3      4      9      5      9
     stump: distance <= 375?  yes -> mean residual -7.5, no -> 5; times 0.5: -3.75 / +2.5
     new       11.25  11.25  11.25  11.25   17.5   17.5   17.5   17.5   17.5   17.5
   scikit-learn, same settings: predictions equal to ours: True; its train_score_ [20.075, 10.8875, 6.2]
1. The days of delivery: purchase to arrival
   always the fit average:     validation RMSE 9.766
   straight line (3 inputs):   validation RMSE 8.479
     best on validation: 297 stumps, RMSE 8.393
2. The learning rate (shrinkage), up to 2,000 stumps each
     rate   best stumps   best val RMSE   val RMSE at 100   at 2,000   fit RMSE at 2,000
     0.01         1,998           8.393             9.030      8.393               9.083
     1.0             75           8.393             8.398      8.436               8.965
3. A model of stumps is a sum of one function per input (... 297 stumps, learning rate 0.1)
   largest gap between predict() and constant + f_distance + f_weight + f_promised on the
   fit orders: 2.1e-14 days
     highest level +24.46 days, for values in (3298.61, 3301.69]: 1 fit orders there, mean 172.1 days
4. Brakes and depth, learning rate 0.1
             100           953           8.391   +8.73 days, for values in (2915.74, inf]: ...
             3           56           8.367            9.019             8.442
5. Against scikit-learn's GradientBoostingRegressor (loss='squared_error')
   raw inputs, max_depth=1, 500 trees, random_state=0: largest difference on fit orders
   1.4e-13 days, on validation 1.4e-13 days (0 orders differ); ...
     fit      ours   2166.3 ms   scikit-learn   1140.9 ms
     predict  ours     47.0 ms   scikit-learn      8.7 ms
6. The late label (1 = late, 0 = on time) as a number, with the squared error
   chosen on validation (highest AUC): 200 stumps, AUC 0.6815, Leo's list fair 227.0 ...
   logistic regression (course model) on validation: AUC 0.6604, Leo's list 265
   stumps - logistic on validation: AUC +0.0211, 95% paired bootstrap range +0.0142 to +0.0283
     stumps (200): exam AUC 0.5373, Leo's list fair 78.0 (table order 78) of 930
     logistic regression (course model): exam AUC 0.734282, Leo's list 76
       2018-08  11.66% |  3.05% | 36.45% |   9.4 |  19.5 days
```

What to look at:

- **Part 0:** the three rounds of theory part 2, row by row, and scikit-learn's same answer.
- **Parts 1 and 2:** the error curve with rate 0.1, then the four rates side by side.
- **Part 3:** the check that the staircases add up, and the three staircases.
- **Part 4:** the leaf brake against the 172-day order, and deeper trees.
- **Part 5:** scikit-learn's predictions and its speed.
- **Part 6:** the late label: the choice on validation, the exam once, the month-by-month look.

We ran the script twice in full: every number was the same except the timings.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_tree_boosting.py
```

[`tests/test_scratch_tree_boosting.py`](../../tests/test_scratch_tree_boosting.py) compares our boosting with **scikit-learn**'s `GradientBoostingRegressor` (`loss="squared_error"`, the same learning rate, depth and number of trees) on random inputs rounded to float32 and on made-up orders shaped like the shop's: the same start value, the same question in every stump, the same predictions at every stage, the same training errors (`train_score_`), for stumps with four learning rates and for deeper trees with brakes. It also checks the ten orders by hand, that the training error never goes up, that smaller steps need more stumps, that the staircases add up to the predictions (missing values included), and the edge cases. On ours: `48 passed` in about 7 seconds.

The module is NumPy only (with our own trees). Use it like this:

```python
from scratch.tree.boosting import GradientBoostingRegressor, additive_parts

model = GradientBoostingRegressor(n_estimators=300, learning_rate=0.1).fit(X, days)
guess = model.predict(X_new)  # init_ + learning_rate x the sum of the stumps
errors = [((days_new - p) ** 2).mean() ** 0.5 for p in model.staged_predict(X_new)]
constant, parts = additive_parts(model)  # stumps only: one staircase per input
print(parts[0]([50.0, 2000.0]))  # what the distance adds at 50 km and at 2,000 km
deeper = GradientBoostingRegressor(n_estimators=60, max_depth=3, min_samples_leaf=5)
```

`GradientBoosting` underneath takes any loss object with four functions (`initial_value`, `loss`, `negative_gradient`, `update_leaves`); 'Gradient boosting for any loss' adds the log loss to the same module.

### What you built

- Boosting on stumps written by you: the loop, the prediction, the staged errors and the staircase of an input: [`gym/145-boosting-on-stumps/task.py`](../../gym/145-boosting-on-stumps/task.py)
- The finished module in the library of ideas built by hand: `SquaredError` (the loss as boosting needs it), `GradientBoosting` and `GradientBoostingRegressor` (`fit()`, `predict()`, `staged_predict()`, `raw_predict()`, `train_loss_`, any depth and the brakes of the tree, missing values), `additive_parts()` and `StepFunction` (the staircases): [`src/scratch/tree/boosting.py`](../../src/scratch/tree/boosting.py), with tests against scikit-learn in [`tests/test_scratch_tree_boosting.py`](../../tests/test_scratch_tree_boosting.py)
- A lab that writes out three rounds by hand, draws the error curve, compares four learning rates, draws the staircases, tries the leaf brake and deeper trees, checks scikit-learn and opens the exam once for the late label: [`labs/145-boosting-on-stumps/boost_stumps.py`](../../labs/145-boosting-on-stumps/boost_stumps.py), with every number in [`results.md`](../../labs/145-boosting-on-stumps/results.md)
- An answer for Tomás: "297 one-question trees, each fixing a tenth of what was left, cut the typical miss on the spring months from 9.77 days (the average) to 8.39, better than the straight line (8.48) and the best single tree (8.42). Each tree may change the estimate by a tenth of what it found; bigger steps got there faster but started to get worse sooner. The model is three staircases you can read: distance, promise and weight. The error fell far on the first 50 trees and hardly after; three inputs cannot explain a whole delivery."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **stump** is a tree with one question and two leaves; a **residual** is the true value minus the prediction so far; the **learning rate** is the factor each stump is multiplied by before it is added; the **validation months** are March to May 2018, the **exam** June to August 2018; **RMSE** is a typical error in days.

**1.** In boosting with the squared error, what is each new stump fit to?

- A. The residuals of the model so far: for every training row, the true value minus the current prediction
- B. The original target, on a random sample of the rows
- C. The rows the previous stump predicted worst, and only those
- D. The predictions of the previous stump

**Your answer:**

**2.** The ten orders start at 15 days. The first stump asks "distance ≤ 375?" and its yes leaf holds the mean residual −7.5. With learning rate 0.5, what does the order at 50 km predict after this stump?

- A. 7.5
- B. 11.25
- C. 15
- D. 22.5

**Your answer:**

**3.** On the shop, rate 1.0 reached its best validation RMSE after 75 stumps, rate 0.1 after 297, and rate 0.01 was still improving at 2,000. What does the learning rate do?

- A. It shrinks every stump before it is added, so each fixes only a part of what it found: smaller steps need more stumps, and make the curve flatter near its best
- B. It sets the depth of each tree
- C. It decides which share of the rows each stump sees
- D. It has no effect on the predictions, only on the speed

**Your answer:**

**4.** With rate 0.1, the RMSE on the fit orders fell from 9.079 (297 stumps) to 9.047 (2,000 stumps), while on validation it rose from 8.393 to 8.410. What is the right reading?

- A. More stumps are always better: the fit error is what counts
- B. The later stumps fit noise of the fit orders: a slow overfitting; the number of stumps is chosen on validation (early stopping), here 297
- C. The validation months are broken
- D. The learning rate was too small

**Your answer:**

**5.** Why can a model of stumps be drawn as one staircase per input, and what can it not learn?

- A. Because the stumps are sorted by size; it cannot learn large effects
- B. Because each stump asks about one input, so the sum splits into one function per input; it cannot learn an interaction, such as "far and heavy" adding more than far plus heavy
- C. Because the learning rate is small; it cannot learn the distance
- D. Because stumps ignore the inputs; it can only learn the mean

**Your answer:**

**6.** Our stumps and scikit-learn's agreed to 1.4e-13 days, but with depth-3 trees 4 of the 20,448 validation orders differed, by up to 3.4 days, while every fit order still agreed to 4.3e-14. What happened?

- A. scikit-learn uses a different learning rate for deeper trees
- B. Our code has a bug in the depth
- C. scikit-learn starts from the median instead of the mean
- D. A tie in a tiny node: two questions on different inputs separated exactly the same fit rows with the same gain, scikit-learn took the other one, and new orders between the two thresholds went to different sides

**Your answer:**

**7.** Why is boosting with residuals called **gradient** boosting?

- A. Because the trees are grown by gradient descent on their thresholds
- B. Because the learning rate is a gradient
- C. Because the residual y − F is the negative slope of the squared loss ½ (y − F)² with respect to the prediction: adding η × (a tree fit to it) is a step of gradient descent on the predictions
- D. Because the residuals always decrease, like a gradient

**Your answer:**

**8.** Boosting the 0/1 late label with the squared error, the chosen model gave 154 validation orders a score below 0. What does that show?

- A. A bug in the stumps
- B. That those orders are certainly on time
- C. That a squared-error score is not a probability: it can leave 0 to 1, and the squared error barely punishes a confident mistake (at most 1 per row); it is fine for ranking (AUC, Leo's list), and the log loss of 'Gradient boosting for any loss' gives probabilities
- D. That the learning rate was too large

**Your answer:**

**9.** The 200 stumps beat the logistic regression on validation (AUC 0.6815 against 0.6604, paired range +0.0142 to +0.0283), then scored 0.5373 against 0.7343 on the exam. What is the honest conclusion?

- A. Choose the number of stumps again, on the exam, until the stumps win
- B. The paired bootstrap was wrong
- C. Stumps can never rank orders
- D. Report both: the distance staircase rises with distance, and in the summer near orders were late more often than far ones, so the sum of staircases pointed the wrong way; the course's model stays, and the next pages test remedies on validation and more than one period

**Your answer:**

**10.** The distance staircase had a step of +24.46 days between 3,298.6 and 3,301.7 km. What caused it, and what limits it?

- A. A bug in `additive_parts()`; more stumps remove it
- B. The learning rate; a smaller rate removes it
- C. One fit order of 172 days, boxed in alone by stumps with no brake (the squared error pushes hard on a huge residual); a large enough `min_samples_leaf` (100 orders here) removes the step at the same validation error
- D. The float32 rounding of scikit-learn

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Boosting:** a model built as a sum of small models fit one after another, each to what the others still get wrong.
- **Stump:** a decision tree with one question and two leaves.
- **Residual:** true value minus the prediction so far.
- **Learning rate (shrinkage):** the factor each tree is multiplied by before it is added.

### Machine learning engineering

**1. Implement gradient boosting on decision stumps.**

*The start value, the loop over residuals, the stump, the shrunk update, the prediction; about thirty lines with the stump.*

**2. Why is it called gradient boosting? What do the trees fit?**

*The negative gradient of the loss; for the squared error, the residuals.*

**3. What does the learning rate do in gradient boosting, and how does it interact with the number of trees?**

*Shrinkage, more trees for smaller steps, a flatter curve, early stopping.*

**4. How do you choose the number of trees?**

*Staged predictions on validation, early stopping, never the training error.*

**5. Stumps or deeper trees in gradient boosting?**

*Interactions, the additive model, readability, what libraries default to.*

**6. What is a weak learner, and why does boosting use them?**

*A little better than the average; small trees have high bias and low variance, and boosting removes the bias step by step.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 112 | Gradient boosting on decision stumps: implement it | Theory parts 1 to 3 (the recipe, three rounds by hand, the formula and the gradient), practice step 1 (the loop you write), and the model answer of interview question 1 (the version an interviewer expects, with the stump written out) |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 145 | [Boosting on stumps](phase-13-trees-and-boosting/145-boosting-on-stumps.md) | Scratch | 7/10 | 9/10 | 2027-07-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 145 · Boosting on stumps | Boosting on stumps by hand (scratch.tree.boosting), squared error, rate 0.1: days of delivery, fit before March 2018, choose on March-May; late label once on the exam | days: validation RMSE 8.393 (297 stumps) vs tree 8.422, line 8.479, mean 9.766; late label: validation AUC 0.6815 vs logistic 0.6604, exam AUC 0.5373 vs 0.7343, Leo's list 78.0 vs 76 | same predictions as scikit-learn to 1e-13; 100 stumps ours 2,166 ms vs scikit-learn 1,141 ms (one thread) | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/145-boosting-on-stumps/boost_stumps.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 145: boosting on stumps"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Grow the tree, then stop it', theory part 4: "A tree with `max_depth=3` asks at most three questions about any order and has at most 2³ = 8 leaves." Each level can double the leaves: 2, 4, 8. A stump, `max_depth=1`, has 2.
*Why not the others:* A: 3 is the number of questions on one path, not the number of leaves. B: 4 is the most at depth 2. C: 6 is not a power of 2; a tree can stop early and have 6, but 8 is the most.

**2. C.** Taught in 'Grow the tree, then stop it', theory part 7: "A leaf can only predict a mean it has seen, so a tree never predicts beyond the range of its training values." Boosting adds many trees, but each stump on this page still moves an order by an amount learned from training rows.
*Why not the others:* A: a straight line extends its trend; a tree's leaf is a flat mean. B: depth makes the leaves smaller, not their means larger than the data. D: a tree accepts any input; a far order lands in the farthest leaf.

**3. A.** Taught in 'Grow the tree, then stop it', theory part 7: "the full tree has a leaf for almost every order (56,895 leaves for 57,005 orders) and an error of 0.222 days on them, and is far worse than the plain average on the spring (12.499 against 9.766)." On this page, many stumps reach 8.393 on the same months.
*Why not the others:* B: a training error near 0 is the alarm, not the proof. C: the same months scored the line 8.479. D: 56,895 leaves is the opposite of too little capacity.

**4. D.** Taught in 'A decision tree: the best question', theory parts 3 and 10: the gain is the impurity before minus the weighted impurity after, and for numbers the impurity is the variance. Before: mean 7, squared distances 25, 9, 9, 25, variance 68 ÷ 4 = 17. Each side: {2, 4} has mean 3 and variance 1, {10, 12} mean 11 and variance 1, so the weighted variance is ½ × 1 + ½ × 1 = 1. Gain 17 − 1 = 16. Every stump of this page picks the question with the largest such gain on the residuals.
*Why not the others:* A: 1 is the variance after the question, not the drop. B: 8 is half of the gain. C: 12 is not the result of the formula.

**5. C.** Taught in 'Gradient descent by hand', theory part 2: "The slope under your feet is the gradient ...: it points **uphill**. So the step goes the opposite way", and "where the slope is negative ..., minus a negative number moves right, downhill". On this page, minus the slope of the squared loss is the residual, so "add η × residual" is the same downhill step.
*Why not the others:* A: η is positive, but the minus is about the direction of the gradient. B: the steps shrink near the bottom because the slope shrinks, not because of the sign. D: a loss is zero or more, never negative.

**6. B.** Taught in 'Losses: how a model is punished', theory part 2: "Under the squared error, the parcel lost for a month costs as much as 100 parcels 3 days late (900 against 9). Under the absolute error ... 10 times as much." On this page, that is why one order of 172 days could put a 24-day step into a staircase.
*Why not the others:* A: squaring makes the big error count far more than its size. C: 900 is the squared error of the lost parcel itself, not a count of parcels. D: 30 ÷ 3 = 10 is the ratio of the sizes; the squares are 900 ÷ 9 = 100.

**7. A.** Taught in 'Overfitting, bias and variance', theory part 6: "high, far above the best you can hope for | about the same | small | **high bias**, underfitting | more capacity: a more flexible model, better or more inputs, a smaller price on the weights, train longer". One stump is such a model; boosting adds capacity stump by stump.
*Why not the others:* B: high variance shows a large gap between the two errors. C: agreeing errors are fine only when both are low. D: a leak gives a validation score that is too good, not one as poor as the training score.

**8. A.** Taught in 'An honest exam: validation', theory part 7: "every split on the training months put it near 0.62, and the exam gave 0.73. The summer of 2018 happened to be an easy period for this model. No cross-validation on older months can promise one number for a new period; the time folds at least showed how far a period can swing (0.536 to 0.729)." On this page the summer is special again, this time against the stumps.
*Why not the others:* B: the splits were right; the periods differ. C: a trained model does not change by itself. D: the exam labels were never used in training.

**9. B.** Taught in 'Overfitting, bias and variance', theory part 6: "**Early stopping** walks down the loss while watching the validation error and stops when it starts to rise, keeping the best weights". In boosting, the steps are the trees: the staged validation error chose 297 stumps.
*Why not the others:* A: early stopping is about training, not about collecting data. C: a fixed number chosen in advance does not watch the validation error. D: that is `min_samples_split`, a brake of a single tree.

**10. D.** Taught in 'Randomness you can repeat', theory part 6: "Our lab added the same 1,000,000 decimals of 4 bytes each (**float32**, about 7 correct digits): in their order the sum was **499,960.25**, shuffled **499,960.22**; with 8-byte numbers (**float64**) it is 499,960.2306." On this page, our stumps and scikit-learn's agree to 1e-13 because both add the same numbers in the same order; float32 inputs and the order of the columns are where two correct versions can part.
*Why not the others:* A: float32 keeps about 7 digits, not 2; the sums differed in the second decimal. B: rounding at every addition makes the order matter. C: about 16 digits is float64; nothing was lost, only rounded.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 1, step 2 and 3: every round computes the residuals, true value minus prediction so far, and fits a stump to them; the leaves hold their mean. On the ten orders, the first residuals were −12 to +9 around the start of 15.
*Why not the others:* B: a random sample of rows for each tree is the forest's idea, and 'Gradient boosting for any loss' adds it as an option. C: AdaBoost reweights hard rows; here every row is used, with its residual. D: the target is what is still wrong, not what the last stump said.

**2. B.** Theory part 2: 15 + 0.5 × (−7.5) = 15 − 3.75 = 11.25 days. The far orders moved to 15 + 0.5 × 5 = 17.5.
*Why not the others:* A: 7.5 forgets the start value and the sign. C: 15 is the start, before the stump. D: 22.5 adds the residual instead of subtracting it.

**3. A.** Theory part 5: the learning rate multiplies every stump before it is added (shrinkage). Smaller steps need more stumps (75, 297, still improving at 2,000), and a small rate keeps the validation curve flat near its best (rate 0.1 stayed within 0.017 from 200 to 2,000 stumps).
*Why not the others:* B: the depth is `max_depth`. C: a share of the rows is subsampling, a setting of 'Gradient boosting for any loss'. D: the predictions change with the rate: after 10 stumps, 9.655 at 0.01 and 8.448 at 1.0.

**4. B.** Theory part 4: the fit error keeps falling while the validation error turns up, the slow overfitting of boosting. The number of stumps is chosen where validation is best, 297 stumps, 8.393 days; watching the staged validation error and stopping there is early stopping.
*Why not the others:* A: the fit error always falls; it cannot choose. C: the same months gave the line and the tree their usual scores. D: a smaller rate would need even more stumps; it does not explain the turn.

**5. B.** Theory part 6: each stump asks about one input, so grouping the stumps by input gives F(x) = ȳ + f_distance + f_weight + f_promise, which the lab checked to 2.1e-14 days. A sum of one function per input has no term for two inputs together: no interactions. Depth-2 and depth-3 trees can learn them, and did a little better (8.380, 8.367).
*Why not the others:* A: stumps are not sorted by size, and they can learn large effects (the distance spans 11 days). C: the learning rate does not change which inputs a stump uses; the distance is the most used input. D: stumps do use the inputs: their questions are on them.

**6. D.** Theory part 7: in tiny nodes, two questions on different inputs can separate exactly the same fit rows with the same gain. scikit-learn visits the inputs in a random order and may take the other one; both models predict the same for the fit orders, but a new order between the two thresholds goes to a different side. Our tests found a node of 3 rows; with `min_samples_leaf=5` the models agree.
*Why not the others:* A: the learning rate is the same, 0.1, in both. B: with no tie, every comparison agrees to rounding, deeper trees included. C: both start from the mean, 13.626791.

**7. C.** Theory part 3: the slope of ½ (y − F)² with respect to F is −(y − F); its negative, the way downhill, is the residual. Adding η × (a tree fit to the residuals) is the step "minus η × gradient" of 'Gradient descent by hand', taken on the predictions; the tree turns it into a rule for new rows.
*Why not the others:* A: the thresholds are found by sorting and trying, not by gradient descent. B: the learning rate is the step size, not the slope. D: residuals do not always decrease row by row; "gradient" refers to the loss's slope.

**8. C.** Theory part 8: the squared error does not keep scores between 0 and 1 (the lowest was −0.0398), and it punishes a late order scored 0.1 by 0.81 at most, where the log loss gives 2.303 and more. For ranking (AUC, Leo's list) only the order of the scores matters; for a probability, use the log loss.
*Why not the others:* A: the stumps did what the squared error asks. B: a score below 0 means "less risky than most", not "certain". D: a smaller rate would not keep the sum inside 0 to 1.

**9. D.** Theory part 8: the exam is reported, not used to choose. The final model's distance staircase rises with distance (−0.060 at 50 km, +0.098 at 2,500 km); in the summer, near orders were late more often than far ones, so every summer order got a push in the wrong direction. The course's model stays; remedies are tested on validation and on more than one period.
*Why not the others:* A: choosing on the exam turns it into validation and destroys the last honest number. B: the bootstrap measured the spring correctly; the summer is another period. C: on the spring months the stumps ranked better than the logistic regression.

**10. C.** Theory part 6: one fit order at about 3,300 km took 172 days; its residual is huge, the squared error pushes hard on it, and a stump with `min_samples_leaf=1` can give it a leaf of its own. A new order at 3,300 km would get 24 extra days. A leaf brake stops this: with leaves of at least 100 orders the highest step became +8.73 days for the 100 farthest orders, at the same validation RMSE (8.391). A brake of 20 was not enough: two stumps with large leaves can still box one order in between their two cuts.
*Why not the others:* A: the staircase adds up to the model's predictions to 2.1e-14 days; the step is in the model. B: a smaller rate shrinks each step but many stumps can find the same order again. D: the step comes from our own model, which uses float64.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement gradient boosting on decision stumps.

The version an interviewer expects, NumPy only, squared error, with the stump written out (sort each column once, running sums give every threshold's left and right means). The boosting itself is the ten lines of `boost()` and `predict()`; we checked this code against scikit-learn's `GradientBoostingRegressor(max_depth=1)`: the same predictions to 5e-15 on random data, and the page's ten orders.

```python
import numpy as np


def fit_stump(X, r):
    """Best single split of residuals r: (column, threshold, left mean, right mean)."""
    best, n = (np.inf, 0, np.inf, r.mean(), r.mean()), len(r)
    for j in range(X.shape[1]):
        order = np.argsort(X[:, j])
        x, s = X[order, j], np.cumsum(r[order])
        k = np.arange(1, n)  # k rows on the left
        ok = x[1:] > x[:-1]  # cut only between different values
        left, right = s[:-1] / k, (s[-1] - s[:-1]) / (n - k)
        sse = -(k * left**2 + (n - k) * right**2)  # SSE up to a constant
        if ok.any() and sse[ok].min() < best[0]:
            i = np.flatnonzero(ok)[np.argmin(sse[ok])]
            best = (sse[i], j, (x[i] + x[i + 1]) / 2, left[i], right[i])
    return best[1:]


def boost(X, y, n_stumps=100, rate=0.1):
    init, pred, stumps = y.mean(), np.full(len(y), y.mean()), []
    for _ in range(n_stumps):
        j, t, a, b = fit_stump(X, y - pred)  # fit the residuals
        pred += rate * np.where(X[:, j] <= t, a, b)  # shrunk step
        stumps.append((j, t, a, b))
    return init, stumps


def predict(X, init, stumps, rate=0.1):
    return init + rate * sum(np.where(X[:, j] <= t, a, b) for j, t, a, b in stumps)
```

- **Talk through it:** F₀ = mean (the constant that minimizes squared error); each round computes **pseudo-residuals** r = y − F (the negative gradient of ½(y − F)²), fits a **stump** by minimizing the sum of squared errors over all thresholds (sorting once per column, prefix sums: O(p · n log n) per stump), and updates F ← F + η·h. Prediction is the same sum.
- **Why SSE = −(k·left² + (n−k)·right²) + constant:** the total sum of squares is fixed; minimizing the within-leaf SSE is maximizing the between-leaf part, k·mean_left² + (n − k)·mean_right².
- **Settings and pitfalls:** η ≈ 0.1 and the number of stumps chosen by **early stopping** on validation (ours: 297 stumps, RMSE 8.393 days); remember the init in predict; a `min_samples_leaf` brake against outliers (one 172-day order made a 24-day step); stumps = no interactions.
- **Checked:** the same recipe in `scratch.tree.boosting` matches scikit-learn's `GradientBoostingRegressor(max_depth=1, loss="squared_error")` to 1e-13.

#### 2. Why is it called gradient boosting? What do the trees fit?

- **Functional gradient descent:** treat the vector of predictions on the training rows as the parameter; the loss L(y, F) has gradient g_i = ∂L/∂F(x_i). Each round fits a regression tree to the **negative gradient** (the **pseudo-residuals**) and takes a step F ← F + η·h.
- **Squared error:** L = ½(y − F)², so −g = y − F: the ordinary residuals. **Absolute error:** −g = sign(y − F). **Log loss:** −g = y − p (the label minus the predicted probability).
- **Why a tree:** the gradient is known only at the training rows; the tree generalizes the step to new rows and groups rows that should move together (one value per leaf).
- **Leaf values:** for squared error the leaf mean is already the optimal step; for other losses the leaves are re-optimized (a line search per leaf, or a Newton step with the second derivative, as XGBoost does). Friedman, *Greedy Function Approximation: A Gradient Boosting Machine*, Annals of Statistics, 2001.

#### 3. What does the learning rate do in gradient boosting, and how does it interact with the number of trees?

- **Shrinkage:** F_m = F_{m−1} + η·h_m, 0 < η ≤ 1. It scales the step length; each tree fixes only a fraction of what it found.
- **Trade-off:** smaller η needs proportionally more trees for the same training error (ours: η = 1.0 best at 75 stumps, 0.1 at 297, 0.01 still improving at 2,000); training and prediction time grow with the trees.
- **Effect on generalization:** small η usually gives equal or better test error and a flatter validation curve near the optimum (less sensitive to the exact number of trees); ours: best RMSE 8.390 to 8.393 for all four rates, but η = 1.0 rose to 8.436 after its best while η = 0.1 stayed within 0.017.
- **Practice:** fix η at 0.05–0.1 (scikit-learn's guide: `learning_rate <= 0.1`), then choose the number of trees by early stopping on validation; lower η at the end if time allows.

#### 4. How do you choose the number of trees?

- **Validation curve:** compute **staged predictions** (`staged_predict`) on a validation set and take the stage with the best validation score; one fit gives the whole curve.
- **Early stopping:** stop when the validation score has not improved for a number of rounds (scikit-learn's `n_iter_no_change` with `validation_fraction`; LightGBM and XGBoost `early_stopping_rounds`); keep the best iteration.
- **Never the training loss:** it keeps falling (ours: 9.079 → 9.047 from 297 to 2,000 stumps while validation rose 8.393 → 8.410); with data in time, validate on a later period.
- **It depends on η and depth:** retune when either changes (depth 3 needed 56 trees, stumps 297).

#### 5. Stumps or deeper trees in gradient boosting?

- **Stumps** give an **additive model**, F(x) = c + Σ_j f_j(x_j): no interactions, each f_j a step function you can plot (our distance, promise and weight staircases). Most interpretable, need more rounds.
- **Depth h** captures interactions of order up to h (scikit-learn's guide); depth 4–8 or `num_leaves` 31 is common in LightGBM. Ours: depth 3 reached 8.367 against 8.393 for stumps, with 56 trees instead of 297.
- **Bias and variance:** deeper trees have lower bias per tree, more variance; boosting fights bias, so shallow trees with many rounds are the usual choice. ESL chapter 10 suggests trees of about 4 to 8 leaves.
- **Choose on validation**, together with the number of trees and the learning rate; if interpretability matters (credit, pricing), stumps or depth 2 plus monotonic constraints.

#### 6. What is a weak learner, and why does boosting use them?

- **Definition:** a model whose accuracy is only slightly better than chance or than the constant prediction; the theory question (Kearns and Valiant) was whether weak learners can be combined into a strong one, answered yes by Schapire (1990) and AdaBoost (Freund and Schapire).
- **Why weak:** each tree should fix a little of the remaining error, not memorize it; small trees have **high bias, low variance**, and the sequential sum removes the bias step by step while shrinkage keeps the variance in check.
- **Contrast with bagging:** a random forest averages strong, deep, low-bias trees to cut variance; boosting adds weak, shallow trees to cut bias ('A forest of random trees', and the full comparison in 'Gradient boosting for any loss').
- **Ours:** one stump cut the validation RMSE from 9.766 to 9.670; 297 of them, to 8.393.

### Answers: practice

The four gaps of `gym/145-boosting-on-stumps/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `Boosted.fit()`, replace the line `stump = RegressionTree(max_depth=1).fit(X, 0.0 * prediction)` with:

```python
residuals = y - prediction
stump = RegressionTree(max_depth=1).fit(X, residuals)
prediction = prediction + self.learning_rate * stump.predict(X)
```

The residuals of the ten orders in the first round are −12, −9, ..., 9; the stump's leaves hold their means, −7.5 and +5; the near orders move to 15 + 0.5 × (−7.5) = 11.25.

**Gap 2**, in `Boosted.predict()`, replace `return np.full(len(X), self.init)` with:

```python
total = sum(stump.predict(X) for stump in self.stumps)
return self.init + self.learning_rate * total
```

The mean plus the learning rate times the sum of the stumps: for 50 km, 15 + 0.5 × (−7.5 − 3.5 − 5.0) = 7.0.

**Gap 3**, in `staged_rmse()`, before `return errors`:

```python
for stump in model.stumps:
    prediction = prediction + model.learning_rate * stump.predict(X)
    errors.append(float(np.sqrt(np.mean((y - prediction) ** 2))))
```

The same running sum as `fit()`, so one pass over the stumps gives every stage: 6.943, 4.481, 3.300, 2.490 on the ten orders.

**Gap 4**, in `input_function()`, inside the loop after the `continue`:

```python
_, threshold, left, right = parts
total += model.learning_rate * np.where(x <= threshold, left, right)
```

Only the stumps about this column reach these lines. At 50 km: 0.5 × (−7.5) + 0.5 × (−3.5) + 0.5 × (−5.0) = −8.0, and 15 − 8.0 = 7.0, the prediction.

---

<!-- nav:start -->
**Previous:** [144 · A forest of random trees](144-a-forest-of-random-trees.md) · **Next:** [146 · Gradient boosting for any loss](146-gradient-boosting-for-any-loss.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 18 iterations)
<!-- nav:end -->
