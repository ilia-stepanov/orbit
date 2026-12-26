# 102 · Overfitting, bias and variance

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** make a model that is too simple and one that is too flexible, on purpose, and learn to tell them apart from two numbers: the error on the training set and the error on the validation set. First on a made-up wave whose truth we know, where the error of a model can be split exactly into bias², variance and noise by learning it again on 2,000 fresh training sets; then on Orbit's delivery times (the delivery-days target of 'Linear regression in one formula'), with the straight line and with k nearest neighbours from k = 1000 down to k = 1. Draw both kinds of curve, error against capacity and error against the size of the training set, as printed pictures, check our own loops against scikit-learn's `validation_curve` and `learning_curve`, and write the rule for what to try next.

**You will learn:** underfitting and overfitting, with the generalization gap read out loud; what model capacity is (the degree of a polynomial, 1 ÷ k for nearest neighbours); bias and variance as two different questions about many training sets (where do the predictions land on average, and how much do they scatter), with a dartboard; the formula expected error = bias² + variance + noise, read out loud and checked with numbers (degree 15: 0.0009 + 0.8840 + 0.09 = 0.9749, measured 0.9762); why the best model sits in the middle; the validation curve and the learning curve, and how to read each; the four cases of the diagnosis table and what to try in each, with the effect of each fix measured (more data helps variance, not bias; a price on the weights trades variance for bias; more capacity cures bias); why nearest neighbours with a fixed k keep their variance however many orders you add; why the gap turned negative when we validated on May; early stopping and double descent, named honestly; and the answer to "how do you tell whether a model suffers from high bias or high variance, and what do you do in each case?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Training set, validation set, test set:** the examples a model learns from; examples kept aside to choose settings; examples opened once, at the very end ('Look before you model').
- **MSE and RMSE:** the mean squared error, the average of (prediction − truth)², and its square root, the RMSE, a typical error in the units of the target: the delivery line of 'Linear regression in one formula' has a test RMSE of 6.98 days.
- **Polynomial:** b + w₁ u + w₂ u² + … + w_d u^d, a sum of powers of one input, each times a weight. Its **degree** d is the highest power: degree 1 is a straight line, degree 2 a curve with one bend. It is still a linear model (each column times a weight, added up), so the least-squares formula of 'Linear regression in one formula' fits it.
- **Ridge, λ:** the L2 price on the weights, loss = MSE + λ × (w₁² + … + w_d²), with λ (lambda) the strength of the price ('Regularization: L1 and L2').
- **Nearest neighbours:** the stored examples closest to a given one ('Search by meaning in NumPy').
- **Seed:** the start of a random number generator; the same seed gives the same "random" numbers every time ('Randomness you can repeat').
- **NumPy, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; scikit-learn is the well-known library of ready-made models and scores.

> **From Tomás, head of rides:** My team is building arrival-time models for rides the way the delivery-time line was built. One analyst's model is almost perfect on the trips it learned from and poor on new ones; another's is equally mediocre on both. Before we spend a month collecting more trips or buying bigger models, I want to know which problem each one has, and which fix to try first.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab on the wave and on the shop, read the tables, change one setting yourself | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Regularization: L1 and L2' (the price on the weights, which this page uses against variance), one each from 'What a straight line assumes' and 'Linear regression in one formula' (the delivery line this page pushes), two from 'ROC-AUC by hand' and one from 'The threshold is a business decision' (chance in a score, and scoring on rows the model never learned from), one from 'What the weights mean' (how much a weight moves with another sample). Two come from further back: the standard error of 'Is the difference real?' and the nearest neighbours of 'Search by meaning in NumPy'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 102` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **λ** (lambda) is the strength of a price on the weights; the **lasso** is the L1 price (the sum of the sizes of the weights), which can set a weight to exactly 0; **RMSE** is the root mean squared error, a typical error in days; **validation** means scoring on rows kept aside to choose a setting.

**1.** *(review: 'Regularization: L1 and L2')* On the delivery data with nine columns (distance in km, a noisy copy in miles, weight, promised days and five columns of pure noise), the lasso path went from λ = 10 down to 0. In which order did the columns get a weight that is not zero?

- A. Distance and promised days first (λ = 3), then the weight (λ = 1), and the five noise columns only below λ = 0.1; the miles copy stayed at 0
- B. All nine at the same λ, the moment λ fell below λ_max (the smallest price at which every weight is 0)
- C. The noise columns first, because a random column is cheap to buy
- D. The miles column first, because it repeats the distance and so has twice the pull

**Your answer:**

**2.** *(review: 'Regularization: L1 and L2')* Learned on the orders before May 2018 and scored on May, the lasso had a May RMSE of 8.334 days at λ = 10, 7.034 at λ = 0.3 and 7.039 at λ = 0. What does the row show?

- A. The larger λ, the better the line, so the price should be as large as possible
- B. λ makes no difference, since 7.034 and 7.039 are equal
- C. The best λ should be chosen on the test months instead
- D. A price that is too large keeps almost nothing (8.334 is exactly what always predicting the average scores), a price near zero gives back the plain line, and the best is in between, chosen on a month inside the training period

**Your answer:**

**3.** *(review: 'What a straight line assumes')* The spread of the delivery line's residuals (truth − prediction) grew from 5.54 days for the nearest tenth of the orders to 12.78 days for the farthest. Which assumption is broken, and what does that break?

- A. Linearity: the line predicts the far parcels wrong on average
- B. Independent errors: neighbouring orders repeat each other's mistakes
- C. Constant variance (a funnel): the line can still be right on average, but one "plus or minus" for every parcel is too wide for near ones and too narrow for far ones
- D. No multicollinearity: distance and weight say the same thing

**Your answer:**

**4.** *(review: 'Linear regression in one formula')* On the test orders the delivery line had an MSE of 48.70 and an RMSE of 6.98. Why do the pages of the course usually quote the RMSE?

- A. The RMSE is always smaller, so the model looks better
- B. The RMSE ignores the large errors, which are outliers
- C. It is the square root of the MSE, so it is back in days, the units of the target: a typical size of an error that a person can picture
- D. scikit-learn cannot compute the MSE

**Your answer:**

**5.** *(review: 'ROC-AUC by hand')* Random scores (seed 0) given to the 18,603 exam orders had a ROC-AUC of 0.4981, not exactly 0.5. Why?

- A. Chance: the random scores are one draw on a finite set of orders, so the result lands near 0.5, not on it; another seed gives another number close to 0.5
- B. The model is slightly worse than random
- C. Ties among the random scores count as losses
- D. ROC-AUC can never reach 0.5 exactly

**Your answer:**

**6.** *(review: 'The threshold is a business decision')* To choose the threshold on the orders of March to May 2018, that page scored them with a copy of the model trained only on the orders bought before March, not with the model of the phase trained on all 77,867 training orders. Why?

- A. The copy is more accurate, because it was trained on fewer orders
- B. The model of the phase had learned from those very orders, so its probabilities there would look better than on new orders; a copy that never saw them scores them the way the exam will be scored
- C. To save time: the copy trains faster
- D. Because March to May has more late orders than the exam

**Your answer:**

**7.** *(review: 'What the weights mean')* The standard error of each weight of the late-delivery model was checked with 100 bootstraps: draw a new training set of the same size with replacement, train again, repeat, and measure how much the weight spreads. What does that spread describe?

- A. How wrong the weight is compared with the true effect
- B. How much the weight changes during one walk of gradient descent
- C. How much the weight would change if it were learned on another sample of orders from the same world
- D. The share of orders on which the weight matters

**Your answer:**

**8.** *(review: 'ROC-AUC by hand')* The exam's ROC-AUC of 0.734 had a 95% bootstrap interval from 0.7178 to 0.7509. What mostly sets how wide that interval is?

- A. The number of thresholds on the curve
- B. The size of the smaller class, the 672 late orders, more than the 18,603 orders in all
- C. The number of bootstrap draws: with 10,000 draws instead of 1,000 the interval would be ten times narrower
- D. The speed of the computer

**Your answer:**

**9.** *(review: 'Is the difference real?')* The standard error of a pass rate is √(p × (1 − p) ÷ n), with p the pass rate and n the number of cases. To make it half as large, with p unchanged, how many cases do you need?

- A. 1.41 times as many
- B. 2 times as many
- C. 3 times as many
- D. 4 times as many

**Your answer:**

**10.** *(review: 'Search by meaning in NumPy')* What are the k nearest neighbours of a question's vector, and how does brute-force search find them?

