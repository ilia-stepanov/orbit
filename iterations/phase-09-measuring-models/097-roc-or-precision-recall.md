# 097 · ROC or precision-recall?

`ML` · `Lab` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** judge a model whose positive class is very rare, and see one famous number mislead. Orbit Pay handles card payments, and about one payment in six hundred is a fraud. Load the public set of 284,807 card payments that plays this part (confirm its size, source and license), split it by time, train one plain model, and score its 59,942 exam payments two ways: the ROC-AUC of 'ROC-AUC by hand' says **0.9785**, close to perfect; the precision-recall curve, built from the same sorted walk, says **0.7436**, and shows the price behind the ROC number: to catch 90% of the frauds, Orbit Pay would block **37 honest payments for every fraud caught**. Write the precision-recall curve and average precision by hand, check them against scikit-learn, see why the area under the curve is not measured with straight lines, compare with the late-delivery model, change the share of frauds on purpose and watch one curve move while the other stands still.

**You will learn:** the precision-recall curve (PR curve), drawn from the walk down the sorted scores, with precision instead of the false positive rate; average precision, Σ (R_k − R_{k−1}) × P_k, read out loud and worked on eight orders and on the fraud exam, and its second reading, the mean precision at the frauds; why scikit-learn does not measure the area with trapezoids (a straight line between two distant points promises precisions nobody reaches: yes/no answers score 0.7443 that way against 0.5244 honestly); what "PR-AUC" means and why you say which one you computed; the floor of each curve, 0.5 for ROC and the base rate for PR, and the lift above it; why ROC looks perfect on rare positives (its false positive rate divides by 59,865 honest payments, precision by the flagged ones), with the formula that links the two; how to turn a point of each curve into a business sentence; how ROC-AUC stays put and average precision moves when only the share of frauds changes; how sure both numbers are on 77 frauds; when ROC is the right choice and when PR is; and the answer to "when is PR-AUC a better choice than ROC-AUC?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Score, threshold, positive:** a model gives every example a score (here a probability, a number from 0 to 1); a threshold turns it into yes or no; the **positive** class is the one we look for (a fraud, a late order), not a good thing ('The first model, end to end').
- **The four boxes and their scores:** caught (true positive, **TP**), false alarm (false positive, **FP**), missed (false negative, **FN**), correctly ignored (true negative, **TN**). **Precision** = TP ÷ (TP + FP), of the flagged, the share that are positive; **recall** = TP ÷ (TP + FN), of the positives, the share flagged; the **base rate** is the share of positives among all examples ('Precision and recall').
- **ROC curve, ROC-AUC:** the points (false positive rate, true positive rate) of every threshold, with FPR = FP ÷ (FP + TN) and TPR = recall; ROC-AUC is the area under it, the chance that a random positive gets a higher score than a random negative (0.5 a coin, 1 perfect). The late-delivery model scored **0.7343** ('ROC-AUC by hand').
- **The walk:** sort the examples by score from the highest down and keep running counts of positives and negatives passed; every step is one threshold. Equal scores are one step ('ROC-AUC by hand').
- **Operating point, break-even:** an operating point is one threshold with what it gives; a call pays for itself when the precision of the calls is above the break-even 0.0769 ('The threshold is a business decision').
- **Bootstrap:** drawing n cases from our n at random with replacement, many times, to see how much a score moves ('Is the difference real?').
- **NumPy, pandas, scikit-learn, pytest, Parquet:** NumPy is the Python library for fast math on arrays of numbers; pandas the library of tables (DataFrames) with named columns; scikit-learn the well-known library of ready-made models and scores; pytest the tool that runs tests; Parquet a file format that stores a table column by column ('File formats').

