# 100 · An honest exam: validation

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** find out whether a score means anything, by changing only the way the data is split. Take the late-delivery model of this phase (model A) and a version with one more input, each seller's past share of late orders (model B). Score both with six ways of cutting the 77,867 training orders into folds: at random, stratified, by customer, by seller, by time, and by time with a gap. The random split promises that B is clearly better (ROC-AUC +0.036, with a tiny spread); the split by seller says B adds nothing; the split by time says "maybe +0.004, maybe not". Then look at the exam once: on the 18,603 orders of June to August 2018, B is **worse** (0.7098 against 0.7343). The "best" score was the one that cheated.

**You will learn:** why a model needs three sets of data (training, validation, test) and why the test is touched once; what k-fold cross-validation is, what k means, how to read the mean and the spread of the folds, and what more folds cost; why a rare class needs a stratified split, measured on 1,000 orders with 39 late ones; how a random split cheats on data that happens in time, and the two checks that show it (how much of the training part lies in the future, how many sellers are on both sides); a split by time with a growing window, a sliding window and a gap (scikit-learn's `TimeSeriesSplit`), and why its large spread is the honest one; a group split for repeated customers or sellers (`GroupKFold`, `StratifiedGroupKFold`), and which question each split answers; why a win on validation must beat its own noise, and why the best of twenty coins looks like a model; nested cross-validation, named; and the answer to "how do you validate a model when the data has a time order or repeated users?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The model of this phase, the exam:** the first late-delivery model of 'The first model, end to end' (holes filled with training medians, three inputs put on one scale, scikit-learn's logistic regression), trained on the 77,867 orders bought before 1 June 2018 (`CUT_DATE`, the split by time of 'Look before you model'), and scored on the exam: the 18,603 orders bought from June to August 2018, 672 of them late (3.61%).
- **ROC-AUC:** the chance that a random late order gets a higher probability than a random on-time one, ties counting one half; 0.5 is a coin, 1 is perfect. The model's exam AUC is 0.7343 ('ROC-AUC by hand').
- **Precision, base rate, lift:** precision is the share of the orders called late that really are late; the base rate is the share of late orders in the data; lift is precision ÷ base rate, how many times better than a random pick. Leo's list, the 930 riskiest exam orders (one in twenty of the exam, over its 90 days), holds 76 late orders: precision 0.0817, lift 2.26 ('Precision and recall').
- **Validation set:** orders from the training period, kept out of training, on which choices are made; 'The threshold is a business decision' chose its threshold on March to May 2018 with a copy of the model trained on the orders before March.
- **Standard deviation, seed:** the typical distance of a list of numbers from their mean, computed for a sample by dividing by n − 1; a seed is the starting number that makes "random" choices the same on every run ('Randomness you can repeat').
- **Paired bootstrap:** drawing the cases again at random with replacement, the same cases for both versions, many times, to get a range for the difference of their scores ('Is the difference real?').
- **pandas, scikit-learn:** pandas is the Python library for tables (its table is the DataFrame); scikit-learn is the well-known library of ready-made models, scores and splitters.

> **From Priya, head of the shop:** A data scientist added each seller's record of late parcels to the late-delivery model, and his notebook says the new model is clearly better. Before we use it, and before sellers hear that their record counts against them, I want to know if that improvement is real. Please test it the way it will be used: on next month's orders, and on sellers who joined last week.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, compare the promises with the exam, try one more split, choose splits for three cases | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Precision and recall' and one from 'ROC-AUC by hand', the scores this page compares across splits; one from 'The threshold is a business decision', whose validation months come back here, and one from 'Is 70% really 70%? Calibration', which saw the same model behave differently in different months; one from 'Look before you model', which made the split by time, and one from 'The first model, end to end', whose pipeline is trained again in every fold. Three come from further back: 'Randomness you can repeat' (the spread of a few scores), 'Regularization: L1 and L2' (a setting to choose on validation) and 'Is the difference real?' (comparing two versions on the same cases). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 100` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; the **exam** (test set) is the 18,603 orders of June to August 2018 that the model never saw while learning, 672 of them late; the **training orders** are the 77,867 orders bought before 1 June 2018.

**1.** *(review: 'Precision and recall')* 7.53% of the training orders were late, and 3.61% of the exam orders. Suppose a model separates late from on-time orders equally well in both periods (the same recall and the same specificity at its threshold). Which of its scores do you expect to be lower on the exam?

- A. Recall, because there are fewer late orders to find
- B. Specificity, because there are more on-time orders to leave alone
- C. None: a model that separates equally well scores the same everywhere
- D. Precision: with fewer late orders, the same share of false alarms among the on-time orders gives more false alarms per caught order

**Your answer:**

**2.** *(review: 'ROC-AUC by hand')* On the exam, the late orders won U = 8,847,822 of the 12,049,632 (late, on-time) pairs, ties counting one half. What is the ROC-AUC, U ÷ (n_pos × n_neg), where n_pos is the number of late orders and n_neg of on-time ones?

- A. 0.2657
- B. 0.7343
- C. 0.8473
- D. 1.3619

**Your answer:**

**3.** *(review: 'Is 70% really 70%? Calibration')* The late-delivery model was well calibrated on its own training orders (expected calibration error 0.0029: its probabilities matched the real late shares), too low in the stormy spring of 2018, and about 2.5 times too high on the calm summer exam. What does that say?

- A. A check made on the data the model learned from promises nothing for another period: the probabilities must be checked on the period in which they will be used
- B. The model is broken and must be trained again with more inputs
- C. The expected calibration error cannot be computed on training orders
- D. The exam was scored by a different model

**Your answer:**

**4.** *(review: 'The threshold is a business decision')* The cheapest threshold on the exam was 0.1267, but that page used 0.0593, chosen on the orders of March to May 2018. Why choose on those months and not on the exam?

- A. The exam is too small to compute a cost on
- B. March to May had more late orders, so a threshold chosen there is safer
- C. A choice made on the exam fits the exam's luck and turns it into training data, so its score afterwards is too good; choices are made on a validation set, and the exam is used once at the end
- D. scikit-learn's `TunedThresholdClassifierCV` cannot read the exam orders

**Your answer:**

**5.** *(review: 'Look before you model')* A colleague cuts the 96,470 orders with `train_test_split(orders, test_size=0.2)` and no other settings. What does that do to our orders?

- A. It takes the newest 20% as the test set, like `split_by_time`
- B. It takes the oldest 20% as the test set
- C. It stops with an error, because the orders have dates
- D. It shuffles first (`shuffle=True` is its default), so every week has orders on both sides, and about half of the training orders are newer than a typical test order

**Your answer:**

**6.** *(review: 'The first model, end to end')* The model is a pipeline: fill the holes with medians (the middle values), put the columns on one scale, logistic regression. In 5-fold cross-validation it is trained again in each fold, on that fold's training part. In fold 3, where do the medians come from that fill a missing weight in the part being scored?

- A. From the training part of fold 3 only, as `fit()` learned them; the scored part is treated like brand-new orders
- B. From all 77,867 training orders, computed once before the folds are made
- C. From the scored part itself, so that each hole matches its neighbours
- D. From the exam orders

**Your answer:**

**7.** *(review: 'Randomness you can repeat')* Five folds gave the AUCs 0.60, 0.62, 0.62, 0.62 and 0.64. What is their sample standard deviation (the squared distances from the mean, added up, divided by n − 1, then the square root)?

- A. 0.0002
- B. 0.0126
- C. 0.0141
- D. 0.0200

**Your answer:**

**8.** *(review: 'Regularization: L1 and L2')* In scikit-learn 1.10, `LogisticRegression(alpha=...)` sets the strength of the L2 price (the sum of the squared weights, added to the loss the model makes small). What does a much larger alpha, say 10,000, do?

- A. It makes the model use more inputs
- B. It removes the bias (the starting number of the model)
- C. Nothing, because the inputs are standardized
- D. It pulls the weights harder towards 0, so the probabilities change less from one order to another

**Your answer:**

**9.** *(review: 'Precision and recall')* Leo's list always holds the 930 riskiest exam orders. When a new model changes which orders are on it, why do its precision and its recall rise and fall together?

- A. Precision and recall are always equal
- B. The base rate is fixed, so both scores are fixed too
- C. Both are TP (the caught late orders) divided by a fixed number, 930 for precision and 672 for recall, so each extra caught order raises both
- D. F1 is their harmonic mean, which ties them together

