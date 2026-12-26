# 074 · What the weights mean

`ML` · `Lab` · [Phase 07: Lines and curves: linear models by hand](README.md) · 30 minutes

**Goal:** read the late-delivery model of 'Logistic regression by hand' as sentences about the world, such as "each extra 100 km multiplies the odds of a late delivery by 1.088", and find out which sentences are true and which only sound true. Check one sentence against the orders themselves, measure how sure each weight is, and then break the readings on purpose: with an input that moves with another one, with the shop's promise, which is longer for far orders, with the units of the inputs, and with a distance whose effect is not a straight line.

**You will learn:** three ways to say one chance, probability, odds and log-odds, each defined and worked with a number; why a weight of logistic regression is a change in log-odds, and why e to the power of a weight, the odds ratio, is the number to say out loud; what "holding the others fixed" means; how one odds ratio moves a 2% risk by 0.17 points and a 50% risk by 2.11 points; how to read the bias; how to read a weight learned on standardized inputs and turn it back into per km with the Standardizer; a check of "per 100 km" against two distance bands that fails at first (1.21 against 1.93) and agrees once the promise is held fixed (2.18); standard errors and a 95% range for each weight, from the curvature of the log loss, checked by training the model 100 more times; why the log loss fits a model that gives probabilities (maximum likelihood, shown on four orders); and five ways a reading misleads: correlated inputs, confounding (a week longer promise really cuts the late share to 3.47%, the weight says 5.27%), scale, regularization and non-linearity. In the end: the difference between "the model uses it" and "it causes it", and the answer to "how do you interpret the coefficients of a logistic regression?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Logistic regression, score, sigmoid:** a yes/no model. It computes a **score** z = b + w₁ x₁ + w₂ x₂ + … (each input times its **weight**, added up, plus the **bias** b) and squeezes it into a probability with the **sigmoid**, p = σ(z) = 1 ÷ (1 + e^(−z)); σ(0) = 0.5 ('Logistic regression by hand').
- **Log loss:** the average of −ln of the probability the model gave to what really happened; the model learns by making it small ('Logistic regression by hand').
- **The late-delivery model:** the model of 'The first model, end to end', written by hand in 'Logistic regression by hand': 77,867 training orders bought before 1 June 2018, 5,862 of them late (7.53%), three inputs, `distance_km` (seller to customer), `weight_kg` (the parcel) and `promised_days` (days from the purchase to the promised day), holes filled with the training medians.
- **Standardize, spread:** standardizing turns each value into (value − training average) ÷ training spread; the **spread** is the standard deviation, the typical distance of the values from their average. A weight learned on standardized inputs turns back into a weight per km with w = w′ ÷ spread ('Linear regression by gradient descent').
- **Correlation, standard error, VIF:** a correlation is a number from −1 to 1 that says how closely two columns rise and fall together; a standard error is how much a weight would change with another sample of data from the same world; the VIF says how much a column's weight wobbles because the other inputs nearly repeat it ('What a straight line assumes').
- **e and ln:** e is a fixed number, about 2.718; e^x ("e to the power x") and ln (the natural logarithm) undo each other: ln(e^x) = x, e⁰ = 1, ln(1) = 0.
- **NumPy, pandas:** NumPy is the Python library for fast math on arrays of numbers; pandas is the library of tables with named columns.

