# 142 · Grow the tree, then stop it

`ML` · `Scratch` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** turn the best question of 'A decision tree: the best question' into a whole tree, by asking it again and again inside each side until a rule says stop. Let it grow with no rules on the 57,317 orders bought before March 2018 and watch it learn them by heart: 6,906 leaves, 46% of them holding a single order, an AUC of 1.0000 on those orders and 0.5204, a coin, on March to May. Put on the four brakes of scikit-learn one by one (depth, rows to split, rows per leaf, least gain), then the other way, pruning: grow everything and cut the branches that buy the least, by the weakest-link rule of CART. Grow a tree for a number, the days a delivery takes. Choose every setting on the spring months, compare with the course's logistic regression honestly, open the summer exam once, and see the tree that won the spring lose the summer.

**You will learn:** recursion as the way a tree grows, with its base cases (the leaves); why a tree with no brakes reaches every training order and what that does on new orders, measured; the overfitting curve of depth, read with the bias and variance of 'Overfitting, bias and variance'; the four brakes, what each one limits and how scikit-learn defines each (with the weighted gain of `min_impurity_decrease`, worked); why stopping early can be shortsighted; cost-complexity pruning, its formula read out loud, the weakest link worked by hand on eight orders, the path of alphas and how to choose one on validation; a regression tree, which predicts the mean of a leaf, against the average and the straight line of 'Linear regression in one formula'; why the finished code stores a tree as arrays in preorder and the gym task as node objects; why Leo's list needs care with ties when a model gives many orders the same score; what our tree does with missing values; why our tree and scikit-learn's can differ by an exact tie; the speed of our code against scikit-learn's; and the answer to "how do you stop a decision tree from overfitting?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Decision tree, split, node, leaf:** a model that predicts with a chain of yes/no questions; a **split** is one question "is this column ≤ this threshold?" (yes goes left); a **node** is a place where a question is asked, the **root** is the first one, and a **leaf** asks nothing and predicts from the training orders that ended there ('A decision tree: the best question').
- **Impurity, gain:** how mixed a group is (0 = every order has the same label); the **Gini impurity** is 1 − Σ p², with p the share of each class; the **gain** of a question is the impurity before it minus the impurity of the two sides weighted by their share of the rows ('A decision tree: the best question').
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs: `distance_km`, `weight_kg` and `promised_days`. Here, as in 'Track every experiment', the trees learn from the **fit orders** (bought before 1 March 2018, 57,317), every choice is made on the **validation months** (March to May 2018, 20,550 orders) and the **exam** (June to August 2018, 18,603 orders) is opened once at the end.
- **AUC:** ROC-AUC, the chance that a random late order gets a higher score than a random on-time order: 0.5 is a coin, 1 is perfect ('ROC-AUC by hand').
- **Leo's list:** the riskiest 5% of the orders, whom Leo's support team calls before the parcel is late; "caught" is how many of them really were late. On the validation months that is 1,028 calls, on the exam 930 ('The threshold is a business decision').
- **Recursion:** a function that calls itself on a smaller input, like Russian dolls; it stops at a **base case**, a smallest case that needs no more calls ('Drill: did you mean? Edit distance').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests (small functions that check that code gives the right answers); scikit-learn is the well-known library of ready-made models, here the reference our code must agree with.

> **From Leo, head of customer support:** Someone showed me a tree that put every one of last year's orders in the right box, late or on time, and wants my team to call from its list from Monday. My team can call one order in twenty, and those calls must find the parcels that will really be late next month, not the ones that were late last year. Show me how big a tree should be, who decides that, and whether it finds more late parcels than the model we use now.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your tree on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'A decision tree: the best question', whose best question this page asks again and again (what a leaf predicts, missing values, scaling, the regression tree); two from 'Overfitting, bias and variance' (the alarm of a too-low training error, and variance); one from 'ROC-AUC by hand' (how AUC counts tied scores, which trees produce in crowds); one from 'Regularization: L1 and L2' (a price that limits a model, the idea of pruning); one from 'Drill: did you mean? Edit distance' (recursion and its limit); and one from 'Losses: how a model is punished' (what number a loss makes you predict, as a regression tree's leaf does). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 142` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **label** is the true answer of an order (1 = late, 0 = on time); the **validation months** are March to May 2018, set aside from the training period to choose on; the **exam** is the 18,603 orders of June to August 2018.

**1.** *(review: 'A decision tree: the best question')* A leaf of a tree holds 21,787 training orders, 925 of them late. What does the tree predict for a new order that ends in this leaf?

- A. Late, because the leaf has late orders in it
- B. A chance of 925 ÷ 77,867, the leaf's late orders divided by all the training orders
- C. A chance of late of 925 ÷ 21,787 = 4.25%, and "on time" as a yes/no answer, because on time is the larger class of the leaf
- D. The label of the order nearest to it in the leaf

**Your answer:**

**2.** *(review: 'A decision tree: the best question')* A column had no missing value at all in the training orders, so no question was ever tried with holes. A new order arrives without that value. Where does scikit-learn 1.10's tree (and our `split.py`) send it at a question on that column?

- A. It refuses to predict and raises an error
- B. To the side of the question that had more training orders
- C. Always to the left, as if the value were 0
- D. To a third branch reserved for missing values

**Your answer:**

**3.** *(review: 'A decision tree: the best question')* Why does a decision tree need no scaling of its inputs (no `StandardScaler`)?

- A. Because the tree scales the inputs itself before every question
- B. Because trees only work with whole numbers
- C. Because a question only cares about the order of the values: kilometers or miles, squared or not, the same training orders fall on each side, so the tree asks the same questions with other threshold numbers
- D. Because a tree uses only one input

**Your answer:**

**4.** *(review: 'A decision tree: the best question')* A tree can also predict a number, such as the days of a delivery. Three orders in a group took 2, 4 and 9 days. What is the group's impurity, and what does a leaf with these three orders predict?

- A. Impurity 7 days (the largest minus the smallest), prediction 4 days (the middle one)
- B. Impurity 8.67, the variance: the average squared distance from the mean 5, (9 + 1 + 16) ÷ 3; prediction 5 days, the mean
- C. Impurity 0.5, the Gini of the three numbers; prediction 9 days, the largest
- D. Impurity 15, the sum; prediction 5 days

**Your answer:**

**5.** *(review: 'Overfitting, bias and variance')* On the made-up wave of that page, the polynomial of degree 15 reached a training MSE (mean squared error) of 0.0125, while the noise in the data had a variance of 0.09, the smallest error any model can reach on fresh points. What does a training error below that floor tell you?

- A. That the model is excellent and should be used
- B. That the noise was measured wrongly
- C. That the model has too little capacity
- D. That the model has learned the noise of its own training points: overfitting, and its error on new points will be much higher (it was 0.4768)

**Your answer:**

**6.** *(review: 'Overfitting, bias and variance')* On a dartboard, which player shows high **variance** in the sense of that page?

- A. One whose darts land all around the bullseye, in the middle on average but scattered: each training set gives a quite different model
- B. One whose darts all land close together, to the left of the bullseye
- C. One who always hits the bullseye
- D. One who throws fewer darts than the others

**Your answer:**

**7.** *(review: 'ROC-AUC by hand')* ROC-AUC can be computed from every pair of one late and one on-time order. How does it count a pair in which both orders got exactly the same score?

- A. As half a win: AUC = (pairs won by the late order + ½ × tied pairs) ÷ all pairs
- B. As a full win for the late order
- C. As a loss, because the model did not separate them
- D. It leaves the pair out of the count

**Your answer:**

**8.** *(review: 'Regularization: L1 and L2')* The loss of a regularized line is MSE + λ × price(w), with price(w) the sum of the squared weights (ridge). What happens as λ (lambda) grows very large, and how is λ chosen?

- A. The weights grow, and λ is chosen as large as possible
- B. Every weight is pushed towards 0, the model has less freedom, and with a huge λ the line becomes flat at the training average (13.49 days); λ is chosen on a month inside the training period, and the test is opened once
- C. Nothing changes, because λ only affects the bias
- D. The line fits the training orders better; λ is chosen on the test

**Your answer:**

**9.** *(review: 'Drill: did you mean? Edit distance')* A recursive function calls itself on smaller and smaller inputs. In Python, what happens when the chain of calls waiting for their answers becomes very long?

- A. Python stops it at about 1,000 waiting calls by default (`sys.getrecursionlimit()`) with a `RecursionError`; the memo version of the edit distance worked for two words of 450 letters and failed at 500
- B. Nothing: Python can wait for any number of calls
- C. Python turns the recursion into a loop on its own
- D. Python runs the waiting calls in parallel on several processors

**Your answer:**

**10.** *(review: 'Losses: how a model is punished')* Ten delivery fees; one of them is typed wrong as 200 reais. The mean of the fees jumps from 15.66 to 32.42, the median does not move. If a model must predict one number for the whole group, which number does each loss choose?

- A. Both losses choose the mean
- B. Both losses choose the median
- C. The squared error chooses the median, the absolute error the mean
- D. The squared error chooses the mean, the absolute error the median: the loss chooses what you predict

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

A tree grown by recursion, a tree that learns by heart, four brakes, pruning by the weakest link, a tree for a number, how the tree is stored, and an honest comparison with the course's model. Every new word is explained the first time it appears. Every number about the shop comes from [`grow_and_stop.py`](../../labs/142-grow-the-tree-then-stop-it/grow_and_stop.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/142-grow-the-tree-then-stop-it/results.md).

### 1. From one question to a whole tree: recursion

'A decision tree: the best question' found the one question that separates late from on-time orders best: on the 57,317 fit orders, "is the distance at most 259.9 km?". It splits the orders in two groups. Now ask the same thing **inside each group**: the best question for the near orders, the best question for the far orders, and so on. Each answer splits a group again, until a rule says "stop here". A group that stops is a **leaf**.

This is **recursion**: the work for a group is "find its question, then do the same work for each side". In code (the gym task):

```python
def grow(X, y, brakes, depth=0):
    node = Node(...)  # what this group would predict, how many rows, how mixed
    if should_stop(len(y), depth, node.impurity, brakes):
        return node  # the base case: a leaf
    split = best_split(X, y)  # the earlier page's module
    left = split.goes_left(X)  # True/False per row
    node.left = grow(X[left], y[left], brakes, depth + 1)  # the same work, smaller
    node.right = grow(X[~left], y[~left], brakes, depth + 1)
    return node
