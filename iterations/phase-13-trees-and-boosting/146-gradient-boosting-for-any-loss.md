# 146 · Gradient boosting for any loss

`ML` · `Scratch` · [Phase 13: Trees, forests and boosting](README.md) · 30 minutes

**Goal:** find out why it is called *gradient* boosting: each new tree learns the slope of the loss, turned around. Teach the boosting of 'Boosting on stumps' to give probabilities with the log loss: start from the log-odds of the share of late orders, fit each tree to "label minus probability", and give every leaf one Newton step. Write those lines yourself and check them against scikit-learn to sixteen digits. Add row sampling and early stopping. Then race the forest of 'A forest of random trees' on the same orders: the same ranking on the spring months (AUC 0.6929 against 0.6926), better probabilities (log loss 0.3140 against 0.3181), more late orders on Leo's list (283.0 against 268.5), and a different way to fail for each, measured on made-up data where the truth is known.

**You will learn:** what a pseudo-residual is, and why "fit the residuals" becomes "fit the negative gradient" for any loss; the three things a loss must give boosting (a start, a slope, a leaf value), for the squared error, the absolute error and the log loss; the log loss in boosting, with the raw score as a log-odds, read out loud and worked on six orders; the Newton step for a leaf, sum(y − p) ÷ sum(p (1 − p)), worked, why it beats the mean (log loss 0.4178 against 0.5837), and how it explodes in a leaf of one order; why the absolute error starts from the median and puts medians in its leaves; what our orders said about depth and leaf size, and why the AUC and the log loss chose different numbers of trees; row sampling (stochastic gradient boosting) and what it did here; early stopping, scikit-learn's exact rule, and where it stopped against the bottom of the curve; the comparison with the forest in accuracy, calibration, speed and parallel work; bias and variance of ensembles, measured (a forest of stumps stays biased, boosting with too many deep trees grows its variance); how our code matches scikit-learn's `GradientBoostingClassifier`, and why `HistGradientBoostingClassifier` is 45 times faster than ours; the exam, once; and the answer to "compare gradient boosting with a random forest".

**Words you need first:**

- **Terminal:** the text window where you type commands. All commands on this page run in the project folder, `~/orbit`.
- **Regression tree, leaf, stump:** a decision tree that predicts a number; each **leaf** (a node that asks nothing) predicts the mean of the training values that ended there; a **stump** is a tree with one question and two leaves ('Grow the tree, then stop it', 'Boosting on stumps').
- **Boosting, residual, learning rate:** **boosting** builds a model as a sum of small trees fit one after another, each to what the trees before it still get wrong; with the squared error that is the **residual**, true value minus prediction so far; every tree is multiplied by the **learning rate** (also called **shrinkage**) before it is added ('Boosting on stumps').
- **Sigmoid, log-odds, log loss:** the **sigmoid** p = 1 ÷ (1 + e^(−z)) turns any score z into a probability; the score is the **log-odds**, ln(p ÷ (1 − p)); the **log loss** of a probability p is −ln p for a late order and −ln(1 − p) for an on-time one ('Logistic regression by hand').
- **Gradient:** the slope of a function; it points uphill, so a step against it goes downhill ('Gradient descent by hand').
- **Random forest:** many deep trees, each grown on its own bootstrap sample (rows drawn with replacement) with a random choice of columns at every question, averaged ('A forest of random trees').
- **The late-delivery orders and the three periods:** 96,470 delivered orders with a label `late` (1 = arrived after the promised day) and three inputs, `distance_km`, `weight_kg` and `promised_days`. The models learn from the **fit orders** (bought before 1 March 2018, 57,317, 6.60% late), every choice is made on the **validation months** (March to May 2018, 20,550 orders, 10.11% late), and the **exam** (June to August 2018, 18,603 orders) is opened once at the end.
- **AUC, Leo's list, fair count, ECE, Brier score:** **AUC** is the chance that a random late order gets a higher score than a random on-time order (0.5 = a coin; 'ROC-AUC by hand'); **Leo's list** is the riskiest 5% of the orders, whom Leo's support team calls, and "caught" is how many were late ('The threshold is a business decision'); the **fair count** shares tied scores out evenly ('Grow the tree, then stop it'); the **ECE** (expected calibration error) is the average gap between promised and real share of late orders, bin by bin, and the **Brier score** is the mean of (p − y)² ('Is 70% really 70%? Calibration').
- **NumPy, pytest, scikit-learn:** NumPy is the Python library for fast math on arrays of numbers; pytest is the tool that runs tests (small functions that check that code gives the right answers); scikit-learn is the well-known library of ready-made models, here the reference our code must agree with.

> **From Sam, finance:** Two teams want servers for two kinds of tree models, a "forest" and "boosting", and each says theirs is better. I do not need the winner of a beauty contest. I need to know which one gives Leo's team chances of lateness they can put a price on, which one costs less to train and run, and how each one goes wrong, so that we know what to watch for after we pay for it.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions about earlier iterations, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Fill four gaps, run your boosting on the shop, run the full measurement | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and what you measured, and save your work | 2 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

All 10 questions come back to what earlier iterations taught. Four come from 'Boosting on stumps', the boosting this page extends (what a leaf holds, staged predictions, deeper trees, missing values); two from 'A forest of random trees', the model this page races (why its trees can grow at the same time, what averaging did to one tree's wobble); one from 'Logistic regression by hand' (the slope of the log loss, the heart of this page); one from 'Is 70% really 70%? Calibration' (how to report calibration); one from 'Overfitting, bias and variance' (what more data cures); and one from 'Threads, processes and async' (the GIL, behind the speed race). Each one is marked *review* with the iteration it comes from. Write your answer on the **Your answer** line under each question, or run `uv run python scripts/quiz.py 146` to answer by clicking. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page.

A few words used below: a **stump** is a decision tree with one question and two leaves; a **residual** is the true value minus the prediction so far; a **leaf** is a node of a tree that asks nothing and predicts; the **fit orders** are those bought before March 2018, the **validation months** March to May 2018.

**1.** *(review: 'Boosting on stumps')* With the squared error, each new stump is fit to the residuals, and each of its two leaves holds the mean residual of its rows. Why is the mean the right number to put in a leaf?

- A. Because the mean is the single number with the smallest squared error for a group of values: moving every row of the leaf by the mean residual is the best step those rows can take together under that loss
- B. Because the mean is always 0 for residuals
- C. Because the median would be too slow to compute
- D. Because scikit-learn cannot store any other number in a leaf

**Your answer:**

**2.** *(review: 'Boosting on stumps')* What does `staged_predict(X)` of a boosted model give, and why does it cost almost nothing extra?

- A. The predictions of each tree alone, in random order
- B. The training error after each tree, computed by training the model again with 1, 2, 3, ... trees
- C. The prediction with the largest trees first
- D. The prediction after 1, 2, 3, ... trees: the model is a running sum (start value plus learning rate times each tree), so one pass over the trees gives every stage, which is how one model draws its whole error curve

**Your answer:**

**3.** *(review: 'Boosting on stumps')* For the days of delivery, trees of depth 3 reached a validation RMSE (a typical error, in days) of 8.367 with 56 trees, against 8.393 for stumps with 297. What can a tree of depth 3 learn that a model of stumps cannot?

- A. Nothing: deeper trees only learn faster
- B. An interaction, a pattern that needs inputs together ("far **and** heavy" adds more than far plus heavy): a tree of depth h can ask about h inputs on one path, while a model of stumps is a sum of one staircase per input
- C. Values outside the range of the training targets
- D. Missing values, which stumps cannot handle

**Your answer:**

**4.** *(review: 'Boosting on stumps')* Some orders have no distance (a missing value, NaN). What did that page say about boosting them?

- A. Our module accepts them, because our tree sends a missing value to the side chosen in training; scikit-learn's `GradientBoostingRegressor` refuses them, and its `HistGradientBoostingRegressor` accepts them
- B. Both our module and scikit-learn's `GradientBoostingRegressor` drop those orders without a word
- C. Both fill them with 0 before training
- D. No boosting can ever use an order with a missing value

**Your answer:**

**5.** *(review: 'A forest of random trees')* Our forest grew 100 trees in 1.68 s with 16 processes (separate running programs) and in 14.14 s with one. Why can a forest's trees grow at the same time, and why are the trees the same either way?

- A. Because the trees share one random generator, which the processes take turns to use
- B. Because the processes split each tree into 16 parts
- C. Because no tree needs another tree: each one is grown from its own bootstrap sample and its own seed, made from the forest's `random_state` with `SeedSequence.spawn()`, so where and in which order tree t is grown changes nothing
- D. Because Python threads run Python code in parallel

**Your answer:**

**6.** *(review: 'A forest of random trees')* Removing 1% of the fit orders and growing again moved one full tree's chance of late by 0.0495 on average, and a forest of 100 full trees by 0.0225. In the words of 'Overfitting, bias and variance', what did averaging reduce?

- A. The bias: the forest's average prediction moved closer to the truth
- B. The variance: how much the prediction moves when the training orders change; averaging many trees whose mistakes differ cancels part of each tree's wobble
- C. The noise in the labels
- D. The number of leaves of each tree

**Your answer:**

**7.** *(review: 'Logistic regression by hand')* A logistic regression gives an on-time order (y = 0) the probability p = 0.2. What is the slope of that order's log loss along its score z (the number the sigmoid turns into p), and what does it say?

- A. −0.2: raise the score
- B. 0.16, which is p (1 − p)
- C. 0.2, which is p − y: the slope is positive, so lowering the score lowers the loss; the sigmoid's own slope p (1 − p) cancels in the chain rule
- D. 0.8, which is 1 − p

**Your answer:**

**8.** *(review: 'Is 70% really 70%? Calibration')* Why should the ECE (expected calibration error: the weighted average gap between what a model promised and what happened, bin by bin) never be reported alone?

- A. Because it needs a graphics card
- B. Because it is always larger than the Brier score
- C. Because it is the same as the AUC
- D. Because it is not a proper scoring rule: a model that says the overall share to everybody has an ECE of 0 and is useless; report it next to the Brier score or the log loss, which are best on average only when the model says the true probability

**Your answer:**

**9.** *(review: 'Overfitting, bias and variance')* Which of the two problems does collecting more training data cure, by that page's measurements?

- A. High bias: the straight line improved a lot from 3,000 to 61,963 orders
- B. Both equally
- C. High variance: on the wave, degree 15's variance fell from 0.8748 at 20 points to 0.0013 at 1,280, while the line's validation RMSE moved by 0.008 days from 3,000 to 61,963 orders; more data helps variance, not bias
- D. Neither

**Your answer:**

**10.** *(review: 'Threads, processes and async')* Why do threads not speed up a tree written in plain Python, while scikit-learn can grow its trees in threads?

- A. The GIL (global interpreter lock) lets only one thread run Python code at a time; compiled code that does not touch Python objects, such as NumPy's loops or scikit-learn's tree builder, lets go of it, so its threads run at once; for plain Python, processes help
- B. Plain Python has no threads at all
- C. scikit-learn's trees use the graphics card
- D. Threads always make every program slower

**Your answer:**

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

Why "gradient", probabilities with the log loss, the Newton step in each leaf, a loss that ignores outliers, the choice on the shop, row sampling, early stopping, the race against the forest, how each one fails, the check against scikit-learn, and the exam. Every new word is explained the first time it appears. Every number about the shop comes from [`boost_any_loss.py`](../../labs/146-gradient-boosting-for-any-loss/boost_any_loss.py) (practice step 3), run on this server; its full output is in [`results.md`](../../labs/146-gradient-boosting-for-any-loss/results.md).

### 1. Why it is called gradient boosting

'Boosting on stumps' fit every new tree to the **residuals**, y − F (the true value minus the prediction so far, F). It also noticed why that works: for the squared error ½ (y − F)², the slope with respect to the prediction F is −(y − F), so the residual is the slope turned around, the way downhill. Fitting a tree to it and adding a small step of that tree is a step of gradient descent, taken on the predictions instead of on weights.

Jerome Friedman's idea (*Greedy Function Approximation: A Gradient Boosting Machine*, 2001) is to keep that sentence and drop the squared error: **for any loss whose slope you can compute, fit each tree to the negative slope of the loss at every training row**. That number is the **pseudo-residual** ("pseudo" because it is a residual only for the squared error):

> r_i = −∂L(y_i, F) ÷ ∂F, at F = F_{m−1}(x_i)

Read it as "the pseudo-residual of row i is minus the slope of the loss L along the prediction F, measured where the model stands after m − 1 trees". The ∂ ("partial d") means "the slope along this one quantity". The **gradient** of the loss is the list of these slopes, one per training row; its negative says, row by row, which way each prediction should move to lower the loss, and how strongly.

An analogy: a coach watches a team play and writes on each player's card "move left", "move right, a lot", "stay". The next training session (the next tree) teaches the team to follow the cards, grouping players who got similar cards. With the squared error, the cards say "move by your residual"; with another loss, the cards are computed from that loss.

So boosting needs three things from a loss, and our module asks each loss object for exactly these (plus the loss itself, to report it):

| Loss | Start value F₀ | Pseudo-residual (what each tree fits) | Leaf value (how far each leaf moves) |
|---|---|---|---|
| squared error, ½ (y − F)² | the mean of y | y − F, the residual | the mean of the leaf's residuals (already what the tree holds) |
| absolute error, \|y − F\| | the median of y | the sign of y − F: +1 or −1 | the median of the leaf's residuals |
| log loss, for y = 1 or 0 | the log-odds of the share of 1s | y − p, with p = sigmoid(F) | one Newton step: sum(y − p) ÷ sum(p (1 − p)) |

The last column is new. The tree finds **where** to split by fitting the pseudo-residuals with the squared error (the tree of 'Grow the tree, then stop it' is reused unchanged). But the leaf values it holds, the means of the pseudo-residuals, are not always the best **distance** to move. So after the tree is grown, the loss gets a chance to set each leaf's value (our `update_leaves()`, scikit-learn's `_update_terminal_regions`). For the squared error the mean is already best and nothing changes; that is why 'Boosting on stumps' never needed this step.

