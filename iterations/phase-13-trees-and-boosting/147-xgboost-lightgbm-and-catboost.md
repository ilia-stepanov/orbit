# 147 · XGBoost, LightGBM and CatBoost

`ML` · `Lab` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** race the three famous boosting libraries against your own boosting, scikit-learn's fast version and the course's logistic regression on Orbit's late-delivery orders, with the protocol the phase fixed in advance: choose on a rolling backtest of four blocks of three months, then open the exam once for every candidate in one table. Then open the libraries up: check the leaf weight and the gain of the XGBoost paper by hand against XGBoost's own tree, see how each library grows its trees, finds its questions fast, reads categories and missing values, and measure which settings matter. Try richer inputs in a lab copy. The result, said honestly: on the backtest the best boosted models beat the course model (mean AUC up to 0.6437 against 0.6179), and on the exam none of them comes close (0.6032 at best against 0.7343).

**You will learn:** what the three libraries share with the boosting you wrote, and where each one comes from; the second-order view of the XGBoost paper (the gradient g and the hessian h of every order, the leaf weight −G ÷ (H + λ) and the gain of a question), worked on six orders and matched to XGBoost's own dump, and why λ = 0 gives back the Newton leaves of 'Gradient boosting for any loss'; level-wise, leaf-wise and symmetric trees, measured; how bins make the search for a question fast (exact, approx and hist, max_bin, the weighted quantile sketch), and LightGBM's GOSS and EFB; how each library reads categories, the leak of a naive "share late per seller" and CatBoost's ordered target statistics; where each one sends a missing value; the rolling backtest with early stopping inside every block; the race in accuracy, Leo's list, calibration and speed, and a start value that cost CatBoost its calibration; which settings moved the score most; richer inputs built without leakage; the exam, once, with paired bootstrap ranges; a thread trap and what a graphics card bought; and the answer to "what are the differences between XGBoost, LightGBM and CatBoost?".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Boosting, learning rate, pseudo-residual, Newton step:** **gradient boosting** builds a model as a sum of small trees fit one after another; each tree is fit to the **pseudo-residuals**, minus the slope of the loss at every training row (y − p for the log loss); each leaf gets a **Newton step**, Σ(y − p) ÷ Σ p(1 − p) over its rows; every tree is multiplied by the **learning rate** before it is added ('Boosting on stumps', 'Gradient boosting for any loss').
- **Log-odds, log loss:** a boosted classifier adds its trees to a raw score, the **log-odds** ln(p ÷ (1 − p)); the sigmoid turns it into the chance p; the **log loss** is −ln p for a late order and −ln(1 − p) for an on-time one ('Logistic regression by hand').
- **Histogram-based boosting:** boosting that first cuts every input into at most about 255 **bins** (ranges of values treated as one), so each node tries few thresholds; scikit-learn's `HistGradientBoostingClassifier` ('Gradient boosting for any loss').
- **Early stopping:** stop adding trees when the score on held-back orders has stopped improving ('Gradient boosting for any loss').
- **The late-delivery orders:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs, `distance_km`, `weight_kg` and `promised_days`. The **exam** is June to August 2018 (18,603 orders, trained on the 77,867 before), opened once per decision.
- **AUC, Leo's list, fair count, ECE, Brier score:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin); **Leo's list** is the riskiest 5% of the orders, whom Leo's support team calls, and "caught" is how many were late (930 calls on the exam); the **fair count** shares tied scores out evenly, needed for trees ('Grow the tree, then stop it'); the **ECE** (expected calibration error) is the average gap between promised and real share of late orders, bin by bin; the **Brier score** is the mean of (p − y)² ('Is 70% really 70%? Calibration').
- **Paired bootstrap range:** draw the same orders again with replacement many times, score both models on each draw, and keep the middle 95% of the differences; if the range holds 0, the data cannot tell the two apart ('Is the difference real?').
- **Thread, GPU:** a **thread** is one line of work inside a program; a program with 8 threads can use 8 processors at once. A **GPU** (graphics card) is a chip with thousands of small cores made for many identical sums at once.

> **From Kenji, head of the machine learning platform:** Three data scientists, three favorite boosting libraries: one swears by XGBoost, one by LightGBM, one by CatBoost. I will not support three of everything on the platform. Race them on our own late-delivery orders, with our own exam rules, and tell me what really differs between them inside, what each costs to train, and whether any of them is good enough to replace the model we run today.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Open the libraries up, run the race, the study, the richer inputs and the exam | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Gradient boosting for any loss', the boosting this page races against the libraries (the Newton leaf, early stopping, the fast histogram version and its trap); one from 'Boosting on stumps' (the learning rate); one from 'Grow the tree, then stop it' (the fair count of Leo's list); one from 'A decision tree: the best question' (missing values). Three come from further back: 'Is the difference real?' (the paired bootstrap of the exam table), 'An honest exam: validation' (a seller's past late share, which this page builds again) and 'The threshold is a business decision' (what Leo's list costs). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 147` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **leaf** is a node of a tree that asks nothing and predicts; the **log loss** punishes a probability p with −ln p for a late order and −ln(1 − p) for an on-time one; the **validation months** are March to May 2018, chosen on before the exam.

**1.** *(review: 'Gradient boosting for any loss')* A leaf of a boosted classifier gets the Newton step Σ(y − p) ÷ Σ p(1 − p) over its orders. What does the denominator measure, and why did a leaf holding one late order with p = 0.0001 get a value of about 10,000?

- A. The number of orders in the leaf; one order gives a denominator of 1
- B. The curvature of the log loss (how fast its slope changes), summed over the leaf; one order that the model already calls almost surely on time has a tiny curvature, 0.0001 × 0.9999, so dividing by it makes a huge step
- C. The learning rate; it was set too high
- D. The share of late orders in the leaf

**Your answer:**

**2.** *(review: 'Gradient boosting for any loss')* With `n_iter_no_change=5`, scikit-learn's `GradientBoostingClassifier` stopped after 39 trees, while the lowest validation log loss was at tree 74. How many trees does the stopped model keep, and what do LightGBM and XGBoost do differently?

- A. 74: scikit-learn goes back to the best tree
- B. 5: only the trees that did not improve
- C. 34: it removes the last five
- D. 39, every tree up to the stop; LightGBM and XGBoost record the best round (`best_iteration`) so that you can predict with it

**Your answer:**

**3.** *(review: 'Gradient boosting for any loss')* `HistGradientBoostingClassifier` trained 74 trees in 0.20 s, scikit-learn's classic `GradientBoostingClassifier` in 4.36 s, with a validation AUC within 0.002. Where does most of the speed come from?

- A. Every input is cut into at most 255 bins before training, so a node tries at most 255 thresholds per column and keeps sums per bin (a histogram), instead of trying every distinct value
- B. It grows fewer trees
- C. It uses the graphics card
- D. It skips the orders with missing values

**Your answer:**

**4.** *(review: 'Gradient boosting for any loss')* Why should you turn off `HistGradientBoostingClassifier`'s default `early_stopping="auto"` (or pass your own later months) for the late-delivery orders?

- A. Because it makes the model slower
- B. Because it only works with the squared error
- C. Because it stops after exactly 10 trees
- D. Because above 10,000 rows it turns early stopping on by itself with a random 10% of the training rows as validation, and for orders that arrive in time a random share of the same months is the wrong test

**Your answer:**

**5.** *(review: 'Boosting on stumps')* On the days of delivery, rate 0.1 reached its best after 297 stumps and rate 0.01 was still improving at 2,000. If you halve the learning rate, roughly what happens to the number of trees you need?

- A. It halves
- B. It stays the same
- C. It roughly doubles: rate × trees must cover about the same distance, so smaller steps need more of them (and more training time)
- D. It falls to one tree

**Your answer:**

**6.** *(review: 'Grow the tree, then stop it')* For the depth-1 tree, Leo's list caught 339 late orders by the course's `caught_in_top()` and 128.7 by the fair count. Why does a tree model need the fair count, while the logistic regression's 76 on the exam needs none?

- A. Because trees are less accurate
- B. Because the fair count is always lower
- C. Because a tree gives every order of a leaf the same score, so the 5% cut falls among many tied orders and the table order (oldest first) decided who was called; the logistic regression gives almost every order its own score, so there are no ties to share
- D. Because the logistic regression is calibrated

**Your answer:**

**7.** *(review: 'A decision tree: the best question')* Some training orders have no distance. What does scikit-learn 1.10's tree do with them when it looks for the best question?

- A. For each threshold it tries the missing orders on the left and on the right, and also "present against missing", keeps the side that gives the best gain and stores it in the tree (`missing_go_to_left`)
- B. It drops them from training
- C. It fills them with the median distance first
- D. It always sends them to the left

**Your answer:**

**8.** *(review: 'Is the difference real?')* Why is a paired bootstrap range of "new minus old" much narrower than an unpaired one (±0.08 against ±0.20 on that page)?

- A. Because it uses more draws
- B. Because every draw scores both versions on the same cases, so the luck of which cases happen to be easy, the same for both, cancels out; only the cases where the two differ move the difference
- C. Because it leaves out the hard cases
- D. Because it assumes the two versions are equal

**Your answer:**

**9.** *(review: 'An honest exam: validation')* A model with one more input, each seller's past share of late orders, beat the plain model by +0.036 AUC with a random split of the training orders, "maybe +0.004" with a split by time, and lost on the exam (0.7098 against 0.7343). What made the random split look so good?

- A. In a random split, half of the training orders lie in the future of the order being scored, so the seller's "past" share was partly computed from later orders of the same stormy weeks: answers nobody knew at the time leaked into the input
- B. The random split had more orders
- C. Random splits always give higher AUC by chance
- D. The seller's share was computed with a bug

**Your answer:**

**10.** *(review: 'The threshold is a business decision')* That page put a price on each box (a call R$ 5, a late parcel nobody warned about R$ 80, a warned one R$ 20). What is the **expected cost** of a rule such as "call the 930 riskiest orders"?

- A. The price of one call times 930
- B. Each box's count times its price, added up and divided by the number of orders: the average cost of one order under that rule
- C. The number of late orders missed
- D. The AUC times the total price

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What the three libraries share, the second-order leaf and gain, how each one grows its trees, finds questions fast, reads categories and missing values, the race on the backtest, which settings matter, richer inputs, the exam, the graphics card, and the differences in one table. Every new word is explained the first time it appears. Every number about the shop comes from the six scripts of [`labs/147-xgboost-lightgbm-and-catboost/`](../../labs/147-xgboost-lightgbm-and-catboost/) (practice steps 1 to 5), run on this server; their full output is in [`results.md`](../../labs/147-xgboost-lightgbm-and-catboost/results.md).

### 1. Three libraries, one idea

All three are **gradient boosted decision trees** (often written GBDT): the model of 'Gradient boosting for any loss', a start value plus a sum of small trees, each fit to the slope of the loss and shrunk by the learning rate. What they add is engineering and a few ideas of their own:

| Library | From | Paper | Its own ideas |
|---|---|---|---|
| **XGBoost** ("extreme gradient boosting") | Tianqi Chen, University of Washington, 2014 | Chen and Guestrin, *XGBoost: A Scalable Tree Boosting System*, KDD 2016 | the leaf weight and the gain from the slope **and** the curvature of the loss, with a penalty on leaves (part 2); a learned direction for missing values; the weighted quantile sketch; a design for data bigger than memory |
| **LightGBM** ("light gradient boosting machine") | Microsoft, 2016 | Ke and others, *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*, NeurIPS 2017 | histograms everywhere, trees grown leaf by leaf (part 3), GOSS and EFB (part 4), categories split into two groups (part 5) |
| **CatBoost** ("categorical boosting") | Yandex, 2017 | Prokhorenkova and others, *CatBoost: unbiased boosting with categorical features*, NeurIPS 2018 | ordered target statistics for categories and ordered boosting (part 5), symmetric trees (part 3) |

Our versions on this server: xgboost 3.5.0, lightgbm 4.7.0, catboost 1.2.10. Each has a scikit-learn style class (`XGBClassifier`, `LGBMClassifier`, `CatBoostClassifier`) with `fit()` and `predict_proba()`, so the lab trains all of them through one function, `fit_predict()` in [`common.py`](../../labs/147-xgboost-lightgbm-and-catboost/common.py). An analogy for the whole page: three car makers build on the same engine design (boosting); they differ in the gearbox, the tires and the fuel they accept, and the question is which one fits our roads.

### 2. Second-order gradients: the leaf and the gain of the XGBoost paper

'Gradient boosting for any loss' fit each tree to y − p with the squared error, then rewrote each leaf with a Newton step. The XGBoost paper (section 2.2) puts the slope and the curvature into the choice of the question itself. For every training order i, at the model's current raw score:

> g_i = ∂L ÷ ∂F = p_i − y_i  (the **gradient**: the slope of the loss along the raw score)

> h_i = ∂²L ÷ ∂F² = p_i (1 − p_i)  (the **hessian**: the slope of the slope, the curvature)

Read them as "g is the probability minus the label; h is the probability times one minus it". (∂ means "the slope along this one quantity"; ∂² means taking the slope twice.) A late order (y = 1) at p = 0.5 has g = −0.5 ("raise its score") and h = 0.25. "Second-order" means using the curvature too, not only the slope.

Approximate the loss of a new tree around the current scores by its slope and curvature (the second-order Taylor approximation: the same trick as fitting a parabola to the bottom of a valley), add the paper's penalty for big leaves, ½ λ w² for every leaf weight w (λ, "lambda", is XGBoost's `reg_lambda`, 1 by default), plus γ (gamma) for every leaf. For one leaf that holds the orders with sums G = Σ g_i and H = Σ h_i, the best weight is (the paper's equation 5):

> w* = −G ÷ (H + λ)

Read it as "the leaf weight is minus the sum of the gradients divided by the sum of the hessians plus lambda". With λ = 0 it is Σ(y − p) ÷ Σ p(1 − p), exactly the Newton step of 'Gradient boosting for any loss'. λ pulls every leaf towards 0, most of all the leaves with little curvature: the leaf of one confident order that exploded to 10,000 on that page would get 1 ÷ (0.0001 + 1) ≈ 1 with λ = 1.

The **gain** of a question that splits a node into a left side (G_L, H_L) and a right side (G_R, H_R) is how much the approximate loss falls (the paper's equation 7):

> gain = ½ [ G_L² ÷ (H_L + λ) + G_R² ÷ (H_R + λ) − (G_L + G_R)² ÷ (H_L + H_R + λ) ] − γ

Read it as "half of: the left side's score plus the right side's score minus the score of the node unsplit, then minus gamma", where each score is G² ÷ (H + λ). The tree takes the question with the largest gain, and keeps it only if the gain is positive.

**Worked, on the six orders of 'Gradient boosting for any loss'** ([`inside.py`](../../labs/147-xgboost-lightgbm-and-catboost/inside.py) part 1): distances 100 to 600 km, late = 0, 0, 1, 0, 1, 1, every order starting at p = 0.5. So g = +0.5, +0.5, −0.5, +0.5, −0.5, −0.5 and every h = 0.25. Take the question "distance < 250?" with λ = 1:

- left (100, 200 km): G_L = 0.5 + 0.5 = **+1.0**, H_L = 0.25 + 0.25 = **0.5**; leaf weight −1.0 ÷ (0.5 + 1) = **−0.6667**
- right (300 to 600 km): G_R = −0.5 + 0.5 − 0.5 − 0.5 = **−1.0**, H_R = **1.0**; leaf weight 1.0 ÷ (1.0 + 1) = **+0.5**
- gain = ½ [1.0² ÷ 1.5 + 1.0² ÷ 2.0 − 0² ÷ 2.5] = ½ (0.6667 + 0.5) = **0.5833**

The other questions gain less (150: 0.1556, 350: 0.1429, 550: 0.1556) except 450, which ties at 0.5833 (four orders left, two right: the mirror image). XGBoost, trained with the same settings (one tree of depth 1, learning rate 1, `base_score=0.5` so that every order starts at p = 0.5, `min_child_weight=0`), printed:

```
0:[f0<300] yes=1,no=2,missing=2,gain=1.16666663,cover=1.5
	1:leaf=-0.666666687,cover=0.5
	2:leaf=0.5,cover=1
