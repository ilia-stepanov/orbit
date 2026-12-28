# 141 · A decision tree: the best question

`ML` · `Scratch` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** write the heart of every decision tree: the part that tries every possible yes/no question about a group of orders and picks the one that separates late orders from on-time orders most cleanly. Measure "clean" two ways (Gini impurity and entropy), score each question by how much cleaner it makes the two sides (information gain), and find all thresholds of a column in one sort with running counts instead of counting again for each one. Run it on the shop's 77,867 training orders: the best first question is "is the distance at most 263.6 km?", the same as scikit-learn's to the last digit; see what it does with the 398 orders without a distance, whether Gini and entropy agree, what trying every threshold costs, and why one good question on the past can turn around on the summer exam.

**You will learn:** what a decision tree, a split, a node and a leaf are; Gini impurity, the chance that two orders drawn at random from a group disagree, read out loud and worked by hand; entropy in bits, the number of yes/no questions a group still needs; information gain, the impurity before a question minus the weighted impurity after it, worked on eight made-up orders; why only the midpoints between neighboring distinct values are worth trying; the sort-once walk with running counts (the walk of 'ROC-AUC by hand' again), O(n log n) instead of O(n²), measured; what scikit-learn 1.10 does with missing values (tries them on both sides, and also asks "is the value present?"), and the other choices; when Gini and entropy disagree, on a made-up example and on samples of the shop; why scikit-learn's thresholds differ from ours in the seventh digit (32-bit numbers); why trees need no scaling; and the answer to "how does a decision tree choose where to split?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day, 0 = on time) and three inputs: `distance_km` (seller to customer), `weight_kg` (the parcel) and `promised_days` (the promise shown at checkout). The **training orders** are the 77,867 bought before 1 June 2018, 5,862 of them late (7.53%); the **exam** is the 18,603 orders of June to August 2018 ('The first model, end to end').
- **Missing value, NaN:** a cell with no value; pandas and NumPy write it NaN ("not a number"). 476 orders have no distance and 16 no weight ('Look before you model').
- **Running total, cumsum:** the sum of everything so far; `np.cumsum([1, 0, 1])` gives `[1, 1, 2]` ('Drill: running totals'). 'ROC-AUC by hand' walked down a sorted list with two of them.
- **Big O:** how the work grows with the size n of the input; sorting costs O(n log n), going through all n items for each of n items O(n²) ('How fast is your code?').
- **One-hot:** a row of 0s with a 1 in the place of its class: with two classes (on time, late), a late order is `[0, 1]` ('Many classes: softmax').
- **log₂ (logarithm base 2):** how many times you must halve a number to reach 1: log₂ 8 = 3, log₂ 2 = 1, log₂ 1 = 0. For numbers below 1 it is negative: log₂ 0.25 = −2.
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests (small functions that check that code gives the right answers); scikit-learn is the well-known library of ready-made models, here the reference our code must agree with.

> **From Kenji, head of the machine learning platform:** Our next model will be built from decision trees, and in the release review I must be able to say how a tree picks its questions, not only that it does. Show me the first question it would ask about our orders, how much cleaner it makes the two groups, and whether the answer changes when somebody switches the setting that measures "clean". And tell me what it does with the orders whose distance we do not know, because the service sees those every day.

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