> **From Ada, security and privacy:** Orbit Pay starts taking card payments next month, and a vendor offers us a fraud model "with an AUC of 0.98". About one payment in six hundred is a fraud. Every fraud we miss is money stolen from a customer, and every honest payment we block is a customer standing at a till with a refused card. Before I sign, tell me what 0.98 means for those two kinds of people, and which number I should ask the vendor for instead.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Download the payments, run the lab, compute average precision by hand, change the base rate | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'ROC-AUC by hand', whose curve this page puts next to another one; one from 'Precision and recall' (the score that the new curve draws); two from 'The threshold is a business decision' (precision as the money test of a list, and what happens when the share of positives changes); Three come from further back: the average precision of 'Search scores', which this page turns into one number for a whole curve, the split by time of 'Look before you model', and the category columns of 'pandas, Polars and DuckDB'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 097` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **score** is the number a model gives each example (higher = more likely positive); **TP, FP, FN, TN** are the four boxes (caught, false alarm, missed, correctly ignored); **ROC-AUC** is the chance that a random positive scores higher than a random negative.

**1.** *(review: 'ROC-AUC by hand')* Credit scoring often reports a model's ranking quality as the **Gini coefficient**, 2 × AUC − 1. What is it for the late-delivery model, whose ROC-AUC is 0.734?

- A. 0.234
- B. 0.468
- C. 0.734
- D. 0.867

**Your answer:**

**2.** *(review: 'ROC-AUC by hand')* A late order and an on-time order have exactly the same score, 0.6. Why does the ROC curve make a diagonal step there instead of a step up and a step right?

- A. scikit-learn drops tied orders before it draws the curve
- B. A tie counts as a win for the late order, which moves the curve up first
- C. No threshold can put one of the two above the line and the other below it: they cross together, one step right and one step up at once
- D. Ties are rounded to the nearest point of the curve

**Your answer:**

**3.** *(review: 'ROC-AUC by hand')* On the late-delivery exam the whole ROC-AUC is 0.734, while scikit-learn's partial AUC up to a false positive rate of 0.05 (rescaled: 0.5 for a coin, 1 for perfect) is 0.5218. What does the second number say?

- A. In the left part of the curve, where a short list of calls works, the model is much closer to a coin than 0.734 suggests
- B. The model is worse than a coin on the riskiest orders
- C. The partial AUC is always about 0.5, whatever the model
- D. 0.734 was computed wrongly and should be 0.5218

**Your answer:**

**4.** *(review: 'Precision and recall')* That page pictured a fisherman's net. Which score is "the share of the catch that is fish rather than old boots"?

- A. Recall
- B. Precision
- C. Specificity
- D. Accuracy

**Your answer:**

**5.** *(review: 'The threshold is a business decision')* With the prices agreed with Sam and Leo, a call pays for itself when at least 1 called order in 13 is really late, a break-even of 0.0769. Which score of a list of calls must be above 0.0769 for the calls to pay?

- A. Its recall, TP ÷ (TP + FN)
- B. Its specificity, TN ÷ (TN + FP)
- C. Its accuracy, (TP + TN) ÷ all
- D. Its precision, TP ÷ (TP + FP)

**Your answer:**

**6.** *(review: 'The threshold is a business decision')* A threshold chosen on spring months, when 10.11% of the orders were late, lost money in the summer, when 3.61% were. What is the name of a change in the share of positives between two periods?

- A. Overfitting
- B. Target leakage
- C. Regularization
- D. Prior shift

**Your answer:**

**7.** *(review: 'Search scores')* A case of the golden set needs 2 chunks (pieces of the documents), and the search returns them at ranks 2 and 4 of its top 10. With that page's average precision (the precision@i at every rank i that holds a relevant result, added up and divided by the number of relevant results), what is AP@10?

- A. 0.5
- B. 0.667
- C. 0.75
- D. 1.0

**Your answer:**

**8.** *(review: 'ROC-AUC by hand')* The 95% bootstrap interval of the late-delivery AUC was 0.7178 to 0.7509. What drives the width of such an interval most?

- A. All 18,603 exam orders equally
- B. The smaller group: the 672 late orders
- C. The 17,931 on-time orders
- D. The number of distinct probabilities

**Your answer:**

**9.** *(review: 'Look before you model')* After a random split of the shop's orders (shuffle, then cut off a fifth), what share of the training orders were bought after a typical test order?

- A. 0.0%
- B. 3.6%
- C. 19.3%
- D. 50.0%

**Your answer:**

**10.** *(review: 'pandas, Polars and DuckDB')* A column holds only two different texts, '0' and '1', in a pandas **category** column (a dtype, the type of a column's values). What does such a column store?

- A. The text of each row, once per row
- B. One floating-point number per row
- C. The distinct values once, plus a short whole-number code per row that points into them
- D. Only the rows whose value is '1'

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Orbit Pay's data and its split, one plain model and two very different numbers, the precision-recall curve from the walk you know, average precision, why not trapezoids, why ROC looks perfect, the floor of each curve, the base rate experiment, how sure the numbers are, and when to use which. Every new word is explained the first time it appears. Every number comes from [`roc_or_pr.py`](../../labs/097-roc-or-precision-recall/roc_or_pr.py) (practice step 2), run on this server; its full output is in [`results.md`](../../labs/097-roc-or-precision-recall/results.md).

### 1. Orbit Pay's payments

Orbit Pay has no history yet, so a public dataset plays its part: **"Credit Card Fraud Detection"**, collected by the Machine Learning Group of ULB (Université Libre de Bruxelles, a university in Belgium) and Worldline (a company that processes card payments). It holds the card payments of European cardholders over **two days of September 2013**. We checked it on this server (lab part 1) and on its two web pages:

| What | Value |
|---|---|
| Size | **284,807 payments**, 31 columns, no missing value; a 73,231,184-byte Parquet file |
| Frauds | **492**, a share of 0.173%: **one payment in 579** |
| Columns | `Time` (seconds since the first payment, 0 to 172,792: 48 hours), `V1` to `V28`, `Amount` (euros, 0 to 25,691.16), `Class` (1 = fraud, 0 = legitimate) |
| Where we download it | OpenML (an open website of datasets for machine learning), [dataset 1597](https://www.openml.org/d/1597), as one Parquet file, no account needed |
| License | "Public" on OpenML; the original page on [Kaggle](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud) (a website of datasets and competitions) lists the Open Database License with the Database Contents License, open licenses that allow use with credit |
| Cite | Andrea Dal Pozzolo, Olivier Caelen, Reid A. Johnson and Gianluca Bontempi, *Calibrating Probability with Undersampling for Unbalanced Classification*, IEEE Symposium on Computational Intelligence and Data Mining (CIDM), 2015 |

Three things to know about the columns. **V1 to V28 are disguised.** The real details of a payment (shop, country, card) are secret, so the bank turned them with **PCA** (principal component analysis, a rotation of the columns into new ones that keep most of their spread). The model can use them; nobody can read them. **Class** is stored in the file as a pandas category of the texts '0' and '1'; the loader turns it into the whole numbers 0 and 1. And **1,081 rows are exact copies** of an earlier row; we keep them, as the original data does. The Kaggle page itself recommends this page's subject: measure with "the Area Under the Precision-Recall Curve (AUPRC). Confusion matrix accuracy is not meaningful for unbalanced classification".

**Split by time.** Orbit Pay will score tomorrow's payments with a model trained on yesterday's, and frauds come in bursts (a stolen card is used several times within minutes). A random split would put payments of the same burst on both sides, the leak of 'Look before you model'. So the loader cuts at **hour 40 of the 48**: every payment before it trains the model, every payment from it on is the **exam** (the test set, never seen while training).

| Part | Hours | Payments | Frauds | Base rate |
|---|---|---|---|---|
| training | 0 to 40 | 224,865 (79.0%) | 415 | 0.185%, one in 542 |
| exam | 40 to 48 | 59,942 | **77** | **0.128%, one in 778** |

The **base rate** is the share of positives: 77 ÷ 59,942 = 0.00128. Data in which one class is far rarer than the other is called **imbalanced data**. The loader, the split and the counts are in the product, [`src/orbit/models/fraud/data.py`](../../src/orbit/models/fraud/data.py) (`load_payments()`, `split_by_time()`, `CUT_SECONDS = 144,000`), because the next pages of the phase use the same payments and the same exam.

### 2. One plain model, two numbers

The model is the plainest that gives a probability, the same kind as the late-delivery model: put every column on one scale (scikit-learn's `StandardScaler`: each value minus the training average, divided by the training spread, so that `Amount` in euros does not dwarf `V1`), then a logistic regression ('Logistic regression by hand') on the 29 inputs `V1` to `V28` and `Amount`. `Time` is left out: "seconds since the file started" means nothing for a new payment. The settings, checked with `help()` in scikit-learn 1.10:

- **`alpha=1.0`, the default: scikit-learn's `LogisticRegression` regularizes by default.** It adds the price 0.5 × alpha × (sum of the squared weights) ÷ n to the log loss (an L2 price, 'Regularization: L1 and L2'). With n = 224,865 payments the price is tiny: with `alpha=0`, the plain model, the exam scores barely move (lab part 2: ROC-AUC 0.9781, average precision 0.7415).
- `max_iter=1000` instead of the default 100: the most rounds the solver may take. It needed **17**, and trained in about **0.5 seconds** (median of 3 fits).
- Everything else at its default (`l1_ratio=0.0`, `solver="auto"`, `class_weight=None`: a fraud counts as much as an honest payment; weighting it up is a subject of 'Rare classes').

Why scikit-learn's model and not our own of 'Logistic regression by hand'? Both would do ('Logistic regression by hand' showed that ours lands on scikit-learn's weights to four decimals), but this one is the product model that the next pages reuse ([`src/orbit/models/fraud/model.py`](../../src/orbit/models/fraud/model.py)), and the subject of this page is the measuring, not the training.

On the 59,942 exam payments (lab part 2):

| Number | The fraud model | A coin (random scores, seed 0) |
|---|---|---|
| ROC-AUC | **0.9785** | 0.4913 |
| Average precision (part 4) | **0.7436** | 0.00129 |

0.9785 means that a random fraud outranks a random honest payment 97.85% of the time: the vendor's "0.98". The second number, built from precision, is much lower. Both are right; they answer different questions. The rest of the page finds out which question Ada needs answered.

### 3. The precision-recall curve: the same walk, another second number

The ROC curve of 'ROC-AUC by hand' walks down the sorted scores and records, at every step, (FPR, TPR). The **precision-recall curve** (PR curve) walks down the same list and records **(recall, precision)**: of the positives, the share caught so far, and of everything flagged so far, the share that is positive.

**The eight made-up orders** of 'ROC-AUC by hand' (3 positives, 5 negatives, D and E tied at 0.6), from the highest score down (lab part 0):

| Flag if score ≥ | TP | FP | Precision TP ÷ (TP + FP) | Recall TP ÷ 3 | Gain in recall | Gain × precision |
|---|---|---|---|---|---|---|
| 0.9 (A, positive) | 1 | 0 | 1 ÷ 1 = 1.000 | 0.333 | 0.333 | 0.3333 |
| 0.8 (B) | 1 | 1 | 1 ÷ 2 = 0.500 | 0.333 | 0 | 0 |
| 0.7 (C, positive) | 2 | 1 | 2 ÷ 3 = 0.667 | 0.667 | 0.333 | 0.2222 |
| 0.6 (D and E, tied; E positive) | 3 | 2 | 3 ÷ 5 = 0.600 | 1.000 | 0.333 | 0.2000 |
| 0.4 (F) | 3 | 3 | 0.500 | 1.000 | 0 | 0 |
| 0.3 (G) | 3 | 4 | 0.429 | 1.000 | 0 | 0 |
| 0.2 (H) | 3 | 5 | 3 ÷ 8 = 0.375 | 1.000 | 0 | 0 |

Read the walk as a path. **A positive raises recall and precision** (one more catch among the flagged). **A negative leaves recall where it is and lowers precision** (one more false alarm). So the PR curve is a saw: it climbs at every positive and falls at every negative, and unlike the ROC curve it does not always go one way. Its last point, everything flagged, has recall 1 and a precision equal to the **base rate**, 3 ÷ 8 = 0.375: when you flag everybody, the flagged are as mixed as the whole list. scikit-learn's `precision_recall_curve` returns these points (from the lowest threshold up) plus one more, (recall 0, precision 1), with no threshold, so that the curve starts on the left edge; our `precision_recall_curve()` in [`src/scratch/metrics/pr.py`](../../src/scratch/metrics/pr.py) gives the same arrays, also with ties.

**The top of the fraud exam** (lab part 3): the 16 highest probabilities, from 0.999923 down to 0.988755, are all frauds (precision 1 for recall 1/77, 2/77, ..., 16/77 = 0.208). The 17th payment is the first false alarm; the 17th fraud comes 18th (precision 17 ÷ 18 = 0.944). Precision is still 0.93 when 39 frauds are caught (recall 0.51). Then the frauds thin out, and the last fraud sits at place 24,978 of the 58,418 distinct probabilities: to catch it, the walk passes 24,901 honest payments, a precision of 0.0031.

The picture of the whole PR curve of the fraud model (lab part 4; recall goes right, precision up):

```
   1.00 |**********          *****
        |          **********     ***
        |                            *
        |                             **
   0.75 |                               ***
        |                                  **
        |                                    ***
        |                                       *
   0.50 |
        |                                        *
        |
        |                                         *
   0.25 |
        |                                          *
        |
        |                                           **
   0.00 |                                             ******
        ---------------------------------------------------
        0                     recall 0.5                 1