- A. The k vectors added to the index last; it reads them from the end of the table
- B. The k pages with the most words in common with the question; it counts the words
- C. k random vectors, which approximate the closest ones
- D. The k stored vectors closest to the question; brute force compares the question with every stored vector and keeps the k best

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two ways to fail, a curve whose truth we know, bias and variance computed, the formula that adds them up, the two kinds of curve, the rule for reading two numbers, a price against variance, the same story on Orbit's delivery times, what changes when the validation month is different, and two names to know. Every new word is explained the first time it appears. Every number comes from [`bias_variance.py`](../../labs/102-overfitting-bias-and-variance/bias_variance.py) (practice steps 1 and 3), run on this server; its full output is in [`results.md`](../../labs/102-overfitting-bias-and-variance/results.md). Every random step has a fixed seed, written next to it.

### 1. Two ways to fail

A model can be wrong on new data for two opposite reasons.

- **Underfitting**: the model is too simple to follow the pattern. It is wrong on the examples it learned from **and** on new ones, by about the same amount. A student who answers "C" to every question of a test scores badly on the practice test and on the real one.
- **Overfitting**: the model is so flexible that it learns the accidents of its training examples, their noise, as if they were the pattern. It is excellent on the examples it learned from and much worse on new ones. A student who memorized the answers of last year's practice test scores 100% on it and fails the real test.

Both are read from two numbers: the error on the **training set** (the examples the model learned from) and the error on the **validation set** (examples kept aside, never used to learn). Their difference has a name:

> generalization gap = validation error − training error

Read it as "the generalization gap is the error on new examples minus the error on the examples the model learned from". **Generalization** is doing well on examples you have not seen. **Worked example** from the shop (part 8): the model "copy the delivery time of the single most similar past order" had a training RMSE of 0.296 days and a validation RMSE of 12.365 days: a gap of 12.365 − 0.296 = **12.069 days**. It remembered, it did not learn.

Which of the two you get depends on the **capacity** of the model: how many different shapes it can take. A straight line has little capacity: it can only tilt and move. A polynomial of degree 15 can bend 14 times and pass near almost any 20 points. More inputs, more weights, deeper trees and a smaller price on the weights all add capacity. The art is to give the model enough capacity for the pattern and not enough for the noise.

### 2. A curve whose truth we know

On real data nobody knows the truth, so we cannot say how much of an error is the model's fault. So we start with a made-up problem where we choose the truth ourselves:

> y = sin(2πx) + noise

Read it as "y is the sine of two pi times x, plus a random number". **sin(2πx)** is one smooth wave: 0 at x = 0, up to 1 at x = 0.25, down to −1 at x = 0.75, back to 0 at x = 1. The **noise** is a random number from a bell curve with a spread (standard deviation) of 0.3: a measurement that is never exact. Its variance is 0.3² = **0.09**. Because the noise cannot be predicted from x by any model, **0.09 is the smallest MSE any model can reach** on fresh points: the **noise floor**.

A **training set** is 20 inputs at equal steps from 0 to 1 (0, 1/19, 2/19, …, 1) with their noisy y (seed 0); the **validation set** is 201 fresh points at equal steps with their own noise (seed 1). We fit polynomials of degree 0 (always the average) to 15 by least squares, with our `LinearRegression` of 'Linear regression in one formula' on the columns u, u², …, u^d, where u = 2x − 1 keeps every power between −1 and 1 (so that u¹⁵ does not become a tiny number next to u). Lab part 0:

| Degree | Training MSE | Validation MSE | Gap |
|---|---|---|---|
| 0 (the average) | 0.7228 | 0.5772 | −0.1457 |
| 1 (a straight line) | 0.4294 | 0.2802 | −0.1492 |
| 3 | 0.0471 | 0.1092 | +0.0621 |
| 7 (lowest validation MSE) | 0.0319 | **0.1065** | +0.0746 |
| 11 | 0.0200 | 0.1360 | +0.1160 |
| 15 | **0.0125** | **0.4768** | +0.4643 |

The same as a picture (lab part 0; `t` is the training MSE, `v` the validation MSE, `*` both in one place):

```
     0.60 |  *
     0.55 |
     0.49 |                                                                             v
     0.44 |       t    t
     0.38 |
     0.33 |
     0.27 |       v    v
     0.22 |
     0.16 |                                                                        v
     0.11 |                 v    v    v    v    v    v    v    v    v    v    v
     0.05 |                 t    t    t    t    t    t    t
     0.00 |                                                    t    t    t    t    t    t
          +--------------------------------------------------------------------------------
             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15
                                             degree
```

A picture of error against capacity is called a **validation curve**. Read it from left to right:

- **Left (degree 0 to 2): both errors are high.** A line cannot follow a wave. Underfitting.
- **Middle (degree 3 to 10): validation near its lowest**, about 0.11, a little above the floor of 0.09.
- **Right (degree 11 to 15): the training error keeps falling, to 0.0125, far below the noise floor of 0.09, while the validation error climbs to 0.4768.** A training error below the noise floor is the alarm bell: the curve has learned noise, because no honest model can predict noise. Overfitting.

**One training set is one draw of luck.** In this particular set (seed 0) the noise happened to be large, so even the straight line scores worse on its own 20 points (0.4294) than on the 201 validation points (0.2802), and the lowest validation error falls at degree 7. With 20 examples, one draw says little. The next part removes the luck: it draws 2,000 training sets.

### 3. Bias and variance: two questions about many training sets

Imagine you could collect a new training set again and again from the same world, and learn the same kind of model on each. You would get a different curve each time, because each set has different noise. Two questions describe that crowd of curves:

- **Where do they land on average?** The average of all the curves, compared with the truth: that is the **bias**. A model that is too simple misses the truth in the same direction every time, however many sets you average.
- **How much do they scatter?** How far each curve wanders from the average curve: that is the **variance**. A model that is too flexible follows the noise of its own set, so every set gives a different curve.

The everyday picture is a **dartboard**. A player whose darts all land close together but to the left of the bullseye has high bias and low variance. A player whose darts land all around the bullseye, on average in the middle, has low bias and high variance. You want darts close together **and** in the middle.

> bias²(x) = (average prediction at x − truth at x)²

Read it as "the bias squared at an input x is the average prediction at x, over all the training sets, minus the truth at x, squared".

> variance(x) = average over the training sets of (prediction at x − average prediction at x)²

Read it as "the variance at x is the average squared distance of each set's prediction from the average prediction". Both are then averaged over all the inputs x of the validation points.

**Worked example** from lab part 1 (2,000 training sets of 20 points, seed 102), at the right end of the wave, x = 1, where the truth is sin(2π) = 0:

| Model | Average of the 2,000 predictions at x = 1 | 90% of the predictions between | Bias² at x = 1 | What it means |
|---|---|---|---|---|
| straight line (degree 1) | −0.811 | −1.018 and −0.601 | (−0.811 − 0)² = 0.658 | always wrong the same way, little scatter: high bias |
| degree 15 | −0.000 | −0.498 and +0.478 | (0.000 − 0)² ≈ 0 | right on average, scattered: high variance |

The straight line's darts land in a tight group, far from the bullseye. The degree-15 curves land around the bullseye, all over the board.

**A warning about the word.** "Bias" here, the statistical bias, is not the **bias** of a line in 'Linear regression in one formula' (the starting number b, also called the intercept). Same word, two meanings; say "intercept" for the second one in an interview when the two could be confused.

### 4. The formula that adds them up

For any model, at any input, the expected squared error on a fresh example splits exactly into three parts:

> expected error = bias² + variance + noise

Read it as "the error you can expect on a new example is the bias squared plus the variance plus the noise". **Expected** means averaged over all the training sets you might have drawn and over the noise of the new example. The three parts are separate, and their cross terms average to zero: the noise of the new example has nothing to do with the training set, and the scatter of the curves is measured around their own average. Only the bias² and the variance belong to the model; the noise (0.09 here) belongs to the world, and no model removes it.

Lab part 1 measured each part from the 2,000 curves, and separately the expected error itself, as the MSE of every curve against fresh noisy points, averaged:

| Degree | Training MSE | Test MSE, measured | Bias² | Variance | Noise | Bias² + variance + noise |
|---|---|---|---|---|---|---|
| 0 | 0.5645 | 0.5914 | 0.4975 | 0.0046 | 0.09 | 0.5921 |
| 1 | 0.3115 | 0.3052 | 0.2055 | 0.0084 | 0.09 | 0.3039 |
| 3 | 0.0784 | **0.1113** | 0.0052 | 0.0157 | 0.09 | 0.1109 |
| 5 | 0.0633 | 0.1132 | 0.0000 | 0.0233 | 0.09 | 0.1134 |
| 10 | 0.0400 | 0.1390 | 0.0000 | 0.0488 | 0.09 | 0.1388 |
| 13 | 0.0271 | 0.2049 | 0.0001 | 0.1145 | 0.09 | 0.2046 |
| 14 | 0.0224 | 0.3330 | 0.0002 | 0.2424 | 0.09 | 0.3326 |
| 15 | 0.0184 | 0.9762 | 0.0009 | 0.8840 | 0.09 | 0.9748 |