```

The question `f0<300` sends 100 and 200 left (its threshold is a bin edge, part 4), the leaves are **−0.6667** and **+0.5** as by hand, and the **cover** is H: 0.5 on the left, 1.0 on the right, 1.5 at the root. One thing differs: the dump says gain = **1.1667**, twice ours. XGBoost reports the bracket **without the ½**. Its `gamma` setting is compared with that same number: with `gamma=1.1` the question stayed, with `gamma=1.2` the tree became a single leaf. So the library's numbers are on a scale twice the paper's: `gamma=1.2` in XGBoost is γ = 0.6 in the paper's formula, and 0.6 is more than the 0.5833 this question gains. With λ = 0 the dump gives leaves **−2** and **+1** (gain 3 = 2 × 1.5): the Newton leaves of the six orders on 'Gradient boosting for any loss'.

Two settings of XGBoost are now readable: `min_child_weight` is the least H a leaf may hold ("Minimum sum of instance weight (hessian) needed in a child", its documentation), a leaf brake in units of curvature; and `reg_lambda` is the λ above. LightGBM uses the same leaf formula (its `lambda_l2`, 0 by default; `min_sum_hessian_in_leaf`; `min_gain_to_split` for γ) and CatBoost too (`l2_leaf_reg`, 3 by default, with `leaf_estimation_method="Newton"`).

### 3. How each library grows its trees

All three grow a tree one question at a time, but in a different order:

- **Level by level (depth-wise):** split every node of a level, then go one level down, until `max_depth`. XGBoost's default (`grow_policy="depthwise"`, `max_depth=6`). Like a gardener who trims every branch of the hedge to the same height.
- **Leaf by leaf (leaf-wise, also called best-first):** always split the one leaf, anywhere in the tree, whose best question gains the most, until there are `num_leaves` leaves. LightGBM's way (`num_leaves=31`, `max_depth=-1`: no limit), and XGBoost's `grow_policy="lossguide"`. LightGBM's documentation: with the number of leaves fixed, leaf-wise trees "tend to achieve lower loss than level-wise algorithms", but "may cause over-fitting when #data is small". Like a gardener who always cuts where the most is to gain.
- **Symmetric (oblivious):** every node of a level asks **the same question**. CatBoost's default (`grow_policy="SymmetricTree"`, `depth=6`): "all leaves from the last tree level are split with the same condition" (its documentation). A tree of depth 6 is 6 questions and 2⁶ = 64 leaves.

Measured on the 57,317 fit orders (the orders bought before March 2018), 100 trees each, the three inputs (`inside.py` part 2):

| Library and growth | Depth of the trees (min, median, max) | Leaves (min, median, max) |
|---|---|---|
| XGBoost, depth-wise, `max_depth=6` | 6, 6, 6 | 8, 41, 62 |
| XGBoost, loss-guided, `max_leaves=31` | 8, 11, 21 | 31, 31, 31 |
| LightGBM, leaf-wise, `num_leaves=31` | 8, 11, 20 | 31, 31, 31 |
| CatBoost, symmetric, `depth=6` | 6, 6, 6 | 64, 64, 64 |

The leaf-wise trees went 20 questions deep on one side while staying shallow elsewhere: with 31 leaves a depth-wise tree could reach only depth 5 (32 leaves). XGBoost's depth-6 trees stopped short of 64 leaves (median 41) when no question was worth asking. CatBoost's first tree asked, one per level: `promised_days > 94.5`, `promised_days > 24.5`, `promised_days > 32.5`, `distance_km > 923.4`, `promised_days > 26.5`, `promised_days > 31.5`: six questions, 64 leaves, and every order's leaf is a 6-digit binary number, one digit per answer.

Why symmetric trees? A symmetric tree is a weaker learner (one question must suit every node of its level), which works as a brake against overfitting, and it predicts fast: no walk down a branching path, only 6 comparisons that build an index. The race measured it: CatBoost scored 20,550 orders with **1,000** trees in 14.7 ms on one thread, LightGBM with **100** leaf-wise trees in 78.0 ms (part 8).

### 4. Finding questions fast: bins, the sketch, GOSS and EFB

'A decision tree: the best question' sorted every column once and tried a threshold between each two neighboring values: for the distance, 54,203 different values on the fit orders. The libraries cut each input into **bins** first (`inside.py` part 3):

| Input | Different values | LightGBM bins (`max_bin=255`) | XGBoost cut points (`max_bin=256`) |
|---|---|---|---|
| distance_km | 54,203 | 255 | 257 |
| weight_kg | 2,173 | 255 | 257 |
| promised_days | 94 | 80 | 95 |

A node then adds up G and H per bin in one pass over its orders (a **histogram**) and tries at most 255 thresholds per input. A second trick halves the work: the histogram of one child is the parent's minus the other child's (LightGBM's documentation calls it "histogram subtraction"), so only the smaller child is counted.

**Where do the bin edges go?** At quantiles of each input, so each bin holds about the same number of orders. XGBoost's paper adds the **weighted quantile sketch**: edges placed so that each bin holds about the same **sum of hessians**, because in the gain each order counts with its weight h (an order the model is already sure about, with h near 0, matters little). "Sketch" means a small summary that finds approximate quantiles without sorting all the data. XGBoost's documentation describes its three `tree_method`s:

- `exact`: "Enumerates all split candidates": every distinct value, the algorithm of the earlier pages.
- `approx`: "runs sketching before building each tree using all the rows", with the "Hessian ... used as weights during sketch".
- `hist` (the default; `auto` is the same): "runs sketching before training using only user provided weights instead of hessian ... the fastest algorithm as it runs sketching only once".

Measured: 300 trees of depth 4, learning rate 0.05, validation months March to May:

| tree_method | Fit, 1 thread | Fit, 8 threads | Validation AUC |
|---|---|---|---|
| exact | 5.739 s | 4.238 s | 0.6748 |
| approx | 3.960 s | 1.130 s | 0.6724 |
| hist | **0.736 s** | **0.345 s** | 0.6726 |

`hist` was 7.8 times faster than `exact` on one thread, with an AUC 0.002 lower. More bins mostly cost time: LightGBM with `max_bin` 7, 15, 63, 255, 1,023 and 16,383 reached validation AUCs of 0.6621, 0.6710, 0.6706, 0.6708, 0.6756 and 0.6739; only 7 bins was clearly worse, and 16,383 bins took 1.50 s against 0.63 s.

**LightGBM's two tricks** (its paper, briefly):

- **GOSS** (gradient-based one-side sampling, `data_sample_strategy="goss"`): keep the orders with the largest gradients (the top 20%, `top_rate=0.2`), the ones the model still gets most wrong, and a random 10% of the rest (`other_rate=0.1`), weighted up so that the sums stay fair. A teacher who rereads every exam that failed and a few of those that passed.
- **EFB** (exclusive feature bundling, `enable_bundle=True` by default): columns that are never non-zero in the same row, such as one-hot columns (one column per category, 1 in the column of the order's category), are packed into one column, so histograms are built for fewer columns.

On our small table neither paid off (`inside.py` part 4, 300 trees of 15 leaves, one thread): all rows 0.623 s and AUC 0.6708, GOSS 1.242 s and 0.6681, a random 30% of the rows 1.089 s and 0.6589. On 126 columns (the 3 inputs plus 123 one-hot columns of the customer state, the seller state and the product category, 2.4% of their cells non-zero): 0.936 s with bundling, 0.974 s without, the same AUC 0.7060. These tricks were built for millions of rows and thousands of sparse columns; on 57,317 rows and a few columns, the fixed costs of sampling and bundling are as large as what they save.

### 5. Categories: three ways, and a leak to avoid

A **category** is a column of words with no order: a state, a product category, a seller. A tree needs questions it can ask about it:

- **One-hot:** one column per value; the tree asks "is the state SP?". Fine for a few values, hopeless for 2,000 sellers.
- **LightGBM** (`categorical_feature`, or pandas' `category` type): for more than `max_cat_to_onehot=4` values it sorts the values by sum_gradient ÷ sum_hessian, their mean step, and finds the best cut of that sorted list into two groups (its documentation: "about O(k * log(k))" for k values), with `cat_smooth=10` against values with few orders.
- **XGBoost** (`enable_categorical=True` with pandas' `category` type): one-hot splits ("value == category") by default; `max_cat_to_onehot=1` switches to the two-group partition.
- **CatBoost** (`cat_features`): replaces each value by a **target statistic**, a number made from the labels, such as the share of late orders of that seller.

The danger of a target statistic: if it is computed on the same orders the model learns from, each order's own label is inside its own input. A seller with 3 orders, 1 late, gets 1/3; the late order "sees" itself in it. That is **target leakage** ('Leakage: when the answer hides in the data'), and the CatBoost paper calls the result a "prediction shift". Measured with the seller as the category (`inside.py` part 5: fit orders before March 2018, validation March to May; 1,965 sellers in the fit orders, 10.5% of validation orders from a seller never seen there):

| Model (300 trees, rate 0.05) | AUC on the fit orders | Validation AUC |
|---|---|---|
| LightGBM, 3 inputs | 0.7174 | 0.6678 |
| LightGBM + naive share late of the seller (same rows, smoothed) | **0.8011** | **0.6498** |
| LightGBM + seller as `categorical_feature` | 0.8418 | 0.6655 |
| CatBoost + seller as a category (ordered statistics, `Plain` boosting) | 0.7510 | **0.6754** |
| CatBoost + seller as a category, `Ordered` boosting | 0.7401 | 0.6724 |
| LightGBM + the seller's history before each purchase (part 9) | 0.7713 | 0.6570 |

The naive share made the model look much better on the orders it learned from (0.8011) and **worse** on new months than no seller at all (0.6498 against 0.6678): a textbook leak. LightGBM's own category split overfit too (0.8418 against 0.6655). CatBoost's way was the best on validation.

**Ordered target statistics.** CatBoost shuffles the training rows into a random order and computes each row's statistic **only from the rows before it** in that order. Its documentation gives, for a yes/no label:

> avg_target = (countInClass + prior) ÷ (totalCount + 1)

Read it as "the number of earlier rows with this value that were late, plus a prior, divided by the number of earlier rows with this value plus one". **Worked:** a seller's rows in the shuffled order are late, on time, late; with prior 0.05 the three rows get (0 + 0.05) ÷ (0 + 1) = 0.05, then (1 + 0.05) ÷ (1 + 1) = 0.525, then (1 + 0.05) ÷ (2 + 1) = 0.35. No row's own label is in its own number, as at prediction time, when the label is unknown. The same idea runs through **ordered boosting** (`boosting_type="Ordered"`): the slope of each row is computed with a model that has not learned from that row. It costs time; CatBoost's documentation says it "usually provides better quality on small datasets", and the default on the processor is `Plain`. Here `Ordered` trained a little less tightly on the fit orders (0.7401 against 0.7510) and scored a little lower on validation (0.6724 against 0.6754).

### 6. Missing values: where does a hole go?

476 of the orders have no distance and 16 no weight. Each library routes a missing value (NaN, "not a number") in its own way:

- **XGBoost:** the paper's **sparsity-aware split finding**: at every question it tries the missing orders on both sides and stores the better side as the default direction (`missing=` in the dump).
- **LightGBM:** the same idea (`use_missing=true`): each question stores `default_left`, true or false.
- **CatBoost:** `nan_mode="Min"` by default: "Missing values are processed as the minimum value (less than all other values)", and "a split that separates missing values from all other values is considered" (its documentation); `"Max"` puts them above every value.
- **scikit-learn's histogram version** learns a side like XGBoost; our own trees try both sides ('A decision tree: the best question').

`inside.py` part 6 made 2,000 orders, late when farther than 500 km, and 200 more with no distance, all late (50 trees of depth 2). Every library learned that a hole means late: chance of late for no distance 0.999 (XGBoost), 1.000 (LightGBM), 0.998 (CatBoost `Min`), 1.000 (CatBoost `Max`), against 0.001 or less at 100 km. XGBoost's first question was `f0<500.522095 ... missing=2`: missing goes to node 2, the far side; LightGBM's `default_left False`, the same. The lesson is not which library is right: none fills holes by itself, each learns a side from the training orders, so a hole that means something new after training (a broken zip code table, say) goes wherever the old holes went.

### 7. The race on the backtest

**The protocol, fixed by the phase before this page:** choose on a **rolling backtest** ("as if we had used it back then"): four **folds**, each training on every order before a block of three months and testing on the block. The fourth fold is the validation months of the earlier pages. The exam is not used to choose.

| Fold | Trained on | Late there | Tested on | Late there | Leo's list |
|---|---|---|---|---|---|
| 1 | 11,064 orders before June 2017 | 4.04% | 11,200, June to August 2017 | 2.90% | 560 calls |
| 2 | 22,264 before September 2017 | 3.47% | 15,916, September to November 2017 | 8.00% | 796 |
| 3 | 38,180 before December 2017 | 5.36% | 19,137, December 2017 to February 2018 | 9.09% | 957 |
| 4 | 57,317 before March 2018 | 6.60% | 20,550, March to May 2018 | 10.11% | 1,028 |

With **early stopping**, the number of trees is chosen inside each fold on an **inner holdout**: the last three months of the fold's own training orders are held back, the model learns from the orders before them and stops after 50 trees without a lower log loss on the held-back months; then it is trained again on all the fold's orders with that number of trees. The test block is never seen.

The candidates: the course's logistic regression; our boosting from `src/scratch` with the settings of 'Gradient boosting for any loss' (74 trees of depth 6, leaves of 1,000 orders, `subsample=0.2`); `HistGradientBoostingClassifier` with the same settings; the three libraries with **their own defaults**; and the three with **one shared recipe**: learning rate 0.05, trees of depth 4 (LightGBM: 15 leaves), early stopping, and CatBoost told to start from the average (see below). [`race.py`](../../labs/147-xgboost-lightgbm-and-catboost/race.py):

| Model | AUC fold 1 | fold 2 | fold 3 | fold 4 | **Mean AUC** | Leo (fair, mean) | ECE | Brier |
|---|---|---|---|---|---|---|---|---|
| logistic regression (course) | **0.6145** | **0.6031** | 0.5935 | 0.6604 | 0.6179 | 151.5 | 0.0346 | 0.06906 |
| ours (`src/scratch`), 74 trees | 0.5115 | 0.5743 | 0.6109 | **0.6929** | 0.5974 | 147.2 | 0.0333 | 0.06887 |
| HistGradientBoosting, 74 trees | 0.5863 | 0.5813 | 0.6287 | 0.6847 | **0.6202** | **162.4** | 0.0334 | **0.06871** |
| XGBoost defaults | 0.5377 | 0.5506 | 0.5975 | 0.6359 | 0.5804 | 128.4 | 0.0402 | 0.07076 |
| LightGBM defaults | 0.5695 | 0.5579 | 0.6193 | 0.6662 | 0.6032 | 136.5 | 0.0344 | 0.06965 |
| CatBoost defaults | 0.5729 | 0.5562 | 0.6173 | 0.6569 | 0.6008 | 142.6 | 0.0338 | 0.06953 |
| XGBoost, shared recipe | 0.5748 | 0.5698 | **0.6310** | 0.6836 | 0.6148 | 155.3 | **0.0331** | 0.06894 |
| LightGBM, shared recipe | 0.5694 | 0.5741 | 0.6197 | 0.6857 | 0.6122 | 150.1 | 0.0344 | 0.06913 |
| CatBoost, shared recipe | 0.5908 | 0.5781 | 0.6291 | 0.6805 | 0.6196 | 156.1 | 0.0342 | 0.06900 |
| CatBoost, shared, starting from 0 | 0.6087 | 0.5733 | 0.6033 | 0.6583 | 0.6109 | 156.8 | 0.0663 | 0.07265 |

How to read it:

- **Defaults lost to every careful version** (0.5804 to 0.6032). XGBoost's default learning rate is 0.3 with 100 trees of depth 6, LightGBM's 0.1 with 100 trees of 31 leaves, CatBoost's 1,000 trees with a learning rate it picks itself: all tuned for bigger, steadier data than three inputs whose meaning drifts.
- **With one shared recipe the three libraries landed within 0.0074 of each other** (0.6122 to 0.6196), and close to the logistic regression (0.6179). The library matters less than the recipe.
- **The boosted models win the later folds and lose the early ones.** Fold 1 trained on 11,064 orders; the trees fit that little data less well than a straight line. On fold 4, the spring, our boosting, the histogram version and the three shared recipes all beat the course model (0.6805 to 0.6929 against 0.6604), as the earlier pages found.
- **Early stopping chose few trees**: 3 to 39 for LightGBM, 7 to 83 for XGBoost (the `trees` of `results.md`). The share of late orders jumps from block to block (3.47% in the training part of fold 2, 8.00% in its test), and the held-back months always differ from the months before them, so extra trees that fit old details stop paying early.
- **A start value that cost CatBoost its calibration.** For the log loss CatBoost's documentation sets `boost_from_average` to False by default: every order starts at a raw score of 0, a 50% chance, while XGBoost and LightGBM start from the log-odds of the share of late orders. With 1,000 trees that does not matter; with early stopping after 26 to 113 trees at rate 0.05, the chances were still too high: ECE **0.0663** against 0.0342 with `boost_from_average=True`, and a worse Brier score (0.07265 against 0.06900).

**Speed** (`race.py` part 3: train on the 57,317 fit orders, score the 20,550 spring orders, medians of 3 runs):

| Model | Fit, 1 thread | Fit, 8 threads | Predict, 1 thread | Predict, 8 threads |
|---|---|---|---|---|
| logistic regression | 0.037 s | | 2.8 ms | |
| ours, 74 trees (NumPy, one process) | 2.105 s | | 138.6 ms | |
| HistGradientBoosting, 74 trees | 0.217 s | | 53.1 ms | |
| XGBoost defaults (100 trees) | 0.343 s | 0.141 s | 30.3 ms | 6.6 ms |
| LightGBM defaults (100 trees) | 0.283 s | 0.160 s | 78.0 ms | 16.8 ms |
| CatBoost defaults (1,000 trees) | 9.801 s | 4.711 s | 14.7 ms | 11.0 ms |
| XGBoost, 300 trees of depth 4 | 0.753 s | 0.357 s | 58.3 ms | 10.1 ms |
| LightGBM, 300 trees of 15 leaves | 0.626 s | 0.320 s | 311.1 ms | 45.3 ms |
| CatBoost, 300 trees of depth 4 | 2.475 s | 1.172 s | 5.4 ms | 5.5 ms |

For the same 300 trees, XGBoost and LightGBM trained 3 to 4 times faster than CatBoost, and CatBoost predicted 10 to 60 times faster than both on one thread (5.4 ms against 58.3 and 311.1: symmetric trees, part 3). Our own NumPy boosting was 10 times slower than scikit-learn's histogram version. Every one of them trained in seconds: on 57,317 orders the choice is about quality, not hardware.

**The thread trap** ([`threads_and_gpu.py`](../../labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py) part 1). The earlier pages set `OMP_NUM_THREADS=1`, an environment variable read by OpenMP (the thread pool that XGBoost and scikit-learn use), to keep timings honest. XGBoost asked for 8 threads (`n_jobs=8`) took **0.764 s** with `OMP_NUM_THREADS=1` and **0.404 s** without it: the variable silently held it near one thread. So the lab runs with `OMP_NUM_THREADS=8` and gives every library its threads explicitly, and holds scikit-learn's histogram version to one thread for its timing with `threadpoolctl` (a small library that limits the thread pools of other libraries).

### 8. Which settings matter most

[`settings_study.py`](../../labs/147-xgboost-lightgbm-and-catboost/settings_study.py) starts from LightGBM's shared recipe (mean backtest AUC 0.6122) and changes **one setting at a time**, scored on the same four folds. The spread of the mean AUC within each group says how much that setting can move the score here:

| Group of settings | Values tried | Mean AUC, worst to best | Spread |
|---|---|---|---|
| row and column sampling | `subsample` 1.0, 0.8, 0.5, 0.2; `colsample_bytree` 0.67, 0.34 | 0.5750 (1 column of 3 per tree) to 0.6160 (2 of 3) | 0.0410 |
| size of the trees | `num_leaves` 3 to 255; `max_depth` 2 and 4 | 0.5757 (255 leaves) to 0.6128 (depth 4) | 0.0371 |
| learning rate and number of trees | rates 0.3 to 0.01 with early stopping; 50, 300, 1,000 trees without | 0.5891 (1,000 trees) to 0.6182 (50 trees) | 0.0290 |
| leaf brake | `min_child_samples` 5, 20, 200, 1,000, 3,000 | 0.6002 (3,000) to **0.6222** (1,000) | 0.0221 |
| bins | `max_bin` 7 to 1,023 | 0.5996 (7) to 0.6134 (15) | 0.0138 |
| regularization | `reg_lambda` 0 to 1,000; `min_split_gain` 1 and 5 | 0.6116 to 0.6214 (`reg_lambda` 1,000) | 0.0099 |

What these numbers say on our orders:

- **Too much capacity hurts most.** 255 leaves (0.5757), 1,000 trees without stopping (0.5891), and a model that sees one input per tree (0.5750) did the worst. With three inputs and a pattern that drifts, the model must stay small.
- **The leaf brake helps, up to a point**: leaves of at least 1,000 orders gave the best single change (0.6222), 3,000 was too many (fold 1 has only 11,064 orders). The same lesson as 'Gradient boosting for any loss' found with our own boosting.
- **The learning rate hardly mattered once early stopping chose the trees** (0.6056 to 0.6122 from 0.1 to 0.01; 0.3 gave 0.5958): smaller steps only took more trees (rate 0.01: 23 to 147). And early stopping on the inner holdout was beaten by a **fixed** 50 trees (0.6182 against 0.6122): with the drift of part 7, the held-back months are a noisy guide.
- **Bins and regularization moved the score least** (spreads 0.0138 and 0.0099).
- For XGBoost, depth 4 beat 2, 6 and 8 (0.6148 against 0.6123, 0.6096, 0.6016); for CatBoost, `l2_leaf_reg=30` gave 0.6266, the best boosted model on the three inputs.

Two remedies for the summer that the phase planned to test here: **monotone constraints** (`monotone_constraints=[1, 0, -1]`: the chance of late may only rise with the distance and only fall as the promise grows) gave 0.6194, and training on the **last 6 or 12 months only**, 0.6099 and 0.6095. The rule written in the script, before the exam: the best single change of groups a to f, `min_child_samples=1000`, goes to the exam as "LightGBM, best setting of the study", next to the two remedies.

These are one-at-a-time changes: they show which knobs are sensitive, not the best combination. Searching combinations without fooling yourself is the work of 'Tuning without fooling yourself'.

### 9. Richer inputs, in a lab copy

The product has one path for its inputs, `features.py` ('One feature, two codes: training-serving skew'); a page that adds an input measures it apart from a change of model. So the richer inputs live in [`richer_inputs.py`](../../labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py), with a note at its top: if the product ever uses them, they must be written in `features.py`. Every input is known at the moment of the purchase:

| Input | What it is |
|---|---|
| `slack` | `promised_days` minus the usual delivery days for the order's distance (the median of 20 distance bands, learned **inside each fold** on its training orders only): how generous the promise is for that distance |
| `seller_late_rate`, `seller_orders` | the first seller's share of late orders among **its own orders delivered before this purchase**, smoothed: (late + 20 × prior) ÷ (orders + 20), with the prior the shop's share at that time; and how many such orders there were |
| `n_items`, `n_sellers`, `price`, `freight`, `same_state` | items in the order, sellers who ship it, total price and delivery fee (reais), 1 if the seller and the customer share a state |
| `customer_state`, `seller_state`, `category` | categories: 27 customer states, 22 seller states, 74 product categories |

**The seller's history without leakage.** 'An honest exam: validation' built a seller's past share with a random split and saw it "win" by +0.036 because later orders leaked into it. Here every delivered order becomes an event at its **delivery** time (when its lateness became known), and pandas' `merge_asof` (a join that takes, for each order, the last event strictly before its purchase time) finds the seller's record right before the purchase. **Worked:** a seller's orders delivered on 2, 9 and 20 March, the second one late; for a purchase on 15 March only the first two count: 1 late of 2, rate (1 + 20 × 0.07) ÷ (2 + 20) = 0.109 with a prior of 0.07. 5.5% of the orders came from a seller with no delivered order before; the share late rose from 5.29% in the lowest quarter of `seller_late_rate` to 7.92% in the third (7.29% in the top quarter).

**The calendar was left out, on the backtest.** The first version had the weekday and the month. LightGBM with them: 0.6258; without: 0.6408. A month names a period: a tree learns "November is late", true in November 2017 (the month of Black Friday) and not a rule for the next year.

The backtest of the richer models (settings fixed before: LightGBM with `min_child_samples=1000`, XGBoost and CatBoost with their shared recipes; early stopping inside each fold):

| Model | Fold 1 | Fold 2 | Fold 3 | Fold 4 | **Mean AUC** | Leo (fair) | ECE |
|---|---|---|---|---|---|---|---|
| logistic regression (course) | 0.6145 | 0.6031 | 0.5935 | 0.6604 | 0.6179 | 151.5 | 0.0346 |
| logistic + slack | 0.6175 | 0.6093 | 0.6339 | 0.7042 | 0.6412 | 164.8 | 0.0343 |
| logistic + extra numbers | 0.6097 | 0.5541 | 0.6527 | 0.6671 | 0.6209 | 149.8 | 0.0263 |
| LightGBM, 3 inputs | 0.5997 | 0.5713 | 0.6285 | 0.6894 | 0.6222 | 156.0 | 0.0353 |
| LightGBM + slack | 0.6028 | 0.5640 | 0.6335 | 0.6936 | 0.6235 | 164.3 | 0.0361 |
| LightGBM + numbers + categories | 0.5923 | 0.5916 | 0.6781 | 0.7010 | 0.6408 | **192.9** | 0.0286 |
| XGBoost + numbers + categories | 0.5952 | 0.5925 | **0.6854** | 0.7018 | **0.6437** | 157.3 | **0.0248** |
| CatBoost + numbers + categories | 0.5788 | 0.5807 | 0.6792 | **0.7050** | 0.6359 | 162.0 | 0.0248 |

The richer boosted models beat the course model on the backtest's mean (by up to +0.0258) and on its last two folds, and still lost the first two. The slack alone lifted the logistic regression as much (0.6412). The best backtest model of the whole lab: **XGBoost with the extra numbers and the categories**.

### 10. The exam, once

**The rule, written in [`exam.py`](../../labs/147-xgboost-lightgbm-and-catboost/exam.py) before it ran:** every candidate comes from the backtest; the backtest winner is the highest mean AUC; a candidate "beats the course model" only if the 95% paired bootstrap range of its exam AUC minus the course model's does not lie entirely below 0, **and** its Leo's list (fair count) is not below the course model's 76 by more than the range of that difference. This is the replacement rule 'A stronger model takes over' will apply; this page reports it. Every candidate is trained on the 77,867 orders before June 2018 (trees by early stopping on March to May, as in every fold) and scored once on the 18,603 orders of June to August (3.61% late, 930 calls).

| Candidate | Backtest mean AUC | Exam AUC | Exam AUC − course (95% range) | Leo (of 930) | Leo − 76 (95% range) | ECE |
|---|---|---|---|---|---|---|
| logistic regression (course) | 0.6179 | **0.7343** | | 76.0 | | 0.0535 |
| ours (`src/scratch`) | 0.5974 | 0.5244 | −0.2098 (−0.2342 to −0.1863) | 76.0 | +0.0 (−10.0 to +12.0) | 0.0537 |
| HistGradientBoosting | 0.6202 | 0.5871 | −0.1472 (−0.1662 to −0.1288) | 80.0 | +4.0 (−7.0 to +16.0) | 0.0531 |
| XGBoost, shared recipe | 0.6148 | 0.5854 | −0.1489 (−0.1678 to −0.1305) | 78.0 | +2.0 (−8.0 to +13.0) | 0.0515 |
| LightGBM, shared recipe | 0.6122 | 0.5778 | −0.1565 (−0.1755 to −0.1376) | 81.0 | +5.0 (−5.0 to +17.0) | 0.0517 |
| CatBoost, shared recipe | 0.6196 | 0.5845 | −0.1498 (−0.1690 to −0.1322) | 87.0 | +11.0 (+1.0 to +22.0) | 0.0526 |
| LightGBM, best setting of the study | 0.6222 | 0.5702 | −0.1641 (−0.1842 to −0.1450) | 79.0 | +3.0 (−9.0 to +14.0) | 0.0518 |
| LightGBM, monotone (+, 0, −) | 0.6194 | 0.6032 | −0.1311 (−0.1497 to −0.1140) | 82.0 | +6.0 (−5.0 to +19.0) | 0.0587 |
| LightGBM, last 6 months only | 0.6099 | 0.4885 | −0.2458 (−0.2715 to −0.2198) | 74.1 | −1.9 (−14.4 to +9.0) | 0.0763 |
| logistic + slack | 0.6412 | 0.6420 | −0.0923 (−0.1055 to −0.0801) | **95.0** | +19.0 (+6.0 to +32.0) | 0.0579 |
| logistic + extra numbers | 0.6209 | 0.6347 | −0.0996 (−0.1135 to −0.0854) | 82.0 | +6.0 (−7.0 to +19.0) | 0.0797 |
| LightGBM + slack | 0.6235 | 0.5701 | −0.1642 (−0.1840 to −0.1453) | 73.0 | −3.0 (−12.0 to +9.0) | 0.0519 |
| LightGBM + numbers + categories | 0.6408 | 0.5918 | −0.1425 (−0.1636 to −0.1206) | 87.0 | +11.0 (−8.0 to +29.0) | 0.0703 |
| **XGBoost + numbers + categories** (backtest winner) | **0.6437** | 0.5796 | −0.1547 (−0.1750 to −0.1339) | 67.0 | −9.0 (−23.0 to +8.0) | 0.0698 |
| CatBoost + numbers + categories | 0.6359 | 0.5789 | −0.1554 (−0.1767 to −0.1336) | 77.0 | +1.0 (−14.0 to +18.0) | 0.0700 |

1,000 paired draws, seed 0. **No candidate passes the rule**: every AUC range lies far below 0. The backtest winner scored 0.5796. The best boosted model on the exam, the monotone LightGBM (0.6032), was the remedy that helped most and still lost by 0.13. Only Leo's list held up for two of them: the CatBoost of the shared recipe caught 87 against 76 (range +1.0 to +22.0), and the logistic regression with the slack caught 95 (+6.0 to +32.0): their top 5% was better while the whole ranking was much worse.

**Why the summer.** 'A decision tree: the best question', 'Boosting on stumps' and 'A forest of random trees' found the cause: in June to August 2018 the shop cut its promises, most of all for near orders, and near orders became the late ones. `exam.py` part 5 measured how far outside the training range that went: **21.3%** of the exam orders had promises shorter than 13 days, the 5th percentile of the training orders (median promise 28, 20 and 14 days in June, July and August). A tree is a step function: beyond the last threshold it saw, its prediction stays flat, while the logistic regression's line keeps leaning, and its weight on `promised_days` carried the summer. No library changes that; it is a property of trees.

The honest result for Kenji and for the next page: the three libraries race each other closely, and none of them, with these inputs, replaces the course model on the same exam. 'A stronger model takes over' applies the rule and decides what the product does.

### 11. A graphics card, measured

[`threads_and_gpu.py`](../../labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py) part 2, on one free Tesla V100 of this server, 300 trees, against 8 processor threads; the bigger table is the fit orders copied 20 times (made only to see how the times grow); medians of 3 after a first run:

| Library | 57,317 rows, CPU | 57,317 rows, GPU | 1,146,340 rows, CPU | 1,146,340 rows, GPU |
|---|---|---|---|---|
| XGBoost (`device="cuda"`) | 0.364 s | failed: "This program was not compiled for SM 70" | 4.578 s | failed |
| LightGBM (`device_type="gpu"`, OpenCL) | 0.299 s | 0.791 s (first run 6.78 s) | 2.700 s | 3.687 s |
| CatBoost (`task_type="GPU"`) | 1.096 s | 1.735 s (first run 5.70 s) | 10.844 s | **2.864 s** |

- **XGBoost 3.5's wheel did not run on the V100.** Its installation guide says the default Linux wheel is "built with CUDA Toolkit 13.x" (and offers a separate `xgboost-cu12` package for older drivers, not tried here); CUDA 13 no longer builds for the V100's compute capability 7.0 ("SM 70", the version of its instruction set), the same reason this course installs PyTorch for CUDA 12.6.
- **LightGBM's GPU version** (`device_type="gpu"` uses OpenCL, a vendor-neutral way to run code on graphics cards; its CUDA version `device_type="cuda"` is not in the PyPI wheel: "CUDA Tree Learner was not enabled in this build") was slower than the processor at both sizes.
- **CatBoost** was slower on the GPU with 57,317 rows and 3.8 times faster with 1.1 million (it also uses 128 bins on the GPU against 254 on the processor; validation AUC 0.6825 against 0.6805).
- A first run on a GPU can cost seconds of start-up: 5.70 s (CatBoost) and 6.78 s (LightGBM) in the run above, against about 1.7 s and 0.8 s for the next runs; a second run of the whole script measured first runs of 1.03 s and 6.84 s, so this cost varies.

On our 96,470 orders a graphics card buys nothing; it starts to pay around a million rows, and only for the library built for your card.

### 12. The differences, in one table

| | XGBoost | LightGBM | CatBoost |
|---|---|---|---|
| Tree growth (default) | level by level, `max_depth=6` (or `lossguide`) | leaf by leaf, `num_leaves=31`, no depth limit | symmetric (oblivious), `depth=6`: one question per level |
| Split search | histograms (`hist`, default), also `approx` with the weighted quantile sketch and `exact` | histograms (`max_bin=255`), subtraction, GOSS, EFB | histograms (254 borders on the processor, 128 on the GPU) |
| Leaf values | −G ÷ (H + λ), `reg_lambda=1`; `gamma`, `min_child_weight` | the same, `lambda_l2=0`; `min_child_samples=20` | Newton steps, `l2_leaf_reg=3` |
| Categories | `enable_categorical`: one-hot splits by default, partitions with `max_cat_to_onehot=1` | `categorical_feature`: best two-group cut of values sorted by G ÷ H | ordered target statistics; `one_hot_max_size` for small ones |
| Missing values | learned default direction | learned default direction (`default_left`) | as the smallest value (`nan_mode="Min"`) |
| Start value for the log loss | the share of late orders | the share of late orders (`boost_from_average=true`) | **0** unless `boost_from_average=True` |
| Against overfitting, built in | λ, γ, `min_child_weight` | leaf brake, but leaf-wise trees can grow deep | symmetric trees, ordered statistics, ordered boosting |
| On our orders | 0.343 s to fit by default; fastest to predict of the two branching kinds with 8 threads | fastest to fit with 1 thread | slowest to fit (3 to 4 times for the same trees), fastest to predict |
| Graphics card here | failed (wheel for CUDA 13) | OpenCL, slower | faster only at a million rows |

### Key terms

| Term | Meaning |
|---|---|
| **XGBoost** | Gradient boosting library (Chen and Guestrin, 2016): leaf weights and gains from gradients and hessians with a penalty λ, level-wise trees by default, learned missing directions, histograms and the weighted quantile sketch |
| **LightGBM** | Gradient boosting library from Microsoft (Ke and others, 2017): histograms, leaf-wise trees, GOSS, EFB, categories split into two groups |
| **CatBoost** | Gradient boosting library from Yandex (Prokhorenkova and others, 2018): symmetric trees, ordered target statistics for categories, ordered boosting |
| **Second-order gradient (hessian)** | The curvature of the loss along a row's raw score, h = p (1 − p) for the log loss; with the gradient g = p − y it gives the leaf weight −G ÷ (H + λ) and the gain of a question |
| **Split gain (XGBoost)** | ½ [G_L² ÷ (H_L + λ) + G_R² ÷ (H_R + λ) − G² ÷ (H + λ)] − γ: how much a question lowers the approximate loss; XGBoost's dump prints the bracket without the ½ |
| **Histogram-based split** | Cutting every input into bins first, adding up gradients and hessians per bin, and trying only the bin edges as thresholds |
| **Weighted quantile sketch** | A small summary that places bin edges so that each bin holds about the same sum of hessians (XGBoost's `approx`) |
| **Level-wise growth** | Splitting every node of a level before going deeper, up to a maximum depth (XGBoost's default) |
| **Leaf-wise growth** | Always splitting the one leaf with the largest gain, up to a number of leaves (LightGBM) |
| **Symmetric (oblivious) tree** | A tree that asks the same question at every node of a level: depth d gives 2^d leaves (CatBoost) |
| **GOSS** | Gradient-based one-side sampling: keep the rows with the largest gradients, sample the rest and weight them up (LightGBM) |
| **EFB** | Exclusive feature bundling: pack columns that are never non-zero together into one (LightGBM) |
| **Target statistic** | A number made from the labels for each value of a category, such as the share of late orders of a seller; leaks if a row's own label is in it |
| **Ordered target statistics** | CatBoost's target statistic computed for each row only from the rows before it in a random order |
| **Ordered boosting** | CatBoost's scheme in which each row's gradient comes from a model that has not learned from that row (`boosting_type="Ordered"`) |
| **Rolling backtest** | Testing a way of building a model on several past blocks, each time training only on what came before |

### Common mistakes

- Racing the libraries at their defaults and crowning a winner: the defaults lost to every careful version (0.5804 to 0.6032 against 0.6122 to 0.6196), and with one shared recipe the three landed within 0.0074.
- Forgetting CatBoost's start value: for the log loss `boost_from_average` is False, so with early stopping after few trees the chances stay too high (ECE 0.0663 against 0.0342).
- Computing a "share late per category" on the same rows the model learns from: the model looked great on its own orders (AUC 0.8011) and was worse on new months than without it (0.6498 against 0.6678). Use ordered statistics, out-of-fold statistics, or a history strictly before each row.
- Reading XGBoost's dumped `gain` as the paper's formula: it leaves out the ½, and `gamma` is compared with that same number.
- Setting `OMP_NUM_THREADS=1` and then timing XGBoost "with 8 threads": it stayed near one (0.764 s against 0.404 s).
- Believing leaf-wise trees are shallow because `num_leaves` is small: 31 leaves reached depth 20.
- Expecting a GPU to speed up a table of 57,317 rows: it was slower for LightGBM and CatBoost, and XGBoost's wheel did not run on the V100 at all.
- Putting the month into a model of a business that changes: the backtest dropped from 0.6408 to 0.6258 with the calendar.
- Choosing the candidate that looks best on the exam: the exam table is reported, not used to pick. The backtest winner is named before it opens.
- Trusting a remedy because it fits the story: monotone constraints helped on the backtest and on the exam (0.6032 against 0.5778 for the same LightGBM without them) and still lost the exam to the course model by 0.13.

### Read more

- Tianqi Chen and Carlos Guestrin, [*XGBoost: A Scalable Tree Boosting System*](https://arxiv.org/abs/1603.02754), KDD 2016, the paper of this phase: section 2.2 (the second-order objective, the leaf weight and the gain), section 3 (exact and approximate split finding, the weighted quantile sketch, sparsity-aware split finding), section 4 (cache-aware blocks).
- Guolin Ke and others, *LightGBM: A Highly Efficient Gradient Boosting Decision Tree*, NeurIPS 2017 (GOSS and EFB), and LightGBM's documentation, [*Features*](https://lightgbm.readthedocs.io/en/latest/Features.html) (leaf-wise growth, histograms, categories) and [*Parameters*](https://lightgbm.readthedocs.io/en/latest/Parameters.html).
- Liudmila Prokhorenkova and others, *CatBoost: unbiased boosting with categorical features*, NeurIPS 2018 (prediction shift, ordered target statistics, ordered boosting), and CatBoost's documentation, [*Transforming categorical features to numerical features*](https://catboost.ai/docs/en/concepts/algorithm-main-stages_cat-to-numberic) and [*Common training parameters*](https://catboost.ai/docs/en/references/training-parameters/common).
- XGBoost's documentation: [*Parameters*](https://xgboost.readthedocs.io/en/stable/parameter.html), [*Tree Methods*](https://xgboost.readthedocs.io/en/stable/treemethod.html), [*Categorical Data*](https://xgboost.readthedocs.io/en/stable/tutorials/categorical.html).

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. Steps 1 to 4 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it. No graphics card is needed except in the optional step 5.

This is a **Lab** iteration: you run experiments and read what they say. The scripts are in [`labs/147-xgboost-lightgbm-and-catboost/`](../../labs/147-xgboost-lightgbm-and-catboost/) (the folder of this page's experiments); each one explains itself at its top. [`common.py`](../../labs/147-xgboost-lightgbm-and-catboost/common.py) holds what they share: the four folds, the scores (AUC, the fair Leo's list, ECE, Brier score), the paired bootstrap, and `fit_predict()`, which trains any of the models the same way, with early stopping on the inner holdout. Two environment variables (settings handed to a program when it starts) come first in every command: `OPENBLAS_NUM_THREADS=1` keeps NumPy on one thread, and `OMP_NUM_THREADS=8` caps OpenMP, the thread pool of XGBoost, LightGBM and scikit-learn, at 8 (not 1: theory part 7). CatBoost is always created with `allow_writing_files=False`, so it leaves no folder `catboost_info/` behind.

### 1. Open the libraries up (3 min)

[`inside.py`](../../labs/147-xgboost-lightgbm-and-catboost/inside.py) checks theory parts 2 to 6, in about two minutes:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/inside.py
```

