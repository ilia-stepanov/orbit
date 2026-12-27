# 105 · Review: measuring models

`ML` · `Review` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** check what stayed from the whole phase, with two quizzes that cover all eleven pages; sit a **rapid round** of twenty short questions on metrics in twelve minutes, out loud, the way an interviewer fires them, and score yourself against model answers; then look past the score of the late-delivery model: does it still work on data that differ a little from its training data, where does it fail (a table of slices measured for this page), which mistakes does it make (the worst ones read one by one), and does it know when it does not know. You leave with one table of everything the phase measured, a checklist "before I trust a model", and the answer to "beyond accuracy, how do you evaluate a model before you trust it?".

**You will learn:** how the eleven pages are one evaluation that asks nine questions in order; what **robustness** and **distribution shift** are, with the three shifts the phase already met (the summer exam, the spring calibration that broke in the summer, the second period of the fraud data) and two new checks (the share of exam orders outside the training range, and a model that tries to tell training orders from exam orders); what **slice analysis** finds that one score hides (the list puts 640 of its 930 calls on orders over 2,000 km and 3 on orders under 100 km, where 43% of the late parcels are); how to do **error analysis** on a classifier, from the worst false alarms to the misses, and turn a pattern into an idea to test; what **uncertainty** a model can and cannot report (its probability, a bootstrap spread, a range of inputs it has seen), and what **abstaining** does; one checklist to run before trusting any model; and how to answer a rapid round in four beats and score it.

**Words you need first:**

- **The model of the phase:** the late-delivery model of 'The first model, end to end' (fill the holes with the training medians, put the three inputs distance, weight and promised days on one scale, logistic regression), trained on the 77,867 orders bought before 1 June 2018 and scored on the 18,603 **exam** orders (the test set) of June to August 2018, of which 672 were late ('Precision and recall').
- **Leo's list:** the 930 exam orders with the highest probability of being late. Leo's team can call one order in twenty: 930 of the 18,603 orders over the 90 days of the exam, about ten calls a day ('The threshold is a business decision').
- **Precision, recall:** of the orders called, the share really late; of the late orders, the share called ('Precision and recall').
- **ROC-AUC:** the chance that a random late order gets a higher probability than a random on-time one, ties counting one half; 0.5 is a coin ('ROC-AUC by hand').
- **Calibrated:** a probability that keeps its promise: of the orders given about 8%, about 8 in 100 are late ('Is 70% really 70%? Calibration').
- **Bootstrap:** draw n cases from the n you have, with replacement, many times, and see how much a score moves; the middle 95% of the scores is a 95% interval ('Is the difference real?').
- **Mock round:** a practice interview, timed like a real one; your first rapid round was in 'Review: linear models'.

