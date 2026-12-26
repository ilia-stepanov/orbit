# 094 · Precision and recall

`ML` · `Scratch` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** stop judging the late-delivery model by one number. Sort each of its 18,603 exam predictions into one of four boxes (caught, missed, false alarm, correctly ignored), and build from the four counts the scores that matter when one answer is rare: precision, recall and F1, with accuracy and specificity next to them. Write them by hand in NumPy, check them against scikit-learn, and use them to answer Leo: of the 930 customers his team calls, 76 really have a late parcel (precision 8.17%), and those 76 are 11.31% of all late parcels (recall). Then see one number hide the kind of mistake: two thresholds of the same model with the same F1, one missing 623 late orders and the other raising 14,896 false alarms.

**You will learn:** the four boxes and their names (true and false positives and negatives); the confusion matrix, and which way round scikit-learn draws it (truth on the rows, negatives first); precision and recall, read out loud and worked on ten made-up orders and on the shop, and why they are the precision@k and recall@k of 'Search scores' with "relevant" read as "late"; why accuracy rewards the model for doing nothing (96.39% for "always on time", 92.21% for Leo's useful list), and what specificity counts; how a threshold moves orders between the boxes, and why recall can only rise when it goes down while precision can go either way; F1, the harmonic mean, and why not the plain mean ("always late" gets 51.8% from the plain mean and 6.97% from F1); F-beta, which counts recall β times as much; when precision matters and when recall does, with examples; macro, micro and weighted averages for many classes, on the ten categories of 'Many classes: softmax'; what happens when there is nothing to divide (scikit-learn's `zero_division`); and the answer to "when do you care about precision, and when about recall?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Probability, threshold, the riskiest 5%:** the late-delivery model gives every order a probability of being late (a number from 0 to 1); a threshold turns it into yes or no (scikit-learn's `predict()` says yes when the probability is strictly above 0.5); the riskiest 5% of the exam, 930 orders, held 76 of the 672 late ones, against 33.6 for a random pick ('The first model, end to end', 'Logistic regression by hand').
- **Accuracy, baseline:** accuracy is the share of answers that are right; a baseline is the do-nothing guess a model must beat, here "always on time", 93.23% on all 96,470 delivered orders and 96.39% on the exam ('The first prediction').
- **Recall@k, precision@k:** for a search, the share of the needed results found in the top k, and the share of the top k that is needed ('Search scores').
- **Standard error:** how far a score measured on n cases typically lies from the true one, √(p (1 − p) ÷ n) ('Is the difference real?').
- **Class, softmax regression:** a class is one of the possible answers; the softmax regression of 'Many classes: softmax' picks one of the shop's ten biggest product categories from a product's weight, sizes and listing, and gets 29.76% of the test products right.
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models and scores.

> **From Leo, head of customer support:** The data team tells me the late-delivery model is "96% accurate". Yet most of the customers my team calls every morning get their parcel on time, and they ask why we bothered them. I need two numbers I can understand and repeat: of the customers we call, how many really have a late parcel, and of all the late parcels, how many we warned about. And tell me how a model can be 96% accurate and still feel this useless.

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

All 10 questions come back to what earlier iterations taught. Two come from 'Search scores', whose precision@k and recall@k this page turns into scores for a model; one each from 'Logistic regression by hand' and 'What the weights mean' (the model and its threshold), 'Is the difference real?' (how sure a score is), 'Many classes: softmax' (the ten categories this page scores again) and 'Regularization: L1 and L2'; one from 'Files bigger than memory'. Two come from further back: the accuracy trap of 'The first prediction' and Leo's list in 'The first model, end to end'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 094` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; a **threshold** is the probability above which a model says yes; the **exam** (test set) is the 18,603 orders the late-delivery model never saw while learning, 672 of them late.

**1.** *(review: 'The first prediction')* In another shop, 1 order in 100 arrives late. What accuracy (share of right answers) does the guess "always on time" score there, and how many late orders does it catch?

- A. 1%, and it catches every late order
- B. 50%, and it catches half of them
- C. 93.23%, as in our shop
- D. 99%, and it catches none

**Your answer:**

**2.** *(review: 'The first model, end to end')* Leo's team calls the riskiest 5% of the exam orders, 930 calls, and 76 of them reach a customer whose order is really late. How many calls go to customers whose orders arrive on time?

- A. 76
- B. 854
- C. 930
- D. 17,077

**Your answer:**

**3.** *(review: 'Logistic regression by hand')* `predict(x, threshold=t)` calls an order late when its probability is strictly above t. What happens to the group of orders called late when t is lowered from 0.5 to 0.1?

- A. It can only grow: every order above 0.5 is also above 0.1, and orders between 0.1 and 0.5 join it
- B. It can only shrink, because a lower threshold is stricter
- C. It stays the same size, and only its members change
- D. It changes at random, because the probabilities are computed again

**Your answer:**

**4.** *(review: 'Search scores')* A case needs 4 relevant chunks (pieces of the documents). The top 10 results of the search hold 3 of them. What are recall@10 and precision@10?

- A. recall@10 = 0.3, precision@10 = 0.75
- B. recall@10 = 0.3, precision@10 = 0.3
- C. recall@10 = 0.75, precision@10 = 0.3
- D. recall@10 = 0.75, precision@10 = 0.75

**Your answer:**

**5.** *(review: 'Search scores')* For one question, the keyword search returned only 4 results, and 1 of them is relevant. With that page's rule, what is its precision@10?

- A. 0
- B. 0.1
- C. 0.25
- D. 1

**Your answer:**

**6.** *(review: 'Is the difference real?')* A score of 0.9 was measured on 100 cases. What is its standard error, √(p (1 − p) ÷ n)?

- A. 0.009
- B. 0.03
- C. 0.09
- D. 0.3

**Your answer:**

**7.** *(review: 'What the weights mean')* For the late-delivery model, a promise 7 days longer has an odds ratio of 0.6798 (odds are the chance of late divided by the chance of on time). What does that say?

- A. With distance and weight held fixed, a week more of promise multiplies the odds of late by 0.68: they fall by about a third
- B. A week more of promise lowers the probability of late by 0.68 points
- C. 68% of the orders with a long promise arrive on time
- D. A week more of promise makes an order 0.68 days later

**Your answer:**

**8.** *(review: 'Many classes: softmax')* On the test products, always guessing `bed_bath_table` was right for 14.54% of them. Why is that guess the baseline to compare the model's 29.76% with?

- A. It is the most common category among the training products, so it is the do-nothing guess that is right most often
- B. It is the category the model predicts best
- C. It is the average of the ten categories' shares
- D. It is the accuracy of a model with ten random weights

**Your answer:**

**9.** *(review: 'Files bigger than memory')* A job reads 7.7 million rides once, row by row, and must not keep them. Which two answers can it compute while the rows pass, holding only a few numbers in memory?

- A. The median fare and the total fare
- B. The rides sorted by pickup time and their count
- C. The number of rides and the total fare
- D. The median fare and the number of different fares

**Your answer:**

**10.** *(review: 'Regularization: L1 and L2')* The distance weight of the delivery line is 0.006664 days per km, which is 6.664 days per 1,000 km. Why must the inputs be standardized before an L2 price (the sum of the squared weights) is added?

- A. Standardizing makes the model train faster, and the price needs it to converge
- B. The price only works on numbers between 0 and 1
- C. The price is the same in both units, so standardizing is only a habit
- D. The same fact costs 0.0000444 in km and 44.4 in thousands of km: without one common scale, the price punishes a column for its unit, not for its usefulness

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

The four boxes, the table that holds them, precision and recall, accuracy again, the threshold, F1 and F-beta, which mistake matters, many classes, and the edge cases with nothing to divide. Every new word is explained the first time it appears. Every number about the shop comes from [`four_boxes.py`](../../labs/094-precision-and-recall/four_boxes.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/094-precision-and-recall/results.md).

**The model of this phase.** The pages of this phase measure one model unless they say otherwise: the first late-delivery model of 'The first model, end to end', trained exactly as [`train.py`](../../src/orbit/models/delivery/train.py) trains it (holes filled with the training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression with its default settings), on the 77,867 orders bought before 1 June 2018. It gives a probability of "late" to each of the **18,603 exam orders** bought from June to August 2018: **672 late, 17,931 on time**. 'Logistic regression by hand' showed that our hand-written model finds the same weights to four decimals and the same 76 late orders in the top 5%.

### 1. Four boxes

A yes/no model answers one question for every example, here "will this order be late?". The answer we are looking for is called the **positive** class (late, written 1); the other is the **negative** class (on time, 0). "Positive" means "the thing we look for", not "good": a late parcel is bad news, and in medicine a positive test means the illness was found.

Put every prediction next to the truth, and it lands in one of **four boxes**:

