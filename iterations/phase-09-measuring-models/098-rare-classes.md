# 098 · Rare classes

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** find out what the usual cures for a rare positive class really do. Orbit Pay's plain fraud model of 'ROC or precision-recall?' flags only 48 of the 59,942 exam payments above 0.5, and people's first reflex is to "fix the imbalance". Train the same model seven ways on the same 224,865 training payments: as it is; with the frauds weighted up (`class_weight="balanced"`, which makes one fraud count like **540.8** honest payments, and a weight of 10 chosen by hand); and with the data resampled (honest payments thrown away at random, frauds repeated at random, and **SMOTE**, which makes up new frauds between real ones, written by hand in a few lines). Then compare what each does to the **ranking** (ROC-AUC and average precision, with bootstrap ranges: is a gain real?) and to the **probabilities** (their average against the real share of frauds, 0.128%, the log loss, the Brier score (the mean of the squared gap between probability and truth), how many payments pass 0.5). The finding: weighting and resampling mostly push every probability up (the "balanced" model flags **1,650** payments above 0.5 and its average probability is **0.079**, 61 times the real share), while the ranking moves far less; the plain model reaches the same operating point with a lower threshold (recall 0.8: 44 false alarms against 40). Repair the pushed-up probabilities with the **prior-shift correction** of the dataset's own paper (a formula that maps them back to the real share of frauds), see what happens to money when nobody does, and learn what to do in practice.

**You will learn:** what class imbalance does to training and what it does not; class weights, and what `"balanced"` computes, n ÷ (2 × count of the class), worked with our numbers (270.92 for a fraud, 0.50092 for an honest payment); random undersampling and oversampling, and SMOTE, x_new = x_i + u × (x_j − x_i), read out loud and worked on one real fraud; that the library imbalanced-learn exists and does this for you; how to tell whether a gain in average precision is real with a paired bootstrap, on the exam and on a second period; why a model trained on more frauds than reality believes in more frauds, measured by its average probability, log loss and Brier score; threshold moving, and why it is often all you needed; the prior-shift correction p = β × p_s ÷ (β × p_s − p_s + 1) of Dal Pozzolo and others (2015), read out loud, worked, derived from odds, and checked to 15 decimals; what pushed-up probabilities do to a threshold chosen by cost (a rule that saves €7,505 loses €116,035); when resampling does help (models that take no weights, very small data, faster training: about 20 times on undersampled data); focal loss, named; and the answer to "how do you handle a dataset in which only 1% of the examples are positive?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Orbit Pay's data and split:** the public "Credit Card Fraud Detection" set (284,807 card payments over two days of September 2013, 492 frauds), split by time: the first 40 hours train the model (224,865 payments, 415 frauds, 0.185%), the last 8 hours are the **exam**, the test set (59,942 payments, **77 frauds**, 0.128%, one in 778) ('ROC or precision-recall?').
- **The plain model:** scikit-learn's `StandardScaler` (each column minus its training average, divided by its training spread) and then a **logistic regression**, which computes a **score** z = bias + Σ weight × input and squeezes it into a probability with the sigmoid, p = 1 ÷ (1 + e^(−z)) ('Logistic regression by hand'). The **bias** is the starting number of the score. The **odds** of a probability p are p ÷ (1 − p): 0.5 is the odds 1 to 1, or 1 ('What the weights mean').
- **Precision, recall, base rate:** of the flagged payments, the share that are frauds; of the frauds, the share flagged; the share of frauds among all payments ('Precision and recall').
- **ROC-AUC and average precision (AP):** the chance that a random fraud scores above a random honest payment ('ROC-AUC by hand'); the mean precision at the places of the frauds in the sorted list, whose floor is the base rate ('ROC or precision-recall?'). Our plain model: ROC-AUC **0.9785**, AP **0.7436**.
- **Operating point, break-even, calibrated:** an operating point is one threshold with what it gives; acting pays above the break-even probability (C_FP ÷ (C_FP + C_FN) when right answers cost nothing), but only if the probabilities are **calibrated**: of the payments given 0.04, about 4 in 100 really are frauds ('The threshold is a business decision').
- **Log loss:** the mean of −ln(probability given to what really happened), the loss a logistic regression learns by ('Losses: how a model is punished').
- **Bootstrap, paired:** drawing n cases from our n at random with replacement, many times, to see how much a score moves; paired means both versions are scored on the same draws, so the luck of the draw cancels in their difference ('Is the difference real?').
- **Seed:** the starting number of a random number generator; the same seed gives the same "random" rows ('Randomness you can repeat').
- **NumPy, pandas, scikit-learn, pytest:** NumPy is the Python library for fast math on arrays of numbers; pandas the library of tables (DataFrames); scikit-learn the well-known library of ready-made models; pytest the tool that runs tests.

