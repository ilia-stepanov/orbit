# 144 · A forest of random trees

`ML` · `Scratch` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** measure how unstable one tree is (remove 1% of the orders and the full tree's chances of late move by 0.0495 on average), then grow a forest: a hundred trees, each on its own bootstrap sample of the orders and with a new random choice of columns at every question, averaged. Write the forest by hand on top of the tree of 'Grow the tree, then stop it', changing one method of it. Get a free score from the orders each tree never saw (the out-of-bag score) and see what it can and cannot replace. Choose the forest's settings on March to May (with only three inputs, the number of columns per question changes the trees a lot), race scikit-learn, grow the trees in 16 processes, open the summer exam once, and face the result: the forest won the spring and lost the summer even worse than the single tree, and averaging more trees did not change that.

**You will learn:** why one tree is unstable and what instability looks like on 57,317 orders (the top holds, the bottom moves); what an ensemble is, and the formula for how much averaging helps, ρσ² + (1 − ρ)σ²/B, read out loud and worked; the bootstrap sample and why about 37% of the rows are left out, (1 − 1/n)^n → 1/e; bagging; the random choice of columns at every question (`max_features`), scikit-learn's defaults, and what it does with only three inputs (the strength of each tree against how alike the trees are, measured); the out-of-bag prediction and the out-of-bag error, why they are free, why they agree with a random hold-out of the same months and not with later months; what happens as trees are added from 1 to 200 (no overfitting from more trees); Leo's list with ties counted fairly; one seed per tree, so that one process or sixteen grow the same forest; what fork and forkserver cost; how our forest compares with scikit-learn's in scores and speed; why averaging cannot fix the summer, and what changed in the data in mid-2018; a forest for a number; and the answer to "how does a random forest work, and what is the out-of-bag error?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Decision tree, split, leaf:** a model that predicts with a chain of yes/no questions; a **split** is one question "is this column ≤ this threshold?"; a **leaf** asks nothing and predicts the share of late orders among the training orders that ended there ('A decision tree: the best question', 'Grow the tree, then stop it'). A **full tree** grows until every leaf is pure; `min_samples_leaf` is the brake that makes every leaf keep at least that many orders.
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs: `distance_km`, `weight_kg` and `promised_days`. As in 'Grow the tree, then stop it', the models learn from the **fit orders** (bought before 1 March 2018, 57,317, 6.60% late), every choice is made on the **validation months** (March to May 2018, 20,550 orders, 10.11% late), and the **exam** (June to August 2018, 18,603 orders) is opened once at the end.
- **AUC:** ROC-AUC, the chance that a random late order gets a higher score than a random on-time order: 0.5 is a coin, 1 is perfect ('ROC-AUC by hand').
- **Leo's list, fair count:** the riskiest 5% of the orders, whom Leo's support team calls (1,028 calls on the validation months, 930 on the exam); "caught" is how many of them were really late ('The threshold is a business decision'). Trees give many orders the same score, so this page counts tied orders in proportion, the **fair count** of 'Grow the tree, then stop it'.
- **Bootstrap:** drawing n cases from n cases at random, with replacement, so that some come twice and some not at all ('Is the difference real?').
- **Seed, process, pickling:** a **seed** is the start number of a random generator, so that the same seed gives the same "random" numbers ('Randomness you can repeat'); a **process** is a separate running program with its own memory, and **pickling** turns a Python object into bytes to send it to another process ('Threads, processes and async').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests (small functions that check that code gives the right answers); scikit-learn is the well-known library of ready-made models, here the reference our code must agree with.

> **From Noor, chief executive:** Last month a single tree beat our delivery model in the spring and lost to it in the summer. Now I hear that the cure is a "random forest", a hundred trees that vote, and that it even grades itself without a separate exam. Before anyone spends servers on it, I want to know three things: is a crowd of trees really steadier than one, can we trust the grade it gives itself, and would it have saved us in the summer?

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your forest on the shop, start the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Five come from the two pages whose code this page reuses: four from 'Grow the tree, then stop it', whose tree this page grows a hundred times (what `apply()` returns, the overfitting curve, the fair count of Leo's list with ties, who wins an exact tie between two columns), and one from 'A decision tree: the best question' (what Gini measures); one from 'Drill: trees level by level' (the queue that walks a tree level by level, used here to compare two trees); one from 'Threads, processes and async' (what a process pool needs, used here to grow trees side by side); and three from further back: 'Logistic regression by hand' (how the course's model reacts to one input), 'Is the difference real?' (reading a bootstrap range) and 'Randomness you can repeat' (where the luck of a training run comes from). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 144` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the true answer of an order (1 = late, 0 = on time); a **leaf** is the end of a tree's chain of questions, where it predicts; the **validation months** are March to May 2018, set aside from the training period to choose on.

**1.** *(review: 'Grow the tree, then stop it')* The finished tree of `src/scratch/tree/tree.py` has a method `apply(X)`. What does it return?

- A. The tree's chance of late for every row
- B. For every row of X, the number of the leaf it ends in, found by sending all rows down the tree one level per NumPy step
- C. A copy of the tree pruned for the rows of X
- D. The best question for the rows of X

**Your answer:**

**2.** *(review: 'Grow the tree, then stop it')* As `max_depth` grew from 1 to no limit, the AUC (the chance that a random late order scores above a random on-time one) on the fit orders climbed from 0.5553 to 1.0000, while on the validation months it rose to 0.6874 at depth 5 and then fell back to 0.5204. What is wrong with the trees on the far right of that curve?

- A. High bias: they are too simple to follow the pattern
- B. High variance: they have so much freedom that they follow the accidents of their own training orders, and a different set of orders would give a quite different tree
- C. They have too few leaves
- D. Nothing: an AUC of 1.0000 on the fit orders shows they are the best

**Your answer:**

**3.** *(review: 'Grow the tree, then stop it')* Leo's team makes k = 10 calls. A tree gives 6 orders a score above the 10th highest score (2 of them late), and 20 orders share exactly that 10th score (5 of them late). How many late orders does the fair count (tied orders counted in proportion, the average over a random order of the ties) give?

- A. 2, because tied orders do not count
- B. 2 + 4 = 6, because the four calls left all go to late orders
- C. 2 + 5 = 7, because every tied order counts
- D. 2 + 4 × 5 ÷ 20 = 3: four calls are left for the 20 tied orders, and a quarter of them are late

**Your answer:**

**4.** *(review: 'Grow the tree, then stop it')* At a node, two columns give exactly the same gain. Which question does our `split.py` keep, and what does scikit-learn's tree do?

- A. Both keep the column with the larger threshold
- B. Both refuse to split the node
- C. `split.py` keeps the first column; scikit-learn visits the columns in a random order, so its choice between exact ties depends on `random_state`
- D. `split.py` picks one at random; scikit-learn keeps the first

**Your answer:**

**5.** *(review: 'A decision tree: the best question')* The Gini impurity of a group is 1 − Σ p², with p the share of each class. What does it measure, in words?

- A. The share of late orders in the group
- B. The number of yes/no questions the group still needs
- C. The difference between the largest and the smallest class
- D. The chance that two orders drawn at random from the group (with replacement) have different labels: (3 on time, 1 late) gives 0.375

**Your answer:**

**6.** *(review: 'Drill: trees level by level')* A breadth-first walk visits a tree level by level: the root, then its children, then their children. Which structure holds the nodes that wait their turn, and why?

- A. A stack (last in, first out), because the newest node must be visited first
- B. A queue (first in, first out, `collections.deque` with `append()` and `popleft()`), because nodes leave in the order they were found, and every node of one level is found before any node of the next
- C. A sorted list, because the nodes must be visited by value
- D. A set, because no node may be visited twice

**Your answer:**

**7.** *(review: 'Is the difference real?')* A paired bootstrap of the difference "new model minus old model" gives a 95% range of −0.004 to +0.012 AUC. What can you conclude?

- A. The range holds 0: on these cases the data cannot tell whether the new model is better; a difference of zero is as plausible as the measured one
- B. The new model is better, because most of the range is above 0
- C. The new model is worse, because the range starts below 0
- D. The models are exactly equal

**Your answer:**

**8.** *(review: 'Threads, processes and async')* A program sends a function to a `ProcessPoolExecutor` (a pool of worker processes). Why must that function be defined at the top level of a module, and not inside another function or as a lambda?

- A. Because a process can only run functions that take no arguments
- B. Because functions inside other functions are slower
- C. Because the pool copies the function's code line by line
- D. Because every task is pickled (turned into bytes) to reach the worker, and a function travels by its name, so the worker must be able to import it by that name

**Your answer:**

**9.** *(review: 'Logistic regression by hand')* The course's model computes a score z = b + w₁x₁ + w₂x₂ + w₃x₃ and turns it into a probability with the sigmoid, p = 1 ÷ (1 + e^(−z)). If the weight of the distance is positive, what happens to the chance of late as the distance grows, all else equal?

- A. It goes up, then down, then up again, following the data
- B. It stays the same until a threshold, then jumps
- C. It always goes up, smoothly: the sigmoid only rises, so one input with one weight pushes in one direction over its whole range
- D. It always goes down

**Your answer:**

**10.** *(review: 'Randomness you can repeat')* The same late-delivery model (stochastic gradient descent that stops early), with the same code and data, caught 63 late orders with seed 22 and 168 with seed 21; the mean over 30 seeds was 81. What explains the gap?

- A. The seed sets the order in which the examples are visited, and where the training stopped depended on the last few thousand steps: one run's score carries the luck of its seed
- B. Seed 21 found a better model, which should be kept
- C. The data changed between the two runs
- D. A bug: the same code must give the same score with any seed

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

One tree that moves, a crowd that averages, bootstrap samples, random columns at every question, the out-of-bag score, adding trees, seeds and processes, scikit-learn, the summer exam, and a forest for a number. Every new word is explained the first time it appears. Every number about the shop comes from [`forest_lab.py`](../../labs/144-a-forest-of-random-trees/forest_lab.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/144-a-forest-of-random-trees/results.md).

### 1. One tree is unstable

'Grow the tree, then stop it' ended with a warning: a single tree is **unstable**, a small change in the training orders can change its questions, and every prediction below a changed question changes with it. Here it is measured. Lab part 1 removed 1% of the 57,317 fit orders at random (573 orders), grew the tree again, compared it with the tree grown on all the orders, and repeated this 20 times with 20 different removals:

| Model | First question that changed (20 removals) | Chance of late moved by (average over 20,550 validation orders) | Validation AUC over the 20 |
|---|---|---|---|
| tree, `max_depth=5` | root 1×, level 1 1×, level 2 1×, level 3 5×, level 4 8×, no change 4× | 0.0023 | 0.6828 to 0.6882 |
| full tree (no brakes) | the same top; every one of the 20 changed somewhere by level 5 | **0.0495** | 0.5149 to 0.5247 |
| tree, `max_depth=5`, on 5,000 orders (50 removed) | root 3×, within the first 3 levels 13× | | |

To read the first column: the comparison walks both trees level by level, the root first (the level-by-level walk of 'Drill: trees level by level'), and reports the first level where they ask a different question. On 57,317 orders the **top** of the tree is firm: the first question, "distance ≤ 259.9 km?", survived 19 of 20 removals. What moves is the **bottom**: the full tree's leaves hold one or two orders each, so a few removed orders change which leaf a new order falls into and what that leaf says. The full tree's chance of late for a validation order moved by **0.0495** on average, about five points of probability on orders that are late 10.11% of the time. On a smaller training set the top moves too: with 5,000 orders, the root changed in 3 of 20 removals, and the first three levels in 13.

The analogy: one person guessing the weight of a pumpkin is often far off, and two people give two different numbers. The guess depends on who you asked. A tree depends on which orders it saw.

### 2. Many models that average: an ensemble

An **ensemble** is a model made of several models whose predictions are combined, here by averaging. Ask a hundred people to guess the pumpkin's weight and average their guesses: the average is steadier than any one guess, because their errors partly cancel. Partly: if they all copied the same neighbor's guess, averaging would not help at all. How much it helps depends on how **alike** the guesses are:

> variance of the average = ρσ² + (1 − ρ) × σ² ÷ B

Read it as "the variance of the average is rho times sigma squared, plus one minus rho times sigma squared divided by B". **σ²** (sigma squared) is the **variance** of one model's prediction (how much it moves when the training data change, the variance of 'Overfitting, bias and variance'); **B** is the number of models averaged; **ρ** (rho) is the **correlation** between two models' predictions, from 0 (unrelated) to 1 (always the same). The second part shrinks as B grows; the first part, ρσ², never does. (The formula assumes every model has the same σ² and every pair the same ρ; *The Elements of Statistical Learning* gives it as equation 15.1.)

**Worked example** with numbers from lab part 2. The 100 full trees with one random column per question had ρ = 0.172 between their validation predictions. With B = 100: 0.172 × σ² + 0.828 × σ² ÷ 100 = 0.172σ² + 0.008σ² = **0.180σ²**. The forest keeps 18% of one tree's variance, so its typical movement (the square root, √0.180 = 0.42) is about 42% of a tree's. With ρ = 1 (100 copies of one tree) the result would be σ² again: averaging copies changes nothing. That is the whole design of a random forest: make the trees **different** (small ρ) without making each of them much **worse** (σ² and the error of each tree).

Measured (lab part 1, the same 1% removals): the forest of 100 full trees moved its chances of late by **0.0225** on average, against **0.0495** for one full tree: 45% of it, close to the 42% the formula suggests. Its validation AUC stayed between 0.5884 and 0.5947. One more measurement shows where that 0.0225 comes from: growing the forest again on the **same** orders with another seed moved the chances by 0.0223, as much. With full trees, most of what moves a 100-tree forest is its own randomness, which shrinks as trees are added (part 6). A forest of trees with big leaves (`min_samples_leaf=800`) moved by 0.0023, the same as the depth-5 tree: trees that are already steady gain little steadiness from averaging.

### 3. Different data for every tree: bootstrap samples and bagging

How can trees grown on the same orders be different? The first way: give each tree its own **bootstrap sample**, n orders drawn at random **with replacement** from the n fit orders. Some orders are drawn twice or more, and some not at all. Lab part 0 drew a sample of eight orders, A to H, with seed 0:

```
drawn (with replacement): G F E C C A A A
never drawn (out of bag): B D H  (38% of the rows)
```

C was drawn twice and A three times; B, D and H were never drawn. The orders a tree never drew are its **out-of-bag** (OOB) orders: for that tree, they are new orders. Training each model on its own bootstrap sample and averaging them is **bagging** ("bootstrap aggregating", Leo Breiman, 1996).

How many orders does a tree miss? At each of the n draws, a given order is missed with chance (1 − 1/n). The draws are independent, so it is missed by all n draws with chance

> P(never drawn) = (1 − 1/n)^n

Read it as "the chance that an order is never drawn is one minus one over n, to the power n". **Worked:** for n = 8, (1 − 1/8)^8 = 0.875^8 = **0.3436**. For n = 57,317 it is **0.3679**, and as n grows it approaches 1/e = 0.3679 (e = 2.718..., the number in the sigmoid of 'Logistic regression by hand'). So each tree learns from about 63% of the distinct orders (some of them several times) and has about 37% left over. Breiman's paper says it in words: "In each bootstrap training set, about one-third of the instances are left out." In lab part 3, the 200 trees each left out on average **0.3677** of the fit orders.

### 4. Different questions for every tree: random columns at every node

Bagging alone leaves the trees alike when one input dominates: every bootstrap sample of our orders still says "the distance matters most", so every tree asks about the distance first. The second way to make trees different is Breiman's random forest (2001): at **every node**, draw a random few columns and look for the best question **only among them**. The next node draws again. The setting is **`max_features`**, the number of columns a node may look at. This is **feature subsampling** (feature = input column).

scikit-learn 1.10's defaults (checked in its documentation): `RandomForestClassifier(max_features="sqrt")`, the square root of the number of columns, rounded down; `RandomForestRegressor(max_features=1.0)`, every column, which is plain bagging. Its guide calls these "empirical good default values". With our **three** inputs, √3 = 1.73, rounded down to **1**: by default, each node draws **one** column at random and asks its best question about that column. And scikit-learn adds a detail that our code copies: "the search for a split does not stop until at least one valid partition of the node samples is found, even if it requires to effectively inspect more than `max_features` features" (a node that drew a column whose values are all equal draws again).

In code, the forest's tree is the tree of 'Grow the tree, then stop it' with **one method** replaced. That page stored the tree so that `_find_split()` could be overridden; here it is (simplified from `src/scratch/tree/forest.py`):

```python
class RandomColumnsTree(DecisionTree):
    def _find_split(self, X, y):
        # k random columns, a new draw at every node
        columns = self._rng.permutation(X.shape[1])[: self._k]
        best = None
        for j in columns:
            split = best_split_of_column(X[:, j], y, self.criterion, self.min_samples_leaf, j)
            if split is not None and (best is None or split.gain > best.gain):
                best = split
        return best  # the recursion, the brakes and predict_proba are DecisionTree's
```

With only three inputs, `max_features` changes the trees a lot (lab part 2: 100 trees each, AUC on the validation months):

| `min_samples_leaf` | 1 column | 2 columns | 3 columns (bagging) |
|---|---|---|---|
| 1 (full trees) | 0.5894 | 0.5972 | 0.5993 |
| 10 | 0.6346 | 0.6248 | 0.6209 |
| 50 | 0.6602 | 0.6510 | 0.6465 |
| 200 | 0.6812 | 0.6703 | 0.6646 |
| 800 | 0.6888 | 0.6887 | 0.6831 |
| 1,600 | 0.6846 | 0.6916 | 0.6879 |
| 3,200 | 0.6742 | 0.6899 | **0.6926** |

What changes inside, for the trees with `min_samples_leaf=800`:

| | 1 column | 2 columns | 3 columns |
|---|---|---|---|
| Trees whose first question is about the distance | 35% | 68% | 100% |
| One tree alone (mean validation AUC of the 100) | 0.6425 | 0.6549 | 0.6550 |
| ρ, how alike two trees are | **0.604** | 0.740 | 0.789 |
| The forest | **0.6888** | 0.6887 | 0.6831 |

With one column per question, two trees out of three start with another question than the distance: they are less alike (ρ 0.604 against 0.789) but each one is weaker (0.6425 against 0.6550). The forest is a trade between the two. Breiman's paper puts it in one sentence: "The generalization error of a forest of tree classifiers depends on the strength of the individual trees in the forest and the correlation between them." The best trade moves with the size of the leaves: with small leaves (each tree weak and noisy), one column per question won; with leaves of 3,200 orders, every column won. On these three inputs the best validation AUC, **0.6926**, came from `max_features=3` and `min_samples_leaf=3200`: bagging of short, steady trees, not the default random forest. The rows near the top differ by less than 0.003, well inside the noise of 20,550 orders.

**Voting.** Breiman's forest lets each tree vote for one class and takes the most popular class. scikit-learn, as its guide says, "combines classifiers by averaging their probabilistic prediction, instead of letting each classifier vote for a single class". Ours does the same: the forest's chance of late is the average of the trees' chances. For a ranking (AUC, Leo's list) this is the version that makes sense: a vote of 100 trees gives at most 101 different scores, an average of their leaf shares gives thousands.

### 5. The out-of-bag error: a free validation set

Every fit order is out of bag for about 37 of the 100 trees. Those trees never saw it, so for them it is a new order. The **out-of-bag prediction** of order i is the average over exactly those trees:

> OOB prediction(i) = (1 ÷ |S_i|) × Σ over trees t in S_i of p_t(i)

Read it as "the OOB prediction of order i is the average, over the set S_i of trees that never drew i, of each tree's chance of late p_t(i)". |S_i| is the number of trees in S_i. **Worked:** if order i was out of bag for 3 trees of a small forest, with chances 0.10, 0.20 and 0.30, its OOB prediction is (0.10 + 0.20 + 0.30) ÷ 3 = 0.20. Scoring every fit order's OOB prediction against its label gives the **out-of-bag score** (scikit-learn's default: accuracy; this page also uses the AUC); the **out-of-bag error** is the matching error, for example 1 − accuracy. It costs no extra orders and no extra training: the trees exist anyway. Breiman's paper cites evidence that it is "as accurate as using a test set of the same size as the training set".

With few trees, some orders have no OOB prediction yet: an order is drawn by a tree with chance 63%, so after one tree only 36.6% of the fit orders have one, after 5 trees 90.1%, after 10 trees 99.0%, after 20 trees all of them (lab part 3). Our code marks the others NaN and leaves them out of the score.

**Is it honest? For the right question, yes.** Lab part 3 grew the chosen forest on a random 80% of the fit orders and compared three scores:

| Score of the same forest | AUC |
|---|---|
| out of bag, on its 45,913 training orders | 0.6134 |
| a random 20% hold-out of the **same** months (11,404 orders) | 0.6080 |
| the validation months, March to May 2018 | 0.6923 |

The OOB AUC agrees with a hold-out drawn from the same months (0.6134 against 0.6080): it answers "how good is the forest on new orders **like** its training orders?". It does **not** answer "how good is it on **next** months' orders?". The spring was easier to rank than the months before it (the same gap as 'Grow the tree, then stop it' saw), so the OOB AUC was 0.08 below validation. In lab part 2, choosing the settings by OOB AUC would have picked `max_features=1`, `min_samples_leaf=200` (OOB 0.6355, validation 0.6812) instead of the validation's choice. For orders that arrive in time, the OOB score is a quick check, not a replacement for a later validation period. (Two more traps of the same kind: duplicate rows, which put the "same" order in and out of bag at once, and groups such as one customer's many orders, which leak through the bootstrap as through a random split, 'An honest exam: validation'.)

**Accuracy says nothing here.** The OOB accuracy of the chosen forest was 0.9337, exactly the share of on-time orders (always saying "on time" scores 0.9337 on those orders): no order gets a chance of late above 0.5, so the forest says "on time" for every one. Late orders are rare ('Rare classes'); score with AUC and Leo's list.

### 6. Adding trees: from 1 to 200

Lab part 3 grew 200 trees and read the forest after the first 1, 2, 5, ... of them (on the validation months; "distinct" is the number of different scores; the accuracy of always saying "on time" is 0.8989):

| Trees | Full trees, 1 column: AUC | accuracy | Leo's list, fair | distinct | Chosen settings: AUC | Leo's list, fair | distinct |
|---|---|---|---|---|---|---|---|
| 1 | 0.5196 | 0.8461 | 152.4 | 7 | 0.6860 | 201.5 | 14 |
| 2 | 0.5279 | 0.8871 | 148.6 | 13 | 0.6803 | 219.1 | 58 |
| 5 | 0.5466 | 0.8800 | 168.2 | 33 | 0.6907 | 224.0 | 252 |
| 10 | 0.5650 | 0.8890 | 172.4 | 60 | 0.6937 | 228.8 | 958 |
| 20 | 0.5746 | 0.8890 | 163.9 | 93 | 0.6934 | 266.0 | 2,441 |
| 50 | 0.5869 | 0.8898 | 158.4 | 179 | 0.6918 | 268.3 | 5,336 |
| 100 | 0.5894 | 0.8899 | 156.8 | 279 | 0.6926 | 268.5 | 7,969 |
| 200 | **0.5939** | 0.8901 | 162.0 | 446 | 0.6920 | 268.0 | 10,615 |

What it shows:

- **More trees do not overfit.** The AUC climbs and then levels off; it does not turn down as the depth curve of 'Grow the tree, then stop it' did. Each new tree is one more draw of the same kind, and the average settles towards a limit. Breiman: "The generalization error for forests converges a.s. to a limit as the number of trees in the forest becomes large" (a.s., "almost surely": with probability 1). More trees cost time and memory, and stop paying after a point: 20 trees of the chosen kind were as good as 200 here.
- **Averaging rescues weak trees, but only partly.** Full trees, each one nearly a coin (0.5196 alone), averaged to 0.5939: a real gain, and still far below 0.6926. Averaging removes the noise of each tree; it cannot add the signal that each tree lacks. A full tree's leaf of one or two orders says 0% or 100% late, and with 6.6% of orders late such leaves carry almost no information. The size of the leaves is the setting that matters most here, as it was for one tree.
- **Ties melt away.** One tree with big leaves gives 14 different scores; 100 trees give 7,969. With one tree, the course's `caught_in_top()` (which takes tied orders in table order, oldest first) caught 281 late orders while the fair count was 201.5; from about 20 trees on, the two agree (268 and 268.5 at 100 trees). A forest needs the fair count less than a tree does, and this page uses it anyway.
- **Accuracy stays useless:** the forest of chosen trees says "on time" for every order at the 0.5 line, so its accuracy is always 0.8989.

### 7. Seeds, processes, and scikit-learn

**One seed per tree.** The forest's `random_state` is turned into one independent seed per tree with NumPy's `SeedSequence(random_state).spawn(n_trees)` (the idea of `spawn_generators()` in 'Randomness you can repeat'). Tree t draws its bootstrap sample and every one of its column choices from its own generator. So it does not matter **where** or **in which order** tree t is grown: one process or sixteen grow exactly the same forest, and the tests check it. A shared generator would make the result depend on which process happened to draw first.

**Growing in processes.** Our tree is Python code, so threads would not help (the GIL of 'Threads, processes and async' lets one thread run Python at a time); separate processes do. With `n_jobs=16`, a `ProcessPoolExecutor` starts 16 worker processes; each receives the fit orders **once**, when it starts (an `initializer`), and then each task is only a seed and the settings ("send little, calculate a lot"); each answer is a finished tree, a few NumPy arrays. The function that grows a tree is defined at the top level of the module, because a task travels by name. Timings (lab part 5, 100 trees of the chosen kind, 57,317 orders, one thread per process, medians of 3 runs):

| 100 trees, `min_samples_leaf=3200`, all 3 columns | Seconds |
|---|---|
| ours, one after another | 14.14 |
| ours, 4 processes (fork) | 4.27 |
| ours, 16 processes (fork) | **1.68** |
| ours, 16 processes (forkserver) | 16.03 |
| scikit-learn, `n_jobs=1` | 3.24 |
| scikit-learn, `n_jobs=16` | 0.52 |

Sixteen processes made our forest 8.4 times faster, not 16: starting the workers, sending the trees back and the uneven length of the trees cost the rest. The **start method** matters (the three of 'Threads, processes and async'). **fork**, the default on Linux in our Python 3.12, copies the running program; **forkserver**, the default from Python 3.14, starts clean processes that import the main script again, and this script imports pandas, scikit-learn and the course's package: 16.03 s instead of 1.68 s. Our forest takes Python's default and lets you choose (`start_method`). For the full trees (5,604 leaves each on average), ours took 49.02 s with 4 processes and 15.67 s with 16, against scikit-learn's 5.16 s on one thread and 0.66 s with `n_jobs=16`. scikit-learn's trees are compiled code, so it can grow them in **threads**. Predicting the 20,550 validation orders with 100 trees took us 249 ms and scikit-learn 54 ms.

**The same scores as scikit-learn, not the same trees.** The two forests draw different random numbers, so their trees differ; the right comparison is the scores (lab part 5, 100 trees, seed 0):

| | Ours | scikit-learn |
|---|---|---|
| chosen settings: validation AUC | 0.6926 | 0.6925 |
| chosen settings: out-of-bag AUC | 0.6130 | 0.6115 |
| chosen settings: leaves per tree | 13 | 8 |
| full trees, 1 column: validation AUC | 0.5894 | 0.5951 |
| full trees, 1 column: out-of-bag AUC | 0.5603 | 0.5660 |

The leaves differ for a reason worth knowing. scikit-learn does not copy the drawn rows: it gives each fit order a **weight**, the number of times it was drawn, and `min_samples_leaf` counts distinct orders. Ours copies the rows (`X[rows]`), so a leaf of 3,200 rows may hold fewer distinct orders, and our trees are a little bigger. The impurities and gains are the same either way.

### 8. The exam once, and the summer

On the validation months, the chosen forest against the earlier candidates (lab part 4; paired bootstrap of the AUC difference, 1,000 draws, seed 0, 'Is the difference real?'):

| Model | AUC validation | Leo's list of 1,028 (fair) |
|---|---|---|
| forest, 100 trees, 3 columns, `min_samples_leaf=3200` | **0.6926** | 268.5 |
| tree, `max_depth=5` ('Grow the tree, then stop it') | 0.6874 | 277.9 |
| logistic regression (the course's model) | 0.6604 | 265.0 |

Forest minus tree: +0.0052, range **−0.0016 to +0.0121**: it holds 0, the data cannot tell the two apart. Forest minus logistic regression: +0.0322, range +0.0230 to +0.0415: on the spring, the forest really ranks better. By the rule of 'An honest exam: validation', the forest is the candidate, chosen before looking. It was retrained on all 77,867 orders before June and the exam opened **once** (lab part 6):

| Model | Exam AUC | Leo's list of 930 (fair) |
|---|---|---|
| forest (chosen on validation) | **0.5071** | 70.0 |
| tree, `max_depth=5` | 0.5701 | 69.5 |
| logistic regression (the course's model) | **0.734282** | **76** |

Forest minus logistic regression on the exam: −0.2272, range −0.2513 to −0.2033. **The forest lost the summer, by more than the single tree did.** The choice made on validation stands (changing it now would be choosing on the exam); the result is reported. What follows was looked at **after** that one look, to understand it, and was not used to choose anything:

| After the exam, for understanding only | Exam AUC |
|---|---|
| the chosen forest with 1 / 2 / 5 / 20 / 100 trees | 0.4827 / 0.5078 / 0.5031 / 0.5077 / 0.5071 |
| its 100 trees one at a time | 0.4795 to 0.5345 |
| `min_samples_leaf=3200` with 1 / 2 / 3 columns per question | 0.4632 / 0.4951 / 0.5071 |
| 100 full trees, 1 column (scikit-learn's defaults) | 0.5662 |
| the chosen forest in June / July / August | 0.6948 / 0.5486 / **0.3669** |
| the logistic regression in June / July / August | 0.7218 / 0.6630 / 0.6567 |

**Does averaging many trees help on the summer? No.** From 1 tree to 100, the exam AUC went from 0.4827 to 0.5071: nothing that matters. In August the forest ranked **backwards** (0.3669, below a coin). Look at what the trees learned and what happened:

| Late share | Training months | Exam: what happened | Exam: the forest predicted | Exam: the logistic regression predicted |
|---|---|---|---|---|
| near orders (≤ 263.6 km) | 4.25% | 5.92% | 4.51% | 8.48% |
| far orders | 8.80% | **2.43%** | **10.11%** | 9.21% |

Every tree learned the same lesson from the same past: far orders are late about twice as often as near ones. In the summer the lesson turned around, the finding of 'A decision tree: the best question'. Averaging removes the **differences** between the trees, the part of the error that comes from which orders each one happened to see (variance). It cannot remove an error that **all** the trees share. The formula of part 2 says it too: what the trees have in common (ρ) stays in the average. A crowd that copied the same wrong neighbor is confidently wrong. The logistic regression got the summer better not because it is cleverer, but because it uses the distance as one smooth weight among three: it put near and far orders almost level (8.48% and 9.21%), and its promise input kept pointing the right way.

**What changed in mid-2018?** The data, month by month (lab part 6; "promised" and "took" are medians in days; near = at most 263.6 km):

| Month | Orders | Late | Late near | Late far | Promised near / far | Took near / far |
|---|---|---|---|---|---|---|
| 2017-11 | 7,288 | 12.4% | 6.7% | 14.5% | 16 / 24 | 7.3 / 14.3 |
| 2018-02 | 6,555 | 14.1% | 6.0% | 16.9% | 17 / 26 | 7.2 / 16.7 |
| 2018-03 | 7,003 | 19.0% | 7.7% | 23.6% | 13 / 24 | 6.4 / 16.3 |
| 2018-04 | 6,798 | 4.5% | 1.7% | 5.8% | 17 / 27 | 5.2 / 11.4 |
| 2018-05 | 6,749 | 6.6% | 4.7% | 7.4% | 15 / 25 | 5.2 / 11.8 |
| 2018-06 | 6,096 | 1.2% | 0.9% | 1.3% | 19 / **31** | 4.8 / 9.2 |
| 2018-07 | 6,156 | 3.4% | 4.1% | 3.0% | 13 / 22 | 4.6 / 8.6 |
| 2018-08 | 6,351 | 6.2% | **11.7%** | 3.0% | **8** / 18 | 4.9 / 8.1 |

Three things moved together. In the months the trees learned from, lateness came in storms (November 2017, February and March 2018), and the storms hit **far** orders, whose deliveries stretched to a median of 14 to 17 days. In the summer, deliveries got faster (far orders took a median of 8.1 days in August, against 11 to 17 before), while the shop **shortened its promises**, most of all for near orders: a median of 8 days in August against 15 to 19 before. A near order promised in 8 days became the risky one (11.7% late in August), and a far order, still promised 18 days and delivered in 8, rarely failed. June, with the longest promises of the period (31 days for far orders) and almost no late parcels (1.2%), came right after the Brazilian truck drivers' strike of 21 May to 1 June 2018, which halted fuel and cargo across the country (Wikipedia: "It took up to 12 days for the cargo deliveries to normalize"). Our three columns cannot prove that the strike caused the long June promises; the timing fits, and the shop's promises are not something our data explain.

What this means. A forest fixes the instability of part 1: it is steadier when the **orders** change. It does nothing when the **world** changes, because its trees agree about the old world. Honest remedies are about the data, not the number of trees: train on more recent months, give the model inputs that carry the change (for example the promise compared with how long such a route usually takes, added through `features.py`, the one path for inputs), and validate on more than one period before trusting a winner. Those are the questions of 'A stronger model takes over'.

### 9. A forest for a number

A **regression forest** averages regression trees, each predicting the mean of its leaf. The out-of-bag score is then **R²** (R squared): 1 − (sum of squared errors) ÷ (sum of squared distances from the mean); 1 is perfect, 0 is no better than always predicting the mean. For the days from purchase to arrival (lab part 7, the orders of 'Grow the tree, then stop it' with all three inputs known): the best single tree of that page had a validation RMSE (root mean squared error, the typical size of an error in days) of 8.422; forests of 100 trees reached **8.382** (every column, `min_samples_leaf=200`, OOB R² 0.1897) and 8.385 (one column, `min_samples_leaf=50`); the straight line of that page had 8.479. A small, steady gain: three inputs leave most of the days unexplained, and averaging cannot invent the missing information.

### Key terms

| Term | Meaning |
|---|---|
| **Ensemble** | A model made of several models whose predictions are combined, for example averaged |
| **Bootstrap sample** | n rows drawn at random with replacement from n rows; each row is left out with chance (1 − 1/n)^n, about 37% |
| **Bagging** | Bootstrap aggregating: train each model on its own bootstrap sample and average them (Breiman, 1996) |
| **Random forest** | Bagged decision trees that also look at a random few columns at every question; the predictions are averaged (Breiman, 2001) |
| **Feature subsampling** | Drawing a random subset of the input columns at every node; scikit-learn's `max_features` |
| **max_features** | How many columns a node may look at: `"sqrt"` (scikit-learn's default for classes), `1.0` or `None` (every column, plain bagging), a number or a share |
| **Out-of-bag (OOB) rows** | The rows a tree never drew; for that tree they are new rows |
| **Out-of-bag prediction** | A training row's prediction averaged over only the trees that never drew it |
| **Out-of-bag error** | The error of the out-of-bag predictions (1 − OOB accuracy, or 1 − R² for numbers): a free estimate for new rows like the training rows |
| **Correlation between trees (ρ)** | How alike two trees' predictions are; the part ρσ² of the variance stays in the average however many trees there are |
| **Strength of a tree** | How good one tree is alone; a forest needs strong trees that are not alike |
| **Instability (of a tree)** | A small change in the training rows changes the tree's questions and predictions; the full tree's chances moved by 0.0495 when 1% of the orders were removed |
| **One seed per tree** | Independent seeds made from one seed (`SeedSequence(seed).spawn(n)`), so the forest does not depend on where each tree is grown |

### Common mistakes

- Expecting a forest of full trees to be good because "a forest averages away overfitting". On our rare late orders, full trees averaged to 0.5939; trees with big leaves reached 0.6926. Tune the leaf size.
- Keeping `max_features="sqrt"` without looking at the number of columns: with 3 inputs it means 1 column per question, which won with small leaves and lost with big ones here.
- Using the out-of-bag score to choose for the future when the data change over time. It agreed with a random hold-out of the same months (0.6134 and 0.6080) and was 0.08 below the next months.
- Reading the OOB accuracy of a rare class: 0.9337 was exactly "always on time".
- Thinking that more trees overfit. They converge; they only cost time.
- Thinking that averaging fixes a change in the world. All the trees learned the far-is-late lesson; in August the forest ranked backwards (0.3669).
- Comparing our forest with scikit-learn's tree by tree: different random numbers give different trees; compare scores.
- Seeding one shared generator for all trees and then growing them in parallel: the result depends on the order in which processes draw. One seed per tree.
- Starting worker processes in a way that imports heavy libraries again for every pool (16.03 s against 1.68 s), or sending the data with every task instead of once per worker.
- Counting Leo's list in table order on a model with tied scores: with one tree, 281 against a fair 201.5.

### Read more

- Leo Breiman, [*Random Forests*](https://www.stat.berkeley.edu/~breiman/randomforest2001.pdf), Machine Learning 45, 5–32 (2001): the forest, the out-of-bag estimates (section 3.1), and the bound that ties the error to the strength of the trees and their correlation (Theorem 2.3). The link is the author's copy.
- Leo Breiman, *Bagging Predictors*, Machine Learning 24, 123–140 (1996): bagging, and why unstable models gain the most from it.
- scikit-learn documentation, [*Ensembles: Random forests*](https://scikit-learn.org/stable/modules/ensemble.html) (the parameters, averaging instead of voting) and [*RandomForestClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.RandomForestClassifier.html) (`max_features`, `oob_score`, `max_samples`); the example [*OOB Errors for Random Forests*](https://scikit-learn.org/stable/auto_examples/ensemble/plot_ensemble_oob.html).
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (2nd edition, Springer, 2009), section 8.7 (bagging) and chapter 15 (random forests, the variance of an average, out-of-bag samples). Free on the authors' page.
- Wikipedia, [*Random forest*](https://en.wikipedia.org/wiki/Random_forest) and [*Bootstrap aggregating*](https://en.wikipedia.org/wiki/Bootstrap_aggregating); for the summer of 2018, [*2018 Brazil truck drivers' strike*](https://en.wikipedia.org/wiki/2018_Brazil_truck_drivers%27_strike).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/144-a-forest-of-random-trees/`](../../gym/144-a-forest-of-random-trees/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/tree/forest.py`](../../src/scratch/tree/forest.py) (`src/scratch/` is the project's library of ideas built by hand; `tree/` holds this phase's trees, next to `split.py` and `tree.py` of the two earlier pages).

### 1. Fill the four gaps (5 min)

Open [`gym/144-a-forest-of-random-trees/task.py`](../../gym/144-a-forest-of-random-trees/task.py). Its top explains every word: a **bootstrap sample**, **out of bag**, `max_features`, a random generator (`rng`) and `np.bincount` (it counts how often each number appears). It imports the finished tree of 'Grow the tree, then stop it', so the recursion and the brakes are done for you. Four places are marked `# YOUR CODE`:

1. **`bootstrap_rows()`**: theory part 3: draw n row numbers with replacement (`rng.integers`), then mark the rows drawn zero times. Two lines.
2. **`RandomColumnsTree._find_split()`**: theory part 4: draw `max_features` different columns for this node (`self.rng.choice(..., replace=False)`). One line; the loop that keeps the best question is given.
3. **`Forest.predict_late()`**: theory part 2: the average of the trees' chances of late. One line.
4. **`Forest.oob_late()`**: theory part 5: for each tree, add its chances for its out-of-bag rows only, and count one more tree for them. Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/144-a-forest-of-random-trees
```

Before you write anything: `8 failed`. The tests check the bootstrap (exactly the rows never drawn are out of bag, about 37% of them), that one random column per question gives first questions about all three columns while three columns always ask the best one, that the forest's chance is the average of its trees and its two columns sum to 1, that the out-of-bag chance of a row averages exactly the trees that never drew it, that the same seed grows the same forest, and that your forest's AUC and out-of-bag AUC are within 0.02 of **scikit-learn**'s `RandomForestClassifier` with the same settings (the random draws differ, so the forests are not identical). When you see `8 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your forest on the shop (1 min)

```bash
uv run python gym/144-a-forest-of-random-trees/task.py
```

It draws the bootstrap sample of the eight orders, then grows 50 trees (one random column per question, `min_samples_leaf=800`) on the 57,317 fit orders. What it printed on our server with the solution, in about 8 seconds:

```
eight orders  drawn G F E C C A A A, out of bag B D H
the shop      57,317 fit orders, 20,550 validation orders (March to May)
  one tree of the forest:   validation AUC 0.6430
  the forest of 50 trees:   validation AUC 0.6849
  out of bag (fit orders):  AUC 0.6278 on 100.00% of the rows
```

The same sample as theory part 3. One tree alone scores 0.6430, the forest 0.6849; the out-of-bag AUC is lower than the validation AUC, the gap of theory part 5. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`forest_lab.py`](../../labs/144-a-forest-of-random-trees/forest_lab.py) uses the finished `src/scratch/tree/forest.py`, so it works before you fill your gaps. It takes about **12 minutes** and uses up to 16 processes: start it, and read its top while it runs (it lists the parts and explains every word), or read the output we saved in [`results.md`](../../labs/144-a-forest-of-random-trees/results.md). `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` keep NumPy and scikit-learn on one thread per process, so that the timings say how many processes or threads were used:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/144-a-forest-of-random-trees/forest_lab.py
```

What it printed on our server (parts shortened):

```
1. Remove 1% of the fit orders at random (20 times) and grow again
   full tree     validation: chance of late moved by 0.0495 on average (largest 0.0615); AUC 0.5149 to 0.5247
   forest, 100 full trees, max_features=1: 1% removed (5 times) moved the chance of late by 0.0225 on average