All 10 questions come back to what earlier iterations taught. Two come from 'ROC-AUC by hand', whose walk down a sorted list with running counts this page reuses; one each from 'Drill: binary search without mistakes' (counting the values below a cut in a sorted list), 'How fast is your code?' (growth rates) and 'Many classes: softmax' (the one-hot row the running counts add up); one from 'Look before you model' (the distance signal this page turns into a question); and four that keep the honest habits of the course in view: 'Leakage: when the answer hides in the data', 'Overfitting, bias and variance', 'One feature, two codes: training-serving skew' and 'An honest exam: validation'. Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 141` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the true answer of an order (1 = late, 0 = on time); a **threshold** is a cut point on a number; the **exam** is the 18,603 orders of June to August 2018 that no model of the course learns from.

**1.** *(review: 'ROC-AUC by hand')* Two exam orders have the same probability of late, 0.6. Why does the ROC curve (the points of every threshold) have no point between them?

- A. No threshold can put one of them above the line and the other below it: they cross every threshold together, so the curve makes one diagonal step
- B. Orders with equal scores are removed as duplicates before the curve is drawn
- C. scikit-learn drops them because of `drop_intermediate=True`, and our code copies it
- D. A tie counts as a win for the late order, so only one point is needed

**Your answer:**

**2.** *(review: 'ROC-AUC by hand')* Sorted from the highest score down, the labels are `y_sorted = [1, 0, 1, 0, 0]`. What does `np.cumsum(y_sorted)` give, and what does it count?

- A. `[1, 0, 1, 0, 0]`: the labels again, because a running total of 0s and 1s changes nothing
- B. `[3, 2, 2, 1, 1]`: the late orders still below each position
- C. `[1, 1, 2, 2, 2]`: after each position, how many late orders have been passed (the TP of each threshold)
- D. `[0, 1, 1, 2, 3]`: the on-time orders passed

**Your answer:**

**3.** *(review: 'Drill: binary search without mistakes')* `values = [80, 150, 230, 400, 520]` is sorted from the smallest up, and `bisect.bisect_right(values, 315)` returns 3. What does the 3 mean?

- A. Three values are at most 315: 3 is the first position whose value is bigger than 315, so the values before it, positions 0 to 2, are the ones at or below it
- B. 315 is stored at position 3
- C. Three values are bigger than 315
- D. Nothing: `bisect_right` needs the value to be in the list, so the answer is meaningless

**Your answer:**

**4.** *(review: 'How fast is your code?')* A function scores every threshold of a column by going through all n rows again for each threshold, and the column has a different value in almost every row. How does its time grow with n?

- A. O(n²): about n thresholds times n rows; twice the rows, about four times the time
- B. O(n log n), the cost of a sort
- C. O(n): one pass over the rows
- D. O(1): the number of thresholds does not depend on the rows

**Your answer:**

**5.** *(review: 'Many classes: softmax')* Products belong to one of four classes, numbered 1 to 4. What is the one-hot vector of a product of class 3?

- A. (0, 0, 3, 0)
- B. (3)
- C. (1, 1, 1, 0)
- D. (0, 0, 1, 0)

**Your answer:**

**6.** *(review: 'Look before you model')* On the training orders, the distance was cut into four groups of equal size (quartiles). The late share was 4.08% in the nearest quarter (up to 209 km) and 10.30% in the farthest (over 806 km). What did this show?

- A. That every order farther than 806 km is late
- B. That far parcels were late about two and a half times as often as near ones: a signal worth using as an input, measured on the training orders only
- C. That the distance should be dropped, because only the middle quarters matter
- D. That a quarter of the late orders travel more than 806 km

**Your answer:**

**7.** *(review: 'Leakage: when the answer hides in the data')* A column `review_score` comes from the customer reviews; the review is written after the purchase for 99.99% of the orders (10.48 days later at the median). A model that uses it scores very well. What is wrong?

- A. Nothing: a column that predicts well should be kept
- B. Review scores are numbers from 1 to 5, and models need numbers from 0 to 1
- C. The review does not exist yet at the moment of the prediction (the purchase), so the model learns from the future: target leakage, and its score lies
- D. Only that it should be scaled first

**Your answer:**

**8.** *(review: 'Overfitting, bias and variance')* Which change gives a model more **capacity** (more different shapes it can take)?

- A. A larger price on the weights
- B. Deeper trees, or fewer neighbors in nearest neighbors (k = 1 instead of k = 1,000)
- C. Fewer inputs
- D. More training rows

**Your answer:**

**9.** *(review: 'One feature, two codes: training-serving skew')* A bug turned the distances into miles. On the summer exam the AUC rose from 0.7342 to 0.7740, and Leo's list caught 149 late orders instead of 76. What did the validation months (March to May, a model trained before March) show?

- A. The same rise, so miles are the better unit
- B. No change at all, so the unit does not matter
- C. That the exam had been computed on the wrong orders
- D. That the miles model was worse there (AUC 0.6604 to 0.6284): the summer exam is a special period, and the "improvement" was luck

**Your answer:**

**10.** *(review: 'An honest exam: validation')* Twenty "models" that give every order a fixed random score reached exam AUCs from 0.4811 to 0.5221. The best one scored 0.4987 on the validation months. What does this show?

- A. That random scores can learn the exam
- B. That the exam is too small to measure anything
- C. That the best of many versions compared on one set carries luck: choose on validation, and look at the exam once for an honest number
- D. That AUC is a bad measure for random scores

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A tree of questions, two ways to measure how mixed a group is, the gain of a question, which thresholds to try, the fast way to try them all, the shop, missing values, Gini against entropy, and what one question can and cannot do. Every new word is explained the first time it appears. Every number about the shop comes from [`best_question.py`](../../labs/141-a-decision-tree-the-best-question/best_question.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/141-a-decision-tree-the-best-question/results.md).

### 1. A tree is a chain of yes/no questions

A **decision tree** predicts by asking questions, one after another, like the game where you guess a person by asking "do they wear glasses?", "is the hair dark?". For an order it could be:

```
is the distance at most 263.6 km?
├── yes: is the promise at most 34.5 days? ...
└── no:  is the weight at most 10.5 kg? ...
```

Each question is a **split**: it looks at one input (one column) and one **threshold** (a cut point), and sends every order to the left (the answer is yes: value ≤ threshold) or to the right (no). The place where a question is asked is a **node**; the first one, which sees all the orders, is the **root**. A node with no question below it is a **leaf**: it holds the orders that ended there, and the tree predicts from them. A leaf with 925 late orders among 21,787 predicts a chance of late of 925 ÷ 21,787 = 4.25%, and a yes/no answer by the larger class. A tree with a single question and two leaves is called a **stump**.

How does the computer find the questions? It looks at one group of orders, tries **every** question it could ask (every column, every threshold), keeps the one that separates late from on-time orders best, and then does the same again inside each side. This page writes the first part: **the best question for one group**. 'Grow the tree, then stop it' applies it again and again to grow a whole tree, and decides when to stop.

To say "best", we need a number for how **mixed** a group is.

### 2. How mixed is a group? Gini impurity

**Impurity** is a number for how mixed a group is: 0 when every order in it has the same label, larger the more the classes are mixed. A **pure** group has impurity 0.

The first measure is the **Gini impurity** (named after the Italian statistician Corrado Gini; it is not the Gini coefficient of 'ROC-AUC by hand', which measures a ranking). For a group whose share of class k is p_k:

> Gini = 1 − Σ p_k²

Read it as "Gini is one minus the sum, over the classes, of each class's share squared". Σ means "add up". With two classes, Gini = 1 − (p_on-time² + p_late²).

**Worked example.** A group of 4 orders, 3 on time and 1 late: shares 0.75 and 0.25. Gini = 1 − (0.75² + 0.25²) = 1 − (0.5625 + 0.0625) = **0.375**.

| Group (on time, late) | Shares | Gini |
|---|---|---|
| (4, 0) | 1 and 0 | 1 − 1 = 0, pure |
| (3, 1) | 0.75 and 0.25 | 0.375 |
| (2, 2) | 0.5 and 0.5 | 1 − 0.5 = **0.5**, the most mixed two classes can be |
| (5, 3) | 0.625 and 0.375 | 1 − (0.3906 + 0.1406) = 0.4688 |
| the training orders (72,005, 5,862) | 0.9247 and 0.0753 | **0.139230** |

**What it means.** Draw two orders from the group at random, putting the first back before drawing the second. Gini is the chance that the two have **different** labels. Σ p_k² is the chance they have the same one (both on time, or both late). For (3, 1): both on time 0.75 × 0.75, both late 0.25 × 0.25, together 0.625; different 0.375. The training orders are mostly on time, so two random ones disagree only 13.9% of the time: a fairly "clean" group already, because late orders are rare.

With k classes the largest Gini is 1 − 1 ÷ k (0.5 for two, 0.75 for four).

### 3. The second measure: entropy

**Entropy** comes from information theory (Claude Shannon, 1948). It measures how many yes/no questions you would need, on average, to learn the label of an order drawn from the group:

> entropy = − Σ p_k log₂ p_k

Read it as "entropy is minus the sum, over the classes, of each share times the logarithm base 2 of that share". The unit is the **bit**, one yes/no answer. A class with share 0 adds 0 (p log₂ p goes to 0 as p goes to 0), so it is skipped.

**Worked example.** (3, 1): − (0.75 × log₂ 0.75 + 0.25 × log₂ 0.25) = − (0.75 × (−0.415) + 0.25 × (−2)) = 0.311 + 0.5 = **0.8113** bits.

| Group (on time, late) | Entropy |
|---|---|
| (4, 0) | 0 bits: you know the label without asking |
| (3, 1) | 0.8113 |
| (2, 2) | **1** bit: one fair coin, one question |
| (5, 3) | 0.9544 |
| the training orders | **0.385334** |

An everyday picture: a bag of marbles. If every marble is red, you need no question (0 bits). Half red and half blue, one question "is it red?" (1 bit). Mostly red, you can usually guess right, and on average you need less than one question.

Entropy is also the log loss of 'Losses: how a model is punished', in bits instead of the natural logarithm: if a leaf predicts its own shares as probabilities, its average log loss is its entropy. That is why scikit-learn accepts `criterion="log_loss"` as a second name for `"entropy"`.

Gini and entropy rise and fall together: both are 0 for a pure group and largest for an even mix. Entropy curves a little more near the ends, and the next parts show when that matters.

### 4. The gain of a question

A question splits a group of n orders into a left side of n_L orders and a right side of n_R. Its **information gain** is how much it lowers the impurity:

> gain = I(parent) − (n_L ÷ n) × I(left) − (n_R ÷ n) × I(right)

Read it as "the gain is the impurity of the whole group, minus the impurity of the left side weighted by its share of the orders, minus the impurity of the right side weighted by its share". I is Gini or entropy (the name "information gain" belongs to entropy; with Gini it is often called the Gini gain; scikit-learn calls both the **impurity decrease**). The weights matter: a tiny pure side is worth little, because few orders gained from it.

**Eight made-up orders**, sorted by distance, 3 late:

| Order | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| distance (km) | 80 | 150 | 230 | 400 | 520 | 700 | 1100 | 1900 |
| late | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 0 |

All eight: 5 on time, 3 late, Gini 0.4688, entropy 0.9544. Every question, scored (lab part 0):

| Question | Left (on time, late) | Right | Gini left | Gini right | Gini gain | Entropy gain |
|---|---|---|---|---|---|---|
| distance ≤ 115 | (1, 0) | (4, 3) | 0 | 0.4898 | 0.04018 | 0.09236 |
| ≤ 190 | (2, 0) | (3, 3) | 0 | 0.5 | 0.09375 | 0.20443 |
| **≤ 315** | **(3, 0)** | **(2, 3)** | 0 | 0.48 | **0.16875** | **0.34759** |
| ≤ 460 | (3, 1) | (2, 2) | 0.375 | 0.5 | 0.03125 | 0.04879 |
| ≤ 610 | (4, 1) | (1, 2) | 0.32 | 0.4444 | 0.10208 | 0.15887 |
| ≤ 900 | (4, 2) | (1, 1) | 0.4444 | 0.5 | 0.01042 | 0.01571 |
| ≤ 1500 | (4, 3) | (1, 0) | 0.4898 | 0 | 0.04018 | 0.09236 |

The winning row, worked: left (3, 0) is pure, Gini 0; right (2, 3) has Gini 1 − (0.4² + 0.6²) = 0.48. Weighted: 3/8 × 0 + 5/8 × 0.48 = 0.3. Gain = 0.46875 − 0.3 = **0.16875**. Both measures pick "is the distance at most 315 km?": the three nearest orders are all on time, and the rest is a mix. Our `best_split()` and scikit-learn's `DecisionTreeClassifier(max_depth=1)` both answer `distance <= 315`.

The tree takes the question with the **largest** gain. It is a **greedy** choice: the best question now, without looking ahead at the questions that could follow. That keeps growing fast, and it is the method of CART (*Classification and Regression Trees*, the book of Breiman, Friedman, Olshen and Stone, 1984), which scikit-learn follows (binary means that every question has two answers): "CART constructs binary trees using the feature and threshold that yield the largest information gain at each node."

### 5. Which thresholds to try

A column with the values 80, 150, 230, ... has infinitely many possible thresholds, but on the training rows only a few different splits. Any threshold between 230 and 400 sends the same orders left (A, B, C) and the same right. So it is enough to try **one threshold between each two neighboring different values**, after sorting:

- n different values give n − 1 questions: the eight orders have 7. The training orders have **73,212** different distances, so 73,211 questions; 2,584 different weights; and only 95 different promises (whole days), so 94.
- Equal values must go the same way: no threshold can separate two orders of 34 days. That is the tie rule of the ROC curve in 'ROC-AUC by hand', where equal scores crossed every threshold together.
- Which value between 230 and 400? scikit-learn takes the **midpoint**, (230 + 400) ÷ 2 = 315, and so does our code. On the training rows any value in between gives the same gain; for a new order at 300 km the midpoint is the fairest guess, halfway between what was seen on each side.

One more property follows: **only the order of the values matters**, not their size. Squaring every distance, or writing it in miles, changes the threshold numbers but not which training orders fall on each side, so the tree asks the same questions. That is why trees need no scaling, unlike the logistic regression of 'Logistic regression by hand', whose pipeline puts the inputs on one scale first.

### 6. The fast way: sort once, then count as you walk

The obvious way to score every threshold: for each threshold, go through all n rows, count the classes on each side, compute the gain. With a different value in almost every row, that is n thresholds times n rows: **O(n²)**.

The fast way is the walk of 'ROC-AUC by hand'. **Sort the rows by the column once.** Then cutting after the i-th sorted row puts exactly the first i rows on the left. Keep **running counts** of each class as you walk down: the class counts on the left of every cut are a running total, and the right side is the total minus the left. No row is counted twice.

In NumPy it is a few lines: write every label as a one-hot row (on time `[1, 0]`, late `[0, 1]`), sort the rows by the column, and `np.cumsum(onehot, axis=0)` gives, at row i, the counts (on time, late) of the first i rows. For the eight orders the running counts are (1, 0), (2, 0), (3, 0), (3, 1), (4, 1), (4, 2), (4, 3), (5, 3): the "Left" column of the table above, and (5, 3) minus each of them is the "Right" column. Then the gain of all cuts at once, with arrays instead of a loop.

The cost: one sort, O(n log n), plus one pass, O(n), for each column; for p columns, O(p × n log n). Measured on the distance column, one thread, median of 3 runs (lab part 4; the slow way counts both sides again for every threshold):

| Rows | Thresholds | Slow way | Sort once + running counts |
|---|---|---|---|
| 1,000 | 996 | 224 ms | 0.55 ms |
| 2,000 | 1,995 | 615 ms | 0.84 ms |
| 4,000 | 3,984 | 1,948 ms | 1.41 ms |
| 8,000 | 7,942 | 5,243 ms | 2.38 ms |
| 77,469 (every distance) | 73,211 | 550 s, more than 9 minutes (one run, `--full-slow`) | 24.3 ms |

Twice the rows: the slow way takes about three times as long (k = log 2.7 ÷ log 2 ≈ 1.5 at these sizes, where a fixed cost of each pass hides part of the square), the fast way less than twice. From 8,000 to 77,469 rows, 9.7 times the rows, the slow way took 105 times as long (5.2 s to 550 s): k = log 105 ÷ log 9.7 ≈ 2.0, the square in full. The fast way took 10 times as long (2.38 ms to 24.3 ms), k ≈ 1.0: the n log n of a sort looks almost linear. On the promised days, with only 94 thresholds, the slow way needs 345 ms for all 77,867 rows against 6.3 ms: its cost is rows times thresholds, so a column with few different values is cheap even the slow way. Both ways always gave the same threshold and gain.

scikit-learn does the same sort-and-walk in compiled code (Cython: Python-like code turned into fast machine instructions). For all three columns of the 77,867 orders, its `fit` took 22.6 ms against 44.3 ms for our NumPy version. The XGBoost paper of this phase describes it the same way: the exact greedy algorithm "enumerates over all the possible splits on all the features", sorting the data by each feature first. Faster libraries replace the sort by a histogram of about 255 bins, the subject of 'XGBoost, LightGBM and CatBoost'.

### 7. On the shop: the best first question

The 77,867 training orders (lab part 1), every column, both measures:

| Column | Best threshold | Orders left / right | Late left / right | Gini gain | Entropy gain |
|---|---|---|---|---|---|
| **distance_km** | **263.634** | 21,787 / 56,080 | **4.25% / 8.80%** | **0.000837** | **0.004822** |
| promised_days | 34.5 | 69,671 / 8,196 | 7.89% / 4.47% | 0.000221 | 0.001304 |
| weight_kg | 10.4625 | 73,725 / 4,142 | 7.40% / 9.87% | 0.000062 | 0.000295 |

**The best first question is "is the distance at most 263.6 km?"**, by Gini and by entropy. scikit-learn's `DecisionTreeClassifier(max_depth=1)` chooses the same column and threshold, with the same impurity decrease to every printed digit, for both measures. It fits what 'Look before you model' saw: far parcels are late more often.

**How much cleaner?** The near side has 4.25% late orders, the far side 8.80%: twice as many. The weighted Gini of the two sides is 0.138392 against 0.139230 before: **0.60% lower** (entropy: 1.25% lower). That looks tiny, and it is normal for the first question on rare late orders: both sides are still mostly on time, so both stay "clean" in the Gini sense, and no single question comes close to separating a 7.5% class. Compare gains with each other (distance beats promises by almost four times), not with the impurity of the root. The next questions, inside each side, carry on the work.

**A detail in the seventh digit.** Our threshold is 263.6342046; scikit-learn's is 263.634201. The page of scikit-learn says why: "All decision trees use `np.float32` arrays internally". A 32-bit number (float32) keeps about 7 digits, so scikit-learn's two neighboring distances are rounded before it takes their midpoint. Our code keeps 64-bit numbers (float64, about 16 digits). The question sends the same orders left. The tests round their inputs to float32 first, and then the thresholds agree exactly.

### 8. Missing values

398 of the training orders have no distance (37 late, 9.30%). A question "distance ≤ 263.6?" has no answer for them. There are four common choices:

| Choice | What it does | On the shop (lab part 2) |
|---|---|---|
| leave those rows out | find the question on the 77,469 orders with a distance | the same question, gain 0.000839; but a new order without a distance still needs a side |
| fill a number first | the median of 'The first model, end to end', 443.97 km | 443.97 > 263.6, so they all go right: the same as the next row |
| **send them to the better side** | try them left and right for every threshold, keep the side with more gain | right: gain 0.00083724 against 0.00081187 on the left |
| a question of their own | "is the distance known?": present left, missing right | gain 0.00000321: nearly worthless here |

**What scikit-learn 1.10 does** (its documentation, *Missing Values Support*, and the code of its splitter): "For each potential threshold on the non-missing data, the splitter will evaluate the split with all the missing values going to the left node or the right node." It also tries the split where "all the missing values go to one child and non-missing values go to the other" (our fourth row, written with the threshold +∞). The side it picks is stored in the tree (`missing_go_to_left`). If a column had **no** missing value during training, a missing value met later goes to the side that had more training orders. This works for `DecisionTreeClassifier` and `DecisionTreeRegressor` (not for sparse inputs).

Our `best_split()` follows exactly this rule, and the tests check it against scikit-learn on tables with holes. On the shop, the 398 orders go right, with the far parcels, which fits their late share of 9.30%. XGBoost's paper does the same under the name **sparsity-aware split finding**: "the optimal default directions are learnt from the data". A filled median would have hidden the choice: it happens to land on the right side here, but at another threshold it could land on the wrong one.

### 9. Gini or entropy?

On the whole training set both pick the same question. They do not always agree. Eight made-up orders, sorted by one input, with the labels 0 0 0 0 1 0 0 1 (lab part 0):

| Question | Left | Right | Gini gain | Entropy gain |
|---|---|---|---|---|
| ≤ 4.5 | (4, 0) | (2, 2) | 0.1250 | **0.3113** |
| ≤ 7.5 | (6, 1) | (0, 1) | **0.1607** | 0.2936 |

Gini prefers to cut off the single late order at the end (7 against 1); entropy prefers the even cut with a pure half (4 against 4). Entropy's logarithm punishes a group like (6, 1) harder than Gini's square does, so it pays more for the pure group of four.

How often does it happen on the shop? The lab drew **1,000 random samples of 1,000 training orders** (seed 141) and asked both: the same question in only **460** samples; another column in 127, the same column with another threshold in 413. When they differed, entropy's question had a median of 17.4% less Gini gain than Gini's best. With **200 samples of 10,000 orders** (same seed): the same question in 96, another column in only 1, the same column with another threshold in 103, and a median of 6.8% less Gini gain when they differed. Bigger samples make them agree on the column, and they still often cut the distance at a slightly different place. Why so often? On a small sample of rare late orders, many questions have almost the same gain, and the two measures break those near-ties differently. When the best question clearly wins, both find it, as on all 77,867 orders.

In practice the choice rarely changes how good a tree is; it changes which of several almost equal questions it asks. Gini needs no logarithm, so it is a little cheaper: on the 77,867 orders our best split took 44.3 ms with Gini and 48.9 ms with entropy, scikit-learn's fit 22.6 ms and 28.1 ms (medians of 5 runs). scikit-learn's default is `criterion="gini"`. The instability itself is the real lesson: change a few rows and the question can change, the starting point of 'A forest of random trees'.

### 10. One question on new orders, and on numbers to predict

A question learned on the past must hold on the future. The lab looked at the distance question on the exam orders, only to look (nothing was chosen with it):

| Orders | Near (≤ 263.6 km) late | Far late |
|---|---|---|
| training (before June 2018) | 4.25% | 8.80% |
| the exam (June to August 2018) | **5.92%** | **2.47%** |

On the summer exam the question **turns around**: near parcels were late more often. Month by month, near and far: May 2018 4.72% and 7.46%, June 0.87% and 1.30%, July 4.09% and 3.07%, August **11.66%** and 3.05%. Something in August 2018 delayed the near orders. This is the special summer exam of 'One feature, two codes: training-serving skew' again. The honest check of 'Track every experiment' says the question is not a fluke of the training months: learned on the orders before March 2018 (distance ≤ 259.9 km), it holds on March to May, 4.72% late on the near side against 12.52% on the far side. One question is not a model; whether a whole tree does better than the course's logistic regression is decided in 'A stronger model takes over', on validation first and the exam once.

**Numbers instead of classes.** A tree can also predict a number, such as the days a delivery takes: a **regression tree**. Its impurity is the **variance**, the average squared distance of the values from their mean (for 2, 4 and 9 days: mean 5, variance (9 + 1 + 16) ÷ 3 = 8.67), and a leaf predicts the mean. The same walk works with running sums of y and y² instead of class counts. Our module has it (`criterion="squared_error"`, checked against `DecisionTreeRegressor`); 'Grow the tree, then stop it' uses it.

### Key terms

| Term | Meaning |
|---|---|
| **Decision tree** | A model that predicts by a chain of yes/no questions on the inputs; each order follows the answers down to a leaf |
| **Split** | One question "is this column ≤ this threshold?": yes goes left, no goes right |
| **Node, root** | A place in the tree where a question is asked; the root is the first node, which sees all the rows |
| **Leaf** | A node without a question; it predicts from the rows that ended there (the share of late orders, or the mean of a number) |
| **Stump** | A tree with one question and two leaves; scikit-learn's `max_depth=1` |
| **Impurity** | How mixed the labels of a group are: 0 for a pure group (one class), largest for an even mix |
| **Gini impurity** | 1 − Σ p_k²: the chance that two rows drawn at random (with replacement) have different labels; (3, 1) gives 0.375, at most 0.5 for two classes |
| **Entropy** | − Σ p_k log₂ p_k, in bits: the average number of yes/no questions needed to tell the label; (3, 1) gives 0.8113, at most 1 bit for two classes |
| **Information gain** | Impurity of the parent − the impurities of the two sides weighted by their shares of the rows; scikit-learn's impurity decrease (0.000837 for the shop's best question by Gini) |
| **Greedy split** | Taking the question with the largest gain now, without looking at the questions that could follow; the method of CART |
| **Candidate thresholds** | The midpoints between neighboring different values of a sorted column: n different values give n − 1 questions |
| **Sort and sweep** | Sort the rows by the column once, keep running counts of each class, and score every threshold in one pass: O(n log n) instead of O(n²) |
| **Missing value routing** | Where rows without a value go: scikit-learn tries them on both sides for every threshold, and also "present or missing", and stores the better side (`missing_go_to_left`) |
| **Variance (impurity)** | The average squared distance of values from their mean; the impurity of a regression tree (`criterion="squared_error"`) |
| **Regression tree** | A tree that predicts a number: each leaf predicts the mean of its rows |

### Common mistakes

- Comparing the gain with the impurity of the root and calling 0.60% useless. With 7.5% late orders, no single question can clean much; compare the gains of the candidate questions with each other.
- Trying thresholds at the data values instead of between them, or splitting equal values: two orders of 34 days must go the same way.
- Recounting both sides for every threshold. It is O(n²): 5.2 s for 8,000 distances against 2.38 ms for the sort and running counts, and more than 9 minutes for all 77,469.
- Forgetting the weights in the gain: a pure side of one order is worth almost nothing; the weighted average of the two sides is what counts.
- Filling missing values with a number before the tree and believing the tree "handles" them: the fill decides their side, not the gain. Let the split try both sides, or say why you chose.
- Expecting scikit-learn's thresholds to equal yours to the last digit: it works with float32 inputs (263.634201 against 263.6342046).
- Treating Gini against entropy as a big decision. On the whole training set they chose the same question; they differ mostly where several questions are nearly equal.
- Trusting the first question to hold in every month: on the summer exam the near orders were late more often.
- Scaling or standardizing the inputs for a tree. Only the order of the values matters: the questions and the predictions stay the same.

### Read more

- scikit-learn documentation, [*Decision Trees*](https://scikit-learn.org/stable/modules/tree.html): the mathematical formulation (Gini, entropy, log loss, the impurity decrease), CART, and *Missing Values Support*; and [*DecisionTreeClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeClassifier.html) (`criterion`, `max_depth`, `min_samples_leaf`, `tree_`).
- Leo Breiman, Jerome Friedman, Richard Olshen and Charles Stone, *Classification and Regression Trees* (Wadsworth, 1984): CART, the Gini index and binary splits.
- J. Ross Quinlan, *Induction of Decision Trees*, Machine Learning 1(1), 1986: ID3 and the information gain.
- The paper of this phase, Tianqi Chen and Carlos Guestrin, [*XGBoost: A Scalable Tree Boosting System*](https://arxiv.org/abs/1603.02754), KDD 2016: section 3.1 (the exact greedy algorithm: sort and enumerate every split) and section 3.4 (sparsity-aware split finding: a default direction for missing values, learned from the data).
- Wikipedia, [*Decision tree learning*](https://en.wikipedia.org/wiki/Decision_tree_learning) (the sections on Gini impurity and information gain).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/141-a-decision-tree-the-best-question/`](../../gym/141-a-decision-tree-the-best-question/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/tree/split.py`](../../src/scratch/tree/split.py) (`src/scratch/` is the project's library of ideas built by hand; `tree/` holds the trees, forests and boosting of this phase, starting with this file).

### 1. Fill the four gaps (5 min)

Open [`gym/141-a-decision-tree-the-best-question/task.py`](../../gym/141-a-decision-tree-the-best-question/task.py). Its top explains every word: the **counts** of a group (on time, late), a class's **share**, **impurity**, a **threshold** and the **gain**. Four places are marked `# YOUR CODE`:

1. **`gini(counts)`**: theory part 2, 1 − Σ p². The shares `p` are given; one line.
2. **`entropy(counts)`**: theory part 3, − Σ p log₂ p, with 0 where p is 0 (`np.where`). Two lines.
3. **`best_threshold()`, the two sides**: theory part 6. The sort and the running counts `cum` (a table with one row per sorted order: the counts of the orders up to it) are given; the counts on the left of every cut are `cum[cut - 1]`, the right side is the total minus the left. Two lines.
4. **`best_threshold()`, the gain**: theory part 4, for every cut at once: the number of orders on each side, then impurity(total) − (n_L × impurity(left) + n_R × impurity(right)) ÷ n. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/141-a-decision-tree-the-best-question
```

Before you write anything: `24 failed, 1 passed`. The tests check your functions on the numbers of the theory (Gini 0.375 and entropy 0.8113 for (3, 1), the eight orders with `<= 315` and gain 0.16875, the disagreement at 7.5 and 4.5), and against **scikit-learn**'s `DecisionTreeClassifier(max_depth=1)`, a tree with one question, on ten random tables: the same column, the same threshold and the same gain (its impurity decrease). When you see `25 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run it on the shop (1 min)

```bash
uv run python gym/141-a-decision-tree-the-best-question/task.py
```

It finds the question for the eight orders, then for the shop's training orders, column by column, with Gini and with entropy. Your task has no missing values, so it leaves out the 414 training orders with a hole in the distance or the weight (the finished module tries them on both sides instead). What it printed on our server with the solution, in about 2 seconds:

```
eight orders  distance <= 315, Gini gain 0.16875, left [3 0], right [2 3]   (page: <= 315, 0.16875, [3 0] and [2 3])
the shop      77,453 training orders with every input, 5,825 late
  Gini     distance_km    <=   263.634   gain 0.000839   right side late 8.80%
  Gini     weight_kg      <=    10.462   gain 0.000060   right side late 9.83%
  Gini     promised_days  <=    34.500   gain 0.000221   right side late 4.46%
  Gini     best question: distance_km <= 263.634, gain 0.000839
  entropy  distance_km    <=   263.634   gain 0.004835   right side late 8.80%
  entropy  weight_kg      <=    10.462   gain 0.000286   right side late 9.83%
  entropy  promised_days  <=    34.500   gain 0.001308   right side late 4.46%
  entropy  best question: distance_km <= 263.634, gain 0.004835
```

The same question as theory part 7; the gains differ in the fourth digit because 414 orders are missing. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`best_question.py`](../../labs/141-a-decision-tree-the-best-question/best_question.py) uses the finished `src/scratch/tree/split.py` and checks every best question against scikit-learn, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About a minute (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` keep NumPy and scikit-learn on one thread each, so that the timings do not depend on the other programs of this shared server):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/141-a-decision-tree-the-best-question/best_question.py
```

What it printed on our server (parts shortened; the full output is in [`results.md`](../../labs/141-a-decision-tree-the-best-question/results.md)):

```
0. Eight made-up orders, sorted by distance (1 = late)
   all eight: 5 on time, 3 late  Gini 0.4688  entropy 0.9544
   <=    315  | (3, 0)   (2, 3)               | 0.0000  0.4800  0.16875  | 0.34759
   best_split: distance <= 315 (gain 0.16875; 3 left | 5 right; missing go right)
   gini     chooses <= 7.5: left (6, 1), right (0, 1), gain 0.1607
   entropy  chooses <= 4.5: left (4, 0), right (2, 2), gain 0.3113

1. The shop: 77,867 training orders, 5,862 late (7.53%)
   impurity of all of them: Gini 0.139230, entropy 0.385334 bits
   gini overall: distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)
     ours threshold 263.6342046; scikit-learn 263.634201 (column distance_km); same: True
   entropy overall: distance_km <= 263.634 (gain 0.00482248; 21,787 left | 56,080 right; missing go right)
     left  21,787 orders,   925 late = 4.25%
     right 56,080 orders, 4,937 late = 8.80%
     weighted Gini of the two sides 0.138392 against 0.139230: 0.60% lower
   the same question on the 18,603 exam orders (672 late, 3.61%):
     left   6,147 orders, late 5.92%
     right 12,456 orders, late 2.47%
     2018-08: near 11.66% | far  3.05%
   learned before 1 March 2018: distance_km <= 259.873 (gain 0.000475261; 15,274 left | 42,043 right; missing go right)
     on March to May (20,550 orders): left late 4.72%, right late 12.52%

2. Missing distances: 398 training orders, 37 late (9.30%)
   missing go right at <= 263.634: gain 0.00083724
   missing go left  at <= 263.634: gain 0.00081187
   'is the distance known?' (known left, missing right): gain 0.00000321

3. Gini against entropy: 1,000 random samples of 1,000 training orders (seed 141)
   same question in 460 samples; another column in 127, same column but another threshold in 413

4. The cost of trying every threshold (one thread; medians of 3 runs, 5 for the fast ones)
   rows    | thresholds | slow way    | sorted + running counts | same answer
     8,000 |      7,942 |   5242.6 ms |       2.38 ms            | True
    77,469 |     73,211 | (--full-slow) |    24.27 ms
   all three columns, 77,867 rows: ours Gini 44.3 ms, entropy 48.9 ms; scikit-learn fit Gini 22.6 ms, entropy 28.1 ms (distance only 16.1 ms)
```

What to look at:

- **Part 0:** the two tables of the theory, computed: Gini and entropy agree on the first eight orders and disagree on the second.
- **Part 1:** the best question of each column and over all columns, the same as scikit-learn's; the two sides 4.25% and 8.80% late; the same question turned around on the summer exam, and holding on the spring months.
- **Part 2:** the 398 orders without a distance go right, and why.
- **Part 3:** how often Gini and entropy disagree on samples.
- **Part 4:** the slow way against the sort, and our code against scikit-learn.

We ran the script three times: every number was the same except the timings (every random step has a fixed seed). Add `--full-slow` to time the slow way once on all 77,469 distances (it took 550 s on ours, against 24 ms for the sorted walk).

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_tree_split.py
```

[`tests/test_scratch_tree_split.py`](../../tests/test_scratch_tree_split.py) compares `best_split()` with **scikit-learn**'s `DecisionTreeClassifier(max_depth=1)` and `DecisionTreeRegressor(max_depth=1)`: the same column, threshold, impurity decrease, row counts on each side and side of the missing values, for Gini, entropy and the variance, with two to four classes, on random tables with and without holes, on made-up orders shaped like the shop's (`orbit.models.delivery.synthetic`), and with `min_samples_leaf` (the fewest rows a side may keep, the brake of 'Grow the tree, then stop it'). It also checks that `goes_left()` sends every row, new ones with holes included, where the fitted scikit-learn stump sends it, the "present or missing" question, that the slow way finds the same answer, and the edge cases (a constant column, a pure group, bad input). On ours: `70 passed` in about 3 seconds.

The module is NumPy only. Use it like this:

```python
from scratch.tree.split import best_split, entropy, gini

print(gini([3, 1]), entropy([3, 1]))  # 0.375 0.8113
split = best_split(X, y)  # X: one row per order, one column per input; NaN allowed
print(split.describe(["distance_km", "weight_kg", "promised_days"]))
# distance_km <= 263.634 (gain 0.000837235; 21,787 left | 56,080 right; missing go right)
left = split.goes_left(X)  # True/False per order, holes included
```

### What you built

- Gini, entropy and the best threshold by sorting once and counting as you walk, written by you: [`gym/141-a-decision-tree-the-best-question/task.py`](../../gym/141-a-decision-tree-the-best-question/task.py)
- The finished module in the library of ideas built by hand: `gini()`, `entropy()`, `variance()`, `impurity()`, `information_gain()`, the `Split` result (column, threshold, gain, rows and class counts on each side, side of the missing values, `goes_left()`), `best_split_of_column()`, `best_split()` and the slow `best_split_by_trying_all()`: [`src/scratch/tree/split.py`](../../src/scratch/tree/split.py), with tests against scikit-learn in [`tests/test_scratch_tree_split.py`](../../tests/test_scratch_tree_split.py)
- A lab that finds the shop's best first question, follows the orders without a distance, compares Gini with entropy and times the slow and the fast way: [`labs/141-a-decision-tree-the-best-question/best_question.py`](../../labs/141-a-decision-tree-the-best-question/best_question.py), with every number in [`results.md`](../../labs/141-a-decision-tree-the-best-question/results.md)
- An answer for Kenji: "The tree tries every column and every cut between two neighboring values, and keeps the question that lowers the mix of late and on-time orders most, weighted by the size of each side. On our orders the first question is 'distance at most 263.6 km?': 4.25% late on the near side, 8.80% on the far side. Gini and entropy pick the same question on all the orders, and differ on small samples where several questions are nearly equal. Orders without a distance are tried on both sides, and go to the far side, where they gain more."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **split** is a question "column ≤ threshold?", yes goes left; **impurity** is how mixed a group's labels are (0 = pure); **Gini** = 1 − Σ p², **entropy** = − Σ p log₂ p, p being the share of each class; the **gain** of a split is the impurity before it minus the weighted impurity of the two sides.

**1.** A group has 3 on-time orders and 1 late one. What is its Gini impurity?

- A. 0.25
- B. 0.375
- C. 0.5
- D. 0.811

**Your answer:**

**2.** A group has 5 on-time and 5 late orders. What is its entropy?

- A. 0 bits
- B. 0.5 bits
- C. 0.75 bits
- D. 1 bit

**Your answer:**

**3.** A group of 8 orders, 4 on time and 4 late (Gini 0.5), is split into a left side (3 on time, 1 late) and a right side (1 on time, 3 late). What is the Gini gain?

- A. 0
- B. 0.0625
- C. 0.125
- D. 0.375

**Your answer:**

**4.** Why does the code try only one threshold between each two neighboring different values of the sorted column?

- A. Because scikit-learn allows at most n − 1 thresholds
- B. Because every threshold between the same two neighbors sends the same orders to each side, and equal values must go the same way: n different values give n − 1 different questions
- C. To save memory: the midpoints are stored instead of the values
- D. Because thresholds at the data values would make the tree overfit

**Your answer:**

**5.** For 8,000 distances the slow way took 5.2 s and the sorted walk 2.38 ms. What makes the walk fast?

- A. It looks at a random sample of the thresholds
- B. It sorts once; the class counts left of every cut are a running total, and the right side is the total minus the left, so no row is counted again: O(n log n) instead of O(n × thresholds)
- C. It uses a histogram of 255 bins
- D. It stops at the first threshold with a positive gain

**Your answer:**

**6.** What is the best first question for the 77,867 training orders, and how much cleaner are the two sides?

- A. "Distance at most 263.6 km?": the near side 4.25% late, the far side 8.80%; the weighted Gini is 0.60% lower than before
- B. "Promise at most 34.5 days?": the long promises have no late orders
- C. "Weight at most 10.5 kg?": the heavy side is pure
- D. "Distance at most 263.6 km?": the near side has no late orders at all

**Your answer:**

**7.** Where do the 398 training orders without a distance go, and why?

- A. To the right, with the far orders: the split tried them on both sides and the right gave more gain (0.00083724 against 0.00081187); 9.30% of them were late
- B. To the left, because a missing value counts as 0 km
- C. Nowhere: rows with holes are always dropped
- D. To a third side of their own, because trees have three branches for missing values

**Your answer:**

**8.** On all training orders Gini and entropy chose the same question, but on 1,000 samples of 1,000 orders they agreed only 460 times. Why?

- A. Entropy has a bug on small samples
- B. Gini cannot handle more than 1,000 orders
- C. On a small sample of rare late orders many questions have nearly the same gain, and the two measures break these near-ties differently; when one question clearly wins, both find it
- D. The samples were drawn with different seeds for the two measures

**Your answer:**

**9.** Our threshold is 263.6342046 and scikit-learn's 263.634201. Why the difference?

- A. scikit-learn's trees store the inputs as 32-bit numbers (float32, about 7 digits), so its two neighboring distances are rounded before it takes their midpoint; the same orders go to each side
- B. scikit-learn uses a different measure of impurity
- C. scikit-learn picks a random point between the two neighbors
- D. Our code has a rounding bug in the midpoint

**Your answer:**

**10.** On the training orders the near side was late 4.25% and the far side 8.80%; on the summer exam, 5.92% and 2.47%. What does this say?

- A. The code has a bug, because a question must give the same shares on every set
- B. The exam should be used to choose a better threshold
- C. The near orders are always riskier, and the training orders were wrong
- D. A question learned on the past can turn around in a special period (in August 2018 near orders were late 11.66%); learned before March, the question held on March to May (4.72% against 12.52%), so judge models on validation and look at the exam once

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Split:** a question "feature ≤ threshold?" at a node of the tree; yes goes left, no goes right.
- **Impurity:** how mixed the labels of a group are; **Gini** = 1 − Σ p², **entropy** = − Σ p log₂ p.
- **Information gain:** the impurity of the parent minus the weighted impurity of the two children.

### Machine learning engineering

**1. How does a decision tree choose where to split?**

*Greedy search over every feature and every threshold; the impurity and the weighted gain; candidate thresholds; the cost.*

**2. What are Gini impurity and entropy, and does the choice between them matter?**

*Both formulas with their meaning, a worked number, when they disagree.*

**3. Write the function that finds the best split of one feature. What is its complexity?**

*Sort once, running counts, all cuts at once; O(n log n) against O(n²); what the libraries do instead.*

**4. How do decision trees handle missing values?**

*The four choices; scikit-learn's rule; XGBoost's default direction.*

**5. Do decision trees need feature scaling? What about outliers?**

*Only the order of the values matters.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 85 | Write the split of a decision tree by Gini or entropy | Theory parts 2 to 6, practice step 1, and the model answers of interview questions 1 to 3 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 141 | [A decision tree: the best question](phase-13-trees-and-boosting/141-a-decision-tree-the-best-question.md) | Scratch | 7/10 | 9/10 | 2027-07-01 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 141 · A decision tree: the best question | Best first question of a decision tree (scratch.tree.split, Gini and entropy) on the 77,867 late-delivery training orders | distance_km <= 263.634 by both: late 4.25% near / 8.80% far, Gini gain 0.000837 (0.60% of the root's 0.139230), same as scikit-learn's DecisionTreeClassifier(max_depth=1) | sort + running counts 24.3 ms for 73,211 thresholds; counting again 550 s (5.2 s for 8,000 rows) | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/141-a-decision-tree-the-best-question/best_question.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 141: a decision tree, the best question"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'ROC-AUC by hand', theory part 2: "No threshold can put one above the line and the other below it: they cross together", so the curve goes in one diagonal step. This page meets the same rule in the thresholds of a tree: two orders with the same distance must go to the same side, so only cuts between different values are tried.
*Why not the others:* B: nothing is removed; both orders count, together. C: `drop_intermediate` drops points in the middle of straight runs, a different thing, and the curve of that page kept every point. D: a tie counts one half in the pair count, and that is about the area, not about the points.

**2. C.** Taught in 'ROC-AUC by hand', theory part 2: "`tp = np.cumsum(y[order])`" is the running count of late orders passed, one per position: 1, 1, 2, 2, 2. This page uses the same running total, with one column per class, to get the class counts on the left of every threshold.
*Why not the others:* A: a running total adds up; it does not repeat the input. B: that counts what is left below, a reversed total. D: `[0, 1, 1, 2, 3]` is `np.cumsum(1 - y_sorted)`, the on-time orders passed (the FP of each threshold), not the running total of the labels themselves.

**3. A.** Taught in 'Drill: binary search without mistakes', theory part 3: `bisect_right` is upper_bound, "the first position whose value is bigger than the target", so the values before it are the ones at most the target: 80, 150 and 230. In a sorted column, "value ≤ threshold" is always a first stretch of the list: the left side of a split.
*Why not the others:* B: 315 is not in the list; the answer is where it would go. C: the values bigger than 315 are the two from position 3 on. D: `bisect_right` works for any target, in the list or not.

**4. A.** Taught in 'How fast is your code?', theory part 2: comparing every order with every other one makes n × (n − 1) ÷ 2 comparisons, "ten times the orders, a hundred times the comparisons: time O(n²)". About n thresholds, each with a pass over n rows, gives n × n the same way: twice the rows, four times the work. This page measures it: 5.2 s for 8,000 distances, against 2.38 ms for the sort with running counts.
*Why not the others:* B: O(n log n) is what the sort costs, the fast way of this page. C: one pass for all thresholds would be O(n), but this function makes one pass per threshold. D: with a value in almost every row, the thresholds grow with the rows.

**5. D.** Taught in 'Many classes: softmax', theory part 5: "a row of K numbers, all 0 except a 1 at the right class; class 3 is (0, 0, 1)" for three classes, so (0, 0, 1, 0) for four. Adding up the one-hot rows of a group gives its class counts, which is how this page's running counts work.
*Why not the others:* A: the 1 marks the class; the class number itself is not written. B: one number is the label, not a one-hot vector. C: three 1s would say "three classes at once".

**6. B.** Taught in 'Look before you model', theory part 6: "an order whose seller is farther than 806 km was late 10.30% of the time, two and a half times as often as one within 209 km (4.08%)", measured on the training orders only. This page's best first question cuts the same column, at 263.6 km.
*Why not the others:* A: 10.30% late means about 90% on time. C: the outer quarters show the signal most clearly. D: the quartiles split the orders, not the late orders, into four equal groups.

**7. C.** Taught in 'Leakage: when the answer hides in the data', theory part 2: the review score is known after the purchase for 99.99% of the orders, a median of 10.48 days later; a column filled in after the moment of the prediction is target leakage, and the model's score lies. A tree would pick such a column for its first question at once, with a huge gain: a too-good first question is a warning.
*Why not the others:* A: it predicts well only because it comes from the future. B: models take any numbers; trees do not even care about their scale. D: scaling does not move a value back in time.

**8. B.** Taught in 'Overfitting, bias and variance', theory parts 1 and 8: "More inputs, more weights, deeper trees and a smaller price on the weights all add capacity", and for nearest neighbors "capacity grows as k shrinks". A tree grown question after question gains capacity with every level, the subject of 'Grow the tree, then stop it'.
*Why not the others:* A: a larger price on the weights lowers capacity. C: fewer inputs give fewer shapes. D: more rows lower the variance of a model of the same capacity; they do not add shapes.

**9. D.** Taught in 'One feature, two codes: training-serving skew', theory part 4: on the validation months the miles model scored 0.6284 against 0.6604 for the right code; "the direction of the damage depends on the month" and "the summer exam is a special period". This page meets the same summer: the distance question turns around on the exam.
*Why not the others:* A: the rise happened on the summer exam only. B: the spring scores moved by 0.032. C: the exam orders were the right ones; the period was unusual.

**10. C.** Taught in 'An honest exam: validation', theory part 8: "the more versions you compare on one set, the more luck the winner carries"; the best coin, 0.5221 on the exam, was 0.4987 on validation. This page looks at the exam only to see whether a question holds, and chooses nothing with it.
*Why not the others:* A: a fixed random score learns nothing; its lead was chance. B: 18,603 orders measure a real model well; the danger is choosing among many. D: AUC worked: it said 0.5, a coin, on the validation months.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. B.** Shares 0.75 and 0.25: Gini = 1 − (0.75² + 0.25²) = 1 − (0.5625 + 0.0625) = 0.375. Read as a chance: two orders drawn with replacement disagree 37.5% of the time.
*Why not the others:* A: 0.25 is the share of late orders. C: 0.5 is the Gini of an even mix, (2, 2). D: 0.811 is the entropy of (3, 1), in bits.

**2. D.** Shares 0.5 and 0.5: − (0.5 × log₂ 0.5 + 0.5 × log₂ 0.5) = − (0.5 × (−1) + 0.5 × (−1)) = 1 bit: one fair yes/no question tells the label.
*Why not the others:* A: 0 bits is a pure group. B: 0.5 is the Gini of the same group, not its entropy. C: 0.75 is the largest Gini of four equal classes.

**3. C.** Each side has shares 0.75 and 0.25, Gini 0.375. Weighted: 4/8 × 0.375 + 4/8 × 0.375 = 0.375. Gain = 0.5 − 0.375 = 0.125.
*Why not the others:* A: 0 would mean the sides are as mixed as the parent. B: 0.0625 halves the right answer, as if only one side were counted. D: 0.375 is the impurity after the split, not the gain.

**4. B.** Any threshold between 230 and 400 sends A, B, C left and the rest right: one question, not many. Equal values cannot be separated at all. So n different values give n − 1 questions, and the midpoint is taken (73,212 different training distances, 73,211 questions).
*Why not the others:* A: it is a property of the data, not a limit of the library. C: the values are not replaced; the midpoint is only the printed cut. D: the place of the cut does not change which training orders go where.

**5. B.** The sort costs O(n log n); after it, cutting after row i puts the first i rows left, and `np.cumsum` of the one-hot rows gives the counts of every left side at once, the right side being the total minus the left. The slow way makes one pass over all rows per threshold, O(n²) on the distances.
*Why not the others:* A: every threshold was scored; both ways found the same one. C: the histogram is the trick of the faster libraries ('XGBoost, LightGBM and CatBoost'), not of this code. D: it scores all thresholds and keeps the largest gain.

**6. A.** Lab part 1: distance ≤ 263.634, 21,787 orders left with 4.25% late, 56,080 right with 8.80%; the weighted Gini 0.138392 against 0.139230, 0.60% lower (entropy 1.25%). Both sides stay mostly on time, so the drop is small, and still the best of all questions.
*Why not the others:* B: the long promises have 4.47% late, and their gain (0.000221) is a quarter of the distance's. C: the heavy side has 9.87% late, far from pure, and the smallest gain. D: the near side still has 925 late orders.

**7. A.** For every threshold the code tries the 398 orders on both sides and keeps the better one; at 263.6 km the right side gives 0.00083724 against 0.00081187, so they join the far orders, whose late share (8.80%) is close to theirs (9.30%). It is scikit-learn 1.10's rule, and its stump chose the same side.
*Why not the others:* B: a missing value is not 0 km; no number is put in. C: this code and scikit-learn keep them; only the gym task leaves them out, and says so. D: the trees of this page are binary; "present or missing" is a two-way question, tried too, and it gained almost nothing.

**8. C.** The lab: 460 agreements of 1,000, and when they differed, entropy's question had 17.4% less Gini gain (median). On 1,000 orders with about 75 late, many questions score almost the same; Gini's square and entropy's logarithm weigh mixed groups a little differently and break the near-ties each its own way. On all 77,867 orders the best question wins clearly, and both find it.
*Why not the others:* A: both measures match scikit-learn on every test. B: Gini works on any number of rows. D: each sample was given to both measures.

**9. A.** scikit-learn's documentation: "All decision trees use `np.float32` arrays internally". The two neighboring distances are rounded to about 7 digits before their midpoint is taken; the cut still falls between the same two orders, so the sides, the gain and the counts are the same. The tests round their inputs to float32 first and then agree exactly.
*Why not the others:* B: both used Gini, and the gains agree. C: scikit-learn takes the midpoint, as we do. D: the tests on float32 inputs show identical thresholds.

**10. D.** On the summer exam near orders were late more often (August 2018: 11.66% near, 3.05% far). Learned before March 2018, the question held on March to May (4.72% near, 12.52% far), so it is not a fluke of the training months; the summer is unusual, as 'One feature, two codes: training-serving skew' found. A model is judged on validation, and the exam is looked at once.
*Why not the others:* A: shares move with the data; the code was checked against scikit-learn. B: choosing on the exam turns it into training data. C: the near orders were safer in every training and spring month.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How does a decision tree choose where to split?

- **Greedy search** (CART): at each node, for every feature and every **candidate threshold**, compute the **impurity decrease**, ΔI = I(parent) − (n_L/n)·I(left) − (n_R/n)·I(right), and take the largest. No look-ahead.
- **Impurity:** **Gini** 1 − Σ p_k² or **entropy** − Σ p_k log₂ p_k for classification; **variance** (MSE) for regression, where a leaf predicts the mean.
- **Candidates:** sort the feature; one threshold between each two neighboring distinct values, the **midpoint** (scikit-learn); equal values never separate. n distinct values → n − 1 splits.
- **Example:** on our 77,867 training orders, the root split is `distance_km <= 263.634` by both Gini and entropy (Gini 0.139230 → 0.138392, gain 0.000837; late 4.25% left, 8.80% right), identical to `DecisionTreeClassifier(max_depth=1)`.
- **Cost:** O(p · n log n) per node with sort and sweep (presorting or histograms make it faster); then recurse into each side until a stopping rule ('Grow the tree, then stop it').
- **Also:** missing values tried on both sides (scikit-learn; XGBoost's default direction); `min_samples_leaf` rejects splits that leave a side too small.

#### 2. What are Gini impurity and entropy, and does the choice between them matter?

- **Gini** = 1 − Σ p_k²: the probability that two samples drawn with replacement have different labels. (3, 1) → 0.375; max 1 − 1/K (0.5 for two classes).
- **Entropy** = − Σ p_k log₂ p_k, in bits: the expected number of yes/no questions to identify the label. (3, 1) → 0.811; max log₂ K (1 bit). It equals the log loss of predicting the node's class shares, so scikit-learn calls it `"log_loss"` too.
- **Both** are 0 for pure nodes and peak at the even mix; entropy penalizes mixed nodes like (6, 1) more strongly. In our made-up example (labels 0 0 0 0 1 0 0 1), Gini cut off one late order (7 | 1), entropy made the even cut with a pure half (4 | 4).
- **In practice:** usually the same split and similar accuracy. On our data: same root split on all orders; on 1,000 random samples of 1,000 orders they agreed only 460 times, because near-ties on a small, imbalanced sample break differently. Gini avoids the logarithm (cheaper); scikit-learn's default is Gini.

#### 3. Write the function that finds the best split of one feature. What is its complexity?

```python
import numpy as np


def gini(counts):
    p = counts / counts.sum(axis=-1, keepdims=True)
    return 1.0 - np.sum(p * p, axis=-1)


def best_split_1d(x, y, n_classes=2, impurity=gini):
    order = np.argsort(x, kind="stable")  # one sort: O(n log n)
    xs = x[order]
    cum = np.cumsum(np.eye(n_classes)[y[order]], axis=0)  # running class counts
    total = cum[-1]
    cut = np.flatnonzero(xs[1:] > xs[:-1]) + 1  # only between distinct values
    if len(cut) == 0:
        return None
    left = cum[cut - 1]  # class counts left of every cut
    right = total - left
    n_left, n_right = left.sum(axis=1), right.sum(axis=1)
    gain = impurity(total) - (n_left * impurity(left) + n_right * impurity(right)) / len(y)
    best = int(np.argmax(gain))
    return (xs[cut[best] - 1] + xs[cut[best]]) / 2, float(gain[best])
```

- **Complexity:** O(n log n) for the sort plus O(n·K) for the sweep, per feature; over p features O(p · n log n). Recounting both sides per threshold is O(n²): measured 5.2 s against 2.38 ms on 8,000 distances.
- **Regression:** the same sweep with running sums of y and y² (variance = E[y²] − E[y]²).
- **Faster libraries:** **histogram** split finding (bin each feature into ≤ 255 buckets once; then O(n) to fill a histogram and O(bins) to scan it), used by LightGBM, XGBoost's `hist` and scikit-learn's `HistGradientBoosting`.
- **Edge cases:** constant feature → no split; NaN → route both ways; `min_samples_leaf`; ties in gain (scikit-learn visits features in random order, so `random_state` can matter).

#### 4. How do decision trees handle missing values?

- **Options:** drop rows (loses data, and a new row with a hole still needs a side); impute before the tree (the fill value decides the side); **learn the side** per split; a separate "missing vs present" split; surrogate splits in classic CART (a backup question on another feature).
- **scikit-learn 1.10** (`DecisionTreeClassifier/Regressor`, splitter "best"): for every threshold on the non-missing values, evaluate missing → left and missing → right; also evaluate all-missing vs all-present (threshold +∞); store `missing_go_to_left`. If a feature had no missing values in training, missing values at prediction go to the child with more samples. Not for sparse inputs.
- **XGBoost:** sparsity-aware split finding, a **default direction** per node learned from the data; LightGBM similar (`use_missing`).
- **Our data:** 398 training orders without a distance (9.30% late) go right with the far orders: gain 0.00083724 against 0.00081187; the "missing?" split alone gains 0.0000032.

#### 5. Do decision trees need feature scaling? What about outliers?

- **No scaling:** a split depends only on the **order** of the values; any monotone transform (log, standardization, km → miles) gives the same partitions and predictions, only other threshold numbers.
- **Outliers in the inputs** barely matter: a huge distance only lands "on the far side". **Outliers in the target** do matter for regression trees with squared error (the leaf mean moves); use `criterion="absolute_error"` (median) or robust targets.
- **Contrast:** linear models and nearest neighbors need scaling (our logistic regression has `StandardScaler`); trees do not, which is one reason they are the default for tables.
- **But:** trees cannot extrapolate beyond the training range (a leaf predicts a constant), and with float32 internals thresholds are rounded to about 7 digits.

### Answers: practice

The four gaps of `gym/141-a-decision-tree-the-best-question/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `gini()`, replace `return np.zeros(p.shape[:-1])` with:

```python
return 1.0 - np.sum(p * p, axis=-1)
```

`axis=-1` adds up along the last axis, the classes, so a table of groups gives one Gini per group. For [3, 1]: 1 − (0.5625 + 0.0625) = 0.375.

**Gap 2**, in `entropy()`, replace `return np.zeros(p.shape[:-1])` with:

```python
terms = np.where(p > 0, -p * np.log2(p), 0.0)  # 0 log2 0 counts as 0
return np.sum(terms, axis=-1)
```

`np.log2(0)` is minus infinity, and 0 × (−∞) is NaN; `np.where` keeps those terms at 0. For [3, 1]: 0.311 + 0.5 = 0.8113.

**Gap 3**, in `best_threshold()`, replace `left = right = np.zeros((len(cut), 2))` with:

```python
left = cum[cut - 1]  # class counts of the rows up to each cut
right = total - left  # the rest of the rows
```

`cum[i - 1]` holds the counts of the first i sorted rows, and cutting after row i leaves exactly those on the left. For the eight orders the cut after C gives left (3, 0) and right (5, 3) − (3, 0) = (2, 3).

**Gap 4**, replace `gain = np.zeros(len(cut))` with:

```python
n_left, n_right = left.sum(axis=1), right.sum(axis=1)
gain = impurity(total) - (n_left * impurity(left) + n_right * impurity(right)) / len(y)
```

One gain per cut, with arrays instead of a loop. For the cut ≤ 315: 0.46875 − (3 × 0 + 5 × 0.48) ÷ 8 = 0.16875, the largest, so `np.argmax` picks it and the given line returns the midpoint (230 + 400) ÷ 2 = 315.

---

<!-- nav:start -->
**Previous:** [140 · Review: the data modeling round](../phase-12-data-modeling/140-review-the-data-modeling-round.md) · **Next:** [142 · Grow the tree, then stop it](142-grow-the-tree-then-stop-it.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 22 iterations)
<!-- nav:end -->