> **From Kenji, head of the machine learning platform:** Two teams want to put fraud models for Orbit Pay on the platform. One "fixed the imbalance" with SMOTE until frauds were half the data, the other weighted the frauds up; both say their model now catches frauds that ours misses, because it flags far more payments above 0.5. Before one of these goes on the road that every team uses, tell me which of these tricks really make the model better, which only change its numbers, and what we lose with each. Our finance rules use the probabilities directly, so if a trick breaks them, I need to know how to repair them.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the lab, compute the weights and the correction, move a threshold | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'ROC or precision-recall?', whose data, split and model this page trains again; two from 'The threshold is a business decision' (the break-even rule and its condition, and where a threshold is chosen); one from 'ROC-AUC by hand' (what a change of the probabilities that keeps their order does); one from 'Precision and recall' (a score that weighs one mistake more than the other). Two come from further back: multiplying odds ('What the weights mean'), and what a seed gives ('Randomness you can repeat'). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 098` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **fraud** is the positive class of Orbit Pay's model (1), an honest payment the negative (0); the **exam** is the 59,942 payments of the last 8 hours, 77 of them frauds; **TP, FP, FN, TN** are the four boxes (caught, false alarm, missed, correctly ignored); **AP** is average precision.

**1.** *(review: 'ROC or precision-recall?')* To catch 80% of the exam frauds, the plain fraud model needs the threshold 0.0473, which flags 106 payments: TP 62, FP 44. What is its precision, TP ÷ (TP + FP)?

- A. 0.0013
- B. 0.415
- C. 0.500
- D. 0.585

**Your answer:**

**2.** *(review: 'ROC or precision-recall?')* scikit-learn's `LogisticRegression` adds by default (alpha=1.0) the price 0.5 × alpha × (sum of the squared weights) ÷ n to the log loss. Why did turning it off (alpha=0) barely move the fraud model's scores?

- A. alpha=1.0 means "no price" in scikit-learn 1.10
- B. The price is divided by n, and with n = 224,865 training payments it is tiny next to the log loss (ROC-AUC 0.9781 and AP 0.7415 without it, against 0.9785 and 0.7436)
- C. `StandardScaler` removes the price before training
- D. The price only applies to the column `Amount`

**Your answer:**

**3.** *(review: 'ROC or precision-recall?')* A colleague's new way of training scores AP 0.76 on the fraud exam, where the plain model scores 0.7436 (95% bootstrap interval 0.6517 to 0.8329). How do you find out whether the gain is real?

- A. Score both models on the same bootstrap draws of the exam and look at the interval of the difference (a paired bootstrap)
- B. It is real: 0.76 is larger than 0.7436
- C. It is not real, because 0.76 lies inside the plain model's interval, and nothing more needs checking
- D. Compare the two ROC-AUCs instead, which do not move

**Your answer:**

**4.** *(review: 'ROC or precision-recall?')* Which output of a trained scikit-learn classifier do you give to `average_precision_score` (or to our `average_precision()`)?

- A. `predict(X)`, the yes/no answers at 0.5
- B. The true labels a second time
- C. `predict_proba(X)[:, 1]`, the probability of the positive class
- D. The model's weights

**Your answer:**

**5.** *(review: 'The threshold is a business decision')* The break-even formula says "act when the probability is above C_FP ÷ (C_FP + C_FN)" (0.0769 for the late-delivery prices). What must be true of the probabilities for that line to be the cheapest?

- A. The two classes must be about equally common
- B. The model's ROC-AUC must be above 0.9
- C. The line must be chosen on the exam
- D. They must be calibrated: of the orders given about 0.0769, about 7.69 in 100 are really late

**Your answer:**

**6.** *(review: 'The threshold is a business decision')* The cheapest threshold found on the exam itself, 0.1267, saved R$ 2,575. Why was that not reported as the saving Sam can expect?

- A. Because 0.1267 is above the break-even 0.0769
- B. Because savings are only measured on the training orders
- C. It was found by looking at the exam's answers (hindsight); a threshold must be chosen on validation data and then judged once on the exam
- D. Because the cost curve has ties

**Your answer:**

**7.** *(review: 'ROC-AUC by hand')* Every probability of a model is pushed up by the rule p → 2p ÷ (1 + p), which keeps their order (a higher p stays higher). What happens to the ROC-AUC?

- A. It rises, because the probabilities are higher
- B. It stays exactly the same: it depends only on the order of the scores (the log loss, which uses the values, does change)
- C. It falls, because the probabilities are now too high
- D. It becomes 0.5

**Your answer:**

**8.** *(review: 'Precision and recall')* F-beta with β = 2 (F2) can be written in counts as (1 + β²) TP ÷ ((1 + β²) TP + β² FN + FP). In its bottom, how many times as much as a false alarm does a miss weigh?

- A. 0.5
- B. 1
- C. 2
- D. 4

**Your answer:**

**9.** *(review: 'What the weights mean')* A payment has a probability of fraud of 0.2. Its **odds** (the chance of yes divided by the chance of no, p ÷ (1 − p)) are multiplied by 0.5. What is its new probability?

- A. 0.111
- B. 0.125
- C. 0.200
- D. 0.250

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* A lab keeps a random 1 in 50 of the honest payments with `np.random.default_rng(0)`. What does the seed 0 give?

- A. A better sample than other seeds
- B. Truly random rows, different at every run
- C. The same "random" rows at every run, so anyone can repeat the number; another seed gives other rows, and the score may move with them
- D. It removes all randomness from training, whatever the seed

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What a rare class does to training, the three ways to train, what they do to the ranking and to the probabilities, threshold moving, the prior-shift correction, money, and what to do in practice. Every new word is explained the first time it appears. Every number comes from [`rare_classes.py`](../../labs/098-rare-classes/rare_classes.py) (practice step 1), run on this server; its full output is in [`results.md`](../../labs/098-rare-classes/results.md).

### 1. What a rare class does, and what it does not

In Orbit Pay's training payments, **415 of 224,865 are frauds**: one in 542. Data in which one class is far rarer than the other has **class imbalance** (or is imbalanced). Picture a school's lost-and-found box with 542 odd gloves for every phone: whoever sorts it sees gloves all day.

A logistic regression learns by making its log loss small, and the log loss is an **average over the payments**. 224,450 honest payments and 415 frauds: 99.8% of that average is about honest payments. Two things follow, and only the second is a problem:

- **The probabilities are small, and rightly so.** A model that learned honestly from data with one fraud in 542 gives most payments a tiny probability of fraud, and only payments that look very strange get above 0.5. The plain model flags **48** exam payments above 0.5 (44 of them frauds): its yes/no answers catch 57% of the frauds. The same happened to the first late-delivery model, which called only 3 orders late at 0.5 ('The first model, end to end'). This is not a failure of the model; **0.5 is the wrong threshold** when frauds are rare.
- **The model may spend its effort on the wrong part of the data.** If the model is too simple to fit everything, the loss decides where its mistakes go, and with 542 honest payments per fraud it puts them among the frauds. Then the ranking itself can be worse than it could be.

So the questions of this page: do the usual cures improve the **ranking** (which frauds come first), or do they only change the **probabilities** (how big the numbers are)? And if only the numbers, is there a cheaper way?

### 2. Way one: weight the frauds up

A **class weight** says how much one example of a class counts in the loss. With weights w₀ for honest payments and w₁ for frauds, the model minimizes

> weighted log loss = Σ w_(yᵢ) × lossᵢ ÷ Σ w_(yᵢ)

Read it as "the weighted log loss is the sum, over the payments i, of the weight of payment i's class times its log loss, divided by the sum of the weights". y_i is the true class of payment i, so w_(yᵢ) is w₁ for a fraud and w₀ for an honest payment. With w₁ = 10 and w₀ = 1, a fraud's mistake costs ten times as much: the same as if every fraud appeared ten times in the data.

scikit-learn's `class_weight="balanced"` chooses the weights from the data. Its documentation gives the formula `n_samples / (n_classes * np.bincount(y))`:

> w_c = n ÷ (2 × n_c)

Read it as "the weight of class c is the number of examples divided by two times the number of examples of class c". The 2 is the number of classes. Worked on our training payments (lab part 1):

- a fraud: 224,865 ÷ (2 × 415) = 224,865 ÷ 830 = **270.92**
- an honest payment: 224,865 ÷ (2 × 224,450) = 224,865 ÷ 448,900 = **0.50092**

So each class weighs n ÷ 2 = 112,432.5 in total (415 × 270.92 = 224,450 × 0.50092): **half the loss each**, as if the classes were equally common. One fraud counts like 270.92 ÷ 0.50092 = **540.8** honest payments, which is exactly n₀ ÷ n₁ = 224,450 ÷ 415. scikit-learn's `compute_class_weight` gives the same two numbers, and so does our [`balanced_weights()`](../../src/orbit/models/fraud/imbalance.py).

We also tried a weight chosen by hand, `{0: 1, 1: 10}`: a fraud counts like ten payments. Weights are a setting of the model, passed to `build_pipeline(class_weight=...)` of 'ROC or precision-recall?', and they cost no extra data: training took 0.95 s with "balanced" and 0.51 s with 10, against 0.49 s for the plain model (lab part 2: the median of 5 fits in each run, then the median of our three runs).

### 3. Way two: resample the data

**Resampling** changes the training data itself before the model sees it. The three classic ways (lab part 2, seed 0 everywhere):

| Way | What it does | Training rows | Frauds | Share of frauds | Training time |
|---|---|---|---|---|---|
| as it is | nothing | 224,865 | 415 | 0.0018 | 0.49 s |
| **undersample 1 in 50** | keep every fraud and a random 1 in 50 honest payments | 4,904 | 415 | 0.0846 | **0.023 s** |
| **undersample to 1:1** | keep every fraud and as many honest payments (415) | 830 | 415 | 0.5000 | 0.014 s |
| **oversample (repeat)** | repeat randomly chosen frauds until there are as many as honest payments | 448,900 | 224,450 | 0.5000 | 3.7 s |
| **SMOTE** | add made-up frauds between real ones, up to the same count | 448,900 | 224,450 | 0.5000 | 3.4 s + 0.34 s to make the rows |

The times move with the load of the shared server (the plain model took 0.45, 2.1 and 0.49 s in our three runs); the ratios between the ways hold.

**Random undersampling** throws away examples of the common class. It is fast (the model trains on 2% of the data, about 20 times faster) but it throws away information: 1 in 50 keeps 4,489 of the 224,450 honest payments, and 1:1 keeps 415. **Random oversampling** repeats examples of the rare class; each fraud appears about 541 times. It throws nothing away but makes the data twice as big, and repeating a fraud 541 times teaches the model nothing new about it: on average it is the same as giving it a weight of 541.

**SMOTE** (Synthetic Minority Over-sampling Technique; Chawla, Bowyer, Hall and Kegelmeyer, 2002) makes up new rare examples instead of repeating old ones. For each new fraud: pick a real fraud x_i, pick one of its k nearest frauds x_j (k = 5), and put the new point somewhere on the straight line between them:

> x_new = x_i + u × (x_j − x_i)

Read it as "the new point is the start fraud plus u times the step from the start to its neighbour". u is a random number from 0 to 1: u = 0 gives x_i, u = 1 gives x_j, u = 0.5 the middle. Worked on two of the 29 columns, V14 and V17, measured in spreads (lab part 2): start (−5.452, −5.553), neighbour (−3.982, −8.365), u = 0.270. The step is (−3.982 + 5.452, −8.365 + 5.553) = (1.470, −2.812); times 0.270 it is (0.397, −0.759); the new fraud is (−5.452 + 0.397, −5.553 − 0.759) = **(−5.056, −6.311)**, 27% of the way from the start to the neighbour.

"Nearest" needs distances, and distances need the columns on one scale: `Amount` in euros (up to 25,691) would otherwise decide every neighbour alone. So the lab first scales the inputs with `StandardScaler`, computes the squared distances between all 415 × 415 pairs of frauds with one line of broadcasting ('Broadcasting: math without loops'), takes the 5 closest of each, and turns the new rows back into euros, because the model scales its inputs itself. The whole SMOTE is eight lines of NumPy in the lab's `smote()`. The library **imbalanced-learn** (`imblearn`, a companion of scikit-learn) has it ready, as `imblearn.over_sampling.SMOTE` (defaults: `k_neighbors=5`, and `sampling_strategy="auto"`, which adds rare examples until the classes are equal, as here), with many variants and the undersamplers above. It is not installed in this project, and we do not add it: one page of use does not justify a new dependency, and eight lines show what it does.

### 4. What they did to the ranking

The ranking is judged as in 'ROC or precision-recall?': ROC-AUC and average precision on the 77 exam frauds. Each way gets a 95% bootstrap interval (1,000 draws of the exam, seed 0), and, on the **same** draws, the difference from the plain model, with its own 95% interval: a **paired bootstrap**. If that interval holds 0, the gain or loss may be luck. "Share of draws better" counts the draws in which the way beat the plain model (lab part 3):

| Way | ROC-AUC | 95% interval | Minus plain (paired 95%) | AP | 95% interval | Minus plain (paired 95%) | Draws better |
|---|---|---|---|---|---|---|---|
| as it is | 0.9785 | 0.9610–0.9933 | | **0.7436** | 0.6517–0.8329 | | |
| weights balanced | 0.9866 | 0.9761–0.9953 | +0.0081 (−0.0003 to +0.0201) | 0.7664 | 0.6616–0.8643 | +0.0228 (−0.0235 to +0.0721) | 0.82 |
| weight 10 | 0.9841 | 0.9716–0.9941 | +0.0056 (−0.0009 to +0.0140) | 0.7691 | 0.6829–0.8548 | **+0.0255 (+0.0107 to +0.0429)** | 1.00 |
| under 1 in 50 | 0.9849 | 0.9730–0.9946 | +0.0065 (−0.0025 to +0.0182) | 0.6776 | 0.5690–0.8009 | **−0.0660 (−0.1196 to −0.0005)** | 0.02 |
| under to 1:1 | 0.9850 | 0.9729–0.9943 | +0.0066 (−0.0040 to +0.0208) | **0.3672** | 0.2755–0.4933 | **−0.3764 (−0.4459 to −0.2838)** | 0.00 |
| oversample (repeat) | 0.9865 | 0.9759–0.9954 | +0.0081 (−0.0004 to +0.0202) | 0.7658 | 0.6614–0.8643 | +0.0222 (−0.0250 to +0.0716) | 0.82 |
| SMOTE | 0.9864 | 0.9758–0.9951 | +0.0079 (+0.0000 to +0.0191) | 0.7740 | 0.6721–0.8685 | +0.0305 (−0.0133 to +0.0768) | 0.92 |

Read it in four steps:

- **ROC-AUC moved by less than its noise.** Every way scored 0.984 to 0.987 against 0.9785, and every paired interval touches 0.
- **On the exam, weighting, oversampling and SMOTE are a tie with the plain model on AP.** +0.02 to +0.03, with paired intervals that hold 0. Only the weight of 10 shows a small gain that holds in all 1,000 draws (+0.026).
- **Oversampling and weighting are the same thing.** "balanced" and "repeat the frauds" score 0.7664 and 0.7658: repeating every fraud 541 times is, for the loss, a weight of 541. SMOTE's made-up frauds added little beyond that here (0.7740).
- **Undersampling lost.** 1:1 dropped AP to 0.37: with only 415 honest payments, the model never saw most kinds of honest payment, and at the top of the list it confuses many of them with frauds. 1 in 50 lost 0.066. And it depends on luck: with seeds 0 to 9 (lab part 9), 1 in 50 gave AP 0.666 to 0.763, 1:1 gave 0.306 to 0.586.

**A second period.** 77 frauds are few, so the lab repeated everything on another stretch of time inside the training payments: train on hours 0 to 32 (162,525 payments, 356 frauds), score hours 32 to 40 (62,340 payments, **59 frauds**), the exam untouched (lab part 8):

| Way | ROC-AUC | Minus plain (paired 95%) | AP | Minus plain (paired 95%) |
|---|---|---|---|---|
| as it is | 0.9709 | | 0.6257 | |
| weights balanced | 0.9733 | +0.0023 (−0.0063 to +0.0116) | 0.7602 | **+0.1345 (+0.0645 to +0.2206)** |
| weight 10 | 0.9727 | +0.0018 (−0.0060 to +0.0093) | 0.7080 | **+0.0823 (+0.0447 to +0.1268)** |
| under 1 in 50 | 0.9761 | +0.0052 (−0.0043 to +0.0182) | 0.5005 | **−0.1252 (−0.2195 to −0.0128)** |
| under to 1:1 | 0.9694 | −0.0015 (−0.0144 to +0.0141) | 0.1512 | **−0.4745 (−0.5538 to −0.3811)** |
| oversample (repeat) | 0.9726 | +0.0017 (−0.0074 to +0.0111) | 0.7606 | **+0.1349 (+0.0647 to +0.2216)** |
| SMOTE | 0.9676 | −0.0033 (−0.0189 to +0.0077) | 0.7593 | **+0.1336 (+0.0668 to +0.2138)** |

Here weighting, oversampling and SMOTE gained **0.13 of AP, for real** (every draw better), while ROC-AUC still did not move beyond its noise. So the honest summary is: **weighting the frauds can change the ranking at the top of the list, sometimes clearly (+0.13 in one period), sometimes not at all (+0.02 on the exam).** Why can it change at all? Look inside the models (lab part 6): the 29 weights of the "balanced" model point in a different direction from the plain model's (the **cosine** of the two lists of weights, 1 for the same direction, 0 for a right angle, is 0.61). A straight-line model cannot separate the payments perfectly, and the weights decide where its mistakes go: with every fraud counting 541 times, the line turns to put the frauds first. That makes weighting a **setting worth trying**, like the strength of regularization, judged by AP on a validation period, and not a cure that is always right.

### 5. What they did to the probabilities

The other half of the story is much louder. The lab put each way's probabilities next to the truth (lab part 4). The **mean predicted probability** should be close to the share of frauds, 0.00128 on the exam (0.00185 in training). The **log loss** punishes a probability by how wrong it was. The **Brier score** is the mean of (p − y)², the probability minus the truth (1 or 0), squared: 0 for perfect, and for a payment that was honest, a probability of 0.9 costs 0.81. For both, smaller is better, and a model that says the exam's share, 0.00128, for every payment scores log loss **0.00984** and Brier **0.001283**: a model whose probabilities are worth anything must beat that.

| Way | Mean probability | Log loss | Brier | Above 0.5 | Frauds among them | Precision | Recall |
|---|---|---|---|---|---|---|---|
| as it is | **0.00141** | **0.00301** | **0.000549** | **48** | 44 | 0.9167 | 0.5714 |
| weights balanced | 0.07881 | 0.10641 | 0.023879 | **1,650** | 70 | 0.0424 | 0.9091 |
| weight 10 | 0.00426 | 0.00515 | 0.000694 | 84 | 58 | 0.6905 | 0.7532 |
| under 1 in 50 | 0.01376 | 0.01714 | 0.002173 | 166 | 61 | 0.3675 | 0.7922 |
| under to 1:1 | 0.08729 | 0.12898 | 0.027867 | 1,800 | 69 | 0.0383 | 0.8961 |
| oversample (repeat) | 0.07852 | 0.10593 | 0.023795 | 1,661 | 70 | 0.0421 | 0.9091 |
| SMOTE | 0.07348 | 0.10320 | 0.023716 | 1,648 | 69 | 0.0419 | 0.8961 |

The plain model's mean probability, 0.00141, is close to the real share. The "balanced" model's is **0.0788, 61 times the real share**: it learned on data in which, by weight, half the payments were frauds, and it believes it. Its log loss, 0.106, is **ten times worse than saying 0.00128 for everybody**, although it ranks as well as the plain model. That is the lesson in one line: **ranking and probabilities are two different qualities**, and these cures trade the second away. Whether a probability of 0.7 means 7 in 10 is called calibration, and 'Is 70% really 70%? Calibration' measures and repairs it in general; this page repairs the one distortion that resampling and weighting cause on purpose (part 7).

And the "1,650 payments above 0.5, catching 70 frauds" that the two teams told Kenji about? Precision 0.042: 1,580 honest customers refused in 8 hours.

### 6. Threshold moving: the same point from the plain model

**Threshold moving** means keeping the model and changing the line above which you act. Every way, plain included, can be put at the same operating point. Recall 0.8 (62 of the 77 frauds), the highest threshold that reaches it (lab part 5):

| Way | Threshold | TP | FP | False alarms per fraud caught |
|---|---|---|---|---|
| as it is | **0.0473** | 62 | 44 | 0.71 |
| weights balanced | **0.9926** | 62 | 40 | 0.65 |
| weight 10 | 0.2797 | 62 | 53 | 0.85 |
| under 1 in 50 | 0.4766 | 62 | 108 | 1.74 |
| under to 1:1 | 0.9397 | 62 | 256 | 4.13 |
| oversample (repeat) | 0.9925 | 62 | 41 | 0.66 |
| SMOTE | 0.9952 | 62 | 47 | 0.76 |

The plain model gets there at **0.0473**, the "balanced" model at **0.9926**, with 44 and 40 false alarms. The thresholds are wildly different and the results nearly equal: the cure moved the numbers, and the threshold moves them back. Same for the "balanced" model's 1,650 flags at 0.5 (70 frauds, 1,580 honest): **the plain model's 1,650 highest** (threshold 0.0031) hold 67 frauds and 1,583 honest payments. Three frauds of 77 apart, inside the noise of part 4 on the exam (practice step 4 shows where the gap grows: at recall 0.91 the "balanced" model needs 1,371 false alarms, the plain model 2,563, the AP gain of part 4 seen at one point).

So **moving the threshold is often all you needed**: if the complaint is "too few payments above 0.5", the answer is a lower threshold, chosen by cost ('The threshold is a business decision'), not new training. Weighting is worth keeping only if it wins on ranking, measured on validation (part 4); and then you must also handle its probabilities (part 7).

### 7. The prior-shift correction

A **prior** is what you believe before seeing the example ('Likelihood and priors'); here, the share of frauds. A **prior shift** is a change in that share between two sets of data. Resampling and weighting make one on purpose: the training data says "1 in 12 is a fraud" (1 in 50 kept) or "half are frauds", the real payments say 1 in 778. The dataset's own paper, Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca Bontempi, *Calibrating Probability with Undersampling for Unbalanced Classification* (2015), gives the repair:

> p = β × p_s ÷ (β × p_s − p_s + 1)

Read it as "the corrected probability is beta times the resampled probability, divided by beta times the resampled probability, minus the resampled probability, plus one". p_s is the probability of the model trained on the resampled data; β (beta) is the share of honest payments kept (0.02 for 1 in 50); p is the probability on data with the real share of frauds. β = 1 (nothing dropped) gives p = p_s.

**Worked** for the model trained on 1 in 50 (β = 0.02), on a payment it gives p_s = 0.5: 0.02 × 0.5 = 0.01; 0.01 − 0.5 + 1 = 0.51; p = 0.01 ÷ 0.51 = **0.0196**. "A coin flip" in the resampled world is "about 1 in 51" in the real one. Other values (lab part 6): 0.1 → 0.0022, 0.9 → 0.1525, 0.99 → 0.6644.

**Why it is true, with odds.** Keeping every fraud and 1 in 50 honest payments makes frauds 50 times more common next to honest payments, for every kind of payment: the odds of fraud, p ÷ (1 − p), are multiplied by 1 ÷ β = 50. So the real odds are β times the model's odds: odds = β × p_s ÷ (1 − p_s). Turning odds back into a probability, p = odds ÷ (1 + odds), gives β p_s ÷ (1 − p_s + β p_s), the formula. Worked: p_s = 0.5 has odds 1; times 0.02 is 0.02; p = 0.02 ÷ 1.02 = 0.0196.

**For a logistic regression it is a shift of the bias.** The odds of a logistic regression are e^z, so multiplying them by β adds ln β to the score: corrected p = sigmoid(z + ln β), with ln 0.02 = −3.912. The lab checked the two on all 59,942 exam payments: the largest difference is **2.8e-15**, rounding noise. A shift of the score never changes the order, so the correction leaves ROC-AUC, AP and every operating point exactly as they were.

**The β of each way.** For undersampling it is the share kept. For weights it is w₀ ÷ w₁ (a weight of 10 acts like ten copies: β = 0.1; "balanced": 0.50092 ÷ 270.92 = 415 ÷ 224,450 = 0.001849, our `weight_beta()`). For oversampling to 1:1, 415 ÷ 224,450 too. For SMOTE the same number is a fair guess (its frauds are new points, not copies). Corrected (lab part 6):

| Way | β | Mean probability before → after | Log loss after | Brier after |
|---|---|---|---|---|
| as it is | 1 | 0.00141 → 0.00141 | 0.00301 | 0.000549 |
| weights balanced | 0.001849 | 0.07881 → **0.00187** | 0.00415 | 0.000701 |
| weight 10 | 0.1 | 0.00426 → 0.00132 | **0.00270** | **0.000496** |
| under 1 in 50 | 0.02 | 0.01376 → 0.00144 | 0.00372 | 0.000619 |
| under to 1:1 | 0.001849 | 0.08729 → 0.00249 | 0.00875 | 0.001441 |
| oversample (repeat) | 0.001849 | 0.07852 → 0.00186 | 0.00411 | 0.000697 |
| SMOTE | 0.001849 | 0.07348 → 0.00195 | 0.00448 | 0.000731 |

The "balanced" model's log loss falls from 0.106 to 0.0042, close to the plain model's 0.0030; its mean probability lands on **0.00187, the training share of frauds (0.00185)**: the correction gives back the world the model was trained in, not the exam's quieter 0.00128 (that second shift, between periods, is the subject of 'Is 70% really 70%? Calibration'). The repair is not perfect: the weighted line has a different direction (part 4), so its probabilities are spread differently, and only the weight of 10 ends up better than the plain model. The paper makes the same point: undersampling distorts the probabilities, and the correction must follow it.

### 8. What it does to money

A threshold chosen by cost uses the probabilities themselves. Made-up prices for Orbit Pay, set with Ada for this page: a missed fraud costs the stolen amount (the mean fraud in the training payments is €124.65, so **€125**), a blocked honest payment **€5** (a call to support and an annoyed customer), a blocked fraud and a payment let through nothing. The break-even of 'The threshold is a business decision' is 5 ÷ (5 + 125) = **0.0385**. Blocking nobody costs 77 × 125 = €9,625 on the exam (lab part 7):

| Decision | Blocked | Frauds | Honest | Cost | Saved |
|---|---|---|---|---|---|
| plain, at the break-even 0.0385 | 111 | 62 | 49 | €2,120 | **€7,505** |
| "balanced", raw, at the break-even | 25,209 | 77 | 25,132 | €125,660 | **−€116,035** |
| "balanced", raw, at 0.5 | 1,650 | 70 | 1,580 | €8,775 | €850 |
| "balanced", corrected, at the break-even | 163 | 63 | 100 | €2,250 | €7,375 |
| under 1 in 50, raw, at the break-even | 3,846 | 70 | 3,776 | €19,755 | −€10,130 |
| under 1 in 50, corrected, at the break-even | 134 | 61 | 73 | €2,365 | €7,260 |
| SMOTE, corrected, at the break-even | 181 | 63 | 118 | €2,340 | €7,285 |

The rule that saves €7,505 with the plain model **loses €116,035** with the "balanced" model's raw probabilities: they are 61 times too high, so it blocks 25,209 payments. Corrected, the same model saves €7,375. (Or, instead of correcting, move the line onto the model's own scale: the inverse of the correction, p_s = p ÷ (p + β (1 − p)), turns 0.0385 into 0.9558.) With hindsight (the exam's answers, an upper bound nobody can have in advance), the cheapest thresholds of the plain, "balanced", 1-in-50 and SMOTE models save €7,530, €7,550, €7,430 and €7,515: **the four rankings are worth the same money; only the scale of their numbers differs.** This is what Kenji's finance rules would hit.

### 9. What to do in practice, and when resampling helps

**First, in this order:**

- **Measure the right thing.** Precision, recall, the PR curve and average precision with the base rate next to it, not accuracy ('ROC or precision-recall?'). Report intervals: with 77 positives, ±0.09 of AP is noise.
- **Split carefully.** By time when the future is what you predict (as here). When you split at random or into folds, use a **stratified** split, which keeps the share of positives the same in every part, so that no fold ends up with 3 frauds or none ('An honest exam: validation').
- **Choose the threshold by cost**, on validation data ('The threshold is a business decision'). This alone answers "too few positives are flagged".
- **Get more positives and better features.** Nothing on this page creates information: SMOTE's frauds are guesses between real ones. A month more of frauds, or a feature such as "payments on this card in the last ten minutes", can change the ranking far more than +0.03 of AP.
- **Then try weights as a setting**, judged by AP on validation (part 4), and correct the probabilities (part 7) if anything uses them.

**When resampling does help:**

- **The model takes no weights.** scikit-learn's `KNeighborsClassifier` (k nearest neighbours) has no `class_weight` setting, and its `fit` takes no per-example weights either (checked with `inspect.signature` in scikit-learn 1.10; `MLPClassifier`, a small neural network, has no `class_weight` but its `fit` takes `sample_weight`). Resampling is then the way to tilt such a model.
- **Training time.** Undersampled data trains much faster: 0.023 s instead of 0.49 s here, and the gap matters for big models on billions of rows (people often keep 1 in 10 or 1 in 100 of the negatives, then correct with part 7). Oversampling costs: 3.7 s for twice the rows.
- **Very small data**, where a few hundred examples are all there is and the model would otherwise ignore the rare class: weights or SMOTE can help, measured as always.

**Focal loss** is a fourth way, used for deep networks that find objects in pictures (Tsung-Yi Lin and others, *Focal Loss for Dense Object Detection*, 2017):

> FL = −(1 − p_t)^γ × ln(p_t)

Read it as "the focal loss is minus one minus p_t, to the power gamma, times the natural log of p_t". p_t is the probability the model gave to the true class, γ (gamma) a setting, often 2. It is the log loss times (1 − p_t)^γ, which shrinks the loss of easy examples: with γ = 2, an honest payment given p_t = 0.9 costs (0.1)² × 0.105 = 0.00105 instead of 0.105, a hundred times less, while a hard one with p_t = 0.1 keeps (0.9)² × 2.303 = 1.87 of its 2.303. The thousands of easy honest payments stop drowning the few hard ones. It distorts probabilities too.

**For Kenji:** "Neither team's model catches more frauds because of the trick: at the same number of blocked payments, our plain model catches 67 where theirs catch 70, inside the noise. The tricks mainly multiply the probabilities (the weighted model's average is 61 times the real share), which would make our finance rule block 25,209 payments in 8 hours and lose €116,035. Weighting the frauds is a fair setting to try: in one earlier period it improved average precision by 0.13, on the exam by nothing measurable. If a team uses it, the platform must correct the probabilities with p = β × p_s ÷ (β × p_s − p_s + 1) and choose the threshold by cost on validation; undersampling to half and half loses half the average precision."

### Key terms

| Term | Meaning |
|---|---|
| **Class imbalance** | One class is far rarer than the other in the data (415 frauds among 224,865 training payments, one in 542) |
| **Class weight** | How much one example of a class counts in the loss; a weight of 10 on frauds acts like ten copies of every fraud |
| **Balanced class weights** | scikit-learn's `class_weight="balanced"`: w_c = n ÷ (2 × n_c), so each class weighs half the loss (270.92 for a fraud, 0.50092 for an honest payment) |
| **Undersampling** | Training on a random part of the common class and all of the rare class (1 in 50 honest payments: 4,904 rows); fast, throws information away |
| **Oversampling** | Repeating examples of the rare class (at random, with replacement) until it is more common; for the loss, the same as a class weight |
| **SMOTE** | Synthetic Minority Over-sampling Technique: new rare examples x_i + u × (x_j − x_i) on the line between a rare example and one of its k nearest rare neighbours (k = 5); in the library imbalanced-learn |
| **Prior shift** | A change in the share of positives between two sets of data; resampling and weighting make one on purpose |
| **Prior-shift correction** | p = β × p_s ÷ (β × p_s − p_s + 1) (Dal Pozzolo and others, 2015): maps the probability of a model trained on resampled data back to the real share; for a logistic regression, adding ln β to the score |
| **Threshold moving** | Keeping the model and changing the line above which you act; reaches the same operating point as weighting (recall 0.8 at 0.0473 for the plain model, 0.9926 for the "balanced" one) |
| **Focal loss** | −(1 − p_t)^γ × ln(p_t): a log loss that shrinks the loss of easy examples, used in deep networks for rare objects |

### Common mistakes

- "Fixing" the imbalance because few examples pass 0.5. Lower the threshold instead: the plain model reaches recall 0.8 at 0.0473 with 44 false alarms, the weighted one at 0.9926 with 40.
- Using the probabilities of a weighted or resampled model as if they were real chances. The "balanced" model averages 0.079 for a share of 0.00128, and a cost rule on it lost €116,035 instead of saving €7,505. Correct them first.
- Resampling the exam or the validation data. Resample only the training data; measure on data with the real share, or precision and AP will look far better than they will be.
- Resampling before the split, or SMOTE on all the data: made-up frauds built from exam frauds leak the exam into training ('Leakage: when the answer hides in the data').
- Reading +0.02 of AP on 77 positives as progress. On the exam that gain was inside its paired interval; only a gain that comes back on another period, as weighting's +0.13 on hours 32 to 40, is worth acting on.
- Undersampling to 1:1 by default. It threw away 99.8% of the honest payments and halved the AP (0.37), with results that changed a lot from seed to seed (0.31 to 0.59).
- Running SMOTE on unscaled inputs: the distances, and so the neighbours, are then decided by `Amount` alone.
- Expecting SMOTE to add information. Its points are guesses on lines between real frauds; here it did no better than repeating them.
- Forgetting that weights and oversampling are the same for the loss: trying both is trying one idea twice.

### Read more

- scikit-learn documentation, [*LogisticRegression*](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) (the `class_weight` parameter) and [*compute_class_weight*](https://scikit-learn.org/stable/modules/generated/sklearn.utils.class_weight.compute_class_weight.html) (the "balanced" formula, and its source, King and Zeng, *Logistic Regression in Rare Events Data*, 2001); the user guide, [*Tuning the decision threshold for class prediction*](https://scikit-learn.org/stable/modules/classification_threshold.html), and the example [*Post-tuning the decision threshold for cost-sensitive learning*](https://scikit-learn.org/stable/auto_examples/model_selection/plot_cost_sensitive_learning.html).
- [imbalanced-learn](https://imbalanced-learn.org/stable/), the library of resampling methods, and its [*SMOTE*](https://imbalanced-learn.org/stable/references/generated/imblearn.over_sampling.SMOTE.html) page.
- Nitesh V. Chawla, Kevin W. Bowyer, Lawrence O. Hall and W. Philip Kegelmeyer, [*SMOTE: Synthetic Minority Over-sampling Technique*](https://www.jair.org/index.php/jair/article/view/10302), Journal of Artificial Intelligence Research 16, 2002.
- Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca Bontempi, *Calibrating Probability with Undersampling for Unbalanced Classification*, IEEE Symposium on Computational Intelligence and Data Mining (CIDM), 2015: the correction of part 7, from the team that published Orbit Pay's dataset.
- Tsung-Yi Lin, Priya Goyal, Ross Girshick, Kaiming He and Piotr Dollár, [*Focal Loss for Dense Object Detection*](https://arxiv.org/abs/1708.02002), ICCV 2017.
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012): what leakage is and how to find it. Resampling before the split lets information from the exam reach the training data, which is leakage in the sense of the paper.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card and no database are needed. The fraud data must be downloaded once, as in 'ROC or precision-recall?' (`data/raw/creditcard/dataset_1597.pq`, 73 MB; the command is at the top of [`src/orbit/models/fraud/data.py`](../../src/orbit/models/fraud/data.py)).

This is a **Lab** iteration: you run an experiment and read it. The script is [`labs/098-rare-classes/rare_classes.py`](../../labs/098-rare-classes/rare_classes.py) (the folder of this iteration's experiment). It uses one new product file, [`src/orbit/models/fraud/imbalance.py`](../../src/orbit/models/fraud/imbalance.py): `balanced_weights()`, `undersample()`, `correct_prior()` and `weight_beta()`, the pieces Orbit Pay keeps from this page (the product side of the fraud model, next to the loader and the plain model of 'ROC or precision-recall?').

### 1. Run the lab (4 min)

```bash
uv run python labs/098-rare-classes/rare_classes.py
```

It takes about five minutes, most of it the two bootstraps; open the file while it runs. Its top lists the nine parts and explains every word (**class weight**, **undersampling**, **oversampling**, **SMOTE**, **beta**, **log loss**, **Brier score**). What it printed on our server (shortened; the full output is in [`results.md`](../../labs/098-rare-classes/results.md)):

```
1. The training payments and the weights that class_weight='balanced' computes
   weight of a fraud      n / (2 x n_1) = 224,865 / (2 x 415) = 270.92
   weight of a legitimate n / (2 x n_0) = 224,865 / (2 x 224,450) = 0.50092
   one fraud counts like 540.8 legitimate payments (= n_0 / n_1); beta = w_0 / w_1 = 0.001849

