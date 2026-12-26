# 101 · Leakage: when the answer hides in the data

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** plant three leaks in the late-delivery data on purpose, watch them make the model look wonderful, and catch every one of them with a fixed checklist. Leak 1 is a column filled in after the parcel arrived (the day the shop sent the review form): the exam AUC jumps from 0.7343 to **0.9948**, and Leo's list of 930 orders catches **661** late orders instead of 76. Leak 2 is a statistic computed on all orders before the split (each seller's late share, the exam's answers included): **0.8045**. Leak 3 is the same sellers and customers on both sides of a random split, with their ids as inputs: +0.05 of AUC on its own exam. All three together: **0.9826**, with 850 of the 930 calls right. Then see the leaky model on the day of use (on the spring months it falls to **0.5202**, a coin), run the seven checks of the checklist (each catches its leak, with a number), and finish where an honest model must: 0.7343.

**You will learn:** what leakage is, in the words of the phase's paper (information about the target that should not be legitimately available), and its two families: leaking features and leaking training examples; the common names target leakage, train-test contamination and group leakage; the moment of prediction, and a timeline per column that says when each value becomes known; why a leaky column and an honest one together can rebuild the answer (two weights of +5.68 and −5.88); why a statistic computed before the split leaks a lot when it is made of answers (+0.07 of AUC) and almost nothing when it is not (+0.0001); why the same customer on both sides leaked little here (customers rarely come back) while the model memorized them (training AUC 0.9720, exam 0.6284); the checklist, which `src/orbit/models/leakage.py` keeps as code: too good to be true, known at prediction time, fit on the training rows only, groups on both sides, duplicates across the split, id-like columns, the split by time as the default; three true stories from the paper (a patient number that predicted cancer, stock models with an AUC above 0.99, a word on a website); what data engineering adds (time stamps, point-in-time tables); and the answer to "what is data leakage, give examples and say how you would detect it".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model of this phase, the exam:** the first late-delivery model of 'The first model, end to end' (holes filled with training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression), trained on the 77,867 orders bought before 1 June 2018 and scored on the exam: the 18,603 orders of June to August 2018, 672 of them late (3.61%).
- **ROC-AUC:** the chance that a random late order gets a higher probability than a random on-time one, ties counting one half; 0.5 is a coin, 1 is perfect. The model's exam AUC is 0.7343 ('ROC-AUC by hand').
- **Leo's list, precision, lift:** the 930 exam orders with the highest probability (one in twenty of the exam, the number Leo's team can call over its 90 days); precision is the share of them that were late (76 of 930 = 0.0817); lift is precision ÷ the share of late orders, how many times better than a random pick (2.26) ('Precision and recall').
- **Split by time, random split, group split:** train on older orders and test on newer ones ('Look before you model'); shuffle and cut; keep all the orders of one seller or customer on one side ('An honest exam: validation').
- **Target statistic, cross fitting:** an input computed from other orders' answers, such as a seller's late share; cross fitting computes each training order's value without its own answer ('An honest exam: validation').
- **Pipeline:** scikit-learn's object that chains the steps (fill holes, scale, model) and fits them all on the training rows only ('The first model, end to end').
- **pandas, scikit-learn:** the Python library for tables, and the library of ready-made models and scores.

