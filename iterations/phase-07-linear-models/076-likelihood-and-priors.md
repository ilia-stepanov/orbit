# 076 · Likelihood and priors

`ML` · `Scratch` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** learn the two standard ways to choose the best numbers of a model: the numbers that make the data most likely (maximum likelihood), and the numbers that are most believable once you also count what you believed beforehand (maximum a posteriori, MAP). Flip a coin three times, get three heads, and watch the first way declare that the coin always lands heads while the second gives a sensible answer; then flip on to 30, 300 and 3,000 and watch the belief fade. Use the same idea to score Orbit's 2,970 sellers fairly, and show, step by step and then with a measurement on the delivery line, that the L2 price of 'Regularization: L1 and L2' is exactly the second way with a bell-curve belief about the weights.

**You will learn:** what a likelihood is, read out loud and worked on three heads, and why we take its logarithm; the maximum likelihood estimate (MLE) of a coin, heads ÷ flips, and where it comes from; why the log loss of logistic regression is the negative log-likelihood of yes/no outcomes; why least squares is the maximum likelihood answer when the errors are bell-shaped, and the best noise spread is the RMSE; a prior, a posterior and Bayes' rule, with a coin; the Beta belief and its one-line update, Beta(a + heads, b + tails); the MAP and the posterior mean, worked as 7/11 and 8/13; a measured table of how the belief stops mattering as flips pile up, and what a wrong belief costs; the same coin on Orbit's sellers, where 1,696 sellers tie at "never late" and a belief breaks the tie; L2 = MAP with a Gaussian prior, step by step with the log, and the price it turns into, λ = σ² ÷ (n τ²), checked on 77,453 orders to 1.5e-9; L1 = MAP with a Laplace prior; the same belief on the yes/no model, and what scikit-learn's default `alpha=1.0` believes; and the answer to "what is the difference between MLE and MAP?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Probability:** a number from 0 to 1 that says how likely something is; for two separate events (two coin flips) the probability of both is the product of their probabilities: 0.5 × 0.5 = 0.25 for two heads.
- **e and ln:** e is a fixed number, about 2.718; ln, the natural logarithm, undoes e to a power: ln(e^z) = z, ln(1) = 0, and ln of a number between 0 and 1 is negative (ln 0.5 = −0.693). The ln of a product is the sum of the lns: ln(a × b) = ln a + ln b.
- **Logistic regression, log loss:** the yes/no model; it gives each row a probability p of "yes", and its loss is the average of −[y ln p + (1 − y) ln(1 − p)] over the rows, where y is 1 for yes and 0 for no ('Logistic regression by hand'). The log loss is −ln(likelihood) ÷ n ('What the weights mean').
- **Linear regression, MSE, RMSE, X:** a prediction made of each input times its weight, plus a bias; X is the table of inputs with a column of ones in front, so the predictions are X w; the MSE is the average of (prediction − truth)², the RMSE its square root, a typical error in days ('Linear regression in one formula').
- **Ridge, λ:** the line with a price on large weights, loss = MSE + λ × (w₁² + … + w_d²), the bias free; its formula is (Xᵀ X + n λ I₀) w = Xᵀ y, where I₀ is the identity table (1 on the diagonal, 0 elsewhere) with a 0 in the corner of the bias; scikit-learn's `Ridge` calls n × λ `alpha`. The lasso charges λ × the sum of the sizes |w| instead ('Regularization: L1 and L2').
- **Standardize, weight per spread:** standardizing turns each value into (value − training average) ÷ training spread; a weight learned on standardized inputs is "days per spread" ('Linear regression by gradient descent').
- **Mean, variance, standard deviation:** the average; the average squared distance from the average; and its square root, the typical distance ('Randomness you can repeat').
- **Gradient descent:** walking downhill on a loss by steps of −η × gradient, where the gradient is the list of slopes ('Gradient descent by hand').
- **NumPy, pytest, scikit-learn, SciPy:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests; scikit-learn is the well-known library of ready-made models; SciPy is a library of math tools, whose `scipy.stats` knows every common probability curve.

