# 099 · Is 70% really 70%? Calibration

`ML` · `Scratch` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** check whether the late-delivery model's probabilities keep their promise. Take the orders it gave about the same chance and count how many were really late, bin by bin, as a table and a text picture (the reliability diagram); turn the gaps into one number (the expected calibration error) and score the probabilities with the Brier score and the log loss. Find the model calibrated on its own training orders (ECE 0.0029), too low in the stormy spring and 2.5 times too high in the calm summer exam, where a constant guess beats it. Make a model that is too sure of itself on purpose (of 21 orders it gave 60% to 80%, 5 were late), repair both in two ways on a calibration set (Platt scaling and isotonic regression, written by hand and checked against scikit-learn), watch the repair work on fresh orders from the same months and fail on the summer, redo the cheapest threshold of 'The threshold is a business decision', and see why a click model that is 20% too sure overpays by 20%.

**You will learn:** what calibration is, and why the title's question must be asked in general form for a model whose probabilities crowd between 0.03 and 0.2; the reliability diagram as a printed table and a text plot, with bins of equal width and bins with equal counts, and why the counts matter; the expected calibration error (ECE), read out loud and worked, the maximum calibration error (MCE), and how both depend on the bins; the Brier score, worked, and its three parts, reliability, resolution and uncertainty; the log loss again, as a score that sees calibration; why calibration breaks when the world changes (prior shift); how overconfidence happens and how to see it; Platt scaling, a logistic regression on the log-odds with two numbers, fitted by gradient descent; isotonic regression and the pool-adjacent-violators algorithm, merge by merge; why the repair is learned on a calibration set and never on the training set; why the ROC-AUC does not move under Platt and barely moves under isotonic; what calibration does to the break-even formula; why advertising, fraud and credit price with probabilities; scikit-learn 1.10's `CalibratedClassifierCV`, `FrozenEstimator`, `IsotonicRegression`, `calibration_curve` and `brier_score_loss`; and the answer to "what is calibration, and how do you fix a model that is badly calibrated?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Probability, exam:** the late-delivery model gives every order a probability of being late (a number from 0 to 1); the exam (test set) is the 18,603 orders bought from June to August 2018 that the model never saw while learning, 672 of them late ('The first model, end to end').
- **Sigmoid, score, log loss:** logistic regression adds up its inputs into a score z and squeezes it into a probability with the sigmoid, p = 1 ÷ (1 + e^(−z)); the **log loss** is the average of −ln(probability given to what really happened) ('Logistic regression by hand').
- **Validation set, break-even:** orders kept out of training on which choices are made; here the months March to May 2018, scored by a copy of the model trained on the orders before March. A call pays for itself above the break-even probability 0.0769, if the probabilities can be trusted ('The threshold is a business decision').
- **ROC-AUC:** the chance that a random late order gets a higher probability than a random on-time one; the model scores 0.7343 on the exam, and halving every probability leaves it unchanged ('ROC-AUC by hand').
- **Gradient descent:** walking downhill on a loss in small steps against its slope ('Gradient descent by hand').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models and scores.

> **From Ravi, head of ads:** Next quarter our ad system starts bidding for ad space with a click model: the bid is what a click is worth to us times the model's chance that the person clicks. If the model says 3% when the truth is 2%, every bid is half again too high, and nobody would notice from its accuracy. Before it spends real money, teach me how to check that a "70%" from a model really means 7 in 10, on a model whose answers we already know, the late-delivery one, and how to repair one that is off.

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