Its first part needs no database and prints in a second (shortened):

```
1. Second-order gradients on six made-up orders (learning rate 1, one tree of depth 1)
   g = p - y: [0.5, 0.5, -0.5, 0.5, -0.5, -0.5]   h = p (1 - p): [0.25, 0.25, 0.25, 0.25, 0.25, 0.25]
   lambda = 1: every question 'distance < t', by hand
     t 250: GL +1.0 HL 0.50  GR -1.0 HR 1.00  gain 0.5833 (bracket 1.1667)  leaves -0.6667 +0.5000
     XGBoost's dump: 0:[f0<300] yes=1,no=2,missing=2,gain=1.16666663,cover=1.5 | 1:leaf=-0.666666687,cover=0.5 | 2:leaf=0.5,cover=1
   lambda = 0: ...
     XGBoost's dump: 0:[f0<300] yes=1,no=2,missing=2,gain=3,cover=1.5 | 1:leaf=-2,cover=0.5 | 2:leaf=1,cover=1
   gamma (min_split_loss) with lambda = 1: is the question kept?
     gamma 1.1: 0:[f0<300] yes=1,no=2,missing=2,gain=1.16666663,cover=1.5 | ...
     gamma 1.2: 0:leaf=-0,cover=1.5
```

What to look at: the leaves of the dump against −G ÷ (H + λ) by hand; `cover` = H; the dumped gain twice the paper's; the Newton leaves −2 and +1 when λ = 0; the question dropped once `gamma` passes 1.1667. Then the depths and leaves of part 2 (CatBoost's six questions, one per level), the bins and the three `tree_method`s of part 3, GOSS and EFB of part 4, the leak of the naive seller share in part 5 (fit AUC 0.8011, validation 0.6498), and where each library sends a missing value in part 6.

