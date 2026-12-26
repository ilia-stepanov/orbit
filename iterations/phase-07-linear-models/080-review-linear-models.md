# 080 · Review: linear models

`ML` · `Review` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all eleven pages; sit a **rapid round** of fifteen short questions on linear models in ten minutes, out loud, the kind an interviewer fires to check the basics, and score yourself against model answers; then answer the practical question of the phase, "when would you choose a linear model over something more powerful?", with Orbit's own numbers, for an engineer and for a decision-maker; and leave with one table of everything the phase measured.

**You will learn:** how the eleven pages are one model with five choices (the score, the link, the loss, the price on the weights, the solver), and why every gradient of the phase has the same shape; one checklist to run before you call a linear model done; what a linear model gives that a bigger model does not (a reason you can read, speed, steady answers from little data, a baseline, probabilities that are right on average, a model a regulator can check) and where it stops (bends, combinations of inputs, words and photos, and a world that changes); what boosted trees will change in the phase 'Trees, forests and boosting', and how to decide fairly between two models; what a rapid round is, how to answer one question in four short beats, and how to score yourself.

**Words you need first:**

- **Linear regression:** a prediction made of each input times a number called its **weight**, added up, plus a starting number called the **bias**: days = 9.08 + 0.00666 × km + 0.139 × kg ('Linear regression in one formula').
- **Logistic regression:** the same sum, called a **score**, squeezed into a probability between 0 and 1 by the **sigmoid**; it answers yes or no, such as "will this order be late?" ('Logistic regression by hand').
- **Loss:** one number that says how bad the predictions are, which training makes as small as possible: the mean squared error (MSE), the mean absolute error (MAE), the log loss ('Losses: how a model is punished').
- **Regularization:** a price added to the loss for large weights, L2 (the sum of the squared weights) or L1 (the sum of their sizes) ('Regularization: L1 and L2').
- **Baseline:** the simplest sensible prediction, which a model must beat, such as always predicting the average ('The first prediction').
- **Mock round:** a practice interview, timed like a real one; your earlier rounds were in 'Review: SQL basics', 'Review: the SQL round' and 'Review: numbers and gradients'.