```

The **depth** of a node is the number of questions above it (the root has depth 0); the depth of a tree is the depth of its deepest leaf. Each call works on fewer rows than its caller, and a group of one order is always a leaf, so the recursion always ends. How deep can it go? As deep as the tree: Python stops at about 1,000 waiting calls ('Drill: did you mean? Edit distance'), and our deepest tree on the shop has depth 52, far from it. (A chain-shaped tree of 100,000 nodes would break it; 'Drill: trees level by level' shows that case and the loop that avoids it.)

A tree for classes predicts with its leaves: a leaf with 61 orders, 13 of them late, gives every new order that lands there a chance of late of 13 ÷ 61 = 21.31%. It is the CART method (*Classification and Regression Trees*, Breiman, Friedman, Olshen and Stone, 1984) that scikit-learn follows: grow greedily, one best question at a time, never going back.

### 2. The eight orders, grown to the end

The eight made-up orders of the earlier page, sorted by distance, 3 of them late (lab part 0):

| Order | A | B | C | D | E | F | G | H |
|---|---|---|---|---|---|---|---|---|
| distance (km) | 80 | 150 | 230 | 400 | 520 | 700 | 1100 | 1900 |
| late | 0 | 0 | 0 | 1 | 0 | 1 | 1 | 0 |

With no rule except "a pure group stops", the tree keeps asking until every leaf holds only one label. `to_text()` draws it (the percentage is the share of late orders):

```
distance <= 315?  [8 rows, 37.50%]
├── yes: leaf  [3 rows, 0.00%]
└── no:  distance <= 1500? (missing: yes)  [5 rows, 60.00%]
    ├── yes: distance <= 610?  [4 rows, 75.00%]
    │   ├── yes: distance <= 460?  [2 rows, 50.00%]
    │   │   ├── yes: leaf  [1 rows, 100.00%]
    │   │   └── no:  leaf  [1 rows, 0.00%]
    │   └── no:  leaf  [2 rows, 100.00%]
    └── no:  leaf  [1 rows, 0.00%]
```

Five leaves, depth 4, and every training order predicted right. Look at the questions below the root: "is it at most 460 km?" separates D (late) from E (on time), two neighbors whose labels differ by chance. A new order at 450 km would be called surely late, one at 470 km surely on time. That is the tree learning the training orders by heart. ("missing: yes" means an order without a distance goes to the yes side there; at a question that never saw a missing value, it goes to the side with more training rows, the rule of the earlier page.)

### 3. Left alone, it learns the orders by heart

The same with the 57,317 fit orders and no brakes (lab part 1):

| | No brakes |
|---|---|
| Nodes (questions and leaves) | 13,811 |
| Leaves | **6,906** |
| Depth | 52 |
| Orders in the middle leaf (median) | 2 |
| Leaves that hold a single order | 46.2% |
| Leaves that are pure | 99.7% |
| Fit orders predicted right | 99.97% (always "on time" gets 93.40%) |
| AUC on the fit orders | **1.0000** |
| AUC on the validation months | **0.5204** |

Read the last two rows together. On the orders it learned from, the tree is perfect; on the next three months, it is barely better than a coin (0.5). The gap between the two is the **generalization gap** of 'Overfitting, bias and variance', and it has never been larger in this course. Almost every leaf says "0% late" or "100% late", from one or two orders: the luck of one parcel becomes a rule. It is the student who memorized last year's answers. A few fit orders stay wrong (0.03%) because some orders have exactly the same three inputs and different labels; no question can separate them.

This is **overfitting**: the tree has enough **capacity** (freedom to take different shapes) to follow every accident of the training orders. A full tree has one leaf for almost every pair of orders, so its capacity grows with the data: it is the nearest neighbor with k = 1 of 'Overfitting, bias and variance', which had a training RMSE of 0.296 days and a validation RMSE of 12.365.

### 4. The overfitting curve: how deep?

The simplest brake is **max_depth**, the deepest a leaf may be. A tree with `max_depth=3` asks at most three questions about any order and has at most 2³ = 8 leaves. Lab part 1, the same fit and validation orders:

| max_depth | Leaves | AUC fit | AUC validation | Leo's list (fair) |
|---|---|---|---|---|
| 1 | 2 | 0.5553 | 0.5917 | 128.7 |
| 2 | 4 | 0.5784 | 0.6189 | 183.2 |
| 3 | 8 | 0.6072 | 0.6482 | 210.1 |
| 4 | 16 | 0.6198 | 0.6691 | 250.4 |
| **5** | **30** | 0.6300 | **0.6874** | **277.9** |
| 6 | 53 | 0.6404 | 0.6590 | 254.8 |
| 8 | 159 | 0.6657 | 0.6469 | 260.4 |
| 10 | 403 | 0.6995 | 0.6194 | 232.2 |
| 15 | 1,683 | 0.8283 | 0.5524 | 176.4 |
| 20 | 3,561 | 0.9368 | 0.5275 | 154.0 |
| no limit (52) | 6,906 | 1.0000 | 0.5204 | 149.2 |

The same as a picture (`t` = AUC on the fit orders, `v` = on validation, `*` = both in one place):

```
    1.00 |                                                              t    t
    0.95 |                                                         t
    0.90 |
    0.85 |                                                    t
    0.80 |
    0.75 |                                               t
    0.70 |                      v                   t
    0.65 |            v    v    t    *    *    *
    0.60 |  v    *    t    t                        v    v
    0.55 |  t                                                 v    v
    0.50 |                                                              v    v
         +----------------------------------------------------------------------
            1    2    3    4    5    6    7    8    10   12   15   20   30  full
                                   max_depth