2. max_features x min_samples_leaf, 100 trees each (validation months)
   chosen (highest validation AUC): {'max_features': 3, 'min_samples_leaf': 3200}, AUC 0.6926
   the out-of-bag AUC would have chosen max_features=1, min_samples_leaf=200 (OOB 0.6355, validation 0.6812)
3. From 1 to 200 trees: validation AUC, accuracy, Leo's list, out-of-bag AUC
   chosen settings on 80% of the fit orders (45,913): OOB AUC 0.6134, random 20% hold-out of the same months (11,404) 0.6080, validation months 0.6923
4. On the validation months: the chosen forest, the depth-5 tree, the course's model
   forest - tree    : AUC +0.0052, 95% paired bootstrap range -0.0016 to +0.0121 (1,000 draws, seed 0)
5. Against scikit-learn's RandomForestClassifier (100 trees, seed 0)
     chosen     ours, 16 process(es) (fork)       1.68 s
     chosen     scikit-learn, n_jobs= 1 (threads)     3.24 s
6. The exam, once: retrained on every order before 1 June 2018
   forest {'max_features': 3, 'min_samples_leaf': 3200} exam AUC 0.507119  Leo's list fair   70.0 (table order 70)
   logistic regression (course)                         exam AUC 0.734282  Leo's list fair   76.0 (table order 76)