| | The model said late (1) | The model said on time (0) |
|---|---|---|
| **The order was late (1)** | **caught**: true positive, **TP** | **missed**: false negative, **FN** |
| **The order was on time (0)** | **false alarm**: false positive, **FP** | **correctly ignored**: true negative, **TN** |

Read the names in two halves: the second word is what the model **said** (positive = "late", negative = "on time"), the first word says whether that was **true** or **false**. A false negative is a "no" that was wrong: a late order the model let through. A false positive is a "yes" that was wrong: a call to a customer whose parcel arrives on time. Statisticians call a false positive a **type I error** and a false negative a **type II error**.

**Ten made-up orders.** Three are late. The model flags four, and two of those are late:

| Order | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Truth | 1 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Flagged | 1 | 1 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |
| Box | TP | TP | FN | FP | FP | TN | TN | TN | TN | TN |

So **TP = 2, FN = 1, FP = 2, TN = 5**, and the four add up to the 10 orders. Every score on this page is a fraction of these four counts. In NumPy each count is a **mask** (an array of True and False, one per order) summed up: `np.sum((truth == 1) & (flagged == 1))` counts the orders that are late **and** flagged, which is TP.

**The shop.** Leo's list is the 930 riskiest exam orders. Of them, 76 were late: **TP = 76, FP = 854**. The other 672 − 76 = **596** late orders were not on the list (**FN**), and 17,931 − 854 = **17,077** on-time orders were rightly left alone (**TN**). Together: 18,603.

### 2. The confusion matrix: which way round?

The four counts are usually shown as a small table, the **confusion matrix** (the table that shows what the model confuses with what). scikit-learn's `confusion_matrix(y_true, y_pred)` puts the **truth on the rows** and the **prediction on the columns**, and sorts the classes, so 0 (on time) comes first:

```
                 predicted 0   predicted 1
true 0 (on time)     TN            FP
true 1 (late)        FN            TP
```

For Leo's list it printed `[[17077, 854], [596, 76]]`: top left the 17,077 correctly ignored, top right the 854 false alarms, bottom left the 596 missed, bottom right the 76 caught. For the ten orders: `[[5, 2], [1, 2]]`. In code, `tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()` unpacks it (`ravel()` reads the table row by row into one list).

**Watch the convention.** Not everybody draws it this way. Many books and the Wikipedia article put the positive class first, and some put the prediction on the rows. Before you read a confusion matrix, find out which axis is the truth and which class comes first; when you draw one, label both. In this course: truth on the rows, prediction on the columns, as scikit-learn does.

### 3. Precision and recall

Leo asked two questions. Each is one score.

**"Of the customers we call, how many really have a late parcel?"** That is **precision**:

> precision = TP ÷ (TP + FP)

Read it as "precision is the caught orders divided by everything the model called late". TP + FP is every "yes" the model gave, right or wrong. Ten orders: 2 ÷ (2 + 2) = **0.5**: half the flags were right. Leo's list: 76 ÷ (76 + 854) = 76 ÷ 930 = **0.0817**: about 8 calls in 100 reach a customer with a late parcel.

**"Of all the late parcels, how many did we warn about?"** That is **recall** (also called **sensitivity** or the **true positive rate**):

> recall = TP ÷ (TP + FN)

Read it as "recall is the caught orders divided by all the orders that were really late". TP + FN is every late order, caught or missed. Ten orders: 2 ÷ (2 + 1) = **0.667**. Leo's list: 76 ÷ (76 + 596) = 76 ÷ 672 = **0.1131**: the list warns about 11 late parcels in 100.

The two have the same top, TP, and different bottoms. Precision looks along the "said late" **column** of the confusion matrix, recall along the "was late" **row**. An everyday picture: a fisherman's net. Precision is the share of the catch that is fish rather than old boots; recall is the share of the fish in the lake that ended up in the net.

**You have seen these before.** 'The first prediction' and 'The first model, end to end' named them and pointed here. 'Search scores' computed them for a search: recall@k = relevant results in the top k ÷ all relevant results, precision@k = relevant results in the top k ÷ k. Read "relevant" as "late" and "the top k" as "Leo's list", and they are the same formulas: Leo's precision is **precision@930**, his recall is **recall@930**. One thing follows: for a list of fixed length, both scores are TP divided by a fixed number (930 or 672), so they rise and fall together. The two pull against each other only when the length of the list changes (part 5).

**Compared with chance.** A random list of 930 exam orders holds on average 930 × 672 ÷ 18,603 = 33.6 late orders, a precision of 672 ÷ 18,603 = **0.0361**: the **base rate**, the share of late orders. A random list always has the base rate as its precision. The model's 0.0817 is 0.0817 ÷ 0.0361 = **2.26 times** the base rate (the "2.3 times" of 'The first model, end to end'). That ratio is called the **lift**.

**How sure are these numbers?** 'Is the difference real?' gave the standard error of a share: √(p (1 − p) ÷ n). For recall, the cases are the 672 late orders: √(0.1131 × 0.8869 ÷ 672) = **0.0122**, a 95% range of 8.9% to 13.7%. For precision, the cases are the 930 calls: standard error 0.0090, range 6.4% to 9.9%. A recall measured on only 672 late orders is good to about ±2.4 points: a later model that "improves recall from 11.3% to 12%" has not shown anything yet.

### 4. Accuracy again, and specificity

**Accuracy** counts every right answer, caught or correctly ignored:

> accuracy = (TP + TN) ÷ (TP + FP + FN + TN)

Read it as "accuracy is the right answers divided by all the answers". Ten orders: (2 + 5) ÷ 10 = **0.7**.

'The first prediction' found the trap: "always on time" is right for 93.23% of all 96,470 orders and catches none. In the four boxes, the trap is easy to see. "Always on time" puts every order in the right-hand column: TP = 0, FP = 0, so all the on-time orders are TN, and accuracy equals the share of on-time orders. The four boxes on the exam, at three ways of choosing:

| What is called late | TP | FP | FN | TN | Precision | Recall | Accuracy |
|---|---|---|---|---|---|---|---|
| nothing ("always on time") | 0 | 0 | 672 | 17,931 | undefined (part 10) | 0 | **0.9639** |
| probability above 0.5 | 2 | 1 | 670 | 17,930 | 0.6667 | 0.0030 | **0.9639** |
| Leo's list (930 riskiest) | 76 | 854 | 596 | 17,077 | 0.0817 | 0.1131 | **0.9221** |

This is Leo's "96% accurate": at the threshold 0.5 the model calls 3 orders late, gets 2 of them right, and its accuracy equals that of doing nothing. Leo's list, the one that helps, scores **lower**, 92.21%, because each of its 76 catches costs about 11 false alarms, and accuracy counts a false alarm exactly as bad as a missed late parcel. When the positive class is rare, accuracy mostly measures how rare it is.

**Specificity** (the **true negative rate**) is recall for the negative class:

> specificity = TN ÷ (TN + FP)

Read it as "specificity is the on-time orders left alone, divided by all the on-time orders". Leo's list: 17,077 ÷ 17,931 = **0.9524**: 95% of the on-time customers are not bothered. It sounds excellent, and it is the trap again in another form: with 17,931 on-time orders, even 854 false alarms are a small share of them, while they are 92% of Leo's calls. 'ROC-AUC by hand' uses the mirror image of specificity, 1 − specificity, the false positive rate.

### 5. The threshold moves orders between the boxes

The model gives a probability; the boxes depend on where you draw the line. The probabilities of the exam go from 0.9911 down, with a median of 0.0842. Lower the threshold, and orders move from the "said on time" column to the "said late" column: missed orders become caught (FN → TP), and correctly ignored ones become false alarms (TN → FP). We scored nine thresholds (part 4 of the lab; "called" = probability strictly above the threshold):

| Threshold | Called late | TP | FP | FN | Precision | Recall | F1 | Accuracy |
|---|---|---|---|---|---|---|---|---|
| 0.5 | 3 | 2 | 1 | 670 | 0.6667 | 0.0030 | 0.0059 | 0.9639 |
| 0.3 | 75 | 16 | 59 | 656 | 0.2133 | 0.0238 | 0.0428 | 0.9616 |
| 0.2 | 552 | 49 | 503 | 623 | 0.0888 | 0.0729 | 0.0801 | 0.9395 |
| 0.15 | 1,295 | 95 | 1,200 | 577 | 0.0734 | 0.1414 | 0.0966 | 0.9045 |
| 0.12 | 3,105 | 260 | 2,845 | 412 | 0.0837 | 0.3869 | 0.1377 | 0.8249 |
| 0.1 | 6,279 | 469 | 5,810 | 203 | 0.0747 | 0.6979 | 0.1349 | 0.6768 |
| 0.08 | 10,131 | 576 | 9,555 | 96 | 0.0569 | 0.8571 | 0.1066 | 0.4812 |
| 0.05 | 15,550 | 654 | 14,896 | 18 | 0.0421 | 0.9732 | 0.0806 | 0.1983 |
| 0.03 | 17,832 | 670 | 17,162 | 2 | 0.0376 | 0.9970 | 0.0724 | 0.0774 |