> **From Priya, head of the shop:** Leo's team now tells customers that "far orders are riskier", and sellers ask me what the model says about them. I am also the one who sets the promised delivery days: if the model says a longer promise lowers the risk, should I add a week to every promise? Before anyone repeats a sentence like "each 100 km adds 8%", tell me which readings of the model are true, and which only sound true.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, turn weights into sentences, test them against the data | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Logistic regression by hand', the model this page reads; one from 'Linear regression in one formula', the first weights you read; two from 'What a straight line assumes' (standard errors and inputs that move together); and one from 'Losses: how a model is punished'. Two come from further back: 'The first model, end to end', which chose the three inputs, and a model answer of 'Why did the number drop?'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 074` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: the **score** of logistic regression is b + w₁ x₁ + …, the **sigmoid** turns it into a probability p, and the **log loss** is the average of −ln of the probability given to what really happened.

**1.** *(review: 'Logistic regression by hand')* The model with two inputs had the score z = −1.7495 − 0.053926 × days + 0.000836 × km, and its decision boundary at the threshold 0.5 (the inputs where the probability is exactly 0.5) lies at 3,062 km for a promise of 15 days. How many km farther does the boundary lie for each extra promised day?

- A. 0.054 km
- B. 1.75 km
- C. 15 km
- D. 64.5 km

**Your answer:**

**2.** *(review: 'Logistic regression by hand')* An order arrived on time (y = 0), and the model had given it a probability of 0.8 of being late. What is its log loss, −[y ln p + (1 − y) ln(1 − p)]?

- A. 0.223
- B. 1.609
- C. 2.303
- D. 4.605

**Your answer:**

**3.** *(review: 'Logistic regression by hand')* On the shop's 77,867 training orders, at the start of the walk (every weight 0), the slope of the log loss along the bias was 0.42472. Where does that number come from?

- A. It is the weight of the distance per spread, found in the first step
- B. It is the average probability (0.5 for every order at the start) minus the share of late orders (7.53%)
- C. It is the log loss at the start, ln(2)
- D. It is the learning rate divided by the number of orders

**Your answer:**

**4.** *(review: 'Logistic regression by hand')* At the threshold 0.5, the model called only 3 of the 18,603 exam orders late, yet its riskiest 5% (930 orders) held 76 of the 672 late ones. What is the right reading?

- A. The model is broken: a working model calls about 3.6% of the orders late
- B. The threshold should be 0.95, so that the model calls more orders late
- C. The probabilities rank the orders well; 0.5 is the wrong threshold for an event as rare as a late order
- D. Logistic regression cannot give probabilities above 0.5

**Your answer:**

**5.** *(review: 'Linear regression in one formula')* The delivery line of that page is days = 9.08 + 0.00666 × km + 0.139 × kg. What does the 0.00666 say?

- A. Each extra km adds 0.00666 days when the weight stays the same: 100 km add about 0.67 days
- B. The distance matters less than the weight, because 0.00666 is smaller than 0.139
- C. A parcel that travels 0 km takes 0.00666 days
- D. 0.666% of the parcels arrive late for every km

**Your answer:**

**6.** *(review: 'What a straight line assumes')* The textbook standard error of the weight of a line with one input is se(w) = σ ÷ (√n × sd(x)): the size of a typical error, divided by the square root of the number of rows times the spread of the input. What is it for σ = 2, n = 400 rows and sd(x) = 5?

- A. 0.02
- B. 0.1
- C. 0.4
- D. 2.5

**Your answer:**

**7.** *(review: 'What a straight line assumes')* With the promised days as a third input, the distance had a VIF (variance inflation factor, 1 ÷ (1 − R²) where R² is how well the other inputs explain it) of 1.40. What does that mean for reading its weight?

- A. 40% of the predictions are wrong because of the distance
- B. The distance must be dropped from the model
- C. Its standard error is √1.40 = 1.18 times what it would be if the distance were unrelated to the other inputs: far below the usual alarm of 5 or 10, so the weight can be read
- D. Its weight is 1.40 times too large and must be divided by 1.40

**Your answer:**

**8.** *(review: 'Losses: how a model is punished')* Which loss is the standard one for a model that answers yes or no with a probability, and why?

- A. The mean absolute error, because it ignores wild values
- B. The squared error, because it predicts the average
- C. The quantile loss with τ = 0.9, because it covers nine cases in ten
- D. The log loss, because it punishes a model that is sure and wrong very hard, which the squared error of a probability, at most 1 per row, barely does

**Your answer:**

**9.** *(review: 'The first model, end to end')* Why was the delivery fee left out of the three inputs of the first model?

- A. The fee is only known after the delivery
- B. The fee has missing values in most orders
- C. It grows with the distance, so it would partly say the same thing twice
- D. scikit-learn cannot read money amounts

**Your answer:**

**10.** *(review: 'Why did the number drop?')* For a ratio metric such as conversion (the share of visitors who buy), the model answer of that page says to split a change into two parts. Which two?

- A. A data part and a noise part
- B. A weekday part and a holiday part
- C. A morning part and an evening part
- D. A mix part (the shares of the segments changed) and a rate part (the segments' own rates changed)

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three ways to say one chance, what a weight says in each of them, standardized and original units, a check against the data, how sure the weights are, why this loss fits, and five ways a reading misleads. Every new word is explained the first time it appears. Every number about the shop comes from [`read_the_weights.py`](../../labs/074-what-the-weights-mean/read_the_weights.py) (practice step 1), run on this server; every run gave the same numbers, listed in [`results.md`](../../labs/074-what-the-weights-mean/results.md).

### 1. Three ways to say one chance: probability, odds, log-odds

A weather forecast says "a 20% chance of rain". A bookmaker says the same thing differently: "the odds are 1 to 4", one rainy day for every four dry ones. A logistic regression thinks in a third way. All three describe one chance.

**Probability** p: how often, out of all cases. The training orders: 5,862 late out of 77,867, p = **0.0753**.

**Odds**: the cases for, divided by the cases against.

> odds = p ÷ (1 − p)

Read it as "the odds are the probability divided by one minus the probability". For p = 0.2: 0.2 ÷ 0.8 = **0.25**, "1 to 4". For the training orders: 0.0753 ÷ 0.9247 = **0.0814**, one late order for every 12.3 on time. Odds go from 0 to infinity: p = 0.5 gives odds 1 ("even"), p = 0.9 gives 9. Back from odds to probability: p = odds ÷ (1 + odds); 0.25 ÷ 1.25 = 0.2.

**Log-odds**: the natural logarithm of the odds.

> log-odds = ln(p ÷ (1 − p))

Read it as "the log-odds are the natural log of the odds". For the training orders: ln(0.0814) = **−2.508**. Log-odds go from minus infinity to plus infinity: below 0 means "less likely than not", 0 means p = 0.5, above 0 "more likely than not".

**The link with the model.** The sigmoid p = σ(z) and the log-odds undo each other: if p = σ(z), then ln(p ÷ (1 − p)) = z. So **the score of logistic regression is the log-odds** of the answer. That is why the score is also called the **logit** (the log-odds function). Check on the four made-up orders of 'Logistic regression by hand', whose trained model is z = −2.2705 + 1.8164 × x, with x in thousands of km: at x = 1, the score is −0.4541, the probability σ(−0.4541) = 0.3884, the odds 0.3884 ÷ 0.6116 = 0.6350, and ln(0.6350) = **−0.4541**, the score again (lab part 0).

So the model is a straight line, but a straight line in log-odds, not in probability. That one fact decides how every weight is read.

### 2. A weight is a change in log-odds; e^weight is an odds ratio

Take one input x_j and raise it by one unit, while every other input stays as it is. The score changes by exactly w_j, because w_j is multiplied by x_j and nothing else moves. In words: **a weight is the change in log-odds for one more unit of its input, with the other inputs held fixed.** True, but nobody thinks in log-odds. Turn it back with e:

> odds ratio = odds after ÷ odds before = e^(w × Δx)

Read it as "the odds ratio, the odds after the change divided by the odds before it, is e to the power of the weight times the change of the input". Δx ("delta x") is the change. Why: ln(odds after) − ln(odds before) = w × Δx, and a difference of logarithms is the logarithm of a ratio, so the ratio is e^(w × Δx). An **odds ratio** above 1 means "the odds go up", below 1 "down", exactly 1 "no change".

**Worked example, the four orders.** w = 1.8164 per thousand km. At x = 1 the odds were 0.6350; at x = 2 they are 3.9051 (p = 0.7961). 3.9051 ÷ 0.6350 = **6.1494**, and e^1.8164 = 6.1494. For 100 km, a tenth of a thousand: e^0.18164 = **1.1992**, "each extra 100 km multiplies the odds by 1.2".

**On the shop.** The model of 'Logistic regression by hand' (our `LogisticRegression`, η = 4, 95 steps), in the original units:

> z = −1.7721 + 0.00084552 × km + 0.01763841 × kg − 0.05513447 × days

Read it as "the log-odds of late start at −1.77, rise by 0.00085 per km and by 0.018 per kg, and fall by 0.055 per promised day". The sentences it gives (lab part 1):

| Change (the other two inputs held fixed) | Weight × change | Odds ratio | In words |
|---|---|---|---|
| +100 km | +0.0846 | **1.0882** | the odds of late rise by 8.8% |
| +1,000 km | +0.8455 | 2.3292 | the odds more than double |
| +1 kg | +0.0176 | 1.0178 | +1.8% |
| +10 kg | +0.1764 | 1.1929 | +19.3% |
| +1 promised day | −0.0551 | 0.9464 | −5.4% |
| +7 promised days | −0.3859 | **0.6798** | the odds fall by a third |

Changes multiply: 1,000 km is ten times 100 km, and 1.0882¹⁰ = 2.329. (This is the "8%" of the course plan, measured: 8.8%.)

**8.8% of the odds is not 8.8 points of probability.** One odds ratio does different things to different orders:

| Probability before | After +100 km (odds × 1.0882) | Change in points |
|---|---|---|
| 0.0200 | 0.0217 | +0.17 |
| 0.0753 | 0.0814 | +0.61 |
| 0.2000 | 0.2139 | +1.39 |
| 0.5000 | 0.5211 | +2.11 |

Worked, for the first row: odds 0.02 ÷ 0.98 = 0.02041, times 1.0882 = 0.02221, back to a probability 0.02221 ÷ 1.02221 = **0.0217**. The odds ratio is the same everywhere; the change in probability is largest near 0.5, where the S of the sigmoid is steepest, and small near 0 or 1. So "+100 km adds 8.8%" is right only as "+8.8% of the odds". Said of the probability it is wrong twice: it is not 8.8 points, and the size depends on the order. For the average order of the shop (609 km, 2.46 kg, 25.1 days) the probability goes from 0.0694 to **0.0750**.

**The bias** is the log-odds when every input is 0. In original units that is an order of 0 km, 0 kg and 0 promised days: σ(−1.7721) = 0.1453, a probability for an order that cannot exist (the shortest promise among the training orders is 8 days). Read alone, it means nothing. On standardized inputs (part 3), 0 is the training average, so the scaled bias, −2.5965, is the log-odds of the **average order**: σ(−2.5965) = **0.0694**. (The average probability over all the orders is 0.0753, a little higher: the sigmoid is curved, so the probability of the average order is not the average probability. Part 5 shows why the average probability is exactly the late share.)

### 3. Per unit or per spread: two readings of the same weights

The walk of 'Logistic regression by hand' learns on standardized inputs. There, one unit of an input is one **spread**: 591.79 km, 4.91 kg, 8.16 days (the training standard deviations). The **scaled weights** are per spread, and `Standardizer.to_original_units()` turns them back:

> w = w′ ÷ spread,  b = b′ − Σ w_j × average_j

Read it as "each weight per unit is the weight per spread divided by the spread; the bias moves by each weight times its column's training average". **Worked example**, the distance: 0.5004 ÷ 591.79 = **0.000846** per km. The lab checks that the conversion and the model's own weights agree to the last digit: bias −1.7721, weights 0.00084552, 0.01763841, −0.05513447 both ways.

| Input | Spread | Weight per unit | Weight per spread | Odds ratio per spread |
|---|---|---|---|---|
| distance_km | 591.79 km | 0.000846 | **0.5004** | **1.6493** |
| weight_kg | 4.91 kg | 0.017638 | 0.0865 | 1.0904 |
| promised_days | 8.16 days | **−0.055134** | −0.4497 | 0.6378 |

Read the second-to-last column as "one typical difference in distance (591.79 km) multiplies the odds by 1.65; one typical difference in promise (8.16 days) multiplies them by 0.64". **Ranked by the size of the weight per unit**, the order is promise, weight, distance; **ranked per spread**, distance, promise, weight. The weight per unit depends on the unit: in thousands of km the distance weight is **0.8455**, a thousand times larger, for exactly the same model (lab part 6). So never rank inputs by their raw weights. Per spread is a fairer comparison ("how much does a typical difference matter?"), with two warnings: the spread is the spread of **this** data (a shop with only local orders would have a smaller spread and a smaller per-spread weight for the same per-km effect), and a 0/1 column has a spread that depends on how common the 1 is.

### 4. Checking one sentence against the orders

"Each extra 100 km multiplies the odds by 1.0882" can be tested on the data without the model. Take two bands of distance, 200 to 400 km and 1,000 to 1,200 km, and count the late orders in each (lab part 2):

| | Orders | Late | Average km | Average promise |
|---|---|---|---|---|
| near, 200–400 km | 16,464 | 7.57% | 318 | 24.6 days |
| far, 1,000–1,200 km | 2,579 | 9.00% | 1,094 | 30.3 days |

The real odds ratio, far over near: (0.0900 ÷ 0.9100) ÷ (0.0757 ÷ 0.9243) = **1.21**. The model, for the 777 km between the two averages: e^(0.00084552 × 777) = **1.93**. They disagree badly.

But the model's sentence has a condition: **the other inputs held fixed.** The far orders were promised 5.7 more days, and part 2 says more days protect. So compare like with like: keep only the orders promised 20 to 25 days.

| Promise 20–25 days only | Orders | Late | Average km | Average promise |
|---|---|---|---|---|
| near, 200–400 km | 8,404 | 7.33% | 318 | 22.4 days |
| far, 1,000–1,200 km | 470 | 14.68% | 1,093 | 23.3 days |

Now the real odds ratio is **2.18**, against the model's 1.93 for 775 km: close (with only 470 far orders, the 2.18 itself is not exact). A model with the distance as its only input says 1.45 for the same gap, between the two. Two lessons: a weight answers "what if only this input changed?", and the raw data answer "how do these orders differ?", which mixes in everything that differs with them. And a reading can be tested: pick a slice of the data where the other inputs barely move, and count.

### 5. How sure: standard errors from the curvature, and why this loss fits

**How sure is 1.0882?** Another year of orders from the same world would give a slightly different weight. 'What a straight line assumes' called that wobble the **standard error** and gave its formula for a line. For logistic regression the standard errors come from the shape of the log loss at its bottom. Picture the loss as a valley over the weights: if the valley is narrow and steep along a weight, moving that weight a little costs a lot, so the data pin it down; if it is wide and flat, the weight could move without the loss noticing. The table of second slopes of the loss (how fast each slope changes along each weight, and along each pair of weights) is called the **Hessian**. For logistic regression it is

> H = Xᵀ W X,  where W puts p (1 − p) of each order on its diagonal

Read it as "the Hessian is X transposed, times the table that weighs each order by p times one minus p, times X". p (1 − p) is the slope of the sigmoid from 'Logistic regression by hand': an order the model is unsure about (p near 0.5) bends the valley the most; an order it is sure about, hardly. (The H here is a sum over the orders, not an average.) Then:

> se(w_j) = √((H⁻¹)_jj)

Read it as "the standard error of weight j is the square root of the j-th number on the diagonal of the inverse of the Hessian". For one standardized input this is about 1 ÷ √(n × the average p (1 − p)). **Worked example:** the shop's orders have an average p (1 − p) of 0.0684, so 1 ÷ √(77,867 × 0.0684) = 1 ÷ √5,326 = 1 ÷ 73.0 = **0.0137** per spread. The full formula gives 0.0145 for the distance, 0.0114 for the weight and 0.0195 for the promise per spread: the same size, different because p (1 − p) differs from order to order and because the distance and the promise move together. Divided by the spreads, as for the weights, they become per unit (lab part 3).

**A 95% range.** The weight plus or minus 1.96 standard errors, turned into odds ratios. **Worked example** for 100 km: 1.96 × 0.00002447 = 0.00004796, so the weight lies between 0.00079756 and 0.00089348; times 100 and through e: **1.0830 to 1.0935**. If we drew many samples of orders from the same world and built such a range from each, about 95 of 100 ranges would hold the true weight.

**Checked by the bootstrap.** The **bootstrap** draws a new training set of the same size from the old one, with replacement (some orders twice, some not at all), trains again, and repeats; the spread of the weights over the repeats is a standard error measured without any formula. 100 repeats with our model:

| Input | Weight per unit | se from the Hessian | se from 100 bootstraps | Odds ratio and 95% range |
|---|---|---|---|---|
| distance_km | +0.00084552 | 0.00002447 | 0.00002728 | per 100 km: 1.0882 (1.0830 to 1.0935) |
| weight_kg | +0.01763841 | 0.00233227 | 0.00227102 | per kg: 1.0178 (1.0132 to 1.0225) |
| promised_days | −0.05513447 | 0.00239330 | 0.00249210 | per week: 0.6798 (0.6579 to 0.7025) |

The two agree within about 12%. Both assume that the orders are independent and that the model has the right shape. 'What a straight line assumes' found that errors follow each other in time, which makes these ranges too narrow, and part 7 shows the shape is not right for the distance. So a narrow range says "the data pin this number down", not "this number is true". (Statistics libraries print these standard errors next to each weight; statsmodels, which does, is not installed in the project, so we computed them by hand.)

**Why the log loss fits a model that gives probabilities.** The **likelihood** of a model is the probability it gives to everything that really happened at once: the product, over the orders, of the probability given to each order's real answer. **Maximum likelihood** means choosing the weights that make the observed answers most probable. Worked on the four made-up orders (late = 0, 1, 0, 1), lab part 0:

| Weights | Probability given to what happened, order by order | Likelihood (their product) | −ln(likelihood) ÷ 4 | Log loss |
|---|---|---|---|---|
| bias 0, weight 0 | 0.5, 0.5, 0.5, 0.5 | 0.0625 | 0.6931 | 0.6931 |
| bias −1, weight 1 | 0.6225, 0.5, 0.3775, 0.7311 | 0.0859 | 0.6136 | 0.6136 |
| trained | 0.7961, 0.3884, 0.3884, 0.7961 | **0.0956** | 0.5869 | **0.5869** |

The last two columns are equal in every row, because

> log loss = −ln(likelihood) ÷ n

Read it as "the log loss is minus the natural log of the likelihood, divided by the number of orders". The ln of a product is the sum of the lns, so −ln(0.7961 × 0.3884 × 0.3884 × 0.7961) = −ln(0.0956) = 2.3476, and 2.3476 ÷ 4 = 0.5869. Since −ln goes down when the likelihood goes up, **the weights with the smallest log loss are exactly the weights with the largest likelihood.** Minimizing the log loss is maximum likelihood for a yes/no answer. One consequence you can see on the shop: at the bottom the slope along the bias, the average of (p − y), is 0, so the average probability of the training orders equals the late share: **0.0753** and 7.53% (lab part 1). Where likelihood comes from, and what changes when you add what you believed beforehand, is the subject of 'Likelihood and priors'.

### 6. Where readings mislead: correlated inputs, scale, regularization

**Correlated inputs: the weights trade off.** 'Linear regression in one formula' put the km next to a noisy copy in miles: the predictions stayed, the two weights blew up and flipped. A milder version happens with real columns. The **delivery fee** (the sum of `freight_value` over the order's items) moves with the parcel's weight (correlation 0.654) and with the distance (0.314). Add it as a fourth input (lab part 4):

| | per km | per kg | per day | per real of fee |
|---|---|---|---|---|
| three inputs | 0.00084552 | 0.017638 | −0.055134 | |
| with the fee | 0.00082284 | **0.010743** | −0.055530 | 0.002280 |

The odds ratio per 10 kg falls from 1.1929 to **1.1134**: the fee took over part of what the weight was saying, because a heavy parcel also has a high fee. The training log loss hardly moved (0.259476 → 0.259426) and the probabilities changed by 0.0012 on average. The model predicts as well as before, but "each 10 kg multiplies the odds by 1.19" has become "by 1.11, **among parcels with the same fee**". A weight always means "with the other inputs in this model held fixed", so it changes when the list of inputs changes. With strongly correlated inputs (a high VIF), each weight alone becomes unstable, as 'Linear regression in one formula' and 'What a straight line assumes' showed; read the group, not the single weight.

**Scale.** Part 3: a weight is per unit of its input, so its size depends on the unit (0.000846 per km, 0.8455 per thousand km). Compare inputs per spread, or with odds ratios for changes that make sense (100 km, 10 kg, a week).

**Regularization.** scikit-learn's default (`alpha=1.0`) adds a price for large weights; on these 77,867 orders it moved the weights only in the fourth decimal ('Logistic regression by hand'), but a strong price shrinks every weight towards 0, so a weight read from a regularized model is smaller than the data alone say: 'Regularization: L1 and L2'.

### 7. Where readings mislead: confounding and non-linearity

**Confounding: a weight is not a cause.** A **confounder** is something that pushes both an input and the answer, so that the input seems to do what the confounder does. The shop has one built in: it sets the promise **longer for far orders**. The correlation of distance and promise is 0.532; the nearest tenth of the orders is promised 16.5 days on average, the farthest tenth 33.4 (lab part 5). Watch each input alone, then together:

| Model | Odds ratio per 100 km | Odds ratio per week of promise |
|---|---|---|
| distance alone | 1.0494 | |
| promise alone | | 0.9278 |
| distance, weight and promise | **1.0882** | **0.6798** |

Alone, each input hides part of the other. The distance alone looks half as harmful (4.9% per 100 km instead of 8.8%), because far orders come with the longer promises that protect them. The promise alone looks nearly harmless (−7% per week instead of −32%), because long promises come with far, risky trips. In the raw counts it is even worse: orders promised up to 15 days were late **4.91%** of the time (average 64 km), those promised 16 to 21 days **8.86%** (305 km). Read naively: "a longer promise makes an order late more often". The longer promise does not; the distance that comes with it does.

**Does "with the others held fixed" make it a cause?** Priya's question: if every promise were a week longer, would the late share fall as the weight says? The data allow an exact count, because "late" means "delivered after the promised day". If the deliveries stay as they were (an assumption: carriers do not slow down when the deadline is further away), a week longer promise makes an order late only if it arrived more than 7 days after today's promised day. We counted (lab part 5, and one SQL query in practice step 4):

| Every promise longer by | 0 days | 1 day | 3 days | 7 days | 14 days |
|---|---|---|---|---|---|
| real late share, deliveries unchanged | 7.53% | 6.65% | 5.51% | **3.47%** | 1.70% |
| what the model says | 7.53% | 7.16% | 6.47% | **5.27%** | 3.66% |

The model's weight **underestimates** what changing the promise does: the real odds fall by × 0.4416 for a week (about −0.117 per day in log-odds: ln(0.4416) ÷ 7), the weight says −0.055 per day. Why? The weight is learned by **comparing different orders**, not by changing the promise of the same order. And orders with long promises differ in other ways: the shop promises more days to orders it expects to be slow for reasons the model does not see. Among orders that travel 300 to 500 km, the third with the shortest promises (up to 22 days) really took 12.05 days to arrive, the middle third 12.82, the third with the longest promises (27 days or more) **15.38**: the long promises went to really slower orders, and yet they were late less often (10.58%, 6.45%, 5.61%). The weight mixes two things: the protection of the extra days, and the hidden slowness of the orders that got them. A fourth input shows another hidden piece: the purchase date. Promises got shorter while the shop grew and lateness rose (correlation of promise and date −0.156); with the date as an input, the promise's weight shrinks from −0.0551 to −0.0462 per day (× 0.7237 per week).

So: **the model uses the promise; that is not the same as "the promise causes this much".** A weight tells you how the model's prediction moves when an input moves; it tells you what happens in the world when you **change** that input only if nothing hidden pushes both the input and the answer. To learn the effect of a change, change it on purpose for a random half of the orders and compare: an **experiment** (an **A/B test**, the subject of 'The first A/B test'). Here the delivery dates happened to allow an exact count, which is rare.

**Non-linearity: "per 100 km" may be true nowhere.** A weight is one number for the whole range of its input. Give the model one column per tenth of the distance instead (ten bands of 7,787 orders, the nearest band as the reference, with weight and promise as before), and read how much each band raises the log-odds over the nearest band (lab part 7):

| Band (km) | Average km | Late share | Bands: odds over the nearest band | Straight line: the same |
|---|---|---|---|---|
| 0–39 | 18 | 3.40% | × 1.00 | × 1.00 |
| 39–130 | 81 | 4.43% | × 1.47 | × 1.05 |
| 130–291 | 210 | 5.59% | × 2.61 | × 1.18 |
| 291–354 | 325 | 7.96% | **× 4.49** | × 1.30 |
| 354–444 | 394 | 7.35% | × 4.31 | × 1.37 |
| 537–701 | 610 | 8.82% | × 5.96 | × 1.65 |
| 880–1,460 | 1,096 | 8.81% | × 7.59 | × 2.49 |
| 1,460–5,339 | 2,065 | 13.34% | × 15.21 | × 5.64 |

(Three middle bands are left out of the table; the lab prints all ten.) Over the first 300 km the odds rise × 1.632 per 100 km; from 325 to 1,096 km only × 1.070 per 100 km; the straight line says × 1.088 everywhere, an average of a steep start (a parcel leaving its own city) and a flat middle. The bands also fit better: training log loss 0.256282 against 0.259476. This is the ∩ that 'What a straight line assumes' found in the delivery days. When an input does not act in a straight line, its single weight describes no real 100 km; give the model bands or a curve (a square root, as there) and read those.

### 8. Reading a logistic regression, in one list

1. **The sign** says the direction, with the other inputs held fixed.
2. **e^(weight × change)** is the odds ratio: "each extra 100 km multiplies the odds of a late delivery by 1.088 (95% range 1.083 to 1.094), with weight and promise unchanged". Say "odds", not "probability"; turn it into probabilities for a real order if someone needs points.
3. **Per unit or per spread**: say which. Compare inputs per spread or per sensible change, never by raw weights.
4. **How sure**: standard errors (Hessian or bootstrap), and know that they assume independent orders and the right shape.
5. **Held fixed means in this model**: add or drop a correlated input and the weight changes; with a strong penalty, the weights shrink.
6. **Uses, not causes**: a weight says what the model does with an input. Whether changing the input changes the world needs an experiment, or a careful argument about every confounder.
7. **One number for the whole range**: check the bands; a curved effect needs a curved feature.

### Key terms

| Term | Meaning |
|---|---|
| **Odds** | p ÷ (1 − p): the cases for divided by the cases against; p = 0.2 gives 0.25, "1 to 4"; the training orders: 0.0814 |
| **Log-odds (logit)** | ln(p ÷ (1 − p)), from minus to plus infinity; the score of logistic regression is the log-odds of the answer |
| **Odds ratio** | The odds after a change divided by the odds before it; for logistic regression e^(weight × change); 1.0882 per 100 km on the shop |
| **Coefficient** | Another word for a weight of a model; in logistic regression, the change in log-odds for one more unit of its input, the other inputs held fixed |
| **Held fixed (other things equal)** | The condition of every reading of a weight: only this input changes, every other input of the model stays as it is |
| **Interpretation** | Turning a model's numbers into true sentences about the data: direction, size with its unit, how sure, and under which conditions |
| **Hessian** | The table of second slopes of a loss; for logistic regression Xᵀ W X with p (1 − p) on the diagonal of W; its inverse gives the variances of the weights |
| **Standard error of a weight** | How much a weight would change with another sample from the same world; √ of the diagonal of the inverse Hessian, or measured by the bootstrap |
| **Bootstrap** | Drawing a new dataset of the same size from the old one with replacement, refitting, and repeating, to measure how much a result wobbles |
| **Likelihood** | The probability a model gives to all the observed answers at once: the product of the probabilities given to what really happened |
| **Maximum likelihood** | Choosing the weights that make the observed answers most probable; for logistic regression the same as minimizing the log loss, since log loss = −ln(likelihood) ÷ n |
| **Confounder** | Something that pushes both an input and the answer, so that the input seems to do what the confounder does; the shop's distance for the promise |
| **Correlation is not causation** | Two things moving together, or a weight that is not 0, does not show that changing one changes the other; an experiment does |

### Common mistakes

- Saying "+8.8%" of the probability. It is +8.8% of the odds; for an order at 2% the probability moves by 0.17 points, at 50% by 2.11.
- Ranking inputs by their raw weights. 0.055 per day is "bigger" than 0.00085 per km, yet per spread the distance matters most; in thousands of km the same weight is 0.8455.
- Reading the bias in original units as "the base risk". It is the risk at 0 km, 0 kg and 0 days, an order that does not exist; on standardized inputs it is the risk of the average order.
- Forgetting "held fixed". The raw late share by distance band gave an odds ratio of 1.21 where the model says 1.93: the far orders also had longer promises.
- Reading a weight as the effect of changing the input. The promise's weight said 5.27% for a week longer; the real count is 3.47%, because the shop gives long promises to orders that are slower for hidden reasons.
- Reading one weight of a pair of correlated inputs. With the fee added, the weight per 10 kg fell from 1.19 to 1.11 while the predictions hardly moved.
- Trusting a narrow standard error as proof. It assumes independent orders and the right shape of the model; both are broken here.
- Reading a weight from a strongly regularized model as the data's answer. The penalty shrinks it ('Regularization: L1 and L2').
- Quoting one number for a curved effect. "Per 100 km" is × 1.63 in the first 300 km and × 1.07 after.

### Read more

- Gareth James, Daniela Witten, Trevor Hastie, Robert Tibshirani and Jonathan Taylor, [*An Introduction to Statistical Learning*](https://www.statlearning.com/) (free online): chapter 4, *Classification*, reads the weights of logistic regression as changes in log-odds, with standard errors, and shows a weight that changes sign when another input is added.
- Christoph Molnar, *Interpretable Machine Learning*, [*Logistic Regression*](https://christophm.github.io/interpretable-ml-book/logistic.html): odds, odds ratios, and how to read numeric, 0/1 and category inputs.
- Wikipedia, [*Odds ratio*](https://en.wikipedia.org/wiki/Odds_ratio), [*Confounding*](https://en.wikipedia.org/wiki/Confounding), [*Maximum likelihood estimation*](https://en.wikipedia.org/wiki/Maximum_likelihood_estimation) and [*Bootstrapping (statistics)*](https://en.wikipedia.org/wiki/Bootstrapping_(statistics)).
- Wikipedia, [*Logistic regression*](https://en.wikipedia.org/wiki/Logistic_regression): its sections on the logit, odds and the interpretation of the coefficients.
- scikit-learn documentation, [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html): `coef_` and `intercept_` are the weights and the bias on the inputs you gave it (standardized inputs give weights per spread), and the default `alpha=1.0` penalty.
- The paper of this phase, Robert Tibshirani, *Regression Shrinkage and Selection via the Lasso* (Journal of the Royal Statistical Society, Series B, 1996), comes back in 'Regularization: L1 and L2', where the penalty that shrinks weights is added.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The steps read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab** iteration: you run an experiment and read it. The script is [`labs/074-what-the-weights-mean/read_the_weights.py`](../../labs/074-what-the-weights-mean/read_the_weights.py) (the folder of this iteration's experiment); it uses the hand-written `LogisticRegression` of 'Logistic regression by hand' (in `src/scratch/linear/`, the project's library of ideas built by hand) and the orders, inputs and split of 'The first model, end to end'.

### 1. Run the lab (3 min)

```bash
uv run python labs/074-what-the-weights-mean/read_the_weights.py
```

It takes about a minute. Open the file while it runs: its top lists the eight parts and explains every word (**odds**, p ÷ (1 − p); **log-odds**, their natural log, equal to the model's score; **odds ratio**, the odds after a change ÷ the odds before; **likelihood**, the probability the model gives to what really happened, multiplied over the orders; **Hessian**, the table of second slopes of the log loss). What it printed on our server (parts 3 to 7 shortened; the full output is in [`results.md`](../../labs/074-what-the-weights-mean/results.md)):

```
0. The four made-up orders: x = 0.5, 1, 1.5, 2 thousand km, late = 0, 1, 0, 1
   model: score = -2.2705 + 1.8164 × x;  odds ratio per thousand km e^w = 6.1494
   at x = 1.0: score (log-odds) -0.4541, probability 0.3884, odds 0.6350, ln(odds) -0.4541
   at x = 2.0: score (log-odds) 1.3623, probability 0.7961, odds 3.9051, ln(odds) 1.3623
   odds at 2 ÷ odds at 1 = 6.1494 (= e^w); per 100 km: e^(w ÷ 10) = 1.1992
   setting             probabilities of what happened     likelihood  -ln(L)/4  log loss
   bias 0, weight 0    [0.5, 0.5, 0.5, 0.5]               0.0625      0.6931    0.6931
   bias -1, weight 1   [0.6225, 0.5, 0.3775, 0.7311]      0.0859      0.6136    0.6136
   trained             [0.7961, 0.3884, 0.3884, 0.7961]   0.0956      0.5869    0.5869