```

High and flat to about recall 0.8, then a cliff: the last fifth of the frauds look like honest payments to this model, and catching them means flagging thousands.

### 4. Average precision: one number for the PR curve

The ROC curve has its area. For the PR curve, scikit-learn gives **average precision (AP)**:

> AP = Σ (R_k − R_{k−1}) × P_k

Read it as "average precision is the sum, over the steps k of the walk, of the gain in recall at that step times the precision at that step". R_k is the recall after step k, R_{k−1} the recall before it (R_0 = 0), P_k the precision after step k, Σ means "add up". A step that catches no positive adds no recall, so it adds nothing; only the steps that catch positives count, each weighted by the share of positives it catches.

**Worked on the eight orders** (the last two columns of the table above): only three steps catch a positive, each adding 1 ÷ 3 of recall:

> AP = 1/3 × 1 + 1/3 × 0.667 + 1/3 × 0.600 = 0.3333 + 0.2222 + 0.2000 = **0.7556**

scikit-learn's `average_precision_score` gives 0.7556 too. Notice the tie: D and E cross together, so E is caught at the precision of the whole step, 3 ÷ 5, not 3 ÷ 4.

**A second reading.** Each step that catches m positives adds m ÷ n_pos of recall, so AP gives every positive the weight 1 ÷ n_pos and the precision of the step where it is caught. In other words, **AP is the mean, over the positives, of the precision at the place where each is found** (a tied group sharing the precision at its end). Picture a search engine: for every relevant answer, look at how clean the list is down to that answer, and average. 'Search scores' computed the same AP (and its mean over many questions, MAP) for the assistant's search results.

**Worked on the fraud exam:** the first 16 frauds are found at precision 1, the 17th at 17 ÷ 18 = 0.944, ..., the 39th at 39 ÷ 42 = 0.929, ..., the 77th at 77 ÷ 24,978 = 0.0031. The mean of the 77 precisions is **0.7436**, ours by both readings and scikit-learn's, to every printed digit (lab part 2).

**"PR-AUC".** People say PR-AUC for "the area under the PR curve", and libraries compute that area in different ways: scikit-learn's average precision (steps, as above), trapezoids (part 5), or older "interpolated" versions that replace each precision by the best precision at any higher recall (used, for example, in competitions on finding objects in pictures). They give different numbers. **Say which one you report.** On this page PR-AUC means average precision.

### 5. Why not trapezoids?

'ROC-AUC by hand' measured the ROC area with **trapezoids**: a straight line between neighbouring points, and the area of each strip under it. Why does scikit-learn not do the same for the PR curve? Its documentation says it: average precision "is different from computing the area under the precision-recall curve with the trapezoidal rule, which uses linear interpolation and can be too optimistic". **Linear interpolation** means drawing a straight line between two points and believing the values on it.

On a ROC curve, any point on the straight line between two operating points can really be reached (flag everything above the higher threshold, plus a random share of the examples between the two thresholds), so the line is honest. On a PR curve it is not: between two points far apart, the precisions in between are lower than the straight line promises, because precision is a ratio, not a share of one fixed group. The lab measured both areas (lab part 8):

| Scores of the fraud model | Average precision | Trapezoids |
|---|---|---|
| its probabilities (58,418 points) | 0.7436 | 0.7427 |
| its yes/no answers at 0.5 (`predict()`: 48 flagged, 44 frauds) | **0.5244** | **0.7443** |
| one score for everybody | **0.0013** | **0.5006** |

With the full curve, the points are close together and the two areas nearly agree. With **yes/no answers**, the curve has only three points: (recall 0, precision 1), the one real point (recall 44 ÷ 77 = 0.571, precision 44 ÷ 48 = 0.917), and (recall 1, precision 0.0013). The trapezoid draws a straight line from (0.571, 0.917) to (1, 0.0013) and claims that recall 0.8 comes at a precision of about 0.43. The yes/no answers cannot do that: they offer "flag the 48" or "flag everybody", and the only way to reach recall 0.8 with them is to flag a random part of the other 59,894 payments as well (about 32,000 of them), a precision of about 0.002. The probabilities knew which payments to add; the yes/no answers threw that away, and the line credits them with a model they no longer have. The trapezoid makes the yes/no answers look **as good as the whole model** (0.7443 against 0.7436). And a score that **knows nothing** gets 0.5006, because the line from the starting point (0, 1) to (1, base rate) covers half the square. Average precision gives it 0.0013, the base rate, which is the truth.

Two rules follow: compute AP (or any PR area) from **scores**, never from yes/no answers; and do not compute `auc(recall, precision)` and call it PR-AUC.

### 6. Why ROC looks perfect

The two curves use the same walk and the same TP. They differ in what they divide the false alarms by:

- **FPR = FP ÷ (FP + TN)**: false alarms divided by **all 59,865 honest payments**.
- **Precision = TP ÷ (TP + FP)**: catches divided by **everything flagged**.

With frauds this rare, the honest payments are so many that thousands of false alarms are a small FPR, while next to 70 catches they swamp the flagged list. The lab put both curves at the same thresholds (lab part 4: for each recall target, the highest threshold that reaches it, found by binary search on the walk, halving the part of the list left to look at each step):

| Recall target | Threshold | TP | FP | FPR (ROC) | Precision (PR) | False alarms per fraud caught |
|---|---|---|---|---|---|---|
| 0.5 | 0.6267 | 39 | 3 | 0.00005 | 0.9286 | 0.08 |
| 0.7 | 0.1254 | 54 | 21 | 0.00035 | 0.7200 | 0.39 |
| **0.8** | **0.0473** | **62** | **44** | **0.00073** | **0.5849** | **0.71** |
| 0.85 | 0.0074 | 66 | 313 | 0.00523 | 0.1741 | 4.74 |
| **0.9** | **0.0023** | **70** | **2,563** | **0.04281** | **0.0266** | **36.61** |
| 0.95 | 0.0007 | 74 | 10,537 | 0.17601 | 0.0070 | 142.39 |
| 1.0 | 0.0003 | 77 | 24,901 | 0.41595 | 0.0031 | 323.39 |

The ROC curve of the same model (lab part 4; FPR goes right, recall up):

```
1.00 |             **************************************
     |   **********
     | **
     |
0.75 |
     |
     |
     |
0.50 |
     |
     |
     |
0.25 |
     |
     |
     |
0.00 |*
     ---------------------------------------------------
     0                     FPR 0.5                 1