> **From Leo, head of customer support:** Customers ask the assistant "can I trust this seller to deliver on time?", and it answers with the seller's own late share. A seller with one order that arrived on time comes out "never late, 100% reliable", above sellers with two hundred orders and a couple of late ones. Customers who believed it are now in my queue. I need a number that is fair to new sellers without promising what nobody knows.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill three gaps, run them on the coin and the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'Regularization: L1 and L2', whose price on the weights this page explains as a belief; two from 'What the weights mean', which first showed the likelihood; one each from 'Logistic regression by hand', 'Losses: how a model is punished' and 'Randomness you can repeat', whose log loss, mean and median, and variance come back here. Two come from further back: the slope measured by nudging in 'Slopes: the derivative' (the practice's walk uses it), and the average of a column with holes in 'NULL: the value that is not there' (an average of 0s and 1s is the first estimate of this page). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 076` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **weight** is the number an input is multiplied by, and the **bias** is the starting number of a prediction; **λ** (lambda) is the strength of a price on the weights; the **log loss** of a yes/no model is the average of −ln(the probability it gave to what really happened).

**1.** *(review: 'Regularization: L1 and L2')* Our ridge loss is MSE + λ × Σ w² (the MSE is an average over the n rows). scikit-learn's `Ridge` minimizes the sum of the squared errors + alpha × Σ w². For λ = 0.1 on 77,453 training orders, which alpha gives the same line?

- A. 7,745.3
- B. 0.1
- C. 0.05
- D. 0.0000013

**Your answer:**

**2.** *(review: 'Regularization: L1 and L2')* Ridge with a huge price, λ = 1,000,000, on the delivery data, with the bias paying no price. What line comes out?

- A. Every weight below 0.0001, and the bias equal to the training average, 13.49 days: a flat line at the average
- B. Every weight and the bias near 0: every prediction near 0 days
- C. The plain line, because the price only matters for near-copies
- D. No line: the formula cannot be solved for so large a λ

**Your answer:**

**3.** *(review: 'What the weights mean')* A yes/no model gave three orders the probabilities of being late 0.9, 0.2 and 0.6. The first and the third were late; the second arrived on time. What is the **likelihood** of the model on these three orders (the probability it gave to everything that really happened, at once)?

- A. 0.108
- B. 0.432
- C. 0.767
- D. 2.3

**Your answer:**

**4.** *(review: 'What the weights mean')* After training the late-delivery model, the average probability it gave to the 77,867 training orders was 0.0753, exactly their late share, 7.53%. Why exactly?

- A. Because the inputs were standardized
- B. At the bottom of the log loss every slope is 0, and the slope along the bias is the average of (p − y); an average of (p − y) of 0 means the average p equals the average y, the late share
- C. Because the model was trained for many steps; with fewer steps the two would differ only by chance
- D. Because scikit-learn's default penalty pulls the probabilities towards the late share

**Your answer:**

**5.** *(review: 'Randomness you can repeat')* The three numbers 1, 3 and 5 are all there is (a population). What is their variance, dividing by n?

- A. 1.333
- B. 1.633
- C. 2.000
- D. 2.667

**Your answer:**

**6.** *(review: 'Losses: how a model is punished')* Five delivery times are 2, 3, 4, 5 and 21 days. One number must be predicted for all five. Which number makes the MSE smallest, and which the MAE (the mean absolute error, the average of |truth − prediction|)?

- A. 7 for both
- B. 7 for the MSE (the mean), 4 for the MAE (the median)
- C. 4 for the MSE, 7 for the MAE
- D. 4 for both

**Your answer:**

**7.** *(review: 'Logistic regression by hand')* The log loss of that page clips every probability into [ε, 1 − ε] with ε = 2.2 × 10⁻¹⁶ (the smallest step a float64 number can take near 1). What is the most that one row can cost?

- A. 0.693
- B. 2.303
- C. 36.04
- D. Without limit (infinity)

**Your answer:**

**8.** *(review: 'Slopes: the derivative')* The central difference (f(x + h) − f(x − h)) ÷ (2h) measures a slope by nudging. For f(x) = x² at x = 3, it gives exactly 6, the true slope, with h = 0.1 and also with h = 1. Why is it exact for any h here?

- A. Because 3 is a whole number
- B. It is not exact: with h = 1 it gives 7
- C. For a parabola the errors of the two sides cancel: (x + h)² − (x − h)² = 4 x h exactly, so dividing by 2h leaves 2x
- D. Because float64 rounds the error away

**Your answer:**

**9.** *(review: 'NULL: the value that is not there')* A column `late` holds the five values 1, 0, NULL, 1, 0. What does `avg(late)` give?

- A. 0.5: avg skips the NULL and divides 2 by the 4 known values
- B. 0.4: the NULL counts as 0, so 2 ÷ 5
- C. NULL, because one value is missing
- D. An error

**Your answer:**

**10.** *(review: 'Regularization: L1 and L2')* What are the L2 price (the sum of the squared weights) and the L1 price (the sum of their sizes) of the weights (3, −0.5)?

- A. 3.5 and 9.25
- B. 9.25 and 9.25
- C. 2.5 and 3.5
- D. 9.25 and 3.5

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Two ways to choose the best numbers, first on a coin, then on the yes/no model, the delivery line and Orbit's sellers. Every new word is explained the first time it appears. Every number about the coin simulations and the shop comes from [`likelihood_and_priors.py`](../../labs/076-likelihood-and-priors/likelihood_and_priors.py) (practice step 3), run on this server; times are medians of three runs, listed in [`results.md`](../../labs/076-likelihood-and-priors/results.md).

### 1. Three heads: the likelihood

You find a coin, flip it three times, and get heads, heads, heads. What is its chance of heads, p? The first way to answer asks, for every possible p: **how probable would the data we saw be, if the chance were p?** That number is the **likelihood** of p. The flips are separate events, so their probabilities multiply:

> L(p) = p × p × p = p³

Read it as "the likelihood of p is p times p times p". For h heads and t tails in general:

> L(p) = p^h × (1 − p)^t

Read it as "the likelihood of p is p to the power of the number of heads, times one minus p to the power of the number of tails". Each head contributes a factor p, each tail a factor 1 − p (the chance of tails).

**Worked numbers**, three heads (lab part 0):

| Chance of heads p | 0.5 | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|
| Likelihood p³ | 0.125 | 0.512 | 0.729 | **1.000** |
| Log-likelihood 3 × ln p | −2.0794 | −0.6694 | −0.3161 | **0** |

The higher p, the more probable three heads become, and p = 1 makes them certain. The **maximum likelihood estimate (MLE)** is the value with the largest likelihood. Here it is p = 1: "this coin always lands heads". It sounds silly, and it is the honest answer of the data alone: they contain no tail.

A likelihood is **not** the probability that p is right. It is the probability of the **data**, with p held fixed. As a curve over p it does not even add up to 1 (the area under p³ from 0 to 1 is 1/4). It ranks the values of p by how well each explains what happened; nothing more.

**Why the logarithm.** With many flips the product becomes a tiny number: 1,000 flips at p = 0.5 give 0.5¹⁰⁰⁰ = 9.3 × 10⁻³⁰², and 1,100 flips give exactly 0 in float64, which cannot store anything that small. The **log-likelihood**, ln L, turns the product into a sum, which stays an ordinary number:

> ln L(p) = h × ln(p) + t × ln(1 − p)

Read it as "the log-likelihood is the number of heads times ln p, plus the number of tails times ln of one minus p". ln only grows when its input grows, so the p with the largest L is also the p with the largest ln L.

**The MLE of a coin, in one line.** The top of the log-likelihood is where its slope is zero. The slope of h ln p is h ÷ p, and of t ln(1 − p) it is −t ÷ (1 − p):

> h ÷ p − t ÷ (1 − p) = 0   →   p̂ = h ÷ (h + t)

Read it as "the estimate p-hat is the number of heads divided by the number of flips" (the hat ^ marks a value estimated from data). **Worked:** 7 heads in 10 flips give p̂ = 0.7, and the log-likelihood there, 7 ln 0.7 + 3 ln 0.3 = −6.109, is above its value at 0.6 (−6.325) and at 0.8 (−6.390). For three heads, 3 ÷ 3 = 1. The MLE of a coin is the share of heads, the same number as `avg()` over a column of 0s and 1s.

The probability of "h heads in n flips, in **any** order" (the **binomial** probability) adds one more factor, C(n, h), the number of orders in which the heads can fall: C(3, 2) = 3 (HHT, HTH, THH). It does not depend on p, so it does not move the top. Our `binomial_log_pmf()` includes it and is tested against SciPy's `binom.logpmf`.

### 2. The likelihood of a yes/no model is its log loss

Logistic regression is a coin for every row: it gives order i its own chance pᵢ of "late". One outcome of a yes/no event with chance p is called a **Bernoulli** outcome: P(1) = p and P(0) = 1 − p, which can be written in one formula:

> P(y) = p^y × (1 − p)^(1 − y)

Read it as "the probability of the outcome y is p to the power y, times one minus p to the power one minus y". For y = 1 the second factor is (1 − p)⁰ = 1, leaving p; for y = 0 the first is p⁰ = 1, leaving 1 − p. The likelihood of the model is the product over the rows, and its logarithm the sum:

> ln L = Σ [yᵢ ln pᵢ + (1 − yᵢ) ln(1 − pᵢ)]

Read it as "the log-likelihood is the sum over the rows of y-i times ln p-i plus one minus y-i times ln of one minus p-i". Every term is minus the log loss of one row of 'Logistic regression by hand'. So:

> log loss = −ln L ÷ n

This is the formula that 'What the weights mean' checked on four made-up orders (likelihood 0.0956, log loss −ln(0.0956) ÷ 4 = 0.5869); now you see where it comes from. **Training logistic regression by its log loss is maximum likelihood**, with the chance of each row given by the sigmoid of its score. A model with no input, only a bias, is the coin of part 1: its best p is the share of 1s, and the trained late-delivery model gave its training orders an average probability of 0.0753, their late share. Our `bernoulli_log_likelihood()` is tested against the sum of SciPy's `bernoulli.logpmf` and against −n × scikit-learn's `log_loss`.

### 3. Bell-curve noise: least squares is the MLE

A straight line does not hit every order; the **residual** e = truth − prediction is what is left. Suppose the residuals are random noise shaped like a bell, the **Gaussian** (or **normal**) curve: most residuals near 0, fewer far away, in a symmetric shape whose width is the spread σ (sigma, its standard deviation). The probability density of one residual e (how likely values near e are) is:

> density(e) = 1 ÷ √(2π σ²) × e^(−e² ÷ (2σ²))

Read it as "the density of e is one over the square root of two pi sigma squared, times e to the power of minus e squared over two sigma squared" (the first e is the number 2.718, the second the residual). The farther a residual is from 0, the smaller its density, and the fall is fast: at 2σ the density is e⁻² = 0.135 times its top. For n separate residuals the densities multiply, and the log-likelihood is a sum:

> ln L = −(n ÷ 2) × ln(2π σ²) − Σ eᵢ² ÷ (2σ²)

Read it as "the log-likelihood is minus n over two times ln of two pi sigma squared, minus the sum of the squared residuals over two sigma squared". **Worked:** residuals 1, −1 and 2 with σ = 1: −1.5 × ln(2π) − (1 + 1 + 4) ÷ 2 = −1.5 × 1.8379 − 3 = **−5.7568**, which our test checks against the sum of SciPy's `norm.logpdf`.

Look at what depends on the weights of the line: only the residuals, in Σ e² = n × MSE. With a minus sign in front, **the largest likelihood is the smallest MSE**: the least-squares line of 'Linear regression in one formula' is the MLE when the noise is a bell curve. That is the reason behind "why squared errors" that 'What a straight line assumes' promised. The same reasoning with a noise shaped like a sharp-peaked tent, e^(−|e| ÷ b), gives Σ |e| instead: the MAE, whose best single number is the median ('Losses: how a model is punished').

**The best noise spread** is found the same way, by setting the slope along σ to zero: σ̂² = Σ e² ÷ n, so **σ̂ is the RMSE of the residuals**. It divides by n, like the population variance of 'Randomness you can repeat'. On the delivery line with km, kg and promised days (standardized, 77,453 training orders, lab part 4), least squares gives 2.8011, 0.5145 and 2.1584 days per spread, and σ̂ = **8.9943** days. Any other σ explains the residuals worse:

| σ (days) | 6 | 8 | **8.9943** | 10 | 12 |
|---|---|---|---|---|---|
| Gaussian log-likelihood of the 77,453 residuals | −296,976.0 | −281,184.7 | **−280,033.6** | −280,845.4 | −285,394.1 |

A caution: 'What a straight line assumes' found that these residuals are not bell-shaped at all (a long right tail of late parcels, skewness 4.37). The least-squares line is still the line with the smallest MSE, but "it is the most likely line" holds only as far as the bell-curve story holds.

### 4. A belief before the data: prior, posterior, Bayes' rule

The MLE listens only to the data. But before flipping you already knew something: almost every coin in the world is close to fair, and a coin that always lands heads is a trick. The second way to choose writes that knowledge down as a **prior**: a probability for every possible value of p **before** the data. After the data, the belief is updated into the **posterior**, the belief **after** the data, by **Bayes' rule**:

> posterior(p) = likelihood(p) × prior(p) ÷ P(data)

Read it as "the posterior of p is the likelihood of p times the prior of p, divided by the probability of the data". P(data) is the same number for every p; its only job is to make the posterior add up to 1. So the shape of the belief after the data is **likelihood × prior**: values the data like and values you believed in both score high. An everyday picture: a new restaurant with one five-star review. You do not conclude it is the best in town; you start from "restaurants are usually fine" and move a little towards "great". One review moves you a little, a thousand reviews move you all the way.

For a chance between 0 and 1, the standard belief is the **Beta distribution**, Beta(a, b):

> prior(p) = p^(a − 1) × (1 − p)^(b − 1) ÷ B(a, b)

Read it as "the Beta density at p is p to the power a minus one, times one minus p to the power b minus one, divided by B of a and b", where B(a, b) is the number that makes the area under the curve 1 (computed from the Gamma function Γ, the factorial of real numbers: Γ(m + 1) = m!). The shape tells the belief:

- **Beta(1, 1)** is flat, density 1 everywhere: "I know nothing; every p is as believable as any other".
- **Beta(2, 2)** is a low hill around 0.5: density 1.5 at 0.5, 0.54 at 0.9.
- **Beta(5, 5)** is a clear hill around 0.5: density 2.46 at 0.5, 0.41 at 0.8, 0.04 at 0.9, and 0 at p = 1. "Probably close to fair." This page uses it.
- **Beta(50, 50)** is a narrow spike at 0.5: "I am nearly sure it is fair".

Read a and b as made-up flips seen before: Beta(5, 5) acts like 4 heads and 4 tails already seen (a − 1 and b − 1, for the peak), the larger a + b, the firmer the belief.

### 5. The coin's posterior in one line: MAP and posterior mean

Multiply the Beta prior by the likelihood of h heads and t tails:

> p^(a − 1) (1 − p)^(b − 1) × p^h (1 − p)^t = p^(a + h − 1) (1 − p)^(b + t − 1)

The result has the same shape as the prior, with new numbers:

> Beta(a, b) and h heads, t tails  →  Beta(a + h, b + t)

Read it as "a Beta prior, after h heads and t tails, becomes Beta of a plus h and b plus t": add the heads to a and the tails to b. A prior whose posterior has the same form is called **conjugate**; the Beta is conjugate to coin flips, which is why the whole update is one line of code (`beta_posterior()`).

**Worked, three heads with Beta(5, 5):** Beta(5 + 3, 5 + 0) = **Beta(8, 5)**. Two numbers summarize it:

> MAP = (A − 1) ÷ (A + B − 2)        posterior mean = A ÷ (A + B)

Read them as "the MAP is A minus one over A plus B minus two; the posterior mean is A over A plus B", for the posterior Beta(A, B). The **maximum a posteriori (MAP)** estimate is the value with the largest posterior, the peak of the belief after the data; the **posterior mean** is its average. For Beta(8, 5): MAP = 7 ÷ 11 = **0.636**, posterior mean = 8 ÷ 13 = **0.615**. The same peak, found on a grid of likelihood × prior:

| p | 0.3 | 0.5 | **0.636** | 0.8 | 0.9 | 1.0 |
|---|---|---|---|---|---|---|
| prior Beta(5, 5) | 1.225 | 2.461 | 1.810 | 0.413 | 0.041 | 0 |
| likelihood p³ | 0.027 | 0.125 | 0.257 | 0.512 | 0.729 | 1.000 |
| prior × likelihood | 0.033 | 0.308 | **0.466** | 0.211 | 0.030 | 0 |

The data pull towards 1, the belief towards 0.5, and the peak lands between them. **How unsure** the belief still is comes from its variance, A B ÷ ((A + B)² (A + B + 1)) = 40 ÷ (169 × 14) = 0.0169, a standard deviation of **0.130**: three flips leave a wide belief.

The prior decides how far the answer moves (lab part 0):

| Prior | MAP | Posterior mean | Posterior standard deviation |
|---|---|---|---|
| Beta(1, 1), flat | **1.000** (= the MLE) | 0.800 | 0.163 |
| Beta(2, 2) | 0.800 | 0.714 | 0.160 |
| Beta(5, 5) | **0.636** | 0.615 | 0.130 |
| Beta(50, 50) | 0.515 | 0.515 | 0.049 |

With a flat prior, the MAP equals the MLE: a belief that adds nothing changes nothing. The posterior mean with a flat prior, (h + 1) ÷ (n + 2) = 4 ÷ 5 = 0.8, is Laplace's old "rule of succession", and Beta(2, 2)'s MAP, (h + 1) ÷ (n + 2), is the same "add one head and one tail" trick, called **add-one (Laplace) smoothing** when it is used on counts of words.

### 6. More flips: the data outvote the belief

Keep the three heads and let a fair computer coin flip on (seed 76; lab part 1), with the prior Beta(5, 5):

| Flips | Heads | MLE | MAP | Posterior mean | Posterior sd | MAP − MLE |
|---|---|---|---|---|---|---|
| 3 | 3 | 1.000 | 0.636 | 0.615 | 0.130 | −0.364 |
| 30 | 16 | 0.533 | 0.526 | 0.525 | 0.078 | −0.007 |
| 300 | 146 | 0.487 | 0.487 | 0.487 | 0.028 | +0.000 |
| 3,000 | 1,501 | 0.500 | 0.500 | 0.500 | 0.009 | −0.000 |

The prior is worth 8 made-up flips (for the peak). Against 3 real flips it is a lot; against 300 it is nothing, and MAP and MLE agree to three decimals. The belief also narrows: its standard deviation falls about as 1 ÷ √n (0.078 at 30 flips, 0.028 at 300, 0.009 at 3,000).

One sequence is one story. The lab also drew **10,000 sequences** for each number of flips, from a fair coin and from a bent coin with a true chance of 0.8, and measured the average distance of each estimate from the truth (lab part 2):

| Flips | Fair coin (0.5): MLE | MAP | mean | MLE says "always" or "never" | Bent coin (0.8): MLE | MAP | mean | MLE says "always" or "never" |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2491 | 0.0679 | **0.0575** | 24.7% | **0.2036** | 0.2181 | 0.2307 | 51.7% |
| 10 | 0.1223 | 0.0680 | **0.0612** | 0.2% | **0.0959** | 0.1344 | 0.1509 | 10.6% |
| 30 | 0.0721 | 0.0569 | **0.0541** | 0.0% | **0.0573** | 0.0699 | 0.0777 | 0.1% |
| 300 | 0.0232 | 0.0226 | 0.0225 | 0.0% | 0.0184 | 0.0189 | 0.0193 | 0.0% |
| 3,000 | 0.0072 | 0.0072 | 0.0072 | 0.0% | 0.0058 | 0.0058 | 0.0059 | 0.0% |

Read it in three lines:

- **A right belief helps with little data.** For the fair coin, after 3 flips the MLE is off by 0.25 on average (a quarter of the time it says "always" or "never": 2 of the 8 equally likely sequences are all heads or all tails), while the MAP is off by 0.07.
- **A wrong belief hurts with little data.** For the bent coin, the prior pulls towards 0.5, the wrong place, and the MAP is worse than the MLE at 3, 10 and 30 flips.
- **Either way, it fades.** At 300 flips the three estimates are within 0.001 of each other; at 3,000 they are the same. The prior matters when data are few, and that is exactly when you should think hardest about which prior is honest.

### 7. Orbit's sellers: the same coin, 2,970 times

Leo's problem is this coin. Each seller is a coin whose "heads" is a late order (lab part 3, all 96,470 delivered orders; an order with two sellers counts for both). The MLE of a seller's late share is late ÷ orders. Of the 2,970 sellers, **1,052 have at most 3 orders**; 931 of those were never late, and 51 were always late. **1,696 sellers tie at the best possible MLE, 0**, and 931 of them have at most three orders. A ranking by MLE alone cannot tell them apart: sorted by MLE (with ties left in the order of the seller's id, as a sort with no second rule leaves them), the ten "most punctual" sellers have 3, 1, 1, 1, 2, 1, 1, 3, 23 and 11 orders.

The belief: across the shop, 6.77% of orders are late. Take the prior Beta(1.35, 18.65), a Beta with average 0.0677 and a + b = 20, "a seller is like an average seller, worth 20 orders of evidence". The posterior mean of a seller is then:

> posterior mean = (late + 1.35) ÷ (orders + 20)

Read it as "the seller's late orders plus 1.35, divided by the seller's orders plus 20". **Worked:** one order, on time: 1.35 ÷ 21 = **0.065**, almost the shop's average: one order says almost nothing. 112 orders, none late: 1.35 ÷ 132 = **0.010**. 234 orders, 2 late: 3.35 ÷ 254 = **0.013**, better than a seller with 65 orders and none late (1.35 ÷ 85 = 0.016). The ten "most punctual" sellers by posterior mean have 112, 91, 90, 86, 234, 136, 133, 65, 65 and 63 orders: proof, not luck. This is the number Leo's assistant should say, with the count next to it.

The strength 20 is a setting, chosen here by judgement; it can also be estimated from the spread of the sellers' late shares (that is called **empirical Bayes**). A larger strength trusts the average more and the seller less.

### 8. L2 = MAP with a Gaussian prior, step by step

Now the weights of the delivery line. The MLE of part 3 is least squares. For the MAP, add a belief about each weight: "a weight is probably near 0, and rarely more than two or three τ away", a bell curve with average 0 and spread **τ** (tau), on every weight but the bias. The bias gets no belief (any value is equally believable: a **flat prior**), because it is the level of the predictions, not a sign of trust in an input. The posterior is likelihood × prior; take −ln of it, the **negative log-posterior**, which is smallest where the posterior is largest:

> −ln posterior(w) = −ln L(w) − ln prior(w) + ln P(data)

Put in the two bell curves. The likelihood gives Σ e² ÷ (2σ²) + (n ÷ 2) ln(2π σ²); each of the d weights gives wⱼ² ÷ (2τ²) + (1 ÷ 2) ln(2π τ²). Every term without w is a fixed number and does not move the bottom, so:

> −ln posterior(w) = Σ eᵢ² ÷ (2σ²) + Σ wⱼ² ÷ (2τ²) + a constant

Multiply everything by 2σ² ÷ n, a positive number, which does not move the bottom either. Σ e² ÷ n is the MSE:

> (2σ² ÷ n) × (−ln posterior) = MSE + (σ² ÷ (n τ²)) × Σ wⱼ² + a constant

That is the ridge loss of 'Regularization: L1 and L2', MSE + λ × Σ w², with the bias free, and

> λ = σ² ÷ (n τ²)

Read it as "lambda is sigma squared divided by n times tau squared". So **ridge is MAP with a Gaussian prior**, and the price is set by three things:

- **σ²**, the noise: the noisier the data, the less each row says, and the more the belief counts.
- **τ²**, the width of the belief: a narrow belief (small τ) means a large price.
- **n**, the number of rows: with more rows the same belief costs less. This is part 6 again, for weights.

In scikit-learn's units, `Ridge`'s alpha = n × λ = **σ² ÷ τ²**: the noise variance over the prior variance.

**Worked, the three orders of 'Regularization: L1 and L2'** (distances 1, 2, 3 thousand km, days 8, 12, 13): with σ = 1 day and τ = 1 day per thousand km, λ = 1 ÷ (3 × 1) = 1/3, and the MAP line is that page's ridge line, **7.667 + 1.667 × x**, against the MLE 6 + 2.5 × x. **Worked on the shop:** σ̂ = 8.9943 days (part 3) and τ = 1 day per spread give λ = 80.897 ÷ 77,453 = **0.001044** (alpha = 80.90). The other way round, 'Regularization: L1 and L2' chose λ = 0.1 on its validation month; that price stands for τ = σ ÷ √(n λ) = 8.9943 ÷ √7,745.3 = **0.1022** days per spread: a belief that looks very narrow next to real weights of 2.8, and yet it shrinks them only a little, because 77,453 rows outvote it.

**Measured** (lab part 5): `linear_map()` finds the MAP weights without the ridge formula, by gradient descent on the negative log-posterior alone (steps of 1 ÷ the steepness of the bowl in its steepest direction, the largest **eigenvalue** of the table Xᵀ X ÷ σ² + I₀ ÷ τ², as in 'Linear regression by gradient descent': a step that never overshoots):

| Belief τ | λ = σ² ÷ (n τ²) | MAP by gradient descent (km, kg, promised) | Our `Ridge(λ)` | Largest difference (ours; scikit-learn `Ridge(alpha=σ²/τ²)`) | Steps, time |
|---|---|---|---|---|---|
| 1 | 0.001044 | 2.798615, 0.513994, 2.157490 | 2.798615, 0.513994, 2.157490 | 1.5e-9; 1.5e-9 | 54, 31.3 ms |
| 0.1022 | 0.100000 | 2.590307, 0.472119, 2.067141 | 2.590307, 0.472119, 2.067141 | 1.2e-9; 1.2e-9 | 46, 26.8 ms |

Two different roads, one by belief and one by price, end at the same weights to the ninth decimal. **One belief, more and more orders** (τ = 1 fixed, σ = 8.9943; random training orders, median of 50 draws; lab part 6):

| Orders | λ = σ² ÷ (n τ²) | km weight, MLE | km weight, MAP | Largest \|MAP − MLE\| |
|---|---|---|---|---|
| 30 | 2.69658 | 2.8606 | 0.8533 | 2.5926 |
| 300 | 0.26966 | 2.6002 | 2.1214 | 0.5780 |
| 3,000 | 0.02697 | 2.8475 | 2.7843 | 0.0625 |
| 77,453 | 0.00104 | 2.8011 | 2.7986 | 0.0024 |

The belief never changed; its price fell by 10 with every 10 times more rows, and the MAP weights walked to the MLE. (From 30 orders the MLE weight is right in the median but wild from draw to draw, the variance that 'Regularization: L1 and L2' measured; the MAP is steady but pulled towards 0.)

### 9. L1 = MAP with a Laplace prior

The **Laplace** distribution has a sharp peak at 0 and heavier tails than the bell: density(w) = e^(−|w| ÷ b) ÷ (2b), with b its scale (the average size of a weight). Its −ln is |w| ÷ b + ln(2b), so the same steps give

> (2σ² ÷ n) × (−ln posterior) = MSE + (2σ² ÷ (n b)) × Σ |wⱼ| + a constant,   so λ = 2σ² ÷ (n b)

Read it as "the lasso price lambda is two sigma squared over n times b": **the lasso is MAP with a Laplace prior**. The Laplace peak has a corner at 0, the same corner whose fixed slope gives the lasso its exact zeros; a bell curve is smooth at 0, which is why ridge shrinks without zeroing. The tests check it: our `Lasso(2σ² ÷ (n b))` is the point where nudging any weight either way raises the Laplace negative log-posterior. One caution: the zeros belong to the **peak** (the MAP). The posterior mean under a Laplace prior is never exactly 0: a fully Bayesian lasso is not sparse.

### 10. The yes/no model with a belief

The same steps on the log loss: −ln posterior = n × log loss + Σ w² ÷ (2τ²) + a constant. Divided by n:

> log loss + (1 ÷ (2 n τ²)) × Σ wⱼ²

Read it as "the log loss plus one over two n tau squared times the sum of the squared weights": the L2 price l2 = 1 ÷ (2 n τ²) of 'Regularization: L1 and L2', with no σ (a yes/no outcome has no noise spread to estimate). In scikit-learn 1.10, `LogisticRegression(alpha=…)` minimizes the mean log loss + 0.5 × alpha ÷ n × Σ w², so **alpha = 1 ÷ τ²** (the old setting C is τ²). Its default `alpha=1.0` is therefore a belief: "every weight is a bell around 0 with spread 1", in whatever units the inputs have. Our `logistic_map()` equals scikit-learn's `LogisticRegression(alpha=1 ÷ τ²)` and our `PenalizedLogisticRegression(l2=1 ÷ (2nτ²))` to 1e-5 in the tests. And the belief gives the four orders that a line separates perfectly, whose plain weight grew for ever in 'Logistic regression by hand', a finite best weight: the prior says that an infinite weight is infinitely unlikely.

### 11. MLE or MAP?

| | MLE | MAP |
|---|---|---|
| Chooses | the numbers that make the data most probable | the numbers that are most probable after the data, given a prior |
| Formula | maximize ln L | maximize ln L + ln prior |
| Coin, 3 heads of 3 | 1.0 | 0.636 with Beta(5, 5) |
| Linear regression | least squares | ridge (Gaussian prior), lasso (Laplace prior) |
| Logistic regression | log loss | log loss + L2 or L1 price |
| Little data | overconfident ("always heads", huge weights) | steadier, if the prior is honest; misled, if it is wrong |
| Lots of data | | the same as the MLE |

Two more facts an interviewer may probe. Both give **one point**, not a belief: the posterior mean and the posterior spread (0.615 ± 0.130 for the coin) say how sure you are, and a fully Bayesian model keeps the whole posterior. And the MAP depends on how you measure the unknown: the peak of a belief about p is not the peak of the same belief about the log-odds ln(p ÷ (1 − p)) of 'What the weights mean', while the MLE does not change when you change the units of the unknown.

### Key terms

| Term | Meaning |
|---|---|
| **Likelihood** | How probable the data we saw are, for given numbers of the model: for a coin, p^heads × (1 − p)^tails; not the probability that the numbers are right |
| **Log-likelihood** | The ln of the likelihood: a sum instead of a product, so it does not round to 0 with many rows; the same top as the likelihood |
| **Maximum likelihood estimate (MLE)** | The numbers with the largest likelihood: heads ÷ flips for a coin, least squares for a line with bell-curve noise, the minimum log loss for logistic regression |
| **Bernoulli outcome** | One yes/no result with chance p: P(y) = p^y (1 − p)^(1 − y); its negative log-likelihood per row is the log loss |
| **Gaussian (normal) distribution** | The bell curve, spread σ; as noise it makes −ln L equal Σ e² ÷ (2σ²) plus a constant, so least squares is its MLE |
| **Prior** | The belief about the numbers before the data, as a probability for every possible value |
| **Posterior** | The belief after the data: likelihood × prior, scaled to add up to 1 (Bayes' rule) |
| **Bayes' rule** | posterior = likelihood × prior ÷ P(data) |
| **Beta distribution** | A belief about a chance between 0 and 1, Beta(a, b); a and b act like heads and tails seen before; Beta(1, 1) is flat |
| **Conjugate prior** | A prior whose posterior has the same form: Beta(a, b) after h heads and t tails is Beta(a + h, b + t) |
| **Maximum a posteriori (MAP)** | The value with the largest posterior, the peak of the belief after the data: 7/11 = 0.636 for three heads with Beta(5, 5) |
| **Posterior mean** | The average of the belief after the data: 8/13 = 0.615 for three heads with Beta(5, 5) |
| **Bayesian view of regularization** | A price on the weights is a prior: L2 is MAP with a Gaussian prior (λ = σ² ÷ (n τ²)), L1 is MAP with a Laplace prior (λ = 2σ² ÷ (n b)) |
| **Laplace distribution** | A belief with a sharp peak at 0 and heavier tails than the bell, density e^(−\|w\| ÷ b) ÷ (2b); as a prior on weights it gives the lasso |
| **Empirical Bayes** | Choosing the prior from the data themselves, for example from the spread of all sellers' late shares |

### Common mistakes

- Reading the likelihood as the probability that the parameter is right. L(1.0) = 1 for three heads does not mean "the coin is surely a trick coin"; it means three heads are certain **if** p = 1.
- Multiplying many probabilities. 1,100 factors of 0.5 give exactly 0 in float64; add the logs instead.
- Trusting the MLE on a handful of rows. A seller with one on-time order has an MLE late share of 0, the same as a seller with 112 on-time orders: 1,696 sellers tie at 0, 931 of them with at most three orders.
- Forgetting that a prior can be wrong. A Beta(5, 5) prior made the bent coin's estimate worse at 3, 10 and 30 flips; with little data, choose and defend the prior.
- Copying a λ without its n. The same belief τ is λ = σ² ÷ (n τ²): 2.70 for 30 orders, 0.00104 for 77,453. scikit-learn's `Ridge` takes alpha = σ² ÷ τ², which does not change with n.
- Putting a prior on the bias. The bias has a flat prior (no price); a belief that pulls it to 0 pulls every prediction to 0 days.
- Saying "the Bayesian lasso is sparse". The MAP under a Laplace prior has exact zeros; the posterior mean does not.
- Thinking scikit-learn's `LogisticRegression()` has no prior. Its default `alpha=1.0` is a Gaussian belief with τ = 1 on every weight.

### Read more

- Allen B. Downey, [*Think Bayes*, 2nd edition](https://allendowney.github.io/ThinkBayes2/) (free from the author's site), chapters 4 ("Estimating Proportions": a coin from a Belgian euro, with code) and 18 ("Conjugate Priors": the Beta update of part 5).
- Kevin P. Murphy, [*Probabilistic Machine Learning: An Introduction*](https://probml.github.io/pml-book/book1.html) (free from the author's site), chapter 4 ("Statistics"): maximum likelihood, MAP and regularization, and the Bayesian view, with the derivations of parts 3 and 8.
- scikit-learn documentation, [*Linear Models*](https://scikit-learn.org/stable/modules/linear_model.html), the section *Bayesian Regression*, which says that ridge regression "is equivalent to finding a maximum a posteriori estimation under a Gaussian prior", and its `BayesianRidge`, which also estimates σ and τ from the data.
- SciPy documentation, [*Statistical functions (scipy.stats)*](https://docs.scipy.org/doc/scipy/reference/stats.html): `bernoulli`, `binom`, `beta`, `norm` and `laplace`, the references of our tests.
- Wikipedia, [*Maximum likelihood estimation*](https://en.wikipedia.org/wiki/Maximum_likelihood_estimation), [*Maximum a posteriori estimation*](https://en.wikipedia.org/wiki/Maximum_a_posteriori_estimation), [*Beta distribution*](https://en.wikipedia.org/wiki/Beta_distribution), [*Conjugate prior*](https://en.wikipedia.org/wiki/Conjugate_prior), [*Rule of succession*](https://en.wikipedia.org/wiki/Rule_of_succession) and [*Additive smoothing*](https://en.wikipedia.org/wiki/Additive_smoothing).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/076-likelihood-and-priors/`](../../gym/076-likelihood-and-priors/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/linear/likelihood.py`](../../src/scratch/linear/likelihood.py) (`src/scratch/` is the project's library of ideas built by hand).

### 1. Fill the three gaps (5 min)

Open [`gym/076-likelihood-and-priors/task.py`](../../gym/076-likelihood-and-priors/task.py). Its top explains every word. The **likelihood** is how probable the data are for given numbers; the **prior** is the belief before the data, the **posterior** the belief after; the **MAP** is the posterior's peak. The clip of the probabilities, the walk downhill and the ridge formula are given. Three places are marked `# YOUR CODE`:

1. **`log_likelihood()`**: theory part 2, the sum over the rows of y × ln(p) + (1 − y) × ln(1 − p), with `np.sum` and `np.log`. One line.
2. **`coin_map()`**: theory part 5, the posterior Beta(a + heads, b + tails), then its peak (A − 1) ÷ (A + B − 2). Two lines.
3. **`negative_log_posterior()`**: theory part 8, the errors y − xb @ w, then Σ e² ÷ (2σ²) + (n ÷ 2) ln(2π σ²) + Σ w² ÷ (2τ²) + (d ÷ 2) ln(2π τ²), with the weights w[1:] only (no belief about the bias). About four lines. The given `map_fit()` walks downhill on your function, measuring its slopes by nudging (the central difference of 'Slopes: the derivative'), so a wrong formula gives wrong weights.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/076-likelihood-and-priors
```

Before you write anything: `12 failed`. The tests check three heads (3 × ln 0.8 = −0.6694), compare your log-likelihood with the sum of **SciPy's** `bernoulli.logpmf` and with −n × **scikit-learn's** `log_loss`; check the coin's MAP (7/11, 0.8) and that it is the peak of SciPy's Beta prior × binomial likelihood on a grid of 200,001 points; compare your negative log-posterior with −(the sums of SciPy's `norm.logpdf` for the errors and the weights); and check that the walk on it lands on scikit-learn's `Ridge(alpha=σ² ÷ τ²)` and on the ridge formula with λ = σ² ÷ (n τ²), to 1e-6, for three beliefs τ. When you see `12 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the coin and the shop (1 min)

```bash
uv run python gym/076-likelihood-and-priors/task.py
```

It runs your three functions on the coin and on the 77,453 training orders with km, kg and promised days, standardized, for two beliefs: τ = 1 and the τ that stands for λ = 0.1. What it printed on our server with the solution, in about 2 seconds:

```
three heads, p = 0.8: log-likelihood -0.6694  (page: -0.6694)
   3 heads of   3: MLE 1.000, MAP with Beta(5, 5) 0.636
  16 heads of  30: MLE 0.533, MAP with Beta(5, 5) 0.526
 146 heads of 300: MLE 0.487, MAP with Beta(5, 5) 0.487
(page: 1.000 / 0.636, 0.533 / 0.526, 0.487 / 0.487)

77,453 training orders; σ by maximum likelihood (the RMSE) = 8.9943 days
τ = 1.0000 → λ = 0.001044: MAP 2.798615, 0.513994, 2.157490
                          ridge 2.798615, 0.513994, 2.157490   largest difference 1.5e-09
τ = 0.1022 → λ = 0.100000: MAP 2.590307, 0.472119, 2.067141
                          ridge 2.590307, 0.472119, 2.067141   largest difference 1.2e-09
```

Your walk found the weights from the belief alone; the ridge formula found them from the price. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`likelihood_and_priors.py`](../../labs/076-likelihood-and-priors/likelihood_and_priors.py) uses the finished code of `src/scratch/linear/`, so it works before you fill your gaps. Open it while it runs: its top lists the seven parts and explains every word. About five seconds:

```bash
uv run python labs/076-likelihood-and-priors/likelihood_and_priors.py
```

Parts 0, 1, 2, 4, 5 and 6 print the tables of theory parts 1 and 5, 6, 6, 3, 8 and 8. Part 3, the sellers, printed on our server (the full output is in [`results.md`](../../labs/076-likelihood-and-priors/results.md)):

```
3. Orbit's sellers: the late share of each seller (all 96,470 delivered orders)
   sellers 2,970; shop late share 0.0677; prior Beta(1.35, 18.65) (20 orders' worth)
   sellers with at most 3 orders: 1,052; of them never late: 931, always late: 51
   1,696 sellers tie at the best MLE, late share 0; 931 of them have at most 3 orders
   ten 'most punctual' sellers by MLE: orders (late)
      3 (0), 1 (0), 1 (0), 1 (0), 2 (0), 1 (0), 1 (0), 3 (0), 23 (0), 11 (0)
      late share by MLE:       0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000, 0.000
      by posterior mean:        0.059, 0.065, 0.065, 0.065, 0.062, 0.065, 0.065, 0.059, 0.032, 0.044
   ten 'most punctual' sellers by posterior mean: orders (late)
      112 (0), 91 (0), 90 (0), 86 (0), 234 (2), 136 (1), 133 (1), 65 (0), 65 (0), 63 (0)
      late share by MLE:       0.000, 0.000, 0.000, 0.000, 0.009, 0.007, 0.008, 0.000, 0.000, 0.000
      by posterior mean:        0.010, 0.012, 0.012, 0.013, 0.013, 0.015, 0.015, 0.016, 0.016, 0.016
   one order, on time: MLE 0.000, posterior mean 0.065; 112 orders, none late: posterior mean 0.010
```