### 2. The race (3 min)

[`race.py`](../../labs/147-xgboost-lightgbm-and-catboost/race.py) runs the ten models on the four folds and times them, in about two and a half minutes. Start it and read its top while it runs:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/race.py
```

What it printed on our server (shortened; the full output is in [`results.md`](../../labs/147-xgboost-lightgbm-and-catboost/results.md)):

```
   model                              AUC of folds 1-4                     means over the four folds
   logistic regression (course)       0.6145  0.6031  0.5935  0.6604   mean 0.6179  Leo  151.5  ECE 0.0346  Brier 0.06906
   XGBoost defaults                   0.5377  0.5506  0.5975  0.6359   mean 0.5804  Leo  128.4  ECE 0.0402  Brier 0.07076  trees 100/100/100/100
   XGBoost shared recipe              0.5748  0.5698  0.6310  0.6836   mean 0.6148  Leo  155.3  ECE 0.0331  Brier 0.06894  trees 7/9/83/51
   LightGBM shared recipe             0.5694  0.5741  0.6197  0.6857   mean 0.6122  Leo  150.1  ECE 0.0344  Brier 0.06913  trees 3/4/39/22
   CatBoost shared recipe             0.5908  0.5781  0.6291  0.6805   mean 0.6196  Leo  156.1  ECE 0.0342  Brier 0.06900  trees 10/23/190/63
   CatBoost shared, starting from 0   0.6087  0.5733  0.6033  0.6583   mean 0.6109  Leo  156.8  ECE 0.0663  Brier 0.07265  trees 39/113/26/32