```

It leaps to the top-left corner. The point "recall 0.9" sits at FPR 0.043, which on this picture is a hair from the left edge: it looks excellent. The same point on the PR curve has precision **0.0266**: of 2,633 flagged payments, 70 are frauds. **The ROC curve hides the cost in a denominator of 59,865.**

**The formula that links them.** Write π (the Greek letter pi, here not 3.14) for the base rate. Of all payments, a share π are frauds, and the flagged frauds are TPR × π of all payments; the flagged honest ones are FPR × (1 − π). So

> precision = TPR × π ÷ (TPR × π + FPR × (1 − π))

Read it as "precision is the true positive rate times the base rate, divided by that plus the false positive rate times one minus the base rate". Worked at recall 0.9 (TPR 0.9091, FPR 0.04281, π = 0.001285): 0.9091 × 0.001285 = 0.001168; 0.04281 × 0.998715 = 0.042755; precision = 0.001168 ÷ (0.001168 + 0.042755) = **0.0266**, the table's number. A ROC point says nothing about precision until you know π; when π is tiny, even a tiny FPR outweighs it.

**Business sentences.** Each operating point is a sentence for Ada (the exam is the last 8 hours of payments of the second day):

- **Recall 0.8, a point on both curves:** "to catch 80% of the frauds, we block **0.71 honest payments per fraud caught**: 44 honest customers refused in 8 hours, to stop 62 frauds". On the ROC curve this is FPR 0.0007; on the PR curve, precision 0.58.
- **Recall 0.9:** "to catch 90%, we block **37 honest payments per fraud caught**: 2,563 refused cards in 8 hours, to stop 8 more frauds than at 80%". The ROC curve calls this FPR 0.043, "4% of honest payments", which sounds small until you count them.

False alarms per catch is FP ÷ TP = (1 − precision) ÷ precision: one more way of reading the PR curve, and the one a person at a till feels. Which point Orbit Pay chooses depends on the price of a stolen payment against a refused card, the method of 'The threshold is a business decision'.

### 7. The floor of each curve

What does a model that knows nothing score? On a ROC curve, random scores walk along the diagonal: **ROC-AUC 0.5**, whatever the share of positives. On a PR curve, a random list has, at every depth, the base rate as its precision ('Precision and recall': "a random list always has the base rate as its precision"). So its curve is a flat line at height π, and **its average precision is about the base rate**. Lab part 2: a coin scored 0.4913 on ROC and **0.00129** on AP, against a base rate of 0.00128. The flat line at the base rate is called the **no-skill line** of the PR curve.

So an AP is read **against its own floor**. The ratio AP ÷ base rate is the **lift** of 'Precision and recall', for the whole curve. Our two models side by side (lab part 5, which reads the late-delivery model from the shop's database):

| Model | Exam | Positives | Base rate | ROC-AUC | AP | AP ÷ base rate | Coin AP |
|---|---|---|---|---|---|---|---|
| fraud (Orbit Pay) | 59,942 | 77 | 0.00128 | **0.9785** | **0.7436** | 579 | 0.00129 |
| late delivery | 18,603 | 672 | 0.03612 | **0.7343** | **0.0840** | 2.3 | 0.03607 |

The late-delivery model of the phase has an AP of **0.0840**: barely more than twice its floor of 0.0361. Its ROC-AUC, 0.7343, is "fair"; its AP says that its flagged lists are mostly on-time orders at every depth (at recall 0.8 it calls 8,043 customers for 538 late parcels: **13.9 needless calls per late order caught**, precision 0.0669, below the break-even of 0.0769 of 'The threshold is a business decision'). The fraud model is far better on both: the vendor's number is not a lie. The point is that 0.98 alone tells Ada nothing about refused cards; the PR curve does.

Never compare the AP of two datasets with different base rates as if they were on one scale: AP 0.08 on the deliveries and 0.74 on the frauds are measured from floors of 0.036 and 0.0013.

### 8. Change the base rate, keep the scores

'ROC-AUC by hand' showed on the deliveries that counting every on-time order ten times leaves ROC-AUC unchanged and divides precision at one threshold. Here the same experiment on the frauds, with the whole PR curve: keep every fraud and keep each honest exam payment with a chance of 1 in k (seed 6), or count each honest payment ten times (lab part 6). **The model and its scores never change**; only the share of frauds does:

| Exam version | Payments | Base rate | ROC-AUC | AP | Coin AP | At recall 0.8: precision | False alarms per catch |
|---|---|---|---|---|---|---|---|
| every honest payment ×10 | 598,727 | 0.00013 | 0.9785 | **0.5112** | 0.00013 | 0.1235 | 7.10 |
| **as it is** | 59,942 | 0.00128 | 0.9785 | **0.7436** | 0.00129 | 0.5849 | 0.71 |
| 1 in 10 honest kept | 6,050 | 0.01273 | 0.9780 | **0.8623** | 0.01236 | 0.9538 | 0.05 |
| 1 in 100 kept | 676 | 0.11391 | 0.9773 | **0.9319** | 0.11175 | 1.0000 | 0 |
| 1 in 778 kept (about balanced) | 164 | 0.46951 | 0.9790 | **0.9805** | 0.46133 | 1.0000 | 0 |

ROC-AUC stays between 0.977 and 0.979 (exactly 0.9785 when every honest payment is repeated; within sampling noise when some are dropped). AP goes from **0.51 to 0.98**, and its floor moves with it. Why: TPR is computed among the frauds only and FPR among the honest payments only, so neither cares how many of each there are. Precision mixes the two groups, so ten times more honest payments mean ten times more false alarms at every threshold (7.10 per catch instead of 0.71), as the formula of part 6 predicts: at recall 0.8, π ten times smaller turns 0.5849 into 0.1235.

This is both curves' strength and weakness, depending on the question:

- If Orbit Pay grows and frauds become rarer (one in 7,780 instead of one in 778), the same model will block ten times more honest customers per fraud. **The PR curve tells you; the ROC curve does not.**
- If you want to know whether the model **ranks** as well this month as last month, while the share of frauds wanders, **ROC-AUC compares fairly**; AP would mix a change of ranking with a change of base rate.

The same holds between **groups** that differ in base rate (lab part 7). Payments under 1 euro have a fraud share of 0.518% (21 frauds in 4,054), the rest 0.100% (56 in 55,888). The model's AP is 0.9137 on the first group and 0.7081 on the second; the ROC-AUC 0.9955 and 0.9711. The AP gap mixes "ranks better" with "positives are five times more common"; the ROC-AUC compares the ranking alone (and 21 frauds is too few to be sure of either).

### 9. How sure are the two numbers?

The exam has only **77 frauds**. The bootstrap of 'Is the difference real?' (1,000 draws of the 59,942 payments with replacement, seed 0; lab part 2):

| Number | Exam | 95% bootstrap interval |
|---|---|---|
| ROC-AUC | 0.9785 | 0.9610 to 0.9933 |
| Average precision | 0.7436 | **0.6517 to 0.8329** |

The AP interval is far wider: AP is the mean precision at 77 places, and a handful of frauds moving near the top shifts it a lot. ROC-AUC averages over 77 × 59,865 pairs and is steadier. So with few positives, report AP **with its interval**, and do not read a model "improving AP from 0.74 to 0.76" as progress; compare two models on the same draws (the paired bootstrap of 'Is the difference real?'). The training payments, which the model learned from, give 0.9789 and 0.7672: close to the exam, so the model is not memorizing (the exam's lower base rate, 0.128% against 0.185%, alone pulls AP down a little).

### 10. When ROC, when PR

**Choose the PR curve and average precision when:**

- **The positive class is rare** (frauds, illnesses, failures, clicks), and the negatives are many and uninteresting. Their huge number makes FPR small whatever happens, while precision counts each false alarm against the catches.
- **You act on the top of the list**: you block, call, review or alert on the flagged examples, and the cost is felt per flagged example. Precision is what the people doing the work see (Ada's refused cards, Leo's needless calls).
- **True negatives do not matter to you.** Neither precision nor recall uses TN, so the 59,000 honest payments that nobody touches cannot inflate the score.
- **You compare models on the same data** (same base rate). Always print the base rate next to AP: it is the floor.

**Choose the ROC curve and ROC-AUC when:**

- **The classes are roughly balanced**, or both kinds of mistake matter about equally to you; then the two curves tell much the same story (at 47% frauds above, AP 0.98 and ROC-AUC 0.98).
- **You compare ranking across groups or periods whose base rates differ**: months with more or fewer frauds, countries, product lines. ROC-AUC measures the ranking alone; AP mixes in the base rate.
- **The whole ranking is used**, not only the top: everybody gets a score and a price, as in credit scoring (where ROC-AUC appears as the Gini coefficient).

**Report both, plus an operating point.** In practice: ROC-AUC for the ranking, AP with its base rate for the rare class, and one concrete point chosen by cost ("recall 0.8: 0.71 false alarms per catch"), each with a bootstrap interval. Neither curve chooses the threshold, and neither checks whether the probabilities are right (a model can rank perfectly and say "0.3" for frauds that are 0.9 likely); that is 'Is 70% really 70%? Calibration'. What to do about the imbalance in training (weights, resampling, moving the threshold) is 'Rare classes'.

**For Ada:** "0.98 is the chance that a fraud scores above an honest payment. It does not count refused cards. Ask the vendor for the precision-recall curve on recent payments, the average precision with the share of frauds next to it, and the number of honest payments blocked per fraud caught at the recall you want. Our own plain model: AP 0.74; at 80% of the frauds, 0.71 refused cards per fraud; at 90%, 37."

### Key terms

| Term | Meaning |
|---|---|
| **Precision-recall curve (PR curve)** | The points (recall, precision) of every threshold, from the walk down the sorted scores; a saw that climbs at each positive and falls at each negative, ending at (1, base rate) |
| **Average precision (AP)** | Σ (R_k − R_{k−1}) × P_k: the gain in recall at each step of the walk times the precision there, added up; the mean precision at the positives; scikit-learn's `average_precision_score` (0.7436 for the fraud model) |
| **PR-AUC** | "The area under the PR curve"; computed in different ways (average precision, trapezoids, interpolated versions) that give different numbers, so say which; on this page, average precision |
| **Base rate** | The share of positives among the examples (77 ÷ 59,942 = 0.00128 on the fraud exam); the precision of a random list and the floor of the PR curve |
| **Imbalanced data** | Data in which one class is much rarer than the other (one fraud in 778 payments) |
| **No-skill line** | The floor a model that knows nothing reaches: the diagonal (ROC-AUC 0.5) for ROC, the flat line at the base rate (AP ≈ base rate) for PR |
| **Linear interpolation (on a PR curve)** | Drawing a straight line between two points and believing the values on it; too optimistic on a PR curve, which is why AP is not the trapezoid area |
| **False alarms per catch** | FP ÷ TP = (1 − precision) ÷ precision at an operating point: honest payments blocked for each fraud caught (0.71 at recall 0.8, 36.6 at recall 0.9) |
| **Lift of the PR curve** | AP ÷ base rate: how many times above the floor a model is (579 for the frauds, 2.3 for the deliveries) |
| **PCA (principal component analysis)** | A rotation of a table's columns into new columns that keep most of their spread; used here to hide the real payment details |

### Common mistakes

- Reporting ROC-AUC alone for a rare positive class. 0.9785 on the frauds goes with 2,563 honest payments blocked to catch 90% of the frauds; give the PR curve or AP next to it.
- Reading AP without its floor. An AP of 0.08 is good on one fraud in 10,000 and weak on one late order in 28 (0.0840 against 0.0361 for the deliveries); print the base rate next to it.
- Comparing APs across datasets, months or groups whose base rates differ. The same scores gave AP 0.51 and 0.98 when only the share of frauds changed; compare ranking across them with ROC-AUC.
- Computing the PR area with trapezoids (`auc(recall, precision)`) and calling it PR-AUC. It credits yes/no answers with 0.7443 instead of 0.5244, and a constant score with 0.5006 instead of 0.0013.
- Computing AP from yes/no answers (`predict()`) instead of scores (`predict_proba()[:, 1]`).
- Treating the PR curve like the ROC curve: it is not monotone (it falls at every false alarm and climbs at every catch), and its last point is the base rate, not 0.
- Trusting an AP measured on a few dozen positives to two decimals. On 77 frauds the 95% interval was 0.65 to 0.83.
- Saying "FPR 0.04, only 4% of honest payments" to the business without the count: 4% of 59,865 is 2,563 refused cards in 8 hours.
- Splitting the fraud data at random. Frauds come in bursts; split by time, as `split_by_time()` does.

### Read more

- scikit-learn documentation, [*precision_recall_curve*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_curve.html) (the layout, and the end point with precision 1 and recall 0) and [*average_precision_score*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html) (the formula, and why it is not the trapezoid area); the user guide, [*Precision, recall and F-measures*](https://scikit-learn.org/stable/modules/model_evaluation.html#precision-recall-f-measure-metrics).
- Jesse Davis and Mark Goadrich, *The relationship between Precision-Recall and ROC curves*, Proceedings of the 23rd International Conference on Machine Learning (ICML), 2006: a curve dominates in ROC space if and only if it dominates in PR space, and why linear interpolation in PR space is wrong.
- Takaya Saito and Marc Rehmsmeier, [*The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets*](https://doi.org/10.1371/journal.pone.0118432), PLoS ONE 10(3), 2015.
- The data: [OpenML dataset 1597](https://www.openml.org/d/1597) and the original [Kaggle page](https://www.kaggle.com/datasets/mlg-ulb/creditcardfraud), with the paper to cite, Andrea Dal Pozzolo and others, *Calibrating Probability with Undersampling for Unbalanced Classification* (CIDM 2015).
- Google's Machine Learning Crash Course, [*ROC and AUC*](https://developers.google.com/machine-learning/crash-course/classification/roc-and-auc), and Wikipedia, [*Precision and recall*](https://en.wikipedia.org/wiki/Precision_and_recall).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012): a fraud model that looks near perfect deserves the checks of 'Leakage: when the answer hides in the data'.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 1 downloads one file of 73 MB; part 5 of the lab reads the shop's database (the PostgreSQL container `orbit-postgres`), and skips itself if it is not running; nothing is written to the database.

This is a **Lab** iteration: you run an experiment and read it. The script is [`labs/097-roc-or-precision-recall/roc_or_pr.py`](../../labs/097-roc-or-precision-recall/roc_or_pr.py) (the folder of this iteration's experiment). It uses three new pieces: the precision-recall curve and average precision written by hand in [`src/scratch/metrics/pr.py`](../../src/scratch/metrics/pr.py) (`src/scratch/` is the project's library of ideas built by hand, NumPy only), and Orbit Pay's loader and plain model in [`src/orbit/models/fraud/`](../../src/orbit/models/fraud/) (the product side, which the next pages reuse).

### 1. Download the payments (1 min)

`curl` (a command-line tool that downloads a web address into a file) fetches OpenML's Parquet copy into `data/raw/creditcard/`, a folder that git ignores (data files are downloaded, not stored in the project's history). `mkdir -p` creates the folder if it is missing.

```bash
mkdir -p data/raw/creditcard
curl -L -o data/raw/creditcard/dataset_1597.pq https://data.openml.org/datasets/0000/1597/dataset_1597.pq
ls -l data/raw/creditcard/dataset_1597.pq
uv run python -m orbit.models.fraud.data
```

`-L` follows a redirect, `-o` names the file. `ls -l` should show **73,231,184** bytes. The last command loads the file with `load_payments()`, splits it with `split_by_time()` and prints:

```
all        284,807 payments,  492 frauds (0.173%, one in 579), hours 0.0 to 48.0
training   224,865 payments,  415 frauds (0.185%, one in 542), hours 0.0 to 40.0
exam        59,942 payments,   77 frauds (0.128%, one in 778), hours 40.0 to 48.0
```

Open [`data.py`](../../src/orbit/models/fraud/data.py) while you are there: its top says where the data comes from, its license, what each column is, and why the split is by time.

### 2. Run the lab (4 min)

```bash
uv run python labs/097-roc-or-precision-recall/roc_or_pr.py
```

It takes about 25 seconds. Open the file while it runs: its top lists the nine parts and explains every word (**recall**, **precision**, **FPR**, **average precision**, **base rate**). What it printed on our server (shortened; the full output with both curve pictures is in [`results.md`](../../labs/097-roc-or-precision-recall/results.md)):

```
0. Eight made-up orders: 3 positives, 5 negatives, sorted from the highest score down
   AP = 1/3 x 1 + 1/3 x 0.667 + 1/3 x 0.6 = 0.7556; mean precision at the positives 0.7556; scikit-learn average_precision_score 0.7556
   trapezoids under the PR curve 0.7389 (scikit-learn auc(recall, precision) 0.7389); ROC-AUC 0.8333; base rate 3/8 = 0.375

