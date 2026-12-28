# 151 · A model that must explain itself

`ML` · `Lab` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** Orbit Pay starts to lend money to the shop's sellers, and it must tell a refused seller why. Build a credit model twice on a public set of 30,000 credit card clients: once as a black box (LightGBM on 19 raw columns, tuned on validation), once as models a person can read (a scorecard of bands and points, and LightGBM held by monotone constraints). Measure what the clarity costs in ranking, calibration, approvals and money; give every refused client their top three reasons and check that the reasons are stable and never punish a better value; check the models by sex, age and marital status; and say what regulators ask for. The result, said in one line: the scorecard ranks a little worse than the black box (AUC 0.7616 against 0.7829 on the exam, a real gap) and earns about 8% less at the same approval rate, and in exchange it gives reasons that a seller, a loan officer and a regulator can all check.

**You will learn:** what credit scoring is and why lenders must be able to explain it; how to cut an input into bands that only move one way, and what weight of evidence (WoE) and information value (IV) are, worked on real counts; how a logistic regression on WoE becomes a scorecard of points (600 points at odds of 50 to 1, 20 points to double the odds), worked on one client; what LightGBM's monotone constraints promise and what each promise cost here; a ladder of clarity from the black box to the scorecard and where the lost accuracy goes; the cut-off as a business choice, with a strategy table; calibration of the three models; reason codes from a scorecard and from SHAP, and two checks that most teams skip (stability and monotonicity); a fairness check with approval and error rates by group, why leaving the protected columns out is not enough, and what happens when a model is given them; what US, EU and banking rules ask of a credit model (checked against the official texts; this is not legal advice); and the full answer to "design a credit scoring model for a bank: how do you balance accuracy and interpretability?", with target definition, reject inference, validation over time, monitoring and documentation.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Logistic regression, log-odds, odds:** a yes/no model whose score is a sum of weights times inputs, b + w₁x₁ + w₂x₂ + ...; the score is the **log-odds** ln(p ÷ (1 − p)) of the answer, and the sigmoid turns it into a probability p; the **odds** are p ÷ (1 − p) ('Logistic regression by hand', 'What the weights mean').
- **LightGBM, early stopping, leaf brake:** **LightGBM** is a library of gradient boosted trees (a sum of small decision trees, each fit to what the trees before it still get wrong); **early stopping** stops adding trees when the score on held-back data has stopped improving; the **leaf brake** `min_child_samples` is the fewest training rows a leaf may hold ('XGBoost, LightGBM and CatBoost').
- **Monotone constraint:** a promise built into LightGBM that, with the other inputs held fixed, the prediction may only rise (or only fall) as one input grows ('XGBoost, LightGBM and CatBoost').
- **AUC, Gini:** **AUC** is the chance that a random bad client gets a higher risk than a random good one (0.5 = a coin, 1 = perfect); credit teams quote the same number as **Gini** = 2 × AUC − 1 ('ROC-AUC by hand').
- **ECE, Brier score:** the **ECE** (expected calibration error) is the average gap between the promised and the real share of bad clients, bin by bin; the **Brier score** is the mean of (p − y)² ('Is 70% really 70%? Calibration').
- **Training, validation, exam:** the model learns on the training rows, every choice is made on the validation rows, and the exam is scored once at the end ('An honest exam: validation').
- **Paired bootstrap range:** draw the same rows again with replacement many times, score two models on each draw, and keep the middle 95% of the differences; if the range holds 0, the data cannot tell the two apart ('Is the difference real?').
- **Break-even threshold:** the probability at which acting and not acting cost the same; with a gain G and a loss L it is G ÷ (G + L) ('The threshold is a business decision').