**Read the formula with numbers.** Degree 15: 0.0009 + 0.8840 + 0.09 = **0.9749**, and the measured test MSE was **0.9762**. Degree 1: 0.2055 + 0.0084 + 0.09 = **0.3039**, measured **0.3052**. The small differences are the luck of 2,000 sets instead of infinitely many.

The two parts as a picture (lab part 1; `b` is the bias², `v` the variance, `^` above the top of the picture):

```
     0.30 |  ^                                                                          ^
     0.27 |
     0.23 |                                                                        v
     0.20 |       b    b
     0.17 |
     0.13 |
     0.10 |                                                                   v
     0.07 |                                                         v    v
     0.03 |                      v    v    v    v    v    v    v
     0.00 |  v    v    v    *    b    b    b    b    b    b    b    b    b    b    b    b
          +--------------------------------------------------------------------------------
             0    1    2    3    4    5    6    7    8    9   10   11   12   13   14   15
```

As the degree goes up, the bias² falls (0.4975 → 0.2055 → 0.0052 → 0) and the variance rises (0.0046 → 0.0157 → 0.0488 → 0.8840). This is the **bias–variance trade-off**: capacity that removes bias adds variance, so the expected error is lowest in the middle, here at degree 3 (0.1113), where the sum of the two is smallest. A cubic has enough bends for one wave.

**Why the training error lies.** The training MSE falls at every step to the right (0.5645 → 0.0184), because a more flexible curve can always pass closer to its own points. It measures how well the model **remembers**, never how well it **generalizes**: it cannot pick the degree.

### 5. Learning curves: error against the size of the training set

The second kind of curve keeps the model fixed and grows the training set. A **learning curve** draws the training error and the validation error against the number of training examples. Lab part 2 (500 training sets per size, seed 2):

| Training size | Degree 1: training | test | Degree 15: training | test |
|---|---|---|---|---|
| 20 | 0.3150 | 0.3042 | 0.0178 | **0.9673** |
| 40 | 0.2995 | 0.2943 | 0.0541 | 0.1263 |
| 80 | 0.2940 | 0.2915 | 0.0713 | 0.1085 |
| 160 | 0.2878 | 0.2909 | 0.0808 | 0.1001 |
| 1,280 | 0.2866 | **0.2898** | 0.0890 | **0.0916** |

```
   degree 1 (t = training MSE, v = test MSE)          degree 15
     0.40 |                                       0.40 |  ^
     0.35 |                                       0.35 |
     0.30 |  *    *    *    *    *    *    *      0.30 |
     0.25 |                                       0.25 |
     0.20 |                                       0.20 |
     0.15 |                                       0.15 |       v
     0.10 |                                       0.10 |            v    *    *    *    *
     0.05 |                                       0.05 |       t    t
     0.00 |                                       0.00 |  t
          +------------------------------------        +-----------------------------------
            20   40   80   160  320  640 1280            20   40   80   160  320  640 1280
```

The two shapes to remember:

- **High bias (degree 1): the two curves meet early, high up, and stay there.** From 160 points on, training and test differ by 0.003 and both sit at about 0.29 = bias² 0.20 + noise 0.09. With 64 times more data (20 → 1,280), the test MSE improved from 0.3042 to 0.2898, and the bias² stayed at 0.1996: **more data does not cure bias**. A line stays a line.
- **High variance (degree 15): a wide gap that closes as the data grows.** At 20 points the training MSE is 0.0178 and the test 0.9673; at 40, already 0.1263; at 1,280 the two meet at 0.09, the noise floor, and the variance has fallen from 0.8748 to 0.0013. **More data cures variance**: with many points, the noise of each one is outvoted by its neighbours.

**Equal steps or random places?** Our inputs sit at equal steps. When the 20 inputs are drawn at random places instead, some gaps between them are wide, and a curve of degree 15 that must pass near every point shoots off inside a gap: lab part 4 measured a validation MSE of **113,900,000** with 20 random inputs, 48,150 with 40, 3.686 with 80, and 0.0795 with 1,280. Variance is worst where the data is thinnest.

### 6. Reading two numbers: what is wrong, and what to try next

"High" and "low" need a yardstick. Compare the errors with two references: the **baseline**, a model with no capacity at all (always the average: MSE 0.5914 on the wave, RMSE 9.96 days on the shop), and the **best you can hope for**, the noise floor (0.09 on the wave; on real data unknown, so people use the best model anyone has built, or how well a person does the task). Then:

| Training error | Validation error | Gap | Diagnosis | What to try next |
|---|---|---|---|---|
| high, far above the best you can hope for | about the same | small | **high bias**, underfitting | more capacity: a more flexible model, better or more inputs (features, the input columns), a smaller price on the weights, train longer |
| low | much higher | large | **high variance**, overfitting | more training data, a price on the weights (L2, L1), fewer inputs or a simpler model, early stopping, averaging many models |
| high | much higher still | large | **both** | first the bias (a model that cannot fit its own data cannot generalize), then the variance |
| low | about the same, near the best you can hope for | small | **fine** | stop; open the test once |

What each fix did, measured on the wave:

| Fix | Case | Before → after (test MSE) |
|---|---|---|
| 64 times more data (20 → 1,280 points) | high variance, degree 15 | 0.9673 → 0.0916 |
| 64 times more data | high bias, degree 1 | 0.3042 → 0.2898 (bias² stays 0.20) |
| more capacity (degree 1 → 3) | high bias | 0.3052 → 0.1113 |
| less capacity (degree 15 → 3) | high variance | 0.9762 → 0.1113 |
| an L2 price λ = 0.001 on degree 15 | high variance | 0.9447 → 0.1219 (part 7) |

Two more fixes have names to know. **Early stopping** walks down the loss while watching the validation error and stops when it starts to rise, keeping the best weights: a guard for models with many weights. 'Drill: logistic regression from a blank file' tried it on four weights and 62,293 orders, where there was nothing to overfit, and it only cost the rows held back (test log loss 0.171411 against 0.168915); later phases use it on neural networks ('Dropout and other brakes'). **Averaging many models**, each learned on a different sample, keeps the bias and divides the variance: the idea of 'A forest of random trees'.

### 7. A price on the weights against variance

The ridge price of 'Regularization: L1 and L2' (loss = MSE + λ × the sum of the squared weights, the intercept free, inputs standardized) makes large weights expensive, so the wild bends of a degree-15 curve cost too much. It lowers the capacity smoothly, without changing the degree. Lab part 3, degree 15 on 20 points, 2,000 training sets per λ (seed 3), with our `Ridge`:

| λ | Training MSE | Test MSE | Bias² | Variance |
|---|---|---|---|---|
| 0 (plain) | 0.0176 | 0.9447 | 0.0001 | 0.8533 |
| 0.000001 | 0.0363 | 0.1492 | 0.0000 | 0.0592 |
| 0.0001 | 0.0446 | 0.1279 | 0.0001 | 0.0375 |
| 0.001 | 0.0512 | **0.1219** | 0.0010 | 0.0309 |
| 0.01 | 0.0669 | 0.1236 | 0.0103 | 0.0232 |
| 0.1 | 0.1361 | 0.1816 | 0.0760 | 0.0158 |
| 1 | 0.3213 | 0.3611 | 0.2611 | 0.0095 |

Read it from the top. A tiny price, one millionth, already cuts the variance from 0.8533 to 0.0592: the wildest bends were the most expensive. Up to λ = 0.001 the variance falls faster than the bias rises, and the test MSE reaches 0.1219. From λ = 0.1 on, the price flattens the wave itself (bias² 0.0760, then 0.2611): the model is too simple again. The same trade-off as the degree, on a dial instead of a staircase. That is why λ is chosen on validation data, as 'Regularization: L1 and L2' did on May.

### 8. On the shop: the delivery times

Now the real data, where the truth is unknown. The target is the delivery time in days of 'Linear regression in one formula'. The inputs are the distance (km), the weight (kg) and the promised days. We use only the **77,453 training orders** bought before 1 June 2018; the test orders stay closed. Their delivery times have a long tail: median 11.2 days, 99th percentile 47.8, longest 209.6.

To isolate the capacity, the validation set is drawn **at random** from the training orders: 20% to validate on, 80% (61,963 orders) to learn from, five times with seeds 0 to 4, and the RMSEs are averaged. (A random split mixes the months. That is fine for this question, and wrong for a final score of time-ordered data: part 10 and 'An honest exam: validation'.)

The models, from the least capacity to the most:

- **The average:** always the average delivery time of the learning orders.
- **The line:** our `LinearRegression` on the three standardized inputs.
- **k nearest neighbours** (scikit-learn's `KNeighborsRegressor`): to predict an order, find the k learning orders whose inputs are closest (the nearest neighbours of 'Search by meaning in NumPy', with the straight-line distance on the three standardized inputs), and predict the average of their delivery times. With k = 1000 the prediction is a broad local average, smooth and stable; with k = 1 it copies one order. Capacity grows as k shrinks: think of it as 1 ÷ k. (Trees, the usual flexible model for tables, come in 'A decision tree: the best question'; their depth plays the same role as 1 ÷ k.)

Lab part 5:

| Model | Training RMSE | Validation RMSE | Gap |
|---|---|---|---|
| average | 10.026 | 9.959 | −0.067 |
| line | 9.005 | 8.952 | −0.053 |
| k = 1000 | 8.927 | 8.872 | −0.054 |
| k = 300 | 8.892 | **8.860** | −0.032 |
| k = 100 | 8.849 | 8.875 | +0.025 |
| k = 30 | 8.734 | 8.965 | +0.231 |
| k = 10 | 8.414 | 9.251 | +0.837 |
| k = 3 | 7.216 | 10.165 | +2.949 |
| k = 1 | **0.296** | **12.365** | +12.069 |

```
    13.00 |
    12.50 |                                          v
    12.00 |
    11.50 |
    11.00 |
    10.50 |
    10.00 |  *                                  v
     9.50 |                                v
     9.00 |       *    *    *    *    v
     8.50 |                           t    t
     8.00 |
     7.50 |
     7.00 |                                     t
     6.50 |
     6.00 |                                          _
          +---------------------------------------------
            avg  line k=1k k=300k=100k=30 k=10 k=3  k=1
```

(`t` training RMSE, `v` validation RMSE, `*` both, `_` below the bottom of the picture: the training RMSE of k = 1, 0.296.)

**Reading it with the table of part 6:**

- **k = 1 to 10: high variance.** Training 0.296, validation 12.365. Each order is its own nearest neighbour among the learning orders, so k = 1 has almost no training error (only orders with exactly the same inputs and different times differ); on new orders it copies the luck of one past parcel. Fix: more neighbours, that is less capacity.
- **The average: high bias.** 10.0 and 9.96, close, and the worst validation of the sensible models.
- **The line: a little bias.** 9.005 and 8.952, close; the best k (300) does 0.09 days better on validation, so a flexible model finds a little shape the line misses (the bend of the distance that 'What a straight line assumes' found).
- **Most of the error is noise.** Even the best model is wrong by about 8.9 days, while the average is wrong by 9.96. In squared errors, the best model removes only about a fifth of the average's error: 1 − 8.860² ÷ 9.959² = 0.21. What is left is the parcel's luck, as far as these three inputs can see: the weather, the carrier, a strike, a customer who was not at home. No capacity and no amount of orders removes it. For the shop, the honest answer to "what next?" is **new information**: inputs that know about the carrier, the region or the season. More rows or more flexibility would not move 8.9 much.

scikit-learn's `validation_curve` with the same split (seed 0) gave the same numbers to three decimals: training 8.876 and validation 8.767 for k = 100, 0.317 and 12.463 for k = 1 (lab, the check after part 5).

### 9. Learning curves on the shop

The same models learned from the first 100, 300, …, 61,963 orders of the shuffled learning part, validated on the same 20% (lab part 6, averages of the five splits):

| Orders learned from | Line: training | validation | k = 5: training | validation | k = 100: training | validation |
|---|---|---|---|---|---|---|
| 100 | 7.198 | 9.242 | 6.515 | 9.564 | 8.497 | 10.003 |
| 1,000 | 8.477 | 8.985 | 7.566 | 9.606 | 8.448 | 8.971 |
| 3,000 | 9.026 | 8.960 | 7.955 | 9.714 | 8.900 | 8.941 |
| 61,963 | 9.005 | **8.952** | 7.923 | **9.648** | 8.849 | **8.875** |

```
   line (t = training, v = validation)                 k = 5
    11.00 |                                     11.00 |
    10.50 |                                     10.50 |
    10.00 |                                     10.00 |
     9.50 |                                      9.50 |  v    v    v    v    v    v    v
     9.00 |  v    v    v    *    *    *    *      9.00 |
     8.50 |       t    t                          8.50 |
     8.00 |                                      8.00 |                 t    t    t    t
     7.50 |                                      7.50 |       t    t
     7.00 |  t                                   7.00 |
     6.50 |                                      6.50 |  t
     6.00 |                                      6.00 |
          +-----------------------------------         +-----------------------------------
            0.1  0.3   1    3   10   30   62             0.1  0.3   1    3   10   30   62
                 thousands of orders                          thousands of orders
```

**The line** is the textbook high-bias shape: from 100 orders the gap closes, and from 3,000 on the two curves sit together near 9.0. Twenty times more orders after that changed the validation RMSE by 0.008 days. The line has learned all it can.

**k = 5 never closes its gap.** From 1,000 to 61,963 orders the gap stays between 1.7 and 2.1 days and the validation RMSE near 9.65. More data did not cure this variance. The reason: k nearest neighbours with a fixed k always predict from 5 parcels, however many orders it holds; more data only makes those 5 closer. Its capacity grows with the data. The prediction keeps the noise of an average of 5 values, and the spread of an average of k values is the spread of one divided by √k ('Batches, noise and bumpy ground'), so its variance is the noise variance ÷ 5:

> expected MSE of k neighbours ≈ noise variance × (1 + 1 ÷ k)

Read it as "the expected squared error is about the noise variance times one plus one over k" (when the k neighbours are close enough to have the same true delivery time). With the noise variance estimated by the best validation RMSE, 8.86² = 78.5 days²: 78.5 × (1 + 1/5) = 94.2, whose square root is **9.71** days; measured: **9.648**. With k = 100 the extra part is a hundredth, and indeed k = 100 closes its gap (0.025 days at 61,963 orders). For nearest neighbours the cure for variance is a larger k, not more rows.

### 10. When the validation month is different

Earlier pages validated by time: learn on the orders before May 2018, score on May. Lab part 7 did that with the same models:

| Model | Training RMSE (before May) | May RMSE | Gap |
|---|---|---|---|
| average | 10.160 | 8.334 | −1.825 |
| line | 9.160 | 7.038 | −2.121 |
| k = 100 | 8.997 | 7.004 | −1.993 |
| k = 1 | 0.283 | 12.036 | +11.753 |

The gap of the simple models is now about **−2 days**: every model scores better on May than on the orders it learned from. That is not a model that generalizes "better than perfectly". **May was an easier month** for everybody: even the average, which has no capacity at all, drops from 10.16 to 8.33. A gap measured on a different period mixes two things: overfitting, and how much the world changed (the drift of 'What a straight line assumes': delivery times that change slowly from month to month). So compare each model with the baseline on the **same** rows (on May, the line is 1.30 days better than the average) and read k = 1's gap (+11.75) as overfitting only because it is far beyond what May explains. How to split honestly when time, sellers or customers repeat is the subject of 'An honest exam: validation'. A validation score that is **too good** for its training score is also the first sign of a leak, the subject of 'Leakage: when the answer hides in the data'.

### 11. Two names to know

- **Double descent.** The U-shape of part 4 is the classic picture. With models that have far more weights than examples, such as large neural networks, the test error can rise near the point where the model first fits every training example exactly, and then **fall again** as the model grows further. Our polynomials stop at 16 numbers for 20 points, so this page does not show it; 'Strange curves: double descent and grokking' does.
- **Irreducible error** is another name for the noise part: the error left when bias and variance are both zero. On the wave it is 0.09; on the shop it is most of the 8.9 days.

### Key terms

| Term | Meaning |
|---|---|
| **Underfitting** | A model too simple for the pattern: high error on the training set and about the same on new data (the straight line on the wave: 0.3115 and 0.3052) |
| **Overfitting** | A model that learns the noise of its training examples: low training error, much higher error on new data (degree 15: 0.0184 and 0.9762) |
| **Generalization gap** | Validation error − training error; 12.069 days for one nearest neighbour on the shop |
| **Model capacity** | How many different shapes a model can take: the degree of a polynomial, 1 ÷ k for nearest neighbours, the depth of a tree; a price on the weights lowers it |
| **Bias (statistical)** | How far the average prediction over many training sets is from the truth; bias² is its square, averaged over the inputs (not the intercept of a line) |
| **Variance (of a model)** | How much the predictions of models learned on different training sets scatter around their average |
| **Noise, irreducible error** | The part of the target no model can predict from the inputs; its variance is the floor of the expected error (0.09 on the wave) |
| **Bias–variance decomposition** | Expected error = bias² + variance + noise (degree 15: 0.0009 + 0.8840 + 0.09 = 0.9749, measured 0.9762) |
| **Bias–variance trade-off** | More capacity lowers the bias and raises the variance, so the expected error is lowest in between |
| **Validation curve** | Training and validation error against capacity (degree, k, λ); scikit-learn's `validation_curve` |
| **Learning curve** | Training and validation error against the number of training examples; scikit-learn's `learning_curve` |
| **k nearest neighbours (regression)** | Predict the average target of the k training examples closest to the new one; small k = high capacity |
| **Early stopping** | Stop the walk downhill when the validation error stops improving, and keep the best weights |
| **Double descent** | In models with far more weights than examples, the test error can fall again after the point where the model fits every training example |

### Common mistakes

- Choosing the model by its training error. It falls with every bit of capacity (0.5645 → 0.0184 on the wave) and measures memory, not generalization.
- Calling "low training error, high validation error" a bias problem and adding features or capacity. That adds variance; the fix is data, a price, or less capacity.
- Collecting more data for a high-bias model. Sixty-four times more points moved the straight line's test MSE from 0.3042 to 0.2898; the bias² stayed at 0.20.
- Reading a negative gap as a model that generalizes better than it learns. On May every model, the average included, scored about 2 days better: the month was easier.
- Judging "high" and "low" without a yardstick. Compare with the baseline (9.96 days on the shop) and the best you can hope for; an RMSE of 8.9 days is high, and most of it is noise.
- Expecting more rows to fix nearest neighbours with a small k: k = 5 kept a gap of 1.7 to 2.1 days from 1,000 to 61,963 orders. Raise k.
- Confusing the statistical bias with the bias (intercept) of a line, and the variance of a model with the variance of a column.
- Reading one small training set as the truth. On one set of 20 points the line scored worse on its training points than on the validation points; the average of 2,000 sets told the real story.
- Tuning the capacity (degree, k, λ) on the test set. It is a setting: choose it on validation data, open the test once.

### Read more

- scikit-learn user guide, [*Validation curves: plotting scores to evaluate models*](https://scikit-learn.org/stable/modules/learning_curve.html), with the documentation of [*validation_curve*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.validation_curve.html) and [*learning_curve*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.learning_curve.html) (`train_sizes`, `cv`, `shuffle`), and [*KNeighborsRegressor*](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.KNeighborsRegressor.html).
- Pedro Domingos, [*A few useful things to know about machine learning*](https://homes.cs.washington.edu/~pedrod/papers/cacm12.pdf), Communications of the ACM 55(10), 2012: the section "Overfitting has many faces" has the dartboard and the bias and variance of 'How to read a paper'.
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (free PDF), chapter 7: the decomposition with formulas, and the error of k nearest neighbours, σ² + σ² ÷ k + bias².
- Stuart Geman, Elie Bienenstock and René Doursat, *Neural networks and the bias/variance dilemma*, Neural Computation 4(1), 1992: the paper that made the trade-off a household name.
- Mikhail Belkin, Daniel Hsu, Siyuan Ma and Soumik Mandal, [*Reconciling modern machine-learning practice and the classical bias–variance trade-off*](https://arxiv.org/abs/1812.11118), PNAS 2019: double descent.
- Google's Machine Learning Crash Course, [*Overfitting*](https://developers.google.com/machine-learning/crash-course/overfitting/overfitting) and [*Interpreting loss curves*](https://developers.google.com/machine-learning/crash-course/overfitting/interpreting-loss-curves).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012): a model that looks too good on validation is more often leaking than generalizing; it comes back in 'Leakage: when the answer hides in the data'.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 1, 2 and 4 use only made-up data; step 3 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab**: you run an experiment and read its results. The script is [`labs/102-overfitting-bias-and-variance/bias_variance.py`](../../labs/102-overfitting-bias-and-variance/bias_variance.py) (`labs/` holds the course's experiments, one folder per iteration). Open it while it runs: its top lists the parts and explains every word, and every function says what goes in and what comes out. It uses the finished code of the course: `LinearRegression` and `Ridge` from `src/scratch/linear/` (the library of models written by hand in 'Lines and curves: linear models by hand'), the delivery times of `src/orbit/models/delivery/duration.py`, and scikit-learn's `KNeighborsRegressor`, `validation_curve` and `learning_curve`.

### 1. The wave: one set, then two thousand (2 min)

```bash
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py wave
```

It takes about 10 seconds and prints parts 0 to 4. What it printed on our server (shortened; the full output is in [`results.md`](../../labs/102-overfitting-bias-and-variance/results.md)):

```
0. The made-up wave: y = sin(2πx) + noise (spread 0.3); polynomials of degree 0 to 15
   degree  training MSE  validation MSE  gap
        1        0.4294          0.2802  -0.1492
        3        0.0471          0.1092  +0.0621
       15        0.0125          0.4768  +0.4643

1. Bias² + variance + noise: 2,000 fresh training sets of 20 inputs, noise spread 0.3 (seed 102)
   degree  training MSE  test MSE  bias²    variance  noise  bias²+var+noise
        1        0.3115    0.3052  0.2055   0.0084    0.09   0.3039
           at x = 1.000 (truth -0.000): average prediction -0.811, 90% of the curves between -1.018 and -0.601
        3        0.0784    0.1113  0.0052   0.0157    0.09   0.1109
       15        0.0184    0.9762  0.0009   0.8840    0.09   0.9748
           at x = 1.000 (truth -0.000): average prediction -0.000, 90% of the curves between -0.498 and +0.478
   lowest test MSE at degree 3: 0.1113

2. Learning curves on the wave: 500 training sets per size (seed 2)
   degree 15:  size  training MSE  test MSE  gap     bias²   variance
                20       0.0178    0.9673  +0.9495  0.0003  0.8748
              1280       0.0890    0.0916  +0.0026  0.0000  0.0013

3. Degree 15 on 20 inputs with an L2 price λ (our Ridge; 2,000 sets per λ, seed 3)
   0.001           0.0512    0.1219  0.0010  0.0309

4. The reference: scikit-learn's validation_curve and learning_curve
   validation_curve, degrees 1-15: largest difference from part 0 = 1.4e-11
   learning_curve, degree 1: ... largest difference from our loop 5.6e-17
```

What to look at:

- **Part 0:** one set of 20 points. The training MSE falls at every degree; the validation MSE has a valley and climbs at the right.
- **Part 1:** the last column, bias² + variance + noise, next to the measured test MSE: they agree to about 0.001 at every degree.
- **Part 2:** degree 1's curves meet at 0.29 and stay; degree 15's gap closes from 0.95 to 0.003.
- **Part 4:** scikit-learn's `validation_curve` and `learning_curve`, given our split as `cv=[(training rows, validation rows)]` (one split instead of folds) and `scoring="neg_mean_squared_error"` (scikit-learn always makes a score larger-is-better, so it returns −MSE), give our numbers to the last digit. Our loop is the same computation, written out.

### 2. Read the decomposition (2 min)

In the part 1 table of the full output, find the row of the lowest test MSE (degree 3) and write down three things:

1. Where does the bias² become 0.0000 (degree 5)? From there on, every extra degree only adds variance.
2. At degree 13 the variance (0.1145) passes the noise (0.09). From there on, the model's own scatter is a bigger error than the world's noise.
3. The training MSE of degree 15 (0.0184) is below the noise floor (0.09). Explain to yourself, in one sentence, why that is impossible for a model that learned only the wave.

### 3. The shop: from k = 1000 to k = 1 (3 min)

```bash
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py shop
```

About 90 seconds (most of it nearest neighbours on 61,963 orders, five times). What it printed on our server (shortened):

```
5. The shop: 77,453 training orders (bought before 1 June 2018), inputs ['distance_km', 'weight_kg', 'promised_days']
   delivery days: median 11.2, 99th percentile 47.8, longest 209.6
   model         training RMSE  validation RMSE  gap     validation RMSE of each split
   average              10.026            9.959  -0.067  9.87 10.22 9.93 9.87 9.91
   line                  9.005            8.952  -0.053  8.83 9.20 8.93 8.86 8.94
   k = 300               8.892            8.860  -0.032  8.75 9.12 8.83 8.75 8.85
   k = 1                 0.296           12.365  +12.069  12.46 12.32 12.24 12.41 12.40

6. Learning curves on the shop: learn from the first n orders of a shuffled 80%
   k = 5:
      orders  training RMSE  validation RMSE  gap
       1,000          7.566            9.606  +2.040
      61,963          7.923            9.648  +1.725

7. Validated by time instead: learn on the orders before 1 May 2018, score on May
   model      training RMSE  May RMSE  gap
   average           10.160     8.334  -1.825
   line               9.160      7.038  -2.121
```

What to look at:

- **Part 5:** the last five columns, the validation RMSE of each split. They move by about 0.35 days between splits (9.87 to 10.22 for the average), more than the differences between the middle models. That is why the lab averages five splits: with heavy tails (a parcel of 209 days), one split of 15,490 orders is noisy.
- **Part 6:** the line's curves meet by 3,000 orders; k = 5's gap never closes; k = 100's does.
- **Part 7:** the negative gaps of theory part 10.

We ran the script three times: every number was the same except the timings (every random step has a fixed seed).

### 4. Change one setting yourself (2 min)

Part 1 alone, with 40 points per training set instead of 20. Before you run it, write down your guess: what happens to the variance of degree 15, to the bias² of degree 1, and to the best degree?

```bash
uv run python labs/102-overfitting-bias-and-variance/bias_variance.py bias --n-train 40
```

(`bias` runs only part 1; `--n-train` sets the number of points per training set, `--noise` the spread of the noise.) Compare with your guess in [Answers: practice](#answers-practice). Then try `--noise 0.1` (a quieter world): which part of the formula moves, and which stays?

### What you built

- A lab that makes underfitting and overfitting on purpose on a wave whose truth is known, splits the error into bias², variance and noise by refitting on 2,000 training sets, draws the validation curve and the learning curves as text, shows a ridge price trading variance for bias, and checks the loops against scikit-learn: [`labs/102-overfitting-bias-and-variance/bias_variance.py`](../../labs/102-overfitting-bias-and-variance/bias_variance.py), with every number in [`results.md`](../../labs/102-overfitting-bias-and-variance/results.md)
- The same reading on Orbit's delivery times: the average and the line (bias), k nearest neighbours from k = 1000 to 1 (variance), learning curves from 100 to 61,963 orders, and the negative gap of a validation month that is easier
- An answer for Tomás: "Model one, perfect on the trips it learned and poor on new ones, has high variance: give it more trips, a price on its weights, or less flexibility, and stop it early. Model two, equally mediocre on both, has high bias: more trips will not help; give it more capacity or, better, new information about the trips. Before either, compare both with always predicting the average, on the same trips, from the same weeks."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **training error** is measured on the examples the model learned from, the **validation error** on examples kept aside; the **gap** is validation − training; **bias²** is how far the average prediction over many training sets is from the truth, **variance** how much the predictions scatter around that average, **noise** what no model can predict (0.09 on the wave); **capacity** is how many shapes a model can take.

**1.** On the wave, degree 15 on 20 points had an average training MSE of 0.0184 and a test MSE of 0.9762. What is the diagnosis?

- A. High variance (overfitting): excellent on its own points, far worse on new ones, a huge gap; and a training error below the noise floor of 0.09 means it learned noise
- B. High bias: the curve is too simple for the wave
- C. A healthy model: a low training error is the goal
- D. The noise is too large for any model

**Your answer:**

**2.** On the wave, the straight line had an average training MSE of 0.3115 and a test MSE of 0.3052, with the noise floor at 0.09. What is the diagnosis?

- A. High variance, because the test error is high
- B. Overfitting, because the training error is not zero
- C. High bias (underfitting): both errors are high and close together, far above the noise floor
- D. Nothing is wrong, because the gap is almost zero

**Your answer:**

**3.** For degree 15, the lab measured bias² 0.0009 and variance 0.8840, with noise 0.09. What expected test error does the decomposition give?

- A. 0.975
- B. 1.065
- C. 1.768
- D. 1.884

**Your answer:**

**4.** On the shop, the line learned from 3,000 orders had training RMSE 9.026 and validation 8.960; from 61,963 orders, 9.005 and 8.952. Orbit offers to collect twice as many orders. What will that do for the line?

- A. Cut the validation RMSE in half
- B. Open a gap, because more data makes models overfit
- C. Almost nothing: the two curves have already met; what is left is bias and noise, and the next step is new information (inputs) or more capacity
- D. Lower the training RMSE to 0

**Your answer:**

**5.** k nearest neighbours with k = 5 kept a gap of 1.7 to 2.1 days from 1,000 to 61,963 orders, and its validation RMSE stayed near 9.65. Why did more data not close the gap?

- A. The validation orders were different each time
- B. Nearest neighbours cannot be trained on more than 1,000 orders
- C. Because the delivery times have a long tail, which only affects k = 5
- D. With a fixed k, every prediction is an average of 5 parcels however many orders there are, so it keeps the noise of 5 values (noise variance ÷ 5); more data only brings the 5 closer. A larger k is the cure: k = 100 closed its gap

**Your answer:**

**6.** On degree 15 with 20 points, ridge λ = 0.001 gave test MSE 0.1219 (variance 0.0309, bias² 0.0010) against 0.9447 (variance 0.8533) without a price; λ = 1 gave 0.3611 (bias² 0.2611). What does this show?

- A. The price trades variance for bias: a small one removes the wild bends and most of the variance; a large one flattens the wave and brings back high bias
- B. Any price makes the model better, the larger the better
- C. The price lowers the bias and leaves the variance
- D. Ridge only helps when there are many points

**Your answer:**

**7.** Validated by time (learn before May 2018, score on May), the line had training RMSE 9.160 and May RMSE 7.038: a gap of −2.12 days. The average had −1.83. What is the right reading?

- A. The line generalizes better than perfectly
- B. The line underfits, so the gap is negative
- C. The May orders leaked into training
- D. May was an easier month for every model, the average included, so the gap mixes overfitting with how much the world changed; compare models with the baseline on the same rows

**Your answer:**

**8.** On the shop, one nearest neighbour (k = 1) had a training RMSE of 0.296 days and a validation RMSE of 12.365. Why is its training error almost zero?

- A. The delivery times of the learning orders are all the same
- B. Each learning order is its own nearest neighbour, so k = 1 predicts its own delivery time: it remembers, and only orders with exactly the same inputs and different times leave any error
- C. The line was used for the training error
- D. scikit-learn sets the training error of k = 1 to 0

**Your answer:**

**9.** Your model has a training error and a validation error that are close together and both far worse than what a good model reaches. Which plan fits?

- A. Collect more data first
- B. Add capacity or information: a more flexible model, more or better inputs, a smaller price on the weights, train longer
- C. Add a larger price on the weights
- D. Stop training earlier

**Your answer:**

**10.** Why could the lab compute the bias² and the variance exactly on the wave, but only estimate a training and a validation error on the shop?

- A. The shop has too many orders for the formula
- B. Bias and variance only exist for polynomials
- C. On the wave we know the truth sin(2πx) and can draw as many fresh training sets as we like; on the shop the truth is unknown and there is one sample of orders, so we read the two errors and their gap instead
- D. The wave has no noise

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Training and validation error:** the error on the examples the model learned from, and on examples kept aside. Their difference is the **generalization gap**.
- **Bias, variance, noise:** how far the average prediction is from the truth, how much predictions scatter between training sets, and what no model can predict.
- **Capacity:** how many shapes a model can take (degree, depth, number of weights, 1 ÷ k).

### Machine learning engineering

**1. How do you tell whether a model suffers from high bias or high variance, and what do you do in each case?**

*Two numbers and a yardstick; the learning curve; the fixes for each, and which fix does not work.*

**2. Explain the bias–variance trade-off. Can you write the decomposition?**

*The three parts, what each means, why the best model is in the middle.*

**3. What are the signs of overfitting, and how do you treat it?**

*The gap, a training error that is too good, the cures in order of cost.*

**4. What is a learning curve, and what does it tell you that a single score does not?**

*The two shapes, and whether more data is worth buying.*

**5. Your validation error is lower than your training error. What could be happening?**

*An easier validation period, regularization during training, luck of a small set, or a leak.*

**6. What is double descent?**

*One honest paragraph: when it happens, and that the classic U is still the right tool for most models.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers three:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 116 | How do you diagnose bias and variance? | Theory parts 5, 6 and 9, and the model answers of interview questions 1 and 4 |
| ML 117 | What are the signs of overfitting, and how do you treat it? | Theory parts 1, 2, 6 and 7, and the model answer of interview question 3 |
| AI 294 | Explain the bias–variance trade-off | Theory parts 3 and 4, and the model answer of interview question 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 102 | [Overfitting, bias and variance](phase-09-measuring-models/102-overfitting-bias-and-variance.md) | Lab | 7/10 | 9/10 | 2027-04-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 1 and 3 of the practice (put the next free number in the first column):

```
| N | 102 · Overfitting, bias and variance | Bias and variance by refitting: a made-up wave sin(2πx) + noise 0.3, polynomials of degree 0-15 on 20 points, 2,000 training sets; delivery days (77,453 training orders, random 80/20 split x5): the line and k nearest neighbours | wave: best degree 3, test MSE 0.1113; degree 15: bias² 0.0009 + variance 0.8840 + noise 0.09 = 0.9749 (measured 0.9762); shop: validation RMSE line 8.952, k = 300 8.860, k = 1 12.365 (training 0.296) | average: 9.959 days; ridge λ = 0.001 on degree 15: 0.9447 → 0.1219; scikit-learn validation_curve / learning_curve equal to our loops | `uv run python labs/102-overfitting-bias-and-variance/bias_variance.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 102: Overfitting, bias and variance"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Regularization: L1 and L2', theory part 7: "the columns come in one by one, in order of usefulness: km and the promise first (λ = 3), the weight next (λ = 1), and the noise only below λ = 0.1", and the lasso kept km and set the miles copy to exactly 0 at every λ. On this page, λ is one of the dials of capacity.
*Why not the others:* B: each column has its own pull, so each switches on at its own λ; only above λ_max are all of them 0. C: a column must pull harder than the toll λ ÷ 2 to get a weight, and noise pulls least. D: the lasso has no reason to share between copies; it kept km and left miles at 0.

**2. D.** Taught in 'Regularization: L1 and L2', theory part 8: λ = 10 keeps nearly nothing, so the line predicts the average (8.334, the same as "always the training part's average"); λ = 0 is the plain line (7.039); λ = 0.3 was best (7.034), chosen on May, then the test was opened once. Both ends of the dial are the two failures of this page: too simple on one side, the plain line on the other.
*Why not the others:* A: λ = 10 was the worst of the row. B: on 70,737 orders the price changed little, but the row still has a clear worst end and a best value. C: a setting chosen on the test makes the test score optimistic.

**3. C.** Taught in 'What a straight line assumes', theory part 8: "Constant variance: a funnel. The spread grows from 5.54 to 12.78 days", and a band of ± 2 × RMSE held 99.2% of the near parcels and 93.5% of the far ones. The noise of a delivery depends on the distance: on this page the noise is the part no model removes.
*Why not the others:* A: linearity is about the average residual following a pattern (the ∩ by distance), not its spread. B: independent errors is about neighbours in time. D: the VIF of distance and weight was about 1.0: they do not repeat each other.

**4. C.** Taught in 'Linear regression in one formula', theory part 2: the RMSE is the square root of the MSE, "a typical error in days", while the MSE is in days². 48.70 days² is hard to picture; 6.98 days is not. This page reports MSE on the wave (where the decomposition adds MSEs) and RMSE on the shop.
*Why not the others:* A: the square root is smaller only when the MSE is above 1, and it is the same model either way. B: the RMSE punishes large errors as hard as the MSE does; it only changes the units. D: scikit-learn computes both.

**5. A.** Taught in 'ROC-AUC by hand', theory part 6: "a coin (random scores, seed 0) scored 0.4981". A score computed on a finite set of examples moves with the draw; the bootstrap of the same page put about ±0.017 around the model's AUC. On this page the same idea, on many training sets, is the variance.
*Why not the others:* B: random scores carry no information either way; 0.4981 is 0.5 plus chance. C: ties count one half, and random scores have almost none. D: a perfectly mixed ranking gives exactly 0.5.

**6. B.** Taught in 'The threshold is a business decision', theory parts 6 and 7: "the validation rows are scored by a copy of the model trained only on the orders before March". Probabilities on the rows a model learned from are scores on its training set: too good. This page measures exactly that difference, the generalization gap.
*Why not the others:* A: fewer orders do not make a model more accurate; the copy is used because it has not seen the rows. C: the reason is honesty, not time. D: the share of late orders is a fact about the months, not the reason for a second model.

**7. C.** Taught in 'What the weights mean', Key terms: the standard error of a weight is "how much a weight would change with another sample from the same world", measured by the bootstrap or from the Hessian (the table of second slopes of the loss). That is the variance of this page, for one weight instead of a whole prediction.
*Why not the others:* A: the standard error says how much the weight moves between samples, not how far it is from the truth; a biased estimate can have a small standard error. B: the steps of a walk are not samples of the world. D: that is not a standard error at all.

**8. B.** Taught in 'ROC-AUC by hand', theory part 9: "the range is driven mostly by the smaller group: 672 late orders, not 18,603 orders". A score is only as sure as its rarest examples allow.
*Why not the others:* A: the thresholds come from the scores, they do not set the uncertainty. C: more draws describe the same spread more precisely; they do not shrink it, since the spread comes from the 18,603 orders. D: speed changes how long the bootstrap takes, not its result.

**9. D.** Taught in 'Is the difference real?', theory part 2: n is under a square root, so halving the standard error needs √(n′ ÷ n) = 2, that is n′ = 4n. On this page, the variance of the degree-15 curves fell from 0.8748 at 20 points to 0.0013 at 1,280: more data quiets every estimate.
*Why not the others:* A: 1.41 times as many cases shrinks the standard error by √1.41 ≈ 1.19, not 2. B: twice as many shrinks it by √2 ≈ 1.41. C: three times as many shrinks it by √3 ≈ 1.73.

**10. D.** Taught in 'Search by meaning in NumPy', theory part 2: "k-nearest neighbors (kNN) are the k closest. The simplest way to find them is brute-force search: compare the question with every stored vector". This page uses the same search to predict a delivery time: the average of the k closest past orders.
*Why not the others:* A: the order of insertion has nothing to do with closeness. B: that is keyword search, not a distance between vectors. C: approximate indexes look at a part of the vectors, but they still look for the closest, not random ones.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory parts 2 and 4: a training MSE of 0.0184, far below what any honest model of the wave can reach (0.09), and a test MSE of 0.9762, almost all of it variance (0.8840). The curve passes near every training point, noise included, and swings between them.
*Why not the others:* B: its bias² is 0.0009; a curve of degree 15 can follow the wave easily. C: a training error below the noise floor is the alarm, not the goal. D: degree 3 reaches 0.1113 with the same noise.

**2. C.** Theory parts 4 and 6: training 0.3115, test 0.3052, both about 0.21 above the noise floor of 0.09, and the gap is close to zero. The bias² is 0.2055: the line misses the wave the same way on every training set.
*Why not the others:* A: high variance shows as a big gap; here there is none. B: no model with noise in its data reaches a training error of zero honestly; that is not the test of overfitting. D: a small gap does not mean good: both errors are far above what degree 3 reaches (0.1113).

**3. A.** Expected error = bias² + variance + noise = 0.0009 + 0.8840 + 0.09 = 0.9749 ≈ 0.975; the measured test MSE was 0.9762.
*Why not the others:* B: 1.065 counts the noise twice. C: 1.768 counts the variance twice. D: 1.884 adds 1 by mistake.

**4. C.** Theory part 9: the high-bias shape. The curves met by 3,000 orders, and twenty times more orders changed the validation RMSE by 0.008 days. The line has learned what three inputs can tell it; most of the 8.95 days is noise for those inputs. New inputs (the carrier, the region, the season) or more capacity are the next steps.
*Why not the others:* A: the curve has flattened; more of the same orders will not halve anything. B: more data never makes a fixed model overfit more; it closes gaps. D: the training error of a line rises towards its plateau as data grows, it does not fall to 0.

**5. D.** Theory part 9: noise variance × (1 + 1 ÷ k) = 78.5 × 1.2 = 94.2 days², √ = 9.71 days, close to the measured 9.648. The capacity of nearest neighbours grows with the data, so the variance of k = 5 stays; k = 100 closed its gap to 0.025 days.
*Why not the others:* A: the validation orders were the same 20% for every size. B: scikit-learn's `KNeighborsRegressor` used all 61,963. C: the tail affects every model; the line closed its gap on the same data.

**6. A.** Theory part 7: the variance fell from 0.8533 to 0.0309 and the bias² rose only to 0.0010 at λ = 0.001; at λ = 1 the bias² was 0.2611 and the test MSE 0.3611. A price is a dial of capacity.
*Why not the others:* B: λ = 1 was worse than λ = 0.001. C: it is the other way round: the price adds bias and removes variance. D: it helped most on 20 points, where the variance was largest.

**7. D.** Theory part 10: the average, which has no capacity to overfit, also scored 1.83 days better on May. The month was easier; the gap includes that change. On the same May rows, the line beat the average by 1.30 days.
*Why not the others:* A: no model is better than its own training error by learning; the validation rows differ. B: underfitting gives a small gap, not a negative one of 2 days. C: May was not in the learning rows; the split is by date.

**8. B.** Theory part 8: on its own learning rows, the nearest neighbour of each order is itself, at distance 0. k = 1 remembers every delivery time; that is why the training error cannot tell you anything about it.
*Why not the others:* A: delivery times range from under a day to 209.6 days. C: each row of the table is one model's own errors. D: the training RMSE was computed like the validation one, by predicting the learning orders.

**9. B.** Theory part 6: both errors high and close is high bias. It needs capacity or information. More data does not help bias (the straight line on the wave: 0.3042 → 0.2898 with 64 times the points).
*Why not the others:* A: more data cures variance, not bias. C: a larger price adds bias. D: stopping earlier also adds bias; it is a cure for variance.

**10. C.** Theory parts 2 and 3: bias² needs the truth (the average prediction minus sin(2πx)), and variance needs many training sets from the same world. On real data you have neither, so you read the two errors, their gap, and the learning curve.
*Why not the others:* A: the formula does not care about size. B: every model has a bias and a variance; the line and nearest neighbours on the shop too. D: the wave has noise of spread 0.3; that is the 0.09 of the formula.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you tell whether a model suffers from high bias or high variance, and what do you do in each case?

- **Two numbers and a yardstick:** training error and validation error, compared with a **baseline** (predict the mean / the majority class) and with the best achievable (**irreducible error**, human-level or the best known model).
- **High bias (underfitting):** training error high, validation close to it, small gap. Our straight line on a sine: 0.3115 / 0.3052 with a noise floor of 0.09.
- **High variance (overfitting):** training error low, validation much higher, large **generalization gap**. Degree 15 on 20 points: 0.0184 / 0.9762; k = 1 neighbours on our delivery data: 0.296 / 12.365 days.
- **Confirm with a learning curve:** high bias, the curves meet early and plateau high (more data useless: the line's test MSE 0.3042 → 0.2898 with 64× the data); high variance, a gap that closes as data grows (degree 15: 0.9673 → 0.0916).
- **Fixes for bias:** more capacity (more flexible model, interactions, deeper trees), better features, less regularization, train longer.
- **Fixes for variance:** more data, **regularization** (L2/L1: λ = 0.001 took degree 15 from 0.9447 to 0.1219), fewer features or a simpler model, **early stopping**, **bagging** / ensembles, dropout for networks; for kNN a larger k (more rows did not help k = 5).
- **Caveat:** validate on a split that matches production (by time on drifting data: our May validation made every gap about −2 days).

#### 2. Explain the bias–variance trade-off. Can you write the decomposition?

- **Decomposition** (squared error, at input x, averaged over training sets D and noise): E[(y − f̂_D(x))²] = (E_D[f̂_D(x)] − f(x))² + E_D[(f̂_D(x) − E_D[f̂_D(x)])²] + σ², that is **bias² + variance + irreducible noise**. Cross terms vanish because the test noise is independent of D and the variance is centred on its own mean.
- **Meaning:** bias = systematic error of the average model (too rigid); variance = sensitivity to the particular training sample (too flexible); noise = what the inputs cannot explain.
- **Trade-off:** raising capacity lowers bias and raises variance, so the expected error is U-shaped in capacity. Measured on sin(2πx) + N(0, 0.3²), 20 points, 2,000 refits: degree 1 bias² 0.2055 / variance 0.0084; degree 3 0.0052 / 0.0157 (best, 0.1113); degree 15 0.0009 / 0.8840 (0.9762). The sum matched the measured error to about 0.001.
- **Levers that move along the curve:** degree, depth, k, number of features, λ, training steps.
- **For classification and 0-1 loss** the decomposition is not additive in the same way, but the intuition holds.
- **Modern caveat:** heavily over-parameterized models can show **double descent**; the trade-off is still the right mental model for classical models and for most tuning.

#### 3. What are the signs of overfitting, and how do you treat it?

- **Signs:** a large gap between training and validation scores; a training error **below the irreducible error** (impossible without memorizing noise: 0.0125 against a floor of 0.09); validation error that rises while training error keeps falling (in capacity or in training steps); unstable predictions or weights between resamples (large bootstrap spread); a model that is much worse on a fresh time period.
- **Detect it honestly:** a held-out validation set or cross-validation, split the way production works (by time, by user), test set opened once.
- **Treatment, cheapest first:** regularization (L2, L1, elastic net; weight decay), simplify (fewer features, lower degree or depth, larger k, pruning), early stopping, more data or augmentation, ensembles (bagging, random forests), dropout for neural networks.
- **Do not confuse with leakage:** a validation score that is too good is a leak until proven otherwise; overfitting makes validation worse, not better.

#### 4. What is a learning curve, and what does it tell you that a single score does not?

- **Definition:** training and validation error against the number of training examples, the model fixed (scikit-learn's `learning_curve` with `train_sizes`); a **validation curve** is the same against a capacity setting (`validation_curve`).
- **High bias:** both curves converge quickly to a high plateau; more data is wasted money (our delivery line: converged by 3,000 orders at about 8.95 days, then 0.008 days gained from 20× more data).
- **High variance:** a wide gap that narrows as data grows; more data is worth buying, and the slope says roughly how much.
- **What a single score hides:** whether you are data-limited or model-limited, and how far you are from the plateau.
- **Caveats:** average several splits (our delivery splits moved by up to 0.35 days), and know models whose capacity grows with data (kNN with fixed k = 5 kept a gap of 1.7 to 2.1 days at every size from 1,000 orders).

#### 5. Your validation error is lower than your training error. What could be happening?

- **An easier validation period or sample:** distribution shift. Our delivery models validated on May: every model, even the mean, was about 2 days better on May than on training (the gap −1.83 for the mean, −2.12 for the line).
- **Regularization or noise active only in training:** dropout, data augmentation, label smoothing make the training loss look worse than the model really is.
- **Training loss averaged over an epoch** while the model improved during it (neural networks).
- **Luck of a small set:** on 20 points, one training set had MSE 0.4294 against 0.2802 on validation.
- **A leak into validation:** duplicates across the split, features computed after the event; check before celebrating ('Leakage: when the answer hides in the data').
- **What to do:** compare against the baseline on the same rows, use a split that matches production, look for leaks.

#### 6. What is double descent?

- **Observation:** as model size grows past the **interpolation threshold** (where the model can fit every training point exactly), test error first peaks and then **decreases again**, sometimes below the classical optimum; it also appears in training time and in data size. Documented by Belkin, Hsu, Ma and Mandal (2019) and later for deep networks.
- **Why, roughly:** among the many models that fit the data exactly, the training method picks a smooth one (minimum norm, implicit regularization), and bigger models offer smoother choices.
- **What it does not mean:** that overfitting is no longer a concern. For the classical models of this page (polynomials, kNN, trees, linear models with features) the U-shape and the diagnosis table hold; the course shows double descent in 'Strange curves: double descent and grokking'.

### Answers: practice

**Step 2, question 3:** a model that learned only the wave would be wrong by the noise on every point, on average 0.09 in MSE. A training MSE of 0.0184 means the curve also predicted part of the noise of those 20 points, which no rule about x can do on fresh points: it memorized.

**Step 4, with 40 points per training set** (our server, seed 102):

```
1. Bias² + variance + noise: 2,000 fresh training sets of 40 inputs, noise spread 0.3 (seed 102)
   degree  training MSE  test MSE  bias²    variance  noise  bias²+var+noise
        1        0.2992    0.2944  0.2006   0.0044    0.09   0.2950
        3        0.0865    0.1033  0.0047   0.0085    0.09   0.1033
        5        0.0766    0.1025  0.0000   0.0125    0.09   0.1025
       15        0.0545    0.1259  0.0000   0.0357    0.09   0.1257
   lowest test MSE at degree 5: 0.1025
```

- **Degree 15:** the variance fell from 0.8840 to 0.0357, and the test MSE from 0.9762 to 0.1259. Twice the data, a 25th of the variance: the worst variance sat in the gaps between points, which more points fill.
- **Degree 1:** the bias² stayed at about 0.20 (0.2055 → 0.2006): more data does not cure bias.
- **The best degree moved from 3 to 5:** with more data, a more flexible model can afford its variance. The right capacity depends on how much data you have.
- **With `--noise 0.1`** (20 points): the noise part becomes 0.01 and every variance shrinks about nine times (degree 15: 0.0982 instead of 0.8840, since the scatter of the curves comes from the noise), while the bias² stays where it was (degree 1: 0.2052). Bias belongs to the model; variance and noise grow with the noise of the world.

---

<!-- nav:start -->
**Previous:** [101 · Leakage: when the answer hides in the data](101-leakage-when-the-answer-hides-in-the-data.md) · **Next:** [103 · Drill: binary search without mistakes](103-drill-binary-search-without-mistakes.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 6 iterations)
<!-- nav:end -->