3. The ranking on the exam: bootstrap draws (seed 0), the same draws for every way
   way                     AP      95% interval   minus plain (paired 95%)   share of draws better
   as it is                0.7436  0.6517-0.8329
   weights balanced        0.7664  0.6616-0.8643  +0.0228 (-0.0235 to +0.0721)   0.82
   under to 1:1            0.3672  0.2755-0.4933  -0.3764 (-0.4459 to -0.2838)   0.00
   SMOTE                   0.7740  0.6721-0.8685  +0.0305 (-0.0133 to +0.0768)   0.92

4. The probabilities on the exam
   way                     mean p     log loss  (ours)    Brier      (ours)      > 0.5  frauds among them
   as it is                0.00141  0.00301  (0.00301)  0.000549 (0.000549)      48      44
   weights balanced        0.07881  0.10641  (0.10641)  0.023879 (0.023879)   1,650      70

5. Moving the threshold: the same operating point from every way
   as it is                0.047306   62   44  0.71
   weights balanced        0.992595   62   40  0.65

6. The prior-shift correction p = beta x p_s / (beta x p_s - p_s + 1)
   worked: under 1 in 50, beta = 0.020000; p_s = 0.5 -> 0.0200 x 0.5 / (0.0200 x 0.5 - 0.5 + 1) = 0.0196
   check: the same as adding ln(beta) = -3.9120 to the model's score; largest difference on the exam 2.8e-15