What to look at:

- **Part 0:** three heads make p = 1 the MLE; the four priors move the MAP from 1.000 to 0.515.
- **Part 2:** the right prior wins with 3 flips, the wrong one loses, and both fade by 300.
- **Part 3:** the MLE list is sellers with one to three orders; the posterior-mean list is sellers with 63 to 234, and it ranks 234 orders with 2 late above 65 with none.
- **Part 5:** the MAP from the belief and the ridge from the price agree to about 1e-9.

We ran the script three times: every number except the times was the same (the coins and the draws come from fixed seeds).

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_linear_likelihood.py
```

[`tests/test_scratch_linear_likelihood.py`](../../tests/test_scratch_linear_likelihood.py) compares our likelihoods with SciPy's `bernoulli.logpmf`, `binom.logpmf` and `norm.logpdf` and with scikit-learn's `log_loss`; our Beta density, mean and variance with SciPy's `beta`; the Beta update with prior × likelihood scaled to area 1 on a grid; our priors with SciPy's `norm` and `laplace`; our `linear_map()` with our `Ridge(σ² ÷ (n τ²))` and scikit-learn's `Ridge(alpha=σ² ÷ τ²)` to 1e-8; the Laplace MAP with our `Lasso(2σ² ÷ (n b))`; and our `logistic_map()` with scikit-learn's `LogisticRegression(alpha=1 ÷ τ²)` and our `PenalizedLogisticRegression` to 1e-5. It also checks that least squares and the RMSE are the Gaussian MLE, the page's coin numbers, and that a wide belief gives back least squares. On ours: `36 passed` in about 1.5 seconds.

### What you built

- The log-likelihood, the coin's MAP and the negative log-posterior of ridge, written by you: [`gym/076-likelihood-and-priors/task.py`](../../gym/076-likelihood-and-priors/task.py)
- The finished module in the library of ideas built by hand: `bernoulli_likelihood()`, `bernoulli_log_likelihood()`, `coin_mle()`, `binomial_log_pmf()`, `beta_log_pdf()`, `beta_posterior()`, `beta_mode()`, `beta_mean()`, `beta_variance()`, `coin_estimates()`, `gaussian_log_likelihood()`, `noise_sigma_mle()`, `gaussian_log_prior()`, `laplace_log_prior()`, the three price converters, `linear_negative_log_posterior()` and `linear_map()`, `logistic_negative_log_posterior()` and `logistic_map()` in [`src/scratch/linear/likelihood.py`](../../src/scratch/linear/likelihood.py), with tests against SciPy and scikit-learn in [`tests/test_scratch_linear_likelihood.py`](../../tests/test_scratch_linear_likelihood.py)
- A lab that measures the coin, the sellers and the delivery line: [`labs/076-likelihood-and-priors/likelihood_and_priors.py`](../../labs/076-likelihood-and-priors/likelihood_and_priors.py), with the runs in [`results.md`](../../labs/076-likelihood-and-priors/results.md)
- An answer for Leo: rank sellers by the posterior mean (late + 1.35) ÷ (orders + 20), a Beta belief centred on the shop's 6.77% and worth 20 orders, and always say the count with it. A seller with one on-time order then reads "about 6.5% late, based on 1 order", not "never late"; the top of the list becomes sellers with 63 to 234 orders.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **likelihood** of a value is how probable the data are if that value is true; the **MLE** maximizes it; the **prior** is the belief before the data, the **posterior** the belief after (likelihood × prior); the **MAP** is the posterior's peak; **Beta(a, b)** is a belief about a chance between 0 and 1; σ is the noise spread, τ the spread of the belief about each weight.

**1.** A coin landed heads three times in three flips. What is the likelihood of the chance p = 0.8?

- A. 0.512
- B. 0.640
- C. 0.800
- D. 2.400

**Your answer:**

**2.** Why is the MLE of that coin p = 1, "it always lands heads"?

- A. The likelihood p³ grows with p and is largest at p = 1: the data contain no tail, and the MLE listens to nothing but the data
- B. Because the computer rounded 0.999 to 1
- C. Because the prior Beta(5, 5) says so
- D. Because with three flips the MLE is always 0 or 1

**Your answer:**

**3.** The prior Beta(5, 5) meets three heads and no tails. What is the posterior?

- A. Beta(5, 5): three flips change nothing
- B. Beta(3, 0)
- C. Beta(5, 8)
- D. Beta(8, 5)

**Your answer:**

**4.** What are the MAP and the posterior mean of Beta(8, 5)? (MAP = (A − 1) ÷ (A + B − 2), mean = A ÷ (A + B).)

- A. 1.000 and 0.800
- B. 0.800 and 0.714
- C. 0.500 and 0.500
- D. 0.636 and 0.615

**Your answer:**

**5.** Why is training logistic regression by its log loss the same as maximum likelihood?

- A. Because the sigmoid is a likelihood
- B. Because both give probabilities between 0 and 1
- C. Each order is a yes/no outcome with probability p^y (1 − p)^(1 − y); the ln of the product over the orders is Σ [y ln p + (1 − y) ln(1 − p)], which is −n × the log loss, so the smallest log loss is the largest likelihood
- D. They are not the same: the log loss is maximum likelihood only for balanced data

**Your answer:**

**6.** On the delivery line, σ̂ = 8.9943 days, the belief τ = 1 day per spread, and n = 77,453 orders. Which ridge price λ is the MAP with this Gaussian prior?

- A. 0.000116
- B. 0.001044
- C. 0.1
- D. 80.90

**Your answer:**

**7.** The MAP weights found by gradient descent on the negative log-posterior (Gaussian prior, τ = 1) equalled our `Ridge(0.001044)` and scikit-learn's `Ridge(alpha=80.90)` to 1.5e-9. What does that show?

- A. That gradient descent always finds the ridge weights, whatever it walks on
- B. That −ln(posterior) with a bell-curve likelihood and a bell-curve prior is the ridge loss times n ÷ (2σ²) plus a constant: the same bottom, reached by a different road
- C. That the prior did not matter on this data
- D. That scikit-learn computes the MAP internally

**Your answer:**

**8.** With the same belief τ = 1, the price was λ = 2.70 on 30 orders and 0.00104 on 77,453, and the median km weight of the MAP went from 0.85 to 2.80 (the MLE: about 2.8 throughout). What is the right reading?

- A. The belief got weaker as the data grew
- B. The MAP is wrong on small data and should not be used
- C. The belief stayed the same, but its price σ² ÷ (n τ²) falls as n grows: the more rows, the more the data outvote the prior
- D. The noise σ fell as the data grew

**Your answer:**

**9.** For a bent coin (true chance 0.8), the prior Beta(5, 5) made the MAP worse than the MLE at 3, 10 and 30 flips (average error 0.2181 against 0.2036 at 3 flips), while at 3,000 flips both were off by 0.0058. Why?

- A. The prior was wrong (centred at 0.5) and pulled the estimate the wrong way; with little data that hurts, with many flips the data outvote it
- B. The MAP is always worse than the MLE
- C. Beta(5, 5) cannot describe a chance of 0.8
- D. 10,000 sequences are too few to compare

**Your answer:**

**10.** By MLE, 1,696 of Orbit's sellers tie at a late share of 0, many with one to three orders. With the prior Beta(1.35, 18.65), the posterior mean ranks a seller with 234 orders and 2 late (0.013) above one with 65 orders and none late (0.016). Why?

- A. The posterior mean punishes sellers with few orders on purpose
- B. 234 orders came from a better region
- C. The posterior mean (late + 1.35) ÷ (orders + 20) starts every seller at the shop's 6.77% and moves them by their own record, more the more orders they have; 65 clean orders move less far than 234 orders with 2 late
- D. The prior is worth 1.35 late orders, so every seller gets one late order added

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Likelihood:** how probable the observed data are for given values of the model's numbers; **MLE**, the values that maximize it.
- **Prior, posterior:** the belief about the numbers before and after the data; posterior ∝ likelihood × prior.
- **MAP:** maximum a posteriori, the peak of the posterior.
- **Regularization:** a price for large weights added to the loss, λ × Σ w² (L2, ridge) or λ × Σ |w| (L1, lasso).

### Machine learning engineering

**1. What is the difference between MLE and MAP?**

*The two formulas, the coin with three heads, and what happens as data grow. Where each shows up in models you know.*

**2. Why is the mean squared error the usual loss for regression?**

*A bell-curve noise and its log-likelihood. What the MAE corresponds to.*

**3. Show that L2 regularization is MAP with a Gaussian prior. What is λ in terms of the prior?**

*Take −ln of likelihood × prior, drop the constants, rescale. The three things that set λ. And L1.*

**4. Why is log loss the right loss for logistic regression?**

*Each label is a coin. The ln of the product.*

**5. A seller has 3 sales, all on time; another has 2,000 sales, 99% on time. How do you rank them?**

*A Beta prior from the whole shop, the posterior mean, and how strong to make the prior.*

**6. What is a conjugate prior? Give an example.**

*The Beta and the coin, and why it makes the update one line.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 143 | MLE against MAP: what each chooses, and how they differ | Theory parts 1, 4 to 6, 8 and 11, and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 076 | [Likelihood and priors](phase-07-linear-models/076-likelihood-and-priors.md) | Scratch | 7/10 | 9/10 | 2027-03-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 076 · Likelihood and priors | Delivery days on km, kg and promised days (standardized), 77,453 training orders: MAP weights with a Gaussian prior (τ = 1 day per spread) found by gradient descent on −ln(posterior), σ = 8.9943 days by maximum likelihood | equal to ridge with λ = σ² ÷ (n τ²) = 0.001044 to 1.5e-9 (54 steps, 31 ms); sellers ranked by posterior mean with Beta(1.35, 18.65): the top ten have 63 to 234 orders | our Ridge and scikit-learn Ridge(alpha = σ² ÷ τ² = 80.90); by MLE 1,696 sellers tie at late share 0, and the top ten have 1 to 23 orders | `uv run python labs/076-likelihood-and-priors/likelihood_and_priors.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 076: likelihood and priors"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Regularization: L1 and L2', theory part 3 and the table of part 6: scikit-learn's `Ridge` sums the squared errors, which is n × our MSE, so its alpha is n × our λ: 77,453 × 0.1 = 7,745.3. This page finds the same alpha from a belief: alpha = σ² ÷ τ².
*Why not the others:* B: copying λ as alpha forgets the n. C: λ ÷ 2 is the mapping for scikit-learn's `Lasso`, which takes half the MSE. D: that is λ ÷ n, the wrong way round.