2. The plain model: StandardScaler + LogisticRegression (alpha=1.0, max_iter=1000)
   trained on 224,865 payments in 0.48 s (median of 3), 17 solver rounds
   ROC-AUC            ours 0.9785   scikit-learn roc_auc_score 0.9785
   average precision  ours 0.7436   (mean precision at the frauds 0.7436)   scikit-learn average_precision_score 0.7436
   a coin (random scores, seed 0): ROC-AUC 0.4913, average precision 0.00129; base rate 0.00128
   1,000 bootstrap draws of the exam (seed 0, 15.9 s): ROC-AUC 95% interval 0.9610 to 0.9933; average precision 0.6517 to 0.8329

4. The two curves at the same thresholds
   recall target  threshold   TP  FP      FPR (ROC)  precision (PR)  false alarms per fraud caught
   0.80           0.047306   62     44  0.00073    0.5849             0.71
   0.90           0.002257   70  2,563  0.04281    0.0266            36.61

5. The same kind of model on the late-delivery exam
   fraud (Orbit Pay)    59,942         77  0.00128    0.9785   0.7436     578.9       0.00129
   late delivery        18,603        672  0.03612    0.7343   0.0840       2.3       0.03607

6. The base rate changes, the scores do not (the fraud exam)
   every legitimate payment x10     598,727      77  0.00013   0.9785   0.5112  0.00013   0.1235, 7.097
   as it is                          59,942      77  0.00128   0.9785   0.7436  0.00129   0.5849, 0.710
   1 in 778 legitimate kept             164      77  0.46951   0.9790   0.9805  0.46133   1.0000, 0.000

8. Why not trapezoids: the area under the PR curve with straight lines
   its yes/no answers at 0.5       0.5244  0.7443      (0.7443)
   one score for everybody         0.0013  0.5006      (0.5006)
```

What to look at:

- **Parts 0 and 2:** our average precision equals scikit-learn's, on eight orders and on 59,942 payments; ROC-AUC 0.98 against AP 0.74, and the coin at 0.49 against 0.0013.
- **Parts 3 and 4:** the walk at the top of the list, the two curves at the same thresholds, and the cliff after recall 0.8.
- **Parts 5 to 7:** the deliveries' AP barely above its floor; ROC-AUC still while AP moves with the base rate.
- **Part 8:** the trapezoids flattering yes/no answers and a constant score.

We ran it three times: every number was the same except the two timings (every random step has a fixed seed).

### 3. Average precision by hand (2 min)

Eight orders, top first: `+ + - + - - - +` (4 positives). On paper: write the precision at each of the four positives (at places 1, 2, 4 and 8), and their mean. Then check with this short program (paste it into the terminal as one command):

```bash
uv run python -c "
import numpy as np
from sklearn.metrics import average_precision_score
from scratch.metrics.pr import average_precision, walk_counts
y = np.array([1, 1, 0, 1, 0, 0, 0, 1])  # + + - + - - - +, top first
s = np.linspace(0.9, 0.2, 8)  # scores from the top down, no ties
tp, fp, _ = walk_counts(y, s)  # running counts of positives and negatives passed
print('precision at each step:', np.round(tp / (tp + fp), 3).tolist())
print('AP ours', round(average_precision(y, s), 4), ' scikit-learn', round(average_precision_score(y, s), 4))
"
```

It printed:

```
precision at each step: [1.0, 1.0, 0.667, 0.75, 0.6, 0.5, 0.429, 0.5]
AP ours 0.8125  scikit-learn 0.8125
```

The precisions at the positives are 1, 1, 0.75 and 0.5; their mean is 3.25 ÷ 4 = **0.8125**. Then change `y` to `[1, 1, 1, 1, 0, 0, 0, 0]` (all four positives on top) and to `[0, 0, 0, 0, 1, 1, 1, 1]` (all at the bottom), and say the two results before you run them.

### 4. Your own base rate (2 min)

Keep every fraud and 1 honest payment in k, and watch the two numbers and the false alarms at 90% recall. Change the `(1, 3, 30)` to values of your own:

```bash
uv run python -c "
import numpy as np
from orbit.models.fraud.data import FEATURES, LABEL, load_payments, split_by_time
from orbit.models.fraud.model import build_pipeline, fraud_probability
from scratch.metrics.pr import average_precision, point_at_recall
from scratch.metrics.roc import roc_auc_by_ranks
train, exam = split_by_time(load_payments())
model = build_pipeline().fit(train[FEATURES], train[LABEL])
p, y = fraud_probability(model, exam), exam[LABEL].to_numpy()
draw = np.random.default_rng(6).random(len(y))  # seed 6, as in the lab
for k in (1, 3, 30):  # keep every fraud and 1 in k honest payments
    keep = (y == 1) | (draw < 1 / k)
    pt = point_at_recall(y[keep], p[keep], 0.9)  # the highest threshold that catches 90%
    print(f'1 in {k:2}: base rate {y[keep].mean():.4f}  ROC-AUC {roc_auc_by_ranks(y[keep], p[keep]):.4f}'
          f'  AP {average_precision(y[keep], p[keep]):.4f}  recall 0.9: {pt.fp} false alarms for {pt.tp} frauds')