**Your answer:**

**10.** *(review: 'Is the difference real?')* Two versions are scored on the same cases. Why does a paired comparison (case by case) give a narrower range for their difference than two separate ranges?

- A. It uses more cases
- B. The luck of which cases are easy is the same for both versions and cancels in each pair; only the cases that changed carry information
- C. Paired ranges use 90% instead of 95%
- D. It leaves out the cases where the versions disagree

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Three sets of data, folds, stratification, a random split that cheats, splits by time, splits by group, the exam once, choosing without fooling yourself, and how to pick the split. Every new word is explained the first time it appears. Every number about the shop comes from [`validate.py`](../../labs/100-an-honest-exam-validation/validate.py) (practice step 1), run on this server; its full output is in [`results.md`](../../labs/100-an-honest-exam-validation/results.md).

**Two models.** **Model A** is the model of this phase: the pipeline of [`train.py`](../../src/orbit/models/delivery/train.py) with its three inputs (distance from the seller, weight, promised days). **Model B** is A plus one input, **the seller's late share**: of the seller's orders in the training part, the share that arrived late. Every order is counted under the seller of its first item (1,275 orders have more than one seller). An input built from the answers (the labels) of other examples is called a **target statistic**, or **target encoding**. We let scikit-learn's `TargetEncoder` compute it, because it avoids two traps on its own: a seller with three orders does not get 0% or 100% (its share is mixed with the overall share, more so when it has few orders), and while the model learns, each training order's value is computed without its own answer (the training part is cut into 5 folds, and each fold gets values computed from the other four; this is called **cross fitting**). A seller never seen in training gets the overall late share. Why this input: sellers do differ. Among the 173 sellers with at least 100 training orders, the late share runs from 0% to 29.52% (the middle half from 4.37% to 9.54%). If a seller's record helps, B should beat A. And it is the kind of input that makes the split matter, because it is about one seller and is made from answers.

### 1. Three sets: training, validation, test

A model's score is only worth something if it is measured on examples the model did not learn from. 'Look before you model' made two sets: the **training set** (what the model learns from) and the **test set** (the exam it never sees). One more set is needed as soon as you **choose** anything: a model, an input, a setting, a threshold.

A school picture: the **training set** is the homework, which you may look at as often as you like. The **validation set** is the mock exams: you use them to decide how to study (which method, how much practice), so after a few rounds you have adapted to them. The **test set** is the real exam: you sit it once, and its score is what you report. If you peeked at the real exam to decide how to study, your grade would say how well you learned that exam, not the subject.

| Set | Used for | Ours |
|---|---|---|
| **training** | fitting the model (weights, medians, the seller shares) | the 57,317 orders bought before March 2018 |
| **validation** | choosing: model A or B, the strength `alpha`, the threshold | the 20,550 orders of March to May 2018 (10.11% late) |
| **test** (the exam) | one honest score at the very end | the 18,603 orders of June to August 2018 (3.61% late) |

This is the **holdout** method: parts of the data are held out, once, by a fixed rule. After the choices are made, the chosen model is usually trained again on training + validation (all 77,867 orders) and then scored on the exam. 'The threshold is a business decision' used exactly these three parts for its threshold. Each choice made on the exam turns it a little into training data: part 8 shows how much luck one look can buy.

### 2. k-fold cross-validation: every order scored once

One validation set gives one number, and one number can be lucky. **k-fold cross-validation** reuses the data: cut it into **k folds** (k parts of nearly equal size); train on k − 1 folds and score on the fold left out; do this k times, so that every fold is left out once. You get k scores, and you report two numbers:

> mean = (s₁ + s₂ + … + s_k) ÷ k

Read it as "the mean is the k fold scores added up, divided by k".

> spread = √(((s₁ − mean)² + … + (s_k − mean)²) ÷ (k − 1))

Read it as "the spread is the square root of the squared distances from the mean, added up and divided by k minus 1": the sample standard deviation of 'Randomness you can repeat'. Worked on the five time folds of part 5 below, AUC 0.6531, 0.5921, 0.5360, 0.5954 and 0.7288: the sum is 3.1054, the mean **0.6211**; the distances from it are +0.0320, −0.0290, −0.0851, −0.0257 and +0.1077; their squares add up to 0.02137; divided by 4, 0.00534; the square root is **0.0731**. We write it **0.6211 ± 0.0731**.

**What k means, and what it costs.** With k = 5, each model learns from 4/5 of the data and is scored on 1/5; with k = 10, it learns from 9/10 and is scored on 1/10. The work grows with k: k models are trained. Model A on the 77,867 training orders (stratified folds, part 3; medians of 3 runs):

| k | Models trained | Orders each learns from | Orders each scores | AUC mean ± spread | Time |
|---|---|---|---|---|---|
| 2 | 2 | ~38,933 | ~38,933 | 0.6234 ± 0.0057 | 0.10 s |
| 5 | 5 | ~62,293 | ~15,573 | 0.6233 ± 0.0067 | 0.29 s |
| 10 | 10 | ~70,080 | ~7,786 | 0.6232 ± 0.0141 | 0.61 s |
| 20 | 20 | ~73,973 | ~3,893 | 0.6233 ± 0.0191 | 1.32 s |

The mean hardly moves. The spread **grows** with k, because each fold is smaller and a score on fewer orders is noisier; it says how much one fold's score moves, not how sure the mean is. The time grows about as fast as k. For our model it is a second; for a model that trains for an hour, k = 10 is ten hours. Common choices are k = 5 or 10; when training is expensive or the data is large, a single holdout is often enough. (Leaving out one example at a time, k = n, is called **leave-one-out**; it is rarely worth its cost.)

### 3. Stratified folds: a rare class needs them

When folds are cut at random, the late orders fall where they fall. A fold of n orders, each late with the chance p, holds on average n × p late orders, give or take:

> √(n × p × (1 − p))

Read it as "the square root of n times p times one minus p": the spread of a count of rare events. For the training folds, n = 15,573 and p = 0.0753: on average 1,173 late orders, give or take √(15,573 × 0.0753 × 0.9247) = **33**. The lab's random folds held 1,191, 1,159, 1,128, 1,212 and 1,172 (7.24% to 7.78%): a small wobble, because the folds are large.

On a small set with a rare class the wobble decides everything. The lab drew 1,000 exam orders (seed 0), 39 of them late (3.9%), and cut them into 10 folds of 100 orders. On average 3.9 late per fold, give or take √(100 × 0.039 × 0.961) = **1.9**:

| 10 folds of 100 orders | Late orders per fold | Splits with a fold of 0 or 1 late order (200 seeds) | Typical spread of late per fold |
|---|---|---|---|
| `KFold` (random) | 5, 2, 5, 2, 3, 4, 7, 2, 5, 4 | **116 of 200** | 1.84 |
| `StratifiedKFold` | 3, 4, 4, 4, 4, 4, 4, 4, 4, 4 | **0 of 200** | 0.32 |