**2. A.** Taught in 'Regularization: L1 and L2', theory part 1: with the bias free, a huge price makes every weight too expensive, and the line becomes flat at the training average, 13.49 days, the baseline. This page explains why the bias is free: it gets a flat prior, no belief that pulls it anywhere.
*Why not the others:* B: that would happen only if the bias paid the price too. C: the price shrinks every weight, near-copies or not. D: adding n λ to the diagonal makes the system easier to solve, not harder.

**3. B.** Taught in 'What the weights mean', theory part 5: the likelihood is the product of the probabilities given to what really happened. The second order was on time, so it counts 1 − 0.2 = 0.8: 0.9 × 0.8 × 0.6 = 0.432. This page shows that this product is a Bernoulli likelihood and that −ln of it ÷ n is the log loss.
*Why not the others:* A: 0.9 × 0.2 × 0.6 uses the probability of "late" for an order that was on time. C: the average of 0.9, 0.8 and 0.6 is not a probability of all three at once. D: a sum of probabilities can exceed 1; a probability cannot.

**4. B.** Taught in 'What the weights mean', theory part 5 (and the gradient of 'Logistic regression by hand'): the slope of the log loss along the bias is the average of (p − y); at the bottom it is 0, so the average p equals the average y, 0.0753. A model with only a bias is the coin of this page, and its best p is the share of 1s, the MLE.
*Why not the others:* A: standardizing changes the units of the weights, not this balance. C: it is a property of the bottom, exact, not a chance agreement. D: the model was trained without a penalty; a penalty on the weights does not touch the bias either.