"
```

On our server, in about 3 seconds:

```
1 in  1: base rate 0.0013  ROC-AUC 0.9785  AP 0.7436  recall 0.9: 2563 false alarms for 70 frauds
1 in  3: base rate 0.0038  ROC-AUC 0.9784  AP 0.7968  recall 0.9: 863 false alarms for 70 frauds
1 in 30: base rate 0.0381  ROC-AUC 0.9783  AP 0.9021  recall 0.9: 89 false alarms for 70 frauds
```

At 1 in 30 the fraud share is close to the late-delivery share (0.038 against 0.036): the same scores now give AP 0.90. Say in one sentence why the false alarms fall by about k while the frauds caught stay at 70.

### 5. The tests (1 min)

```bash
uv run pytest tests/test_scratch_metrics_pr.py tests/test_fraud_data.py
```

[`tests/test_scratch_metrics_pr.py`](../../tests/test_scratch_metrics_pr.py) compares every function of `pr.py` with **scikit-learn**'s `precision_recall_curve`, `average_precision_score` and `auc`, on random scores without ties and rounded to one and two decimals (ties everywhere), and checks the page's eight orders, the trapezoid's optimism, that random scores give about the base rate, that ten times the negatives lower AP but not ROC-AUC, and the edge cases (no positive stops with an error; no negative gives precision 1). [`tests/test_fraud_data.py`](../../tests/test_fraud_data.py) checks the loader, the split and the plain model on a tiny made-up file of 40 payments (no download needed), and the real sizes when the file is there. On ours: `67 passed` in about 2 seconds.

### What you built

- The precision-recall curve and average precision by hand, NumPy only: `walk_counts()`, `precision_recall_curve()`, `average_precision()`, `mean_precision_at_positives()`, `pr_auc_trapezoid()` and `point_at_recall()` (with `PRPoint.false_alarms_per_catch`) in [`src/scratch/metrics/pr.py`](../../src/scratch/metrics/pr.py), with tests against scikit-learn in [`tests/test_scratch_metrics_pr.py`](../../tests/test_scratch_metrics_pr.py)
- Orbit Pay's data in the product: `load_payments()`, `split_by_time()` (hour 40: 224,865 payments with 415 frauds for training, 59,942 with 77 for the exam), `describe()` and the plain model `build_pipeline()` / `fraud_probability()` in [`src/orbit/models/fraud/`](../../src/orbit/models/fraud/), tested in [`tests/test_fraud_data.py`](../../tests/test_fraud_data.py)
- A lab that judges the fraud model by both curves, builds the PR curve from the walk, compares with the late-delivery model, changes the base rate and shows the trapezoids' optimism: [`labs/097-roc-or-precision-recall/roc_or_pr.py`](../../labs/097-roc-or-precision-recall/roc_or_pr.py), with every number in [`results.md`](../../labs/097-roc-or-precision-recall/results.md)
- An answer for Ada: "0.98 is the chance that a fraud outranks an honest payment; it hides 2,563 refused cards at 90% recall. Ask for the precision-recall curve and the average precision with the fraud share next to it, and for the refused cards per fraud caught at the recall we want: our own plain model gives AP 0.74 (0.65 to 0.83), 0.71 refused cards per fraud at 80% recall, 37 at 90%."

## Quiz after

These questions are about what you did and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **precision** = TP ÷ (TP + FP), of the flagged, the share positive; **recall** = TP ÷ (TP + FN), of the positives, the share flagged; the **FPR** (false positive rate) = FP ÷ (FP + TN); the **base rate** is the share of positives; **average precision** (AP) = Σ (R_k − R_{k−1}) × P_k, the gain in recall at each step of the walk times the precision there.

**1.** Six examples, top first: `+ - + - - +` (3 positives, no ties). What is their average precision?

- A. 0.500
- B. 0.611
- C. 0.667
- D. 0.722

**Your answer:**

**2.** The fraud model scored ROC-AUC 0.9785 and average precision 0.7436 on the same exam. Why is the second so much lower?

- A. Precision puts the false alarms next to the catches (TP + FP), while FPR divides them by all 59,865 honest payments; with frauds this rare, a tiny FPR is still many false alarms next to the catches
- B. Average precision is computed on the training payments, ROC-AUC on the exam
- C. One of the two must be computed wrongly: they measure the same thing
- D. Average precision is always about 0.25 lower than ROC-AUC

**Your answer:**

**3.** What average precision does a model with random scores get on the fraud exam?

- A. About 0.5, as for ROC-AUC
- B. About the base rate, 0.0013 (the lab's coin: 0.00129)
- C. Exactly 0
- D. 1 minus its ROC-AUC

**Your answer:**

**4.** The lab kept every fraud and 1 honest exam payment in 10. ROC-AUC went from 0.9785 to 0.9780, AP from 0.7436 to 0.8623. Why?

- A. The model was trained again on the smaller exam
- B. AP is noisier, and the change is pure chance
- C. TPR and FPR are each computed inside one class, so dropping honest payments leaves the ROC curve; precision mixes the two classes, so ten times fewer honest payments mean ten times fewer false alarms at every threshold
- D. Fewer payments always raise every score

**Your answer:**

**5.** At recall 0.8 the fraud model flags 106 exam payments: TP 62, FP 44. How many honest payments does it block per fraud caught?

- A. 0.0007
- B. 0.41
- C. 0.71
- D. 1.41

**Your answer:**

**6.** The model's yes/no answers at 0.5 got 0.5244 by average precision and 0.7443 by trapezoids under the PR curve. Why does scikit-learn not use the trapezoids?

- A. A straight line between two distant points of a PR curve promises precisions that no threshold reaches: here it draws one from the single real point (recall 0.57, precision 0.92) to (recall 1, precision 0.0013) and credits the yes/no answers with the whole model's quality
- B. Trapezoids are slower to compute
- C. Trapezoids only work on ROC curves with ties
- D. The trapezoid area is always smaller than AP, which would make models look too bad

**Your answer:**

**7.** A model has a true positive rate of 0.9 and a false positive rate of 0.04 on data with a base rate π = 0.001. With precision = TPR × π ÷ (TPR × π + FPR × (1 − π)), what is its precision?

- A. 0.0009
- B. 0.022
- C. 0.5
- D. 0.96

**Your answer:**

**8.** Kenji wants to know whether the fraud model ranks payments as well in December as in September, although the share of frauds is twice as high in December. Which number compares fairly?

- A. ROC-AUC: it measures the ranking alone and does not move with the base rate, while AP would mix a change of ranking with the change of base rate
- B. Average precision, because frauds are rare
- C. Accuracy at the threshold 0.5
- D. Neither: models cannot be compared across months

**Your answer:**

**9.** On the 77 exam frauds, the 95% bootstrap interval was 0.9610 to 0.9933 for ROC-AUC and 0.6517 to 0.8329 for average precision. Why is the AP interval so much wider?

- A. The bootstrap is wrong for AP
- B. AP was computed with fewer draws
- C. AP is the mean precision at only 77 places, so a few frauds moving near the top of the list shift it a lot; ROC-AUC averages over 77 × 59,865 pairs
- D. AP is always between 0.65 and 0.83

**Your answer:**

**10.** Why does `split_by_time()` train on the first 40 hours and test on the last 8, and why is `Time` not one of the model's inputs?

- A. Because the file is too big to shuffle
- B. Because the frauds are all in the last 8 hours
- C. Because scikit-learn cannot read a column called Time
- D. The model will score future payments, and frauds come in bursts that a random split would spread over both sides; and "seconds since the file started" means nothing for a new payment

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **ROC curve, ROC-AUC:** the points (false positive rate, recall) of every threshold, and the area under them (0.5 a coin, 1 perfect).
- **PR curve, average precision (AP):** the points (recall, precision) of every threshold, and the gain in recall times the precision, added up over the walk down the sorted scores.
- **Base rate:** the share of positives among the examples; the floor of the PR curve.

### Machine learning engineering

**1. When is PR-AUC a better choice than ROC-AUC?**

*Rare positives, acting on the top of the list, TN that do not matter; the denominators; when ROC is better instead.*

**2. How is average precision computed, and how does it differ from the area under the PR curve?**

*The step-wise formula, the mean precision at the positives, why not trapezoids, "say which PR-AUC".*

**3. A vendor's fraud model has a ROC-AUC of 0.98. Is it good?**

*Turn it into precision and false alarms per catch at a recall; the base rate; the questions to ask.*

**4. What is the baseline of a ROC curve, and of a PR curve?**

*0.5 against the base rate; reading AP against its floor; lift.*

**5. How does a change in the share of positives affect ROC-AUC and average precision?**

*Class-conditional rates against a mixed one; the formula; when that is a strength and when a danger.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers two, which ask the same thing:

| Question | In our words | Where the answer is |
|---|---|---|
| AI 309 · ML 121 | ROC-AUC or PR-AUC: what each measures, and when PR-AUC is the better choice | Theory parts 6 to 8 and 10, practice steps 2 and 4, and the model answers of interview questions 1 and 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 097 | [ROC or precision-recall?](phase-09-measuring-models/097-roc-or-precision-recall.md) | Lab | 7/10 | 9/10 | 2027-04-15 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 2 of the practice (put the next free number in the first column):

```
| N | 097 · ROC or precision-recall? | Orbit Pay's plain fraud model (StandardScaler + LogisticRegression, alpha=1.0) on the fraud exam: the last 8 of 48 hours of the ULB credit-card set, 59,942 payments, 77 frauds | ROC-AUC 0.9785 (95% 0.9610 to 0.9933); average precision 0.7436 (0.6517 to 0.8329); recall 0.8 at 0.71 false alarms per fraud caught, recall 0.9 at 36.6 | base rate 0.00128 (a coin: AP 0.00129, ROC-AUC 0.4913); late-delivery model AP 0.0840 against base rate 0.0361 | `uv run python labs/097-roc-or-precision-recall/roc_or_pr.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. The downloaded data stays out: `data/` is ignored by git.