### 2. Probabilities: the log loss in boosting

For a yes/no label, boosting works on the **log-odds**. The raw score F of an order is any number from minus to plus infinity, and the chance of late is p = sigmoid(F) = 1 ÷ (1 + e^(−F)): F = 0 means p = 0.5, F = −2.65 means p = 0.066. This is the logistic regression of 'Logistic regression by hand' with one change: the score is a sum of trees instead of a weighted sum of the inputs.

**The start.** The best single raw score for all rows is the log-odds of the share of 1s:

> F₀ = ln(r ÷ (1 − r))

Read it as "the start is the natural logarithm of r divided by one minus r", with r the share of late orders. **Worked** on the fit orders: r = 0.0660, so F₀ = ln(0.0660 ÷ 0.9340) = ln(0.0707) = **−2.649**, and sigmoid(−2.649) = 0.0660 again. Every order starts at a 6.60% chance of late.

**The pseudo-residual.** 'Logistic regression by hand' found the slope of the log loss along the score: p − y (the sigmoid's own slope p (1 − p) cancels in the chain rule). Turned around:

> r_i = y_i − p_i

Read it as "the pseudo-residual of an order is its label minus its probability". A late order (y = 1) at p = 0.2 gets +0.8: "push its score up, a lot". An on-time order (y = 0) at p = 0.2 gets −0.2: "push it down, a little". The pseudo-residuals always lie between −1 and +1.

**Six orders, one round, by hand** (lab part 0; learning rate 1 so that the step is easy to see):

| distance (km) | 100 | 200 | 300 | 400 | 500 | 600 |
|---|---|---|---|---|---|---|
| late | 0 | 0 | 1 | 0 | 1 | 1 |
| start F₀ | 0 | 0 | 0 | 0 | 0 | 0 |
| p = sigmoid(F₀) | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 | 0.5 |
| y − p | −0.5 | −0.5 | +0.5 | −0.5 | +0.5 | +0.5 |
| stump: distance ≤ 250? | yes | yes | no | no | no | no |
| leaf value (Newton step) | −2.0 | −2.0 | +1.0 | +1.0 | +1.0 | +1.0 |
| new p = sigmoid(0 + 1 × leaf) | 0.1192 | 0.1192 | 0.7311 | 0.7311 | 0.7311 | 0.7311 |

Three of six are late, so F₀ = ln(0.5 ÷ 0.5) = 0 and every p is 0.5. The log loss of that start is ln 2 = **0.6931** per order. The stump fit to the pseudo-residuals asks "distance ≤ 250?": the two near orders are both on time. The next part explains the leaf values −2.0 and +1.0. After this one stump the log loss is **0.4178**; scikit-learn's `GradientBoostingClassifier` with the same settings gives the same six probabilities. A second stump (lab part 0) takes them to 0.0406, 0.0406, 0.4598, 0.4598, 0.9143, 0.9143, log loss 0.2758.

### 3. The leaf value: one Newton step

The stump's leaves hold the **mean** of the pseudo-residuals: −0.5 on the near side, (+0.5 − 0.5 + 0.5 + 0.5) ÷ 4 = +0.25 on the far side. Used as steps, they would give the near orders sigmoid(−0.5) = 0.3775 and the far ones sigmoid(0.25) = 0.5622. But the far side holds 3 late orders of 4: the best chance for them is 0.75, a log-odds of ln(0.75 ÷ 0.25) = **1.0986**. The mean step, 0.25, is far too short. Why: a pseudo-residual is measured in **probability**, but the step is taken in **log-odds**, and near p = 0.5 one unit of log-odds moves p by only about a quarter.

The fix uses the **curvature** of the loss too, how fast its slope changes. For the log loss, the curvature along F is p (1 − p) (at most 0.25, at p = 0.5). Newton's method ('Gradient descent by hand' uses the slope only; Newton divides the slope by the curvature) takes, for one leaf, the step

> v = Σ (y_i − p_i) ÷ Σ p_i (1 − p_i), over the orders i in the leaf

Read it as "the leaf's value is the sum of the pseudo-residuals of its orders, divided by the sum of p times one minus p over the same orders". **Worked**, far leaf: (0.5 − 0.5 + 0.5 + 0.5) ÷ (4 × 0.25) = 1.0 ÷ 1.0 = **+1.0**, close to the best 1.0986. Near leaf: (−0.5 − 0.5) ÷ (2 × 0.25) = **−2.0**. With these values the log loss after one stump is 0.4178; with the leaf means it would be **0.5837** (lab part 0). This is the leaf value of Friedman's paper for the log loss and of scikit-learn (its source says: "Make a single Newton-Raphson step"). XGBoost, the paper of this phase, builds the same slope-and-curvature idea into how it chooses the questions themselves ('XGBoost, LightGBM and CatBoost').

**A Newton step can explode.** Take a leaf that holds **one** late order that the model already gives p = 0.0001. Its value is (1 − 0.0001) ÷ (0.0001 × 0.9999) = 1 ÷ 0.0001 = **10,000**: a tiny curvature in the denominator makes a huge step. In a big leaf many orders share the denominator, so this hardly happens; with deep trees and no leaf brake it does. Lab part 5a grew trees of depth 6 with `min_samples_leaf=1` and learning rate 0.5: after a few hundred trees the validation log loss jumped to 536.9. The extra check [`newton_blowup.py`](../../labs/146-gradient-boosting-for-any-loss/newton_blowup.py) shows that scikit-learn does the same with the same settings, on the orders with every input known (its validation log loss 0.3234 after one tree, 0.6868 after 500; its largest leaf value 5.47 × 10²⁰), and that our largest leaf, −3.0 × 10¹⁵, held one training order. (The two do not grow the same trees here: with leaves of one order many questions tie.) A safe leaf size prevents it; XGBoost has two settings for exactly this, `min_child_weight` ("Minimum sum of instance weight(hessian) needed in a child", where the hessian is the curvature p (1 − p)) and `max_delta_step`, a cap on each leaf's step.

### 4. Any loss: the absolute error

The table of part 1 has one more row, to show that "any loss" means any. The **absolute error** |y − F| punishes a mistake by its size, not its square ('Losses: how a model is punished': a parcel lost for a month costs 10 times a 3-day miss, not 100 times). For boosting:

- **Start:** the median of y, the number with the smallest total absolute error.
- **Pseudo-residual:** the slope of |y − F| is −1 where the prediction is too high and +1 where it is too low, so each tree fits only the **sign** of the residual. A parcel 3 days late and one 100 days late send the same signal.
- **Leaf value:** the signs say where to split, not how far to move; the leaf takes the **median** of its residuals.

scikit-learn's `GradientBoostingRegressor(loss="absolute_error")` does this, with one detail our tests found: in a leaf with an even number of rows it takes the **lower** of the two middle values (its percentile function with every weight 1), while the start is the usual median (the mean of the two middle values). Ours copies both, and the two agree to 1e-12 at every stage with stumps. One test plants a single target of 1,000 among values from 0 to 10: the predictions of the absolute-error model moved by less than 1 anywhere, those of the squared-error model by more than 1. (scikit-learn also offers `loss="huber"`, the squared error for small mistakes and the absolute error for big ones, from 'Losses: how a model is punished'.)

**Ties.** A tree fit to signs, or to the log loss's first pseudo-residuals (1 − p or −p, two values only), often meets two questions that leave exactly the same counts on each side, the same gain. scikit-learn visits the columns in a random order and may take the other question. With depth-3 trees and no brake our tests saw this on 8 of 8 random tables (the training loss stayed equal to 1e-3, the held-out AUC within 0.002); with a leaf brake the models agree to 1e-12.

### 5. On the shop: depth, leaf size and the number of trees

The late label, learning rate 0.1, up to 500 trees, on the 57,317 fit orders, scored on the 20,550 validation orders (lab part 1; missing inputs kept: our trees send them to a side). Always saying the fit share of late orders gives a validation log loss of **0.3361**. The settings are chosen by the lowest validation **log loss**: it is the loss the model is trained on, and a proper scoring rule that sees both the ranking and the calibration.

| max_depth | min_samples_leaf 1 | 200 | 1,000 |
|---|---|---|---|
| 1 (stumps) | 0.3165 (494 trees) | 0.3160 (490) | 0.3153 (500) |
| 2 | 0.3160 (134) | 0.3153 (247) | 0.3144 (154) |
| 3 | 0.3163 (64) | 0.3157 (129) | 0.3142 (165) |
| 4 | 0.3164 (62) | 0.3159 (50) | 0.3145 (67) |
| 6 | 0.3179 (28) | 0.3158 (54) | **0.3142 (74)** |

Each cell is the lowest validation log loss and the number of trees where it was reached. Chosen: **depth 6, leaves of at least 1,000 orders, 74 trees**, log loss 0.3142 (0.31419), AUC 0.6870 there. Depth 3 with the same leaves was as good to four digits. Three lessons:

- **The leaf brake mattered more than the depth.** Leaves of 1,000 orders won in every row; with no brake, deeper trees reached their best sooner and then got worse faster (depth 6: best at 28 trees, 0.3386 at 500).
- **Deeper trees need fewer trees:** stumps were still improving at 500, depth 6 was best at 74. Each deeper tree can learn interactions ('Boosting on stumps') and moves more per round.
- **The AUC and the log loss disagree on when to stop.** For the chosen settings the validation AUC peaked after **5 trees** (0.6917) and then slid (0.6845 at 100, 0.6697 at 500), while the log loss kept falling until 74. One likely reading: the spring had 10.11% late orders against 6.60% in the fit months, and the later trees raised the probabilities a little towards that level (the mean chance of late on the spring went from 0.0660 at the start to 0.0711 after 74 trees), which the log loss rewards and the AUC (which only looks at the order) cannot see, while they also fit details of the fit months that ranked the spring a little worse. A choice "by AUC" would have taken 5 to 12 trees; this page states its rule (log loss) before looking, and reports both.

### 6. Row sampling: stochastic gradient boosting

Friedman added one more idea in *Stochastic Gradient Boosting* (2002): at every round, draw a random share of the training rows **without replacement**, and fit the tree, and its leaf values, on those rows only. Every row's prediction is still updated by the new tree. scikit-learn calls the share `subsample`; its documentation says: "If smaller than 1.0 this results in Stochastic Gradient Boosting. ... Choosing `subsample < 1.0` leads to a reduction of variance and an increase in bias." It is the forest's idea of different data for every tree, borrowed by boosting, with two differences: no row is drawn twice (no bootstrap), and the trees still learn one after another.

Lab part 2, the chosen settings with four shares and three seeds each (the seed is the start of the random draws):

| subsample | rows per tree | best validation log loss (seeds 0, 1, 2) | AUC there | ms per tree |
|---|---|---|---|---|
| 1.0 | 57,317 | 0.3142, 0.3142, 0.3142 | 0.6870 | 155 |
| 0.8 | 45,853 | 0.3146, 0.3140, 0.3147 | 0.6812 to 0.6872 | 128 |
| 0.5 | 28,658 | 0.3142, 0.3143, 0.3146 | 0.6828 to 0.6884 | 87 |
| 0.2 | 11,463 | **0.3133, 0.3137, 0.3136** | 0.6890 to 0.6926 | 38 |

`int(subsample × n)` rows per tree, as scikit-learn counts them: int(0.2 × 57,317) = 11,463. With every row (1.0) nothing is random, and the three seeds give the same model. With a share, the seeds differ: at 0.5 the best number of trees was 122, 44 and 50. Only 0.2 beat the full rows on every seed, by about 0.0006 of log loss, and it was **4 times faster** per tree (fewer rows to sort). The rule chose it (lowest mean over three seeds), and the final model of the next parts uses `subsample=0.2, random_state=0`. The gain is small, and the speed is the surer win. Why a share can help: each tree sees a different sample, so a tree fits less of the noise of any one sample, the same "make the parts differ" idea as the forest; with leaves of 1,000 orders, 0.2 also makes each tree simpler.

### 7. Early stopping: watching the validation loss

'Boosting on stumps' chose the number of trees by drawing the validation curve after the fact. **Early stopping** does it while training: after every tree, score the validation rows, and stop when the score has stopped improving. Our `fit(X, y, eval_set=(X_val, y_val))` records the validation loss of every stage (`validation_loss_`), and with `n_iter_no_change=k` it stops by scikit-learn's exact rule:

> keep the last k validation losses (they start as "infinitely bad"); after each tree, if its loss + tol is lower than **at least one** of them, it replaces the oldest; otherwise, stop

Read it as "a new tree may go on as long as it beats at least one of the k kept losses by more than tol". **Worked**, k = 3, tol = 0, validation losses after trees 1 to 7: 0.320, 0.318, 0.319, 0.317, 0.3175, 0.3178, 0.3179. Trees 1 to 3 fill the three places. Tree 4 (0.317) beats them and replaces 0.320. Tree 5 (0.3175) beats 0.318 and replaces it. Tree 6 (0.3178) beats 0.319. Tree 7 (0.3179) beats none of 0.317, 0.3175, 0.3178: stop. The model keeps **all 7 trees**, although the best was tree 4. scikit-learn's `GradientBoostingClassifier` does the same (it does not go back to the best tree); LightGBM and XGBoost record the best round (`best_iteration`) so that you can predict with it, and with our `validation_loss_` you can take `trees_[:best]`. Our tests make scikit-learn's own validation split (its `validation_fraction`, drawn with `train_test_split`) and give it to ours: both stop after the same tree, with the same probabilities.

Two traps. **Which validation rows.** scikit-learn holds out a **random** share of the training rows; for orders that arrive in time that is the wrong question ('An honest exam: validation'), so this page passes the spring months as `eval_set`. **tol is in the units of the loss.** scikit-learn compares tol with the binomial deviance, twice our mean log loss, so tol = 1e-4 there is 5e-5 here; our tests pass tol ÷ 2.

Lab part 3, the chosen settings, all rows, up to 1,000 trees: the full curve's lowest validation log loss is **0.31419 at 74 trees**.

| n_iter_no_change | tol | Stopped after | Validation log loss there | Above the lowest |
|---|---|---|---|---|
| 5 | 1e-4 | 39 | 0.31457 | +0.00038 |
| 5 | 0 | 55 | 0.31432 | +0.00012 |
| 10 | 1e-4 | 44 | 0.31452 | +0.00033 |
| 20 | 1e-4 | 68 | 0.31423 | +0.00004 |
| 20 | 0 | 79 | 0.31434 | +0.00015 |
| 50 | 1e-4 | 95 | 0.31442 | +0.00023 |

Small patience and a positive tol stop early, before the bottom (39 trees); a long patience stops late and keeps the extra trees (95). The curve is flat near its bottom, so every row is within 0.0004 of the lowest. And the validation months have now been used to stop: a score on them is a little optimistic, which is one more reason the exam is separate.

### 8. Gradient boosting against a random forest

Both are **ensembles** of trees (models made of many models). They are built in opposite ways:

| | Random forest | Gradient boosting |
|---|---|---|
| How the trees are grown | **side by side**, independent: each on its own bootstrap sample, random columns at every question | **one after another**: each tree is fit to the pseudo-residuals of the trees before it |
| Each tree | deep, low bias, high variance (the classic forest; on our three inputs the spring chose short trees with leaves of 3,200 orders) | small (here depth 6 with leaves of 1,000 orders; often depth 3 to 8), high bias, low variance |
| How they combine | an average | a sum, each tree shrunk by the learning rate |
| What the ensemble fixes | variance: averaging cancels the trees' different mistakes | bias: every tree fixes part of what is still wrong |
| More trees | never overfits (the average settles); only costs time | overfits after a point; the number of trees is chosen on validation |
| Settings that matter | the leaf size, `max_features` | the learning rate, the number of trees, the depth or leaf size, `subsample` |
| Parallel work | every tree at once | only inside a tree (the libraries split the search for a question over threads) |

**On the validation months** (lab part 4; the forest is the one chosen in 'A forest of random trees': 100 trees, all three columns, `min_samples_leaf=3200`, seed 0):

| Model | AUC | Leo's list (fair) | ECE | Brier | Log loss |
|---|---|---|---|---|---|
| boosting (74 trees, depth 6, leaf 1,000, subsample 0.2) | **0.6929** | **283.0** | **0.0322** | **0.08849** | **0.3140** |
| forest (100 trees) | 0.6926 | 268.5 | 0.0368 | 0.08944 | 0.3181 |
| the course's logistic regression | 0.6604 | 265.0 | 0.0352 | 0.08943 | 0.3199 |

The ECE uses 10 bins with the same number of orders, as the product's `evaluate.py`. The **ranking** is the same: boosting − forest = +0.0003 AUC, with a 95% paired bootstrap range of **−0.0052 to +0.0059** (1,000 draws, seed 0, 'Is the difference real?'): the data cannot tell them apart. Both beat the logistic regression on these months (+0.0326 and +0.0322, ranges clear of 0). The **probabilities** differ: boosting's log loss and Brier score are lower and its ECE smaller. Every model here predicts too low a chance on the spring (mean 0.0699 for boosting, 0.0672 forest, 0.0706 logistic, against 10.11% late), because the spring was later than the fit months. Boosting's probabilities kept closer to the truth; this page does not prove why, but one difference is built in: boosting's leaves are Newton steps on the log loss itself, while the forest's leaves are shares of late orders averaged over trees that never looked at the log loss. And boosting put **283.0** late orders on Leo's list of 1,028 against 268.5: the top of its ranking was better even though the whole ranking was not.

**Speed** (lab part 4, medians of 3 runs, 57,317 fit orders, 20,550 to predict; one thread per process):

| | Time |
|---|---|
| boosting fit (74 trees, subsample 0.2), 1 process | 2.06 s |
| forest fit (100 trees), 1 process | 14.57 s |
| forest fit (100 trees), 16 processes | 1.48 s |
| boosting predict | 208.7 ms |
| forest predict | 261.3 ms |

Here boosting was 7 times cheaper to train on one process, because it needs fewer trees, each on a fifth of the rows, while the forest grows 100 trees of 13 leaves on full bootstrap samples. But only the forest can use 16 processes: its trees do not need each other. Tree 50 of a boosted model cannot start before tree 49 has moved every prediction. That is the price of fixing mistakes one after another. Libraries parallelize **inside** a tree instead (the search over columns and thresholds), part of why the next page's libraries are fast.

### 9. How each one fails: bias and variance of ensembles

'Overfitting, bias and variance' split a model's expected squared error into **bias²** (how far the average model, over many training sets, is from the truth), **variance** (how much one model moves around that average when the training set changes) and the noise that no model can remove. That page measured it on a made-up wave. Lab part 5c does the same for ensembles: a made-up truth with a bump and an interaction of two inputs, 32 training sets of 400 rows each (noise with a variance of 0.25), every model trained on each set and scored on 441 test points:

| Model | bias² | variance | bias² + variance |
|---|---|---|---|
| one full tree | 0.0092 | 0.2615 | 0.2707 |
| forest, 100 full trees | 0.0031 | **0.0623** | 0.0654 |
| forest, 100 stumps | **0.4577** | 0.0210 | 0.4787 |
| boosting, stumps, 10 trees | 0.4664 | 0.0069 | 0.4733 |
| boosting, stumps, 100 trees | 0.1942 | 0.0170 | 0.2112 |
| boosting, stumps, 1,000 trees | 0.1486 | 0.0338 | 0.1824 |
| boosting, depth 4, 100 trees | 0.0034 | 0.0529 | **0.0564** |
| boosting, depth 4, 2,000 trees | 0.0042 | **0.1235** | 0.1277 |

**Worked**, one full tree: 0.0092 + 0.2615 = 0.2707, plus the noise 0.25 gives an expected test error of about 0.52. How to read the table:

- **A forest cuts variance and keeps the bias of its trees.** Averaging 100 full trees took the variance from 0.2615 to 0.0623, the formula ρσ² + (1 − ρ)σ² ÷ B of 'A forest of random trees' at work, with the bias as small as one tree's. But a forest of **stumps** stays as biased as one stump (0.4577): an average of 100 models that all miss the shape misses it too. The forest's failure is **underfitting** when its trees are too simple, and no number of trees fixes it.
- **Boosting cuts bias, round by round, and grows variance as it goes.** Stumps: bias 0.4664, 0.1942, 0.1486 after 10, 100, 1,000 trees, while the variance rose from 0.0069 to 0.0338. The bias stops near 0.15 because stumps cannot learn the interaction of the two inputs ('Boosting on stumps'). Depth-4 trees learn it (bias 0.0034) and give the best model of the table at 100 trees. With 2,000 trees the variance more than doubled, to 0.1235: boosting's failure is **overfitting** with too many rounds (or too big steps), and the number of trees is a setting to choose.

The same two shapes on the shop (lab parts 5a and 5b; validation log loss as trees are added):

| Trees | 1 | 10 | 50 | 100 | 500 | 1,000 |
|---|---|---|---|---|---|---|
| boosting, chosen settings (rate 0.1, no subsample) | 0.3323 | 0.3192 | 0.3143 | 0.3144 | 0.3165 | 0.3184 |
| boosting, depth 6, leaf 1, rate 0.5 | 0.3235 | 0.3350 | 0.3898 | 0.4628 | 536.9 | 537.0 |
| forest, chosen settings | 0.3182 | 0.3189 | 0.3183 | 0.3181 | | |
| forest, full trees, 1 column | 5.3066 | 1.9749 | 1.1041 | 0.8702 | | |

(The forests were grown to 200 trees: 0.3181 and 0.6921.) Boosting's curve turns back up after 74 trees with the chosen settings, slowly, and explodes with deep trees, a large step and leaves of one order (part 3). Meanwhile its log loss on the fit orders kept falling (0.2316 at 50 trees, 0.2210 at 1,000; and to **0.0062** at 1,000 for the exploding model): the gap between the two is overfitting. The forest's curves only go down or stay flat as trees are added. The full trees' huge log loss is not overfitting by more trees: each full tree says 0% or 100% late, a confident mistake costs up to 34.5 (−ln 10⁻¹⁵, the clip), and averaging more trees pulls the probabilities away from 0 and 1. That forest fails by its leaves, as 'A forest of random trees' found: the leaf size is its setting that matters.

### 10. Against scikit-learn, and the fast version

scikit-learn's `GradientBoostingClassifier(loss="log_loss")` with the same settings (lab part 6, on the 57,005 fit orders with all three inputs known, because it refuses missing values; inputs rounded to float32 as its trees store them; no subsample, so nothing is random):

- **The probabilities agree to 3.6 × 10⁻¹⁶** on all 20,448 validation orders, with `random_state` 0, 1 and 2: no tie, thanks to the leaves of 1,000 orders. Its `train_score_`, the binomial deviance, is twice our mean log loss to six digits (0.461487).
- **Where the two can differ:** ties (part 4); `subsample < 1`, where the two draw different random rows (our tests compare the held-out AUC over five seeds: within 0.02); missing values, which ours accepts; and scikit-learn grows the subsampled trees on all rows with weight 0 for the rows left out, while ours grows them on the drawn rows only.

**`HistGradientBoostingClassifier`** is scikit-learn's fast version. Its documentation says it "is much faster than `GradientBoostingClassifier` for big datasets (n_samples >= 10 000)", that it is "inspired by LightGBM", and that it has "native support for missing values (NaNs)". The trick: before training, every input is cut into at most 255 **bins** (`max_bins=255`, plus one bin for missing values), so a node tries at most 255 thresholds per column instead of one per distinct value, and counts are kept per bin (a **histogram**). With comparable settings (`max_iter=74`, `max_depth=6`, `max_leaf_nodes=None`, `min_samples_leaf=1000`, `early_stopping=False`), one thread, medians of 3:

| | Fit | Predict 20,448 orders | Validation AUC |
|---|---|---|---|
| ours | 9.07 s | 165.7 ms | 0.6855 |
| `GradientBoostingClassifier` | 4.36 s | 27.6 ms | 0.6855 |
| `HistGradientBoostingClassifier` | **0.20 s** | 50.6 ms | 0.6836 |

The fast version was 45 times faster to train than ours and 22 times faster than the classic one, with a validation AUC within 0.002 (its binned thresholds give slightly different trees: up to 0.074 apart in the chance of late). On all fit orders, missing values included, it scored 0.6847. One default to know: its `early_stopping="auto"` turns early stopping on by itself above 10,000 rows, with a random 10% of the training rows as validation; for orders that arrive in time, turn it off or pass your own later months (its `fit()` takes `X_val` and `y_val` in version 1.10). The next page, 'XGBoost, LightGBM and CatBoost', opens up the libraries that made these tricks famous.

### 11. The exam, once

The models chosen on the spring, retrained on every order before June 2018 (77,867) and scored once on the summer (lab part 7):

| Model | Validation AUC | Exam AUC | Leo's list, validation (of 1,028) | Leo's list, exam (of 930) | Exam ECE | Exam Brier |
|---|---|---|---|---|---|---|
| boosting | 0.6929 | 0.5244 | 283.0 | 76.0 | 0.0537 | 0.03996 |
| forest | 0.6926 | 0.5071 | 268.5 | 70.0 | 0.0513 | 0.03884 |
| the course's logistic regression | 0.6604 | **0.7343** | 265.0 | 76.0 | 0.0535 | **0.03729** |

Boosting − logistic on the exam: −0.2098 AUC, 95% paired range −0.2342 to −0.1863. Boosting lost the summer as the single tree, the forest and the stumps did. The earlier pages found why: in June to August 2018 the shop cut its promises, most of all for near orders (a median of 8 days in August, 'A forest of random trees'), so near orders, safe in every training month, became the late ones ('A decision tree: the best question', 'Boosting on stumps'). Trees learn steps that stay flat beyond the promises they saw, and boosting, like the forest, learned the old pattern well. Nothing is chosen from this table; the honest remedies are tried on validation first in 'XGBoost, LightGBM and CatBoost', and 'A stronger model takes over' decides.

### Key terms

| Term | Meaning |
|---|---|
| **Gradient boosting** | Boosting where each tree is fit to the negative gradient of the loss at every training row, then added with a small step; works for any loss whose slope you can compute (Friedman, 2001) |
| **Pseudo-residual** | Minus the slope of the loss along the prediction, for one row: what the next tree is fit to; y − F for the squared error, y − p for the log loss, the sign of y − F for the absolute error |
| **Loss gradient** | The list of the loss's slopes along each training row's prediction; its negative says which way, and how strongly, each prediction should move |
| **Newton step (leaf value)** | A leaf value from the slope and the curvature of the loss; for the log loss, Σ(y − p) ÷ Σ p(1 − p) over the leaf's rows |
| **Log-odds (raw score)** | ln(p ÷ (1 − p)): the number a boosted classifier adds trees to; the sigmoid turns it into a probability |
| **Subsampling (stochastic gradient boosting)** | Fitting each tree on a random share of the rows drawn without replacement (`subsample`); faster, sometimes more accurate (Friedman, 2002) |
| **Early stopping** | Stopping the rounds when the validation loss has not improved by more than tol for a number of rounds (`n_iter_no_change`) |
| **Bias and variance of ensembles** | A forest averages low-bias, high-variance trees and cuts variance; boosting adds high-bias, low-variance trees and cuts bias, and can overfit with too many rounds |
| **Histogram-based boosting** | Boosting that first cuts every input into at most 255 bins, so each node tries few thresholds (`HistGradientBoostingClassifier`, LightGBM) |
| **Binomial deviance** | Twice the mean log loss; scikit-learn's `train_score_` for the log loss |

### Common mistakes

- Fitting each tree of a classifier to y − p and keeping the leaf means: the steps come out far too short (log loss 0.5837 instead of 0.4178 after one stump of the six orders). The leaves need the loss's own value, a Newton step.
- Thinking the raw score of a boosted classifier is a probability: it is a log-odds (−2.649 at the start of the shop); call `predict_proba()`.
- Letting leaves of one row meet the log loss with a large step: a confidently wrong row in its own leaf gets a step of 1 ÷ p, and the model explodes (validation log loss 536.9). Use a leaf brake (or XGBoost's `min_child_weight`).
- Choosing the number of trees by AUC and reading the probabilities as calibrated, or the other way round: the AUC peaked at 5 trees, the log loss at 74. Say which score rules before looking.
- Expecting early stopping to keep the best tree: scikit-learn's `GradientBoostingClassifier` keeps every tree up to the stop (39 trees when the best was 74, or 95 when it was 74).
- Early stopping on a random share of the training rows when the data arrive in time: pass later months as the validation set.
- Comparing `tol` across libraries without its units: scikit-learn's tol is on the deviance, twice the log loss.
- Saying "boosting is always more accurate than a forest": on the spring the two ranked the same (AUC +0.0003, range −0.0052 to +0.0059); boosting's win was in the probabilities and the top of Leo's list.
- Adding trees to a forest to fix underfitting: a forest of 100 stumps kept a bias of 0.4577. More trees cut variance, not bias.
- Trying to grow boosted trees in parallel processes, as a forest's: each tree needs the predictions of the one before it.
- Leaving `HistGradientBoostingClassifier`'s `early_stopping="auto"` on for data in time: above 10,000 rows it stops on a random 10% of the training rows.

### Read more

- Jerome H. Friedman, *Greedy Function Approximation: A Gradient Boosting Machine*, Annals of Statistics 29(5), 2001: the gradient view, the losses, and the Newton leaf for the log loss.
- Jerome H. Friedman, *Stochastic Gradient Boosting*, Computational Statistics & Data Analysis 38(4), 2002: row sampling.
- scikit-learn documentation, [*Gradient-boosted trees*](https://scikit-learn.org/stable/modules/ensemble.html#gradient-boosted-trees) (the losses, shrinkage, subsampling, early stopping, the histogram version) and [*GradientBoostingClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.GradientBoostingClassifier.html) and [*HistGradientBoostingClassifier*](https://scikit-learn.org/stable/modules/generated/sklearn.ensemble.HistGradientBoostingClassifier.html) (every setting).
- Trevor Hastie, Robert Tibshirani and Jerome Friedman, [*The Elements of Statistical Learning*](https://hastie.su.domains/ElemStatLearn/) (2nd edition, Springer, 2009), chapter 10 (boosting and additive trees, the losses, regularization by shrinkage and subsampling) and chapter 15 (random forests, and the comparison with boosting). Free on the authors' page.
- Tianqi Chen and Carlos Guestrin, *XGBoost: A Scalable Tree Boosting System*, KDD 2016 (arXiv 1603.02754), the paper of this phase: the slope and the curvature of part 3, built into the choice of every question.

## Practice

Everything runs in one **terminal** (the text window where you type commands), in the project folder: `cd ~/orbit`. No graphics card is needed. Steps 2 and 3 read the shop's database (the PostgreSQL container `orbit-postgres` must be running); nothing is written to it.

This is a **Scratch** iteration: you write the key lines yourself. Your task is in [`gym/146-gradient-boosting-for-any-loss/`](../../gym/146-gradient-boosting-for-any-loss/) (the folder of tasks to solve, explained in [`gym/README.md`](../../gym/README.md)), and the finished version is in [`src/scratch/tree/boosting.py`](../../src/scratch/tree/boosting.py) (`src/scratch/` is the project's library of ideas built by hand; this page extends the module of 'Boosting on stumps' with the log loss, the absolute error, row sampling, early stopping and `GradientBoostingClassifier`).

### 1. Fill the four gaps (5 min)

Open [`gym/146-gradient-boosting-for-any-loss/task.py`](../../gym/146-gradient-boosting-for-any-loss/task.py). Its top explains every word: the **raw score** (a log-odds), the **sigmoid**, the **log loss**, a **pseudo-residual** (the slope of the loss turned around), a **Newton step**, **subsample** and a **seed**. It uses the finished regression tree of 'Grow the tree, then stop it', so the questions are found for you. Four places are marked `# YOUR CODE`:

1. **`start_value()`**: theory part 2: the log-odds of the share of 1s, with the share kept away from 0 and 1. Two lines.
2. **`pseudo_residuals()`**: theory part 2: the label minus the probability. One line.
3. **`newton_leaf_values()`**: theory part 3: for every node, the sum of y − p over the sum of p (1 − p), with `np.bincount` (it adds up values per node number). Three or four lines.
4. **`BoostedClassifier.fit()`, the loop**: theory parts 1, 3 and 6: a regression tree fit to the pseudo-residuals of the drawn rows, its leaves set to Newton steps from the same rows, and every row's raw score moved by the learning rate times its leaf. Four or five lines.

Then run the tests (**pytest** is the tool that runs tests and reports which ones fail):

```bash
uv run pytest gym/146-gradient-boosting-for-any-loss
```

Before you write anything: `14 failed`. The tests check the start, the pseudo-residuals and the two Newton steps of the six orders (−2.0 and +1.0), the probabilities after one and two stumps, your probabilities against **scikit-learn**'s `GradientBoostingClassifier` stage by stage (stumps with two learning rates, and depth-3 trees with leaves of at least 20 rows), and row sampling (each tree learns from int(subsample × n) rows, the same seed gives the same model, the held-out AUC within 0.02 of scikit-learn's with `subsample=0.5`). When you see `14 passed`, compare your lines with [Answers: practice](#answers-practice).

### 2. Run your boosting on the shop (1 min)

```bash
uv run python gym/146-gradient-boosting-for-any-loss/task.py
```

It boosts the six orders, then the page's chosen settings (74 trees of depth 6, leaves of at least 1,000 orders) on the 57,317 fit orders, with all the rows and with `subsample=0.2`, scored on March to May. What it printed on our server with the solution, in about 16 seconds:

```
six orders  start 0.0000, p after one stump [0.1192 0.1192 0.7311 0.7311 0.7311 0.7311]
            after two stumps [0.0406 0.0406 0.4598 0.4598 0.9143 0.9143]
            (page: 0.1192 twice, 0.7311 four times; then 0.0406 0.0406 0.4598 0.4598 0.9143 0.9143)
the shop    57,317 fit orders, 20,550 validation orders (March to May)
  subsample 1.0: validation log loss 0 trees 0.3361, 10 trees 0.3192, 74 trees 0.3142; AUC 0.6870; mean chance 0.0711 (share late 0.1011)
  subsample 0.2: validation log loss 0 trees 0.3361, 10 trees 0.3215, 74 trees 0.3140; AUC 0.6929; mean chance 0.0699 (share late 0.1011)
```

The same numbers as the theory (parts 2, 5 and 8): your loop grows the same trees as the finished module, and draws the same rows with the same seed. Without the database, the script prints that it skipped the shop.

### 3. The full measurement (3 min)

[`boost_any_loss.py`](../../labs/146-gradient-boosting-for-any-loss/boost_any_loss.py) uses the finished `src/scratch/tree/boosting.py` and `forest.py`, so it works before you fill your gaps. It takes about **17 minutes** and uses up to 16 processes: start it, and read its top while it runs (it lists the parts and explains every word), or read the output we saved in [`results.md`](../../labs/146-gradient-boosting-for-any-loss/results.md). `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1` keep NumPy and scikit-learn on one thread per process, so that the timings say how many processes or threads were used:

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/boost_any_loss.py
```

What it printed on our server (parts shortened):

```
0. Six made-up orders: distance (km) -> late (1) or on time (0); learning rate 1
   log loss after the stump (Newton leaves): 0.4178
   log loss after the stump with the leaf means instead: 0.5837
1. The late label with the log loss: depth x min_samples_leaf, learning rate 0.1
   always the fit share of late orders: validation log loss 0.3361
   chosen (lowest validation log loss): {'max_depth': 6, 'min_samples_leaf': 1000, 'n_estimators': 74}
2. Row sampling: each tree learns from a random share of the fit orders
   subsample 0.2: mean best validation log loss 0.3136, mean AUC there 0.6911, spread of the best AUC over seeds 0.0036
3. Early stopping on the validation months (the staged validation log loss)
   the full curve, 1,000 trees: lowest validation log loss 0.31419 at 74 trees
4. On the validation months: boosting, the forest, the course's model
   boosting                   AUC 0.6929  Leo fair  283.0  ECE 0.0322  Brier 0.08849  log loss 0.3140
   forest                     AUC 0.6926  Leo fair  268.5  ECE 0.0368  Brier 0.08944  log loss 0.3181
   boosting - forest: AUC +0.0003, 95% paired bootstrap range -0.0052 to +0.0059
5. How each one fails
     forest, 100 stumps        0.4577   0.0210     0.4787
     boosting depth 4, 2000    0.0042   0.1235     0.1277
6. Against scikit-learn (orders with all three inputs known: its GradientBoosting refuses NaN)
   GradientBoostingClassifier, float32-rounded inputs: largest difference of the chance of late 3.6e-16; ...
     fit      ours     9.07 s   GradientBoosting    4.36 s   HistGradientBoosting   0.20 s
7. The exam, once: retrained on every order before 1 June 2018
   boosting                       AUC 0.5244  Leo fair   76.0  ECE 0.0537  Brier 0.03996  log loss 0.1826
```

What to look at:

- **Part 0:** one round with the log loss, row by row, and the Newton leaves against the means.
- **Parts 1 to 3:** the grid, row sampling, and where early stopping stopped.
- **Part 4:** the race with the forest: scores, ranges, times.
- **Part 5:** the curves as trees are added, and the bias and variance table.
- **Parts 6 and 7:** scikit-learn's two classifiers, and the exam once.

Then the short check of theory part 3, about two minutes on one thread: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/newton_blowup.py` (scikit-learn's model explodes too, with the same settings).

### 4. The finished module and its tests (1 min)

```bash
uv run pytest tests/test_scratch_tree_boosting.py tests/test_scratch_tree_boosting_loss.py
```

[`tests/test_scratch_tree_boosting_loss.py`](../../tests/test_scratch_tree_boosting_loss.py) compares the log loss with **scikit-learn**'s `GradientBoostingClassifier` (the start, the probabilities at every stage, the deviance, the labels, words as labels), the absolute error with `GradientBoostingRegressor(loss="absolute_error")` stage by stage, and early stopping with scikit-learn's `n_iter_no_change` on the same validation split (the same tree to stop at); it checks the slope of each loss by nudging (the pseudo-residual is the slope turned around), that the Newton leaf beats the mean, row sampling's promises, the tied case loosely, and the edge cases. The 48 tests of 'Boosting on stumps' still pass unchanged. On ours: `108 passed` in about 17 seconds.

The module is NumPy only (with our own trees). Use it like this:

```python
from scratch.tree.boosting import GradientBoostingClassifier, GradientBoostingRegressor

model = GradientBoostingClassifier(
    n_estimators=500,
    max_depth=6,
    min_samples_leaf=1000,
    subsample=0.2,
    random_state=0,
    n_iter_no_change=20,
).fit(X_fit, y_fit, eval_set=(X_val, y_val))  # stops when the spring stops improving
chance = model.predict_proba(X_new)[:, 1]  # sigmoid of the log-odds
print(model.n_estimators_, model.validation_loss_[-1])
robust = GradientBoostingRegressor(n_estimators=300, loss="absolute_error").fit(X, days)
```

### What you built

- Gradient boosting with the log loss written by you: the start, the pseudo-residuals, the Newton leaves and the loop with row sampling: [`gym/146-gradient-boosting-for-any-loss/task.py`](../../gym/146-gradient-boosting-for-any-loss/task.py)
- The finished module extended: `LogLoss` and `AbsoluteError` next to `SquaredError`, `subsample` and `random_state`, early stopping with `eval_set`, `n_iter_no_change`, `tol` and `validation_loss_`, `GradientBoostingClassifier` (`predict_proba()`, `staged_predict_proba()`, `decision_function()`) and `loss="absolute_error"` for the regressor: [`src/scratch/tree/boosting.py`](../../src/scratch/tree/boosting.py), with tests against scikit-learn in [`tests/test_scratch_tree_boosting_loss.py`](../../tests/test_scratch_tree_boosting_loss.py)
- A lab that writes out one round with the log loss, chooses depth, leaf size, subsample and the stop on the spring, races the forest in accuracy, calibration and speed, measures bias and variance of both ensembles, checks scikit-learn's two classifiers and opens the exam once: [`labs/146-gradient-boosting-for-any-loss/boost_any_loss.py`](../../labs/146-gradient-boosting-for-any-loss/boost_any_loss.py), with every number in [`results.md`](../../labs/146-gradient-boosting-for-any-loss/results.md), and the check of the exploding Newton step, [`newton_blowup.py`](../../labs/146-gradient-boosting-for-any-loss/newton_blowup.py)
- An answer for Sam: "On the spring months both rank orders equally well. Boosting gives better chances of lateness (log loss 0.3140 against 0.3181) and catches more late orders on Leo's list (283 against 268.5), so it is the one to put a price on. It trained in 2 seconds on one processor, the forest in 15 (1.5 with 16 processors); boosting cannot use more processors for its trees, the forest can. A forest goes wrong by being too simple, and more trees do not help; boosting goes wrong by learning too long, so it needs a stop rule and a minimum leaf size. And both lost the summer to the simple model, so neither replaces it yet."

## Quiz after

These questions are about what you built and saw. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

Reminder: a **pseudo-residual** is minus the slope of the loss along a row's prediction, what each new tree is fit to; the **log-odds** is ln(p ÷ (1 − p)), the raw score of a boosted classifier; the **log loss** of a probability p is −ln p for a late order and −ln(1 − p) for an on-time one; the **validation months** are March to May 2018, the **exam** June to August 2018.

**1.** In gradient boosting with any loss, what is each new tree fit to?

- A. The original labels, on a bootstrap sample of the rows
- B. The rows the model got most wrong, and only those
- C. The pseudo-residuals: for every training row, minus the slope of the loss along its prediction so far; for the squared error they are the residuals, for the log loss y − p
- D. The predictions of the tree before it

**Your answer:**

**2.** With the log loss, a late order (y = 1) has the probability p = 0.2 after some trees. What is its pseudo-residual?

- A. −0.8
- B. 0.16
- C. 0.8
- D. 1.0

**Your answer:**

**3.** 6.60% of the 57,317 fit orders are late. What raw score does every order start from in our `GradientBoostingClassifier`?

- A. 0.066, the share itself
- B. 0, the log-odds of a coin
- C. The mean of the distances
- D. −2.649, which is ln(0.066 ÷ 0.934): the log-odds of the share, so that sigmoid(−2.649) gives back 6.60%

**Your answer:**

**4.** A leaf holds four orders, all at p = 0.5; three were late and one on time. What value does the Newton step give the leaf, Σ(y − p) ÷ Σ p(1 − p)?

- A. 0.25
- B. 1.0
- C. 1.0986
- D. 4.0

**Your answer:**

**5.** After one stump of the six orders, the log loss was 0.4178 with Newton leaves and 0.5837 with the leaf means. Why are the means worse?

- A. Because the means are computed on the wrong rows
- B. Because the stump asked the wrong question
- C. Because a pseudo-residual is measured in probability while the step is taken in log-odds; near p = 0.5 a unit of log-odds moves p by only about a quarter, so the mean step is far too short (0.25 where 1.0986 was best); dividing by the curvature p (1 − p) fixes the scale
- D. Because the means are always larger than the Newton steps

**Your answer:**

**6.** With `subsample=0.2`, each tree learned from 11,463 of the 57,317 fit orders; the best validation log loss was 0.3133 to 0.3137 over three seeds (0.3142 with every row), and each tree took 38 ms instead of 155. What does row sampling do?

- A. It draws the rows with replacement, as a forest's bootstrap
- B. Each tree is fit (questions and leaf values) on a new random share of the rows, drawn without replacement, while every row's prediction is updated; trees differ, each fits less noise of one sample, and they are faster; here it gained 0.0006 of log loss and ran 4 times faster per tree
- C. It removes 80% of the orders from the model for good
- D. It makes the trees deeper

**Your answer:**

**7.** With `n_iter_no_change=5` and `tol=1e-4`, early stopping stopped after 39 trees, while the lowest validation log loss of the full curve was at 74. What happened?

- A. A bug: early stopping must always find the lowest point
- B. The validation months were too small to measure anything
- C. The model went back to the best tree, 39
- D. The rule stops at the first tree that beats none of the last 5 kept losses by more than tol; on a flat curve that can come before the bottom, and the model keeps every tree up to the stop (scikit-learn's rule); the gap was only 0.00038

**Your answer:**

**8.** On the validation months, boosting − forest was +0.0003 AUC with a 95% paired range of −0.0052 to +0.0059, while boosting's log loss was 0.3140 against 0.3181 and Leo's list 283.0 against 268.5. What is the honest reading?

- A. Boosting ranks all orders better than the forest
- B. The two rank the orders equally well as far as these months can tell; boosting's probabilities are better (log loss, Brier, ECE), and the top of its ranking caught more late orders
- C. The forest is better, because its AUC range is wider
- D. The comparison is invalid because the forest has more trees

**Your answer:**

**9.** The forest grew 100 trees in 14.57 s on one process and 1.48 s on 16. Why can boosting not be spread over processes the same way?

- A. Each boosted tree is fit to the pseudo-residuals left by all the trees before it, so tree m cannot start before tree m − 1 has moved every prediction; only the work inside one tree can be split
- B. Because boosting uses the graphics card
- C. Because Python forbids processes for boosting
- D. Because boosted trees are deeper than the forest's

**Your answer:**

**10.** On made-up data, a forest of 100 stumps kept a bias² of 0.4577, boosting on stumps cut it from 0.4664 to 0.1486 between 10 and 1,000 trees, and boosting with depth-4 trees had a variance of 0.0529 at 100 trees and 0.1235 at 2,000. What do these numbers show?

- A. Averaging (a forest) cuts variance but cannot remove the bias of its trees; boosting removes bias round by round, and too many rounds grow its variance: it overfits, so its number of trees must be chosen
- B. Forests always beat boosting
- C. Boosting never overfits
- D. Bias and variance do not depend on the model

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

A few words appear in almost every question:

- **Gradient boosting:** a model built as a sum of small trees, each fit to the negative slope of the loss at every training row (the pseudo-residuals) and added with a small step.
- **Random forest:** many deep trees grown independently on bootstrap samples with random columns, averaged.
- **Bias, variance:** how far the average model is from the truth, and how much one model moves when the training data change.
- **Log loss:** the loss of probabilities: −ln p for a positive, −ln(1 − p) for a negative.

### Machine learning engineering

**1. Compare gradient boosting with a random forest.**

*How the trees are grown and combined, bias against variance, what more trees do, settings, speed and parallel work, how each fails, when to pick which.*

**2. How does gradient boosting work for classification?**

*The log-odds, the start, the pseudo-residuals y − p, the Newton leaf, the sigmoid at the end.*

**3. What does `subsample` do in gradient boosting?**

*Stochastic gradient boosting: a random share of the rows per tree, without replacement; variance, speed, what it did here.*

**4. How does early stopping work in gradient boosting, and what are its traps?**

*The validation curve, n_iter_no_change and tol, the best round against the last, which validation rows.*

**5. Why is histogram-based boosting so much faster than the classic algorithm?**

*Bins instead of every threshold, histograms per node, subtraction, threads inside a tree.*

**6. When would you choose a random forest over gradient boosting?**

*Little tuning, parallel training, robust defaults, a quick baseline; when boosting is worth its tuning.*

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). This iteration answers one:

| Question | In our words | Where the answer is |
|---|---|---|
| ML 124 | Gradient boosting against a random forest: compare them | Theory part 8 (how each is built, the race on the same orders: accuracy, calibration, speed) and part 9 (how each fails: bias and variance, measured), and the model answer of interview question 1 |

## Finish

1. Add a row for this iteration to the [progress table](../README.md#progress), with your two quiz scores and the date, for example:

```
| 146 | [Gradient boosting for any loss](phase-13-trees-and-boosting/146-gradient-boosting-for-any-loss.md) | Scratch | 7/10 | 9/10 | 2027-07-10 |
```

2. Add what you measured to the [scoreboard](../../docs/scoreboard.md), with your own numbers from step 3 of the practice (put the next free number in the first column):

```
| N | 146 · Gradient boosting for any loss | Gradient boosting with the log loss by hand (scratch.tree.boosting): fit before March 2018, choose on March-May (log loss), exam once; against the forest of 144 | 74 trees, depth 6, leaf 1,000, subsample 0.2: validation AUC 0.6929 vs forest 0.6926 (range -0.0052 to +0.0059), log loss 0.3140 vs 0.3181, Leo's list 283.0 vs 268.5; exam AUC 0.5244 vs forest 0.5071 vs logistic 0.7343 | same probabilities as scikit-learn to 4e-16; fit ours 9.07 s vs GradientBoosting 4.36 s vs HistGradientBoosting 0.20 s (one thread); forest of stumps bias 0.4577, boosting depth 4 at 2,000 trees variance 0.1235 | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 uv run python labs/146-gradient-boosting-for-any-loss/boost_any_loss.py` |
```

3. Update the counts in the README (how many iterations you have finished, how ready you are for each interview, how far the next milestone is):

```bash
uv run python scripts/build_roadmap.py
```

4. Save a snapshot of your work in git (the project's history) and upload it. Your filled-in `task.py` goes in too: it is your solution.

```bash
git status
git add -A
git commit -m "Iteration 146: gradient boosting for any loss"
git push
```

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. A.** Taught in 'Boosting on stumps', theory part 1 ("each of its two leaves holds the mean residual of its rows"), with the reason from 'Losses: how a model is punished': the squared error predicts the mean, the single number with the smallest squared error. On this page the same holds for the squared error only; the log loss replaces the mean with a Newton step, and the absolute error with the median.
*Why not the others:* B: residuals average 0 over all rows, not inside a leaf (the near leaf of the ten orders held −7.5). C: speed is not the reason; the absolute error uses the median. D: a leaf stores any number; this page writes Newton steps into the same array.

**2. D.** Taught in 'Boosting on stumps', theory part 3: "Because the model is a running sum, the prediction after 1, 2, 3, … stumps comes for free: start at ȳ and add one shrunk stump at a time." On this page `validation_loss_` and early stopping are built on the same running sum.
*Why not the others:* A: it gives the sum so far, not each tree alone. B: nothing is trained again. C: the trees are added in the order they were fit.

**3. B.** Taught in 'Boosting on stumps', theory part 6: "a tree of depth `h` can capture interactions of order `h`" (scikit-learn's guide), while "a sum of one function per input has no term that looks at two inputs at once". On this page, boosting on stumps kept a bias of 0.1486 on made-up data with an interaction, and depth-4 trees took it to 0.0034.
*Why not the others:* A: depth 3 reached a lower error, not only a faster one. C: every leaf still predicts from training values; no tree extrapolates. D: our stumps handle missing values.

**4. A.** Taught in 'Boosting on stumps', theory part 7: "scikit-learn's `GradientBoostingRegressor` refuses them; our module accepts them, because our tree sends a missing value to the side chosen in training ... scikit-learn's `HistGradientBoostingRegressor` accepts them too." This page's lab keeps all 57,317 fit orders for the same reason, and compares with scikit-learn on the 57,005 with every input.
*Why not the others:* B: scikit-learn raises an error, it does not drop rows. C: neither fills with 0. D: trees can route missing values, as both our tree and the histogram version do.

**5. C.** Taught in 'A forest of random trees', theory part 7: "Tree t draws its bootstrap sample and every one of its column choices from its own generator. So it does not matter where or in which order tree t is grown: one process or sixteen grow exactly the same forest." On this page that independence is what boosting lacks.
*Why not the others:* A: a shared generator would make the result depend on which process drew first, which is what the design avoids. B: each process grows whole trees. D: threads cannot run Python code at once (the GIL); processes can.

**6. B.** Taught in 'A forest of random trees', theory parts 1 and 2: the full tree's chance moved by 0.0495, the forest's by 0.0225, "45% of it, close to the 42% the formula suggests" (ρσ² + (1 − ρ)σ² ÷ B). This page measures the same on made-up data: one full tree's variance 0.2615, a forest's 0.0623.
*Why not the others:* A: the wobble under a change of training data is variance; bias is where the average lands. C: the labels did not change. D: the trees kept their size.

**7. C.** Taught in 'Logistic regression by hand', theory part 4: the slope of the log loss along the score is p − y; "the sigmoid's slope p (1 − p) cancels in the chain rule". Here 0.2 − 0 = 0.2. This page turns it around: the pseudo-residual is y − p = −0.2.
*Why not the others:* A: −0.2 is the pseudo-residual (the slope turned around), not the slope. B: 0.16 is the sigmoid's slope p (1 − p), the curvature this page uses in the Newton step. D: 0.8 would be the slope for a late order at p = 0.2, with the sign turned.

**8. D.** Taught in 'Is 70% really 70%? Calibration', theory part 4: "The ECE is not a proper score (a model that says the overall share to everybody has an ECE of 0 and is useless), so report it next to the Brier score or the log loss, never alone." This page reports all three for boosting, the forest and the logistic regression.
*Why not the others:* A: it is a few sums over bins. B: the two measure different things on different scales. C: the AUC looks only at the order of the scores; the ECE only at their values.

**9. C.** Taught in 'Overfitting, bias and variance', theory parts 8 and 9: "More data cures variance" (degree 15's variance from 0.8748 to 0.0013), while the line, a high-bias model, moved by 0.008 days from 3,000 to 61,963 orders. On this page, the forest cures variance by averaging, which acts like more data for each prediction, and cannot cure the bias of stumps.
*Why not the others:* A: the line hardly moved with more data. B: bias needs more capacity, not more rows. D: variance did fall.

**10. A.** Taught in 'Threads, processes and async', theory part 2: the GIL lets one thread run Python code at a time, and Python lets go of it "while C code runs that does not touch Python objects" (NumPy's loops); 'A forest of random trees' then grew our Python trees in processes and scikit-learn's compiled trees in threads. This page measures that boosting cannot use either for its trees, one after another.
*Why not the others:* B: Python has threads; they wait for the GIL. C: scikit-learn's trees run on the processor. D: threads helped for waiting and for NumPy (×3.2 with 4 threads).

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. C.** Theory part 1: the pseudo-residual r_i = −∂L ÷ ∂F at the current prediction; the table gives y − F (squared error), the sign of y − F (absolute error), y − p (log loss). On the six orders, the first tree was fit to −0.5 and +0.5.
*Why not the others:* A: a bootstrap sample of the labels is the forest's recipe. B: every row is used, with its own pseudo-residual (AdaBoost reweights hard rows). D: the target is what is still wrong, not what the last tree said.

**2. C.** Theory part 2: the pseudo-residual of the log loss is y − p = 1 − 0.2 = 0.8: "push its score up, a lot". An on-time order at the same p would get −0.2.
*Why not the others:* A: −0.8 is the slope (p − y), not the slope turned around. B: 0.16 is p (1 − p), the curvature. D: 1.0 is the label alone.

**3. D.** Theory part 2: F₀ = ln(r ÷ (1 − r)) = ln(0.0660 ÷ 0.9340) = −2.649; sigmoid(−2.649) = 0.0660. It is the single raw score with the lowest log loss, the start of every order.
*Why not the others:* A: 0.066 is the probability, not the raw score; the model adds trees to log-odds. B: 0 would mean a 50% chance for every order. C: the distances are inputs, not a start.

**4. B.** Theory part 3: Σ(y − p) = 0.5 + 0.5 + 0.5 − 0.5 = 1.0, Σ p(1 − p) = 4 × 0.25 = 1.0, so v = 1.0, the far leaf of the six orders; sigmoid(1.0) = 0.7311.
*Why not the others:* A: 0.25 is the mean of the pseudo-residuals, the leaf the tree held before the Newton step. C: 1.0986 = ln(0.75 ÷ 0.25) is the best value for this leaf alone; one Newton step from 0 reaches 1.0. D: 4.0 adds the counts, not the formula.

**5. C.** Theory part 3: the pseudo-residuals are in units of probability and the step in log-odds; at p = 0.5 the curvature is 0.25, so the mean (0.25) is a quarter of the Newton step (1.0). The best value for the far leaf was 1.0986.
*Why not the others:* A: both use the same rows of each leaf. B: the question is the same; only the leaf values differ. D: here the means were smaller in size (0.25 against 1.0; −0.5 against −2.0).

**6. B.** Theory part 6: `subsample` draws int(subsample × n) rows without replacement for every tree (Friedman's stochastic gradient boosting); the tree and its Newton leaves use those rows, and every row's prediction moves. Here: 0.3133 to 0.3137 against 0.3142, and 38 ms against 155 ms per tree.
*Why not the others:* A: no row is drawn twice; that is the forest's bootstrap. C: every row is used by other trees, and every row gets every tree's prediction. D: the depth is `max_depth`; with fewer rows and leaves of 1,000, trees can only get simpler.

**7. D.** Theory part 7: scikit-learn's rule goes on while a tree beats at least one of the last k kept losses by more than tol, and stops otherwise, keeping all trees so far. On the flat bottom of this curve, 5 trees without a gain of 1e-4 came at tree 39; the loss there was 0.00038 above the lowest.
*Why not the others:* A: the rule looks at the last k trees, not the whole future; it can stop early or late (95 with k = 50). B: 20,550 orders measured differences of 0.0001. C: `GradientBoostingClassifier` does not go back to the best tree; LightGBM and XGBoost record a `best_iteration`.

**8. B.** Theory part 8: a paired range that holds 0 means these months cannot tell the two rankings apart ('Is the difference real?'); the probability scores (log loss 0.3140 against 0.3181, Brier 0.08849 against 0.08944, ECE 0.0322 against 0.0368) and Leo's list (283.0 against 268.5) favor boosting.
*Why not the others:* A: +0.0003 with a range from −0.0052 to +0.0059 is no evidence of a better ranking. C: the width of a range says how sure we are, not who wins. D: models are compared by their predictions on the same orders, whatever their size.

**9. A.** Theory part 8: tree m is fit to the pseudo-residuals of the model after m − 1 trees; a forest's trees need nothing from each other. Libraries split the work inside one tree (the search over columns and thresholds) across threads instead.
*Why not the others:* B: no graphics card is used. C: Python allows processes; the trees depend on each other. D: the depth does not matter; boosted trees are usually the smaller ones.

**10. A.** Theory part 9: the forest of stumps kept the bias of one stump (0.4577); boosting on stumps cut the bias (0.4664 → 0.1942 → 0.1486) while its variance grew (0.0069 → 0.0338); depth-4 boosting was the best model at 100 trees (0.0564) and more than doubled its variance at 2,000 (0.1235).
*Why not the others:* B: boosting with depth 4 and 100 trees beat the forest of full trees (0.0564 against 0.0654). C: its variance grew with the rounds, and on the shop its validation loss rose after 74 trees. D: the table shows them changing with the model.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#answers-interview-questions).

### Answers: interview questions

Read these only after you have answered out loud. The words in **bold** are the proper technical terms: use them in a real interview. The plain explanation next to each one is for you, so you understand what you are saying.

#### 1. Compare gradient boosting with a random forest.

- **Construction:** a **random forest** is **bagging** of deep trees plus **feature subsampling**: B trees grown **independently**, each on a bootstrap sample, with a random subset of columns per split, **averaged**. **Gradient boosting** is **sequential**: F_m = F_{m−1} + η·h_m, each small tree h_m fit to the **pseudo-residuals** (negative gradient of the loss), leaf values set by the loss (a Newton step for log loss), shrunk by the learning rate η.
- **Bias and variance:** the forest averages **low-bias, high-variance** trees and reduces **variance** (ρσ² + (1 − ρ)σ²/B); it cannot reduce bias (our forest of stumps: bias² 0.4577). Boosting adds **high-bias, low-variance** trees and reduces **bias** stage by stage (stumps: 0.4664 → 0.1486), at the cost of growing variance with too many rounds (depth 4: 0.0529 at 100 trees, 0.1235 at 2,000).
- **Number of trees:** more trees never hurt a forest (the average converges; only cost); boosting overfits after a point, so the number of rounds is tuned with the learning rate, by **early stopping** on validation.
- **Tuning:** forests work well near defaults (leaf size, `max_features`); boosting needs η, rounds, depth or leaves, `subsample`, regularization, and is usually the more accurate on tables when tuned.
- **Loss and probabilities:** boosting optimizes any differentiable loss directly (log loss, quantile, ranking); forests average leaf frequencies or means. Ours on the spring: same AUC (0.6929 vs 0.6926, paired range −0.0052 to +0.0059), better log loss (0.3140 vs 0.3181) and Leo's list (283.0 vs 268.5) for boosting.
- **Compute:** forests parallelize across trees (ours 14.57 s → 1.48 s with 16 processes); boosting only within a tree (histograms, threads); boosting usually predicts with fewer, smaller trees.
- **Failure modes and robustness:** forest: underfits if trees are too shallow, wastes memory with huge trees, OOB is a free estimate; boosting: overfits with too many rounds or large η, sensitive to label noise and outliers with squared error (use absolute or Huber loss), explodes with tiny leaves and log loss (min leaf size, `min_child_weight`). Neither extrapolates beyond the training range (both lost our summer exam: 0.5244 and 0.5071 against 0.7343).
- **When:** a forest for a fast, robust baseline or when you cannot tune; boosting (LightGBM, XGBoost, CatBoost) when you can validate carefully and need the last points of accuracy or calibrated probabilities.

#### 2. How does gradient boosting work for classification?

- **Model on the log-odds:** F(x) = F₀ + η Σ h_m(x), p = σ(F). **Init:** F₀ = log(r/(1 − r)) with r the positive rate (ours: −2.649 for 6.60%).
- **Each round:** pseudo-residuals r_i = y_i − p_i (negative gradient of the log loss w.r.t. F); fit a regression tree to them with squared error (it finds the regions); then set each leaf by one **Newton-Raphson step**: γ = Σ(y − p) / Σ p(1 − p) (Friedman 2001, scikit-learn); update F ← F + η γ.
- **Why Newton:** the gradient is in probability units, the step in log-odds; dividing by the hessian p(1 − p) fixes the scale (six orders: log loss 0.4178 with Newton leaves vs 0.5837 with means). XGBoost uses the same gradient and hessian to score the splits too.
- **Pitfalls:** tiny leaves with confidently wrong rows give steps of 1/p (blow-up: min leaf size, `min_child_weight`, `max_delta_step`); multiclass uses one tree per class per round with softmax.
- **Output:** `predict_proba` = σ(F); scikit-learn's `train_score_` is the deviance, 2 × log loss.

#### 3. What does `subsample` do in gradient boosting?

- **Stochastic gradient boosting** (Friedman 2002): each round fits the tree (and its leaf values) on a random fraction of the rows, sampled **without replacement**; all rows' predictions are updated.
- **Effects:** decorrelates the trees and adds regularization (scikit-learn: "a reduction of variance and an increase in bias"); speeds up each round roughly in proportion; makes the model depend on the seed; enables out-of-bag estimates (scikit-learn's `oob_scores_`).
- **Ours:** subsample 0.2 gave 0.3133–0.3137 validation log loss vs 0.3142 with all rows, and 38 ms vs 155 ms per tree; 0.8 and 0.5 were no better. Typical values 0.5–0.8; tune it with the learning rate and number of rounds; LightGBM calls it `bagging_fraction` (with `bagging_freq`), XGBoost `subsample`, and LightGBM's GOSS samples by gradient size.

#### 4. How does early stopping work in gradient boosting, and what are its traps?

- **Mechanism:** after each round evaluate the loss on a validation set (staged predictions, so no refitting); stop when it has not improved by more than `tol` for `n_iter_no_change` rounds (LightGBM/XGBoost: `early_stopping_rounds`).
- **scikit-learn's exact rule:** continue while the new loss + tol beats at least one of the last k kept losses; it keeps all trees up to the stop (ours stopped at 39 or 95 trees when the minimum was at 74); LightGBM/XGBoost store `best_iteration`.
- **Traps:** a random validation split for time-ordered data (use a later period; `HistGradientBoostingClassifier` turns early stopping on by itself above 10,000 rows with a random 10%); `tol` is in loss units (scikit-learn compares with the deviance, 2 × log loss); the validation set used to stop is no longer an unbiased test set; the metric you stop on matters (our AUC peaked at 5 trees, the log loss at 74); retune when the learning rate changes.

#### 5. Why is histogram-based boosting so much faster than the classic algorithm?

- **Binning:** each feature is discretized once into ≤ 255 bins (quantiles); a split search scans bins, O(bins) per feature per node, instead of sorting and scanning every distinct value, O(n) or O(n log n).
- **Histograms:** per node, accumulate gradient and hessian sums per bin in one pass; the **subtraction trick** gets a child's histogram as parent − sibling, so only the smaller child is built.
- **Memory and parallelism:** bins are small integers (uint8), cache-friendly; histogram building is parallelized over features or rows with threads (OpenMP).
- **Extras:** native missing values (a bin of their own, learned direction), categorical splits, early stopping. Ours: `HistGradientBoostingClassifier` 0.20 s vs `GradientBoostingClassifier` 4.36 s vs ours 9.07 s for 74 depth-6 trees on 57,005 orders, one thread; AUC within 0.002. LightGBM adds leaf-wise growth, GOSS and EFB ('XGBoost, LightGBM and CatBoost').

#### 6. When would you choose a random forest over gradient boosting?

- **Forest:** strong baseline with little tuning; robust to noisy labels and outliers (averaging, no sequential chasing of residuals); trees train in parallel; OOB error gives a free estimate (for i.i.d. data); harder to overfit by adding trees.
- **Boosting:** when you can afford careful validation and tuning, need the best accuracy on tabular data, need a specific loss (ranking, quantile, Poisson) or well-calibrated probabilities; usually smaller and faster at prediction.
- **Ours:** equal AUC on the spring, boosting better calibrated and better on Leo's list; boosting fit 2.06 s on one process, the forest 14.57 s (1.48 s on 16). In practice: start with a forest or default LightGBM as a baseline, move to tuned boosting with early stopping on a later period, and always compare on the same exam.

### Answers: practice

The four gaps of `gym/146-gradient-boosting-for-any-loss/task.py`. Your lines may look different and still be right: the tests decide.

**Gap 1**, in `start_value()`, replace `return 0.0` with:

```python
share = float(np.clip(np.mean(y), EPSILON, 1 - EPSILON))
return float(np.log(share / (1 - share)))
```

Three late orders of six give ln(0.5 ÷ 0.5) = 0.0; the shop's 6.60% gives −2.649.

**Gap 2**, in `pseudo_residuals()`, replace `return np.zeros(len(y))` with:

```python
return y - sigmoid(raw)
```

The label minus the probability: +0.5 and −0.5 for the six orders at the start.

**Gap 3**, in `newton_leaf_values()`, before `return values`:

```python
numerator = np.bincount(leaf_of_row, weights=y - p, minlength=n_nodes)
denominator = np.bincount(leaf_of_row, weights=p * (1 - p), minlength=n_nodes)
safe = denominator > 1e-150
values[safe] = numerator[safe] / denominator[safe]
```

`np.bincount` adds the weights of the rows of every node number; dividing only where the denominator is above 1e-150 leaves inner nodes and leaves without curvature at 0, as scikit-learn does. The six orders: (−1.0) ÷ 0.5 = −2.0 and 1.0 ÷ 1.0 = +1.0.

**Gap 4**, in `BoostedClassifier.fit()`, replace the line `tree = RegressionTree(max_depth=0).fit(...)` with:

```python
tree = RegressionTree(max_depth=self.max_depth, min_samples_leaf=self.min_samples_leaf)
tree.fit(X[rows], target[rows])
p = sigmoid(raw[rows])
leaves = tree.apply(X[rows])
tree.nodes_.value[:, 0] = newton_leaf_values(leaves, y[rows], p, tree.nodes_.n_nodes)
raw = raw + self.learning_rate * tree.predict(X)
```

The tree and its leaf values use the drawn rows only; the last line moves **every** row by the learning rate times its leaf, so that the next tree sees the pseudo-residuals of all rows. With `subsample=1.0`, `rows` holds every row and the model is the deterministic one that matches scikit-learn.

---

<!-- nav:start -->
**Previous:** [145 · Boosting on stumps](145-boosting-on-stumps.md) · **Next:** [147 · XGBoost, LightGBM and CatBoost](147-xgboost-lightgbm-and-catboost.md) · [Phase 13: Trees, forests and boosting](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *The assistant asks your own model about a delivery.* (The agent asks a model, in 17 iterations)
<!-- nav:end -->