> **From Noor, chief executive:** A vendor visited me yesterday. He called our delivery estimate and our list of risky orders "just straight lines" and offered us a big AI model instead, for a yearly fee. Before I answer him, I want to understand in plain words what our straight lines give us that a bigger model would not, when they are all we need, and what would have to be true for the bigger model to be worth its price. Kenji also asks every machine learning candidate ten minutes of quick questions on these models: sit them yourself first, so we know the bar is fair.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 35 minutes instead of 30: the rapid round teaches something only at the pace of a real interview.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, one model with five choices, a checklist, when a line is enough and when it is not, how to answer a rapid round | 5 min |
| [Practice](#practice) | The rapid round: fifteen questions in ten minutes, out loud; score it; write the practical answer | 15 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "when would you choose a linear model?" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the eleventh page, 'Drill: logistic regression from a blank file', returns in the rapid round and the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 080` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: a **weight** is the number an input is multiplied by; X is the table of inputs, one row per order, with a column of ones in front for the bias; Xᵀ is that table with rows and columns swapped; a **residual** is the truth minus the prediction; a **probability** is a number from 0 to 1 that says how likely something is.

**1.** *(review: 'Linear regression in one formula')* Orbit will one day have 500 million orders, too many to fit in memory, and wants a line with 5 inputs. Can it still use the normal equation (Xᵀ X) w = Xᵀ y, the formula that finds the best weights in one go?

- A. Yes: Xᵀ X and Xᵀ y are sums over the rows, so they can be added up one chunk of rows at a time while only a 6 × 6 table and 6 numbers stay in memory; then one small solve
- B. No: the normal equation needs all 500 million rows in memory at the same moment
- C. No: solving it costs n³ multiplications for n rows, about 10²⁶ here
- D. Only by computing the inverse of X itself, which needs no Xᵀ X

**Your answer:**

**2.** *(review: 'Linear regression by gradient descent')* **Min-max scaling** maps each column to the range 0 to 1 with (value − smallest) ÷ (largest − smallest). The heaviest parcel of the shop weighs 184.4 kg; most weigh a few kg. What happens to the weight column?

- A. Nothing different: min-max scaling and standardization give the same numbers
- B. The 184.4 kg parcel becomes 0 and the light parcels become 1
- C. Almost every parcel lands close to 0: if the lightest weighs about 0 kg, a 2 kg parcel becomes 2 ÷ 184.4 ≈ 0.011, so one extreme value squeezes all the others; standardization, (value − average) ÷ spread, is the usual default
- D. The column gets an average of exactly 0 and a spread of exactly 1

**Your answer:**

**3.** *(review: 'What a straight line assumes')* A straight line assumes four things about its errors (linearity, independent errors, normality, equal variance: "LINE"). Which one, when broken, makes the **predictions themselves** wrong in a pattern, and not only the "plus or minus" around them?

- A. Normality: errors that are not bell-shaped move the line
- B. Independent errors: neighbouring errors that are alike bend the line
- C. Equal variance: errors that grow with x tilt the line
- D. Linearity: the errors must average 0 for every value of the inputs; the other three harm how sure you can be (standard errors, bands), not where the line lies on average

**Your answer:**

**4.** *(review: 'Losses: how a model is punished')* The quantile loss costs τ × e for a parcel slower than predicted (e is the residual) and (1 − τ) × |e| for a faster one. Which line does it give with τ = 0.5?

- A. The MAE line, which predicts the median: both sides cost 0.5 × |e|, half the absolute loss, so the same line is best
- B. The MSE line, which predicts the mean
- C. A line with half the slope of the P90 line
- D. No line: with τ = 0.5 the loss is flat and every line is equally good

**Your answer:**

**5.** *(review: 'Logistic regression by hand')* On some data, late orders are both the very near and the very far ones; the orders in the middle are on time. A logistic regression gets the distance in km as its only input. What can it do?

- A. It draws a circle around the middle orders by itself, if trained long enough
- B. With one input its decision boundary is a single cut point, so it can call only one end "late"; it can fence off both ends only if it gets a new column, such as km², or one column per band of distance
- C. It stops with an error, because the two classes cannot be separated
- D. Nothing is needed: the sigmoid is curved, so the boundary bends with it

**Your answer:**

**6.** *(review: 'What the weights mean')* In original units the late-delivery model's bias is −1.7721, and σ(−1.7721) = 0.1453 (σ is the sigmoid, which turns a score into a probability). Someone says: "the base risk of an order is 14.5%". What is wrong?

- A. Nothing: the bias is the average risk of the training orders
- B. The bias must be read as an odds ratio, e^(−1.7721) = 0.17, so the base risk is 17%
- C. The bias is in days, not in risk
- D. It is the risk of an order of 0 km, 0 kg and 0 promised days, an order that cannot exist (the shortest promise was 8 days); on standardized inputs the bias, −2.5965, is the log-odds of the average order, a risk of 6.94%

**Your answer:**

**7.** *(review: 'Regularization: L1 and L2')* In gradient descent on the ridge loss, MSE + λ × Σ w² (λ, lambda, is the strength of the price; η, eta, the learning rate), what does the price part of one step do to each weight, and what is it called in neural networks?

- A. It sets every weight smaller than λ to exactly 0; this is called pruning
- B. It subtracts η × λ from every positive weight and adds it to every negative one; this is called the soft threshold
- C. It multiplies every weight by (1 − 2ηλ) before the data's part of the step, pulling each towards 0 by a share of its own size; this is called weight decay
- D. It adds n × λ to the bias; this is called smoothing

**Your answer:**

**8.** *(review: 'Likelihood and priors')* The lasso is the MAP (the peak of the belief after the data) under a Laplace prior, and it has exact zeros. Is a fully Bayesian lasso, which keeps the whole belief after the data and reports its **mean**, sparse too (does it have exact zeros)?

- A. Yes: the zeros come from the Laplace prior, so every summary of the belief has them
- B. No: the exact zeros belong to the peak; the mean averages over every weight the belief still allows, and it is never exactly 0
- C. Yes, but only when there are more rows than columns
- D. No: a Laplace prior gives the ridge price, which never sets a weight to zero

**Your answer:**

**9.** *(review: 'Many classes: softmax')* A table holds two rows of scores, (1000, 1001) and (0, 1). To make softmax safe, a candidate subtracts the largest score of the **whole table**, 1001, from every number. What happens to the second row?

- A. Its scores become (−1001, −1000); e to the power of each is below float64's smallest number (it underflows to 0 below −744.44), so the row is 0 ÷ 0, "not a number"; each row needs its own maximum, `z.max(axis=1, keepdims=True)`
- B. Nothing: subtracting the same number from every score never changes softmax
- C. The second row gets the probabilities (1, 0)
- D. The first row breaks and the second is fine

**Your answer:**

**10.** *(review: 'Drill: two pointers on text')* A variant of the drill: is `abc` hidden, in order, inside `ahbgdc` (each letter of the short text appears in the long one, in the same order, with anything in between)? How does the standard walk work?

- A. Two pointers from both ends of the long text, moving inwards
- B. Sort both texts and compare them
- C. Try every way of deleting letters from the long text: 2ⁿ ways
- D. Two pointers side by side: the one in the long text moves every step, the one in the short text only when the two letters match; True if the short pointer reaches its end; O(n) time and O(1) extra space

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 shows that the eleven pages built one model with five choices. Part 3 is one checklist for any linear model. Parts 4 and 5 answer the practical question of the phase: when a linear model is all you need, and when it is not. Part 6 is how to answer a rapid round. Every word is explained the first time it appears.

### 1. The phase in one table

Eleven pages, one family of models. What each one taught, and the numbers that prove it, all measured on this server and quoted from the pages. Words in the table, each taught on its page: **RMSE** (root mean squared error) is the typical size of an error, in days; the **condition number** says how much a tiny change in the data can be blown up in the weights; to **standardize** a column is to subtract its training average and divide by its training spread; a **residual** is truth minus prediction; **VIF** (variance inflation factor) says how much the other inputs repeat one input; an **odds ratio** is how many times the odds (cases for ÷ cases against) are multiplied when an input grows; **MLE** and **MAP** are the two ways of choosing weights, by the data alone or with a belief held beforehand; **float32** and **float64** are decimal numbers of 4 and 8 bytes.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Linear regression in one formula' | A prediction is the bias plus each input times its weight; the best weights solve (Xᵀ X) w = Xᵀ y; solve it, never invert; near-copies of a column make the weights explode | days = 9.0849 + 0.006664 × km + 0.13914 × kg, fitted on 77,453 orders in 1.04 ms; test RMSE 6.98 days against 7.58 for the training average; 6.43 with the promised days; with a noisy copy of km in miles, the km weight 39 times too large and signs that flip with the seed, test RMSE unchanged; cond(Xᵀ X) 1.68 million, 559 million with the copy |
| 'Linear regression by gradient descent' | The gradient (2 ÷ n) Xᵀ (X w − y); raw columns make a stretched bowl; standardize with the training numbers; the largest learning rate is 1 ÷ the steepest steepness | raw km and kg: steepest ÷ flattest 1.68 million, and after 10,000 steps an MSE of 120.69, worse than the average's 100.25; standardized: ratio 1.0175, 4 steps at η = 0.5, the formula's weights to 2.5e-8; the gradient in one line about 730 times faster than a loop |
| 'What a straight line assumes' | Residual = truth − prediction; four assumptions (LINE) and no multicollinearity; only linearity is about the predictions | ∩ by distance (√km: test RMSE 6.90); a funnel, spread 5.54 → 12.78 days; test months 4 to 5 days faster than predicted, daily residuals alike (lag-1 correlation 0.83); learning on the last month only: 6.02; skewness 4.37; VIF 1.40 with the promise |
| 'Losses: how a model is punished' | The loss chooses what you predict: MSE the mean, MAE the median, Huber between, the quantile loss a percentile | ten fees: mean 15.658, median 13.08, one wrong fee moves the mean to 32.416; 5 wild points of 105 doubled the MSE slope; P90 line covers 90.0% of the training orders and 98.1% of the newer test orders |
| 'Logistic regression by hand' | Score → sigmoid → probability; log loss; gradient Xᵀ (p − y) ÷ n; a safe sigmoid and a clipped loss | the same weights as scikit-learn with alpha=0 within 3.1e-5; log loss 0.259476 on training, 0.168915 on the exam; 76 of 672 late orders among the riskiest 5% (930 calls); 345 ms against scikit-learn's 32 ms; on separable orders a weight of 33.17 after 10,000 steps, still growing |
| 'What the weights mean' | A weight is a change in log-odds with the other inputs held fixed; e^weight is an odds ratio; the model uses an input, which does not prove it causes the outcome | × 1.0882 per 100 km (95% range 1.0830 to 1.0935), × 0.6798 per promised week; a risk of 2% becomes 2.17%, one of 50% becomes 52.11%; a week longer promise: really 3.47% late, the weight says 5.27%; × 1.632 per 100 km over the first 300 km, × 1.070 after |
| 'Regularization: L1 and L2' | loss = MSE + λ × price; L2 shrinks and shares, L1 sets weak weights to exactly 0; standardize first; choose λ by time | lasso λ = 0.3: 6 of 9 weights exactly 0, test RMSE 6.4094 against 6.4264 for the plain line; ridge gives km and miles 1.377 each, the plain line +107.8 and −105.0; from 30 orders: plain 8.718, worse than the average's 8.334, lasso 7.680 |
| 'Likelihood and priors' | MLE makes the data most probable; MAP adds a prior; least squares is the MLE for bell-shaped noise; ridge is MAP with a bell-shaped prior, the lasso with a Laplace prior | three heads: MLE 1.0, MAP 0.636 with Beta(5, 5); 1,696 sellers tie at "never late" by MLE; λ = σ² ÷ (n τ²) = 0.001044 gave the ridge weights to 1.5e-9 |
| 'Many classes: softmax' | One score per class; softmax with the max trick; cross-entropy = log-sum-exp − the right class's score; gradient Xᵀ (P − Y) ÷ n | naive softmax "not a number" for scores of 1,000 in float64 and of 100 in float32; 29.76% of new products in the right category against 14.54% for the most common one; the same answer as scikit-learn for all 3,783 test products |
| 'Drill: two pointers on text' | Walk a text from both ends; one allowed deletion needs one branch; read a number digit by digit | a million characters: 148 bytes for two pointers against 25.7 MB for a cleaned copy; an early exit in 0.001 ms against 63 ms; the greedy check 260 times faster than brute force at 16,000 characters |
| 'Drill: logistic regression from a blank file' | A walking skeleton first; five formulas; five classic bugs; seven tests | the sign bug: the loss climbs from 0.693 to 30.396 without an error; labels of shape (n, 1): a silent (n, n) table, 48.5 GB at 77,867 rows; the vectorized gradient 170 times faster than a loop |

### 2. One model, five choices

Every model of the phase was the same machine with different parts plugged in, like one bicycle frame that takes different wheels, gears and brakes. Seeing the frame is what lets you answer a question you have never heard.

| Choice | What it decides | The options of this phase |
|---|---|---|
| **The score** | What the model adds up | z = b + w₁ × x₁ + w₂ × x₂ + …, a sum of inputs times weights; the inputs may be transformed (√km, one column per band of distance, km²) and it is still linear in the weights |
| **The link** | What turns the score into the answer | nothing (the score is the number of days); the sigmoid (a probability of yes); softmax (one probability per class) |
| **The loss** | What a mistake costs, and so what is predicted | MSE (the mean), MAE (the median), Huber (between), the quantile loss (a percentile such as the P90), the log loss and the cross-entropy (probabilities) |
| **The price** | How much large weights cost | none; L2 (ridge); L1 (lasso); both (elastic net); seen as a belief, a bell-shaped prior or a Laplace prior |
| **The solver** | How the weights are found | the closed form (the normal equation, or `lstsq` on X itself); gradient descent; coordinate descent with the soft threshold (for L1); a library solver such as lbfgs |

**The gradient always has the same shape.** For every model of the phase, the slope of the loss along the weights is

> gradient = Xᵀ (prediction − truth) ÷ n

Read it as "the gradient is X transposed, times the errors (prediction minus truth, one per row), divided by the number of rows". Xᵀ times the errors is one dot product of the errors with each column (multiply number by number, add up): how much each column still "explains" the errors. For the MSE there is a factor 2 in front, (2 ÷ n) Xᵀ (X w − y). For the log loss the prediction is the probability p, and for the cross-entropy it is the table of probabilities P, with Y the table of one-hot rows (a 1 at the right class, 0 elsewhere). The slope of the sigmoid, p (1 − p), and the slope of softmax cancel against the slope of the logarithm, which leaves the plain "probability minus truth". **Worked example**, the four made-up orders of 'Logistic regression by hand' (distances 0.5, 1, 1.5, 2 thousand km; late = 0, 1, 0, 1), at weights 0: every p is 0.5, the errors are 0.5, −0.5, 0.5, −0.5; dotted with the column of ones they give 0, with the distances 0.25 − 0.5 + 0.75 − 1 = −0.5; divided by 4: **(0, −0.125)**. The same line of NumPy, `X.T @ (pred - y) / n`, serves all of them; only the prediction changes. What does change from model to model is the safe learning rate: 1 ÷ the steepest steepness for the MSE, up to 8 ÷ steepest at the start for the log loss, 4 ÷ steepest everywhere for the cross-entropy.

**The price is a belief.** 'Likelihood and priors' showed that training by the loss alone is maximum likelihood (MLE: the weights under which the data are most probable), and that adding an L2 price is the same as adding a belief that "every weight is probably near 0" (MAP). That is why scikit-learn's `LogisticRegression()` at its default `alpha=1.0` holds a belief, a bell curve of spread 1 around 0 for every weight; and why separable data, where the plain loss has no bottom (the weight grew past 33 and kept growing), get a finite best weight as soon as there is a price (0.907 with l2 = 0.1): a belief makes an endless weight endlessly unlikely.

**The numbers need care in three places, and they are one idea.** e to the power of a large score overflows (float64 above 709.78, float32 above 88.72). The safe sigmoid computes only e^(−|z|), the safe softmax subtracts each row's largest score, and log-sum-exp does the same inside a logarithm: each shifts the scores so that no e^ is above 1, without changing the answer. The safe sigmoid is the max trick for the two scores 0 and z. And a loss computed straight from the scores, log-sum-exp minus the right class's score, needs no clip at all.

### 3. One checklist before you call a linear model done

Run it on any linear model, at work or in an interview. Each point comes from a page of the phase, with the number that shows why it matters.

1. **A baseline next to every score**, on the same exam: 6.98 days against 7.58 for always the training average; 29.76% against 14.54% for always the most common category; 76 late orders in the top 5% against about 33.6 at random. A score with no baseline says nothing.
2. **Inputs standardized with the training numbers only**, for gradient descent and for any price on the weights (raw km and kg: 10,000 steps and still worse than the average).
3. **Read the residuals in bins** (by input, by prediction, by month), not only their average, which is always 0 on the training rows: the ∩ by distance, the funnel, the drift by month.
4. **Check the weights before reading them**: the condition number and the VIF (a copy of km made the weights 39 times too large while the RMSE did not move); read odds ratios "with the other inputs held fixed", per sensible change (100 km, a week), and never as causes.
5. **Choose every setting (λ, the training window, the threshold) on a validation part inside the training period, by time,** then open the test once. The window "last month only" was chosen on May 2018 and gave 6.02 on the test.
6. **Test a hand-written model** the ways of 'Drill: logistic regression from a blank file': a gradient check against nudging; a tiny case by hand (the three orders, whose best line is 6 + 2.5 × x; the four orders, whose first gradient is (0, −0.125)); a reference (the closed form, scikit-learn) to about 1e-8; facts the answer must obey (the training residuals of a least-squares line add up to 0 and stand at a right angle to every column; the average probability of a logistic regression equals the share of 1s); separable data and one class; and the reason the walk stopped, "converged" and not "max_steps". "The loss went down at every step" proves nothing: on raw columns it went down at every step and ended worse than the average.
7. **Set scikit-learn's hidden prices by hand** when you compare with it, and check the names with `help()` in the installed version (1.10): `LogisticRegression(alpha=0)` for the plain model (its default `alpha=1.0` is an L2 price; `C` is deprecated and `penalty` is gone); `QuantileRegressor(alpha=0)` (its default is an L1 price of 1.0) with `solver="highs-ipm"` (about 11 s instead of about 175 s for the P90 line); `HuberRegressor(alpha=0)`; `SGDRegressor(penalty=None)`; and for our prices, `Ridge(alpha=n × λ)` and `Lasso(alpha=λ ÷ 2)`.
8. **Say how fresh the data must be.** No formula learns that the world got faster; the newest month did.

### 4. When a linear model is all you need

The plan's question for this page is "when would you choose a linear model over something more powerful?". A "more powerful" model here means one that can learn shapes a straight line cannot: **boosted trees** (many small trees of yes-or-no questions, each one correcting the errors of those before it, the subject of 'Trees, forests and boosting') or a **neural network** (layers of many small linear models with bends between them, in later phases). The honest answer starts with what the straight line gives, and each gift has an Orbit number:

| What a linear model gives | Why it matters | Orbit's number |
|---|---|---|
| **A reason you can read** (interpretability: how easily a person can see why a model gave its answer) | A support agent, a seller or a regulator can be told why | "each extra 100 km multiplies the odds of a late delivery by 1.088 (1.083 to 1.094), with weight and promise unchanged"; "6.66 days per 1,000 km" |
| **Speed and low cost** | Training and answering are almost free; retraining every day is easy | 77,453 orders fitted in 1.04 ms; 10 million rows in 0.49 s; the late model in 32 ms with scikit-learn |
| **Steady answers from little data** | Few numbers to learn means less luck learned; a price makes it steadier still | from 30 orders: the plain line 8.718, the average 8.334, the lasso 7.680 |
| **A baseline model** (the first real model, against which every bigger model is measured) | Without it, nobody can say whether the bigger model is worth its price | 6.98 days; 76 late orders in the top 5%; 29.76% of categories |
| **Probabilities that are right on average** (on the data it learned from) | The log loss rewards honest probabilities, and at its bottom the average probability equals the share of 1s | an average probability of 0.0753 for a late share of 7.53% on the training orders |
| **A model a regulator can check** | Some decisions must be explained to the person affected | in 'A model that must explain itself', Orbit Pay must tell a seller why a loan was refused |
| **Predictable behaviour**, and other questions from the same frame | One weight per input, no surprises between known points; a percentile with the quantile loss | the P90 line covers 90.0% of the orders it learned from; a range per parcel instead of one "plus or minus" |

**Simple model first.** The habit behind all of this has a name, **simple model first**: build the simplest model that could work, measure it, and add complexity only when a measurement says it pays. Google's *Rules of Machine Learning* puts it as Rule #4: "Keep the first model simple and get the infrastructure right." The ladder of this course is the same: a constant baseline, then a linear model, then a bigger model, each one judged against the one below it on the same exam.

**So, a linear model is all you need when** the effects are roughly straight (or can be made straight with a feature, as √km was), the inputs are a few numbers in a table, the data are small or noisy, someone must understand or check each answer, the answers must be fast and cheap, or the job is to give a first honest number. At Orbit that describes the delivery estimate and the morning list today.

### 5. When it is not enough, what trees will change, and how to decide

**Where a straight line stops**, each with what the phase saw:

- **Bends.** A weight is one number for the whole range of its input. Distance acts steeply over the first few hundred km and flatly after: the delivery residuals form a ∩, and the late odds rise × 1.632 per 100 km over the first 300 km, × 1.070 after. A straight weight (× 1.088) averages the two and is true nowhere. You can add a feature by hand (√km: 6.98 → 6.90), but you must know which one.
- **Combinations.** A straight line adds effects: distance adds the same log-odds whatever the promise. If the distance mattered more when the promise is short, the line would know it only from a new column you make by hand, such as km × days (a product of two inputs, called an **interaction**).
- **Words and photos.** The category of a product lives in its title and its photo; seven numbers about its size gave 29.76%. Reading text and images needs other models, in later phases.
- **A world that changes.** No model fixes this by being bigger: learning on the last month brought the test RMSE from 6.98 to 6.02, the biggest gain of the phase. Fresh data and retraining are the subject of 'When to train again'.

**What boosted trees will change.** A tree asks questions such as "is the distance above 300 km?", so it finds a bend by itself, at the place the data say; a chain of questions ("above 300 km, and a promise below 15 days?") finds combinations by itself; and a question about a threshold does not care about the unit or the scale of a column, so standardizing is not needed. The price: hundreds of trees instead of one weight per input, so no single sentence such as "× 1.088 per 100 km" (reading them needs the tools of 'Which features matter'); more settings to tune; and probabilities whose honesty must be checked ('Is 70% really 70%? Calibration'). On tables of data such as Orbit's orders, boosted trees are usually the strongest models, which is why the phase 'Trees, forests and boosting' builds them and, in 'A stronger model takes over', lets them replace the late-delivery model only if they win on the same exam.

**How to decide between the line and the bigger model, fairly** (Noor's vendor):

1. **The same exam**: the same orders, split by time, never seen in training; the same score (RMSE in days, late orders caught in the top 5%, log loss).
2. **Both against the baseline**, so that the gains are on one scale.
3. **An honest range around the difference** ('Is the difference real?'): a gain smaller than the wobble from sample to sample is no gain.
4. **Where it wins**: in bins, as in part 3. A bigger model that wins only where the line had a ∩ tells you which feature the line was missing.
5. **What it costs**: the fee, the time to train and to answer, the work to explain and check it, and what it does to the people who use it (a support agent can repeat "far orders are riskier"; nobody can repeat four hundred trees).
6. **A gain far too good to be true** usually means a column that holds the answer, such as the delivery date itself (that trap has its own page, 'Leakage: when the answer hides in the data').

Keep the bigger model only if the measured gain is worth its price. Keep the line in any case, as the baseline and as the fallback (the model that answers when the bigger one fails).

### 6. The rapid round, and how to answer it

Many first interviews for machine learning jobs contain a **rapid round**: ten to fifteen short questions on the basics in about ten minutes, to check breadth before the interviewer goes deep on one topic. Each question gets about 40 seconds. Long lectures lose points: the interviewer wanted to hear that you know, and then move on.

**One answer in four beats**, each one sentence:

1. **The answer.** "L1 sets weak weights to exactly zero; L2 shrinks them all and never to zero."
2. **Why.** "The L1 price pushes with the same force whatever the size of the weight, so a weak weight goes all the way to zero."
3. **One number or formula.** "On our delivery data the lasso switched off 6 of 9 columns at the same accuracy, 6.41 days."
4. **One trap or limit.** "Between two copies of a column it keeps one at random; ridge shares the credit."

Then stop. If the interviewer wants more, they ask. If you do not know, say so in one sentence and say how you would find out ("I would check it on three rows by hand"): that can still earn a point, silence never does.

**Scoring yourself.** Each model answer in *Answers: practice* lists what you must say. **2 points** if you said every must-say point with a correct number or formula in about 40 seconds; **1 point** if the core was right but a point was missing, a number was wrong, or you took far longer; **0 points** if it was wrong, blank, or lost in a long speech. Out of 30 for fifteen questions. **24 or more**: ready for this part of a first round. **16 to 23**: reread the pages of the questions that scored 0 or 1, and redo those questions the next day. **Below 16**: reread the phase table of part 1 and redo the whole round in three days. Spacing the repeats (one day, three days, a week) is what makes the answers stay.

### Key terms

| Term | Meaning |
|---|---|
| **Simple model first** | The habit of building the simplest model that could work, measuring it, and adding complexity only when a measurement says it pays |
| **Interpretability** | How easily a person can see why a model gave its answer; a linear model's weights read as sentences such as "× 1.088 odds per 100 km" |
| **Baseline model** | The first real model, often a linear one, against which every bigger model is measured on the same exam |
| **Rapid round** | A part of an interview with ten to fifteen short questions on the basics in about ten minutes, about 40 seconds each |
| **Interaction** | A combination of two inputs whose joint effect is not the sum of their effects; a straight line learns it only from a column you make, such as km × days |
| **Boosted trees** | Many small trees of yes-or-no questions, each one correcting the errors of those before it; they find bends and combinations by themselves |
| **Fallback model** | The simple model that keeps answering when a bigger one fails or must be switched off |

### Common mistakes

- Calling a linear model "too simple" before measuring anything: it is the baseline the bigger model must beat on the same exam (6.98 days, 76 late orders in the top 5%).
- Reporting a model's score without the baseline next to it: 29.76% sounds weak until you see 14.54%.
- Thinking a bigger model fixes a changing world: the biggest gain of the phase, 6.98 → 6.02, came from fresher data, not from a better formula.
- Reading a weight as a cause: the promise's weight said 5.27% late for a week longer promise; the real count was 3.47%.
- Reading the weights of a regularized or collinear model as facts: the lasso kept km and dropped its copy in miles only because of 0.05 miles of noise.
- Comparing with scikit-learn at its defaults: `LogisticRegression()` and `QuantileRegressor()` add prices you did not ask for.
- Believing a bigger model's win without the same exam, an honest range and a look for leakage.
- In the rapid round: lecturing for two minutes on one question, or going silent instead of saying how you would find out.
- Throwing the linear model away once a bigger one wins: keep it as the baseline and the fallback.

### Read more

- Google, [*Rules of Machine Learning: Best Practices for ML Engineering*](https://developers.google.com/machine-learning/guides/rules-of-ml) by Martin Zinkevich: Rule #1 ("Don't be afraid to launch a product without machine learning") and Rule #4 ("Keep the first model simple and get the infrastructure right").
- Christoph Molnar, *Interpretable Machine Learning*, the chapters [*Linear regression*](https://christophm.github.io/interpretable-ml-book/limo.html) and [*Logistic regression*](https://christophm.github.io/interpretable-ml-book/logistic.html): how to read weights and odds ratios, and where the readings break.
- Cynthia Rudin, [*Stop Explaining Black Box Machine Learning Models for High Stakes Decisions and Use Interpretable Models Instead*](https://arxiv.org/abs/1811.10154) (Nature Machine Intelligence, 2019): the case for models a person can read when the decision matters.
- scikit-learn user guide, [*Linear Models*](https://scikit-learn.org/stable/modules/linear_model.html): every model of this phase in one place, with the settings that differ between classes.
- The paper of this phase: Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). Reread its introduction now that you have built the lasso: its two complaints about the plain line, weights that are hard to read and weights that move wildly, are the two reasons the phase added a price.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). Two files are ready for you: a notes file for the rapid round, and an explanation for a decision-maker, with the facts measured in this phase (each with the page it comes from) and short prompts in *italics* where you write. They are Markdown files: plain text with a few marks, such as `#` for a heading. Nothing in this practice touches the database or a graphics card.

### 1. Set up (1 min)

1. Open the notes file [`interview/mocks/080-linear-models-round.md`](../../interview/mocks/080-linear-models-round.md) in your editor. `interview/mocks/` holds one file of notes per **mock round** (a practice interview, timed like a real one). This one has a table with one row per question.
2. Read the "three weakest moments" of your last round, in [`058-ml-coding-round.md`](../../interview/mocks/058-ml-coding-round.md): if it was "I talked too long" or "I went silent", that is the thing to watch today.
3. Start the voice recorder of your phone, if you can, and have a timer ready for 10 minutes.

### 2. The rapid round (10 min)

Start the timer. Read each question below, answer **out loud** in the four beats of theory part 6 (the answer, why, one number or formula, one trap), write two or three words into the table of the notes file, and go on. About 40 seconds per question. Do not open *Answers: practice* until the timer rings.

A few words used below: the **closed form** is the formula that finds a line's weights in one go, (Xᵀ X) w = Xᵀ y; **gradient descent** finds them by small steps against the slope of the loss; a **feature** is an input column; a **residual** is truth minus prediction; the **P90** is the value that nine cases out of ten stay below; the **sigmoid** turns a score into a probability between 0 and 1; the **log loss** is minus the log of the probability given to what really happened; a **coefficient** is a weight; **L1** and **L2** are prices on the sizes and on the squares of the weights; **λ** (lambda) is the strength of the price; **MLE** and **MAP** choose the weights by the data alone or with a prior belief; **softmax** turns many scores into probabilities that add up to 1.

1. When would you **not** use the closed-form solution of linear regression?
2. Why does gradient descent need the features to be scaled?
3. What does linear regression assume, and how do you check each assumption?
4. What is multicollinearity, and what does it harm?
5. MSE, MAE or Huber loss: what does each predict, and when do you pick which?
6. How would you predict the 90th percentile of delivery time?
7. Why does logistic regression use the sigmoid and the log loss, and not the squared error?
8. What is the gradient of the log loss with respect to the weights?
9. How do you interpret a coefficient of a logistic regression?
10. What is the difference between L1 and L2 regularization, and why does L1 give exact zeros?
11. How do you choose the strength λ of the regularization?
12. What is the difference between MLE and MAP?
13. How do you make softmax numerically stable?
14. You wrote logistic regression from scratch. How do you test it?
15. Your logistic regression does not converge: the weights keep growing. What is going on, and what do you do?

### 3. Score the round (2 min)

When the timer rings, stop, even mid-sentence. Open [Answers: practice](#answers-practice) and, for each question, compare what you said with its **Must say** points. Write 2, 1 or 0 into the last column of the table (the rule is in theory part 6 and at the top of the notes file), add the total, and write down the questions that scored 0 with the page that teaches each.

### 4. The practical question on paper (2 min)

Open [`interview/explain-linear-models.md`](../../interview/explain-linear-models.md). The listener is a **decision-maker**: a person who approves money and plans without building the models, like Noor.

1. Under **Who is listening**, write one line about a real person who decides without building.
2. Under **My explanation**, write notes for the four parts: what our straight lines do today and what they cost; what they give that a bigger model does not; what they cannot do; what would make a bigger model worth paying for, and how you would decide. Use one or two of **My numbers**. 120 to 180 words when finished; notes are enough today.
3. Pick a picture under **My analogy**.

You say it out loud in the interview questions.

### What you built

- Your fourth mock round, the first rapid round, with your score out of 30 and the questions to redo: [`interview/mocks/080-linear-models-round.md`](../../interview/mocks/080-linear-models-round.md)
- A one-minute explanation of why a straight line is often enough, for a decision-maker, with its numbers, its limits and what would change your mind: [`interview/explain-linear-models.md`](../../interview/explain-linear-models.md)
- An answer for Noor: our lines give a reason anyone can read (× 1.088 odds per 100 km; 6.66 days per 1,000 km), cost almost nothing to train (1 ms) and answer steadily from little data; they are the yardstick (6.98 days, 76 late orders in the top 5%) any vendor's model must beat on the same exam, by more than an honest range, and at a price worth paying. A bigger model can win where effects bend or combine, and where the answer lives in words or photos; it cannot fix a world that changes, which fresh data fixed better than any formula (6.98 → 6.02).

**For the product:** nothing new in the code. What the phase leaves is a library of hand-written linear models in `src/scratch/linear/` (linear regression by formula and by walking, logistic regression, ridge, lasso and elastic net, likelihood and priors, softmax), each tested against scikit-learn, a delivery-time helper in `src/orbit/models/delivery/duration.py`, and a baseline that the boosted trees of 'Trees, forests and boosting' must beat.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages, and use their numbers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **RMSE** is the typical size of an error, in days; a **baseline** is the simplest prediction a model must beat; the **gradient** is the list of slopes of the loss, one per weight; **standardize** means subtract the training average and divide by the training spread; λ (lambda) is the strength of a price on the weights; **MLE** chooses the weights by the data alone, **MAP** with a prior belief; scikit-learn is the standard Python library of ready-made models.

**1.** Three changes to the delivery line were measured on the same test orders: adding the promised days (test RMSE 6.98 → 6.43), using √km instead of km (6.98 → 6.90), and learning from the last month only (6.98 → 6.02). Which reading is honest?

- A. The largest gain came from learning on recent orders, a window chosen on May 2018 inside the training period: the test months were 4 to 5 days faster than the line expected, and no new column of distance or weight can describe that; the other two gains are real but smaller
- B. √km is the biggest gain, because the ∩ shape was the line's main problem
- C. The window "last month only" was chosen by its test score, so 6.02 is not an honest number
- D. Longer promises cause faster deliveries, so the shop should promise more days

**Your answer:**

**2.** A team wants a linear model that predicts delivery days from 100,000 columns (one per word of a product description) and 2 million orders. Which plan fits the phase?

- A. The normal equation with `np.linalg.inv`, because a formula is exact
- B. Not the normal equation: Xᵀ X alone would take 80 GB and the solve grows with the cube of the columns; walk downhill instead (a step costs about rows × columns), on mini-batches (a few hundred rows per step) if needed, with a price on the weights chosen on a validation month, L1 if a short list of words is wanted
- C. The closed form is fine; the 2 million rows are the real limit
- D. No linear model can take more than about 1,000 columns, so it must be a neural network

**Your answer:**

**3.** On four orders that a straight line separates perfectly, our logistic regression with no price had a weight of 33.17 after 10,000 steps, still growing; scikit-learn's `LogisticRegression()` at its defaults gave 0.77. Which sentence joins 'Logistic regression by hand', 'Regularization: L1 and L2' and 'Likelihood and priors'?

- A. The default `alpha=1.0` is a bell-shaped belief with spread 1 around 0 for every weight; with it the loss is a MAP problem with a bottom, because an endless weight is endlessly unlikely; without it (MLE) separable data have no best weights, only a floor the loss approaches for ever
- B. scikit-learn's solver is better and finds the true best weight, 0.77, which our walk misses
- C. Our gradient must be wrong, since the weight never settles
- D. `alpha=1.0` is divided by the number of rows, so it never changes anything

**Your answer:**

**4.** The phase wrote three gradients: (2 ÷ n) Xᵀ (X w − y) for the line, Xᵀ (p − y) ÷ n for logistic regression, Xᵀ (P − Y) ÷ n for softmax. What do they share?

- A. They are the same function, so the same learning rate is safe for all three
- B. They only hold on standardized inputs
- C. Each is Xᵀ times (prediction − truth) ÷ n, one dot product of the errors with every column (with a factor 2 for the squared error); for the log loss and the cross-entropy, the slope of the sigmoid or softmax cancels, leaving probability minus truth
- D. Each needs the sigmoid's slope p (1 − p) as an extra factor

**Your answer:**

**5.** The delivery-days line and the late-delivery model both met the distance. What did the two pages find about it, and what will trees do with it?

- A. Distance hardly matters: its weight is only 0.000846 per km
- B. Distance acts in a straight line in both: 6.66 days per 1,000 km and × 1.088 per 100 km everywhere
- C. The shape comes from the months, not from the distance
- D. Its effect is steep over the first few hundred km and flat after: the delivery residuals form a ∩ (√km: 6.98 → 6.90), and the late odds rise × 1.632 per 100 km over the first 300 km, × 1.070 after; a straight weight averages the two, while a tree asks "is the distance above 300 km?" and finds the bend by itself

**Your answer:**

**6.** Which three pieces of code of the phase are the same idea?

- A. The clip of the log loss at ε (a tiny number), the clip of Huber's push at δ (the size where it switches), and the quantile loss's τ (the share of rows below the line)
- B. The Standardizer, min-max scaling and the column of ones
- C. The safe sigmoid (only e^(−|z|)), the safe softmax (each row minus its largest score) and log-sum-exp: each shifts the scores so that no e^ is above 1 and nothing overflows, without changing the answer; the sigmoid is the max trick for the two scores 0 and z
- D. The gradient check, the bootstrap and AIC

**Your answer:**

**7.** Every comparison with scikit-learn 1.10 in the phase had to set something by hand. Which list is right?

- A. Nothing: scikit-learn's defaults are the plain models
- B. Only `random_state`, so that the runs repeat
- C. `LogisticRegression(alpha=0)` (its default is an L2 price), `QuantileRegressor(alpha=0)` (its default is an L1 price) with `solver="highs-ipm"` (about 11 s instead of 175 s), `HuberRegressor(alpha=0)`; and for our prices `Ridge(alpha=n × λ)` and `Lasso(alpha=λ ÷ 2)`
- D. `LogisticRegression(C=np.inf, penalty=None)`, the settings that version 1.10 recommends

**Your answer:**

**8.** Which list pairs each model of the phase with the baseline it was reported against?

- A. The delivery line's test RMSE of 6.98 days against 9.18 days, the line's RMSE on the training orders
- B. The delivery line, 6.98 days against 7.58 for always the training average; softmax, 29.76% against 14.54% for always `bed_bath_table`; the late-delivery model, 76 late orders in the top 5% against about 33.6 at random
- C. Softmax, 29.76% against 10%, a random guess among ten categories, the strongest simple rule
- D. The P90 line, 98.1% of the test orders covered against 90%

**Your answer:**

**9.** Orbit Pay will lend money to sellers. It must tell a refused seller why, and it has 2,000 past loans with 12 columns each. Which first model fits this page?

- A. The largest neural network available, because only accuracy counts
- B. Boosted trees only, explained afterwards by guesswork
- C. No model at all: rules written by hand are always better with little data
- D. A logistic regression on standardized inputs, with a price chosen on a validation part: an odds ratio per input that a seller and a regulator can read, steady weights from few rows, an average probability equal to the share of bad loans on its training data, trained in milliseconds; then boosted trees on the same exam, kept only if their gain is worth the lost clarity

**Your answer:**

**10.** Your hand-written linear regression by gradient descent gives a test RMSE of 6.9787 days. Which checks show that it is right, not only that it runs?

- A. It printed weights without an error, and 6.9787 looks reasonable
- B. The loss went down at every step
- C. 6.9787 is below the baseline's 7.58, so the walk must be right
- D. A gradient check against nudging; the three orders by hand (best line 6 + 2.5 × x, gradient (−2, −4.667) at the line (6, 2)); the closed form and scikit-learn as references to about 1e-8; the training residuals adding up to 0 and standing at a right angle to every column; and a reason for stopping that says "converged", not "max_steps"

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page. Answer it out loud, with a timer, in about two minutes, for an engineer; then say the one-minute version from [`interview/explain-linear-models.md`](../../interview/explain-linear-models.md) for a decision-maker, and tick its checklist. Answer one more question out loud if time is left, then compare with the [model answers](#answers-interview-questions).

A few words that appear below:

- **Linear model:** a model whose score is a sum of inputs times weights, plus a bias: linear and logistic regression, softmax regression.
- **Boosted trees:** many small trees of yes-or-no questions, each correcting the errors of those before it.
- **Baseline:** the simplest sensible prediction, which a model must beat on the same exam.
- **Leakage:** a column that gives the model the answer it could not know at prediction time.

### Machine learning

**1. When would you choose a linear model over something more powerful?**

*What it gives (a reason to read, speed, small data, a baseline, honest average probabilities, a model a regulator can check); when the effects are straight or can be made straight; what the bigger model must prove, on the same exam; Orbit's numbers.*

**2. Explain to a manager who has never built a model why our late-delivery model is "only" a straight line, and whether to buy a bigger one.**

*What it does for them, one picture, one number in their units, what it cannot do, what would change your mind.*

**3. Your new boosted model beats the logistic regression by a lot on the test. What do you check before you believe it?**

*The same exam and score, the baseline, an honest range, leakage, where it wins, calibration, cost.*

**4. How can a linear model capture a curve, or a combination of two inputs?**

*Transformed features (√km), bands, a product of two inputs; it stays linear in the weights; check the residuals again.*

**5. A linear model trained on 30 rows is worse than always predicting the average. What happened, and what do you do?**

*Too many numbers for too few rows: it learned the luck of those rows; a price on the weights, fewer columns, more data; the 30-order numbers.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the bank questions of the phase were answered on their own pages, and the rapid round makes you answer several of them again against the clock: the closed form and its limits ('Linear regression in one formula'), the assumptions ('What a straight line assumes'), MSE, MAE, Huber and the 90th percentile ('Losses: how a model is punished'), logistic regression and its coefficients ('Logistic regression by hand', 'What the weights mean'), L1 against L2 ('Regularization: L1 and L2'), MLE against MAP ('Likelihood and priors') and a stable softmax ('Many classes: softmax').

## Finish

1. Finish the notes file [`interview/mocks/080-linear-models-round.md`](../../interview/mocks/080-linear-models-round.md): the score of each question and the total out of 30, the questions that scored 0 with their pages, **what went well**, your **three weakest moments**, and whether a weak moment of an earlier round came back. Put a reminder in your calendar to redo the questions that scored 0 in one day, three days and a week.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 080 | [Review: linear models](phase-07-linear-models/080-review-linear-models.md) | Review | 7/10 | 8/10 | 2027-03-24 |
```

3. Nothing about the product was measured in this iteration (every number on this page is quoted from the pages of the phase), so there is no row for the [scoreboard](../../docs/scoreboard.md).

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your notes and your explanation in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 080: review of phase 07, a rapid round on linear models"
git push
```

**Phase 07 is over.** You can now fit a straight line by formula and by walking downhill, say why the formula is solved and not inverted and when not to use it, and put columns on one scale before walking; read a line's residuals for its four assumptions and its inputs for copies of each other; choose the loss for the question asked, the mean, the median or the P90; build logistic regression and softmax regression from nothing, with a safe sigmoid, a safe softmax and losses computed from the scores; read a weight as an odds ratio with the other inputs held fixed, and say why that is not a cause; put a price on the weights, choose it by time, and say why L1 gives zeros and why ridge is a belief; and write the whole yes/no model from a blank file in fifteen minutes and test it. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 08, [*The first pipeline*](../phase-08-python-pipelines/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Linear regression in one formula', theory part 8, point 4. Xᵀ X is every column dotted with every column, and each dot product is a sum over the rows; Xᵀ y likewise. So read a chunk of rows, add its Xᵀ X and Xᵀ y to running totals, forget the chunk, repeat. With 5 inputs and the column of ones, only a 6 × 6 table and 6 numbers stay in memory; the solve at the end costs about 6³ ÷ 3 multiplications. "Many rows" is not a reason to give up the closed form; many columns, other losses and near-copies are.
*Why not the others:* B: the sums can be built chunk by chunk, so no moment needs all rows. C: the solve grows with the cube of the **columns**, d³, not of the rows; the rows cost n × d², once. D: the inverse of X does not exist for a table that is not square, and inverting is the slower, less exact way anyway.

**2. C.** Taught in 'Linear regression by gradient descent', theory part 5. Min-max scaling divides by the whole range, and one parcel of 184.4 kg makes the range about 184 kg: a parcel of 2 kg becomes about 0.011, one of 5 kg about 0.027, so almost every parcel is squeezed into a thin band near 0. Standardization divides by the spread instead (4.91 kg for the weight), where one extreme parcel matters much less; it is the usual default for linear models and gradient descent.
*Why not the others:* A: the two give different numbers (min-max from 0 to 1, standardization around 0 with spread 1). B: the largest value becomes 1, the smallest 0, not the other way round. D: that is what standardization does.

**3. D.** Taught in 'What a straight line assumes', theory part 2. Linearity says the truth is a straight line in the inputs, so that the errors average 0 everywhere; when it breaks (the ∩ by distance), the predictions are too high in some places and too low in others: 3.1 days too many for parcels under 39 km. The other three, independent errors, normality and equal variance, harm the standard errors and the bands around a prediction, not where the line lies on average.
*Why not the others:* A: skewed errors gave the same average slope, 0.5005, as bell-shaped ones. B: errors that follow each other gave the right slope on average (1.999 for a truth of 2), only 3.4 times shakier than the formula said. C: the funnel left the bin means near 0; only the band was wrong (100% near, 79% far).

**4. A.** Taught in 'Losses: how a model is punished', theory part 7. With τ = 0.5, a parcel 3 days slower costs 0.5 × 3 and one 3 days faster costs 0.5 × 3: the loss is half of |e| on both sides. Halving a loss does not move its bottom, so the best line is the MAE line, which predicts the median: the lab's P50 line had the same three numbers as its MAE line (6.874, 0.006903, 0.1228).
*Why not the others:* B: the mean comes from the squared error, not from any quantile loss. C: the P50 line's slope per km is 0.006903, the P90's 0.010769: not half. D: the loss is a V with a bottom at the median, not flat.

**5. B.** Taught in 'Logistic regression by hand', theory part 6. The boundary is where the score, b + w × km, equals the score of the threshold: one equation in one unknown, so one cut point. Everything on one side is called late, everything on the other on time; "late at both ends" needs two cuts. A new column such as km² makes the score a curve in km (it stays linear in the weights), and one column per band lets each band have its own score.
*Why not the others:* A: training longer moves the one cut point; it never makes two. C: data that cannot be separated are the normal case; the walk converges to the best single cut. D: the sigmoid bends the probability, but the boundary, where the probability equals the threshold, is still where a straight-line score equals a constant.

**6. D.** Taught in 'What the weights mean', theory part 2. The bias is the log-odds when every input is 0. In original units that is an order of 0 km, 0 kg and 0 promised days, which no customer ever placed: read alone, it means nothing. On standardized inputs, 0 means "the training average" for every input, so the scaled bias, −2.5965, is the log-odds of the average order: σ(−2.5965) = 0.0694.
*Why not the others:* A: the average probability of the training orders is 0.0753, and it comes from all the weights, not the bias alone. B: e^bias is the odds of the impossible order (0.17), not a probability, and still of the impossible order. C: this is the late-delivery model; its score is in log-odds, not days.

**7. C.** Taught in 'Regularization: L1 and L2', theory part 3. The slope of λ × w² along w is 2λw, so the price part of a step is w ← w − η × 2λw = (1 − 2ηλ) × w: every weight shrinks by the same share of its size, and a small weight is pulled only a little. In neural networks this is called weight decay. On the shop, ridge by gradient descent took 2,013 steps and 1.40 s, against 21 ms for the formula, and gave the same line.
*Why not the others:* A: ridge never sets a weight to exactly 0. B: subtracting a fixed amount is the push of the L1 price (and the soft threshold is the step that lands such weights on 0). D: the bias pays no price at all.

**8. B.** Taught in 'Likelihood and priors', theory part 9. The Laplace prior has a sharp peak at 0, and that corner makes the **peak** of the belief after the data land exactly on 0 for weak weights. The mean of the belief averages over all the weights it still allows, a little positive and a little negative, and that average is almost never exactly 0. So the lasso is sparse; a fully Bayesian lasso that reports posterior means is not.
*Why not the others:* A: only the MAP has the zeros. C: the number of rows changes how strong the prior is, not whether a mean can be exactly 0. D: the Laplace prior gives the L1 price; the bell-shaped (Gaussian) prior gives the L2 price.

**9. A.** Taught in 'Many classes: softmax', theory part 3 and Common mistakes. Subtracting one number from every score of **one row** changes nothing; subtracting the table's largest score from another row pushes that row far below 0. (0, 1) − 1001 = (−1001, −1000), and e^(−1000) is below the smallest float64 (underflow below −744.44): both become 0, and 0 ÷ 0 is "not a number". `z.max(axis=1, keepdims=True)` gives each row its own maximum, so each row's largest score becomes exactly 0 and its sum at least 1.
*Why not the others:* B: true on paper, false in float64 once the shift is large enough to underflow. C: both e^ are 0, so the row is 0 ÷ 0, not (1, 0). D: the first row becomes (−1, 0), which is fine.

**10. D.** Taught in 'Drill: two pointers on text', theory part 6 (*Is Subsequence*). Walk the long text once. Each time its letter equals the next letter wanted from the short text, move the short pointer too. `ahbgdc`: a matches a, h no, b matches b, g no, d no, c matches c: the short pointer reached its end, True. One pass, O(n) time, two positions of memory.
*Why not the others:* A: walking from both ends is for palindromes; here both texts are read forwards, side by side. B: sorting destroys the order the question asks about. C: trying every deletion is exponential; the greedy walk is enough, because taking the earliest match never hurts.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory parts 1 and 5, and 'What a straight line assumes', part 8. The line learned in a slower period (parcels of November 2017 to March 2018 took 14 to 17 days) and kept expecting it; the test months were 4 to 5 days faster than predicted. Learning on May 2018 alone, a window chosen by scoring May inside the training period, cut the error the most: 6.98 → 6.02. The promised days (6.43) and √km (6.90) improve the shape of the line; neither can learn that the world got faster.
*Why not the others:* B: √km gained 0.08 days, the smallest of the three. C: the window was chosen on May 2018, inside the training period, and the test was opened once. D: 'What the weights mean' showed that the promise is confounded with hidden slowness; a model that uses an input does not prove that the input causes the outcome.

**2. B.** Theory part 2 (the solver) and 'Linear regression in one formula', part 8. Xᵀ X has 100,000 × 100,000 numbers of 8 bytes: 80 GB; the solve takes about d³ ÷ 3 ≈ 3 × 10¹⁴ multiplications. A step of gradient descent costs about rows × columns and needs no d × d table; with 100,000 columns for 2 million rows a price is needed to keep the weights steady, chosen on a validation month by time ('Regularization: L1 and L2'), and the lasso gives a short list of words.
*Why not the others:* A: the inverse is slower and less exact than solving, and the table would not fit anyway. C: rows are cheap (10 million rows in 0.49 s with 10 columns); the columns are the limit. D: a linear model takes any number of columns; walking and a price make it work.

**3. A.** Theory part 2 ("The price is a belief"), with the three pages. With no price, a steeper S at the boundary always lowers the log loss of separable data, so the walk never stops: the loss has a floor, not a bottom. A price, l2 × Σ w², is the bell-shaped prior of MAP; it grows with the weight, so the total has a bottom (0.907 with l2 = 0.1). scikit-learn's default `alpha=1.0` is such a belief, with spread τ = 1 (alpha = 1 ÷ τ²).
*Why not the others:* B: on separable data no best weight exists without a price; 0.77 is the MAP of a belief. C: the gradient is right (it was checked); the loss itself has no bottom. D: divided by 77,867 orders it barely mattered; divided by 4 orders it decides everything.

**4. C.** Theory part 2 ("The gradient always has the same shape"). Xᵀ times a column of errors gives one dot product per input column. In the log loss the slope of ln p and the sigmoid's slope p (1 − p) cancel, and in the cross-entropy the 1 ÷ p of the right class cancels against softmax's slope; what is left is probability minus truth. That is why one line of NumPy, `X.T @ (pred - y) / n`, serves all three.
*Why not the others:* A: the safe learning rates differ: 1 ÷ steepest for the squared error, up to 8 ÷ steepest at the start for the log loss, 4 ÷ steepest for the cross-entropy. B: the formulas hold on any inputs; standardizing changes the walk, not the formula. D: keeping p (1 − p) is the gradient of the squared error through a sigmoid, which the gradient check rejects.

**5. D.** Theory part 5, with 'What a straight line assumes' (part 8) and 'What the weights mean' (part 7). Both pages found one shape: a parcel that leaves its own city gets much riskier and slower, and after that each extra 100 km adds little. One weight per input cannot hold two speeds, so it averages them (× 1.088 per 100 km is true nowhere). You can add a feature by hand if you guess it; a tree finds the cut where the data say, by asking threshold questions.
*Why not the others:* A: per spread (592 km) the distance is the strongest input of the late model, 0.50; a small weight per unit means only a small unit. B: the residuals and the bands show it is not straight. C: the drift by month is a separate problem; the ∩ appears within the training orders, by distance.

**6. C.** Theory part 2 (the numbers need care). e^z overflows above 709.78 in float64 and 88.72 in float32. Each of the three shifts the scores so that the largest exponent is 0: e^(−|z|) is never above 1; z − max(z) makes the row's largest score 0; log-sum-exp adds the max back outside the logarithm. Shifting all scores by one number changes no probability, so the answer is the same.
*Why not the others:* A: the ε clip guards ln(0), Huber's δ limits the push of a wild value, τ chooses a percentile: three different ideas. B: the Standardizer and min-max scale columns; the column of ones carries the bias. D: those measure a gradient, a standard error and a model's fit with a charge for its numbers.

**7. C.** Theory part 3, point 7. Each of these classes adds a price by default (`LogisticRegression` alpha = 1.0 L2, `QuantileRegressor` alpha = 1.0 L1, `HuberRegressor` alpha = 0.0001), so the plain model needs alpha = 0. `QuantileRegressor`'s default solver took about 175 s on the P90 line, "highs-ipm" about 11 s, the same line. And the classes scale prices differently: `Ridge` sums the squared errors (alpha = n × λ), `Lasso` takes half their mean (alpha = λ ÷ 2).
*Why not the others:* A: their defaults add prices. B: plain gradient descent and these solvers have no randomness to fix. D: in 1.10 `C` is deprecated and `penalty` no longer exists; the plain model is `alpha=0` (check `help()`).

**8. B.** Theory part 3, point 1, and part 4. Each baseline is the strongest simple rule on the same exam: the training average for a number, the most common class for a category, a random pick of the same size for a ranked list. Against them, 6.98 days removes 15.1% of the baseline's squared error, 29.76% is twice the 14.54%, and 76 is 2.3 times 33.6.
*Why not the others:* A: 9.18 is the line's own error on its training orders, not a baseline (the baseline's test RMSE is 7.58). C: 10% is a weaker baseline than the most common category; the honest comparison uses the stronger simple rule, 14.54%. D: 90% is the coverage the P90 line aims for, not a baseline; 98.1% shows the line is too careful.

**9. D.** Theory parts 4 and 5. Every gift of part 4 applies: reasons that a refused seller and a regulator can read (an odds ratio per input), few rows per number to learn (a price helps, as from 30 orders), probabilities right on average on the training data, milliseconds to train. Then the fair comparison of part 5: boosted trees on the same exam, with an honest range, kept only if the gain is worth losing the clear reasons, which is the question of 'A model that must explain itself'.
*Why not the others:* A: with 2,000 loans and a duty to explain, accuracy is not all that counts, and a huge model learns luck from few rows. B: trees are the strong candidate, but only after the baseline, and their reasons need tools, not guesses. C: hand-written rules can be a baseline, but a model learned from 2,000 loans and checked on an exam usually ranks risk better, and its weights are as readable.

**10. D.** Theory part 3, point 6, and 'Linear regression by gradient descent'. The gradient check catches a wrong formula; the three orders catch a wrong sign or factor at a glance; the closed form and scikit-learn catch a walk that stopped in the wrong place (2.5e-8 on the shop); the two facts of the normal equation hold for any correct least-squares line; and the stopping reason separates "found the bottom" from "ran out of steps".
*Why not the others:* A: a wrong walk also prints weights without an error. B: on raw columns the loss fell at every step and ended at 120.69, worse than the average. C: beating the baseline shows the line is useful, not that the walk reached the best line.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. When would you choose a linear model over something more powerful?

Start with the rule, then the reasons, then what would change your mind.

- **The rule: simple model first.** "I start with a linear model unless I already know it cannot work, because it gives a number every bigger model has to beat, and often it is enough."
- **When it is enough:** the inputs are a few numbers in a table and their effects are roughly straight, or can be made straight with a feature (at Orbit, √km fixed the ∩ of the distance, 6.98 → 6.90 days); the data are small or noisy (from 30 orders, a lasso line scored 7.68 days, the plain line 8.72, worse than the average); someone must understand or check each answer ("each extra 100 km multiplies the odds of a late delivery by 1.088, with weight and promise unchanged"; a lender must explain a refusal); the answer must be fast and cheap (77,453 orders fitted in 1 ms, retrained every day for nothing); the probabilities must be honest on average (the late model's average probability equals the late share, 7.53%, on its training data).
- **What a bigger model must prove:** that it wins on the same exam, split by time, by more than the honest range of the difference, without leakage, where it matters, at a price (training, serving, explaining) worth paying. Boosted trees usually win on large tables with bends and combinations of inputs (the late odds rise × 1.632 per 100 km over the first 300 km and × 1.070 after); neural networks where the answer lives in text or images (seven size numbers found the right category for only 29.76% of products).
- **What no model fixes:** a world that changes. The biggest gain of the phase came from learning on the last month (6.98 → 6.02), not from a bigger model.
- **And keep the line** after a bigger model wins: as the baseline, as the fallback, and as a check (a bigger model that disagrees with it wildly on some orders deserves a look).

#### 2. Explain to a manager who has never built a model why our late-delivery model is "only" a straight line, and whether to buy a bigger one.

A version in about 150 words, with the family car as the picture:

"Every morning our model puts the orders most likely to be late at the top of a list, so the support team can call those customers first. It works like a family car: simple, cheap, and anyone can look under the hood. It looks at three things, how far the parcel travels, how heavy it is and how many days we promised, and it can say why: each extra 100 km makes a late delivery about 9% more likely in odds. Of the 930 orders it puts on top, 76 really are late; picking 930 at random finds about 34. It cannot see everything, and it misses most late orders. A bigger model is like a racing car: it can win, but it needs a team and a track. We would test the vendor's model on the same orders, and pay only if it clearly catches more late parcels than ours. Shall I set up that test?"

Then the checklist of the file: no jargon, one picture, one number in their units, what it cannot do, what would change your mind, a question at the end.

#### 3. Your new boosted model beats the logistic regression by a lot on the test. What do you check before you believe it?

- **The same exam and score**: the same orders, the same split by time, the same metric, both against the same baseline.
- **Leakage**: a column that holds the answer or comes from after the prediction moment (the delivery date itself, a status updated later). A gain far too good is the first sign ('Leakage: when the answer hides in the data').
- **An honest range** around the difference, from resampling the exam ('Is the difference real?'): a gain smaller than the wobble is noise.
- **Where it wins**: by bins of distance, promise, month. If it wins where the line had a ∩, the line was missing a feature, which you could add.
- **Settings chosen on validation, not on the test**, for both models.
- **Its probabilities**, if they are used as probabilities ('Is 70% really 70%? Calibration').
- **The cost**: training and answering time, the work to explain it, and the fallback if it fails.

#### 4. How can a linear model capture a curve, or a combination of two inputs?

- **Transform an input**: √km instead of km took the delivery line from 6.98 to 6.90 days and shrank the ∩ of the residuals; log(1 + km) over-bent it into a U (6.999). Check the residuals again after every change.
- **Bands**: one column per tenth of the distance gave each band its own effect (× 1.47 to × 15.21 over the nearest band) and a lower log loss (0.256282 against 0.259476).
- **A product of two inputs** (an interaction), such as km × days, lets the effect of distance depend on the promise.
- **The model stays linear in its weights**: each column times a number, added up, so the same normal equation or the same walk fits it.
- **The limit**: you must guess the right transformation; trees find bends and combinations by themselves ('Trees, forests and boosting').

#### 5. A linear model trained on 30 rows is worse than always predicting the average. What happened, and what do you do?

- **What happened:** with 9 numbers to learn from 30 rows, the line fits the luck of those rows, noise columns included: the high-variance side of the bias-variance lesson. On Orbit's orders, lines learned from 30 random orders with 8 columns had a median May RMSE of 8.718 days, worse than the average's 8.334.
- **A price on the weights**: the lasso with λ = 3 brought it to 7.680; the fewer the rows per column, the larger the best λ. Choose λ on a validation part.
- **Fewer columns**: keep the ones you have a reason for (distance, weight, promise).
- **A prior**: the same belief that makes ridge (MAP); with few rows it counts, with many it fades.
- **More data**, if possible: with 1,000 orders the plain line was already 7.065, and the price gained only 0.03 days.

### Answers: practice

Every number below is quoted from the page in brackets, where its command is. Score each answer by its **Must say** points (theory part 6): 2 if you said them all with a correct number or formula in about 40 seconds, 1 if the core was right but something was missing or slow, 0 if wrong or blank.

**1. When would you not use the closed-form solution of linear regression?** ('Linear regression in one formula', part 8)

- **Must say:** (1) many columns: the work grows with d³ and Xᵀ X needs d² numbers (80 GB for 100,000 columns); (2) a loss other than the squared error has no formula (MAE, quantile, log loss); (3) columns that repeat each other make Xᵀ X nearly or exactly impossible to invert: use `lstsq`, drop a column, or regularize.
- **A good extra:** many rows alone are not a reason (sums can be built chunk by chunk; 10 million rows in 0.49 s); data that keep arriving favour learning a little per batch; solve, never invert (the inverse fitted a hard system 100 million times worse).

**2. Why does gradient descent need the features to be scaled?** ('Linear regression by gradient descent', parts 3 to 5)

- **Must say:** (1) columns of different sizes make the bowl of the loss stretched, much steeper along one weight than another; (2) one learning rate must stay below 1 ÷ the steepest steepness, so the flat directions crawl; (3) standardize with the training average and spread, apply the same numbers to new rows.
- **Orbit's number:** raw km and kg: steepest ÷ flattest 1.68 million, after 10,000 steps an MSE of 120.69, worse than the average's 100.25; standardized, 4 steps to the formula's weights.

**3. What does linear regression assume, and how do you check each assumption?** ('What a straight line assumes', parts 2 to 7)

- **Must say:** (1) linearity, independent errors, normality of the errors, equal variance ("LINE"), and no multicollinearity among inputs; (2) check them in the residuals, read in bins: a shape in the bin means (linearity), alike neighbours in time (independence, Durbin–Watson), a lopsided tail (normality), growing spreads (a funnel), VIF for the inputs; (3) only linearity is about the predictions; the others harm the standard errors and bands.
- **Orbit's number:** the delivery line: a ∩ by distance, spread 5.54 → 12.78 days, months 4 to 5 days off, skewness 4.37, VIF 1.40.

**4. What is multicollinearity, and what does it harm?** ('What a straight line assumes', part 7; 'Linear regression in one formula', part 7)

- **Must say:** (1) inputs that move together, so that one is nearly a sum of the others; (2) the predictions stay fine, but the single weights become unstable, can be huge and flip sign; (3) measure it with the VIF, 1 ÷ (1 − R²), above 5 or 10 is a warning; fix by dropping or combining inputs, or a price on the weights.
- **Orbit's number:** km with a noisy copy in miles: the km weight 39 times too large, signs flipping with the seed, test RMSE 6.9787 unchanged; a VIF of 106 made a weight spread 10.5 times wider.

**5. MSE, MAE or Huber loss: what does each predict, and when do you pick which?** ('Losses: how a model is punished', parts 2 to 6)

- **Must say:** (1) the MSE predicts the mean and lets a few wild values pull hard (the push grows with the error); (2) the MAE predicts the median and every row pushes with the same force; (3) Huber is a square for small errors and a straight line for large ones, with δ in the target's units (about 1.35 × the noise's spread).
- **Orbit's number:** ten fees: mean 15.658, median 13.08; one wrong fee moved the mean to 32.416 and not the median; 5 wild points of 105 doubled the MSE slope. Pick by the question: a total for planning (mean), a typical value (median), mostly the mean but safe from rare wild rows (Huber).

**6. How would you predict the 90th percentile of delivery time?** ('Losses: how a model is punished', parts 7 and 8)

- **Must say:** (1) quantile regression with the quantile (pinball) loss, τ = 0.9: a parcel slower than predicted costs 0.9 × its residual, a faster one 0.1 ×; (2) the pushes balance when 90% of the rows are below the line; (3) check the coverage and the quantile loss on the newest data, not only on training.
- **Orbit's number:** the P90 line covered 90.0% of the training orders and 98.1% of the newer test orders (they were faster); one fixed margin on the mean line covered 97% of near parcels and 87% of far ones.

**7. Why does logistic regression use the sigmoid and the log loss, and not the squared error?** ('Logistic regression by hand', parts 1 to 4)

- **Must say:** (1) the sigmoid keeps the answer between 0 and 1 and makes the score the log-odds; (2) the log loss punishes sure and wrong answers hard and is minus the log-likelihood, so minimizing it is maximum likelihood; (3) the squared error through a sigmoid goes quiet when the model is sure and wrong and is not convex (it can have false bottoms).
- **Orbit's number:** for a late order given p = 0.01, the log loss pushes its score with a slope of −0.99, the squared error with −0.0196, about 50 times weaker.

**8. What is the gradient of the log loss with respect to the weights?** ('Logistic regression by hand', part 4)

- **Must say:** (1) Xᵀ (p − y) ÷ n, probability minus truth dotted with each column; (2) it comes from the chain rule, where the sigmoid's slope p (1 − p) cancels; (3) the bias's slope is the average of p − y.
- **Orbit's number:** the four orders at weights 0: (0, −0.125); on the shop at weights 0, the bias slope 0.42472 = 0.5 − 0.0753.

**9. How do you interpret a coefficient of a logistic regression?** ('What the weights mean')

- **Must say:** (1) a weight is the change in log-odds for one more unit of its input, with the other inputs held fixed; (2) e^(weight × change) is the odds ratio, the number to say out loud, and it is a change in odds, not in probability points; (3) the traps: units (compare per spread or per sensible change), correlated inputs, regularization, and "uses" is not "causes".
- **Orbit's number:** × 1.0882 per 100 km (1.0830 to 1.0935); a 2% risk becomes 2.17%, a 50% risk 52.11%; a week longer promise: really 3.47% late, the weight says 5.27%.

**10. What is the difference between L1 and L2 regularization, and why does L1 give exact zeros?** ('Regularization: L1 and L2', parts 1 to 6)

- **Must say:** (1) L2 adds λ × Σ w², shrinks every weight and shares between copies, never to exactly 0; L1 adds λ × Σ |w| and sets weak weights to exactly 0; (2) why: L1's push is the same whatever the size of the weight, so a pull weaker than λ ÷ 2 lands at 0 (the soft threshold); or the picture: the diamond's corners lie on the axes, the circle has none; (3) standardize first, and the bias pays no price.
- **Orbit's number:** lasso λ = 0.3 switched off 6 of 9 columns at a test RMSE of 6.4094 (plain 6.4264); ridge gave km and its copy 1.377 each.

**11. How do you choose the strength λ of the regularization?** ('Regularization: L1 and L2', parts 7 to 9)

- **Must say:** (1) on a validation part inside the training data (by time for data in time, or cross-validation), never on the test; (2) try values ten times apart along the regularization path, keep the best, refit on all training data, open the test once; (3) without spare data, AIC or BIC (BIC prefers smaller models).
- **Orbit's number:** chosen on May 2018: lasso 0.3, ridge 0.1; with 77,453 orders the gain was 0.017 days, with 30 orders about a day (8.718 → 7.680).

**12. What is the difference between MLE and MAP?** ('Likelihood and priors')

- **Must say:** (1) MLE chooses the parameters that make the data most probable; MAP the ones most probable after the data, given a prior: maximize log-likelihood + log prior; (2) with little data MAP is steadier if the prior is honest, misled if it is wrong; with lots of data they agree; (3) L2 is MAP with a Gaussian prior, L1 with a Laplace prior; the log loss and least squares are MLEs.
- **Orbit's number:** three heads: MLE 1.0, MAP 0.636 with Beta(5, 5); λ = σ² ÷ (n τ²) = 0.001044 matched ridge to 1.5e-9.

**13. How do you make softmax numerically stable?** ('Many classes: softmax', parts 3 to 5)

- **Must say:** (1) subtract each row's largest score before e^ (it changes nothing, because a shift cancels in the division); (2) then no e^ is above 1 (no overflow) and the sum is at least 1 (no 0 ÷ 0); (3) for the loss use log-softmax or log-sum-exp minus the right class's score, never `log(softmax(z))`, and pass raw scores to library losses.
- **Orbit's number:** the naive version gave "not a number" for scores of 1,000 in float64 and of 100 in float32 (87.11% of rows broken at a spread of 100 in float32); the safe version cost 19.13 ms against 12.70 ms for 100,000 rows.

**14. You wrote logistic regression from scratch. How do you test it?** ('Drill: logistic regression from a blank file', part 5)

- **Must say:** (1) a gradient check against nudging, on sizes that differ, with a bias that is not 0; (2) a tiny case by hand (the four orders: loss 0.6931, a weight slope of −0.125 and a bias slope of 0 at weights 0) and a comparison with scikit-learn with `alpha=0` set on purpose; (3) edge cases: separable data (no crash, finite weights, `converged=False`), one class, labels given as a column, very large scores (the loss stays finite).
- **A good extra:** the average probability equals the share of 1s at the bottom; a seed for any randomness; the sign bug shows as a loss climbing from 0.693 to 30.

**15. Your logistic regression does not converge: the weights keep growing. What is going on, and what do you do?** ('Logistic regression by hand', part 8; 'Regularization: L1 and L2', part 10)

- **Must say:** (1) the classes are probably separable by a straight line (or a column gives the answer away), so the log loss has no bottom and a steeper S always lowers it; (2) add a price on the weights (L2): the loss gets a bottom again; (3) check for a column that leaks the answer, and keep `max_steps` with a warning so that the loop ends.
- **Orbit's number:** four separable orders: 14.86 after 100 steps, 33.17 after 10,000, 42.39 after 100,000; with l2 = 0.1 the weight is 0.907. (If the weights do not grow but bounce, the learning rate is too large: lower it, or standardize first.)

**Your total: ___ / 30.** Write it into the notes file, with the questions that scored 0.

---

<!-- nav:start -->
**Previous:** [079 · Drill: logistic regression from a blank file](079-drill-logistic-regression-from-a-blank-file.md) · **Next:** [081 · A small pipeline: read, check, write](../phase-08-python-pipelines/081-a-small-pipeline-read-check-write.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 12 iterations)
<!-- nav:end -->