7. A threshold chosen by cost (prices with Ada, euros per payment)
   as it is, at the break-even               111     62     49   2,120   7,505
   balanced, at the break-even            25,209     77  25,132  125,660  -116,035
   balanced, corrected, at break-even        163     63    100   2,250   7,375
```

What to look at:

- **Parts 1 and 2:** the weights by hand equal scikit-learn's; the rows and training time of each way (undersampling about 20 times faster, oversampling about 7 times slower; the times are medians of three runs, and they move with the load of the shared server, from 0.45 to 2.1 s for the plain model).
- **Parts 3, 8 and 9:** the ranking with its paired intervals: ROC-AUC never moves beyond noise; AP ties on the exam, gains 0.13 for weighting on hours 32 to 40, and falls with undersampling, more or less depending on the seed.
- **Parts 4 and 5:** the probabilities pushed up (mean, log loss, Brier, the count above 0.5) and the same recall 0.8 reached at very different thresholds.
- **Parts 6 and 7:** the correction, its check, and what it is worth in euros.

We ran it three times: every number was the same except the timings (every random step has a fixed seed).

### 2. The "balanced" weights by hand (1 min)

On paper: with 224,450 honest payments and 415 frauds, compute n ÷ (2 × n_c) for each class, and their ratio. Then check (paste into the terminal as one command):

```bash
uv run python -c "
import numpy as np
from sklearn.utils.class_weight import compute_class_weight
from orbit.models.fraud.data import LABEL, load_payments, split_by_time
from orbit.models.fraud.imbalance import balanced_weights
train, _ = split_by_time(load_payments())
y = train[LABEL].to_numpy()  # 0 = honest, 1 = fraud
w = balanced_weights(y)  # n / (2 x count of the class)
print('counts', np.bincount(y), ' ours', round(w[0], 5), round(w[1], 2), ' ratio', round(w[1] / w[0], 1))
print('scikit-learn', compute_class_weight('balanced', classes=np.array([0, 1]), y=y).round(5))
"
```

It printed:

```
counts [224450    415]  ours 0.50092 270.92  ratio 540.8
scikit-learn [  0.50092 270.92169]
```

### 3. The correction by hand (2 min)

On paper first: a model trained on every fraud and 1 in 10 honest payments (β = 0.1) gives a payment p_s = 0.8. What is p = β × p_s ÷ (β × p_s − p_s + 1)? Then train such a model (seed 1, another draw than the lab's) and correct all its exam probabilities:

```bash
uv run python -c "
from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
from orbit.models.fraud.imbalance import correct_prior, undersample
from orbit.models.fraud.model import build_pipeline, fraud_probability
train, exam = split_by_time(load_payments())
y = train[LABEL].to_numpy()
rows, beta = undersample(y, keep=0.1, seed=1)  # every fraud, 1 in 10 honest payments
model = build_pipeline().fit(train[FEATURES].iloc[rows], y[rows])
p_s = fraud_probability(model, exam)  # probabilities in the 'more frauds' world
p = correct_prior(p_s, beta)  # back to the real share of frauds
print(f'beta {beta:.4f}; mean before {p_s.mean():.5f}, after {p.mean():.5f}; exam share {exam[LABEL].mean():.5f}')
print('above 0.5 before', (p_s > 0.5).sum(), ' after', (p > 0.5).sum())
"
```

On our server, in about 5 seconds:

```
beta 0.1000; mean before 0.00433, after 0.00137; exam share 0.00128
above 0.5 before 92  after 66
```

Say in one sentence why fewer payments pass 0.5 after the correction, while the order of the payments has not changed at all.

### 4. Move the threshold instead (2 min)

The "balanced" model at 0.5 catches 70 of the 77 frauds. Which threshold does the plain model need for the same recall, and how many false alarms does each pay?

```bash
uv run python -c "
from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
from orbit.models.fraud.model import build_pipeline, fraud_probability
from scratch.metrics.pr import point_at_recall
train, exam = split_by_time(load_payments())
y = exam[LABEL].to_numpy()
fit = lambda w: build_pipeline(class_weight=w).fit(train[FEATURES], train[LABEL])
plain, bal = fraud_probability(fit(None), exam), fraud_probability(fit('balanced'), exam)
print('balanced at 0.5:', int(((bal > 0.5) & (y == 1)).sum()), 'frauds,', int(((bal > 0.5) & (y == 0)).sum()), 'false alarms')
for target in (0.8, 70 / 77):  # recall 0.8, and the balanced model's recall at 0.5
    a, b = point_at_recall(y, plain, target), point_at_recall(y, bal, target)
    print(f'recall {target:.3f}: plain at {a.threshold:.5f} ({a.fp} false alarms), balanced at {b.threshold:.5f} ({b.fp})')
