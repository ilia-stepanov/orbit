# 096 · ROC-AUC by hand

`ML` · `Scratch` · [Phase 09: Is the model any good?](README.md) · 30 minutes

**Goal:** judge the late-delivery model at every threshold at once, with one number. Build its ROC curve by sorting the 18,603 exam orders by probability and walking down the list with running counts, then find the area under the curve without any library in two ways: as a sum of strips, and as the share of (late, on-time) pairs in which the late order got the higher probability, counted fast from ranks. Check both against scikit-learn (0.734282 every time), say in one plain sentence what 0.73 means, find Leo's 930 calls and the other operating points of 'Precision and recall' on the curve, and see four things the number cannot tell you.

**You will learn:** the true positive rate and the false positive rate, read from the four boxes; how the ROC curve is built from a sorted list, and why equal scores make a diagonal step; the area by trapezoids, worked on eight made-up orders; the plain meaning of ROC-AUC, the chance that a random late order gets a higher score than a random on-time one, with ties counting one half (0.5 is a coin, 1 is perfect, below 0.5 the scores point the wrong way); the same number from ranks, the Mann–Whitney U, with average ranks for ties; why the rank way costs O(n log n) and the pair way O(n_pos × n_neg), measured; how to read the curve and where each threshold sits on it; why AUC ignores calibration, says nothing about the threshold, can hide a bad top of the list and does not move with the share of late orders; how sure an AUC of 0.734 is (the bootstrap); and the answer to "compute ROC-AUC from a list of scores and labels: what does the number mean?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Probability, threshold, exam:** the late-delivery model gives every order a probability of being late (a number from 0 to 1); a threshold turns it into yes or no; the exam (test set) is the 18,603 orders bought from June to August 2018 that the model never saw while learning, 672 of them late ('The first model, end to end').
- **The four boxes and their scores:** caught (true positive, TP), false alarm (false positive, FP), missed (false negative, FN), correctly ignored (true negative, TN); **recall** = TP ÷ (TP + FN), **specificity** = TN ÷ (TN + FP), **precision** = TP ÷ (TP + FP). Leo's list of the 930 riskiest exam orders: TP 76, FP 854, FN 596, TN 17,077 ('Precision and recall').
- **Running total:** the sum of everything so far; NumPy's `np.cumsum([1, 0, 1])` gives `[1, 1, 2]` ('Drill: running totals').
- **Big O:** how the work grows with the size n of the input; sorting n numbers costs O(n log n), two loops over everything O(n²) ('How fast is your code?').
- **Bootstrap:** drawing n cases from our n cases at random, with replacement, many times, and computing the score on every draw to see how much it moves ('Is the difference real?').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests, small functions that check that code gives the right answers; scikit-learn is the well-known library of ready-made models and scores.

> **From Kenji, head of the machine learning platform:** Every model report that reaches me opens with "AUC 0.73", and I sign the release form under it without being able to say what it means. Before it becomes a field on our release form, I need three things: one sentence that explains the number to Noor, our own code that computes it so that we can check the libraries, and a list of what the number hides, so that nobody ships a model on it alone.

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

All 10 questions come back to what earlier iterations taught. Four come from 'Precision and recall', whose four boxes this page turns into a curve; two from 'Logistic regression by hand' (the sigmoid that orders the probabilities sorted here, and the log loss that sees what the AUC does not); one from 'Is the difference real?' (the bootstrap, used for the range of the AUC). Three come from further back: Leo's riskiest share in 'The first model, end to end', growth rates in 'How fast is your code?' and the broadcasting rule of 'Broadcasting: math without loops'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 096` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **probability** is a number from 0 to 1 that says how likely something is; the **exam** is the 18,603 orders the late-delivery model never saw while learning, 672 late and 17,931 on time; **TP, FP, FN, TN** are the four boxes: caught, false alarm, missed, correctly ignored.

**1.** *(review: 'Precision and recall')* Leo's list leaves 17,077 of the 17,931 on-time exam orders alone (it calls the other 854). What is the score TN ÷ (TN + FP), and how much is it here?

- A. Precision, 0.0817
- B. Specificity, 0.9524
- C. Recall, 0.1131
- D. Accuracy, 0.9221

**Your answer:**

**2.** *(review: 'Precision and recall')* What precision does a list of 930 exam orders picked at random have, on average?

- A. The base rate, the share of late orders: 672 ÷ 18,603 = 0.0361
- B. 0.5, because a random pick is a coin toss
- C. 930 ÷ 18,603 = 0.05, the share of orders picked
- D. 0, because a random list knows nothing

**Your answer:**

**3.** *(review: 'Precision and recall')* On the exam, F1 is highest (0.1472) when the 4,640 riskiest orders are called. Why is that not automatically the list Leo should use?

- A. F1 counts a needless call exactly as bad as a missed late parcel, and his team can call only one order in twenty (930): the costs and the capacity decide
- B. Because F1 is only defined at the threshold 0.5
- C. Because the best F1 always has the highest precision, and Leo wants recall
- D. Because 4,640 is an even number, and thresholds must be odd

**Your answer:**

**4.** *(review: 'Precision and recall')* Recall, TP ÷ (TP + FN), has two other names. Which?

- A. Precision and positive predictive value
- B. Specificity and true negative rate
- C. Sensitivity and true positive rate
- D. Accuracy and hit ratio

**Your answer:**

**5.** *(review: 'The first model, end to end')* The riskiest 1% of the exam, 186 orders, held 26 of the 672 late orders. A random pick of 1% holds 0.01 × 672 = 6.7 on average. How many times better than chance is the model there?

- A. 1.0 times
- B. 2.3 times
- C. 2.8 times
- D. 3.9 times

**Your answer:**

**6.** *(review: 'Logistic regression by hand')* The model turns a score z into a probability with the sigmoid, p = 1 ÷ (1 + e^(−z)). Two orders have scores −1.6 and −0.4. Do you get a different list if you sort the orders by z instead of by p?

- A. No: the sigmoid always rises (a bigger z always gives a bigger p), so both sorts give the same order; only the numbers differ
- B. Yes: the sigmoid squeezes the scores, so the order changes near 0.5
- C. Yes: negative scores come out in the reverse order
- D. It depends on the threshold

**Your answer:**

**7.** *(review: 'Logistic regression by hand')* An order arrived on time, and the model had given it a probability of late of 0.8. What is its log loss, −ln(probability given to what really happened)?

- A. 0.223
- B. 1.609
- C. 2.303
- D. 6.908

**Your answer:**

**8.** *(review: 'Is the difference real?')* You have 10,000 bootstrap scores. Which two of them bound the 95% percentile interval?

- A. The smallest and the largest score
- B. The mean minus and plus one standard deviation
- C. The 2.5th and the 97.5th percentile: the scores with 250 of the 10,000 below them and 250 above them
- D. The 5th and the 95th percentile

**Your answer:**

**9.** *(review: 'How fast is your code?')* A function took 60 ms on 20,000 items and 240 ms on 40,000. With k = log(t₂ ÷ t₁) ÷ log(n₂ ÷ n₁), what is the exponent k?

- A. 0.5
- B. 1
- C. 2
- D. 4

**Your answer:**

**10.** *(review: 'Broadcasting: math without loops')* `a` has shape (672,) and `b` has shape (17931,). What is the shape of `a[:, None] > b` (`a[:, None]` makes `a` a column of shape (672, 1))?

- A. (672,): one comparison per value of `a`
- B. (17931,): one comparison per value of `b`
- C. An error: the sizes differ and neither is 1
- D. (672, 17931): every value of `a` compared with every value of `b`, 12,049,632 True/False values

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why one number for every threshold, the two rates, the curve built from a sorted list, its area by strips, the same area as a share of pairs, the fast way through ranks, the shop, reading the curve, what the number does not see, how sure it is and how fast each way runs. Every new word is explained the first time it appears. Every number about the shop comes from [`roc_auc.py`](../../labs/096-roc-auc-by-hand/roc_auc.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/096-roc-auc-by-hand/results.md).