3. Speed: train on 57,317 orders (before March 2018), score 20,550 (March-May)
   CatBoost, 300 trees depth 4      1 thread   fit   2.475 s   predict     5.4 ms
   LightGBM, 300 trees 15 leaves    1 thread   fit   0.626 s   predict   311.1 ms
```

What to look at: the defaults against the shared recipe; how close the three libraries come with the same recipe; fold 1 against fold 4; CatBoost's ECE when it starts from 0; the times to fit and to predict.

### 3. Which settings matter, and richer inputs (2 min)

Two scripts, about a minute each:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/settings_study.py
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py
```

[`settings_study.py`](../../labs/147-xgboost-lightgbm-and-catboost/settings_study.py) changes one setting at a time and ends with the spread of each group (theory part 8) and the rule's choice, `min_child_samples 1000`. [`richer_inputs.py`](../../labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py) adds the inputs of theory part 9 with one more query and runs their backtest. Read its `seller_history()`: the events at the delivery time, and `merge_asof(..., allow_exact_matches=False)`, which takes only what was known strictly before each purchase.

### 4. The exam, once (2 min)

Read the rule at the top of [`exam.py`](../../labs/147-xgboost-lightgbm-and-catboost/exam.py) first. Then:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/exam.py
```

What it printed on our server (shortened):

```
   candidate                            backtest    Leo | exam AUC    Leo     ECE    Brier trees
   logistic regression (course)           0.6179  151.5 |   0.7343   76.0  0.0535  0.03729
   LightGBM monotone (+, 0, -)            0.6194  164.5 |   0.6032   82.0  0.0587  0.04105   209
   logistic + slack                       0.6412  164.8 |   0.6420   95.0  0.0579  0.03938
   LightGBM + numbers + categories        0.6408  192.9 |   0.5918   87.0  0.0703  0.04796   186
   XGBoost + numbers + categories         0.6437  157.3 |   0.5796   67.0  0.0698  0.04569   141
   backtest winner (highest mean AUC over the four folds): XGBoost + numbers + categories
