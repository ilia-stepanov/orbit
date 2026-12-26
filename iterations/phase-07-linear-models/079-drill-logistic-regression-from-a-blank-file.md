# 079 · Drill: logistic regression from a blank file

`ML` · `Drill` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** sit the most common task of a machine learning coding round. Close every page, open an empty file, and write logistic regression, training and prediction, in fifteen minutes, out loud. Then run the fifteen tests that an interviewer would like to hear you name, and answer the follow-up questions that always come next: how to add regularization, when the training loop stops, how you would test it, a loop or vectorized code, the learning rate, feature scaling, rare classes and more than two classes.

**You will learn:** a timed plan for the fifteen minutes, starting with a walking skeleton (a version of the whole program that runs from the first minutes); the five formulas to have in your head, read out loud and worked for four orders; the five bugs candidates write most often (the sign of the gradient, the forgotten bias, the missing ÷ n, the logarithm of 0, and labels of shape (n, 1)), each planted on purpose and its symptom measured, so that you recognize it on your own screen; seven ways to test a model written by hand and what each one catches; L2 regularization in two lines, and the setting of scikit-learn 1.10 that gives the same model; four stopping rules compared on the late-delivery orders; and a checklist to score your own attempt.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Logistic regression, score, sigmoid, log loss:** a yes/no model; its score z = b + w · x is any number, the sigmoid σ(z) = 1 ÷ (1 + e^(−z)) squeezes it into a probability between 0 and 1, and the log loss, the average of −ln of the probability given to what really happened, says how wrong the probabilities are ('Logistic regression by hand').
- **Gradient, gradient descent, learning rate:** the gradient is the list of slopes of the loss, one per number the model learns, and points uphill; gradient descent walks downhill by steps of −η × gradient, where η (eta) is the learning rate ('Gradient descent by hand').
- **Gradient check, relative error:** comparing a gradient formula with the slopes measured by nudging each number a tiny step up and down, by their relative error |a − b| ÷ max(|a|, |b|); a right formula lands far below 1e-6 ('Slopes: the derivative').
- **Shape, broadcasting:** a NumPy array of n rows and d columns has shape (n, d); a plain list of n numbers has shape (n,), and a column of them (n, 1). Broadcasting is NumPy's rule for combining arrays of different shapes without a loop ('Broadcasting: math without loops').
- **L2 price (regularization):** a cost l2 × (w₁² + ... + w_d²) added to the loss, so that large weights must earn their size; the bias pays nothing ('Regularization: L1 and L2').
- **ML coding round, blank-file exercise:** an interview in which you write the math of machine learning in NumPy while an engineer watches; a blank-file exercise starts from an empty file, or from only the names of the functions ('Review: numbers and gradients').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models.