1. The late-delivery model, read
   95 steps; training orders 77,867, late 5,862 (7.53%)
   training averages [608.58, 2.46, 25.07], spreads [591.79, 4.91, 8.16]
   per spread: bias -2.5965, weights [0.5004, 0.0865, -0.4497]
   per unit (Standardizer.to_original_units): bias -1.7721, weights [0.00084552, 0.01763841, -0.05513447]
   per unit (model.weights):                    bias -1.7721, weights [0.00084552, 0.01763841, -0.05513447]
   late share 0.0753: odds 0.0814 (1 late per 12.3 on time), log-odds -2.5082
   average probability over the training orders 0.0753; probability of the average order sigmoid(scaled bias) = 0.0694; ...
   change                 weight × change   odds ratio   in words
   +100 km               +0.0846           1.0882       odds +8.8%
   +1,000 km             +0.8455           2.3292       odds +132.9%
   +1 kg                 +0.0176           1.0178       odds +1.8%
   +10 kg                +0.1764           1.1929       odds +19.3%
   +1 promised day       -0.0551           0.9464       odds -5.4%
   +7 promised days      -0.3859           0.6798       odds -32.0%
   ...
   one odds ratio (+100 km, × 1.0882) on different starting probabilities:
      0.0200 → 0.0217  (+0.17 points, × 1.0863)
      0.0753 → 0.0814  (+0.61 points, × 1.0810)
      0.2000 → 0.2139  (+1.39 points, × 1.0694)
      0.5000 → 0.5211  (+2.11 points, × 1.0423)
   the average order (609 km, 2.46 kg, 25.1 days): p = 0.0694; 100 km farther: 0.0750

