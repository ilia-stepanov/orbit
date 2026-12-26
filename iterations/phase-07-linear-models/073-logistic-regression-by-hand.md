# 073 · Logistic regression by hand

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** open the closed box of 'The first model, end to end'. Write the late-delivery model yourself: a straight line that gives a score, the sigmoid that squeezes the score into a probability between 0 and 1, the log loss that says how wrong a probability is, and its gradient, worked out link by link with the chain rule. Train it with your own gradient descent on the same 77,867 orders, check it against scikit-learn with the penalty switched off, and get the same model: the same weights to four decimal places (and to 5e-8 with a tighter stopping rule), the same log loss, and the same 76 late orders among the riskiest 5% of the exam.

**You will learn:** why a straight line cannot be a probability, and how the sigmoid turns it into one, read out loud and worked by hand; how to compute the sigmoid without overflow for scores of ±1,000; the log loss (also called cross-entropy), what it punishes, why one sure mistake costs so much, and why it is clipped (one row turned a naive version into "not a number", measured); the gradient Xᵀ (p − y) ÷ n, derived in three links with the chain rule, worked for four orders and checked by nudging, and why it is far better than the gradient of the squared error for a probability; how big a learning rate the walk can take (8 ÷ the steepness of the inputs at the start, and 12 still settled on the shop); the threshold and the decision boundary, a straight line, drawn as a text sketch for distance and promised days; why our walk is 11 times slower than scikit-learn's solver for the same answer; what happens when a line separates the two classes perfectly; and the answer to "implement logistic regression with gradient descent".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Linear regression, weight, bias:** a prediction made of each input times its weight, added up, plus a starting number, the bias; X is the table of inputs with a column of ones in front, so the predictions are X w ('Linear regression in one formula').
- **Gradient, chain rule, gradient check:** the gradient is the list of slopes of a function, one per input, and points uphill; the chain rule multiplies the slopes of the links of a chain, each taken at the value that reaches it; a gradient check compares a gradient formula with the gradient measured by nudging ('Slopes: the derivative').
- **Gradient descent, learning rate, shrink factor:** walking downhill by steps of −η × gradient, where η (eta) is the learning rate; on a bowl a × t² one step multiplies the distance to the bottom by 1 − 2aη ('Gradient descent by hand').
- **Standardize, steepness, original units:** standardizing turns each value into (value − training average) ÷ training spread; the steepness of the bowl of the squared error is the stretch of Xᵀ X ÷ n, and the largest learning rate there is 1 ÷ the steepest; weights learned on scaled inputs turn back into per km with w = w′ ÷ spread ('Linear regression by gradient descent').
- **Probability, threshold, the riskiest 5%:** a probability is a number from 0 to 1, how likely something is; a threshold turns it into yes or no (scikit-learn's `predict()` uses 0.5); the first model's riskiest 5% of the exam orders, 930 orders, held 76 of the 672 late ones, against 33.6 for a random pick ('The first model, end to end').
- **e and ln:** e is a fixed number, about 2.718; e^z ("e to the power z") is e multiplied by itself z times, so e² = 7.39 and e⁰ = 1, and e^(−z) is 1 ÷ e^z. ln, the natural logarithm, undoes it: ln(e^z) = z, ln(1) = 0, and the ln of a number between 0 and 1 is negative, for example ln(0.3691) = −1.00 ('How a language model works' used −ln(p) as its loss).
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models.

> **From Leo, head of customer support:** Every morning my team calls the customers on the list of orders most likely to be late, and the list comes from a model nobody here can explain. Last week a customer asked why her order was on it, and all we could say was "the computer said so". Before I keep trusting that list, open the box: build the same model by hand, show me it gives the same list, and tell me what goes on inside.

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

All 10 questions come back to what earlier iterations taught. Two come from 'Linear regression by gradient descent', whose walk and scaling this page reuses; two from 'Linear regression in one formula'; two from 'Slopes: the derivative' (the chain rule and the gradient check behind the new gradient); one from 'Gradient descent by hand' and one from 'The first model, end to end', the model this page rebuilds. Two come from further back: the loss of a language model in 'How a language model works', and the metrics of 'From a business goal to an ML task'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 073` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: X is the table of inputs with a column of ones in front, and Xᵀ is X with rows and columns swapped; a **gradient** is the list of slopes of a function, one per input; **standardizing** a column turns each value into (value − average) ÷ spread.

**1.** *(review: 'Linear regression by gradient descent')* The gradient of the mean squared error is (2 ÷ n) × Xᵀ (X w − y). For the 77,453 training orders and the columns ones, km and kg, what is Xᵀ (X w − y)?

- A. 77,453 numbers: the error of every order
- B. 3 numbers, one per column: the sum over the orders of error times the column's value
- C. A 3 × 3 table, the same as Xᵀ X
- D. One number: the sum of all the errors

**Your answer:**

**2.** *(review: 'Linear regression by gradient descent')* A model learned on standardized inputs has a weight of 0.5 per spread of distance. The training distances have an average of 608.58 km and a spread of 591.79 km. What is the weight per km?

- A. 0.0000014
- B. 0.00042
- C. 0.00082
- D. 0.00085

**Your answer:**

**3.** *(review: 'Slopes: the derivative')* A chain of three links: z = 2w, then p = z², then L = 3p. What is the slope of L with respect to w at w = 1? (The chain rule multiplies the slopes of the links, each taken at the value that reaches it.)

- A. 8
- B. 12
- C. 24
- D. 48

**Your answer:**

**4.** *(review: 'Linear regression in one formula')* Why does the code put a column of ones in front of the inputs before it finds the weights?

- A. To avoid dividing by zero when a column is all zeros
- B. So that bias + w₁ x₁ + w₂ x₂ becomes the dot product of (1, x₁, x₂) with (bias, w₁, w₂), and the bias is found by the same formula as every weight
- C. Because NumPy cannot multiply a table that has fewer than three columns
- D. To mark which rows belong to the training set

**Your answer:**

**5.** *(review: 'Linear regression in one formula')* The mean squared error (MSE) is the average of (prediction − truth)². Which costs more in the sum: one parcel that is 4 days off, or two parcels that are 2 days off each?

- A. The one parcel 4 days off
- B. Both the same: 4 days of error in total either way
- C. The two parcels: two errors cost more than one
- D. It depends on whether the errors are above or below the truth

**Your answer:**

**6.** *(review: 'Slopes: the derivative')* A gradient formula forgot to divide by n = 300, so it gives 300 times the right gradient. What relative error (|a − b| ÷ max(|a|, |b|)) does the gradient check report?

- A. About 1e-12
- B. About 1e-6
- C. About 0.003
- D. About 1

**Your answer:**

**7.** *(review: 'How a language model works')* The loss of one predicted token is −ln(p), where p is the chance the model gave to the token that really came next. What is the loss when that chance was 0.01 (1 in 100)?

- A. 0.01
- B. 1.00
- C. 2.00
- D. 4.61

**Your answer:**

**8.** *(review: 'Gradient descent by hand')* On a bowl a × t², one step of gradient descent multiplies the distance to the bottom by the shrink factor 1 − 2aη. What is that factor for the bowl 2 × (x − 3)² with the learning rate η = 0.1?

- A. 0.6
- B. 0.8
- C. 0.98
- D. 1.4

**Your answer:**

**9.** *(review: 'The first model, end to end')* The first model used scikit-learn's `LogisticRegression()` with its default settings in version 1.10. What does its default setting `alpha=1.0` do?

- A. It sets the learning rate of the solver to 1.0
- B. It makes the model stop after one round of improving the weights
- C. It adds a built-in penalty that keeps the weights small (in 1.10 it replaces the older setting `C`, now deprecated)
- D. It sets the threshold of `predict()` to 1.0

**Your answer:**

**10.** *(review: 'From a business goal to an ML task')* Log loss is one of the offline metrics listed there, next to accuracy, precision, recall and AUC. What does it measure?

- A. How many orders the model scores per second
- B. How far the predicted probabilities are from the truth
- C. The share of yes/no answers that are right
- D. How much money the model saves once it is live

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

From a line to a probability, the sigmoid and how to compute it safely, the log loss, its gradient by the chain rule, the walk, the threshold and the decision boundary, our model next to scikit-learn's, and the one case where no best weights exist. Every new word is explained the first time it appears. Every number about the shop comes from [`late_by_hand.py`](../../labs/073-logistic-regression-by-hand/late_by_hand.py) (practice step 3), run on this server; the times are medians of three runs, listed in [`results.md`](../../labs/073-logistic-regression-by-hand/results.md).

### 1. From a number to a yes or no

'The first model, end to end' answered a yes/no question, "will this order be late?", with a ready-made **logistic regression**: a model that gives, for each order, the **probability** that the answer is yes (a number from 0 to 1: 0.08 means 8 times in 100). It was a closed box. Inside, it does two things:

1. It computes a **score** exactly as linear regression computes a prediction: each input times its weight, added up, plus the bias. For the late-delivery model, z = b + w₁ × km + w₂ × kg + w₃ × days. With X (the inputs with a column of ones in front) and w = (b, w₁, w₂, w₃), all the scores at once are X w, as in 'Linear regression in one formula'. The score is also called the **logit**.
2. It squeezes the score into a probability between 0 and 1 with a function called the sigmoid (part 2).

Why not use the line itself as the probability? A straight line goes on for ever: a parcel sent twice as far gets twice the push, with no ceiling. For an order 5,000 km away with a short promise, a line could say 1.4, and for a parcel next door −0.3. Neither is a probability. A probability must stay between 0 and 1, and it should change most where the answer is unsure and hardly at all where it is already almost certain: an order with a 99% risk cannot get much riskier, however much farther it travels. The sigmoid does exactly this.

**The plan of the page.** A model that learns needs three things, the same three as the line of 'Linear regression by gradient descent': a way to predict (the score and the sigmoid), a **loss** that says how wrong the predictions are (the log loss, part 3), and the gradient of that loss (part 4), so that gradient descent can walk downhill (part 5). Throughout, four made-up orders serve as the worked example:

| Order | Distance x (thousand km) | Late? y |
|---|---|---|
| 1 | 0.5 | 0 (on time) |
| 2 | 1.0 | 1 (late) |
| 3 | 1.5 | 0 (on time) |
| 4 | 2.0 | 1 (late) |

Two of the four are late, and the late ones lean towards the long distances, but not perfectly: order 3 is far and on time. (Part 8 shows why that imperfection matters.)

### 2. The sigmoid: a line squeezed between 0 and 1

> p = σ(z) = 1 ÷ (1 + e^(−z))

Read it as "the probability p is sigma of z: one divided by one plus e to the power minus z". σ is the Greek letter sigma, and the function is called the **sigmoid** ("S-shaped"). Follow what happens:

- A large positive score, z = 10: e^(−10) = 0.0000454 is tiny, so p = 1 ÷ 1.0000454 = **0.99995**: almost certainly yes.
- A score of 0: e⁰ = 1, so p = 1 ÷ 2 = **0.5**: a coin toss.
- A large negative score, z = −10: e^(10) = 22,026 is huge, so p = 1 ÷ 22,027 = **0.0000454**: almost certainly no.
- In between: σ(2) = 1 ÷ (1 + 0.1353) = **0.881**, and σ(−2) = 1 ÷ (1 + 7.389) = **0.119**.

σ(2) + σ(−2) = 1: the curve is symmetric around 0.5, so a score of −2 is as sure of "no" as 2 is of "yes". As a picture, the S shape (scores along, probabilities up):

```
p 1.0 |                            ••••••••
      |                        •••
  0.5 |- - - - - - - - - - - •- - - - - - -
      |                   •••
  0.0 |  ••••••••••••••••
      +------------------+------------------ z
     -6                  0                  6
```

**The four orders.** Take the guess b = −1, w = 1: the scores are −1 + x = −0.5, 0, 0.5, 1, and the probabilities σ(z) are **0.3775, 0.5, 0.6225, 0.7311**. Farther orders get higher probabilities, and none leaves the range 0 to 1.

**Computing it safely.** A computer stores decimal numbers in **float64** (8 bytes, about 16 correct digits), and the largest float64 is about 1.8 × 10³⁰⁸. e^(z) passes it when z is above about 709: it **overflows** and becomes "infinity". Our late-delivery model never gets there (its largest scores are a few units), but models with many inputs, or with inputs that were not scaled, do, and one such row is enough to spoil a whole sum. We tried the two ways of writing the sigmoid on paper for scores from −1,000 to 1,000 (practice step 3, part 1):

| Score z | −1,000 | −40 | 0 | 40 | 1,000 |
|---|---|---|---|---|---|
| 1 ÷ (1 + e^(−z)) | 0.0, with an overflow warning | 4.2e-18 | 0.5 | 1.0 | 1.0 |
| e^z ÷ (1 + e^z) (the same formula, top and bottom multiplied by e^z) | 0.0 | 4.2e-18 | 0.5 | 1.0 | **nan**, with a warning |
| ours | 0.0 | 4.2e-18 | 0.5 | 1.0 | 1.0, no warning |

**nan** means "not a number": the result of infinity ÷ infinity. It spreads silently through every sum it touches. Our `sigmoid()` only ever computes e^(−|z|), which is between 0 and 1 for any z (|z| is z without its sign), and uses the form that fits the sign: 1 ÷ (1 + e^(−z)) when z ≥ 0, e^z ÷ (1 + e^z) when z < 0. Neither form can overflow on its side. It agrees with SciPy's `expit` (the sigmoid of SciPy, a well-known library of math tools) to 15 digits from −1,000 to 1,000, and the test of this page fails on any warning.

One more fact, needed in part 3: in float64, σ(36) = 0.9999999999999998, and **σ(37) = 1.0 exactly**: the difference from 1 is smaller than the last digit float64 can keep. A probability of exactly 1 is a lie the computer tells for any score above 37.

### 3. The log loss: how wrong is a probability?

To learn, the model needs one number that says how wrong its probabilities are. For one order, the **log loss** is

> loss = −[y × ln(p) + (1 − y) × ln(1 − p)]

Read it as "the loss is minus the sum of: y times the natural log of p, plus one minus y times the natural log of one minus p". Because y is 0 or 1, one of the two parts is always zero, and the formula says something short:

- **The order was late (y = 1):** loss = −ln(p). Minus the log of the probability the model gave to "late".
- **The order was on time (y = 0):** loss = −ln(1 − p). Minus the log of the probability it gave to "on time".

In both cases: **minus the log of the probability given to what really happened.** It is the same −ln(p) as the loss of a language model in 'How a language model works', where p was the chance given to the token that really came next. That page called it the **cross-entropy** loss, and the two names mean the same here.

**Worked example.** An order that was late:

| Probability given to "late" | Loss −ln(p) | Reading |
|---|---|---|
| 0.99 | 0.010 | right and sure: almost free |
| 0.8 | 0.223 | right, fairly sure |
| 0.5 | 0.693 | a coin toss |
| 0.1 | 2.303 | wrong, fairly sure |
| 0.001 | 6.908 | wrong and very sure: expensive |

An order on time that got p = 0.8 costs −ln(1 − 0.8) = −ln(0.2) = 1.609. The loss of a model is the average over all orders. At the guess b = 0, w = 0, every probability is 0.5 and every order costs ln(2) = **0.6931**; at b = −1, w = 1 the four orders cost 0.4740, 0.6931, 0.9742, 0.3132, an average of **0.6136**: a better guess.

**What it punishes.** Going from 0.1 to 0.001 on a late order adds 4.6 to its loss; on the way to 0, the loss grows without limit. The log loss forgives "unsure" and punishes "sure and wrong" very hard. A model that learns with it is pushed to give probabilities that are honest: a sure 0.99 must really be right about 99 times in 100. Why exactly this loss is the right one for a model that gives probabilities has a deep answer, the likelihood, which is the subject of 'Likelihood and priors'. Here we take the reason that matters for training, in part 4: its gradient.

**The clip.** Part 2 showed that σ(37) is exactly 1.0. Take an order that is late (y = 1), with a score of 40: p = 1.0, and its loss should be about 0. The first part of the formula is fine, 1 × ln(1) = 0. The second part is (1 − y) × ln(1 − p) = 0 × ln(0) = 0 × (−infinity), and in computer arithmetic that is **nan**, although the 0 in front should make it vanish. One such row and the average loss of 77,867 orders becomes nan, without any error message. Measured (practice step 3, part 1): two orders, a late one with score 40 and an on-time one with p = 0.047, gave a naive log loss of **nan**; ours gave **0.024294**. The cure is to **clip** the probabilities first: every p below a tiny number ε (epsilon) becomes ε, every p above 1 − ε becomes 1 − ε. We use ε = 2.2 × 10⁻¹⁶, the machine epsilon of float64 (the gap between 1 and the next larger float64), the same limit scikit-learn's `log_loss` uses; our function equals scikit-learn's to 12 digits, also on probabilities of exactly 0 and 1. A clipped row can cost at most −ln(ε) = 36.04.

(Libraries also compute the loss straight from the score, without p, which needs no clip: PyTorch's `BCEWithLogitsLoss` does that. 'Many classes: softmax' meets the same trick.)

**One bottom.** 'Batches, noise and bumpy ground' called a loss **convex** when it has one valley and no false bottoms. The log loss of a logistic regression is convex, like the squared error of a line: gradient descent cannot get stuck in a wrong valley.

### 4. The gradient, link by link

The walk needs the slope of the loss along every weight. Follow one order through a chain of three links, as in 'Slopes: the derivative':

> w_j → z = b + Σ w_j x_j → p = σ(z) → loss = −[y ln p + (1 − y) ln(1 − p)]

Read it as "the weights give the score, the score gives the probability, the probability gives the loss". The chain rule says: the slope of the loss along w_j is the product of the three slopes of the links.

**Link 1, the score along w_j:** z changes by x_j for every unit of w_j, because w_j is multiplied by x_j. Slope: **x_j** (for the bias, whose column is all ones: 1).

**Link 2, the sigmoid along the score:** this one needs a small calculation. Write σ(z) = (1 + e^(−z))^(−1), a chain of its own: z → u = 1 + e^(−z) → u^(−1). The slope of u^(−1) is −u^(−2) (the rule "the slope of xⁿ is n × x^(n−1)", with n = −1). The slope of e^(−z) is −e^(−z) (e^z is the one function whose slope is itself, and the minus sign of −z comes out by the chain rule). The product is e^(−z) ÷ (1 + e^(−z))². Split it into two factors: 1 ÷ (1 + e^(−z)), which is σ, times e^(−z) ÷ (1 + e^(−z)), which is 1 − σ. So:

> σ′(z) = σ(z) × (1 − σ(z)) = p × (1 − p)

Read it as "the slope of the sigmoid is p times one minus p". Check by nudging at z = 0: σ(0.001) = 0.50025 and σ(−0.001) = 0.49975, so the slope is 0.0005 ÷ 0.002 = **0.25**, and the formula gives 0.5 × 0.5 = 0.25. The slope is largest, 0.25, at p = 0.5, where the S is steepest, and near 0 where the S is flat.

**Link 3, the loss along p:** the slope of ln(p) is 1 ÷ p. For y = 1 the loss is −ln(p), with slope −1 ÷ p; for y = 0 it is −ln(1 − p), with slope 1 ÷ (1 − p). Both cases in one expression: **(p − y) ÷ (p (1 − p))** (put y = 1 and y = 0 into it to check).

**The product:**

> slope along w_j = x_j × p (1 − p) × (p − y) ÷ (p (1 − p)) = (p − y) × x_j

Read it as "the slope of one order's loss along weight j is the order's error, p minus y, times its value in column j". The p (1 − p) of the sigmoid cancels against the bottom of the loss's slope. That is the whole trick of the log loss. Averaged over the n orders, and written for all the columns at once with Xᵀ as in 'Linear regression by gradient descent':

> ∇loss = Xᵀ (p − y) ÷ n

Read it as "the gradient of the log loss is X transposed, times the errors p minus y, divided by n". ∇ ("nabla") means "the gradient of". It has the shape of the gradient of the squared error, (2 ÷ n) × Xᵀ (X w − y), with the probabilities p in place of the predictions X w, and without the 2. In NumPy: `X.T @ (sigmoid(X @ w) - y) / n`.

**Worked example: the four orders at b = 0, w = 0.** Every p is 0.5:

| Order | x | y | p | p − y | (p − y) × 1 (bias) | (p − y) × x (weight) |
|---|---|---|---|---|---|---|
| 1 | 0.5 | 0 | 0.5 | 0.5 | 0.5 | 0.25 |
| 2 | 1.0 | 1 | 0.5 | −0.5 | −0.5 | −0.5 |
| 3 | 1.5 | 0 | 0.5 | 0.5 | 0.5 | 0.75 |
| 4 | 2.0 | 1 | 0.5 | −0.5 | −0.5 | −1.0 |
| **Sum** | | | | | **0** | **−0.5** |

Divided by 4, the gradient is **(0, −0.125)**. Read it: the slope along the bias is 0, because half the orders are late and 0.5 is already the right average; the slope along the weight is negative, so the step raises the weight: farther orders should get higher probabilities. At b = −1, w = 1 (probabilities 0.3775, 0.5, 0.6225, 0.7311), the errors are 0.3775, −0.5, 0.6225, −0.2689; their sum is 0.2311 and their sum weighted by x is 0.0846, so the gradient is **(0.0578, 0.0211)**. The gradient check of 'Slopes: the derivative' agrees with both, with relative errors of 4.5e-11 and 2.1e-10. On the shop's 77,867 orders, at w = 0, the formula gives (0.42472, −0.02403, −0.00484, 0.00582) for (bias, km, kg, days) on standardized inputs; nudging agrees to 2.0e-11. The bias slope, 0.42472, is 0.5 − 0.0753: the average p (0.5 everywhere) minus the share of late orders (7.53%). One gradient takes **1.11 ms**.

**Why not the squared error?** You could measure a probability's error with (p − y)², as in linear regression. Its slope along the score keeps the sigmoid's factor: 2 (p − y) × p (1 − p). Take a late order (y = 1) that the model gives p = 0.01, sure and wrong. The log loss pushes its score up with a slope of p − y = **−0.99**; the squared error with 2 × (−0.99) × 0.01 × 0.99 = **−0.0196**, about 50 times weaker. The squared error goes quiet exactly when the model is most wrong, because the S is flat there. And with the sigmoid inside, the squared error is no longer convex. The log loss has neither problem. Its slope, p − y, is the plain distance between the probability and the truth.

### 5. Training: the same walk, a new loss

Training is the loop of 'Gradient descent by hand', with the new loss and gradient:

> w ← w − η × Xᵀ (p − y) ÷ n

Read it as "replace the weights by the weights minus the learning rate η times the gradient of the log loss". Our `LogisticRegression` does what `LinearRegressionGD` of 'Linear regression by gradient descent' did: it standardizes the inputs with the same `Standardizer` (averages and spreads of the training orders only), starts at w = 0 (every probability 0.5), walks with the same `gradient_descent()` until the length of the gradient is at most the tolerance, 1e-6, and turns the weights back into per km, per kg and per day with the same formula. The score is a straight line in the inputs, so the conversion of the straight line works unchanged.

**How big a step?** In 'Linear regression by gradient descent', the gradient of the squared error along a weight changes by 2 × (the average of the column squared) for each unit that weight moves, and the largest learning rate was 1 ÷ the steepest steepness. Here the gradient is (p − y) × x, and p moves by p (1 − p) for each unit of score (link 2). So the gradient changes by p (1 − p) × x² instead of 2 × x². Since p (1 − p) is at most 0.25, an eighth of 2, the log loss is at most an eighth as steep, and the largest safe learning rate is at least **8 ÷ the steepest steepness**. On the shop's three standardized inputs the steepest steepness is 1.536 (it is above 1 because distance and promised days move together a little), so the limit at the start, where every p is exactly 0.5, is 8 ÷ 1.536 = **5.2**. We walked with several rates (at most 2,000 steps each):

| Learning rate η | 0.5 | 1 | 2 | 4 | 8 | 12 | 16 |
|---|---|---|---|---|---|---|---|
| Steps to the bottom | 798 | 397 | 196 | **95** | 42 | 30 | never (2,000 steps) |
| Bias after the first step (bottom: −2.597) | −0.21 | −0.42 | −0.85 | −1.70 | −3.40 | −5.10 | −6.80 |

Up to 4, the first step stays on the near side of the bottom. At 8 and 12 it overshoots, yet the walk settles: once the bias moves towards −2.6, most probabilities fall to about 0.075, where p (1 − p) is 0.07, not 0.25, and the bowl near the bottom is flatter than at the start. At 16 the walk never settles: it bounces for 2,000 steps, with a training loss of 0.2657 instead of 0.2595. It does not fly away either, unlike the squared error of 'Gradient descent by hand': for very wrong scores the log loss grows only like a straight line, not like a square. This page uses η = 4, safely below the start limit. (`LogisticRegression` uses η = 1 by default, safe on any standardized inputs whose steepest steepness is below 8.)

**The four orders** need 10 steps at η = 4 (63 at η = 1) and land on

> z = −2.2705 + 1.8164 × x

Read it as "the score is minus 2.27, plus 1.82 per thousand km". The probabilities become 0.2039, 0.3884, 0.6116, 0.7961, and the log loss falls from 0.6931 (at w = 0) to **0.5869**. scikit-learn's `LogisticRegression` with no penalty gives −2.2705 and 1.8164 too. The model cannot get the four right with certainty, because order 3 is far and on time: the best it can do is give the far orders 61% and 80%.

### 6. Predicting: probabilities, a threshold, a boundary

A trained model gives three things for a new order:

- **The score**, z = b + w · x (our `decision_function()`, the name scikit-learn uses).
- **The probability**, p = σ(z) (`predict_proba()`). Ours returns one number per order, the probability of "late"; scikit-learn's returns two columns, the probabilities of 0 and of 1, and `[:, 1]` is ours.
- **A yes/no answer** (`predict()`): 1 when p is above a **threshold**, 0 otherwise. The default is 0.5, and "above" means strictly above, as in scikit-learn, so an order with p exactly 0.5 is called 0. Any other threshold can be given: `model.predict(x, threshold=0.2)`.

**The decision boundary** is the set of inputs at which p equals the threshold: on one side the model says yes, on the other no. At the threshold 0.5, p = 0.5 exactly where z = 0 (part 2). The score is a straight-line expression of the inputs, so the boundary is where a straight-line expression equals a constant:

- **One input:** a point. For the four orders, −2.2705 + 1.8164 × x = 0 gives x = 2.2705 ÷ 1.8164 = **1.25 thousand km**. Orders farther than 1,250 km are called late, nearer ones on time.
- **Two inputs:** a straight line across the plane of the two inputs. **Three inputs:** a flat sheet, a **plane**, through the space of three inputs. In general, a flat cut. This is why logistic regression is called a **linear classifier** (a model that sorts examples into classes with a flat boundary): it can never draw a circle or a curve around a group of orders, unless you give it new columns such as km² ('What a straight line assumes' did that for the line).

For another threshold t, the boundary is where z equals the score whose sigmoid is t, which is ln(t ÷ (1 − t)) (for t = 0.5: ln(1) = 0). A different threshold moves the boundary without turning it: all the boundaries of one model are parallel.

**On the shop, with two inputs.** To draw a boundary on paper we trained a model on two of the three inputs, promised days and distance (94 steps):

> z = −1.7495 − 0.053926 × days + 0.000836 × km

Read it as "the score starts at −1.75, falls by 0.054 for every promised day, and rises by 0.000836 for every km". At the threshold 0.5, the boundary is where z = 0: for a promise of 15 days, km = (1.7495 + 0.053926 × 15) ÷ 0.000836 = 2.5584 ÷ 0.000836 ≈ **3,060 km** (3,062 with all the digits). Every extra promised day moves the boundary 0.053926 ÷ 0.000836 = **64.5 km** farther: a generous promise needs a longer trip to become risky. Only 2 exam orders lie beyond it: this is why the yes/no answer at 0.5 was useless in 'The first model, end to end'.

Leo's list is a threshold too. The riskiest 5% of the exam (930 orders) are the orders above the 930th highest probability, here **0.1671**. Its score is ln(0.1671 ÷ 0.8329) = −1.606, so the boundary moves 1.606 ÷ 0.000836 = 1,921 km nearer, parallel to the first:

| Promised days | km on the boundary at 0.5 | km on the boundary at 0.1671 (Leo's 5%) |
|---|---|---|
| 5 | 2,417 | 494 |
| 15 | 3,062 | 1,140 |
| 30 | 4,030 | 2,108 |
| 40 | 4,676 | 2,753 |

The boundary at 0.1671 as a text sketch (L = on Leo's list, . = not; practice step 3, part 6):

```
        days  4               12              20              28              36              44
    4,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L
    3,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   L   .
    2,000 km  L   L   L   L   L   L   L   L   L   L   L   L   L   .   .   .   .   .   .   .   .
    1,000 km  L   L   L   L   L   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .
      500 km  L   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .
        0 km  .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .   .
```

The edge between the L's and the dots is the straight boundary line, seen on a coarse grid: long trips with short promises are on the list. The two-input model catches 68 late orders in its top 5%; with the weight as a third input, 76.

### 7. Ours next to scikit-learn's, on the shop

The real comparison uses what the first model used: the 77,867 training orders bought before 1 June 2018 (5,862 late, 7.53%), the three inputs, their holes filled with the training medians (443.97 km, 0.8 kg, 24 days) as the first model's `SimpleImputer` (scikit-learn's step that fills holes) did, and the 18,603 exam orders (672 late). One detail must be set by hand: **scikit-learn's `LogisticRegression` regularizes by default.** Its default `alpha=1.0` adds a penalty that keeps the weights small (the objective printed by `help(LogisticRegression)` in version 1.10 is the average log loss plus 0.5 × alpha ÷ n × the sum of the squared weights). Our model has no penalty, so the comparison sets **`alpha=0`**, which the same help text calls "equivalent to unpenalized logistic regression". (The older ways, `C=np.inf` or `penalty=None`, are gone or deprecated in 1.10: always check `help()` of the installed version.) What a penalty is for is the subject of 'Regularization: L1 and L2'.

| | Ours (η = 4, 95 steps) | scikit-learn, alpha=0 | First model (alpha=1.0) |
|---|---|---|---|
| Weights per spread: bias, km, kg, days | −2.5965, 0.5004, 0.0866, −0.4497 | −2.5966, 0.5004, 0.0866, −0.4497 | −2.5965, 0.5002, 0.0865, −0.4491 |
| Weights in original units: per km, per kg, per day | 0.00084552, 0.017638, −0.055134 | 0.00084555, 0.017639, −0.055138 | 0.00084523, 0.017635, −0.055059 |
| Log loss on the training orders | 0.259476 | 0.259476 | 0.259476 |
| Log loss on the exam | 0.168915 | 0.168915 | 0.168906 |
| Late orders among the riskiest 5% (930) | **76** | **76** | **76** |
| Called late at 0.5 | 3 | 3 | 3 |
| Time to train | 345 ms | 32 ms | 56 ms (with the filling step) |

Our weights equal scikit-learn's to four decimal places: the largest difference, on the scaled weights, is 3.1e-5, and the probabilities of the exam orders differ by at most 2.8e-5. With a tighter stopping rule, tolerance 1e-9, our walk needs 163 steps and the difference falls to **5.4e-8**: the gap was our stopping rule, not a different model. The same three signs as 'Randomness you can repeat' printed for the first model (+0.50, +0.09, −0.45 per spread): more distance and more weight raise the risk, a longer promise lowers it. How much each one changes the risk, in words Leo can repeat to a customer, is the subject of 'What the weights mean'. The first model's penalty moved its weights only in the fourth decimal place: alpha=1.0 is divided by 77,867 orders.

So Leo's list is the same list: the same 76 late orders among the 930 calls. And the box is open: a score, a sigmoid, and weights found by walking down the log loss.

**Why 11 times slower?** Our walk takes 95 plain steps of **3.90 ms** each (a loss and a gradient over 77,867 orders). scikit-learn's solver, `lbfgs` (the smarter cousin of our loop that 'Gradient descent by hand' mentioned, which also watches how the slope changes from step to step to guess the curve of the bowl), needed **12 rounds** to reach the same bottom even with a tolerance of 1e-10. Same bottom, fewer steps. That is why the product keeps the library's version: this page is there to see inside it, as the evolution log of the course says ("the same model written by hand, to see inside it").

### 8. When no best weights exist

Change the four orders so that a line separates them perfectly: distances 0.5, 1, 1.5, 2 with late = 0, 0, 1, 1. Every order below 1.25 thousand km is on time, every order above it is late. We walked with η = 4:

| Steps | 100 | 1,000 | 10,000 | 100,000 |
|---|---|---|---|---|
| Weight per thousand km | 14.86 | 23.96 | 33.17 | 42.39 |
| Log loss | 0.0120 | 0.00125 | 0.000125 | 0.0000125 |

The weight never stops growing, and the loss becomes 10 times smaller with every 10 times more steps, but never 0. A steeper S at 1.25 makes every probability surer and every order cheaper, so the walk keeps going: the loss has no bottom, only a floor it approaches for ever. Our model stops at `max_steps` and warns with `NotConvergedWarning`, saying that a line may separate the classes. scikit-learn with `alpha=0` stopped after 16 rounds at a weight of 30.87, **without any warning**: its tolerance was reached, the weight is arbitrary. With its default penalty (`alpha=1.0`) the weight is 0.77: the price on large weights gives the loss a bottom again. Real data with many columns can be separable too (more columns than orders, or one column that gives the answer away), and that is one of the reasons why 'Regularization: L1 and L2' adds that price.

### Key terms

| Term | Meaning |
|---|---|
| **Logistic regression** | A yes/no model: a score b + w · x, squeezed into a probability with the sigmoid; trained by minimizing the log loss |
| **Score (logit)** | b + w₁x₁ + w₂x₂ + ...: the straight-line part of logistic regression, any number from minus infinity to plus infinity; 0 means probability 0.5 |
| **Sigmoid** | σ(z) = 1 ÷ (1 + e^(−z)): an S-shaped function that turns any score into a number between 0 and 1; σ(0) = 0.5, σ(2) = 0.881 |
| **Probability** | A number from 0 to 1 that says how likely something is; here the probability that an order is late |
| **Log loss (cross-entropy)** | The average of −ln of the probability given to what really happened: −[y ln p + (1 − y) ln(1 − p)]; small when sure and right, huge when sure and wrong |
| **Clipping** | Moving probabilities into [ε, 1 − ε] before taking ln, so that a probability of exactly 0 or 1 cannot turn the loss into infinity or nan |
| **Gradient of the log loss** | Xᵀ (p − y) ÷ n: each column dotted with the errors p − y, divided by n; the sigmoid's slope p (1 − p) cancels in the chain rule |
| **Overflow** | A number growing past the largest float64 (about 1.8e308) and becoming infinity; e^z does it above z ≈ 709 |
| **Threshold** | The probability above which the model says yes; 0.5 by default, any other value by choice (Leo's 5% is a threshold of 0.1671) |
| **Decision boundary** | The inputs at which the probability equals the threshold: a point for one input, a straight line for two, a flat plane for three |
| **Linear classifier** | A model that separates the classes with a flat boundary; logistic regression is one |
| **Separable data** | Data in which a flat boundary puts every yes on one side and every no on the other; without a penalty the weights of logistic regression then grow for ever |

### Common mistakes

- Using the line itself as a probability. It leaves the range 0 to 1; the sigmoid keeps it inside.
- Writing the sigmoid as e^z ÷ (1 + e^z), or as 1 ÷ (1 + e^(−z)) for very negative scores. One overflows into nan at z = 1,000, the other warns at −1,000. Compute e^(−|z|) and pick the form by the sign.
- Taking ln of probabilities that can be exactly 0 or 1. σ(37) is already exactly 1.0 in float64, and 0 × ln(0) is nan. Clip first, or compute the loss from the score.
- Keeping the sigmoid's slope in the gradient: (p − y) × p (1 − p) × x is the gradient of the squared error through a sigmoid, not of the log loss. The test of this page shows that the gradient check rejects it.
- Comparing with scikit-learn's `LogisticRegression()` at its defaults. It adds a penalty (alpha=1.0); set `alpha=0` for the plain model, and check the parameter names with `help()`: they changed in version 1.10.
- Training on raw km, kg and days. The walk needs standardized inputs, for the reason of 'Linear regression by gradient descent'; learn the averages and spreads on the training orders only.
- Judging the model by its yes/no answers at 0.5 on rare events. At 0.5 our model called 3 orders late; its probabilities still rank the orders well. Choose the threshold for the job.
- Trusting a solver that "converged" on separable data. The weights are arbitrary; read the warnings, or add a penalty.

### Read more

- scikit-learn user guide, [*Logistic regression*](https://scikit-learn.org/stable/modules/linear_model.html#logistic-regression): the objective with its penalty, the solvers, and the note that regularization is applied by default.
- scikit-learn documentation, [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) (`alpha`, and `C` deprecated in 1.10) and [*log_loss*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.log_loss.html) (the formula and the clip at the machine epsilon).
- SciPy documentation, [*scipy.special.expit*](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.expit.html): the sigmoid used as the reference by the tests of this page.
- Google's Machine Learning Crash Course, [*Logistic regression*](https://developers.google.com/machine-learning/crash-course/logistic-regression): the sigmoid and, on its page *Loss and regularization*, log loss and why the loss without a penalty keeps pushing towards 0 ("asymptotic").
- Daniel Jurafsky and James H. Martin, *Speech and Language Processing* (3rd edition draft of August 2026), [chapter 4, *Logistic Regression and Text Classification*](https://web.stanford.edu/~jurafsky/slp3/4.pdf): the sigmoid, the cross-entropy loss and the derivation of its gradient, step by step.
- Wikipedia, [*Logistic regression*](https://en.wikipedia.org/wiki/Logistic_regression).
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996). It comes back in 'Regularization: L1 and L2', where the price on large weights of part 8 is added.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/073-logistic-regression-by-hand/`](../../gym/073-logistic-regression-by-hand/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/logistic_regression.py`](../../src/scratch/linear/logistic_regression.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the four gaps (5 min)

Open [`gym/073-logistic-regression-by-hand/task.py`](../../gym/073-logistic-regression-by-hand/task.py). Its top explains every word. The **sigmoid** turns a score into a probability, the **log loss** says how wrong the probabilities are, the **gradient** is its list of slopes, one per weight. The standardizing and the loop around the step are given. Four places are marked `# YOUR CODE`:

1. **`sigmoid(z)`**: theory part 2, the safe version: e^(−|z|), then the form that fits the sign, with `np.where`. Two lines.
2. **`log_loss(y, p)`**: theory part 3: clip p into [ε, 1 − ε] with `np.clip`, then the average of −[y ln p + (1 − y) ln(1 − p)]. Two lines.
3. **`log_loss_gradient(xb, y, w)`**: theory part 4, Xᵀ (p − y) ÷ n. One or two lines.
4. **The training step** in `fit()`: w minus the learning rate times the gradient. One line.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/073-logistic-regression-by-hand
```

Before you write anything: `8 failed`. The tests check the sigmoid's values (0.5, 0.881, 0.119) and compare it with **SciPy's** `expit` from −1,000 to 1,000, failing on any overflow warning; compare your log loss with **scikit-learn's** `log_loss`, also on probabilities of exactly 0 and 1; check the gradient of the four orders, (0, −0.125), and compare your gradient with the one measured by nudging (`gradient_check()` of 'Slopes: the derivative'); and check that `fit()` lands on the four orders' −2.2705 and 1.8164 and on scikit-learn's `LogisticRegression(alpha=0)` to four decimal places on made-up data with inputs of very different sizes. When you see `8 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/073-logistic-regression-by-hand/task.py
```

It prints the gradient of the four orders and their trained model, then trains your model on the first model's 77,867 training orders and scores it on the exam. What it printed on our server with the solution, in about 3 seconds:

```
four orders: gradient at (0, 0) [0.0, -0.125]  (page: [0.0, -0.125])
             bias -2.2705, weight 1.8164 after 10 steps  (page: -2.2705, 1.8164); boundary at 1.250 thousand km
shop: 95 steps; score = -1.7721 +0.000846 × km +0.01764 × kg -0.05513 × days
      test log loss 0.1689, riskiest 5%: 76 late of 930, called late at 0.5: 3
      (page: 95 steps; -1.7721 +0.000846 +0.01764 -0.05513; 0.1689, 76 of 930, 3)
```

Your own four lines of NumPy find the same 76 late orders as the ready-made model of 'The first model, end to end'. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`late_by_hand.py`](../../labs/073-logistic-regression-by-hand/late_by_hand.py) uses the finished code of `src/scratch/linear/` and `src/scratch/numbers/`, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About 30 seconds:

```bash
uv run python labs/073-logistic-regression-by-hand/late_by_hand.py
```

What it printed on our server in one run (some long lines are cut at the end, and part 6's sketch is shortened):

```
0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1
   at bias +0, weight +0: probabilities [0.5, 0.5, 0.5, 0.5], log loss 0.6931, gradient [0.0, -0.125]
      nudging agrees: relative error 4.5e-11 (ok: True)
   at bias -1, weight +1: probabilities [0.3775, 0.5, 0.6225, 0.7311], log loss 0.6136, gradient [0.0578, 0.0211]
      nudging agrees: relative error 2.1e-10 (ok: True)
   ours (η = 4): 10 steps (gradient), bias -2.2705, weight 1.8164; scikit-learn (alpha=0): bias -2.2705, ...
   probabilities [0.2039, 0.3884, 0.6116, 0.7961], log loss 0.5869; boundary at 1.2500 thousand km

1. Safety: naive formulas against ours
   scores                 [-1000.0, -40.0, 0.0, 40.0, 1000.0]
   1 / (1 + e^-z)         [0.0, 4.248354255291589e-18, 0.5, 1.0, 1.0]
   e^z / (1 + e^z)        [0.0, 4.248354255291589e-18, 0.5, 1.0, nan]
   ours                   [0.0, 4.248354255291589e-18, 0.5, 1.0, 1.0]
   warnings from the two naive lines: ['invalid value encountered in divide', 'overflow encountered in exp', ...
   sigmoid(36) = 0.9999999999999998, sigmoid(37) = 1.0
   labels [1, 0], probabilities [1.0, 0.04742587317756679]
   naive log loss nan, ours (clipped) 0.024294

2. The data: the first model's orders, inputs and split
   training 77,867 orders, 5,862 late (7.53%); test 18,603, 672 late (3.61%)
   holes filled with the training medians [443.97, 0.8, 24.0]
   standardized inputs: steepest 1.5360, flattest 0.4616

3. The gradient Xᵀ (p − y) ÷ n on 77,867 orders (standardized inputs)
   at w = [0.0, 0.0, 0.0, 0.0]: formula [0.42472, -0.02403, -0.00484, 0.00582], nudging: relative error 2.0e-11 ...
   at w = [-2.0, 0.5, 0.1, -0.4]: formula [0.05173, 0.0157, 0.00449, 0.00027], nudging: relative error 6.6e-11 ...
   one gradient: 1.15 ms (median of 20)

4. Learning rates (at most 2,000 steps each, tolerance 1e-6; the best bias is -2.597)
   limit at the start, where every probability is 0.5: 8 / steepest = 5.21
   η = 0.5     798 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.212
   η = 1.0     397 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.425
   η = 2.0     196 steps, stopped: gradient  training log loss 0.259476; bias after the first step -0.849
   η = 4.0      95 steps, stopped: gradient  training log loss 0.259476; bias after the first step -1.699
   η = 8.0      42 steps, stopped: gradient  training log loss 0.259476; bias after the first step -3.398
   η = 12.0     30 steps, stopped: gradient  training log loss 0.259476; bias after the first step -5.097
   η = 16.0  2,000 steps, stopped: max_steps training log loss 0.265712; bias after the first step -6.795

5. Ours (η = 4) against scikit-learn
   ours: 95 steps (gradient); with tolerance 1e-9: 163; scikit-learn's solver (lbfgs, tol 1e-10): 12 rounds
   scaled: bias, per spread of km, kg, days | original: bias, per km, per kg, per day
   ours, tolerance 1e-6     [-2.596543, 0.500373, 0.08655, -0.449713] | -1.772119, [0.00084552, 0.01763841, ...
   ours, tolerance 1e-9     [-2.596555, 0.500393, 0.086552, -0.449744] | -1.772059, [0.00084555, 0.01763887, ...
   scikit-learn, alpha=0    [-2.596555, 0.500393, 0.086552, -0.449744] | -1.772059, [0.00084555, 0.01763888, ...
   first model (alpha=1.0)  [-2.596502, 0.500203, 0.086533, -0.449101] | -1.773776, [0.00084523, 0.01763506, ...
   largest difference from scikit-learn (scaled): ours 3.1e-05, tight 5.4e-08
   ours                     log loss: training 0.259476, test 0.168915; top 5% (930): 76 late; called late at ...
   scikit-learn, alpha=0    log loss: training 0.259476, test 0.168915; top 5% (930): 76 late; called late at ...
   first model (alpha=1.0)  log loss: training 0.259476, test 0.168906; top 5% (930): 76 late; called late at ...
   largest difference of test probabilities, ours - scikit-learn: 2.8e-05
   time to train (median of 5): ours 351 ms (95 steps), scikit-learn alpha=0 27 ms, first model's pipeline 50 ms
   one step of ours (loss + gradient): 3.57 ms (median of 20)

6. Two inputs: promised_days and distance_km
   score = -1.7495 -0.053926 × days +0.000836 × km; 94 steps
   top 5% of the exam: 68 late of 930; the 930th probability is 0.1671; called late at 0.5: 2
   promised days | km on the boundary at 0.5 | km at the top-5% threshold
               5 |                     2,417 |                        494
              15 |                     3,062 |                      1,140
              30 |                     4,030 |                      2,108
   (the sketch of theory part 6)

7. Four orders that a line separates perfectly: x = 0.5, 1, 1.5, 2, late = 0, 0, 1, 1
   after     100 steps: weight    14.86, log loss 1.20e-02, stopped: max_steps
   after   1,000 steps: weight    23.96, log loss 1.25e-03, stopped: max_steps
   after  10,000 steps: weight    33.17, log loss 1.25e-04, stopped: max_steps
   after 100,000 steps: weight    42.39, log loss 1.25e-05, stopped: max_steps
   scikit-learn alpha=0: weight 30.87 after 16 rounds; warnings: []
   scikit-learn default (alpha=1.0): weight 0.77
```

What to look at:

- **Parts 0 and 3:** the gradient formula agrees with nudging to about 1e-10, on four orders and on 77,867.
- **Part 1:** one of the two paper formulas of the sigmoid gives nan at a score of 1,000, and the naive log loss gives nan for one sure, right order.
- **Part 4:** the limit at the start, 5.2, and the rates that still settle (8, 12) or bounce (16).
- **Part 5:** the same weights to four decimals (5.4e-8 with a tight tolerance), the same log loss, the same 76 of 930, and the time: about 11 times slower than scikit-learn's solver.
- **Parts 6 and 7:** the straight boundary, moved parallel by the threshold; the weight that never stops growing.

We ran the script three times; every number except the times was the same in each run, and the theory gives the medians of the times (345 ms, 32 ms, 56 ms; this fourth run printed 351, 27 and 50). Change the learning rate in part 5 to 8 and see the steps fall to 42; try 16 in `LogisticRegression(learning_rate=16.0)` on the four orders and see whether the walk settles.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_linear_logistic_regression.py
```

[`tests/test_scratch_linear_logistic_regression.py`](../../tests/test_scratch_linear_logistic_regression.py) compares `sigmoid()` with **SciPy's** `expit` to 15 digits from −1,000 to 1,000 without a warning; `log_loss()` with **scikit-learn's** `log_loss` to 12 digits, also on certain hits and certain mistakes; the gradient with nudging, and two classic wrong gradients that the check must reject (one without the ÷ n, one that keeps the sigmoid's slope); and `LogisticRegression` with **scikit-learn's** `LogisticRegression(alpha=0)` on made-up data with 1 to 4 inputs of very different sizes: bias and weights to 4 decimal places and a relative difference of 1e-4, probabilities to 6 decimal places, yes/no answers exactly. It also checks the boundary (points on it have exactly the threshold's probability), the strict "above" of `predict()`, the warning on separable data, and that scikit-learn's default gives other weights than alpha=0. On ours: `24 passed` in about 2 seconds.

The module, [`src/scratch/linear/logistic_regression.py`](../../src/scratch/linear/logistic_regression.py), reuses `Standardizer` and `NotConvergedWarning` of the linear regression by gradient descent and `gradient_descent()` of 'Gradient descent by hand': only the loss, its gradient and the sigmoid are new. Use it like this:

```python
from scratch.linear.logistic_regression import LogisticRegression

model = LogisticRegression(learning_rate=4.0).fit(x_train, y_train)  # standardizes inside
p = model.predict_proba(x_test)  # one probability of "late" per order
late = model.predict(x_test, threshold=0.1671)  # yes/no at Leo's threshold
print(model.bias, model.weights, model.steps, model.converged)
```

### What you built

- The sigmoid, the log loss with its clip, the gradient and the training step, written by you: [`gym/073-logistic-regression-by-hand/task.py`](../../gym/073-logistic-regression-by-hand/task.py)
- The finished module in the library of ideas built by hand: `sigmoid()`, `log_loss()`, `log_loss_of_weights()`, `log_loss_gradient()` and the class `LogisticRegression` with `fit()`, `decision_function()`, `predict_proba()`, `predict()` with any threshold and `decision_boundary()`: [`src/scratch/linear/logistic_regression.py`](../../src/scratch/linear/logistic_regression.py), with tests against scikit-learn and SciPy in [`tests/test_scratch_linear_logistic_regression.py`](../../tests/test_scratch_linear_logistic_regression.py)
- A lab that rebuilds the first late-delivery model by hand and compares it with scikit-learn, draws its boundary and breaks it on separable data: [`labs/073-logistic-regression-by-hand/late_by_hand.py`](../../labs/073-logistic-regression-by-hand/late_by_hand.py), with every number in [`results.md`](../../labs/073-logistic-regression-by-hand/results.md)
- An answer for Leo: the list comes from a score (+0.50 per spread of distance, +0.09 per spread of weight, −0.45 per spread of promised days), squeezed into a probability by the sigmoid. Our hand-written model gives the same weights to four decimals and the same 76 late orders among the 930 calls.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **score** is b + w · x; the **sigmoid** σ(z) = 1 ÷ (1 + e^(−z)) turns it into a **probability** p between 0 and 1; the **log loss** is the average of −ln of the probability given to what really happened; its **gradient** is the list of its slopes, one per weight; the **threshold** is the probability above which the model says yes; **float64** is NumPy's usual decimal number, with about 16 correct digits.

**1.** The four orders' model is z = −2.2705 + 1.8164 × x, with x in thousands of km. What probability of "late" does it give an order of 1,250 km?

- A. 0.50
- B. 0.61
- C. 0.80
- D. 1.00

**Your answer:**

**2.** An order was late (y = 1), and the model gave it a probability of 0.1. What is its log loss?

- A. 0.105
- B. 0.9
- C. 2.303
- D. 10

**Your answer:**

**3.** For one order, what is the slope of its log loss along the weight of input j?

- A. (p − y) × p (1 − p) × x_j
- B. (p − y) × x_j
- C. 2 × (p − y) × x_j
- D. (y − p) × x_j

**Your answer:**

**4.** A late order with a score of 40 made the naive log loss nan ("not a number"), while ours gave 0.024294. Why?

- A. A score of 40 is too large for the sigmoid, which returned nan
- B. σ(40) is exactly 1.0 in float64, and the on-time part of the formula becomes 0 × ln(0), which is nan; clipping p first avoids it
- C. The order had a missing distance
- D. The naive version forgot to divide by n

**Your answer:**

**5.** Why does logistic regression learn with the log loss and not with the squared error (p − y)²?

- A. The squared error cannot be computed for probabilities, only for numbers of days
- B. The log loss is faster to compute, because it needs no square
- C. Through the sigmoid, the squared error's slope keeps the factor p (1 − p), so it almost stops pushing when the model is sure and wrong
- D. The squared error gives the same weights, so the choice is a habit

**Your answer:**

**6.** On the shop, η = 12 reached the bottom in 30 steps, while η = 16 ran 2,000 steps without settling, and its loss never exploded. What happened at 16?

- A. The steps overshot the bottom and kept bouncing; the log loss grows too slowly for very wrong scores to "explode"
- B. The gradient formula stops being right for large learning rates
- C. The walk reached the bottom, but the tolerance was too strict to notice
- D. The standardizer gives other averages for that learning rate

**Your answer:**

**7.** Why does the comparison with scikit-learn set `LogisticRegression(alpha=0)`?

- A. alpha=0 makes scikit-learn use gradient descent like ours
- B. alpha=0 switches off the column of ones
- C. Its default, alpha=1.0, adds a penalty on large weights; ours has none, and alpha=0 removes it
- D. alpha is the learning rate, and 0 means the solver chooses it

**Your answer:**

**8.** Our model trained in 345 ms, scikit-learn's in 32 ms, with the same weights to four decimals. What explains the difference?

- A. scikit-learn uses fewer orders
- B. Our model computes the gradient with a Python loop over the orders
- C. scikit-learn stops much earlier, with a worse model
- D. Our plain walk takes 95 steps; scikit-learn's solver also uses how the slope changes, and needs 12

**Your answer:**

**9.** The two-input model is z = −1.7495 − 0.053926 × days + 0.000836 × km. At the threshold 0.5 its boundary at 15 promised days is at 3,062 km; at Leo's threshold, 0.1671, it is at 1,140 km. What is true about these boundaries?

- A. Both are straight lines, parallel to each other: the threshold moves the line without turning it
- B. They are curves, because the sigmoid is curved
- C. A lower threshold turns the line around the point (0 days, 0 km)
- D. The boundary at 0.1671 is also where the score is 0, measured in other units

**Your answer:**

**10.** On four orders with late = 0, 0, 1, 1 (distances 0.5, 1, 1.5, 2 thousand km), the weight was 14.86 after 100 steps, 33.17 after 10,000 and 42.39 after 100,000. Why does it never stop?

- A. The learning rate is too small to reach the bottom in 100,000 steps
- B. The gradient formula has a sign error that only shows on these labels
- C. Four orders are too few for gradient descent to settle
- D. A line separates the late orders perfectly, so a steeper S always lowers the loss: there is no bottom

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Logistic regression:** a model for yes/no questions: a straight-line score b + w · x, turned into a probability by the sigmoid 1 ÷ (1 + e^(−z)).
- **Log loss (cross-entropy):** the average of −ln of the probability the model gave to what really happened.
- **Gradient descent:** finding the weights by small steps against the gradient (the list of slopes) of the loss; the **learning rate** is the size of a step.
- **Decision boundary:** the inputs at which the probability equals the threshold.

### Machine learning engineering

**1. Implement logistic regression with gradient descent.**

*Sigmoid, loss, gradient, the loop, predict. Say what you standardize, where you start and when you stop.*

**2. Derive the gradient of the log loss.**

*Three links of a chain, and the factor that cancels.*

**3. Why is logistic regression trained with log loss and not with the mean squared error?**

*The slope when the model is sure and wrong, and the shape of the loss.*

**4. How do you make the sigmoid and the log loss numerically stable?**

*Where each one breaks in float64, and the two cures.*

**5. What does the decision boundary of a logistic regression look like, and how does the threshold change it?**

*A flat cut, and what moves when the threshold moves.*

**6. What happens to logistic regression on perfectly separable data?**

*The loss has no bottom; what the weights and the solvers do; the fix.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two, which ask for the same thing in two banks:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 302 · ML 81 | Write logistic regression from scratch, trained with gradient descent | Theory parts 2 to 6 (the sigmoid, the log loss, its gradient, the walk, predicting), practice step 1, and the model answers of interview questions 1 and 2 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 073 | [Logistic regression by hand](phase-07-linear-models/073-logistic-regression-by-hand.md) | Scratch | 7/10 | 9/10 | 2027-03-08 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 073 · Logistic regression by hand | Late-delivery model written by hand (scratch.linear.logistic_regression, gradient descent η = 4 on standardized distance, weight, promised days), 77,867 training orders, exam 18,603 orders from June 2018 | riskiest 5%: 76 of 672 late orders; test log loss 0.168915; weights equal scikit-learn's (alpha=0) to 3.1e-5 (5.4e-8 at tolerance 1e-9); 95 steps, 345 ms | scikit-learn LogisticRegression(alpha=0): 76, log loss 0.168915, 32 ms; the first model (alpha=1.0): 76, 0.168906 | `uv run python labs/073-logistic-regression-by-hand/late_by_hand.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 073: logistic regression by hand"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Linear regression by gradient descent', theory part 2: X w − y is one error per order, and Xᵀ times those errors is one dot product per column of X: for the bias column the sum of the errors, for the km column the sum of each error times its km. So 3 numbers, which 2 ÷ n turns into the 3 slopes. This page's gradient, Xᵀ (p − y) ÷ n, has the same shape, with p − y as the errors.
*Why not the others:* A: that is X w − y before Xᵀ multiplies it. C: Xᵀ X is the table of the normal equation, columns dotted with columns. D: that is only the bias column's sum.

**2. D.** Taught in 'Linear regression by gradient descent', theory part 6: the original weight is the scaled weight divided by the spread, 0.5 ÷ 591.79 = 0.000845 per km. The average only changes the bias. This page turns its weights back the same way: our late model's 0.500 per spread of distance is 0.000846 per km.
*Why not the others:* A: 0.0000014 divides by the spread twice. B: 0.00042 halves the right answer once more. C: 0.00082 divides by the average, 608.58, instead of the spread.

**3. C.** Taught in 'Slopes: the derivative', theory part 6: at w = 1 the chain carries the values 1 → z = 2 → p = 4 → L = 12. The slopes of the links are 2 (z along w), 2z = 4 (p along z, at z = 2) and 3 (L along p); their product is 2 × 4 × 3 = 24. This page's gradient is a chain of three links too: score, sigmoid, loss.
*Why not the others:* A: 8 forgets the outer 3. B: 12 forgets the inner 2. D: 48 counts a 2 twice.

**4. B.** Taught in 'Linear regression in one formula', theory part 3: with a 1 in front of every row, the prediction is the dot product of the row with (bias, w₁, w₂), so one formula finds the bias and the weights together. This page uses the same column: the score of an order is X w, and the bias gets its slope from the column of ones.
*Why not the others:* A: a column of zeros is a different problem; the ones are there for the bias. C: NumPy multiplies tables of any width. D: the split by time decides the training rows, not a column.

**5. A.** Taught in 'Linear regression in one formula', theory part 2: squaring makes a big error count much more than a small one, "one parcel 10 days off costs 100, as much as a hundred parcels 1 day off". 4² = 16 against 2² + 2² = 8. This page's log loss punishes in its own way: sure and wrong costs the most.
*Why not the others:* B: that would be the absolute error, not the squared one. C: two small errors cost less than one big one here. D: the square removes the sign.

**6. D.** Taught in 'Slopes: the derivative', theory part 7: the relative error is |a − b| ÷ max(|a|, |b|). With b = 300 a: |a − 300a| ÷ |300a| = 299 ÷ 300 = 0.997, far above the 1e-6 a right formula passes. This page's tests feed the check two classic wrong gradients of the log loss, and it rejects both.
*Why not the others:* A: 1e-12 is what a right formula gives. B: 1e-6 is the tolerance itself. C: 0.003 would be a gradient off by 0.3%, not 300 times.

**7. D.** Taught in 'How a language model works', theory part 4: the loss is −ln(p), and −ln(0.01) = 4.61. A chance of 0.3691 cost 1.00, a chance of 0.998 cost 0.002. This page's log loss is the same −ln of the probability given to what really happened, for a yes/no answer.
*Why not the others:* A: 0.01 is the chance itself, not its loss. B: 1.00 was the loss of 0.3691. C: 2.00 is −log₁₀(0.01), with the logarithm of base 10 instead of the natural one.

**8. A.** Taught in 'Gradient descent by hand', theory part 4: 1 − 2 × 2 × 0.1 = 0.6. From x = 0 the slope of 2(x − 3)² is 4 × (0 − 3) = −12, the step is −0.1 × −12 = +1.2, and 3 − 1.2 = 1.8 = 0.6 × 3 is left. This page's walk is the same rule on the log loss.
*Why not the others:* B: 0.8 is the factor of a bowl with a = 1. C: 0.98 would need a ten times smaller rate. D: 1.4 adds 2aη instead of subtracting it: that would move away from the bottom.

**9. C.** Taught in 'The first model, end to end', theory part 5: "a built-in penalty that keeps the weights small (the setting `alpha=1.0`; in 1.10 it replaces the older setting `C`, now deprecated)". This page sets alpha=0 to compare scikit-learn's model with ours, which has no penalty.
*Why not the others:* A: lbfgs has no learning rate to set. B: the number of rounds is `max_iter` (100 by default; the model needed 9). D: the threshold of `predict()` is 0.5 and is not a setting of the model.

**10. B.** Taught in 'From a business goal to an ML task': "log loss (how far the predicted probabilities are from the truth)", one of the offline metrics computed on held-out data before a release. This page builds that loss and trains the model with it.
*Why not the others:* A: speed is measured, but it is not log loss. C: that is accuracy. D: money saved is a business result, measured online after the release.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** At 1.25 thousand km the score is −2.2705 + 1.8164 × 1.25 = −2.2705 + 2.2705 = 0, and σ(0) = 1 ÷ (1 + 1) = 0.5. That is why 1,250 km is the model's decision boundary at the threshold 0.5.
*Why not the others:* B: 0.61 is the probability of the order at 1,500 km. C: 0.80 is the order at 2,000 km. D: the sigmoid never reaches 1 for a finite score.

**2. C.** For a late order the loss is −ln(p) = −ln(0.1) = 2.303. The model was fairly sure and wrong, and pays for it: an order given 0.8 would cost 0.223, one given 0.001 would cost 6.908.
*Why not the others:* A: 0.105 = −ln(0.9) is the loss the order would have cost if it had been on time. B: 0.9 is 1 − p, not a loss. D: 10 is 1 ÷ p, without the logarithm.

**3. B.** The three links of theory part 4: the score along w_j has slope x_j, the sigmoid along the score p (1 − p), the loss along p (p − y) ÷ (p (1 − p)). Their product is (p − y) × x_j, because p (1 − p) cancels. For all orders and columns: Xᵀ (p − y) ÷ n.
*Why not the others:* A: that keeps the sigmoid's slope: it is the gradient of the squared error through a sigmoid (without its 2), and the gradient check rejects it. C: the 2 belongs to the squared error of a line. D: the sign is flipped: that slope points downhill, and the step would climb.

**4. B.** σ(37) is already exactly 1.0 in float64. For a late order, (1 − y) × ln(1 − p) = 0 × ln(0) = 0 × (−infinity), and that is nan in floating-point arithmetic, even though the 0 should win. One nan makes the average nan. Clipping p into [2.2e-16, 1 − 2.2e-16] gives ln(2.2e-16) = −36.04 instead, times 0: the row costs about 0, as it should.
*Why not the others:* A: our sigmoid returned 1.0 for a score of 40, a number, not nan. C: the example has no missing input; the missing values were filled with medians. D: dividing by n changes the size of the loss, not whether it is a number.

**5. C.** The slope of (p − y)² along the score is 2 (p − y) × p (1 − p). For p = 0.01 and y = 1: 2 × (−0.99) × 0.0099 = −0.0196, against −0.99 for the log loss: about 50 times weaker, at the moment the model most needs to learn. With the sigmoid inside, the squared error also loses its single valley. The log loss is convex and its slope, p − y, is the plain distance from the truth.
*Why not the others:* A: (p − y)² can be computed for any p; it is a poor teacher, not an impossible one. B: speed is not the reason. D: the two losses have different bottoms and very different walks.

**6. A.** At the start (every p = 0.5) the safe limit was 8 ÷ 1.536 = 5.2. 8 and 12 overshoot at first but settle, because the bowl flattens near the bottom (p around 0.075). At 16 the steps keep overshooting, and the walk bounces for 2,000 steps, with a loss of 0.2657 instead of 0.2595. The loss stays bounded because for very wrong scores −ln(σ(z)) grows like a straight line in z: the loop's "loss grew a million times" rule never fires, and it stops at max_steps.
*Why not the others:* B: the gradient passed the check to 2e-11; the step size is the problem. C: the walk never reached flat ground; its loss stayed above the bottom. D: the standardizer does not depend on the learning rate.

**7. C.** `help(LogisticRegression)` in version 1.10 prints the objective: the average log loss plus 0.5 × alpha ÷ n × the sum of the squared weights, with alpha = 1.0 by default, and says that alpha = 0 is equivalent to unpenalized logistic regression. With alpha=0 both models minimize the same log loss, and their weights matched to 5.4e-8 with a tight tolerance.
*Why not the others:* A: alpha does not change the solver; it stays lbfgs. B: the column of ones is `fit_intercept`, left at True. D: alpha is the strength of the penalty, not a learning rate.

**8. D.** Both find the same bottom. Our loop takes plain steps against the gradient, each of them a loss and a gradient over 77,867 orders (3.90 ms), and needs 95 at η = 4. lbfgs remembers the last few gradients, estimates the curve of the bowl from how they change, and takes better-aimed steps: 12 rounds even at a tolerance of 1e-10.
*Why not the others:* A: both used the same 77,867 orders. B: our gradient is one line of NumPy, 1.11 ms, no Python loop. C: scikit-learn's weights are as good: the same log loss to six digits and the same 76 late orders.

**9. A.** The boundary at a threshold t is where the score equals ln(t ÷ (1 − t)): 0 for t = 0.5, −1.606 for t = 0.1671. The score is a straight-line expression of days and km, so each boundary is a straight line, and a different threshold only changes the constant: the line moves by 1.606 ÷ 0.000836 = 1,921 km at every number of days, parallel to the first. The sketch shows the long trips with short promises on Leo's list.
*Why not the others:* B: the sigmoid is curved, but it turns the same score into the same probability, so "probability = t" is "score = constant", a line. C: the weights, and so the direction of the line, do not change with the threshold. D: the score is 0 on the boundary at 0.5; at 0.1671 it is −1.606.

**10. D.** Below 1.25 thousand km every order is on time, above it every order is late. A steeper S at 1.25 makes every probability surer and every order cheaper, so every step can still lower the loss: it becomes ten times smaller with ten times more steps and never reaches a bottom. Our model warns with `NotConvergedWarning`; scikit-learn with alpha=0 stopped at an arbitrary 30.87 without a warning; its default penalty (alpha=1.0) gives 0.77.
*Why not the others:* A: a larger rate only makes the weight grow faster. B: the same gradient trains the non-separable four orders to a bottom in 10 steps. C: the four non-separable orders worked fine; the problem is the perfect separation, not the count.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Implement logistic regression with gradient descent.

- **Model:** p = σ(Xw), with X the features plus a column of ones for the **intercept** (the bias), σ(z) = 1 ÷ (1 + e^(−z)).
- **Loss:** the mean **binary cross-entropy** (log loss), L = −(1/n) Σ [y log p + (1 − y) log(1 − p)], with p clipped to [ε, 1 − ε].
- **Gradient:** ∇L = Xᵀ (p − y) ÷ n. **Update:** w ← w − η ∇L.
- **Practicalities:** standardize the features with training statistics; start from w = 0; stop when the gradient norm is below a tolerance or after max_steps, and report which; for this loss, η up to about 8 ÷ λ_max(Xᵀ X ÷ n) is safe from the first step (we used 4: 95 steps on 77,867 orders).
- **Predict:** predict_proba = σ(Xw); predict = 1 if p > threshold (0.5 by default, but choose it for the job).

```python
import numpy as np


def sigmoid(z):
    e = np.exp(-np.abs(z))  # never overflows
    return np.where(z >= 0, 1 / (1 + e), e / (1 + e))


def fit(X, y, lr=1.0, steps=10_000, tol=1e-6):
    mean, std = X.mean(0), X.std(0)
    Xb = np.column_stack([np.ones(len(X)), (X - mean) / std])
    w = np.zeros(Xb.shape[1])
    for _ in range(steps):
        grad = Xb.T @ (sigmoid(Xb @ w) - y) / len(y)
        if np.linalg.norm(grad) <= tol:
            break
        w -= lr * grad
    weights = w[1:] / std  # back to original units
    return w[0] - weights @ mean, weights
```

- **Test it:** gradient check against finite differences, and compare with `LogisticRegression(alpha=0)` of scikit-learn 1.10 (its default alpha=1.0 is L2-regularized). Ours matched to four decimals (5.4e-8 at tolerance 1e-9), with the same test log loss and the same top-5% catch.

#### 2. Derive the gradient of the log loss.

- **Chain:** w → z = wᵀx → p = σ(z) → L = −[y log p + (1 − y) log(1 − p)].
- **Links:** ∂z/∂w = x; σ′(z) = σ(z)(1 − σ(z)) = p(1 − p); ∂L/∂p = −y/p + (1 − y)/(1 − p) = (p − y) ÷ (p(1 − p)).
- **Product:** ∂L/∂w = (p − y) x: the p(1 − p) cancels. Over the dataset, **∇L = Xᵀ (p − y) ÷ n**, the same form as linear regression's (with p in place of Xw).
- **Check:** four points x = 0.5, 1, 1.5, 2, y = 0, 1, 0, 1 at w = 0: (0, −0.125); a finite-difference check agreed to ~1e-10 on them and on 77,867 real orders.
- **Bonus:** the Hessian (table of second derivatives) is Xᵀ diag(p(1 − p)) X ÷ n, positive semi-definite, so the loss is **convex**; p(1 − p) ≤ 1/4 bounds its curvature.

#### 3. Why is logistic regression trained with log loss and not with the mean squared error?

- **Gradients:** MSE through a sigmoid has the gradient 2(p − y) p(1 − p) x. When the model is confidently wrong (p near 0 for a positive), p(1 − p) ≈ 0 and learning stalls: at p = 0.01 the push is −0.0196 against −0.99 for log loss, about 50 times weaker. Log loss's gradient is (p − y) x.
- **Shape:** log loss is convex in w; MSE through a sigmoid is not, so it can have flat regions and poor local behaviour.
- **Probabilities:** log loss is a **proper scoring rule**: it is minimized by honest probabilities, and it punishes confident mistakes heavily (−log p).
- **Theory:** minimizing log loss is **maximum likelihood** (choosing the weights that make the observed labels most probable) for a Bernoulli (yes/no) model of the labels, which is the deeper reason ('Likelihood and priors').

#### 4. How do you make the sigmoid and the log loss numerically stable?

- **Sigmoid:** exp(−z) overflows for z < −709 and exp(z) for z > 709 (float64). Use exp(−|z|) and the two algebraically equal forms: 1/(1 + e^(−z)) for z ≥ 0, e^z/(1 + e^z) for z < 0. Measured: the naive e^z/(1 + e^z) gave nan at z = 1,000; or use `scipy.special.expit`.
- **Log loss:** σ(z) rounds to exactly 1.0 for z ≥ 37, so log(1 − p) = −inf and 0 × −inf = nan (measured: one row made the mean nan). Either **clip** p to [ε, 1 − ε] (scikit-learn's log_loss uses the dtype's machine epsilon, so a row costs at most 36.04), or better, compute from logits: L = log(1 + e^z) − y z = **softplus**(z) − y z, with `np.logaddexp(0, z)`; PyTorch's `BCEWithLogitsLoss` does that.
- **Same idea elsewhere:** log-sum-exp for softmax ('Many classes: softmax').

#### 5. What does the decision boundary of a logistic regression look like, and how does the threshold change it?

- **Linear:** p = t ⇔ wᵀx + b = log(t ÷ (1 − t)). For t = 0.5 that is wᵀx + b = 0: a **hyperplane** (a point for one feature, a line for two, a plane for three). Logistic regression is a **linear classifier**; curved boundaries need feature engineering (squares, products) or another model.
- **Threshold:** changes only the constant, so the boundary moves parallel to itself. On the shop with promised days and distance: the 0.5 boundary at 15 days is at 3,062 km and moves 64.5 km per extra day; the top-5% threshold (0.1671) moves it 1,921 km nearer.
- **Rare classes:** with 7.5% positives almost nothing crosses 0.5 (2 to 3 of 18,603 orders); rank by probability or choose the threshold from the cost of errors.

#### 6. What happens to logistic regression on perfectly separable data?

- **No minimizer:** if a hyperplane separates the classes, scaling w up always lowers the log loss, which tends to 0 but never reaches it; the unregularized MLE does not exist, and the weights diverge.
- **Measured:** four separable points, gradient descent: weight 14.86 → 23.96 → 33.17 → 42.39 after 10² → 10⁵ steps, loss falling tenfold per tenfold steps. scikit-learn with alpha=0 stopped at 30.87 without a warning (its tolerance was met); the weights depend on the solver and its stopping rule.
- **Fixes:** **L2 regularization** (scikit-learn's default alpha=1.0 gave 0.77), early stopping, or removing a leaking feature; with many features (d ≥ n) separation is common, which is one reason regularization is the default.

### Answers: practice

The four gaps of `gym/073-logistic-regression-by-hand/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `sigmoid()`, replace `return np.full(z.shape, 0.5)` with:

```python
small = np.exp(-np.abs(z))  # e^(−|z|): between 0 and 1, never overflows
return np.where(z >= 0, 1 / (1 + small), small / (1 + small))
```

For z ≥ 0, small is e^(−z) and the first form is the formula as written; for z < 0, small is e^z and the second form is the same number with top and bottom multiplied by e^z. `np.where` computes both forms for every number and keeps the one that fits the sign; neither can overflow.

**Gap 2**, in `log_loss()`, replace `return 0.0` with:

```python
p = np.clip(p, EPSILON, 1 - EPSILON)  # never exactly 0 or 1
return float(np.mean(-(y * np.log(p) + (1 - y) * np.log(1 - p))))
```

**Gap 3**, in `log_loss_gradient()`, replace `return np.zeros(len(w))` with:

```python
p = sigmoid(xb @ w)  # one probability per row
return xb.T @ (p - y) / len(y)
```

For the four orders at w = (0, 0): p − y = (0.5, −0.5, 0.5, −0.5), Xᵀ (p − y) = (0, −0.5), divided by 4: (0, −0.125).

**Gap 4**, in `fit()`, replace `w = w + 0.0 * gradient` with:

```python
w = w - learning_rate * gradient
```

The minus sign walks downhill. With η = 4 the four orders need 10 steps and the shop 95.

---

<!-- nav:start -->
**Previous:** [072 · Losses: how a model is punished](072-losses-how-a-model-is-punished.md) · **Next:** [074 · What the weights mean](074-what-the-weights-mean.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 19 iterations)
<!-- nav:end -->