**The model of this phase**, as in 'Precision and recall': the first late-delivery model, trained exactly as [`train.py`](../../src/orbit/models/delivery/train.py) trains it (holes filled with the training medians, the three inputs distance, weight and promised days put on one scale, scikit-learn's logistic regression with its default settings) on the 77,867 orders bought before 1 June 2018. It gives a probability of "late" to each of the **18,603 exam orders**: **672 late, 17,931 on time**.

### 1. One number for every threshold

'Precision and recall' scored the model at one threshold at a time: at 0.5 it caught 2 late orders, Leo's 930 calls caught 76, the threshold 0.1 caught 469. Each threshold is a different yes/no machine built from the same probabilities. Two questions remain. Is the **model** good, before anybody picks a threshold? And is a new model better than the old one at **every** threshold, or only at the one somebody happened to try?

To answer, describe each threshold with two numbers taken from the four boxes:

> TPR = TP ÷ (TP + FN)

Read it as "the **true positive rate** is the caught late orders divided by all the late orders". It is recall under another name. Leo's list: 76 ÷ 672 = **0.1131**.

> FPR = FP ÷ (FP + TN)

Read it as "the **false positive rate** is the false alarms divided by all the on-time orders". It is 1 − specificity. Leo's list: 854 ÷ 17,931 = **0.0476**: 4.8% of the customers whose parcel is on time get a needless call.

The two rates have a useful property: each is computed **inside one group**, the late orders or the on-time orders. TPR asks "of the late ones, how many did we flag?", FPR "of the on-time ones, how many did we flag?". An everyday picture: a smoke alarm. TPR is the share of real fires it rings for; FPR is the share of evenings of cooking toast on which it rings anyway. A more sensitive alarm raises both.

### 2. The ROC curve: sort, walk down, count

The **ROC curve** draws every threshold as one point, FPR along the bottom and TPR up the side. The name comes from radar engineers of the Second World War: *receiver operating characteristic*, how a radar receiver behaves at each setting of its sensitivity. Medicine and machine learning kept the name.

You do not need to try thresholds one by one. **Sort the orders by score from the highest down, and walk down the list.** Put the threshold right below the first order: one order is called late. Move it below the second: two are called. At each step one more order crosses the line, and either TP grows by one (it was late) or FP grows by one (it was on time). Keep running totals of both, and every position of the list is one point of the curve.

**Eight made-up orders**, already sorted: 3 late, 5 on time, and two orders (D and E) with the same score.

| Order | Score | Truth | Called late if score ≥ | TP | FP | TPR = TP ÷ 3 | FPR = FP ÷ 5 |
|---|---|---|---|---|---|---|---|
| (start) | | | above every score | 0 | 0 | 0 | 0 |
| A | 0.9 | late | 0.9 | 1 | 0 | 0.333 | 0 |
| B | 0.8 | on time | 0.8 | 1 | 1 | 0.333 | 0.2 |
| C | 0.7 | late | 0.7 | 2 | 1 | 0.667 | 0.2 |
| D | 0.6 | on time | 0.6 | 2 | 2 | (no point: E has the same score) | |
| E | 0.6 | late | 0.6 | 3 | 2 | 1 | 0.4 |
| F | 0.4 | on time | 0.4 | 3 | 3 | 1 | 0.6 |
| G | 0.3 | on time | 0.3 | 3 | 4 | 1 | 0.8 |
| H | 0.2 | on time | 0.2 | 3 | 5 | 1 | 1 |

Read the walk as a path on a grid: **a late order is a step up** (by 1 ÷ 3), **an on-time order a step to the right** (by 1 ÷ 5). The path starts at (0, 0), where nothing is called, and ends at (1, 1), where everything is called.

**Ties.** D and E have the same score, 0.6. No threshold can put one above the line and the other below it: they cross together. So the curve has no point between them; it goes in one move from (0.2, 0.667) to (0.4, 1), **a diagonal step**: one step right and one step up at once. In code, keep only the last row of each run of equal scores. The late-delivery exam has 18,572 different probabilities for 18,603 orders, so a few such ties happen there too.

**The three lines to remember on the picture:**

- **The perfect model** puts every late order above every on-time one: the path goes straight up to (0, 1), then right to (1, 1). The top-left corner means "every late order caught, no false alarm".
- **A coin** (random scores) mixes the two groups: the path wanders along the **diagonal** from (0, 0) to (1, 1), because each step is as likely to go right as up, in proportion to the sizes of the two groups.
- **Flipped scores** (late orders get the lowest scores) run below the diagonal.

**Which way does "called" go?** 'Precision and recall' called an order late when its probability was **strictly above** the threshold, as scikit-learn's `predict()` does. scikit-learn's `roc_curve` and our `roc_curve()` label each point with the lowest score that is called: point i means "every order with score **≥** thresholds[i]". Both describe the same points; only the label of the threshold differs. The first threshold is written +∞ (infinity), a line above every score, for the point (0, 0).

In NumPy the whole walk is four lines: `order = np.argsort(-s)` sorts from the highest down, `tp = np.cumsum(y[order])` and `fp = np.cumsum(1 - y[order])` are the running totals, and dividing by the last value of each turns counts into rates. Sorting costs O(n log n), the running totals O(n).

### 3. The area under the curve, the first way: strips

A better model's path climbs faster and stays nearer the top-left corner, so it leaves more room under it. The **area under the curve (AUC)** measures that room. The whole square has an area of 1, so the AUC is a number from 0 to 1. ROC-AUC is the AUC of the ROC curve (other curves have areas too: 'ROC or precision-recall?' meets another one).

Cut the area into vertical strips, one between each two neighbouring points. Each strip is a **trapezoid** (a shape with two parallel sides): its area is its width times the mean of its two heights.

> area = Σ (x₍ᵢ₊₁₎ − xᵢ) × (yᵢ + y₍ᵢ₊₁₎) ÷ 2

Read it as "the area is the sum, over all neighbouring pairs of points, of the width (the next x minus this x) times the mean of the two heights". Here x is the FPR, y the TPR, and Σ means "add up". A flat step is a rectangle (both heights equal); a diagonal step is a rectangle plus a triangle; a step straight up has width 0 and adds nothing.

**The eight orders.** The points are (0, 0), (0, 0.333), (0.2, 0.333), (0.2, 0.667), (0.4, 1), (0.6, 1), (0.8, 1), (1, 1). The strips:

| From → to | Width | Mean height | Area |
|---|---|---|---|
| (0, 0) → (0, 0.333) | 0 | | 0 |
| (0, 0.333) → (0.2, 0.333) | 0.2 | 0.333 | 0.0667 |
| (0.2, 0.333) → (0.2, 0.667) | 0 | | 0 |
| (0.2, 0.667) → (0.4, 1), the diagonal tie step | 0.2 | (0.667 + 1) ÷ 2 = 0.833 | 0.1667 |
| (0.4, 1) → (1, 1), three flat steps | 0.6 | 1 | 0.6 |

Sum: 0.0667 + 0.1667 + 0.6 = **0.8333**. scikit-learn's `auc(fpr, tpr)` is this trapezoid sum, and `roc_auc_score` gives 0.8333 too.

### 4. The same area as a share of pairs: what the number means

The area has a second, plainer meaning. Take **every pair** of one late order and one on-time order. The eight orders have 3 × 5 = 15 pairs. Call a pair **won** when the late order has the higher score, **half won** when the two scores are equal, and lost otherwise:

| Late order | against B (0.8) | D (0.6) | F (0.4) | G (0.3) | H (0.2) | Won |
|---|---|---|---|---|---|---|
| A (0.9) | 1 | 1 | 1 | 1 | 1 | 5 |
| C (0.7) | 0 | 1 | 1 | 1 | 1 | 4 |
| E (0.6) | 0 | ½ (tie) | 1 | 1 | 1 | 3.5 |

12.5 of 15 pairs are won:

> ROC-AUC = (pairs won + ½ × pairs tied) ÷ (n_pos × n_neg)

Read it as "ROC-AUC is the number of pairs in which the late order scores higher, plus half the pairs that tie, divided by the number of all pairs". n_pos is the number of positives (late orders, 3), n_neg the number of negatives (on-time orders, 5). Here: 12.5 ÷ 15 = **0.8333**, the same as the strips.

**Why the two ways agree.** In the walk of part 2, each on-time order is one step to the right, of width 1 ÷ n_neg. The height of the curve at that step is the share of late orders already passed, that is, the share of late orders that scored **higher** than this on-time order. So the strip of each on-time order has the area "share of late orders that beat it" ÷ n_neg, and adding up the strips adds up the won pairs. A tie is a diagonal step, whose trapezoid takes exactly half of the rectangle: the "½" of the formula.

**The plain meaning**, the sentence for Kenji and Noor: **ROC-AUC is the chance that a randomly picked late order gets a higher score than a randomly picked on-time order** (a tie counting as half a win).

- **0.5 is a coin.** Random scores win half the pairs.
- **1 is perfect.** Every late order is above every on-time one.
- **Below 0.5, the scores point the wrong way.** 0 means every late order is below every on-time one. Turning the scores around (using −score) gives 1 − AUC: a model at 0.27 is a model at 0.73 read upside down, usually a sign of a mixed-up label or a sign error.

It is a measure of **ranking quality**: how well the scores put the late orders ahead of the on-time ones. It never looks at a threshold, which is why it judges all of them at once. Credit scoring often reports the same number as the **Gini coefficient**, 2 × AUC − 1 (0 for a coin, 1 for perfect).

### 5. The fast way to count pairs: ranks

Counting pairs one by one means n_pos × n_neg comparisons. The exam has 672 × 17,931 = **12,049,632 pairs**; a shop with ten times the orders would have a hundred times the pairs. Sorting does it with far less work.

Give every order a **rank**: its place in the list sorted from the **lowest** score up, starting at 1. Orders that tie share the mean of the places they occupy: D and E fill places 4 and 5, so both get **4.5**. For the eight orders, from the lowest: H 1, G 2, F 3, D 4.5, E 4.5, C 6, B 7, A 8.

Now add up the ranks of the late orders: A 8 + C 6 + E 4.5 = 18.5. Then

> U = (sum of the ranks of the positives) − n_pos × (n_pos + 1) ÷ 2

Read it as "U is the rank sum of the late orders minus n_pos times n_pos plus one, divided by two". U is the **Mann–Whitney U** statistic (Henry Mann and Donald Whitney, 1947, a classic test of "do the values of one group tend to be larger?"). For the eight orders: 18.5 − 3 × 4 ÷ 2 = 18.5 − 6 = **12.5**: exactly the won pairs. And

> ROC-AUC = U ÷ (n_pos × n_neg)

Here 12.5 ÷ 15 = **0.8333** again.

**Why it works.** The rank of a late order is 1 plus the number of orders below it. Those are other late orders and on-time orders it beats. If the late orders were the lowest of all, they would hold the ranks 1, 2, ..., n_pos, whose sum is n_pos × (n_pos + 1) ÷ 2 (1 + 2 + 3 = 6 for three orders): that is the part of the rank sum that late orders get from beating **each other**. Subtract it, and what remains counts only the on-time orders beaten. With average ranks, a late order tied with an on-time order gets half a place for it: the ½ again.

The cost: one sort, O(n log n), and one pass. In the practice you write this formula, and the finished `roc_auc_by_ranks()` in [`src/scratch/metrics/roc.py`](../../src/scratch/metrics/roc.py) does it with `rank_with_ties()`, which equals SciPy's `rankdata(..., method="average")` (SciPy is a well-known library of math tools; its `mannwhitneyu` computes U for a test).

### 6. On the shop: one number, four ways

On the 18,603 exam orders (lab part 1):

| Way | ROC-AUC |
|---|---|
| strips under our curve (`roc_auc_trapezoid`) | 0.734282 |
| ranks: U = 8,847,822 pairs won of 12,049,632 (`roc_auc_by_ranks`) | 0.734282 |
| all 12 million pairs, compared with NumPy (`roc_auc_by_pairs`) | 0.734282 |
| scikit-learn's `roc_auc_score` | 0.734282 |

On a random sample of 500 exam orders (seed 1, 18 of them late), two plain Python loops over the 18 × 482 pairs, our ranks and scikit-learn all gave **0.767865**: brute force agrees on a sample small enough to check by hand. The curve itself, 18,573 points (one per distinct probability, plus the start), is the same as scikit-learn's `roc_curve(y, p, drop_intermediate=False)` (by default scikit-learn drops the points in the middle of straight runs, which does not change the area).

**What 0.734 means:** pick one late and one on-time exam order at random; 73.4% of the time the late one has the higher probability. The lab checked it by drawing a million such random pairs (seed 2): the late order was higher in **0.7345** of them. Next to it, a coin (random scores, seed 0) scored **0.4981**, and the scores turned around (−p) scored **0.2657** = 1 − 0.7343.

So the model ranks clearly better than chance, and far from perfectly: in about one pair in four, an on-time order looks riskier than a late one. A model whose yes/no answers at 0.5 were useless ('The first model, end to end') has a ranking that is worth something; that is why Leo's list works at all.

### 7. Reading the curve

The curve of the exam as a picture (lab part 2; `*` is the curve, `.` the diagonal of a coin, the letters are the operating points of 'Precision and recall'):

```
   1.00 |                                          *********
        |                                  *********    ..
        |                            ******          ...
        |                       ******             ..
        |                   *****               ...
   0.75 |                  **                 ..
        |               *T*                ...
        |              **                ..
        |            F**              ...
        |           **              ..
   0.50 |          **            ...
        |         **           ..
        |        **         ...
        |      **         ..
        |      *       ...
   0.25 |     *      ..
        |    **   ...
        |   **  ..
        |  L*...
        |**..
   0.00 |H.
        ---------------------------------------------------
        0                     FPR 0.5                    1
```

TPR goes up, FPR goes right. Every point of the curve is one **operating point** (a threshold and the mistakes it makes):

| Letter | Operating point ('Precision and recall') | TP | FP | TPR | FPR | Precision |
|---|---|---|---|---|---|---|
| H | threshold 0.5 | 2 | 1 | 0.0030 | 0.0001 | 0.6667 |
| L | Leo's 930 calls (probability 0.1684 or more) | 76 | 854 | 0.1131 | 0.0476 | 0.0817 |
| F | the best F1, the top 4,640 (0.1095 or more) | 391 | 4,249 | 0.5818 | 0.2370 | 0.0843 |
| T | threshold 0.1 | 469 | 5,810 | 0.6979 | 0.3240 | 0.0747 |

Read it from the bottom left. The threshold 0.5 sits almost on the starting corner: nearly nothing called. Leo's list is low on the curve: 11% of the late orders for 4.8% of the on-time ones. Moving down the threshold moves the point up and to the right along the same curve. The curve itself never changes: the model draws it, and **choosing a threshold only chooses where on it you stand**. Which point is best depends on what each mistake costs and how many calls the team can make, the subject of 'The threshold is a business decision'.

A few more readings (lab part 2, TPR between two points read on the straight line that joins them): at FPR 0.01, TPR 0.0432; at 0.05, 0.1176; at 0.1, 0.2366; at 0.2, 0.4940; at 0.5, 0.8452. The steep start says the top of the list holds late orders well above their share; the flat end says the last third of the list is nearly all on-time orders.

Two curves of two models are easy to compare when one is above the other everywhere: that model is better at every threshold. When they cross, the AUC can prefer one while the other is better at the operating point you use: look at the curve near your point, not only at the area.

### 8. What the number does not see

ROC-AUC looks only at the **order** of the scores. That is its strength and the source of four blind spots.

**1. It ignores calibration.** Any change that keeps the order of the scores keeps every pair won or lost, so the AUC cannot move. (Such a change is called a **monotone transform**: it never swaps two scores.) Lab part 4:

| Scores | ROC-AUC | Average probability | Log loss |
|---|---|---|---|
| the model's probabilities | 0.734282 | 0.0896 | 0.1689 |
| halved, p ÷ 2 | 0.734282 | 0.0448 | 0.1474 |
| p to the 10th power | 0.734282 | 0.0001 | 0.7854 |
| pushed towards 0.5, (p + 1) ÷ 3 | 0.734282 | 0.3632 | 0.4701 |
| the score z = ln(p ÷ (1 − p)), not a probability | 0.734282 | | |
| only the ranks 1 to 18,603 | 0.734282 | | |

The share of late exam orders is 0.0361. A model that says "0.01%" on average and one that says "36%" have the same AUC as the real one, although both are badly wrong about **how likely** lateness is. The log loss of 'Logistic regression by hand' sees it (0.1689 against 0.7854). Whether "a 30% chance" really means 30 in 100, **calibration**, is measured in 'Is 70% really 70%? Calibration'. Use AUC to judge the ranking, and a calibration check before anybody uses the probabilities as probabilities (to price a risk, to compute an expected cost).

**2. It says nothing about the threshold.** The same AUC of 0.734 contains the useless threshold 0.5 and Leo's useful list. A model with a good AUC still needs somebody to choose the operating point.

**3. It can hide a bad top of the list.** The AUC counts every pair the same, whether it sits at the top of the list, where Leo's team works, or deep in the bottom, which nobody will ever call. Two made-up rankings of 10 orders, 4 late (`+`) and 6 on time (`-`), top first (lab part 5):

| Ranking, top first | ROC-AUC | Late orders in the top 2 |
|---|---|---|
| A: `- - + + + + - - - -` | 0.6667 | 0 |
| B: `+ + - - + - - - - +` | 0.6667 | 2 |

Both win 16 of the 24 pairs. For a team that calls two customers, A is useless and B is perfect. When only the top matters, measure the top: **precision at k** (the precision of the top k, Leo's precision@930 = 0.0817), the TPR at a small FPR (0.1176 at FPR 0.05), or the **partial AUC**, the area of only the left part of the curve. scikit-learn's `roc_auc_score(y, p, max_fpr=0.05)` gives a rescaled partial AUC (0.5 for a coin, 1 for perfect, McClish's correction); on the exam it is **0.5218**: in the region where Leo works, the model is much closer to a coin than the 0.734 suggests.

**4. It does not move with the base rate.** The **base rate** is the share of positives, here 3.61%. TPR and FPR are each computed inside one group, so changing how many on-time orders there are changes neither. Lab part 6:

| Exam | Late share | ROC-AUC | At threshold 0.1: TPR | FPR | Precision |
|---|---|---|---|---|---|
| as it is | 0.0361 | 0.7343 | 0.6979 | 0.3240 | 0.0747 |
| every on-time order counted 10 times | 0.0037 | 0.7343 | 0.6979 | 0.3240 | **0.0080** |
| 1 in 5 on-time orders kept (seed 3) | 0.1560 | 0.7360 | 0.6979 | 0.3197 | **0.2876** |

With ten times the on-time orders, every count of pairs grows ten times, so the AUC is exactly the same, while the precision at the same threshold falls from 7.5% to 0.8%: ten times the false alarms for the same catches. This is a strength when you compare models across months with different shares of late orders, and a danger when positives are very rare: an AUC that looks excellent can go with a precision too low to act on. Orbit Pay's frauds, one payment in about six hundred, show it on real data in 'ROC or precision-recall?'.

### 9. How sure is 0.734?

The exam is one sample of orders; another summer would give a slightly different AUC. The bootstrap of 'Is the difference real?' answers how much it moves: draw 18,603 orders from the 18,603 at random with replacement, each with its label and its probability, compute the AUC, repeat. With 1,000 draws (seed 0; 2.0 seconds with the rank way), the **95% interval is 0.7178 to 0.7509**, and the bootstrap standard deviation (the typical distance of a draw's AUC from their mean) is **0.0087**. A second model that "improves AUC from 0.734 to 0.740" has not shown anything yet; to compare two models fairly, draw the **same** orders for both in each round, the paired bootstrap of 'Is the difference real?'. The range is driven mostly by the smaller group: 672 late orders, not 18,603 orders.

### 10. How fast is each way?

Medians of 5 runs on this server (lab part 8; the server is shared, so the times moved by a few per cent between runs):

| Way | The exam (18,603 orders) |
|---|---|
| ranks, ours | 1.85 ms |
| scikit-learn's `roc_auc_score` (builds the curve, then the strips) | 7.15 ms |
| all pairs with NumPy, in chunks | 18.0 ms |
| all pairs with two plain Python loops | 0.36 s (median of 3) |

On made-up data with 10% positives:

| Orders | Ranks | Pairs (NumPy) |
|---|---|---|
| 10,000 | 1.05 ms | 13.1 ms |
| 20,000 | 2.04 ms (× 1.9) | 59.7 ms (× 4.6) |
| 40,000 | 4.21 ms (× 2.1) | 280.6 ms (× 4.7) |
| 80,000 | 8.84 ms (× 2.1) | 1,257.5 ms (× 4.5) |

Twice the orders: the ranks take about twice the time (exponent k = log 2.1 ÷ log 2 ≈ 1.1, the n log n of a sort, which looks almost linear), the pairs about four to five times (k ≈ 2.2): with a fixed share of positives, n_pos × n_neg grows like n². Carried on to a million orders (an extrapolation, not a measurement), the pairs would need about 200 seconds and the ranks a fraction of a second. Write the pair count to understand and to test; use the sort.

### Key terms

| Term | Meaning |
|---|---|
| **True positive rate (TPR)** | TP ÷ (TP + FN): of the positives, the share called positive; recall under another name (Leo's list 76 ÷ 672 = 0.1131) |
| **False positive rate (FPR)** | FP ÷ (FP + TN): of the negatives, the share called positive; 1 − specificity (Leo's list 854 ÷ 17,931 = 0.0476) |
| **ROC curve** | The points (FPR, TPR) of every threshold, from (0, 0) (nothing called) to (1, 1) (everything called); built by sorting the scores and walking down with running counts |
| **Area under the curve (AUC)** | The area under a curve in the unit square; for the ROC curve, a number from 0 to 1 found by adding trapezoid strips |
| **ROC-AUC** | The chance that a random positive gets a higher score than a random negative, ties counting one half; 0.5 = a coin, 1 = perfect; 0.7343 for the late-delivery model |
| **Ranking quality** | How well the scores put the positives ahead of the negatives, whatever the threshold; what ROC-AUC measures |
| **Tie (in scores)** | Examples with the same score: they cross every threshold together, make a diagonal step on the curve and count one half as a pair |
| **Rank, average rank** | The place of a score in the list sorted from the lowest up, starting at 1; tied scores share the mean of their places (4 and 5 give 4.5) |
| **Mann–Whitney U** | The number of (positive, negative) pairs won, ties counting one half: rank sum of the positives − n_pos (n_pos + 1) ÷ 2; ROC-AUC = U ÷ (n_pos × n_neg) |
| **Operating point** | One threshold of a model, with its TPR and FPR: one point of the ROC curve |
| **Monotone transform** | A change of the scores that never swaps two of them (halving, squaring positive numbers, the logarithm); leaves ROC-AUC unchanged |
| **Partial AUC** | The area under only part of the ROC curve, usually the left part with a small FPR, where a short list works; scikit-learn's `max_fpr` |
| **Gini coefficient (of a model)** | 2 × AUC − 1, the same ranking quality on a scale from 0 (coin) to 1 (perfect), common in credit scoring |
| **Bootstrap interval of the AUC** | The middle 95% of the AUCs of many redraws of the examples with replacement (0.7178 to 0.7509 for the exam) |

### Common mistakes

- Reading ROC-AUC as accuracy, or as "the model is right 73% of the time". It is the share of (late, on-time) pairs ranked the right way round; the model's yes/no answers at 0.5 were right 96.39% of the time and nearly useless.
- Forgetting ties. Counting a tie as a win or as a loss changes the AUC; it counts one half. With ranks, give tied scores their average rank; with the curve, keep one point per distinct score (a diagonal step).
- Computing the AUC from yes/no answers instead of scores. `roc_auc_score(y, model.predict(X))` builds a curve with one middle point and measures one threshold; give it the probabilities, `predict_proba(X)[:, 1]`.
- Concluding that a model is well calibrated, or ready to use, because its AUC is high. Halving every probability leaves the AUC at 0.734282 and makes the probabilities wrong; the threshold still has to be chosen.
- Comparing models by AUC when only the top of the list will be used. Two rankings with AUC 0.6667 had 0 and 2 late orders in the top 2; look at precision at k or the left part of the curve.
- Trusting an excellent AUC on very rare positives. Counting the on-time orders ten times left the AUC at 0.7343 and cut the precision at 0.1 from 0.0747 to 0.0080.
- An AUC below 0.5 taken as "worse than random". It means the scores are reversed: a mixed-up label or a sign error. Look for the bug, do not flip the scores silently.
- Counting all pairs in two loops on big data. It is O(n_pos × n_neg): 1.26 s at 80,000 made-up orders against 8.8 ms for the ranks, and it grows four times for every doubling.
- Reporting an AUC without its range. On 672 late orders, the 95% interval is about ±0.017.

### Read more

- scikit-learn documentation, [*roc_curve*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_curve.html) (`drop_intermediate`, and `thresholds[0]` set to infinity) and [*roc_auc_score*](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html) (`max_fpr` for the partial AUC, `multi_class` for more than two classes); the user guide, [*Receiver operating characteristic (ROC)*](https://scikit-learn.org/stable/modules/model_evaluation.html#roc-metrics).
- Tom Fawcett, [*An introduction to ROC analysis*](https://doi.org/10.1016/j.patrec.2005.10.010), Pattern Recognition Letters 27(8), 2006: the curve, the sorted walk, ties and the pair meaning, in one readable article.
- James Hanley and Barbara McNeil, *The meaning and use of the area under a receiver operating characteristic (ROC) curve*, Radiology 143(1), 1982: the link between the area and the Mann–Whitney statistic, and its standard error.
- Google's Machine Learning Crash Course, [*ROC and AUC*](https://developers.google.com/machine-learning/crash-course/classification/roc-and-auc).
- Wikipedia, [*Receiver operating characteristic*](https://en.wikipedia.org/wiki/Receiver_operating_characteristic) and [*Mann–Whitney U test*](https://en.wikipedia.org/wiki/Mann%E2%80%93Whitney_U_test) (the section on the area under the curve).
- The paper of this phase, Shachar Kaufman, Saharon Rosset, Claudia Perlich and Ori Stitelman, *Leakage in Data Mining: Formulation, Detection, and Avoidance* (ACM Transactions on Knowledge Discovery from Data, 2012). Its competition stories are full of AUCs that looked too good to be true; it comes back in 'Leakage: when the answer hides in the data'.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/096-roc-auc-by-hand/`](../../gym/096-roc-auc-by-hand/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/metrics/roc.py`](../../src/scratch/metrics/roc.py) (`src/scratch/` is the project's library of ideas built by hand; `metrics/` holds its scores, next to the four boxes of 'Precision and recall', which `roc.py` imports).

### 1. Fill the three gaps (5 min)

Open [`gym/096-roc-auc-by-hand/task.py`](../../gym/096-roc-auc-by-hand/task.py). Its top explains every word: a **pair** (one late and one on-time order), a **rank** (the place of a score from the lowest up, ties sharing their mean place), **TPR** and **FPR** (of the late, of the on-time orders, the share called late). Three places are marked `# YOUR CODE`:

1. **`auc_by_pairs(y, scores)`**: theory part 4, the definition. Count the pairs in which the late score is higher, add half the ties, into `won`. Two loops work; one NumPy line does too, with the column `late[:, None]` compared with the row `on_time` (the broadcasting of 'Broadcasting: math without loops').
2. **`auc_by_ranks(y, scores)`**: theory part 5. The ranks of all the scores with the given `rank_with_ties()`, the rank sum of the late orders, then U = rank sum − n_pos (n_pos + 1) ÷ 2. Three lines.
3. **`roc_points(y, scores)`**: theory part 2, the walk. Put the labels in the order of the sorted scores, then two running totals with `np.cumsum`: late orders passed, on-time orders passed. Three lines; the tie handling and the division are given.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/096-roc-auc-by-hand
```

Before you write anything: `20 failed`. The tests check your three functions on the eight orders of the theory (0.8333, U = 12.5, the curve point by point), that a tie counts one half, and against **scikit-learn**'s `roc_auc_score` and `roc_curve` on five sets of random scores rounded to one decimal, so that ties are everywhere; and that a perfect ranking gives 1, a flipped one 0 and all-equal scores 0.5. When you see `20 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/096-roc-auc-by-hand/task.py
```

It scores the eight orders, then trains the first late-delivery model as `train.py` does and computes the AUC of its 18,603 exam probabilities your three ways. What it printed on our server with the solution, in about 3 seconds:

```
eight orders  pairs 0.8333  ranks 0.8333  trapezoids 0.8333   (page: 0.8333 three times)
the exam      pairs 0.7343  ranks 0.7343  trapezoids 0.7343   (page: 0.7343 three times)
```

Three different computations, one number. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`roc_auc.py`](../../labs/096-roc-auc-by-hand/roc_auc.py) uses the finished code of `src/scratch/metrics/` and checks it against scikit-learn, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About 15 seconds:

```bash
uv run python labs/096-roc-auc-by-hand/roc_auc.py
```

What it printed on our server (parts shortened; the full output, with the curve picture of theory part 7, is in [`results.md`](../../labs/096-roc-auc-by-hand/results.md)):

```
0. Eight made-up orders: 3 late, 5 on time, sorted from the highest score down
   strips [0.0, 0.0667, 0.0, 0.1667, 0.2, 0.2, 0.2]  -> area 0.8333
   late ranks [8.0, 6.0, 4.5], sum 18.5; U = 18.5 - 3·4/2 = 12.5; AUC = U / (3·5) = 0.8333
   pairs won 12.5 of 15 -> 0.8333; scikit-learn roc_auc_score 0.8333

1. The model of the phase on its exam
   exam 18,603 orders: 672 late, 17,931 on time; 12,049,632 (late, on-time) pairs; 18,572 distinct probabilities
   by trapezoids  0.734282
   by ranks       0.734282   (U = 8,847,822.0 pairs won)
   by all pairs   0.734282
   scikit-learn   0.734282
   a coin (random scores, seed 0): 0.4981; the flipped scores (-p): 0.2657 = 1 - 0.7343

2. The curve, and the points of 'Precision and recall' on it
   L Leo's 930 calls      TP   76  FP   854 -> TPR 0.1131, FPR 0.0476  (precision 0.0817)

3. The plain meaning: a million random (late, on-time) pairs
   late order higher in 0.7345 of the pairs (ties 0.00000); AUC 0.7343

4. AUC ignores calibration: same order, other numbers
   halved (p / 2)                    AUC 0.734282  average probability 0.0448  log loss 0.1474

6. AUC ignores the base rate
   every on-time order x10     late share 0.0037  AUC 0.7343  at 0.1: TPR 0.6979, FPR 0.3240, precision 0.0080

7. How sure is the AUC? 1,000 bootstrap draws of the 18,603 exam orders (seed 0)
   AUC 0.7343, 95% interval 0.7178 to 0.7509, bootstrap standard deviation 0.0087; 1000 draws in 2.0 s

8. How fast? Ranks against all pairs (median of 5 runs)
   exam: ranks 1.85 ms, pairs with NumPy 18.0 ms, pairs with two plain-Python loops 0.36 s (median of 3), ...
     n 80,000: ranks    8.84 ms   pairs   1257.5 ms
```

What to look at:

- **Parts 0 and 1:** three ways and scikit-learn agree to six decimals, on eight orders and on twelve million pairs.
- **Parts 2 and 3:** the operating points of 'Precision and recall' on one curve; a million random pairs confirm the plain meaning.
- **Parts 4 to 6:** the four blind spots, each with a number.
- **Parts 7 and 8:** the range of the AUC, and the sort beating the pairs more and more as the data grows.

We ran the script three times: every number was the same except the timings (every random step has a fixed seed). Try your own change of the probabilities in part 4, for example `np.sqrt(p)`: the AUC will not move.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_metrics_roc.py
```

[`tests/test_scratch_metrics_roc.py`](../../tests/test_scratch_metrics_roc.py) compares every function with **scikit-learn**'s `sklearn.metrics`: the curve with `roc_curve(..., drop_intermediate=False)` point by point and threshold by threshold, the strips with `auc`, and the three ways to the area with `roc_auc_score`, on random scores without ties and rounded to one and two decimals; the ranks with SciPy's `rankdata`. It also checks the page's eight orders, a perfect, a flipped and an all-tied ranking, that one class only (no late order, or no on-time one) stops with a clear error (scikit-learn 1.10 returns NaN with a warning instead), that monotone changes and repeated negatives leave the AUC unchanged, and that the bootstrap repeats with its seed. On ours: `64 passed` in about 1.4 seconds.

The module is NumPy only. Use it like this:

```python
from scratch.metrics.classification import top_k
from scratch.metrics.roc import auc_interval, rates, roc_auc_by_ranks, roc_curve

fpr, tpr, thresholds = roc_curve(y_test, p)  # one point per distinct probability
print(roc_auc_by_ranks(y_test, p))  # 0.734282
print(rates(y_test, top_k(p, 930)))  # (FPR, TPR) of Leo's list: (0.0476, 0.1131)
print(auc_interval(y_test, p, draws=1_000, seed=0))  # (0.7178, 0.7509)
```

### What you built

- The ROC-AUC three ways, written by you: the pair count, the rank formula and the walk down the sorted list, in [`gym/096-roc-auc-by-hand/task.py`](../../gym/096-roc-auc-by-hand/task.py)
- The finished module in the library of ideas built by hand: `roc_curve()`, `auc_trapezoid()`, `roc_auc_trapezoid()`, `rank_with_ties()`, `mann_whitney_u()`, `roc_auc_by_ranks()`, `roc_auc_by_pairs()`, `rates()`, `bootstrap_auc()` and `auc_interval()`: [`src/scratch/metrics/roc.py`](../../src/scratch/metrics/roc.py), with tests against scikit-learn and SciPy in [`tests/test_scratch_metrics_roc.py`](../../tests/test_scratch_metrics_roc.py)
- A lab that draws the late-delivery model's ROC curve with the operating points of 'Precision and recall', checks the plain meaning with a million pairs, shows the four blind spots, the bootstrap range and the timings: [`labs/096-roc-auc-by-hand/roc_auc.py`](../../labs/096-roc-auc-by-hand/roc_auc.py), with every number in [`results.md`](../../labs/096-roc-auc-by-hand/results.md)
- An answer for Kenji: "AUC 0.73 means that a random late order gets a higher risk score than a random on-time order 73 times in 100 (95% range 0.72 to 0.75). It judges the ranking only: it does not check the probabilities, does not choose the threshold, can hide a weak top of the list and does not see how rare late orders are."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: **TPR** (true positive rate) = TP ÷ (TP + FN), of the late orders the share called late; **FPR** (false positive rate) = FP ÷ (FP + TN), of the on-time orders the share called late; the **ROC curve** draws (FPR, TPR) for every threshold; **ROC-AUC** is the area under it; a **rank** is the place of a score in the list sorted from the lowest up.

**1.** Two late orders have scores 0.8 and 0.4; three on-time orders have 0.6, 0.3 and 0.1. What is the ROC-AUC?

- A. 0.833
- B. 0.667
- C. 0.5
- D. 0.4

**Your answer:**

**2.** In the pair count, a late order and an on-time order both have the score 0.6. How does the pair count?

- A. As a win, because the late order is not below
- B. As a loss, because the late order is not above
- C. It is left out of the pairs
- D. As one half: a tie is a diagonal step on the curve, whose trapezoid takes half the rectangle

**Your answer:**

**3.** Six orders, 3 late and 3 on time. Sorted from the lowest score up, the late orders have the ranks 2, 4 and 5. What is the ROC-AUC by the rank formula?

- A. 0.333
- B. 0.444
- C. 0.556
- D. 0.667

**Your answer:**

**4.** The late-delivery model's ROC-AUC on the exam is 0.734. Which sentence says what that means?

- A. The model is right about 73.4% of the exam orders
- B. 73.4% of the late orders get a probability above 0.5
- C. The model's probabilities are 73.4% accurate on average
- D. For a randomly picked late order and a randomly picked on-time order, the late one gets the higher probability 73.4% of the time

**Your answer:**

**5.** In the lab, every probability was halved (p ÷ 2). The AUC stayed at 0.734282 while the log loss went from 0.1689 to 0.1474 and the average probability from 0.0896 to 0.0448. Why?

- A. Halving made the model better, and the AUC is too coarse to notice
- B. The AUC is computed on halved probabilities anyway
- C. Halving never swaps two orders, so every pair is won or lost as before; the AUC sees only the order, while the log loss and the average see the values (calibration)
- D. The AUC changed in the seventh decimal

**Your answer:**

**6.** Leo's list (the 930 riskiest orders) has TP 76, FP 854, FN 596, TN 17,077. Where is it on the ROC curve?

- A. At FPR 854 ÷ 17,931 = 0.0476 and TPR 76 ÷ 672 = 0.1131: low on the left part of the curve
- B. At FPR 0.5 and TPR 0.5, on the diagonal
- C. At FPR 0.0817 and TPR 0.1131, its precision and recall
- D. It is not on the curve, because a list of fixed length has no threshold

**Your answer:**

**7.** The flipped scores (−p) gave a ROC-AUC of 0.2657. What does an AUC that far below 0.5 usually tell you about a model?

- A. It is worse than a coin and must be thrown away
- B. Its scores point the wrong way: turned around they give 1 − 0.2657 = 0.7343, so look for a mixed-up label or a sign error
- C. It is well calibrated but has a bad threshold
- D. The positives are too rare for ROC-AUC

**Your answer:**

**8.** The lab counted every on-time exam order ten times. The AUC stayed at 0.7343, but the precision at the threshold 0.1 fell from 0.0747 to 0.0080. Why?

- A. The model was trained again on the bigger data
- B. TPR and FPR are each computed inside one group, so neither moves, and the AUC with them; precision mixes the groups and falls with ten times the false alarms
- C. Repeated orders are removed before the AUC is computed
- D. The AUC is rounded to four decimals and hides the drop

**Your answer:**

**9.** From 40,000 to 80,000 made-up orders, the rank way went from 4.21 ms to 8.84 ms and the pair way from 280.6 ms to 1,257.5 ms. What explains the two factors?

- A. The pair way was slowed by the shared server, the rank way was not
- B. Both are O(n²); the ranks have a smaller constant
- C. The ranks need one sort, O(n log n), about twice the time for twice the orders; the pairs are O(n_pos × n_neg), and with a fixed share of positives that grows like n², about four times
- D. The pair way used more memory, and memory is quadratic

**Your answer:**

**10.** Ranking A (`- - + + + + - - - -`, top first) and ranking B (`+ + - - + - - - - +`) both have ROC-AUC 0.6667. Leo's team can call two customers. What does this show?

- A. A and B are equally useful for any list, as the AUC says
- B. The AUC counts every pair the same, wherever it sits in the list; for a short list, measure the top (precision at k, the left part of the curve or the partial AUC): A has 0 late orders in its top 2, B has 2
- C. One of the two AUCs must be computed wrongly
- D. Ties make the AUC unreliable on short lists

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **TPR and FPR:** the true positive rate (of the positives, the share called positive, which is recall) and the false positive rate (of the negatives, the share called positive).
- **ROC curve:** the points (FPR, TPR) of every threshold. **ROC-AUC:** the area under it, a number from 0 to 1.
- **Rank:** the place of a score in the list sorted from the lowest up; tied scores share their mean place.

### Machine learning engineering

**1. Compute ROC-AUC from a list of scores and labels. What does the number mean?**

*The pair definition with ties, the rank formula and its cost, and the one-sentence meaning.*

**2. How is the ROC curve built, and what is on its two axes?**

*Sort, walk down with running counts, ties; where the operating point of your threshold sits.*

**3. What does ROC-AUC not tell you?**

*Calibration, the threshold, the top of the list, the base rate; what to report next to it.*

**4. Your model has a ROC-AUC of 0.3. What happened?**

*Below 0.5 means reversed scores; the usual bugs.*

**5. How sure is an AUC measured on a test set, and how do you compare two models' AUCs?**

*The bootstrap, the smaller class, the paired comparison on the same examples.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 93 | Compute ROC-AUC from scores (by hand, with ties), and say what it means | Theory parts 2 to 6 and 10, practice step 1, and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 096 | [ROC-AUC by hand](phase-09-measuring-models/096-roc-auc-by-hand.md) | Scratch | 7/10 | 9/10 | 2027-04-14 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 096 · ROC-AUC by hand | ROC-AUC by hand (scratch.metrics.roc: trapezoids, ranks, all pairs) for the first late-delivery model on its exam: 18,603 orders from June to August 2018, 672 late | ROC-AUC 0.734282 (95% bootstrap interval 0.7178 to 0.7509, 1,000 draws); Leo's 930 calls at FPR 0.0476, TPR 0.1131; partial AUC up to FPR 0.05: 0.5218 | random scores 0.4981; scikit-learn's roc_auc_score 0.734282; ranks 1.85 ms against all pairs 18.0 ms on the exam (1,257.5 ms at 80,000 made-up orders) | `uv run python labs/096-roc-auc-by-hand/roc_auc.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 096: ROC-AUC by hand"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Precision and recall', theory part 4: specificity = TN ÷ (TN + FP) = 17,077 ÷ 17,931 = 0.9524, "of the on-time orders, the share left alone". This page uses its mirror image, 1 − specificity = 0.0476, as the false positive rate.
*Why not the others:* A: precision is TP ÷ (TP + FP), 76 ÷ 930. C: recall is TP ÷ (TP + FN), 76 ÷ 672. D: accuracy counts every right answer, (76 + 17,077) ÷ 18,603.

**2. A.** Taught in 'Precision and recall', theory part 3: "a random list always has the base rate as its precision", 672 ÷ 18,603 = 0.0361. A random score is also the coin of this page: its ROC-AUC is about 0.5 (0.4981 measured).
*Why not the others:* B: a coin toss decides nothing here; the share of late orders does. C: 0.05 is the share of orders on the list, which is the recall of a random list, not its precision. D: a random list still holds late orders, about 33.6 of 930.

**3. A.** Taught in 'Precision and recall', theory part 5: "F1 treats a missed late parcel and a needless call as equally bad, and Leo's team can only call one order in twenty (930 of the exam's orders)". On this page both lists are points on one curve; which point to use is the subject of 'The threshold is a business decision'.
*Why not the others:* B: F1 can be computed at any threshold; the best one here is near 0.11. C: the best F1 had precision 8.4%, about the same as Leo's list; it is not the highest precision. D: the parity of the number has nothing to do with it.

**4. C.** Taught in 'Precision and recall', theory part 3: "recall (also called sensitivity or the true positive rate)". The true positive rate is the up axis of the ROC curve.
*Why not the others:* A: positive predictive value is another name of precision. B: specificity is recall of the negative class, TN ÷ (TN + FP). D: accuracy counts every right answer, of both classes.

**5. D.** Taught in 'The first model, end to end', theory part 6: the riskiest 1% held 26 late orders against 6.7 for a random pick, 26 ÷ 6.7 = 3.9 times. The model is strongest at the very top of its list: the steep start of the ROC curve on this page.
*Why not the others:* A: 1.0 would be no better than chance. B: 2.3 is the factor for the top 5%, Leo's list (76 ÷ 33.6). C: 2.8 is not in that table; the factors were 3.9, 2.3, 2.1, 2.4 and 1.7.

**6. A.** Taught in 'Logistic regression by hand', theory part 2: the sigmoid is an S that always rises; σ(−1.6) ≈ 0.168 is below σ(−0.4) ≈ 0.401, as −1.6 is below −0.4. Sorting by the score or by the probability gives the same list, so the ROC-AUC of this page is the same for both (lab part 4: 0.734282 for p and for ln(p ÷ (1 − p)), which is the score).
*Why not the others:* B: squeezing changes the distances between the numbers, never their order. C: the order of negative scores is kept too. D: sorting does not use any threshold.

**7. B.** Taught in 'Logistic regression by hand', theory part 3: for an on-time order the loss is −ln(1 − p) = −ln(0.2) = 1.609, "an order on time that got p = 0.8 costs 1.609". The log loss sees how sure the model was; the ROC-AUC of this page sees only the order of the scores.
*Why not the others:* A: 0.223 = −ln(0.8) takes the probability of late, as if the order had been late. C: 2.303 = −ln(0.1) is a late order given 0.1. D: 6.908 = −ln(0.001) is a late order given 0.001.

**8. C.** Taught in 'Is the difference real?', theory part 4: "sort the 10,000 scores and keep the middle 95%: the 2.5th percentile (the score with 250 of the 10,000 below it) to the 97.5th percentile". This page uses the same interval for the AUC: 0.7178 to 0.7509.
*Why not the others:* A: the extremes give a range of almost 100%, and depend on the luckiest draws. B: one standard deviation each side covers about 68%, and is not a percentile interval. D: the 5th and 95th percentiles bound a 90% interval.

**9. C.** Taught in 'How fast is your code?', theory part 4: k = log(240 ÷ 60) ÷ log(40,000 ÷ 20,000) = log 4 ÷ log 2 = 2: "for twice the size: 2 times, 2.8 times, 4 times, 8 times" mean k = 1, 1.5, 2, 3. On this page, the pair count grew about 4.5 times per doubling (k ≈ 2.2), the rank way about 2 times.
*Why not the others:* A: k = 0.5 would be 1.4 times longer for twice the size. B: k = 1 would be twice as long. D: 4 is how many times longer, not the exponent.

**10. D.** Taught in 'Broadcasting: math without loops', theory part 4: line the shapes up from the right; (672, 1) and (17931,) become (672, 1) and (1, 17931), and each 1 is reused for every position of the other size: (672, 17931). That is the table of all 672 × 17,931 = 12,049,632 pairs that `roc_auc_by_pairs()` builds in chunks on this page.
*Why not the others:* A and B: broadcasting a column with a row gives a table, not a list. C: there is no error, because the column has a size of 1 in the second place.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** There are 2 × 3 = 6 pairs. The late 0.8 beats 0.6, 0.3 and 0.1: 3 wins. The late 0.4 beats 0.3 and 0.1: 2 wins, and loses to 0.6. AUC = 5 ÷ 6 = 0.833. By ranks (lowest first: 0.1 → 1, 0.3 → 2, 0.4 → 3, 0.6 → 4, 0.8 → 5): late rank sum 5 + 3 = 8, U = 8 − 2 × 3 ÷ 2 = 5, the same.
*Why not the others:* B: 4 of 6 forgets one win. C: 0.5 would be a coin. D: 0.4 is the share of late orders among the five.

**2. D.** A tie counts one half. The two orders cross every threshold together, so the curve makes one diagonal step, and the trapezoid under a diagonal step is half of the rectangle around it. In ranks, the two share the mean rank, which gives the late order half a place for the pair.
*Why not the others:* A and B: either choice would move the AUC up or down depending on how ties are broken, which is arbitrary. C: leaving pairs out would change the bottom of the fraction and break the link with the curve.

**3. C.** Rank sum of the late orders: 2 + 4 + 5 = 11. U = 11 − 3 × 4 ÷ 2 = 11 − 6 = 5 pairs won of 3 × 3 = 9. AUC = 5 ÷ 9 = 0.556.
*Why not the others:* A: 3 ÷ 9 counts only the pairs of one late order. B: 4 ÷ 9 is one win short. D: 6 ÷ 9 subtracts 5 instead of 6.

**4. D.** ROC-AUC is the share of (late, on-time) pairs in which the late order gets the higher score, ties counting one half: the chance for a random pair. The lab drew a million random pairs and found 0.7345.
*Why not the others:* A: that is accuracy, 96.39% at the threshold 0.5 on the same exam. B: only 2 late orders are above 0.5. C: AUC does not look at the values of the probabilities at all.

**5. C.** The AUC depends only on which order of each pair scores higher. A monotone change, such as halving, keeps every comparison, so all 8,847,822 won pairs stay won. The log loss and the average probability use the values, which is why they see that the probabilities moved; calibration is measured in 'Is 70% really 70%? Calibration'.
*Why not the others:* A: halving made the probabilities wrong about how likely lateness is, not better at ranking. B: the AUC was computed on the halved numbers, and they gave the same result. D: it was identical to every printed digit, as it must be.

**6. A.** TPR = TP ÷ (TP + FN) = 76 ÷ 672 = 0.1131, FPR = FP ÷ (FP + TN) = 854 ÷ 17,931 = 0.0476: the point L of the curve, low and to the left, because the list is short.
*Why not the others:* B: the diagonal is the line of a coin; the list is above it. C: 0.0817 is the precision, which is not an axis of the ROC curve. D: a top-k list is the threshold "probability 0.1684 or more", one point of the curve.

**7. B.** Turning the scores around turns every won pair into a lost one: AUC(−p) = 1 − AUC(p). An AUC well below 0.5 means the model ranks well but backwards, which almost always comes from a bug: the labels 0 and 1 swapped, a score of "on time" used as a score of "late", or a minus sign.
*Why not the others:* A: a reversed ranking holds the same information as the right one; find the bug instead. C: calibration and the threshold do not change the AUC. D: rarity changes precision, not whether the scores point the right way.

**8. B.** TPR is computed among the late orders only, FPR among the on-time orders only; ten copies of every on-time order change neither share, so the curve and its area stay. Precision = TP ÷ (TP + FP) mixes the two groups: the same 469 catches now come with 58,100 false alarms instead of 5,810.
*Why not the others:* A: nothing was trained again; the same probabilities were reused. C: the copies were counted; that is the point of the test. D: the AUC was exactly the same, not rounded to it.

**9. C.** 8.84 ÷ 4.21 = 2.1 for twice the orders: a sort, O(n log n), which looks almost linear. 1,257.5 ÷ 280.6 = 4.5: with 10% positives, n_pos × n_neg = 0.1n × 0.9n grows like n², four times per doubling (a bit more because of the caches).
*Why not the others:* A: both were timed as medians of 5 runs on the same server, and the factors repeat at every size. B: the rank way only doubles: it is not O(n²). D: the chunks keep the memory small; the work is what grows.

**10. B.** Both rankings win 16 of 24 pairs, but the AUC does not care where in the list a pair sits. A short list lives at the top: precision at 2 is 0 for A and 1 for B. Measure the part you use: precision at k, the TPR at a small FPR, or the partial AUC (0.5218 up to FPR 0.05 on the exam).
*Why not the others:* A: for a list of two, they are opposites. C: both were computed by the same code and checked against scikit-learn. D: these rankings have no ties.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compute ROC-AUC from a list of scores and labels. What does the number mean?

- **Meaning:** ROC-AUC = P(score of a random positive > score of a random negative), ties counting ½. 0.5 = random, 1 = perfect separation, < 0.5 = reversed. Our late-delivery model: **0.7343**, so a random late order outranks a random on-time one 73% of the time.
- **Definition, O(n_pos · n_neg):** count the pairs (the check, and the clearest code):

```python
import numpy as np


def auc_by_pairs(y, s):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    pos, neg = s[y == 1], s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        raise ValueError("needs both classes")
    wins = (pos[:, None] > neg).sum() + 0.5 * (pos[:, None] == neg).sum()
    return wins / (len(pos) * len(neg))
```

- **Ranks, O(n log n):** the **Mann–Whitney U**. Rank all scores ascending (1 = lowest) with **average ranks for ties**; U = Σ ranks of positives − n_pos(n_pos + 1)/2; AUC = U / (n_pos · n_neg). Why: the positives' rank sum minus its minimum counts the negatives each positive beats.

```python
def auc_by_ranks(y, s):
    y, s = np.asarray(y), np.asarray(s, dtype=float)
    order = np.argsort(s, kind="stable")
    s_sorted = s[order]
    starts = np.r_[0, np.flatnonzero(np.diff(s_sorted)) + 1]  # runs of equal scores
    ends = np.r_[starts[1:], len(s)]
    ranks = np.empty(len(s))
    ranks[order] = np.repeat((starts + 1 + ends) / 2, ends - starts)  # average ranks
    n_pos = int(y.sum())
    n_neg = len(y) - n_pos
    return (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
```

- **Or the curve:** sort descending, cumulative TP and FP, one point per distinct score, trapezoids. All three gave 0.734282 on 18,603 orders, equal to `sklearn.metrics.roc_auc_score`.
- **Edge cases:** one class only → undefined (scikit-learn 1.10 returns NaN with a warning; raise instead); pass **scores**, not thresholded labels; ties must count ½.
- **Speed:** ranks 1.85 ms on the exam; pairs 18 ms with NumPy, 0.36 s in pure Python; at 80,000 orders 8.8 ms against 1.26 s.

#### 2. How is the ROC curve built, and what is on its two axes?

- **Axes:** x = **FPR** = FP / (FP + TN) = 1 − specificity; y = **TPR** = TP / (TP + FN) = recall. Each threshold is one point; (0, 0) = nothing flagged, (1, 1) = everything flagged; the diagonal is a random scorer, the top-left corner perfect.
- **Construction:** sort by score descending; walk down with cumulative counts (positive = step up by 1/n_pos, negative = step right by 1/n_neg); **group ties** into one point (a diagonal segment). One sort, O(n log n). scikit-learn's `roc_curve` labels each point with the lowest included score (score ≥ threshold), starts at threshold = ∞ and by default drops collinear points (`drop_intermediate=True`).
- **Operating points:** our model's threshold 0.5 sits at (0.0001, 0.0030), the top-930 list at (0.0476, 0.1131), the F1-best threshold at (0.2370, 0.5818). The model fixes the curve; the threshold only chooses the point, by cost and capacity.
- **Comparing models:** one curve dominating everywhere is better at every threshold; crossing curves mean the choice depends on the operating region.

#### 3. What does ROC-AUC not tell you?

- **Calibration:** AUC is invariant to any **monotone transform** of the scores; halving every probability left it at 0.734282 while the log loss moved from 0.1689 to 0.1474 (p¹⁰: 0.7854). Check calibration separately (reliability diagram, Brier score, log loss).
- **The threshold:** it averages over all thresholds; you still choose the **operating point** from costs and capacity.
- **The top of the list:** every pair counts the same, so two rankings with AUC 0.667 can have 0 or 2 positives in the top 2. For short lists use **precision@k**, TPR at a fixed low FPR, or **partial AUC** (`max_fpr`; 0.5218 up to FPR 0.05 on our exam).
- **The base rate:** TPR and FPR are conditional on the class, so AUC ignores prevalence: ten times the negatives left it at 0.7343 while precision at a threshold fell from 0.0747 to 0.0080. On rare positives a high ROC-AUC can coexist with useless precision; report a **precision-recall curve** or average precision as well ('ROC or precision-recall?').
- **Also:** uncertainty (report an interval), and the cost of errors (AUC has none).

#### 4. Your model has a ROC-AUC of 0.3. What happened?

- **Reversed scores:** AUC(−s) = 1 − AUC(s), so 0.3 is a 0.7 ranker pointing backwards (our flipped scores: 0.2657 = 1 − 0.7343).
- **Usual causes:** labels swapped (positive class encoded as 0), using `predict_proba[:, 0]` instead of `[:, 1]`, a score where lower means riskier (a distance, a "time until"), a sign error in a hand-written model, or a join that misaligned labels and predictions.
- **What to do:** find and fix the bug rather than flipping silently; then check that the AUC on training data is above 0.5 too. If it stays near 0.5 instead, the features carry no signal (or there is a leak in the other direction).

#### 5. How sure is an AUC measured on a test set, and how do you compare two models' AUCs?

- **Bootstrap:** resample the test examples with replacement (keeping label and score together), recompute the AUC, take the 2.5th and 97.5th percentiles. Ours: 1,000 draws, **0.7178 to 0.7509**, standard deviation 0.0087, 2 s with the rank method.
- **What drives it:** mostly the smaller class (672 positives here, not 18,603 rows). Hanley and McNeil (1982) and DeLong's method give formulas for the standard error.
- **Two models:** compare on the **same** test examples with a **paired** bootstrap (same resampled indices for both, interval of the difference) or DeLong's test; a gap smaller than about two standard errors (here ±0.017) is not evidence.
- **And check the split:** an AUC from a random split of time-ordered data can be optimistic ('An honest exam: validation'), and a too-good AUC is the first sign of leakage.

### Answers: practice

The three gaps of `gym/096-roc-auc-by-hand/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `auc_by_pairs()`, replace `won = 0.0` with:

```python
won = np.sum(late[:, None] > on_time) + 0.5 * np.sum(late[:, None] == on_time)
```

`late[:, None]` is the column of late scores, shape (n_pos, 1); compared with the row `on_time`, shape (n_neg,), broadcasting gives a table of n_pos × n_neg True/False values, one per pair. `np.sum()` counts the Trues: the wins, then the ties, counted one half. With two loops instead:

```python
won = 0.0
for a in late:
    for b in on_time:
        won += 1.0 if a > b else 0.5 if a == b else 0.0
```

For the eight orders: 12.5 of 15 pairs, 0.8333.

**Gap 2**, in `auc_by_ranks()`, replace `u = 0.0` with:

```python
ranks = rank_with_ties(scores)  # 1 for the lowest score; ties share the mean rank
rank_sum = ranks[y == 1].sum()  # the ranks of the late orders, added up
u = rank_sum - n_pos * (n_pos + 1) / 2  # pairs won: the rank sum above its lowest value
```

For the eight orders: 8 + 6 + 4.5 = 18.5, U = 18.5 − 6 = 12.5, AUC = 12.5 ÷ 15 = 0.8333.

**Gap 3**, in `roc_points()`, replace the two lines `tp = np.zeros(len(y))` and `fp = np.zeros(len(y))` with:

```python
y_sorted = y[order]  # the labels in the same order as the scores
tp = np.cumsum(y_sorted)  # late orders passed so far
fp = np.cumsum(1 - y_sorted)  # on-time orders passed so far
```

`1 - y_sorted` turns each on-time order into a 1 and each late one into a 0, so its running total counts the on-time orders passed. The given lines then keep the last position of each run of equal scores and divide by the totals: for the eight orders, FPR 0, 0, 0.2, 0.2, 0.4, 0.6, 0.8, 1 and TPR 0, 0.333, 0.333, 0.667, 1, 1, 1, 1.

---

<!-- nav:start -->
**Previous:** [095 · The threshold is a business decision](095-the-threshold-is-a-business-decision.md) · **Next:** [097 · ROC or precision-recall?](097-roc-or-precision-recall.md) · [Phase 09: Is the model any good?](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *You ask a question in plain English and get back a table.* (Text-to-SQL, version one, in 12 iterations)
<!-- nav:end -->