2. Check against the data: two distance bands, 200-400 km and 1,000-1,200 km
   all orders: near 16,464 orders, 7.57% late, avg 318 km, 24.6 days | far 2,579, 9.00% late, avg 1094 km, 30.3 days
      real odds ratio far/near 1.21; three-input model e^(w × 777 km) = 1.93; distance-only model ...
   promise of 20-25 days only: near 8,404 orders, 7.33% late, avg 318 km, 22.4 days | far 470, 14.68% late, ...
      real odds ratio far/near 2.18; three-input model e^(w × 775 km) = 1.93; distance-only model ...

3. How sure: standard errors from the Hessian, checked by the bootstrap
   ...
   distance_km     +0.00084552       0.00002447     0.00002728            per 100 km: 1.0882 (1.0830 to 1.0935)
   weight_kg       +0.01763841       0.00233227     0.00227102            per kg: 1.0178 (1.0132 to 1.0225)
   promised_days   -0.05513447       0.00239330     0.00249210            per week: 0.6798 (0.6579 to 0.7025)

4. Correlated inputs: add the delivery fee
   ...
   odds ratio per 10 kg: 1.1929 → 1.1134; per 10 reais of fee: 1.0231
   training log loss 0.259476 → 0.259426; probabilities differ by 0.0012 on average