```

It is the **validation curve** of 'Overfitting, bias and variance', with depth in place of the degree of the polynomial. On the left, few leaves: both AUCs low, the tree too simple (high bias). On the right, the fit AUC climbs to 1 while the validation AUC falls back to a coin (high variance). The best validation AUC is at **depth 5**, 30 leaves: 0.6874. (The fit AUC is lower than the validation AUC on the left because the spring months were easier to rank than the months before them, the "different validation month" of that page; read the gap only where it is large.) Each level doubles the possible leaves, so each needs about twice the orders to fill them with the same number: scikit-learn's guide says "the number of samples required to populate the tree doubles for each additional level", and advises to "use `max_depth=3` as an initial tree depth".

**Leo's list and ties.** A tree gives every order of a leaf the same score. The depth-1 tree has only two scores, so the riskiest 1,028 orders are a slice of one big leaf, and which orders of that leaf make the list is decided by something else. The course's `caught_in_top()` breaks ties by the order of the table, oldest first: it caught **339** late orders for the depth-1 tree, because the first days of March happened to be bad ones. That is luck, not the model. The column "fair" is the average over a random order of the tied orders: **128.7**. The gap shrinks as the leaves get smaller (306 against 277.9 at depth 5, 236 against 232.2 at depth 10); this page quotes the fair number for trees. The logistic regression gives almost every order its own score, so it has no such ties. The same lesson as 'The threshold is a business decision': a list of k calls is a count, and with ties someone must decide who gets the last calls.

### 5. The other brakes, and why stopping early can be shortsighted

Stopping a tree while it grows is called **pre-pruning**. scikit-learn has four brakes, all off by default (`max_depth=None`, `min_samples_split=2`, `min_samples_leaf=1`, `min_impurity_decrease=0.0`; checked on version 1.10), and our tree has the same four with the same meaning:

| Brake | A node stays a leaf when ... | Lab part 2: best value on validation | Leaves | AUC validation | Leo's list (fair) |
|---|---|---|---|---|---|
| `max_depth` | it is at this depth | 5 | 30 | 0.6874 | 277.9 |
| `min_samples_split` | it has fewer rows than this | 8,000 | 19 | 0.6755 | 166.0 |
| `min_samples_leaf` | no question leaves at least this many rows on **both** sides | 3,200 | 12 | 0.6806 | 219.6 |
| `min_impurity_decrease` | its best question's weighted gain is below this | 0.00003 | 43 | 0.6624 | 234.7 |

- **`min_samples_split`** only stops nodes that are already small; a node of 8,001 orders may still cut off a side of 3 orders.
- **`min_samples_leaf`** works inside the search: a question that would leave fewer orders on one side is not even tried (`split.py` received this setting in the earlier page). scikit-learn's guide: it "guarantees that each leaf has a minimum size", and "try `min_samples_leaf=5` as an initial value". On our orders the validation AUC rose steadily from 0.5204 (1 order per leaf) to 0.6806 (3,200): late orders are rare (6.6%), so a leaf needs many orders before its share of late ones means anything.
- **`min_impurity_decrease`** compares a **weighted gain** with the setting:

> weighted gain = (n_node ÷ n_total) × gain

Read it as "the weighted gain is the node's share of all training rows times the gain of its question". The share makes a question deep in the tree, on few orders, count less. **Worked example** (made-up numbers): a node holds 5,731 of the 57,317 fit orders, a share of 0.1, and its best question gains 0.0002. Its weighted gain is 0.1 × 0.0002 = 0.00002. With `min_impurity_decrease=0.00003` the node stays a leaf; the root's question on the fit orders, gain 0.000475 with a share of 1, passes easily.

**The shortsighted brake.** A brake decides at a node, looking only at that node's best question. Picture two inputs where neither alone says anything, but together they do: late when exactly one of "far" and "heavy" is true. The first question, on either input, gains nothing, so a gain brake stops at the root, and the good question one level down is never seen. Growing fully and cutting afterwards cannot miss it. On the shop the gain brake was the weakest of the four (0.6624), and its small settings were even worse than no brake: 0.4918 and 0.4715 for 0.000001 and 0.000003, below a coin, because they removed only questions on large groups and kept the tiny leaves deep down.

### 6. Pruning: grow everything, then cut the weakest link

The other way is **post-pruning**: grow the full tree, then cut branches that do not pay for themselves. A **branch** of node t (written T_t) is t with everything below it. **Cutting** it turns t into a leaf. CART's **cost-complexity pruning** (also called weakest-link pruning; scikit-learn's `ccp_alpha`) gives every leaf a price:

> cost(T) = R(T) + α × |T|

Read it as "the cost of a tree is its impurity part plus alpha times its number of leaves". |T| is the number of leaves. R(T) is the sum of R over its leaves, with R(t) = (n_t ÷ n) × impurity(t): a leaf's impurity weighted by its share of the training rows. (CART's book used the share of wrong predictions; scikit-learn's guide: "scikit-learn uses the total sample weighted impurity of the terminal nodes".) **α** (alpha) is the price of one leaf. With α = 0, the full tree is cheapest (its R is near 0). As α grows, leaves become expensive and smaller trees win. It is the price on the weights of 'Regularization: L1 and L2', put on leaves instead of weights.

When does cutting the branch of t pay? Cutting removes (|T_t| − 1) leaves and raises the impurity part from R(T_t) to R(t). The two costs are equal at

> g(t) = (R(t) − R(T_t)) ÷ (|T_t| − 1)

Read it as "g of t is the impurity the branch removes, divided by the number of leaves it adds": how much each extra leaf of the branch buys. The node with the smallest g is the **weakest link**: its leaves buy the least. Cut it, recompute the nodes above it, cut the next weakest, and so on to the root. The g of each cut is one **alpha of the path**.

**Worked on the eight orders.** n = 8, every leaf is pure (R = 0). The four questions:

| Question | Rows (on time, late) | Gini | R(t) = n_t/8 × Gini | Leaves below | g(t) |
|---|---|---|---|---|---|
| root, ≤ 315 | (5, 3) | 0.46875 | 0.46875 | 5 | 0.46875 ÷ 4 = 0.1172 |
| ≤ 1500 | (2, 3) | 0.48 | 0.3 | 4 | 0.3 ÷ 3 = 0.1 |
| ≤ 610 | (1, 3) | 0.375 | 0.1875 | 3 | 0.1875 ÷ 2 = **0.09375** |
| ≤ 460 | (1, 1) | 0.5 | 0.125 | 2 | 0.125 ÷ 1 = 0.125 |

The weakest link is "≤ 610?", g = 0.09375: cut it, and its 4 orders (3 late) become one leaf (5 leaves → 3, impurity part 0 → 0.1875). Note that "≤ 460?" goes with it, although its own g (0.125) was higher: pruning judges a whole branch. Now "≤ 1500?" has two leaves, R(T) = 0.1875 + 0, so g = (0.3 − 0.1875) ÷ 1 = **0.1125**; the root has g = (0.46875 − 0.1875) ÷ 2 = 0.1406. Cut "≤ 1500?" (2 leaves, impurity 0.3). Last, the root: (0.46875 − 0.3) ÷ 1 = **0.16875**. The path is α = 0, 0.09375, 0.1125, 0.16875 with 5, 3, 2 and 1 leaves, the same as scikit-learn's `cost_complexity_pruning_path`. Any α between two of these values gives the same tree: α = 0.1 gives the 3-leaf tree.

**On the shop** (lab part 3): the full tree's path has **1,715 cuts** from 6,906 leaves to 1 (computed in 0.41 s). The first cuts cost almost nothing (α = 0.000000415 removes one leaf). The lab pruned with 40 alphas of the path and scored each on validation. The best, **α = 0.0000333, kept 93 leaves** (depth 17) with a validation AUC of **0.6582** and a fair Leo's list of 215.2. Its top:

```
distance_km <= 259.873?  [57,317 rows, 6.60%]
├── yes: promised_days <= 8.5?  [15,274 rows, 4.05%]
│   ├── yes: leaf  [61 rows, 21.31%]
│   └── no:  weight_kg <= 1.194? (missing: yes)  [15,213 rows, 3.98%]  ... 14 nodes below
└── no:  distance_km <= 1403.39? (missing: yes)  [42,043 rows, 7.53%]
    ├── yes: promised_days <= 29.5? (missing: yes)  [35,729 rows, 6.97%]  ... 78 nodes below
    └── no:  promised_days <= 32.5?  [6,314 rows, 10.74%]  ... 86 nodes below
```

Near orders with a short promise (8 days or less) were late 21.31% of the time, five times the 4.05% of the other near orders. Here pruning did **worse** than the depth brake (0.6582 against 0.6874). Pruning minimizes the weighted Gini plus α per leaf on the **fit orders**; it never looks at AUC, and it keeps the deep branches whose Gini is worth their leaves on the fit orders. Its α is still chosen on validation, and the honest result is that, on these three inputs, a short and balanced tree ranked the spring orders better.

### 7. A tree that predicts a number

A **regression tree** predicts a number. Its impurity is the **variance** (the average squared distance of the values from their mean; scikit-learn's `criterion="squared_error"`), its gain is the drop in variance, and a leaf predicts the **mean** of its training values: the best single number under the squared error, as 'Gradient descent by hand' showed. Everything else (recursion, brakes, pruning) is the same code.

The number here is the **days from purchase to arrival** (the moment the customer received the parcel minus the moment of purchase, in days, the target of 'Linear regression in one formula'), with the same three inputs, on the orders with all three inputs known so that the straight line can use them too: 57,005 fit orders (mean 13.63 days) and 20,448 validation orders (mean 13.10). The tree of depth 2 (lab part 4):

```
promised_days <= 23.5?  [57,005 rows, mean 13.63 days]
├── yes: distance_km <= 171.904?  [24,042 rows, mean 9.975 days]
│   ├── yes: leaf  [10,643 rows, mean 7.077 days]
│   └── no:  leaf  [13,399 rows, mean 12.28 days]
└── no:  distance_km <= 1149.26? (missing: yes)  [32,963 rows, mean 16.29 days]
    ├── yes: leaf  [25,408 rows, mean 14.96 days]
    └── no:  leaf  [7,555 rows, mean 20.77 days]
