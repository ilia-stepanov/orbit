# 104 · Drill: metrics from a blank file

`ML` · `Drill` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** sit the metrics task of a machine learning coding round. Close every page, open an almost empty file, and write from memory, in fifteen minutes and out loud: precision, recall and F1 at one threshold (the interview question of this page, "write a function that returns precision, recall and F1 for a given threshold"), the counts at every threshold at once, the cheapest threshold for the prices of the four boxes, and ROC-AUC from the scores, with ties. Then run the 53 tests that an interviewer would like to hear you name: nothing called, only one class, scores equal to the threshold, tied scores, labels given as a Python list, and code that is too slow. Finish with the follow-up question that always comes: how does each number behave when one class is very rare?

**You will learn:** the questions to ask before you write a line, and the one rule to state out loud (is a score equal to the threshold called?); the five formulas to have in your head, read out loud and worked on eight made-up orders and on the 18,603 exam orders; a plan for fifteen minutes, with a time target for each function; the edge cases interviewers probe, each one measured on the late-delivery model: 1,858 orders sitting exactly on a rounded threshold, a ROC-AUC of 0.2753 or 0.9209 for the same scores when ties are broken by the order of the rows, and a precision of 0 at every threshold caused by one missing `np.asarray`; why one sort and running totals give every threshold in O(n log n), 950 times faster than one pass per threshold on the exam; how accuracy, specificity, precision, recall, F1, ROC-AUC and average precision move when the on-time orders are counted ten times; and a checklist to score your own attempt.

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The four boxes, precision, recall, F1:** a yes/no prediction next to the truth is caught (true positive, **TP**), a false alarm (false positive, **FP**), missed (false negative, **FN**) or correctly ignored (true negative, **TN**). **Precision** = TP ÷ (TP + FP), of the called, the share that are positive; **recall** = TP ÷ (TP + FN), of the positives, the share called; **F1** = 2 TP ÷ (2 TP + FP + FN). scikit-learn's `zero_division` says what to return for 0 ÷ 0 ('Precision and recall').
- **Threshold, called, positive:** a model gives each example a **score** (here a probability of "late"); a **threshold** turns it into yes or no; an example is **called** (predicted positive) when its score passes the threshold. The **positive** class is the one we look for (late, written 1), not a good thing ('Precision and recall').
- **Cost matrix, the sweep:** a price for each of the four boxes, agreed with the business: caught R$ 20, false alarm R$ 5, missed R$ 80, ignored R$ 0 (R$, reais, is the money of Brazil, where the shop's orders come from). The **sweep** tries every distinct probability as the threshold with one sort and one pass ('The threshold is a business decision').
- **ROC-AUC, rank, Mann–Whitney U:** ROC-AUC is the chance that a random positive gets a higher score than a random negative, a tie counting one half. It can be counted from **ranks** (places in the list sorted from the smallest score up, equal scores sharing their mean place) with the Mann–Whitney U ('ROC-AUC by hand').
- **Base rate, average precision:** the base rate is the share of positives; average precision (AP) sums up the precision-recall curve, and a model that knows nothing gets about the base rate ('ROC or precision-recall?').
- **Running total, big O:** a running total is the sum of everything so far, `np.cumsum([1, 0, 1])` = `[1, 1, 2]` ('Drill: running totals'); big O says how the work grows with the size n of the input: O(n log n) for a sort, O(n²) for two loops over everything ('How fast is your code?').
- **Blank-file exercise, walking skeleton:** an interview task that starts from an empty file, or from only the names of the functions; a walking skeleton is the thinnest version of the whole program that runs from start to end, written first ('Drill: logistic regression from a blank file').
- **NumPy, pytest, scikit-learn, SciPy:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models and scores; SciPy is a well-known library of math tools.

> **From Ines, product manager of the assistant:** I am hiring a machine learning engineer to own the numbers of the assistant's models, and our coding round starts with "write a function that returns precision, recall and F1 for a given threshold", then the best threshold for a cost, then ROC-AUC. Last week a candidate's function said "precision 0" at every threshold, and he blamed the model; the bug was one line of his own code. Please sit the round yourself under the clock, and write down the edge cases and the follow-up answers that tell code that works from code that only runs.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered. This page takes about 40 minutes instead of 30: a drill teaches something only at the pace of a real interview, so the practice takes fifteen minutes on the clock, plus three to run the tests and compare.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | The questions to ask, five formulas, the plan for fifteen minutes, the edge cases, the cost, the follow-up | 5 min |
| [Practice](#practice) | Fifteen minutes from a blank file, out loud; then the tests and the model answer's numbers | 18 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Score your attempt, write down your scores, save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Two come from 'Precision and recall', two from 'The threshold is a business decision', two from 'ROC-AUC by hand' and one from 'ROC or precision-recall?': the four pages you are about to write again from memory. One comes from 'Drill: binary search without mistakes' (counting the scores above a line). Two come from further back: what to have on the screen when the clock rings, and why tests compare decimals with a tolerance. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 104` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: **TP, FP, FN, TN** are the four boxes (caught, false alarm, missed, correctly ignored); a **threshold** turns a probability into yes or no; **ROC-AUC** is the share of (late, on-time) pairs in which the late order has the higher score; a **rank** is a place in the list sorted from the smallest score up.

**1.** *(review: 'Precision and recall')* A model calls no order late, and two orders were late: TP 0, FP 0, FN 2. Which of precision TP ÷ (TP + FP), recall TP ÷ (TP + FN) and F1 = 2 TP ÷ (2 TP + FP + FN) is 0 ÷ 0?

- A. All three
- B. Precision and F1
- C. Only precision: recall is 0 ÷ 2 = 0, and F1 from the counts is 0 ÷ 2 = 0
- D. None of them

**Your answer:**

**2.** *(review: 'Precision and recall')* scikit-learn's `confusion_matrix(y_true, y_pred)` for the labels 0 and 1 gives a 2 × 2 table with the truth on the rows. In which order does `.ravel()` (which reads the table row by row into one list) give the four boxes?

- A. tp, fp, fn, tn
- B. tp, fn, fp, tn
- C. tn, fn, fp, tp
- D. tn, fp, fn, tp

**Your answer:**

**3.** *(review: 'The threshold is a business decision')* That lab called an order when its probability was **at or above** the threshold, while scikit-learn's `predict()` and 'Precision and recall' call it when the probability is **strictly above**. When do the two rules put an order into different boxes?

- A. Only when its probability equals the threshold exactly; with 18,572 different probabilities among 18,603 exam orders, that almost never happens there
- B. For every order below the threshold
- C. Whenever the threshold is below 0.5
- D. Never: the two rules are the same

**Your answer:**

**4.** *(review: 'The threshold is a business decision')* The sweep sorts the orders by probability, walks down with running totals of the late and on-time orders, and keeps **one row per distinct probability**. Why only one row for orders with the same probability?

- A. To save memory on a big exam
- B. Orders with the same probability must be called together: no threshold can call one and leave the other
- C. Because scikit-learn's threshold tool cannot read more rows
- D. Orders with the same probability are copies, and copies must be removed

**Your answer:**

**5.** *(review: 'ROC-AUC by hand')* Five scores, `[0.3, 0.7, 0.7, 0.7, 0.9]`, get ranks from the smallest up, and equal scores share the mean of the places they fill. Which ranks do the three 0.7 get?

- A. 3, 3 and 3
- B. 2, 3 and 4
- C. 2, 2 and 2
- D. 4, 4 and 4

**Your answer:**

**6.** *(review: 'ROC-AUC by hand')* The Mann–Whitney U, the number of won (late, on-time) pairs, is U = (sum of the ranks of the late orders) − n_pos × (n_pos + 1) ÷ 2, where n_pos is the number of late orders. What does the part that is subtracted stand for?

- A. The pairs in which the two scores tie
- B. The on-time orders that beat a late order
- C. What the late orders get in the rank sum from beating each other: if they were the lowest of all, their ranks would be 1, 2, ..., n_pos, which add up to n_pos × (n_pos + 1) ÷ 2
- D. A correction because ranks start at 1 and not at 0

**Your answer:**

**7.** *(review: 'ROC or precision-recall?')* The late-delivery model has an average precision (AP) of 0.0840, the fraud model 0.7436. A colleague says: "the fraud model ranks nine times better". What is the right reply?

- A. Yes: AP is on one scale for every dataset
- B. No: the late-delivery model is better, because a lower AP means fewer false alarms
- C. No: AP is broken, only ROC-AUC can compare models
- D. You cannot read it that way: each AP is read against its own floor, the base rate (0.0361 for late orders, 0.00128 for frauds), so APs of datasets with different base rates are not on one scale

**Your answer:**

**8.** *(review: 'Drill: binary search without mistakes')* `scores` is sorted from the smallest up, and `lower_bound(scores, t)` returns the first position whose score is at least t (or `len(scores)` if there is none). How many scores are at least t?

- A. `len(scores) - lower_bound(scores, t)`
- B. `lower_bound(scores, t)`
- C. `lower_bound(scores, t) + 1`
- D. `len(scores) - lower_bound(scores, t) - 1`

**Your answer:**

**9.** *(review: 'Drill: logistic regression from a blank file')* In a fifteen-minute blank-file round, the clock rings at minute 12. Which unfinished state scores more?

- A. A perfect, safe `sigmoid()` and nothing else
- B. A long plan in comments and no code
- C. Every function typed in full, never run once
- D. A walking skeleton that runs from start to end, with a correct gradient and no L2 yet

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* The tests of a metric written by hand compare it with scikit-learn's by `pytest.approx` (equal up to tiny differences), not by `==`. Which fact from that page is the reason?

- A. scikit-learn computes in 4-byte numbers
- B. Every addition of decimals rounds, so the same numbers added in another order can differ in the last digit: `(0.1 + 0.2) + 0.3` is 0.6000000000000001, `0.1 + (0.2 + 0.3)` is 0.6
- C. Each run of scikit-learn uses another random seed
- D. `pytest.approx` runs faster than `==`

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the task is and what to ask, the five formulas, a plan for fifteen minutes, the edge cases with their measured symptoms, the cost of every threshold at once, the follow-up on rare classes, and a checklist to score yourself. Every new word is explained the first time it appears. Every number comes from [`blank_file.py`](../../labs/104-drill-metrics-from-a-blank-file/blank_file.py) (practice step 4), run on this server; the times are medians of three runs, listed in [`results.md`](../../labs/104-drill-metrics-from-a-blank-file/results.md). The model is the one of this phase: the late-delivery model of [`train.py`](../../src/orbit/models/delivery/train.py), trained on the 77,867 orders bought before June 2018, scored on the **18,603 exam orders** (672 late, 17,931 on time).

### 1. The task, and the questions to ask first

The four pages before this one built every metric over a whole page, with gaps to fill. The coding round gives you an empty file and an engineer watching. The usual form: *"Write a function that returns precision, recall and F1 for a given threshold."* When it works: *"Now find the best threshold if a false alarm costs 5 and a miss costs 80."* Then: *"Compute ROC-AUC from these scores. No libraries."* Interviewers like it because a few short functions show a lot: whether you know the definitions cold, whether you see the edge cases before they bite, whether you count every threshold in one pass, and whether you can say what the numbers mean when one class is rare.

The routine is the one of 'Drill: two numbers that add up': restate, clarify, examples, plan, code, test. The **clarifying questions** (questions whose answer changes the code) for this task:

| Question | Why it matters | The usual answer |
|---|---|---|
| Is a score **equal** to the threshold called? | `>=` and `>` give different boxes when scores repeat (part 4) | "Your choice: say it." This page: **at or above**, `score >= threshold` |
| Labels 0 and 1, or True and False? | Both work after `np.asarray(...).astype(int)` (`np.asarray` turns a list into a NumPy array; `.astype(int)` makes True and False into 1 and 0) | 0 and 1 |
| Python lists or NumPy arrays? | A list breaks `y == 1` without any error (part 4) | "Could be either" |
| What if nothing is called, or there is no positive? | Precision or recall is 0 ÷ 0 | "Return a value I can choose" |
| Can scores repeat? | Ties must cross the line together, and count one half in ROC-AUC | "Yes" |
| How many examples, how many thresholds? | One pass per threshold is too slow for every threshold of a million rows | "Up to a million" |
| NumPy only? | scikit-learn would do the whole job | NumPy only; scikit-learn in the tests |

**State the threshold rule out loud.** The course has used both: 'Precision and recall' and scikit-learn's `predict()` call an example when its score is **strictly above** the threshold; 'The threshold is a business decision', 'ROC-AUC by hand' and scikit-learn's `roc_curve` label each point with the lowest score that is called, so **at or above**. Neither is wrong. Choosing one and saying it is what counts, and your tests must check a score that sits exactly on the line. This page and its blank file use **at or above**.

### 2. The five formulas to have in your head

Everything fits in five lines. They are worked first on **the eight made-up orders** of 'ROC-AUC by hand', already sorted from the highest score down: A 0.9 late, B 0.8 on time, C 0.7 late, D 0.6 on time, E 0.6 late, F 0.4, G 0.3, H 0.2 on time. Three are late (n_pos = 3), five on time (n_neg = 5), and D and E tie.

> precision = TP ÷ (TP + FP)        recall = TP ÷ (TP + FN)

Read them as "precision is the caught divided by everything called; recall is the caught divided by everything that was really positive". At the threshold 0.6 (at or above), five orders are called (A to E), three of them late: TP 3, FP 2, FN 0. Precision 3 ÷ 5 = **0.6**, recall 3 ÷ 3 = **1.0**. On the exam at 0.1: TP 469, FP 5,810, FN 203, so precision 469 ÷ 6,279 = **0.0747** and recall 469 ÷ 672 = **0.6979**, the numbers of 'Precision and recall'.

> F1 = 2 TP ÷ (2 TP + FP + FN)

Read it as "two times the caught, divided by two times the caught plus the false alarms plus the missed". It is the harmonic mean of precision and recall (a mean pulled towards the smaller of the two), written with the counts. Eight orders at 0.6: 6 ÷ (6 + 2 + 0) = **0.75**. Exam at 0.1: 938 ÷ (938 + 5,810 + 203) = 938 ÷ 6,951 = **0.1349**. Write it with the counts, not as 2 × P × R ÷ (P + R): the count form is 0 ÷ 0 only when TP, FP and FN are all 0, while the other form inherits an undefined precision (part 4).

> total cost = C_TP × TP + C_FP × FP + C_FN × FN + C_TN × TN

Read it as "the price of a catch times the catches, plus the price of a false alarm times the false alarms, plus the price of a miss times the misses, plus the price of an ignored example times those". C stands for cost. With the prices of 'The threshold is a business decision' (20, 5, 80, 0), the eight orders at 0.6 cost 3 × 20 + 2 × 5 + 0 × 80 = **R$ 70**, the cheapest of their eight lines (calling nobody costs 3 × 80 = 240). On the exam the cheapest line is p ≥ 0.1267: TP 230, FP 2,245, FN 442, so 4,600 + 11,225 + 35,360 = **R$ 51,185**, against R$ 53,760 for calling nobody.

> U = (sum of the ranks of the positives) − n_pos × (n_pos + 1) ÷ 2

Read it as "U is the rank sum of the positives minus n_pos times n_pos plus one, divided by two". U is the **Mann–Whitney U**, the number of (positive, negative) pairs the positive wins, a tie counting one half. Ranks of the eight orders from the lowest score up: H 1, G 2, F 3, D and E share places 4 and 5, so both get **4.5**, C 6, B 7, A 8. The late orders hold A 8 + C 6 + E 4.5 = 18.5, and U = 18.5 − 3 × 4 ÷ 2 = 18.5 − 6 = **12.5**.

> ROC-AUC = U ÷ (n_pos × n_neg)

Read it as "ROC-AUC is the pairs won divided by all the pairs". Eight orders: 12.5 ÷ (3 × 5) = 12.5 ÷ 15 = **0.8333**. Exam: U = 8,847,822 of 672 × 17,931 = 12,049,632 pairs, **0.734282**, the same as scikit-learn.

These are the numbers the first tests of your blank file check: (0.6, 1.0, 0.75) at 0.6, the line 0.6 for R$ 70, and 0.8333.

### 3. Fifteen minutes: a plan with a time for each function

The blank file [`gym/104-drill-metrics-from-a-blank-file/task.py`](../../gym/104-drill-metrics-from-a-blank-file/task.py) holds five functions, in the order in which each one helps the next:

| Minutes | What you write | Target | What you say |
|---|---|---|---|
| 0 to 1 | Nothing yet | 1 | Restate; the clarifying questions of part 1; "a score equal to the threshold is called" |
| 1 to 4 | `prf_at_threshold()`: a mask `called`, three counts, three divisions with their guards | 3 | The formulas, and "precision is 0 ÷ 0 when nothing is called" |
| 4 to 8 | `counts_at_every_threshold()`: sort from the highest score down, `np.cumsum` of the labels and of 1 − labels, keep the last row of each run of equal scores, put a row for "nobody" first | 4 | "One sort, O(n log n); then every threshold costs one step" |
| 8 to 10 | `cheapest_threshold()`: the four counts of every row from the sweep, the cost, `np.argmin` (the position of the smallest value) | 2 | "FN is n_pos − TP and TN is n_neg − FP; a tie goes to the fewest calls" |
| 10 to 13 | `average_ranks()`: sort, find where each run of equal values starts and ends, give each run the mean of its places | 3 | "Ties share their mean rank, so a tied pair counts one half" |
| 13 to 15 | `roc_auc()`: the rank sum of the positives, U, the division; a ValueError for one class | 2 | "O(n log n), not one comparison per pair" |

**A walking skeleton first**, as 'Drill: logistic regression from a blank file' taught: the thinnest version that runs, then each part improved. Here the skeleton is `prf_at_threshold()` with the counts and no guards, run on the eight orders, then the guards. If ranks take too long, write ROC-AUC by comparing every pair (`np.sum(pos[:, None] > neg[None, :])` plus one half of the ties), say "this is O(n_pos × n_neg); the rank way is O(n log n)", and come back to it: code that runs and says its cost scores far more than a perfect half of the fast way.

When time runs out, say what is left and how you would finish it. After the clock, the interviewer asks the follow-up of part 6.

### 4. The edge cases the interviewer probes

Each case below was run on the exam, or planted as a bug in a copy of the model answer (practice step 4). Learn the **symptom** (what you see on the screen), because in the round you see the symptom, not the bug.

| Case | What goes wrong | Measured | The test that catches it |
|---|---|---|---|
| **Nothing called** | precision = 0 ÷ 0 | the threshold above every score: precision = `zero_division`, recall 0 ÷ 672 = 0, F1 0 ÷ 672 = 0 | `-k prf`: nothing called, with `zero_division` 0, 1 and NaN |
| **Only one class** | recall = 0 ÷ 0 with no positive; ROC-AUC has no pair at all | our `roc_auc()` raises a ValueError; scikit-learn 1.10's `roc_auc_score` returns NaN with an `UndefinedMetricWarning` | `-k prf` (no positive), `-k auc` (one class raises) |
| **A score on the line** | `>=` and `>` disagree | real probabilities: 0 orders exactly on 0.10, both rules call 6,279; rounded to two decimals: **1,858** on 0.10, `>=` calls 7,238 (precision 0.0702), `>` calls 5,380 (0.0786) | `-k prf`: a threshold equal to a score |
| **Tied scores in the sweep** | a row between two equal scores is a line no threshold can draw | eight orders: the two 0.6 give one row (TP 3, FP 2), not two | `-k counts`: one row per distinct score |
| **Tied scores in ROC-AUC** | ranks 1 to n given in the order of the rows let the row order decide tied pairs | rounded to one decimal (7 distinct values): average ranks **0.5981**; ties broken late-first **0.2753**, late-last **0.9209** | `-k ranks`, `-k auc`: equal to SciPy and scikit-learn on scores with many ties |
| **Labels as a Python list** | `[1, 0, 1] == 1` is one `False`, not a mask | without `np.asarray`: **(0.0, 0.0, 0.0)** at every threshold, no error | `-k prf`: lists and arrays give the same answer |
| **The wrong F1 formula** | 2 × P × R ÷ (P + R) inherits an undefined P | nothing called, `zero_division` NaN: the count form gives F1 0, the other NaN | `-k prf`: F1 with `zero_division` NaN |
| **Call nobody, and ties in cost** | the line ∞ is left out, or two lines cost the same | with false alarms at 100 and misses at 1, "call nobody" (threshold ∞) is the cheapest line; when everything is free every line costs 0, and the answer must be ∞, the fewest calls (`np.argmin` returns the first of equal values, and the rows go from the fewest calls up) | `-k cost`: nobody, everybody, the fewest calls on a tie |
| **Too slow** | one pass per threshold, or every pair | 1,773.6 ms against 1.86 ms on the exam (part 5) | `-k fast`: 40,000 examples in under 0.1 s |

How to read the four that surprise people most:

1. **The line.** Real probabilities almost never repeat: the exam has 18,572 distinct values among 18,603 orders, so the two rules gave the same boxes at 0.1, 0.15 and 0.2. But many systems store a score with two decimals, or a model outputs a few values only (a tree, a rule, a rounded score). Rounded to two decimals the exam has **43** distinct values, and 1,858 orders sit exactly on 0.10: the rule moves 1,858 calls and changes precision from 0.0702 to 0.0786. That is why you state the rule and test a score on the line.
2. **Ties in ROC-AUC.** The definition counts a tied (late, on-time) pair as one half. Give each tied row its own place instead, and the order in which the rows happened to arrive decides who "wins": the same rounded scores gave **0.2753** with the late orders first in the input and **0.9209** with them last, around the honest **0.5981**. Average ranks make the answer independent of the row order. (Rounding to one decimal also threw away ranking: the AUC fell from 0.7343 to 0.5981, because orders that the model told apart now tie.)
3. **The list trap.** In plain Python, `[1, 0, 1] == 1` compares the whole list with the number 1 and answers one `False`. Then `called & False` is all False, every count is 0, and every score falls to `zero_division`: precision 0 at every threshold, without an error. This was Ines's candidate. One line prevents it: `y = np.asarray(y_true)` before any comparison (and `np.asarray(scores, dtype=float)` for the scores).
4. **Only one class.** Recall needs at least one positive, ROC-AUC at least one positive and one negative. A small slice (one seller's orders, one hour of payments) often has none. Decide, and say: our `prf_at_threshold()` returns `zero_division` for the 0 ÷ 0, our `roc_auc()` raises a ValueError with a clear message, scikit-learn 1.10 returns NaN ("not a number") with a warning. Never let it become a silent 0.5 in an average.

Two smaller ones: say that NaN scores must be rejected before sorting (NumPy puts NaN at the end of a sort, so it would join the lowest scores without a word), and that labels must be checked to hold only 0 and 1 (a label 2 is counted nowhere by these masks).

### 5. Every threshold at once: sorting by score and cumulative counts

"Now give me precision and recall at every threshold" is the next question. The slow answer calls `prf_at_threshold()` once per threshold: each call reads all n examples, so t thresholds cost **O(n × t)**. With every distinct score as a threshold, t is close to n, and the cost is O(n²): on the exam, 18,603 × 18,573 ≈ 346 million comparisons.

The fast answer is the walk of 'ROC-AUC by hand' and the sweep of 'The threshold is a business decision':

1. **Sort by score** from the highest down: O(n log n).
2. **Cumulative counts** (running totals): `tp = np.cumsum(y)` is the number of positives among the top 1, 2, ..., n; `fp = np.cumsum(1 - y)` the negatives. Moving the threshold one place down calls one more example, so each count grows by 0 or 1: O(n).
3. **One row per distinct score:** keep the last position of each run of equal scores, and put a row (∞, 0, 0) first for "nobody".
4. Every other number is one step per row: FN = n_pos − TP, TN = n_neg − FP, precision = TP ÷ (TP + FP), the cost, F1.

Measured on the exam (medians of three runs, each of five):

| All 18,573 thresholds of the exam | Time |
|---|---|
| one sort + running totals (the model answer) | **1.86 ms** |
| one pass per threshold | **1,773.6 ms** (950 times slower) |
| a grid of 100 thresholds, one pass each | 9.55 ms, and it sees only 100 of the 18,573 lines |

From the same sweep the lab read the best F1, **0.1472** at p ≥ 0.1095 (4,640 called), and the cheapest line, p ≥ 0.1267 for R$ 51,185: the numbers of 'Precision and recall' and 'The threshold is a business decision', in one pass. ROC-AUC by ranks took **1.55 ms** on the exam, scikit-learn's `roc_auc_score` 7.36 ms.

**How it grows.** On made-up data with 10% positives (seed 6):

| Examples | Sweep | ROC-AUC by ranks |
|---|---|---|
| 100,000 | 9.9 ms | 10.0 ms |
| 200,000 | 21.9 ms | 22.1 ms |
| 400,000 | 47.2 ms | 50.7 ms |
| 800,000 | 116.1 ms | 120.2 ms |

Twice the examples, a little more than twice the time: the shape of n log n, a sort. The memory is O(n): the sorted copy and two arrays of counts. A million rows sweep in about a tenth of a second; one pass per threshold would need about n² = 10¹² comparisons.

**Lists or NumPy?** At one threshold on the exam: a plain Python loop over two lists took **1.22 ms**; the model answer given the same lists **1.39 ms**, almost all of it turning the lists into arrays; the model answer given NumPy arrays **0.12 ms**. Convert once, at the edge of your code, and keep arrays after that.

### 6. The follow-up: when the classes are very unequal

"How does each of these behave when positives are very rare?" Answer with what you measured. The lab kept the model and its scores and changed only the share of late orders: every on-time exam order counted ten times, or one in five kept (seed 3). At the threshold 0.1:

| Exam version | Late share | Accuracy | "Call nobody" accuracy | Specificity | Recall | Precision | F1 | ROC-AUC | AP |
|---|---|---|---|---|---|---|---|---|---|
| on-time orders × 10 | 0.0037 | 0.6761 | **0.9963** | 0.6760 | 0.6979 | **0.0080** | 0.0158 | 0.7343 | **0.0118** |
| as it is | 0.0361 | 0.6768 | 0.9639 | 0.6760 | 0.6979 | 0.0747 | 0.1349 | 0.7343 | 0.0840 |
| 1 in 5 on-time kept | 0.1560 | 0.6831 | 0.8440 | 0.6803 | 0.6979 | 0.2876 | 0.4073 | 0.7360 | 0.3032 |

(**Specificity** = TN ÷ (TN + FP), of the on-time orders, the share left alone.) Read it number by number:

- **Accuracy looks great for doing nothing.** "Call nobody" is right for every negative, so its accuracy is the share of negatives: 96.39%, then 99.63%. The rarer the positives, the better doing nothing looks.
- **Specificity looks great too.** It is computed among the negatives only, so it does not move (0.6760), and when negatives are many, thousands of false alarms are a small share of them.
- **Recall does not move** (0.6979): it is computed among the positives only.
- **Precision falls with the base rate**: 0.0747 → 0.0080. It mixes the two groups, so ten times more negatives bring ten times more false alarms for the same catches. 'ROC or precision-recall?' gave the formula: precision = TPR × π ÷ (TPR × π + FPR × (1 − π)), with TPR the recall, FPR the false positive rate FP ÷ (FP + TN) and π (pi, here the base rate) the share of positives. Worked for the ×10 version: π = 672 ÷ 179,982 = 0.00373; 0.6979 × 0.00373 = 0.00261; 0.3240 × 0.99627 = 0.32279; precision = 0.00261 ÷ (0.00261 + 0.32279) = **0.0080**.
- **F1 falls with precision** (0.1349 → 0.0158), because F1 ignores the true negatives and is pulled towards the smaller of precision and recall.
- **ROC-AUC does not move** (0.7343): TPR and FPR are each computed inside one group, so the share of pairs won is the same however many copies of the negatives there are.
- **The precision-recall curve moves**, and its average precision with it (0.0840 → 0.0118), always read against its floor, the base rate.

**The real case.** On Orbit Pay's card payments of 'ROC or precision-recall?', one fraud in 778 on the exam (77 frauds among 59,942 payments, so 59,865 honest ones): ROC-AUC **0.9785**, average precision **0.7436**; to catch 90% of the frauds the model blocks **37 honest payments per fraud caught** (TP 70, FP 2,563), while the ROC curve calls the same point a false positive rate of 0.043. Counting every honest payment ten times left ROC-AUC at 0.9785 and took AP from 0.7436 to 0.5112.

**What to say:** for rare positives, report precision and recall at the operating point you will use (or false alarms per catch), average precision with the base rate next to it, and the expected cost if prices exist; use ROC-AUC to compare the ranking across months or groups whose base rates differ. Never report accuracy or specificity alone. How to train with a rare class is 'Rare classes'.

### 7. Score your attempt

'Review: numbers and gradients' graded **how you work** (clarified, said the shapes, correct, checked, said the cost; 0 to 2 points each). Use that again, and add this list of **what a strong answer includes**, one point each:

| # | In your code or your words | |
|---|---|---|
| 1 | Stated the threshold rule (at or above) before writing, and tested a score on the line | |
| 2 | Converted the inputs with `np.asarray` first; no Python loop over the examples | |
| 3 | Guarded every 0 ÷ 0 with `zero_division`, and wrote F1 from the counts | |
| 4 | Counted every threshold with one sort and running totals, and said O(n log n) against O(n × t) | |
| 5 | Kept one row per distinct score (ties cross the line together) and a row for "call nobody" | |
| 6 | Priced all four boxes, FN and TN from the totals, and broke cost ties by the fewest calls | |
| 7 | Average ranks for ties, and the formula U = rank sum − n_pos (n_pos + 1) ÷ 2 | |
| 8 | Said what happens with one class, and what you chose to do | |
| 9 | Named at least four tests: a case by hand, scikit-learn, brute force on random data with ties, the edge cases | |
| 10 | Answered the follow-up: accuracy and specificity flatter, precision falls with the base rate, ROC-AUC stays, PR moves | |

Out of 10. Most first attempts lose the points for the line (1), the ties (5 and 7) and one class (8). Redo the drill after one day, three days and a week, with the blank file as it is.

### Key terms

| Term | Meaning |
|---|---|
| **Blank-file exercise** | An interview task that starts from an empty file, or from only the names of the functions, so that every line is yours |
| **Threshold rule** | Whether a score equal to the threshold is called (`>=`) or not (`>`); it matters only when scores repeat, so state it and test it |
| **Tie handling** | What to do with equal scores: they cross a threshold together (one row in a sweep), and a tied (positive, negative) pair counts one half in ROC-AUC |
| **Average rank** | The rank shared by equal values: the mean of the places they fill (two values on places 4 and 5 both get 4.5); SciPy's `rankdata(..., method="average")` |
| **Sorting by score** | Putting the examples in order from the highest score down, so that each step down the list moves the threshold past one more example |
| **Cumulative counts** | Running totals of the positives and the negatives down the sorted list: TP and FP at every threshold, from one `np.cumsum` each |
| **zero_division** | The value returned when a score would be 0 ÷ 0: precision when nothing is called, recall when nothing is positive |
| **The list trap** | `[1, 0, 1] == 1` is one `False` in Python, not a mask, so code that forgets `np.asarray` counts 0 everywhere without an error |

### Common mistakes

- Not saying whether a score equal to the threshold is called, and never testing one.
- Forgetting `np.asarray`: with labels in a Python list every count is 0, and precision reads 0 at every threshold.
- Dividing without a guard: a ZeroDivisionError, or NaN, as soon as nothing is called or a slice has no positive.
- F1 as 2 × P × R ÷ (P + R): it inherits an undefined precision; the count form 2 TP ÷ (2 TP + FP + FN) stays defined.
- One pass per threshold: 950 times slower on the exam, and O(n²) when every score is a threshold.
- A row between two equal scores in the sweep, or ranks 1 to n without averaging ties: the answer then depends on the order of the rows (0.2753 or 0.9209 for the same scores).
- Leaving "call nobody" out of the cheapest threshold, or pricing only the two mistakes when the right answers cost money too.
- A silent answer for one class (0.5, or 0) instead of a ValueError or a clear NaN.
- Answering the follow-up with accuracy or ROC-AUC alone, when the positives are rare.

### Read more

- scikit-learn documentation, [*precision_recall_fscore_support*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.precision_recall_fscore_support.html): the `zero_division` setting and its default `"warn"`.
- scikit-learn documentation, [*roc_auc_score*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html), and the user guide on [*metrics and scoring*](https://scikit-learn.org/stable/modules/model_evaluation.html): the threshold conventions of `roc_curve` and `precision_recall_curve`.
- SciPy documentation, [*rankdata*](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.rankdata.html): the five ways of ranking ties, of which `"average"` is the one ROC-AUC needs.
- Wikipedia, [*Mann–Whitney U test*](https://en.wikipedia.org/wiki/Mann%E2%80%93Whitney_U_test): U from the rank sums, and its link to the area under the ROC curve.
- Google's Machine Learning Crash Course, [*Classification: ROC and AUC*](https://developers.google.com/machine-learning/crash-course/classification/roc-and-auc): the curve and the area in plain words.
- Takaya Saito and Marc Rehmsmeier, [*The Precision-Recall Plot Is More Informative than the ROC Plot When Evaluating Binary Classifiers on Imbalanced Datasets*](https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0118432) (PLOS ONE, 2015): the follow-up question, studied on many datasets.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Step 4 reads the shop's database (the PostgreSQL container `orbit-postgres` must be running) for all its parts but the first; nothing is written to it.

This is a **drill**: you write every line yourself, against the clock. The task is the blank file [`gym/104-drill-metrics-from-a-blank-file/task.py`](../../gym/104-drill-metrics-from-a-blank-file/task.py) (`gym/` holds the tasks you solve yourself, explained in [`gym/README.md`](../../gym/README.md)), and its tests are in [`test_task.py`](../../gym/104-drill-metrics-from-a-blank-file/test_task.py) next to it. The file holds only the names of the five functions, what goes in and comes out, the rule `score >= threshold`, and one worked example each; every body is `raise NotImplementedError` ("not written yet"), and it imports nothing: your first line is `import numpy as np`. Do not open `src/scratch/metrics/`, where the finished modules of the four pages live: this is the round in which you write them again from memory. The model answer is in [Answers: practice](#answers-practice), never in `gym/`, so that the blank file stays blank for your next attempt.

### 1. Before the clock (1 min)

1. **Close every other page**, this one included once you have read these four points. No notes, no earlier gym folder.
2. Open the blank file in your editor and read its docstrings: five functions, `prf_at_threshold()`, `counts_at_every_threshold()`, `cheapest_threshold()`, `average_ranks()` and `roc_auc()`, each with its minutes on the clock. Only NumPy.
3. **The interviewer.** Nobody is there to answer your clarifying questions, so: say them out loud, then read only the answers to the questions you asked, in [The interviewer's answers](#the-interviewers-answers) at the start of *Answers: practice*. For anything you did not ask, say your own assumption and go on.
4. To try your code while you write, `uv run python -i gym/104-drill-metrics-from-a-blank-file/task.py` starts Python with the file loaded (`uv` runs Python with the project's libraries; `-i` keeps Python open afterwards, so that you can type `roc_auc([1, 0], [0.9, 0.1])`). If you can, start the voice recorder of your phone.

### 2. Fifteen minutes, out loud (15 min)

Start a timer for 15 minutes. Follow the plan of theory part 3, from memory, with these targets:

- 0 to 1: restate, clarify, and say the threshold rule.
- 1 to 4 (3 min): `prf_at_threshold()`. Check on the eight orders: (0.6, 1.0, 0.75) at 0.6.
- 4 to 8 (4 min): `counts_at_every_threshold()`. Check: eight rows, TP `[0, 1, 1, 2, 3, 3, 3, 3]`.
- 8 to 10 (2 min): `cheapest_threshold()`. Check: (0.6, 70.0) with the prices 20, 5, 80, 0.
- 10 to 13 (3 min): `average_ranks()`. Check: `[0.2, 0.6, 0.6, 0.9]` gives `[1, 2.5, 2.5, 4]`.
- 13 to 15 (2 min): `roc_auc()`. Check: 0.8333; then say the cost of each function.

Stop when the timer rings, even mid-line. Then, without the clock, say out loud your answer to the follow-up: what happens to each number when one class is very rare?

### 3. The tests (1 min)

Run the tests of the blank file (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/104-drill-metrics-from-a-blank-file
```

Before you write anything: `53 failed`. With the model answer: `53 passed` in about 1.2 seconds. (There are 19 test functions; several run once per random seed or per set of prices, so pytest counts 53.) Every test that fails says why in its message, often with the likely bug, for example "with Python lists, `y_true == 1` is ONE False for the whole list". The groups, which you can run alone with `-k` (for example `-k cost`):

- **prf** (5 tests): the eight orders, a threshold equal to a score, scikit-learn's `precision_recall_fscore_support` on random data with many ties, nothing called, no positive, lists and arrays.
- **counts** (3 tests): the eight orders' table; one row per distinct score, the same as a slow loop over every threshold; the same as scikit-learn's `roc_curve` (with `drop_intermediate=False`, which keeps every point).
- **cost** (3 tests): the eight orders; the same as trying every threshold one by one, with three sets of prices; "call nobody", "call everybody" and the fewest calls on a tie.
- **ranks** (2 tests) and **auc** (5 tests): SciPy's `rankdata`; scikit-learn's `roc_auc_score` and a count of every pair; a tie counts one half; perfect, flipped and all-equal scores; a change that keeps the order keeps the AUC; one class raises a ValueError.
- **fast** (1 test): 40,000 examples with 40,000 different scores, both the sweep and the AUC in under 0.1 s; the model answer needs a few milliseconds for each, while one pass per threshold or a comparison of every pair is far above the limit. If this test seems to hang, your code compares every pair in plain Python: press Ctrl+C (stop the program), and sort instead.

The tests were checked against ten planted bugs, one at a time: `>` instead of `>=`, no `np.asarray`, no merging of ties in the sweep, ranks without averaging, no "call nobody", the last of equal costs, no check for one class, F1 from precision and recall, every pair compared, and one pass per threshold. Each one makes at least one test fail. Write the count of passed tests into your notes, and which failed: that is your list for the next attempt.

### 4. The model answer's numbers (1 min)

[`blank_file.py`](../../labs/104-drill-metrics-from-a-blank-file/blank_file.py) holds the model answer, written out exactly as in *Answers: practice*, and checks it: against scikit-learn and SciPy, on the exam, with the edge cases of theory part 4, the timings of part 5 and the follow-up of part 6. Open it while it runs: its top lists the parts and explains every word. About 15 seconds:

```bash
uv run python labs/104-drill-metrics-from-a-blank-file/blank_file.py
```

What it printed on our server in one run (some long lines are cut at the end; timings move a little from run to run):

```
1. The model answer against scikit-learn and SciPy, made-up data with ties
   200 made-up cases (seed 104), 20 to 400 rows, scores with 1 or 2 decimals
   prf     largest difference from the reference: 0.0e+00
   counts  largest difference from the reference: 2.8e-14
   cost    largest difference from the reference: 0.0e+00
   ranks   largest difference from the reference: 0.0e+00
   auc     largest difference from the reference: 1.1e-16

2. The model answer on the 18,603 exam orders of the late-delivery model
   18,603 orders, 672 late, 17,931 on time; 18,572 distinct probabilities
   threshold 0.1: TP 469, FP 5,810, FN 203, TN 12,121; precision 0.0747, recall 0.6979, F1 0.1349
   best F1 from the sweep: 0.1472 at p >= 0.1095 (4,640 called, TP 391); 18,573 rows in the sweep
   cheapest line, prices 20 / 5 / 80 / 0: p >= 0.1267, 2,475 called, R$ 51,185; calling nobody R$ ...
   ROC-AUC: ours 0.734282, scikit-learn 0.734282

3. The threshold rule: >= against >
   real probabilities: 18,572 distinct values
      t = 0.10:     0 orders exactly on the line; >= calls  6,279 (TP 469), > calls  6,279 (TP 469); ...
   rounded to 2 decimals: 43 distinct values
      t = 0.10: 1,858 orders exactly on the line; >= calls  7,238 (TP 508), > calls  5,380 (TP 423); ...
      t = 0.15:   274 orders exactly on the line; >= calls  1,442 (TP 102), > calls  1,168 (TP  86); ...

4. Ties in ROC-AUC: average ranks against ranks that break ties by row order
   real probabilities       distinct 18,572: average ranks 0.7343 (scikit-learn 0.7343); ties broken ...
   rounded to 2 decimal(s)  distinct     43: average ranks 0.7326 (scikit-learn 0.7326); ties broken ...
   rounded to 1 decimal(s)  distinct      7: average ranks 0.5981 (scikit-learn 0.5981); ties broken ...

5. The list trap: labels given as a Python list
   [1, 0, 1] == 1 gives False; np.asarray([1, 0, 1]) == 1 gives [True, False, True]
   threshold 0.1: with np.asarray (0.0747, 0.6979, 0.1349); without it (0.0, 0.0, 0.0) (no error)

6. How fast (medians of 5 runs; the server is shared)
   all 18,573 thresholds of the exam:
      one sort + running totals        1.88 ms
      one pass per threshold        1789.40 ms   (median of 3)
      a grid of 100, one pass each     9.58 ms   (and it sees only 100 of the thresholds)
   ROC-AUC on the exam:
      ranks (the model answer)         1.55 ms
      scikit-learn roc_auc_score       7.36 ms
   ...

7. Very unequal classes: the same scores, another share of late orders (threshold 0.1)
   the exam as it is      late 0.0361  accuracy 0.6768 (nobody 0.9639)  specificity 0.6760  recall ...
   on-time orders x 10    late 0.0037  accuracy 0.6761 (nobody 0.9963)  specificity 0.6760  recall ...
   1 in 5 on-time kept    late 0.1560  accuracy 0.6831 (nobody 0.8440)  specificity 0.6803  recall ...
```

What to look at:

- **Part 1:** on 200 made-up cases with many ties, every function agrees with scikit-learn or SciPy to the last digits (2.8e-14 is rounding in scikit-learn's rates, which our counts do not have).
- **Part 2:** fifteen minutes of NumPy give back the numbers of four pages: 0.0747 and 0.6979 at 0.1, the best F1 0.1472, the cheapest line 0.1267 for R$ 51,185, and the AUC 0.734282.
- **Parts 3 to 5:** the edge cases of theory part 4, measured. **Part 7:** the table of theory part 6.

Without the database, part 1 runs and the script then stops with an error saying that the database cannot be reached.

### What you built

- Your attempt in [`gym/104-drill-metrics-from-a-blank-file/task.py`](../../gym/104-drill-metrics-from-a-blank-file/task.py), and 53 tests, from a score on the line to 40,000 examples against the clock, that you can come back to as often as you like: [`test_task.py`](../../gym/104-drill-metrics-from-a-blank-file/test_task.py)
- The model answer, checked against scikit-learn and SciPy, with the edge cases and the cost measured on the exam: [`labs/104-drill-metrics-from-a-blank-file/blank_file.py`](../../labs/104-drill-metrics-from-a-blank-file/blank_file.py)
- An answer for Ines: her candidate's bug was the list trap (labels in a Python list, `y == 1` one False, every count 0); the edge cases that tell working code from code that runs are a score on the line, nothing called, one class, tied scores in the sweep and in the ranks, and a too-slow loop; the follow-up answers are in *Answers: interview questions*.

**For the product:** nothing new. The finished metric modules stay in `src/scratch/metrics/`, and the threshold helper in `src/orbit/models/delivery/threshold.py`.

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **TP, FP, FN, TN** are caught, false alarm, missed and correctly ignored; an example is **called** when its score is at or above the **threshold**; **precision** = TP ÷ (TP + FP), **recall** = TP ÷ (TP + FN), **specificity** = TN ÷ (TN + FP); **ROC-AUC** is the share of (positive, negative) pairs the positive wins, a tie counting one half; **average precision** sums up the precision-recall curve; the **base rate** is the share of positives.

**1.** The exam's probabilities, rounded to two decimals, put 1,858 orders exactly on the threshold 0.10. What does the threshold rule change there?

- A. "At or above" calls 7,238 orders (precision 0.0702), "strictly above" calls 5,380 (precision 0.0786): the 1,858 orders on the line move together; with the real probabilities (18,572 distinct values) both rules called the same 6,279
- B. Nothing: real data never has scores on the line
- C. Only recall changes; precision stays the same
- D. "Strictly above" is always right, because scikit-learn's `predict()` uses it

**Your answer:**

**2.** A candidate's `prf_at_threshold()` returns (0.0, 0.0, 0.0) at every threshold of the exam, without any error, when the labels come as a Python list. Why?

- A. A Python list cannot hold whole numbers
- B. `y_true == 1` on a list compares the whole list with 1 and gives one `False`, so every mask `called & False` is all False, every count is 0, and each score falls to `zero_division`; `np.asarray(y_true)` first fixes it
- C. The threshold was above every probability
- D. The model is bad at every threshold

**Your answer:**

**3.** `counts_at_every_threshold()` keeps only the last row of each run of equal scores. Why?

- A. To save memory
- B. To make the ROC-AUC higher
- C. Equal scores cross the line together: no threshold can call one and not the other, so a row between them would describe a line nobody can draw (the eight orders: the two 0.6 give one row, TP 3, FP 2)
- D. Because NumPy's sort mixes up equal scores

**Your answer:**

**4.** On the exam's 18,573 thresholds, one pass per threshold took 1,773.6 ms, one sort with running totals 1.86 ms, and a grid of 100 thresholds 9.55 ms. What is the right summary?

- A. The grid is the best choice: fast, and close enough
- B. One pass per threshold is O(n × t), about 346 million comparisons here; one sort is O(n log n) and then one step per threshold, about 950 times faster and exact; the grid is cheap but sees only 100 of the lines
- C. All three have the same complexity; the differences come from the shared server
- D. One pass per threshold is fine: under two seconds

**Your answer:**

**5.** With the probabilities rounded to one decimal (7 distinct values), average ranks gave ROC-AUC 0.5981, the same as scikit-learn; ranks 1 to n with ties broken by the order of the rows gave 0.2753 with the late orders first and 0.9209 with them last. What does this show?

- A. Rounding scores makes the AUC more honest
- B. The "late orders last" version is the right one
- C. scikit-learn handles ties wrongly
- D. With many ties, breaking them by row order lets the order in which the rows arrived decide pairs that are really ties; average ranks count each tied pair as one half, as the definition says, so the answer does not depend on the row order

**Your answer:**

**6.** Every label of a small slice is 0 (no late order at all). What should `prf_at_threshold()` and `roc_auc()` do?

- A. Both return 0.5
- B. Both return 0
- C. `prf_at_threshold()` returns `zero_division` for recall (0 ÷ 0), and precision 0 if something is called; `roc_auc()` raises a ValueError because there is no pair (scikit-learn 1.10 returns NaN with a warning instead): either is fine if you say which
- D. Let Python stop with a ZeroDivisionError: the caller will see it

**Your answer:**

**7.** How does `cheapest_threshold()` treat "call nobody" and two thresholds that cost the same?

- A. It never calls nobody, because a call always helps; on a tie it takes the lower threshold
- B. It averages the two thresholds of equal cost
- C. It takes the threshold with the most catches
- D. It tries "call nobody" (threshold ∞) as one of the lines, because it can be the cheapest (false alarms at 100 and misses at 1); on a tie it takes the line that calls the fewest, which `np.argmin` gives because the rows go from the fewest calls up

**Your answer:**

**8.** Every on-time exam order was counted ten times (the late share fell from 0.0361 to 0.0037); the scores did not change. At the threshold 0.1, which numbers stayed and which moved?

- A. Recall (0.6979), specificity (0.6760) and ROC-AUC (0.7343) stayed; precision (0.0747 → 0.0080), F1 (0.1349 → 0.0158) and average precision (0.0840 → 0.0118) fell; the accuracy of "call nobody" rose from 0.9639 to 0.9963
- B. Every number moved, because the data changed
- C. ROC-AUC fell together with precision
- D. Nothing moved, because the model is the same

**Your answer:**

**9.** On Orbit Pay's card payments, one fraud in 778, the model scored ROC-AUC 0.9785 and average precision 0.7436; to catch 90% of the frauds it blocks 37 honest payments per fraud caught. What should a report on it lead with?

- A. Average precision with the base rate next to it, and the operating point in words people feel (false alarms per catch, or precision at the recall wanted); ROC-AUC alone looks near perfect because its false positive rate divides by 59,865 honest payments
- B. Accuracy, because it counts every payment
- C. ROC-AUC only: it is the standard
- D. Specificity, because honest payments are the majority

**Your answer:**

**10.** At one threshold of the exam, a plain Python loop over two lists took 1.22 ms, the model answer given the same lists 1.39 ms, and the model answer given NumPy arrays 0.12 ms. What is the lesson?

- A. NumPy is slower than plain Python
- B. Plain Python loops are the fastest way to compute metrics
- C. The model answer has a bug that makes it slow on lists
- D. Turning the lists into arrays costs more than the counting itself; convert once, at the edge of your code, and keep arrays after that: then the counting is ten times faster than the loop

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page. In a coding round, also write the code: the model answer of practice is the code.

A few words appear in almost every question:

- **Precision, recall, F1:** of the called, the share that are positive; of the positives, the share called; 2 TP ÷ (2 TP + FP + FN).
- **Threshold:** the line on the score above which (or at which) an example is called positive.
- **ROC-AUC:** the chance that a random positive gets a higher score than a random negative, a tie counting one half.
- **Base rate:** the share of positives in the data.

### Machine learning coding round

**1. Write a function that returns precision, recall and F1 for a given threshold.**

*Clarify the rule on the line and the 0 ÷ 0 cases, then a mask, three counts, three guarded divisions; say the tests.*

**2. Now find the threshold that costs least, if a false alarm costs 5 and a miss costs 80. What does it cost to try every threshold?**

*One sort, running totals, the four boxes from the totals, the cost, argmin; O(n log n) against O(n × t).*

**3. Compute ROC-AUC from a list of scores and labels, without libraries. What about ties?**

*Average ranks, U, divide by the pairs; or the pair count first, with its cost.*

**4. Which edge cases would you test?**

*Nothing called, one class, a score on the line, tied scores, lists, a perfect and a flipped ranking, big inputs.*

**5. How does each of these metrics behave when the positive class is very rare?**

*Accuracy and specificity flatter, recall stays, precision and F1 fall with the base rate, ROC-AUC stays, PR moves; numbers.*

**6. Your ROC-AUC changes when you shuffle the rows. What is wrong?**

*Ties broken by position; average ranks.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The plan gives this iteration no question from the banks: it is the timed rerun, from a blank file, of four pages that answer them. The questions on precision and recall (AI 295, ML 94, ML 120) are answered in 'Precision and recall', the threshold chosen by cost (ML 164) in 'The threshold is a business decision', computing ROC-AUC (ML 93) in 'ROC-AUC by hand', and PR-AUC against ROC-AUC (AI 309, ML 121) in 'ROC or precision-recall?'. This page's interview questions 1, 2, 3 and 5 are those questions asked the way a coding round asks them.

## Finish

1. Score your attempt with the checklist of theory part 7 (out of 10), and with the five points of 'Review: numbers and gradients' (out of 10). Then add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 104 | [Drill: metrics from a blank file](phase-09-measuring-models/104-drill-metrics-from-a-blank-file.md) | Drill | 7/10 | 9/10 | 2027-04-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 4 of the practice (put the next free number in the first column):

```
| N | 104 · Drill: metrics from a blank file | Late-delivery exam, all 18,573 thresholds: one sort + running totals (the blank-file answer) | 1.86 ms; best F1 0.1472 at p ≥ 0.1095; cheapest line p ≥ 0.1267, R$ 51,185 | one pass per threshold: 1,773.6 ms (950 times slower) | `uv run python labs/104-drill-metrics-from-a-blank-file/blank_file.py` |
| N+1 | 104 · Drill: metrics from a blank file | Late-delivery exam: ROC-AUC by average ranks (the blank-file answer) | 1.55 ms, 0.734282 (= scikit-learn) | scikit-learn roc_auc_score: 7.36 ms | `uv run python labs/104-drill-metrics-from-a-blank-file/blank_file.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. `git add -A` also takes your code in the blank file; to keep the blank file blank for your next attempt, copy your code into your notes and undo the change first with `git checkout gym/104-drill-metrics-from-a-blank-file/task.py`:

```bash
git status
git add -A
git commit -m "Iteration 104: drill, metrics from a blank file"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'Precision and recall', theory part 10: precision divides by TP + FP = 0, so it is 0 ÷ 0; recall divides by TP + FN = 2, so it is 0 ÷ 2 = 0; F1 written with the counts, 2 TP ÷ (2 TP + FP + FN), is 0 ÷ 2 = 0, defined. That is why your blank file's F1 uses the counts: from precision and recall it would inherit the undefined precision.
*Why not the others:* A: recall and F1 have a bottom of 2. B: F1 is undefined only when TP, FP and FN are all 0. D: precision divides by zero calls.

**2. D.** Taught in 'Precision and recall', theory part 2: the table is `[[TN, FP], [FN, TP]]` (truth on the rows, the class 0 first), so `tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()`. For Leo's list it printed `[[17077, 854], [596, 76]]`. Useful in the round when you check your counts against scikit-learn in a test.
*Why not the others:* A: that is the order of many textbooks, which put the positive class first, not scikit-learn's. B: that reads the textbook table down the columns. C: that reads scikit-learn's table down the columns.

**3. A.** Taught in 'The threshold is a business decision', theory part 1: "the two differ only for an order whose probability equals the threshold exactly, which almost never happens with 18,572 different probabilities among 18,603 orders, but say which rule you use". This page shows where it does happen: with scores rounded to two decimals, 1,858 orders sit on 0.10.
*Why not the others:* B: an order below the threshold is left alone by both rules. C: the rule has nothing to do with 0.5. D: they differ exactly on the line.

**4. B.** Taught in 'The threshold is a business decision', theory part 4, step 3: "orders with the same probability must be called together: no line can split them". The same holds for the ROC curve's diagonal step of 'ROC-AUC by hand'. Your `counts_at_every_threshold()` keeps the last position of each run of equal scores for the same reason.
*Why not the others:* A: the rows dropped are few (31 on the exam); the reason is correctness. C: the sweep is our own code. D: two orders can have the same probability without being copies; nothing is removed, they are counted together.

**5. A.** Taught in 'ROC-AUC by hand', theory part 5: the three 0.7 fill places 2, 3 and 4 of the sorted list, whose mean is (2 + 3 + 4) ÷ 3 = 3, so each gets rank 3; 0.3 gets 1 and 0.9 gets 5. The ranks still add up to 1 + 2 + 3 + 4 + 5 = 15. Your `average_ranks()` does this; SciPy's `rankdata(..., method="average")` is the reference.
*Why not the others:* B: those are ranks that break the tie by position, the bug of this page's part 4. C: 2 is the "min" rank, the lowest place of the run. D: 4 is the "max" rank, the highest place.

**6. C.** Taught in 'ROC-AUC by hand', theory part 5, "why it works": the rank of a late order is 1 plus the number of orders below it, which are other late orders and the on-time orders it beats. If the late orders were the lowest, their ranks would be 1 to n_pos, summing to n_pos × (n_pos + 1) ÷ 2 (1 + 2 + 3 = 6 for three): the part that comes from beating each other. What remains counts only on-time orders beaten. For the eight orders: 18.5 − 6 = 12.5.
*Why not the others:* A: ties are handled by the average ranks, which give half a place. B: those are pairs lost; they never enter the rank sum. D: the formula works with ranks from 1; the subtraction is not an offset of one per order.

**7. D.** Taught in 'ROC or precision-recall?', theory part 7: "Never compare the AP of two datasets with different base rates as if they were on one scale: AP 0.08 on the deliveries and 0.74 on the frauds are measured from floors of 0.036 and 0.0013." Against its floor the delivery model's lift is 2.3 and the fraud model's 579; the fraud model is indeed far better, but not "nine times", and AP alone does not show it.
*Why not the others:* A: a model that knows nothing gets the base rate as AP, so the scale starts at a different place on each dataset. B: higher AP is better. C: AP is fine within one dataset; ROC-AUC is the one to compare across base rates, but it does not make AP wrong.

**8. A.** Taught in 'Drill: binary search without mistakes', theory part 6: "the number flagged at t is `len(scores) − lower_bound(scores, t)`, everything from the first score at least t to the end". Scores equal to t are included, because lower_bound stops at the first of them: the rule "at or above" of this page.
*Why not the others:* B: that counts the scores below t. C and D: off by one; lower_bound already points at the first score that counts.

**9. D.** Taught in 'Drill: logistic regression from a blank file', theory part 3: "A walking skeleton with a correct gradient and no L2 scores far more than a perfect sigmoid with nothing around it." Every later change is small and can be run at once, and when the clock rings you show code that runs. Here: a `prf_at_threshold()` that runs on the eight orders first, then the guards.
*Why not the others:* A: one perfect part with nothing around it is what the skeleton avoids. B: a plan earns the clarifying points only. C: code never run may not run at all; run it after every part.

**10. B.** Taught in 'Randomness you can repeat', theory part 6: "every addition rounds. In Python, `(0.1 + 0.2) + 0.3` is `0.6000000000000001`, and `0.1 + (0.2 + 0.3)` is `0.6`." scikit-learn builds its rates and areas in another order than your code, so the last digits can differ (2.8e-14 in this page's part 1). Counts are whole numbers and can be compared with `==`; decimals need a tolerance.
*Why not the others:* A: scikit-learn uses 8-byte numbers here. C: these metrics use no randomness. D: speed is not the reason; `==` would fail on correct code.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 4, case "a score on the line": the 1,858 orders with a rounded score of exactly 0.10 are called by "at or above" and not by "strictly above", so the two rules call 7,238 and 5,380 orders. With the real probabilities nobody sits on 0.10 and both call 6,279. This is why you say the rule and test a score equal to the threshold.
*Why not the others:* B: stored or rounded scores, trees and rules produce many equal scores. C: both TP and FP change, so precision changes too (0.0702 against 0.0786). D: both rules are fine; scikit-learn's own curves use "at or above".

**2. B.** Theory part 4, the list trap: in Python, a list compared with a number is one `False`, not a list of answers. `called & False` is a mask of False, so TP = FP = FN = 0, and precision, recall and F1 all fall to `zero_division`, 0 by default. The model answer's first line, `y = np.asarray(y_true).astype(int)`, turns a list into an array, after which `y == 1` compares each label. This was Ines's candidate.
*Why not the others:* A: lists hold whole numbers fine. C: at 0.1 the right answer is (0.0747, 0.6979, 0.1349). D: the same model gives real numbers when the labels are an array.

**3. C.** Theory parts 4 and 5: a threshold either calls both equal scores or neither, so the counts can only change after the last of them. A row in the middle would claim, for example, "TP 2, FP 2" for the eight orders, a split of D and E that no threshold can make. scikit-learn's `roc_curve` with `drop_intermediate=False` gives exactly one row per distinct score, which the tests compare with.
*Why not the others:* A: the reason is correctness, and few rows are dropped on real probabilities. B: the AUC by ranks does not use the sweep. D: the model answer sorts with `kind="stable"`, and the order inside a run does not matter once only its last row is kept.

**4. B.** Theory part 5: each pass reads all 18,603 orders, 18,573 times; the sort reads them O(n log n) once, and then every threshold is one step on the running totals. 1,773.6 ÷ 1.86 is about 950. The grid of 100 costs 100 passes and is cheap, but the cheapest or best-F1 line may fall between two of its points.
*Why not the others:* A: a grid is an approximation and sees 100 of 18,573 lines; the sweep is both exact and faster. C: O(n × t) and O(n log n) are different shapes; the made-up sizes show the sweep about doubling with n. D: with a million rows, one pass per threshold would be about 10¹² comparisons.

**5. D.** Theory part 4, case "tied scores in ROC-AUC": the definition counts a tied pair as one half. Ranks 1 to n given in row order turn every tied pair into a full win or a full loss, decided by which row came first: the same scores gave 0.2753 or 0.9209. Average ranks give every member of a run the mean of its places, which is exactly half a win per tied pair, and match scikit-learn (0.5981).
*Why not the others:* A: rounding threw away ranking (0.7343 → 0.5981). B: neither ordering is right; both depend on the input order. C: scikit-learn agrees with the average ranks.

**6. C.** Theory part 4, case "only one class": recall's bottom, TP + FN, is the number of positives, 0 here, so recall is `zero_division`; precision is 0 ÷ (calls) if anything is called. ROC-AUC needs a positive and a negative to make a pair. Raising a ValueError is a clear choice; scikit-learn 1.10 returns NaN with an `UndefinedMetricWarning`. What is not fine is a silent number.
*Why not the others:* A: 0.5 would claim "a coin", which nothing measured. B: 0 would claim "every pair lost". D: a crash deep inside a report helps nobody; handle the case on purpose and say how.

**7. D.** Theory part 4 and practice step 3: the first row of the sweep, threshold ∞, is "call nobody", and with false alarms at 100 and misses at 1 it is the cheapest (cost 2, two misses). The rows go from the fewest calls up, and `np.argmin` returns the first of equal values, so a tie goes to the fewest calls, the rule of 'The threshold is a business decision'.
*Why not the others:* A: a call costs money and can lose it; leaving "nobody" out is one of the planted bugs. B: a threshold between two scores calls the same examples as the higher one; averaging adds nothing. C: the most catches is not the cheapest when false alarms cost money.

**8. A.** Theory part 6: recall is computed among the late orders and specificity among the on-time ones, so neither moves; ROC-AUC counts pairs, and ten copies of each on-time order multiply the won and the total pairs by ten. Precision, F1 and average precision mix the two groups, so ten times the on-time orders bring ten times the false alarms. Doing nothing looks better and better by accuracy: 0.9963.
*Why not the others:* B: the model's ranking and the rates inside each group are unchanged. C: ROC-AUC stayed at 0.7343. D: precision fell by a factor of about nine.

**9. A.** Theory part 6, "the real case", from 'ROC or precision-recall?': the false positive rate divides the 2,563 blocked honest payments by all 59,865 honest ones (0.043), which looks small; precision divides the 70 catches by the 2,633 flagged (0.0266). Average precision with its base rate (0.00128) judges the whole list, and false alarms per catch says what a customer at a till feels.
*Why not the others:* B: "never flag anything" scores 99.87% accuracy here. C: ROC-AUC is right for comparing ranking across base rates, but alone it hides the refused cards. D: specificity is near 1 for almost any threshold when honest payments are this many.

**10. D.** Theory part 5, "lists or NumPy?": `np.asarray` on two lists of 18,603 Python numbers costs about 1.3 ms, more than a plain loop doing the counting; once the data are arrays, the masks and sums take 0.12 ms. So convert once, where the data enter, and keep arrays: every further threshold or metric then costs a tenth of the loop.
*Why not the others:* A: on arrays NumPy was ten times faster. B: the loop beat only the version that converts lists on every call. C: the time is the conversion, which is needed and correct.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Write a function that returns precision, recall and F1 for a given threshold.

- **Clarify first:** is a score equal to the threshold **positive** (`>=`) or not (`>`); labels 0/1 or booleans; lists or arrays; what to return for 0 ÷ 0 (a `zero_division` argument, like scikit-learn's); can scores tie.
- **Code** (the first function of [Answers: practice](#answers-practice)): `y = np.asarray(y_true).astype(int)`; `called = np.asarray(scores, dtype=float) >= threshold`; TP, FP, FN as sums of **boolean masks** (arrays of True and False); precision TP/(TP+FP), recall TP/(TP+FN), **F1 = 2TP/(2TP+FP+FN)**, each guarded. O(n) time, O(n) extra memory for the mask, no Python loop.
- **Edge cases out loud:** nothing called → precision undefined; no positives → recall undefined; F1 from counts is undefined only when TP = FP = FN = 0 (from P and R it would inherit NaN); the **list trap** (`[1, 0, 1] == 1` is `False`).
- **Tests:** a case by hand (eight orders at 0.6: 0.6, 1.0, 0.75); a threshold equal to a score; `precision_recall_fscore_support(..., average="binary", zero_division=0)` on random data with ties; the 0 ÷ 0 cases; lists and arrays.
- **Numbers to quote:** on the late-delivery exam at 0.1: precision 0.0747, recall 0.6979, F1 0.1349, equal to scikit-learn.

#### 2. Now find the threshold that costs least, if a false alarm costs 5 and a miss costs 80. What does it cost to try every threshold?

- **Ask the price of all four boxes:** a caught example may cost something too (R$ 20 on our shop: the call plus a customer who is still unhappy); only the **regrets** (mistake minus right answer) decide the threshold.
- **Candidates:** only the distinct scores, plus "call nobody" (+∞): the cost changes only when the line passes a score.
- **Algorithm:** sort descending (O(n log n)); **cumulative counts** `tp = cumsum(y)`, `fp = cumsum(1 − y)`; keep the last index of each tie group; FN = P − TP, TN = N − FP; cost vector; `argmin` (the first minimum = the fewest calls). Total **O(n log n)** time, O(n) memory, against **O(n·t)** for one pass per threshold (O(n²) with every score as a threshold).
- **Measured:** 1.86 ms against 1,773.6 ms on 18,603 orders (~950×); cheapest line p ≥ 0.1267, R$ 51,185, saving R$ 2,575 against calling nobody.
- **Then say:** with **calibrated** probabilities (right on average) the **Bayes-optimal** threshold (the best rule for one example whose probability is known) is (C_FP − C_TN) ÷ ((C_FP − C_TN) + (C_FN − C_TP)) = 5/65 = 0.0769; ours are not calibrated in the exam months, so choose on a validation set, apply a capacity limit as a count, not a number ('The threshold is a business decision').

#### 3. Compute ROC-AUC from a list of scores and labels, without libraries. What about ties?

- **Meaning:** P(score of a random positive > score of a random negative), ties ½; equal to the **Mann–Whitney U** ÷ (n_pos · n_neg).
- **Fast way:** **average ranks** (sort ascending, mean place per run of equal values: O(n log n)), U = Σ ranks of positives − n_pos(n_pos+1)/2, AUC = U/(n_pos·n_neg). The eight orders: 18.5 − 6 = 12.5 → 0.8333.
- **Brute force** for tests or as a first version: compare every pair, `np.sum(p[:, None] > n[None, :]) + 0.5 * np.sum(p[:, None] == n[None, :])`, O(n_pos·n_neg) time and memory (12 million pairs on the exam; 'ROC-AUC by hand' measured 18.0 ms for them against 1.85 ms by ranks).
- **Ties:** never break them by position (the same scores gave 0.2753 or 0.9209); average ranks implement the ½. **One class:** undefined: raise (or NaN, as scikit-learn 1.10 does).
- **Alternatively:** the trapezoid area under the ROC curve built from the same sweep (a tie is a diagonal step, whose triangle is the ½).
- **Numbers:** exam AUC 0.734282, equal to scikit-learn; 1.55 ms against 7.36 ms.

#### 4. Which edge cases would you test?

- **Zero division:** nothing called (precision), no positives (recall), both (F1); check the `zero_division` value is returned, including NaN.
- **One class:** recall undefined, ROC-AUC undefined (ValueError or NaN, said).
- **Threshold on a score:** the rule (`>=` or `>`) on a score equal to the threshold; with scores rounded to two decimals, 1,858 exam orders sat on 0.10.
- **Ties:** one sweep row per distinct score; tie = ½ in AUC; **invariance** to row order (shuffle and compare) and to a **monotone transform** of the scores (same AUC).
- **Perfect, flipped, all-equal** scores: AUC 1, 0, 0.5.
- **Input types:** lists, arrays, booleans, ints vs floats; reject NaN scores and labels other than 0/1.
- **Reference and brute force:** scikit-learn and SciPy, and slow-but-obvious versions, on many small random inputs with forced ties (**property-based** style: many generated inputs instead of a few hand-picked ones), plus one large input with a time limit for the complexity.
- **Mutants:** plant a bug (`>` for `>=`, ordinal ranks, no "nobody" row) and check a test fails; ours caught all ten.

#### 5. How does each of these metrics behave when the positive class is very rare?

- **Accuracy:** dominated by the negatives; "predict all negative" reaches 1 − base rate (0.9963 when the late share is 0.37%). Useless alone.
- **Specificity / FPR:** computed among negatives only; unchanged by the base rate (0.6760), and looks excellent because negatives are many.
- **Recall / TPR:** computed among positives only; unchanged (0.6979), but noisy when positives are few (77 frauds).
- **Precision:** falls with the base rate: precision = TPR·π/(TPR·π + FPR·(1−π)); 0.0747 → 0.0080 at ten times the negatives; **F1** follows (0.1349 → 0.0158).
- **ROC-AUC:** **prevalence-invariant** (unchanged by the base rate: 0.7343 both times; fraud 0.9785 both times), so it can look near perfect while precision is unusable: recall 0.9 on the frauds cost 37 false alarms per catch.
- **PR curve / average precision:** moves with the base rate (0.0840 → 0.0118; fraud 0.7436 → 0.5112); its no-skill floor is the base rate, so report it next to AP.
- **Report:** precision/recall (or false alarms per catch) at the operating point, AP with base rate and a bootstrap interval, expected cost; ROC-AUC to compare ranking across periods with different base rates.

#### 6. Your ROC-AUC changes when you shuffle the rows. What is wrong?

- **Diagnosis:** the code breaks **ties by position**: ordinal ranks (1..n in sorted order with a stable sort), or a sweep that emits a point between equal scores. A correct AUC is a function of the multiset of (score, label) pairs only.
- **Symptom size:** on the exam rounded to one decimal, 0.2753 or 0.9209 instead of 0.5981.
- **Fix:** **average ranks** (`rankdata(method="average")`), or collapse each run of equal scores into one diagonal step before the trapezoids.
- **Test:** shuffle the rows with a few seeds and assert the AUC is identical; compare with `roc_auc_score` on scores with many ties.

### Answers: practice

#### The interviewer's answers

Read only the answers to the questions you asked out loud.

| Your question | The interviewer's answer |
|---|---|
| Is a score equal to the threshold called? | Yes: at or above. |
| Labels 0 and 1? | Yes, or True and False. |
| Lists or NumPy arrays? | Either. |
| What should 0 ÷ 0 give? | A value the caller chooses; 0 by default. |
| Can scores repeat? | Yes, often. |
| How big? | Up to a million examples. |
| May I use scikit-learn or SciPy? | No: NumPy only. In a test, yes. |
| What if there is only one class? | Precision and recall: the chosen value. ROC-AUC: your choice; say it. |
| Which prices for the cheapest threshold? | Catch 20, false alarm 5, miss 80, ignored 0. |

#### The model answer

Put `import numpy as np` at the top of your blank file and fill the bodies with these lines (the docstrings stay as they are). Your lines may look different and still be right: the tests decide.

```python
import numpy as np


def prf_at_threshold(y_true, scores, threshold, zero_division=0.0):
    y = np.asarray(y_true).astype(int)  # a list or an array -> NumPy 0/1
    called = np.asarray(scores, dtype=float) >= threshold  # at or above: called
    tp = int(np.sum(called & (y == 1)))  # caught
    fp = int(np.sum(called & (y == 0)))  # false alarm
    fn = int(np.sum(~called & (y == 1)))  # missed
    precision = tp / (tp + fp) if tp + fp else zero_division  # nothing called: 0 / 0
    recall = tp / (tp + fn) if tp + fn else zero_division  # nothing positive: 0 / 0
    f1 = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else zero_division
    return precision, recall, f1


def counts_at_every_threshold(y_true, scores):
    y = np.asarray(y_true).astype(int)
    s = np.asarray(scores, dtype=float)
    order = np.argsort(-s, kind="stable")  # highest score first: O(n log n)
    s, y = s[order], y[order]
    tp = np.cumsum(y)  # positives among the top 1, 2, ..., n
    fp = np.cumsum(1 - y)  # negatives among them
    last = np.r_[s[1:] != s[:-1], True]  # the last row of each run of equal scores
    return np.r_[np.inf, s[last]], np.r_[0, tp[last]], np.r_[0, fp[last]]


def cheapest_threshold(y_true, scores, cost_tp, cost_fp, cost_fn, cost_tn):
    thresholds, tp, fp = counts_at_every_threshold(y_true, scores)
    n_pos, n_neg = tp[-1], fp[-1]  # the last row calls everybody
    cost = cost_tp * tp + cost_fp * fp + cost_fn * (n_pos - tp) + cost_tn * (n_neg - fp)
    i = int(np.argmin(cost))  # the first of equal costs: the fewest calls
    return float(thresholds[i]), float(cost[i])


def average_ranks(values):
    v = np.asarray(values, dtype=float)
    order = np.argsort(v, kind="stable")  # smallest first
    v_sorted = v[order]
    starts = np.r_[0, np.flatnonzero(v_sorted[1:] != v_sorted[:-1]) + 1]  # each run's start
    ends = np.r_[starts[1:], len(v)]  # one past each run's end
    ranks = np.empty(len(v))
    ranks[order] = np.repeat((starts + 1 + ends) / 2, ends - starts)  # mean of the places
    return ranks


def roc_auc(y_true, scores):
    y = np.asarray(y_true).astype(int)
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    if n_pos == 0 or n_neg == 0:
        raise ValueError("ROC-AUC needs at least one positive and one negative")
    rank_sum = average_ranks(scores)[y == 1].sum()
    u = rank_sum - n_pos * (n_pos + 1) / 2  # pairs won, ties counting one half
    return float(u / (n_pos * n_neg))
```

With these lines, `uv run pytest gym/104-drill-metrics-from-a-blank-file` says `53 passed`.

Notes:

- **`np.r_[...]`** joins numbers and arrays into one array: `np.r_[np.inf, s[last]]` puts ∞ in front of the distinct scores. `s[1:] != s[:-1]` compares each sorted score with the next one; True means "the next score is different", so this position is the last of its run. The final `True` closes the last run.
- **The ranks** use the same idea from the other side: `starts` are the positions where a new value begins in the sorted list, `ends` one past where it stops. The places of a run are start + 1 to end (ranks count from 1), and their mean is (start + 1 + end) ÷ 2. `np.repeat` gives that mean to every member, and `ranks[order] = ...` puts each rank back at the example's original position.
- **The sort is stable** (`kind="stable"`, equal values keep their input order). The answers do not depend on it, because ties are merged or averaged; it only makes the intermediate arrays repeatable.
- **Precision and recall at every threshold** come from the same sweep in two more lines: `tp / np.maximum(tp + fp, 1)` and `tp / tp[-1]`, which is how the lab found the best F1. The first row (nobody called) has precision 0 ÷ 0: the `np.maximum(..., 1)` turns it into 0, and you should say so.
- **No input checks** beyond one class, to fit fifteen minutes. In the interview, say that you would reject NaN scores, labels other than 0 and 1, and arrays of different lengths, as `src/orbit/models/delivery/threshold.py` does.

---

<!-- nav:start -->
**Previous:** [103 · Drill: binary search without mistakes](103-drill-binary-search-without-mistakes.md) · **Next:** [105 · Review: measuring models](105-review-measuring-models.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 4 iterations)
<!-- nav:end -->