```bash
git status
git add -A
git commit -m "Iteration 097: ROC or precision-recall?"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'ROC-AUC by hand', theory part 4: "Credit scoring often reports the same number as the Gini coefficient, 2 × AUC − 1 (0 for a coin, 1 for perfect)". 2 × 0.734 − 1 = 1.468 − 1 = 0.468. On this page, ROC-AUC is the choice when the whole ranking is used, as in credit scoring.
*Why not the others:* A: 0.234 is AUC − 0.5, half the Gini. C: 0.734 is the AUC itself. D: 0.867 is (1 + AUC) ÷ 2.

**2. C.** Taught in 'ROC-AUC by hand', theory part 2: "No threshold can put one above the line and the other below it: they cross together ... a diagonal step". This page's PR curve treats ties the same way: the tied D and E are one step, and E is caught at the precision of the whole step, 3 ÷ 5.
*Why not the others:* A: ties are kept; only the points inside the run of equal scores are skipped. B: a tie counts one half, not a win. D: nothing is rounded; the step goes straight from one point to the next.

**3. A.** Taught in 'ROC-AUC by hand', theory part 8: "in the region where Leo works, the model is much closer to a coin than the 0.734 suggests". This page shows another way the whole-curve ROC number can flatter a model whose top of the list is what matters: the PR curve.
*Why not the others:* B: 0.5218 is above the coin's 0.5, a little. C: a perfect model scores 1 on the partial AUC too. D: both numbers are right; they measure different parts of the curve.

**4. B.** Taught in 'Precision and recall', theory part 3: "Precision is the share of the catch that is fish rather than old boots; recall is the share of the fish in the lake that ended up in the net." The PR curve of this page draws exactly these two against each other.
*Why not the others:* A: recall is the share of the lake's fish caught. C: specificity is the share of boots left in the lake. D: accuracy counts every right decision, fish caught and boots left alike.

**5. D.** Taught in 'The threshold is a business decision', theory part 5: "a call pays for itself when at least 1 called order in 13 is really late, a precision of 0.0769". Precision is the share of the calls that reach a late parcel, so it is what pays or does not; on this page, the late-delivery model at recall 0.8 has a precision of 0.0669, below that line.
*Why not the others:* A: recall says how many late parcels are reached, not whether each call pays. B: specificity is about the orders not called. C: accuracy mixes in thousands of orders nobody calls.

**6. D.** Taught in 'The threshold is a business decision', theory part 7: "When the share of positives changes, the right threshold changes, even if the model ranks as well as before. This is called prior shift". This page shows its effect on the curves: ROC stays, precision and AP move.
*Why not the others:* A: overfitting is learning the training data's noise. B: target leakage is the answer hidden in an input. C: regularization is the price on large weights.

**7. A.** Taught in 'Search scores', theory part 6: "AP@k = (1 / min(|relevant|, k)) × sum of precision@i over the ranks i ≤ k that hold a relevant result". Here precision@2 = 1 ÷ 2 = 0.5 and precision@4 = 2 ÷ 4 = 0.5, so AP@10 = (0.5 + 0.5) ÷ 2 = 0.5. This page uses the same AP over the whole sorted list of payments, as one number for the precision-recall curve.
*Why not the others:* B: 0.667 would be the precision of a top 3 with 2 relevant results. C: 0.75 adds a full 1 for the first relevant result, as if it stood at rank 1. D: 1.0 needs both relevant results at ranks 1 and 2.

**8. B.** Taught in 'ROC-AUC by hand', theory part 9: "The range is driven mostly by the smaller group: 672 late orders, not 18,603 orders." With 77 frauds on this page, the intervals are wide, and AP's even more than ROC-AUC's.
*Why not the others:* A and C: the big group adds little once it is large. D: the number of distinct probabilities does not set the range.

**9. D.** Taught in 'Look before you model', theory part 9: "For a typical test order, 50.0% of the training orders were bought after it. With the split by time: 0.0%." That is why this page's fraud loader splits by time too: frauds come in bursts within minutes.
*Why not the others:* A: 0.0% is the split by time. B: 3.6% is the share of late orders in the exam. C: 19.3% is the exam's share of all orders.

**10. C.** Taught in 'pandas, Polars and DuckDB', theory part 7: "category: a small table of the distinct values, stored once, plus a short whole-number code per row that points into it". The OpenML fraud file stores its label `Class` this way, as the texts '0' and '1'; `load_payments()` turns them into the whole numbers 0 and 1.
*Why not the others:* A: that is the `str` or `object` type. B: a category stores codes, not floats. D: every row keeps its value.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. D.** The positives sit at places 1, 3 and 6. The precision there: 1 ÷ 1 = 1, 2 ÷ 3 = 0.667, 3 ÷ 6 = 0.5. Each adds 1 ÷ 3 of recall, so AP = (1 + 0.667 + 0.5) ÷ 3 = 2.167 ÷ 3 = 0.722.
*Why not the others:* A: 0.5 is the precision of the last step only, the base rate of the six. B: 0.611 forgets the first positive's full precision. C: 0.667 is the precision at the second positive alone.

**2. A.** Both curves use the same walk and the same TP; they differ in the denominator of the false alarms. FPR divides them by 59,865 honest payments, so 2,563 false alarms are FPR 0.043; precision puts them next to the 70 catches, 0.0266. ROC looks near perfect, PR shows the cost.
*Why not the others:* B: both were computed on the same exam probabilities. C: they measure different things, as the formula precision = TPR × π ÷ (TPR × π + FPR × (1 − π)) shows. D: on the balanced version of the exam the two were both 0.98.

**3. B.** A random list has the base rate as its precision at every depth, so its PR curve is a flat line at π and its AP is about π. The lab's coin: 0.00129, against a base rate of 0.00128. That is the floor to read any AP against.
*Why not the others:* A: 0.5 is the floor of ROC-AUC, not of AP. C: random lists still contain frauds, at the base rate. D: 1 − 0.4913 has nothing to do with precision.

**4. C.** TPR counts inside the frauds, FPR inside the honest payments: keeping 1 in 10 honest payments at random changes neither share (beyond sampling noise, 0.9785 → 0.9780). Precision mixes them: at every threshold the false alarms fall to about a tenth, so AP rises; at recall 0.8, from 0.71 to 0.05 false alarms per catch.
*Why not the others:* A: the model was not trained again; the same probabilities were reused. B: the same rise appears at every k, steadily (0.51, 0.74, 0.86, 0.93, 0.98). D: ROC-AUC did not rise.

**5. C.** False alarms per catch = FP ÷ TP = 44 ÷ 62 = 0.71: for every fraud stopped, 0.71 honest customers are refused, or 44 refused cards in the 8 hours of the exam.
*Why not the others:* A: 0.0007 is the FPR, 44 ÷ 59,865. B: 0.41 is FP ÷ (flagged), 44 ÷ 106, one minus precision. D: 1.41 is TP ÷ FP, the other way round.

**6. A.** With yes/no answers the curve has three points: (0, 1), the real one (0.571, 0.917), and (1, 0.0013). The trapezoid's straight line between the last two promises precisions in between that no threshold of these answers reaches. A constant score, with one real point, gets 0.5006 the same way, against an AP of 0.0013.
*Why not the others:* B: both take one pass. C: trapezoids work on any curve; on PR curves they are too optimistic. D: on the full curve they nearly agree (0.7427 against 0.7436), and with distant points the trapezoid is larger, not smaller.

**7. B.** TPR × π = 0.9 × 0.001 = 0.0009. FPR × (1 − π) = 0.04 × 0.999 = 0.03996. Precision = 0.0009 ÷ (0.0009 + 0.03996) = 0.0009 ÷ 0.04086 = 0.022: about 1 flagged example in 45 is positive, although the ROC point (0.04, 0.9) looks excellent.
*Why not the others:* A: 0.0009 is TPR × π alone, a share of all examples. C: 0.5 would need FPR × (1 − π) = TPR × π. D: 0.96 is 1 − FPR, the specificity.

**8. A.** ROC-AUC uses only rates inside each class, so a doubled share of frauds does not move it if the ranking is the same; the lab saw it stay at 0.977 to 0.979 while the base rate went from 0.0001 to 0.47. AP would rise with the share of frauds even if the model ranked exactly as before.
*Why not the others:* B: AP is the right choice for one dataset with rare positives, not for comparing two base rates. C: accuracy at 0.5 is dominated by the honest payments and moves with the base rate too. D: they can, with a number that ignores the base rate.

**9. C.** AP is an average of 77 precisions, mostly decided by where a few frauds fall near the top; a bootstrap draw that repeats or drops some of those moves it by several points. ROC-AUC averages over every (fraud, honest) pair, 77 × 59,865 of them, and moves less.
*Why not the others:* A: the bootstrap works for both; it shows honestly that AP is less certain. B: both used the same 1,000 draws (seed 0). D: the interval is a property of this exam, not a law.

**10. D.** Orbit Pay will score payments of the future with a model trained on the past; a stolen card is used several times within minutes, so a random split would put the same burst into training and exam and make the exam too easy. `Time` counts seconds from the start of the file: a new payment's value would lie beyond anything seen in training and mean nothing.
*Why not the others:* A: 284,807 rows shuffle in a fraction of a second. B: the exam holds 77 of the 492 frauds; training holds 415. C: column names do not matter to scikit-learn.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. When is PR-AUC a better choice than ROC-AUC?

- **What each measures:** ROC plots **TPR vs FPR**, both **class-conditional** (each computed inside one class), so ROC-AUC = P(random positive outranks random negative), independent of prevalence. PR plots **precision vs recall**; precision = TP / (TP + FP) mixes both classes, so the PR curve depends on the **base rate** π.
- **PR-AUC is better when:** (1) the positive class is **rare** (fraud, disease, failures): FPR's denominator is huge, so thousands of false positives look like a tiny FPR; (2) you **act on the top of the ranked list** (block, review, alert) and the cost is per flagged item; (3) **true negatives are irrelevant** (precision and recall ignore TN).
- **Our numbers:** fraud exam (77 frauds in 59,942, π = 0.128%): ROC-AUC **0.9785**, AP **0.7436**. At recall 0.9, FPR = 0.043 (looks fine) but precision = **0.027**: 2,563 honest payments blocked for 70 frauds, 37 per fraud caught.
- **ROC-AUC is better when:** classes are roughly balanced or both errors matter similarly; you compare **ranking across groups or periods with different base rates** (ROC is invariant, AP is not: same scores gave AP 0.51 to 0.98 as only π changed); the whole ranking is used (credit scoring, Gini).
- **Practice:** report both, AP **with the base rate** (its floor), plus one cost-based operating point and bootstrap intervals; say which PR-AUC (average precision, not trapezoids).

#### 2. How is average precision computed, and how does it differ from the area under the PR curve?

- **Definition (scikit-learn):** sort by score descending; at each distinct threshold k compute P_k and R_k; **AP = Σ (R_k − R_{k−1}) · P_k**, R_0 = 0. Equivalent: the **mean precision at the rank of each positive** (ties share the precision at the end of their group).

```python
import numpy as np