"
```

On our server, in about 10 seconds:

```
balanced at 0.5: 70 frauds, 1580 false alarms
recall 0.800: plain at 0.04731 (44 false alarms), balanced at 0.99260 (40)
recall 0.909: plain at 0.00226 (2563 false alarms), balanced at 0.53905 (1371)
```

At recall 0.8 the two models are the same model with different numbers. At recall 0.91 the "balanced" one pays about half the false alarms: there its line, turned towards the frauds, ranks the hard frauds better. That is the AP difference of the table in theory part 4, seen at one point, and it is why weights are a setting to judge on validation, not a cure to apply or refuse by habit.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_fraud_imbalance.py tests/test_fraud_data.py
```

[`tests/test_fraud_imbalance.py`](../../tests/test_fraud_imbalance.py) checks `balanced_weights()` against scikit-learn's `compute_class_weight` on the page's counts, that `undersample()` keeps every fraud and the right share with a repeatable seed, the worked example of `correct_prior()` (0.5 → 0.0196 at β = 0.02), that it equals adding ln β to the score and keeps the order, `weight_beta()`, and, on 100,000 made-up payments, that the correction brings an undersampled logistic regression back near the full-data probabilities. No download needed. On ours: `23 passed` in a few seconds.

### What you built

- Three product helpers for rare frauds, with tests: `balanced_weights()`, `undersample()`, `correct_prior()` and `weight_beta()` in [`src/orbit/models/fraud/imbalance.py`](../../src/orbit/models/fraud/imbalance.py), tested in [`tests/test_fraud_imbalance.py`](../../tests/test_fraud_imbalance.py)
- A lab that trains the fraud model seven ways (as it is, two weights, two undersamplings, random oversampling, SMOTE by hand), compares ranking and probabilities with paired bootstraps on two periods, moves the threshold, corrects the probabilities and prices the decisions: [`labs/098-rare-classes/rare_classes.py`](../../labs/098-rare-classes/rare_classes.py), with every number in [`results.md`](../../labs/098-rare-classes/results.md)
- An answer for Kenji: the tricks mainly multiply the probabilities (61 times for "balanced"); the plain model with a lower threshold reaches the same operating point; weighting is a setting worth judging on validation (+0.13 AP in one period, nothing measurable on the exam); undersampling to 1:1 halves AP; whatever is used, correct the probabilities before any cost rule and choose the threshold by cost.

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **class weight** is how much one example of a class counts in the loss; **undersampling** drops examples of the common class, **oversampling** repeats (or, with **SMOTE**, makes up) examples of the rare class; **β** (beta) is the share of honest payments kept, or w₀ ÷ w₁ for weights; **AP** is average precision; the exam has 77 frauds among 59,942 payments (0.128%).