A fold with no late order has no AUC at all (there is no (late, on-time) pair), and a fold with one late order has an AUC decided by that single order. **Stratified** folds keep the share of each class the same in every fold (scikit-learn's `StratifiedKFold`): each fold got 3 or 4 of the 39. Stratify whenever the class you care about is rare and the data is not huge: fraud, illness, late parcels in a small slice. With 77,867 orders it changes little (the AUC spread went from 0.0060 to 0.0067: noise), but it never hurts a yes/no task. `train_test_split(..., stratify=y)` does the same for one holdout.

### 4. A random split on our orders: the score that cheats

Now the six ways, on the 77,867 training orders, 5 folds each, seed 0. Each line gives the mean ± spread over the folds; "B − A" is the mean of the per-fold differences (paired, as in 'Is the difference real?': both models are scored on the same orders of each fold). The last two columns are **checks of honesty** that the lab computes for every split: the share of scored orders whose seller also sold in the training part, and, for a typical scored order, the share of the training orders bought **after** it.

| Split | A: AUC | B: AUC | B − A: AUC | B − A: lift | Seller also in training | Training orders in the future |
|---|---|---|---|---|---|---|
| random (`KFold`) | 0.6235 ± 0.0060 | 0.6594 ± 0.0073 | **+0.0359 ± 0.0023** | +0.33 | 99.2% | 50.0% |
| stratified (`StratifiedKFold`) | 0.6233 ± 0.0067 | 0.6585 ± 0.0059 | +0.0352 ± 0.0029 | +0.35 | 99.2% | 50.0% |
| groups of customers (`GroupKFold`) | 0.6234 ± 0.0063 | 0.6601 ± 0.0091 | +0.0367 ± 0.0040 | +0.34 | 99.3% | 50.0% |
| groups of sellers (`GroupKFold`) | 0.6219 ± 0.0129 | 0.6220 ± 0.0133 | **+0.0001 ± 0.0005** | +0.01 | **0.0%** | 50.1% |
| time (`TimeSeriesSplit`) | 0.6211 ± 0.0731 | 0.6252 ± 0.0563 | **+0.0041 ± 0.0187** | −0.11 | 89.9% | **0.0%** |
| time, gap of 3,000 orders | 0.6210 ± 0.0748 | 0.6242 ± 0.0599 | +0.0031 ± 0.0176 | −0.13 | 87.7% | 0.0% |

(Precision of the riskiest 5% and lift for every line are in the lab output. We compare lift rather than precision across splits because the late share of the scored orders differs from split to split: 7.53% in a random fold, 3.38% to 17.38% in the time folds. Precision follows the base rate, lift and AUC do not, as 'Precision and recall' and 'ROC-AUC by hand' showed.)

Read the first line as the data scientist's notebook did: B beats A by 0.036 of AUC, and the five folds agree within ±0.002. It looks like a sure win. The two checks say what is going on. In a random split, **99.2%** of the scored orders have their seller in the training part, and **half** of the training orders lie in the future of the order being scored. So B's "seller's late share" for an order of 15 March 2018 is computed partly from that seller's orders of 20 March, 2 April, 10 May: the same stormy weeks ('Look before you model' found five weeks in February and March 2018 with up to one order in four late), whatever made them late. Nobody knows those answers on 15 March. The model is graded on a test whose answers leaked into one of its inputs.

The other lines take the cheat apart:

- **Groups of customers** changes nothing: only 5,921 orders (6.14%) come from customers with more than one order, so keeping customers apart barely changes the folds.
- **Groups of sellers** removes the seller: no scored order has its seller in training. B's new input becomes the same overall share for everybody, and B = A to the fourth decimal. This line answers "does the seller's record help for a brand-new seller?": no, by construction.
- **Time** removes the future but keeps most sellers (89.9%): the gain shrinks from +0.036 to +0.004, with a spread of ±0.019 around it, and B's lift is lower than A's. So most of the random split's gain came from knowing the seller's **future**, not the seller's past.

Nothing here is a bug in the model or in scikit-learn. Every number is computed correctly. The split asked the wrong question. When a feature or a split lets the answer reach the model in a way that will not exist on the day of real use, it is called **leakage**; 'Leakage: when the answer hides in the data' plants three leaks on purpose and builds the checks that catch them. Here we only see that the split alone can create one.

### 5. Splits by time: growing windows, sliding windows, gaps

For data that happens in time, the honest question is "trained on the past, how good is the model on the next period?". The split of 'Look before you model' answers it once (train before 1 June 2018, test after). **Time-based cross-validation** answers it several times, with several cut dates: train on everything before a cut, score the block after it, move the cut forward, repeat. This is also called **rolling-origin** evaluation or **walk-forward validation**.

scikit-learn's `TimeSeriesSplit(n_splits=5, *, max_train_size=None, test_size=None, gap=0)` (signature checked with `help()` in version 1.10) does it on rows that are **already sorted by time** (ours are: `load_orders()` sorts by purchase time). It cuts the rows into n_splits + 1 blocks and, in fold i, trains on blocks 1 to i and scores block i + 1. The training part grows: a **growing window** (or expanding window). Our five folds:

| Fold | Training orders, up to | Scored orders, period | Late in scored part | AUC A | AUC B |
|---|---|---|---|---|---|
| 1 | 12,982, to 18 Jun 2017 | 12,977, 18 Jun to 27 Sep 2017 | 3.38% | 0.6531 | 0.6561 |
| 2 | 25,959, to 27 Sep 2017 | 12,977, 27 Sep to 4 Dec 2017 | 9.14% | 0.5921 | 0.5994 |
| 3 | 38,936, to 4 Dec 2017 | 12,977, 4 Dec 2017 to 6 Feb 2018 | 6.13% | 0.5360 | 0.5542 |
| 4 | 51,913, to 6 Feb 2018 | 12,977, 6 Feb to 3 Apr 2018 | 17.38% | 0.5954 | 0.6145 |
| 5 | 64,890, to 3 Apr 2018 | 12,977, 3 Apr to 31 May 2018 | 5.26% | 0.7288 | 0.7019 |

Two things to see. The **spread is real**: the same model scores 0.536 in the winter and 0.729 in the spring, because what makes a parcel late changes from season to season (the Black Friday rush, the stormy weeks of February and March 2018). A world that changes under a model is called **drift** ('Look before you model' named it). The random split's ±0.006 was not "the model is stable"; it was "the folds are all the same mixture of all months". The time folds' ±0.073 is the honest answer to "how much can the next period surprise us?". And the folds **disagree about B**: better in four, worse in the last and most recent one. That is what +0.004 ± 0.019 means: not shown.

**A sliding window.** `max_train_size=20_000` keeps only the newest 20,000 orders for training in each fold (a **sliding window**, or rolling window): older orders are dropped when they may no longer look like today. For model A it gave 0.6220 ± 0.0704, about the same as the growing window here (0.6531, 0.5842, 0.5520, 0.5913, 0.7296 against 0.6531, 0.5921, 0.5360, 0.5954, 0.7288).

**A gap.** At the moment of a real prediction, the newest orders have no answer yet: a parcel bought yesterday has not been delivered. If the training part runs right up to the cut, it contains answers that would not be known at the cut. In our folds, between 1,427 and 4,479 training orders were delivered after their fold's scoring period began. `gap=3_000` leaves 3,000 orders out between the training part and the scored part. Because `TimeSeriesSplit` counts **rows, not days**, those 3,000 orders covered 27 days in the quiet summer of 2017 and only 9 days before Christmas, and 54 to 1,750 training answers were still unknown at the start. Two lessons: a gap in rows is not a gap in time (for a gap in days, choose the rows by date yourself, for example "delivered before the cut"), and here the gap changed the scores little (A 0.6210 against 0.6211). A gap matters most when the target is computed over a window of time (sales of the next 30 days) or when neighbouring rows share information. Finance calls the gap an **embargo**.

### 6. Splits by group: repeated users and sellers

Many datasets have several rows per person or per thing: the orders of one customer, the rides of one driver, the X-rays of one patient. A random split puts some of a group's rows into training and others into scoring. The model can then recognize the group ("this patient's X-rays look like this") instead of learning the general rule, and the score says how well it does on people it has already met. A **group split** keeps all the rows of one group on the same side (scikit-learn's `GroupKFold`; for one holdout, `GroupShuffleSplit`). Our checks show it working: 0.0% of the scored orders have their seller in training.

`GroupKFold(n_splits=5, *, shuffle=False, random_state=None)` balances the **number of rows** per fold; `shuffle` and `random_state` arrived in version 1.6. A group split cannot balance the classes as well, because whole groups move together: the late share of the five seller folds was 8.21%, 8.11%, 6.90%, 7.04% and 7.24%. `StratifiedGroupKFold(n_splits=5, shuffle=False, random_state=None)` (it exists, checked in 1.10) does both: groups apart and the late share kept close: 7.55%, 7.53%, 7.52%, 7.52%, 7.53%.

**Which split answers which question?** This is the heart of the matter, and it is Priya's question. Each split simulates one situation:

| Question | Split that simulates it | B − A here |
|---|---|---|
| "How good is it on next month's orders?" | by time (the cut, or time folds) | +0.004 ± 0.019: not shown |
| "How good is it for a seller who joined last week?" | by seller groups | +0.0001: nothing |
| "How good is it on more orders from the same weeks and sellers it already saw?" | random | +0.036, a question nobody asks in real use |

Both real questions matter, and they can be combined (train before a cut, score only the new sellers after it). On the exam, 16,201 of the 18,603 orders (87.1%) came from sellers who had already sold in the training period, so for Orbit the time split is the main exam and the group split a second check. A group split is **not** automatically the stricter or the better one: if almost every future order comes from known customers, a group split is too pessimistic about inputs such as "this customer's past orders".

### 7. The exam, once

Only now, with the choices made (part 8 says how), the exam is opened: both models trained on all 77,867 training orders, scored on the 18,603 exam orders.

| Model | Exam AUC | Riskiest 5% (930 orders): late | Lift | AUC, known sellers (16,201 orders) | AUC, new sellers (2,402 orders) |
|---|---|---|---|---|---|
| A | **0.7343** | 76 | 2.26 | 0.7370 | 0.7110 |
| B | **0.7098** | 74 | 2.20 | 0.7099 | 0.7088 |

B − A on the exam: **−0.0245**, with a 95% paired bootstrap range of −0.0341 to −0.0141: B is worse, and the range is far from 0. Even on the orders of sellers it knew, B lost (0.7099 against 0.7370): a seller's lateness in the past did not carry into the summer, while the input made the model lean on it. The random split had promised +0.036 with a spread of ±0.002; the truth was −0.025, more than twenty spreads away. The split by time had said "+0.004 ± 0.019, not shown": cautious, and right not to trust B.

Look also at A alone: every split on the training months put it near 0.62, and the exam gave 0.73. The summer of 2018 happened to be an easy period for this model. No cross-validation on older months can promise one number for a new period; the time folds at least showed how far a period can swing (0.536 to 0.729).

### 8. Choosing on validation without fooling yourself

**The validation months.** On the three parts of part 1 (train before March 2018, validate March to May), the lab scored five candidates:

| Candidate (trained on the 57,317 orders before March) | Validation AUC | Precision of riskiest 5% | Lift |
|---|---|---|---|
| A, `alpha=1` (the default) | 0.6604 | 0.2578 | 2.55 |
| B, `alpha=1` | **0.6640** | 0.2160 | 2.14 |
| A, `alpha=0` (no price) | 0.6603 | 0.2578 | 2.55 |
| A, `alpha=100` | 0.6614 | 0.2578 | 2.55 |
| A, `alpha=10000` | 0.6609 | 0.2412 | 2.39 |

`alpha` is the strength of the L2 price of 'Regularization: L1 and L2' in scikit-learn 1.10's `LogisticRegression` (larger pulls the weights harder towards 0); a setting like this, fixed before training rather than learned from the data, is called a **hyperparameter**. Picking the highest validation AUC would pick B. But B's lead is +0.0036, and the paired bootstrap on the 20,550 validation orders (1,000 draws, seed 0) gives a 95% range of **−0.0054 to +0.0117**: it holds 0. A win that is smaller than its own noise is not a win. A sensible rule: **keep the simpler model unless the more complex one wins by more than the noise**, on validation and, for data in time, on the time folds too. Both said "not shown" for B, so the rule keeps A, and the exam agreed. The `alpha` values differ in the third decimal: any of them is fine, and the default stays.

**Why the exam is touched once.** Each time you look at the exam and change something, you pick, among several versions, the one the exam happened to like. The lab made 20 "models" that know nothing: each gives every order a fixed random score (seeds 0 to 19). On the exam their AUC ran from 0.4811 to **0.5221**. The best one, coin 0, looks like a weak model. Scored on the validation months, the same coin gets **0.4987**: a coin. With 20 real models, a few thousandths of the winner's lead are this kind of luck, and the more versions you compare on one set, the more luck the winner carries. This is why the choice is made on validation and the exam gives one honest number afterwards; once the exam has been used to choose, it has become a validation set, and you need fresh data for an honest score.

**Nested cross-validation.** If the choices themselves are made by cross-validation (for example `GridSearchCV`, which tries every value of a hyperparameter with k-fold cross-validation), the best cross-validated score is again the winner of a contest, and optimistic. **Nested cross-validation** puts the whole choice inside another loop: an **outer** loop of folds for scoring, and inside each outer training part an **inner** cross-validation that makes the choice. The outer scores then measure the whole recipe "choose, then train", honestly. It costs outer k × inner k × candidates fits. It is used when data is too small to spare a fixed test set; for data in time, both loops must be splits by time.

### 9. How to choose the split

Ask these questions before training anything, and write the answers next to the score:

1. **How will the model be used?** On future examples (orders, rides, payments, clicks): split by time, always; score on the latest period, the way 'Look before you model' did.
2. **Do examples come in groups** (customers, sellers, patients, devices)? Will the model meet new groups in real use? Keep groups apart, at least in one check. If it mostly meets known groups, split by time and report new and known groups separately.
3. **Is the class rare?** Stratify (with groups: `StratifiedGroupKFold`); with time, keep periods long enough to hold enough rare cases.
4. **Are answers known late?** Leave a gap, in days, equal to the time it takes for an answer to arrive.
5. **Is anything chosen?** Then you need validation (or inner folds) and an untouched test set.
6. **Report the spread**, not only the mean, and compare models on the same folds (paired).

Two warning signs that the split is wrong: a model that is much better in cross-validation than on the newest data, and a new input that helps a lot in a random split and nothing in a split by time or by group. Both happened here.

### Key terms

| Term | Meaning |
|---|---|
| **Training set** | The examples a model learns from (weights, medians, encodings) |
| **Validation set** | Examples kept out of training and used to choose a model, a setting or a threshold; March to May 2018 here |
| **Test set (holdout test)** | Examples used once, at the end, for one honest score; never used to choose; the exam of June to August 2018 |
| **Holdout** | Setting fixed parts of the data aside, once, for validation or testing |
| **k-fold cross-validation** | Cut the data into k folds; train on k − 1, score the one left out; repeat k times so that every fold is scored once; report the mean and the spread |
| **Fold** | One of the k parts of the data in cross-validation |
| **Spread over folds** | The sample standard deviation of the k fold scores; it shows how much one fold's score moves (A, time folds: ± 0.0731) |
| **Stratified split** | Folds that keep each class's share the same as in the whole data (`StratifiedKFold`); needed for rare classes |
| **Random split** | Shuffle the examples and cut; fine for independent examples, wrong for data in time or in groups |
| **Time-based split** | Train on older examples, score newer ones; several cuts give time-based cross-validation (rolling origin, walk-forward) |
| **Growing (expanding) window** | Time folds whose training part keeps all older data (`TimeSeriesSplit` default) |
| **Sliding (rolling) window** | Time folds whose training part keeps only the newest examples (`max_train_size`) |
| **Gap (embargo)** | Examples left out between training and scoring, so that answers not yet known at the cut are not used |
| **Group split** | All examples of one group (customer, seller, patient) on the same side (`GroupKFold`, `StratifiedGroupKFold`, `GroupShuffleSplit`) |
| **Target statistic (target encoding)** | An input computed from the labels of other examples, such as a seller's late share; scikit-learn's `TargetEncoder` |
| **Cross fitting** | Computing a training example's target statistic from the other folds, so that its own label never enters its own input |
| **Hyperparameter** | A setting chosen before training rather than learned, such as `alpha`; chosen on validation |
| **Nested cross-validation** | An outer loop of folds for scoring, with an inner cross-validation inside each outer training part for the choices |
| **Leakage** | Information that reaches the model in evaluation but will not exist at the moment of real use; here created by the random split |

### Common mistakes

- Splitting data that happens in time at random. Half of the training orders were newer than the order being scored, and model B's seller input looked worth +0.036 of AUC; the exam said −0.025.
- Trusting a small spread from random folds. ±0.006 meant "all folds are the same mixture of months", not "the next period will score the same"; the time folds swung from 0.536 to 0.729.
- Choosing a model, an input or a threshold on the test set, or looking at it again after each change. The best of 20 coins scored 0.5221 on the exam and 0.4987 elsewhere.
- Calling a small win on validation a win. +0.0036 with a range of −0.0054 to +0.0117 is "not shown"; keep the simpler model.
- Forgetting groups. A model scored on rows of people (or sellers) it already saw measures memory, not the general rule. Count how many scored rows have their group in training (99.2% in our random split).
- Using a group split blindly. It answers "new groups"; if real use is mostly known groups, also split by time and report both.
- Not stratifying a rare class on small data: 116 of 200 random splits of 1,000 orders had a fold with 0 or 1 late order.
- Giving `TimeSeriesSplit` rows that are not sorted by time, or reading its `gap` as days. It works on row positions: sort first, and choose a gap by date when the time matters.
- Fitting anything (medians, scaling, a target statistic) on all the data before splitting. Keep every step inside the pipeline, so that each fold fits it on its own training part.
- Passing text ids to `GroupKFold(shuffle=True)`. With the 2,437 sellers' 32-letter ids it took 3.2 s on our server; with whole numbers from `pd.factorize` 0.010 s. The folds differ between the two, because they depend on the order of the ids.

### Read more

- scikit-learn user guide, [*Cross-validation: evaluating estimator performance*](https://scikit-learn.org/stable/modules/cross_validation.html): k-fold, stratified, group and time-series splits, with pictures of each splitter.
- scikit-learn documentation, [*TimeSeriesSplit*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) (`gap`, `max_train_size`), [*GroupKFold*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html) and [*StratifiedGroupKFold*](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.StratifiedGroupKFold.html).
- scikit-learn documentation, [*TargetEncoder*](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.TargetEncoder.html), on the cross fitting that keeps an example's own label out of its encoding.
- scikit-learn example, [*Nested versus non-nested cross-validation*](https://scikit-learn.org/stable/auto_examples/model_selection/plot_nested_cross_validation_iris.html): how much the non-nested score flatters.
- Rob J. Hyndman and George Athanasopoulos, *Forecasting: Principles and Practice*, [*Time series cross-validation*](https://otexts.com/fpp3/tscv.html): the rolling origin, with a picture.
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012): why a split must respect what is known at the moment of prediction. It comes back in 'Leakage: when the answer hides in the data'.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. The lab reads the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Lab** iteration: the experiment is ready, in [`labs/100-an-honest-exam-validation/`](../../labs/100-an-honest-exam-validation/) (`labs/` holds one folder per experiment, with its script and its results). You run it, read what it says, try one more split yourself, and decide which split answers which question.

### 1. Run the lab (2 min)

```bash
uv run python labs/100-an-honest-exam-validation/validate.py
```

`uv run` runs the script with the project's libraries. It takes about 35 seconds. Open [`validate.py`](../../labs/100-an-honest-exam-validation/validate.py) while it runs: its top lists the nine parts and explains every word (**fold**: one of the k parts; **validation set**: data used to choose; **stratified**: the same share of late orders in every fold; **group split**: all orders of one seller on one side; **target statistic**: an input made from other orders' answers). Every function says what goes in and what comes out. What it printed on our server (parts 3 and 7; long lines cut at the end; the full output is in [`results.md`](../../labs/100-an-honest-exam-validation/results.md)):

```
3. Six ways to cross-validate on the training orders (5 folds each, seed 0)
   mean ± spread over the folds; B - A = mean of the per-fold differences
   random (KFold)
     A  AUC 0.6235 ± 0.0060  precision@5% 0.1802 ± 0.0122  lift 2.3927 ± 0.1150
     B  AUC 0.6594 ± 0.0073  precision@5% 0.2049 ± 0.0110  lift 2.7205 ± 0.0965
     B - A  AUC 0.0359 ± 0.0023  lift 0.3278 ± 0.1599 | seller also in training 99.2%, training ...
   ...
   groups of sellers (GroupKFold)
     A  AUC 0.6219 ± 0.0129  precision@5% 0.1779 ± 0.0151  lift 2.3767 ± 0.1797
     B  AUC 0.6220 ± 0.0133  precision@5% 0.1788 ± 0.0161  lift 2.3885 ± 0.1760
     B - A  AUC 0.0001 ± 0.0005  lift 0.0118 ± 0.0162 | seller also in training 0.0%, training ...
   time (TimeSeriesSplit)
     A  AUC 0.6211 ± 0.0731  precision@5% 0.1849 ± 0.0928  lift 2.4334 ± 0.6176
     B  AUC 0.6252 ± 0.0563  precision@5% 0.1803 ± 0.1027  lift 2.3186 ± 0.5162
     B - A  AUC 0.0041 ± 0.0187  lift -0.1147 ± 0.2493 | seller also in training 89.9%, training ...

7. The exam, once: trained on all 77,867 training orders, scored on 18,603 exam orders
   A  AUC 0.7343  precision@5% 0.0817 (76 of 930 calls late)  lift 2.26
      sellers seen in training  16,201 orders, 577 late: AUC 0.7370
      new sellers                2,402 orders,  95 late: AUC 0.7110
   B  AUC 0.7098  precision@5% 0.0796 (74 of 930 calls late)  lift 2.20
      sellers seen in training  16,201 orders, 577 late: AUC 0.7099
      new sellers                2,402 orders,  95 late: AUC 0.7088
   B - A on the exam: AUC -0.0245, 95% paired bootstrap range -0.0341 to -0.0141 (1,000 draws, seed 0)
```

We ran it three times: the three runs printed the same numbers except the timings (k = 20 folds took 1.32, 1.28 and 1.43 s). Every random step has a seed written next to it in the script.

### 2. The promise against the truth (3 min)

Put part 3 next to part 7 and fill in, on paper or in your head:

| | What the split promised for B − A | What the exam gave |
|---|---|---|
| random | +0.0359 ± 0.0023 | −0.0245 |
| groups of sellers | +0.0001 | (the exam has 87.1% known sellers) |
| time | +0.0041 ± 0.0187 | −0.0245 |

What to look at in the rest of the output:

- **Part 1:** how often a seller comes back (median 7 training orders, the largest seller 1,553) and how rarely a customer does (6.14% of the orders).
- **Part 2:** the late orders per fold with and without stratification, on the training orders and on 1,000 exam orders.
- **Part 4:** the five time folds, their seasons and their late shares, the gap in days, the sliding window.
- **Parts 5, 6 and 8:** the cost of more folds, the candidates on validation with the bootstrap of B − A, and the best of twenty coins.
- **Part 9:** the same `GroupKFold` with text ids and with whole numbers, and `StratifiedGroupKFold`.

### 3. Try one more split yourself (3 min)

The lab's functions can be used from your own code. This snippet runs `StratifiedGroupKFold` (sellers kept apart **and** the same late share in every fold) on both models. Paste it into the terminal; about 5 seconds:

```bash
uv run python - <<'EOF'
import sys

sys.path.insert(0, "labs/100-an-honest-exam-validation")  # so that Python finds validate.py
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold

import validate as v  # the lab as a module: its functions, without running its main()

data = v.load_data()  # 96,470 orders with the inputs, the seller and the customer
train, test = v.split_by_time(data)  # the cut of 'Look before you model': 1 June 2018
sellers = pd.factorize(train["seller_id"])[0]  # one whole number per seller (lab part 9)
y = train["late"].to_numpy()  # the labels: 1 = late
# Each seller on one side only, AND the same share of late orders in every fold; seed 0.
splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=0)
pairs = list(splitter.split(train, y, groups=sellers))
seen, future = v.honesty(train, pairs)  # the two checks of the lab's part 3
print(f"seller also in training {seen:.1%}, training orders in the future {future:.1%}")
for name in ("A", "B"):
    folds = v.cross_validate(name, train, pairs)  # one row per fold: AUC, precision@5%, lift
    print(name, "AUC", v.mean_spread(folds[:, 0]), " lift", v.mean_spread(folds[:, 2]))
EOF
```

What it printed on ours:

```
seller also in training 0.0%, training orders in the future 50.0%
A AUC 0.6235 ± 0.0079  lift 2.3941 ± 0.3505
B AUC 0.6235 ± 0.0078  lift 2.3839 ± 0.3555
```

The checks say what the split does: no seller on both sides, and still half of the training orders in the future (a group split does not respect time). B equals A again: for new sellers, the seller input is the overall share. Change one thing and run it again, for example `n_splits=10`, or `groups` built from `train["customer_unique_id"]` instead of the sellers.

### 4. Choose the split (2 min)

For each case, write one line: which split, and why. Compare with [Answers: practice](#answers-practice).

1. Tomás wants to know how well a model of ride arrival times will do next month.
2. A hospital trains a model on 50,000 X-rays of 8,000 patients and will use it on new patients.
3. A model flags fraud among 10,000 card payments with 30 frauds, all from the same week, with no repeat cardholders.

### What you built

- A lab that scores the same two late-delivery models with six splits, checks each split for sellers on both sides and for training orders in the future, takes the time folds apart, measures the cost of k, chooses on validation with a paired bootstrap, opens the exam once, and shows the best of twenty coins: [`labs/100-an-honest-exam-validation/validate.py`](../../labs/100-an-honest-exam-validation/validate.py), with every number in [`results.md`](../../labs/100-an-honest-exam-validation/results.md)
- An answer for Priya: the seller's record looked like a clear improvement only because the random split let the model see each seller's future. Split by time, the gain was not shown (+0.004 ± 0.019); split by seller, it was nothing; on the exam of June to August 2018 the model with the seller's record was worse (AUC 0.7098 against 0.7343). Keep the model without it, and tell nobody that their record counts.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **fold** is one of the k parts of the data in **k-fold cross-validation** (train on k − 1 parts, score the one left out, k times); the **validation set** is used to choose, the **test set** (the exam) once at the end; **model A** is the model of the phase, **model B** adds the seller's late share; **ROC-AUC** is the chance that a random late order gets a higher probability than a random on-time one.

**1.** The random split (`KFold`) said B beats A by +0.0359 ± 0.0023 of AUC; the exam said −0.0245. What made the random split mislead?

- A. In a random split, 99.2% of the scored orders had their seller in training, and half of the training orders were bought after the scored order: the seller's late share carried answers from the same weeks that nobody knows at the time of a real purchase
- B. The random split had too few folds
- C. `KFold` has a bug when the data has dates
- D. Model B was trained on fewer orders than model A

**Your answer:**

**2.** In 5-fold cross-validation on the 77,867 training orders, what does the 5 mean, and how many models are trained?

- A. 5% of the orders are scored; one model is trained
- B. The orders are cut into 5 parts; 5 models are trained, each on 4 parts, and each is scored on the part it left out
- C. Each model is trained 5 times on the same orders, and the best is kept
- D. 5 different kinds of model are compared

**Your answer:**

**3.** The time folds gave model A the AUCs 0.6531, 0.5921, 0.5360, 0.5954 and 0.7288 (0.6211 ± 0.0731); the random folds gave 0.6235 ± 0.0060. Why is the spread of the time folds so much larger?

- A. `TimeSeriesSplit` uses fewer orders in total
- B. The time folds were not stratified
- C. The model trains badly on sorted rows
- D. Each time fold is a different season with a different late share (3.38% to 17.38%), so the spread shows how much a new period can surprise; random folds all mix the same months and hide it

**Your answer:**

**4.** On 1,000 exam orders with 39 late ones, cut into 10 folds, why use `StratifiedKFold` rather than `KFold`?

- A. It is faster
- B. Random folds got from 2 to 7 late orders, and 116 of 200 random splits had a fold with 0 or 1 late order, where AUC is undefined or decided by one order; stratified folds got 3 or 4 each
- C. Stratified folds keep the sellers apart
- D. Stratified folds keep the time order

**Your answer:**

**5.** Split by groups of sellers, B − A was +0.0001. What does that line measure?

- A. That the seller's record is useless for every order
- B. That `GroupKFold` removed the late orders
- C. How the models do on sellers never seen in training: there B's seller input is the same overall share for everybody, so B is A
- D. How the models do on next month's orders

**Your answer:**

**6.** `TimeSeriesSplit(5, gap=3_000)` was used on the sorted training orders. What does the gap do, and what was its catch here?

- A. It adds 3,000 extra orders to each training part
- B. It drops 3,000 late orders so that the classes are balanced
- C. It shuffles the last 3,000 orders before the cut
- D. It leaves 3,000 orders out between training and scoring, so that answers not yet known at the cut are not used; but it counts rows, so it covered 9 to 27 days, and 54 to 1,750 training answers were still unknown at the start

**Your answer:**

**7.** Of 20 "models" that give every order a random score, the best scored 0.5221 on the exam and 0.4987 on the validation months. What does that show?

- A. Random scores are a useful baseline for late orders
- B. Picking the best of several versions by one set's score picks that set's luck too; this is why the choices are made on validation and the exam is looked at once
- C. The exam is easier than the validation months
- D. AUC is not a good score for rare classes

**Your answer:**

**8.** On the validation months, B beat A by +0.0036 of AUC, with a 95% paired bootstrap range of −0.0054 to +0.0117. What is the sensible decision?

- A. Ship B, because its validation AUC is the highest
- B. Look at the exam to break the tie, then choose
- C. Ship both and average them
- D. Keep A: the range holds 0, so the win is not shown, and the simpler model stays unless the complex one wins by more than the noise (the exam later gave B −0.0245)

**Your answer:**

**9.** Priya asks how good the model will be next month for the orders of Orbit's sellers. 87.1% of the exam orders came from sellers who had sold before. Which split simulates her question?

- A. A split by time: train on the past, score the latest period (and report known and new sellers separately)
- B. A split by groups of sellers only
- C. A random split, because most sellers are known anyway
- D. A split by groups of customers

**Your answer:**

**10.** With stratified folds, k went from 5 to 20. The mean AUC stayed at 0.6233, the spread went from 0.0067 to 0.0191, and the time from 0.29 s to 1.32 s. Why?

- A. More folds make the model better, so the spread rises with quality
- B. More folds use fewer orders for training, so the mean falls
- C. Each of the 20 scored folds is smaller (3,893 orders), so each fold's score is noisier, and 20 models are trained instead of 5; the mean of the folds hardly changes
- D. The spread rises because stratification is switched off for large k

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Training, validation and test sets:** what the model learns from, what you choose on, and what you score once at the end.
- **k-fold cross-validation:** cut the data into k parts (folds), train on k − 1, score the one left out, k times; report the mean and the spread.
- **Time split, group split, stratified split:** train on the past and score the future; keep all rows of one customer or seller on one side; keep the share of each class equal in every fold.

### Machine learning engineering

**1. How do you validate a model when the data has a time order or repeated users?**

*Split by time with several cuts, a gap for late answers, groups kept apart, and which question each split answers.*

**2. What is k-fold cross-validation? How do you choose k, and what does it cost?**

*k models, the mean and the spread, smaller folds are noisier, stratification for rare classes.*

**3. Why do you need a validation set and a test set? What goes wrong if you tune on the test set?**

*Choices pick luck; the best of twenty coins; touch the test once; nested cross-validation.*

**4. Your cross-validation score is much better than what the model does in production. What could be wrong with the validation?**

*A random split on data in time, groups on both sides, preprocessing fitted on all data, tuning on the test, drift.*

**5. A new feature improves cross-validation a lot. How do you check that the improvement is real?**

*Split by time and by group, paired comparison with a range, the simpler model wins ties.*

**6. What is nested cross-validation, and when do you need it?**

*Outer folds for scoring, inner folds for choosing; when there is no spare test set.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 300 | Training, validation and test sets, and cross-validation: what each is for | Theory parts 1, 2, 3 and 8, and the model answers of interview questions 2, 3 and 6 |
| ML 123 | Cross-validation, and splits by time and by group | Theory parts 4 to 7 and 9, and the model answers of interview questions 1, 4 and 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 100 | [An honest exam: validation](phase-09-measuring-models/100-an-honest-exam-validation.md) | Lab | 7/10 | 9/10 | 2027-04-20 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 100 · An honest exam: validation | The model of the phase (A) and A + the seller's late share (B, TargetEncoder) scored with six splits of the 77,867 training orders (5 folds, seed 0), then once on the exam: 18,603 orders from June to August 2018, 672 late | B − A in AUC: random split +0.0359 ± 0.0023, split by sellers +0.0001, split by time +0.0041 ± 0.0187; exam: A 0.7343, B 0.7098 (B − A −0.0245, 95% paired range −0.0341 to −0.0141) | time folds A 0.536 to 0.729 (± 0.0731) against random ± 0.0060; 10 folds of 1,000 orders: a fold with 0–1 late in 116 of 200 random splits, 0 stratified; best of 20 coins 0.5221 on the exam, 0.4987 elsewhere | `uv run python labs/100-an-honest-exam-validation/validate.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 100: an honest exam: validation"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Precision and recall', theory part 8, "The base rate limits precision": recall and specificity are each computed inside one row of the confusion matrix (only the late orders, only the on-time ones), so they do not depend directly on how rare late orders are; precision mixes the two rows. With fewer late orders, the same share of false alarms among the on-time orders means more false alarms per catch. On this page the same fact is why lift, not precision, is compared across splits with different late shares.
*Why not the others:* A: recall is a share of the late orders, whatever their number. B: specificity is a share of the on-time orders, also independent of the mix. C: precision does change with the mix, even for a model that separates equally well.

**2. B.** Taught in 'ROC-AUC by hand': ROC-AUC = U ÷ (n_pos × n_neg) = 8,847,822 ÷ 12,049,632 = 0.7343, the share of (late, on-time) pairs in which the late order got the higher probability. On this page it is the exam score of model A.
*Why not the others:* A: 0.2657 is 1 − 0.7343, the AUC of the flipped scores. C: 0.8473 comes from no step of the formula. D: 1.3619 is the division the wrong way round; an AUC is never above 1.

**3. A.** Taught in 'Is 70% really 70%? Calibration': the model was calibrated on its own training orders (ECE 0.0029), its probabilities were too low in the spring and about 2.5 times too high in the summer; a logistic regression is calibrated on average on the data it learned from, and nowhere else is that guaranteed. This page finds the same for every score: what the model does on old months says little about a new period, so the honest check is made on a later period than the one it learned from.
*Why not the others:* B: the ranking was still useful (exam AUC 0.7343); the share of late orders moved between the periods. C: it can be computed on any orders with known answers; there it was 0.0029. D: the same model of the phase was scored everywhere.

**4. C.** Taught in 'The threshold is a business decision', theory part 7: "Choosing anything on the exam turns it into training data: the score it gives afterwards is too good, because the choice was fitted to its luck." The validation set is where choices are made; the exam is used once. This page builds such sets in several ways and shows the luck of choosing on one set with twenty coins.
*Why not the others:* A: 18,603 orders are plenty to compute a cost. B: a stormier period does not make a threshold safer; that page's validation threshold lost money in the calm summer. D: the tool reads any orders; the reason is honesty, not ability.

**5. D.** Taught in 'Look before you model', theory part 9: `train_test_split` shuffles by default (`shuffle=True`); after a random split, "for a typical test order, 50.0% of the training orders were bought after it", and a rule that looked at a test order's week caught 231 late orders that nobody could have known about. This page's checks found the same 50.0% in every random split.
*Why not the others:* A: that is what `split_by_time` does; `train_test_split` does it only with `shuffle=False` on sorted rows. B: it does not take the oldest. C: it splits any table without looking at dates.

**6. A.** Taught in 'The first model, end to end': `fit()` learns the medians (and the averages and spreads of the scaling) from the orders it is given, and every later prediction reuses them; that is why the filling and the scaling sit inside the pipeline. In cross-validation, each fold's `fit()` sees only that fold's training part, so the scored part is treated like new orders. This page relies on it for the seller's late share too.
*Why not the others:* B: medians computed on all the training orders before the folds would let the scored part influence its own filling, a small leak. C: filling from the scored part uses data the model should not have seen. D: the exam is never touched while choosing.

**7. C.** Taught in 'Randomness you can repeat', theory part 4: the mean is 0.62; the squared distances are 0.0004, 0, 0, 0 and 0.0004, summing to 0.0008; divided by n − 1 = 4 that is 0.0002, and √0.0002 = 0.0141. This page writes such a result as "0.62 ± 0.0141".
*Why not the others:* A: 0.0002 is the variance, before the square root. B: 0.0126 divides by n = 5 instead of n − 1. D: 0.02 is the distance of the extremes from the mean, not the standard deviation.

**8. D.** Taught in 'Regularization: L1 and L2': the L2 price adds the squared weights to the loss, and a larger strength pulls every weight towards 0; scikit-learn calls the strength `alpha`. With smaller weights the probabilities change less from order to order. On this page, `alpha` from 0 to 10,000 changed the validation AUC only in the third decimal (0.6603 to 0.6614).
*Why not the others:* A: an L2 price does not add inputs; it shrinks the weights of the ones there. B: the bias pays no price. C: standardizing puts the weights on one scale, and then the price acts on all of them alike; it does not cancel it.

**9. C.** Taught in 'Precision and recall', theory part 3: "for a list of fixed length, both scores are TP divided by a fixed number (930 or 672), so they rise and fall together". That is also why this page compares models by the late orders in the riskiest 5% (76 for A, 74 for B on the exam): one number tells both stories.
*Why not the others:* A: they are equal only if the list is as long as the number of late orders. B: a fixed base rate does not fix TP. D: F1 combines them but does not make them move together.

**10. B.** Taught in 'Is the difference real?', theory part 5: "the luck of which cases happen to be easy ... is the same for both versions and cancels out in a pair"; only the flipped cases carry information. On this page, B − A is computed fold by fold and order by order (the paired bootstrap), which is why its spread (±0.0023 in the random split) is far smaller than the spread of each model alone (±0.006).
*Why not the others:* A: it uses the same cases as the separate ranges. C: the confidence level is the same. D: the cases where they disagree are exactly the ones that matter.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** The two checks of the lab: in the random split, 99.2% of the scored orders had their seller in the training part, and 50.0% of the training orders were newer than the order scored. B's input, the seller's late share, was then partly made of the same weeks' answers. Split by time (no future), the gain fell to +0.004 ± 0.019; on the exam B lost 0.0245.
*Why not the others:* B: more folds would not remove the future or the sellers. C: `KFold` did exactly what it is told; the split asked the wrong question. D: both models were trained on the same orders in every fold.

**2. B.** k = 5: five folds of about 15,573 orders; each of the five models learns from about 62,293 orders and is scored on the fold it did not see; every order is scored exactly once. The five scores give a mean and a spread.
*Why not the others:* A: 5% is the share of Leo's list, not the folds. C: training on the same orders five times gives no new information about unseen orders. D: comparing models is something you can do with cross-validation, not what k counts.

**3. D.** The time folds cover June 2017 to May 2018, and their late shares go from 3.38% to 17.38%. What makes parcels late changes with the season, so the same model scores 0.536 in the winter and 0.729 in the spring. Random folds are all the same mixture of every month, so their spread (±0.006) only measures which orders landed where, not how much the future can differ.
*Why not the others:* A: each time fold scores 12,977 orders, close to the 15,573 of a random fold. B: stratification changed the random spread only from 0.0060 to 0.0067. C: the model is the same; the rows are sorted only so that the folds follow time.

**4. B.** With 100 orders per fold and 3.9% late, a random fold holds on average 3.9 late orders, give or take √(100 × 0.039 × 0.961) = 1.9: from 2 to 7 in the lab, and 116 of 200 random splits had a fold with 0 or 1 late order. A fold with no late order has no AUC; a fold with one has an AUC decided by a single order. Stratified folds gave each fold 3 or 4.
*Why not the others:* A: stratification is not about speed. C: keeping groups apart is `GroupKFold`'s job (`StratifiedGroupKFold` does both). D: keeping time order is `TimeSeriesSplit`'s job.

**5. C.** In the seller split no scored order has its seller in training (0.0%), so `TargetEncoder` gives every scored order the overall late share: the input carries no information, and B scores like A. The line answers "what does the seller's record give for a seller who joined last week?": nothing, by construction.
*Why not the others:* A: for known sellers it is a different question, answered by the time split. B: the folds keep their late orders (7.53% on average). D: the seller split mixes the months; next month is the time split's question.

**6. D.** `gap=3_000` skips 3,000 rows between the end of each training part and the start of the scored part. `TimeSeriesSplit` counts rows, not days: 3,000 orders were 27 days in the summer of 2017 and 9 days before Christmas, and 54 to 1,750 training orders were still not delivered when the scored period began. For a gap in days, choose the training rows by date yourself.
*Why not the others:* A: a gap removes orders; it adds none. B: it does not look at the labels. C: `TimeSeriesSplit` never shuffles.

**7. B.** Twenty coins have exam AUCs from 0.4811 to 0.5221 by luck alone. The best one looks like a weak model on the exam and is a coin elsewhere (0.4987). Every choice made by looking at a set picks part of that set's luck, so the set used for choosing cannot give the final honest score.
*Why not the others:* A: random scores are the floor (0.5), not a useful model. C: each coin's AUC is near 0.5 on both sets; one coin's 0.52 is luck, not an easy exam. D: AUC works on rare classes; the point is about choosing.

**8. D.** A lead whose 95% range runs from −0.0054 to +0.0117 holds 0: the data cannot tell the two apart, and B costs more (one more input, one more thing to keep up to date, and something to tell sellers). The time folds also said "not shown" (+0.004 ± 0.019). Keeping A was right: on the exam B was worse by 0.0245.
*Why not the others:* A: the highest number inside the noise is not a win. B: using the exam to choose makes it a validation set and leaves no honest score. C: averaging two models is another choice, made without evidence that it helps.

**9. A.** "Next month" means training on the past and scoring a later period: a time split. Because most future orders come from known sellers (87.1% on the exam), the seller split is a second check, for new sellers, and the report gives known and new sellers separately (A on the exam: 0.7370 and 0.7110).
*Why not the others:* B: a seller split answers "new sellers" only, and mixes the months. C: a random split mixes past and future; it is the one that cheated. D: customers rarely come back (6.14% of the orders), and that split also mixes the months.

**10. C.** With k = 20 each scored fold holds about 3,893 orders, a quarter of a 5-fold's, so its AUC is noisier and the spread of the folds grows; the mean of the folds stays put (0.6234 to 0.6232). The time is about proportional to the number of models trained: 20 instead of 5.
*Why not the others:* A: the model's quality did not change; the mean is the same. B: each model learns from more orders with larger k (73,973 against 62,293), and the mean did not fall. D: all four runs used `StratifiedKFold`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you validate a model when the data has a time order or repeated users?

- **Start from how the model will be used** and make the split simulate it. Future predictions → **time-based split**; new users → **group split**; both → both.
- **Time order:** never shuffle. Hold out the latest period as the **test set** (ours: June to August 2018), and for model selection use **time-based cross-validation** (rolling origin / walk-forward, scikit-learn's `TimeSeriesSplit`): **expanding window** by default, a **sliding window** (`max_train_size`) if old data is stale. Add a **gap** (embargo) at least as long as the label delay, defined in time, not rows (`TimeSeriesSplit`'s `gap` counts rows: on our orders 3,000 rows were 9 to 27 days). Expect a large spread across folds; it is real **drift** (ours: AUC 0.536 to 0.729).
- **Repeated users or entities:** `GroupKFold` / `GroupShuffleSplit` so no group is on both sides; `StratifiedGroupKFold` if the class is also rare. Decide the question: a group split measures performance on **unseen** groups; if production mostly sees known groups, split by time and report known vs new groups separately (87.1% of our exam orders came from known sellers).
- **Audit the split:** share of validation rows whose group is in training, share of training rows newer than the validation row. Our random split: 99.2% and 50%; it made a seller target encoding look worth +0.036 AUC, while the exam showed −0.025.
- **Everything fitted inside the folds** (pipeline: imputation, scaling, target encoding with cross fitting).

#### 2. What is k-fold cross-validation? How do you choose k, and what does it cost?

- Split into **k folds**; train k models, each on k − 1 folds, score on the held-out fold; report **mean ± standard deviation** across folds, and compare models **paired** on the same folds.
- **k trade-off:** larger k → more training data per model (slightly less pessimistic), smaller validation folds (noisier per-fold scores: our spread 0.0067 at k = 5, 0.0191 at k = 20, same mean 0.6233), and k times the training cost (0.29 s vs 1.32 s for a logistic regression; hours for a big model). k = 5 or 10 is the usual choice; **leave-one-out** (k = n) is rarely worth it; for large data or expensive models a single **holdout** is fine; **repeated** k-fold with different seeds reduces the luck of one partition.
- **Stratify** for classification with a rare class (with 39 positives in 1,000 rows, 116 of 200 random 10-fold splits had a fold with ≤ 1 positive; stratified: none).
- The fold std is not the standard error of the mean, and folds are not independent (they share training data): treat it as a guide to variability, not an exact interval.

#### 3. Why do you need a validation set and a test set? What goes wrong if you tune on the test set?

- **Training set** fits parameters; **validation set** (or inner CV) chooses **hyperparameters**, features, models, thresholds; **test set** gives one unbiased estimate at the end.
- Every choice made on a dataset fits its noise: the winner of many comparisons is **optimistically biased** (selection bias, the "winner's curse"). Our demo: 20 random scorers, the best had AUC 0.5221 on the test set and 0.4987 on other data.
- Rules: touch the test set once; if you have used it to choose, it is now a validation set and you need fresh data; after choosing, refit on train + validation, then score the test once.
- When data is too small for a fixed test set: **nested cross-validation**.
- Prefer the simpler model unless the improvement exceeds its noise (paired bootstrap range of the difference; ours: +0.0036, range −0.0054 to +0.0117 → not shown).

#### 4. Your cross-validation score is much better than what the model does in production. What could be wrong with the validation?

- **Random split on temporal data:** future information in training (neighbouring days, seasonality, target statistics computed with future labels). Fix: time-based split.
- **Group leakage:** the same users/entities on both sides; the model memorizes them. Fix: group split, and audit the overlap.
- **Preprocessing fitted on all data** before splitting (scaling, imputation, target encoding, feature selection). Fix: everything inside a pipeline fitted per fold.
- **Tuning on the test set**, or too many comparisons on one validation set.
- **Drift / different population:** the validation period does not look like production (our validation months were 10.11% late, the exam 3.61%). Time folds show how much periods swing; monitor after release.
- **Label timing:** labels not yet available at prediction time were used in training (needs a gap); features computed after the event (target leakage; 'Leakage: when the answer hides in the data').

#### 5. A new feature improves cross-validation a lot. How do you check that the improvement is real?

- Re-run the comparison with the split that matches production: **time-based**, and **grouped** by the entity the feature describes. Our seller late share: +0.036 random, +0.0001 grouped by seller, +0.004 ± 0.019 by time.
- Compare **paired** (same folds, same rows) and put a range on the difference (paired bootstrap or per-fold differences); require it to exclude 0.
- Ask whether the feature is **available at prediction time** with the same freshness as in training (a target statistic must be computed only from labels known before the prediction).
- Check it on the latest period, ideally fresh data never used for choosing. Ours: −0.0245 on the exam (range −0.0341 to −0.0141): the feature was dropped.
- Prefer the simpler model when the gain is not shown.

#### 6. What is nested cross-validation, and when do you need it?

- Two loops: the **outer** loop splits data into folds for evaluation; inside each outer training part, an **inner** cross-validation does the model selection (for example `GridSearchCV` over a hyperparameter). The outer scores estimate the performance of the whole procedure "select, then fit", without the optimism of reporting the best inner score.
- Needed when the data is too small to keep an untouched test set, or when you want an honest estimate of a tuning procedure. Cost: outer k × inner k × number of candidates fits.
- For temporal data both loops must be time-based (inner splits strictly inside the outer training window); for grouped data both must respect groups.
- With enough data, a simple train / validation / test holdout (ours: before March 2018 / March to May / June to August) does the same job more cheaply.

### Answers: practice

The three cases of step 4. Your wording may differ; what matters is that the split simulates how the model will be used.

1. **Ride arrival times next month: a split by time.** Train on the earlier months, score the latest month; for choosing settings, time folds (`TimeSeriesSplit` on rows sorted by time, or cuts by date), with a gap if the answer arrives late. A random split would let the model learn each day's traffic from that same day's other rides.
2. **X-rays of new patients: a group split by patient** (`GroupKFold` or `GroupShuffleSplit`, groups = patient id; `StratifiedGroupKFold` if the illness is rare). With 50,000 images of 8,000 patients, a random split puts images of the same patient on both sides, and the model can recognize the patient instead of the illness. If the images come from different years or machines, also check on the latest period.
3. **30 frauds in 10,000 payments of one week, no repeat cardholders: stratified folds** (`StratifiedKFold`, or `train_test_split(..., stratify=y)`). Thirty frauds in 10 random folds would give some folds 0 or 1 fraud. With all data from one week there is little time structure to respect; but before real use, check on a later week, because fraud changes quickly.

---

<!-- nav:start -->
**Previous:** [099 · Is 70% really 70%? Calibration](099-is-70-really-70-calibration.md) · **Next:** [101 · Leakage: when the answer hides in the data](101-leakage-when-the-answer-hides-in-the-data.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 8 iterations)
<!-- nav:end -->