5. Confounding: the promise and the distance
   correlation of distance and promised days: 0.532
   distance alone: per km 0.00048246 → per 100 km × 1.0494; with kg and days: × 1.0882
   promise alone:  per day -0.010710 → per week × 0.9278; with km and kg: × 0.6798
   ...
   every promise longer by k days (deliveries unchanged): real late share | the model says
   +0   7.53% (odds × 1.0000) | 7.53%
   +7   3.47% (odds × 0.4416) | 5.27%
   ...

7. Non-linearity: one column per tenth of the distance (with kg and days)
   ...
   per 100 km from band 1 to band 4: × 1.632; from band 4 to band 9: × 1.070; the line everywhere: × 1.088
```

What to look at:

- **Part 0:** the score and ln(odds) are the same number; the odds ratio e^w; the log loss equals −ln(likelihood) ÷ 4 in every row, and the trained weights have the largest likelihood.
- **Part 1:** the Standardizer's conversion and the model's weights agree; the table of sentences; one odds ratio, four different changes in points.
- **Part 2:** the sentence fails on the raw bands and holds once the promise is held fixed.
- **Parts 3 to 7:** the 95% ranges; the weight per kg falling when the fee arrives; the promise's weight against the real count; the bands against the line.

We ran it three times: every number was the same (the bootstrap uses the fixed seed 74).

### 2. Your own sentences (2 min)

Turn a weight into a sentence yourself. This short Python program uses the three weights printed in part 1 (paste it into the terminal as one command):

```bash
uv run python -c "
import math
w_km, w_kg, w_day = 0.00084552, 0.01763841, -0.05513447  # per km, per kg, per day (part 1)
# odds ratio of a change = e^(weight × change), the other inputs held fixed
print('+500 km:', round(math.exp(w_km * 500), 4))
print('+3 promised days:', round(math.exp(w_day * 3), 4))
# the same odds ratio on one order: from probability to odds, multiply, and back
p = 0.10                     # an order with a 10% risk
odds = p / (1 - p) * math.exp(w_km * 500)
print('10% risk, 500 km farther:', round(odds / (1 + odds), 4))
"
```

It prints 1.5262, 0.8476 and 0.145: 500 km farther multiplies the odds by 1.53 and turns a 10% risk into 14.5%; three more promised days multiply the odds by 0.85. Try a change of your own, for example +2,000 km or +14 days.

### 3. Check a sentence against the orders (2 min)

Part 2 of the lab compared two bands. Look again at its two lines: on all orders the real odds ratio was 1.21, and the far orders had 5.7 more promised days; with the promise held between 20 and 25 days, it was 2.18, against the model's 1.93. Then find the same mix in part 5: the average promise rises from 16.5 days in the nearest tenth of the distance to 33.4 in the farthest. Say in one sentence why the raw bands disagreed with the model, before you read on.

### 4. A week longer for every promise, in SQL (2 min)

The count behind Priya's question, straight on the database (a read-only query; `psql` is PostgreSQL's command-line client, run inside the container):

```bash
docker exec -i orbit-postgres psql -U orbit -d orbit -c "
SELECT count(*) AS orders,
       round(100 * avg((order_delivered_customer_date::date > order_estimated_delivery_date::date)::int), 2) AS late_now,
       round(100 * avg((order_delivered_customer_date::date > order_estimated_delivery_date::date + 7)::int), 2) AS late_week_longer