**5. D.** Taught in 'Randomness you can repeat', theory part 3: the mean is 3; the squared distances are 4, 0 and 4; their sum 8 ÷ 3 = 2.667. This page's best noise spread, the RMSE, also divides by n.
*Why not the others:* A: 1.333 is the average size of the distances (2 + 0 + 2) ÷ 3, not of their squares. B: 1.633 is the standard deviation, the root of 2.667. C: 2.000 is the sample standard deviation, √(8 ÷ 2).

**6. B.** Taught in 'Losses: how a model is punished', theory part 4: the MSE is smallest at the mean, (2 + 3 + 4 + 5 + 21) ÷ 5 = 7, and the MAE at the median, the middle value, 4; the 21 pulls the mean, not the median. This page adds why: the MSE is the negative log-likelihood of bell-curve noise, the MAE of a sharp-peaked tent.
*Why not the others:* A: the MAE ignores how far the 21 is, only on which side. C: the two are swapped. D: the MSE is pulled by the 21.

**7. C.** Taught in 'Logistic regression by hand', theory part 3 (the clip): no probability is smaller than ε, so no row costs more than −ln(ε) = −ln(2.2 × 10⁻¹⁶) = 36.04. In this page's words, no row's likelihood factor is below ε.
*Why not the others:* A: 0.693 = −ln(0.5), the cost of a row given 0.5. B: 2.303 = −ln(0.1). D: without the clip a probability of exactly 0 would cost infinity; the clip prevents it.