7. A regression forest: the days from purchase to arrival
   forest max_features=1.0  min_samples_leaf=200  validation RMSE 8.382, OOB R^2 0.1897
```

What to look at:

- **Part 0:** the bootstrap sample of eight orders and (1 − 1/n)^n.
- **Part 1:** where a tree first changes when 1% of the orders go, and how much a tree and a forest move.
- **Part 2:** the grid of `max_features` and `min_samples_leaf`, with the strength of one tree and ρ.
- **Part 3:** trees from 1 to 200; the out-of-bag score against a hold-out and against validation.
- **Part 4:** the choice, with its bootstrap ranges.
- **Part 5:** our forest against scikit-learn's, scores and seconds.
- **Part 6:** the one look at the exam, then the diagnosis: by number of trees, by month, near and far, and the months of 2017 and 2018.
- **Part 7:** the regression forest.

We ran the script twice: every number both runs printed was the same, except the timings.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_tree_forest.py
```

[`tests/test_scratch_tree_forest.py`](../../tests/test_scratch_tree_forest.py) checks what can be checked exactly: the out-of-bag rows of every tree are the rows it never drew, about 37% of them; the out-of-bag prediction of a row is the average over exactly the trees that never drew it, and a row drawn by every tree has none (NaN); the same seed grows the same forest, also in two processes; `predict_proba` has one column per class and every row sums to 1, even when a bootstrap sample misses a rare class; with every column and no bootstrap, a tree of the forest is exactly the tree of `tree.py`. And what can only be compared with a tolerance: the AUC, the accuracy and the out-of-bag scores against **scikit-learn**'s `RandomForestClassifier` (1, 2 and 3 columns, made-up orders with holes) and the R² against `RandomForestRegressor`, within 0.015 to 0.02. On ours: `25 passed` in about 50 seconds.