Read it from the top. At 0.5 the model is careful: 2 of its 3 calls are right (precision 67%), and it finds almost nothing (recall 0.3%). At 0.03 it is eager: it finds 670 of the 672 late orders and calls almost everybody, so its precision falls to the base rate. This is the **precision-recall trade-off**.

Two facts hide in the table:

- **Recall can only rise as the threshold goes down.** Its bottom, the 672 late orders, never changes, and lowering the threshold can only add caught orders.
- **Precision does not move steadily.** It went 0.0888 at 0.2, **0.0734** at 0.15, **0.0837** at 0.12. Its bottom, everything called late, grows too, and a band of probabilities can hold more on-time orders than the band above it. A higher threshold usually raises precision, but not always.

Which threshold should Leo use? The scores only describe each choice; they do not make it. A simple rule that interviewers expect you to know is "the threshold with the best F1" (part 6): here F1 is highest, 0.1472, when the 4,640 riskiest orders are called (probability 0.1095 or more), with recall 58% and precision 8.4%. But F1 treats a missed late parcel and a needless call as equally bad, and Leo's team can only call one order in twenty (930 of the exam's orders). Choosing the threshold from what each mistake costs and what the team can do is the subject of 'The threshold is a business decision'.

### 6. F1: one number from two

Two numbers are hard to rank: is (precision 0.2133, recall 0.0238) better than (0.0747, 0.6979)? The **F1 score** combines them into one:

> F1 = 2 × precision × recall ÷ (precision + recall)

Read it as "F1 is two times precision times recall, divided by precision plus recall". This is the **harmonic mean** of the two. Ten orders: 2 × 0.5 × 0.667 ÷ (0.5 + 0.667) = 0.667 ÷ 1.167 = **0.571**. Put the counts into it and it simplifies to

> F1 = 2 TP ÷ (2 TP + FP + FN)

Read it as "two times the caught, divided by two times the caught plus the false alarms plus the missed". Ten orders: 4 ÷ (4 + 2 + 1) = **0.571**, the same. Leo's list: 152 ÷ (152 + 854 + 596) = 152 ÷ 1,602 = **0.0949**. Two things are visible in this form: a false alarm and a miss weigh the same in it, and **TN does not appear at all**. The 17,077 correctly ignored orders, which made accuracy look good, cannot inflate F1.

**Why not the plain mean?** Take the laziest model that "finds every late order": call every exam order late. Its recall is 1 (672 of 672), its precision is the base rate, 0.0361. The plain mean, (0.0361 + 1) ÷ 2, gives **0.518**, as if the model were half good. The harmonic mean gives 2 × 0.0361 × 1 ÷ 1.0361 = **0.0697**. The harmonic mean is pulled towards the smaller of the two numbers: it is high only when **both** are high. One way to see it: 1 ÷ F1 is the plain mean of 1 ÷ precision and 1 ÷ recall, so a tiny precision gives a huge 1 ÷ precision that dominates. An everyday example of the same mean: drive to a town at 60 km/h and back at 40 km/h, and your average speed is not 50 but the harmonic mean, 48, because you spend longer on the slow way.

### 7. One number hides the kind of mistake

F1, like accuracy, is one number, and one number cannot say **which** mistakes a model makes. Two made-up models score 100 orders, 12 of them late:

| | TP | FP | FN | TN | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|---|---|---|
| Model A, careful | 6 | 2 | 6 | 86 | 0.92 | 0.75 | 0.50 | **0.60** |
| Model B, eager | 6 | 6 | 2 | 86 | 0.92 | 0.50 | 0.75 | **0.60** |

The same accuracy, the same F1, and opposite mistakes: A misses half the late orders, B bothers six customers for nothing. On the shop, two thresholds of the same model give almost the same F1:

| Threshold | TP | FP | FN | Precision | Recall | F1 | F2 | F0.5 |
|---|---|---|---|---|---|---|---|---|
| 0.2 | 49 | 503 | 623 | 0.0888 | 0.0729 | **0.0801** | 0.0756 | 0.0851 |
| 0.05 | 654 | 14,896 | 18 | 0.0421 | 0.9732 | **0.0806** | 0.1793 | 0.0520 |

The first misses 623 late orders and makes 503 needless calls; the second misses 18 and makes 14,896 needless calls. Nobody who has to run Leo's team would call them equal. So report precision and recall (or the four counts) next to any single score.

**F-beta: say which mistake matters more.** When one kind of mistake is worse, the **F-beta score** tilts the balance:

> Fβ = (1 + β²) × precision × recall ÷ (β² × precision + recall)

Read it as "F-beta is one plus beta squared, times precision times recall, divided by beta squared times precision, plus recall". β (beta) says how many times more recall counts than precision: **F2** (β = 2) favours recall, **F0.5** (β = 0.5) favours precision, and β = 1 gives F1. In counts it is (1 + β²) TP ÷ ((1 + β²) TP + β² FN + FP): for F2, a miss weighs 4 times as much as a false alarm in the bottom. Worked for model B, precision 0.5, recall 0.75: F2 = 5 × 0.5 × 0.75 ÷ (4 × 0.5 + 0.75) = 1.875 ÷ 2.75 = **0.682**; for model A, 1.875 ÷ (4 × 0.75 + 0.5) = 1.875 ÷ 3.5 = **0.536**. F2 prefers the eager model, F0.5 the careful one (0.682 against 0.536 the other way round). On the shop, F2 prefers the threshold 0.05 (0.1793 against 0.0756).

### 8. When precision, when recall

The question to ask is: **which mistake costs more, a false alarm or a miss?**

**Precision first** when acting on a "yes" is expensive or limited:

- **A spam filter.** A real email sent to the spam folder may be a lost job offer; a spam left in the inbox costs a second of deleting. The "spam" calls must be right: high precision, even if some spam gets through.
- **Leo's calls.** His team has time to call one order in twenty: 930 of the exam's 18,603 orders. Each call to an on-time customer wastes an agent's time and worries the customer. With a fixed number of calls, the job is to make each one count: precision at 930.
- **Alerts that wake Olu at night.** If most alerts are false, people stop reading them (alert fatigue), and the one real alert is ignored.
- **Blocking a seller's account or a customer's card**: a wrong block hurts an innocent person, and a person should check before acting.

**Recall first** when a miss is expensive and a "yes" is cheap to check:

- **Screening for an illness.** A missed case can cost a life; a false alarm costs a second, more careful test.
- **The first filter for fraud** (Orbit Pay, in 'ROC or precision-recall?'): flag generously, and let people or a second model look at the flagged payments.
- **The search step of the assistant** ('Search scores'): the language model can only use what the search hands over, so recall@k at the k the pipeline uses matters most.
- **Late parcels, if warnings were free**, for example an automatic message instead of a call: then missing a late parcel and an angry customer is the expensive mistake.

Often both matter in turn: a first stage with high recall (find almost everything), then a second, more careful stage with high precision (keep only what is right). This is called a **cascade**, and search, fraud and recommendations are built this way.

**The base rate limits precision.** A random list has the base rate as its precision, and a weak model is not far above it. If late orders became rarer, the same model with the same recall and specificity would make more false alarms per catch (there would be more on-time orders to raise them on), and its precision would fall. Recall and specificity are each computed inside one row of the confusion matrix (only the late orders, only the on-time ones), so they do not depend directly on how rare late orders are; precision mixes the two rows. When the share of late orders changes between training and use (7.53% in the training months, 3.61% in the exam months), precision changes with it.

### 9. Many classes: one score per class, three ways to average

The ten categories of 'Many classes: softmax' have no single "positive" class. Take each class in turn as "the yes" and all the others as "the no", and each class gets its own precision and recall from the confusion matrix, now 10 × 10:

- **TP of a class** is its cell on the diagonal (true class = predicted class).
- **Precision of a class** = its diagonal cell ÷ the sum of its **column** (every product predicted as this class).
- **Recall of a class** = its diagonal cell ÷ the sum of its **row** (every product truly of this class). The row sum is called the class's **support**.

**A small example first.** Ten products: 6 of `bed_bath_table`, 3 of `sports_leisure`, 1 of `auto`. The confusion matrix (truth on the rows):

| | predicted bed | predicted sports | predicted auto | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| true bed (6) | **5** | 1 | 0 | 5 ÷ 7 = 0.714 | 5 ÷ 6 = 0.833 | 0.769 |
| true sports (3) | 1 | **2** | 0 | 2 ÷ 3 = 0.667 | 2 ÷ 3 = 0.667 | 0.667 |
| true auto (1) | 1 | 0 | **0** | 0 ÷ 0: set to 0 | 0 ÷ 1 = 0 | 0 |

Three ways to make one number of the three:

- **Macro average:** the plain mean of the per-class scores. Every class counts the same. Macro F1 = (0.769 + 0.667 + 0) ÷ 3 = **0.479**: the forgotten `auto` pulls it down hard.
- **Weighted average:** the mean weighted by support. Big classes count more. Weighted F1 = (6 × 0.769 + 3 × 0.667 + 1 × 0) ÷ 10 = **0.662**.
- **Micro average:** add up the counts of all the classes first, then compute the score once. Every **product** counts the same. Here every wrong answer is a false positive for the class it was given and a false negative for its true class, so micro precision = micro recall = micro F1 = right answers ÷ all = 7 ÷ 10 = **0.7**, the accuracy. (That holds whenever each example has exactly one label.)

**On the shop.** The same softmax regression as 'Many classes: softmax' (η = 4, 656 steps, 29.76% right on 3,783 test products), scored per category:

| Category | Predicted | Support | Precision | Recall | F1 |
|---|---|---|---|---|---|
| housewares | 219 | 612 | 0.3927 | 0.1405 | 0.2070 |
| health_beauty | 584 | 606 | 0.4829 | 0.4653 | 0.4739 |
| bed_bath_table | 814 | 550 | 0.4459 | 0.6600 | 0.5323 |
| auto | 83 | 406 | 0.1566 | 0.0320 | 0.0532 |
| sports_leisure | 731 | 405 | 0.1341 | 0.2420 | 0.1725 |
| furniture_decor | 496 | 368 | 0.2137 | 0.2880 | 0.2454 |
| computers_accessories | 134 | 228 | 0.1045 | 0.0614 | 0.0773 |
| toys | 124 | 222 | 0.1774 | 0.0991 | 0.1272 |
| watches_gifts | 249 | 220 | 0.2329 | 0.2636 | 0.2473 |
| telephony | 349 | 166 | 0.2407 | 0.5060 | 0.3262 |

The "share of each category it gets right" that 'Many classes: softmax' printed (66.0% for `bed_bath_table`, 3.2% for `auto`) was the recall of each category. Precision adds the other side: the model says `sports_leisure` for 731 products, and only 13.41% of them are sports goods. The averages:

| Average | Precision | Recall | F1 |
|---|---|---|---|
| macro | 0.2581 | 0.2758 | **0.2462** |
| weighted | 0.2985 | 0.2976 | **0.2757** |
| micro | 0.2976 | 0.2976 | **0.2976** (= accuracy) |

Read them: micro says "29.76% of products are right"; macro says "the average category is served worse", because small categories such as `auto` and `computers_accessories` are almost never found. Use **macro** when every class matters equally (a rare category is as important as a big one), **micro** or accuracy when every example matters equally, **weighted** for a summary that follows the class sizes. Two small traps: weighted recall always equals accuracy (here 0.2976), and the weighted F1, 0.2757, is below both its precision and its recall, because it averages per-class F1s, not the averaged precision and recall; scikit-learn's documentation warns about exactly this. The macro F1 is also not the F1 of the macro precision and recall (that would be 0.2667).

### 10. When there is nothing to divide

Precision divides by TP + FP and recall by TP + FN. Either can be 0:

- **Nothing predicted positive** (the model called no order late): precision is 0 ÷ 0, undefined. "Always on time" in part 4 is such a model.
- **No positives in the data** (no late order at all, for example in a small slice such as one seller's orders): recall is 0 ÷ 0.
- **Both**: F1 = 2 TP ÷ (2 TP + FP + FN) is 0 ÷ 0 only when TP, FP and FN are all 0. If only precision is undefined but some late orders were missed, F1 = 0 ÷ FN = **0**: defined.

scikit-learn's scores have a setting for this, **`zero_division`**. Its default, `"warn"`, returns 0 and prints an `UndefinedMetricWarning` ("Precision is ill-defined and being set to 0.0 due to no predicted samples"); `zero_division=0.0` returns 0 quietly, `1.0` returns 1, and `np.nan` returns NaN ("not a number", NumPy's mark for "undefined"), which the macro and weighted averages then leave out. Measured (lab part 8):

| Case | precision, recall, F1 with zero_division = 0 | = 1 | = NaN |
|---|---|---|---|
| nothing called late, 2 late missed | 0, 0, 0 | **1**, 0, 0 | **NaN**, 0, 0 |
| nothing late, 1 false alarm | 0, 0, 0 | 0, **1**, 0 | 0, **NaN**, 0 |
| nothing late, nothing called | 0, 0, 0 | 1, 1, 1 | NaN, NaN, NaN |

Our functions take the same `zero_division` argument (default 0, without a warning) and agree with scikit-learn in every case. Which value is right depends on the question: a model that calls nothing has made no wrong call, so precision 1 is defensible, but it has also helped nobody. Never let a 0 ÷ 0 turn silently into a good-looking average: say what you chose.

### Key terms