> **From Ada, security and privacy:** Orbit Pay will lend money to the sellers of our shop. When we say no, the law in many countries says we must tell the seller the main reasons, in words they can check, and a regulator may ask to see the model and how we tested it for unfair treatment of women, older people or anyone else. I do not want a model we cannot explain, and Sam does not want one that loses money. Build it both ways, measure what being explainable costs us, and tell me what we would have to show a regulator.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Download the loans, build the models, read the reasons and the fairness check | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Three come from 'XGBoost, LightGBM and CatBoost', the library and the constraint this page uses (monotone constraints, why trees stay flat outside their data, the leaf brake); one from 'Is 70% really 70%? Calibration' (Platt scaling), one from 'ROC-AUC by hand' (what AUC does not see), one from 'An honest exam: validation' (stratified folds, used for this page's split) and one from 'The threshold is a business decision' (how sensitive a cut-off is to its prices). Three come from further back: 'What the weights mean' (odds), 'Logistic regression by hand' (a line that separates perfectly) and 'Likelihood and priors' (pulling small groups towards the average), the ideas behind a scorecard. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 151` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **late order** is a delivered order that arrived after the promised day; the **exam** of the late-delivery model is June to August 2018; a **leaf** is a node of a tree that asks nothing and predicts.

**1.** *(review: 'XGBoost, LightGBM and CatBoost')* LightGBM was given `monotone_constraints=[1, 0, -1]` for its inputs (distance, weight, promised days). What does that setting promise?

- A. Distance must be the first question of every tree, weight the second, promised days the third
- B. Weight is left out of the model
- C. With the other inputs held fixed, the chance of late may only rise as the distance grows, may move either way with the weight, and may only fall as the promise grows
- D. The model is trained again every month, in the order of the list

**Your answer:**

**2.** *(review: 'XGBoost, LightGBM and CatBoost')* On the summer exam, 21.3% of the orders had promises shorter than 13 days, the 5th percentile of the training orders. Why did that hurt the boosted trees far more than the logistic regression?

- A. Trees cannot read whole numbers such as days
- B. Trees need their inputs scaled first, and the promises were not
- C. The logistic regression had seen the exam orders during training
- D. A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the line of the logistic regression keeps leaning in the direction it learned

**Your answer:**

**3.** *(review: 'XGBoost, LightGBM and CatBoost')* The settings study changed LightGBM's `min_child_samples` from 20 up to 3,000. What does that setting control, and what was found?

- A. The number of trees; 1,000 trees were best
- B. The share of rows each tree sees; 1,000 rows per tree were best
- C. The number of bins per input; 1,000 bins were best
- D. The fewest training orders a leaf may hold (a leaf brake); 1,000 gave the best single change of the study, and 3,000 was too many for the smallest fold

**Your answer:**

**4.** *(review: 'Is 70% really 70%? Calibration')* Platt scaling repairs probabilities with q = sigmoid(a × logit(p) + b), where logit(p) = ln(p ÷ (1 − p)). For a model that was too sure of itself it found a = 0.2838. What does a slope a below 1 do?

- A. It pulls every log-odds towards 0, so every probability towards the middle: the repair for a model whose high probabilities are too high and low ones too low; the order of the orders stays the same
- B. It pushes the probabilities further apart, towards 0 and 1
- C. It moves every probability up by the same amount
- D. It swaps the order of the riskiest orders, so the AUC changes

**Your answer:**

**5.** *(review: 'What the weights mean')* In the late-delivery model, 100 km more has an odds ratio of 1.0882. An order at a probability of 0.02 goes to 0.0217, an order at 0.50 goes to 0.5211. Why do the two orders move by such different amounts?

- A. The model is wrong for far orders
- B. The odds ratio multiplies the odds, not the probability; the same factor moves the probability most near 0.5, where the S of the sigmoid is steepest, and little near 0
- C. It is a rounding error
- D. Each order has its own weight for the distance

**Your answer:**

**6.** *(review: 'Logistic regression by hand')* Four made-up orders were separated perfectly by one line (every order below 1.25 thousand km on time, every order above late). What happened when the logistic regression was trained on them?

- A. The weight settled at 1 after a few steps
- B. The weight never stopped growing (14.86 after 100 steps, 42.39 after 100,000) because the loss had no bottom; scikit-learn without a penalty stopped at an arbitrary 30.87 without a warning, and its default penalty gave a weight of 0.77
- C. The weight became 0 because the data were too easy
- D. The model refused to train and raised an error

**Your answer:**

**7.** *(review: 'Likelihood and priors')* A seller's late share was estimated as (late + 1.35) ÷ (orders + 20). A seller with 112 orders, none late, gets 0.010; a seller with 1 order, on time, gets 0.065. Both were never late. Why does the first one rank as far more punctual?

- A. The belief is worth 20 orders of an average seller (6.77% late); one order hardly moves the estimate away from the average, 112 orders outvote it
- B. Because sellers are sorted by their number of orders first
- C. Because the plain share, late ÷ orders, is lower for the first seller
- D. Because a seller with one order is treated as a possible fraud

**Your answer:**

**8.** *(review: 'An honest exam: validation')* Why should folds (or one holdout) be **stratified** when the class you care about is rare?

- A. Stratified folds are faster to compute
- B. Stratified folds cut the data by time
- C. They keep the share of each class the same in every part; random folds of 100 orders with 3.9 late on average had a fold with 0 or 1 late order in 116 of 200 splits, and a fold without a late order has no AUC at all
- D. They remove duplicated rows

**Your answer:**

**9.** *(review: 'The threshold is a business decision')* When the price of a missed late parcel went from R$ 60 to R$ 100, the cheapest rule on the exam went from 92 calls to 4,640 calls. What did that page conclude?

- A. Prices do not matter for the threshold
- B. Always call every customer
- C. Near those prices the decision is very sensitive, because the cost curve is flat and bumpy; show the business the whole table of prices and choices, not one number
- D. The model must be trained again for every price

**Your answer:**

**10.** *(review: 'ROC-AUC by hand')* Halving every probability of the late-delivery model (p ÷ 2) left its ROC-AUC at 0.734282, while its average probability fell from 0.0896 to 0.0448. What does that show?

- A. The AUC was computed wrongly
- B. AUC looks only at the order of the scores, and halving keeps the order, so AUC says nothing about calibration; a calibration check is needed before the probabilities are used as probabilities
- C. Halving the probabilities made the model better
- D. AUC is measured at the threshold 0.5

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The loans and the job, two kinds of model, bands and weight of evidence, information value, points, monotone constraints, a ladder of clarity, the cut-off, calibration, reason codes, a fairness check, what the rules ask, and the design of a credit model. Every new word is explained the first time it appears. Every number comes from the three scripts of [`labs/151-a-model-that-must-explain-itself/`](../../labs/151-a-model-that-must-explain-itself/) (practice steps 2 to 4), run on this server; their full output is in [`results.md`](../../labs/151-a-model-that-must-explain-itself/results.md).

### 1. Orbit Pay lends: the job and the data

**Credit scoring** is the job of putting a number on how likely an applicant is to pay a loan back, so that a lender can say yes or no, and at what price. The person or business that asks is the **applicant**; one who later fails to pay is **bad**, one who pays is **good**. Orbit Pay wants to lend small sums to the shop's sellers. It has no loans of its own yet, so this lab uses a public set of real loans as a stand-in:

- **The data:** "Default of credit card clients", donated to the UCI Machine Learning Repository by I-Cheng Yeh on 25 January 2016 (DOI 10.24432/C55S3H, license **CC BY 4.0**: free to use with credit to the author). The lab downloads OpenML's copy, [dataset 42477](https://www.openml.org/d/42477) ("default-of-credit-card-clients", license "CC0" there, a 1,825,587-byte Parquet file, no account needed); the original page is [UCI dataset 350](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients). The paper to cite: Yeh and Lien, *Expert Systems with Applications* 36(2), 2009.
- **What it holds:** **30,000** clients of a bank in Taiwan, 25 columns, no missing value. Each client has a credit limit, sex, education, marital status, age, and six months of history (April to September 2005): the **repayment status** of each month (−1 = paid on time, 1 = one month late, 2 = two months late, up to 9; the values −2 and 0 appear too and are not defined on the UCI page), the bill and the amount paid. The label: did the client default on the payment of October 2005? **6,636 did, 22.12%.**
- **The split:** 18,000 clients for training, 6,000 for validation and 6,000 for the exam, cut at random with the same 22.12% of bad clients in each part (a **stratified** split). The data has no date per client: everybody is the same six months. So a split by time, which a real lender must use (part 13), is not possible here; the page says so wherever it matters.

Two honest limits of the stand-in. These are consumers with credit cards, not shops asking for a business loan, and the year is 2005. What carries over is the method; the numbers would have to be measured again on Orbit Pay's own loans.

**The protected columns.** Sex, age and marital status describe who a person is, not how they handled credit; the US rules forbid a lender to hold sex or marital status against an applicant, and allow age only under conditions (part 12). Education is kept with them here. None of the four is an input of any model; they are kept aside for the fairness check (part 11). In the 30,000 clients: 60.4% female, 39.6% male; 32.1% under 30, 50.3% from 30 to 44, 17.6% aged 45 and over; 53.2% single, 45.5% married, 1.3% other.

### 2. Two kinds of model

A **black box** is a model whose decision a person cannot follow from its parts. Here it is LightGBM on the **19 raw columns** about credit use (the limit and the six statuses, bills and payments), 193 trees of up to 31 leaves: thousands of questions, each about one column, added up. It can be very accurate, and nobody can read it.

An **interpretable model** is one a person can read and check by hand. Three properties make a model readable:

- **Few inputs with a meaning.** Not "bill of July" and "bill of August" side by side, but **six readable inputs** made from the raw columns, each something a loan officer can say out loud: `delay_now` (months late on the latest bill), `worst_delay` (the worst delay of the six months), `months_late` (in how many of the six months the client was late), `limit` (the credit limit), `utilization` (the September bill divided by the limit: how much of the limit is in use) and `paid_share` (the September payment divided by the August bill, missing when nothing was owed).
- **Additive.** The decision is a sum of one part per input, so each input's part can be shown on its own, like the items of a receipt.
- **Monotone.** A better value never makes the decision worse: paying more of the last bill never costs points. A loan officer expects it, and a refused applicant can act on it.

A **scorecard** has all three: a table that gives points for the band each input falls in; the **score** is the sum of the points. It is one of the oldest kinds of credit model and still common in banks. A **monotone LightGBM** on the six inputs is a middle ground: monotone and built from readable inputs, but not additive (its trees can combine two inputs), so it is read through tools such as SHAP (part 10) rather than through a table.

An everyday picture: the black box is a chef who tastes and decides; the scorecard is a recipe card with amounts; the monotone LightGBM is a chef who promises that more sugar never makes the cake less sweet.

### 3. Bands and weight of evidence

The scorecard's first step cuts every input into a few **bands** (ranges of values treated as one), learned on the training clients by [`scorecard.py`](../../labs/151-a-model-that-must-explain-itself/scorecard.py)'s `make_bands()`:

1. **Fine cut:** an input with at most 12 different values gets one group per value (the months late); any other input is cut at its deciles, about ten groups of equal size.
2. **Monotone merge:** walking from small values to large, whenever a group's share of bad clients goes the wrong way compared with the group before it, the two are merged, and the check is repeated with the group before. This is the pool-adjacent-violators idea of 'Is 70% really 70%? Calibration'. The "right way" is the direction the lender expects: more delay, more risk; more limit, less risk.
3. **Size:** a band must hold at least 5% of the training clients, so its share of bad is not noise; a smaller one is merged with its closest neighbor.
4. **Missing:** a missing value gets a band of its own (here `paid_share` when nothing was owed: 1,942 training clients).

Each band then gets its **weight of evidence (WoE)**:

> WoE = ln(share of goods ÷ share of bads)

Read it as "the weight of evidence of a band is the natural log of the share of all good clients that fall in the band, divided by the share of all bad clients that fall in it". Above 0: the band holds more of the goods than of the bads, a safer band; below 0, a riskier one; 0, a band like the average.

**Worked, `delay_now` = 0** (not late on the latest bill). The training set has 14,018 good and 3,982 bad clients. The band holds 11,968 goods and 1,926 bads:

> share of goods = 11,968 ÷ 14,018 = 0.8538; share of bads = 1,926 ÷ 3,982 = 0.4837; WoE = ln(0.8538 ÷ 0.4837) = ln(1.7652) = **0.5682**

The lab adds 0.5 to every count first, so that a band with no bads cannot give ln(x ÷ 0) (the same trick as the belief of 'Likelihood and priors' that pulls small counts towards the average): 0.5683. The other two bands of `delay_now`: one month late, WoE −0.577; two or more months late, WoE **−2.068** (69.2% of them were bad).

Why WoE? It turns every band into one number on the scale of log-odds. The WoE of a band is the log-odds of good inside the band minus the log-odds of good overall, so a logistic regression on WoE columns (part 5) starts with weights near 1 in size, and every band of every input lives on the same scale. It also puts a missing value on that scale without guessing a number for it.

### 4. Information value: how much one input separates

The **information value (IV)** of an input adds up its bands:

> IV = Σ (share of goods − share of bads) × WoE

Read it as "the information value is the sum, over the bands, of the share of goods minus the share of bads, times the band's weight of evidence". Each term is 0 or above (the difference and the WoE always have the same sign), so IV is 0 for an input that tells nothing and grows with how well the input alone separates goods from bads.

**Worked, `delay_now`:** the three terms are 0.2103 + 0.0471 + 0.5968 = **0.8541** (0.854 with the 0.5 added). The first term: (0.8538 − 0.4837) × 0.5682 = 0.2103. The last band holds only 4.2% of the goods but 33.0% of the bads: it carries most of the value.

The six inputs (`scorecard_lab.py` part 2), with a common rule of thumb from Naeem Siddiqi's book *Credit Risk Scorecards* (below 0.02 not useful, 0.02 to 0.1 weak, 0.1 to 0.3 medium, above 0.3 strong):

| Input | IV | Strength | Bands |
|---|---|---|---|
| delay_now | 0.854 | strong | 3 |
| months_late | 0.827 | strong | 4 |
| worst_delay | 0.736 | strong | 3 |
| paid_share | 0.254 | medium | 5 (with "missing") |
| limit | 0.177 | medium | 8 |
| utilization | 0.058 | weak | 4 |

IV looks at one input at a time. It cannot see that `delay_now`, `months_late` and `worst_delay` tell much the same story, and an IV above about 0.5 is often a sign to check for a leak (an input that knows the answer). Here the strong ones are the client's own recent delays, which a lender really knows at the time of the application, so they stay.

### 5. From a logistic regression to points

The scorecard is a **logistic regression of "bad" on the WoE columns**: each client is described by the WoE of the band it falls in, one number per input. scikit-learn 1.10's `LogisticRegression(alpha=1e-4)` learned (`alpha` is the strength of the L2 price on the weights; 0.0001 is almost none):

> log-odds of bad = −1.2574 − 0.5980 × WoE(delay_now) − 0.1468 × WoE(worst_delay) − 0.3405 × WoE(months_late) − 0.4756 × WoE(limit) − 0.1461 × WoE(paid_share)

Every weight is below 0, as it must be: a higher WoE is a safer band, so it lowers the log-odds of bad. **`utilization` was dropped.** Its bands do move the right way on their own (18.2% bad up to 0.32 of the limit used, 28.9% above 0.98), but with the other five inputs in the model its weight came out **+0.009**, the wrong sign: once the delays, the limit and the paid share are known, it adds nothing, and its bands would all get the same points. The lab's rule (`fit_scorecard()` in [`models.py`](../../labs/151-a-model-that-must-explain-itself/models.py)): drop an input with a wrong-signed weight and fit again. A scorecard builder does the same, because a wrong sign is a points table nobody can defend.

**Points.** A common convention scales the log-odds into points: **600 points at odds of 50 good to 1 bad**, and **20 more points every time the odds double** (the **PDO**, points to double the odds). Two numbers do it:

> factor = PDO ÷ ln 2 = 20 ÷ 0.6931 = 28.8539       offset = 600 − factor × ln 50 = 600 − 28.8539 × 3.9120 = 487.123

> score = offset + factor × ln(odds of good)

Read them as "the factor is the points to double the odds divided by the natural log of 2; the offset is 600 minus the factor times the natural log of 50; the score is the offset plus the factor times the log-odds of good". Check: odds 50 give 487.123 + 28.8539 × 3.9120 = 600; odds 100 give 620. The log-odds of good is minus the log-odds of bad, so each input's band gets

> points = −factor × weight × WoE + (offset − factor × intercept) ÷ number of inputs

rounded to whole points (the constant part is shared out evenly over the five inputs: (487.123 + 28.8539 × 1.2574) ÷ 5 = 104.68). **Worked, `delay_now` = 0:** −28.8539 × (−0.5980) × 0.5683 + 104.68 = 9.81 + 104.68 = 114.49, so **114 points**.

**The scorecard** (`scorecard_lab.py` part 3; clients and bad rate on the training clients):

| Input | Band | Clients | Bad rate | WoE | Points |
|---|---|---|---|---|---|
| delay_now | 0 (not late) | 13,894 | 0.139 | +0.568 | **114** |
| | 1 month | 2,206 | 0.336 | −0.577 | 95 |
| | 2 to 8 months | 1,900 | 0.692 | −2.068 | 69 |
| worst_delay | 0 | 11,990 | 0.118 | +0.754 | 108 |
| | 1 | 1,002 | 0.250 | −0.164 | 104 |
| | 2 to 8 | 5,008 | 0.463 | −1.109 | 100 |
| months_late | 0 | 11,990 | 0.118 | +0.754 | 112 |
| | 1 | 2,647 | 0.303 | −0.425 | 101 |
| | 2 | 1,137 | 0.381 | −0.773 | 97 |
| | 3 to 6 | 2,226 | 0.599 | −1.660 | 88 |
| limit (NT$) | up to 30,000 | 2,465 | 0.357 | −0.668 | 96 |
| | 30,000 to 70,000 | 3,080 | 0.275 | −0.287 | 101 |
| | 70,000 to 100,000 | 1,947 | 0.252 | −0.169 | 102 |
| | 100,000 to 140,000 | 1,637 | 0.223 | −0.010 | 105 |
| | 140,000 to 210,000 | 3,503 | 0.180 | +0.261 | 108 |
| | 210,000 to 270,000 | 1,790 | 0.158 | +0.417 | 110 |
| | 270,000 to 360,000 | 2,089 | 0.150 | +0.473 | 111 |
| | above 360,000 | 1,489 | 0.119 | +0.743 | 115 |
| paid_share | up to 0.03 | 1,606 | 0.491 | −1.223 | 100 |
| | 0.03 to 0.35 | 9,634 | 0.214 | +0.046 | 105 |
| | 0.35 to 1 | 3,146 | 0.165 | +0.361 | 106 |
| | above 1 (paid more than the bill) | 1,672 | 0.100 | +0.938 | 109 |
| | missing (nothing owed) | 1,942 | 0.231 | −0.057 | 104 |

(A band "30,000 to 70,000" holds the values above 30,000 and up to 70,000.) Scores run from 453 to 558, median 541. The whole model fits on a page, and every number in it can be checked against the training counts.

**Worked, one client** (`scorecard_lab.py` part 3): two months late now, six months with a delay, a limit of NT$ 30,000, 6.6% of the last bill paid: 69 + 100 + 88 + 96 + 105 = **458 points**. Back to a chance:

> odds of good = e^((458 − 487.123) ÷ 28.8539) = e^(−1.0093) = 0.364; chance of bad = 1 ÷ (1 + 0.364) = **0.733**

The client was really bad.

### 6. Monotone constraints, and what each promise cost

LightGBM's `monotone_constraints` takes one number per input: **+1** (the prediction may only rise as the input grows, the others held fixed), **−1** (may only fall) or **0** (free). The lab gives the six inputs their expected directions: +1 for the three delays and `utilization`, −1 for `limit` and `paid_share`. Inside LightGBM, a split whose two sides would break the promise is refused, and the values of the leaves below it are kept inside bounds that hold the order. Its documentation describes three ways of doing it (`monotone_constraints_method`): `basic`, the default, "over-constrains the predictions"; `intermediate` and `advanced` constrain less and train a little slower. Here they reached validation AUCs of 0.7684, 0.7692 and 0.7693: a difference of 0.0009, so the lab keeps the default.

What did each promise cost? `scorecard_lab.py` part 4 trained the monotone model with one constraint freed at a time (validation AUC; all six constrained: **0.7684**; none: 0.7857):

| Constraint freed | AUC | Constraint kept alone | AUC |
|---|---|---|---|
| delay_now | 0.7682 | delay_now | 0.7847 |
| worst_delay | 0.7684 | worst_delay | 0.7854 |
| months_late | 0.7684 | months_late | 0.7854 |
| limit | 0.7696 | limit | 0.7846 |
| **utilization** | **0.7857** | **utilization** | **0.7765** |
| paid_share | 0.7759 | paid_share | 0.7857 |

Five promises cost almost nothing: the data already moves that way. One promise cost almost everything: `utilization`. The share of bad clients across its ten tenths (training) is **0.240**, 0.198, **0.145**, 0.146, 0.182, 0.223, 0.264, 0.284, 0.240, **0.289**: high for a card barely used, lowest at a few percent of the limit, high again near the limit. That is a **U-shape**, and no one-way promise can follow a U. The lesson: a monotone constraint is cheap when it matches the data and expensive when it fights a real pattern. The honest choices then are a business decision, not a statistical one: keep the promise and pay (here 0.017 of AUC), describe the pattern with two inputs that are each monotone (say, "uses almost none of the limit" and "share used"), or leave the input free and be ready to explain why a card used very little counts against an applicant. The scorecard, which dropped `utilization`, never faced the choice.

### 7. A ladder of clarity: where does the accuracy go?

Each step down the ladder gives up one thing (`scorecard_lab.py` parts 4 and 6; every LightGBM tuned on validation over 12 settings, 4 tree sizes times 3 leaf brakes, with early stopping; exam with 95% paired bootstrap ranges of the difference from the black box, 1,000 draws):

| Model | What it gives up | Validation AUC | Exam AUC | Exam minus black box |
|---|---|---|---|---|
| black box: LightGBM, 19 raw columns | nothing | 0.7903 | **0.7829** | |
| LightGBM, the six readable inputs | the raw detail | 0.7857 | 0.7764 | −0.0065 (−0.0127 to −0.0005) |
| six inputs, additive (stumps) | combinations of inputs | 0.7782 | 0.7697 | −0.0132 (−0.0198 to −0.0064) |
| six inputs, additive and monotone | shapes that go up and down | 0.7643 | 0.7616 | −0.0214 (−0.0294 to −0.0129) |
| monotone LightGBM, six inputs | shapes that go up and down | 0.7684 | 0.7652 | −0.0177 (−0.0258 to −0.0095) |
| scorecard: 5 inputs, 23 bands, whole points | fine steps | 0.7530 | **0.7616** | −0.0213 (−0.0306 to −0.0121) |

A **stump** is a tree with one question; a sum of stumps adds one step function per input, so it is additive like a scorecard, but with as many small steps as it likes (1,488 stumps here). Read the ladder from top to bottom: the readable inputs cost 0.0065, combinations of inputs another 0.0067, the monotone promise (mostly `utilization`) another 0.008, and the coarse bands nothing more on the exam (the scorecard and the additive monotone stumps both scored 0.7616). In Gini, the number a bank's risk committee reads: **0.5659** for the black box, **0.5305** for the monotone LightGBM, **0.5232** for the scorecard.

Every range against the black box lies below 0: the cost of clarity is real, not luck. Between the monotone LightGBM and the scorecard the data cannot decide: +0.0037 (−0.0015 to +0.0090). Training and scoring cost nothing that matters (part 7 of the script, medians of 3, LightGBM on 8 threads): the scorecard fit in 44.0 ms and scored 6,000 clients in 1.2 ms; the black box 347.6 ms and 17.1 ms; the monotone LightGBM 201.9 ms and 13.4 ms.

### 8. The cut-off is a business choice

A model gives a chance of bad; someone must decide where "yes" ends. The **cut-off** is that line: approve when the chance of bad is below it (for the scorecard: when the score is at or above a number of points). Sam's prices for the lab, assumptions and not measurements: a repaid loan earns **1** (its interest), a bad loan loses **4** (part of what was lent). The break-even of 'The threshold is a business decision':

> break-even chance = gain ÷ (gain + loss) = 1 ÷ (1 + 4) = 0.20

Read it as "approve while the expected gain, (1 − p) × 1, is larger than the expected loss, p × 4": at p = 0.2, 0.8 − 0.8 = 0. The lab chooses each model's cut-off on the validation clients by trying every cut-off and keeping the one with the highest profit per applicant (`best_cutoff()`); for the scorecard that was a chance of 0.2007, which is **528 points** (527 points stand for a chance of 0.2007, 528 for 0.1952). A **strategy table** shows what each line would do (validation):

| Approve at | Approval rate | Bad rate of the approved | Profit per applicant |
|---|---|---|---|
| 498 points | 84.4% | 14.80% | 0.2193 |
| 508 | 81.3% | 14.09% | 0.2403 |
| 518 | 74.3% | 12.56% | 0.2767 |
| **528** | **69.2%** | **11.75%** | **0.2857** |
| 538 | 60.7% | 10.82% | 0.2787 |
| 548 | 30.3% | 10.79% | 0.1393 |

The **approval rate** is the share of applicants approved; the **bad rate** is the share of bad clients among them. Between 538 and 548 points the approval rate halves: many clients share the best bands, so a scorecard moves in steps. This table, not one number, is what to show Sam: a lender who wants growth may accept 518 points; one who fears losses, 538.

**On the exam, at the cut-offs chosen on validation** (`scorecard_lab.py` part 6):

| Model | Approved | Bad rate of the approved | Profit per applicant |
|---|---|---|---|
| black box | 61.4% | 10.29% | **0.2980** |
| monotone LightGBM | 70.9% | 12.14% | 0.2787 |
| scorecard | 68.0% | 11.87% | 0.2763 |

The three approve different shares, so the fairest money comparison holds the approval rate fixed: approving the least risky **68.0%** of each model's ranking, the bad rate is 11.16% (black box), 11.67% (monotone LightGBM) and 11.87% (scorecard), and the profit 0.3005, 0.2830 and 0.2763. **Clarity costs 0.0242 per applicant, about 8% of the black box's profit**: on the 6,000 exam applicants, the interest of about 145 loans. That is the number to put in front of Sam and Ada together.

### 9. Calibration: are the chances honest?

A credit model's chance of bad is used as a chance: to price the loan, to set aside money for losses. All three are close on the exam, where 22.12% of the clients were bad:

| Model | Mean chance of bad | ECE (10 bins of equal size) | Brier score |
|---|---|---|---|
| black box | 0.2216 | 0.0140 | **0.1338** |
| monotone LightGBM | 0.2202 | 0.0195 | 0.1358 |
| scorecard | 0.2227 | **0.0113** | 0.1370 |

The scorecard's chances, read back from its rounded points, are the best calibrated; the black box ranks best, so its Brier score (which counts ranking and calibration together) is the lowest. All three learned on a training set with the same share of bad clients as the exam; on a later year with a different share, every one would need its calibration checked again ('Is 70% really 70%? Calibration').

### 10. Reason codes: why was this loan refused?

A **reason code** is one of the main reasons given to a refused applicant, in words, such as "too many months with a late payment". The US rules ask for the specific principal reasons (part 12); in practice lenders give up to four. Each model gives them its own way ([`reasons.py`](../../labs/151-a-model-that-must-explain-itself/reasons.py)).

**From the scorecard:** for each input, the **points lost** are the points of the input's best band minus the points the applicant got; the top three losses are the reasons. The official commentary to the US rule names two methods and accepts anything substantially similar: the points below the average of applicants who scored at or slightly above the cut-off, or below the average of all applicants. The lab computes "against the best band" (a common choice in practice) and "against the average of all applicants".

**From LightGBM: SHAP.** A **SHAP value** (Lundberg and Lee, 2017) splits one client's raw score, the log-odds of bad before the sigmoid, into one part per input, compared with the average client; the parts add up to (the client's raw score − the average raw score). 'Which features matter' explains how they are computed and what they measure; here they are only read. For trees there is an exact and fast algorithm, **TreeSHAP** (Lundberg and others, 2020), built into LightGBM (`predict(X, pred_contrib=True)`). The lab checked it against the `shap` library (version 0.54.1): the largest difference on 500 clients was **0**, and parts plus the average added up to the raw score within 1.1e-14. The reasons are the three inputs with the largest positive parts (the ones that pushed the risk up most). Note what a SHAP reason means: "worse than the average client", which is close to the second method of the US commentary.