> **From Maya, head of data:** An outside firm sent us a late-delivery model that scores an AUC of 0.98 on their test, and they want to be paid for it. Our own model scores 0.73. Before anyone signs, I want to know how a score like theirs can happen without being true, and I want a list of checks that we run on every model, theirs and ours, before we believe its number.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, read the wonderful scores, run the checks, audit one more column yourself | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'An honest exam: validation' (cross fitting, and why lift is compared across exams with different late shares), one each from 'Is 70% really 70%? Calibration' (why a repair is never learned on the training rows), 'Rare classes' (when to make up new frauds), 'Precision and recall' (the best a list can do), 'ROC or precision-recall?' (what the fraud columns are) and 'Look before you model' (the week rule that a random split made look good). Three come from further back: 'What the weights mean' (correlated inputs), 'Joins and their traps' (a join that repeats rows) and 'Likelihood and priors' (a small count pulled towards a belief). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 101` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; the **exam** (test set) is the 18,603 orders of June to August 2018 that the model never saw while learning, 672 of them late; the **training orders** are the 77,867 orders bought before 1 June 2018.

**1.** *(review: 'An honest exam: validation')* Model B added each seller's late share with scikit-learn's `TargetEncoder`, which uses **cross fitting**: the training orders are cut into 5 folds, and each fold's values are computed from the other four. What would go wrong if every training order's value were computed from all the training orders of its seller, its own answer included?

- A. Each order's own answer would sit inside its own input, most strongly for sellers with few orders, so the model would learn to trust the input more than it deserves and do worse on new orders
- B. Nothing: more orders always give a better estimate
- C. The exam orders would get no value at all
- D. The model would refuse to train, because an input may not contain labels

**Your answer:**

**2.** *(review: 'An honest exam: validation')* That page compared models across splits by **lift** (precision ÷ the share of late orders among the scored orders) rather than by precision. Why?

- A. Lift is always larger than precision, so differences are easier to see
- B. The scored orders had different late shares in different splits (7.53% in a random fold, 3.38% to 17.38% in the time folds); precision follows the late share, lift and AUC do not
- C. Precision cannot be computed on folds
- D. Lift does not depend on which orders the model puts at the top

**Your answer:**

**3.** *(review: 'Is 70% really 70%? Calibration')* Platt scaling and isotonic regression repair a model's probabilities. Why are they learned on a separate **calibration set** (orders with known answers that the model did not learn from), never on the training orders?

- A. The training orders have no labels
- B. scikit-learn refuses training orders for calibration
- C. A model looks better on its own rows than on new ones (a model made too sure looked calibrated on its own 1,000 training orders), so a repair learned there has nothing to repair
- D. The calibration set must be larger than the training set

**Your answer:**

**4.** *(review: 'Rare classes')* SMOTE makes up new frauds between a fraud and one of its near neighbours. Why must it be run on the training payments only, after the split?

- A. SMOTE only works on fewer than 1,000 payments
- B. Made up from all the payments, some new "training" frauds would be built from exam frauds, so the exam would leak into training and its score would be too good
- C. After the split there are no frauds left in the exam
- D. SMOTE needs the exam's labels to choose the neighbours

**Your answer:**

**5.** *(review: 'Precision and recall')* The exam has 18,603 orders, 672 of them late. Leo's list always holds 930 orders. What is the highest precision (TP ÷ (TP + FP), the share of the list that is late) that any model's list of 930 can reach?

- A. 0.0361
- B. 0.0817
- C. 0.7226
- D. 1

**Your answer:**

**6.** *(review: 'ROC or precision-recall?')* In the card-payment data of Orbit Pay, what are the columns V1 to V28?

- A. The real details of a payment (shop, country, card) turned by the bank with PCA (principal component analysis, a rotation of the columns into new ones that keep most of their spread), so that the model can use them and nobody can read them
- B. The amounts of the payment's 28 previous purchases
- C. 28 copies of the label with noise added
- D. The hours of the day, one column per hour

**Your answer:**

**7.** *(review: 'Look before you model')* After a random split of the orders, the rule "late if the late share of the order's week, measured on the training orders, is at least 0.2" caught 231 late test orders, and 24% of the orders it called late were late. After the split by time it caught none. Which result describes real use, and why?

- A. The random split: the rule found a real pattern, the weeks with storms
- B. The split by time: on the day of a real purchase the other orders of that week have not arrived yet, so nobody knows whether the week is a storm; the random split let that knowledge leak from the future
- C. Neither: rules must never use dates
- D. Both equally: the two splits measure the same thing

**Your answer:**

**8.** *(review: 'What the weights mean')* The delivery fee moves with the parcel's weight (correlation 0.654). When it was added as a fourth input of the late-delivery model, what happened?

- A. The predictions changed a lot and the log loss doubled
- B. The weight of the parcel's weight stayed exactly the same, because a weight never depends on the other inputs
- C. The fee took over part of what the weight said: the odds ratio per 10 kg fell from 1.19 to 1.11 while the predictions hardly moved; a weight means "with the other inputs of this model held fixed"
- D. The model refused to train with two correlated inputs

**Your answer:**

**9.** *(review: 'Joins and their traps')* `order_reviews` has 99,224 rows for 98,673 orders: 547 orders have more than one review. You join it to the 96,470 delivered orders on `order_id` to add a review column to the training table. What happens, and what must you do?

- A. Nothing happens: a join never changes the number of rows
- B. The join drops the orders with several reviews
- C. PostgreSQL stops with an error because `order_id` repeats
- D. Fan-out: an order with several reviews appears once per review, so the table gets more rows than orders and some orders count twice; keep one review per order (for example the first) or aggregate, and check the row count after the join

**Your answer:**

**10.** *(review: 'Likelihood and priors')* A new seller has 2 orders, both late. A Bayesian estimate with the belief Beta(1.35, 18.65) (the shop's 6.77% late, worth 20 orders of evidence) gives (2 + 1.35) ÷ (2 + 20) = 0.152, not 1. Why is pulling a small count towards a belief useful for an input like "the seller's late share"?

- A. It makes every seller's share exactly 6.77%
- B. It removes the late orders from the count
- C. It is needed only when a seller has more than 1,000 orders
- D. Two orders are weak evidence: without the pull, a seller with two unlucky orders would look 100% late, and a model would trust that number far too much

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What leakage is, the moment of prediction, the three planted leaks, how wonderful they look, why, the day of use, the seven checks, the true stories, and the fixes. Every new word is explained the first time it appears. Every number about the shop comes from [`leakage.py`](../../labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py) (practice step 1), run on this server; its full output is in [`results.md`](../../labs/101-leakage-when-the-answer-hides-in-the-data/results.md).

### 1. What leakage is

Imagine a school exam where the answers are printed, faint, on the back of the question sheet. Everybody gets 98%. The grade is real arithmetic, but it says nothing about what the students know, and the first exam without the faint print will show it.

**Leakage** is the same thing in machine learning: information about the answer reaches the model while it is built or scored, but will not be there when the model is really used. The paper of this phase, Kaufman, Rosset and Perlich (KDD 2011; the journal version of 2012 adds Ori Stitelman), defines it as "the introduction of information about the data mining target, which should not be legitimately available to mine from". **Target** is the paper's word for the answer the model predicts (here, `late`). **Legitimate** means "allowed by the way the model will be used": the paper says that a modelling problem is not fully specified until it lays out what the model may know. Its simplest example is a model that uses the target itself as an input and concludes "that it rains on rainy days".

Leakage does not crash anything. Every number is computed correctly. The paper's warning: the client "is likely to discover the sad truth about the model when performance in deployment is found to be systematically worse than the estimate promised by the modeler". **Deployment** (or **real use**) is the moment the model works on new cases for real.

The paper sorts leaks into two families, and the common names used in courses and interviews fit into them:

| Family (the paper) | Common name | What it is | Our planted example |
|---|---|---|---|
| **leaking features** | **target leakage** | an input that is filled in after the event, or is a consequence of the answer | leak 1: the day the review form was sent |
| leaking features | **train-test contamination** | an input or a statistic computed with the test rows (their values or their answers) | leak 2: the seller's late share and the medians computed on all orders |
| **leaking training examples** | **group leakage** (and time leakage) | the training rows themselves know about the test rows: the same people, the same days | leak 3: the same sellers and customers on both sides of a random split |

A **feature** is a column the model uses as an input. "Leaking training examples" is the subtle family: no single input is forbidden, but the training rows were chosen so that they carry the test's answers, as the random split of 'Look before you model' put orders of the same stormy week on both sides.

### 2. The moment of prediction, and a timeline per column

The paper's most common rule is the **no-time-machine requirement**: a legitimate model only uses information from a time before the moment it is asked. For the late-delivery model, the **moment of prediction** is the purchase: the customer has paid a moment ago, and Leo's team wants to know whether to warn them. A **feature available at prediction time** is one whose value exists at that moment.

So the first question for every column is "when does its value become known?". Write it down as a **timeline**: one line per column, with the moment its value appears. The lab measured it for every column it touches (lab part 4b), with `known_after()` of `src/orbit/models/leakage.py`:

> share known after = (rows whose value appeared after the purchase) ÷ (rows where both times are known)

Read it as "the share of orders for which the value appeared only after the moment of prediction". Worked on `review_days`: the review form was created after the purchase in 99.99% of the 95,824 orders that have a review (the 646 without one are not counted), a median of 10.48 days later.

| Column | Where its value comes from | Known after the purchase | Median delay |
|---|---|---|---|
| distance, weight, promised days | zip codes, the basket, the promise shown at checkout | 0% | 0 days |
| payment approved | `order_approved_at` | 98.71% | 0.01 days (median 20.6 minutes) |
| carrier handover | `order_delivered_carrier_date` | 99.83% | 2.20 days |
| review_days, review_score | `order_reviews.review_creation_date` | 99.99% | 10.48 days |
| seller_share_all (leak 2) | the latest delivery among the seller's orders | 100% | 187.34 days |

The three honest inputs get the purchase as their time because of how the shop works: the addresses, the basket and the promise exist when the customer pays. That line is a statement someone must make and others can check; a column for which nobody can say when it is known is a column to distrust.

Two lessons hide in the table. The **carrier handover** is not forbidden in general: a model asked two days later, when the seller hands the parcel over, may use it. Legitimacy depends on the moment chosen, which is why the moment must be written down first. And the **payment approval** comes minutes after the purchase: if Leo's team calls the next morning, it is fine; if the warning is shown on the checkout page, it is not. The paper calls the fix **legitimacy tags**: store a time stamp with every value, so that you can always rebuild "what was known at that moment".

### 3. Three leaks, planted on purpose

The lab plants three leaks in the honest table and says exactly what each one is. All three are **planted**: the shop's data has these columns, but no model of the course uses them.

1. **Leak 1, target leakage.** A new column, `review_days`: the number of days from the purchase to the day the shop created the review form of the order (its first review; 547 orders have more than one, so the join keeps the earliest, and the 646 orders without a review get the training median). It sounds harmless ("how long until the customer was asked"), but the shop sends the form after the parcel arrives.
2. **Leak 2, train-test contamination.** A new column, `seller_share_all`: the seller's late share over all 96,470 orders, computed once before any split, so the exam's answers and each order's own answer are inside it. And the holes and the scaling of the inputs are filled and computed with the medians, means and spreads of all 96,470 orders, also before the split.
3. **Leak 3, groups on both sides.** A random split instead of the split by time: 18,603 exam orders drawn at random from all months (seed 0), so the same sellers and customers sit on both sides. And two inputs that identify them: **one-hot** columns (one yes/no column per value of a text column) for the seller (2,960 sellers) and for the customer (93,350 people).

### 4. How wonderful the scores look

Each leak alone and all three together, each scored on its own exam (lab part 2). The training AUC is the AUC of the model on the rows it learned from.

| Run | Exam | Exam AUC | Late among the 930 | Precision | Lift | Training AUC |
|---|---|---|---|---|---|---|
| **honest model** | by time, 3.61% late | **0.7343** | 76 | 0.0817 | 2.26 | 0.6234 |
| leak 1: + review_days | by time | **0.9948** | 661 | 0.7108 | 19.68 | 0.9803 |
| leak 2a: medians and scaling on all rows only | by time | 0.7344 | 76 | 0.0817 | 2.26 | 0.6234 |
| leak 2: + seller_share_all, statistics on all rows | by time | **0.8045** | 166 | 0.1785 | 4.94 | 0.7339 |
| honest model, random split | random, 6.70% late | 0.6257 | 140 | 0.1505 | 2.25 | 0.6199 |
| leak 3: random split + seller and customer ids | random | **0.6761** | 169 | 0.1817 | 2.71 | 0.9547 |
| **all three together** | random | **0.9826** | 850 | 0.9140 | 13.63 | 0.9858 |

Leak 3 and "all together" use the random split, so their exam is different: 6.70% late (a mix of all months) instead of 3.61%. A score on one exam cannot be compared with a score on another, which is why the honest model is scored on the random exam too (0.6257) and why the table shows lift. Lift divides out the late share:

> lift = precision ÷ base rate

Read it as "lift is the precision divided by the share of late orders on that exam". Worked on leak 1: 0.7108 ÷ 0.0361 = **19.68**. How close is that to perfect? On the exam by time, a list of 930 can hold at most all 672 late orders:

> best precision of a list = (smaller of k and the number of positives) ÷ k

Read it as "the best precision of a list of k orders is the number of late orders it could possibly hold, divided by k". Worked: 672 ÷ 930 = 0.7226. Leak 1's list holds 661 of the 672 late orders: almost perfect. On the random exam (1,247 late orders) a perfect list of 930 is all late; "all together" gets 850 of 930.

Two surprises in the table. **Leak 2a**, the medians and the scaling computed on all orders, changed the AUC by 0.0001: the median distance of all orders (435.63 km) and of the training orders (443.97 km) differ, but a median of distances carries no answer, and the model can absorb a slightly different scale. A statistic made of **answers** is another matter: the seller's late share took the AUC from 0.7343 to 0.8045. **Contamination leaks as much as the statistic knows about the target.** And **leak 3** is small: +0.0504 of AUC on its exam, almost all from the seller (part 7).

### 5. Why leak 1 is so strong: two columns rebuild the answer

`review_days` alone has an AUC of 0.9322 on the training orders. With the promised days next to it, the model reaches 0.9948. The lab printed the weights of the logistic regression (on the scaled inputs):

| Model | distance | weight | promised days | review_days |
|---|---|---|---|---|
| honest | +0.50 | +0.09 | −0.45 | |
| with leak 1 | +0.10 | +0.07 | **−5.88** | **+5.68** |

Two weights, almost equal and opposite, on two columns with almost the same spread (7.54 and 8.16 days): the model reads, roughly, "review day minus promised day". That is "was the review form sent after the promised day?", and the form is sent after the parcel arrives. The lab checked it: the form was sent after the promised day for 8.32% of the orders, and **79.11%** of those were late; of all the other orders, **0.08%** were late. The model did not find the leak in one column; it built it from a leaky column and an honest one. This is why removing "the obvious column" is not always enough, a point the paper makes with Kohavi's jewellery example: in a shop's data, after the column "total spent on jewellery" was removed, "no purchases in any department" became suspiciously predictive, because a customer is in the data only if they bought something, and a purchase in no remaining department must have been jewellery.

### 6. The leaky model on the day of use

On the day of use, the review form does not exist yet, and a seller's late share can only use orders that have already arrived. The lab trained the model with leaks 1 and 2 and gave it the exam orders as they look at the purchase: `review_days` missing for everyone (the pipeline fills it with the training median) and the seller share computed from the training period only (lab part 3).

| Leaky model (leaks 1 and 2) | As stored (answers inside) | At the purchase (real use) | Honest model |
|---|---|---|---|
| summer exam (trained before June) | AUC 0.9950, 661 of 930 | AUC 0.7483, 164 of 930 | 0.7343, 76 of 930 |
| spring months (trained before March, scored March to May) | AUC 0.9852, 898 of 930 | **AUC 0.5202, 58 of 930** | 0.6604, 249 of 930 |

On the spring months the leaky model is a coin (0.5202) and catches 58 late orders where the honest one catches 249. On the summer exam it scored 0.7483, slightly better than the honest model: luck. With `review_days` the same for every order, the model ranks by −5.88 × promised days, and in the summer of 2018, short promises happened to be the best single sign of lateness (promised days alone: AUC 0.2556 on the exam, which means 0.7444 read upside down; 0.4841 on the training orders, almost nothing). One good period is not a model; the paper's point stands: the 0.995 that was promised was never going to happen.

### 7. The checklist: seven checks, each catching its leak

The checks below are the course's **leakage checklist**. The checks that look only at data live in [`src/orbit/models/leakage.py`](../../src/orbit/models/leakage.py) (with its tests in `tests/test_models_leakage.py`), so that every model of Orbit runs them; the checks that need a trained model are in the lab. Why this split: the data checks are the same for the delivery model, the fraud model and every later model, and they belong to the product; the model checks depend on how each model is trained, so they stay next to the experiment.

**Check 1, too good to be true.** Three signs. (a) One column alone scores far better than any honest column: `feature_auc()` uses each number column as a score. `review_days` scored **0.9322** and was flagged (the limit is 0.8; the best honest column, distance, scores 0.5983); `seller_share_all` scored 0.7066 and was not flagged. (b) A **jump** when one column is added, measured on the validation months (trained before March 2018, scored March to May):

> jump = AUC with the column − AUC without it

Read it as "how much the validation AUC rises when the column is added". Worked: `review_days` 0.9848 − 0.6604 = **+0.3245**; `seller_share_all` +0.0811 (compare with the honest seller share of 'An honest exam: validation', which never gained more than +0.004 split by time); the customer id +0.0003. (c) A **gap** between the training score and the exam score:

> gap = training AUC − exam AUC

Worked on leak 3 with the customer id only: 0.9720 − 0.6284 = **+0.3436**: the model learned the 93,350 customers by heart. Compare every gap with the honest model's own gap, here −0.1108 (the summer exam is easier than the training months), not with 0. The paper's story for this check: in the INFORMS 2010 Data Mining Challenge (predict stock price moves an hour ahead), "about 30 participating groups achieved more than 0.9 AUC, with the best model surpassing 0.99 AUC"; the models used data from the future, and the organizers had to admit that all models were probably tainted. A result that would make its authors "very wealthy individuals" is a result to audit.

**Check 2, known at prediction time.** The timeline of part 2. It catches leak 1 for certain (99.99% known after the purchase) and the seller share (100%), and it also flags the carrier handover and the review score before anyone adds them. It is the only check that catches a column filled in after the event when that column reads no label: the other checks see only its effects.

**Check 3, fit on the training rows only.** Every statistic (medians, scaling, an encoding, a choice of columns) must be fitted on the training rows, inside the **pipeline**, so that scikit-learn's `cross_validate` refits it in every fold. The lab audits a feature builder in two ways, with `exam_sensitivity()` and `train_rows_changed()`:

| Feature | Exam labels shuffled: training rows changed | Exam labels shuffled: exam rows changed | Exam rows removed: training rows changed |
|---|---|---|---|
| distance, filled and scaled on all rows | 0% | 0% | **100%** |
| review_days | 0% | 0% | 0% |
| seller_share_all | **47.11%** | **63.14%** | **79.33%** |

An honest builder gives 0% everywhere: the training rows do not depend on the exam, and nothing depends on the exam's answers. The scaling on all rows changes when the exam rows are removed (caught); the seller share changes in every way (caught); `review_days` passes, because it reads no label, which is why check 2 exists. The fix: put each statistic inside the pipeline. For the scaling it changed nothing measurable (5 time folds: 0.6211 inside the pipeline, 0.6211 fitted first); for the seller share, done honestly with `TargetEncoder` and cross fitting inside the pipeline, the exam AUC is 0.7098 (model B of 'An honest exam: validation': worse than without it, so it stays out). scikit-learn's guide on common pitfalls shows the same leak with a choice of columns made on all the data before cross-validation.

**Check 4, groups on both sides.** `group_overlap()` counts the exam orders whose group also has training orders:

| Split | Seller also in training | Customer also in training |
|---|---|---|
| by time | 87.09% | 2.36% |
| random | 99.31% | 5.04% |

Overlap alone is not a leak: 87.09% of the summer's orders really come from sellers Orbit already knows. It becomes one when real use will meet new groups (new patients, new customers) or when the rows of a group share their answers in time (the same seller in the same stormy week, which the random split allows). Our customers rarely come back, so the customer id could leak little: it raised the random exam's AUC by +0.0027 while the model memorized the training customers.

**Check 5, duplicates across the split.** `duplicates_across()` counts exam rows that copy a training row. With the three inputs and the label: 21 exam orders by time, 70 at random; with the three inputs and the same customer: 3 by time, **39** at random. The lab paired the 39 random-split twins with their training partner: all 39 have the same seller, 37 the same answer, and 22 were bought within an hour of each other. The same customer bought again from the same seller, often in the same sitting, and the two parcels shared their fate; the random split put one in training and its twin in the exam. In our data they are few; in data at the wrong grain (one row per item or per click) copies can be most of the exam. Copies that the source itself keeps, like the 1,081 repeated payments of Orbit Pay's data, deserve the same count before anyone trusts a score on that data.

**Check 6, id-like columns.** `id_like_columns()` flags columns that work as identifiers: names ending in "id", text with very many values, whole numbers where almost every row has its own value. It flagged `order_id`, `customer_unique_id` and `seller_id`. Then measure how much the model leans on each by dropping it: on the random exam, the seller id is worth **+0.0478** of AUC and the customer id +0.0002. Split by time, the ids as inputs give 0.6855, **below** the honest 0.7343: what the seller id "knew" in the random split was each seller's same weeks. The paper's story: in KDD Cup 2008 (find breast cancer in mammography data), the patient ID "has tremendous and unexpected predictive power", most likely because the data was merged from several sources, some of which had chosen their patients knowing their condition, and each source got consecutive IDs. Removing the ID may not seal the leak: if the machines of one source have a slightly different grey scale, the model can find the source again from the images.

**Check 7, the split by time as the default.** For a model that predicts the future, the exam is later than the training data, as in real use. Two measurements. First, the ids helped in the random split (+0.05) and hurt split by time (0.6855 against 0.7343). Second, the labels: 2,438 training orders were bought before 1 June 2018 but delivered after it (20.26% of them late: the late ones are the ones still travelling), so on the morning of 1 June nobody knew their answers. Trained only on the answers known at the cut (a gap measured by delivery date: only the orders delivered before 1 June), the honest model scores **0.7241**, not 0.7343. This is a small leak of training examples, kept on purpose by the split of 'Look before you model' so that all pages compare the same model; the strict number is the one to quote for "what we could have had on 1 June". 'Labels that arrive late' comes back to it.

### 8. Three more stories, and what data engineering adds

The paper collects real cases; two more fit our leaks:

- **The IBM website words** (target leakage, like leak 1). A project at IBM found potential customers from words on their websites. The websites had been collected after those companies had become customers, so they mentioned IBM products, such as the word "Websphere". The model learned "companies that already bought from IBM mention IBM".
- **KDD Cup 2007 and the Netflix reviews** (leaking training examples, like the random split). Two tasks used reviews of 2006 by the same users. The winners used the test set of one task as training data for the other: no single input was illegitimate, but the examples came from the same period and people.

The paper's cure is organizational more than statistical: **tag every observation with a time stamp** when it is collected, and keep a **learn-predict separation**: build the training examples only from what was known before a cut, and the test examples after it. It warns that databases usually overwrite a record and keep one time stamp per row, "and this loss of information is often the source of all evil". That is the data engineer's part of leakage, three practices that later phases build:

- **Keep history, not only the current value.** A customer's city, a product's price, a seller's rating change. A training row from March must see the March values: a **point-in-time join** (an "as of" join that picks, for every row, the latest value known at that moment), taught in 'The right version at the right time' and 'Features as they were then'.
- **Store when each answer arrived.** The label of an order exists only after delivery; a pipeline that builds training sets must keep the arrival time of labels, so that a model trained "on 1 June" uses only labels known on 1 June ('Labels that arrive late').
- **Compute features the same way for training and for use.** A feature computed in a nightly batch for training and in real time for use can differ; the feature store of 'Features as they were then' computes both from one definition.

The paper also shows why fixing leakage after the fact is hard: "where there is one leaking feature, there are more", and an attempt to fix a leak can create another. Avoid it by construction (time stamps, the split by time, everything inside the pipeline), and detect it with checks.

### 9. After the fixes

Each check points to its fix: drop `review_days` (check 2), keep the seller share out, since its honest version is worse (check 3), drop the ids (check 6), split by time (check 7), and fit every statistic inside the pipeline (check 3). What is left is the model of the phase: **exam AUC 0.7343, 76 late orders among the 930, precision 0.0817, lift 2.26**, and 0.7241 if only the answers known on 1 June are used. Not wonderful, but true. Maya's answer: an AUC of 0.98 on this problem is far above every honest column and model we have, so before paying, ask the firm for its timeline per column, its split, and where every statistic was fitted, and score their model on next month's orders.

### Key terms

| Term | Meaning |
|---|---|
| **Data leakage** | Information about the answer that reaches a model while it is built or scored but will not exist when it is really used; the score lies |
| **Target** | The paper's word for the answer the model predicts (here `late`) |
| **Legitimate** | Allowed by the way the model will be used; every problem must say what the model may know, and when |
| **Target leakage** | An input filled in after the event, or a consequence of the answer, such as the day the review form was sent |
| **Train-test contamination** | An input or a statistic computed with the test rows' values or answers, for example a seller's late share or a scaling fitted on all rows before the split |
| **Leaking training examples (group leakage)** | Training rows that know about the test rows: the same customers, sellers or days on both sides |
| **Moment of prediction** | The time at which the model is asked; the purchase, for the late-delivery model |
| **Feature available at prediction time** | A column whose value exists at the moment of prediction |
| **Timeline per column** | A list saying when each column's value becomes known, compared with the moment of prediction (`known_after()`) |
| **No-time-machine requirement** | The paper's rule: a legitimate model uses only information from before the moment of prediction |
| **Too-good-to-be-true check** | Distrust a score far above expectation: one column with an AUC near 1, a jump after adding one column, a large training-exam gap |
| **Fit-on-train-only audit** | Shuffle the exam's labels or remove the exam's rows, rebuild the features, and check that nothing changes |
| **Group overlap** | The share of test rows whose group (customer, seller, patient) also has training rows |
| **Id-like column** | A column that works as an identifier; a model that leans on it memorizes groups or reads how the ids were assigned |
| **Legitimacy tags** | The paper's name for time stamps (or other marks) stored with every value, so that "what was known then" can be rebuilt |
| **Learn-predict separation** | Building training examples only from what was known before a cut and test examples from after it |
| **Point-in-time join** | A join that gives each training row the values known at its own moment, not today's values |

### Common mistakes

- Choosing columns without writing down the moment of prediction. The review date looked like "a delay"; the timeline showed it appears 10.48 days after the purchase, after delivery.
- Removing one leaky column and believing the table is clean. The model built the answer from review day minus promised day; a leak can hide in a combination.
- Computing statistics on the whole table before splitting. Harmless for a median of distances (+0.0001), costly for a statistic made of answers (+0.07 of AUC for the seller share).
- Comparing scores from different exams. The random exam has 6.70% late orders and other months; compare with the honest model on the same exam, or by lift.
- Reading a large training-exam gap as "overfitting, nothing more". A model that learns 93,350 customers by heart (training AUC 0.9720) is also telling you that an identifier is among the inputs.
- Thinking group overlap is always a leak. 87.09% of the exam's orders come from known sellers, and so will real use; ask whether real use will meet the same groups, and in the same weeks.
- Shuffling data that happens in time. The ids looked useful in a random split (+0.05) and harmful split by time.
- Training on labels that were not known yet at the cut (2,438 orders here): a small, quiet leak (0.7343 against 0.7241).
- Fixing a leak by hand after the fact instead of rebuilding the data from time stamps: the paper warns that one leak usually hides others.
- Asking only "is the score high?". Ask "could the model have known this at the moment it is asked?" for every column, every statistic and every training row.

### Read more

- The paper of this phase: Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance*, ACM Transactions on Knowledge Discovery from Data 6(4), 2012 (DOI 10.1145/2382577.2382579; the ACM site refuses scripts). This page quotes the shorter conference version by the first three authors (KDD 2011), of which a [copy is kept on a university course page](https://www.cs.umb.edu/~ding/history/470_670_fall_2011/papers/cs670_Tran_PreferredPaper_LeakingInDataMining.pdf): section 2 for the competition stories, section 3 for the definition, section 5 for detection.
- scikit-learn user guide, [*Common pitfalls and recommended practices*](https://scikit-learn.org/stable/common_pitfalls.html), section "Data leakage": "never call fit on the test data", with an example of choosing columns before cross-validation.
- scikit-learn documentation, [*cross_validate*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.cross_validate.html) and [*TargetEncoder*](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.TargetEncoder.html): the pipeline refitted in every fold, and the cross fitting that keeps an example's own label out of its encoding.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The lab reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab** iteration: the experiment is ready, in [`labs/101-leakage-when-the-answer-hides-in-the-data/`](../../labs/101-leakage-when-the-answer-hides-in-the-data/) (`labs/` holds one folder per experiment, with its script and its results). You run it, read how wonderful the leaks look, follow each check to its leak, and audit one more column yourself.

### 1. Run the lab (2 min)

```bash
uv run python labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py
```

`uv run` runs the script with the project's libraries. It takes about 15 seconds. Open [`leakage.py`](../../labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py) while it runs: its top lists the five parts and explains every word (**leakage**: information that will not exist at the moment of real use; **moment of prediction**: the purchase; **one-hot**: one yes/no column per value; **target statistic**: an input made from other orders' answers). `load_data()` shows exactly how each leak is planted. What it printed on our server (parts 2 and 3, long lines cut; the full output is in [`results.md`](../../labs/101-leakage-when-the-answer-hides-in-the-data/results.md)):

```
2. Three planted leaks: alone and all together
   honest model, split by time                  exam AUC 0.7343  top 930:  76 late, precision 0.0817, ...
   leak 1: + review_days                        exam AUC 0.9948  top 930: 661 late, precision 0.7108, ...
   leak 2a: medians and scaling on all rows     exam AUC 0.7344  top 930:  76 late, precision 0.0817, ...
   leak 2: + seller_share_all, prep on all rows exam AUC 0.8045  top 930: 166 late, precision 0.1785, ...
   honest model, random split (leak 3's exam)   exam AUC 0.6257  top 930: 140 late, precision 0.1505, ...
   leak 3: random split + seller and customer ids exam AUC 0.6761  top 930: 169 late, precision 0.1817, ...
   leak 3, seller id only                       exam AUC 0.6759  top 930: 170 late, precision 0.1828, ...
   leak 3, customer id only                     exam AUC 0.6284  top 930: 145 late, precision 0.1559, ...
   all three together                           exam AUC 0.9826  top 930: 850 late, precision 0.9140, ...

3. The leaky model on the day of use (trained with leaks 1 and 2, split by time)
   exam as stored (the answers leak in)         exam AUC 0.9950  top 930: 661 late, precision 0.7108, ...
   exam as known at the purchase                exam AUC 0.7483  top 930: 164 late, precision 0.1763, ...
   ...
     leaks 1 and 2  as stored AUC 0.9852, top 930: 898 late; at the purchase AUC 0.5202, top 930: 58 late
```

We ran it five times: every run printed the same numbers except the time. The random split uses seed 0 and the audit's shuffle seed 0. (The script rounds distances to a millimetre, because the database adds up map points in a different order on each run and the fits with thousands of id columns noticed; `results.md` tells the story.)

### 2. Follow each check to its leak (3 min)

Read part 4 of the output and fill in, on paper or in your head, which check caught which leak, and with which number:

| Leak | Caught by | The number |
|---|---|---|
| 1: review_days | check 1 (one column alone; the jump), check 2 (the timeline) | AUC alone 0.9322; jump +0.3245; known after the purchase in 99.99% |
| 2: seller_share_all | check 1 (the jump), check 3 (the audit) | jump +0.0811; 47.11% of training rows change when the exam labels are shuffled |
| 2a: medians, scaling | check 3 (rows removed) | 100% of training rows change, the score does not (+0.0001) |
| 3: groups and ids | checks 1 (gap), 4, 5, 6, 7 | customer gap +0.3436; 99.31% sellers on both sides; 39 twins; seller id worth +0.0478; ids below honest split by time |

What to look at in the rest of the output:

- **Part 3:** the weights +5.68 and −5.88, and promised days alone on the summer exam (0.2556, that is 0.7444 upside down).
- **Part 4b:** the line about the review form: 8.32% of the forms went out after the promised day, 79.11% of those orders were late, 0.08% of the others.
- **Part 4g:** the 2,438 training orders delivered after the cut, and the honest model trained without them (0.7241).

### 3. Audit one more column yourself (3 min)

A colleague proposes a new input: **the number of days from the purchase until the seller handed the parcel to the carrier**. It sounds like a fine sign of a slow seller. Run the checks of `src/orbit/models/leakage.py` on it. Paste this into the terminal; about 5 seconds:

```bash
uv run python - <<'EOF'
import sys

sys.path.insert(0, "labs/101-leakage-when-the-answer-hides-in-the-data")  # so Python finds leakage.py
import leakage as lab  # the lab as a module: its functions, without running main()
from orbit.models import leakage  # the data checks of the checklist

data = lab.load_data()  # 96,470 orders, oldest first
data["carrier_days"] = (
    data["order_delivered_carrier_date"] - data["order_purchase_timestamp"]
) / lab.DAY  # days from the purchase to the handover to the carrier
train_rows, exam_rows = lab.split_by_time(data)
train = data.loc[train_rows]
# Check 1: the column alone, on the training orders.
print(leakage.feature_auc(train[["carrier_days"]], train["late"]))
# Check 2: when is it known? Compare the handover time with the purchase.
times = {"carrier_days": data["order_delivered_carrier_date"]}
print(leakage.known_after(data["order_purchase_timestamp"], times))
# What it would do to the exam score, as stored.
result = lab.run(data, (train_rows, exam_rows), lab.FEATURES + ["carrier_days"])
print(f"exam AUC with carrier_days {result['auc']:.4f}, top 930: {result['caught']} late")
EOF
```

Before you look at the answer below, decide: would you add it, and on which condition?

What it printed on ours:

```
                   auc  strength   missing  flagged
column
carrier_days  0.633575  0.633575  0.000013    False
                after  median_days  unknown_time
feature
carrier_days  0.99829      2.20147       0.00001
exam AUC with carrier_days 0.8520, top 930: 280 late
```

The "too good" check does not flag it (0.6336 alone), yet it lifts the exam AUC from 0.7343 to 0.8520 and Leo's list from 76 to 280 late orders: a tempting column. The timeline is what decides: the value is known only after the purchase in 99.83% of the orders, a median of 2.2 days later. For a warning at the purchase it is a leak; for a second model that is asked when the seller hands the parcel over, it is a legitimate input. Write down the moment first.

### 4. The tests (1 min)

```bash
uv run pytest tests/test_models_leakage.py -q
```

The tests run each check on small made-up tables: a column that is the label plus noise is flagged by `feature_auc()` (compared with scikit-learn's `roc_auc_score`), a review time two days after the purchase is caught by `known_after()`, a seller share computed with the exam's labels is caught by `exam_sensitivity()`, a scaling on all rows by `train_rows_changed()`, and honest versions pass. No database and no model are needed.

### What you built

- A lab that plants three leaks in the late-delivery data, scores each alone and all together, shows the leaky model on the day of use, runs the seven checks and the fixes: [`labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py`](../../labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py), with every number in [`results.md`](../../labs/101-leakage-when-the-answer-hides-in-the-data/results.md)
- The product's leakage checklist as code, for every model of Orbit: `CHECKLIST`, `feature_auc()`, `known_after()`, `group_overlap()`, `duplicates_across()`, `id_like_columns()`, `exam_sensitivity()`, `train_rows_changed()` in [`src/orbit/models/leakage.py`](../../src/orbit/models/leakage.py), with tests in [`tests/test_models_leakage.py`](../../tests/test_models_leakage.py)
- An answer for Maya: a score like 0.98 on our problem is far above anything an honest column or model reaches here; our own planted leaks produced 0.9948 and 0.9826 the same way, and a leaky model fell to 0.52 on months it had not seen. Ask the firm for the timeline per column, the split and where each statistic was fitted, run the checklist, and score their model on next month's orders before paying.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **leakage** is information about the answer that reaches the model while it is built or scored but will not exist when it is really used; the **moment of prediction** is when the model is asked (the purchase); **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time one; **Leo's list** is the 930 riskiest exam orders.

**1.** Which of these columns is **target leakage** for a warning given at the purchase?

- A. The distance from the seller to the customer, computed from their zip codes
- B. `review_days`, the days from the purchase to the day the shop sent the review form, which it sends after the parcel arrives
- C. The promised number of days shown at checkout
- D. The total weight of the basket

**Your answer:**

**2.** Computing the medians and the scaling on all 96,470 orders before the split moved the exam AUC from 0.7343 to 0.7344; computing each seller's late share on all orders moved it to 0.8045. Why so different?

- A. The seller share uses more orders
- B. Medians are always computed on training rows by scikit-learn, whatever you do
- C. The scaling was undone by the logistic regression
- D. A median of distances carries no information about the answers; the seller share is made of answers, the exam's and each order's own, so the leak is as large as what the statistic knows about the target

**Your answer:**

**3.** With the customer id as an input and a random split, the training AUC was 0.9720 and the exam AUC 0.6284, against 0.6257 without the id. Why did the id add so little to the exam score?

- A. Only 5.04% of the random exam's orders have their customer in training: the model learned the customers by heart, but almost none of them came back in the exam
- B. One-hot columns are ignored by logistic regression
- C. The customer id was removed before scoring
- D. Customers are always on time

**Your answer:**

**4.** The model trained with leaks 1 and 2 scored AUC 0.9852 on the spring months as stored, and 0.5202 when given the orders as they look at the purchase. What does that show?

- A. The promised score came from information that does not exist at the moment of use; on the day of use the model is close to a coin, while the honest model scored 0.6604 on the same months
- B. The spring months are too small to score
- C. The model needs retraining every day
- D. The honest model would also fall to 0.52

**Your answer:**

**5.** With `review_days` the model's weights were −5.88 for promised days and +5.68 for review days (columns with similar spreads). What did the model build?

- A. A rule that longer promises make parcels late
- B. Roughly "review day minus promised day", that is "was the review form sent after the promised day?"; the form goes out after delivery, so this is nearly the answer (79.11% late among those orders, 0.08% among the others)
- C. A rule based on the weight of the parcel
- D. Nothing: two opposite weights cancel and the column is useless

**Your answer:**

**6.** The audit shuffled the exam's labels and rebuilt the features: `seller_share_all` changed for 47.11% of the training rows and 63.14% of the exam rows, `review_days` for 0%. What can this audit catch, and what not?

- A. It catches every kind of leakage, so `review_days` is safe
- B. It catches only duplicates
- C. It catches columns filled in after the event, but not statistics
- D. It catches features computed with the exam's answers; it cannot catch a column filled in after the event that reads no label, which is the timeline's job

**Your answer:**

**7.** The "one column alone" check flagged `review_days` (AUC 0.9322) but not `seller_share_all` (0.7066). Which signs caught the seller share?

- A. None: a column under the limit is always honest
- B. The duplicates check
- C. The jump when it was added (+0.0811 of validation AUC, where the honest seller share gained at most +0.004 split by time), the audit, and the timeline (its answers arrive up to 187 days after the purchase, median)
- D. The id-like check, because it has `seller` in its name

**Your answer:**

**8.** Split by time, 87.09% of the exam orders come from sellers who also have training orders. Is that a leak?

- A. Yes: any overlap of groups is a leak
- B. Yes, and the fix is a split by seller groups
- C. No, not by itself: Orbit's real orders also come mostly from known sellers; overlap leaks when real use will meet new groups, or when a group's rows share their answers in time, as in the random split
- D. No, because sellers cannot be identified

**Your answer:**

**9.** 2,438 training orders were bought before 1 June 2018 but delivered after it (20.26% late), and the honest model trained without them scored 0.7241 instead of 0.7343. What does that mean?

- A. Those orders are wrong and must be deleted from the shop's database
- B. Late orders should never be used for training
- C. The split by time is broken and should be random
- D. On 1 June their answers were not known yet, so training on them is a small leak of training examples; 0.7241 is what could really have been trained on 1 June, and a gap by delivery date fixes it

**Your answer:**

**10.** What does the phase's paper propose to avoid leakage by design?

- A. Store a time stamp with every observation (legitimacy tags) and build training examples only from what was known before a cut and test examples after it (learn-predict separation)
- B. Remove every column whose AUC alone is above 0.8
- C. Use a random split with more folds
- D. Train on the test set too, so that nothing can leak into it

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Leakage:** information about the answer that reaches the model in training or evaluation but will not exist at the moment of real use.
- **Target leakage, train-test contamination:** an input filled in after the event; a statistic or input computed with the test rows.
- **Moment of prediction:** the time at which the model is asked; every input must be known by then.

### Machine learning engineering

**1. What is data leakage? Give examples and say how you would detect it.**

*The definition, the three kinds with one example each, the seven checks, avoidance by construction.*

**2. Your new model scores an AUC of 0.99 offline, where the old one scored 0.73. What do you do before celebrating?**

*Too good to be true: one column alone, the jump, the timeline, the split, then real use.*

**3. What is the difference between target leakage and train-test contamination? How do you prevent each?**

*After the event vs fitted with the test rows; the timeline vs the pipeline.*

**4. Why must preprocessing be fitted inside cross-validation? When does it matter a lot and when hardly at all?**

*Statistics made of answers vs statistics of inputs: +0.07 against +0.0001.*

**5. How can the same users on both sides of a split mislead you, and how do you check for it?**

*Group overlap, memorization (training-exam gap), group split vs time split, what real use meets.*

### Data engineering

**6. How do you build a training set without leakage from the data side?**

*Time stamps on every value, history instead of overwriting, point-in-time joins, label arrival times, one feature definition for training and use.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers three:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 297 · ML 122 | What is data leakage? Give examples, and say how you would find it | Theory parts 1 to 7, and the model answers of interview questions 1 to 5 |
| DE 478 | Leakage in training data: how the data pipeline lets it in and how to keep it out | Theory parts 2, 7 (check 7) and 8, and the model answer of interview question 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 101 | [Leakage: when the answer hides in the data](phase-09-measuring-models/101-leakage-when-the-answer-hides-in-the-data.md) | Lab | 7/10 | 9/10 | 2027-04-21 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 101 · Leakage: when the answer hides in the data | Three planted leaks in the late-delivery data: review_days (target leakage), the seller's late share and the scaling computed on all orders (contamination), a random split with seller and customer ids (groups on both sides); the model of the phase; exam by time 18,603 orders, 672 late | exam AUC: honest 0.7343 (76 of 930), leak 1 0.9948 (661), leak 2 0.8045 (166), leak 3 0.6761 vs 0.6257 honest on its random exam, all three 0.9826 (850 of 930); after the fixes 0.7343 | day of use (spring): leaky 0.9852 as stored, 0.5202 at the purchase, honest 0.6604; scaling on all rows +0.0001; customer id training 0.9720 vs exam 0.6284; only labels known at the cut 0.7241 | `uv run python labs/101-leakage-when-the-answer-hides-in-the-data/leakage.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 101: leakage: when the answer hides in the data"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'An honest exam: validation', the two models: `TargetEncoder` computes each training order's value "without its own answer (the training part is cut into 5 folds, and each fold gets values computed from the other four)". Without cross fitting, a seller with three orders, one of them late, gives that late order a value made partly of its own "late": the input looks far more telling in training than it will be for a new order, whose answer is unknown. On this page, the seller share computed on all rows with each order's own answer inside is leak 2.
*Why not the others:* B: more orders help only if they are orders whose answers would be known; the order's own answer never is. C: exam orders get the shares learned on training; cross fitting changes only the training values. D: scikit-learn has no such rule; a target statistic is a normal input when it is built honestly.

**2. B.** Taught in 'An honest exam: validation', part 4: "the late share of the scored orders differs from split to split: 7.53% in a random fold, 3.38% to 17.38% in the time folds. Precision follows the base rate, lift and AUC do not." This page needs the same care: leak 3's random exam has 6.70% late orders, the exam by time 3.61%, so lift and a second honest score on the same exam are given.
*Why not the others:* A: lift is larger, but that is not the reason; the reason is fairness across different late shares. C: precision can be computed on any fold. D: lift is computed from the top of the list, so it depends on it as much as precision does.

**3. C.** Taught in 'Is 70% really 70%? Calibration', part 9: the repair is learned on orders the model did not learn from, "never the training set: the model is too good on its own rows (part 6: the overconfident model looked calibrated on its 1,000 training orders), and a repair learned there would learn nothing". This page uses the same fact as a check: a large gap between the training score and the exam score (0.9720 against 0.6284 for the customer id) is a warning.
*Why not the others:* A: the training orders have labels; that is how the model learned. B: scikit-learn will fit a calibrator on whatever it is given; the rule is about honesty. D: a calibration set is usually smaller than the training set (half of three months, there).

**4. B.** Taught in 'Rare classes', common mistakes: "Resampling before the split, or SMOTE on all the data: made-up frauds built from exam frauds leak the exam into training." A made-up fraud between an exam fraud and its neighbour sits right next to the exam fraud, so the model is graded partly on near copies of what it learned. On this page it is check 5 (duplicates across the split) in a softer form: near copies instead of exact ones.
*Why not the others:* A: SMOTE has no such limit; it ran on 224,865 payments there. C: the exam keeps its 77 frauds. D: SMOTE chooses neighbours among the frauds it is given; it needs labels only to know which payments are frauds.

**5. C.** Taught in 'Precision and recall': precision is TP ÷ (TP + FP), and a list of 930 holds at most all 672 late orders, so the best precision is 672 ÷ 930 = 0.7226. On this page leak 1's list held 661 of the 672 (precision 0.7108): almost the best possible, a sign that the answer had leaked.
*Why not the others:* A: 0.0361 is the base rate, the precision of a random list. B: 0.0817 is the honest model's precision. D: a list of 930 with only 672 late orders available must hold at least 258 on-time ones.

**6. A.** Taught in 'ROC or precision-recall?': "the real details of a payment (shop, country, card) are secret, so the bank turned them with PCA (principal component analysis, a rotation of the columns into new ones that keep most of their spread). The model can use them; nobody can read them." For leakage, it means a timeline per column cannot be written for that data: nobody outside the bank can say when each detail was known, or whether the rotation was fitted on all the payments, both days.
*Why not the others:* B, C, D: none of these is in the data; there are 28 rotated columns, the amount, the time and the class.

**7. B.** Taught in 'Look before you model', theory part 9: "on the day of a real purchase, the other orders of that week have not arrived yet, so nobody knows whether the week is a storm. The random split let that knowledge leak from the future into training." On this page the same kind of leak, through training examples, made the seller id look useful in the random split (+0.0478) and harmful split by time.
*Why not the others:* A: the storms are real, but knowing a week's storm from orders of that same week is impossible at the purchase. C: dates are fine as long as they are known at the moment of prediction (the season, for example). D: the two splits answer different questions; only the split by time simulates real use.

**8. C.** Taught in 'What the weights mean', part 6: "The odds ratio per 10 kg falls from 1.1929 to 1.1134: the fee took over part of what the weight was saying ... The model predicts as well as before." A weight means "with the other inputs of this model held fixed". On this page the same thing, pushed to the extreme, explains leak 1: with `review_days` next to it, the promised days' weight went from −0.45 to −5.88, because together the two columns rebuild the answer.
*Why not the others:* A: the training log loss hardly moved (0.259476 to 0.259426). B: weights do depend on the other inputs; that was the point of the example. D: scikit-learn trains with correlated inputs; the weights become harder to read, not impossible to fit.

**9. D.** Taught in 'Joins and their traps', part 4: fan-out, "one row meeting several partners in a join, so that it appears several times in the result"; that page's key check lists `order_reviews` with 99,224 rows for 98,673 orders. This page's lab joins the reviews and keeps exactly one per order (the earliest, with `DISTINCT ON`), and `merge(..., validate="one_to_one")` stops if an order appears twice.
*Why not the others:* A: a join returns one row per matching pair, so it can add rows. B: an INNER JOIN drops orders with no review, not orders with several. C: PostgreSQL joins on repeated keys without complaint; that is why fan-out is a trap.

**10. D.** Taught in 'Likelihood and priors': the posterior mean (late + a) ÷ (n + a + b) pulls a small count towards the prior, more when there is little evidence. Two late orders are weak evidence, and 100% would be a wild input. scikit-learn's `TargetEncoder` does the same mixing on its own (its `smooth="auto"`), which is why the honest seller share of 'An honest exam: validation' used it, and why leak 2's raw share over all orders is doubly wrong: no smoothing, and answers from the exam.
*Why not the others:* A: the pull is towards 6.77%, but the seller's own orders still count; with many orders the seller's own share wins. B: nothing is removed; the belief adds 20 imaginary orders. C: it matters most for sellers with few orders; with 1,000 orders the pull is tiny.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** The review form is created after the parcel arrives, a median of 10.48 days after the purchase (99.99% of the orders: after the purchase). At the moment of prediction it does not exist. Added to the model it gave an exam AUC of 0.9948, and 661 of the 930 calls were right.
*Why not the others:* A, C, D: the zip codes, the promise shown at checkout and the basket all exist when the customer pays; their timeline says "known at the purchase".

**2. D.** Leak 2a (medians and scaling on all rows) changed the score by 0.0001: the median distance differed (435.63 km on all orders against 443.97 on the training orders), but a distance says nothing about the answer. The seller's late share over all orders contains the exam's answers and every order's own answer: AUC 0.8045. Contamination leaks as much as the contaminating statistic knows about the target.
*Why not the others:* A: the number of orders is not the issue; the answers inside them are. B: scikit-learn fits what it is given; in leak 2a the statistics really were computed on all rows (the audit showed 100% of training rows changing). C: the scaling was used as computed; it was harmless because it carries no answer.

**3. A.** `group_overlap()` found 5.04% of the random exam's orders with their customer also in training (910 customers on both sides). The model memorized the training customers (training AUC 0.9720), which shows as a huge gap, but memory helps only for customers who come back. The seller, who comes back all the time (99.31% overlap), was where leak 3's gain came from (+0.0478).
*Why not the others:* B: logistic regression uses one-hot columns; the training AUC of 0.9720 shows how much. C: the id was there at scoring; an exam customer never seen in training gets zeros in all customer columns. D: some customers' orders were late; the id has nothing to say about new customers.

**4. A.** As stored, the spring orders carried their own review dates and the seller shares included their answers: 0.9852 and 898 of 930. As they look at the purchase, no review exists and the seller shares use only the past: 0.5202 and 58 of 930, where the honest model gets 0.6604 and 249. On the summer exam the leaky model happened to score 0.7483 because short promises were the summer's best sign; one lucky period is not a model.
*Why not the others:* B: the spring months hold 20,550 orders, plenty to score. C: retraining would not bring back the review dates; they never exist at the purchase. D: the honest model uses only what exists at the purchase, so it scores the same as stored and at the purchase (0.6604 both).

**5. B.** Equal and opposite weights on two columns with similar spreads make the score depend on their difference: review day minus promised day. A review form sent after the promised day means a parcel delivered after the promised day, which is the label. The lab measured 8.32% of the orders with the form after the promised day, 79.11% of them late, against 0.08% of the others.
*Why not the others:* A: the large negative weight on promises only makes sense together with the large positive one on review days. C: the weight's weight fell to +0.07. D: the weights cancel only where the two columns move together; where they differ, that difference is exactly the answer.

**6. D.** Shuffling the exam's labels changes only what was computed from them: the seller share (caught in training and exam rows). `review_days` reads no label, so it passes, although it is the strongest leak. That is why the checklist has a timeline (check 2): the review date appears after the purchase in 99.99% of the orders.
*Why not the others:* A: passing one check does not make a column safe. B: duplicates are check 5, a different count. C: the other way round.

**7. C.** A target statistic carries part of the answer, so it rarely looks perfect alone. It showed in the jump (+0.0811 on the validation months), in the audit (47.11% of training rows and 63.14% of exam rows changed when the exam's labels were shuffled), and in the timeline (100% of its values depend on answers that arrive after the purchase, median 187.34 days). Several checks together catch what one misses.
*Why not the others:* A: the limit flags the obvious; quieter leaks pass it. B: duplicates have nothing to do with it. D: the id-like check looks at names, text with many values and whole numbers; the seller share is a decimal column named `seller_share_all`, which it does not flag.

**8. C.** Overlap is a fact about the split; leakage is about real use. Orbit's real orders next month will mostly come from known sellers, so knowing a seller's past is legitimate. It becomes a leak when real use meets new groups (a hospital's new patients) or when a group's rows on both sides share their answers in time: the random split put the same seller's same weeks on both sides, and the seller id looked useful there (+0.0478) and harmful split by time.
*Why not the others:* A: then every model of known customers would be leaky. B: a seller split answers "new sellers", which is not Orbit's main question ('An honest exam: validation'). D: the seller id identifies them exactly.

**9. D.** Those parcels were still travelling on the morning of 1 June; their labels (20.26% late: the late ones are the ones still on the way) arrived later. A model trained on 1 June could not have used them. The honest number for "trained on 1 June" is 0.7241; the course keeps 0.7343 for the model of the phase so that all pages compare the same model, and says so. A gap measured by delivery date, or a training set built only from labels known at the cut, fixes it.
*Why not the others:* A: the orders are right; only their timing matters. B: dropping late orders would teach the model that nothing is ever late. C: a random split leaks far more (half the training orders in the future).

**10. A.** The paper's avoidance has two stages: legitimacy tags (time stamps with sufficient precision on every observation) and a learn-predict separation (a cut in time: training examples from before, evaluation from after). It also warns that databases that overwrite records and keep one time stamp per row are "often the source of all evil".
*Why not the others:* B: an AUC limit is a detection heuristic, and it misses quiet leaks such as the seller share. C: more random folds keep the time leak. D: training on the test set is the leak itself.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What is data leakage? Give examples and say how you would detect it.

- **Definition:** information about the target available during training or evaluation that will not be available at **prediction time** in production (Kaufman, Rosset, Perlich, Stitelman: information "which should not be legitimately available to mine from"). Result: optimistic offline metrics, worse real performance.
- **Kinds with examples:**
  - **Target leakage** (leaking features): a feature recorded after the outcome. Ours: days until the review form was sent (form sent after delivery): AUC 0.7343 → 0.9948. Classic: "account number" for predicting who opens an account; IBM's customer websites crawled after the purchase ("Websphere").
  - **Train-test contamination**: preprocessing or target statistics fitted on all data before the split (scaling, imputation, feature selection, target encoding, resampling such as SMOTE). Ours: seller late share over all orders → 0.8045; the scaling alone: +0.0001.
  - **Leakage through examples**: same entities or same time periods on both sides (random split of temporal data, users in train and test, duplicates). Ours: random split + seller id +0.05 on its exam, harmful split by time. KDD Cup 2008's patient IDs.
- **Detection (a fixed checklist):** (1) **too good to be true**: single-feature AUC, the jump when one feature is added, train-vs-test gap, comparison with what the domain allows; (2) **timeline per feature** vs the moment of prediction; (3) **fit-on-train-only audit**: everything in a `Pipeline` inside CV; shuffle test labels or drop test rows and check features do not change; (4) **group overlap** between train and test; (5) **duplicates** across the split; (6) **id-like columns** and how much the model relies on them (drop-column importance); (7) **time split by default**, with labels known before the cut. Finally, an early field test (the paper's last detection method): offline against live performance.
- **Avoidance:** time stamps on every value, point-in-time feature generation, learn-predict separation by time, pipelines.

#### 2. Your new model scores an AUC of 0.99 offline, where the old one scored 0.73. What do you do before celebrating?

- Treat it as a bug until shown otherwise (Dorian Pyle, quoted by the paper: "too good to be true" performance is "a dead giveaway"; INFORMS 2010: ~30 teams above 0.9 AUC on stock moves, all tainted by future data).
- Rank features by single-feature AUC and by importance (drop-column, permutation); look at the top few by hand. Ours: one column at 0.93 alone.
- Write the timeline: for each top feature, when is it populated relative to the prediction moment? Check its source table's timestamps (ours: 99.99% after the purchase).
- Re-check the split (time-based? groups?), duplicates and overlap, and where every statistic was fitted.
- Simulate real use: rebuild the test features as they would exist at prediction time and rescore (ours: 0.9852 → 0.5202 on spring months).
- Only then, a **shadow deployment** (the new model runs next to the old one on real orders and is scored, without acting) on fresh data.

#### 3. What is the difference between target leakage and train-test contamination? How do you prevent each?

- **Target leakage:** the feature itself is not available at prediction time (filled in after, or caused by, the outcome). It leaks even with a perfect split. Prevent: define the prediction moment, keep a per-feature timeline / feature timestamps, build features with point-in-time logic, review new features against it. Our audit passed `review_days`; only the timeline caught it.
- **Train-test contamination:** the feature could be legitimate, but its computation used test rows (their values or labels): scaler, imputer, PCA, feature selection, target encoding, oversampling done before the split or outside CV. Prevent: split first, fit everything in a `Pipeline` inside each fold, cross-fitted target encoding (`TargetEncoder`), resample only training folds. Detect with a label-shuffle / row-removal audit.
- Size depends on the information content: our scaling on all rows +0.0001 AUC, our target statistic on all rows +0.07.

#### 4. Why must preprocessing be fitted inside cross-validation? When does it matter a lot and when hardly at all?

- Every fitted step learns parameters from data; fitted on all rows, it sees the validation fold, so the CV estimate no longer simulates new data. The `Pipeline` + `cross_validate` refits every step per fold.
- **Matters a lot:** steps that use the **labels** or select using them: target encoding, supervised feature selection, oversampling/SMOTE, tuning thresholds. Ours: seller share on all rows 0.7343 → 0.8045.
- **Matters little:** unsupervised statistics of inputs on large data (median, mean/std): ours 0.7343 → 0.7344 on the exam, 0.6211 vs 0.6211 in 5 time folds. Still do it right: on small data or with drifting inputs it can matter, and the habit prevents the costly cases.
- The same applies to the train/test split itself (fit on train, transform test) and to production (save the fitted pipeline).

#### 5. How can the same users on both sides of a split mislead you, and how do you check for it?

- With a user id (or a feature that works like one: a device fingerprint, an exact address, a distance with many decimals), a flexible model memorizes users; if test users are also in training, the score measures memory. Ours: customer one-hot, training AUC 0.9720, exam 0.6284.
- Check: **group overlap** (share of test rows whose group is in training: ours 5.04% customers, 99.31% sellers in a random split), the train-test gap, drop-column importance of id-like features (seller id worth +0.0478 on the random exam).
- Fix: decide what production meets. New users → `GroupKFold` / `GroupShuffleSplit`. Mostly known users → split by time and report known vs new users separately; known groups are fine as long as their features use only the past.
- Rows of one group that share an outcome at the same time (the same basket, the same week) are a leak in any random split: 39 exam orders were twins of a training order of the same customer.

#### 6. How do you build a training set without leakage from the data side?

- **Time-stamp everything** (the paper's legitimacy tags): event time and the time each value became known (ingestion time), for features and for labels.
- **Keep history**, not overwrite: slowly changing dimensions or snapshots, so you can rebuild "the customer as of March" ('The right version at the right time').
- **Point-in-time (as-of) joins** when generating training rows: for each example at time t, take the latest feature value with timestamp ≤ t (minus any delay in availability). Feature stores do this for you ('Features as they were then').
- **Label availability:** record when labels arrive; train only on labels known at the training cut, leave a gap (ours: 2,438 orders with labels unknown at the cut; 0.7343 vs 0.7241).
- **Join hygiene:** check grain and fan-out (one review per order, `validate="one_to_one"`), deduplicate before splitting, keep groups on one side when needed.
- **One feature definition** for training and serving to avoid training-serving skew; a written timeline per feature reviewed like code; checks such as `known_after()` run by the automatic tests on every new training table.

---

<!-- nav:start -->
**Previous:** [100 · An honest exam: validation](100-an-honest-exam-validation.md) · **Next:** [102 · Overfitting, bias and variance](102-overfitting-bias-and-variance.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 7 iterations)
<!-- nav:end -->