The module is NumPy only. Use it like this:

```python
from scratch.tree.forest import ClassificationForest, RegressionForest

forest = ClassificationForest(
    n_estimators=100,
    max_features=3,
    min_samples_leaf=3200,
    oob_score=True,
    random_state=0,
    n_jobs=16,
).fit(X, y)  # X: one row per order, NaN allowed
p = forest.predict_proba(X_new)[:, 1]  # the chance of late of each new order
oob = forest.oob_decision_function_[:, 1]  # each training order, from the trees that never saw it
per_tree = forest.tree_outputs(X_new)  # (trees, rows, classes): look inside the average
days = RegressionForest(n_estimators=100, min_samples_leaf=200, random_state=0).fit(
    X, delivery_days
)
```

### What you built

- A forest written by you: the bootstrap, random columns at every question, the average and the out-of-bag chances: [`gym/144-a-forest-of-random-trees/task.py`](../../gym/144-a-forest-of-random-trees/task.py)
- The finished module in the library of ideas built by hand: `ClassificationForest` and `RegressionForest` (`max_features` in all of scikit-learn's forms, the brakes of the tree, `oob_score`, `oob_decision_function_`, `oob_prediction_`, `estimators_samples_`, `tree_outputs()`, one seed per tree, `n_jobs` processes and `start_method`), and `RandomColumnsTree`, the tree of 'Grow the tree, then stop it' with one method replaced: [`src/scratch/tree/forest.py`](../../src/scratch/tree/forest.py), with tests against scikit-learn in [`tests/test_scratch_tree_forest.py`](../../tests/test_scratch_tree_forest.py)
- A lab that measures instability, chooses the forest on validation, compares the out-of-bag score with a hold-out, races scikit-learn, opens the exam once and looks for the cause of the summer: [`labs/144-a-forest-of-random-trees/forest_lab.py`](../../labs/144-a-forest-of-random-trees/forest_lab.py), with every number in [`results.md`](../../labs/144-a-forest-of-random-trees/results.md)
- An answer for Noor: "Yes, a crowd of trees is steadier: when 1% of the orders change, one full tree's chances move by 5 points, a forest's by about 2, and a forest of short trees hardly at all. Its self-grade, the out-of-bag score, is honest for orders like the ones it learned from, but it said 0.61 where the next months said 0.69, so it does not replace a later test. And no, it would not have saved the summer: it lost it worse than the single tree (0.51 against our model's 0.73), because all hundred trees learned that far parcels are the late ones, and in the summer, with shorter promises for near orders, the near parcels became the late ones. Averaging many copies of the same lesson cannot unlearn it. We keep the current model."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **bootstrap sample** is n rows drawn at random with replacement from n rows; **out of bag** are the rows a tree never drew; `max_features` is how many columns a node may look at; **ρ** (rho) is how alike two trees' predictions are (0 = unrelated, 1 = the same); `min_samples_leaf` is the fewest training orders a leaf may keep; **AUC** is the chance that a random late order scores above a random on-time one (0.5 = a coin); the **validation months** are March to May 2018, the **exam** June to August 2018.

**1.** Each tree of the forest learns from a bootstrap sample of the 57,317 fit orders. About what share of the orders does one tree never see, and why?

- A. About 37%: an order is missed by one draw with chance (1 − 1/n), by all n draws with chance (1 − 1/n)^n, which is 0.3679 for n = 57,317 (close to 1/e)
- B. About 50%, because each order is drawn or not, like a coin
- C. None: a bootstrap sample holds every order once, in a new order
- D. About 63%, the share that is drawn

**Your answer:**

**2.** What is the out-of-bag prediction of a fit order in a forest of 100 trees?

- A. The prediction of the whole forest for that order
- B. The average of the chances of late given by only the trees that never drew that order, about 37 of the 100
- C. The prediction of the one tree that saw the order most often
- D. The order's own label

**Your answer:**

**3.** The same forest scored an out-of-bag AUC of 0.6134, 0.6080 on a random 20% hold-out of the same months, and 0.6923 on March to May. What does that show?

- A. The out-of-bag AUC has a bug, because it differs from the validation AUC
- B. The out-of-bag score is an honest estimate for new orders like the training orders (it agrees with the hold-out), but not for later months, which differ: for data that change over time it does not replace a later validation period
- C. The hold-out is wrong, because it is smaller
- D. The validation months must be leaking labels into the forest

**Your answer:**

**4.** With our three inputs, scikit-learn's default `max_features="sqrt"` gives 1. What does a node of such a tree do, and what did it change in the forest (trees with `min_samples_leaf=800`)?

- A. The tree uses only the first column everywhere
- B. The forest uses one tree only
- C. Every node draws one column at random and asks its best question about it, so only 35% of the trees start with the distance: the trees are less alike (ρ 0.604 against 0.789 with all columns) but each one is weaker (0.6425 against 0.6550)
- D. Every node asks one question about all three columns at once

**Your answer:**

**5.** One tree's prediction has variance σ² = 1 (in some unit), two trees are correlated with ρ = 0.6, and the forest averages B = 100 trees. What is the variance of the forest's prediction, ρσ² + (1 − ρ)σ² ÷ B?

- A. 0.01
- B. 0.6
- C. 0.604
- D. 1

**Your answer:**

**6.** As trees were added from 1 to 200, what happened to the forest's validation AUC (full trees: 0.5196, 0.5650, 0.5894, 0.5939 at 1, 10, 100, 200 trees)?

- A. It rose and then fell, like the depth curve of a single tree, so the number of trees must be chosen like a depth
- B. It stayed the same, because every tree is the same
- C. It fell, because more trees learn more noise
- D. It rose and leveled off: more trees do not overfit, the average settles towards a limit, and after a point extra trees only cost time

**Your answer:**

**7.** The chosen forest had an accuracy of 0.8989 on the validation months whatever the number of trees, and its out-of-bag accuracy was 0.9337. Why do these numbers say nothing about the forest?

- A. Because accuracy can only be computed for one tree
- B. Because the forest was trained on the wrong orders
- C. Because accuracy is always 0.9 for forests
- D. Because no order gets a chance of late above 0.5, so the forest says "on time" for every order, and those are exactly the shares of on-time orders (0.8989 and 0.9337): with rare late orders, score with AUC and Leo's list

**Your answer:**

**8.** 100 full trees (scikit-learn's default settings) averaged to a validation AUC of 0.5894; 100 trees with `min_samples_leaf=3200` reached 0.6926. Why did averaging not make the full trees as good?

- A. Averaging removes the noise of each tree but cannot add the signal each tree lacks: a full tree's leaves hold one or two orders and say 0% or 100% late, so each tree alone was nearly a coin (0.5157); bigger leaves make each tree stronger
- B. Because full trees cannot be averaged
- C. Because 100 trees are too few: with 1,000 full trees the forest would reach 0.69
- D. Because full trees use fewer columns

**Your answer:**

**9.** On the exam, the chosen forest scored 0.5071 against the logistic regression's 0.734282; with 1 tree 0.4827, with 100 trees 0.5071; in August 0.3669. Why did averaging many trees not help?

- A. Every tree learned the same lesson from the same past (far orders are late about twice as often), and in the summer it turned around (far 2.43%, near 5.92%): averaging removes the differences between trees, not the error they all share
- B. Because 100 trees are too few for the summer
- C. Because the exam was computed on the wrong orders
- D. Because the forest should have been chosen on the exam

**Your answer:**

**10.** Our forest and scikit-learn's, with the same settings (`min_samples_leaf=3200`, all columns), scored 0.6926 and 0.6925 on validation, but their trees had 13 and 8 leaves on average. Why the difference in leaves?

- A. scikit-learn has a bug in `min_samples_leaf`
- B. scikit-learn gives each drawn order a weight (how many times it was drawn) and counts distinct orders for `min_samples_leaf`, while ours copies the drawn rows and counts the copies, so our leaves may hold fewer distinct orders and our trees are a little bigger
- C. Our trees look at fewer columns
- D. scikit-learn prunes its trees after growing them

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Bagging:** training each model on its own bootstrap sample (rows drawn with replacement) and averaging them.
- **Random forest:** bagged decision trees that also draw a random few columns at every split.
- **Out-of-bag (OOB):** the rows a tree never drew; the OOB error scores each training row with only the trees that never saw it.

### Machine learning engineering

**1. How does a random forest work, and what is the out-of-bag error?**

*Bootstrap rows, random columns per split, deep trees, averaging; the 37%; the free estimate and its limits.*

**2. Why does a random forest reduce variance but not bias?**

*The variance of an average with correlation; what the trees share stays.*

**3. What does `max_features` do, and how would you choose it?**

*Strength against correlation; the defaults; with few columns; choose on validation.*

**4. Can a random forest overfit? Does adding trees make it overfit?**

*Trees converge; the trees themselves can overfit; leaf size; when the data change.*

**5. When would you not trust the out-of-bag score?**

*Time, groups, duplicates, small forests, the metric.*

**6. How would you make training a random forest faster?**

*Trees are independent: processes or threads, data sent once, seeds per tree; histogram-based libraries.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 126 | Random forest: bagging, and the out-of-bag estimate | Theory parts 2 to 6, and the model answers of interview questions 1, 2 and 5 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 144 | [A forest of random trees](phase-13-trees-and-boosting/144-a-forest-of-random-trees.md) | Scratch | 7/10 | 9/10 | 2027-07-09 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 144 · A forest of random trees | Random forest by hand (scratch.tree.forest) on the late-delivery orders: fit before March 2018, choose on March-May, exam once | 100 trees, 3 columns, min_samples_leaf=3200 (chosen on validation): validation AUC 0.6926 vs depth-5 tree 0.6874 (range holds 0) vs logistic 0.6604; exam AUC 0.5071 vs logistic 0.7343, Leo's list 70.0 vs 76 | 1% of orders removed: full tree moves 0.0495, forest of 100 full trees 0.0225; OOB AUC 0.6134 vs random hold-out 0.6080 vs validation 0.6923; ours 1.68 s with 16 processes vs scikit-learn 0.52 s with 16 threads | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/144-a-forest-of-random-trees/forest_lab.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 144: a forest of random trees"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Grow the tree, then stop it', theory part 8: "All orders start at node 0; each NumPy step moves every order not yet in a leaf one level down", and `apply()` returns the leaf of each row. This page's forest calls the same tree, and boosting will use `apply()` to rewrite the leaves.
*Why not the others:* A: that is `predict_proba()`, which reads the leaf that `apply()` found. C: pruning is `pruned(alpha)`. D: the best question is `split.py`'s `best_split()`.

**2. B.** Taught in 'Grow the tree, then stop it', theory part 4: "On the right, the fit AUC climbs to 1 while the validation AUC falls back to a coin (high variance)." A deep tree changes with every set of training orders, the instability that this page's forest averages away.
*Why not the others:* A: high bias is the left side of the curve, the trees too simple to follow the pattern. C: the trees on the right have thousands of leaves. D: an AUC of 1.0000 on the orders a model learned from is the alarm, not the proof.

**3. D.** Taught in 'Grow the tree, then stop it', theory part 4: the fair count is "the average over a random order of the tied orders". The 6 orders above the cut are all called (2 late); 4 calls are left for 20 tied orders, of which a quarter are late, so 4 × 5 ÷ 20 = 1 more: 3 in all. This page counts Leo's list this way for every forest.
*Why not the others:* A: tied orders are called too; only the 4 places left are shared among them. B: the 4 calls go to tied orders at random, and only a quarter of those are late. C: only 4 of the 20 tied orders get a call.

**4. C.** Taught in 'Grow the tree, then stop it', theory part 8: "when two questions have exactly the same gain, scikit-learn may take the other one (it visits the columns in a random order ...)", while `split.py` keeps the first candidate, the first column (its `best_split()`: "Two columns with exactly the same gain: the first column wins"). This page's forest visits the columns in a random order on purpose, at every node.
*Why not the others:* A: the threshold plays no part in breaking a tie between columns. B: a tie still gives a good question; the node is split. D: it is the other way round.

**5. D.** Taught in 'A decision tree: the best question', theory part 2: the Gini impurity is "the chance that two orders drawn at random from a group disagree"; for (3, 1), 1 − (0.75² + 0.25²) = 0.375. Every tree of this page's forest chooses its questions with it.
*Why not the others:* A: the share of late orders is p for one class, not the impurity. B: that is the entropy in bits. C: the gap between classes is not Gini.

**6. B.** Taught in 'Drill: trees level by level', theory part 2: "The tool is a queue: first in, first out, like the line at a shop's checkout." This page's lab walks two trees together with a queue to find the first level where they ask different questions.
*Why not the others:* A: a stack goes deep along one branch first, the depth-first walk. C: the nodes are visited by place in the tree, not by value. D: a tree has no cycles, so no node is found twice; a set would also lose the order.

**7. A.** Taught in 'Is the difference real?', theory part 5: when the paired range "holds 0", the change is not shown to be better ("neither" was +3 cases with a range of −0.06 to +0.18). This page finds the same for the forest against the depth-5 tree: −0.0016 to +0.0121.
*Why not the others:* B: a range is read as a whole; most of it above 0 is not enough. C: starting below 0 does not show the new model is worse either. D: the measured difference is not 0; the data only cannot exclude 0.

**8. D.** Taught in 'Threads, processes and async', theory part 3: every task is pickled and sent to the worker, and "the function travels by its name, so it must be defined at the top level of a module". This page's forest sends `_grow_tree`, defined at the top of `forest.py`, to its worker processes.
*Why not the others:* A: tasks have arguments (here the seed and the settings), pickled with the function's name. B: speed is not the reason; a nested function cannot be found by name. C: the code is not copied; the worker imports the module.

**9. C.** Taught in 'Logistic regression by hand', theory part 2: the sigmoid squeezes the score into a probability and only rises as z grows. With a positive weight, a longer distance always raises z and so the chance, over the whole range. A tree can go up and down; this page's summer shows why that matters.
*Why not the others:* A: a weighted sum through the sigmoid cannot change direction. B: a jump at a threshold is how a tree answers, not a logistic regression. D: with a positive weight the chance rises.

**10. A.** Taught in 'Randomness you can repeat', theory part 7: "Where it stopped depends on the order of the last few thousand steps. Seed 22 caught 63, seed 21 caught 168: ... with the same code and the same data." This page gives every tree its own seed, so that the forest's randomness is repeatable, and measures how much of a forest's movement is its own randomness.
*Why not the others:* B: keeping the best seed keeps its luck; the mean over 30 seeds was 81. C: the data were the same. D: training with chance in it is expected to move with the seed; that is why the seed is fixed and reported.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 3: P(never drawn) = (1 − 1/n)^n: 0.3436 for 8 orders, 0.3679 for 57,317, approaching 1/e. In the lab, the 200 trees each left out 0.3677 of the fit orders on average; Breiman: "about one-third of the instances are left out".
*Why not the others:* B: each order is drawn by any of n draws, not by one coin flip; the chance of being missed by all of them is 0.37. C: that would be a shuffle; a bootstrap draws with replacement, so some orders repeat and some are missing. D: 63% is the share a tree does see.

**2. B.** Theory part 5: OOB prediction(i) = the average over the trees in S_i, the trees that never drew order i. Each order is out of bag for about 37 of 100 trees, so its OOB prediction comes from about 37 trees that treat it as a new order.
*Why not the others:* A: the whole forest includes the trees that learned from the order; that would be a training score. C: no single tree is chosen; and a tree that saw the order is exactly the one to leave out. D: the label is what the prediction is scored against.

**3. B.** Theory part 5: the OOB AUC and a random hold-out of the same months agree (0.6134 and 0.6080), because both ask "how good on new orders like these?". March to May is a later period that was easier to rank; the OOB score cannot know that. Choosing by OOB AUC would also have picked other settings (`max_features=1`, `min_samples_leaf=200`).
*Why not the others:* A: two honest estimates of two different questions can differ; the hold-out shows the OOB number is right for its question. C: 11,404 orders measure an AUC well, and it agrees with the OOB score. D: the validation months were never shown to the forest; the gap is a change in time.

**4. C.** Theory part 4: with `max_features=1`, each node draws one column and asks the best question about it. Lab part 2, `min_samples_leaf=800`: 35% of the roots on the distance (against 100% with all columns), ρ 0.604 against 0.789, one tree 0.6425 against 0.6550, the forest 0.6888 against 0.6831.
*Why not the others:* A: the column is drawn again at every node, so all three columns are used. B: the forest still has 100 trees. D: a node asks about one column; `max_features` limits which columns it may consider.

**5. C.** Theory part 2: 0.6 × 1 + (1 − 0.6) × 1 ÷ 100 = 0.6 + 0.004 = 0.604. The part ρσ² = 0.6 stays whatever B is; only the part 0.4 is divided by 100.
*Why not the others:* A: 0.01 = σ² ÷ B would hold only for trees that are not correlated at all (ρ = 0). B: 0.6 is the limit with endless trees, not 100. D: 1 would mean averaging helps not at all, the case ρ = 1.

**6. D.** Theory part 6: 0.5196 → 0.5650 → 0.5894 → 0.5939, rising and leveling off; the chosen kind of trees was flat from 20 trees on. Breiman: the error "converges a.s. to a limit as the number of trees in the forest becomes large".
*Why not the others:* A: that is the curve of the depth of one tree; the number of trees does not overfit. B: the trees differ (bootstrap and random columns); that is why the average moves at first. C: each new tree is one more draw of the same kind; the average gets steadier, not noisier.

**7. D.** Theory parts 5 and 6: the forest's chances of late stay below 0.5, so at the 0.5 line it says "on time" for every order; its accuracy is the share of on-time orders, 0.8989 on validation and 0.9337 on its training orders, the same as always saying "on time". AUC and Leo's list look at the ranking instead.
*Why not the others:* A: accuracy can be computed for any model. B: the orders were right; the measure is the problem. C: it depends on the share of the majority class, not on forests.

**8. A.** Theory part 6: averaging removes what differs between the trees, the noise; it keeps what they share. Full trees, each nearly a coin (0.5157 on average alone), averaged to 0.5894; trees with leaves of 3,200 orders were stronger alone (0.6739) and the forest reached 0.6926.
*Why not the others:* B: they were averaged; that is the 0.5894. C: 200 trees reached 0.5939 and the curve was leveling off; more trees will not add the missing signal. D: both forests had the same choices of columns available; the difference is the leaf size.

**9. A.** Theory part 8: the trees agree about the old pattern (far orders late 8.80%, near 4.25% in training) and the summer reversed it (far 2.43%, near 5.92%; the forest still predicted 10.11% and 4.51%). The common part ρσ² of part 2, here a shared mistake, stays in the average; from 1 to 100 trees the exam AUC barely moved.
*Why not the others:* B: from 20 to 100 trees nothing changed; more trees average the same lesson. C: the same exam orders gave the logistic regression 0.734282. D: choosing on the exam would destroy the last honest measurement.

**10. B.** Theory part 7: scikit-learn implements the bootstrap with weights and counts distinct samples in `min_samples_leaf`; we copy the drawn rows, so 3,200 rows in a leaf can be fewer distinct orders, and our trees grow a few more leaves. The impurities and gains are the same; the scores agree (0.6926 and 0.6925).
*Why not the others:* A: both are correct; they count different things. C: both used all three columns. D: neither prunes; `ccp_alpha` is 0 in both.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How does a random forest work, and what is the out-of-bag error?

- **Ensemble of decision trees** (Breiman, 2001). Each tree is grown on a **bootstrap sample** (n rows drawn with replacement) and, at every split, considers only a random subset of **`max_features`** columns. Trees are usually grown deep (scikit-learn's default: no depth limit, `min_samples_leaf=1`).
- **Prediction:** classification averages the trees' class probabilities (scikit-learn; Breiman's paper used a majority vote); regression averages the trees' means.
- **Why it works:** deep trees have low bias and high variance; averaging B trees with pairwise correlation ρ leaves variance ρσ² + (1 − ρ)σ²/B. Bootstrap and random features lower ρ; the price is weaker individual trees (Breiman's **strength vs correlation**).
- **Out-of-bag:** each row is left out of a bootstrap sample with probability (1 − 1/n)^n ≈ 1/e ≈ 0.368. The **OOB prediction** of a training row averages only the trees that did not see it (about 37 of 100); the **OOB error** (1 − OOB accuracy, or 1 − R²) estimates the error on unseen rows from the same distribution, for free, without a separate validation set (`oob_score=True`, `oob_decision_function_`).
- **Ours:** OOB AUC 0.6134 against a random hold-out of the same months 0.6080 (agree), but validation months 0.6923 (time shift). So OOB replaces a random split, not a time-based validation.
- **Settings that matter:** leaf size or depth (on our rare late orders full trees averaged to 0.5939, leaves of 3,200 to 0.6926), `max_features`, number of trees (more only costs time).

#### 2. Why does a random forest reduce variance but not bias?

- Each tree is one draw of a random function of the data; the forest is their average. **Bias** of the average = bias of one tree (the expected tree): averaging does not change what the trees get wrong on average.
- **Variance** of the average = ρσ² + (1 − ρ)σ²/B: the second part vanishes as B grows, the first part stays. Hence low-bias, high-variance base learners (deep trees) are the right ingredients, and decorrelation (bootstrap, `max_features`) is what makes the first part small.
- **Worked:** ρ = 0.172 for our full trees with one column: the forest keeps 0.18σ²; measured, its predictions moved 45% as much as one tree's when 1% of the rows changed.
- **Consequence:** a shared error stays. On our summer exam every tree learned "far orders are late" from the past; the relation reversed; 1 tree 0.4827, 100 trees 0.5071 AUC. Bias, including bias against a changed world (**dataset shift**), needs better inputs, data or model families, not more trees. Boosting attacks bias instead ('Boosting on stumps').

#### 3. What does `max_features` do, and how would you choose it?

- The number of candidate features drawn **without replacement at each node**; the best split is searched only among them (scikit-learn continues past `max_features` if none of the drawn features is splittable).
- Small `max_features` → trees less correlated, each weaker; `max_features = p` → plain **bagging**. Defaults (scikit-learn 1.10): `"sqrt"` for classification, `1.0` for regression; for regression, scikit-learn's guide calls 0.3 "a typical default in the literature".
- **Few features:** with p = 3, "sqrt" means 1 feature per node: 35% of our roots used the dominant feature instead of 100%; ρ fell from 0.789 to 0.604; best with small leaves, worse with large leaves. Our validation picked `max_features=3`, `min_samples_leaf=3200`; the top configurations were within 0.003 AUC.
- **Choose** jointly with leaf size on a validation set that matches deployment (time-based here); OOB is a cheap proxy when rows are exchangeable.

#### 4. Can a random forest overfit? Does adding trees make it overfit?

- **Adding trees:** no. The forest's error converges as B grows (Breiman: "converges a.s. to a limit"); our validation AUC rose and leveled off (0.5196 → 0.5939 for full trees, flat from 20 trees for the chosen ones). Choose B for time and memory, by watching the OOB or validation curve flatten.
- **The trees themselves** can overfit, and the forest inherits it: on noisy, imbalanced targets, fully grown trees memorize single rows; our full-tree forest scored 0.5894 against 0.6926 with large leaves. Tune `min_samples_leaf`, `max_depth`, `max_features`, `max_samples`.
- **Training-set fit is not evidence:** a forest of deep trees fits its training rows nearly perfectly; judge on OOB or validation.
- **Overfitting to the past:** when the data drift, a forest that fits the past well can fail on the future (exam 0.5071).

#### 5. When would you not trust the out-of-bag score?

- **Time-ordered data:** OOB rows are a random sample of the same period; it ignores drift. Ours: OOB 0.6134 vs later months 0.6923 (and the exam 0.5071).
- **Groups and duplicates:** rows from the same customer, or duplicated rows, sit in and out of bag at once, leaking like a random split; use group-aware validation.
- **Few trees:** after 1 tree only 36.6% of rows have an OOB prediction, after 10 trees 99.0%; each OOB prediction averages about 0.37 × B trees, so it is noisier than the full forest's (slightly pessimistic).
- **The metric:** scikit-learn's default OOB score is accuracy, useless on rare classes (ours 0.9337 = always "on time"); score `oob_decision_function_` with AUC or a business metric.
- **Selection:** choosing many settings by OOB fits them to the training rows' OOB noise, as with any validation score; keep a final test.

#### 6. How would you make training a random forest faster?

- **Trees are independent** (embarrassingly parallel): grow them in parallel. Compiled implementations release the GIL and use threads (scikit-learn: `n_jobs`, 3.24 s → 0.52 s with 16 on our data); pure-Python ones need processes (ours: 14.14 s → 1.68 s with 16 processes).
- **Send data once** per worker (pool initializer, shared memory or fork), return small results; avoid start methods that re-import heavy modules per pool (forkserver: 16.03 s vs fork 1.68 s here).
- **Reproducibility:** one seed per tree (`SeedSequence.spawn`), so results do not depend on scheduling.
- **Less work per tree:** larger `min_samples_leaf`, `max_depth`, `max_samples` < n, fewer features per node; histogram-based split finding (binning each feature into a few hundred values first), as in LightGBM, which also has a random-forest mode (`boosting="rf"`); fewer trees once the curve is flat.

### Answers: practice

The four gaps of `gym/144-a-forest-of-random-trees/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `bootstrap_rows()`, replace the two lines `rows = np.arange(n)` and `out_of_bag = np.zeros(n, dtype=bool)` with:

```python
rows = rng.integers(0, n, size=n)
out_of_bag = np.bincount(rows, minlength=n) == 0
```

`rng.integers(0, n, size=n)` draws n whole numbers from 0 to n − 1, each one independently, so repeats happen: that is "with replacement". `np.bincount(rows, minlength=n)` counts how often each row was drawn (`minlength=n` gives a count for every row, also the last ones if nobody drew them); a count of 0 means out of bag.

**Gap 2**, in `RandomColumnsTree._find_split()`, replace `columns = np.arange(X.shape[1])` with:

```python
columns = self.rng.choice(X.shape[1], size=self.max_features, replace=False)
```

`replace=False` draws different columns. The method runs at every node, so every node draws again: that is the difference between a random forest and a tree that was given a random subset of columns once.

**Gap 3**, in `Forest.predict_late()`, replace `return np.zeros(len(X))` with:

```python
return np.mean([late_chance(tree, X) for tree in self.trees], axis=0)
```

The list holds one array of chances per tree; `axis=0` averages across the trees, one number per row.

**Gap 4**, in `Forest.oob_late()`, replace `pass` with:

```python
total[out_of_bag] += late_chance(tree, X[out_of_bag])
count[out_of_bag] += 1
```

Each tree predicts only its own out-of-bag rows, the orders it never saw. After the loop, `total / count` is each row's average over the trees that left it out; a row that every tree drew has count 0 and gets NaN (0 ÷ 0).

---

<!-- nav:start -->
**Previous:** [143 · Drill: trees level by level](143-drill-trees-level-by-level.md) · **Next:** [145 · Boosting on stumps](145-boosting-on-stumps.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 19 iterations)
<!-- nav:end -->