def average_precision(y, s):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    order = np.argsort(-s, kind="stable")
    s_sorted, y_sorted = s[order], y[order]
    tp, fp = np.cumsum(y_sorted), np.cumsum(1 - y_sorted)
    last = np.r_[np.diff(s_sorted) != 0, True]  # one point per distinct score
    tp, fp = tp[last], fp[last]
    precision, recall = tp / (tp + fp), tp / tp[-1]
    return float(np.sum(np.diff(np.r_[0.0, recall]) * precision))
```

- **Not the trapezoid area:** `auc(recall, precision)` uses **linear interpolation**, which is invalid in PR space (Davis and Goadrich, 2006) and **optimistic** when points are far apart: our model's yes/no outputs got 0.7443 by trapezoids vs **0.5244** AP; a constant score 0.5006 vs 0.0013 (the base rate). On a dense curve they nearly agree (0.7427 vs 0.7436).
- **Other variants:** interpolated AP (max precision at recall ≥ r; 11-point in older object-detection benchmarks). "PR-AUC" is ambiguous: name the method. Always compute from **scores**, not hard labels. Cost: one sort, O(n log n).

#### 3. A vendor's fraud model has a ROC-AUC of 0.98. Is it good?

- **It ranks well**, but the number does not say what it costs. With π ≈ 1/600, convert to the business: precision = TPR·π / (TPR·π + FPR·(1 − π)). Our own plain model has 0.9785 too, and at recall 0.9: FPR 0.043 → precision 0.027.
- **Ask for:** the PR curve and **AP with the base rate** on **recent, time-split** data (not a random split: fraud comes in bursts; a too-good number may be leakage); **false positives per fraud caught** at the recall you need (ours: 0.71 at 80%, 37 at 90%); confidence intervals (77 frauds → AP 0.65 to 0.83); calibration if the scores are used as probabilities.
- **Then decide the operating point** by cost: a stolen payment vs a declined honest customer, and review capacity.

#### 4. What is the baseline of a ROC curve, and of a PR curve?

- **ROC:** random scores lie on the diagonal, **AUC = 0.5** regardless of class balance (our coin: 0.4913).
- **PR:** a random ranking has precision = π at every recall: a **horizontal line at the base rate**, **AP ≈ π** (our coin: 0.00129 for π = 0.00128). So AP must be read against π: AP 0.084 for the delivery model is only 2.3 × its floor (π = 0.036); AP 0.744 for fraud is 579 × (π = 0.0013).
- **Consequence:** never compare AP across datasets with different π without normalizing (lift AP/π, or report π alongside).

#### 5. How does a change in the share of positives affect ROC-AUC and average precision?

- **ROC-AUC: unchanged** in expectation, because TPR and FPR are each conditional on the true class. Subsampling negatives 1 in 10, 100, 778: ROC-AUC 0.978, 0.977, 0.979; repeating every negative ten times: exactly the same 0.9785.
- **AP: moves with π.** precision = TPR·π / (TPR·π + FPR·(1 − π)): fewer negatives → fewer FP at every threshold. Same scores: AP **0.51** (negatives ×10) → 0.74 → 0.86 → 0.93 → **0.98** (about balanced). At recall 0.8, false alarms per catch 7.1 → 0.71 → 0.05.
- **Strength vs danger:** ROC's invariance is right for comparing ranking across periods or segments with different prevalence; AP's sensitivity is right for predicting the operational cost when deployed at the real prevalence. If you **resample** for training or evaluation (undersampling, SMOTE, see 'Rare classes'), compute precision and AP at the **deployment** base rate, or they will be far too optimistic.

### Answers: practice

**Step 3.** With all four positives on top, `[1, 1, 1, 1, 0, 0, 0, 0]`, every positive is found at precision 1: AP = **1.0**, a perfect ranking. With all four at the bottom, `[0, 0, 0, 0, 1, 1, 1, 1]`, the positives are found at places 5 to 8, at precisions 1/5, 2/6, 3/7 and 4/8: AP = (0.2 + 0.333 + 0.429 + 0.5) ÷ 4 = **0.3655**. Not 0: the worst ranking still has the base rate, 4 ÷ 8 = 0.5, as its last precision, and AP never falls far below the base rate. (Its ROC-AUC would be 0, the reversed ranking of 'ROC-AUC by hand'.)

**Step 4.** Dropping honest payments at random leaves the frauds and their scores as they were, so the threshold that catches 70 frauds is the same; above it, only about 1 in k of the 2,563 honest payments is still there (863 at k = 3, 89 at k = 30). The false alarms shrink by about k, precision and AP rise, and ROC-AUC, which looks at each class separately, stays at 0.978.

---

<!-- nav:start -->
**Previous:** [096 · ROC-AUC by hand](096-roc-auc-by-hand.md) · **Next:** [098 · Rare classes](098-rare-classes.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 11 iterations)
<!-- nav:end -->