FROM orders
WHERE order_status = 'delivered'
  AND order_delivered_customer_date IS NOT NULL
  AND order_purchase_timestamp < '2018-06-01';"
```

`::date` keeps the day and drops the time, as the label of 'The first prediction' does; `(... > ...)::int` turns true and false into 1 and 0, so `avg` gives the share; `+ 7` moves the promised day a week later. It printed:

```
 orders | late_now | late_week_longer
--------+----------+------------------
  77867 |     7.53 |             3.47
```

The same 77,867 training orders and the same 7.53% as the model, and 3.47% with a week more, where the model's weight says 5.27%. Change the 7 to 3 and compare with the lab's table (5.51%).

### 5. The bands (1 min)

In part 7 of the lab, read the column "bands" against the column "line": × 4.49 against × 1.30 at 325 km, × 15.21 against × 5.64 for the farthest band. Then the last line: × 1.632 per 100 km in the first 300 km, × 1.070 after, × 1.088 for the straight line. Which of the three would you tell a seller in São Paulo whose customers are all within 100 km?

### What you built

- A lab that reads the late-delivery model as sentences, tests them against the orders, measures how sure each weight is, and breaks the readings with a correlated input, the shop's promise and a curved distance: [`labs/074-what-the-weights-mean/read_the_weights.py`](../../labs/074-what-the-weights-mean/read_the_weights.py), with every number in [`results.md`](../../labs/074-what-the-weights-mean/results.md)
- An answer for Priya: "each extra 100 km multiplies the odds of a late delivery by 1.088 (1.083 to 1.094), for orders with the same weight and promise; the effect is much steeper in the first 300 km and flatter after. A week longer promise would cut the late share from 7.53% to about 3.47% if deliveries stay as they are, more than the model's weight suggests, because the weight compares different orders, not one order with two promises. Whether customers would accept a later date is a different question, for an experiment."

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **odds** are p ÷ (1 − p); the **log-odds** are ln of the odds, and the score of logistic regression is the log-odds; the **odds ratio** of a change is the odds after ÷ the odds before, e^(weight × change); a **spread** is a standard deviation; the **likelihood** is the probability a model gives to everything that really happened.

**1.** An order has a probability of 0.2 of being late. What are its odds?

- A. 0.02
- B. 0.08
- C. 0.20
- D. 0.25

**Your answer:**

**2.** The model's weight for the distance is 0.00084552 per km. What does an extra 100 km do, with the weight and the promise unchanged?

- A. It adds 8.8 percentage points to the probability of late
- B. It multiplies the odds of late by e^0.0846 = 1.088: the odds rise by 8.8%
- C. It adds 0.0846 to the probability of late
- D. It multiplies the probability of every order by 1.088

**Your answer:**

**3.** The odds ratio of +100 km is 1.0882 for every order. For an order at 2%, the probability becomes 2.17%; for an order at 50%, 52.11%. Why the difference?

- A. The model has a different weight for risky orders
- B. A rounding error: both should move by 8.8 points
- C. The same odds ratio moves probabilities most near 0.5, where the sigmoid is steepest, and little near 0
- D. The odds ratio only holds for orders below 10%

**Your answer:**

**4.** Orders at 200–400 km were late 7.57% of the time, at 1,000–1,200 km 9.00%: a real odds ratio of 1.21, while the model says 1.93. With the promise held between 20 and 25 days, the real odds ratio was 2.18. What explains it?

- A. The far orders had longer promises (30.3 days against 24.6), which protect them; with the same promise, the data agree with the model's "held fixed" reading
- B. The model is wrong about distance and should be retrained on the bands
- C. 2,579 far orders are too few to count anything
- D. The bands should be cut by weight instead

**Your answer:**

**5.** Per unit, the weights are 0.000846 per km, 0.0176 per kg and −0.0551 per day; per spread, 0.50 for the distance, 0.087 for the weight and −0.45 for the promise. Which input changes the risk most for a typical difference between orders?

- A. The promise, because its weight per unit is the largest
- B. The distance: compare per spread (odds × 1.65 for one spread of 592 km), not per unit
- C. The weight, because a kg is the largest unit
- D. They cannot be compared at all

**Your answer:**

**6.** With the delivery fee added as a fourth input, the odds ratio per 10 kg fell from 1.19 to 1.11, while the log loss stayed almost the same (0.259476 → 0.259426). Why?

- A. The fee makes the model worse at predicting
- B. The weight column lost its values when the fee was added
- C. The fee moves with the parcel's weight (correlation 0.65), so it takes over part of what the weight was saying; a weight means "with the other inputs of this model held fixed"
- D. The walk did not converge with four inputs

**Your answer:**

**7.** If every promise were a week longer and deliveries stayed the same, the real late share would be 3.47%; the model's weight says 5.27%. Why do they differ?

- A. The SQL query counts different orders than the model
- B. The model's weights were not trained long enough
- C. The odds ratio of a week cannot be computed from a weight per day
- D. The weight compares different orders, and the shop gives long promises to orders that are slower for hidden reasons (at 300–500 km they really took 15.4 days against 12.1): the weight mixes that hidden slowness with the effect of the extra days

**Your answer:**

**8.** The odds ratio per 100 km is 1.0882 with a 95% range of 1.0830 to 1.0935, from standard errors of the Hessian, and 100 bootstraps gave a similar standard error. What is a correct reading?

- A. The data pin the weight down to about ± 0.5% of the odds per 100 km, assuming independent orders and the right shape of the model; errors that follow each other in time make the real range wider
- B. The true effect of distance is certainly between 1.0830 and 1.0935
- C. 95% of the orders have an odds ratio in this range
- D. The range proves that distance causes late deliveries

**Your answer:**

**9.** For the four made-up orders, the trained model gave the real answers the probabilities 0.7961, 0.3884, 0.3884 and 0.7961: a likelihood of 0.0956, and a log loss of 0.5869. How are the two numbers linked?

- A. They are not linked: one measures speed, the other error
- B. The log loss is the likelihood times 4, plus a constant
- C. The log loss is −ln(likelihood) ÷ 4, so the smallest log loss is the largest likelihood: training by log loss is maximum likelihood
- D. The likelihood is the average of the four probabilities

**Your answer:**

**10.** With one column per tenth of the distance, the odds rose × 1.632 per 100 km over the first 300 km and × 1.070 per 100 km from 325 to 1,096 km; the straight line says × 1.088 everywhere. What follows?

- A. The straight-line weight is wrong and must be replaced by 1.632
- B. The bands overfit: the straight line is the truth
- C. The distance has no effect after 300 km
- D. The single weight averages a steep start and a flat middle, so "× 1.088 per 100 km" describes no real 100 km; read a curved effect from bands or a curved feature

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Logistic regression:** a model for yes/no questions: a straight-line score b + w · x, turned into a probability by the sigmoid 1 ÷ (1 + e^(−z)).
- **Coefficient:** a weight of the model; the bias is also called the **intercept**.
- **Odds, log-odds, odds ratio:** p ÷ (1 − p); its natural log; the odds after a change divided by the odds before.
- **Log loss:** the average of −ln of the probability the model gave to what really happened.

### Machine learning engineering

**1. How do you interpret the coefficients of a logistic regression?**

*Log-odds, the odds ratio, held fixed, units, and one example with numbers.*

**2. What are odds and log-odds, and why does logistic regression work with them?**

*From 0–1 to 0–infinity to the whole line; what the sigmoid undoes.*

**3. Can you say that the feature with the largest coefficient is the most important one?**

*Units, scale, correlated features, a penalty.*

**4. A coefficient is negative. Does that mean increasing the feature lowers the risk?**

*Uses versus causes, a confounder, and how you would find out.*

**5. Why is log loss the right loss for logistic regression?**

*Likelihood, and one small example.*

**6. How sure are you of a coefficient?**

*Where standard errors come from, a check without formulas, and what they assume.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 128 | Logistic regression: its loss, and how to interpret its coefficients | The loss: theory part 5 (log loss is maximum likelihood) with 'Logistic regression by hand'; the coefficients: theory parts 1 to 4, 6 and 7, the list of part 8, and the model answers of interview questions 1, 3, 4 and 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 074 | [What the weights mean](phase-07-linear-models/074-what-the-weights-mean.md) | Lab | 7/10 | 9/10 | 2027-03-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 074 · What the weights mean | Late-delivery model (scratch LogisticRegression, distance, weight, promised days) read as odds ratios, 77,867 training orders | per 100 km × 1.0882 (95% range 1.0830–1.0935), per kg × 1.0178, per week of promise × 0.6798; check 200–400 vs 1,000–1,200 km: real 1.21 raw, 2.18 at the same promise, model 1.93 | a week longer promise: real late share 3.47%, the weight says 5.27% (from 7.53%); bands: × 1.63 per 100 km in the first 300 km, × 1.07 after | `uv run python labs/074-what-the-weights-mean/read_the_weights.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 074: what the weights mean"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Logistic regression by hand', theory part 6: on the boundary the score is 0, so each extra promised day (−0.053926 in the score) must be made up by more km (+0.000836 each): 0.053926 ÷ 0.000836 = 64.5 km. A generous promise needs a longer trip before an order becomes risky. This page reads the same two weights as a trade: one promised day is worth 64.5 km of distance.
*Why not the others:* A: 0.054 is the weight of a day, not a distance. B: 1.75 is the bias. C: 15 is the number of promised days in the example.