```

A short promise and a near seller: 7.1 days on average; a long promise and a far seller: 20.8. The **RMSE** (root mean squared error, a typical size of an error, in days) on the validation months:

| Model | Leaves | RMSE fit | RMSE validation | MAE validation |
|---|---|---|---|---|
| always the fit average (13.63 days) | | | 9.766 | 7.257 |
| straight line, 3 inputs | | 9.179 | 8.479 | 5.812 |
| tree, depth 2 | 4 | 9.276 | 8.627 | 5.959 |
| tree, depth 4 (best depth) | 16 | 9.143 | 8.432 | 5.760 |
| tree, `min_samples_leaf=800` (best) | 54 | 9.100 | **8.422** | 5.708 |
| tree, no brakes | 56,895 | **0.222** | 12.499 | 7.902 |

(MAE, the mean absolute error, is the average size of an error without squaring.) The same story with numbers: the full tree has a leaf for almost every order (56,895 leaves for 57,005 orders) and an error of 0.222 days on them, and is far worse than the plain average on the spring (12.499 against 9.766). With brakes, the best tree beats the line by 0.06 days of RMSE: the tree can follow the bend that 'What a straight line assumes' found in the distance, but the three inputs leave most of the error unexplained, as 'Overfitting, bias and variance' measured. A leaf can only predict a mean it has seen, so a tree never predicts beyond the range of its training values, and here every tree predicted about 12.8 days on average for spring orders that took 13.10.

### 8. How the tree is stored, and how it compares with scikit-learn

**Two ways to store a tree.** The gym task uses one small object per node, with arrows to its two children: easy to read, and the recursion follows the arrows. The finished `src/scratch/tree/tree.py` stores the tree as a few NumPy arrays with one entry per node (`left`, `right`, `column`, `threshold`, `missing_left`, `value`, `impurity`, `n_samples`, `depth`), the layout of scikit-learn's `tree_`, numbered in **preorder**: the root is 0, then its whole left branch, then its whole right branch (the order of 'Drill: ancestors and trees as text'). Why:

- **Prediction for many orders at once.** All orders start at node 0; each NumPy step moves every order not yet in a leaf one level down. At most 52 steps for 20,550 orders, instead of a Python call per order per node.
- **A branch is one stretch of numbers.** In preorder, the branch of node t is nodes t to end[t] − 1, so pruning a branch is one slice of an array.
- **Easy to compare and to reuse.** The arrays can be compared with scikit-learn's field by field. 'A forest of random trees' can keep a list of such trees and change only how a node chooses its question (`_find_split()`), and boosting ('Boosting on stumps', 'Gradient boosting for any loss') can rewrite the predictions of the leaves in `value` after `apply()` has said which orders reached each leaf.

**Missing values.** Our tree uses the rule of `split.py`, the same as scikit-learn 1.10: at every question, orders without the value are tried on both sides and sent where the gain is larger; the side is stored (`missing_left`, the "(missing: yes)" of the drawings). The course's logistic regression fills a missing value with the median instead. The regression comparison above left the 414 orders with a hole (312 fit, 102 validation) out of both, for the line's sake.

**The same tree as scikit-learn's, up to ties.** The tests grow both trees with the same settings and walk them together, node by node. Two things can make them differ. First, scikit-learn rounds the inputs to 32-bit numbers (float32, about 7 digits): two distances that differ in the 8th digit become equal for it and cannot be separated. That is why, on the raw orders, the full trees have 6,906 and 6,953 leaves. Second, **ties**: when two questions have exactly the same gain, scikit-learn may take the other one (it visits the columns in a random order, and compares a shortcut of the gain whose last digit can round the other way). Ties are common at the bottom of a full tree (a node of 2 orders: every column that separates them makes two pure leaves) and with classes (gains made of whole counts). On float32-rounded fit orders, `max_depth=5` gives the same probabilities as scikit-learn's on every validation order; the full trees differ by exact ties. In the tests, 109 of 132 comparisons on random data met no tie and gave identical trees, and in the other 23 every difference was a tie with equal gains. The pruning is tested on scikit-learn's own grown tree copied into our arrays, where the path agrees to rounding.

**Speed** (lab part 7, one thread, medians of 3 runs, 57,317 orders, 3 inputs):

| Task | Ours | scikit-learn | Ours is slower by |
|---|---|---|---|
| fit, no brakes (6,906 leaves) | 5,253 ms | 208 ms | 25× |
| fit, `max_depth=6` | 243 ms | 77 ms | 3.1× |
| fit, `min_samples_leaf=400` | 376 ms | 102 ms | 3.7× |
| predict 20,550 orders | 9.9 ms | 3.9 ms | |
| pruning path | 397 ms (path only) | 272 ms (fit and path) | |

Our cost is mostly the Python work per node: a tree of 50 leaves is close to scikit-learn's compiled code, a tree of 7,000 leaves is not. The full regression tree, with 56,895 leaves, took 28.47 s against 0.197 s.

### 9. Against the course's model, and the exam once

Everything above was chosen on the validation months. On the same months, the course's logistic regression (trained on the same fit orders):

| Model | AUC validation | Leo's list of 1,028 (fair for trees) |
|---|---|---|
| logistic regression (the course's model) | 0.6604 | 265 |
| tree, `max_depth=5` | **0.6874** | 277.9 |
| tree, `min_samples_leaf=3200` | 0.6806 | 219.6 |
| tree, pruned (α = 0.0000333) | 0.6582 | 215.2 |

The depth-5 tree leads by **+0.0270** AUC, with a 95% paired bootstrap range of **+0.0178 to +0.0365** (1,000 draws, seed 0: the same validation orders redrawn for both models, as in 'Is the difference real?'). The range is far from 0: on the spring months, the tree really ranked better. By the rule of 'An honest exam: validation', it is the one candidate for the exam, chosen before looking. It was retrained on all 77,867 orders before June (32 leaves) and the exam opened once (lab part 6):

| Model | Exam AUC | Leo's list of 930 |
|---|---|---|
| logistic regression (the course's model) | **0.734282** | **76** |
| tree, `max_depth=5` | 0.5701 | 75 (fair 69.5) |

**The tree that won the spring lost the summer**, by 0.164 AUC. Its first question is again "distance ≤ 263.6 km?": on the training orders the near side was late 4.25% of the time and the far side 8.80%; on the summer exam 5.92% and 2.47%. The question turned around, the finding of 'A decision tree: the best question', and a tree built on it sends its whole structure in the wrong direction: everything below the first question was learned for the near and far orders of the past. The logistic regression uses the distance too, but as one weight among three, and the summer happened to be easy for it ('An honest exam: validation' saw it score 0.62 on training months and 0.73 on the summer).

What this does and does not say. It does not say trees are bad: one validation period said "tree", one exam period said "logistic", and the two periods disagree about the most important input. It says that a single tree is **unstable**: change the months and its first question, and so the whole tree, changes; a model that leans on one input in one direction loses all at once when the world turns. The exam result does not change the choice made here (that would be choosing on the exam); it is reported. Making trees stable is the job of the next pages: many trees that vote ('A forest of random trees') or that correct each other ('Boosting on stumps'). Whether one of them replaces the course's model is decided in 'A stronger model takes over', on validation first and the exam once, with more than one validation period.

### Key terms

| Term | Meaning |
|---|---|
| **Recursion (tree growing)** | Growing a tree by doing for each side the same work as for the whole group: find the best question, then grow each side; a leaf is the base case |
| **Tree depth** | The number of questions from the root to a node; the depth of a tree is that of its deepest leaf (scikit-learn's `get_depth()`) |
| **Number of leaves** | How many leaves a tree has (`get_n_leaves()`); a rough measure of its capacity |
| **Fully grown tree** | A tree grown with no brakes until every leaf is pure or cannot be split; it learns the training rows by heart (6,906 leaves, AUC 1.0000 on the fit orders, 0.5204 on validation) |
| **Pre-pruning (early stopping)** | Stopping a tree while it grows, with brakes such as `max_depth`, `min_samples_split`, `min_samples_leaf`, `min_impurity_decrease` |
| **max_depth** | The deepest a leaf may be; at most 2^depth leaves |
| **min_samples_split** | A node with fewer rows than this stays a leaf |
| **Minimum samples per leaf** | `min_samples_leaf`: a question may not leave fewer rows than this on either side |
| **min_impurity_decrease** | A question is kept only if its weighted gain, (n_node ÷ n_total) × gain, is at least this |
| **Pruning (post-pruning)** | Growing the full tree, then cutting branches that do not pay for themselves |
| **Cost-complexity pruning** | CART's pruning: cost(T) = R(T) + α × leaves; for each α the best subtree is found by cutting weakest links (scikit-learn's `ccp_alpha`) |
| **Weakest link** | The node whose branch buys the least impurity per extra leaf: smallest g(t) = (R(t) − R(T_t)) ÷ (leaves − 1); it is cut first |
| **Pruning path** | The alphas at which cuts happen, with the tree's impurity and leaves after each (`cost_complexity_pruning_path`) |
| **Regression tree** | A tree that predicts a number: impurity = variance, a leaf predicts the mean of its training values |
| **Preorder numbering** | Node numbers in the order node, left branch, right branch; every branch is one stretch of numbers (scikit-learn's `tree_` uses it) |
| **Overfitting** | Learning the accidents of the training rows as if they were the pattern: excellent on them, poor on new rows |
| **Tie (in tree growing)** | Two questions with exactly the same gain; libraries may pick either, so two correct trees can differ below a tie |

### Common mistakes

- Judging a tree on the orders it learned from. The full tree scored 1.0000 there and 0.5204 on the next months.
- Leaving scikit-learn's defaults on: `max_depth=None` and `min_samples_leaf=1` grow the full tree. Every tree needs a brake or pruning, chosen on validation.
- Choosing the depth, the leaf size or α on the exam. Choose on validation months, retrain, and open the exam once.
- Reading `min_impurity_decrease` as the plain gain: scikit-learn multiplies the gain by the node's share of the rows first.
- Thinking a pre-pruning rule can never miss a good question. A gain brake stops at a question that gains nothing alone even when the questions below it would gain a lot.
- Expecting pruning to maximize AUC or Leo's list. It minimizes weighted impurity plus a price per leaf on the training rows; only the choice of α looks at validation.
- Using a top-k list on a model with tied scores without saying how ties are broken: for the depth-1 tree, table order gave 339 caught and a fair draw 128.7.
- Expecting a regression tree to predict beyond what it has seen: a leaf predicts a mean of past values.
- Expecting exactly scikit-learn's tree from a correct implementation: float32 inputs and exact ties can change the question chosen, with the same gain.
- Trusting one validation period for a model that leans on one input: the tree won the spring and lost the summer when the distance question turned around.

### Read more

- scikit-learn documentation, [*Decision Trees*](https://scikit-learn.org/stable/modules/tree.html): *Tips on practical use* (`max_depth`, `min_samples_leaf`) and *Minimal Cost-Complexity Pruning*; [*DecisionTreeClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.tree.DecisionTreeClassifier.html) (every brake, `ccp_alpha`, `cost_complexity_pruning_path`); and the example [*Post pruning decision trees with cost complexity pruning*](https://scikit-learn.org/stable/auto_examples/tree/plot_cost_complexity_pruning.html).
- Leo Breiman, Jerome Friedman, Richard Olshen and Charles Stone, *Classification and Regression Trees* (Wadsworth, 1984): chapter 3, minimal cost-complexity pruning.
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (2nd edition, Springer, 2009), section 9.2: tree growing, cost-complexity pruning and the instability of trees. The book is free on the authors' page.
- Wikipedia, [*Decision tree pruning*](https://en.wikipedia.org/wiki/Decision_tree_pruning): pre-pruning and post-pruning, and other pruning methods.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/142-grow-the-tree-then-stop-it/`](../../gym/142-grow-the-tree-then-stop-it/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/tree/tree.py`](../../src/scratch/tree/tree.py) (`src/scratch/` is the project's library of ideas built by hand; `tree/` holds this phase's trees, next to the `split.py` of 'A decision tree: the best question').

### 1. Fill the four gaps (5 min)

Open [`gym/142-grow-the-tree-then-stop-it/task.py`](../../gym/142-grow-the-tree-then-stop-it/task.py). Its top explains every word: a **node** (one place in the tree, an object with its two children), the **brakes**, **recursion**, R(t) and **alpha**. It imports `best_split()` from the finished `split.py`, so the question is found for you. Four places are marked `# YOUR CODE`:

1. **`should_stop()`**: theory parts 4 and 5, the brakes: the depth, too few rows to split, too few rows for two leaves, a pure node. Three lines at most.
2. **`grow()`, the recursion**: theory part 1: send the rows to their sides with `split.goes_left(X)`, then grow each side one level deeper. Three lines.
3. **`predict_proba_one()`**: walk one order from the root down to its leaf, answering each question. Three lines.
4. **`link_strength()`**: theory part 6: R(t) of the node, then g(t) = (R(t) − R(branch)) ÷ (leaves − 1). Two lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/142-grow-the-tree-then-stop-it
```

Before you write anything: `20 failed`. The tests check each brake alone; the page's tree of the eight orders (5 leaves, depth 4, 300 km → 0.0); your probabilities against **scikit-learn**'s `DecisionTreeClassifier` with the same settings on random data with one input (so that no exact tie can make the two trees differ); and the weakest links of the theory (0.09375, 0.1125, 0.16875) and the pruning alphas against scikit-learn's `cost_complexity_pruning_path`, on scikit-learn's own tree copied into your node objects. When you see `20 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your tree on the shop (1 min)

```bash
uv run python gym/142-grow-the-tree-then-stop-it/task.py
```

It grows your tree on the eight orders and prunes it, then grows four trees on the 57,317 fit orders and scores them on the 20,550 orders of March to May. What it printed on our server with the solution, in about 30 seconds:

```
eight orders  5 leaves, depth 4, 300 km -> 0.00; pruning alphas [0.0, 0.09375, 0.1125, 0.16875]
              (page: 5 leaves, depth 4, 0.00; [0.0, 0.09375, 0.1125, 0.16875])
the shop      57,317 fit orders, 20,550 validation orders (March to May)
  Brakes(max_depth=3, min_samples_split=2, min_samples_leaf=1)           leaves     8  AUC fit 0.6072  validation 0.6482
  Brakes(max_depth=6, min_samples_split=2, min_samples_leaf=1)           leaves    53  AUC fit 0.6404  validation 0.6590
  Brakes(max_depth=None, min_samples_split=2, min_samples_leaf=400)      leaves   109  AUC fit 0.6708  validation 0.6569
  Brakes(max_depth=None, min_samples_split=2, min_samples_leaf=1)        leaves 6,906  AUC fit 1.0000  validation 0.5204
```

The same numbers as the theory: your node objects grow the same trees as the finished arrays. Most of the 30 seconds go to the last tree and to predicting order by order. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`grow_and_stop.py`](../../labs/142-grow-the-tree-then-stop-it/grow_and_stop.py) uses the finished `src/scratch/tree/tree.py`, so it works before you fill your gaps. Open it while it runs: its top lists the parts and explains every word. About five minutes (`OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` keep NumPy and scikit-learn on one thread each, so that the timings do not depend on the other programs of this shared server):

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/142-grow-the-tree-then-stop-it/grow_and_stop.py
```

What it printed on our server (parts shortened; the full output is in [`results.md`](../../labs/142-grow-the-tree-then-stop-it/results.md)):

```
1. No brakes: 57,317 fit orders (6.60% late), 20,550 validation orders (10.11% late)
   grown in 5.2 s: 13,811 nodes, 6,906 leaves, depth 52
   no brakes                    leaves  6,906  depth 52  AUC fit 1.0000  validation 0.5204  Leo's list 185 (fair 149.2)
   max_depth=5                  leaves     30  depth  5  AUC fit 0.6300  validation 0.6874  Leo's list 306 (fair 277.9)