**Three clients refused by all three models** (`reasons.py` part 3; 1,638 exam clients were refused by all three):

| Client | What the inputs say | Scorecard (points lost vs best band) | Monotone LightGBM (SHAP) | Black box (SHAP on raw columns) |
|---|---|---|---|---|
| 22387, bad | 2 months late now, late in 6 of 6 months, limit 170,000, paid 4% of the bill | delay_now −45, months_late −24, worst_delay −8 | delay_now, worst_delay, months_late | status_sep +1.547, status_aug +0.328, status_jul +0.208 |
| 10145, good | 1 month late now, late in 1 month, bill 0, nothing owed | delay_now −19, months_late −11, limit −7 | paid_share (missing), worst_delay, delay_now | bill_sep (value 0), paid_jun (value 0), paid_sep (value 0) |
| 24320, bad | not late now, worst 2 months, late in 2 months, limit 10,000 | limit −19, months_late −15, worst_delay −8 | worst_delay, limit, months_late | status_apr, limit, status_jul |

For client 22387 all three agree. Client 10145 shows the trouble with a black box: its top reasons are "September bill 0", "June payment 0", "September payment 0", true of the model and useless to the applicant, who owed nothing (a card not in use). A refusal letter cannot say "your bill was too small". The scorecard says "one month late on the latest bill" and "a month with a delay", which the applicant can check and act on.