**1.** The training payments hold 224,865 payments, 415 of them frauds. What weight does `class_weight="balanced"`, n ÷ (2 × n_c), give a fraud?

- A. 0.50
- B. 2.00
- C. 270.92
- D. 540.8

**Your answer:**

**2.** The "balanced" model flags 1,650 exam payments above 0.5 (70 frauds), the plain model 48 (44 frauds). Why?

- A. Weighting made the model learn as if frauds were half of the payments, so every probability moved up; the ranking barely changed: the plain model's own 1,650 highest hold 67 frauds
- B. The weighted model discovered 1,600 frauds that the plain model cannot see
- C. Weighting broke the model, and its flags are random
- D. The exam payments are different for the two models

**Your answer:**

**3.** A model trained with a weight of 10 on frauds (β = w₀ ÷ w₁ = 0.1) gives a payment p_s = 0.5. With p = β × p_s ÷ (β × p_s − p_s + 1), what is the corrected probability?

- A. 0.0500
- B. 0.0526
- C. 0.0909
- D. 0.1000

**Your answer:**

**4.** SMOTE starts from a fraud at 2 (in one column, in spreads) whose chosen neighbour is at 6, and draws u = 0.25. Where is the new fraud, x_i + u × (x_j − x_i)?

- A. 1.5
- B. 2.25
- C. 2.5
- D. 3

**Your answer:**

**5.** Undersampling to 1:1 (all 415 frauds, 415 honest payments) gave AP 0.3672 on the exam, against 0.7436 for the plain model, and between 0.31 and 0.59 over ten seeds. Why so much worse?

- A. It threw away 99.8% of the honest payments, so the model never saw most kinds of honest payment and confuses many of them with frauds at the top of the list; which 415 were kept is luck, hence the spread over seeds
- B. Balanced training data always halves average precision
- C. Average precision cannot be computed for a model trained on balanced data
- D. The exam was undersampled too

**Your answer:**

**6.** The break-even rule (block above 0.0385) saves €7,505 with the plain model, but blocks 25,209 payments and loses €116,035 with the "balanced" model's probabilities. What is the repair?

- A. Correct the probabilities with β = 0.001849 first (then the rule saves €7,375), or move the line onto that model's own scale (0.9558)
- B. Use a lower price for a blocked payment
- C. Retrain the "balanced" model with SMOTE
- D. Nothing: the "balanced" model ranks badly and must be dropped

**Your answer:**

**7.** Which advantage of undersampling did the lab measure?

- A. A higher average precision than the plain model on both periods
- B. Probabilities that need no correction
- C. No need to choose a threshold
- D. Faster training: 4,904 rows trained in about 0.023 s, against 0.49 s for all 224,865

**Your answer:**

**8.** On the exam, the "balanced" model's AP minus the plain model's was +0.0228, with a paired 95% interval of −0.0235 to +0.0721, better in 82% of the draws. What is the right reading?

- A. A real gain: it was better in most draws
- B. Not shown: the interval holds 0, so with 77 frauds the gain may be luck (on another period, weighting did show a real +0.13)
- C. The "balanced" model is worse
- D. AP cannot compare two models

**Your answer:**