2. The other brakes, one at a time
   min_samples_leaf=3200        leaves     12  depth  7  AUC fit 0.6114  validation 0.6806  Leo's list 294 (fair 219.6)
3. Pruning the full tree (cost-complexity, the weakest link)
   the path: 1,715 cuts from 6,906 leaves down to 1, computed in 0.41 s
   best on validation: alpha 3.329e-05, 93 leaves, depth 17, AUC 0.6582, Leo's list 217
4. A regression tree: the days from purchase to arrival
   straight line (3 inputs):   fit RMSE 9.179, validation RMSE 8.479, MAE 5.812
                800      54     9.100            8.422  5.708
5. On the same validation months: the course's logistic regression and the trees
   logistic regression (course model): AUC 0.6604, Leo's list 265 of 1,028
   chosen for the exam (highest validation AUC): max_depth=5
   tree - logistic on validation: AUC +0.0270, 95% paired bootstrap range +0.0178 to +0.0365 (1,000 draws, seed 0)
6. The exam, once: retrained on every order before 1 June 2018
   tree (max_depth=5): 32 leaves, exam AUC 0.5701, Leo's list 75 (fair 69.5)
   logistic regression (course model): exam AUC 0.734282, Leo's list 76
7. Speed, one thread, medians of 3 runs (fit orders: 57,317 rows, 3 columns)
   fit, no brakes               ours    5252.5 ms   scikit-learn   207.5 ms    25.3 times
```

What to look at:

- **Part 0:** the tree of the eight orders and its pruning path, the same as scikit-learn's.
- **Part 1:** the full tree learns the fit orders by heart; the overfitting curve as depth grows; the comparison with scikit-learn on float32-rounded orders.
- **Part 2:** each brake from "off" to "very strong".
- **Part 3:** the pruning path, 40 alphas on validation, and the top of the chosen tree.
- **Part 4:** the regression tree against the average and the line.
- **Parts 5 and 6:** the choice on validation, with its bootstrap range, and the one look at the exam.
- **Part 7:** our tree against scikit-learn's.

We ran the script twice in full (and a third time up to part 3): every number was the same except the timings.

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_tree_tree.py
```