**Two checks most teams skip.**

**Stability** (`reasons.py` part 5): each model was trained again on 5 bootstrap samples of the training clients (18,000 drawn from 18,000 with replacement), and the reasons of the same refused exam clients compared:

| Model | Same first reason | Of the three reasons, back again |
|---|---|---|
| scorecard | 90.0% (lowest of 5: 75.4%) | 94.9% |
| monotone LightGBM | 91.7% (74.7%) | 96.7% |
| black box, raw columns | 83.7% (79.3%) | **81.2%** |
| black box, parts added per family | 91.8% (88.6%) | 94.6% |

The black box's raw reasons wobble because six monthly columns of the same kind (six statuses, six bills, six payments) carry almost the same information, and each retrained model shares the credit among them differently: "status of August" and "status of July" trade places. Adding the SHAP parts of each **family** of columns (status, bill, paid, limit) makes them as stable as the scorecard's, and readable. A reason that changes when the model is retrained on the same kind of data cannot be the "principal reason" of a refusal.

**Monotonicity** (`reasons.py` part 6): for 1,000 exam clients, one input was moved step by step towards a better value (less delay, more limit, more paid) with everything else held fixed; the table counts the clients whose chance of bad went **up** somewhere along the way, at all / by more than 1 point of chance:

| Model | delay_now | limit | paid_share (or paid_sep) |
|---|---|---|---|
| scorecard | 0% / 0% | 0% / 0% | 0% / 0% |
| monotone LightGBM | 0% / 0% | 0% / 0% | 0% / 0% |
| LightGBM, six inputs, no constraint | 7.2% / 3.3% | 99.1% / 47.9% | 100% / 97.9% |
| black box (raw columns) | status_sep: 5.5% / 3.0% | 73.4% / 15.2% | paid_sep: 100% / 40.9% |

Without constraints, almost every client has some range where paying more of the bill raises the predicted risk, for 97.9% by more than a point. An applicant told "pay more and you will qualify" could pay more and be refused. The scorecard and the monotone LightGBM cannot do that, by construction, and the check confirms it.

### 11. A fairness check

None of the models was given sex, age, marital status or education. Is that enough? [`fairness.py`](../../labs/151-a-model-that-must-explain-itself/fairness.py) measured, for every group of the exam clients, the **approval rate**, its **ratio to the best-treated group**, the share of good clients refused (**good refused**, a false refusal) and the share of bad clients approved (**bad approved**), and the mean chance of bad against the true share. A few rows:

| Group | Clients | Really bad | Scorecard approved | Ratio | Good refused | Black box approved | Ratio | Good refused |
|---|---|---|---|---|---|---|---|---|
| female | 3,625 | 0.204 | 0.686 | 1.000 | 0.234 | 0.629 | 1.000 | 0.287 |
| male | 2,375 | 0.247 | 0.670 | 0.976 | 0.225 | 0.591 | 0.940 | 0.302 |
| under 30 | 1,913 | 0.227 | 0.645 | 0.911 | **0.267** | 0.571 | **0.880** | **0.340** |
| 30 to 44 | 3,020 | 0.206 | 0.708 | 1.000 | 0.208 | 0.649 | 1.000 | 0.263 |
| 45 and over | 1,067 | 0.253 | 0.661 | 0.933 | 0.233 | 0.590 | 0.908 | 0.297 |

How to read it:

- **Approval rates differ, though no model saw the groups.** The lowest ratio is 0.880 (the black box, clients under 30). The "four-fifths rule" of US employment rules (29 CFR 1607.4(D)) treats a ratio below 0.8 as evidence of adverse impact; lending analysts borrow it as a rough screen, not a legal test for credit. Every ratio here is above 0.8.
- **Equal approval is not the same as fair.** Men defaulted more often (24.7% against 20.4%). Different measures of fairness ask different things: equal approval rates (**demographic parity**), equal refusal rates among the good clients (**equal opportunity**), or chances that are equally honest in every group (**calibration within groups**). When the true shares of bad differ, a model cannot satisfy all of them at once (Kleinberg, Mullainathan and Raghavan, 2016). Here the scorecard's chances run a little high for women (0.217 against a true 0.204) and a little low for men (0.231 against 0.247), a gap of about two standard errors; young good clients are refused more often (26.7% against 20.8% at 30 to 44 for the scorecard, 34.0% against 26.3% for the black box). Which measure matters is a decision for the lender, the law and the people affected; the model team's job is to measure all of them and write them down.
- **Proxies.** A **proxy** is an input that carries information about a protected column. A LightGBM trained to guess the group from the inputs the models do see reached an AUC of **0.6143** for "female", **0.6593** for "under 30", 0.5895 for "45 and over" and 0.5802 for "married", leaning most on the credit limit. The median limit is NT$ 90,000 under 30 and 180,000 from 30 to 44. So **leaving a column out does not leave its information out**: a model can treat groups differently through their proxies. That is why the check is done on outcomes, by group, and why a lender keeps the protected columns (where the law allows collecting them) for testing, never for deciding.
- **And if the model is given the columns?** The black box retrained with sex, age, marital status and education scored the same exam AUC (0.7823 against 0.7829), and at the same number of approvals it approved fewer clients aged 45 and over (**0.590 → 0.542**) and more under 30 (0.571 → 0.611). It learned to use age, and used it against the older group, gaining nothing in accuracy. That is exactly what the rules of part 12 forbid.

### 12. What the rules ask (checked against the official texts; not legal advice)

What follows was checked on the official texts in December 2026. Laws change and apply differently to each lender; a real launch needs lawyers.

**United States: the Equal Credit Opportunity Act (ECOA) and its Regulation B** (12 CFR part 1002):