4. Paired bootstrap against the course model on the exam (1,000 draws, seed 0)
   XGBoost + numbers + categories       AUC -0.1547 (-0.1750 to -0.1339)   Leo   -9.0 ( -23.0 to   +8.0)   fails the rule
5. Why the summer is hard for trees: the promises
   5th percentile of promised_days in training: 13 days; exam orders below it: 21.3% (training: 5.0% by definition)
```

What to look at: the backtest column against the exam column (the order of the candidates changes completely); every range below 0; the two Leo's lists that held up; the promises of part 5.

### 5. Optional: a graphics card (2 min)

Pick a free graphics card (`nvidia-smi` lists them with their memory in use; never 0, which is yours for other work) and put its number first. Every command that may touch a GPU starts with `CUDA_VISIBLE_DEVICES`, or the libraries take GPU 0:

```bash
nvidia-smi
CUDA_VISIBLE_DEVICES=1 OPENBLAS_NUM_THREADS=1 uv run python labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py
nvidia-smi
```

[`threads_and_gpu.py`](../../labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py) first times the thread trap, then the three libraries on the processor and on the card, at 57,317 and 1,146,340 rows (theory part 11). LightGBM's OpenCL compiler prints many lines "1 warning generated."; they are harmless. The second `nvidia-smi` should show the card empty again.

### What you built

- A lab that races XGBoost, LightGBM, CatBoost, your own boosting, scikit-learn's histogram boosting and the course model on a rolling backtest with early stopping inside every fold, with Leo's fair list, calibration and timings: [`race.py`](../../labs/147-xgboost-lightgbm-and-catboost/race.py) and [`common.py`](../../labs/147-xgboost-lightgbm-and-catboost/common.py)
- The libraries opened up: the paper's leaf weight and gain checked by hand against XGBoost's dump, the shapes of the trees, bins, GOSS and EFB, categories and their leak, missing values: [`inside.py`](../../labs/147-xgboost-lightgbm-and-catboost/inside.py)
- A measured study of which settings matter: [`settings_study.py`](../../labs/147-xgboost-lightgbm-and-catboost/settings_study.py)
- Richer inputs built without leakage, in a lab copy, with a note that the product would need them in `features.py`: [`richer_inputs.py`](../../labs/147-xgboost-lightgbm-and-catboost/richer_inputs.py)
- The exam opened once for 15 candidates with paired bootstrap ranges and a rule written before: [`exam.py`](../../labs/147-xgboost-lightgbm-and-catboost/exam.py); the thread trap and the graphics card: [`threads_and_gpu.py`](../../labs/147-xgboost-lightgbm-and-catboost/threads_and_gpu.py); every number in [`results.md`](../../labs/147-xgboost-lightgbm-and-catboost/results.md)
- An answer for Kenji: "With the same recipe the three libraries score within 0.0074 of each other on our backtest; the recipe matters more than the library, and their defaults are the worst choice here. Inside they differ in how they grow trees (XGBoost level by level, LightGBM leaf by leaf, CatBoost one question per level), in how they read categories (CatBoost's ordered statistics did best on sellers) and in cost (CatBoost trains 3 to 4 times slower and predicts 10 to 60 times faster). If we support one, the choice can follow the rest of the platform. But none of them, with any input we tried, replaces today's model on our exam: the best reached 0.6032 against 0.7343."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: the **gradient** of an order is g = p − y and its **hessian** h = p (1 − p); G and H are their sums over the orders of a leaf; λ (lambda) is XGBoost's penalty on leaf weights; the **backtest** is four blocks of three months, each scored by a model trained on the orders before it; the **exam** is June to August 2018.

**1.** A leaf holds four orders, all at p = 0.5, three late and one on time, so G = −1.0 and H = 1.0. What weight does XGBoost give it with λ = 1, w = −G ÷ (H + λ)?

- A. −0.5
- B. 0.25
- C. 0.5
- D. 1.0

**Your answer:**

**2.** For the question "distance < 250?" on the six orders, the paper's gain formula gives 0.5833, while XGBoost's dump says `gain=1.16666663`. Why?

- A. XGBoost used a different question
- B. XGBoost prints the bracket of the formula without the ½, and compares its `gamma` with that same number: the question stayed with `gamma=1.1` and was dropped with `gamma=1.2`
- C. XGBoost adds the learning rate to the gain
- D. The dump counts each order twice

**Your answer:**

**3.** With 100 trees on the fit orders, LightGBM's trees of 31 leaves were 8 to 20 questions deep, while XGBoost's default trees were all exactly 6 deep. Why?

- A. LightGBM grows leaf by leaf: it always splits the one leaf whose best question gains the most, anywhere in the tree, so a branch can go deep while others stay short; XGBoost's default splits level by level up to `max_depth=6`
- B. LightGBM has more data
- C. XGBoost cannot grow deeper than 6
- D. LightGBM's trees are symmetric

**Your answer:**

**4.** CatBoost's trees of depth 6 have 64 leaves found by only 6 questions, and CatBoost scored 20,550 orders with 300 trees in 5.4 ms against 311.1 ms for LightGBM. What makes this possible?

- A. CatBoost uses the graphics card to predict
- B. CatBoost's trees have fewer leaves
- C. CatBoost skips the orders with missing values
- D. Its trees are symmetric: every node of a level asks the same question, so an order's leaf is a 6-digit binary number built from 6 comparisons, with no branching path to walk

**Your answer:**

**5.** XGBoost's `tree_method="exact"` took 5.739 s and `"hist"` 0.736 s for the same 300 trees, with validation AUCs of 0.6748 and 0.6726. Where does the speed of `hist` come from?

- A. It grows fewer trees
- B. It uses a smaller learning rate
- C. Each input is cut into at most 256 bins once, before training; a node adds up gradients and hessians per bin and tries at most 256 thresholds per input, instead of every one of the 54,203 different distances
- D. It ignores the hessians

**Your answer:**

**6.** A "share late of the seller", computed on the same fit orders the model learns from, gave LightGBM an AUC of 0.8011 on those orders and 0.6498 on the validation months (0.6678 without it). What went wrong, and what does CatBoost do instead?

- A. Each order's own label was inside its own input (target leakage); CatBoost computes each row's statistic only from the rows before it in a random order, (countInClass + prior) ÷ (totalCount + 1), so no row sees its own label
- B. The share was computed with too few sellers; CatBoost uses more
- C. LightGBM cannot read numbers between 0 and 1
- D. The validation months had different sellers, which no method can handle

**Your answer:**

**7.** CatBoost with the shared recipe and early stopping had an ECE of 0.0342; the same model with `boost_from_average=False` had 0.0663, with a similar AUC. Why?

- A. CatBoost's trees are symmetric
- B. The learning rate was different
- C. The ECE is random
- D. With `boost_from_average=False` (CatBoost's default for the log loss) every order starts at a raw score of 0, a 50% chance; early stopping kept only 26 to 113 trees at rate 0.05, too few to bring the chances down to a share of late orders near 7%

**Your answer:**

**8.** XGBoost asked for 8 threads (`n_jobs=8`) took 0.764 s with `OMP_NUM_THREADS=1` and 0.404 s without it. What is the lesson?

- A. Eight threads are always twice as fast
- B. XGBoost ignores `n_jobs`
- C. OpenMP is slower than Python threads
- D. An environment variable that caps the OpenMP thread pool can silently hold a library near one thread whatever its own setting says; say how many threads every timing used, and check it

**Your answer:**

**9.** LightGBM with the extra numbers and the categories had a mean backtest AUC of 0.6408 against the course model's 0.6179, and an exam AUC of 0.5918 against 0.7343 (paired range −0.1636 to −0.1206). What does the protocol say?

- A. Replace the course model: the backtest is what counts
- B. It fails the rule written before the exam (the AUC range lies entirely below 0), so it does not beat the course model; the result is reported, and choosing whichever candidate looks best on the exam would be choosing on the exam
- C. Tune it on the exam until it wins
- D. The exam is wrong and should be replaced by the backtest

**Your answer:**

**10.** On 57,317 rows, CatBoost trained in 1.735 s on a V100 against 1.096 s on 8 processor threads; on 1,146,340 rows in 2.864 s against 10.844 s; XGBoost's `device="cuda"` failed with "not compiled for SM 70". What do these show?

- A. A graphics card always speeds up boosting
- B. A graphics card pays only when the data are big enough to cover its start-up and transfer costs (here about a million rows), and only with a library built for that card: XGBoost 3.5's default wheel is built with CUDA 13, which does not support the V100
- C. CatBoost is faster than XGBoost on every device
- D. The V100 cannot run boosting

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Gradient boosted trees (GBDT):** a model built as a sum of small trees, each fit to the slope of the loss at every training row and added with a small step.
- **Gradient and hessian:** the slope and the curvature of the loss along a row's raw score; for the log loss, p − y and p (1 − p).
- **Histogram:** sums of gradients and hessians per bin of an input, from which every threshold's gain is read.
- **Target statistic:** a number made from the labels for each value of a category, such as a seller's share of late orders.

### Machine learning engineering

**1. What are the differences between XGBoost, LightGBM and CatBoost?**

*Tree growth, split search, regularization, categories, missing values, defaults, speed to train and to predict, when to pick which, and what the race on your own data said.*

**2. How does XGBoost use second-order gradients?**

*The Taylor approximation, g and h, the leaf weight −G ÷ (H + λ), the gain, what λ, γ and min_child_weight do.*

**3. Leaf-wise or level-wise tree growth: what is the difference, and what are the risks?**

*Which leaf is split next, depth, num_leaves against max_depth, overfitting on small data.*

**4. How do boosting libraries handle categorical features, and what is the danger of target encoding?**

*One-hot, partition by G ÷ H, target statistics, target leakage and prediction shift, ordered statistics, out-of-fold or time-respecting statistics.*

**5. Which hyperparameters of gradient boosting matter most, and how would you set them?**

*Learning rate with early stopping, tree size, leaf brake, sampling, regularization; validate on later data; what your study found.*

**6. How do XGBoost, LightGBM and CatBoost handle missing values?**

*Learned default direction, nan_mode, what that means when missing values change meaning.*

**7. When is a GPU worth it for gradient boosting?**

*Data size, start-up and transfer, which library and build supports which card, measure.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 125 | XGBoost, LightGBM and CatBoost: what are the differences between them? | Theory parts 2 to 6 (inside each library), part 7 (the race on our orders), part 12 (the table of differences), and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 147 | [XGBoost, LightGBM and CatBoost](phase-13-trees-and-boosting/147-xgboost-lightgbm-and-catboost.md) | Lab | 7/10 | 9/10 | 2027-07-12 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from steps 2 to 4 of the practice (put the next free number in the first column):

```
| N | 147 · XGBoost, LightGBM and CatBoost | XGBoost 3.5, LightGBM 4.7, CatBoost 1.2.10, ours and HistGradientBoosting against the course model: rolling backtest of 4 folds (early stopping inside), exam once for 15 candidates | backtest mean AUC: shared recipe XGBoost 0.6148, LightGBM 0.6122, CatBoost 0.6196 vs course 0.6179; richer inputs best 0.6437 (XGBoost + numbers + categories); exam: best boosted 0.6032 (LightGBM monotone) vs course 0.7343, every paired range below 0, no candidate passes | fit 300 trees on 57,317 orders, 1 thread: XGBoost 0.753 s, LightGBM 0.626 s, CatBoost 2.475 s; CatBoost GPU 2.864 s vs CPU 10.844 s on 1.1M rows; XGBoost 3.5 wheel fails on the V100 (SM 70) | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=8 uv run python labs/147-xgboost-lightgbm-and-catboost/exam.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it:

```bash
git status
git add -A
git commit -m "Iteration 147: XGBoost, LightGBM and CatBoost"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. B.** Taught in 'Gradient boosting for any loss', theory part 3: the leaf value divides the sum of the pseudo-residuals by the sum of the curvature p (1 − p); for one late order at p = 0.0001 that is (1 − 0.0001) ÷ (0.0001 × 0.9999) ≈ 10,000, and with deep trees and no leaf brake the validation log loss exploded to 536.9. On this page the same denominator is XGBoost's H, and λ = 1 in −G ÷ (H + λ) would have held that leaf near 1.
*Why not the others:* A: the count of orders is not in the formula; a leaf of four orders at p = 0.5 has a denominator of 1.0 too, by curvature. C: the learning rate multiplies the leaf afterwards; it is not in the denominator. D: the share of late orders is about the numerator's side.

**2. D.** Taught in 'Gradient boosting for any loss', theory part 7: scikit-learn's rule "does not go back to the best tree", while "LightGBM and XGBoost record the best round (`best_iteration`)". This page's `choose_trees()` reads `best_iteration_` (LightGBM, counted from 1), `best_iteration` (XGBoost, from 0) and `get_best_iteration()` (CatBoost, from 0) after early stopping on the inner holdout.
*Why not the others:* A: going back to the best tree is what the other libraries offer, not scikit-learn. B and C: the stopped model keeps every tree it grew.

**3. A.** Taught in 'Gradient boosting for any loss', theory part 10: "every input is cut into at most 255 bins ... so a node tries at most 255 thresholds per column instead of one per distinct value, and counts are kept per bin (a histogram)". This page measured the same idea in XGBoost: `hist` 0.736 s against `exact` 5.739 s.
*Why not the others:* B: both grew 74 trees. C: no graphics card was used. D: it accepts missing values (a bin of their own); it does not skip them.

**4. D.** Taught in 'Gradient boosting for any loss', theory part 10: its `early_stopping="auto"` "turns early stopping on by itself above 10,000 rows, with a random 10% of the training rows as validation". This page's `race.py` passes `early_stopping=False`, and early stopping for the libraries uses the three months before each block instead.
*Why not the others:* A: it would make it faster, if anything. B: it works with the log loss too. C: it stops by a rule on the validation score, not after a fixed count.

**5. C.** Taught in 'Boosting on stumps', theory part 5: "ten times smaller steps, about ten times more stumps (0.01 × 2,000 = 20 is close to 0.1 × 297 ≈ 30)". This page saw it in the libraries: early stopping took 3 to 39 LightGBM trees at rate 0.05 and 23 to 147 at rate 0.01.
*Why not the others:* A: smaller steps need more trees, not fewer. B: the distance to cover stays, so the count changes. D: one tree cannot reach the bottom with a small step.

**6. C.** Taught in 'Grow the tree, then stop it', theory part 4: "A tree gives every order of a leaf the same score ... `caught_in_top()` breaks ties by the order of the table, oldest first: it caught 339 late orders for the depth-1 tree", against 128.7 on average with random order. Every Leo's list on this page is the fair count; for the logistic regression it equals the plain count, 76.
*Why not the others:* A: accuracy is not the reason; ties are. B: the fair count can be higher or lower than the table-order count. D: calibration does not create or remove ties.

**7. A.** Taught in 'A decision tree: the best question', theory part 8: scikit-learn "will evaluate the split with all the missing values going to the left node or the right node", and also tries the split where "all the missing values go to one child and non-missing values go to the other", and stores `missing_go_to_left`. XGBoost and LightGBM do the same at every question (theory part 6 of this page).
*Why not the others:* B: it keeps them. C: filling with a number is the logistic regression's pipeline (its `SimpleImputer`), not the tree's. D: the side is learned, not fixed.

**8. B.** Taught in 'Is the difference real?', theory part 5: "Pairing makes the range far narrower ... The unpaired range ... keeps the luck of which cases happen to be easy, which is the same for both versions and cancels out in a pair." This page's exam table uses 1,000 paired draws of the 18,603 exam orders.
*Why not the others:* A: the number of draws does not change the width much. C: every case is kept. D: nothing is assumed about the two versions.

**9. A.** Taught in 'An honest exam: validation', theory part 4: in a random split "half of the training orders lie in the future of the order being scored", so the seller's share "is computed partly from that seller's orders of 20 March, 2 April, 10 May". This page builds the seller's history again from orders delivered strictly before each purchase (`merge_asof` with `allow_exact_matches=False`).
*Why not the others:* B: both splits used the same orders. C: the random split looked better because of the leak, not by chance (its five folds agreed within ±0.002). D: the computation was correct; the split let the future in.

**10. B.** Taught in 'The threshold is a business decision', theory part 3: a rule puts every order into one of four boxes; "Its total cost is each count times its price; divided by the number of orders, it is the **expected cost**, the average cost of one order under that rule". This page counts Leo's list; that page turned such counts into money.
*Why not the others:* A: that is only the cost of the calls, without the late parcels. C: missed orders are one box of four. D: the AUC is not a count of boxes.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 2: w = −G ÷ (H + λ) = 1.0 ÷ (1.0 + 1) = 0.5, the right leaf of the six orders, which XGBoost's dump printed as `leaf=0.5`. With λ = 0 it would be 1.0, the Newton step of 'Gradient boosting for any loss'.
*Why not the others:* A: −0.5 has the wrong sign: three of four orders are late, so the score must rise. B: 0.25 is the mean of the pseudo-residuals, the leaf before any Newton step. D: 1.0 is the weight with λ = 0.

**2. B.** Theory part 2: the dump's gain is G_L² ÷ (H_L + λ) + G_R² ÷ (H_R + λ) − G² ÷ (H + λ) = 0.6667 + 0.5 − 0 = 1.1667, without the ½ of the paper's formula; `gamma=1.1` kept the question and `gamma=1.2` dropped it.
*Why not the others:* A: the question `f0<300` sends the same two orders left as "distance < 250". C: the learning rate scales the leaves, not the gain. D: the cover, H = 1.5, shows each order counted once (6 × 0.25).

**3. A.** Theory part 3: leaf-wise growth splits the best leaf anywhere; measured depths 8 to 20 (median 11) with 31 leaves, while XGBoost's depth-wise trees stopped at 6. LightGBM's documentation warns that leaf-wise trees "may cause over-fitting when #data is small".
*Why not the others:* B: both learned from the same 57,317 orders. C: XGBoost's `lossguide` grew trees 8 to 21 deep. D: symmetric trees are CatBoost's.

**4. D.** Theory part 3: a symmetric tree of depth 6 asks one question per level; an order's leaf is the 6 answers read as a binary number. Measured: 5.4 ms for 300 CatBoost trees against 58.3 ms (XGBoost) and 311.1 ms (LightGBM), one thread.
*Why not the others:* A: this was on the processor. B: 64 leaves per tree is more than LightGBM's 15. C: no orders are skipped; missing values count as the smallest value.

**5. C.** Theory part 4: `hist` sketches the bin edges once and works on histograms; distance has 54,203 different values on the fit orders and 257 cut points in XGBoost. The AUC moved by 0.002.
*Why not the others:* A: both grew 300 trees. B: both used rate 0.05. D: `hist` adds up gradients and hessians per bin; it uses both.

**6. A.** Theory part 5: the naive share contains each order's own label (target leakage; the CatBoost paper's "prediction shift"); ordered target statistics use only earlier rows of a random order. Measured: CatBoost with the seller as a category reached 0.6754 on validation, the best of the table.
*Why not the others:* B: the naive share used every seller of the fit orders. C: LightGBM reads any number. D: 10.5% of validation orders had a new seller, and CatBoost still did best; unseen values get the prior.

**7. D.** Theory part 7: CatBoost's documentation sets `boost_from_average` to False for the log loss; starting from a 50% chance, 26 to 113 trees at rate 0.05 left the chances too high, against shares of late orders of 3.5% to 6.6% in the training parts. XGBoost and LightGBM start from the share itself.
*Why not the others:* A: both versions had symmetric trees. B: both used rate 0.05. C: the ECE is computed the same way for both; the gap is from the start value.

**8. D.** Theory part 7: `OMP_NUM_THREADS=1` caps OpenMP, the thread pool XGBoost uses, and held it near one thread although `n_jobs=8`. The lab runs with `OMP_NUM_THREADS=8`, gives each library its threads explicitly and prints them with every timing.
*Why not the others:* A: even without the cap, 8 threads gave 1.9 times, not 8. B: without the cap `n_jobs=8` worked. C: OpenMP threads run compiled code in parallel; the cap was the problem.

**9. B.** Theory part 10: the rule, written in `exam.py` before it ran, needs the paired AUC range not to lie entirely below 0; −0.1636 to −0.1206 lies below. The page reports the table, and 'A stronger model takes over' decides; picking a candidate because of its exam score would make the exam a validation set.
*Why not the others:* A: the backtest chooses the candidates; the exam checks them. C: tuning on the exam leaves no honest test. D: the exam is the one period no choice has seen.

**10. B.** Theory part 11: CatBoost's GPU lost at 57,317 rows and won 3.8 times at 1,146,340; LightGBM's OpenCL version lost at both sizes; XGBoost 3.5's default wheel, built with CUDA 13, has no code for the V100's compute capability 7.0.
*Why not the others:* A: at 57,317 rows both GPU versions were slower. C: on the processor CatBoost was the slowest to train. D: CatBoost and LightGBM ran on it.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. What are the differences between XGBoost, LightGBM and CatBoost?

- **Same core:** all three are **GBDT** with second-order (Newton) leaf values, L2 regularization on leaves, histogram-based split finding, early stopping, missing-value handling, and parallel split search inside a tree.
- **XGBoost** (Chen and Guestrin, KDD 2016): regularized objective Ω = γT + ½λ‖w‖²; leaf weight −G/(H+λ) and gain from gradients and hessians; **level-wise** growth by default (`max_depth=6`, `lossguide` optional); `tree_method="hist"` by default, `approx` with the **weighted quantile sketch**, `exact`; **sparsity-aware** default directions for missing values; `enable_categorical` (one-hot splits by default, partitions via `max_cat_to_onehot`); mature distributed and GPU support.
- **LightGBM** (Ke and others, NeurIPS 2017): **leaf-wise** (best-first) growth controlled by `num_leaves` (deeper, lower loss per leaf, more overfitting risk on small data: use `min_child_samples`, `max_depth`); histogram subtraction; **GOSS** (keep large-gradient rows, sample the rest) and **EFB** (bundle mutually exclusive sparse features); native categorical splits by sorting categories on G/H; usually the fastest to train on CPU.
- **CatBoost** (Prokhorenkova and others, NeurIPS 2018): **symmetric (oblivious) trees** (regularizing, very fast inference); **ordered target statistics** for categorical features and **ordered boosting** against **prediction shift** (target leakage); strong defaults with categories; `nan_mode="Min"`; slower to train on CPU; good GPU implementation; gotcha: `boost_from_average=False` for Logloss.
- **Our race** (late deliveries, rolling backtest of 4 folds, early stopping inside each fold): with one shared recipe the three were within 0.0074 mean AUC (XGBoost 0.6148, LightGBM 0.6122, CatBoost 0.6196); defaults were worst (0.5804 to 0.6032). 300 trees on 57,317 rows, one thread: fit 0.75 / 0.63 / 2.48 s, predict 58 / 311 / 5 ms. CatBoost's ordered statistics handled a 2,000-value seller category best (validation 0.6754 vs a naive target encoding's 0.6498). On the exam none beat the logistic regression (best 0.6032 vs 0.7343): the library did not matter; the change of regime did.
- **When:** LightGBM for speed on big numeric data and quick iteration; CatBoost when there are many or high-cardinality categories and little time to tune, or prediction latency matters; XGBoost for its ecosystem, distributed training and conservative depth-wise trees. In practice: same validation protocol, race on your own data, pick by the metric and the operational cost.

#### 2. How does XGBoost use second-order gradients?

- **Objective at step t:** Σ L(y_i, F_{t−1}(x_i) + f_t(x_i)) + Ω(f_t), Ω = γT + ½λΣw_j². Second-order **Taylor** expansion: Σ [g_i f_t(x_i) + ½ h_i f_t(x_i)²] + Ω, with g = ∂L/∂F, h = ∂²L/∂F² (log loss: g = p − y, h = p(1 − p)).
- **Per leaf:** minimizing G_j w + ½(H_j + λ)w² gives **w\* = −G_j/(H_j + λ)** and the leaf's score −½ G_j²/(H_j + λ).
- **Split gain:** ½[G_L²/(H_L+λ) + G_R²/(H_R+λ) − (G_L+G_R)²/(H_L+H_R+λ)] − γ; the tree takes the best gain and prunes splits with negative gain.
- **Settings:** λ (`reg_lambda`) shrinks leaves with small H; γ (`gamma`, `min_split_loss`) prices each split; `min_child_weight` is a minimum H per child (a hessian-weighted leaf size); `max_delta_step` caps leaf steps. The hessian also weights the quantile sketch.
- **Checked:** on six orders, by-hand leaves −0.6667/+0.5 and gain 0.5833 matched XGBoost's dump (it prints the bracket without ½: 1.1667, and `gamma` is compared with that); with λ = 0 the leaves become the classic Newton steps −2 and +1.
- **Why it helps:** any twice-differentiable loss plugs in by giving g and h; the step size adapts to the curvature (log loss in probability vs log-odds units).

#### 3. Leaf-wise or level-wise tree growth: what is the difference, and what are the risks?

- **Level-wise (depth-wise):** expand all nodes of a depth before the next; balanced trees; `max_depth` controls size; may spend splits on nodes that gain little; XGBoost default, also CatBoost's `Depthwise`.
- **Leaf-wise (best-first):** expand the leaf with the largest loss reduction; for the same number of leaves reaches lower training loss; trees become deep and unbalanced (ours: 31 leaves, depth 8 to 20); LightGBM, XGBoost `lossguide`.
- **Risks:** leaf-wise overfits small or noisy data; control with `num_leaves` (keep below 2^max_depth), `max_depth`, `min_child_samples`/`min_data_in_leaf`, `min_sum_hessian_in_leaf`, `min_gain_to_split`. Our backtest: 15 leaves 0.6122, 255 leaves 0.5757; leaves of at least 1,000 orders the best single change (0.6222).
- **Symmetric** (CatBoost): one split per level; most constrained; fast inference.

#### 4. How do boosting libraries handle categorical features, and what is the danger of target encoding?

- **One-hot** for low cardinality (LightGBM `max_cat_to_onehot=4`, XGBoost one-hot splits by default, CatBoost `one_hot_max_size`).
- **Partition splits:** LightGBM sorts categories by sum_gradient/sum_hessian and finds the best 2-way partition, O(k log k), with `cat_smooth`, `min_data_per_group`; XGBoost with `max_cat_to_onehot=1`. Can overfit high-cardinality columns (ours: seller as categorical_feature, fit AUC 0.8418, validation 0.6655).
- **Target encoding:** replace each category by a statistic of the target (mean, smoothed with a prior). If computed on the training rows including the row itself, it leaks the label: **target leakage / prediction shift**; train metrics inflate, test metrics drop (ours: 0.8011 fit vs 0.6498 validation, worse than without it, 0.6678).
- **Fixes:** out-of-fold encoding (K-fold), **ordered target statistics** (CatBoost: random permutation, only previous rows, (countInClass + prior)/(totalCount + 1), several permutations), and for time data an encoding strictly from the past (our seller history from orders delivered before the purchase). Handle unseen categories with the prior. Validate with a split that respects time and groups.

#### 5. Which hyperparameters of gradient boosting matter most, and how would you set them?

- **Learning rate × number of trees:** fix a small rate (0.05 to 0.1) and choose trees by **early stopping** on a later validation period; smaller rates need proportionally more trees.
- **Tree complexity:** `max_depth` / `num_leaves`; **leaf brake** `min_child_samples` / `min_child_weight`; these usually matter most.
- **Sampling:** `subsample` (with `subsample_freq` in LightGBM), `colsample_bytree`; **regularization** `reg_lambda`, `reg_alpha`, `gamma`/`min_gain_to_split`; `max_bin` rarely.
- **Ours, one change at a time on a 4-fold rolling backtest:** sampling only one of three columns per tree (0.5750), 255 leaves (0.5757) and 1,000 trees without stopping (0.5891) hurt most; leaves of ≥ 1,000 orders helped most (0.6222 vs 0.6122); learning rate with early stopping hardly mattered; `max_bin` and λ moved the score least; a fixed 50 trees beat early stopping on a drifting inner holdout.
- **Process:** a validation scheme that matches production (time-based), a search over a few important knobs (random or Bayesian search, 'Tuning without fooling yourself'), a final check once on a held-out period.

#### 6. How do XGBoost, LightGBM and CatBoost handle missing values?

- **XGBoost:** sparsity-aware split finding: for each split, try missing values on both sides and store the better **default direction**; values absent from a sparse matrix are missing too.
- **LightGBM:** `use_missing=true`; learns `default_left` per split; `zero_as_missing` optional.
- **CatBoost:** `nan_mode="Min"` (missing as smaller than all values; a split isolating them is always considered), `"Max"`, or `"Forbidden"`.
- **Consequences:** no imputation needed, and missingness itself can be a signal (ours: all three learned "no distance means late" on made-up data). But the direction is learned from training; if missingness changes meaning in production (a broken join), the model routes new holes like old ones: monitor the share of missing values. The logistic regression needs imputation (the course's pipeline fills medians).

#### 7. When is a GPU worth it for gradient boosting?

- **Large data** (roughly a million rows and more, or many features), many boosting rounds, or many models (tuning): histogram building parallelizes well on GPUs.
- **Small data:** start-up, kernel compilation and transfers dominate. Ours: 57,317 rows, CatBoost GPU 1.735 s vs CPU 1.096 s (8 threads); 1.1M rows 2.864 s vs 10.844 s; LightGBM's OpenCL build was slower at both sizes.
- **Compatibility:** the build must support the card: XGBoost 3.5's default wheel (CUDA 13) failed on the V100 ("not compiled for SM 70"); LightGBM's PyPI wheel has OpenCL `gpu` but not `cuda`. CatBoost's GPU defaults differ (128 borders), so results move slightly.
- **Rule:** measure on your own data and hardware, include the first-run cost, and count prediction too (where CatBoost's symmetric trees are fast on CPU).

---

<!-- nav:start -->
**Previous:** [146 · Gradient boosting for any loss](146-gradient-boosting-for-any-loss.md) · **Next:** [148 · A stronger model takes over](148-a-stronger-model-takes-over.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 16 iterations)
<!-- nav:end -->