**8. C.** Taught in 'Slopes: the derivative', theory part 3: that page multiplied out (x + h)³ − (x − h)³ and found the central difference 3x² + h², an error of h². The same algebra for x² leaves no error at all: (x + h)² − (x − h)² = 4xh exactly, and ÷ 2h gives 2x = 6 for any h. This page's `map_fit()` relies on it: the negative log-posterior of ridge is a parabola (a bowl), so nudging by h = 0.001 gives the exact slopes.
*Why not the others:* A: it holds at any x. B: (16 − 4) ÷ 2 = 6, not 7. D: rounding is not the reason; the algebra is exact.

**9. A.** Taught in 'NULL: the value that is not there', theory part 3: `avg` skips NULLs and divides by the known values, 2 ÷ 4 = 0.5. An average of a 0/1 column is the share of 1s, which on this page is the MLE of a coin.
*Why not the others:* B: that is `avg(COALESCE(late, 0))`, which claims the unknown order was on time. C: aggregates skip NULLs instead of returning NULL (unless every value is NULL). D: NULLs are allowed in aggregates.

**10. D.** Taught in 'Regularization: L1 and L2', theory part 1: L2 = 3² + 0.5² = 9 + 0.25 = 9.25; L1 = 3 + 0.5 = 3.5. This page shows where the two prices come from: −ln of a bell curve is w² ÷ (2τ²), −ln of a Laplace curve is |w| ÷ b.
*Why not the others:* A: the two are swapped. B: 9.25 is right only for L2. C: 2.5 is 3 − 0.5, a sum with the sign kept.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The flips are separate events, so their probabilities multiply: the likelihood of three heads is p × p × p = p³, and 0.8³ = 0.8 × 0.8 × 0.8 = 0.512. It is the probability of the data if the chance were 0.8, not the probability that the chance is 0.8.
*Why not the others:* B: 0.64 is 0.8², two heads. C: 0.8 is one head. D: 2.4 is 3 × 0.8, a sum, not a product.

**2. A.** L(p) = p³ is largest at p = 1, where three heads are certain. The MLE uses only the data, and the data have no tail; it sounds silly because you know coins, and that knowledge is exactly what the prior adds.
*Why not the others:* B: 3 ÷ 3 = 1 exactly; nothing is rounded. C: the MLE uses no prior; with Beta(5, 5) the MAP is 0.636. D: with 3 flips the MLE can be 0, 1/3, 2/3 or 1.

**3. D.** The Beta update adds the heads to a and the tails to b: Beta(5 + 3, 5 + 0) = Beta(8, 5).
*Why not the others:* A: the posterior always moves with data. B: that drops the prior. C: the heads went into b instead of a.

**4. D.** MAP = (8 − 1) ÷ (8 + 5 − 2) = 7 ÷ 11 = 0.636; mean = 8 ÷ 13 = 0.615. The peak is a little to the right of the average, because the curve leans towards 1.
*Why not the others:* A: those come from the flat prior Beta(1, 1). B: those come from Beta(2, 2). C: 0.5 is the prior Beta(5, 5) before any flip.

**5. C.** P(y) = p^y (1 − p)^(1 − y) for one order; the likelihood of the model is the product over the orders, and its ln is the sum of y ln p + (1 − y) ln(1 − p), which is −n × the log loss. Smallest log loss = largest likelihood.
*Why not the others:* A: the sigmoid turns a score into p; the likelihood is built from p and the labels. B: many losses take probabilities; only this one is the log-likelihood. D: it holds for any share of 1s.

**6. B.** Taking −ln of likelihood × prior and multiplying by 2σ² ÷ n turns Σ w² ÷ (2τ²) into (σ² ÷ (n τ²)) × Σ w², so λ = σ² ÷ (n τ²) = 8.9943² ÷ (77,453 × 1²) = 80.897 ÷ 77,453 = 0.001044. The price is tiny because 77,453 rows outvote the belief.
*Why not the others:* A: 0.000116 is σ ÷ n, without the square. C: 0.1 is the price chosen in 'Regularization: L1 and L2', which stands for τ = 0.1022. D: 80.90 is σ² ÷ τ², scikit-learn's alpha (n × λ), not our λ.

**7. B.** −ln(posterior) = Σ e² ÷ (2σ²) + Σ w² ÷ (2τ²) + a constant; times 2σ² ÷ n it is MSE + λ Σ w² + a constant, the ridge loss. Multiplying by a positive number and adding a constant do not move the bottom, so the walk on the belief and the formula with the price end at the same weights.
*Why not the others:* A: on a different loss the walk would end elsewhere. C: the prior moved the weights (2.8011 → 2.7986 at τ = 1, → 2.5903 at τ = 0.1022). D: scikit-learn solves the ridge formula; the agreement is a fact of algebra.

**8. C.** The belief τ = 1 is fixed. Its price λ = σ² ÷ (n τ²) falls 10 times with 10 times more rows: each row adds evidence, and the prior's weight stays the same. With 30 orders the prior pulls the km weight to 0.85; with all of them it barely moves it (2.7986 against 2.8011).
*Why not the others:* A: τ never changed. B: on 30 orders the MAP is steadier than the MLE, which swings from draw to draw. D: σ was held at 8.9943 for every n.

**9. A.** Beta(5, 5) puts the belief around 0.5, but the coin's truth is 0.8: the prior pulls the estimate the wrong way, and with 3 to 30 flips that costs more than it saves. By 300 flips the three estimates differ by less than 0.001, and at 3,000 they are equal: the data outvote any prior.
*Why not the others:* B: for the fair coin the MAP was much better (0.0679 against 0.2491 at 3 flips). C: Beta(5, 5) gives 0.8 a small but real belief, and Beta(a, b) with a larger a would centre near 0.8. D: 10,000 sequences make these averages steady to about the third decimal.