**2. B.** Taught in 'Logistic regression by hand', theory part 3: for an order on time the loss is −ln(1 − p) = −ln(0.2) = 1.609: minus the log of the probability given to what really happened, "on time", which was 0.2. This page shows that the average of these losses is −ln(likelihood) ÷ n.
*Why not the others:* A: 0.223 = −ln(0.8) would be the loss if the order had been late. C: 2.303 = −ln(0.1), the loss of a late order given 0.1. D: 4.605 = −ln(0.01).

**3. B.** Taught in 'Logistic regression by hand', theory part 4: the slope along the bias is the average of (p − y), and at the start every p is 0.5, so 0.5 − 0.0753 = 0.42472. At the bottom of the walk the same slope is 0, which is why this page finds the average probability equal to the late share, 7.53%.
*Why not the others:* A: the weight of the distance comes out of the walk; this is a slope at the start. C: ln(2) = 0.6931 is the loss at the start, not a slope. D: the learning rate does not enter the gradient.

**4. C.** Taught in 'Logistic regression by hand', theory part 6 and its common mistakes: with 7.5% late orders, almost no order reaches a probability of 0.5, yet the probabilities still put the late orders near the top of the list. Choose the threshold for the job (Leo's list used 0.1671). This page reads the same probabilities as odds.
*Why not the others:* A: the model's ranking works; only the threshold is wrong for the job. B: a higher threshold would call even fewer orders late. D: the sigmoid reaches any probability between 0 and 1; three orders were above 0.5.

**5. A.** Taught in 'Linear regression in one formula', theory part 1: a weight is how much the prediction changes for one more unit of its input, with the other inputs unchanged: 0.00666 days per km, so 100 km add 0.67 days. This page reads the weights of logistic regression the same way, but the change is in log-odds.
*Why not the others:* B: the weights are in different units (per km, per kg); their sizes cannot be compared directly, as this page shows. C: a parcel of 0 km and 0 kg gets the bias, 9.08 days. D: that line predicts days, not a share of late parcels.

**6. A.** Taught in 'What a straight line assumes', theory part 2: 2 ÷ (√400 × 5) = 2 ÷ (20 × 5) = 2 ÷ 100 = 0.02. More rows and a wider spread of the input pin the weight down better. This page computes standard errors for logistic regression from the curvature of the log loss, a cousin of this formula.
*Why not the others:* B: 0.1 forgets the √n. C: 0.4 divides by sd(x) only. D: 2.5 = σ × sd(x) ÷ 4 turns the formula upside down: a wider spread of the input pins the weight down better, so the spread must divide.

**7. C.** Taught in 'What a straight line assumes', theory part 7: the variance of a weight is VIF times what it would be with unrelated inputs, so the standard error is √VIF times larger: √1.40 = 1.18. Rules of thumb raise the alarm above 5 or 10. This page still finds that the distance and the promise, correlated 0.53, change each other's weights a lot when one is left out: a low VIF does not protect against leaving out a confounder.
*Why not the others:* A: the VIF says nothing about the share of wrong predictions. B: a VIF of 1.4 needs no action. D: the VIF inflates the wobble of the weight, not the weight itself.

**8. D.** Taught in 'Losses: how a model is punished', theory part 9: log loss punishes a model for being confidently wrong; a late parcel given 0.1 costs 2.303 and a probability near 0 costs without limit, while the squared error of a probability is at most 1 per row. This page adds the deeper reason: minimizing log loss is maximum likelihood.
*Why not the others:* A: the MAE is for a typical number, not for probabilities. B: the squared error predicts an average for numbers, and is a poor teacher through a sigmoid. C: the quantile loss is for a value that nine cases in ten stay below.

**9. C.** Taught in 'The first model, end to end', theory part 2: "The delivery fee was left out on purpose: it grows with the distance, so it would partly say the same thing twice." This page adds it on purpose and watches the weights trade off: mostly with the weight of the parcel (correlation 0.65), less with the distance (0.31).
*Why not the others:* A: the fee is shown at checkout, so it is known at the purchase. B: no order on this page lacked a fee. D: a fee is a number like any other input.

**10. D.** Taught in 'Why did the number drop?', model answer of interview question 4: for a ratio metric, split the change into a mix part (the segments' shares changed) and a rate part (the segments' rates changed). It is the same trap as the raw distance bands of this page: the far band differs in its mix of promises, so its raw late share mixes two things.
*Why not the others:* A: data problems and noise are causes that page separates, not the parts of a ratio. B and C: weekdays and hours are segments to drill into, not the two parts of the split.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** odds = p ÷ (1 − p) = 0.2 ÷ 0.8 = 0.25: one late order for every four on time, "1 to 4".
*Why not the others:* A: 0.02 is not a ratio of the two cases. B: 0.08 is about the odds of the training orders (0.0814). C: 0.20 is the probability itself.

**2. B.** The weight is a change in log-odds per km; 100 km change the log-odds by 0.0846, and the odds by e^0.0846 = 1.0882, for an order whose weight and promise stay the same.
*Why not the others:* A: 8.8% of the odds is 0.17 points at 2% and 2.11 points at 50%, never 8.8 points. C: the weight acts on the log-odds, not on the probability. D: the probability is not multiplied by a fixed number; part 2's table shows × 1.0863 at 2% and × 1.0423 at 50%.

**3. C.** The odds ratio is fixed, but the sigmoid is an S: steep near 0.5, flat near 0 and 1. So 1.0882 times the odds is +0.17 points at 2%, +0.61 at 7.53%, +1.39 at 20% and +2.11 at 50%.
*Why not the others:* A: there is one weight for every order. B: the numbers are exact; the points differ because the S is curved. D: the odds ratio holds at any probability.

**4. A.** A weight answers "what if only the distance changed?". The raw bands compare orders that also differ in promise (30.3 against 24.6 days), and longer promises protect. Holding the promise between 20 and 25 days, the real odds ratio is 2.18, close to the model's 1.93.
*Why not the others:* B: the model's reading passed the check once the condition was respected. C: 2,579 orders are enough for a share; the 470 far orders with the same promise are fewer, which is why 2.18 is close to, not equal to, 1.93. D: the weight hardly differs between the bands; the promise does.

**5. B.** A weight per unit depends on the unit (0.8455 per thousand km for the same model). Per spread, one typical difference between orders, the distance has the largest weight: odds × 1.65 for 592 km, against × 0.64 for 8.16 days and × 1.09 for 4.91 kg.
*Why not the others:* A: 0.055 per day is large because a day is a small unit for a promise. C: the size of a unit says nothing about importance. D: per spread, or per sensible change, they can be compared.

**6. C.** The fee and the weight move together, so the model can say "heavy" through either; with both in, the weight's share shrinks. The probabilities changed by 0.0012 on average: the model predicts the same, but its weight per kg now means "among parcels with the same fee".
*Why not the others:* A: the log loss went slightly down. B: no values were lost. D: the walk converged; the weights changed because the question changed.

**7. D.** The weight compares orders that got different promises, and the shop gives longer promises to orders it expects to be slow for reasons the model does not see: at 300–500 km, the orders with the longest promises really took 15.38 days against 12.05. So the weight mixes the protection of extra days with that hidden slowness, and understates what changing the promise of the same orders does. A weight is what the model uses, not the effect of a change; that needs an experiment, or an exact count like this one.
*Why not the others:* A: both use the same 77,867 orders and the same 7.53%. B: the weights equal scikit-learn's; training longer changes nothing. C: a week is 7 days, e^(7 × −0.0551) = 0.68; the model's 5.27% comes from it.

**8. A.** A standard error says how much the weight would wobble with another sample of orders from the same world: 95 of 100 ranges built this way would hold the true weight, if the orders are independent and the model has the right shape. 'What a straight line assumes' showed errors that follow each other in time, which make the true wobble larger, and the bands show the shape is not right for the distance.
*Why not the others:* B: "certainly" is too strong, and the assumptions are broken here. C: the range is about one weight, not about orders. D: a narrow range shows the model uses the distance consistently, not that distance causes anything.

**9. C.** The likelihood is the product of the probabilities given to what happened; −ln of a product is the sum of the −lns, and divided by 4 that is the log loss: −ln(0.0956) ÷ 4 = 0.5869. A smaller log loss means a larger likelihood, so the weights that minimize one maximize the other ('Likelihood and priors' tells the full story).
*Why not the others:* A: both measure how well the probabilities fit the answers. B: the link is a logarithm, not a multiplication. D: the average of the four probabilities is 0.592; the likelihood is their product.

**10. D.** The straight line forces one push per 100 km. The real effect is steep while a parcel leaves its own city (× 1.632 per 100 km) and flat after (× 1.070), and the line's × 1.088 is a compromise that is true nowhere. The bands also fit better (log loss 0.256282 against 0.259476).
*Why not the others:* A: 1.632 holds only for the first 300 km; it would be as wrong for the rest. B: ten bands of 7,787 orders each are not overfitting, and they fit better. C: the farthest band is still × 15.21 over the nearest one, about × 3.4 over the 325 km band (15.21 ÷ 4.49).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you interpret the coefficients of a logistic regression?

- **The model is linear in the log-odds:** log(p ÷ (1 − p)) = b + Σ wⱼ xⱼ. So wⱼ is the change in **log-odds** for a one-unit increase in xⱼ, **holding the other features fixed** (ceteris paribus).
- **Odds ratio:** e^(wⱼ Δx) multiplies the odds. Example from our late-delivery model: w = 0.000846 per km, so +100 km gives e^0.0846 = **1.088**: the odds of late rise 8.8% (95% CI 1.083 to 1.094), with weight and promise unchanged; a week more promise multiplies the odds by 0.68.
- **Not the probability:** the change in probability depends on the baseline: the same 1.088 is +0.17 points at p = 2% and +2.11 at 50% (the marginal effect is wⱼ p (1 − p)).
- **Intercept:** the log-odds at x = 0, often meaningless in raw units (0 km, 0 days); on standardized features it is the log-odds of the average example.
- **Units:** say per unit or per standard deviation; with standardized inputs, coefficients are per SD and turn back with w = w′ ÷ SD.
- **Caveats:** conditional on the other features in the model (add a correlated one and it changes), shrunk by regularization, an average over a possibly non-linear effect, and **associational, not causal**.

#### 2. What are odds and log-odds, and why does logistic regression work with them?

- **Odds** = p ÷ (1 − p), from 0 to infinity; **log-odds** = log of that, from −∞ to +∞. Example: p = 0.0753 (the shop's late share) → odds 0.0814 → log-odds −2.51.
- A linear score b + w · x can take any real value, so it can model the log-odds directly; the **sigmoid** is the inverse of the logit and maps the score back to a probability in (0, 1).
- Consequence: effects are **multiplicative on the odds** (e^w per unit) and additive on the log-odds, which is why coefficients are reported as odds ratios.

#### 3. Can you say that the feature with the largest coefficient is the most important one?

- **Not from raw coefficients:** they depend on units. Our promise had the largest raw weight (0.055 per day) and the distance the smallest (0.00085 per km); in thousands of km the distance weight is 0.85.
- **Standardize** (or compare odds ratios for meaningful changes): per SD the distance (0.50, odds × 1.65) beats the promise (−0.45) and the weight (0.087). Even then, per-SD importance depends on the spread in this dataset.
- **Correlated features share credit:** adding the delivery fee (corr 0.65 with weight) cut the weight's coefficient from 0.0176 to 0.0107 with no change in fit; with high **VIF**, single coefficients are unstable.
- **Regularization** shrinks coefficients (L1 can zero one of two correlated features arbitrarily), so magnitudes from a penalized model understate effects.
- For predictive importance, use **permutation importance** (shuffle one column of the test data and measure how much the score drops) or drop-column comparisons on held-out data, and say what "important" means.

#### 4. A coefficient is negative. Does that mean increasing the feature lowers the risk?

- It means the **model's prediction** goes down when the feature goes up with the others held fixed. Whether **intervening** on the feature changes the outcome is a causal question.
- **Confounding:** our shop gives longer promises to far orders and to orders it expects to be slow. Alone, the promise looked almost neutral (odds × 0.93 per week); with distance, × 0.68. And neither is the effect of changing promises: counting with the real delivery dates, a week longer for everyone cuts the late share from 7.53% to 3.47%, while the model predicts 5.27%, because long promises went to orders that really took longer (15.4 vs 12.1 days at 300–500 km).
- **Signs can flip** when a confounder is added or removed (**Simpson's paradox**, the extreme case: a trend that reverses when the data are split into groups).
- **How to find out:** a randomized **experiment** (A/B test), or a causal analysis that adjusts for every confounder you can argue for (and admits the ones you cannot measure). The model "uses" the feature; that is not "it causes".

#### 5. Why is log loss the right loss for logistic regression?

- Model each label as a coin with probability pᵢ = σ(w · xᵢ) (a **Bernoulli** variable). The **likelihood** of the data is Π pᵢ^yᵢ (1 − pᵢ)^(1 − yᵢ), the probability of exactly the observed labels.
- **Negative log-likelihood ÷ n = log loss.** So minimizing log loss is **maximum likelihood estimation**. Example: four points with probabilities 0.7961, 0.3884, 0.3884, 0.7961 for what happened: likelihood 0.0956, −ln(0.0956) ÷ 4 = 0.5869 = the log loss; weights at zero give 0.0625 and 0.6931.
- Bonuses: convex in w, gradient Xᵀ(p − y) ÷ n, a **proper scoring rule** (honest probabilities minimize it), and with an intercept the fitted probabilities average to the base rate (0.0753 on our shop). With a prior on the weights it becomes MAP, which is L2 regularization ('Likelihood and priors').

#### 6. How sure are you of a coefficient?

- **Standard errors from the Hessian:** at the MLE, Cov(ŵ) ≈ (Xᵀ W X)⁻¹ with W = diag(p(1 − p)) (the inverse of the **Fisher information**, the expected curvature of the log-likelihood); SE = √diag. **Wald** 95% CI (confidence interval built from the SE): ŵ ± 1.96 SE, exponentiated for odds ratios. Ours: per 100 km 1.0882 (1.0830 to 1.0935).
- **Check without formulas:** the **bootstrap**, refit on resampled rows; 100 refits gave an SE within ~12% of the Hessian's (2.73e-5 vs 2.45e-5 per km).
- **Assumptions:** independent rows and a correctly specified model. Time-correlated errors (as in our orders) or a curved effect make the real uncertainty larger: use a **block bootstrap** by time (resample whole weeks or months, not single rows), **robust (sandwich) standard errors** (a formula that does not trust the model's own curvature), or validate on a later period.
- statsmodels prints these; scikit-learn does not (and its default L2 penalty biases the coefficients towards 0).

<!-- nav:start -->
**Previous:** [073 · Logistic regression by hand](073-logistic-regression-by-hand.md) · **Next:** [075 · Regularization: L1 and L2](075-regularization-l1-and-l2.md) · [Phase 07: Lines and curves: linear models by hand](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your pipeline runs by itself every night.* (Run it every night: cron, in 18 iterations)
<!-- nav:end -->