[`tests/test_scratch_tree_tree.py`](../../tests/test_scratch_tree_tree.py) grows our tree and **scikit-learn**'s `DecisionTreeClassifier` and `DecisionTreeRegressor` with the same settings (each brake, Gini, entropy and squared error, two or three classes, holes in the inputs, made-up orders shaped like the shop's) and walks the two trees together node by node: the same rows, impurity, column, threshold and side for missing values, and where the questions differ, the same gain (an exact tie). Where no tie was met, the predictions, the probabilities and the leaf of every row (`apply`) must be identical. It also checks the pruning path and the pruned trees against scikit-learn's on scikit-learn's own grown tree, the eight orders worked by hand, each brake alone, the preorder numbering and the edge cases. On ours: `171 passed` in about 15 seconds.

The module is NumPy only. Use it like this:

```python
from scratch.tree.tree import ClassificationTree, RegressionTree

tree = ClassificationTree(max_depth=5).fit(X, y)  # X: one row per order; NaN allowed
p = tree.predict_proba(X_new)[:, 1]  # the chance of late of each new order
print(tree.n_leaves, tree.depth)
print(tree.to_text(["distance_km", "weight_kg", "promised_days"], max_depth=2))
path = ClassificationTree().cost_complexity_pruning_path(X, y)  # path.alphas, .n_leaves
small = ClassificationTree().fit(X, y).pruned(path.alphas[-10])
days = RegressionTree(min_samples_leaf=800).fit(X, delivery_days)
```

### What you built

- A tree grown by recursion, with the brakes, prediction and the weakest link, written by you with node objects: [`gym/142-grow-the-tree-then-stop-it/task.py`](../../gym/142-grow-the-tree-then-stop-it/task.py)
- The finished module in the library of ideas built by hand: `DecisionTree`, `ClassificationTree` and `RegressionTree` (the four brakes, `predict_proba()`, `predict()`, `apply()`, `n_leaves`, `depth`, `to_text()`, `cost_complexity_pruning_path()`, `pruning_path()`, `pruned()` and `ccp_alpha`), stored as arrays in preorder (`Nodes`) for the forest and the boosting of the next pages: [`src/scratch/tree/tree.py`](../../src/scratch/tree/tree.py), with tests against scikit-learn in [`tests/test_scratch_tree_tree.py`](../../tests/test_scratch_tree_tree.py)
- A lab that grows the shop's trees, draws the overfitting curve, tries every brake and pruning, grows a regression tree, compares with the course's model and opens the exam once: [`labs/142-grow-the-tree-then-stop-it/grow_and_stop.py`](../../labs/142-grow-the-tree-then-stop-it/grow_and_stop.py), with every number in [`results.md`](../../labs/142-grow-the-tree-then-stop-it/results.md)
- An answer for Leo: "The tree that got every past order right had 6,906 boxes, most holding one or two orders, and on March to May it was a coin. The right size was chosen on those months: 5 questions deep, 30 boxes; it beat our model there, but on the summer it found 75 late parcels against our model's 76, because its first question, near or far, turned around in the summer. We keep the current model; a forest or boosting of many trees is the next try."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **leaf** is a node without a question; **depth** is the number of questions from the root; a **brake** is a rule that stops a node from growing; **AUC** is the chance that a random late order scores above a random on-time one (0.5 = a coin); the **fit orders** are those bought before March 2018, the **validation months** March to May 2018.

**1.** With no brakes, the tree on the 57,317 fit orders had 6,906 leaves, an AUC of 1.0000 on the fit orders and 0.5204 on the validation months. What happened?

- A. It learned the fit orders by heart: most leaves hold one or two orders and say 0% or 100% late, so the luck of single parcels became rules that do not hold on new orders (overfitting)
- B. The validation months were computed on the wrong orders
- C. The tree has too few leaves to learn the pattern (underfitting)
- D. An AUC of 1.0000 proves the tree is the best model

**Your answer:**

**2.** In the recursive `grow()`, which of these is a base case, where the function returns without calling itself?

- A. The node's best question has a large gain
- B. The node is the root
- C. The node has more rows than min_samples_split
- D. The node is pure, or a brake applies (the depth limit, too few rows), or no question is possible

**Your answer:**

**3.** What does `min_samples_leaf=400` do?

- A. A question is not even tried if it would leave fewer than 400 orders on either side, so every leaf keeps at least 400 orders
- B. The tree stops after 400 leaves
- C. A node with fewer than 400 orders may still be split once
- D. Every leaf is cut down to exactly 400 orders

**Your answer:**

**4.** A node holds 5,731 of the 57,317 fit orders (a share of 0.1), and its best question gains 0.0002. With `min_impurity_decrease=0.00003`, what is compared, and what happens?

- A. The weighted gain 0.1 × 0.0002 = 0.00002, below 0.00003: the node stays a leaf
- B. The gain 0.0002, above 0.00003: the node is split
- C. The share 0.1, above 0.00003: the node is split
- D. 5,731 × 0.0002 = 1.15, above 0.00003: the node is split

**Your answer:**

**5.** During pruning, a node has R(t) = 0.30 (its weighted impurity if it were a leaf), and its branch has 2 leaves with a summed weighted impurity of 0.1875. What is its g(t), the alpha at which cutting the branch pays?

- A. 0.0375
- B. 0.09375
- C. 0.1125
- D. 0.30

**Your answer:**

**6.** Why was the depth, the leaf size and the pruning α chosen on March to May, and not on the summer exam?

- A. Because the exam is too small to measure AUC
- B. Because scikit-learn does not allow choosing on the exam
- C. Because the spring months have more late orders
- D. Because every choice made on the exam turns it into training data: its score would then carry the luck of the choice; choose on validation, retrain, open the exam once

**Your answer:**

**7.** The regression tree of depth 2 for the days of a delivery has a leaf "promise ≤ 23.5 days and distance ≤ 171.9 km" with 10,643 orders. What does it predict for a new order in that leaf?

- A. The longest delivery of the leaf
- B. 7.077 days: the mean of the leaf's training orders, the best single number under the squared error
- C. The promised days of the new order
- D. 13.63 days, the mean of all fit orders

**Your answer:**

**8.** For the depth-1 tree, Leo's list caught 339 late orders by the course's rule but 128.7 on average when the tied orders are drawn in a random order. Why so different?

- A. The fair count has a bug in its rounding
- B. The tree gives all orders of a leaf the same score, so the 1,028 calls are a slice of one big leaf; the course's rule takes the tied orders in table order, oldest first, and the first days of March had many late orders: luck, not the model
- C. The depth-1 tree is better than every other tree
- D. The course's rule counts each late order twice

**Your answer:**

**9.** Why does the finished `tree.py` store the tree as arrays numbered in preorder rather than as one object per node?

- A. Because Python cannot make objects that point to other objects
- B. Because arrays use no memory
- C. Because all orders can move down one level per NumPy step, a branch is one stretch of numbers (pruning is one slice), and the arrays match scikit-learn's `tree_` for testing and can be reused by the forest and boosting
- D. Because preorder makes the tree more accurate

**Your answer:**

**10.** The depth-5 tree beat the logistic regression on the validation months (AUC 0.6874 against 0.6604), then lost on the summer exam (0.5701 against 0.7343). What is the right reading?

- A. The validation months were a mistake and should be replaced by the exam
- B. Trees can never beat a logistic regression
- C. The tree should now be tuned on the exam until it wins
- D. A single tree leans on its first question, and the distance question turned around in the summer, so the whole tree went the wrong way; report the exam as it is, keep the course's model, and look for more stable models (forests, boosting) judged on more than one period

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Overfitting:** learning the accidents of the training rows as if they were the pattern: excellent on them, poor on new rows.
- **Pre-pruning / post-pruning:** stopping a tree while it grows (brakes) / growing it fully and cutting branches afterwards.
- **Impurity:** how mixed a node's labels are (Gini, entropy) or how spread its numbers are (variance).

### Machine learning engineering

**1. How do you stop a decision tree from overfitting?**

*Why a full tree overfits; the brakes; pruning; choosing on validation; ensembles.*

**2. What is cost-complexity pruning, and how do you choose alpha?**

*The cost formula, the weakest link, the path, validation.*

**3. Pre-pruning or post-pruning: what is the difference, and which would you use?**

*What each looks at, the shortsighted stop, the cost.*

**4. How does a regression tree differ from a classification tree?**

*Impurity, what a leaf predicts, what it cannot do.*

**5. Write the recursion that grows a decision tree. What is its cost?**

*Base cases, the split, the two calls; the cost per level.*

**6. Why are single decision trees called unstable, and what do people do about it?**