All 10 questions come back to what earlier iterations taught. Three come from 'The threshold is a business decision' (the formula that trusts the probabilities); one each from 'Precision and recall' (where the exam's probabilities lie) and 'ROC-AUC by hand' (what the AUC cannot see); one each from 'Logistic regression by hand' (the shape of the log loss), 'What the weights mean' (log-odds, the scale Platt scaling works on) and 'Likelihood and priors' (pulling a small count towards a belief). Two come from further back: the standard error of a share in 'Is the difference real?' and the best constant under the squared error in 'Losses: how a model is punished'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 099` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; the **exam** is the 18,603 orders the late-delivery model never saw while learning, 672 of them late; the **validation months** are March to May 2018, kept out of training to make choices on; the **break-even** is the probability above which a call pays for itself, 5 ÷ (5 + 60) = 0.0769 with the prices agreed with Sam and Leo.

**1.** *(review: 'The threshold is a business decision')* In the validation months the model's probabilities averaged 7.06% while 10.11% of the orders were really late. Where did the cheapest threshold land, compared with the formula's 0.0769?

- A. Exactly on 0.0769, because the formula is exact
- B. Above it, at 0.1267, because the probabilities were too high
- C. Nowhere: the validation months had no cheapest threshold
- D. Below it, at 0.0593: the probabilities were too low, so orders given less than 0.0769 were still worth a call

**Your answer:**

**2.** *(review: 'The threshold is a business decision')* With the prices caught R$ 20, false alarm R$ 5, missed R$ 80 and ignored R$ 0, should Leo's team call an order whose probability of being late is 0.04 (if that probability is true)?

- A. Call: calling costs 3.20 and not calling 5.60
- B. Call: every order with a probability above 0 might be late
- C. It depends only on the limit of 930 calls
- D. Do not call: calling costs 0.04 × 20 + 0.96 × 5 = 5.60, not calling 0.04 × 80 = 3.20

**Your answer:**

**3.** *(review: 'The threshold is a business decision')* On which orders did the formula's line (0.0769) and the cheapest line found by trying every probability (0.0740) almost agree, and why there?

- A. On the exam, because it is the largest set
- B. On the model's own training orders, where its probabilities averaged 7.53%, exactly the share of late orders
- C. On the validation months, because they were chosen for it
- D. On no set: the two never agree

**Your answer:**

**4.** *(review: 'Precision and recall')* The exam's probabilities run from 0.9911 down, with a median of 0.0842. What does the median say?

- A. The average probability is 0.0842
- B. Half of the 18,603 exam orders got a probability below 0.0842, and half above it
- C. 8.42% of the exam orders were late
- D. 0.0842 is the threshold with the best F1

**Your answer:**

**5.** *(review: 'ROC-AUC by hand')* Which change of the exam's probabilities can move the ROC-AUC away from 0.7343?

- A. Adding a small random number to every probability, so that some neighbours swap places
- B. Halving every probability
- C. Raising every probability to the 10th power
- D. Replacing every probability by its score ln(p ÷ (1 − p))

**Your answer:**

**6.** *(review: 'Likelihood and priors')* A seller has sold one order, on time. With the belief Beta(1.35, 18.65) (the shop's 6.77% late, worth 20 orders of evidence), the posterior mean is (late + 1.35) ÷ (orders + 20). What is it?

- A. 0
- B. 0.048
- C. 0.064
- D. 0.068

**Your answer:**

**7.** *(review: 'Logistic regression by hand')* Gradient descent on the log loss of a logistic regression reaches the same weights from any starting point (when it converges). Why?

- A. The log loss of a logistic regression is convex: one valley and no false bottoms
- B. The learning rate is always small enough
- C. The sigmoid is symmetric around 0.5
- D. The weights always start at 0

**Your answer:**

**8.** *(review: 'What the weights mean')* The late-delivery model's training orders were late 7.53% of the time. What are the log-odds of that chance, ln(p ÷ (1 − p))?

- A. −2.586
- B. −2.508
- C. 0.0814
- D. 2.508

**Your answer:**

**9.** *(review: 'Is the difference real?')* A small group of 21 orders holds 5 late ones, a share of 0.238. How far can such a share wander by luck? What is its standard error, √(p(1 − p) ÷ n)?

- A. 0.0086
- B. 0.0113
- C. 0.0476
- D. 0.0929

**Your answer:**

**10.** *(review: 'Losses: how a model is punished')* Four orders have the labels 1, 0, 0, 0 (1 = late). One number c must be predicted for all four. Which c makes the mean squared error, the average of (c − label)², smallest?

- A. 0
- B. 0.125
- C. 0.25
- D. 0.5

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A promise you can check, the reliability diagram, one number for the gaps, the Brier score, three periods, a model that is too sure, two repairs, the calibration set, the threshold again and the money. Every new word is explained the first time it appears. Every number about the shop comes from [`calibration.py`](../../labs/099-is-70-really-70-calibration/calibration.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/099-is-70-really-70-calibration/results.md).

**The model of this phase**, as in 'Precision and recall': the first late-delivery model, trained exactly as [`train.py`](../../src/orbit/models/delivery/train.py) trains it (holes filled with the training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression with its default settings) on the **77,867 orders** bought before 1 June 2018. It gives a probability of "late" to each of the **18,603 exam orders**: **672 late, 17,931 on time**. As in 'The threshold is a business decision', the **validation months** (March to May 2018, 20,550 orders) are scored by a copy of the same pipeline trained only on the 57,317 orders bought before March.

### 1. A promise you can check

A weather forecaster says "70% chance of rain". On one day you cannot tell whether that was right: it rains or it does not. But take **all** the days on which she said 70%: if it rained on about 7 of every 10, her 70% keeps its promise. A model whose probabilities keep this promise for every value is **calibrated**: of all the cases it gives about p, a share of about p turns out positive. Calibration is a property of the **numbers**, not of the order: 'ROC-AUC by hand' halved every probability and the AUC did not move, while the numbers became wrong.

Ravi's ticket asks the title's question: of the orders the model gave a 70% chance of being late, were seven in ten late? On our model the question has almost no orders to ask about (lab part 1):

| Orders | Probability 0.5 or more | From 0.6 to 0.8 | 90% of the orders below | 99% below |
|---|---|---|---|---|
| training, the model's own 77,867 | 6 | 3 (none late) | 0.1082 | 0.2225 |
| validation, March to May | 2 | 1 (late) | 0.0974 | 0.1851 |
| exam, June to August | 3 | 1 (late) | 0.1351 | 0.2598 |

The late-delivery model gives few high probabilities: late orders are rare (3.61% on the exam), and its three inputs never make it very sure. So we ask the question in its **general form**: for every probability p the model gives, of the orders given about p, was a share p late? For this model that means "is 10% really 10%?", and the bins must fit its range (part 2). Part 6 builds a model that does give 70%, and asks the question literally.

### 2. The reliability diagram: bins, counts and a picture

To check the promise, group orders with similar probabilities. Cut the line from 0 to 1 into **bins** (slices, such as 0.1 to 0.2), put every order into the bin of its probability, and for each bin compute two numbers: the **mean probability** (what the model promised on average) and the **share late** (what happened). The list of bins with their counts and these two numbers is the **reliability diagram**, also called the calibration curve. On a picture, the mean probability goes along and the share late goes up; a calibrated model sits on the diagonal, where the two are equal. Above the diagonal the model was too low (more late orders than promised), below it too high.

There are two usual ways to cut the bins, and the counts decide which one tells you anything. **Bins of equal width** (scikit-learn's `strategy="uniform"`): 0 to 0.1, 0.1 to 0.2, and so on. On the exam (lab part 2a):

| Bin | Orders | Late | Mean probability | Share late | Gap |
|---|---|---|---|---|---|
| 0 to 0.1 | 12,324 | 203 | 0.0662 | 0.0165 | 0.0497 |
| 0.1 to 0.2 | 5,727 | 420 | 0.1242 | 0.0733 | 0.0509 |
| 0.2 to 0.3 | 477 | 33 | 0.2386 | 0.0692 | 0.1694 |
| 0.3 to 0.4 | 71 | 14 | 0.3293 | 0.1972 | 0.1321 |
| 0.4 to 0.5 | 1 | 0 | 0.4042 | 0 | 0.4042 |
| 0.5 to 0.6 | 1 | 0 | 0.5882 | 0 | 0.5882 |
| 0.6 to 0.7 | 1 | 1 | 0.6368 | 1 | 0.3632 |
| 0.7 to 0.9 | 0 | | | | |
| 0.9 to 1 | 1 | 1 | 0.9911 | 1 | 0.0089 |

97% of the orders fall into the first two bins, and six bins hold one order or none: a gap of 0.5882 measured on **one** order says nothing. **Bins of equal count** (`strategy="quantile"`): the edges are put where each bin gets the same number of orders, here the tenths (deciles) of the exam's probabilities (lab part 2b):

| Bin (probabilities) | Orders | Late | Mean probability | Share late | Gap |
|---|---|---|---|---|---|
| 0.0062 to 0.0415 | 1,861 | 8 | 0.0309 | 0.0043 | 0.0266 |
| 0.0415 to 0.0545 | 1,860 | 14 | 0.0481 | 0.0075 | 0.0406 |
| 0.0545 to 0.0651 | 1,860 | 20 | 0.0601 | 0.0108 | 0.0493 |
| 0.0651 to 0.0750 | 1,860 | 34 | 0.0701 | 0.0183 | 0.0519 |
| 0.0750 to 0.0842 | 1,861 | 30 | 0.0796 | 0.0161 | 0.0635 |
| 0.0842 to 0.0940 | 1,860 | 46 | 0.0891 | 0.0247 | 0.0644 |
| 0.0940 to 0.1038 | 1,860 | 87 | 0.0987 | 0.0468 | 0.0519 |
| 0.1038 to 0.1156 | 1,860 | 116 | 0.1095 | 0.0624 | 0.0471 |
| 0.1156 to 0.1351 | 1,860 | 174 | 0.1236 | 0.0935 | 0.0301 |
| 0.1351 to 0.9911 | 1,861 | 143 | 0.1863 | 0.0768 | 0.1095 |

Now every bin has about 1,860 orders, and the answer to "is 10% really 10%?" is clear: the orders given about 9.9% were late 4.7% of the time. The same table as a text picture, `o` where the model promised and `#` where the truth was (axis from 0 to 0.2):

```
p ~ 0.031 | #      o                                          |
p ~ 0.048 |  #         o                                      |
p ~ 0.060 |   #           o                                   |
p ~ 0.070 |     #            o                                |
p ~ 0.080 |    #               o                              |
p ~ 0.089 |      #               o                            |
p ~ 0.099 |            #            o                         |
p ~ 0.109 |                #          o                       |
p ~ 0.124 |                       #       o                   |
p ~ 0.186 |                   #                           o   |
```

In every bin the truth is to the left of the promise: on the summer exam the model is **too high everywhere**. The same picture on the model's own training orders puts the two marks on top of each other (`@`) or side by side in every bin: there it keeps its promise. Part 5 explains the difference.

Our `reliability_table()` and `calibration_curve()` in [`src/scratch/metrics/calibration.py`](../../src/scratch/metrics/calibration.py) give the same two columns as scikit-learn's `sklearn.calibration.calibration_curve`, including its rule for a probability that falls exactly on an edge (it goes into the lower bin). Two habits: always print the **counts** next to the gaps, and choose bins that fit the model's range (equal counts, or your own edges; our function takes `edges=`). In scikit-learn 1.10, `calibration_curve` warns that its defaults (`n_bins=5`, `strategy="uniform"`) will change in version 1.12 (to `"cube_root"` bins and `"quantile"`): pass both settings yourself.

### 3. One number for the gaps: ECE and MCE

The table is the honest picture; a report often wants one number. The **expected calibration error (ECE)** is the average gap, each bin weighted by its share of the orders:

> ECE = Σ over the bins of (n_b ÷ n) × |share late_b − mean probability_b|

Read it as "the ECE is the sum, over the bins, of the bin's share of all the orders times the size of its gap between the share late and the mean probability". Σ means "add up", n_b is the number of orders in bin b, n the number of all orders, and the bars |…| mean "the size, without the sign". 0 means calibrated in every bin.

**Worked on ten made-up forecasts of rain** (lab part 0), five bins of width 0.2, two days in each: the gaps are 0.1, 0.2, 0.4, 0.3 and 0.1, every bin weighs 2 ÷ 10 = 0.2, so ECE = 0.2 × (0.1 + 0.2 + 0.4 + 0.3 + 0.1) = 0.2 × 1.1 = **0.22**.

**Worked on the exam**, with the ten bins of equal count above: every bin weighs about 1,860 ÷ 18,603 = 0.1, so ECE ≈ 0.1 × (0.0266 + 0.0406 + 0.0493 + 0.0519 + 0.0635 + 0.0644 + 0.0519 + 0.0471 + 0.0301 + 0.1095) = 0.1 × 0.5349 = **0.0535**: on average, the model's promise is 5.35 percentage points away from what happened.

The **maximum calibration error (MCE)** is the largest gap of one bin: 0.1095 on the exam (the riskiest tenth), 0.4 for the ten forecasts. It matters when one bad bin is dangerous, and it is noisy when a bin holds few cases.

**The ECE depends on the bins.** Lab part 2f, equal width / equal count:

| Orders | 5 bins | 10 bins | 20 bins | 50 bins | 100 bins |
|---|---|---|---|---|---|
| training | 0.0003 / 0.0021 | 0.0006 / 0.0029 | 0.0023 / 0.0051 | 0.0044 / 0.0062 | 0.0047 / 0.0088 |
| validation | 0.0305 / 0.0317 | 0.0306 / 0.0352 | 0.0307 / 0.0357 | 0.0336 / 0.0365 | 0.0336 / 0.0374 |
| exam | 0.0535 / 0.0535 | 0.0535 / 0.0535 | 0.0535 / 0.0535 | 0.0535 / 0.0543 | 0.0538 / 0.0544 |

Two lessons. On the training orders, which are calibrated, the ECE grows from 0.0021 to 0.0088 with more bins: small bins have noisy shares (the standard error of 'Is the difference real?', √(p(1 − p) ÷ n), grows as n shrinks), and the bars |…| turn noise in either direction into a positive gap. So **the ECE of a perfect model is not 0 on real data**, and an ECE means nothing without its bins. On the exam the ECE is 0.0535 almost whatever the bins: every bin errs in the same direction (too high), and then the weighted gaps add up to the gap of the averages, 0.0896 − 0.0361 = 0.0535. A model that is off by the same direction everywhere has a simple problem; a model whose gaps change sign (validation: too low in most bins, too high in the second and third) has a shape problem.

A note on names: for a model with many classes, Guo and others (2017) compute the ECE on the probability of the class the model picked (its "confidence"); for a yes/no model the usual choice, used here, is the probability of the positive class.

### 4. The Brier score, and log loss again

The ECE needs bins. Two scores need none, and judge every order on its own. The **Brier score** (Glenn Brier, a weather scientist, 1950) is the mean squared distance between the probability and what happened:

> Brier = (1 ÷ n) × Σ (pᵢ − yᵢ)²

Read it as "the Brier score is the average, over the orders, of the probability minus the label, squared". pᵢ is the probability of order i, yᵢ its label (1 = late, 0 = on time). **Worked:** an exam order given the median probability 0.0842 costs (0.0842 − 1)² = 0.8387 if it was late, and (0.0842 − 0)² = 0.0071 if it was on time. Averaged over the 18,603 exam orders: **0.03729**. 0 is perfect; always saying 0.5 scores 0.25. It is the mean squared error of 'Losses: how a model is punished', with the label as the truth: and as there, the best **constant** is the mean, here the share of late orders.

That gives a sharp test (lab part 2e). Always saying the exam's own share, 0.0361, scores **0.03482**, but nobody knows that share in advance. Always saying the **training** share, 0.0753, which was known, scores **0.03635**. Both beat the model's 0.03729. The model ranks well (AUC 0.7343), yet as **probabilities** its numbers are worse than one constant: on the summer orders it is so far off that its ranking cannot make up for it.

**Three parts.** Allan Murphy (1973) split the Brier score on bins into three parts:

> Brier = reliability − resolution + uncertainty

- **Reliability** = Σ (n_b ÷ n) × (mean probability_b − share late_b)²: the squared gaps of the reliability diagram, weighted by the counts. Smaller is better; 0 for a calibrated model. (The name is old: "reliability" here means calibration.)
- **Resolution** = Σ (n_b ÷ n) × (share late_b − overall share)²: how different the bins are from each other. Larger is better; a model that says the same number to everybody has none.
- **Uncertainty** = overall share × (1 − overall share): how hard the question is, whatever the model. For the exam: 0.0361 × 0.9639 = 0.03482, the Brier score of the hindsight constant.

On the exam (lab part 2d, ten bins of equal count): 0.03729 = 0.00335 − 0.00091 + 0.03482, plus 0.00004 that the bins cannot see (orders in one bin do not all have the same probability). The bad calibration (0.00335) costs more than the model's ability to tell orders apart earns (0.00091): that is why the constant wins. On the training orders the reliability is 0.00001: almost nothing lost to calibration.

**Log loss sees calibration too.** The log loss of 'Logistic regression by hand' punishes "sure and wrong" much harder than the Brier score: a late order given 0.01 costs −ln(0.01) = 4.6 in log loss, but only 0.98 in Brier. Both are **proper scoring rules**: on average they are best when the model says the true probability, so a model cannot win by exaggerating or hedging. The ECE is not a proper score (a model that says the overall share to everybody has an ECE of 0 and is useless), so report it next to the Brier score or the log loss, never alone.

### 5. Three periods: calibration can break when the world changes

The scores of the three sets (lab part 2c; ECE and MCE on ten bins of equal count):

| Orders | Mean probability | Share late | ECE | MCE | Brier | Log loss | ROC-AUC |
|---|---|---|---|---|---|---|---|
| training, the model's own | 0.0753 | 0.0753 | **0.0029** | 0.0083 | 0.06841 | 0.2595 | 0.6234 |
| validation, March to May (the copy) | 0.0706 | 0.1011 | **0.0352** | 0.0973 | 0.08943 | 0.3199 | 0.6604 |
| exam, June to August | 0.0896 | 0.0361 | **0.0535** | 0.1095 | 0.03729 | 0.1689 | 0.7343 |

- **On its training orders the model is calibrated.** Logistic regression trained by the log loss is calibrated on average on the data it learned from: 'Likelihood and priors' saw its probabilities average exactly the late share, 7.53%. Bin by bin it is close too (ECE 0.0029).
- **In the spring it is too low.** One order in ten was late, and the copy promised 7%.
- **In the summer it is too high**, about 2.5 times.

Month by month (lab part 1), the share of late orders jumps while the mean probability moves little:

| Month | Orders | Late | Mean probability |
|---|---|---|---|
| March 2018 (copy) | 7,003 | 0.1896 | 0.0736 |
| April 2018 (copy) | 6,798 | 0.0450 | 0.0681 |
| May 2018 (copy) | 6,749 | 0.0656 | 0.0701 |
| June 2018 | 6,096 | 0.0116 | 0.0634 |
| July 2018 | 6,156 | 0.0338 | 0.0964 |
| August 2018 | 6,351 | 0.0619 | 0.1083 |

The model's three inputs (distance, weight, promised days) know nothing about storms or strikes, so the share of late orders in a month is outside its view. When the share of positives changes between the period a model learned from and the period it is used in, the model's probabilities are off even if it ranks as well as before. This is **prior shift** ('The threshold is a business decision' named it: the prior is the belief before the data, here the share of late orders). 'Rare classes' teaches how to adjust a model for it. The lesson here: **calibration is measured on a period, and can break when the world changes.** Check it on fresh months with known answers, every month, as part of watching a model in production (monitoring).

### 6. A model that is too sure of itself

A model is **overconfident** (too sure of itself) when its high probabilities are too high and its low ones too low: its numbers are spread out further than the truth allows. On the reliability diagram it draws a line flatter than the diagonal. Some models do it by habit: Alexandru Niculescu-Mizil and Rich Caruana (2005) found that naive Bayes (a simple model that multiplies one probability per input, as if the inputs had nothing to do with each other) pushes probabilities towards 0 and 1, while boosted trees (many small decision trees added up, a later phase) and support vector machines (a model that draws the widest possible gap between the two classes) push them towards the middle (underconfident); Chuan Guo and others (2017) found modern neural networks (models of many layers, a later phase) overconfident. A logistic regression trained on plenty of data is usually close, as part 5 saw on the training orders.

We make an overconfident model **on purpose**, in the most common way: too many inputs, too few rows, no penalty (lab part 3). It is the same pipeline with the three real inputs plus **60 columns of random noise** (numbers that mean nothing, seed 1), learned from only **1,000 orders** bought before March (seed 0), with scikit-learn's `LogisticRegression(alpha=0)`: no penalty on large weights ('Regularization: L1 and L2'). With 63 weights for 1,000 rows, the model finds patterns in the noise and believes them; on new orders, the noise columns hold new random numbers, and their weights push each score up or down at random: the probabilities spread out far beyond what the real inputs support.

Now the title's question has orders to ask about:

| Orders | 0.6 to 0.8 | Of them late | Probability 0.5 or more | Their mean probability | Of them late |
|---|---|---|---|---|---|
| its own 1,000 training orders | 0 | | 1 | 0.537 | 0 |
| validation, March to May | **21** | **5** | 63 | 0.586 | 13 (0.206) |
| exam, June to August | 32 | 3 | 105 | 0.582 | 11 (0.105) |

Of the 21 validation orders it gave 60% to 80%, **5 were late**: about 2 in 10, not 7. Its reliability table on the validation months, with ten bins of equal width (this model does fill the range):

| Bin | Orders | Late | Mean probability | Share late | Gap |
|---|---|---|---|---|---|
| 0 to 0.1 | 15,259 | 1,365 | 0.0431 | 0.0895 | 0.0463 |
| 0.1 to 0.2 | 3,637 | 446 | 0.1385 | 0.1226 | 0.0159 |
| 0.2 to 0.3 | 1,111 | 176 | 0.2408 | 0.1584 | 0.0824 |
| 0.3 to 0.4 | 349 | 53 | 0.3430 | 0.1519 | 0.1912 |
| 0.4 to 0.5 | 131 | 24 | 0.4402 | 0.1832 | 0.2570 |
| 0.5 to 0.6 | 40 | 8 | 0.5393 | 0.2000 | 0.3393 |
| 0.6 to 0.7 | 19 | 5 | 0.6442 | 0.2632 | 0.3811 |
| 0.7 to 0.8 | 2 | 0 | 0.7150 | 0 | 0.7150 |
| 0.8 to 0.9 | 2 | 0 | 0.8232 | 0 | 0.8232 |

The signature of overconfidence: at the bottom the truth is **above** the promise (0.0895 against 0.0431), at the top far **below** it. The share late hardly climbs (from 9% to 26%) while the promise climbs from 4% to 64%. On its own 1,000 training orders the same model looked fine (ECE 0.0143, ROC-AUC 0.7375); on the validation months its ECE is 0.0471 and its ROC-AUC 0.5834. Overconfidence from overfitting only shows on orders the model has not seen, which is why calibration is always measured on held-out data ('Overfitting, bias and variance' comes back to the gap between the two).

Calibration can also be broken by what you do to the training data: weighting the rare class up or resampling it (copying rare examples or dropping common ones) makes the model see a different share of positives than the real one, and its probabilities move with it. 'Rare classes' measures it.

### 7. The first repair: Platt scaling

A badly calibrated model can often be repaired **after** training, without touching it: learn a small function from its probability to a calibrated one. John Platt (1999) used a logistic regression with one input. Its input is the model's own **log-odds** (logit), the score behind a probability:

> logit(p) = ln(p ÷ (1 − p))

Read it as "the logit of p is the natural log of p divided by one minus p". It undoes the sigmoid: logit(0.5) = 0, logit(0.881) = 2, logit(0.0769) = ln(0.0769 ÷ 0.9231) = **−2.485**. **Platt scaling** then gives the new probability

> q = sigmoid(a × logit(p) + b)

Read it as "the new probability q is the sigmoid of a times the logit of p, plus b". Two numbers, learned on a calibration set (part 9):

- **a, the slope.** Below 1 it pulls the log-odds towards 0, so every probability towards the middle: the cure for a model that is too sure. Above 1 it pushes them apart (a model that is too shy). a = 1 keeps them.
- **b, the shift.** It moves every log-odds, so every probability, up or down: the cure for a model that is too high or too low on average.

a = 1 and b = 0 leave every probability as it is. **Worked** (lab part 4). For the model that is too sure, Platt found **a = 0.2838, b = −1.4305**: a much smaller than 1. An order it gave 0.65: logit(0.65) = 0.6190, then 0.2838 × 0.6190 − 1.4305 = −1.2548, and sigmoid(−1.2548) = **0.222**: close to the 2 in 10 those orders really were. For the model of the phase (the copy before March), on the stormy spring: **a = 1.3937, b = 1.3602**. An order given 0.0769: 1.3937 × (−2.4852) + 1.3602 = −2.1034, sigmoid(−2.1034) = **0.109**: the spring said "higher than you think".

**How a and b are found.** This is a logistic regression with one input, so the log loss and the gradient descent of 'Logistic regression by hand' do it: our `PlattScaling` standardizes the one input, walks downhill with `gradient_descent()` (72 steps for the copy, 61 for the overconfident model) and turns the two numbers back into the original units. Platt added one detail that scikit-learn keeps: the labels are softened a little, a late order counts as (n_late + 1) ÷ (n_late + 2) instead of 1 and an on-time order as 1 ÷ (n_on_time + 2) instead of 0, so that a and b stay finite on a small calibration set. On 10,275 orders the difference is tiny. Our probabilities equal scikit-learn's `CalibratedClassifierCV(method="sigmoid")` to about 1e-8 (the largest difference on the exam was 8.7e-09). (scikit-learn stores the same curve as sigmoid(−(a′ × logit + b′)): its numbers have the opposite sign.)

**Platt keeps the order.** For a > 0, a bigger p always gives a bigger q (a monotone transform), so no two orders swap places and the ROC-AUC stays exactly the same: 0.7308 before and after on the exam. Its limit: two numbers can only stretch, squeeze and shift the log-odds. A reliability diagram with a bend (too high at the top, too low in the middle) needs more freedom. A one-number cousin, **temperature scaling** (divide the logit by a number T, no shift: q = sigmoid(logit(p) ÷ T)), is the usual repair for neural networks; scikit-learn 1.8 added it as `method="temperature"`.

### 8. The second repair: isotonic regression

**Isotonic regression** assumes nothing about the shape except one thing: the calibrated probability never goes **down** when the model's probability goes up ("isotonic" means "keeping the order"). It fits the best **staircase** that only goes up: sort the orders by the model's probability, and fit their 0/1 labels with a non-decreasing line that is as close as possible in squared error. Each step of the staircase ends up as the share of late orders among a group of neighbours.

The **pool-adjacent-violators algorithm (PAV)** finds it in one walk from left to right. Every label starts as a block of its own. Whenever a block is **higher** than the block after it (a violator of "never down"), merge the two into one block whose value is their average, weighted by their sizes, and check again with the block before. **Worked** on eight labels sorted by probability, `0 1 0 0 1 0 1 1` (lab part 0):

| Step | Blocks (value × size) | What happened |
|---|---|---|
| read 0, 1 | 0, 1 | rising: fine |
| read 0 | 0, 1, 0 | 1 is higher than 0: merge (1 + 0) ÷ 2 = 0.5 |
| | 0, 0.5 × 2 | fine |
| read 0 | 0, 0.5 × 2, 0 | 0.5 is higher than 0: merge (0.5 × 2 + 0) ÷ 3 = 0.333 |
| | 0, 0.333 × 3 | fine |
| read 1, 0 | 0, 0.333 × 3, 1, 0 | 1 is higher than 0: merge to 0.5 × 2 |
| read 1, 1 | 0, 0.333 × 3, 0.5 × 2, 1, 1 | rising: done |

Result: `0, 0.333, 0.333, 0.333, 0.5, 0.5, 1, 1`. Read the staircase as calibrated probabilities: the lowest order gets 0, the next three 1 in 3, and so on. Every block is the average of the labels it holds, so the staircase keeps the overall share of late orders exactly. After the sort the walk is O(n), the work growing in step with the number of labels ('How fast is your code?'), because each value is merged away at most once.

Our `IsotonicRegression` in `calibration.py` first merges orders with **the same probability** into one point (their mean label, weighing as many orders as they are), runs PAV with those weights, and keeps the corners of the staircase. For a new probability between two corners of different steps it draws a straight line, and outside the range seen in training it uses the first or last step, as scikit-learn's `IsotonicRegression(out_of_bounds="clip")` does; ours equals it, and `CalibratedClassifierCV(method="isotonic")`, to 1e-16. On the copy's calibration set the staircase had 35 corners.

**What isotonic costs.** Freedom needs data: scikit-learn's guide advises against it on well under 1,000 calibration cases, where it copies the noise. It makes **ties**: all orders in one step get the same probability, so a few pairs that were ranked become tied and the ROC-AUC moves a little (0.7308 to 0.7223 on the exam). And a step can be exactly 0 or 1: on the exam, 121 orders got exactly 0. All of them were on time; had one been late, its log loss would have been −ln(2.2 × 10⁻¹⁶) = 36.04 (the clip of 'Logistic regression by hand'): that one order would weigh as much in the average as about 190 typical ones (the exam's log loss per order is about 0.19). Niculescu-Mizil and Caruana's rule of thumb: Platt with little data or a sigmoid-shaped distortion, isotonic with plenty of data and an unknown shape.

### 9. The calibration set, and what the repairs did

The repair is learned on a **calibration set**: orders with known answers that the model did **not** learn from. Never the training set: the model is too good on its own rows (part 6: the overconfident model looked calibrated on its 1,000 training orders), and a repair learned there would learn nothing. We use the validation months of 'The threshold is a business decision', cut at random into two halves (seed 2): the **calibration set**, 10,275 orders (9.89% late), and a **check set** of the other 10,275 (10.33% late) from the same months, to see whether the repair works on fresh orders. Then the exam, three months later. In scikit-learn 1.10, a model that is already trained is wrapped in `FrozenEstimator(model)` (a wrapper that forbids training it again; the old setting `cv="prefit"` is now refused), and `CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid").fit(X_cal, y_cal)` learns only the map, on the calibration set you give it. (`CalibratedClassifierCV` can also do the cutting itself with cross-validation, five folds by default (`cv=None`): it trains copies of the model on four fifths and calibrates on the fifth. 'An honest exam: validation' explains cross-validation.)

Lab part 4, the model of the phase (the copy trained before March):

| Where | Probabilities | ECE | MCE | Brier | Log loss | ROC-AUC |
|---|---|---|---|---|---|---|
| check half, same months | as they are | 0.0360 | 0.0921 | 0.09126 | 0.3252 | 0.6584 |
| | Platt | **0.0120** | 0.0268 | 0.08945 | 0.3165 | 0.6584 |
| | isotonic | **0.0049** | 0.0158 | 0.08938 | 0.3158 | 0.6569 |
| exam, the summer | as they are | 0.0405 | 0.0744 | 0.03579 | 0.1618 | 0.7308 |
| | Platt | **0.0747** | 0.1748 | 0.04096 | 0.1846 | 0.7308 |
| | isotonic | **0.0782** | 0.2334 | 0.04188 | 0.1883 | 0.7223 |

The model that is too sure:

| Where | Probabilities | ECE | MCE | Brier | Log loss | ROC-AUC |
|---|---|---|---|---|---|---|
| check half, same months | as they are | 0.0496 | 0.1164 | 0.09573 | 0.3551 | 0.5851 |
| | Platt | **0.0074** | 0.0203 | 0.09187 | 0.3281 | 0.5851 |
| | isotonic | **0.0074** | 0.0146 | 0.09203 | 0.3285 | 0.5855 |
| exam, the summer | as they are | 0.0560 | 0.2444 | 0.04350 | 0.1837 | 0.6317 |
| | Platt | 0.0663 | **0.0960** | **0.03911** | 0.1834 | 0.6317 |
| | isotonic | 0.0671 | 0.1207 | 0.03952 | 0.1842 | 0.6276 |

Read it in three steps:

- **On fresh orders from the same months, both repairs work.** The ECE falls to a third or less, and the Brier score and the log loss improve with it: the repaired probabilities are better probabilities, not only a better-looking table.
- **On the summer, the repair learned in the spring makes the model of the phase worse.** The spring said "raise everything" (b = 1.36), and the summer needed the opposite. A calibration map is tied to the period it was learned on: prior shift beats it (part 5). For the overconfident model the summer still gains in Brier and in the worst bin (MCE 0.2444 to 0.0960), because taming its extreme numbers helps in any month, while its average goes wrong.
- **The ranking does not move under Platt** (0.6584, 0.7308, 0.5851, 0.6317, exactly) **and barely under isotonic** (its ties): calibration repairs the numbers, never the order. A model that ranks badly (0.5851) stays a model that ranks badly, now with honest probabilities.

### 10. The threshold again

'The threshold is a business decision' found that its break-even formula, call when p ≥ 0.0769, lost money on the exam because the probabilities were too high, and pointed here. Does the formula land closer to the cheapest line on calibrated probabilities? Lab part 5, on the exam, with the prices of that page:

| Exam probabilities | Formula: calls | Formula: saving | Cheapest line (hindsight) | Calls | Saving | ECE |
|---|---|---|---|---|---|---|
| model of the phase, as they are | 10,805 | R$ −15,805 | 0.1267 | 2,475 | R$ 2,575 | 0.0535 |
| copy before March, as they are | 8,346 | R$ −6,110 | 0.0983 | 3,090 | R$ 1,840 | 0.0405 |
| copy + Platt from the spring half | 13,143 | R$ **−24,830** | 0.1508 | 3,090 | R$ 1,840 | 0.0747 |
| copy + isotonic from the spring half | 12,696 | R$ −23,180 | 0.1925 | 3,136 | R$ 1,610 | 0.0782 |
| copy + Platt from the other exam half (\*) | 1,128 | R$ −115 | 0.0519 | 2,867 | R$ 1,850 | 0.0150 |
| copy + isotonic from the other exam half (\*) | 3,690 | R$ **+1,245** | 0.0816 | 2,888 | R$ 1,615 | 0.0038 |

(\*) Hindsight: the repair was learned on one random half of the summer orders and used on the other half, then the other way round. It needs the summer's answers, which nobody has in advance; it shows what calibrated probabilities do, not what Orbit could have done.

The honest result has three sides:

- **Calibrated in the wrong period, the formula is worse.** Probabilities repaired on the stormy spring are even higher, and the formula calls 13,143 summer customers.
- **Calibrated for the period, the formula works.** With isotonic probabilities for the summer (ECE 0.0038), the formula's line saves R$ 1,245, close to the R$ 1,615 of the best line found by trying them all: the formula no longer needs a sweep, which is what it promised. Platt, learned the same way, still missed: its two numbers could not follow the bend of the summer's curve (on the exam the riskiest tenth was less late than the tenth below it: 0.0768 against 0.0935 for the model of the phase, part 2), so right below the break-even its probabilities were too low (orders given 0.0594 on average were late 9.01% of the time) and the formula called too few.
- **A monotone repair cannot raise the best possible saving.** Platt keeps the order, so the cheapest line calls the same 3,090 orders with or without it (R$ 1,840 both times): only its threshold number changes. Calibration lets a simple rule find the best line; only a model that ranks better raises it.

### 11. Why money depends on it

In many businesses a probability is not used to rank but multiplied by money, and then a wrong probability is a wrong price.

**Advertising.** An ad system bids for a chance to show an ad (an "impression"). If a click is worth V to the advertiser, the right bid for one showing is its expected value:

> bid = V × P(click)

Read it as "the bid is the value of a click times the probability that this person clicks". **Worked with made-up numbers** (lab part 6): a click is worth R$ 2.00, and the true chance of a click is 2.0%. A calibrated model bids 2.00 × 0.020 = R$ 0.040 per showing; over 1,000,000 showings it pays R$ 40,000 for clicks worth 2.00 × 0.020 × 1,000,000 = R$ 40,000. A model that is 20% too sure says 2.4%, bids R$ 0.048 and pays **R$ 48,000** for the same R$ 40,000 of clicks: it overpays by exactly 20%, because the bid is proportional to the probability. Its ranking can be perfect and its accuracy unchanged; only calibration sees this. When ads of many advertisers compete and are ranked by bid × P(click), a model that is too high for one kind of ad also gives those ads places they did not earn. This is why ad teams report calibration as a headline number: Facebook's ads paper (He and others, 2014) defines it as the ratio of the average predicted click rate to the real click rate, and watches it stay near 1.

**Fraud and credit.** A card payment's expected loss is P(fraud) × amount; a bank prices a loan's interest from P(default). Too high and good customers are refused or overcharged; too low and losses arrive that nobody budgeted. In these businesses the probability **is** the price. For Leo's calls, calibration decides whether the one-line formula can replace the sweep; for Ravi's bids, it decides every bid.

### Key terms

| Term | Meaning |
|---|---|
| **Calibration** | Probabilities that keep their promise: of the cases given about p, a share p is positive. A property of the numbers, not of the ranking |
| **Reliability diagram** | Per bin of probabilities: the count, the mean probability and the share of positives; calibrated = on the diagonal (also called the calibration curve) |
| **Bins of equal width / equal count** | Slices of 0 to 1 of the same width (0.1 each), or with the same number of cases in each (deciles); choose bins that fit the model's range and print the counts |
| **Expected calibration error (ECE)** | Σ (n_b ÷ n) × \|share positive_b − mean probability_b\|: the average gap, weighted by the counts (exam 0.0535); depends on the bins, and is above 0 even for a perfect model on finite data |
| **Maximum calibration error (MCE)** | The largest gap of one bin (exam 0.1095); noisy on small bins |
| **Brier score** | (1 ÷ n) × Σ (pᵢ − yᵢ)²: the mean squared distance between probability and answer (exam 0.03729; a constant 0.0753 scores 0.03635) |
| **Reliability, resolution, uncertainty** | Murphy's three parts of the Brier score: Brier = reliability (squared gaps; smaller is better) − resolution (how different the bins are; larger is better) + uncertainty (share × (1 − share), the difficulty) |
| **Proper scoring rule** | A score that is best on average when the model says the true probability (Brier, log loss); the ECE is not one |
| **Overconfidence** | High probabilities too high and low ones too low: the reliability line flatter than the diagonal; typical of overfitting |
| **Prior shift** | The share of positives changes between periods (10.11% late in the spring, 3.61% in the summer), and probabilities learned in one period are off in the other |
| **Logit (log-odds)** | ln(p ÷ (1 − p)), the score behind a probability; the opposite of the sigmoid |
| **Platt scaling** | q = sigmoid(a × logit(p) + b), a one-input logistic regression learned on a calibration set; a < 1 tames overconfidence, b shifts; keeps the ROC-AUC |
| **Temperature scaling** | q = sigmoid(logit(p) ÷ T): Platt with one number and no shift, usual for neural networks |
| **Isotonic regression** | The best staircase from the model's probability to a calibrated one that never goes down; needs plenty of data, makes ties |
| **Pool-adjacent-violators (PAV)** | The walk that fits isotonic regression: merge a block with the next one whenever it is higher, into their weighted average |
| **Calibration set** | Cases with known answers, not used to train the model, on which the repair is learned |

### Common mistakes

- Reading a high ROC-AUC or accuracy as "the probabilities are right". The exam's AUC is 0.7343 while a constant beats its probabilities in Brier score.
- Asking "is 70% really 70%?" with bins of width 0.1 on a model whose probabilities crowd near 0.05: 97% of the exam's orders fell into two bins and six bins held one order or none. Use bins of equal count or your own edges, and print the counts.
- Reporting an ECE without its bins, or comparing ECEs computed on different bins. On the calibrated training orders it went from 0.0021 to 0.0088 with more bins.
- Reporting the ECE alone. A model that says the base rate to everybody has a perfect ECE and no use; put the Brier score or the log loss next to it.
- Measuring calibration on the training data. The overconfident model's ECE was 0.0143 on its own orders and 0.0471 on new ones.
- Learning the repair on the training set, or on the test set you then report on. Use a separate calibration set (or scikit-learn's cross-validation).
- Calibrating once and forgetting it. A map learned in the spring made the summer worse (ECE 0.0405 to 0.0747); the share of positives moves, so check calibration every month on fresh labelled data.
- Using isotonic regression on a few hundred cases: it copies the noise. Use Platt (two numbers) on small calibration sets.
- Expecting calibration to improve the ranking. Platt keeps the ROC-AUC to the last digit; only a better model ranks better.
- Writing `CalibratedClassifierCV(model, cv="prefit")` from an old tutorial: scikit-learn 1.10 refuses it. Wrap a trained model in `FrozenEstimator(model)` instead.
- Weighting the rare class or resampling the data and then using the probabilities as if nothing happened: they now describe a different share of positives ('Rare classes').

### Read more

- scikit-learn user guide, [*Probability calibration*](https://scikit-learn.org/stable/modules/calibration.html): calibration curves, the three methods and when to use them; the documentation of [*CalibratedClassifierCV*](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.CalibratedClassifierCV.html) (`method`, `cv`, `ensemble`), [*FrozenEstimator*](https://scikit-learn.org/stable/modules/generated/sklearn.frozen.FrozenEstimator.html), [*calibration_curve*](https://scikit-learn.org/stable/modules/generated/sklearn.calibration.calibration_curve.html) and [*IsotonicRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.isotonic.IsotonicRegression.html).
- Alexandru Niculescu-Mizil and Rich Caruana, [*Predicting Good Probabilities With Supervised Learning*](https://www.cs.cornell.edu/~alexn/papers/calibration.icml05.crc.rev3.pdf) (ICML 2005): which models are too sure or too shy, and Platt against isotonic on ten models and eight datasets.
- Chuan Guo, Geoff Pleiss, Yu Sun and Kilian Weinberger, [*On Calibration of Modern Neural Networks*](https://arxiv.org/abs/1706.04599) (ICML 2017): reliability diagrams, the ECE with bins, and temperature scaling.
- John Platt, *Probabilistic Outputs for Support Vector Machines and Comparisons to Regularized Likelihood Methods* (1999): the sigmoid on the scores and the soft targets. Bianca Zadrozny and Charles Elkan, *Transforming Classifier Scores into Accurate Multiclass Probability Estimates* (KDD 2002): isotonic regression for calibration.
- Xinran He and others, [*Practical Lessons from Predicting Clicks on Ads at Facebook*](https://research.facebook.com/publications/practical-lessons-from-predicting-clicks-on-ads-at-facebook/) (2014), and H. Brendan McMahan and others, [*Ad Click Prediction: a View from the Trenches*](https://research.google/pubs/ad-click-prediction-a-view-from-the-trenches/) (KDD 2013): calibration as an everyday number of an ad system.
- Wikipedia, [*Brier score*](https://en.wikipedia.org/wiki/Brier_score) (with Murphy's three parts), [*Platt scaling*](https://en.wikipedia.org/wiki/Platt_scaling) and [*Isotonic regression*](https://en.wikipedia.org/wiki/Isotonic_regression).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012). Learning a calibration map on the test set is a quiet leak of the same kind; 'Leakage: when the answer hides in the data' comes back to it.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/099-is-70-really-70-calibration/`](../../gym/099-is-70-really-70-calibration/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/metrics/calibration.py`](../../src/scratch/metrics/calibration.py) (`src/scratch/` is the project's library of ideas built by hand; `metrics/` holds its scores, next to the ROC-AUC of 'ROC-AUC by hand').

### 1. Fill the three gaps (5 min)

Open [`gym/099-is-70-really-70-calibration/task.py`](../../gym/099-is-70-really-70-calibration/task.py). Its top explains every word: a **bin** (a slice of the probability line, given by its edges), **calibrated** (in every bin the share late equals the mean probability), the **ECE** and the **Brier score**, a **block** and a **violator** of the PAV walk. Three places are marked `# YOUR CODE`:

1. **`brier(y, p)`**: theory part 4. The mean of (p − y)². One line.
2. **`ece(y, p, edges)`**: theory part 3. Give every probability its bin with `np.searchsorted(edges[1:-1], p)`, count the orders, add up their probabilities and their late orders per bin with `np.bincount`, and add up the gaps of the non-empty bins, each weighted by its share of the orders. Five or six lines.
3. **`pav(values)`**: theory part 8, the merge. When the block before is higher than the last block, replace the two with one block: its size is the sum of the sizes, its value the weighted mean. Four lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/099-is-70-really-70-calibration
```

Before you write anything: `23 failed, 2 passed`. The tests check your three functions on the page's ten forecasts (ECE 0.22, Brier 0.162) and the page's PAV examples; that a calibrated forecast has an ECE of 0 and that empty bins are skipped; and against **scikit-learn**: `brier_score_loss`, the ECE built from `calibration_curve` with bins of equal width and of equal count (with probabilities rounded so that many fall exactly on edges), and `isotonic_regression`. When you see `25 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/099-is-70-really-70-calibration/task.py
```

It scores the ten forecasts, runs your PAV on the eight labels of theory part 8, then trains the first late-delivery model as `train.py` does and measures its 18,603 exam probabilities with your functions. What it printed on our server with the solution, in about 3 seconds:

```
ten forecasts  ECE 0.2200  Brier 0.1620   (page: 0.2200 and 0.1620)
PAV [0, 1, 0, 0, 1, 0, 1, 1] -> [0.0, 0.333, 0.333, 0.333, 0.5, 0.5, 1.0, 1.0]
the exam       ECE 0.0535  Brier 0.03729   (page: 0.0535 and 0.03729)
staircase on the exam's own labels (hindsight): 18 steps, mean 0.0361 = share late 0.0361, Brier 0.03369
```

The last line fits your staircase on the exam's own answers: 18 steps, an average of exactly the share late, and a Brier score of 0.03369, below the 0.03482 of the best constant. That is hindsight (the staircase saw the answers it is scored on), which is why theory part 9 learns it on a separate calibration set. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`calibration.py`](../../labs/099-is-70-really-70-calibration/calibration.py) uses the finished code of `src/scratch/metrics/` and checks it against scikit-learn, so it works before you fill your gaps. Open it while it runs: its top lists the seven parts and explains every word. About 4 seconds:

```bash
uv run python labs/099-is-70-really-70-calibration/calibration.py
```

What it printed on our server (parts shortened; the full output is in [`results.md`](../../labs/099-is-70-really-70-calibration/results.md)):

```
1. The 70% question on the model of the phase
   exam, Jun-Aug                      18,603 orders; p >= 0.5:  3; 0.6 <= p < 0.8: 1 (late 1); ...
   exam       0.031->0.004  0.048->0.008  0.060->0.011  0.070->0.018  0.080->0.016  0.089->0.025 ...

2. The reliability diagram of the exam (18,603 orders, 672 late)
   our table = scikit-learn's calibration_curve: True
   training (the model's own 77,867)  mean p 0.0753  late 0.0753 | ECE 0.0029  MCE 0.0083  Brier 0.06841 ...
   exam, Jun-Aug                      mean p 0.0896  late 0.0361 | ECE 0.0535  MCE 0.1095  Brier 0.03729 ...
     always the training share, 0.0753                  Brier 0.03635

3. A model that is too sure of itself (made on purpose)
   validation, Mar-May            0.6 <= p < 0.8:  21 orders, late  5; p >= 0.5:  63 orders, mean p 0.586, ...

4. Repair on a calibration set: half of the validation months
   the model that is too sure
     Platt: a = 0.2838, b = -1.4305 (61 steps); isotonic: 38 corners
     scikit-learn CalibratedClassifierCV(method='sigmoid'): largest difference on the exam 1.2e-09
     on the check half:
   before                             mean p 0.0801  late 0.1033 | ECE 0.0496  MCE 0.1164  Brier 0.09573 ...
   Platt scaling                      mean p 0.0990  late 0.1033 | ECE 0.0074  MCE 0.0203  Brier 0.09187 ...

5. The threshold again: the break-even formula on calibrated probabilities
   copy + isotonic from the other exam half (*) formula p >= 0.0769: calls  3,690, saving R$    1,245 | ...
```

What to look at:

- **Parts 1 and 2:** the question asked in general form; the same model calibrated on its training orders and too high on the exam, where a constant beats it.
- **Part 3:** the literal answer to the title, on a model made too sure on purpose: 5 late of 21.
- **Part 4:** a and b, the agreement with scikit-learn, and the two repairs on the check half and on the exam.
- **Part 5:** the formula of 'The threshold is a business decision' on calibrated probabilities.

We ran the script four times: every number was the same except one difference from scikit-learn (8.7e-09 or 1.2e-08, from the order in which scikit-learn's optimizer adds numbers on several processor threads). Try your own: change `NOISE_COLUMNS` from 60 to 20 near the top of the script; the model is less sure of itself, and Platt's a moves towards 1 (0.4831 on our run, against 0.2838).

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_metrics_calibration.py
```

[`tests/test_scratch_metrics_calibration.py`](../../tests/test_scratch_metrics_calibration.py) compares every function with **scikit-learn**: the bins and the table with `calibration_curve` (equal width and equal count, 3 to 20 bins, with and without probabilities on the edges); the ECE and the MCE with a slow loop over scikit-learn's curve; `brier_score()` with `brier_score_loss`; `PlattScaling` with `CalibratedClassifierCV(FrozenEstimator(...), method="sigmoid")` and, with plain labels, with a logistic regression on the log-odds; `pool_adjacent_violators()` with `isotonic_regression` (with and without weights); `IsotonicRegression` with `IsotonicRegression(out_of_bounds="clip")` and `CalibratedClassifierCV(method="isotonic")`, also outside the fitted range. It also checks the page's examples, that the Brier parts add up, that Platt keeps the ROC-AUC and finds a = 1/3 for a model made three times too sure, and that bad inputs stop with a clear error. On ours: `73 passed` in about 2 seconds.

The module is NumPy only (with the log loss of 'Logistic regression by hand' and the gradient descent of 'Gradient descent by hand'). Use it like this:

```python
from scratch.metrics.calibration import (
    IsotonicRegression,
    PlattScaling,
    brier_score,
    expected_calibration_error,
    reliability_table,
)

table = reliability_table(y_test, p, n_bins=10, strategy="quantile")  # counts, means, shares
print(expected_calibration_error(y_test, p, 10, "quantile"))  # 0.0535 on the exam
print(brier_score(y_test, p))  # 0.03729
platt = PlattScaling().fit(p_calibration, y_calibration)  # learn a and b on held-out orders
q = platt.predict(p)  # calibrated probabilities; same ranking
iso = IsotonicRegression().fit(p_calibration, y_calibration)  # the staircase
```

### What you built

- The Brier score, the ECE with its bins and the merge of the PAV walk, written by you, in [`gym/099-is-70-really-70-calibration/task.py`](../../gym/099-is-70-really-70-calibration/task.py)
- The finished module in the library of ideas built by hand: `bin_edges()`, `assign_bins()`, `reliability_table()`, `calibration_curve()`, `expected_calibration_error()`, `maximum_calibration_error()`, `brier_score()`, `brier_decomposition()`, `logit()`, `PlattScaling`, `pool_adjacent_violators()` and `IsotonicRegression`: [`src/scratch/metrics/calibration.py`](../../src/scratch/metrics/calibration.py), with tests against scikit-learn in [`tests/test_scratch_metrics_calibration.py`](../../tests/test_scratch_metrics_calibration.py)
- A lab that asks the title's question of the late-delivery model and of a model made too sure, draws the reliability diagrams, repairs both on a calibration set and redoes the cost threshold: [`labs/099-is-70-really-70-calibration/calibration.py`](../../labs/099-is-70-really-70-calibration/calibration.py), with every number in [`results.md`](../../labs/099-is-70-really-70-calibration/results.md)
- An answer for Ravi: "Check a click model's promise on held-out data with known answers: bin the predictions (equal counts), compare the mean prediction with the real click rate in each bin, and report the ECE with its bins next to the Brier score or the log loss. Repair it on a separate calibration set with Platt scaling (little data) or isotonic regression (plenty), and check it again every month: on our delivery model a repair learned in one season made the next one worse."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a model is **calibrated** when, of the cases it gives about p, a share p is positive; the **reliability diagram** compares, bin by bin, the mean probability with the share of positives; the **ECE** (expected calibration error) is the average gap, weighted by the counts; the **Brier score** is the mean of (probability − label)²; **Platt scaling** is q = sigmoid(a × logit(p) + b); **isotonic regression** fits a staircase that never goes down.

**1.** Two bins: 6 orders with a mean probability of 0.2, of which half were late; 4 orders with a mean probability of 0.9, of which 3 were late. What is the ECE?

- A. 0.24
- B. 0.30
- C. 0.45
- D. 0.65

**Your answer:**

**2.** On the exam the ECE was 0.0535 with 5, 10 and 20 bins of either kind. Why did the bins not matter there?

- A. The exam is too small for the bins to matter
- B. The ECE never depends on the bins
- C. scikit-learn rounds the ECE to four decimals
- D. In every bin the mean probability was above the share late, so the weighted gaps add up to the gap of the averages, 0.0896 − 0.0361 = 0.0535

**Your answer:**

**3.** After Platt scaling, the exam's ROC-AUC stayed 0.7308 to every digit; after isotonic regression it moved to 0.7223. Why the difference?

- A. Isotonic regression changes the labels
- B. Platt scaling was learned on more orders
- C. With a > 0, Platt is a monotone transform and never swaps two orders; isotonic is a staircase, so orders in one step get equal probabilities, and a few ranked pairs become ties
- D. The ROC-AUC of isotonic is computed with different bins

**Your answer:**

**4.** On the exam the model's Brier score was 0.03729, while always saying the training share, 0.0753, scored 0.03635. What does that show?

- A. The model's probabilities, as probabilities, were worse in the summer than one constant known in advance, although the model ranks well (AUC 0.7343): its bad calibration (reliability 0.00335) cost more than its ranking earned (resolution 0.00091)
- B. The Brier score is broken for rare positives
- C. The constant ranks the orders better than the model
- D. A lower Brier score means a worse model

**Your answer:**

**5.** Platt scaling learned a = 0.2838 and b = −1.4305 for the model made too sure. What does the small a do?

- A. It moves every probability up
- B. It reverses the order of the orders
- C. It makes the model sure of more orders
- D. It pulls every log-odds towards 0 (multiplies it by 0.28), so the extreme probabilities come back towards the middle: an order given 0.65 becomes 0.222

**Your answer:**

**6.** Platt scaling learned on half of the spring orders cut the copy's ECE from 0.0360 to 0.0120 on the other half, but raised it from 0.0405 to 0.0747 on the summer exam. What is the reading?

- A. Platt scaling overfits and should never be used
- B. The repair worked for the months it was learned on; in the summer the share of late orders had changed (prior shift), and a map that raised every probability made a model that was already too high worse
- C. The check half was too small to tell
- D. The ECE is not a valid score on the exam

**Your answer:**

**7.** Labels sorted by probability: `1 0 1 0 0 1`. What staircase does the pool-adjacent-violators algorithm give?

- A. 0.4, 0.4, 0.4, 0.4, 0.4, 1
- B. 0.5, 0.5, 0.5, 0.5, 0, 1
- C. 0, 0, 0, 1, 1, 1
- D. 0.5, 0.5, 0.5, 0.5, 0.5, 0.5

**Your answer:**

**8.** With ten bins of width 0.1, 12,324 exam orders fell into the first bin and 5,727 into the second, and six bins held one order or none. What should you do instead?

- A. Use 100 bins of width 0.01
- B. Drop the orders above 0.2
- C. Use bins that fit the model's range, such as bins with the same number of orders (about 1,860 each), and print the counts next to the gaps
- D. Report only the MCE

**Your answer:**

**9.** A click is worth R$ 2.00, the true click chance is 2.0%, and a model that is 20% too high says 2.4%. With bid = value × P(click), what happens over 1,000,000 showings?

- A. Nothing: the model's ranking is the same
- B. It bids R$ 0.048 instead of R$ 0.040 per showing and pays R$ 48,000 for clicks worth R$ 40,000: 20% too much
- C. It pays 2.4% too much
- D. It pays R$ 40,000, because the clicks are worth that

**Your answer:**

**10.** With the copy's summer probabilities repaired by isotonic regression learned on the other half of the summer, the break-even formula (p ≥ 0.0769) saved R$ 1,245, near the cheapest line's R$ 1,615; repaired on the spring, it lost R$ 23,180. What is the lesson?

- A. Isotonic regression always makes the formula work
- B. The formula should be dropped for the sweep in every case
- C. Repairing the probabilities raises the best possible saving
- D. The formula works on probabilities calibrated for the period it is used in; a repair learned in another period can make it worse, and the summer repair is hindsight that needs the summer's answers

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Calibrated:** probabilities that keep their promise (of the cases given about p, a share p is positive). **Reliability diagram:** per bin, the mean probability against the real share.
- **Platt scaling:** a logistic regression on the model's log-odds, q = sigmoid(a × logit(p) + b). **Isotonic regression:** a staircase that never goes down, fitted with the pool-adjacent-violators algorithm.
- **Calibration set:** held-out cases with known answers on which the repair is learned.

### Machine learning engineering

**1. What is calibration, and how do you fix a model that is badly calibrated?**

*The promise, how to see it, two repairs on held-out data, and what they cannot do.*

**2. How do you measure calibration?**

*The reliability diagram with counts, ECE and MCE with their bins, Brier score and log loss.*

**3. Platt scaling or isotonic regression: when do you use which?**

*Two numbers against a staircase; data size, shape, ties, zeros.*

**4. Why does calibration matter in ad auctions (or in fraud and credit)?**

*Probability times money; 20% too high is 20% overpaid; what ad teams track.*

**5. Your model was well calibrated at launch and is not any more. What happened, and what do you do?**

*Prior shift, drift, resampling; monitor, recalibrate on recent data, adjust the base rate.*

**6. Does calibration change the ROC-AUC? Which models tend to be badly calibrated?**

*Monotone maps keep the ranking; overfitting, naive Bayes, boosted trees, neural networks.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 139 | Calibration: Platt scaling and isotonic regression, and why advertising needs it | Theory parts 1 to 9 (what it is, how to measure it, the two repairs) and part 11 (advertising), and the model answers of interview questions 1, 3 and 4 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 099 | [Is 70% really 70%? Calibration](phase-09-measuring-models/099-is-70-really-70-calibration.md) | Scratch | 7/10 | 9/10 | 2027-04-17 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 099 · Is 70% really 70%? Calibration | Calibration of the first late-delivery model (scratch.metrics.calibration: reliability table, ECE on 10 equal-count bins, Brier score), and its repair by Platt scaling and isotonic regression learned on half of March–May 2018 | exam (18,603 orders, Jun–Aug 2018): ECE 0.0535, Brier 0.03729 (a constant 0.0753: 0.03635); training: ECE 0.0029; repair on the other spring half: ECE 0.0360 → 0.0120 (Platt), 0.0049 (isotonic); on the summer exam: 0.0405 → 0.0747 (prior shift) | overconfident model (1,000 orders, 60 noise columns, no penalty): 5 late of 21 given 0.6–0.8, Platt a = 0.2838, ECE 0.0496 → 0.0074; break-even formula on summer-calibrated probabilities (hindsight): saving R$ 1,245 against R$ 1,615 at the cheapest line; ours equals scikit-learn's CalibratedClassifierCV to about 1e-8 | `uv run python labs/099-is-70-really-70-calibration/calibration.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 099: is 70% really 70%? Calibration"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The threshold is a business decision', theory part 6: "In the validation months, 10.9% of those orders were late: the probabilities are too low, and the cheapest line sits below the formula" (0.0593). When the true chance is higher than the model says, orders it gives less than 0.0769 already pay for a call. This page measures that gap bin by bin: the validation ECE is 0.0352.
*Why not the others:* A: the formula is exact only for calibrated probabilities. B: 0.1267 is the exam's cheapest line, where the probabilities were too high. C: the sweep always finds a cheapest line.

**2. D.** Taught in 'The threshold is a business decision', theory part 5: calling costs p × C_TP + (1 − p) × C_FP = 0.04 × 20 + 0.96 × 5 = 0.80 + 4.80 = 5.60; not calling costs p × C_FN = 0.04 × 80 = 3.20. 0.04 is below the break-even 0.0769: do not call. The rule needs p to be a true chance, which is what this page checks.
*Why not the others:* A: the two costs are swapped. B: a call costs R$ 5 whether or not the order is late, so a small chance does not pay. C: the limit caps the number of calls; it does not decide a single order.

**3. B.** Taught in 'The threshold is a business decision', theory part 6: on the training orders the probabilities average 7.53%, the share of late orders, and of the orders near 0.0769, 7.8% were late; "the probabilities are right there, and the formula and the sweep agree". This page finds the training orders calibrated bin by bin (ECE 0.0029).
*Why not the others:* A: on the exam the two were far apart (0.0769 against 0.1267). C: on validation the cheapest line was 0.0593. D: they agree when the probabilities are calibrated.

**4. B.** Taught in 'Precision and recall', theory part 5: "The probabilities of the exam go from 0.9911 down, with a median of 0.0842": the median is the middle value of the sorted list, so half the orders are below it. That is why bins of width 0.1 put most orders into the first bin on this page.
*Why not the others:* A: the average is 0.0896 (pulled up by a few high values). C: 3.61% of the exam orders were late. D: the best F1 was at 0.1095.

**5. A.** Taught in 'ROC-AUC by hand', theory part 8: the AUC looks only at the order of the scores, and "any change that keeps the order of the scores keeps every pair won or lost". Random noise swaps neighbours, so some pairs change and the AUC moves. This page uses the same fact: Platt scaling keeps the order, so it keeps the AUC.
*Why not the others:* B, C and D: halving, the 10th power and the log-odds are monotone transforms; that page measured 0.734282 for all three.

**6. C.** Taught in 'Likelihood and priors', theory part 7: one order, on time: (0 + 1.35) ÷ (1 + 20) = 1.35 ÷ 21 = 0.064, "almost the shop's average: one order says almost nothing". This page meets the same problem in small bins: a share measured on a handful of orders is mostly noise, and isotonic regression on a small calibration set copies it.
*Why not the others:* A: 0 is the maximum likelihood estimate, which trusts one order completely. B: 1 ÷ 21 leaves out the 1.35 of the belief and counts the order as if it were late. D: 1.35 ÷ 20 forgets to add the seller's order to the bottom.

**7. A.** Taught in 'Logistic regression by hand', theory part 3 ("One bottom"): the log loss of a logistic regression is convex, "gradient descent cannot get stuck in a wrong valley". Platt scaling on this page is a logistic regression with one input, so its walk finds the one best pair a and b, the same as scikit-learn's.
*Why not the others:* B: a too large learning rate makes the walk bounce or explode; it does not create false bottoms. C: the symmetry of the sigmoid is unrelated to the number of valleys. D: the start does not matter on a convex loss.

**8. B.** Taught in 'What the weights mean', theory part 1: the odds are p ÷ (1 − p) = 0.0753 ÷ 0.9247 = 0.0814 ("one late order for every 12.3 on time"), and the log-odds their natural logarithm, ln(0.0814) = −2.508. Platt scaling on this page works on exactly this scale: it multiplies the log-odds by a, adds b, and turns the result back into a probability with the sigmoid.
*Why not the others:* A: −2.586 is ln(0.0753), the log of the probability, not of the odds. C: 0.0814 are the odds themselves. D: +2.508 is the log-odds of "on time".

**9. D.** Taught in 'Is the difference real?', theory part 2: SE = √(0.238 × 0.762 ÷ 21) = √(0.1814 ÷ 21) = √0.00864 = 0.0929: the share could easily be 0.15 or 0.33 by luck. A bin of the reliability diagram with 21 orders measures its share that roughly, which is why this page prints the counts next to the gaps.
*Why not the others:* A: 0.0086 forgets the square root. B: 0.0113 is 0.238 ÷ 21. C: 0.0476 is 1 ÷ 21.

**10. C.** Taught in 'Losses: how a model is punished', theory part 4: "the squared error predicts the mean", here (1 + 0 + 0 + 0) ÷ 4 = 0.25. The Brier score of this page is this squared error with 0/1 labels, so its best constant is the share of positives: on the exam, always saying 0.0361 scores 0.03482.
*Why not the others:* A: 0 is the median of the labels, the best constant for the absolute error. B: 0.125 is half the mean. D: 0.5 scores (0.25 + 3 × 0.25) ÷ 4 = 0.25, worse than 0.1875 at c = 0.25.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The gaps are |0.5 − 0.2| = 0.3 and |0.75 − 0.9| = 0.15. The bins weigh 6 ÷ 10 = 0.6 and 4 ÷ 10 = 0.4, so ECE = 0.6 × 0.3 + 0.4 × 0.15 = 0.18 + 0.06 = 0.24.
*Why not the others:* B: 0.30 is the largest gap, the MCE. C: 0.45 adds the gaps without weights. D: 0.65 adds the shares, not the gaps.

**2. D.** When every bin's gap has the same sign, Σ (n_b ÷ n) × (mean probability_b − share_b) is the overall mean probability minus the overall share, whatever the bins: 0.0896 − 0.0361 = 0.0535. On the calibrated training orders, whose small gaps change sign, the ECE grew from 0.0021 to 0.0088 with more bins.
*Why not the others:* A: 18,603 orders are plenty; the reason is the one-sided error. B: the training and validation rows of the same table depend on the bins. C: the ECE was the same in our own code, not rounded by a library.

**3. C.** sigmoid(a × logit(p) + b) rises with p when a > 0, so every pair keeps its order and the AUC cannot move. The staircase gives every order of one step the same probability; a late and an on-time order that were ranked now tie and count one half, and the AUC drops a little.
*Why not the others:* A: no repair touches the labels. B: both were learned on the same 10,275 orders. D: the ROC-AUC uses no bins.

**4. A.** The Brier score judges probabilities as probabilities. In the summer the model's numbers were about 2.5 times too high; Murphy's split shows the cost, 0.00335 lost to calibration against 0.00091 gained by telling orders apart, so a single number known in advance (0.0753) did better. The ranking is still useful (Leo's list works); the probabilities need repair before anybody multiplies them by money.
*Why not the others:* B: the Brier score works for rare positives; its uncertainty part is small then. C: a constant cannot rank at all. D: lower is better.

**5. D.** The new log-odds is 0.2838 × logit(p) − 1.4305, so a log-odds of 0.6190 (p = 0.65) shrinks to 0.1757 before the shift, and q = sigmoid(−1.2548) = 0.222, near the 5 late of 21 such orders. A slope below 1 is the signature of a model that was too sure.
*Why not the others:* A: moving everything up is the job of b, and here b is negative. B: a is positive, so the order is kept. C: it makes the model less sure.

**6. B.** On fresh orders from the same months, both repairs worked (ECE 0.0120 and 0.0049). The summer had a much lower share of late orders (3.61% against about 10%); the spring map raised every probability (b = 1.36), and the summer needed them lowered. A calibration map belongs to a period; check and refresh it on recent data.
*Why not the others:* A: on the check half it clearly helped. C: 10,275 orders is plenty for two numbers. D: the ECE is valid on any labelled set.

**7. A.** Read 1, 0: 1 is higher, merge to 0.5 (×2). Read 1: fine. Read 0: merge 1 and 0 to 0.5 (×2); the block before is also 0.5, not higher, so stop. Read 0: merge 0.5 (×2) and 0 to 1/3 (×3); now the block before, 0.5 (×2), is higher: merge (0.5 × 2 + 1/3 × 3) ÷ 5 = 2 ÷ 5 = 0.4 (×5). Read 1: fine. Result 0.4 five times, then 1. The mean, 3 ÷ 6 = 0.5, is kept: (0.4 × 5 + 1) ÷ 6 = 0.5.
*Why not the others:* B: it goes down from 0.5 to 0, which a staircase may not. C: sorting the labels is not a fit to them; it changes which order gets which value. D: one flat step is allowed but not the closest fit: the last label 1 can have its own higher step.

**8. C.** The delivery model's probabilities crowd between 0.03 and 0.2, so bins of equal width put 97% of the orders into two bins and measure gaps on single orders. Bins with equal counts give every bin about 1,860 orders and a clear answer; the counts show how far each share can be trusted.
*Why not the others:* A: narrower bins of equal width leave even more bins empty or tiny. B: dropping orders hides exactly the high probabilities you want to check. D: the MCE of a bin with one order is pure noise (0.5882 there).

**9. B.** The bid is proportional to the probability: 2.00 × 0.024 = R$ 0.048 against 2.00 × 0.020 = R$ 0.040. Over a million showings that is R$ 48,000 for clicks worth 2.00 × 0.02 × 1,000,000 = R$ 40,000: 20% too much, with the same ranking and the same accuracy.
*Why not the others:* A: the ranking does not set the price; the probability does. C: 20% too high a probability means 20% too high a bid, not 2.4%. D: it pays what it bids, not what the clicks are worth.

**10. D.** The break-even formula trusts the probabilities; when they are calibrated for the period (summer ECE 0.0038), its line lands close to the best one without a sweep. Calibrated on the spring, they were even higher and the formula called 12,696 customers. The summer repair used the summer's answers, so it shows the principle, not a result Orbit could have had in advance.
*Why not the others:* A: isotonic learned on the spring made it worse. B: with calibrated probabilities the formula came within R$ 370 of the sweep. C: a monotone repair keeps the order, so the cheapest line stays the same orders (R$ 1,840 with and without Platt).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is calibration, and how do you fix a model that is badly calibrated?

- **Definition:** a classifier is **calibrated** if P(y = 1 | p̂ = p) = p: of the cases scored 0.7, 70% are positive. It is about the **values**, not the ranking: AUC is invariant to monotone maps, calibration is not.
- **Check it** on held-out data: a **reliability diagram** (bins with counts; equal-count bins when scores crowd), **ECE** / **MCE** with stated bins, and a proper score, **Brier** or **log loss**. Our late-delivery model: ECE 0.0029 on its training orders, 0.0535 on the summer test set, where a constant beat its Brier score (0.03635 against 0.03729).
- **Fix it post hoc**, on a **calibration set** disjoint from training (or cross-validated): **Platt scaling**, q = σ(a · logit(p) + b), two parameters, robust on small sets, can only stretch and shift; **isotonic regression** (PAV), a monotone step function, any monotone distortion, needs over about 1,000 cases, creates ties and exact 0/1 values; **temperature scaling** (one parameter) for neural nets. scikit-learn: `CalibratedClassifierCV(FrozenEstimator(model), method="sigmoid" | "isotonic" | "temperature")` (`cv="prefit"` is gone in 1.10) or with `cv` folds.
- **Or fix the cause:** regularize an overfit model (our 1,000-row, 63-input unpenalized model had Platt slope a = 0.28), avoid or correct resampling and class weights, add features that explain the shift.
- **Limits:** calibration never improves ranking (AUC unchanged under Platt), and a map learned in one period breaks under **prior shift** (our spring map raised the summer ECE from 0.0405 to 0.0747). Monitor and refit.

#### 2. How do you measure calibration?

- **Reliability diagram:** bin the predictions, plot mean predicted against observed rate, always with **counts**. Equal-width bins fail when predictions crowd (our exam: 97% in two of ten bins); use equal-count (quantile) bins or custom edges.
- **ECE** = Σ (n_b/n)|ō_b − p̄_b|; **MCE** = max gap. Both depend on the binning and are biased upward by noise in small bins (a calibrated set went from 0.0021 to 0.0088 as bins went from 5 to 100). If all gaps have one sign, ECE = |mean prediction − base rate|.
- **Proper scoring rules:** Brier score (MSE of probabilities) with Murphy's **decomposition**, reliability − resolution + uncertainty; log loss (punishes confident errors). ECE is not proper: a constant base-rate forecast has ECE 0. Report a proper score next to it.
- **Calibration-in-the-large:** mean prediction against base rate (ads teams track predicted/observed ratio). Check by **slice** and by **time period**, not only overall.

#### 3. Platt scaling or isotonic regression: when do you use which?

- **Platt:** 2 parameters, fitted by logistic regression on the log-odds (with Platt's smoothed targets); fine with hundreds of calibration cases; assumes a sigmoid-shaped distortion (stretch and shift in logit space); strictly monotone, so ranking and AUC are exactly preserved.
- **Isotonic:** non-parametric, any monotone shape; PAV in O(n) after sorting; needs plenty of data (scikit-learn warns well below 1,000) or it overfits; piecewise constant, so it creates ties (our exam AUC 0.7308 → 0.7223) and can output exact 0 or 1 (log loss risk: 121 exam orders got 0).
- **Evidence:** on 10,275 calibration orders both worked; isotonic reached ECE 0.0049 vs Platt 0.0120 for our model; when the true curve bent (the riskiest tenth less late than the tenth below), Platt's two parameters could not follow it.
- **Practical:** start with Platt on small or medium sets, isotonic with large ones, compare on a held-out check set by Brier/log loss, not by ECE alone.

#### 4. Why does calibration matter in ad auctions (or in fraud and credit)?

- **Expected-value bidding:** bid = value per click × pCTR (or value per conversion × pCVR). The bid is linear in the probability, so a model 20% too high overbids by 20%: R$ 48,000 paid for R$ 40,000 of clicks in our made-up example. Ranking metrics (AUC) cannot see it.
- **Auction ranking** by bid × pCTR: miscalibration between segments misallocates slots and charges; budgets pace wrongly. Ad teams monitor the predicted/observed ratio (He and others, Facebook 2014) and correct systematic bias (McMahan and others, Google 2013).
- **Fraud and credit:** expected loss = P × amount; interest priced from P(default); thresholds from the break-even formula need calibrated P. Undersampling for training (as in the fraud data's own paper by Dal Pozzolo and others, 2015) distorts P and must be corrected.

#### 5. Your model was well calibrated at launch and is not any more. What happened, and what do you do?

- **Causes:** **prior shift** (the base rate moved: our late share went from 10% in spring to 3.6% in summer while predictions barely moved); covariate or concept drift; a pipeline change (feature scaling, a new resampling or class weight); seasonality the features do not capture.
- **Do:** monitor reliability and predicted/observed ratio by period and segment on fresh labels; recalibrate on a **recent** window (Platt or isotonic), or adjust the intercept for a known new base rate ('Rare classes' covers prior correction); retrain with features that explain the shift; re-derive thresholds from the recalibrated probabilities. Do not reuse an old calibration map blindly: ours made the next season worse.

#### 6. Does calibration change the ROC-AUC? Which models tend to be badly calibrated?

- **AUC:** a strictly increasing map (Platt with a > 0, temperature scaling) leaves the ranking and the AUC exactly unchanged (0.7308 before and after); isotonic is non-decreasing, so ties can lower it slightly (0.7223). Calibration repairs probabilities, not discrimination.
- **Typical offenders:** overfit models (too many features, no regularization: overconfident); naive Bayes (pushes to 0 and 1); boosted trees and SVMs (pushed toward the middle, sigmoid-shaped distortion, Niculescu-Mizil and Caruana 2005); deep neural networks (overconfident, Guo and others 2017); any model trained on resampled or reweighted data. Logistic regression trained by log loss on enough data is usually well calibrated in-sample (ours: ECE 0.0029), but not under shift.

### Answers: practice

The three gaps of `gym/099-is-70-really-70-calibration/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `brier()`, replace `return 0.0` with:

```python
return float(np.mean((p - y) ** 2))
```

`p - y` is the distance of every probability from its label, `** 2` squares each one, `np.mean` averages them. For the ten forecasts: 1.62 ÷ 10 = 0.162.

**Gap 2**, in `ece()`, replace `return 0.0` with:

```python
ids = np.searchsorted(edges[1:-1], p)  # the bin of every probability
k = len(edges) - 1  # the number of bins
count = np.bincount(ids, minlength=k)  # orders per bin
sum_p = np.bincount(ids, weights=p, minlength=k)  # their probabilities, added up
late = np.bincount(ids, weights=y, minlength=k)  # their late orders, counted
full = count > 0  # only the bins that hold at least one order
gap = np.abs(late[full] / count[full] - sum_p[full] / count[full])  # share late - mean p
return float(np.sum(count[full] / len(p) * gap))
```

`np.searchsorted(edges[1:-1], p)` counts, for every probability, how many inner edges lie strictly below it: that is its bin number, and a probability exactly on an edge lands in the lower bin, as in scikit-learn. `np.bincount` with `weights=` adds up the weights of each bin instead of counting. The mask `full` skips empty bins, where 0 ÷ 0 would give "not a number". For the ten forecasts: every bin holds 2 of 10, the gaps are 0.1, 0.2, 0.4, 0.3, 0.1, and the sum is 0.2 × 1.1 = 0.22.

**Gap 3**, in `pav()`, replace the `break` with:

```python
size = block_size[-2] + block_size[-1]
value = (block_value[-2] * block_size[-2] + block_value[-1] * block_size[-1]) / size
del block_value[-1], block_size[-1]
block_value[-1], block_size[-1] = value, size
```

The merged block holds all the values of both, so its size is the sum and its value their mean (each block's value times its size gives back the sum of its values). Removing the last block and overwriting the one before it replaces the two with one; the `while` then compares the new block with the block before it, so one merge can trigger more, as in the worked example: `0 1 0 0` merges 1 and 0 into 0.5, then 0.5 (×2) and 0 into 0.333 (×3).

---

<!-- nav:start -->
**Previous:** [098 · Rare classes](098-rare-classes.md) · **Next:** [100 · An honest exam: validation](100-an-honest-exam-validation.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 9 iterations)
<!-- nav:end -->