- **A notice with reasons.** A creditor must notify an applicant of the action taken within **30 days** after a completed application ([§ 1002.9(a)(1)](https://www.law.cornell.edu/cfr/text/12/1002.9)); a notice of adverse action (a refusal, for example) must contain "a statement of specific reasons", or the right to ask for one. The reasons "must be specific and indicate the principal reason(s)"; "statements that the adverse action was based on the creditor's internal standards or policies or that the applicant ... failed to achieve a qualifying score on the creditor's credit scoring system are insufficient" (§ 1002.9(b)(2)). Business credit has its own variant: for a business with gross revenues of $1 million or less the same rules apply with small changes (the action may be told orally, and the right to reasons may be disclosed at the application, § 1002.9(a)(3)). Orbit's sellers are such businesses.
- **How many reasons, and which.** The official commentary ([Supplement I](https://www.law.cornell.edu/cfr/text/12/appendix-Supplement_I_to_part_1002), comment 9(b)(2)): no number is mandated, but "disclosure of more than four reasons is not likely to be helpful"; the reasons "must relate to and accurately describe the factors actually considered or scored"; and for a scoring system it describes the two methods of part 10 and accepts any method "that produces results substantially similar".
- **Complex models are no excuse.** The Consumer Financial Protection Bureau's Circular 2022-03 (87 FR 35864, 14 June 2022) said creditors using complex algorithms must still give accurate, specific reasons, and that "a creditor's lack of understanding of its own methods is therefore not a cognizable defense". The CFPB withdrew that circular with 66 other guidance documents on 12 May 2025 (90 FR 20084); the regulation and its commentary above were not changed by that withdrawal.
- **What may not be used.** A creditor "shall not take a prohibited basis into account in any system of evaluating the creditworthiness of applicants" (§ 1002.6(b)(1); the prohibited bases include sex, marital status, race, color, religion, national origin and age). Age is the exception with conditions: an "empirically derived, demonstrably and statistically sound" scoring system may use it, "provided that the age of an elderly applicant is not assigned a negative factor or value" (§ 1002.6(b)(2)), elderly meaning 62 or older. The commentary adds that "neutral factors used in credit scoring systems could nonetheless be subject to challenge under the effects test": the proxies of part 11.

**European Union:**

- **The AI Act** (Regulation (EU) 2024/1689) lists as high-risk, in Annex III point 5(b), "AI systems intended to be used to evaluate the creditworthiness of natural persons or establish their credit score, with the exception of AI systems used for the purpose of detecting financial fraud". A **natural person** is a human being, not a company; a seller who trades as a sole trader is one. High-risk systems must meet requirements on data, documentation, logging, human oversight, accuracy and robustness (Chapter III). The [Digital Omnibus on AI](https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng) (Regulation (EU) 2026/1744) moved the date from which those requirements apply to Annex III systems from 2 August 2026 to **2 December 2027**. Article 86 gives a person affected by a decision based on such a system "the right to obtain from the deployer clear and meaningful explanations of the role of the AI system in the decision-making procedure and the main elements of the decision taken". [Text of the AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng).
- **The GDPR** ([Regulation (EU) 2016/679](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng)), Article 22: a person has "the right not to be subject to a decision based solely on automated processing, including profiling, which produces legal effects concerning him or her or similarly significantly affects him or her", with exceptions (a contract, a law, explicit consent) that still require "at least the right to obtain human intervention ..., to express his or her point of view and to contest the decision". The Court of Justice ruled in the SCHUFA case ([C-634/21](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:62021CJ0634), 7 December 2023) that computing a credit score is itself such a decision when a lender "draws strongly" on it. (A Commission proposal of 2025 that would reword Article 22, procedure 2025/0360(COD), was still awaiting a committee decision in the European Parliament in December 2026.)

**Banking supervision.** Banks must manage **model risk** (the harm from a model that is wrong or misused): independent validation, an inventory of models, documentation, monitoring. In the US the guidance was SR 11-7 (2011); [SR 26-2](https://www.federalreserve.gov/supervisionreg/srletters/SR2602.htm) of 17 April 2026 "supersedes and replaces" it. What a regulator asks for, in practice: the development data and target definition, the model and why it was chosen over the alternatives (this page's ladder), its performance with ranges, how reasons are produced, a fairness test, a validation by someone who did not build it, and the monitoring plan.

### 13. Designing a credit model: the answer to the interview question

**Data and target.** What does "bad" mean? A common choice, and the one in the EU banking rules (Article 178 of the [Capital Requirements Regulation](https://eur-lex.europa.eu/eli/reg/2013/575/oj/eng)), is **more than 90 days past due** (or unlikely to pay) within a **performance window** after the loan starts, often 12 months. Inputs come only from what is known on the day of the application (the leakage of 'Leakage: when the answer hides in the data'). For Orbit's sellers: months on the shop, sales and their trend, returns and complaints, late shipments, refunds paid, existing loans; never anything about who the owner is.

**Reject inference.** A lender only sees whether **approved** loans were repaid; the refused applicants have no label, so a model trained on the approved learns about a population that the old policy already filtered (a **sample selection bias**). **Reject inference** tries to fill that gap: give the refused applicants a likely label from the model (augmentation and "parceling" weight or assign them by score band), use outcomes from other lenders (a credit bureau), or, the cleanest and dearest, approve a small random share of applicants below the cut-off to learn what they really do. A new lender such as Orbit Pay has a cleaner start: its first loans can be approved more widely, on purpose, to learn.

**Validation over time.** Train on loans started before a date, test on loans started after it, with a gap as long as the performance window, as the rolling backtest of 'XGBoost, LightGBM and CatBoost' did for deliveries. This lab could only split at random, because the data has no dates: the exam here measures the same population, and a real lender's numbers on a later year will be worse.

**Choosing between clarity and accuracy.** Measure it as this page did: a ladder from the black box down to the scorecard, with bootstrap ranges and money. Then decide with the business and the compliance team. Here the cost was 0.021 of AUC and about 8% of the profit at the same approval rate; many lenders would take the scorecard or the monotone LightGBM and keep the black box as a **challenger**, a benchmark that says how much is left on the table. Cynthia Rudin's essay "Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead" (*Nature Machine Intelligence*, 2019) argues for that order: try the interpretable model first, and use a black box only if the measured gain is worth what is lost.

**Monitoring.** Every month: the approval rate, the bad rate by month of approval (a **vintage**), calibration, overrides by loan officers, the fairness table, and the **population stability index (PSI)** of the score:

> PSI = Σ (actual share − expected share) × ln(actual share ÷ expected share)

Read it as "the sum over score bands of today's share minus the share at development, times the log of their ratio": the same shape as the IV, comparing two populations instead of goods and bads. On ten bands of training scores, the exam clients gave **0.0023** (the same population); the exam clients with a limit of NT$ 50,000 or less, scored as if they were the new applicants, gave **2.6861**: 0% of them in the top three bands, where 35.9% of the training clients were. A common rule of thumb: below 0.1 stable, 0.1 to 0.25 watch, above 0.25 investigate.

**Documentation.** A development report with the target, the data and its time range, the bands and points (the table of part 5), the comparison with the alternatives, the reason code method, the fairness test, the validation, and the monitoring plan with its alarm levels: what a regulator, an auditor and the next engineer will read.

### Key terms

| Term | Meaning |
|---|---|
| **Credit scoring** | Putting a number on how likely an applicant is to repay, so that a lender can approve, refuse or price a loan |
| **Interpretable model** | A model a person can read and check by hand: few meaningful inputs, an additive form, a monotone direction for each input |
| **Black box** | A model whose decisions cannot be followed from its parts, such as hundreds of boosted trees on raw columns |
| **Scorecard** | A table of points for the band each input falls in; the score is the sum of the points |
| **Weight of evidence (WoE)** | ln(share of goods ÷ share of bads) of a band: above 0 a safer band, below 0 a riskier one |
| **Information value (IV)** | Σ (share of goods − share of bads) × WoE over an input's bands: how well the input alone separates goods from bads |
| **Points to double the odds (PDO)** | How many points are added when the odds of good double; with 600 points at odds 50:1 and PDO 20, factor 28.85 and offset 487.12 |
| **Monotonic constraint** | A promise built into a model that, with the other inputs fixed, the prediction moves only one way as an input grows (LightGBM's `monotone_constraints`) |
| **Cut-off** | The score or chance of bad at which a loan is refused; chosen by the business from the prices of the two mistakes |
| **Strategy table** | Approval rate, bad rate and profit for a range of cut-offs, to choose one with the business |
| **Reason code** | One of the main reasons given to a refused applicant, from the points lost (scorecard) or the largest SHAP parts (other models) |
| **Adverse action notice** | The written notice a US lender sends after refusing credit, with the specific principal reasons (Regulation B, § 1002.9) |
| **Regulator** | A public body that writes or enforces the rules a lender must follow and may ask to see and test its models |
| **Fairness check** | Measuring approval rates, error rates and calibration of a model for every protected group, and looking for proxies |
| **Proxy** | An allowed input that carries information about a protected column, such as the credit limit for age |
| **Reject inference** | Ways to correct a credit model for having labels only for the applicants that an earlier policy approved |
| **Population stability index (PSI)** | Σ (actual share − expected share) × ln(actual ÷ expected) over score bands: how far today's applicants moved from the development sample |

### Common mistakes

- Comparing the scorecard and the black box on AUC alone: the money at the same approval rate (0.2763 against 0.3005 per applicant) and the quality of the reasons are what the business decides on.
- Choosing the cut-off, the bands or the settings on the exam: here every choice was made on validation, and the exam was scored once.
- Keeping an input whose weight has the wrong sign because its IV looked fine: `utilization` had an IV of 0.058 and a weight of +0.009 next to the delays; its points would have said nothing, or the wrong thing.
- Putting a monotone constraint on an input with a real U-shape and not measuring it: the `utilization` promise alone cost 0.017 of validation AUC.
- Giving raw-column SHAP reasons to applicants: "September bill 0" is true of the model and useless to the person, and raw reasons came back only 81.2% of the time after retraining.
- Believing a model is fair because it never saw sex or age: the inputs guessed "under 30" with an AUC of 0.6593, and approval rates still differed by group.
- Adding the protected columns "because they are predictive": the black box gained nothing (0.7823 against 0.7829) and approved fewer clients aged 45 and over.
- Reporting one fairness number: approval rates, refusals among the good, and calibration by group can point different ways when the true shares of bad differ.
- Training only on approved loans and calling it the whole population: without reject inference or a random approval test, the model has never seen the applicants it will refuse.
- Testing a credit model with a random split when dates exist: a lender's population and economy change; split by time, with a gap as long as the performance window.

### Read more

- Naeem Siddiqi, *Credit Risk Scorecards: Developing and Implementing Intelligent Credit Scoring* (Wiley, 2006; second edition *Intelligent Credit Scoring*, 2017): bands, WoE, IV, points scaling, reject inference, monitoring.
- Cynthia Rudin, [*Stop explaining black box machine learning models for high stakes decisions and use interpretable models instead*](https://arxiv.org/abs/1811.10154), Nature Machine Intelligence 1, 2019.
- Scott Lundberg and Su-In Lee, [*A Unified Approach to Interpreting Model Predictions*](https://arxiv.org/abs/1705.07874), NeurIPS 2017 (SHAP); Scott Lundberg and others, [*From local explanations to global understanding with explainable AI for trees*](https://arxiv.org/abs/1905.04610), Nature Machine Intelligence 2020 (TreeSHAP); the [shap documentation](https://shap.readthedocs.io/en/latest/).
- Jon Kleinberg, Sendhil Mullainathan and Manish Raghavan, [*Inherent Trade-Offs in the Fair Determination of Risk Scores*](https://arxiv.org/abs/1609.05807), 2016.
- LightGBM's [*Parameters*](https://lightgbm.readthedocs.io/en/latest/Parameters.html): `monotone_constraints`, `monotone_constraints_method`, `monotone_penalty`.
- The rules: [12 CFR § 1002.9](https://www.law.cornell.edu/cfr/text/12/1002.9) and [§ 1002.6](https://www.law.cornell.edu/cfr/text/12/1002.6) with the [official commentary](https://www.law.cornell.edu/cfr/text/12/appendix-Supplement_I_to_part_1002); the [AI Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj/eng) (Annex III, Article 86); the [GDPR](https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng) (Article 22).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No database and no graphics card are needed.

This is a **Lab** iteration: you run experiments and read what they say. The scripts are in [`labs/151-a-model-that-must-explain-itself/`](../../labs/151-a-model-that-must-explain-itself/) (the folder of this page's experiments); each one explains itself at its top. [`credit_data.py`](../../labs/151-a-model-that-must-explain-itself/credit_data.py) loads the loans and makes the six readable inputs, [`scorecard.py`](../../labs/151-a-model-that-must-explain-itself/scorecard.py) is the scorecard (bands, WoE, IV, points, reasons) in a few pages, and [`models.py`](../../labs/151-a-model-that-must-explain-itself/models.py) builds every model the same way for the three scripts: the black box and the monotone LightGBM (**LightGBM**: gradient boosted trees; **monotone**: a model whose risk only moves one way as an input grows), the prices of a loan, and the cut-off. `OPENBLAS_NUM_THREADS=1` in front of each command keeps NumPy's matrix library on one thread; LightGBM is given 8 threads (a **thread** is one line of work inside a program).

### 1. Download the loans (1 min)

The data is a public file of OpenML (an open website of datasets for machine learning), dataset 42477: 30,000 credit card clients, license CC BY 4.0 at its source (UCI), no account needed. It goes into a folder that git ignores (`data/` is in `.gitignore`):

```bash
mkdir -p data/raw/credit-default
curl -L -o data/raw/credit-default/dataset_42477.pq \
    https://data.openml.org/datasets/0004/42477/dataset_42477.pq
ls -l data/raw/credit-default/
```

It should be 1,825,587 bytes. The file is data, not a program: the lab only reads it with pandas (`load_clients()` checks its 25 columns and 30,000 rows and stops with a message if they differ). Read the top of `credit_data.py` for what each column means.

### 2. Build the models and measure the cost (3 min)

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/scorecard_lab.py
```

It takes under a minute. What it printed on our server (shortened; the full output is in [`results.md`](../../labs/151-a-model-that-must-explain-itself/results.md)):

```
2. Bands, weight of evidence and information value (training clients)
   delay_now    IV 0.854 (strong), 3 bands: months late on the latest bill
   utilization  IV 0.058 (weak), 4 bands: share of the limit in use
3. The scorecard
   dropped (weight with the wrong sign): ['utilization']
     score 458; odds of good e^((458 - 487.123) / 28.8539) = 0.364; chance of bad 1 / (1 + 0.364) = 0.7329; really bad: 1
4. A ladder of clarity (validation clients; every LightGBM tuned on validation)
   black box: 19 raw columns          AUC 0.7903  (31 leaves, brake 400, 193 trees)
   monotone LightGBM (six inputs)     AUC 0.7684  (31 leaves, brake 400, 203 trees)
   scorecard (bands, points)          AUC 0.7530  (5 inputs, 23 bands)
6. The exam, once (6,000 clients; bootstrap 1,000 draws, seed 0)
   black box                AUC 0.7829 (0.7676 to 0.7977)  Gini 0.5659
   scorecard                AUC 0.7616 (0.7463 to 0.7775)  Gini 0.5232  minus black box -0.0213 (-0.0306 to -0.0121)
   at the same approval rate as the scorecard (68.0%): the least risky clients of each model
     black box          bad rate 11.16%, profit 0.3005
     scorecard          bad rate 11.87%, profit 0.2763
```

What to look at: the points table of part 3 (every band's points against its bad rate); the worked client; the cost of each monotone promise in part 4 and the U-shape of `utilization`; the strategy table of part 5; the exam table with its ranges; the PSI of part 8.

### 3. Read the reasons (3 min)

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/reasons.py
```

A **reason code** is one of the top reasons given to a refused applicant; a **SHAP value** is the part of one client's risk that one input is responsible for, compared with the average client. The script rebuilds the same models (same seeds, same numbers), checks LightGBM's own SHAP against the `shap` library, prints three refused clients with the reasons of each model, then trains every model again on 5 bootstrap samples (rows drawn with replacement) to see whether the reasons come back, and moves one input at a time towards a better value to see whether the risk ever goes up. Shortened:

```
   client id 10145 (really good); score 512
     scorecard              ['delay_now', 'months_late', 'limit']
     black box              ['bill_sep', 'paid_jun', 'paid_sep']
5. Stability: each model trained again on 5 bootstrap samples of the training clients
   scorecard              same first reason 90.0% (lowest 75.4%); of the three reasons, 94.9% come back (lowest 89.0%)
   black box              same first reason 83.7% (lowest 79.3%); of the three reasons, 81.2% come back (lowest 75.9%)
   black box, families    same first reason 91.8% (lowest 88.6%); of the three reasons, 94.6% come back (lowest 93.2%)
```

Write, for client 22387 (section 3 of the output), the three reasons you would put in a refusal letter, in plain words, from the scorecard's points lost. Compare with the model answer of interview question 3.

### 4. The fairness check (2 min)

```bash
OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/fairness.py
```

It prints, for each model and each **group** (the clients who share one value of sex, age band or marital status), the approval rate, its ratio to the best-treated group, the share of good clients refused and of bad clients approved, and the mean chance against the true share; then how well the inputs guess each group (**proxies**: allowed inputs that carry information about a protected column), and what happens when the black box is given the protected columns. Find the group with the lowest ratio for each model, and the line `approval by age` at the end.

### What you built

- A credit scorecard written by hand in a few pages: monotone bands, WoE, IV, a logistic regression on WoE, points at 600 for odds of 50:1 with 20 points to double, and reason codes by two methods: [`scorecard.py`](../../labs/151-a-model-that-must-explain-itself/scorecard.py)
- A black box and a monotone LightGBM tuned on validation, a ladder of clarity, a strategy table, the exam once with paired bootstrap ranges, calibration, timings and the PSI: [`scorecard_lab.py`](../../labs/151-a-model-that-must-explain-itself/scorecard_lab.py), [`models.py`](../../labs/151-a-model-that-must-explain-itself/models.py), [`credit_data.py`](../../labs/151-a-model-that-must-explain-itself/credit_data.py)
- Reason codes from points and from SHAP, checked for stability and monotonicity: [`reasons.py`](../../labs/151-a-model-that-must-explain-itself/reasons.py); a fairness check with proxies: [`fairness.py`](../../labs/151-a-model-that-must-explain-itself/fairness.py); every number in [`results.md`](../../labs/151-a-model-that-must-explain-itself/results.md)
- An answer for Ada and Sam: "On public loans, a scorecard anyone can read ranks a little worse than a black box (AUC 0.7616 against 0.7829, Gini 0.523 against 0.566) and earns about 8% less at the same approval rate. In exchange its reasons are the inputs a seller can check, they come back when the model is retrained, and a better value never costs points; the black box's raw reasons can say 'your bill was too small'. No model saw sex or age, yet approval rates still differ by group through proxies such as the credit limit, so we will test outcomes by group every month. For a regulator we would show the points table, this comparison, the reason method, the fairness test and the monitoring plan."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **good** client paid, a **bad** one defaulted; a **band** is a range of one input; **WoE** (weight of evidence) is ln(share of goods ÷ share of bads) of a band; a **scorecard** gives points per band, and the score is their sum; **SHAP** splits one client's risk into a part per input; a **cut-off** is the line between approve and refuse.

**1.** The band `delay_now` = 0 holds 11,968 of the 14,018 good training clients (0.8538) and 1,926 of the 3,982 bad ones (0.4837). What is its weight of evidence?

- A. −0.5682
- B. 0.3701
- C. 0.4837
- D. 0.5682

**Your answer:**

**2.** `utilization` had an IV of 0.058 and a bad rate that rose from 0.182 to 0.289 across its bands, yet the scorecard dropped it. Why?

- A. Every input with an IV below 0.1 is always dropped
- B. It had missing values
- C. In the logistic regression next to the other inputs, its weight came out with the wrong sign (+0.009): once the delays, the limit and the paid share are known, it adds nothing, and its bands would get the same points
- D. It is a protected column

**Your answer:**

**3.** The points are scaled to 600 at odds of 50:1 with 20 points to double the odds (factor 28.8539, offset 487.123). A client scored 458. Roughly what chance of bad does that stand for?

- A. 0.27
- B. 0.73
- C. 0.86
- D. 0.98

**Your answer:**

**4.** The monotone LightGBM had a validation AUC of 0.7684. Freeing one constraint gave back almost all of the 0.7857 of the free model. Which one, and why?

- A. `delay_now`, because delays are not monotone
- B. `utilization`: its share of bad clients is high for a card barely used, lowest at a few percent of the limit and high again near the limit, a U-shape that no one-way promise can follow
- C. `limit`, because the bank sets limits by hand
- D. `paid_share`, because it has missing values

**Your answer:**

**5.** With a repaid loan earning 1 and a bad loan losing 4, why does a chance of bad of 0.20 mark the break-even, and what did the scorecard's cut-off become?

- A. At p = 0.2 the expected gain 0.8 × 1 equals the expected loss 0.2 × 4; the profit-maximizing cut-off on validation was a chance of 0.2007, which is 528 points or more to be approved
- B. Because 20% of the clients are bad; the cut-off was 600 points
- C. Because the law sets 20%; the cut-off was 500 points
- D. Because it gives the highest AUC; the cut-off was 558 points

**Your answer:**

**6.** What did clarity cost on the exam?

- A. Nothing: the scorecard and the black box scored the same
- B. The scorecard's AUC was 0.7616 against 0.7829 (paired range −0.0306 to −0.0121, entirely below 0, so real), and at the same approval rate of 68.0% it earned 0.2763 per applicant against 0.3005, about 8% less
- C. The scorecard was better than the black box on every measure
- D. The range held 0, so the cost cannot be measured

**Your answer:**

**7.** How does the scorecard choose the three reasons for a refused client such as 22387?

- A. The inputs where the client lost the most points against the best band (delay_now −45, months_late −24, worst_delay −8); the US commentary also accepts points below the average of all applicants
- B. The inputs where the client got the most points
- C. The inputs with the largest weights in the regression, the same for every client
- D. Three inputs chosen at random among those below average

**Your answer:**

**8.** For client 22387 the black box's SHAP value of `status_sep` was +1.547. What does it mean?

- A. The client's chance of bad is 1.547
- B. `status_sep` is the most important input over all clients
- C. `status_sep` has a weight of 1.547 in a regression
- D. This input raised the client's raw score (the log-odds of bad) by 1.547 compared with the average client; the parts of all inputs add up to the raw score minus the average

**Your answer:**

**9.** After retraining on bootstrap samples, the black box's raw-column reasons came back 81.2% of the time, but 94.6% once the SHAP parts were added per family of columns. Why?

- A. SHAP is random
- B. The black box is not calibrated
- C. Five bootstrap samples are too few to measure anything
- D. Six monthly columns of the same kind carry almost the same information, so each retrained model shares the credit among them differently ("status of August" and "status of July" trade places); added per family, the reason is stable and readable

**Your answer:**

**10.** No model saw sex or age. Inputs the models do see guessed "under 30" with an AUC of 0.6593, and a black box given the protected columns had the same AUC (0.7823 against 0.7829) but approved fewer clients aged 45 and over (0.590 to 0.542). What follows?

- A. Give the model the protected columns, since accuracy did not fall
- B. Leaving the columns out proves the model is fair
- C. Leaving the columns out is not enough: allowed inputs such as the credit limit carry group information (proxies), so fairness is checked on outcomes by group; and the model that saw age used it against older applicants for no gain, which is what the rules forbid
- D. Proxies matter only for linear models, not for trees

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Scorecard:** a table of points per band of each input; the score is the sum.
- **WoE and IV:** the weight of evidence of a band, ln(share of goods ÷ share of bads), and the information value of an input, the sum of (share of goods − share of bads) × WoE.
- **Reason code:** one of the main reasons given to a refused applicant.
- **Monotone constraint:** a promise that the prediction moves only one way as an input grows.

### Machine learning engineering

**1. Design a credit scoring model for a bank. How do you balance accuracy and interpretability?**

*Target and data, the split by time, reject inference, a ladder from black box to scorecard with ranges and money, reasons, fairness, the rules, monitoring, documentation, and what you measured.*

**2. What are weight of evidence and information value, and how do you build a scorecard from them?**

*Bands that move one way, WoE per band, IV per input, logistic regression on WoE, wrong signs, points scaling with PDO.*

**3. How do you give a refused applicant the reasons, from a scorecard and from a gradient boosted model?**

*Points lost against the best band or the average, SHAP parts, grouping correlated columns, stability, monotonicity, what the rules ask.*

**4. How do monotonic constraints work in gradient boosting, and when do they cost accuracy?**

*What LightGBM enforces at a split, the three methods, cheap when the data agrees, expensive on a U-shape, measure one at a time.*

**5. How do you check a credit model for fairness? Is removing the protected attributes enough?**

*Approval rates and their ratio, error rates by group, calibration by group, proxies, the trade-off between definitions, what happened when the model was given age.*

**6. What is reject inference, and why does a credit model need it?**

*Labels only for approved loans, selection bias, augmentation, parceling, bureau data, a random approval test.*

**7. How do you monitor a scorecard after launch?**

*PSI and its rule of thumb, vintages, calibration, overrides, fairness, when to rebuild.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 162 | Interpretability against accuracy: how do you trade them, in banks and under regulators? | Theory parts 2 (two kinds of model), 6 (what each monotone promise cost), 7 (the ladder of clarity), 8 (the cost in money), 10 (reasons and their checks) and 12 (what regulators ask); model answers of interview questions 1 and 3 |
| ML 382 | Design a credit scoring system. | Theory parts 1, 3 to 5 (bands, WoE, IV, points), 8 (cut-off), 11 (fairness) and 13 (target, reject inference, validation over time, monitoring, documentation); model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 151 | [A model that must explain itself](phase-13-trees-and-boosting/151-a-model-that-must-explain-itself.md) | Lab | 7/10 | 9/10 | 2027-07-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 to 4 of the practice (put the next free number in the first column):

```
| N | 151 · A model that must explain itself | Credit model on 30,000 public loans (OpenML 42477): black box LightGBM (19 raw columns) vs monotone LightGBM (6 readable inputs) vs scorecard (5 inputs, 23 bands, 600 at 50:1, PDO 20); exam once, 6,000 clients | exam AUC 0.7829 / 0.7652 / 0.7616 (Gini 0.566 / 0.531 / 0.523); scorecard - black box -0.0213 (-0.0306 to -0.0121); profit at 68% approval 0.3005 vs 0.2763 per applicant (-8%); reasons back after retraining: black box raw 81.2%, scorecard 94.9% | scorecard fit 44 ms, black box 348 ms (8 threads) | `OPENBLAS_NUM_THREADS=1 uv run python labs/151-a-model-that-must-explain-itself/scorecard_lab.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 151: A model that must explain itself"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 8: "`monotone_constraints=[1, 0, -1]`: the chance of late may only rise with the distance and only fall as the promise grows"; 0 leaves the weight free. It gave a backtest AUC of 0.6194 and, on the exam, 0.6032, the best boosted model, still far below the logistic regression. On this page the same setting holds the credit model's six inputs.
*Why not the others:* A: the constraint says nothing about the order of the questions. B: 0 means "free", not "dropped". D: it is a setting of one training, not a schedule.

**2. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 10: "A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning, and its weight on `promised_days` carried the summer." 21.3% of the exam orders lay below the training range's 5th percentile.
*Why not the others:* A: trees split whole numbers like any other. B: trees need no scaling ('A decision tree: the best question'). C: the exam was opened once, after training.

**3. D.** Taught in 'XGBoost, LightGBM and CatBoost', theory part 8: "leaves of at least 1,000 orders gave the best single change (0.6222), 3,000 was too many (fold 1 has only 11,064 orders)". This page's grid tries 20, 100 and 400 for the credit models, and 400 won for both LightGBM models.
*Why not the others:* A: the number of trees is `n_estimators`, chosen by early stopping. B: the share of rows per tree is `subsample`. C: the bins are `max_bin`.

**4. A.** Taught in 'Is 70% really 70%? Calibration', theory part 7: "Below 1 it pulls the log-odds towards 0, so every probability towards the middle: the cure for a model that is too sure"; an order given 0.65 became 0.222. For a > 0 the transform keeps the order, so the AUC stays the same.
*Why not the others:* B: that is a slope above 1, for a model that is too shy. C: moving every probability is the job of b, the shift. D: Platt never swaps two orders.

**5. B.** Taught in 'What the weights mean', theory part 2: "The odds ratio is the same everywhere; the change in probability is largest near 0.5, where the S of the sigmoid is steepest, and small near 0 or 1." A scorecard lives on the same log-odds scale: 20 points always double the odds, whatever the chance they start from.
*Why not the others:* A: the model's weight is the same for every order. C: the numbers are exact (0.02 → odds 0.02041 × 1.0882 = 0.02221 → 0.0217). D: a logistic regression has one weight per input for everybody.

**6. B.** Taught in 'Logistic regression by hand', theory part 8: "The weight never stops growing ... the loss has no bottom", and scikit-learn with `alpha=0` "stopped after 16 rounds at a weight of 30.87, without any warning", while the default penalty gave 0.77. On this page, a band with no bad clients would give WoE = ln(x ÷ 0); the 0.5 added to every count, and the small penalty `alpha=1e-4`, keep every number finite.
*Why not the others:* A: there is no bottom to settle in. C: easy data make the weight grow, not vanish. D: it trains and stops at a step limit or a tolerance.

**7. A.** Taught in 'Likelihood and priors', theory part 7: the prior Beta(1.35, 18.65) is "a seller is like an average seller, worth 20 orders of evidence"; one order on time gives 1.35 ÷ 21 = 0.065, "almost the shop's average", while 112 orders give 1.35 ÷ 132 = 0.010. The WoE of this page adds 0.5 to every count for the same reason.
*Why not the others:* B: the ranking is by the estimate, not the count. C: the plain share is 0 for both. D: nothing about fraud is involved.

**8. C.** Taught in 'An honest exam: validation', theory part 3: "**Stratified** folds keep the share of each class the same in every fold"; with `KFold`, 116 of 200 splits of 1,000 orders had a fold with 0 or 1 late order, with `StratifiedKFold` none. This page's split uses `train_test_split(..., stratify=...)`: each part has exactly 22.12% bad clients.
*Why not the others:* A: speed is the same. B: cutting by time is a different split. D: duplicates are not touched.

**9. C.** Taught in 'The threshold is a business decision', theory part 8: "Between a miss of R$ 60 and R$ 100 the hindsight best goes from 92 calls to 4,640 calls. When the cost curve is flat and bumpy, a small change of a price moves the best point far. Show Sam this table, not one number." This page's strategy table of cut-offs follows that advice.
*Why not the others:* A: the table shows they matter a lot. B: calling everybody lost R$ 49,335 at the agreed prices. D: the model stays the same; only the line moves.

**10. B.** Taught in 'ROC-AUC by hand', theory part 8: "Any change that keeps the order of the scores keeps every pair won or lost, so the AUC cannot move", and "a calibration check before anybody uses the probabilities as probabilities". This page reports ECE and Brier score next to AUC for that reason, and the scorecard's AUC is the same whether it is computed from the points or from the chances.
*Why not the others:* A: the AUC was right; it does not see the change. C: halving made the probabilities worse (log loss up), not better. D: AUC covers every threshold at once.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory part 3: WoE = ln(0.8538 ÷ 0.4837) = ln(1.7652) = 0.5682 (0.5683 with 0.5 added to every count). Above 0: a band with more of the goods than of the bads.
*Why not the others:* A: −0.5682 has the wrong sign, the WoE of the band if goods and bads were swapped. B: 0.3701 is the difference of the shares, 0.8538 − 0.4837, one factor of the IV term, not the WoE. C: 0.4837 is the share of bads alone.

**2. C.** Theory part 5: the weight of `utilization` came out +0.009; with WoE = ln(goods ÷ bads), every weight of a model of "bad" must be below 0. The rule of `fit_scorecard()` drops it and fits again.
*Why not the others:* A: IV 0.058 is "weak", not useless; the rule is about the sign next to the other inputs. B: `utilization` has no missing values; `paid_share` has. D: the protected columns are sex, age, marital status and education.

**3. B.** Theory part 5: odds of good = e^((458 − 487.123) ÷ 28.8539) = e^(−1.0093) = 0.364, so the chance of bad is 1 ÷ 1.364 = 0.733. The client was really bad.
*Why not the others:* A: 0.27 is the chance of good. C and D: they would need fewer points (about 435 and 375).

**4. B.** Theory part 6: freeing `utilization` gave 0.7857; its ten tenths have bad shares 0.240, 0.198, 0.145, ..., 0.289. The other promises cost almost nothing (freeing `delay_now` gave 0.7682).
*Why not the others:* A: freeing `delay_now` changed nothing; delays do move one way. C: freeing `limit` gave 0.7696. D: freeing `paid_share` gave 0.7759, and its missing values have their own band.

**5. A.** Theory part 8: break-even = gain ÷ (gain + loss) = 1 ÷ 5 = 0.2; `best_cutoff()` on validation found 0.2007, approving 69.2% with a bad rate of 11.75%; 527 points stand for 0.2007, so the card approves at 528 points or more.
*Why not the others:* B: the share of bad clients (22.12%) is not the break-even, and 600 points stand for odds of 50:1. C: no law sets a cut-off; it is a business choice. D: AUC does not depend on the cut-off, and 558 is the best possible score.

**6. B.** Theory parts 7 and 8: AUC −0.0213 (−0.0306 to −0.0121); at 68.0% approval, bad rate 11.87% against 11.16% and profit 0.2763 against 0.3005 (0.0242 less, about 8%).
*Why not the others:* A: the range lies below 0. C: the scorecard was better calibrated (ECE 0.0113) but ranked worse. D: the range of the difference with the black box does not hold 0; the one between the scorecard and the monotone LightGBM does.

**7. A.** Theory part 10: points lost = the best band's points minus the client's points; for 22387: delay_now 114 − 69 = 45, months_late 112 − 88 = 24, worst_delay 108 − 100 = 8. Regulation B's commentary describes comparisons with the average points and accepts methods with substantially similar results.
*Why not the others:* B: the inputs that earned the most points are the client's strengths, not reasons to refuse. C: reasons must be about this applicant's own values. D: nothing is random.

**8. D.** Theory part 10: SHAP parts are in log-odds, against the average client; the lab checked that the parts plus the expected value equal the raw score within 1.1e-14.
*Why not the others:* A: a chance cannot be above 1; the part is in log-odds. B: an importance over all clients is a different summary ('Which features matter'). C: a tree model has no weights; the part is for this client only.

**9. D.** Theory part 10: raw reasons came back 81.2% of the time, per family 94.6%, the scorecard's 94.9%.
*Why not the others:* A: TreeSHAP is exact and gave the same values as the `shap` library. B: calibration has nothing to do with which input gets the credit. C: the five samples agreed with each other (lowest 75.9% for raw reasons), and the gap between raw and family reasons was large every time.

**10. C.** Theory part 11: proxies (AUC 0.6593 for "under 30", median limit NT$ 90,000 against 180,000) let groups be treated differently without the column; given age, the model approved fewer older clients for no gain in AUC; Regulation B forbids prohibited bases and allows age only if elderly applicants (62 or older) are not scored down.
*Why not the others:* A: the model used age against a group and gained nothing; the rules forbid it. B: approval rates still differed by group. D: trees find proxies as easily as lines do; the guesser here was LightGBM.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Design a credit scoring model for a bank. How do you balance accuracy and interpretability?

- **Clarify:** product (card, personal loan, small-business loan), decision (approve/decline, limit, price), volume and latency, jurisdictions (they decide the rules), what "bad" costs.
- **Target:** e.g. **90+ days past due within 12 months** (CRR Art. 178 default definition in the EU); fix the **observation date** and the **performance window**; inputs only as of the application date (no leakage).
- **Data:** application data, bureau data, internal behavior (for Orbit's sellers: tenure, sales and trend, returns, refunds, late shipments, existing loans). Protected attributes kept out of the model and kept for testing where lawful.
- **Sample bias:** labels exist only for approved loans: **reject inference** (augmentation, parceling, bureau outcomes of declined applicants, or a small random approval test); new lenders can approve more widely at first to learn.
- **Validation:** **out-of-time** split with a gap equal to the performance window; rolling backtests; bootstrap ranges; calibration (ECE, Brier); business metrics: approval rate, bad rate, profit at the chosen cut-off (a **strategy table**).
- **The balance, measured:** build a **ladder**: black box (GBM on raw features) → GBM on readable features → additive → monotone → **scorecard** (WoE bands, logistic regression, points with PDO). On public loans: AUC 0.7829 → 0.7616 (Gini 0.566 → 0.523), paired range −0.031 to −0.012; profit at equal approval −8%. Most of the gap came from readable features and one U-shaped feature fighting its monotone constraint.
- **Decide with the business and compliance:** scorecard or monotone GBM as the champion; black box as **challenger/benchmark**; or a constrained GBM with **SHAP reason codes**, grouped by feature family, with stability and monotonicity tests, if the extra profit justifies the governance.
- **Explainability requirements:** adverse action reasons (ECOA/Reg B § 1002.9: specific principal reasons, ~4), EU AI Act Annex III 5(b) high-risk (applies to Annex III from 2 Dec 2027 after Regulation 2026/1744; Art. 86 explanations), GDPR Art. 22 (human intervention, contest; SCHUFA C-634/21).
- **Fairness:** approval and error rates, calibration by group, **adverse impact ratio**, proxy analysis; no prohibited basis as input; document the trade-offs between definitions.
- **Monitoring and governance:** PSI of score and inputs (0.1/0.25), vintage bad rates, calibration drift, overrides, fairness monthly; independent validation and model risk management (SR 26-2 in the US); a development report.

#### 2. What are weight of evidence and information value, and how do you build a scorecard from them?

- **Binning (coarse classing):** fine bins (deciles or each value), then merge to **monotone** bad rates in the expected direction (pool adjacent violators), each bin ≥ 5% of rows, a separate bin for missing/special values.
- **WoE** = ln(%good ÷ %bad) per bin (smooth zero counts). Example: not late now: ln(0.8538 ÷ 0.4837) = 0.568; two or more months late: −2.07.
- **IV** = Σ (%good − %bad) × WoE; rule of thumb <0.02 useless, 0.02–0.1 weak, 0.1–0.3 medium, >0.3 strong; very high IV → check for leakage. Ours: delay now 0.854, utilization 0.058.
- **Model:** logistic regression on WoE columns; all coefficients must have the same sign (negative for P(bad) with this WoE); drop or rebin inputs with wrong signs (utilization: +0.009 next to delays); check correlation between inputs.
- **Scaling:** score = offset + factor × ln(odds good), factor = PDO/ln 2 (28.85 for PDO 20), offset = 600 − factor × ln 50 (487.12); points per bin = −factor × β × WoE + (offset − factor × α)/n, rounded. Result: a one-page table (ours: 5 inputs, 23 bins, 453–558 points).
- **Validate:** AUC/Gini, KS, calibration, stability (PSI), and that points are monotone.

#### 3. How do you give a refused applicant the reasons, from a scorecard and from a gradient boosted model?

- **Scorecard:** for each characteristic, **points lost** = max points − applicant's points (or average points of all applicants, or of applicants near the cut-off: the methods in the Reg B commentary 9(b)(2)-5); report the top 3–4, mapped to plain-language reason statements. Client 22387: "two or more months late on your latest payment; late payments in several of the last six months; the worst delay in the last six months".
- **GBM:** **TreeSHAP** contributions in log-odds relative to the average applicant (LightGBM `pred_contrib=True`, matches `shap` exactly); take the largest positive contributions; **group correlated features** (all monthly statuses as "payment history") before ranking; map groups to reason statements.
- **Checks:** **stability** (retrain on bootstrap samples: raw SHAP reasons 81.2% back vs 94.6% grouped vs 94.9% scorecard), **monotonicity** (no applicant gets worse by improving an input: unconstrained GBM failed for 97.9% on share of bill paid; monotone GBM and scorecard 0%), **actionability** (avoid reasons like "bill too small"), consistency with the factors actually used.
- **Rules:** ECOA/Reg B: specific principal reasons, "internal standards" or "failed to reach a score" are insufficient; complex models are not an excuse. EU: AI Act Art. 86, GDPR Art. 22.

#### 4. How do monotonic constraints work in gradient boosting, and when do they cost accuracy?

- **What:** for feature j with constraint +1, f(x) is non-decreasing in x_j with others fixed (−1: non-increasing). LightGBM `monotone_constraints`, XGBoost `monotone_constraints`, CatBoost `monotone_constraints`.
- **How (LightGBM):** splits that violate the order are rejected and leaf values are bounded so that descendants stay ordered; `monotone_constraints_method` `basic` (default, over-constrains), `intermediate`, `advanced` (less constraining, slower); `monotone_penalty` discourages monotone splits near the root. Ours: 0.7684 / 0.7692 / 0.7693.
- **Cost:** near zero where the true relation is monotone (each of five constraints alone cost < 0.002), large where it is not: utilization's **U-shape** cost 0.017 AUC. Measure one constraint at a time.
- **Options when it costs:** re-engineer the feature into monotone pieces (inactive flag + utilization among active), leave it free and justify it, or accept the cost.
- **Why use them:** reason codes that make sense, robustness out of range, regulator and business expectations, fewer spurious wiggles.

#### 5. How do you check a credit model for fairness? Is removing the protected attributes enough?

- **Measure by group:** approval rate and **adverse impact ratio** (four-fifths screen from US employment rules, 29 CFR 1607.4(D)), false refusal rate among goods (**equal opportunity**), approval rate among bads, **calibration within groups**, and score distributions; with bootstrap ranges.
- **Definitions conflict** when base rates differ (Kleinberg, Mullainathan, Raghavan 2016): men defaulted 24.7% vs women 20.4%; the scorecard slightly over-predicted women (0.217 vs 0.204) and under-predicted men; young good applicants were refused more (26.7% vs 20.8%).
- **Unawareness is not enough:** **proxies** (inputs guessed "under 30" with AUC 0.66, mostly via credit limit); US law's effects test (disparate impact) applies to neutral factors.
- **Don't add protected attributes:** the black box given age/sex gained nothing (0.7823 vs 0.7829) and approved fewer 45+ applicants (0.590 → 0.542). Reg B forbids prohibited bases; age only in sound scoring systems without negative value for the elderly (62+).
- **Mitigation:** remove or transform proxies with little business justification, search for a **less discriminatory alternative** with similar accuracy, adjust cut-offs only where lawful, document and monitor monthly.

#### 6. What is reject inference, and why does a credit model need it?

- **Problem:** outcomes are observed only for **accepted** applicants (through-the-door population ≠ booked population): **selection bias**; the model is used on everyone who applies, including the kind it never saw.
- **Methods:** **augmentation** (reweight accepts by inverse probability of acceptance), **parceling / fuzzy augmentation** (assign rejects a probability of bad by score band, often inflated), **hard cut-off** labeling, **bureau performance** of rejects who got credit elsewhere, and the cleanest: a **random acceptance test** below the cut-off (costly, small).
- **Caveat:** most methods add assumptions, not information; evaluate on later, truly observed outcomes. A new lender can learn cheaply by approving more widely at first.

#### 7. How do you monitor a scorecard after launch?

- **Population:** **PSI** of the score and **CSI** (the same per input) against the development sample; PSI = Σ (a − e) ln(a/e); <0.1 stable, 0.1–0.25 watch, >0.25 investigate. Ours: 0.0023 same population vs 2.69 for a shifted one.
- **Performance:** vintage curves of bad rate by approval month, AUC/Gini and calibration once outcomes mature (lagged labels), approval rate, override rate and their outcomes.
- **Fairness and reasons:** the group table monthly; distribution of reason codes (a sudden change means drift or a bug).
- **Action:** alarms with levels, recalibration (shift of the intercept) for prior shift, rebuild when ranking decays; every change through validation and a decision record.

---

<!-- nav:start -->
**Previous:** [150 · Which features matter](150-which-features-matter.md) · **Next:** [152 · Stacking and blending](152-stacking-and-blending.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 12 iterations)
<!-- nav:end -->