*Small changes in data change the first question; bagging and boosting.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 127 | Decision trees: the split criteria and pruning | Theory parts 1 to 7 (the criteria themselves in 'A decision tree: the best question', recalled in part 7 and the model answers), and the model answers of interview questions 1 to 4 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 142 | [Grow the tree, then stop it](phase-13-trees-and-boosting/142-grow-the-tree-then-stop-it.md) | Scratch | 7/10 | 9/10 | 2027-07-02 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 142 · Grow the tree, then stop it | Decision tree by hand (scratch.tree.tree) on the late-delivery orders: fit before March 2018, choose on March-May, exam once | depth 5 (30 leaves, chosen on validation): validation AUC 0.6874 vs logistic 0.6604; exam AUC 0.5701 vs logistic 0.7343, Leo's list 75 vs 76 | no brakes: 6,906 leaves, AUC 1.0000 on fit orders, 0.5204 on validation; full fit ours 5.25 s vs scikit-learn 0.21 s | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/142-grow-the-tree-then-stop-it/grow_and_stop.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 142: grow the tree, then stop it"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Taught in 'A decision tree: the best question', theory part 1: "A leaf with 925 late orders among 21,787 predicts a chance of late of 925 ÷ 21,787 = 4.25%, and a yes/no answer by the larger class." This page grows trees whose leaves predict exactly this way, from very big leaves (the root alone) to leaves of one order.
*Why not the others:* A: a leaf with 4.25% late orders is mostly on time; the yes/no answer is the larger class. B: the leaf's own orders count, not all orders. D: a tree does not look for the nearest order; every order of a leaf gets the same prediction.

**2. B.** Taught in 'A decision tree: the best question', theory part 8: "If a column had no missing value during training, a missing value met later goes to the side that had more training orders." Our `split.py` follows the same rule, and the tree of this page stores the side at every node (`missing_left`).
*Why not the others:* A: scikit-learn 1.10's trees accept missing values. C: no number is put in for a missing value. D: the trees are binary: every question has two sides.

**3. C.** Taught in 'A decision tree: the best question', theory part 5: "only the order of the values matters, not their size": squaring every distance or writing it in miles changes the threshold numbers, not which orders fall on each side. The course's logistic regression needs its `StandardScaler`; the trees of this page do not.
*Why not the others:* A: a tree does no scaling at all. B: trees take any numbers; the distances have decimals. D: the trees here use three inputs.

**4. B.** Taught in 'A decision tree: the best question', theory part 10: a regression tree's impurity is the variance, "for 2, 4 and 9 days: mean 5, variance (9 + 1 + 16) ÷ 3 = 8.67", and "a leaf predicts the mean". This page grows such a tree for the days of a delivery.
*Why not the others:* A: the range and the middle value are not what a regression tree uses (the middle value, the median, belongs to `absolute_error`). C: Gini is for classes, not numbers. D: the sum grows with the number of orders; the variance is an average.

**5. D.** Taught in 'Overfitting, bias and variance', theory part 2: "A training error below the noise floor is the alarm bell: the curve has learned noise, because no honest model can predict noise", and its validation MSE climbed to 0.4768. The full tree of this page is the same alarm: AUC 1.0000 on the fit orders.
*Why not the others:* A: its error on fresh points was five times the noise. B: the noise was chosen by the lab itself, 0.3² = 0.09. C: too little capacity gives high errors on both sets; this is too much.

**6. A.** Taught in 'Overfitting, bias and variance', theory part 3: "A player whose darts land all around the bullseye, on average in the middle, has low bias and high variance." A deep tree is such a player: each set of training orders gives a different tree.
*Why not the others:* B: tight darts away from the middle are high bias, low variance. C: that is low bias and low variance, the goal. D: the number of darts is the number of training sets drawn, not a property of the player.

**7. A.** Taught in 'ROC-AUC by hand', theory part 4: "ROC-AUC is the number of pairs in which the late order scores higher, plus half the pairs that tie, divided by the number of all pairs." A tree gives every order of a leaf the same score, so its AUC is full of tied pairs, each counted one half; that is why a depth-1 tree with two scores still gets an AUC of 0.59 on validation.
*Why not the others:* B: a tie is not a win; the model did not rank the late order higher. C: a tie is not a loss either; the model did not rank it lower. D: every pair counts; leaving ties out would raise the AUC of models with many ties.

**8. B.** Taught in 'Regularization: L1 and L2', theory parts 1 and 8: "a huge λ makes any weight too expensive, and the line becomes flat, always predicting the average" (13.49 days), and λ is chosen on May 2018, inside the training period, before the test is opened once. Cost-complexity pruning on this page puts the same kind of price on leaves: α × the number of leaves.
*Why not the others:* A: a larger price shrinks the weights. C: the bias pays no price; the weights do. D: a price makes the training fit worse, not better, and nothing is chosen on the test.

**9. A.** Taught in 'Drill: did you mean? Edit distance', theory part 4: "Python stops at 1,000 waiting calls by default (`sys.getrecursionlimit()`) with a `RecursionError`. The lab found the memo version working for two words of 450 letters and failing at 500." The tree of this page grows by recursion; its deepest branch on the shop is 52 calls deep.
*Why not the others:* B: the limit exists to protect the call stack. C: Python does not rewrite recursion into a loop. D: the calls wait for each other; they cannot run at the same time.

**10. D.** Taught in 'Losses: how a model is punished', theory part 4: "the loss chooses what you predict: the squared error predicts the mean, the absolute error the median"; one wrong fee moved the mean from 15.66 to 32.42 reais and the median not at all. The regression tree of this page uses the squared error, so each leaf predicts the mean of its orders, and a few very slow parcels pull it up.
*Why not the others:* A: the absolute error's pushes balance at the middle value, not at the mean. B: the squared error pulls hardest towards far values, so it lands on the mean. C: it is the other way round.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** Theory part 3: 46.2% of the 6,906 leaves hold a single order and 99.7% are pure, so the tree says "0% late" or "100% late" from one or two parcels. On the fit orders that is perfect (1.0000); on March to May it ranks like a coin (0.5204). The generalization gap is the largest of the course.
*Why not the others:* B: the same validation months scored the logistic regression 0.6604. C: 6,906 leaves is the opposite of too few. D: a perfect score on the training orders is the alarm, not the proof.

**2. D.** Theory part 1: the base cases are a pure node (impurity 0), a brake (`depth >= max_depth`, fewer rows than `min_samples_split` or than 2 × `min_samples_leaf`), and a node where `best_split()` finds no question (all values equal). There the node is returned as a leaf, and the recursion stops.
*Why not the others:* A: a large gain is a reason to split and recurse. B: the root is where the recursion starts. C: more rows than the brake allows the node to split.

**3. A.** Theory part 5: `min_samples_leaf` works inside the search; a question that would leave fewer orders on one side is not tried. On the fit orders, 400 gave 109 leaves and a validation AUC of 0.6569.
*Why not the others:* B: that would be `max_leaf_nodes`, another setting. C: that is `min_samples_split`'s weakness, not this brake. D: leaves are not cut down; a leaf can hold many more than 400 orders.

**4. A.** Theory part 5: scikit-learn (and our tree) compares (n_node ÷ n_total) × gain = 0.1 × 0.0002 = 0.00002 with the setting; 0.00002 < 0.00003, so the node stays a leaf.
*Why not the others:* B: the plain gain is not what is compared; the share comes first. C: the share alone says nothing about the question. D: the number of rows times the gain is not the formula; the share is a fraction of the rows.

**5. C.** Theory part 6: g(t) = (R(t) − R(T_t)) ÷ (|T_t| − 1) = (0.30 − 0.1875) ÷ (2 − 1) = 0.1125. It is the second cut of the eight orders, the node "≤ 1500?".
*Why not the others:* A: 0.0375 divides by 3, as if the branch had 4 leaves. B: 0.09375 is the first cut, the node "≤ 610?". D: 0.30 is R(t) alone, without subtracting the branch.

**6. D.** Theory part 9 and 'An honest exam: validation': each choice made on a set fits the model a little to that set. Chosen on the exam, the depth-5 tree's exam score would carry the luck of the choice. The choice was made on March to May, the tree retrained on all 77,867 orders, and the exam opened once.
*Why not the others:* A: 18,603 orders measure AUC well. B: nothing in a library stops you; it is a rule of honest measurement. C: the number of late orders is not the reason; the summer had fewer (3.61%).

**7. B.** Theory part 7: a regression tree's leaf predicts the mean of its training values, here 7.077 days for 10,643 orders: the single number with the smallest squared error on them.
*Why not the others:* A: the longest delivery would be a terrible guess for most orders. C: the tree does not copy an input; the promise only chooses the leaf. D: 13.63 is the root's mean, before any question.

**8. B.** Theory part 4: the depth-1 tree has two scores, and the riskiest 1,028 orders are a slice of the far leaf. `caught_in_top()` takes them in table order, the oldest first, and early March happened to have many late orders. The fair count, the average over a random order of the ties, is 128.7.
*Why not the others:* A: the fair count is an average, and its decimals are expected. C: its fair count is the lowest of the trees with brakes. D: each order is counted once in both.