**9.** Saying 0.00128 (the exam's share of frauds) for every payment scores log loss 0.00984. The "balanced" model scores 0.106, although its ROC-AUC is 0.9866. What does that show?

- A. The "balanced" model ranks worse than a constant
- B. Ranking and probabilities are different qualities: it orders payments well, but its numbers are about 61 times too high, so as probabilities they are worse than knowing only the share of frauds
- C. Log loss does not work when one class is rare
- D. A lower log loss always means more frauds caught

**Your answer:**

**10.** A colleague asks how to handle a dataset with 1% positives. Which plan matches what the lab found?

- A. SMOTE until the classes are equal, then use the threshold 0.5
- B. Undersample to 1:1 and report accuracy
- C. Report ROC-AUC alone, since it does not depend on the share of positives
- D. Keep all the data, split carefully, measure with precision-recall and AP, choose the threshold by cost on validation; try class weights as a setting judged on validation, and correct the probabilities if you weight or resample

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Class imbalance:** one class is much rarer than the other (frauds, one payment in 542 in our training data).
- **Class weight, resampling:** making the rare class count more in the loss, or changing the training data (dropping common examples, repeating or making up rare ones).
- **Threshold:** the probability above which the model's answer is yes.

### Machine learning engineering

**1. How do you handle a dataset in which only 1% of the examples are positive?**

*Metrics first, split, threshold by cost; then data and features; weights or resampling as settings; the probabilities they break and the correction.*

**2. What does `class_weight="balanced"` do, and what happens to the predicted probabilities?**

*The formula and its numbers; half the loss per class; probabilities pushed up; ranking; β = w₀ ÷ w₁.*

**3. What is SMOTE? When would you use it, and when not?**

*The interpolation formula, scaled inputs, k = 5; what it cannot add; leakage; models without weights.*

**4. You trained on undersampled data. How do you get honest probabilities back?**

*The formula, the odds argument, the bias shift for a logistic regression, the check.*

**5. Why is moving the threshold often enough?**

*Same operating point, different numbers; the cost rule; when weights still change the ranking.*

**6. When does resampling really help?**

*No weights in the model, training speed, very small data; never on the exam.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two, which ask the same thing:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 301 · ML 119 | How do you handle class imbalance: which metrics, class weights, resampling, or moving the threshold? | Theory parts 1 to 9 (above all 4 to 7 and 9), practice steps 1, 3 and 4, and the model answers of interview questions 1, 2, 5 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 098 | [Rare classes](phase-09-measuring-models/098-rare-classes.md) | Lab | 7/10 | 9/10 | 2027-04-16 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 1 of the practice (put the next free number in the first column):

```
| N | 098 · Rare classes | Orbit Pay's fraud model (StandardScaler + LogisticRegression, alpha=1.0) trained seven ways on the first 40 hours (224,865 payments, 415 frauds) and scored on the exam (59,942 payments, 77 frauds) | AP: plain 0.7436; "balanced" weights 0.7664 (paired difference −0.024 to +0.072); SMOTE 0.7740; undersampled to 1:1 0.3672; on hours 32 to 40, weighting +0.13 AP (+0.06 to +0.22) | mean probability plain 0.00141, "balanced" 0.0788 for a share of 0.00128 (0.00187 after the prior-shift correction); recall 0.8 at threshold 0.0473 (44 false alarms) plain, 0.9926 (40) "balanced"; break-even rule: plain +€7,505, "balanced" raw −€116,035, corrected +€7,375; training 0.49 s plain, 0.023 s undersampled 1 in 50 | `uv run python labs/098-rare-classes/rare_classes.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The downloaded data stays out: `data/` is ignored by git.

```bash
git status
git add -A
git commit -m "Iteration 098: rare classes"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'ROC or precision-recall?', theory part 6: at recall 0.8 the threshold 0.0473 gives TP 62 and FP 44, precision 0.5849. 62 ÷ (62 + 44) = 62 ÷ 106 = 0.585. This page reaches the same point from every way of training and compares the false alarms.
*Why not the others:* A: 0.0013 is the base rate, the precision of a random list. B: 0.415 is 44 ÷ 106, the share of false alarms, one minus precision. C: 0.5 is no count of this point.

**2. B.** Taught in 'ROC or precision-recall?', theory part 2: "With n = 224,865 payments the price is tiny: with alpha=0, the plain model, the exam scores barely move (ROC-AUC 0.9781, average precision 0.7415)". On this page the same price grows 270 times in relative size on the 830 payments of the 1:1 undersampling, one more thing that changes when you throw data away.
*Why not the others:* A: alpha=0 is "no price"; 1.0 is the default price. C: scaling puts the columns on one size; the price is added to the loss during training. D: the price is on all 29 weights.

**3. A.** Taught in 'ROC or precision-recall?', theory part 9: "do not read a model 'improving AP from 0.74 to 0.76' as progress; compare two models on the same draws (the paired bootstrap of 'Is the difference real?')". This page does exactly that for every way of training.
*Why not the others:* B: a gain of 0.02 on 77 frauds can be luck. C: overlapping intervals of two models do not settle it; the paired interval of the difference is far narrower, because the luck of the draw cancels. D: ROC-AUC moves too, and it answers another question.

**4. C.** Taught in 'ROC or precision-recall?', theory part 5 and its common mistakes: "Computing AP from yes/no answers (`predict()`) instead of scores (`predict_proba()[:, 1]`)". The yes/no answers at 0.5 gave AP 0.5244 against 0.7436 for the probabilities. On this page `fraud_probability()` gives that column.
*Why not the others:* A: yes/no answers throw away the order inside each group. B: the labels are the truth, not a score. D: weights are not one score per example.

**5. D.** Taught in 'The threshold is a business decision', theory part 6: "a threshold computed from probabilities assumes they are calibrated". On this page the weighted model's probabilities are 61 times too high, and the same rule loses €116,035.
*Why not the others:* A: the rule holds for any share of positives, if the probabilities are right. B: ROC-AUC says nothing about the size of the numbers. C: a line is never chosen on the exam.

**6. C.** Taught in 'The threshold is a business decision', theory parts 3 and 7: the last row "looks at the exam's answers to find the cheapest line: it is hindsight, a number nobody could have had in advance", and "Never choose on the exam". This page uses hindsight only as an upper bound, to compare rankings.
*Why not the others:* A: being above the break-even is not a reason. B: savings are measured on the exam, after choosing on validation. D: ties do not matter here.

**7. B.** Taught in 'ROC-AUC by hand', theory part 8: "Any change that keeps the order of the scores keeps every pair won or lost, so the AUC cannot move" (a monotone transform); halving every probability left the AUC at 0.734282 while the log loss moved. ROC-AUC depends only on which payment comes before which. On this page the prior-shift correction is such a change of the numbers: ROC-AUC and AP stay, the log loss improves.
*Why not the others:* A and C: the size of the numbers does not enter ROC-AUC. D: 0.5 is a coin; the order is kept.

**8. D.** Taught in 'Precision and recall', theory part 7: "in counts it is (1 + β²) TP ÷ ((1 + β²) TP + β² FN + FP): for F2, a miss weighs 4 times as much as a false alarm in the bottom". β² = 2² = 4. A class weight does the same inside the loss during training.
*Why not the others:* A: 0.5 would be F0.5's β, not a weight. B: 1 is F1, where a miss and a false alarm weigh the same. C: 2 is β itself; the weight is β squared.

**9. A.** Taught in 'What the weights mean', theory parts 1 and 2: odds = p ÷ (1 − p), and back, p = odds ÷ (1 + odds); a weight multiplies the odds, never the probability. Here the odds are 0.2 ÷ 0.8 = 0.25; times 0.5 they are 0.125; the probability is 0.125 ÷ 1.125 = 0.111. The prior-shift correction of this page is exactly this: it multiplies every payment's odds by β.
*Why not the others:* B: 0.125 is the new odds, not the probability. C: 0.2 is the probability before. D: 0.25 is the odds before.

**10. C.** Taught in 'Randomness you can repeat', theory part 2: the seed is the first state of the generator, so the same seed gives the same numbers, which is what makes a result reproducible; and part 7 measured how far a score moves from seed to seed (30 seeds). On this page undersampling 1 in 50 gave AP 0.666 to 0.763 over seeds 0 to 9.
*Why not the others:* A: no seed is better; each is one draw. B: that is no seed at all. D: a seed fixes the draw; it does not remove the luck of which draw it is.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** 224,865 ÷ (2 × 415) = 224,865 ÷ 830 = 270.92. The honest payments get 224,865 ÷ 448,900 = 0.50092, and each class then weighs half the loss.
*Why not the others:* A: 0.50 is the weight of an honest payment. B: 2 is the number of classes. D: 540.8 is the ratio of the two weights, n₀ ÷ n₁.

**2. A.** With "balanced" weights each class weighs half the loss, so the model learns as if half the payments were frauds, and its probabilities average 0.0788 instead of 0.0014. The order changed little: the plain model's 1,650 highest hold 67 frauds against 70, and at recall 0.8 the two need 44 and 40 false alarms.
*Why not the others:* B: the plain model sees the same 70 frauds near the top; it gives them smaller numbers. C: the flags are not random; their ROC-AUC is 0.9866. D: both models scored the same exam.

**3. C.** 0.1 × 0.5 = 0.05; 0.05 − 0.5 + 1 = 0.55; p = 0.05 ÷ 0.55 = 0.0909. In odds: 0.5 is odds 1, times 0.1 is 0.1, and 0.1 ÷ 1.1 = 0.0909.
*Why not the others:* A: 0.05 is β × p_s, the top alone. B: 0.0526 is 0.05 ÷ 0.95, a wrong bottom. D: 0.1 is β itself.

**4. D.** The step to the neighbour is 6 − 2 = 4; a quarter of it is 1; the new fraud is 2 + 1 = 3, a quarter of the way from the start.
*Why not the others:* A: 1.5 is u × x_j, forgetting the start. B: 2.25 is x_i + u, forgetting the step. C: 2.5 has no meaning here.

**5. A.** 415 honest payments are 0.2% of 224,450: the model never sees most kinds of honest payment, so at the top of the list many honest payments look like frauds to it, and AP falls. Which 415 were kept changes the result a lot: 0.31 to 0.59 over ten seeds. ROC-AUC barely moved, because the far bigger middle of the list is still ordered well.
*Why not the others:* B: weighting and oversampling also train "as if balanced" and kept their AP. C: AP is computed on the exam's scores, whatever the training data. D: the exam is never resampled.

**6. A.** The rule assumes calibrated probabilities. The "balanced" model's are about 61 times too high; corrected with β = 415 ÷ 224,450 = 0.001849 they are back on the real scale and the rule blocks 163 payments and saves €7,375. Moving the line instead: 0.0385 ÷ (0.0385 + 0.001849 × 0.9615) = 0.9558.
*Why not the others:* B: the prices are not the problem. C: SMOTE pushes the probabilities up as much. D: its ranking is as good as the plain model's (hindsight savings €7,550 against €7,530).

**7. D.** 4,904 rows instead of 224,865 trained about 20 times faster (0.023 s against 0.49 s); on huge data this is the main reason to undersample, and the correction of part 7 repairs the probabilities afterwards.
*Why not the others:* A: undersampling lost AP on both periods (−0.066 and −0.125). B: its mean probability was 0.0138 against a share of 0.0013. C: a threshold must still be chosen.

**8. B.** A paired interval that holds 0 means the data cannot tell the two apart; 82% of draws better is not enough. On hours 32 to 40, weighting gained +0.13 with an interval of +0.06 to +0.22: a real gain there. So weighting is a setting to judge on validation.
*Why not the others:* A: a share of draws better below 97.5% leaves 0 inside the 95% interval. C: the difference is positive, but not proven. D: AP compares models on the same exam, with the paired bootstrap.

**9. B.** ROC-AUC uses only the order; log loss uses the values. The "balanced" model's mean probability is 0.0788 for a share of 0.00128: each honest payment gets a far too large number and pays for it in log loss. Corrected, its log loss falls to 0.0042.
*Why not the others:* A: a constant has ROC-AUC 0.5; the model's is 0.9866. C: log loss works; it shows exactly this distortion. D: the plain model has a lower log loss and catches the same frauds at the same false alarms.

**10. D.** The lab's findings in order: the metric (AP, not accuracy), the split (by time, or stratified), the threshold by cost on validation, weights as a setting judged on validation (+0.13 in one period, nothing on the exam), and the correction whenever weights or resampling are used.
*Why not the others:* A: SMOTE pushes probabilities up, so 0.5 flags 1,648 payments with precision 0.042. B: 1:1 halved AP, and accuracy hides the rare class. C: ROC-AUC barely moved while AP and the money moved a lot.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you handle a dataset in which only 1% of the examples are positive?

- **Measure right:** not accuracy (99% for "always no"); **precision, recall, the PR curve, average precision** with the **base rate** next to it, plus one **operating point** chosen by cost; **bootstrap intervals**, because 1% of a small set is few positives (our exam: 77 frauds, AP ±0.09).
- **Split right:** by time if you predict the future; otherwise **stratified** splits and folds, so every part holds positives. **Never resample the validation or test data.**
- **Threshold by cost** on validation: probability ≥ C_FP ÷ (C_FP + C_FN) if calibrated, or a sweep of thresholds. This alone fixes "the model never says yes": our plain fraud model flags 48 payments above 0.5, and reaches recall 0.8 at 0.047 with 44 false alarms.
- **More signal:** more positive examples, better features (velocity of payments per card, device, history). Resampling creates no information.
- **Then, as settings judged on validation by AP:** **class weights** (`class_weight`), **random over/undersampling**, **SMOTE**, **focal loss**. On our data: weights ≈ oversampling; +0.02 AP on the exam (noise), +0.13 on another period (real); undersampling to 1:1 lost half the AP.
- **Fix the probabilities** if anything uses them: weighting or resampling multiplies the odds by 1/β; correct with **p = β p_s / (β p_s − p_s + 1)** (Dal Pozzolo et al., 2015), or recalibrate on validation.
- **Resampling earns its place** when the model takes no weights, when the data is huge (undersample negatives for speed: about 20× faster here, then correct), or when the data is tiny.

#### 2. What does `class_weight="balanced"` do, and what happens to the predicted probabilities?

- **Formula:** w_c = n / (n_classes · n_c). Ours: fraud 224,865 / (2·415) = **270.92**, honest 224,865 / (2·224,450) = **0.50092**; each class sums to n/2, so the weighted loss treats the classes as **equally frequent**; one fraud counts like n₀/n₁ = 540.8 negatives. Equivalent, for the loss, to oversampling positives 541×.
- **Probabilities:** the model learns the **weighted prior** (50%): mean predicted probability 0.0788 vs a true 0.00128 (61× too high); log loss 0.106 vs 0.003 for the unweighted model, worse than a constant (0.0098); 1,650 payments above 0.5 instead of 48.
- **Ranking:** for a well-specified model, weighting mostly shifts the **intercept** by ln(w₁/w₀); a misspecified linear model also turns its weights (cosine 0.61 with the plain weights here), which can help or not (ROC-AUC within noise; AP +0.02 to +0.13).
- **Repair:** prior-shift correction with β = w₀/w₁ (0.001849), or move the threshold (the plain model's recall-0.8 threshold 0.047 corresponds to 0.993 for the weighted one).

#### 3. What is SMOTE? When would you use it, and when not?

- **SMOTE** (Chawla et al., 2002): for each synthetic example, pick a minority example x_i, one of its **k = 5 nearest minority neighbours** x_j, and u ~ U(0, 1): **x_new = x_i + u (x_j − x_i)**. Needs **scaled** features (distances), numeric features (variants exist for categories: SMOTE-NC). In Python: `imblearn.over_sampling.SMOTE` (imbalanced-learn), ideally inside an `imblearn` pipeline so it runs only on training folds.

```python
import numpy as np


def smote(points, n_new, k=5, seed=0):
    rng = np.random.default_rng(seed)
    d = ((points[:, None, :] - points[None, :, :]) ** 2).sum(axis=2)
    np.fill_diagonal(d, np.inf)
    neighbours = np.argsort(d, axis=1)[:, :k]
    i = rng.integers(0, len(points), n_new)
    j = neighbours[i, rng.integers(0, k, n_new)]
    u = rng.random((n_new, 1))
    return points[i] + u * (points[j] - points[i])
```

- **Not:** as a default fix for "few predictions above 0.5" (it distorts probabilities exactly like weights: mean 0.073 vs 0.0013); before the split (synthetic points built from test positives = **leakage**); when the model accepts weights (ours: SMOTE AP 0.774 vs weights 0.766 vs plain 0.744, all within noise on the exam); with noisy minority points (it interpolates noise) or high dimensions (neighbours become meaningless).
- **Maybe:** models without sample weights, very small data; always judged on untouched validation data, with probabilities corrected or recalibrated.

#### 4. You trained on undersampled data. How do you get honest probabilities back?

- Keeping all positives and a fraction **β** of negatives multiplies the odds of positive by 1/β for every x (assuming the sampling depends only on the class). So **odds = β · odds_s**, i.e. **p = β p_s / (β p_s − p_s + 1)** (Dal Pozzolo, Caelen, Johnson, Bontempi, CIDM 2015).
- **Worked:** β = 0.02, p_s = 0.5 → 0.01 / 0.51 = **0.0196**.
- For a **logistic regression**, the same as adding **ln β** to the logit (intercept): we checked on 59,942 payments, max difference 2.8e-15. Monotone, so AUC/AP unchanged.
- Our numbers: mean probability 0.0138 → 0.00144 (1 in 50); for "balanced" weights (β = w₀/w₁) 0.0788 → 0.00187 = the **training** prior. It does not fix a shift between training and production (exam 0.00128): for that, **recalibrate** on recent data (Platt, isotonic).

#### 5. Why is moving the threshold often enough?

- Weighting/resampling mostly **rescales** the scores (odds × 1/β); the order of examples changes little. Any operating point of the reweighted model is then reachable by the plain model with a **lower threshold**: recall 0.8 at 0.0473 (44 FP) plain vs 0.9926 (40 FP) balanced; "balanced at 0.5" = 1,650 flags with 70 frauds vs plain's top 1,650 with 67.
- The threshold should come from **costs** on validation anyway (break-even C_FP/(C_FP+C_FN) for calibrated scores): with plain probabilities the rule saved €7,505; with the weighted model's raw probabilities it **lost €116,035**.
- **Caveat:** for a misspecified model weights can change the ranking at the top (AP +0.13 in one of our periods; at recall 0.91, 1,371 vs 2,563 FP): treat weights as a hyperparameter, judged by AP on validation.

#### 6. When does resampling really help?

- **Model without weights:** k-NN, some neural-network or boosting setups, libraries without `sample_weight`; resampling tilts them.
- **Speed and memory:** undersample negatives (ad clicks, fraud at scale): 4,904 rows trained in about 0.023 s vs 0.49 s for 224,865 here; correct probabilities with β afterwards. Oversampling costs time (3.7 s for 2× rows).
- **Tiny data:** few dozen positives, where the model ignores them; SMOTE or weights may help, measured.
- **Not:** on validation/test data; before the split; to 1:1 by default (AP 0.74 → 0.37 here, seed-dependent 0.31–0.59).

### Answers: practice

**Step 2.** n ÷ (2 × n₀) = 224,865 ÷ 448,900 = 0.50092 and n ÷ (2 × n₁) = 224,865 ÷ 830 = 270.92; their ratio is 540.8 = 224,450 ÷ 415. The program prints the same.

**Step 3.** On paper: 0.1 × 0.8 = 0.08; 0.08 − 0.8 + 1 = 0.28; p = 0.08 ÷ 0.28 = **0.2857**. The model of 1 in 10 believed in ten times more frauds next to honest payments; the correction divides every payment's odds by 10, so many payments that were a little above 0.5 fall below it (92 → 66), while the order of all payments, and so ROC-AUC and AP, stays exactly the same. The corrected mean, 0.00137, sits near the real share.

**Step 4.** Recall 0.8: the same 62 frauds with 44 false alarms (plain, threshold 0.0473) or 40 ("balanced", threshold 0.9926): the same point with other numbers. Recall 70 ÷ 77 = 0.909: the plain model needs the threshold 0.00226 and 2,563 false alarms, the "balanced" one 0.539 and 1,371: here its turned line ranks the hard frauds better. A threshold reaches any point of a model's own curve; only a better ranking moves the curve.

---

<!-- nav:start -->
**Previous:** [097 · ROC or precision-recall?](097-roc-or-precision-recall.md) · **Next:** [099 · Is 70% really 70%? Calibration](099-is-70-really-70-calibration.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 10 iterations)
<!-- nav:end -->