> **From Leo, head of customer support:** Over this phase you gave my list a precision, a threshold priced in reais, an AUC and a calibration check. Before my team builds every morning on it for good, I want to know where it goes wrong: which customers it never calls, whether it still works when the summer is not like the spring, and whether it can tell me when it is only guessing. Kenji also wants you to sit the rapid round on metrics he will give to candidates, so that we know the bar is fair.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 40 minutes instead of 30: the rapid round teaches something only at the pace of a real interview.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 review questions about the whole phase, then check them | 5 min |
| [Theory](#theory) | The phase in one table, one evaluation in nine questions, look past the score (shift, slices, errors, uncertainty), a checklist, how to answer a rapid round | 5 min |
| [Practice](#practice) | The rapid round: twenty questions in twelve minutes, out loud; score it; run the lab that looks past the score | 17 min |
| [Quiz after](#quiz-after) | Answer 10 harder questions about the whole phase, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer "beyond accuracy, how do you evaluate a model before you trust it?" out loud, then compare | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

This is the review that ends the phase, so both quizzes cover all of it. These ten questions come back to ten pages of the phase, one question per page (the eleventh page, 'Drill: binary search without mistakes', returns in the quiz after), and none of them repeats a question those pages asked. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 105` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Each question says in which iteration it was taught.

A few words used below: the **four boxes** are TP (true positive: late and called), FP (false positive: on time but called, a false alarm), FN (false negative: late but not called, a miss) and TN (true negative: on time and not called); the **exam** is the test set, kept for one honest score; a **threshold** is the line above which the model's probability turns into "yes".

**1.** *(review: 'Precision and recall')* Leo's list has TP 76, FP 854 and FN 596, so its precision is 0.0817 and its recall 0.1131. What is its F1 score (the harmonic mean of the two, 2 TP ÷ (2 TP + FP + FN))?

- A. 0.0817: F1 is always the smaller of the two scores
- B. 0.0974: the plain mean of 0.0817 and 0.1131
- C. 0.1131: F1 follows recall when positives are rare
- D. 0.0949: 2 × 76 ÷ (152 + 854 + 596) = 152 ÷ 1,602; the harmonic mean sits below the plain mean, nearer the smaller score

**Your answer:**

**2.** *(review: 'The threshold is a business decision')* With the prices agreed with Sam and Leo (a caught late order R$ 20, a false alarm R$ 5, a missed late order R$ 80, an on-time order left alone R$ 0; R$ is the Brazilian real), what does the exam cost if Leo's team calls nobody at all?

- A. R$ 0: nobody is called, so nothing is spent
- B. 18,603 × R$ 5 = R$ 93,015: every order costs a call
- C. 672 × R$ 20 = R$ 13,440: every late order costs what a caught one costs
- D. 672 × R$ 80 = R$ 53,760: every late parcel becomes a miss; the savings on that page were measured against this cost

**Your answer:**

**3.** *(review: 'ROC-AUC by hand')* Every ROC curve (the true positive rate against the false positive rate, one point per threshold) starts at the point (0, 0) and ends at (1, 1). Which thresholds give those two points?

- A. (0, 0) is the threshold 0 and (1, 1) the threshold 1, whatever the scores are
- B. (0, 0) is the best threshold and (1, 1) the worst
- C. (0, 0) is a threshold above every score: nobody is called, so there is no true and no false positive; (1, 1) is a threshold at or below the lowest score: everybody is called, every late and every on-time order
- D. Both points come from the threshold 0.5, read once for each class

**Your answer:**

**4.** *(review: 'ROC or precision-recall?')* On the fraud exam (59,942 card payments, 77 frauds, a base rate of 0.00128), the plain fraud model has an average precision (AP, one number for the precision-recall curve) of 0.7436. How far is that above what random scores would get?

- A. About 580 times: random scores get an AP close to the base rate, 0.00128, and 0.7436 ÷ 0.00128 ≈ 580; the late-delivery model's 0.0840 is only 2.3 times its base rate of 0.0361
- B. About 1.5 times: random scores get an AP of 0.5, as on the ROC curve
- C. Not at all: AP cannot be compared with a random model
- D. About 0.74 times: AP is already a share of the best possible score

**Your answer:**

**5.** *(review: 'Rare classes')* To catch 80% of the exam frauds, the plain fraud model needs the threshold 0.0473 (44 false alarms), while the model trained with `class_weight="balanced"` (each fraud counted about 541 times) needs 0.9926 (40 false alarms). What does this pair show?

- A. The balanced model is 21 times better, since its threshold is 21 times higher
- B. Weighting mostly pushed every probability up; the plain model reaches almost the same point by lowering its threshold, which is called threshold moving
- C. The plain model is broken, since no sensible threshold is as low as 0.0473
- D. Thresholds of two models can never be compared, so the pair shows nothing

**Your answer:**

**6.** *(review: 'Is 70% really 70%? Calibration')* On the exam, the Brier score (the mean squared gap between probability and outcome) split into three parts: 0.03729 = 0.00335 (reliability) − 0.00091 (resolution) + 0.03482 (uncertainty), plus a tiny rest. Which part can no model, repair or threshold ever lower, and why?

- A. Reliability: it is fixed by the bins
- B. Resolution: it depends only on the number of orders
- C. Uncertainty: it is the share of late orders times the share of on-time orders, 0.0361 × 0.9639 = 0.03482, a property of the question, not of the model; a repair works on reliability, a better ranking adds resolution
- D. None: Platt scaling can lower all three

**Your answer:**

**7.** *(review: 'An honest exam: validation')* In a split by time, what is the difference between a **growing window** and a **sliding window**, and when does the sliding one make sense?

- A. A growing window grows the exam; a sliding window moves the exam into the past
- B. A growing window trains each fold on all the orders before its cut, so training grows from fold to fold; a sliding window keeps only the newest N orders (`max_train_size`), which makes sense when old data may no longer look like today
- C. They are two names for the same split
- D. A sliding window shuffles the orders inside each fold, a growing window does not

**Your answer:**

**8.** *(review: 'Leakage: when the answer hides in the data')* The phase's paper sorts leaks into two families. Which two?

- A. Leaking features (an input filled in after the event, or a statistic computed with the test rows) and leaking training examples (the training rows themselves carry the test's answers, as the same sellers and the same stormy week on both sides of a random split)
- B. Leaks in the code and leaks in the database
- C. Small leaks (under 0.01 of AUC) and large leaks
- D. Leaks of personal data and leaks of passwords

**Your answer:**

**9.** *(review: 'Overfitting, bias and variance')* That page drew two kinds of curve. What goes along the bottom axis of each?

- A. Both put the number of training steps along the bottom
- B. The validation curve puts the training error along the bottom, the learning curve the validation error
- C. Both put the threshold along the bottom
- D. The validation curve puts the model's **capacity** (how flexible it is: the degree of the curve, or 1 ÷ k for nearest neighbours) along the bottom; the learning curve puts the **size of the training set**; both draw the training and the validation error upward

**Your answer:**

**10.** *(review: 'Drill: metrics from a blank file')* Before writing "a function that returns precision, recall and F1 for a given threshold", which question did that page say to ask first, and to state out loud?

- A. "Which library may I import?", so that scikit-learn can do the job
- B. "Is an example whose score equals the threshold called?" (at or above, or strictly above), because with repeated scores the two rules put different orders in the boxes, and the tests must check a score sitting exactly on the line
- C. "How many classes are there?", since F1 needs at least three
- D. "Should the scores be sorted?", because precision needs sorted input

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Part 1 puts the whole phase into one table. Part 2 shows that the eleven pages are one evaluation that asks nine questions. Parts 3 to 6 look past the score, with numbers measured for this page: robustness and shift, slices, errors, uncertainty. Part 7 gathers everything into one checklist. Part 8 is how to answer a rapid round. Every word is explained the first time it appears.

### 1. The phase in one table

Eleven pages, one question: is the model any good? What each page taught, and the numbers that prove it, all measured on this server and quoted from the pages. Words in the table, each taught on its page: **TP, FP, FN, TN** are the four boxes (caught, false alarm, missed, correctly ignored); **lift** is precision divided by the share of positives; **AP** (average precision) is one number for the precision-recall curve; **ECE** (expected calibration error) is the average gap between promised and real shares; the **Brier score** is the mean squared gap between probability and outcome; **bias²** and **variance** are how far a model's average prediction misses and how much its predictions scatter over training sets; a **paired** interval compares two models on the same cases.

| Iteration | The idea in one line | Numbers we measured |
|---|---|---|
| 'Precision and recall' | Four boxes; precision = TP ÷ (TP + FP), recall = TP ÷ (TP + FN); accuracy rewards doing nothing; one number hides the kind of mistake | threshold 0.5: TP 2, FP 1 (recall 0.003); Leo's list: TP 76, FP 854, FN 596, precision 0.0817, recall 0.1131, lift 2.26; accuracy 92.21% against 96.39% for "always on time"; best F1 0.1472 at the top 4,640; thresholds 0.2 and 0.05 give F1 0.0801 and 0.0806 with very different mistakes |
| 'The threshold is a business decision' | Price the four boxes; break-even (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP)) trusts the probabilities; choose on validation, look at the exam once; keep a limit as a count | prices 20 / 5 / 80 / 0; break-even 5 ÷ 65 = 0.0769 loses R$ 15,805 on the exam; cheapest in hindsight 0.1267 saves R$ 2,575; chosen on March to May, 0.0593 loses R$ 28,880; the top 930 saves R$ 290 (per order −0.038 to +0.072) |
| 'ROC-AUC by hand' | ROC-AUC = the chance a random late order outranks a random on-time one = U ÷ (n_pos × n_neg); ranks make it O(n log n); it ignores calibration and the share of positives | 0.734282 (U = 8,847,822 of 12,049,632 pairs), 95% 0.7178 to 0.7509; random 0.4981; flipped 0.2657; partial AUC up to a false positive rate of 0.05: 0.5218; on-time orders ×10: AUC unchanged, precision at 0.1 from 0.0747 to 0.0080 |
| 'ROC or precision-recall?' | On rare positives ROC looks perfect because its false positive rate divides by the many negatives; the PR curve and AP tell the truth; AP is not the trapezoid area | fraud ROC-AUC 0.9785 (0.9610 to 0.9933) against AP 0.7436 (0.6517 to 0.8329); random AP 0.00129; recall 0.9 blocks 36.6 honest payments per fraud caught; delivery AP 0.0840 against a base rate of 0.0361 |
| 'Rare classes' | Weights and resampling mostly push the probabilities up; threshold moving reaches the same point; the prior-shift correction repairs the probabilities | "balanced": one fraud counts 540.8 honest payments; AP plain 0.7436, balanced 0.7664 (not shown), SMOTE 0.7740, undersampled 1:1 0.3672; balanced mean probability 0.0788 for a real share of 0.00128; break-even rule: plain +€7,505, balanced raw −€116,035, corrected +€7,375 |
| 'Is 70% really 70%? Calibration' | Bins, ECE, Brier; calibration is measured on a period and breaks when the world changes; Platt and isotonic repairs on a calibration set | ECE: training 0.0029, spring 0.0352, exam 0.0535; mean probability 0.0896 for 3.61% late; Brier 0.03729 against 0.03635 for a constant; Platt learned in spring: spring ECE 0.0360 → 0.0120, summer 0.0405 → 0.0747 |
| 'An honest exam: validation' | Training, validation, test; k-fold; stratify a rare class; split by time and by group to match real use; a random split cheats on data in time | random 5-fold says B beats A by +0.036 of AUC; seller groups +0.0001; time +0.004; the exam once: B 0.7098 against A 0.7343 (paired −0.034 to −0.014); plain k-fold left folds with 0 or 1 late orders in 116 of 200 seeds |
| 'Leakage: when the answer hides in the data' | Information that will not exist at the moment of prediction; a timeline per column; a checklist of seven checks, kept as code | review_days: exam AUC 0.9948, 661 of 930 caught; seller share on all orders 0.8045; all three leaks 0.9826; the leaky model at purchase time 0.5202; honest 0.7343 |
| 'Overfitting, bias and variance' | Training and validation error tell underfitting from overfitting; expected error = bias² + variance + noise; more data cures variance, not bias | degree 15 on 20 points: training 0.0184, test 0.9762 = 0.0009 + 0.8840 + 0.09; a line: bias² 0.2055; ridge 0.9447 → 0.1219; nearest neighbour k = 1: training 0.296 days, validation 12.365 |
| 'Drill: binary search without mistakes' | A half-open range [lo, hi) and a loop invariant; search on the answer when a yes/no question turns only once | 23 rounds for 7,688,947 sorted rides; `bisect_left` 0.74 µs against a linear scan of 29.1 ms on a million numbers |
| 'Drill: metrics from a blank file' | State the threshold rule; guard 0 ÷ 0; one sort and running totals give every threshold; average ranks for ties | one sort 1.86 ms against one pass per threshold 1,774 ms; ties broken by row order: AUC 0.2753 or 0.9209 instead of 0.5981; a Python list instead of an array: (0, 0, 0) without an error |

### 2. One evaluation, nine questions

The pages were not eleven separate tricks. Together they are one evaluation, the way a doctor's check-up is one visit with many tests. Each question needs its own score, because each score is blind to something:

| # | The question | The score that answers it | What it cannot see | Page |
|---|---|---|---|---|
| 1 | Is the exam honest? | a split like real use: by time, by group | everything below, if the exam cheats | 'An honest exam: validation' |
| 2 | Does the answer hide in the data? | the leakage checklist | a model that is honest but weak | 'Leakage: when the answer hides in the data' |
| 3 | Which mistakes does it make at our line? | the four boxes, precision, recall | other thresholds | 'Precision and recall' |
| 4 | Where should the line be? | cost per order, on validation | ranking quality | 'The threshold is a business decision' |
| 5 | Does it rank well at all thresholds? | ROC-AUC | the top of the list, calibration, the share of positives | 'ROC-AUC by hand' |
| 6 | Does it find the rare cases? | PR curve, AP, false alarms per catch | how the share of positives will change | 'ROC or precision-recall?', 'Rare classes' |
| 7 | Can its probabilities be used as probabilities? | ECE, Brier, log loss, against a constant | the ranking | 'Is 70% really 70%? Calibration' |
| 8 | Too simple or too flexible? | training against validation error | a world that changes | 'Overfitting, bias and variance' |
| 9 | How sure is each number? | bootstrap intervals, paired for differences | a shift between periods | 'ROC-AUC by hand', 'Is the difference real?' |

All nine are about the **average** behaviour on **one** exam. The next four parts ask what the average hides: other data, parts of the data, single cases, and the cases the model has never seen.

### 3. Robustness: does it still work on slightly different data?

**Robustness** is how well a model keeps working when the data it meets differ a little from the data it learned from. Think of a driver who passed the test on dry summer roads: a robust driver is still safe in the rain. **Distribution shift** (also called dataset shift) is the name for "the new data do not look like the training data". It comes in three kinds, and the phase met all three:

- **Covariate shift:** the inputs change (a **covariate** is another word for an input). The exam's promises are shorter: a median of 21 days against 24 in training.
- **Prior shift** (or label shift): the share of positives changes, as 'The threshold is a business decision' named it: 7.53% of training orders were late, 3.61% of exam orders.
- **Concept drift:** the link between inputs and answer changes; the same inputs mean another risk. In training, the farther the parcel, the likelier it was late; in the summer exam it turned around (lab part 2):

| Distance | Late share in training | Late share in the exam |
|---|---|---|
| 0 to 100 km | 3.71% | **6.99%** |
| 100 to 500 km | 6.98% | 2.38% |
| 500 to 1,000 km | 8.12% | 2.24% |
| 1,000 to 2,000 km | 10.98% | 3.05% |
| over 2,000 km | **13.61%** | 5.14% |

The nearest orders went from the safest band to the riskiest. A promise of 8 to 14 days also went from the safest promise band in training (4.81% late) to the riskiest band that training had seen (5.18%, while promises over 28 days fell to 0.95%).

**What the phase already saw**, each a shift that one score on one exam would have hidden:

1. **The summer was calmer than the training months.** The model's mean probability on the exam was 0.0896 for a real share of 0.0361, about 2.5 times too high. A threshold chosen in the stormy spring (0.0593) lost R$ 28,880 in the summer ('The threshold is a business decision').
2. **A calibration repair learned in the spring broke in the summer.** Platt scaling cut the ECE from 0.0360 to 0.0120 on fresh spring orders, and raised it from 0.0405 to 0.0747 on the summer exam ('Is 70% really 70%? Calibration').
3. **A conclusion about the fraud model held on one period and not on another.** Balanced weights gained +0.0228 of AP on the exam, with a paired interval of −0.0235 to +0.0721 (not shown), and +0.1345 on a second period, hours 32 to 40 (+0.0645 to +0.2206, real) ('Rare classes').
4. **Even a higher score can be a warning.** The model's training AUC is 0.6234 and its exam AUC 0.7343: the summer happened to be easier to rank, not the model better ('Is 70% really 70%? Calibration'; 'Overfitting, bias and variance' found the same negative gap when validating on May).

**Two checks of shift before scoring** (lab part 2, measured for this page):

| Input | Training median | Exam median | Exam orders below the training range | above it |
|---|---|---|---|---|
| distance_km | 443.97 | 399.94 | 0.00% | 0.01% |
| weight_kg | 0.80 | 0.65 | 0.03% | 0.00% |
| promised_days | 24.00 | 21.00 | **6.77%** | 0.00% |

One exam order in fifteen was promised **fewer than 8 days**, the shortest promise of any training order (training ran from 8 to 156 days, the exam from 3). For those orders the model has no example at all; it extends its straight line beyond anything it saw, which is called **extrapolation**.

The second check is **adversarial validation**: train a model to tell training orders from exam orders. Mix the two, label each "exam = 1, training = 0", train the same pipeline on a random half (seed 0) and measure its ROC-AUC on the other half. If the two periods looked alike, it could not beat a coin (0.5). Ours scores **0.6460** with the three inputs alone: the periods differ, mostly by their promises. It is a cheap alarm that needs no labels at all, so it also works on new data whose answers are not known yet.

**A robustness test** changes the inputs a little on purpose and watches the outputs, like shaking a table to see whether it wobbles (lab part 5):

| Change to the exam's inputs | ROC-AUC | Mean probability | Leo's 930 calls that stay the same |
|---|---|---|---|
| none | 0.7343 | 0.0896 | 930 |
| distance off by about 10% (random noise, seed 0) | 0.7324 | 0.0899 | 812 |
| weight missing for a random 10% (filled with the median) | 0.7331 | 0.0894 | 923 |
| every promise 3 days shorter | **0.7343** | **0.1036** | **930** |

Read it as three lessons. Noise of 10% on the distance changes one call in eight (118 of 930) while the AUC hardly moves: a list is more fragile than the score that describes it. Missing weights barely matter, because the weight is the weakest input. And promises 3 days shorter change **no** call and **no** rank, yet raise every probability. The reason is the shape of the model: its score is a sum, so subtracting 3 from one input for every order adds the same number to every score, and the order stays (rank scores ignore any change that keeps the order, 'ROC-AUC by hand'). A shift like that is invisible to the AUC and to the list, and visible only to a calibration check, which compares the mean probability with the real share of late orders.

### 4. Slice analysis: where does it fail?

A **slice** is a part of the exam chosen by a rule: "orders over 2,000 km", "customers in Rio de Janeiro", "sellers with no past orders". **Slice analysis** computes the same scores on each slice, because one average can hide a group where the model fails, as a school's average grade can hide one class that nobody taught. No page of the phase had done it, so the lab of this page does (lab part 3). Two formulas for the columns:

> ratio = mean probability ÷ share late

Read it as "the ratio is the average probability the model gave the slice, divided by the share of the slice that was really late". 1.00 means right on average, 2.00 twice too high, 0.50 half too low. Worked on the whole exam: 0.0896 ÷ 0.0361 = **2.48**.

> slice recall = late orders of the slice on Leo's list ÷ late orders of the slice

Read it as "the share of the slice's late parcels that Leo's team calls". Worked on orders over 2,000 km: the list catches 49 of their 53 late orders, 49 ÷ 53 = **0.925**.

The AUC of each slice comes with its 95% bootstrap interval (1,000 draws, seed 0), as in 'ROC-AUC by hand'. The measured table, shortened (all rows in the lab's `results.md`):

| Slice | Orders | Late | Share late | Mean p | Ratio | ROC-AUC (95% interval) | Calls | Caught | Slice recall |
|---|---|---|---|---|---|---|---|---|---|
| **whole exam** | 18,603 | 672 | 3.61% | 0.0896 | 2.48 | 0.7343 (0.718 to 0.751) | 930 | 76 | 0.113 |
| 0 to 100 km | 4,120 | 288 | **6.99%** | 0.0885 | 1.27 | 0.7578 (0.731 to 0.783) | **3** | 1 | **0.003** |
| 500 to 1,000 km | 4,551 | 102 | 2.24% | 0.0818 | 3.65 | 0.7548 (0.710 to 0.799) | 53 | 9 | 0.088 |
| over 2,000 km | 1,032 | 53 | 5.14% | 0.1934 | 3.77 | 0.7695 (0.703 to 0.829) | **640** | 49 | **0.925** |
| promised 3 to 7 days | 1,260 | 213 | **16.90%** | 0.1199 | **0.71** | 0.5847 (0.543 to 0.627) | 10 | 2 | 0.009 |
| promised 8 to 14 days | 4,135 | 214 | 5.18% | 0.1054 | 2.04 | 0.6249 (0.587 to 0.661) | 92 | 13 | 0.061 |
| promised over 28 days | 4,409 | 42 | 0.95% | 0.0622 | 6.53 | 0.6370 (0.563 to 0.712) | 199 | 3 | 0.071 |
| customers in SP | 8,611 | 405 | 4.70% | 0.0869 | 1.85 | 0.7660 (0.743 to 0.787) | 135 | 17 | 0.042 |
| customers in MG | 2,058 | 21 | 1.02% | 0.0800 | **7.84** | 0.6887 (**0.568 to 0.821**) | 24 | 1 | 0.048 |
| sellers new to training | 2,402 | 95 | 3.96% | 0.0985 | 2.49 | 0.7110 (0.671 to 0.752) | 125 | 6 | 0.063 |
| sellers with 100+ training orders | 7,590 | 262 | 3.45% | 0.0906 | 2.62 | 0.7470 (0.720 to 0.774) | 471 | 39 | 0.149 |
| bought in June 2018 | 6,096 | 71 | 1.16% | 0.0634 | 5.44 | 0.7218 (0.647 to 0.788) | 104 | 11 | 0.155 |
| bought in August 2018 | 6,351 | 393 | 6.19% | 0.1083 | 1.75 | 0.6567 (0.633 to 0.680) | 361 | 21 | 0.053 |

(SP is the state of São Paulo, MG Minas Gerais, the customer's state in the shop's data; a seller "new to training" had no order before 1 June 2018.)

What the slices say that the whole exam did not:

- **The list looks almost only at far orders.** 640 of its 930 calls go to orders over 2,000 km, and it catches 49 of their 53 late parcels. Orders under 100 km have the **highest** late share of any distance band, 6.99%, and hold 288 of the 672 late orders (43%); the list calls 3 of them. The model learned a positive weight for distance from the training months, when the farthest band was the latest (13.61% against 3.71% for the nearest; × 1.088 odds per 100 km in 'What the weights mean'), and in the summer the near orders were the late ones: the concept drift of part 3.
- **The shortest promises are the model's blind spot.** Promised 3 to 7 days: one order in six was late (16.90%), the only slice where the model is too **low** (ratio 0.71), and inside it the model ranks barely better than a coin (0.5847). These are the orders shorter than any training promise (part 3).
- **Calibration differs by slice, more than the ranking does.** The ratio runs from 0.71 to 7.84. One repair for the whole exam cannot fix that.
- **A small slice gives a wide interval.** MG has 21 late orders: its AUC, 0.6887, lies anywhere from 0.568 to 0.821, an interval that holds the whole exam's 0.7343. Nobody can say from these data that the model ranks worse in MG. What is clear in MG is the calibration: a mean probability of 8.00% for 1.02% late. A slice with fewer than 10 late orders (the 78 orders whose distance is unknown hold 7) gets no AUC at all in the lab: say "too few", never a number.
- **Slices can all score below the whole.** Every promise slice has an AUC between 0.5847 and 0.6948, below the whole exam's 0.7343. That is not a bug. The whole-exam AUC also counts pairs **across** slices (a late order promised 5 days against an on-time order promised 30 days), and the model wins most of those easy pairs, because short promises get higher probabilities and are late more often. Inside a slice only the hard pairs remain. So an overall AUC mixes "which group is riskier" with "who is riskier inside a group", and a slice table separates them.
- **New sellers are a little harder,** 0.7110 against 0.7470 for sellers with long histories, but the two intervals overlap: worth watching, not yet a finding.

**How to choose slices.** By each input in bands (distance, promise, weight); by groups the business cares about (state, new or old seller, a product category, a customer segment); by time (month, weekday); by data quality (missing values, values outside the training range); and by groups that must be treated fairly (in other models: age, gender, region; the phase 'Trees, forests and boosting' has a page on a model that must explain itself). Decide the slices before looking at the scores, and always print the size and the interval of each: with dozens of slices, one will look bad by luck, as the best of twenty random "models" looked good in 'An honest exam: validation'.

### 5. Error analysis: read the worst mistakes

**Error analysis** means reading the mistakes one by one, describing what went wrong and counting the kinds, before changing anything. 'Look at the answers first' did it for the assistant's answers; for a classifier, read the two ends of the sorted list: the on-time orders the model put at the very top, and the late orders it put at the very bottom (lab part 4). "Days late" below is the day the parcel arrived minus the promised day; below 0 means early.

The on-time orders ranked highest (the top four of eight in the lab):

| Probability | Distance (km) | Weight (kg) | Promised days | State | Days late |
|---|---|---|---|---|---|
| 0.588 | 2,134 | 112.2 | 30 | PB | −16 |
| 0.404 | 2,676 | 19.0 | 22 | PR | −10 |
| 0.390 | 2,575 | 1.7 | 16 | SE | −5 |
| 0.386 | 2,968 | 0.6 | 22 | RS | −8 |

The late orders ranked lowest (the last four of eight):

| Probability | Distance (km) | Weight (kg) | Promised days | State | Days late |
|---|---|---|---|---|---|
| 0.031 | 35 | 0.5 | 31 | RJ | 8 |
| 0.030 | 453 | 0.9 | 38 | RJ | 19 |
| 0.028 | 362 | 0.3 | 38 | SP | 8 |
| 0.027 | 324 | 0.4 | 38 | RJ | 16 |

Then describe each of the four boxes of Leo's list by its medians (the middle values), so that a pattern is counted, not guessed from eight rows:

| Box | Orders | Median p | Median km | Median promised days | Median days late | Over 1,000 km | Promise under 15 days | In SP |
|---|---|---|---|---|---|---|---|---|
| caught (late, called) | 76 | 0.220 | 2,125 | 20 | 5 | 84% | 20% | 22% |
| false alarm (on time, called) | 854 | 0.210 | 2,142 | 24 | **−12** | **94%** | 10% | 14% |
| missed (late, not called) | 596 | 0.111 | **106** | **9** | 4 | 7% | **69%** | **65%** |
| ignored (on time, not called) | 17,077 | 0.081 | 379 | 21 | −13 | 11% | 29% | 47% |

**What the mistakes have in common.** The false alarms are far orders (94% over 1,000 km) that arrived a median of **12 days early**. A likely reason, still to be tested: the shop's promise already grows with the distance, so a far order often had room to spare, and the model, which adds up the distance and the promise separately, cannot see whether the promise already paid for the distance. The misses are near (median 106 km), mostly in São Paulo (65%), with short promises (69% under 15 days, median 9); 45% of them were only 1 to 3 days late, and 15% more than 10 days. The worst misses had long promises (31 to 41 days) and were still late, one of them by 96 days: some lateness comes from something no input describes (a parcel lost on the way, for example), and no model with three numbers known at the purchase will see it.

**From a pattern to an idea to test.** Error analysis ends with a **hypothesis**, never with a fix applied straight to the exam: "the model misses tight promises on short routes and over-calls far orders whose promise has room". One feature that would test it is the promise's room: promised days minus the usual delivery time for that distance (the delivery-days line of 'Linear regression in one formula' gives the usual time). That is an idea, not a measured result: it must be built on the training orders, chosen on the validation months, checked again by slice, and only then scored on the exam once. More data of the same kind would not help: with three inputs the model is too simple to see the pattern (it scores no better on its own training orders, AUC 0.6234, than on the exam), which is a bias problem, and more data cures variance, not bias ('Overfitting, bias and variance'). A lower threshold would only add more far orders to the list.

### 6. Uncertainty: does it know when it does not know?

**Uncertainty** is how sure a prediction is. A weather forecaster who says "70% rain" reports one kind; a forecaster who says "I have never seen weather like this" reports another. Two kinds have names:

- **Aleatoric uncertainty** (from the Latin for a die): the noise of the world. Even a perfect model cannot know whether one order given 9% will be late; the probability itself says how likely, if it is calibrated.
- **Epistemic uncertainty** (from the Greek for knowledge): what the model does not know because it saw few similar examples, or none. More data of the right kind lowers it.

What our model can report, and how far each answer can be trusted:

**1. Its probability**, which carries the aleatoric part, but only if it is calibrated. On the summer exam it is 2.48 times too high overall, and 0.71 times too low on the shortest promises, exactly the orders it knows least about ('Is 70% really 70%? Calibration' measures it; part 4 above slices it).

**2. A spread from bootstrap copies of the model.** Train the same pipeline on 50 bootstrap copies of the training orders (draw 77,867 orders with replacement, seed 0), score every exam order with all 50, and measure how much the 50 probabilities of one order disagree (lab part 6):

> spread = the standard deviation of an order's 50 probabilities

Read it as "the typical distance of the 50 probabilities from their own average". The standard deviation is the square root of the average squared distance from the mean, as in 'Randomness you can repeat'. Measured: a median spread of **0.0015**, and a median width of **0.0054** for the middle 95% of an order's 50 probabilities. For an order given 0.09, the models say "between about 0.087 and 0.093".

That looks very sure, and it is: with 77,867 orders and four numbers to learn, the luck of the training sample barely moves the model (its **variance**, in the words of 'Overfitting, bias and variance'). But the probability itself is 2.48 times too high. The spread measures only what a different training sample from the **same** months would change; it cannot see that the summer differs from those months. **A small spread does not mean a right answer.** The model is sure and wrong at the same time.

The spread does grow where the model extrapolates: the 1,261 exam orders outside the training range (promised fewer than 8 days, or farther than any training order) have a median spread of 0.0038, 2.5 times the 0.0015 of the others. The 1% of orders with the widest spread (187) are far orders (median 2,354 km) with a mean probability of 0.292 and a late share of 12.83%.

**3. A range check: has it seen inputs like these?** The simplest epistemic check needs no model at all: flag every order whose inputs lie outside what the training data covered. Our 1,261 such orders were late **16.97%** of the time, against 2.64% for the others: they hold 214 of the 672 late orders (32%), and the model ranks them badly (part 4). A model's own number tells you none of this; the range check does. (Data that come from outside what a model learned are called **out of distribution**.)

**Abstaining.** A model may **abstain**: say "I do not decide this one" and pass the case to a person or a simpler rule, as a junior doctor sends unusual cases to a specialist. This is also called **selective prediction** or a reject option. Two rules, measured (lab part 6):

| Abstain on | Orders left to a person | Their late share | ROC-AUC on the rest (all: 0.7343) |
|---|---|---|---|
| the 5% with the widest bootstrap spread | 931 | 9.99% | 0.7303 |
| orders outside the training range | 1,261 | 16.97% | 0.7048 |

Abstaining did **not** raise the AUC here, and it was not supposed to. Its value is routing: the out-of-range orders are a group the model cannot judge, late almost five times as often as the rest; a person or a plain rule ("a promise under 8 days: check it") can handle them, and the model is scored and trusted only where it has seen data. The AUC of the rest falls because those orders, with their high late share and fairly high probabilities, were easy pairs for the whole-exam AUC (part 4).

**4. Intervals around the scores.** Uncertainty also covers the evaluation itself: the exam AUC is 0.7343 with a 95% bootstrap interval of 0.7178 to 0.7509 ('ROC-AUC by hand'); a difference between two models gets a paired interval ('Is the difference real?'); a slice gets its own, much wider one (MG: 0.568 to 0.821). Report the interval next to every number. A range around each **prediction**, with a guaranteed share of hits, is the job of conformal prediction, in the page 'A range, not one number' of the phase 'The rest of the classic toolbox'.

### 7. One checklist: before I trust a model

Run it on any model, at work or in an interview. Each point comes from a page of the phase, with the number that shows why it matters. The data checks of point 2 are already code: `src/orbit/models/leakage.py` keeps the seven leakage checks as `CHECKLIST` with a function for each data check (`feature_auc`, `known_after`, `group_overlap`, `duplicates_across`, `id_like_columns`, `exam_sensitivity`, `train_rows_changed`); this list does not repeat them, it points to them.

**The exam**

1. **An exam like real use**: split by time (and by group when the same people come back); the test opened once; every choice made on validation. A random split said B wins by +0.036; the exam said B loses ('An honest exam: validation').
2. **No leak**: run the leakage `CHECKLIST` and its functions, plus the model checks of its lab (the gap between training and exam, the jump after one column). review_days made 0.7343 into 0.9948 ('Leakage: when the answer hides in the data').
3. **A baseline next to every score**: "always on time" scores 96.39% accuracy; a random list of 930 catches 33.6 late orders ('Precision and recall').

**The scores**

4. **The four boxes at the line you will use**, and the threshold chosen by cost on validation, a limit kept as a count (76 of 930; the spring line lost R$ 28,880) ('Precision and recall', 'The threshold is a business decision').
5. **Ranking at every threshold, and the top**: ROC-AUC, and the PR curve with AP when positives are rare (fraud: 0.9785 against 0.7436, 36.6 false alarms per catch at recall 0.9) ('ROC-AUC by hand', 'ROC or precision-recall?').
6. **The probabilities, if anyone uses them as probabilities**: ECE and Brier next to a constant (0.03729 against 0.03635); after weighting or resampling, correct the prior ('Is 70% really 70%? Calibration', 'Rare classes').
7. **Training against validation error**, to know whether more data, a price on the weights or a bigger model would help ('Overfitting, bias and variance').
8. **An interval around every number**, paired for differences (0.7178 to 0.7509) ('ROC-AUC by hand', 'Is the difference real?').

**Past the score**

9. **Shift**: compare inputs and the share of positives between training and exam (or today's data); adversarial validation (0.6460); the share outside the training range (6.77%); a second period for every conclusion (+0.13 AP on hours 32 to 40, +0.02 not shown on the exam). This page, part 3.
10. **Slices**, chosen before looking, each with its size and interval (640 of 930 calls over 2,000 km; 3 under 100 km). Part 4.
11. **The worst mistakes, read**, and each box described, ending in a hypothesis to test on validation (false alarms 12 days early; misses on short promises). Part 5.
12. **What it does not know**: calibration by slice, a range check, and a rule for abstaining (1,261 orders outside the range, 16.97% late). Part 6.
13. **A plan to keep watching** after release: the same checks on fresh labelled data, month by month, is the subject of the phase 'Monitoring, drift and retraining'.

### 8. The rapid round, and how to answer it

Many first interviews for machine learning jobs contain a **rapid round**: short questions on the basics, fired one after another, to check breadth before the interviewer goes deep on one topic. This page's round has twenty questions in twelve minutes, about 36 seconds each. Long lectures lose points: the interviewer wanted to hear that you know, and then move on.

**One answer in four beats**, each one sentence:

1. **The answer.** "ROC-AUC is the chance that a random positive gets a higher score than a random negative."
2. **Why.** "It is the area under the curve of true against false positive rates, and that area equals the share of positive-negative pairs ranked the right way."
3. **One number or formula.** "Our late-delivery model scores 0.734: in 73 of 100 pairs the late order is ranked higher."
4. **One trap or limit.** "It ignores calibration and the share of positives; on rare positives look at precision and recall too."

Then stop. If the interviewer wants more, they ask. If you do not know, say so in one sentence and say how you would find out ("I would check it on ten made-up orders"): that can still earn a point, silence never does.

**Scoring yourself.** Each model answer in *Answers: practice* lists what you must say. **2 points** if you said every must-say point with a correct number or formula in about 36 seconds; **1 point** if the core was right but a point was missing, a number was wrong, or you took far longer; **0 points** if it was wrong, blank, or lost in a long speech. Out of 40 for twenty questions. **32 or more**: ready for this part of a first round. **22 to 31**: reread the pages of the questions that scored 0 or 1, and redo those questions the next day. **Below 22**: reread the phase table of part 1 and redo the whole round in three days. Spacing the repeats (one day, three days, a week) is what makes the answers stay.

### Key terms

| Term | Meaning |
|---|---|
| **Robustness** | How well a model keeps working when the data it meets differ a little from its training data; tested by changing the inputs on purpose and by scoring other periods |
| **Distribution shift** | The new data do not look like the training data; also called dataset shift; three kinds: covariate shift, prior shift, concept drift |
| **Covariate shift** | The inputs change between training and use (the exam's median promise was 21 days against 24 in training) |
| **Concept drift** | The link between the inputs and the answer changes: the same inputs mean another risk (orders under 100 km were the safest band in training, 3.71% late, and the riskiest in the exam, 6.99%) |
| **Adversarial validation** | A model trained to tell training rows from new rows; an AUC near 0.5 means the two look alike, ours was 0.6460; needs no labels |
| **Extrapolation** | A model's answer for inputs outside the range it learned from, such as a promise of 3 days when training never went below 8 |
| **Slice analysis** | Computing the same scores on parts of the data chosen by a rule (distance band, state, new sellers), each with its size and interval, to find where an average hides a failure |
| **Error analysis (of a model)** | Reading a classifier's worst mistakes one by one and describing each box of the confusion matrix, to find a pattern and a hypothesis to test |
| **Uncertainty** | How sure a prediction is: aleatoric (the noise of the world, carried by a calibrated probability) and epistemic (what the model does not know for lack of similar examples) |
| **Out of distribution** | Data from outside what a model learned from; a range check or adversarial validation can flag it, the model's own probability cannot |
| **Abstaining** | Letting a model say "I do not decide this one" and pass the case to a person or a rule; also called selective prediction or a reject option |

### Common mistakes

- Trusting one score on one exam: the summer was 2.5 times calmer than the model believed, and a line chosen in the spring lost R$ 28,880.
- Reading an overall AUC as "the model works everywhere": the list called 3 of the 4,120 orders under 100 km, where 43% of the late parcels were.
- Reading a slice's number without its size and interval: MG's 0.6887 could be anything from 0.568 to 0.821.
- Choosing slices after looking at the scores, or looking at fifty slices and believing the worst: one of them is bad by luck.
- Checking a shift only with the AUC: promises 3 days shorter moved every probability and no rank.
- Taking a small bootstrap spread as proof that a prediction is right: the spread was 0.0015 while the probabilities were 2.48 times too high.
- Letting a model answer for inputs it has never seen without a flag: 1,261 exam orders lay outside the training range, and they were late 16.97% of the time.
- Fixing a pattern found in error analysis directly on the exam, instead of testing the hypothesis on validation first.
- In the rapid round: lecturing for two minutes, or giving a definition with no number and no trap.

### Read more

- Marco Tulio Ribeiro, Tongshuang Wu, Carlos Guestrin, Sameer Singh, [*Beyond Accuracy: Behavioral Testing of NLP Models with CheckList*](https://arxiv.org/abs/2005.04118) (ACL 2020): testing a model like software, with small changes to the input whose effect you know in advance, the idea of part 3's robustness test.
- Eric Breck, Shanqing Cai, Eric Nielsen, Michael Salib, D. Sculley, [*The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction*](https://research.google/pubs/the-ml-test-score-a-rubric-for-ml-production-readiness-and-technical-debt-reduction/) (IEEE Big Data 2017): Google's list of tests for data, model, infrastructure and monitoring, a longer cousin of part 7's checklist.
- Chuan Guo, Geoff Pleiss, Yu Sun, Kilian Q. Weinberger, [*On Calibration of Modern Neural Networks*](https://arxiv.org/abs/1706.04599) (ICML 2017): why big models are often too sure of themselves, and temperature scaling, a one-number cousin of Platt scaling.
- scikit-learn user guide, [*Cross-validation: evaluating estimator performance*](https://scikit-learn.org/stable/modules/cross_validation.html) and [*Probability calibration*](https://scikit-learn.org/stable/modules/calibration.html): the tools of the phase in one place.
- The paper of this phase: Shachar Kaufman, Saharon Rosset, Claudia Perlich, Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012; an earlier version at KDD 2011). Reread its section on avoiding leakage by design now that you have the whole checklist: its idea of fixing, before modelling, what the model may legitimately know is point 1 of part 7.

## Practice

In a Review, what you write goes into the `interview/` folder (the place for everything you prepare for the interview itself). One file is ready for you: the notes file of the rapid round, with a table with one row per question and, at the end, six short prompts in *italics* about what the lab shows past the score. It is a Markdown file: plain text with a few marks, such as `#` for a heading. The lab only reads the database; nothing in this practice writes to it or uses a graphics card.

### 1. Set up (1 min)

1. Open the notes file [`interview/mocks/105-metrics-round.md`](../../interview/mocks/105-metrics-round.md) in your editor. `interview/mocks/` holds one file of notes per **mock round** (a practice interview, timed like a real one).
2. Read the "three weakest moments" of your last round, in [`080-linear-models-round.md`](../../interview/mocks/080-linear-models-round.md), the first rapid round: if it was "I talked too long" or "I gave no number", that is the thing to watch today.
3. Start the voice recorder of your phone, if you can, and have a timer ready for 12 minutes.

### 2. The rapid round (12 min)

Start the timer. Read each question below, answer **out loud** in the four beats of theory part 8 (the answer, why, one number or formula, one trap), write two or three words into the table of the notes file, and go on. About 36 seconds per question. Do not open *Answers: practice* until the timer rings.

A few words used below: a **positive** is the rare answer the model looks for (a late order, a fraud); a **threshold** turns a probability into yes or no; the **confusion matrix** is the table of the four boxes; **ROC-AUC** and **PR-AUC** are the areas under the ROC curve (true against false positive rate) and under the precision-recall curve; **calibration** is whether the probabilities keep their promise; **cross-validation** scores a model on several splits of the data; **leakage** is information that will not exist when the model is used; **bias** and **variance** are the two ways a model fails, too simple and too flexible.

1. What is a confusion matrix, and which way round does scikit-learn draw it?
2. Define precision and recall. When do you care about each?
3. What is the F1 score, and why the harmonic mean and not the plain mean?
4. Why is accuracy misleading on imbalanced data?
5. How do you choose the decision threshold?
6. What does a ROC-AUC of 0.73 mean, in one sentence?
7. How do you compute ROC-AUC without a library?
8. What does ROC-AUC not tell you?
9. When do you prefer PR-AUC to ROC-AUC?
10. What is average precision, and is it the area under the PR curve?
11. Only 1% of your examples are positive. What do you do?
12. What do class weights and resampling do to the probabilities, and how do you repair them?
13. What is calibration, and how do you measure it?
14. How do you fix a badly calibrated model?
15. Why three sets, training, validation and test, and why touch the test only once?
16. What is k-fold cross-validation, and when is a random k-fold wrong?
17. What is data leakage? Give two examples.
18. How do you detect leakage?
19. How do you tell high bias from high variance, and what do you do in each case?
20. Your model scores 0.73. How sure is that number?

### 3. Score the round (2 min)

When the timer rings, stop, even mid-sentence. Open [Answers: practice](#answers-practice) and, for each question, compare what you said with its **Must say** points. Write 2, 1 or 0 into the last column of the table (the rule is in theory part 8 and at the top of the notes file), add the total out of 40, and write down the questions that scored 0 with the page that teaches each.

### 4. Look past the score (2 min)

Run the lab of this page. It reads the shop's database (nothing is written), trains the model of the phase, and prints the six parts of theory parts 3 to 6: the shift, the slices, the worst mistakes, the robustness test and the uncertainty. It takes about 20 seconds:

```bash
uv run python labs/105-review-measuring-models/look_past_the_score.py
```

What each part shows, and what to look for:

- **Part 2, the shift:** the table of medians and of the exam orders outside the training range (look for 6.77% under promised days), the adversarial AUC (0.6460) and the late share by band in both periods (the distance bands turned around).
- **Part 3, the slices:** the slice table. Find the slice with the most calls and the one with the most late orders, and check that they are not the same.
- **Part 4, the worst mistakes:** the eight top false alarms and the eight lowest misses, then the four boxes by their medians.
- **Parts 5 and 6:** the robustness lines and the uncertainty lines; compare the median spread (0.0015) with the ratio of the whole exam (2.48).

Then fill the six lines of **Look past the score: what the lab showed me** at the end of the notes file, one line each with one number. The lab's full output and its definitions are in [`labs/105-review-measuring-models/results.md`](../../labs/105-review-measuring-models/results.md).

### What you built

- Your fifth mock round, the first rapid round on metrics, with your score out of 40 and the questions to redo: [`interview/mocks/105-metrics-round.md`](../../interview/mocks/105-metrics-round.md)
- Six lines in your own words about what one score hid, with numbers from the lab, in the same file.
- An answer for Leo: the list is right where it looks (49 of 53 late orders over 2,000 km), but it looks almost only there; it calls 3 of the 4,120 orders under 100 km, where 43% of the late parcels were, and 10 of the 1,260 orders promised under 8 days, a promise the model never saw in training and a group late one time in six. Its probabilities were 2.48 times too high in the summer, and its own bootstrap spread (0.0015) did not warn about it: the warnings came from the slices, a range check and a calibration check on fresh months. A plain rule can flag the orders outside the training range until a better model learns them.

**For the product:** nothing new in the code. What the phase leaves is a metrics library written by hand in `src/scratch/metrics/` (the four boxes, ROC and PR curves, calibration and its two repairs, next to the bootstrap of 'Is the difference real?'), each tested against scikit-learn; a threshold priced in reais for the late-delivery model in `src/orbit/models/delivery/threshold.py`; the fraud data with an honest split by time and the cures for rare classes in `src/orbit/models/fraud/`; and the leakage checks in `src/orbit/models/leakage.py`. This page adds only a lab, `labs/105-review-measuring-models/`, which reuses them.

## Quiz after

These questions cover the whole phase and this page's theory. Most join two or more pages, and use their numbers. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **Leo's list** is the 930 exam orders with the highest probability of being late (one in twenty of the 18,603 exam orders, over 90 days); a **slice** is a part of the exam chosen by a rule; **ROC-AUC** is the chance that a random late order outranks a random on-time one; **calibrated** probabilities keep their promise on average; a **bootstrap** redraws the data with replacement to see how much a number moves; **AP** (average precision) is one number for the precision-recall curve.

**1.** Leo's list puts 640 of its 930 calls on exam orders over 2,000 km, and catches 49 of their 53 late ones. It puts 3 calls on the 4,120 orders under 100 km, which hold 288 of the 672 late orders (6.99% late, the highest share of any distance band). What is the right reading?

- A. The model is broken and must be thrown away: it ignores most late orders
- B. Nothing to worry about: the overall AUC of 0.734 already covers every slice
- C. The near orders must be a data error, since near parcels cannot be late
- D. The model learned from the training months, when the farthest band was the latest (13.61% against 3.71% for the nearest), that distance means risk; in the summer the link turned around (concept drift), so the list hardly looks where most late parcels are (slice recall 0.003); one overall score hid it, and a slice table shows where to look for a better feature

**Your answer:**

**2.** Inside each band of promised days, the model's AUC lies between 0.5847 and 0.6948, yet on the whole exam it is 0.7343. How can every slice be below the whole?

- A. It cannot: the whole-exam AUC is the weighted average of the slices, so this must be a bug
- B. The bootstrap of the slices pulled their AUCs down
- C. The whole-exam AUC also counts pairs across slices, such as a late order promised 5 days against an on-time order promised 30 days; the model wins most of those easy pairs (short promises get higher probabilities and are late far more often: 16.90% against 0.95%), while inside a slice only the hard pairs remain
- D. The slices leak, and leakage always lowers an AUC

**Your answer:**

**3.** In the robustness test, every exam promise was made 3 days shorter. The AUC stayed at 0.7343, all 930 calls stayed the same, and the mean probability rose from 0.0896 to 0.1036. Why, and what follows?

- A. The model's score is a sum of inputs times weights, so the same change to one input for every order adds the same number to every score: the order of the orders is kept, and with it the AUC and the top 930; only the probabilities move. A shift like this is caught by a calibration check (mean probability against the real late share), never by a rank score
- B. The model ignores the promise, so nothing could change
- C. 3 days is too small to matter for any model
- D. The AUC is computed on the labels only, which did not change

**Your answer:**

**4.** Fifty copies of the model, trained on bootstrap copies of the 77,867 training orders, disagree about an exam order's probability by a median of only 0.0015, while the exam's probabilities are on average 2.48 times too high. Which reading joins 'Overfitting, bias and variance' and 'Is 70% really 70%? Calibration'?

- A. The spread is small, so the probabilities must be right, and the 2.48 is noise
- B. The spread measures only how much the luck of the training sample moves the model (its variance), which is tiny with 77,867 orders and four numbers to learn; it cannot see that the summer differs from the training months. A small spread is not a right answer: the model is sure and wrong
- C. Fifty copies are too few; with a thousand the spread would show the 2.48
- D. The bootstrap copies leak the exam into training

**Your answer:**

**5.** On Orbit Pay's fraud exam (77 frauds), balanced class weights gained +0.0228 of AP, with a paired interval of −0.0235 to +0.0721. On a second period, hours 32 to 40 (59 frauds), they gained +0.1345 (+0.0645 to +0.2206). What does the pair teach about trusting a conclusion?

- A. The exam is the honest test, so weighting does nothing and the second period must be wrong
- B. The second period proves that weighting always helps, so it should be the default
- C. ROC-AUC did not move in either period, so neither did the ranking at the top
- D. A conclusion holds for the period it was tested on: the 77 exam frauds were too few to show the gain, another period showed a real one; check a setting on more than one period (or several time folds) before acting, and treat weighting as a setting to judge on validation, not as a rule

**Your answer:**

**6.** A model trained to tell training orders from exam orders, with the three inputs, scored AUC 0.6460, and 6.77% of the exam orders were promised fewer days than any training order. What does that say?

- A. The inputs themselves shifted (covariate shift): the two periods can be told apart better than by a coin, and for one exam order in fifteen the model extrapolates beyond anything it learned; those orders deserve a check of their own (they were 16.90% late, and the model gave them 0.120 on average)
- B. 0.6460 is below the model's 0.7343, so the shift is harmless
- C. 6.46% of the exam is leaked from training
- D. A shift matters only when the share of late orders changes, and the inputs do not count

**Your answer:**

**7.** For customers in Minas Gerais (MG), the model's AUC is 0.6887 with a 95% bootstrap interval of 0.568 to 0.821 (21 late orders), against 0.7343 on the whole exam; its mean probability there is 0.0800 for a late share of 1.02%. Kenji asks: "is the model worse for MG?"

- A. Yes: 0.6887 is lower than 0.7343, so MG needs its own model
- B. For the ranking the data cannot say: the interval is wide and holds 0.7343, so report it and gather more months; what is clear for MG is the calibration, a probability about 7.8 times too high
- C. No: a slice inside the interval of the whole exam is fine in every way
- D. MG should be removed from the exam, since its interval is too wide

**Your answer:**

**8.** A night job must find the lowest threshold t among the day's probabilities whose list "probability at or above t" holds at most 930 orders. Why may it use binary search over the sorted distinct probabilities, and which trap must it handle?

- A. It may not: precision is not monotone in the threshold, so binary search fails
- B. Binary search works on any list, sorted or not, so it needs no condition
- C. As t rises, the number of orders at or above t can only fall or stay, so the yes/no question "at most 930?" turns from no to yes only once: search on the answer for the first yes, with a half-open range; the trap is ties: a run of equal probabilities crosses the line together, so the answer may call fewer than 930 orders, while `top_k` breaks the tie by row order
- D. It should binary search the labels instead, since they are 0 and 1 and so already sorted

**Your answer:**

**9.** `src/orbit/models/leakage.py` keeps the leakage checklist and the checks that look at the data. Which checks does it leave to a lab, and why?

- A. The timeline check, because the times live in the database
- B. Duplicates across the split, because they need a trained model
- C. The checks that need a trained model: the gap between the training and the exam score, the jump in the score when one column is added, and a random split against a split by time; they depend on the model, so they stay in the lab of that model
- D. Group overlap, because sellers and customers are personal data

**Your answer:**

**10.** The misses of Leo's list are near orders (median 106 km) with short promises (69% under 15 days, median 9), 65% of them in São Paulo, 45% only 1 to 3 days late. The false alarms are far orders (94% over 1,000 km) that arrived a median of 12 days early. What is the best next step?

- A. Lower the threshold until every miss is on the list
- B. Collect twice as many orders of the same kind and train again
- C. Remove every order over 1,000 km from the list by hand, starting tomorrow
- D. Write the pattern as a hypothesis ("tight promises on short routes are missed; far orders whose promise has room are over-called"), build a feature that tests it (such as promised days minus the usual delivery time for that distance), choose on the validation months, check the slices again, and open the exam only at the end

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

Start with question 1, the plan's question for this page. Answer it out loud, with a timer, in about two minutes, then compare with the model answer. Answer one more question out loud if time is left.

A few words that appear below:

- **Distribution shift:** the data a model meets in use do not look like its training data (other inputs, another share of positives, another link between them).
- **Slice analysis:** the same scores computed on parts of the data chosen by a rule, each with its size and interval.
- **Error analysis:** reading the worst mistakes one by one and describing each kind, before changing anything.
- **Calibration:** whether the probabilities keep their promise (of the cases given 8%, about 8 in 100 happen).
- **Leakage:** information that reaches the model in training or scoring but will not exist when it is really used.

### Machine learning

**1. Beyond accuracy, how do you evaluate a model before you trust it?**

*An honest exam and no leakage; the four boxes at the line you will use, priced; ranking and the rare class; calibration; training against validation; intervals; then past the score: shift, slices, worst mistakes, uncertainty and abstaining; then watch it. Orbit's numbers.*

**2. Your model did well offline and badly in production. What do you check?**

*Leakage and the split first; then shift (inputs, share of positives, the link between them), with a check that needs no labels; calibration on fresh data; slices; the pipeline that builds the inputs in production.*

**3. What is slice analysis, and how do you choose the slices?**

*Same scores per group; why the average hides a failure; slices by input, business group, time, data quality, fairness; size and interval; decide before looking.*

**4. Walk me through an error analysis of a classifier.**

*Read the top false alarms and the bottom misses; describe each box by medians and shares; find a pattern; a hypothesis; a feature or fix tested on validation; check the slices again.*

**5. How can a model tell you that it does not know?**

*Aleatoric and epistemic; a calibrated probability; spread over bootstrap copies or an ensemble, and its limit; a range or out-of-distribution check; abstaining; intervals; conformal prediction named.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration one question:

| Bank | Question | Where the answer is |
|---|---|---|
| ML 200 | Beyond accuracy, how do you evaluate a model before you trust it: robustness, calibration, and what else? | Interview question 1 and its model answer; theory parts 2 to 7 (the nine questions, shift and robustness, slices, error analysis, uncertainty, the checklist) |

The rapid round also makes you answer again, against the clock, the bank questions that the other pages of the phase answered in full: precision against recall ('Precision and recall'), the threshold by cost ('The threshold is a business decision'), ROC-AUC by hand ('ROC-AUC by hand'), PR-AUC against ROC-AUC ('ROC or precision-recall?'), 1% positives ('Rare classes'), calibration ('Is 70% really 70%? Calibration'), validation with time or repeated users ('An honest exam: validation'), leakage ('Leakage: when the answer hides in the data') and bias against variance ('Overfitting, bias and variance').

## Finish

1. Finish the notes file [`interview/mocks/105-metrics-round.md`](../../interview/mocks/105-metrics-round.md): the score of each question and the total out of 40, the questions that scored 0 with their pages, **what went well**, your **three weakest moments**, whether a weak moment of an earlier round came back, and the six lines about the lab. Put a reminder in your calendar to redo the questions that scored 0 in one day, three days and a week.

2. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 105 | [Review: measuring models](phase-09-measuring-models/105-review-measuring-models.md) | Review | 7/10 | 8/10 | 2027-05-05 |
```

3. Add what the lab measured to the [scoreboard](../../docs/scoreboard.md) (put the next free number in the first column):

```
| N | 105 · Review: measuring models | The model of the phase (late-delivery logistic regression on distance, weight, promised days) past its overall score: shift, slices, robustness and uncertainty on the exam by time, 18,603 orders, 672 late | slices: over 2,000 km 640 of 930 calls, 49 of 53 late caught; under 100 km 3 calls, 1 of 288 caught (6.99% late); promised 3 to 7 days 16.90% late, ratio 0.71, AUC 0.5847; MG AUC 0.6887 (0.568 to 0.821) | whole exam AUC 0.7343 (0.718 to 0.751), ratio 2.48; adversarial validation 0.6460; 6.77% of promises below the training range; bootstrap spread of a probability median 0.0015; promises −3 days: AUC unchanged, mean p 0.0896 → 0.1036 | `uv run python labs/105-review-measuring-models/look_past_the_score.py` |
```

4. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

5. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your notes in `interview/`:

```bash
git status
git add -A
git commit -m "Iteration 105: review of phase 09, a rapid round on metrics, look past the score"
git push
```

**Phase 09 is over.** You can now sort a model's answers into four boxes and say what precision, recall, F1 and accuracy each hide; put prices on the boxes and choose a threshold on validation, keeping a limit as a count; compute ROC-AUC from scores in two ways and say what 0.73 means and does not mean; choose the precision-recall curve when positives are rare, and say which "PR-AUC" you computed; say what class weights, resampling and SMOTE really change, and repair the probabilities they push up; measure calibration and repair it, and see a repair break when the world changes; build an exam that matches real use, by time or by group, and catch a random split cheating; find leakage with a fixed checklist; tell high bias from high variance from two numbers; write the metrics from a blank file with a binary search that never misses an edge; and look past one score at shift, slices, the worst mistakes and what the model does not know. If a quiz score was low on this page, the answers say where each idea was taught: reread that part before you move on.

**Next: Phase 10, [*Ask the data*](../phase-10-text-to-sql/README.md).**

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'Precision and recall', theory part 6. F1 in counts is 2 TP ÷ (2 TP + FP + FN): 2 × 76 = 152 on top, 152 + 854 + 596 = 1,602 at the bottom, 152 ÷ 1,602 = 0.0949. It is the harmonic mean of 0.0817 and 0.1131, which always sits at or below their plain mean and leans towards the smaller one, so a model cannot hide a terrible precision behind a good recall.
*Why not the others:* A: F1 lies between the two scores (0.0817 < 0.0949 < 0.1131), not on the smaller one. B: 0.0974 is the plain mean, the number that page warned about ("always late" gets 51.8% from the plain mean and 6.97% from F1). C: F1 weighs precision and recall equally; F-beta with β above 1 leans towards recall.

**2. D.** Taught in 'The threshold is a business decision', theory parts 2 and 9. Calling nobody puts every late order in the box "missed" (FN) and every on-time order in "ignored" (TN, R$ 0): 672 × 80 = R$ 53,760. Every saving on that page was measured against this rule; Leo's list costs R$ 53,470, a saving of R$ 290.
*Why not the others:* A: misses are not free: each costs R$ 80. B: nobody is called, so no call is paid. C: R$ 20 is the cost of a late order that was **caught**, after a call.

**3. C.** Taught in 'ROC-AUC by hand', theory part 2. The curve is built by walking down the sorted list from a threshold above every score (nobody called: TPR = 0, FPR = 0) to a threshold at or below the lowest score (everybody called: every late order caught, TPR = 1, and every on-time order called, FPR = 1). Every model's curve shares these two ends; only the path between them differs.
*Why not the others:* A: the probabilities 0 and 1 are not special; what matters is "above every score" and "at or below every score" (a model whose scores all lie between 0.03 and 0.2 reaches (1, 1) at 0.03). B: both ends are useless rules ("call nobody", "call everybody"); the good thresholds lie between. D: 0.5 is one point on the curve (for our model, (0.0001, 0.0030)).

**4. A.** Taught in 'ROC or precision-recall?', theory part 7. The floor of the PR curve is the base rate: with random scores, every slice of the list holds the base share of frauds, so precision stays near 0.00128 and so does AP (the lab measured 0.00129). 0.7436 ÷ 0.00128 ≈ 580. The same comparison for the late-delivery model, 0.0840 ÷ 0.0361 ≈ 2.3, is why the two APs cannot be compared directly: each must be read against its own base rate.
*Why not the others:* B: 0.5 is the floor of ROC-AUC, not of AP. C: comparing with random scores, the base rate, is exactly how AP is read. D: AP is not "a share of the best score"; its best value is 1, and 0.7436 is far above its floor.

**5. B.** Taught in 'Rare classes', theory parts 5 and 6. Counting each fraud 541 times teaches the model that frauds are about 61 times commoner than they are, so all its probabilities rise (mean 0.0788 for a real share of 0.00128). The ranking moves much less: the plain model reaches recall 0.8 by lowering its line to 0.0473, with 44 false alarms against 40. Moving the threshold of the plain model is often all you needed.
*Why not the others:* A: a threshold's size says nothing about quality; the two operating points are almost the same. C: a low threshold is normal for a rare class: the plain model's probabilities are honest and therefore small. D: thresholds of two models can be compared through the operating point they reach (recall, false alarms), which is what the pair does.

**6. C.** Taught in 'Is 70% really 70%? Calibration', theory part 4. Uncertainty = share late × (1 − share late) = 0.0361 × 0.9639 = 0.03482. It is the Brier score of the hindsight constant and depends only on how rare late orders are: how hard the question is, not how good the model is. A repair such as Platt scaling works on reliability (the calibration gaps, 0.00335); a model that separates orders better adds resolution (0.00091, subtracted).
*Why not the others:* A: reliability is the part that a repair lowers. B: resolution measures how different the bins' late shares are, which a better model raises. D: no repair changes the share of late orders in the data.

**7. B.** Taught in 'An honest exam: validation', theory part 5. `TimeSeriesSplit` trains fold i on all the blocks before its cut, so the training part grows from fold to fold (a growing or expanding window). `max_train_size=20_000` keeps only the newest 20,000 orders in each fold (a sliding or rolling window). On our orders the two gave about the same (0.6220 ± 0.0704 against 0.6211 ± 0.0731); a sliding window pays off when old data mislead, for example before a change in how the shop promises dates.
*Why not the others:* A: both windows describe the training part; the scored block always comes after the cut. C: they differ in what is kept for training. D: no split by time shuffles; shuffling is what makes a random split cheat.

**8. A.** Taught in 'Leakage: when the answer hides in the data', theory part 1. The paper of Kaufman, Rosset, Perlich and Stitelman sorts leaks into leaking features (target leakage, such as review_days, and train-test contamination, such as the seller's late share over all orders) and leaking training examples (the training rows know about the test rows: the same sellers, customers or stormy week on both sides of a random split).
*Why not the others:* B: bugs in code or data can cause leaks, but the families are about what information reaches the model. C: the size of a leak is not a family; a "small" leak can still mislead. D: those are privacy and security leaks, the work of Ada's team, not leakage in the paper's sense.

**9. D.** Taught in 'Overfitting, bias and variance', theory parts 2 and 5. A validation curve keeps the data fixed and changes the model's capacity (the degree of a polynomial, 1 ÷ k for nearest neighbours): too little capacity underfits, too much overfits, the best sits in the middle. A learning curve keeps the model fixed and grows the training set: a gap that closes means variance, two curves that meet high up mean bias.
*Why not the others:* A: error against training steps is the picture of early stopping, which that page only named. B: both curves draw the training **and** the validation error upward; neither error is an axis along the bottom. C: a threshold belongs to the ROC and PR curves of this phase, not to these two.

**10. B.** Taught in 'Drill: metrics from a blank file', theory part 1. "Is a score equal to the threshold called?" changes the code and the boxes as soon as scores repeat: rounded to two decimals, 1,858 exam orders sat exactly on 0.10. The page said to choose a rule ("at or above"), say it, and test a score sitting exactly on the line.
*Why not the others:* A: the round is about writing the metric yourself; scikit-learn belongs in the tests. C: F1 needs two classes, and works per class for more. D: precision at one threshold needs no sorting; sorting is for every threshold at once.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** Theory parts 3 and 4. The training months taught the model that the farther the parcel, the likelier it was late (3.71% late under 100 km, 13.61% over 2,000 km), so its distance weight is positive. In the summer exam the link turned around (6.99% under 100 km, 5.14% over 2,000 km): concept drift. The list follows the old link, so its calls go far (640 of 930) while the late parcels are near (288 of 672 under 100 km, slice recall 0.003). The overall AUC of 0.7343 mixed all of this into one number.
*Why not the others:* A: the list is right where it looks (49 of 53 caught over 2,000 km) and beats a random list; the slice shows where to improve it, not that it is useless. B: an overall AUC can be good while a whole slice is ignored; only a slice table shows it. C: 6.99% of near orders were late on a real exam; nothing in the data says they are errors.

**2. C.** Theory part 4. The whole-exam AUC compares every late order with every on-time order, across all slices. A late order promised 5 days against an on-time order promised 30 days is an easy pair: the model gives short promises higher probabilities, and short promises were late far more often (16.90% for 3 to 7 days against 0.95% over 28 days). Inside one promise band those easy pairs are gone and only the hard ones remain. An overall AUC mixes "which group is riskier" with "who is riskier inside a group".
*Why not the others:* A: an AUC is a share of pairs, and the pairs across slices belong to no slice, so the whole is not an average of the parts. B: the AUCs of the slices are computed on the slices themselves; the bootstrap only gives their intervals. D: nothing leaks between bands of an input; this is the arithmetic of pairs.

**3. A.** Theory part 3, with 'ROC-AUC by hand' (part 8: changes that keep the order keep the AUC) and 'Is 70% really 70%? Calibration'. The score is b + w₁ × km + w₂ × kg + w₃ × days (on scaled inputs). Taking 3 days off every promise adds the same amount, −3 × w₃ ÷ (the spread of the promise), to every score, where w₃ is the promise's weight on the scaled input. The sigmoid then raises every probability (the promise weight is negative: shorter promises mean more risk) but keeps their order, so the AUC, the list and every rank score stay. The only alarm is calibration: the mean probability moves while the real late share does not.
*Why not the others:* B: the promise matters (the mean probability moved from 0.0896 to 0.1036); it moved every score by the same amount. C: 3 days changed every probability; it changed no rank. D: the AUC uses the scores and the labels; here the scores moved but their order did not.

**4. B.** Theory part 6, with 'Overfitting, bias and variance' (variance) and 'Is 70% really 70%? Calibration' (prior shift). A bootstrap copy of the training orders is another sample from the same months; fifty such copies show how much the model would change with another sample (a median spread of 0.0015, a middle-95% width of 0.0054). The summer is not another sample of those months: it is calmer, and the model's probabilities are 2.48 times too high there. The spread grows where the model extrapolates (0.0038 against 0.0015 outside the training range), but it never sees the shift itself.
*Why not the others:* A: a sure answer can be wrong; the calibration check on the summer showed it. C: more copies give a more exact spread of the same small size; they still come from the training months. D: every copy is drawn from the training orders only.

**5. D.** Theory part 3, with 'Rare classes' (part 4) and 'An honest exam: validation'. 77 frauds give an AP interval about 0.18 wide, so a gain of 0.02 to 0.07 cannot be seen there; the second period showed +0.13 with every bootstrap draw better. Neither period is "the truth"; each answers for its own hours. A setting that matters must be judged on validation, ideally over several periods (time folds), and a conclusion is trusted only when it comes back.
*Why not the others:* A: the exam's interval holds both 0 and +0.07; it does not say "nothing". B: one period with a gain does not make a rule; on the exam the gain was not shown. C: ROC-AUC barely moves on rare positives because it divides by the many honest payments ('ROC or precision-recall?'); AP, which looks at the top, did move.

**6. A.** Theory part 3. Adversarial validation asks "can the inputs tell the two periods apart?": 0.5 would mean no, and 0.6460 means somewhat, mostly through the promises (a median of 21 days against 24). For the 6.77% of exam orders promised fewer than 8 days, the model had no training example at all and extrapolated; those orders were late 16.90% of the time, and the model gave them 0.120 on average, too low (ratio 0.71).
*Why not the others:* B: the two AUCs answer different questions (training against exam, late against on time), so comparing them means nothing. C: an AUC is not a share of rows, and telling periods apart is not leakage. D: covariate shift (the inputs change) is a shift of its own, and here it hid the model's blind spot.

**7. B.** Theory parts 4 and 6, with 'ROC-AUC by hand' (part 9: the interval is set mostly by the number of late orders). With 21 late orders, the bootstrap AUC of MG wanders from 0.568 to 0.821, and that range holds the whole exam's 0.7343: these data cannot say whether the model ranks worse there. The calibration gap is not subtle: 0.0800 ÷ 0.0102 ≈ 7.8 times too high, the largest ratio of any slice.
*Why not the others:* A: reading a point inside a wide interval as a finding is the classic slice mistake. C: "not shown to be worse" is not "fine": the probabilities are far off. D: dropping a slice hides the problem instead of measuring it; MG customers will order anyway.

**8. C.** Taught across the phase: 'Drill: binary search without mistakes' (search on the answer, half-open ranges), 'Precision and recall' (lowering the threshold can only add orders) and 'Drill: metrics from a blank file' (ties). The count of orders at or above t is monotone in t, so the question "at most 930?" flips once, and the first yes can be found in about log₂ n checks. Orders with the same probability cross the line together, so a threshold can only give a count a little under or a little over 930; the threshold answer then calls fewer than 930, while the product's top-k list ('The threshold is a business decision': keep a limit as a count) takes exactly 930 and breaks the tie by row order.
*Why not the others:* A: precision is indeed not monotone ('Precision and recall'), but the search is on the count of calls, which is. B: binary search needs a sorted list, or a question that turns only once. D: sorting the labels says nothing about which threshold to use.

**9. C.** Theory part 7, point 2, and the top of `src/orbit/models/leakage.py`. The file holds the checks that look at the data only (`feature_auc`, `known_after`, `group_overlap`, `duplicates_across`, `id_like_columns`, `exam_sensitivity`, `train_rows_changed`), so that every model of Orbit can run them on its training table. The gap between the training and the exam score, the jump when one column is added (+0.3245 for review_days) and a random split against a split by time need a trained model, so they stay in the lab of that model.
*Why not the others:* A: the timeline check is in the file, `known_after()`, given the times. B: `duplicates_across()` compares rows and needs no model. D: `group_overlap()` is in the file; it counts ids and shares nothing.

**10. D.** Theory part 5. Error analysis ends with a hypothesis, and the hypothesis is tested the honest way: built on the training orders, chosen on the validation months, checked again by slice, the exam opened once. The feature "promised days minus the usual time for that distance" is one way to test it; it is an idea, not yet a measured result.
*Why not the others:* A: a lower threshold adds the next orders by probability, which are more far orders: it does not reach near orders with short promises. B: more data of the same kind cures variance, and a three-input model is limited by bias. C: a hand rule fitted to the exam's mistakes is choosing on the exam; it may also drop the 49 late far orders the list does catch.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. Beyond accuracy, how do you evaluate a model before you trust it?

Start with the frame, then go through the layers, each with one number, and end with what you do after release.

- **The frame.** "One score on one exam answers one question. Before I trust a model I ask about nine questions in order, and then I look past the average: other data, parts of the data, single mistakes, and what the model does not know."
- **An honest exam, and no leak.** Split like real use: by time, and by group when users come back. At Orbit a random split said a new feature won by +0.036 of AUC; the exam said it lost. Run a leakage checklist: a column known only after the event made our AUC 0.9948.
- **The mistakes at the line I will use, priced.** The four boxes at the operating point, against a baseline: our late model's list catches 76 of 672 late orders with 854 false alarms, while "always on time" has 96.39% accuracy and catches nothing. The threshold chosen by cost on validation, never on the test.
- **Ranking and the rare class.** ROC-AUC (0.734) for ranking at every threshold; on rare positives the precision-recall curve and AP, because ROC looks perfect there (fraud: ROC-AUC 0.9785, AP 0.7436, 37 honest payments blocked per fraud at 90% recall).
- **Calibration**, if anyone uses the probabilities: ECE and Brier against a constant. In the summer our model's probabilities were 2.5 times too high, and a constant beat it on Brier (0.03635 against 0.03729).
- **Bias and variance**: training against validation error, to know what would help.
- **Intervals** around every number, paired for differences (AUC 0.7178 to 0.7509).
- **Robustness and shift.** Score more than one period; compare the inputs of training and new data, with adversarial validation (0.6460 for us) and the share outside the training range (6.77% of promises shorter than any training promise); perturb the inputs and watch the list (10% noise on the distance changed 118 of 930 calls). A shift that moves every score alike is invisible to the AUC and visible only to calibration.
- **Slices**, chosen before looking, with sizes and intervals. Ours showed the list putting 640 of its 930 calls on orders over 2,000 km and 3 on orders under 100 km, where 43% of the late parcels were.
- **Error analysis**: read the top false alarms and the bottom misses, describe each box, write a hypothesis, test it on validation. Our false alarms were far orders that arrived 12 days early; our misses were near orders with short promises.
- **Uncertainty**: is the probability calibrated where it matters; does the model know when it extrapolates? A bootstrap spread said our probabilities were sure to ±0.003 while they were 2.5 times too high; a plain range check found 1,261 orders the model had never seen the like of, late 17% of the time, and an abstain rule sends them to a person.
- **After release**: the same checks on fresh labelled data, every month, with alerts on shift. A model is trusted for a period, not for ever.

#### 2. Your model did well offline and badly in production. What do you check?

- **Leakage and the split** first, because they explain the biggest gaps: a column known only after the event (0.9948 offline, 0.5202 at the purchase for our leaky model), statistics fitted before the split, the same users on both sides.
- **Shift**: compare the inputs offline and in production (medians, ranges, missing values), with adversarial validation, which needs no labels; then the share of positives (prior shift: 7.53% late in training, 3.61% in the summer) and the link between inputs and answer once labels arrive (concept drift: our near orders went from the safest to the riskiest band).
- **The pipeline**: are the inputs computed the same way in production as offline (units, time zones, the moment of the snapshot)? A difference here looks like shift and is a bug.
- **Calibration and the threshold** on fresh data: a threshold chosen in the spring lost R$ 28,880 in the summer.
- **Slices**: which users, regions or products got worse; a new group may be one the model never saw.
- **The fix**: retrain on fresher data, add the missing feature, recalibrate, or route the unknown cases to a rule while you do.

#### 3. What is slice analysis, and how do you choose the slices?

- **What:** the same scores (size, positives, mean probability against the real share, AUC with an interval, recall of the list) computed on parts of the data chosen by a rule.
- **Why:** an average hides a group where the model fails. Our list caught 92.5% of the late parcels over 2,000 km and 0.3% of those under 100 km.
- **How to choose:** each input in bands; groups the business cares about (state, new or old seller, category); time (month); data quality (missing values, values outside the training range); groups that must be treated fairly.
- **Traps:** a small slice has a wide interval (MG: 0.568 to 0.821 on 21 late orders), and with many slices one looks bad by luck, so decide the slices before looking, print sizes and intervals, and confirm a finding on another period. An overall AUC can be above every slice's AUC, because it also counts the easy pairs across slices.

#### 4. Walk me through an error analysis of a classifier.

- **Read the extremes:** the negatives ranked highest (our top false alarm: 0.588 for a 112 kg parcel going 2,134 km that arrived 16 days early) and the positives ranked lowest (late orders given 0.03 with promises of 31 to 41 days).
- **Describe each box** by medians and shares, so that the pattern is counted: false alarms 94% over 1,000 km and a median 12 days early; misses a median 106 km, 69% with promises under 15 days, 65% in São Paulo.
- **Sort the mistakes into kinds** and count them: fixable by a feature, by more or fresher data, or not visible from the inputs at all (a parcel 96 days late).
- **Write a hypothesis** and a test: a feature for the promise's room (promised days minus the usual time for the distance), tried on validation, then the slices again, then the exam once.

#### 5. How can a model tell you that it does not know?

- **Two kinds of uncertainty:** aleatoric, the noise of the world, which a calibrated probability carries ("9% late"); epistemic, what the model does not know for lack of similar examples, which data of the right kind would lower.
- **The probability** helps only if it is calibrated, and calibration must be checked by slice and by period: ours was 2.48 times too high overall and 0.71 times too low on the shortest promises.
- **A spread over models** (bootstrap copies or an ensemble) shows the variance of training: ours had a median of 0.0015 and grew 2.5 times outside the training range; it cannot see a shift.
- **A range or out-of-distribution check** flags inputs unlike the training data: 1,261 of our exam orders, late 16.97% of the time against 2.64%.
- **Abstain** on those cases and route them to a person or a rule; report intervals around the scores; for a range around each prediction with a guaranteed coverage, conformal prediction ('A range, not one number').

### Answers: practice

Every number below is quoted from the page in brackets, where its command is. Score each answer by its **Must say** points (theory part 8): 2 if you said them all with a correct number or formula in about 36 seconds, 1 if the core was right but something was missing or slow, 0 if wrong or blank.

**1. What is a confusion matrix, and which way round does scikit-learn draw it?** ('Precision and recall', parts 1 and 2)

- **Must say:** (1) a table of the four boxes: true positives (caught), false positives (false alarms), false negatives (missed), true negatives (correctly ignored); (2) scikit-learn puts the truth on the rows and the prediction on the columns, negatives first: [[TN, FP], [FN, TP]], so `.ravel()` gives tn, fp, fn, tp; (3) every score of the phase is built from these four counts.
- **Orbit's number:** Leo's list: [[17077, 854], [596, 76]].

**2. Define precision and recall. When do you care about each?** ('Precision and recall', parts 3 and 8)

- **Must say:** (1) precision = TP ÷ (TP + FP), the share of the yes answers that are right; recall = TP ÷ (TP + FN), the share of the positives found; (2) precision when a false alarm is expensive or annoying (a spam folder nobody reads, blocking a card); recall when a miss is expensive (a disease, a fraud, a late parcel nobody warned about); (3) they trade off through the threshold, so say at which threshold.
- **Orbit's number:** Leo's list: precision 0.0817, recall 0.1131; the threshold 0.1: 0.0747 and 0.6979.

**3. What is the F1 score, and why the harmonic mean and not the plain mean?** ('Precision and recall', part 6)

- **Must say:** (1) F1 = 2 × P × R ÷ (P + R) = 2 TP ÷ (2 TP + FP + FN); (2) the harmonic mean stays near the smaller of the two, so a model cannot buy a good F1 with one high score and one terrible one; (3) F1 ignores TN and weighs both mistakes equally; F-beta weighs recall β times as much; one F1 can hide two very different kinds of mistake.
- **Orbit's number:** "always late": plain mean 51.8%, F1 6.97%; the thresholds 0.2 and 0.05 give F1 0.0801 and 0.0806 with very different mistakes.

**4. Why is accuracy misleading on imbalanced data?** ('Precision and recall', part 4; 'The first prediction')

- **Must say:** (1) when one class is rare, predicting "always the common class" scores high accuracy and finds nothing; (2) accuracy counts the correctly ignored negatives, which dominate; (3) report precision and recall (or the four boxes) and a baseline next to every score.
- **Orbit's number:** "always on time" 96.39% on the exam, Leo's useful list 92.21%.

**5. How do you choose the decision threshold?** ('The threshold is a business decision')

- **Must say:** (1) by what the mistakes cost: put a price on the four boxes and pick the threshold with the lowest expected cost; (2) with calibrated probabilities the break-even is C_FP ÷ (C_FP + C_FN) when right answers cost nothing; otherwise sweep every threshold; (3) choose on validation, never on the test, and keep a capacity limit as a count (top k), not as a threshold number.
- **Orbit's number:** break-even 5 ÷ 65 = 0.0769; the spring line 0.0593 lost R$ 28,880 in the summer; the top 930 saved R$ 290.

**6. What does a ROC-AUC of 0.73 mean, in one sentence?** ('ROC-AUC by hand', part 4)

- **Must say:** (1) the chance that a random positive gets a higher score than a random negative is 0.73, ties counting one half; (2) 0.5 is a coin, 1 is perfect, below 0.5 the scores point the wrong way; (3) it is about ranking only.
- **Orbit's number:** 0.734282: the late order wins 8,847,822 of 12,049,632 pairs.

**7. How do you compute ROC-AUC without a library?** ('ROC-AUC by hand', parts 2 to 5; 'Drill: metrics from a blank file')

- **Must say:** (1) rank all scores from the smallest up, giving tied scores the average of their places; (2) U = (sum of the positives' ranks) − n_pos × (n_pos + 1) ÷ 2, and AUC = U ÷ (n_pos × n_neg); (3) or sort, walk down with running counts to build the curve, and add trapezoids; O(n log n), against O(n_pos × n_neg) for comparing every pair.
- **Orbit's number:** ties broken by row order gave 0.2753 or 0.9209 instead of 0.5981; ranks 4.21 ms against pairs 280.6 ms on 40,000 made-up orders.

**8. What does ROC-AUC not tell you?** ('ROC-AUC by hand', part 8)

- **Must say:** (1) nothing about calibration (any change that keeps the order keeps the AUC); (2) nothing about the threshold, and it can hide a bad top of the list; (3) it does not move with the share of positives, so it looks good on rare positives while precision is poor.
- **Orbit's number:** halving every probability kept 0.734282 while the log loss changed; counting on-time orders ten times kept the AUC while precision at 0.1 fell from 0.0747 to 0.0080.

**9. When do you prefer PR-AUC to ROC-AUC?** ('ROC or precision-recall?')

- **Must say:** (1) when positives are rare and you care about the positives you flag; (2) the false positive rate divides by the many negatives, so thousands of false alarms look tiny on ROC, while precision divides by what you flagged; (3) ROC-AUC compares ranking across data with different base rates; the floor of PR is the base rate, so read AP against it.
- **Orbit's number:** fraud: ROC-AUC 0.9785, AP 0.7436; at recall 0.9, 36.6 honest payments blocked per fraud caught.

**10. What is average precision, and is it the area under the PR curve?** ('ROC or precision-recall?', parts 4 and 5)

- **Must say:** (1) AP = Σ (R_k − R_{k−1}) × P_k, the precision at each step of recall, weighted by the step; equally, the mean precision at the positions of the positives; (2) it is not the trapezoid area: a straight line between two distant points of the PR curve promises precisions nobody reaches; (3) say which one you computed when you write "PR-AUC".
- **Orbit's number:** yes/no answers at 0.5: AP 0.5244, trapezoids 0.7443.

**11. Only 1% of your examples are positive. What do you do?** ('Rare classes'; 'ROC or precision-recall?')

- **Must say:** (1) first the metric: PR curve, AP, recall at a fixed number of false alarms, not accuracy; a stratified split by time; (2) train the plain model and move the threshold; try class weights as a setting judged on validation; resampling (undersampling, oversampling, SMOTE, from imbalanced-learn) when a model takes no weights or to train faster; (3) after weights or resampling, correct the probabilities before using them.
- **Orbit's number:** AP plain 0.7436, balanced 0.7664 (not shown), undersampled 1:1 0.3672; on hours 32 to 40 weighting gained +0.13.

**12. What do class weights and resampling do to the probabilities, and how do you repair them?** ('Rare classes', parts 5 and 7)

- **Must say:** (1) the model believes positives are commoner than they are, so every probability rises; (2) the ranking moves much less, so the threshold moves instead; (3) repair with the prior-shift correction p = β × p_s ÷ (β × p_s − p_s + 1), β the share of negatives kept (or the ratio of the weights), or recalibrate on a calibration set.
- **Orbit's number:** balanced mean probability 0.0788 for a real share of 0.00128 (0.00187 corrected); the break-even rule lost €116,035 raw and saved €7,375 corrected.

**13. What is calibration, and how do you measure it?** ('Is 70% really 70%? Calibration', parts 1 to 4)

- **Must say:** (1) of the cases given probability p, a share p happen; (2) a reliability table or diagram (bins: mean probability against the real share, with counts; equal-count bins when probabilities crowd), the ECE, the weighted average gap; (3) a proper score, Brier or log loss, next to a constant baseline, because the ECE alone can be gamed.
- **Orbit's number:** ECE 0.0029 on training, 0.0535 on the summer exam; Brier 0.03729 against 0.03635 for the training share as a constant.

**14. How do you fix a badly calibrated model?** ('Is 70% really 70%? Calibration', parts 7 to 9)

- **Must say:** (1) Platt scaling (a logistic regression with two numbers on the log-odds) or isotonic regression (a staircase that never goes down, by pool-adjacent-violators); (2) learned on a calibration set the model did not train on, never on the training set; (3) Platt keeps the ranking, isotonic nearly; a repair is tied to the period it was learned on, so check it on fresh data.
- **Orbit's number:** learned in the spring: spring ECE 0.0360 → 0.0120 (Platt), summer 0.0405 → 0.0747; scikit-learn 1.10: `CalibratedClassifierCV(FrozenEstimator(model))`.

**15. Why three sets, training, validation and test, and why touch the test only once?** ('An honest exam: validation', parts 1, 7 and 8; 'The threshold is a business decision', part 7)

- **Must say:** (1) training fits the model, validation chooses everything else (settings, features, threshold), the test gives one honest score at the end; (2) every choice made on a set fits its luck, so the set's score becomes too good; (3) a win on validation must beat its own noise (the best of many random tries looks like a model).
- **Orbit's number:** the cheapest threshold found on the exam saved R$ 2,575; the one chosen on validation lost R$ 28,880; the best of 20 random "models" scored 0.5221 on the exam.

**16. What is k-fold cross-validation, and when is a random k-fold wrong?** ('An honest exam: validation', parts 2 to 6)

- **Must say:** (1) cut the data into k folds, train k times on k − 1 folds and score the one left out, report the mean and the spread; stratify a rare class; (2) a random k-fold is wrong when the data have a time order (it trains on the future) or repeated users (the same person on both sides); (3) use a split by time (`TimeSeriesSplit`, growing or sliding window, a gap) or by group (`GroupKFold`).
- **Orbit's number:** the random split said B wins by +0.036; by seller +0.0001; by time +0.004; the exam: B worse, 0.7098 against 0.7343.

**17. What is data leakage? Give two examples.** ('Leakage: when the answer hides in the data', parts 1 to 4)

- **Must say:** (1) information that reaches the model in training or scoring but will not exist when it is really used; (2) target leakage: a column filled in after the event (the day the review form was sent); train-test contamination: statistics computed with the test rows (a seller's late share over all orders); (3) leaking examples: the same users or days on both sides of a random split.
- **Orbit's number:** review_days: AUC 0.9948, 661 of 930 caught; the seller share on all orders: 0.8045; honest: 0.7343.

**18. How do you detect leakage?** ('Leakage: when the answer hides in the data', part 7; `src/orbit/models/leakage.py`)

- **Must say:** (1) too good to be true: one column alone near AUC 1, a jump when one column is added, a large train-exam gap; (2) a timeline per column: is each value known at the moment of prediction?; (3) fit everything inside a pipeline on training rows only (the audit that shuffles the exam's labels), groups and duplicates across the split, id-like columns, a split by time by default.
- **Orbit's number:** review_days alone 0.9322, a jump of +0.3245; known after the purchase in 99.99% of rows.

**19. How do you tell high bias from high variance, and what do you do in each case?** ('Overfitting, bias and variance', parts 5 and 6)

- **Must say:** (1) high bias: training and validation errors close together and both bad; high variance: a low training error and a much higher validation error; (2) for bias, more capacity or better features (more data does not help); for variance, more data, a price on the weights, a simpler model; (3) expected error = bias² + variance + noise, and a learning curve shows which.
- **Orbit's number:** degree 15 on 20 points: training 0.0184, test 0.9762 = 0.0009 + 0.8840 + 0.09; ridge brought it to 0.1219; a line: bias² 0.2055.

**20. Your model scores 0.73. How sure is that number?** ('ROC-AUC by hand', part 9; 'Is the difference real?')

- **Must say:** (1) give an interval: bootstrap the test cases (draw n with replacement many times, keep the middle 95%); (2) its width is set mostly by the number of the rarer class; compare two models with a paired bootstrap on the same cases; (3) the interval covers the noise of this test set, not a shift to another period, so also score another period.
- **Orbit's number:** AUC 0.7343 with 95% interval 0.7178 to 0.7509 (672 late); the fraud AP 0.6517 to 0.8329 on 77 frauds; MG 0.568 to 0.821 on 21 late orders.

**Your total: ___ / 40.** Write it into the notes file, with the questions that scored 0.

---

<!-- nav:start -->
**Previous:** [104 · Drill: metrics from a blank file](104-drill-metrics-from-a-blank-file.md) · **Next:** [106 · Documents or database?](../phase-10-text-to-sql/106-documents-or-database.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 3 iterations)
<!-- nav:end -->