**9. C.** Theory part 8: `apply()` moves every order one level per NumPy step (at most 52 steps), preorder makes the branch of node t the stretch t to end[t] − 1, and the arrays have the layout of scikit-learn's `tree_`; the forest can change `_find_split()` and boosting can rewrite `value`.
*Why not the others:* A: the gym task does exactly that, with node objects. B: arrays use memory too, about as much. D: the numbering changes nothing in the predictions.

**10. D.** Theory part 9: the tree's first question is "distance ≤ 263.6 km?", and on the summer exam the near orders were late 5.92% of the time against 2.47% for the far ones: the question turned around, and everything below it was learned for the old pattern. The exam is reported, not used to choose; the course's model stays; forests and boosting come next.
*Why not the others:* A: choosing on the exam would destroy the last honest measurement. B: the tree won on validation; one period does not settle "never". C: tuning on the exam is choosing on it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. How do you stop a decision tree from overfitting?

- **Why it overfits:** greedy recursive splitting continues until leaves are pure; a **fully grown tree** has a leaf per one or two samples, zero training error and high **variance**. Ours: 6,906 leaves on 57,317 orders, AUC 1.0000 on them, 0.5204 on the next three months.
- **Pre-pruning** (brakes): `max_depth`, `min_samples_split`, `min_samples_leaf` (applied during the split search), `min_impurity_decrease` (weighted: N_t/N × gain), `max_leaf_nodes` (best-first growth). Best on our validation: depth 5 (30 leaves, AUC 0.6874), `min_samples_leaf=3200` (0.6806).
- **Post-pruning:** **cost-complexity pruning** (`ccp_alpha`): grow fully, then cut weakest links; choose α from `cost_complexity_pruning_path` on validation or cross-validation (ours: α = 3.3e-5, 93 leaves, 0.6582).
- **Choose on validation**, not on training error and not on the test: plot the **validation curve** (depth or leaves on the x axis) and take the best, preferring the smaller tree when the gain is within noise (paired bootstrap).
- **Data side:** more rows, fewer noisy features; for imbalanced labels, larger leaves (rare classes need many rows per leaf to estimate a share).
- **Ensembles:** the strongest fix in practice: **bagging/random forests** average many deep trees (variance down); **gradient boosting** adds many shallow trees (bias down, with shrinkage and early stopping).

#### 2. What is cost-complexity pruning, and how do you choose alpha?

- **Objective:** R_α(T) = R(T) + α|T|, with R(T) the sum over leaves of (n_leaf/n) × impurity (scikit-learn; CART used the misclassification rate) and |T| the number of leaves.
- **Weakest link:** for each internal node, g(t) = (R(t) − R(T_t)) / (|T_t| − 1), the impurity reduction per extra leaf; cut the node with the smallest g, update the ancestors, repeat. The g values in order form the **path** α₀ = 0 < α₁ ≤ α₂ ≤ …, with a nested sequence of subtrees; any α between two path values gives the same subtree.
- **Worked:** eight orders, path 0, 0.09375, 0.1125, 0.16875 with 5, 3, 2, 1 leaves.
- **Choosing α:** score the subtree of each path α (or a grid) on validation or by cross-validation; take the best, or the one-standard-error rule (the smallest tree within one standard error of the best, from the CART book).
- **Cost:** computing the path is cheap after growing (ours 0.41 s for 1,715 cuts on a 13,811-node tree); scikit-learn: `cost_complexity_pruning_path(X, y)`, then `ccp_alpha=...`.

#### 3. Pre-pruning or post-pruning: what is the difference, and which would you use?

- **Pre-pruning** stops growth with local rules: cheap (never builds the big tree), simple to tune, but **shortsighted** (the horizon effect): a split with small gain may enable large gains below it (XOR-like interactions), and a gain threshold stops there.
- **Post-pruning** grows fully and cuts with a global criterion (cost-complexity): sees the whole subtree before deciding, gives a nested family of trees indexed by one parameter; costs a full grow (ours 5.3 s against 0.24 s for depth 6).
- **In practice:** single interpretable tree → post-pruning with α chosen by cross-validation, or `max_depth`/`min_samples_leaf` tuned on validation; inside ensembles → pre-pruning only (random forests grow deep trees; boosting uses `max_depth` 3–8 or `num_leaves`). On our data the simple depth brake won on validation.

#### 4. How does a regression tree differ from a classification tree?

- **Impurity:** variance (MSE) instead of Gini or entropy; the gain is the drop in variance; same sort-and-sweep with running sums of y and y².
- **Leaf prediction:** the mean of its training targets (the minimizer of squared error); `absolute_error` uses the median, more robust to outliers.
- **Output:** a step function: piecewise constant, no extrapolation beyond the training range, no smooth slopes.
- **Ours:** delivery days, depth 2: promise ≤ 23.5 and distance ≤ 171.9 km → 7.08 days; best tree (`min_samples_leaf=800`) validation RMSE 8.422 against the line's 8.479 and the average's 9.766; no brakes: 0.222 on the fit orders, 12.499 on validation.
- **Same everywhere else:** recursion, brakes, pruning; regression trees are the **weak learners** of gradient boosting, even for classification.

#### 5. Write the recursion that grows a decision tree. What is its cost?

```python
def grow(X, y, depth=0):
    node = make_leaf(y)  # value: class shares or mean; impurity; n
    if depth == max_depth or len(y) < min_samples_split or node.impurity == 0:
        return node  # base cases
    split = best_split(X, y, min_samples_leaf)  # sort + sweep per feature
    if split is None or len(y) / n_total * split.gain < min_impurity_decrease:
        return node
    left = split.goes_left(X)
    node.split = split
    node.left = grow(X[left], y[left], depth + 1)
    node.right = grow(X[~left], y[~left], depth + 1)
    return node
```

- **Cost:** each level of the tree touches every row once per feature with a sort: about O(p · n log n) per level, so O(p · n log n · depth) in all; a balanced tree has depth about log n, a degenerate one up to n.
- **Prediction:** O(depth) per row; vectorized by moving all rows one level per step.
- **Recursion depth** equals tree depth (Python's limit is about 1,000; use an explicit stack for very deep trees). Libraries presort or use histograms (LightGBM, `HistGradientBoosting`) to avoid sorting at every node.

#### 6. Why are single decision trees called unstable, and what do people do about it?

- **Unstable:** greedy splits on near-ties: a few changed rows can change the root question, and every node below it changes with it. 'A decision tree: the best question' saw Gini and entropy disagree on 540 of 1,000 samples of 1,000 orders.
- **On our data:** the depth-5 tree won the spring (0.6874 vs 0.6604 for the logistic regression) and lost the summer (0.5701 vs 0.7343), because its first question, near or far, turned around in the summer.
- **Remedies:** **bagging** and **random forests** (average many trees grown on bootstrap samples with random feature subsets: variance down), **gradient boosting** (many small trees, each correcting the last, with shrinkage), and pruning or larger leaves for a single tree. Judge on several time periods, not one.

### Answers: practice

The four gaps of `gym/142-grow-the-tree-then-stop-it/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `should_stop()`, replace `return False` with:

```python
too_deep = brakes.max_depth is not None and depth >= brakes.max_depth
too_few = n < brakes.min_samples_split or n < 2 * brakes.min_samples_leaf
return too_deep or too_few or impurity == 0
```

`max_depth=None` means no limit, so the depth is checked only when there is one. A node of 19 rows with `min_samples_leaf=10` cannot leave 10 on both sides, so no question is looked for.

**Gap 2**, in `grow()`, replace `node.split = None` with:

```python
left = split.goes_left(X)
node.left = grow(X[left], y[left], brakes, depth + 1)
node.right = grow(X[~left], y[~left], brakes, depth + 1)
```

`goes_left()` answers the question for every row, missing values included; `~left` is "not left". Each call works on fewer rows, one level deeper: the recursion.

**Gap 3**, in `predict_proba_one()`, before `return node.late_share`:

```python
while node.split is not None:
    go_left = node.split.goes_left(row[None, :])[0]
    node = node.left if go_left else node.right
```

A loop instead of recursion: one step per question. For 300 km on the eight orders: "≤ 315?" yes, and the yes side is a leaf with 0.0.

**Gap 4**, in `link_strength()`, replace the two lines `r_node = r_branch` and `return 0.0 * r_node` with:

```python
r_node = node.n / n_total * node.impurity
return (r_node - r_branch) / (len(branch_leaves) - 1)
```

For "≤ 610?" on the eight orders: R(t) = 4/8 × 0.375 = 0.1875, the branch has 3 pure leaves (R 0), so g = 0.1875 ÷ 2 = 0.09375, the first weakest link.

---

<!-- nav:start -->
**Previous:** [141 · A decision tree: the best question](141-a-decision-tree-the-best-question.md) · **Next:** [143 · Drill: trees level by level](143-drill-trees-level-by-level.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 21 iterations)
<!-- nav:end -->