| Term | Meaning |
|---|---|
| **Positive and negative class** | The answer a yes/no model looks for (late, 1) and the other one (on time, 0); "positive" does not mean "good" |
| **True positive (TP)** | Caught: the model said yes, and the truth is yes (76 on Leo's list) |
| **False negative (FN)** | Missed: the model said no, and the truth is yes (596); also called a type II error |
| **False positive (FP)** | False alarm: the model said yes, and the truth is no (854); also called a type I error |
| **True negative (TN)** | Correctly ignored: the model said no, and the truth is no (17,077) |
| **Confusion matrix** | The table of counts of (true class, predicted class); scikit-learn puts the truth on the rows, the prediction on the columns, negatives first: [[TN, FP], [FN, TP]] |
| **Precision** | TP ÷ (TP + FP): of the examples called yes, the share that really were yes; Leo's list 76 ÷ 930 = 0.0817 |
| **Recall (sensitivity, true positive rate)** | TP ÷ (TP + FN): of the examples that really were yes, the share found; Leo's list 76 ÷ 672 = 0.1131 |
| **Specificity (true negative rate)** | TN ÷ (TN + FP): of the examples that really were no, the share left alone; recall of the negative class |
| **Accuracy** | (TP + TN) ÷ all: the share of right answers; misleading when one class is rare |
| **Base rate** | The share of positives in the data (3.61% late on the exam): the precision of a random pick |
| **Lift** | Precision ÷ base rate: how many times better than a random pick (Leo's list: 0.0817 ÷ 0.0361 = 2.26) |
| **Precision-recall trade-off** | Lowering the threshold raises recall and usually lowers precision; raising it does the opposite |
| **F1 score** | The harmonic mean of precision and recall, 2PR ÷ (P + R) = 2TP ÷ (2TP + FP + FN); high only if both are high, and blind to TN |
| **Harmonic mean** | 2ab ÷ (a + b): a mean pulled towards the smaller number (60 and 40 km/h give 48) |
| **F-beta score** | (1 + β²) PR ÷ (β² P + R): recall counts β times as much as precision; F2 favours recall, F0.5 precision |
| **Macro, micro, weighted average** | Three ways to summarize per-class scores: the plain mean over classes, the score of the summed counts (= accuracy for one label per example), the mean weighted by support |
| **Support** | The number of examples truly of a class: its row sum in the confusion matrix |
| **zero_division** | scikit-learn's choice of what a score returns when it would divide 0 by 0: "warn" (0 with a warning), 0, 1 or NaN |

### Common mistakes

- Reporting accuracy alone when one class is rare. "Always on time" scores 96.39% on the exam; Leo's useful list scores 92.21%. Give precision and recall, or the four counts, next to the baseline.
- Reading a confusion matrix the wrong way round. scikit-learn puts the truth on the rows and the negative class first ([[TN, FP], [FN, TP]]); many books put the positive class first. Check the labels before you read a cell.
- Mixing up precision and specificity. Precision looks at the "said yes" column (76 of 930 calls right); specificity at the "was no" row (17,077 of 17,931 on-time orders left alone). On rare positives the second looks excellent while the first is poor.
- Averaging precision and recall with the plain mean. "Always late" would get 0.518; F1 gives 0.0697.
- Comparing models by F1 alone. Two thresholds with F1 0.0801 and 0.0806 made 503 and 14,896 false alarms. Show precision and recall, and use F-beta when one mistake matters more.
- Thinking a higher threshold always raises precision. It usually does, but on the shop it went 0.0888 at 0.2, 0.0734 at 0.15 and 0.0837 at 0.12.
- Comparing precision across data with different base rates. Precision falls when positives become rarer, even for the same model; recall does not depend on it directly.
- Reporting a macro average without saying so, or letting undefined classes become 0 silently. Name the average (macro, micro or weighted) and the `zero_division` you used.
- Calling scikit-learn's `precision_recall_fscore_support` without `average`. In version 1.10 it returns one number per class and warns that the default will change to `'binary'` in 1.12: pass `average` explicitly.

### Read more

- scikit-learn user guide, [*Metrics and scoring: quantifying the quality of predictions*](https://scikit-learn.org/stable/modules/model_evaluation.html), the sections on the confusion matrix and on precision, recall and F-measures (including the averages for many classes).
- scikit-learn documentation, [*confusion_matrix*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.confusion_matrix.html) (truth on the rows: "the count of true negatives is C₀,₀, false negatives is C₁,₀, true positives is C₁,₁ and false positives is C₀,₁") and [*precision_recall_fscore_support*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html) (`average`, `zero_division`).
- Google's Machine Learning Crash Course, [*Accuracy, recall, precision, and related metrics*](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall), and [*Thresholds and the confusion matrix*](https://developers.google.com/machine-learning/crash-course/classification/thresholding).
- Wikipedia, [*Precision and recall*](https://en.wikipedia.org/wiki/Precision_and_recall), [*F-score*](https://en.wikipedia.org/wiki/F-score) and [*Confusion matrix*](https://en.wikipedia.org/wiki/Confusion_matrix) (which draws the matrix with the positive class first: compare with scikit-learn's).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012). It comes back in 'Leakage: when the answer hides in the data': a model whose precision and recall look too good to be true often is.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/094-precision-and-recall/`](../../gym/094-precision-and-recall/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/metrics/classification.py`](../../src/scratch/metrics/classification.py) (`src/scratch/` is the project's library of ideas built by hand; `metrics/` holds its scores).

### 1. Fill the four gaps (5 min)

Open [`gym/094-precision-and-recall/task.py`](../../gym/094-precision-and-recall/task.py). Its top explains every word: **TP** (caught), **FP** (false alarm), **FN** (missed), **TN** (correctly ignored), **precision** (of the orders called late, the share really late), **recall** (of the late orders, the share called late). Four places are marked `# YOUR CODE`:

1. **`confusion_counts(y_true, y_pred)`**: theory part 1. Count each box with a mask and `np.sum()`, for example `tp = int(np.sum((y_true == 1) & (y_pred == 1)))`. Four lines and the return.
2. **`precision(tp, fp, zero_division)`**: theory part 3, with the 0 ÷ 0 case of part 10 first. Two lines.
3. **`recall(tp, fn, zero_division)`**: the same with FN. Two lines.
4. **`f1(tp, fp, fn, zero_division)`**: theory part 6, the form with the counts, 2 TP ÷ (2 TP + FP + FN). Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/094-precision-and-recall
```

Before you write anything: `24 failed`. The tests check your counts on the ten made-up orders (TP 2, FP 2, FN 1, TN 5) and against **scikit-learn's** `confusion_matrix` on ten sets of random labels; your precision and recall on the page's numbers (0.5 and 0.667; Leo's 0.0817 and 0.1131) and against scikit-learn's `precision_score` and `recall_score`; the `zero_division` cases; and that your F1 is the harmonic mean of your precision and recall, equals scikit-learn's `f1_score`, gives 0.0697 for "always late", and stays 0 (not `zero_division`) when nothing was called late but late orders were missed. When you see `24 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/094-precision-and-recall/task.py
```

It scores the ten orders, then trains the first late-delivery model as `train.py` does and sorts its 18,603 exam predictions into your four boxes at three operating points. What it printed on our server with the solution, in about 3 seconds:

```
ten orders           TP    2  FP      2  FN    1  TN      5 | precision 0.5000  recall 0.6667  F1 0.5714  accuracy 0.7000
                     (page: TP 2, FP 2, FN 1, TN 5; precision 0.5, recall 0.6667, F1 0.5714)
threshold 0.5        TP    2  FP      1  FN  670  TN 17,930 | precision 0.6667  recall 0.0030  F1 0.0059  accuracy 0.9639
Leo's 930 calls      TP   76  FP    854  FN  596  TN 17,077 | precision 0.0817  recall 0.1131  F1 0.0949  accuracy 0.9221
threshold 0.1        TP  469  FP  5,810  FN  203  TN 12,121 | precision 0.0747  recall 0.6979  F1 0.1349  accuracy 0.6768
                     (page: TP 2 / 76 / 469; precision 0.6667 / 0.0817 / 0.0747;
                      recall 0.0030 / 0.1131 / 0.6979)
```

Look at the last column: the most accurate line is the one that helps least. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`four_boxes.py`](../../labs/094-precision-and-recall/four_boxes.py) uses the finished code of `src/scratch/metrics/` and checks every count and score against scikit-learn's, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About 10 seconds:

```bash
uv run python labs/094-precision-and-recall/four_boxes.py
```

What it printed on our server (long lines are cut at the end; the full output is in [`results.md`](../../labs/094-precision-and-recall/results.md)):

```
0. Ten made-up orders: 3 late, the model flags 4
   boxes: caught TP 2, false alarm FP 2, missed FN 1, ignored TN 5
   confusion matrix (rows = truth 0, 1; columns = prediction 0, 1): [[5, 2], [1, 2]]
   precision 2/4 = 0.5000, recall 2/3 = 0.6667, F1 = 2·2/(2·2+2+1) = 0.5714 (harmonic mean 0.5714, ...
   model A (careful)  TP 6  FP 2  FN 6  TN 86 | accuracy 0.92  precision 0.75  recall 0.50  F1 0.60  F2 0.536 ...
   model B (eager)    TP 6  FP 6  FN 2  TN 86 | accuracy 0.92  precision 0.50  recall 0.75  F1 0.60  F2 0.682 ...

1. The first late-delivery model ('The first model, end to end'), trained again
   training 77,867 orders; exam 18,603 orders, 672 late (3.61%), 17,931 on time
   probabilities on the exam: highest 0.9911, 930th highest 0.1684, 931st 0.1683, median 0.0842

2. The four boxes at three operating points (ours; 'same' = scikit-learn agrees)
   threshold 0.5          TP     2  FP      1  FN  670  TN 17,930 | precision 0.6667  recall 0.0030  F1 0.0059 ...
   Leo's list, top 930    TP    76  FP    854  FN  596  TN 17,077 | precision 0.0817  recall 0.1131  F1 0.0949 ...
   threshold 0.1          TP   469  FP  5,810  FN  203  TN 12,121 | precision 0.0747  recall 0.6979  F1 0.1349 ...
   Leo's list as a confusion matrix [[TN, FP], [FN, TP]]: ours [[17077, 854], [596, 76]], scikit-learn [[17077, ...
   called late 930 = precision@930 0.0817; recall@930 0.1131; a random list of 930 would hold 33.6 late orders, ...
   lift: precision ÷ base rate = 2.26

3. Accuracy again
   'always on time' on all 96,470 orders: accuracy 0.9323, recall 0
   always late: plain mean of precision and recall 0.5181, harmonic mean (F1) 0.0697

4. Moving the threshold (called late = probability strictly above it)
   (the table of theory part 5)
   best F1 over every threshold: 0.1472 when the top 4,640 are called (probability 0.1095 or more): TP 391, ...

6. How sure are Leo's numbers? (the standard error of 'Is the difference real?')
   precision 76/930 = 0.0817, standard error 0.0090, 95% range 0.0641 to 0.0993
   recall    76/672 = 0.1131, standard error 0.0122, 95% range 0.0891 to 0.1370

7. Many classes: the ten categories of 'Many classes: softmax'
   16,962 training products, 3,783 test products; accuracy 0.2976 (656 steps)
   (the table of theory part 9)
   per category, scikit-learn agrees: True
   macro    precision 0.2581  recall 0.2758  F1 0.2462  (scikit-learn agrees: True)
   weighted precision 0.2985  recall 0.2976  F1 0.2757  (scikit-learn agrees: True)
   micro    precision 0.2976  recall 0.2976  F1 0.2976  (scikit-learn agrees: True)

8. Edge cases: a score that divides 0 by 0
   nothing called late            zero_division=nan  ours P, R, F1 [nan, 0.0, 0.0]  scikit-learn [nan, 0.0, 0.0]
                                  scikit-learn's default ('warn'): [0.0, 0.0, 0.0], warnings about ['Precision']
```

What to look at:

- **Parts 0 and 2:** the four boxes by hand and on the shop, and "same: True" on every line: scikit-learn counts the same boxes.
- **Parts 3 and 4:** accuracy falls as the list becomes useful; recall only rises as the threshold falls, precision wobbles.
- **Part 5:** two thresholds with F1 0.0801 and 0.0806 and completely different mistakes; F2 and F0.5 tell them apart.
- **Part 7:** macro below micro, because the small categories are rarely found; micro equals the accuracy.

We ran the script twice: both runs printed exactly the same lines (nothing in it is random). Try your own threshold: change `THRESHOLDS` at the top of the script, or in Python, `scores_at_threshold(y, p, 0.25)`.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_metrics_classification.py
```

[`tests/test_scratch_metrics_classification.py`](../../tests/test_scratch_metrics_classification.py) compares every function with **scikit-learn's** `sklearn.metrics`: the four counts and the confusion matrix (also with classes in another order, a class that never appears, and a subset of the classes), precision, recall, F1, F-beta with β = 0.5, 2 and 3, accuracy and specificity on random labels; the per-class scores and the macro, micro and weighted averages on five classes of different sizes, with β = 1 and 2; and every `zero_division` case (0, 1 and NaN) for no predicted positives, no positives, and classes never predicted or never true. It also checks the page's worked examples and that F1 is the harmonic mean. On ours: `41 passed` in about 1.5 seconds.

The module, [`src/scratch/metrics/classification.py`](../../src/scratch/metrics/classification.py), is NumPy only. Use it like this:

```python
from scratch.metrics.classification import (
    averaged,
    confusion_counts,
    per_class,
    precision,
    recall,
    scores_at_threshold,
    top_k,
)

c = confusion_counts(y_test, top_k(p, 930))  # Counts(tp=76, fp=854, fn=596, tn=17077)
print(precision(c.tp, c.fp), recall(c.tp, c.fn))  # 0.0817 0.1131
print(scores_at_threshold(y_test, p, 0.1))  # every count and score at one threshold
print(per_class(truth, guess))  # precision, recall, F1, support per class
print(averaged(truth, guess, average="macro"))  # or "micro", "weighted"
```

### What you built

- The four boxes, precision, recall and F1, written by you: [`gym/094-precision-and-recall/task.py`](../../gym/094-precision-and-recall/task.py)
- The finished module of scores in the library of ideas built by hand: `at_threshold()`, `top_k()`, `confusion_counts()`, `confusion_matrix()`, `precision()`, `recall()`, `specificity()`, `accuracy()`, `harmonic_mean()`, `f1()`, `fbeta()`, `binary_scores()`, `scores_at_threshold()`, `per_class()` and `averaged()`: [`src/scratch/metrics/classification.py`](../../src/scratch/metrics/classification.py), with tests against scikit-learn in [`tests/test_scratch_metrics_classification.py`](../../tests/test_scratch_metrics_classification.py)
- A lab that sorts the late-delivery model's exam into the four boxes at many thresholds, shows the accuracy trap and two equal F1s with different mistakes, and scores the ten categories per class: [`labs/094-precision-and-recall/four_boxes.py`](../../labs/094-precision-and-recall/four_boxes.py), with every number in [`results.md`](../../labs/094-precision-and-recall/results.md)
- An answer for Leo: of the 930 customers his team calls, 76 have a late parcel (precision 8.2%, 2.3 times a random list), and they are 76 of 672 late parcels (recall 11.3%). "96% accurate" is the model at the threshold 0.5, where it calls 3 orders late: doing nothing scores the same.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **TP** (caught), **FP** (false alarm), **FN** (missed) and **TN** (correctly ignored) are the four boxes of a yes/no model; **precision** = TP ÷ (TP + FP); **recall** = TP ÷ (TP + FN); **F1** = 2 TP ÷ (2 TP + FP + FN); the **threshold** is the probability above which an order is called late; the **confusion matrix** is the table of the four counts.

**1.** Of 20 orders, 6 are late. A model flags 5 orders, and 3 of the flagged ones are late. What are its precision and recall?

- A. precision 0.5, recall 0.6
- B. precision 0.6, recall 0.5
- C. precision 0.3, recall 0.25
- D. precision 0.6, recall 0.15

**Your answer:**

**2.** scikit-learn's `confusion_matrix(y_true, y_pred)` printed `[[17077, 854], [596, 76]]` for Leo's list (late = 1). Where are the late orders the list missed?

- A. Top right: 854
- B. Bottom right: 76
- C. Bottom left: 596
- D. Top left: 17,077

**Your answer:**

**3.** Leo's list has an accuracy of 92.21%, while "always on time" has 96.39%. Yet the list catches 76 late orders and the other catches none. Why does accuracy rank them this way?

- A. Accuracy is computed only on the on-time orders
- B. Leo's list was scored on fewer orders
- C. The model is less accurate on the orders of June
- D. Accuracy counts a false alarm as bad as a miss, and the list makes 854 false alarms to catch 76: with rare late orders, the right "on time" answers dominate the score

**Your answer:**

**4.** "Call every exam order late" has precision 0.0361 and recall 1. What is its F1?

- A. 0.0361
- B. 0.0697
- C. 0.518
- D. 1.0

**Your answer:**

**5.** On the exam, the threshold 0.2 gives F1 0.0801 and the threshold 0.05 gives F1 0.0806. What does that show?

- A. The two thresholds are equally good for Leo
- B. F1 should be computed with more decimals to separate them
- C. The same F1 hides opposite mistakes: 0.2 misses 623 late orders with 503 false alarms, 0.05 misses 18 with 14,896 false alarms
- D. The model is broken, because a lower threshold should always give a higher F1

**Your answer:**

**6.** The threshold of the late-delivery model goes down from 0.5 to 0.03. Which statement holds for any model?

- A. Precision and recall both rise
- B. Precision rises steadily while recall falls
- C. Recall can only rise or stay; precision can move either way (on the shop it went 0.0888 at 0.2, 0.0734 at 0.15, 0.0837 at 0.12)
- D. Accuracy can only rise

**Your answer:**

**7.** On the ten categories, the macro F1 was 0.2462 and the micro F1 0.2976, exactly the accuracy. Why is the micro F1 the accuracy?

- A. Because the classes have the same size
- B. Because the micro average leaves out the small classes
- C. Because scikit-learn rounds the micro average
- D. With one label per product, every wrong answer is one false positive (for the class given) and one false negative (for the true class), so the summed precision and recall are both right answers ÷ all products

**Your answer:**

**8.** A model calls no order late, and two orders were late. What does scikit-learn's `precision_score` return with its default settings, and why?

- A. 0, with an `UndefinedMetricWarning`: precision is 0 ÷ 0, and the default `zero_division="warn"` returns 0 and warns
- B. 1, because the model made no wrong call
- C. NaN, because 0 ÷ 0 is not a number
- D. It raises an error and stops the program

**Your answer:**

**9.** A spam filter moves emails to a spam folder that nobody reads. Which score of the "spam" calls matters most?

- A. Precision: a real email moved to spam may be lost, while a spam left in the inbox costs a second
- B. Recall: every spam must be found, whatever the cost
- C. Accuracy, because most emails are not spam
- D. The number of spam emails found each day, because the volume of spam is what users notice

**Your answer:**

**10.** Model A has precision 0.75 and recall 0.5; model B has precision 0.5 and recall 0.75; both have F1 0.60. Which score prefers model B, and why?

- A. F0.5, because it counts precision twice
- B. F2, because it counts recall twice as much as precision (0.682 for B against 0.536 for A)
- C. Accuracy, because B finds more late orders
- D. None: any F-beta gives the two models the same score

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **The four boxes:** true positive (caught), false positive (false alarm), false negative (missed), true negative (correctly ignored); the **confusion matrix** is the table of their counts.
- **Precision:** of the examples called yes, the share that really were yes. **Recall:** of the examples that really were yes, the share found.
- **F1:** the harmonic mean of precision and recall. **Threshold:** the probability above which the model says yes.

### Machine learning engineering

**1. When do you care about precision, and when about recall?**

*Which mistake costs more; examples on both sides; what the threshold has to do with it.*

**2. Why can accuracy mislead, and what do you report instead?**

*The do-nothing baseline on rare classes, the four counts, the scores that ignore true negatives.*

**3. Why is F1 the harmonic mean of precision and recall and not the plain mean?**

*The lazy model that calls everything positive; the count form of F1.*

**4. Write precision, recall and F1 from scratch, for a given threshold. What about division by zero?**

*Four counts with masks, three divisions, and what scikit-learn's `zero_division` does.*

**5. Explain macro, micro and weighted averaging. When do you use which?**

*Every class equal, every example equal, and what micro equals for one label per example.*

**6. Two models have the same F1. Are they equally good?**

*The kinds of mistakes, F-beta, and the cost of each mistake.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers three:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 295 | Precision, recall and F1: what they are, and when accuracy misleads | Theory parts 1 to 4 and 6, and the model answers of interview questions 2 and 3 |
| ML 94 | Write precision, recall and F1, and say how you choose the threshold | Practice step 1, theory parts 5 and 10, and the model answer of interview question 4 (the threshold by cost is the subject of 'The threshold is a business decision') |
| ML 120 | Precision against recall: when do you care about which? | Theory parts 7 and 8, and the model answers of interview questions 1 and 6 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 094 | [Precision and recall](phase-09-measuring-models/094-precision-and-recall.md) | Scratch | 7/10 | 9/10 | 2027-04-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 094 · Precision and recall | Precision, recall and F1 by hand (scratch.metrics.classification) for the first late-delivery model on its exam: 18,603 orders from June to August 2018, 672 late | Leo's list (930 riskiest): TP 76, FP 854, FN 596, TN 17,077; precision 0.0817, recall 0.1131, F1 0.0949, accuracy 0.9221; best F1 0.1472 (top 4,640); ten categories: macro F1 0.2462, micro 0.2976 | "always on time": accuracy 0.9639, recall 0; a random list of 930: precision 0.0361 (lift 2.26); scikit-learn's sklearn.metrics: the same counts and scores in every case | `uv run python labs/094-precision-and-recall/four_boxes.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 094: precision and recall"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. D.** Taught in 'The first prediction', theory part 5: for "always on time", accuracy is the share of orders that are on time, "if only 1 order in 100 were late, the same do-nothing guess would score 99%", and it never says late, so it catches none. This page draws the same trap in the four boxes: every order lands in the "said on time" column.
*Why not the others:* A: 1% is the accuracy of "always late", which catches every late order. B: 50% would be a coin toss on a shop where half the orders are late. C: 93.23% is our shop, where 6.77% are late; the rarer the late orders, the higher the score.

**2. B.** Taught in 'The first model, end to end', theory part 6: "854 of the 930 calls would go to orders that arrive on time", 930 − 76 = 854. This page names them: 854 false positives (false alarms), next to 76 true positives.
*Why not the others:* A: 76 are the calls that reach late orders. C: 930 is all the calls. D: 17,077 are the on-time orders that were not called.

**3. A.** Taught in 'Logistic regression by hand', theory part 6: `predict()` answers 1 when the probability is above the threshold, and "a different threshold moves the boundary without turning it". Every probability above 0.5 is also above 0.1, so nothing leaves the group, and orders between 0.1 and 0.5 join it. On this page that means recall can only rise when the threshold falls (from 3 orders called at 0.5 to 6,279 at 0.1).
*Why not the others:* B: a lower threshold is more generous, not stricter. C: the group grows as soon as any order lies between the two thresholds. D: the probabilities do not depend on the threshold; only the yes/no answers do.

**4. C.** Taught in 'Search scores', theory parts 3 and 4: recall@k = relevant results in the top k ÷ all relevant results = 3 ÷ 4 = 0.75; precision@k = relevant results in the top k ÷ k = 3 ÷ 10 = 0.3. This page uses the same two fractions with "relevant" read as "late": Leo's list has precision@930 = 0.0817 and recall@930 = 0.1131.
*Why not the others:* A: the two are swapped. B: 0.3 is right only for precision. D: 0.75 is right only for recall.

**5. B.** Taught in 'Search scores', theory part 4: "we divide by k even when the search returns fewer than k results: a missing result counts as a wrong one", so 1 ÷ 10 = 0.1. The precision of this page divides by everything the model called yes, which a list of fixed length also fixes.
*Why not the others:* A: the relevant result counts, so the score is not 0. C: 0.25 divides by the 4 results returned instead of k. D: 1 would mean every result in the top 10 is relevant.

**6. B.** Taught in 'Is the difference real?', theory part 2: 0.9 × 0.1 = 0.09, divided by 100 = 0.0009, and √0.0009 = 0.03: the score is typically 3 points off the truth. This page uses the same formula for Leo's recall, measured on 672 late orders: 0.0122.
*Why not the others:* A: 0.009 forgets the square root of 100 and takes p (1 − p) ÷ 10. C: 0.09 is p (1 − p) without dividing by n or taking the root. D: 0.3 is √(p (1 − p)), the spread of one case, not of the mean of 100.

**7. A.** Taught in 'What the weights mean', theory part 2: "+7 promised days: odds ratio 0.6798, the odds fall by a third", with the other two inputs held fixed. An odds ratio multiplies the odds; it is not a change in points of probability.
*Why not the others:* B: that page warned that an odds ratio is not a change in points: the change in probability depends on the order. C: the share of on-time orders is not what an odds ratio measures. D: the model gives a chance of being late, not a number of days.

**8. A.** Taught in 'Many classes: softmax', theory part 9: the baseline "always picks the most common category" of the training products, `bed_bath_table`, and it was right for 14.54% of the test products. It is the do-nothing guess, like "always on time" for the late orders. On this page, the per-category recall shows what accuracy hides: `auto` is found 3.2% of the time.
*Why not the others:* B: the baseline does not look at the model at all. C: the average share of ten categories would be 10%. D: a model with random weights is no baseline: its accuracy changes with the random numbers.

**9. C.** Taught in 'Files bigger than memory', theory part 4: totals and counts can be computed while the data streams past, with the memory of a few numbers; "an exact median (you would need all values, or a second pass)" cannot. On this page the four counts are such totals: a stream of predictions can be scored with four running numbers.
*Why not the others:* A: the median needs all the fares. B: sorting needs all the rides (or an external sort with runs on disk). D: both need all the values.

**10. D.** Taught in 'Regularization: L1 and L2', theory part 2: "the L2 price of the first is 0.0000444, of the second 44.4: a million times more, for the same information". On standardized inputs every weight is per spread, and the price treats all columns alike.
*Why not the others:* A: speed is not the reason; the reason is fairness between the columns. B: standardized values are not between 0 and 1; they are spreads from the average. C: the price changes a million times with the unit.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** TP = 3 (flagged and late), FP = 5 − 3 = 2, FN = 6 − 3 = 3. Precision = 3 ÷ (3 + 2) = 0.6: of the flagged orders, 60% are late. Recall = 3 ÷ (3 + 3) = 0.5: half the late orders were flagged.
*Why not the others:* A: precision and recall swapped. C: 3 ÷ 10 and 5 ÷ 20 divide by the wrong counts. D: 3 ÷ 20 divides by all the orders, not by the late ones.

**2. C.** scikit-learn puts the truth on the rows and the prediction on the columns, with 0 (on time) first. The second row holds the late orders; its first column, those predicted on time: the 596 missed (false negatives). The matrix is [[TN, FP], [FN, TP]].
*Why not the others:* A: 854, top right, are on-time orders predicted late: false alarms. B: 76, bottom right, are the caught late orders. D: 17,077, top left, are the on-time orders correctly left alone.

**3. D.** Accuracy = (TP + TN) ÷ all. Doing nothing gets all 17,931 on-time orders right; the list gives up 854 of them as false alarms and gains 76 caught, so (76 + 17,077) ÷ 18,603 = 92.21% against 17,931 ÷ 18,603 = 96.39%. When the positive class is rare, accuracy mostly measures how rare it is.
*Why not the others:* A: accuracy counts every order. B: both were scored on the same 18,603 exam orders. C: both are scored on the same orders; the difference is in the boxes, not in the month.

**4. B.** F1 = 2 × 0.0361 × 1 ÷ (0.0361 + 1) = 0.0722 ÷ 1.0361 = 0.0697. The harmonic mean is pulled towards the smaller number, so a model that calls everything positive cannot hide behind its perfect recall.
*Why not the others:* A: 0.0361 is its precision. C: 0.518 is the plain mean, the one F1 avoids. D: 1.0 is its recall.

**5. C.** Both F1s are about 0.080, but the threshold 0.2 is careful (49 caught, 503 false alarms, 623 missed) and 0.05 is eager (654 caught, 14,896 false alarms, 18 missed). F1 weighs a miss and a false alarm the same, and one number cannot say which mistakes were made. F2 (0.0756 against 0.1793) and F0.5 tell them apart.
*Why not the others:* A: for a team that can make 930 calls, 15,550 calls and 552 calls are very different jobs. B: more decimals do not show the kind of mistake. D: F1 is not steady in the threshold: it peaks (0.1472 near 0.11) and falls on both sides.

**6. C.** Recall = TP ÷ all late orders: the bottom is fixed, and a lower threshold can only add caught orders. Precision = TP ÷ everything called late: both top and bottom grow, and a band of probabilities can hold more on-time orders than the band above it, as the shop showed between 0.2, 0.15 and 0.12.
*Why not the others:* A: precision usually falls when the threshold falls; it ends at the base rate, 0.0376 at 0.03. B: recall rises when the threshold falls. D: accuracy fell from 0.9639 to 0.0774 as false alarms piled up.

**7. D.** Micro adds TP, FP and FN over all classes before dividing. Each wrong answer is one FP and one FN, each right answer one TP, so summed TP + FP = summed TP + FN = all products, and precision = recall = F1 = right ÷ all = 1,126 ÷ 3,783 = 0.2976. Macro is lower because the small categories (`auto` F1 0.0532) count as much as the big ones.
*Why not the others:* A: the classes have very different sizes (166 to 612 test products). B: micro keeps every product; it is macro that gives small classes extra weight. C: the equality is exact, not rounding.

**8. A.** With nothing called late, TP + FP = 0, and precision is 0 ÷ 0. scikit-learn's default `zero_division="warn"` returns 0 and prints "Precision is ill-defined and being set to 0.0 due to no predicted samples". `zero_division=1.0` would return 1, `np.nan` NaN. F1 here is 0, defined: 0 ÷ (0 + 0 + 2).
*Why not the others:* B: 1 is what `zero_division=1.0` returns, not the default. C: NaN only with `zero_division=np.nan`. D: scikit-learn does not stop; it warns.

**9. A.** A false positive here (a real email called spam) can lose something important; a false negative (a spam in the inbox) costs a second. So the "spam" calls must be right: precision first, and the threshold is set high.
*Why not the others:* B: finding every spam at any cost would move real emails too. C: accuracy hides the kind of mistake, like on the shop. D: a count of spam found is recall in disguise; it says nothing about the real emails lost in the spam folder.

**10. B.** Fβ = (1 + β²) P R ÷ (β² P + R). With β = 2: B gives 5 × 0.5 × 0.75 ÷ (2 + 0.75) = 0.682, A gives 1.875 ÷ (3 + 0.5) = 0.536. F2 counts a miss 4 times as much as a false alarm in the bottom, so the eager model wins.
*Why not the others:* A: F0.5 favours precision and prefers A (0.682 against 0.536). C: both have accuracy 0.92. D: only β = 1 gives them the same score.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. When do you care about precision, and when about recall?

- **Ask which error costs more.** **Precision** = TP ÷ (TP + FP) matters when a **false positive** is expensive or the action has limited capacity; **recall** = TP ÷ (TP + FN) matters when a **false negative** is expensive and a positive is cheap to verify.
- **Precision first:** spam filtering (a lost real email), blocking accounts or cards, alerting (alert fatigue), a call list with fixed capacity (Leo's 930 calls: make each call count; at a fixed k, precision@k and recall@k move together).
- **Recall first:** disease screening, first-stage fraud flags reviewed by humans, the retrieval stage of RAG (the generator can only use what was retrieved), safety-critical detection.
- **Both, in stages:** a **cascade**: a high-recall candidate stage, then a high-precision stage.
- **The lever is the threshold:** lowering it raises recall and usually lowers precision. On our late-delivery model: threshold 0.5 gives precision 0.67, recall 0.003; 0.1 gives 0.075 and 0.70. Choose the operating point from the costs and the capacity ('The threshold is a business decision'), or summarize with **F-beta** (F2 for recall, F0.5 for precision).
- **Mind the base rate:** precision depends on the prevalence of positives (a random list has precision = base rate, 3.61% here); recall and specificity do not directly.

#### 2. Why can accuracy mislead, and what do you report instead?

- **Imbalance:** with 3.61% positives, "always negative" scores 96.39% accuracy and catches nothing (93.23% on all 96,470 orders). Our useful list (top 930) scores lower, 92.21%, because accuracy weighs its 854 false positives the same as misses, and the large TN count dominates.
- **Report:** the **confusion matrix** (four counts), **precision** and **recall** of the rare class (at the operating point the business uses), **F1/F-beta** if one number is needed, always next to the **baseline** and the **base rate** (and the lift: 0.0817 ÷ 0.0361 = 2.26 here).
- **Threshold-free views** for ranking quality, PR curves and ROC-AUC, come later in the phase ('ROC-AUC by hand', 'ROC or precision-recall?').
- **Uncertainty:** recall measured on 672 positives has a standard error of about 1.2 points; report a range.

#### 3. Why is F1 the harmonic mean of precision and recall and not the plain mean?

- **Definition:** F1 = 2PR ÷ (P + R) = 2TP ÷ (2TP + FP + FN). The **harmonic mean** is dominated by the smaller value (1 ÷ F1 is the mean of 1 ÷ P and 1 ÷ R), so F1 is high only if both are high.
- **Example:** predict everything positive on our exam: P = 0.0361, R = 1. The arithmetic mean says 0.518; F1 says 0.0697.
- **Properties:** F1 ignores **true negatives** (good for rare positives: 17,077 TNs cannot inflate it), weighs FP and FN equally, and is not symmetric in the classes (it depends on which class is called positive).
- **Generalization:** **F-beta** = (1 + β²) PR ÷ (β² P + R), recall weighted β times as much.

#### 4. Write precision, recall and F1 from scratch, for a given threshold. What about division by zero?

```python
import numpy as np


def prf_at_threshold(y_true, scores, threshold=0.5, zero_division=0.0):
    y_true = np.asarray(y_true)
    y_pred = (np.asarray(scores) > threshold).astype(int)  # strictly above
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    precision = tp / (tp + fp) if tp + fp else zero_division
    recall = tp / (tp + fn) if tp + fn else zero_division
    denom = 2 * tp + fp + fn
    f1 = 2 * tp / denom if denom else zero_division
    return precision, recall, f1
```

- **Edge cases:** no predicted positives → precision is 0/0; no actual positives → recall is 0/0; F1 is 0/0 only when TP = FP = FN = 0 (computing it from counts avoids a spurious 0/0 when only precision is undefined). scikit-learn's `zero_division` default is `"warn"` (returns 0 and raises `UndefinedMetricWarning`); 0, 1 or `np.nan` (excluded from macro/weighted averages) can be chosen.
- **Test it** against `sklearn.metrics.precision_score`, `recall_score`, `f1_score` on random labels and on the edge cases (ours matched in every case).
- **Choosing the threshold:** sweep the sorted scores with cumulative TP counts (one pass, O(n log n)), then pick by cost or capacity; the F1-maximizing threshold is one simple rule (0.1095 on our exam, F1 0.147), not a business answer.

#### 5. Explain macro, micro and weighted averaging. When do you use which?

- **Per class:** treat each class as positive in turn (one-vs-rest): precision = diagonal ÷ column sum, recall = diagonal ÷ row sum of the confusion matrix.
- **Macro:** unweighted mean over classes; every class counts equally, so it exposes poor rare classes (ten product categories: macro F1 0.2462).
- **Micro:** pool TP, FP, FN over classes, then compute; every example counts equally. For single-label multiclass, micro P = micro R = micro F1 = **accuracy** (0.2976).
- **Weighted:** mean weighted by **support**; follows class sizes (0.2757). Weighted recall always equals accuracy, and weighted F1 can fall outside the range of weighted precision and recall (it did: 0.2757 below both 0.2985 and 0.2976).
- **Use:** macro when minority classes matter as much as majority ones; micro/accuracy when every example matters equally; always state which one, and how undefined classes were handled.

#### 6. Two models have the same F1. Are they equally good?

- **Not necessarily.** F1 fixes a particular balance of FP and FN; two models (or thresholds) can reach it with opposite errors. Made-up: precision 0.75 / recall 0.5 and 0.5 / 0.75, both F1 0.60 and accuracy 0.92. On our exam: threshold 0.2 (F1 0.0801: 503 FP, 623 FN) and 0.05 (F1 0.0806: 14,896 FP, 18 FN).
- **Look at:** the confusion matrices, precision and recall at the operating point, and the **cost** of each error type and the **capacity** to act; use F-beta or an expected cost to encode the preference.
- **Also ask:** is the difference within noise (bootstrap or standard error), and is it the same model at different thresholds (then compare threshold-free curves instead)?

### Answers: practice

The four gaps of `gym/094-precision-and-recall/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `confusion_counts()`, replace `return Counts(0, 0, 0, 0)` with:

```python
tp = int(np.sum((y_true == 1) & (y_pred == 1)))  # caught
fp = int(np.sum((y_true == 0) & (y_pred == 1)))  # false alarm
fn = int(np.sum((y_true == 1) & (y_pred == 0)))  # missed
tn = int(np.sum((y_true == 0) & (y_pred == 0)))  # correctly ignored
return Counts(tp, fp, fn, tn)
```

Each `(a == x) & (b == y)` is a mask with one True or False per order, and `np.sum()` counts the Trues. `int()` turns NumPy's number into a plain Python one. For the ten orders: 2, 2, 1, 5.

**Gap 2**, in `precision()`, replace `return 0.0` with:

```python
if tp + fp == 0:  # nothing was called late
    return zero_division
return tp / (tp + fp)
```

**Gap 3**, in `recall()`, replace `return 0.0` with:

```python
if tp + fn == 0:  # nothing was late
    return zero_division
return tp / (tp + fn)
```

**Gap 4**, in `f1()`, replace `return 0.0` with:

```python
if tp + fp + fn == 0:  # nothing late and nothing called
    return zero_division
return 2 * tp / (2 * tp + fp + fn)
```

The form with the counts is the harmonic mean of precision and recall, and it stays defined when only one of them is 0 ÷ 0: nothing called late with 2 late orders missed gives 0 ÷ 2 = 0. For the ten orders: 4 ÷ 7 = 0.5714.

---

<!-- nav:start -->
**Previous:** [093 · Review: a daily batch pipeline](../phase-08-python-pipelines/093-review-a-daily-batch-pipeline.md) · **Next:** [095 · The threshold is a business decision](095-the-threshold-is-a-business-decision.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 14 iterations)
<!-- nav:end -->