> **From Ravi, head of ads:** Whether a person clicks an ad is predicted at Orbit by a logistic regression, and I am hiring an engineer for that team. Our coding round is the classic one: an empty file, fifteen minutes, "write logistic regression", then a few follow-up questions. Last month a candidate's code ran without an error, printed a loss that grew at every step, and the interviewer did not notice. Please sit the exercise yourself under the clock, and write down the tests and the follow-up answers that tell code that works from code that only runs.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 40 minutes instead of 30: a drill teaches something only at the pace of a real interview, so the practice takes fifteen minutes on the clock, plus three to run the tests and compare.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | The five formulas, the plan for fifteen minutes, the five bugs, the tests, the follow-ups | 5 min |
| [Practice](#practice) | Fifteen minutes from a blank file, out loud; then the tests and the model answer's numbers | 18 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Score your attempt, write down your scores, save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Logistic regression by hand', the model you are about to write again from memory; two from 'Many classes: softmax'; one from 'Linear regression by gradient descent' (the stopping rule); one from 'Review: numbers and gradients' (what the coding round grades); one from 'Slopes: the derivative' (the gradient check). Two come from further back: the silent trap of broadcasting, and why accuracy misleads. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 079` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **score** is b + w · x; the **sigmoid** turns it into a **probability** between 0 and 1; the **log loss** is the average of −ln of the probability given to what really happened; **float64** is NumPy's usual decimal number, 8 bytes with about 16 correct digits.

**1.** *(review: 'Logistic regression by hand')* An order arrived on time (y = 0), and the model gave it a score of 40, so in float64 its probability of "late" is exactly 1.0. What is its log loss, −ln(1 − p), without the clip of that page and with it?

- A. 0 in both cases: the score was very sure
- B. "Not a number" (nan) in both cases
- C. 40 in both cases: the loss equals the score
- D. Infinity without the clip, because ln(0) is minus infinity; 36.04 with p clipped to 1 − ε (ε ≈ 2.2e-16)

**Your answer:**

**2.** *(review: 'Logistic regression by hand')* Your model's `predict_proba(X)` gives one probability per row, shape (n,). scikit-learn's `predict_proba(X)` gives shape (n, 2). What do you take from scikit-learn's to compare the two?

- A. Its first column, `[:, 0]`
- B. The sum of its two columns
- C. Its second column, `[:, 1]`: the probability of 1 (late); the first column is the probability of 0
- D. Its `predict(X)`, which is the same thing

**Your answer:**

**3.** *(review: 'Logistic regression by hand')* `predict()` with the default threshold 0.5 meets an order whose probability is exactly 0.5 (a score of exactly 0). What does it answer?

- A. 0: it says 1 only when the probability is strictly above the threshold, as scikit-learn does
- B. 1: 0.5 counts as "late"
- C. It picks 0 or 1 at random
- D. It stops with an error

**Your answer:**

**4.** *(review: 'Many classes: softmax')* With two classes, softmax gives class 2 the probability e^(z₂) ÷ (e^(z₁) + e^(z₂)), where z₁ and z₂ are the two scores. Which simpler formula gives the same number?

- A. σ(z₂), the sigmoid of the second score alone
- B. σ(z₂ − z₁), the sigmoid of the difference of the two scores
- C. z₂ ÷ (z₁ + z₂)
- D. σ(z₁ + z₂)

**Your answer:**

**5.** *(review: 'Many classes: softmax')* PyTorch's `cross_entropy` takes raw scores, not probabilities. Why do libraries want the scores?

- A. Scores take less memory than probabilities
- B. From the scores, the loss is log-sum-exp minus the score of the right class: no clip and no ln(0) (800.0 where −ln(softmax) gave infinity); and passing probabilities in would apply softmax a second time, without any error
- C. Probabilities cannot be stored in float32
- D. Scores make the gradient zero

**Your answer:**

**6.** *(review: 'Linear regression by gradient descent')* That page stops the walk when the length of the gradient is at most 1e-6, measured on the standardized columns. Why does it insist on standardized columns?

- A. On raw columns the gradient's length is almost all the slope along km (21,123 at the start), so a tolerance there says little about the bias and the other weights
- B. Standardized columns make the gradient exactly 0 at the bottom
- C. Raw columns cannot be stored in float64
- D. The tolerance is in days, and only standardized columns are in days

**Your answer:**

**7.** *(review: 'Review: numbers and gradients')* In that page's ML coding round you score yourself on five things, each counted only if you said it out loud. Two candidates end with the same correct code. Which one scores higher?

- A. The one who typed faster and said nothing, to save time
- B. The one who asked clarifying questions, said the shapes, ran a tiny sanity check by hand and said the cost
- C. Both the same: only correct code counts
- D. The one who used scikit-learn to check inside the answer

**Your answer:**

**8.** *(review: 'Slopes: the derivative')* Why does a gradient check compare the formula with the nudged slopes by the relative error, |a − b| ÷ max(|a|, |b|), and not by the plain difference |a − b|?

- A. A difference of 0.01 is tiny next to a slope of 12 and huge next to a slope of 0.02: dividing by the size lets one threshold (1e-6) serve gradients of any size
- B. The plain difference is always 0
- C. The relative error is faster to compute
- D. The plain difference cannot be negative

**Your answer:**

**9.** *(review: 'Broadcasting: math without loops')* `p` has shape (10000,) and `y` has shape (10000, 1). `p - y` runs without an error. How much memory does its result take in float64 (8 bytes per number)?

- A. 80 KB
- B. 160 KB
- C. 80 MB
- D. 800 MB

**Your answer:**

**10.** *(review: 'The first prediction')* Accuracy is the share of answers that are right. In which two situations does it mislead?

- A. When the data has more than 1,000 rows, and when it has missing values
- B. When the model is a logistic regression, and when the threshold is 0.5
- C. When one answer is rare (the classes are imbalanced), and when the two kinds of mistake cost different amounts
- D. When the test set is newer than the training set, and when the seed changes

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the task is and what to ask, the five formulas, a plan for fifteen minutes, the five classic bugs with their measured symptoms, how to test the model, the follow-up questions, and a checklist to score yourself. Every new word is explained the first time it appears. Every number comes from [`blank_file.py`](../../labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py) (practice step 4), run on this server; the times are medians of three runs, listed in [`results.md`](../../labs/079-drill-logistic-regression-from-a-blank-file/results.md).

### 1. The task, and the questions to ask first

"Write logistic regression from scratch" is the most common ML coding task of all. 'Logistic regression by hand' built the model over a whole page, with gaps to fill and the library's walk to lean on. In the round there is no page and no library: an empty file, NumPy, and an engineer watching. The usual form: *"Implement a class with `fit(X, y)`, `predict_proba(X)` and `predict(X)`. Train it with gradient descent. Then I will ask some questions."* Interviewers ask it because one small class shows almost everything: the math (the sigmoid, the loss, its gradient), the care with numbers (overflow, ln of 0), the shapes, a stopping rule, and how you check your own work.

The routine of a coding round is the one of 'Drill: two numbers that add up' (restate, clarify, examples, plan, code, test), and 'Review: numbers and gradients' listed what the interviewer grades: the clarifying questions, the shapes said out loud, correct code, a check, and the cost. For this task, the **clarifying questions** (questions whose answer changes the code) are:

| Question | Why it matters | The usual answer |
|---|---|---|
| Are the labels 0 and 1? | −1 and +1 need another loss | 0 and 1 |
| NumPy only? | scikit-learn would do the whole job | NumPy only |
| Do you want regularization? | Two more lines, and a setting | "Not at first; I will ask" |
| How should training stop? | A stopping rule and its numbers | "Your choice: say it" |
| Probabilities, yes/no answers, or both? | `predict_proba` and `predict` | Both |
| How big are n and d? | A loop over rows is too slow for a million rows | "Thousands of rows, a few columns" |
| Are the inputs already scaled? | Unscaled inputs need tiny steps | "Assume yes, but tell me what you would do" |

### 2. The five formulas to have in your head

Everything fits in five lines. Here they are with the bias b kept apart from the weights w, the form most interviewers expect (the column of ones of 'Linear regression in one formula' works too). X is the table of inputs, n rows and d columns; y holds the n labels, 0 or 1.

> z = X w + b

Read it as "the scores are the table times the weights, plus the bias": one score per row. Shapes: (n, d) times (d,) gives (n,), and the one number b is added to every row.

> p = σ(z) = 1 ÷ (1 + e^(−z))

Read it as "the probabilities are the sigmoid of the scores". Computed safely, as 'Logistic regression by hand' showed: only e^(−|z|) (|z| is z without its sign), which is never above 1, then 1 ÷ (1 + e^(−|z|)) when z ≥ 0 and e^(−|z|) ÷ (1 + e^(−|z|)) when z < 0. Neither form can overflow.

> loss = −(1 ÷ n) × Σ [y ln p + (1 − y) ln(1 − p)] + l2 × Σ w²

Read it as "the loss is minus the average, over the rows, of y times ln p plus one minus y times ln of one minus p, plus l2 times the sum of the squared weights". Σ (sigma) means "add up". The first part is the log loss, with p clipped into [ε, 1 − ε] first (ε, epsilon, is a tiny number, 2.2e-16 in scikit-learn) so that ln never meets 0. The second part is the L2 price of 'Regularization: L1 and L2'; with l2 = 0 it vanishes. The bias is not in it.

> grad_w = Xᵀ (p − y) ÷ n + 2 × l2 × w        grad_b = the average of (p − y)

Read it as "the slopes along the weights are X transposed times the errors p minus y, divided by n, plus two times l2 times the weights; the slope along the bias is the average error". Xᵀ (X transposed) is X with rows and columns swapped, (d, n), so Xᵀ (p − y) is (d, n) times (n,) = (d,): one slope per weight. The bias's slope is the same formula for a column of ones, which is the average of p − y.

> w ← w − η × grad_w        b ← b − η × grad_b

Read it as "replace the weights by the weights minus the learning rate times their slopes, and the same for the bias". The minus sign walks downhill.

**Worked example: the four orders of 'Logistic regression by hand'** (distances 0.5, 1, 1.5, 2 thousand km; late = 0, 1, 0, 1), from w = 0, b = 0, without a price. Every score is 0, so every p is 0.5, and the loss is ln 2 = **0.6931**. The errors p − y are 0.5, −0.5, 0.5, −0.5. grad_w = (0.5 × 0.5 − 0.5 × 1 + 0.5 × 1.5 − 0.5 × 2) ÷ 4 = (0.25 − 0.5 + 0.75 − 1) ÷ 4 = **−0.125**; grad_b = the average of the errors = **0**. With η = 1 the first step gives w = 0 − 1 × (−0.125) = 0.125 and b = 0: the weight rises, so farther orders get higher probabilities. With the price l2 = 0.1 at w = 1, b = −1, the plain loss of that page, 0.6136, becomes 0.6136 + 0.1 × 1² = **0.7136**, and the plain slope 0.0211 becomes 0.0211 + 2 × 0.1 × 1 = **0.2211**: the price pulls the weight towards 0. These are the numbers the tests of your blank file check first.

**Vectorized** means written as whole-array operations (`X.T @ (p - y)`), with no Python loop over the rows. On 10,000 made-up rows with 3 inputs, a loop over the rows took **73.5 ms** for one gradient and the vectorized line **0.433 ms** (with the loss), **170 times faster**, and the two agreed to 5.0e-16. The same multiplications run in NumPy's compiled loops instead of Python's, as 'Linear regression by gradient descent' measured for the line. One step costs O(n × d) time, read "of the order of n times d": every number of X is used once in X w and once in Xᵀ (p − y). It needs memory for a few arrays of n numbers (z, p, p − y) besides X.

### 3. Fifteen minutes: a walking skeleton first

A **walking skeleton** is the thinnest version of the whole program that runs from start to end: every part is there, each one as simple as it can be. The idea comes from software teams, who build a tiny version of the whole system before any part is good. In a timed round it gives you two things. Every later change is small and can be run at once. And when the clock rings, you have code that runs, not a perfect `sigmoid()` and nothing else. In the first three minutes, this is enough:

```python
import numpy as np


class LogisticRegression:
    def __init__(self, learning_rate=0.5, max_steps=10_000):
        self.learning_rate, self.max_steps = learning_rate, max_steps

    def fit(self, X, y):
        self.weights, self.bias = np.zeros(X.shape[1]), 0.0  # (d,), one number
        for _ in range(self.max_steps):
            pass  # the step comes next
        return self

    def predict_proba(self, X):
        return 1 / (1 + np.exp(-(X @ self.weights + self.bias)))  # (n,): safe version later

    def predict(self, X, threshold=0.5):
        return (self.predict_proba(X) > threshold).astype(int)
```

It runs on the four orders and prints four probabilities of 0.5, with the right shapes. Now the plan for the whole fifteen minutes:

| Minutes | What you write | What you say |
|---|---|---|
| 0 to 1 | Nothing yet | Restate the task; the clarifying questions of part 1; the plan in one sentence |
| 1 to 4 | The walking skeleton above; run it on four rows | "It runs end to end; the shapes are (n, d), (d,) and (n,)" |
| 4 to 8 | The safe `sigmoid()`, the clipped `log_loss()`, `loss_and_gradient()`, the step in `fit()` | The five formulas of part 2, with a shape comment on each line |
| 8 to 10 | The stopping rule: stop when the gradient's length is at most a tolerance, else after `max_steps`; keep `steps` and `converged` | "It returns why it stopped" |
| 10 to 12 | A check: the four orders by hand, (−0.125, 0); a gradient check if time allows | The tests you would write (part 5) |
| 12 to 14 | The L2 price, two lines; `y.ravel()` | What happens on separable data and with one class |
| 14 to 15 | Nothing new | The cost, O(n × d) per step; what you would do next |

If you are stuck, say where and how you would find out ("I am not sure of the sign of the bias slope; I would check it on the four orders"). When time runs out, say what is left. A walking skeleton with a correct gradient and no L2 scores far more than a perfect sigmoid with nothing around it.

### 4. The five classic bugs, and what each one looks like

Each bug below was planted on purpose, one at a time, in a copy of the model answer, and run on 200 made-up rows with three inputs, a quarter of them labelled 1 (practice step 4, part 4). The right answer: 648 steps at η = 1, a loss of **0.2761**, the same weights as scikit-learn to 4.4e-5. Learn the **symptom** (what you see on the screen) of each, because in the round you see the symptom, not the bug.

| Bug | The wrong line | Symptom, measured | The test that catches it |
|---|---|---|---|
| **1. The sign** | `w = w + η * grad_w`, or the error written `y - p` | The loss **grows**: 0.693, 5.781, 27.606, 30.396 at steps 0, 10, 100, 1,000 | Print the loss: it must fall at a small enough rate; the four orders by hand (a slope of +0.125 instead of −0.125) |
| **2. No bias** | `p = sigmoid(X @ w)` | A loss of 0.5154 instead of 0.2761; the average probability 0.505 for a share of 1s of 0.250; weights (1.02, −0.97, 0.19) instead of (1.81, −2.14, 0.33) | Compare with scikit-learn; check that the average probability is near the share of 1s |
| **3. No ÷ n** | `grad_w = X.T @ (p - y)` | Looks fine on 4 rows (the loss went to 0.000); on 200 rows the loss **bounces**, 1.718, 2.557, 1.718 at steps 1,998 to 2,000 | The gradient check: relative error 0.995, which is 1 − 1 ÷ 200 |
| **4. ln of 0** | The textbook sigmoid and log loss, no clip | On separable data the loss reads **nan** from step 5,262 on; a rule "stop when the loss changed by at most 1e-9" **never fired** in 20,000 steps | A test with very sure scores (±1,000): the loss must stay a finite number |
| **5. Shapes (n,) and (n, 1)** | Labels kept as a column, `y.shape == (200, 1)` | The loss at the right weights reads **1.1623** instead of 0.2761, without any error; the step `w − η × grad_w` crashes: `operands could not be broadcast together with shapes (3,) (3,200)` | Fit with y as a column and as a flat list: the weights must be the same |

How to read each one:

1. **The sign.** p − y is "probability minus truth": positive when the model says too much, so the step must lower the score. Write y − p, or add the gradient, and every step climbs. The loss did not explode to infinity: as 'Logistic regression by hand' showed, for very wrong scores the log loss grows only like a straight line, so it crept to 30 and stayed there, the price of being sure and wrong on every row. This is the bug of Ravi's candidate: the code runs, the numbers look like numbers.
2. **No bias.** The inputs are spread around 0, so for a typical row X w is near 0 and p near 0.5. Without a bias nothing can move the average probability down to the share of 1s, a quarter here. The weights then twist to make up for it, and every one of them is wrong. On the late-delivery orders, with 7.53% late, the bias is the biggest number of the model (−2.597 per spread in 'Logistic regression by hand').
3. **No ÷ n.** The gradient is n times too big, so each step is n times too long: η = 0.5 on 200 rows acts like η = 100. On four rows it acted like η = 2, which still settled. That is the danger: the bug passes the tiny test you ran first and breaks on the real data. Dividing by n also makes the learning rate mean the same whatever the size of the data.
4. **ln of 0.** In float64, σ(37) is exactly 1.0, so ln(1 − p) is ln(0), minus infinity, and 0 × (minus infinity) is nan. The weights were still fine, because the gradient p − y needs no logarithm. But anything that reads the loss breaks: a loss-change stopping rule (any comparison with nan is False), a plot, an alarm. Clip p, or compute the loss from the scores.
5. **Shapes.** By the broadcasting rule of 'Broadcasting: math without loops', (n,) and (n, 1) become (n, n): every label against every probability. Here the loss was an average over 200 × 200 = 40,000 pairs, a number with no meaning. For the 77,867 training orders, `p - y` would hold 6,063,269,689 numbers: **48.5 GB** of float64. One line prevents it: `y = np.asarray(y, dtype=float).ravel()`, which turns a column or a list into shape (n,).

Two smaller slips: comparing `predict` at `>= 0.5` instead of `> 0.5` (a difference only for a probability of exactly 0.5), and putting the price on the bias too (part 6 says why not).

### 5. How you would test it

"How would you test it?" is half of the plan's interview question. A model written by hand has no "expected output" to compare with, so each test below catches a different kind of mistake. They are the tests of your blank file (practice step 3).

1. **A gradient check.** Nudge each weight and the bias up and down by 1e-5, measure the slopes, compare with your formula by the relative error. Measured on 7 made-up rows with 3 inputs: **2.4e-11** without a price, **4.2e-11** with l2 = 0.1. Catches: a wrong sign, a missing ÷ n (0.995), a wrong bias slope, a forgotten price slope. Use sizes that all differ (7 rows, 3 inputs), never 3 × 3: a square table hides a missing transpose. And a bias that is not 0, or a wrong bias slope can hide.
2. **Compare with a library.** scikit-learn's `LogisticRegression`, in the test only, never in the answer. One trap: **it regularizes by default.** In version 1.10 it minimizes the average log loss plus 0.5 × alpha ÷ n × Σ w², with `alpha=1.0` by default (read from `help(LogisticRegression)`; the older setting `C` is deprecated in 1.10). So set `alpha=0` for the plain model, and `alpha = 2 × n × l2` for our price. On 200 made-up rows, the model answer (η = 1, tolerance 1e-6, 415 steps) matched scikit-learn's weights to **3.1e-5**, and to **3.1e-7** with a tolerance of 1e-8 (602 steps). With l2 = 0.05 and alpha = 2 × 200 × 0.05 = 20: the weights (0.69751, −0.95092, 0.35566) on both sides, equal to **4.6e-8**.
3. **A tiny case worked by hand.** The four orders: loss 0.6931, grad_w −0.125, grad_b 0 at w = 0 (part 2). Catches the sign, the ÷ n and the bias at a glance, before any other test.
4. **Perfectly separable data.** When a straight line puts every 1 on one side and every 0 on the other, no best weights exist: they grow for as long as the walk goes on ('Logistic regression by hand'). On 26 made-up rows: weights (3.91, 3.65) after 100 steps, (7.45, 7.58) after 1,000, (11.97, 12.40) after 10,000, never converged, all 26 rows on the right side. The test checks that `fit()` does not crash, the weights stay finite, it reports `converged=False` after `max_steps`, and it predicts the training labels. Not particular weights: none is best.
5. **All one class.** Thirty rows, every label 1. Nothing to tell apart: the bias walks up for ever (6.14 after 1,000 steps), every probability is above 0.996. The test checks that nothing crashes and that the model predicts 1. ('Logistic regression by hand' made its library version stop with a clear message instead; both are fine answers, if you say which.)
6. **Shapes.** `predict_proba` gives (n,), `predict` gives (n,) whole numbers 0 or 1, one row in gives one number out, and labels given as a column (n, 1) or as a list train the same weights.
7. **A seed.** A **seed** is the start value of a random number generator: the same seed, the same numbers ('Randomness you can repeat'). Plain gradient descent from w = 0 has no randomness, so two runs give the same weights to the last digit. As soon as you shuffle rows for mini-batches or start from random weights, fix the seed in the test, so that a failure can be repeated.

### 6. The follow-up questions

When the code works, the interviewer changes one thing. Each change has a short answer.

**Regularization.** Add L2 in two lines: `+ l2 * np.sum(w ** 2)` in the loss and `+ 2 * l2 * w` in `grad_w`. Read the second as "the slope of l2 × w² is two times l2 times w". **The bias pays nothing**: it says where the scores start, not how much a column is trusted, and pricing it would pull every probability towards 0.5. Why add it: it gives separable data a bottom again ('Regularization: L1 and L2' measured a weight of 0.907 with l2 = 0.1 on the four separable orders, where the plain walk was at 33.17 and growing), and it stops the model from trusting near-copies of a column. **L1** (a price l1 × Σ |w|) sets weak weights to exactly 0, but its slope jumps at 0, so plain gradient steps never land there: it needs the soft-threshold step of that page. Say also that minimizing the log loss is **maximum likelihood** (choosing the weights under which the labels we saw are most probable), and that the L2 price is what a belief "weights are probably small" adds to it: 'Likelihood and priors' shows both.

**The stopping rule.** Four rules, compared on the late-delivery orders of 'Logistic regression by hand' (77,867 training orders, three standardized inputs, η = 4; practice step 4, part 5):

| Rule | Steps | Test log loss | Late among the riskiest 5% (930 orders) |
|---|---|---|---|
| The length of the gradient is at most 1e-6 | 95 | 0.168915 | 76 |
| The loss changed by at most 1e-9 in one step | 68 | 0.168912 | 76 |
| A fixed number of steps: 20 | 20 | 0.168606 | 72 |
| **Early stopping** on a validation set, patience 20 | kept step 108 | 0.171411 | 78 |

- **The gradient's length** (the square root of the sum of its squared slopes) says how far from flat the ground is: at the bottom every slope is 0. It is the model answer's rule, and it means something only on scaled inputs ('Linear regression by gradient descent').
- **The loss change** is cheap, but near the bottom the loss changes very little per step while the weights still move: it stopped 27 steps earlier, with the scaled weights off in the fourth decimal (0.5001 instead of 0.5004). And it never fires on nan (bug 4).
- **A fixed number of steps** (max_steps) is the safety net that every loop needs, whatever its other rule: a walk that bounces must still end. Alone, it stops wherever it is: after 20 steps the weights were still far (0.4578 instead of 0.5004), and the top 5% caught 72 late orders instead of 76.
- **Early stopping** watches the loss on a **validation set** (rows kept out of training, used to choose settings) after every step, stops when it has not improved by more than a tiny amount (here 1e-7) for a number of steps called the **patience** (here 20), and keeps the best weights. Here it trained on the oldest 62,293 training orders and watched the newest 15,574 (6.23% late). Its test log loss was worse, 0.171411, though it caught 78. The honest reading: a model with four numbers and 62,293 rows has nothing to overfit, so stopping early cannot help it, and it cost the fifth of the training orders held back. Early stopping is a guard for models with many weights, which fit the noise of the training rows if they walk too long; later phases use it for neural networks. The first two rules differ only in the fourth decimal of the test log loss, and found the same 76 late orders.

Whatever the rule, **report why the walk stopped** (`converged` and `steps`), as 'Review: numbers and gradients' asked: "ran out of steps" is not "found the bottom".

**Vectorized or a loop?** Vectorized: 170 times faster here (part 2), and shorter. Write the loop only to explain the formula, or to check the vectorized version on a few rows. When the data does not fit in memory, take **mini-batches**: each step uses the gradient of a few hundred random rows ('Batches, noise and bumpy ground'); that is also the answer to "and with a billion rows?".

**The learning rate.** On standardized inputs, rates up to 8 ÷ the steepest steepness of the inputs are safe from the first step, because the log loss is at most an eighth as steep as the bowl of the squared error ('Logistic regression by hand'; the steepness is the largest stretch of Xᵀ X ÷ n, from 'Linear regression by gradient descent'); η = 1 is safe for most standardized data, and η = 4 needed 95 steps on the shop, against 798 at η = 0.5 (the same answer both times, 3.1e-5 and 3.3e-5 from scikit-learn). Without a formula: try rates ten times apart (0.01, 0.1, 1, 10), watch the loss, keep the largest that falls steadily.

**Feature scaling.** Standardize every input, (value − training average) ÷ training spread, with the numbers of the training rows only, and apply the same numbers to new rows. Without it the bowl is stretched: 'Linear regression by gradient descent' measured a steepness 1.68 million times larger along km than along the bias, and 10,000 steps still far from the bottom. The weights can be turned back into original units afterwards. With a price, scaling also makes the price fair between columns ('Regularization: L1 and L2').

**Class imbalance.** When one class is rare, either give each row a weight (rows of the rare class count more in the loss: scikit-learn's `class_weight="balanced"`), or keep the plain model and choose the threshold for the job, as Leo's riskiest 5% did; 'Rare classes' treats it in full.

**More than two classes.** Softmax regression: one score per class, softmax instead of the sigmoid, the cross-entropy, and the gradient Xᵀ (P − Y) ÷ n, exactly 'Many classes: softmax'. With two classes it is this model. (The other way is one-vs-rest: one yes/no model per class.)

### 7. Score your attempt

'Review: numbers and gradients' graded **how you work** (clarified, shapes, correct, checked, cost, 0 to 2 points each). Use that again, and add this list of **what the code must contain**, one point each:

| # | In your code or your words | |
|---|---|---|
| 1 | The sigmoid is safe: e^(−\|z\|) and the form by the sign (or a clip of the scores) | |
| 2 | The log loss is clipped (or computed from the scores) | |
| 3 | The gradient is Xᵀ (p − y) ÷ n: the right sign, divided by n | |
| 4 | A bias is learned, its slope is the average of p − y, and it is not priced | |
| 5 | No Python loop over the rows; a shape comment on the main lines | |
| 6 | A stopping rule plus max_steps, and the reason it stopped kept | |
| 7 | `predict_proba` gives probabilities, `predict` applies a threshold | |
| 8 | L2 in two lines (loss and gradient) | |
| 9 | Named at least four tests of part 5, with what each one catches | |
| 10 | Said what you would do about scaling and the learning rate | |

Out of 10. A first attempt from memory often lands at 5 or 6: the safe sigmoid, the clip and the stopping rule are the usual losses. Redo the drill after one day, three days and a week (the spacing of 'Review: numbers and gradients'), with the blank file as it is.

### Key terms

| Term | Meaning |
|---|---|
| **Blank-file exercise** | An interview task that starts from an empty file, or from only the names of the functions, so that every line is yours |
| **Walking skeleton** | The thinnest version of the whole program that runs from start to end; written first, then improved part by part |
| **Vectorized gradient** | The gradient written as whole-array operations, `X.T @ (p - y) / n`, with no Python loop over the rows; 170 times faster than the loop on 10,000 rows |
| **Sanity check** | A tiny case whose answer you know by heart, run before you trust the code: the four orders give a slope of −0.125 at w = 0 |
| **Stopping rule** | The rule that ends the training loop: the gradient's length below a tolerance, the loss change below a tolerance, a maximum number of steps, or early stopping |
| **Early stopping** | Stopping when the loss on a validation set has not improved for a number of steps (the patience), and keeping the best weights |
| **Patience** | How many steps without improvement early stopping waits before it stops |
| **Symptom** | What a bug looks like on the screen: a loss that grows, bounces or reads nan, or weights that differ from the library's |
| **class_weight** | scikit-learn's setting that makes the rows of a rare class count more in the loss; `"balanced"` weighs each class by how rare it is |
| **Gradient check** | Comparing a gradient formula with the slopes measured by nudging, by their relative error; a right formula lands near 1e-11 |

### Common mistakes

- Writing the parts one by one and running nothing until the end. Build the walking skeleton first and run it after every change.
- The sign of the gradient: the loss climbs from 0.693 to 30 and the code runs without an error.
- Forgetting the bias, or its slope: the average probability stays near 0.5 whatever the share of 1s.
- Forgetting ÷ n: the code passes the tiny test and bounces on the real data.
- The textbook sigmoid and an unclipped ln: nan in the loss, and a loss-change rule that never fires.
- Labels as a column (n, 1): a silent (n, n) table, a meaningless loss, 48.5 GB at 77,867 rows. `ravel()` them.
- Pricing the bias, or forgetting the price's slope 2 × l2 × w in the gradient.
- Comparing with scikit-learn's `LogisticRegression()` at its defaults: it adds alpha = 1.0. Set `alpha=0`, or `alpha = 2 × n × l2` for our price.
- A loop that returns only the weights, so nobody knows whether it converged or ran out of steps.
- Testing only on a square table, or with a bias of 0, where a wrong axis or a wrong bias slope hides.
- Calling early stopping a cure for every model: on four weights and 62,293 rows it only cost data.

### Read more

- scikit-learn documentation, [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html): the objective with `alpha` (and `C`, deprecated in 1.10), the note that regularization is applied by default, and `class_weight`.
- Stanford CS231n notes, [*Neural Networks Part 3*](https://cs231n.github.io/neural-networks-3/), section "Gradient checks": the centred formula, the relative error, and the traps (kinks, randomness, a check at a random point).
- Keras documentation, [*EarlyStopping*](https://keras.io/api/callbacks/early_stopping/): the settings `patience`, `min_delta` and `restore_best_weights`, which are the three choices of part 6.
- Google's Machine Learning Crash Course, [*Logistic regression*](https://developers.google.com/machine-learning/crash-course/logistic-regression): the sigmoid, log loss, and why regularization matters for this model.
- Daniel Jurafsky and James H. Martin, *Speech and Language Processing* (3rd edition draft), [chapter 4, *Logistic Regression and Text Classification*](https://web.stanford.edu/~jurafsky/slp3/4.pdf): the gradient derived step by step, mini-batches and regularization.
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996): the L1 price that the follow-up question on regularization may lead to.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 4 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running) for its last two parts; nothing is written to it.

This is a **drill**: you write every line yourself, against the clock. The task is the blank file [`gym/079-drill-logistic-regression-from-a-blank-file/task.py`](../../gym/079-drill-logistic-regression-from-a-blank-file/task.py) (`gym/` holds the tasks you solve yourself, explained in [`gym/README.md`](../../gym/README.md)), and its tests are in [`test_task.py`](../../gym/079-drill-logistic-regression-from-a-blank-file/test_task.py) next to it. The file holds only the names, what goes in and comes out, and the rules; every body is `raise NotImplementedError` ("not written yet"), and it imports nothing: your first line is `import numpy as np`. The model answer is in [Answers: practice](#answers-practice), never in `gym/`, so that the blank file stays blank for your next attempt.

### 1. Before the clock (1 min)

1. **Close every other page**, this one included once you have read these four points. No notes, no earlier gym folder.
2. Open the blank file in your editor and read its docstrings: four functions to fill, `sigmoid()`, `log_loss()`, `loss_and_gradient()` and the class `LogisticRegression` with `fit()`, `predict_proba()` and `predict()`. Only NumPy.
3. **The interviewer.** Nobody is there to answer your clarifying questions, so: say them out loud, then read only the answers to the questions you asked, in [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice*. For anything you did not ask, say your own assumption and go on.
4. To try your code while you write, `uv run python -i gym/079-drill-logistic-regression-from-a-blank-file/task.py` starts Python with the file loaded (`-i` keeps Python open afterwards, so that you can type `sigmoid(2.0)`). If you can, start the voice recorder of your phone: hearing yourself explain is the fastest way to find the silent minutes.

### 2. Fifteen minutes, out loud (15 min)

Start a timer for 15 minutes. Follow the plan of theory part 3, but from memory:

- 0 to 1: restate and clarify.
- 1 to 4: the walking skeleton, run on four rows.
- 4 to 8: the safe sigmoid, the clipped loss, the loss and its gradient, the step.
- 8 to 10: the stopping rule, `steps` and `converged`.
- 10 to 12: the four orders by hand: at w = 0, b = 0 the loss is 0.6931 and the slopes are −0.125 and 0.
- 12 to 14: the L2 price in two lines; labels of any shape with `ravel()`.
- 14 to 15: the cost, and what you would do next.

Stop when the timer rings, even mid-line.

### 3. The tests (1 min)

Run the tests of the blank file (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/079-drill-logistic-regression-from-a-blank-file
```

Before you write anything: `15 failed`. With the model answer: `15 passed` in about 1.5 seconds. Every test that fails says why in its message, often with the likely bug, for example "a positive number means the sign is flipped, −0.5 means you did not divide by n". The groups, which you can run alone with `-k` (for example `-k gradient`):

- **sigmoid** (2 tests): the values 0.5, 0.8808 and 0.1192, the shape kept, and equal to **SciPy's** `expit` (the sigmoid of SciPy, a well-known library of math tools) for scores from −1,000 to 1,000 without a single warning.
- **loss** (5 tests): equal to scikit-learn's `log_loss`; finite when a probability is exactly 0 or 1; the four orders' numbers; the L2 price on the weights only; finite for very sure scores.
- **gradient** (2 tests): the gradient check, without and with a price, on 7 rows and 3 inputs with a bias that is not 0.
- **fit** (3 tests): scikit-learn's weights with `alpha=0` and with `alpha = 2 × n × l2`, to 1e-5; labels as a column or a list; `steps` and `converged`.
- **predict** (1 test), **separable** (1 test) and **one_class** (1 test): theory part 5.

Write the count of passed tests into your notes, and which failed: that is your list for the next attempt.

### 4. The model answer's numbers (1 min)

[`blank_file.py`](../../labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py) holds the model answer, written out exactly as in *Answers: practice*, and checks it: against scikit-learn, with the tests of theory part 5, with the five bugs planted one at a time, and on the late-delivery orders. Open it while it runs: its top lists the parts and explains every word. About 12 seconds:

```bash
uv run python labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py
```

What it printed on our server in one run (some long lines are cut at the end):

```
1. The model answer against scikit-learn, 200 made-up rows, 3 inputs
   94 of 200 labels are 1
   scikit-learn, alpha=0:   weights [1.80043, -2.46154, 0.88518], bias -0.38813
   ours, η = 0.5, tolerance 1e-06: 835 steps, largest difference 3.2e-05
   ours, η = 1.0, tolerance 1e-06: 415 steps, largest difference 3.1e-05
   ours, η = 1.0, tolerance 1e-08: 602 steps, largest difference 3.1e-07
   with l2 = 0.05 (scikit-learn alpha = 2 × n × l2 = 20): ours [0.69751, -0.95092, 0.35566], scikit-...
   time to train (median of 7): ours (η = 1, tolerance 1e-6) 25.4 ms, scikit-learn (alpha=0, default...

2. The tests an interviewer wants to hear
   gradient check, 7 rows, l2 = 0.0: relative error 2.4e-11
   gradient check, 7 rows, l2 = 0.1: relative error 4.2e-11
   the four orders at w = 0, b = 0: loss 0.6931, grad_w [-0.125], grad_b 0.0000   (by hand: 0.6931, ...
   separable, 26 rows,    100 steps: converged False, weights [3.91, 3.65], training rows right 26 of 26
   separable, 26 rows,  1,000 steps: converged False, weights [7.45, 7.58], training rows right 26 of 26
   separable, 26 rows, 10,000 steps: converged False, weights [11.97, 12.4], training rows right 26 of 26
   one class (30 rows, all 1), 1,000 steps: converged False, bias 6.14, smallest probability 0.9963

3. The gradient as a loop over the rows against one vectorized line
   10,000 rows, 3 inputs: loop 70.2 ms, vectorized (with the loss) 0.433 ms, 162 times faster; they a...

4. Five classic bugs, planted one at a time, and the symptom of each
   200 rows, 50 labels are 1 (25.0%); the right answer: 648 steps, loss 0.2761, difference from sciki...
   sign flipped: loss at steps 0, 10, 100, 1,000: 0.693, 5.781, 27.606, 30.396 (it grows)
   no bias: loss 0.5154 instead of 0.2761; average probability 0.505 for a share of 1s of 0.250; wei...
   no ÷ n, η = 0.5, 4 rows: loss at steps 1,998 to 2,000: 0.000, 0.000, 0.000
   no ÷ n, η = 0.5, 200 rows: loss at steps 1,998 to 2,000: 1.718, 2.557, 1.718
      gradient check: relative error 0.995 (1 − 1 ÷ 200 = 0.995)
   no clip, separable data, η = 4: the naive loss is nan from step 5,262 on (last number 5.02e-04); ...
      the rule 'stop when the loss changed by at most 1e-9' fired: never, in 20,000 steps
   y of shape (200, 1): p − y has shape (200, 200); the loss at the right weights reads 1.1623 instea...
      and the step w − η × grad_w crashes: operands could not be broadcast together with shapes (3,)...
      for the 77,867 training orders, p − y would hold 6,063,269,689 numbers: 48.5 GB of float64

5. Four stopping rules on the late-delivery orders (standardized inputs, η = 4)
   early stopping trains on the oldest 62,293 training orders and watches the newest 15,574 (6.23% late)
   gradient length at most 1e-6      95 steps  test log loss 0.168915  top 5%: 76 late  scaled weig...
   loss change at most 1e-9          68 steps  test log loss 0.168912  top 5%: 76 late  scaled weig...
   fixed 20 steps                    20 steps  test log loss 0.168606  top 5%: 72 late  scaled weig...
   early stopping, patience 20      108 steps  test log loss 0.171411  top 5%: 78 late  scaled weig...

6. The model answer on the late-delivery orders, next to scikit-learn (alpha=0)
   ours, η = 0.5: 798 steps, largest difference from scikit-learn 3.3e-05, test log loss 0.168915, t...
   ours, η = 4.0: 95 steps, largest difference from scikit-learn 3.1e-05, test log loss 0.168915, to...
   time to train (median of 5): ours (η = 4) 258 ms, scikit-learn 28 ms
```

What to look at:

- **Part 1:** fifteen minutes of NumPy give scikit-learn's weights to four decimals (3.1e-5), and with the price to 4.6e-8. Ours took 25.6 ms on 200 rows against 2.6 ms for scikit-learn (medians of three runs): its solver, lbfgs (a smarter cousin of gradient descent that also watches how the slopes change from step to step), takes better-aimed steps, as 'Logistic regression by hand' explained.
- **Part 4:** the five symptoms of theory part 4. Read them until you would recognize each one on your own screen.
- **Part 6:** on the 77,867 real orders, the answer of the blank file finds the same 76 late orders among the riskiest 930 as the first model of 'The first model, end to end', in 258 ms against 28 ms.

Without the database, parts 5 and 6 print that they were skipped.

### What you built

- Your attempt in [`gym/079-drill-logistic-regression-from-a-blank-file/task.py`](../../gym/079-drill-logistic-regression-from-a-blank-file/task.py), and fifteen tests, from the sigmoid's safety to separable data, that you can come back to as often as you like: [`test_task.py`](../../gym/079-drill-logistic-regression-from-a-blank-file/test_task.py)
- The model answer, checked against scikit-learn, with the five classic bugs planted and their symptoms measured, and four stopping rules compared on the shop: [`labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py`](../../labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py)
- An answer for Ravi: the bug of his candidate was the sign (the loss grew from 0.693 to 30 without any error); the tests that tell working code from code that runs are a gradient check, the four orders by hand, scikit-learn with `alpha=0` set on purpose, separable data and one class, and labels of any shape; the follow-up answers are in *Answers: interview questions*.

**For the product:** nothing new. The late-delivery model stays scikit-learn's: the same 76 orders, nine times faster to train.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **gradient** is the list of slopes of the loss, one per weight and one for the bias; **η** is the learning rate; **l2** is the price of the squared weights; **separable** data can be split perfectly by a straight line; a **validation set** is rows kept out of training to choose settings.

**1.** What is a walking skeleton, and why write it first in a fifteen-minute blank-file round?

- A. A list of the functions you will write, kept as comments until the end
- B. The thinnest version of the whole program that runs from start to end, so that every later change is small and can be run at once, and a ringing clock still leaves code that runs
- C. The safe sigmoid, because every other part needs it
- D. The tests, written before any code

**Your answer:**

**2.** A candidate's loss printed 0.693, 5.781, 27.606 and 30.396 at steps 0, 10, 100 and 1,000. Which bug is it?

- A. The learning rate is too small
- B. The gradient is not divided by n
- C. The log loss is not clipped
- D. The sign: every step goes uphill (w + η × gradient, or the error written y − p)

**Your answer:**

**3.** Without a bias, on 200 rows with a quarter of them labelled 1, the model's average probability was 0.505 and its loss 0.5154 instead of 0.2761. Why?

- A. The learning rate was too large for a model without a bias
- B. The labels were stored as a column
- C. The inputs are spread around 0, so the score X w of a typical row is near 0 and its probability near 0.5; only a bias can move the average probability to the share of 1s
- D. Without a bias the loss is not convex

**Your answer:**

**4.** With the ÷ n forgotten, η = 0.5 still settled on 4 rows, but on 200 rows the loss bounced: 1.718, 2.557, 1.718. Why?

- A. The gradient was n times too big, so every step was n times too long: like η = 2 on 4 rows and η = 100 on 200; the bug passes the tiny test and breaks on real data
- B. 200 rows are too many for gradient descent
- C. The 200 rows are separable
- D. The tolerance was too small

**Your answer:**

**5.** With the textbook sigmoid and no clip, on separable data, the loss printed nan from step 5,262 on. What else broke, and what did not?

- A. The rule "stop when the loss changed by at most 1e-9" never fired in 20,000 steps, because every comparison with nan is False; the weights were fine, because the gradient p − y needs no logarithm
- B. The weights became nan too, and the model predicted nothing
- C. Nothing broke: nan means the loss is 0
- D. The program stopped with an error at step 5,262

**Your answer:**

**6.** Labels given as a column, shape (200, 1), next to probabilities of shape (200,). At the right weights the loss read 1.1623 instead of 0.2761, without any error. Why?

- A. A column of labels makes the sigmoid overflow
- B. Broadcasting turned (200,) and (200, 1) into a (200, 200) table, every label against every probability, and the loss averaged all 40,000 pairs; `y.ravel()` fixes it, and at 77,867 rows the table would need 48.5 GB
- C. The labels were read as text
- D. The loss was computed on the test set by mistake

**Your answer:**

**7.** How does an L2 price change the code, and which alpha of scikit-learn 1.10 gives the same model for n = 200 rows and l2 = 0.05?

- A. One line in the step, w ← w × (1 − l2); alpha = 0.05
- B. Two lines: + l2 × Σ w² in the loss and + 2 × l2 × w in grad_w, the bias untouched; alpha = 2 × n × l2 = 20, because scikit-learn adds 0.5 × alpha ÷ n × Σ w²
- C. Two lines, as in B; alpha = 2 × l2 = 0.1, because the ÷ n is already in the average
- D. The price goes on the bias too; alpha = 10

**Your answer:**

**8.** On the late-delivery orders, the rule "the loss changed by at most 1e-9" stopped after 68 steps, and the rule "the gradient's length is at most 1e-6" after 95; both found 76 late orders in the top 5%. What is true?

- A. Near the bottom the loss changes very little per step while the weights still move, so the loss-change rule stopped earlier and a little farther from the bottom (0.5001 instead of 0.5004); the gradient's length says how far from flat the ground is
- B. The loss-change rule is always better, because it is faster
- C. The gradient rule overshot the bottom
- D. The two rules found different bottoms

**Your answer:**

**9.** Early stopping (training on the oldest 62,293 training orders, watching the newest 15,574, patience 20) kept the weights of step 108, with a test log loss of 0.171411 against 0.168915 for the full walk. What is the honest reading?

- A. Early stopping found a better model, because it caught 78 late orders
- B. Early stopping is broken for logistic regression
- C. The patience was too short
- D. A model with four numbers and 62,293 rows has nothing to overfit, so stopping early cannot help it, and it cost the fifth of the data held back; it is a guard for models with many weights

**Your answer:**

**10.** On 26 separable rows, `fit()` never converged: the weights grew from (3.91, 3.65) after 100 steps to (11.97, 12.40) after 10,000, and all 26 rows were on their right side. What should the test of this case check?

- A. That the weights equal scikit-learn's with `alpha=0`
- B. That fit() raises an error
- C. That fit() does not crash, the weights stay finite, it reports converged=False after max_steps, and it predicts the training labels; not particular weights, because no best weights exist
- D. That the loss reaches exactly 0

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answer of practice is the code.

A few words appear in almost every question:

- **Logistic regression:** a yes/no model; probability = sigmoid(X w + b), trained by lowering the log loss.
- **Gradient:** the slopes of the loss, one per weight and one for the bias; Xᵀ (p − y) ÷ n for the weights.
- **Regularization (L2):** a price l2 × Σ w² on large weights, added to the loss.
- **Stopping rule:** the rule that ends the training loop.
- **Gradient check:** a gradient formula compared with slopes measured by nudging.

### Machine learning coding round

**1. Write logistic regression from scratch, and tell me how you would test it.**

*The five formulas, a walking skeleton, the safe sigmoid and the clip, a stopping rule that says why it stopped. Then seven tests, each with what it catches.*

**2. How would you add L2 regularization, and what about the bias?**

*Two lines, the slope of the price, why the bias is free, and the setting of scikit-learn that matches.*

**3. When does your training loop stop?**

*Four rules, what each one sees and misses, and what you report.*

**4. Your loss goes up, or prints nan, or your weights do not match scikit-learn. How do you find the bug?**

*Five classic bugs and their symptoms; which check finds each one.*

**5. How do you choose the learning rate, and do you need to scale the features?**

*A limit from the curvature, or rates ten times apart; standardize with training numbers only.*

**6. What changes with a rare class, with more than two classes, and with data that does not fit in memory?**

*One sentence each.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: the bank question "logistic regression with gradient descent" (ML 81) is answered in 'Logistic regression by hand', and this drill is its timed rerun from a blank file. Its follow-up on regularization leads to the bank question on L1 against L2 (ML 118), answered in 'Regularization: L1 and L2'.

## Finish

1. Score your attempt with the checklist of theory part 7 (out of 10), and with the five points of 'Review: numbers and gradients' (out of 10). Then add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 079 | [Drill: logistic regression from a blank file](phase-07-linear-models/079-drill-logistic-regression-from-a-blank-file.md) | Drill | 7/10 | 9/10 | 2027-03-22 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 079 · Drill: logistic regression from a blank file | Late-delivery model, the blank-file answer (NumPy, η = 4, 95 steps) against scikit-learn alpha=0 | weights equal to 3.1e-5, test log loss 0.168915, 76 of 672 late in the top 5%, 258 ms to train | scikit-learn: 28 ms | `uv run python labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py` |
| N+1 | 079 · Drill: logistic regression from a blank file | Gradient of the log loss, 10,000 rows × 3 inputs: vectorized | 0.433 ms | loop over the rows: 73.5 ms (170 times slower) | `uv run python labs/079-drill-logistic-regression-from-a-blank-file/blank_file.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 079: drill, logistic regression from a blank file"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Logistic regression by hand', theory parts 2 and 3: σ(37) is already exactly 1.0 in float64, so for an on-time order ln(1 − p) = ln(0) = minus infinity, and the loss −ln(1 − p) is infinity. The clip moves p to 1 − 2.2e-16 first, and the row costs −ln(2.2e-16) = 36.04, the most any clipped row can cost. Your blank file's `log_loss()` must do the same: a test feeds it probabilities of exactly 0 and 1.
*Why not the others:* A: the model was sure and wrong, the most expensive case. B: nan comes from 0 × (minus infinity), which happens for the other label (a late order with p = 1); here the factor is 1 − y = 1. C: the loss is not the score; at a score of 40 the true loss is about 40, but float64 cannot see it through p.

**2. C.** Taught in 'Logistic regression by hand', theory part 6: scikit-learn's `predict_proba` returns two columns, the probability of 0 and of 1, and `[:, 1]` is the one-number-per-row output of our model. The tests of this drill compare weights instead, which avoids the question.
*Why not the others:* A: the first column is the probability of 0, one minus ours. B: the two columns add up to 1 in every row. D: `predict` gives yes/no answers, not probabilities.

**3. A.** Taught in 'Logistic regression by hand', theory part 6: "above" means strictly above, as in scikit-learn, so a probability of exactly 0.5 is called 0. Your blank file's `predict()` follows the same rule, `proba > threshold`.
*Why not the others:* B: that would need `>=`. C: nothing random happens. D: 0.5 is an ordinary probability.

**4. B.** Taught in 'Many classes: softmax', theory part 7: divide the top and the bottom by e^(z₂) and you get 1 ÷ (1 + e^(z₁ − z₂)) = σ(z₂ − z₁). Only the difference of the two scores matters, which is why logistic regression, with one score, is softmax regression with two classes. That is the answer to the follow-up "and with more than two classes?".
*Why not the others:* A: ignores the first class's score. C: scores can be negative, and this is not how softmax divides. D: the sum of the scores does not decide anything.

**5. B.** Taught in 'Many classes: softmax', theory part 5: computed from the scores as logsumexp(z) − z_right, the cross-entropy needs no clip; for the scores (0, −800) it gave 800.0, while −ln(softmax) gave infinity. Applying softmax yourself and passing probabilities in is a classic bug: the function applies it again, without an error. For two classes the same idea computes the log loss from the score, a second way to avoid ln(0) in your blank file.
*Why not the others:* A: both take the same memory. C: float32 stores probabilities fine. D: the gradient is P − Y whichever way the loss is computed.

**6. A.** Taught in 'Linear regression by gradient descent', theory part 7: "on raw columns the gradient's length is almost all km slope (21,123 at the start), so a tolerance there says little about the bias". The model answer of this drill uses the same rule, the gradient's length at most 1e-6, and it means something only on scaled inputs.
*Why not the others:* B: no walk lands exactly on 0. C: float64 stores any of these numbers. D: the tolerance is on slopes, not in days.

**7. B.** Taught in 'Review: numbers and gradients', theory part 2: clarified, shapes, correct, checked and cost, each counted only if said. "A candidate who types in silence and gets it right scores lower than one who says the shapes, catches a wrong axis with a two-row example, and says what it costs." This drill adds a checklist of what the code must contain, and keeps those five.
*Why not the others:* A: silence loses the points for clarifying, shapes, checks and cost. C: correct code is one of five things. D: a reference library belongs in the tests, never in the answer.

**8. A.** Taught in 'Slopes: the derivative', theory part 7 and its common mistakes: "0.01 off is fine for a slope of 12 and terrible for a slope of 0.02: use the relative error". In float64 a right formula lands near 1e-11, a wrong one far above 1e-3. The gradient check of this drill gave 2.4e-11, and 0.995 for the bug "no ÷ n".
*Why not the others:* B: it is 0 only when the two agree exactly, which rounding never allows. C: it costs one more division, which does not matter. D: the absolute value |a − b| is never negative either; that is not the reason.

**9. D.** Taught in 'Broadcasting: math without loops', the silent trap of a row and a column: (10000,) and (10000, 1) become (1, 10000) and (10000, 1), so the result is (10000, 10000), 100 million numbers of 8 bytes: 800 MB, with no error. A list of 10,000 numbers would take 80 KB. This is bug 5 of this drill.
*Why not the others:* A: that is one list of 10,000 numbers. B: that is two such lists. C: that would be 10 million numbers.

**10. C.** Taught in 'The first prediction': "accuracy misleads when the classes are imbalanced (one answer is rare) and when the two kinds of mistake cost different amounts". "Always on time" scored 96.39% on the exam and caught no late order. This drill's follow-up on rare classes answers with weights per class or a threshold chosen for the job.
*Why not the others:* A: the size and missing values do not make accuracy mislead by themselves. B: accuracy can be computed for any model and threshold. D: those change the number, but do not make accuracy the wrong measure.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Theory part 3: a walking skeleton has every part (fit with a loop, predict_proba, predict), each as simple as possible, and runs from the first minutes. Every later change is a small step you can run, and if the clock rings at minute 12, you show code that runs, with the gradient and the stopping rule in place.
*Why not the others:* A: comments do not run. C: one perfect part and nothing around it is what the skeleton avoids. D: tests come once there is something to test; the skeleton is code.

**2. D.** Theory part 4, bug 1: the loss must fall at a small enough rate; here it climbed to 30 and stayed there, because for very wrong scores the log loss grows only like a straight line. The four orders by hand show it at once: the slope comes out +0.125 instead of −0.125. This was Ravi's candidate.
*Why not the others:* A: a small rate makes the loss fall slowly, never rise. B: a missing ÷ n makes the walk bounce around, not climb steadily. C: a missing clip gives nan, not a growing number.

**3. C.** Theory part 4, bug 2: the score of a typical row is near 0 when the inputs are spread around 0, so its probability is near 0.5; the bias is the number that moves every score at once, and its slope, the average of p − y, pushes the average probability to the share of 1s. Without it the weights twist to make up for it: (1.02, −0.97, 0.19) instead of (1.81, −2.14, 0.33).
*Why not the others:* A: the rate was the same as for the right answer. B: the labels were flat. D: the log loss stays convex without a bias; it has a worse bottom.

**4. A.** Theory part 4, bug 3: without ÷ n the gradient is a sum, n times the average. With η = 0.5 the walk took steps like η = 2 on 4 rows, which still settled, and like η = 100 on 200 rows, which bounced for ever. The gradient check catches it at once: relative error 0.995, which is 1 − 1 ÷ 200.
*Why not the others:* B: the right code settled on the same 200 rows in 648 steps. C: these 200 rows are not separable (the right loss is 0.2761, not 0). D: the tolerance decides when to stop, not whether the walk bounces.

**5. A.** Theory part 4, bug 4: at a score above 37 the textbook sigmoid gives exactly 1.0, ln(1 − p) = minus infinity, and 0 × (minus infinity) = nan. The step uses only p − y, so the weights kept improving (the clipped loss reached 1.40e-4 after 20,000 steps). But `abs(previous - nan) <= 1e-9` is always False, so a loss-change rule never fires, and a plot or an alarm on the loss breaks too.
*Why not the others:* B: the gradient contains no logarithm, so the weights stayed numbers. C: nan means "not a number", never 0. D: NumPy warns but does not stop.

**6. B.** Theory part 4, bug 5: by the broadcasting rule, (200,) and (200, 1) give a (200, 200) table, so the loss was an average over 40,000 pairs of a label and a probability of another row: a number with no meaning, and no error. The step crashes later, `(3,)` against `(3,200)`, which at least is loud. For the 77,867 training orders the table would need 48.5 GB. `y = np.asarray(y, dtype=float).ravel()` at the top of `fit()` prevents it.
*Why not the others:* A: the scores did not change. C: the labels were numbers. D: the same 200 rows were used.

**7. B.** Theory parts 5 and 6: the price l2 × Σ w² goes into the loss and its slope 2 × l2 × w into grad_w; grad_b stays the average of p − y. scikit-learn 1.10 adds 0.5 × alpha ÷ n × Σ w² to the same average log loss, so 0.5 × alpha ÷ n = l2 gives alpha = 2 × n × l2 = 2 × 200 × 0.05 = 20. The weights then matched to 4.6e-8.
*Why not the others:* A: a shrink of the weights at each step is a way to write L2, but its factor is 1 − 2 × η × l2, and alpha must include n. C: the ÷ n in scikit-learn's formula is on alpha, so alpha must be n times larger. D: the bias is not priced, in our code or in scikit-learn's.

**8. A.** Theory part 6: near the bottom each step lowers the loss by tiny amounts, below 1e-9, while the weights still have a few ten-thousandths to go, so the loss-change rule stopped 27 steps earlier, with the weight per spread of distance at 0.5001 instead of 0.5004. The gradient's length measures the slope itself, which is 0 only at the bottom. Here the difference changed nothing on the list (76 both times).
*Why not the others:* B: it stopped earlier and farther from the bottom. C: at η = 4 the walk settles on the bottom. D: the log loss has one bottom; the two rules stopped at two distances from it.

**9. D.** Theory part 6: early stopping protects a model that would fit the noise of its training rows if it walked too long. Four numbers learned from 62,293 rows cannot fit noise, so the validation loss kept improving until step 108 and the best weights were close to the bottom of the smaller training set; they scored worse on the exam (0.171411) because they saw a fifth fewer orders. The 78 against 76 late orders is within what one choice of rows can change.
*Why not the others:* A: the test log loss, which judges every probability, got worse; two more orders in the top 5% is a small difference. B: it works as designed; there is nothing for it to prevent here. C: a longer patience would walk closer to the same bottom, not to a better one.

**10. C.** Theory part 5, test 4: on separable data the loss has no bottom, so no weights are right and any number is arbitrary (scikit-learn's solver stops at some size without a warning). What can be tested is the behaviour: no crash, finite numbers, `converged=False` with `steps == max_steps`, and every training row on its side. With an L2 price the loss has a bottom again, and then weights can be compared.
*Why not the others:* A: scikit-learn with `alpha=0` stops at a size set by its own tolerance; there is nothing to match. B: separable data is legal data; the model must handle it. D: the loss approaches 0 and never reaches it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write logistic regression from scratch, and tell me how you would test it.

- **Clarify:** labels 0/1, NumPy only, regularization or not, the stopping rule, probabilities and labels, the sizes, scaled inputs or not.
- **Plan out loud:** p = σ(Xw + b); **binary cross-entropy** (the log loss) with p clipped to [ε, 1 − ε]; ∇w = Xᵀ(p − y)/n (∇, nabla, means "the gradient along"), ∂b = mean(p − y) (the slope along the bias); w ← w − η∇w; stop when the **gradient norm** (its length) ≤ tol or after max_steps, and record which.
- **Write a walking skeleton first** (fit with a loop, predict_proba, predict), then fill the math: a **numerically stable** sigmoid (one that never overflows) with exp(−|z|), the clipped loss, the vectorized gradient with shape comments. The code is the model answer of [Answers: practice](#answers-practice), about 45 lines.
- **Cost:** O(n × d) time per step, O(n) extra memory.
- **Tests:**
  1. a **gradient check** against central differences (slopes measured by nudging up and down; relative error ~1e-11; catches the sign, ÷ n, the bias, the price);
  2. compare with `LogisticRegression(alpha=0)` of scikit-learn 1.10, whose default alpha=1.0 is L2-regularized (ours matched to 3.1e-5, 3.1e-7 with a tighter tolerance);
  3. a tiny case by hand (four points at w = 0: loss ln 2, gradient (−0.125, 0));
  4. **perfectly separable** data: no crash, finite weights, converged=False, training labels predicted;
  5. a single class: no crash, predicts that class (or a clear error, if that is the design);
  6. shapes: (n,) outputs, y given as (n, 1) or a list;
  7. a fixed **seed** wherever there is randomness (shuffling, random starts).
- **Numbers to quote:** on 77,867 real orders the answer matched scikit-learn to 3.1e-5 with the same 76 late orders in the top 5%; 258 ms against 28 ms, because lbfgs takes better-aimed steps.

#### 2. How would you add L2 regularization, and what about the bias?

- **Two lines:** loss += λ‖w‖² (λ = l2; ‖w‖² is the sum of the squared weights), grad_w += 2λw. Equivalent form: **weight decay** (shrinking every weight by a fixed factor at each step), w ← w(1 − 2ηλ) − η∇(log loss).
- **Not the bias (the intercept):** it sets the base rate, not the trust in a feature; penalizing it pulls predictions towards 0.5. scikit-learn's lbfgs does not penalize it either.
- **Mapping:** scikit-learn 1.10 minimizes mean log loss + 0.5 × alpha/n × ‖w‖², so alpha = 2nλ (ours matched to 4.6e-8 with λ = 0.05, n = 200, alpha = 20). Its default alpha = 1.0, so "plain" needs alpha=0; `C` is deprecated.
- **Why:** it makes the loss strictly convex, so a unique minimizer exists even on separable data (0.907 instead of a weight growing for ever on four separable orders, in 'Regularization: L1 and L2'), and it shrinks weights of correlated features. Scale the features first, or the price depends on units.
- **L1:** λ‖w‖₁ (λ times the sum of the sizes of the weights) gives exact zeros (**feature selection**: weak inputs switched off) but has no slope at 0: use a **proximal** step (a gradient step, then soft-thresholding, which moves each weight a fixed amount towards 0 and stops at 0) or coordinate descent, not plain gradient steps.
- **Probabilistic view:** minimizing the log loss is **maximum likelihood estimation** (MLE: the weights under which the labels we saw are most probable); adding L2 is **MAP** (maximum a posteriori: the most probable weights after a belief that they are small, a bell-curve **prior**), and L1 matches a Laplace prior ('Likelihood and priors').

#### 3. When does your training loop stop?

- **Gradient norm ≤ tol** (my default, 1e-6 on standardized features): the norm (length) of the gradient measures how far the ground is from flat, a **stationary point**; for a convex loss (one valley), the minimum.
- **Loss change ≤ tol:** cheap but can stop early on flat ground (measured: 68 steps against 95, weights off in the fourth decimal) and never fires on nan.
- **max_steps:** always present as a safety net; reaching it means "not converged", and I report it (and warn), as scikit-learn's `ConvergenceWarning` does.
- **Early stopping:** monitor the loss on a validation set (rows kept out of training), stop after `patience` steps without an improvement above `min_delta`, restore the best weights. A regularizer for **high-capacity** models (models with enough weights to fit the noise); on our 4-parameter model it only cost data (test log loss 0.1714 against 0.1689).
- **Report:** steps and the reason (converged / max_steps / diverged). On separable data without a penalty, only max_steps ends the walk.

#### 4. Your loss goes up, or prints nan, or your weights do not match scikit-learn. How do you find the bug?

- **Loss rises steadily** (0.693 → 30): the **sign** of the gradient or of the step. Check the four points by hand.
- **Loss bounces, or is fine on tiny data and unstable on real data:** the learning rate too large, or a missing **÷ n** (the gradient check says 0.995 ≈ 1 − 1/n).
- **nan or inf in the loss:** log(0) from an unclipped loss, or exp overflow from a naive sigmoid; use exp(−|z|) and clip, or compute the loss from the **logits** (the scores): softplus(z) − yz, where softplus(z) = ln(1 + e^z), `np.logaddexp(0, z)`. Check that the inputs hold no NaN.
- **Weights differ from scikit-learn's:** its default alpha=1.0 (set alpha=0), a missing or penalized **bias**, a too-loose tolerance (compare at tol 1e-8), or different scaling on the two sides.
- **A strange loss with no error:** **broadcasting** of y (n, 1) against p (n,), giving an (n, n) table (1.1623 instead of 0.2761; 48.5 GB at 77,867 rows). Assert shapes; ravel y.
- **Method:** a gradient check first, then the tiny case by hand, then the library, then shapes, each with sizes that all differ.

#### 5. How do you choose the learning rate, and do you need to scale the features?

- **From the curvature:** the **Hessian** of the log loss (its table of second slopes, how fast each slope changes) is Xᵀ diag(p(1 − p)) X / n, and p(1 − p) ≤ 1/4, so on standardized features η up to about 8/λ_max(XᵀX/n) is safe from the start (λ_max is the largest stretch of XᵀX/n, the steepest steepness) ('Logistic regression by hand'): η = 1 is safe for most standardized data; η = 4 took 95 steps on the shop, η = 0.5 took 798, to the same answer.
- **Without a formula:** a sweep over rates ten times apart, keeping the largest whose loss falls steadily; or a **line search** (try a step, halve it until the loss falls enough); or a **second-order method** that also uses the curvature (lbfgs, Newton: what scikit-learn does).
- **Scaling: yes.** Standardize with training statistics only (fit the scaler on train, apply it to validation and test). Unscaled features make an **ill-conditioned** bowl (much steeper in one direction than another): in 'Linear regression by gradient descent' the raw km/kg bowl was 1.68 million times steeper in one direction, and 10,000 steps were not enough. Scaling also makes an L2/L1 price fair. Transform the weights back to original units if you need to read them.

#### 6. What changes with a rare class, with more than two classes, and with data that does not fit in memory?

- **Rare class:** weight the loss per class (`class_weight="balanced"`), or keep the probabilities and choose the threshold from the cost of errors (the riskiest 5% of 'Logistic regression by hand'); evaluate with **precision** (of the rows called 1, the share that were 1), **recall** (of the 1s, the share found) and the area under the precision-recall curve, not accuracy ('Rare classes').
- **More than two classes:** **softmax regression** (multinomial logistic regression): K scores, softmax with the max trick (subtract the largest score first), cross-entropy from the scores, gradient Xᵀ(P − Y)/n ('Many classes: softmax'); or **one-vs-rest**, K yes/no models, one per class.
- **Too big for memory:** **mini-batch SGD** (stochastic gradient descent): each step on a random batch of a few hundred rows, shuffled every **epoch** (one pass over all rows), with a learning rate that shrinks over time; stream the data from disk ('Batches, noise and bumpy ground').

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked out loud.

| Your question | The interviewer's answer |
|---|---|
| Are the labels 0 and 1? | Yes. |
| May I use scikit-learn or SciPy? | No: NumPy only. You may use scikit-learn in a test. |
| Do you want regularization? | Not at first. Later: "add L2". |
| How should it stop? | Your choice; tell me what you chose and why. |
| Probabilities, yes/no answers, or both? | Both: `predict_proba` and `predict`, threshold 0.5 by default. |
| How big is the data? | Thousands of rows, a few columns. |
| Are the inputs scaled? | Assume they are; say what you would do if not. |
| Should I handle data where one class is missing? | It must not crash. |

#### The model answer

Put `import numpy as np` at the top of your blank file and fill the bodies with these lines (the docstrings stay as they are). Your lines may look different and still be right: the tests decide.

```python
import numpy as np


def sigmoid(z):
    z = np.asarray(z, dtype=np.float64)
    e = np.exp(-np.abs(z))  # e^(−|z|): between 0 and 1, never overflows
    return np.where(z >= 0, 1 / (1 + e), e / (1 + e))  # the form that fits the sign


def log_loss(y, p):
    eps = np.finfo(np.float64).eps  # about 2.2e-16, the clip scikit-learn uses
    p = np.clip(p, eps, 1 - eps)  # never ln(0)
    return float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))


def loss_and_gradient(X, y, w, b, l2=0.0):
    n = len(y)
    p = sigmoid(X @ w + b)  # (n, d) @ (d,) + one number -> (n,)
    loss = log_loss(y, p) + l2 * np.sum(w**2)  # the price is on the weights, not the bias
    error = p - y  # (n,): probability minus truth
    grad_w = X.T @ error / n + 2 * l2 * w  # (d, n) @ (n,) -> (d,)
    grad_b = float(np.mean(error))  # the bias's column is all ones
    return loss, grad_w, grad_b


class LogisticRegression:
    def __init__(self, learning_rate=0.5, max_steps=10_000, tolerance=1e-6, l2=0.0):
        self.learning_rate = learning_rate
        self.max_steps = max_steps
        self.tolerance = tolerance
        self.l2 = l2

    def fit(self, X, y):
        X = np.asarray(X, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64).ravel()  # a column (n, 1) or a list -> (n,)
        self.weights, self.bias = np.zeros(X.shape[1]), 0.0  # start: every p = 0.5
        self.steps, self.converged = 0, False
        while self.steps < self.max_steps:
            _, grad_w, grad_b = loss_and_gradient(X, y, self.weights, self.bias, self.l2)
            if np.sqrt(grad_w @ grad_w + grad_b**2) <= self.tolerance:
                self.converged = True  # flat enough: the bottom
                break
            self.weights = self.weights - self.learning_rate * grad_w  # minus: downhill
            self.bias = self.bias - self.learning_rate * grad_b
            self.steps += 1
        return self

    def predict_proba(self, X):
        return sigmoid(np.asarray(X, dtype=np.float64) @ self.weights + self.bias)

    def predict(self, X, threshold=0.5):
        return (self.predict_proba(X) > threshold).astype(int)
```

With these lines, `uv run pytest gym/079-drill-logistic-regression-from-a-blank-file` says `15 passed`.

Notes:

- **The gradient is checked before the step**, so a start that is already flat takes 0 steps, and `steps` counts the updates made. When the loop ends without the check passing, `converged` stays False: that is how separable data and one class end.
- **`loss_and_gradient()` computes the loss at every step** although `fit()` does not use it: one more pass over n numbers, cheap next to the two products with X. A faster `fit()` would compute only the gradient; a clearer one prints the loss every hundred steps, which is how you would have seen bug 1.
- **`np.where` computes both forms** of the sigmoid for every score and keeps one; neither can overflow, because e is at most 1. `scipy.special.expit` does the same job, but the round says NumPy only.
- **No standardization inside**: the docstring says the inputs are used as they come. In the interview, say that you would standardize with the training numbers, or offer a `standardize=True` setting as 'Logistic regression by hand' did.
- **A common shorter form** keeps one vector with the bias first and a column of ones in X, as 'Linear regression in one formula' did. It is equally right; then remember that the price must skip the first number.

---

<!-- nav:start -->
**Previous:** [078 · Drill: two pointers on text](078-drill-two-pointers-on-text.md) · **Next:** [080 · Review: linear models](080-review-linear-models.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 13 iterations)
<!-- nav:end -->