**10. C.** The posterior mean (late + 1.35) ÷ (orders + 20) starts every seller at 1.35 ÷ 20 = 0.0675 and lets their own orders pull: 65 clean orders reach 1.35 ÷ 85 = 0.016, while 234 orders with 2 late reach 3.35 ÷ 254 = 0.013. More evidence earns a stronger claim.
*Why not the others:* A: it does not punish new sellers; it gives them the shop's average until they show otherwise. B: the score uses only late and orders. D: 1.35 is added to the late count in every seller's posterior, together with 20 to the order count; it is a belief, not a late order.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is the difference between MLE and MAP?

- **MLE** (maximum likelihood estimation): θ̂ = argmax P(D | θ) (θ, theta, stands for the model's numbers, D for the data, and argmax for "the value that makes it largest"), the parameters that make the observed data most probable. In practice maximize the **log-likelihood**, Σ ln P(xᵢ | θ).
- **MAP** (maximum a posteriori): θ̂ = argmax P(θ | D) = argmax P(D | θ) P(θ), by **Bayes' rule**; the evidence P(D) does not depend on θ. In logs: log-likelihood + log-prior. MAP = MLE + a **prior**; with a flat prior they are equal.
- **Example:** three heads in three flips. MLE p = 3/3 = 1. With a **Beta(5, 5)** prior the posterior is Beta(8, 5) (**conjugate** update), MAP = 7/11 = 0.636, posterior mean 8/13 = 0.615.
- **As data grow** the likelihood dominates and MAP → MLE (on our fair-coin simulation the two agree to 0.001 at 300 flips). With little data MAP is steadier if the prior is reasonable and biased if it is not (with a true chance 0.8, Beta(5, 5) made the estimate worse at 3 to 30 flips).
- **In models:** least squares = MLE under Gaussian noise; log loss = MLE for Bernoulli labels; **ridge** = MAP with a Gaussian prior on the weights, **lasso** = MAP with a Laplace prior.
- **Limits:** both are point estimates (no uncertainty; the full posterior or its mean and spread give that), and MAP depends on the parameterization, MLE does not.

#### 2. Why is the mean squared error the usual loss for regression?

- Assume y = Xw + ε with **Gaussian noise** ε ~ N(0, σ²) (read "epsilon is drawn from a bell curve with average 0 and variance sigma squared"), independent across rows. Then ln L(w) = −(n ÷ 2) ln(2πσ²) − Σ (yᵢ − xᵢ · w)² ÷ (2σ²). Only the last term depends on w, so maximizing the likelihood = minimizing Σ squared errors: **least squares is the MLE**.
- The MLE of σ² is RSS ÷ n (the RMSE squared): 8.9943 days on our delivery line.
- Other noise, other loss: Laplace noise → MAE (the median); a heavy-tailed noise → Huber-like losses. Our delivery residuals are right-skewed (skewness 4.37), so "MSE is the likelihood" is only an approximation there.
- Practical reasons too: smooth, convex, a closed form, and it targets the conditional mean.

#### 3. Show that L2 regularization is MAP with a Gaussian prior. What is λ in terms of the prior?

- Likelihood: yᵢ ~ N(xᵢ · w, σ²). Prior: wⱼ ~ N(0, τ²) independently, flat on the intercept.
- −ln P(w | D) = Σ (yᵢ − xᵢ · w)² ÷ (2σ²) + Σ wⱼ² ÷ (2τ²) + const.
- Multiply by 2σ² ÷ n: MSE + (σ² ÷ (nτ²)) ‖w‖² + const. So **λ = σ² ÷ (n τ²)** for the loss MSE + λ‖w‖²; with the sum of squares (scikit-learn's `Ridge`), **alpha = σ² ÷ τ²**.
- Reading: noisier data or a narrower prior → stronger regularization; more data → the same prior weighs less.
- Check we ran: MAP by gradient descent on −ln posterior equalled ridge to 1.5e-9 on 77,453 orders (τ = 1, λ = 0.001044).
- **L1:** a Laplace prior p(w) ∝ e^(−|w| ÷ b) gives MSE + (2σ² ÷ (n b)) ‖w‖₁: the lasso. Its corner at 0 is why the MAP is sparse; the posterior mean is not.
- For logistic regression: log loss + ‖w‖² ÷ (2nτ²), i.e. scikit-learn's `LogisticRegression(alpha = 1 ÷ τ²)`; its default alpha = 1.0 is a N(0, 1) prior on each coefficient.

#### 4. Why is log loss the right loss for logistic regression?

- Model each label as a **Bernoulli** variable with pᵢ = σ(w · xᵢ): P(yᵢ) = pᵢ^yᵢ (1 − pᵢ)^(1 − yᵢ).
- The log-likelihood is Σ [yᵢ ln pᵢ + (1 − yᵢ) ln(1 − pᵢ)] = −n × log loss, so minimizing log loss **is** maximum likelihood (checked on four orders in 'What the weights mean': likelihood 0.0956, log loss 0.5869 = −ln(0.0956) ÷ 4).
- Consequences: a convex loss with gradient Xᵀ(p − y) ÷ n; with an intercept the fitted probabilities average to the base rate; adding a Gaussian prior gives L2-regularized logistic regression, which also fixes the infinite weights of separable data.

#### 5. A seller has 3 sales, all on time; another has 2,000 sales, 99% on time. How do you rank them?

- The raw rate (the MLE) says 100% against 99%, but 3 sales are almost no evidence: on our shop 1,696 sellers tie at "never late", 931 of them with at most three orders.
- Use a **Beta prior** from the whole population: mean = the shop's late rate (6.77%), strength a + b = the number of orders the prior is worth (we used 20, so Beta(1.35, 18.65)); rank by the **posterior mean** (late + a) ÷ (orders + a + b), sometimes called a **Bayesian average**. Three clean orders: 1.35 ÷ 23 = 0.059 late; 2,000 orders with 20 late: 21.35 ÷ 2,020 = 0.011. The experienced seller wins.
- Choose the strength by judgement or estimate it from the spread of all sellers' rates (**empirical Bayes**); or rank by a pessimistic bound, such as the 95th percentile of the posterior, to be cautious about new sellers.
- Show the count with the score, and recompute as orders arrive (the posterior is the next prior).

#### 6. What is a conjugate prior? Give an example.

- A prior is **conjugate** to a likelihood when the posterior is in the same family as the prior, so updating only changes its parameters.
- **Beta–Bernoulli/binomial:** Beta(a, b) prior, h successes and t failures → Beta(a + h, b + t). a and b act as pseudo-counts. Three heads with Beta(5, 5) → Beta(8, 5).
- Others: Gaussian prior on the mean of Gaussian data with known variance → Gaussian posterior (this is why ridge has a closed form); a **Gamma** prior for the rate of a **Poisson** count (events per hour); a **Dirichlet** prior, the Beta for more than two outcomes, for the shares of categories (add-one smoothing of word counts is Dirichlet(1, …, 1)).
- Why it matters: closed-form, online updates (today's posterior is tomorrow's prior), no sampling or numerical integration; without conjugacy you need grids, **MCMC** (Markov chain Monte Carlo: drawing many random samples from the posterior) or **variational** methods (fitting a simpler curve to the posterior).

### Answers: practice

The three gaps of `gym/076-likelihood-and-priors/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `log_likelihood()`, in place of the placeholder line `total = 0.0`:

```python
total = np.sum(y * np.log(p) + (1 - y) * np.log(1 - p))
```

For each row, y × ln(p) keeps ln(p) when y = 1, and (1 − y) × ln(1 − p) keeps ln(1 − p) when y = 0. The clip above it keeps p away from exactly 0 and 1, so no ln is −infinity. For three heads with p = 0.8: 3 × ln(0.8) = −0.6694.

**Gap 2**, in `coin_map()`, replace `return heads / flips` with:

```python
post_a, post_b = a + heads, b + flips - heads
return (post_a - 1) / (post_a + post_b - 2)
```

The first line is the whole Bayes update for a Beta prior: heads go to a, tails to b. The second is the peak of the posterior Beta. For 3 of 3 with Beta(5, 5): Beta(8, 5), peak 7 ÷ 11 = 0.636.

**Gap 3**, in `negative_log_posterior()`, in place of the placeholder line `return 0.0 * n * d`:

```python
errors = y - xb @ w
noise = np.sum(errors**2) / (2 * sigma**2) + n / 2 * np.log(2 * np.pi * sigma**2)
belief = np.sum(w[1:] ** 2) / (2 * tau**2) + d / 2 * np.log(2 * np.pi * tau**2)
return float(noise + belief)
```

`noise` is −ln of the bell-curve likelihood of the n errors; `belief` is −ln of the bell-curve prior of the d weights, without the bias w[0]. The two ln(2π …) terms do not depend on w, so they do not move the bottom, but with them the number equals SciPy's −(Σ `norm.logpdf`) exactly. Multiplied by 2σ² ÷ n, the function is the ridge loss with λ = σ² ÷ (n τ²) plus a constant, which is why the walk lands on the ridge weights.

---

<!-- nav:start -->
**Previous:** [075 · Regularization: L1 and L2](075-regularization-l1-and-l2.md) · **Next:** [077 · Many classes: softmax](077-many-classes-softmax.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 16 iterations)
<!-- nav:end -->
